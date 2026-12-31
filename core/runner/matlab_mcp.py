"""Opt-in MathWorks stdio integration for the U3 solver only."""
from __future__ import annotations

import asyncio
import hashlib
import os
import platform
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx

from core.contracts.app_paths import AppPaths
from core.runner.runtime_config import RuntimeConfig, load_runtime, manual_executable, matlab_install
from lib.utils.atomic_write import atomic_write_bytes

REPO = "https://github.com/matlab/matlab-mcp-server"
VERSION = "v0.18.0"
COMMIT = "a5722c301b1afc59ed1739a62f043702bc7018f5"
# GitHub release asset digests, pinned with the version. No URL or build command comes from the API.
DIGESTS = {
    "windows-x64.exe": "d7fc1d0169cdb0aab67375409c4573457d2ee87986885a4c3a1f5152a11214d6",
    "linux-x64": "dbff8bc2a891020d78937bc7d97f36878b5a4c92d46dc65e0c967940e158cec7",
    "macos-arm64": "d5d7d660f1e4bcdb8bf7af47ea61cf1c2338ce7d7b98ecfa6ad62428f40d7931",
    "macos-x64": "0da525c1adbb2d1675f245958109114752690f961229cc145f1df3640b664bac",
}


def release_suffix() -> str:
    system = {"Windows": "windows", "Linux": "linux", "Darwin": "macos"}.get(platform.system())
    machine = platform.machine().lower()
    arch = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64"}.get(machine, machine)
    suffix = f"{system}-{arch}" + (".exe" if system == "windows" else "")
    return suffix if suffix in DIGESTS else ""


def _target(paths: AppPaths, method: str) -> Path:
    name = "matlab-mcp-server" + (".exe" if os.name == "nt" else "")
    return paths.config_dir / "tools" / VERSION / method / name


def server_path(paths: AppPaths, cfg: RuntimeConfig) -> str:
    if cfg.matlab_mcp:
        return manual_executable("matlab_mcp", cfg.matlab_mcp)
    for method in ("release", "source"):
        path = _target(paths, method)
        if path.is_file():
            return manual_executable("matlab_mcp", str(path))
    for name in ("matlab-mcp-server", "matlab-mcp-server-" + release_suffix()):
        path = shutil.which(name)
        if path:
            return manual_executable("matlab_mcp", path)
    return ""


def server_spec(paths: AppPaths, cfg: RuntimeConfig, cwd: Path) -> dict[str, Any]:
    exe, release = matlab_install(cfg)
    if not exe or release < "R2021a":
        raise ValueError("请先安装 MATLAB R2021a 或更高版本，并核对运行环境中的路径。")
    server = server_path(paths, cfg)
    if not server:
        raise ValueError("请先安装 MATLAB MCP Server 或指定其可执行文件。")
    # ZCode uses a temporary HOME. Preserve the user's MATLAB preferences and licence search path.
    env = {k: os.environ[k] for k in (
        "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "WINDIR", "SystemRoot", "DISPLAY",
    ) if k in os.environ}
    return {
        "type": "stdio", "command": server, "cwd": str(cwd.resolve()), "env": env,
        "args": [
            f"--matlab-root={Path(exe).parent.parent}", f"--initial-working-folder={cwd.resolve()}",
            "--matlab-session-mode=new", "--matlab-display-mode=nodesktop",
            "--disable-telemetry=true", "--initialize-matlab-on-startup=false",
        ],
        "enabled": True, "alwaysLoad": True, "timeoutMs": 300_000,
    }


def solver_server(paths: AppPaths, work_dir: Path) -> dict[str, Any] | None:
    cfg = load_runtime(paths)
    if not cfg.matlab_enabled:
        return None
    try:
        return server_spec(paths, cfg, work_dir)
    except (ValueError, OSError):
        # Optional software may have been uninstalled since the last successful check.
        return None


def _release_bytes(progress: Callable[[int], None] | None = None) -> bytes:
    suffix = release_suffix()
    if not suffix:
        raise ValueError("此平台暂无已校验的发行包，可使用源码构建或手动指定路径。")
    url = f"{REPO}/releases/download/{VERSION}/matlab-mcp-server-{suffix}"
    # Some connections stall partway through a release. Resume each range independently
    # and publish only after the digest of the complete executable matches.
    deadline = time.monotonic() + 420
    with httpx.Client(follow_redirects=True, timeout=30) as client:
        redirect = client.get(url, follow_redirects=False)
        if redirect.next_request is None or redirect.next_request.url.scheme != "https":
            raise ValueError("无法获取官方发行包地址，请检查 GitHub 连接。")
        asset = redirect.next_request.url
        size = {"windows-x64.exe": 21079904, "linux-x64": 20402336,
                "macos-arm64": 19764080, "macos-x64": 21234288}[suffix]

        downloaded = 0
        lock = Lock()

        def read_range(start: int) -> bytes:
            nonlocal downloaded
            end = min(start + 2**20, size) - 1
            buf = bytearray()
            for attempt in range(4):
                if time.monotonic() > deadline:
                    raise TimeoutError()
                pos = start + len(buf)
                try:
                    with client.stream("GET", asset, headers={"Range": f"bytes={pos}-{end}"}) as response:
                        response.raise_for_status()
                        if response.headers.get("Content-Range") != f"bytes {pos}-{end}/{size}":
                            raise ValueError("GitHub 分段下载异常，请手动下载官方发行包。")
                        for chunk in response.iter_bytes(16384):
                            if time.monotonic() > deadline:
                                raise TimeoutError()
                            buf.extend(chunk)
                            if progress:
                                with lock:
                                    downloaded += len(chunk)
                                    progress(min(downloaded * 100 // size, 99))
                            if start + len(buf) > end + 1:
                                raise ValueError("发行包大小异常。")
                except httpx.TransportError:
                    if attempt == 3:
                        raise
                if len(buf) == end - start + 1:
                    return bytes(buf)
                if time.monotonic() > deadline:
                    raise TimeoutError()
            raise ValueError("发行包不完整，已保留原配置。")

        with ThreadPoolExecutor(max_workers=4) as pool:
            raw = b"".join(pool.map(read_range, range(0, size, 2**20)))
    if hashlib.sha256(raw).hexdigest() != DIGESTS[suffix]:
        raise ValueError("发行包 SHA-256 校验失败，已保留原配置。")
    return bytes(raw)


def _build_source() -> bytes:
    git, go = shutil.which("git"), shutil.which("go")
    if not git or not go:
        raise ValueError("源码构建需要 Git 和 Go，可改用官方发行版。")
    with tempfile.TemporaryDirectory(prefix="nma-mcp-") as temp:
        repo, output = Path(temp) / "src", Path(temp) / "server"
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GOWORK="off", GOFLAGS="")
        kwargs = dict(capture_output=True, check=True, env=env, stdin=subprocess.DEVNULL)
        subprocess.run([git, "clone", "--depth=1", "--branch", VERSION, REPO + ".git", str(repo)],
                       timeout=90, **kwargs)
        rev = subprocess.run([git, "rev-parse", "HEAD"], cwd=repo, timeout=10, **kwargs)
        if rev.stdout.decode().strip() != COMMIT:
            raise ValueError("Git 标签未指向预期提交，已取消构建。")
        subprocess.run([go, "build", "-mod=readonly", "-o", str(output), "./cmd/matlab-mcp-server"],
                       cwd=repo, timeout=360, **kwargs)
        return output.read_bytes()


def install_server(paths: AppPaths, method: str, progress: Callable[[int], None] | None = None) -> str:
    target = _target(paths, method)
    if method == "release":
        cached = target.read_bytes() if target.is_file() else b""
        if not cached or hashlib.sha256(cached).hexdigest() != DIGESTS.get(release_suffix()):
            atomic_write_bytes(target, _release_bytes(progress), mode=0o755)
    elif method == "source":
        atomic_write_bytes(target, _build_source(), mode=0o755)
    else:
        raise ValueError("未知安装方式。")
    return str(target)


async def check_handshake(paths: AppPaths, cfg: RuntimeConfig) -> list[str]:
    """Only initialize and enumerate tools. No MATLAB commands on settings load or save."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    with tempfile.TemporaryDirectory(prefix="nma-handshake-") as temp:
        spec = server_spec(paths, cfg, Path(temp))
        params = StdioServerParameters(**{k: spec[k] for k in ("command", "args", "cwd", "env")})
        async with asyncio.timeout(25):
            async with stdio_client(params) as streams, ClientSession(*streams) as session:
                await session.initialize()
                tools = [tool.name for tool in (await session.list_tools()).tools]
    if "evaluate_matlab_code" not in tools:
        raise ValueError("服务未提供 MATLAB 求值工具，请检查版本。")
    return tools
