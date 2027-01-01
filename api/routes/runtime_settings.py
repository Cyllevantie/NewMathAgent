"""Local settings and explicit, bounded probes. No generic command, URL or environment API."""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, ValidationError

from api.deps import app_paths
from core.contracts.app_paths import AppPaths
from core.figures.html_export import find_headless_browser
from core.mcp_bridge.protocol import UNIT_TOOL_ALLOWLIST
from core.runner import matlab_mcp
from core.runner.doctor import run_doctor
from core.runner.latex_runtime import find_xelatex
from core.runner.runtime_config import (
    TOOL_KEYS, RuntimeConfig, config_file, load_runtime, manual_executable, matlab_install, runtime_node,
)
from core.runner.subprocess_utils import run_cancellable_subprocess
from lib.utils.atomic_write import atomic_write_json

router = APIRouter(prefix="/api/studio/runtime", tags=["studio"])
_lock = threading.Lock()


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected: RuntimeConfig
    key: Literal["python", "node", "xelatex", "browser", "matlab", "matlab_mcp", "matlab_enabled"]
    value: str | bool


class Install(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected: RuntimeConfig
    method: Literal["release", "source"]


def _read(paths: AppPaths) -> RuntimeConfig:
    try:
        return load_runtime(paths, strict=True)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@contextmanager
def _operation():
    if not _lock.acquire(blocking=False):
        raise HTTPException(409, "本机正在检测或修改运行环境，请稍后重试。")
    try:
        yield
    except HTTPException:
        raise
    except ValidationError as exc:
        raise HTTPException(422, "请填写本机绝对路径，不要附带命令行参数。") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (subprocess.TimeoutExpired, TimeoutError) as exc:
        raise HTTPException(504, "操作超时，请检查运行环境或网络后重试。") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(502, "无法下载官方发行版，请检查 GitHub 连接，或手动指定已下载的文件。") from exc
    except subprocess.CalledProcessError as exc:
        raise HTTPException(422, "命令执行失败，请检查程序版本、网络和依赖。") from exc
    except OSError as exc:
        raise HTTPException(422, "无法访问运行文件或配置目录，请检查路径和权限。") from exc
    finally:
        _lock.release()


def _executable_info(key: str, exe: str) -> str:
    if key == "python":
        # No user script or workspace import is executed by a path test.
        code = ("import sys,importlib.util as u,json;"
                "print(json.dumps([sys.version.split()[0],[x for x in "
                "('numpy','scipy','pandas','matplotlib','sympy','PIL','pymupdf') if u.find_spec(x) is None]]))")
        args = ["-E", "-P", "-c", code]
    else:
        args = ["--version"]
    proc = subprocess.run([exe, *args], capture_output=True, encoding="utf-8", errors="replace",
                          timeout=12, stdin=subprocess.DEVNULL, check=True)
    output = (proc.stdout or proc.stderr).strip()
    if key == "python":
        try:
            version, missing = json.loads(output.splitlines()[-1])
            if tuple(map(int, version.split(".")[:2])) < (3, 11):
                raise ValueError("请使用 Python 3.11 或更高版本。")
            if missing:
                raise ValueError("此 Python 缺少求解或绘图依赖 " + "、".join(missing))
            return version
        except (IndexError, json.JSONDecodeError) as exc:
            raise ValueError("无法识别 Python 版本。") from exc
    if key == "node" and (not re.match(r"^v\d+\.", output) or int(output[1:].split(".")[0]) < 20):
        raise ValueError("请使用 Node.js 20 或更高版本。")
    if key == "xelatex" and "xetex" not in output.lower():
        raise ValueError("无法识别 XeLaTeX 引擎。")
    if key == "matlab_mcp" and "matlab-mcp-server" not in output.lower():
        raise ValueError("无法识别 MATLAB MCP Server，请使用 MathWorks 官方版本。")
    if not output:
        raise ValueError("未读取到版本信息。")
    return output.splitlines()[0][:140]


def _snapshot(paths: AppPaths, cfg: RuntimeConfig, deep: bool = False) -> dict[str, Any]:
    report = run_doctor(paths, deep=deep)
    checks = {item["id"]: item for item in report["checks"]}
    resolved: dict[str, str] = {}
    for key, lookup in {
        "node": lambda: runtime_node(paths),
        "xelatex": lambda: find_xelatex(paths),
        "browser": lambda: find_headless_browser(paths),
        "matlab_mcp": lambda: matlab_mcp.server_path(paths, cfg),
    }.items():
        try:
            resolved[key] = lookup() or ""
        except (OSError, ValueError):
            resolved[key] = ""
    exe, release = matlab_install(cfg)
    resolved["matlab"] = exe
    resolved["python"] = cfg.python or sys.executable
    info = {}
    try:
        if cfg.python:
            resolved["python"] = manual_executable("python", cfg.python)
            info["python"] = _executable_info("python", resolved["python"])
        else:
            info["python"] = sys.version.split()[0]
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        info["python"] = str(exc) if isinstance(exc, ValueError) else "无法启动所选解释器"
        resolved["python"] = ""
    info["matlab"] = release
    for key in ("xelatex", "node"):
        info[key] = checks[key]["detail"].split(" (" + resolved[key] + ")")[0] if resolved[key] else ""
    return {
        "settings": cfg, "resolved": resolved, "versions": info, "checks": report["checks"],
        "deep": deep, "units": {u: len(v) for u, v in UNIT_TOOL_ALLOWLIST.items()},
        "installer": {
            "version": matlab_mcp.VERSION, "release": bool(matlab_mcp.release_suffix()),
            "git": shutil.which("git") or "", "go": shutil.which("go") or "",
        },
    }


def _handshake(paths: AppPaths, cfg: RuntimeConfig) -> list[str]:
    try:
        return asyncio.run(matlab_mcp.check_handshake(paths, cfg))
    except (ValueError, TimeoutError):
        raise
    except Exception as exc:
        raise ValueError("MCP 握手失败，请检查服务版本、MATLAB 安装目录及执行权限。") from exc


def _commit(paths: AppPaths, expected: RuntimeConfig, **updates: str | bool) -> dict[str, Any]:
    if _read(paths) != expected:
        raise HTTPException(409, "环境设置已被修改，请重新检测后再保存。")
    cfg = RuntimeConfig.model_validate({**expected.model_dump(), **updates})
    for key in TOOL_KEYS:
        if key not in updates or not getattr(cfg, key):
            continue
        exe = manual_executable(key, getattr(cfg, key))
        if key in ("python", "node", "xelatex", "matlab_mcp"):
            _executable_info(key, exe)
        if key == "browser":
            from core.figures.html_export import export_html_to_pdf
            with tempfile.TemporaryDirectory(prefix="nma-print-") as temp:
                page = Path(temp) / "probe.html"
                page.write_text("<p>PDF print test</p>", encoding="utf-8")
                result = export_html_to_pdf(page, page.with_suffix(".pdf"), browser_executable=exe)
                if not result.ok:
                    raise ValueError("此浏览器不能完成 PDF 打印，已保留原路径。")
        if key == "matlab" and not matlab_install(cfg)[0]:
            raise ValueError("无法读取 MATLAB 版本，请检查安装目录。")
        cfg = cfg.model_copy(update={key: exe})
    if cfg.matlab_enabled and set(updates).intersection({"matlab", "matlab_mcp", "matlab_enabled"}):
        _handshake(paths, cfg)
    atomic_write_json(config_file(paths), cfg.model_dump(), mode=0o600)
    return _snapshot(paths, cfg)


@router.get("")
def runtime_status(request: Request) -> dict[str, Any]:
    paths = app_paths(request)
    return _snapshot(paths, _read(paths))


@router.put("")
def configure_runtime(request: Request, body: Change) -> dict[str, Any]:
    with _operation():
        return _commit(app_paths(request), body.expected, **{body.key: body.value})


@router.get("/install/progress")
def install_progress(request: Request) -> dict[str, int | None]:
    return {"percent": getattr(request.app.state, "matlab_download", None)}


@router.post("/install")
def install_matlab_server(request: Request, body: Install) -> dict[str, Any]:
    paths = app_paths(request)
    with _operation():
        if _read(paths) != body.expected:
            raise HTTPException(409, "环境设置已被修改，请重新检测后再安装。")
        def progress(percent: int) -> None:
            request.app.state.matlab_download = percent

        try:
            if body.method == "release":
                progress(0)
            target = matlab_mcp.install_server(paths, body.method, progress)
            return _commit(paths, body.expected, matlab_mcp=target)
        finally:
            request.app.state.matlab_download = None


@router.post("/test/{probe}")
def test_component(request: Request, probe: Literal["deep", "matlab", "mcp"]) -> dict[str, Any]:
    paths = app_paths(request)
    with _operation():
        cfg = _read(paths)
        if probe == "deep":
            return _snapshot(paths, cfg, deep=True)
        if probe == "mcp":
            tools = _handshake(paths, cfg)
            return {"message": f"MCP 握手通过，已读取 {len(tools)} 个工具。", "tools": tools}
        exe, release = matlab_install(cfg)
        if not exe:
            raise ValueError("未检测到 MATLAB，请先安装或指定路径。")
        with tempfile.TemporaryDirectory(prefix="nma-matlab-") as temp:
            cmd = [exe, "-sd", temp, "-batch", "assert(sum(1:10)==55);disp('NMA_SOLVER_OK')"]
            rc, out, err = run_cancellable_subprocess(cmd, cwd=Path(temp), env=os.environ, timeout_s=120)
        if rc or "NMA_SOLVER_OK" not in out:
            if "license" in (out + err).lower():
                raise ValueError("MATLAB 许可不可用，请在 MATLAB 中检查授权。")
            raise ValueError("MATLAB 启动或求和测试失败，请检查安装和许可。")
        return {"message": f"MATLAB {release} 启动成功，已验证 1 到 10 的和为 55。"}
