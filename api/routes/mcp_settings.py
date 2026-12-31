"""Manage and probe user-configured MCP servers on the local Studio API."""

from __future__ import annotations

import asyncio
import os
import tempfile
import threading
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, ConfigDict, ValidationError

from api.deps import app_paths, require_workspace
from core.contracts.app_paths import AppPaths
from core.runner.custom_mcp import (
    MAX_IMPORT_SIZE,
    MAX_SERVERS,
    McpServer,
    McpSettings,
    ServerInput,
    import_server,
    load_servers,
    read_import_document,
    save_servers,
    server_key,
    validation_message,
    zcode_spec,
)

router = APIRouter(prefix="/api/studio/mcp", tags=["studio"])
_write_lock = threading.Lock()
_probe_slots = threading.BoundedSemaphore(2)


class EditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int
    server: dict[str, Any]


class EnableRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int
    enabled: bool


class ProbeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int
    project_id: str | None = None


def _read(paths: AppPaths, revision: int | None = None) -> McpSettings:
    try:
        settings = load_servers(paths)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if revision is not None and settings.revision != revision:
        raise HTTPException(409, "MCP 配置已在其他页面更新，请刷新列表后重试。")
    return settings


def _payload(settings: McpSettings) -> dict[str, Any]:
    return {"revision": settings.revision, "servers": [server.masked() for server in settings.servers]}


def _save(paths: AppPaths, settings: McpSettings, servers: list[McpServer]) -> dict[str, Any]:
    if len(servers) > MAX_SERVERS:
        raise HTTPException(422, f"最多可配置 {MAX_SERVERS} 个自定义 MCP 服务。")
    updated = McpSettings(revision=settings.revision + 1, servers=servers)
    try:
        save_servers(paths, updated)
    except OSError as exc:
        raise HTTPException(500, "无法保存 MCP 配置，请检查项目配置目录的写入权限。") from exc
    return _payload(updated)


def _find(settings: McpSettings, name: str) -> McpServer:
    for server in settings.servers:
        if server.name == name:
            return server
    raise HTTPException(404, "未找到该自定义服务，请刷新列表。")


def _uploaded_document(file: UploadFile) -> dict[str, Any]:
    raw = file.file.read(MAX_IMPORT_SIZE + 1)
    if len(raw) > MAX_IMPORT_SIZE:
        raise HTTPException(413, "配置文件请控制在 256 KB 以内。")
    try:
        return read_import_document(raw.decode("utf-8-sig"), file.filename or "mcp.json")
    except UnicodeError:
        raise HTTPException(422, "请上传 UTF-8 编码的配置文件。") from None
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


def _inspect_import(document: dict) -> tuple[list[McpServer], list[dict[str, str]]]:
    candidates, issues = [], []
    used = set()
    for name, entry in document.items():
        try:
            server = import_server(name, entry)
            key = server_key(name)
            if key in used:
                raise ValueError("文件内已有同名服务。")
            used.add(key)
            candidates.append(server)
        except ValueError as exc:
            issues.append({"name": name[:60], "message": str(exc)})
    return candidates, issues


def _split_import(candidates: list[McpServer], settings: McpSettings) -> tuple[list[McpServer], list[McpServer]]:
    existing = {server_key(server.name) for server in settings.servers}
    added, conflicts = [], []
    for server in candidates:
        if server_key(server.name) in existing:
            conflicts.append(server)
        else:
            added.append(server)
    return added, conflicts


@router.get("")
def list_mcp(request: Request) -> dict[str, Any]:
    return _payload(_read(app_paths(request)))


@router.post("/import/preview")
def preview_import(request: Request, file: Annotated[UploadFile, File()]) -> dict[str, Any]:
    candidates, issues = _inspect_import(_uploaded_document(file))
    settings = _read(app_paths(request))
    added, conflicts = _split_import(candidates, settings)
    return {
        "revision": settings.revision,
        "servers": [
            {"name": server.name, "type": server.type, "target": server.command or server.url}
            for server in added
        ],
        "issues": [*issues, *({"name": server.name, "message": "同名服务已存在，将保留原配置。"} for server in conflicts)],
    }


@router.post("/import")
def commit_import(
    request: Request, file: Annotated[UploadFile, File()], revision: Annotated[int, Form(ge=0)],
) -> dict[str, Any]:
    document = _uploaded_document(file)
    candidates, _ = _inspect_import(document)
    paths = app_paths(request)
    with _write_lock:
        settings = _read(paths, revision)
        added, _ = _split_import(candidates, settings)
        if not added:
            raise HTTPException(422, "没有可导入的新服务。")
        return {**_save(paths, settings, [*settings.servers, *added]), "imported": len(added)}


def _edit(request: Request, body: EditRequest, name: str | None = None) -> dict[str, Any]:
    paths = app_paths(request)
    try:
        form = ServerInput.model_validate(body.server)
    except ValidationError as exc:
        raise HTTPException(422, validation_message(exc)) from None

    with _write_lock:
        settings = _read(paths, body.revision)
        original = _find(settings, name) if name is not None else None
        key = server_key(form.name)
        if any(server is not original and server_key(server.name) == key for server in settings.servers):
            raise HTTPException(409, "该服务名称已存在，请换一个名称。")

        values = form.model_dump()
        for field in ("env", "headers"):
            prior = getattr(original, field, {})
            selected = {}
            for k, value in values[field].items():
                if value is None:
                    if k not in prior:
                        raise HTTPException(422, f"请填写 {k} 的值。")
                    if original is not None and form.target() != original.target():
                        raise HTTPException(422, "连接地址或启动命令变更后，请重新填写或移除原有凭据。")
                    value = prior[k]
                selected[k] = value
            values[field] = selected

        updated = McpServer(**values)
        if original is None:
            servers = [*settings.servers, updated]
        else:
            connection_changed = (
                updated.target() != original.target() or updated.env != original.env or updated.headers != original.headers
            )
            updated.enabled = original.enabled and not connection_changed
            servers = [updated if server is original else server for server in settings.servers]
        return _save(paths, settings, servers)


@router.post("")
def add_mcp(request: Request, body: EditRequest) -> dict[str, Any]:
    return _edit(request, body)


@router.put("/{name}")
def edit_mcp(request: Request, name: str, body: EditRequest) -> dict[str, Any]:
    return _edit(request, body, name)


@router.put("/{name}/enabled")
def enable_mcp(request: Request, name: str, body: EnableRequest) -> dict[str, Any]:
    paths = app_paths(request)
    with _write_lock:
        settings = _read(paths, body.revision)
        original = _find(settings, name)
        if body.enabled:
            try:
                zcode_spec(original, paths.workspaces_dir, paths)
            except (ValueError, OSError, RuntimeError) as exc:
                raise HTTPException(422, str(exc) if isinstance(exc, ValueError) else "请检查服务路径。") from None
        if original.enabled == body.enabled:
            return _payload(settings)
        servers = [
            server.model_copy(update={"enabled": body.enabled}) if server is original else server
            for server in settings.servers
        ]
        return _save(paths, settings, servers)


@router.delete("/{name}")
def delete_mcp(request: Request, name: str, revision: Annotated[int, Query(ge=0)]) -> dict[str, Any]:
    paths = app_paths(request)
    with _write_lock:
        settings = _read(paths, revision)
        original = _find(settings, name)
        return _save(paths, settings, [server for server in settings.servers if server is not original])


async def _probe(spec: dict[str, Any]) -> dict[str, Any]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.sse import sse_client
    from mcp.client.stdio import stdio_client
    from mcp.client.streamable_http import streamable_http_client
    from mcp.shared._httpx_utils import create_mcp_http_client

    async def identify(transport):
        async with transport as streams, ClientSession(*streams[:2]) as session:
            info = await session.initialize()
            tools = []
            if info.capabilities.tools is not None:
                page = await session.list_tools()
                tools = [tool.name[:150] for tool in page.tools[:100]]
            return {"version": info.protocol_version, "tools": tools}

    async with asyncio.timeout(30):
        if spec["type"] == "stdio":
            params = StdioServerParameters(**{key: spec[key] for key in ("command", "args", "env", "cwd")})
            with open(os.devnull, "w", encoding="utf-8") as err:
                return await identify(stdio_client(params, errlog=err))
        if spec["type"] == "sse":
            return await identify(sse_client(spec["url"], headers=spec["headers"]))
        async with create_mcp_http_client(headers=spec["headers"]) as client:
            return await identify(streamable_http_client(spec["url"], http_client=client))


def _probe_error(exc: Exception) -> tuple[int, str]:
    if isinstance(exc, BaseExceptionGroup):
        for item in exc.exceptions:
            if isinstance(item, Exception):
                status, message = _probe_error(item)
                if status != 502:
                    return status, message
    if isinstance(exc, TimeoutError) or type(exc).__name__ in {"ReadTimeout", "ConnectTimeout"}:
        return 504, "连接测试超时，请检查服务是否启动以及连接地址。"
    if isinstance(exc, FileNotFoundError):
        return 422, "找不到命令或工作目录，请检查路径与 PATH。"
    code = getattr(getattr(exc, "response", None), "status_code", None)
    if code in (401, 403):
        return 422, f"服务拒绝访问（HTTP {code}），请检查令牌或请求头。"
    if code in (404, 405):
        return 422, f"服务地址不匹配（HTTP {code}），请检查 MCP 路径和连接方式。"
    return 502, "MCP 握手失败，请检查服务日志、启动参数及连接方式。"


@router.post("/{name}/test")
def test_mcp(request: Request, name: str, body: ProbeRequest) -> dict[str, Any]:
    paths = app_paths(request)
    server = _find(_read(paths, body.revision), name)
    work_dir = None
    if body.project_id:
        _, ws, _ = require_workspace(request, body.project_id)
        work_dir = ws.work_dir
    if not _probe_slots.acquire(blocking=False):
        raise HTTPException(409, "已有连接测试正在运行，请稍后重试。")
    try:
        with tempfile.TemporaryDirectory(prefix="nma-mcp-") as temp:
            try:
                spec = zcode_spec(server, work_dir or Path(temp), paths)
            except (ValueError, OSError, RuntimeError) as exc:
                raise HTTPException(422, str(exc) if isinstance(exc, ValueError) else "请检查服务路径。") from None
            try:
                return asyncio.run(_probe(spec))
            except Exception as exc:
                status, message = _probe_error(exc)
                raise HTTPException(status, message) from None
    finally:
        _probe_slots.release()
