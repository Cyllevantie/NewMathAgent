"""Local MCP server definitions shared by Settings and the modeling runner."""

from __future__ import annotations

import json
import os
import re
import shutil
import tomllib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import UnitId
from core.runner.provider_scope import validate_provider_url
from core.runner.runtime_config import runtime_python
from lib.utils.atomic_write import atomic_write_json

MAX_IMPORT_SIZE = 256 * 1024
MAX_SERVERS = 64
Transport = Literal["stdio", "http", "sse"]

_NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,59}")
_ENV_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_HEADER_KEY = re.compile(r"[A-Za-z0-9!#$%&'*+.^_\x60|~-]+")
_VALUE_REF = re.compile(r"\$\{([^{}]+)\}")


def server_key(name: str) -> str:
    # Match how ZCode collapses underscores when naming the model's tools.
    return re.sub(r"_+", "_", name).lower()


def check_name(name: str) -> str:
    if not _NAME.fullmatch(name):
        raise ValueError("服务名称请使用字母、数字、连字符或下划线，并以字母或数字开头（最多 60 个字符）。")
    key = server_key(name)
    if key in {"matlab", "constructor", "prototype"} or key.startswith("nma_"):
        raise ValueError("该名称为保留名称，请更换自定义服务名。")
    return name


class ServerInput(BaseModel):
    """Null credential values on edit refer to the corresponding saved value."""

    model_config = ConfigDict(extra="forbid", strict=True, str_max_length=8192)
    name: str
    type: Transport
    command: str = ""
    args: list[str] = Field(default_factory=list, max_length=128)
    cwd: str = ""
    url: str = ""
    env: dict[str, str | None] = Field(default_factory=dict, max_length=64)
    headers: dict[str, str | None] = Field(default_factory=dict, max_length=64)
    stages: list[UnitId] = Field(default_factory=lambda: ["U3"], min_length=1, max_length=5)

    @field_validator("name", "command", "cwd", "url")
    @classmethod
    def strip_fields(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def valid_connection(self) -> ServerInput:
        check_name(self.name)
        if len(set(self.stages)) != len(self.stages):
            raise ValueError("阶段不能重复。")
        if self.type == "stdio":
            if not self.command or self.command.startswith('"') or self.command.endswith('"'):
                raise ValueError("请单独填写可执行文件或命令名，启动参数填在参数列表中。")
            if any(ord(char) < 32 for char in self.command + self.cwd) or any("\0" in arg for arg in self.args):
                raise ValueError("命令、目录或参数含有无效字符。")
            if self.url or self.headers:
                raise ValueError("本地命令仅使用命令、参数、工作目录和环境变量。")
        else:
            if self.command or self.args or self.cwd or self.env:
                raise ValueError("HTTP 和 SSE 服务仅使用连接地址和请求头。")
            try:
                validate_provider_url(self.url)
            except ValueError:
                raise ValueError("请输入 HTTPS 服务地址或本机 HTTP 地址，凭据请填写在请求头中。") from None
            if any(char.isspace() for char in self.url) or "\\" in self.url:
                raise ValueError("服务地址含有无效字符。")
        for key, value in self.env.items():
            if not _ENV_KEY.fullmatch(key) or (value is not None and "\0" in value):
                raise ValueError("环境变量名称或值无效。")
        if os.name == "nt" and len({key.upper() for key in self.env}) != len(self.env):
            raise ValueError("Windows 环境变量名称不区分大小写。")
        if len({key.lower() for key in self.headers}) != len(self.headers):
            raise ValueError("请求头名称不区分大小写。")
        for key, value in self.headers.items():
            if not _HEADER_KEY.fullmatch(key) or (value is not None and any(ord(c) < 32 or ord(c) > 126 for c in value)):
                raise ValueError("请求头名称或值无效，请使用单行 ASCII 文本。")
            if key.lower() in {"host", "content-length", "transfer-encoding", "connection"}:
                raise ValueError("请由 HTTP 客户端设置连接和消息长度请求头。")
        return self

    def target(self) -> tuple:
        return self.type, self.url, self.command, self.args, self.cwd


class McpServer(ServerInput):
    enabled: bool = False
    env: dict[str, str] = Field(default_factory=dict, max_length=64)
    headers: dict[str, str] = Field(default_factory=dict, max_length=64)

    def masked(self) -> dict[str, Any]:
        return {
            **self.model_dump(exclude={"env", "headers"}),
            "env": dict.fromkeys(self.env),
            "headers": dict.fromkeys(self.headers),
        }


class McpSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(default=0, ge=0)
    servers: list[McpServer] = Field(default_factory=list, max_length=MAX_SERVERS)

    @model_validator(mode="after")
    def unique_names(self) -> McpSettings:
        if len({server_key(server.name) for server in self.servers}) != len(self.servers):
            raise ValueError("自定义服务名称重复。")
        return self


def _settings_path(paths: AppPaths) -> Path:
    return paths.config_dir / "mcp_servers.json"


def load_servers(paths: AppPaths) -> McpSettings:
    try:
        return McpSettings.model_validate_json(_settings_path(paths).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return McpSettings()
    except (ValidationError, UnicodeError, OSError) as exc:
        # Avoid logging Pydantic input values, which may contain credentials.
        raise ValueError("无法读取 config/mcp_servers.json，请检查文件格式和权限。") from exc


def save_servers(paths: AppPaths, settings: McpSettings) -> None:
    atomic_write_json(_settings_path(paths), settings.model_dump(), mode=None if os.name == "nt" else 0o600)


def _replace_refs(text: str, work_dir: Path) -> str:
    def lookup(match: re.Match[str]) -> str:
        ref = match[1]
        if ref == "workspaceFolder":
            return str(work_dir)
        if ref == "userHome":
            return str(Path.home())
        name = ref.removeprefix("env:")
        if not _ENV_KEY.fullmatch(name):
            raise ValueError("请将客户端专用变量替换为实际值或本机环境变量引用。")
        if name not in os.environ:
            raise ValueError(f"本机环境变量 {name} 未设置。")
        return os.environ[name]

    return _VALUE_REF.sub(lookup, text)


def zcode_spec(server: McpServer, work_dir: Path, paths: AppPaths) -> dict[str, Any]:
    """Resolve variables for the selected workspace. Pass command and args as separate strings."""
    cwd = work_dir.resolve()
    spec: dict[str, Any] = {"type": server.type, "enabled": True, "alwaysLoad": True}
    if server.type == "stdio":
        start_dir = (cwd / Path(_replace_refs(server.cwd, cwd)).expanduser()).resolve()
        command = _replace_refs(server.command, cwd)
        env = {name: _replace_refs(value, cwd) for name, value in server.env.items()}
        # ZCode isolates its own profile. Custom subprocesses can use the user's package cache
        # and interpreter, matching the environment when Settings tests the same command.
        env_keys = {name.upper() if os.name == "nt" else name for name in env}
        for key in ("HOME", "USERPROFILE"):
            if key not in env_keys and key in os.environ:
                env[key] = os.environ[key]
        if "/" in command or "\\" in command or command.startswith("~"):
            command = str((start_dir / Path(command).expanduser()).resolve())
        else:
            search = os.pathsep.join(filter(None, (str(Path(runtime_python(paths)).parent), os.environ.get("PATH"))))
            for key, value in env.items():
                if key == "PATH" or (os.name == "nt" and key.upper() == "PATH"):
                    search = value
            command = shutil.which(command, path=search) or command
        spec.update(
            command=command,
            args=[_replace_refs(arg, cwd) for arg in server.args],
            cwd=str(start_dir),
            env=env,
        )
    else:
        headers = {name: _replace_refs(value, cwd) for name, value in server.headers.items()}
        if any(any(ord(char) < 32 or ord(char) > 126 for char in value) for value in headers.values()):
            raise ValueError("解析后的请求头含有无效字符。")
        spec.update(url=server.url, headers=headers)
    return spec


def workflow_servers(paths: AppPaths, unit: str, work_dir: Path) -> dict[str, Any]:
    try:
        settings = load_servers(paths)
    except ValueError:
        return {}
    entries = {}
    for server in settings.servers:
        if not server.enabled or unit not in server.stages:
            continue
        try:
            entries[server.name] = zcode_spec(server, work_dir, paths)
        except (ValueError, OSError, RuntimeError):
            # An optional tool should not prevent the stage from running.
            continue
    return entries


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("文件内有重复字段，请检查配置。")
        result[key] = value
    return result


# String matches come first, preserving literal slashes and commas inside arguments and URLs.
_JSONC_TOKENS = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/')
_JSONC_TRAILING_COMMA = re.compile(r'"(?:\\.|[^"\\])*"|,(?=\s*[}\]])')


def read_import_document(content: str, filename: str) -> dict[str, Any]:
    if len(content.encode("utf-8")) > MAX_IMPORT_SIZE:
        raise ValueError("配置文件请控制在 256 KB 以内。")
    value = content.removeprefix("\ufeff")
    try:
        if filename.lower().endswith(".toml"):
            doc = tomllib.loads(value)
        else:
            clean = _JSONC_TOKENS.sub(lambda m: m[0] if m[0].startswith('"') else " ", value)
            clean = _JSONC_TRAILING_COMMA.sub(lambda m: "" if m[0] == "," else m[0], clean)
            doc = json.loads(clean, object_pairs_hook=_unique_pairs)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 格式无效，请检查第 {exc.lineno} 行。") from None
    except (tomllib.TOMLDecodeError, RecursionError):
        raise ValueError("配置文件格式无效，请检查 JSON 或 TOML 内容。") from None
    if not isinstance(doc, dict):
        raise ValueError("配置文件需要包含服务配置对象。")
    for key in ("mcpServers", "servers", "mcp_servers"):
        if key in doc:
            doc = doc[key]
            break
    else:
        if isinstance(doc.get("mcp"), dict):
            doc = doc["mcp"].get("servers")
    if not isinstance(doc, dict) or not doc:
        raise ValueError("文件中没有找到 MCP 服务。")
    if len(doc) > MAX_SERVERS:
        raise ValueError(f"单次最多导入 {MAX_SERVERS} 个服务。")
    return doc


def import_server(name: str, entry: Any) -> McpServer:
    check_name(name)
    if not isinstance(entry, dict):
        raise ValueError("每个服务需要一个配置对象。")
    unsupported = ("oauth", "envFile", "env_file", "enabled_tools", "disabled_tools", "enabledTools", "disabledTools")
    if any(entry.get(field) for field in unsupported):
        raise ValueError("服务使用了 OAuth、外部环境文件或工具筛选，请调整该服务配置后再导入。")
    transport = str(entry.get("type") or ("stdio" if entry.get("command") else "http")).lower()
    if transport in {"streamable-http", "streamablehttp", "streamable_http", "remote"}:
        transport = "http"

    env = entry.get("env", entry.get("environment", {}))
    headers = entry.get("headers", entry.get("http_headers", {}))
    if not isinstance(env, dict) or not isinstance(headers, dict):
        raise ValueError("环境变量和请求头需要是键值对象。")
    env, headers = dict(env), dict(headers)
    env_vars = entry.get("env_vars", [])
    if not isinstance(env_vars, list) or not all(isinstance(k, str) and _ENV_KEY.fullmatch(k) for k in env_vars):
        raise ValueError("env_vars 需要由环境变量名称组成。")
    for key in env_vars:
        env.setdefault(key, "${env:" + key + "}")
    env_headers = entry.get("env_http_headers", {})
    if not isinstance(env_headers, dict) or not all(
        isinstance(v, str) and _ENV_KEY.fullmatch(v) for v in env_headers.values()
    ):
        raise ValueError("env_http_headers 需要填写有效的环境变量名称。")
    for key, value in env_headers.items():
        headers.setdefault(key, "${env:" + value + "}")
    bearer = entry.get("bearer_token_env_var")
    if bearer:
        if not isinstance(bearer, str) or not _ENV_KEY.fullmatch(bearer):
            raise ValueError("bearer_token_env_var 需要填写环境变量名称。")
        if not any(k.lower() == "authorization" for k in headers):
            headers["Authorization"] = "Bearer ${env:" + bearer + "}"
    try:
        return McpServer(
            name=name, type=transport, command=entry.get("command", ""), args=entry.get("args", []),
            cwd=entry.get("cwd", ""), url=entry.get("url", ""), env=env, headers=headers,
            stages=entry.get("stages", ["U3"]), enabled=False,
        )
    except ValidationError as exc:
        raise ValueError(validation_message(exc)) from None


def validation_message(exc: ValidationError) -> str:
    error = exc.errors(include_url=False, include_input=False)[0]
    if error["type"] == "value_error":
        return error["msg"].removeprefix("Value error, ")
    field = str(error["loc"][0]) if error["loc"] else "服务"
    return f"{field} 配置无效，请检查字段格式和长度。"
