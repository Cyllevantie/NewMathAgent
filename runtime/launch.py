"""One-click launcher for NewMathAgent V2 single-port FastAPI server and web workspace panel."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from typing import Any
import urllib.request
import webbrowser
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))


_REQUIRED_LAUNCH_MODULES: tuple[str, ...] = (
    "fastapi",
    "uvicorn",
    "httpx",
    "pydantic",
    "pymupdf",
    "matplotlib",
    "numpy",
    "pandas",
    "scipy",
    "sympy",
    "PIL",
    "mcp",
)


def _has_runtime_deps() -> bool:
    return all(importlib.util.find_spec(mod) is not None for mod in _REQUIRED_LAUNCH_MODULES)


def _conda_env_roots() -> list[Path]:
    """Discover Conda installation roots and registered NewMathAgent env prefixes portably across drives."""
    roots: list[Path] = []
    seen: set[str] = set()

    def _add(p: Path) -> None:
        key = os.path.normcase(str(p))
        if key not in seen:
            seen.add(key)
            roots.append(p)

    # 1. Official Conda environment registry (~/.conda/environments.txt) works regardless of drive letter.
    env_txt = Path.home() / ".conda" / "environments.txt"
    if env_txt.is_file():
        try:
            for line in env_txt.read_text(encoding="utf-8", errors="replace").splitlines():
                raw = line.strip()
                if not raw:
                    continue
                p = Path(raw)
                if p.name.lower() == "newmathagent":
                    _add(p)
        except OSError:
            pass

    # 2. Sibling envs/ under the currently running Python or conda executable (handles C:/D:/E: installs cleanly).
    conda_bases: list[Path] = [Path(sys.executable).resolve().parent]
    for conda_hint in (os.environ.get("CONDA_EXE", "").strip(), shutil.which("conda") or ""):
        if not conda_hint:
            continue
        hp = Path(conda_hint).resolve()
        if hp.parent.name.lower() in ("scripts", "condabin", "bin"):
            conda_bases.append(hp.parents[1])
        else:
            conda_bases.append(hp.parent)
    for base in conda_bases:
        _add(base / "envs" / "NewMathAgent")

    # 3. Standard user-home Conda locations.
    for dist in ("miniconda3", "anaconda3", "miniforge3", "mambaforge"):
        _add(Path.home() / dist / "envs" / "NewMathAgent")
    return roots


def _python_has_runtime_deps(python_exe: Path, *, timeout_s: float = 5.0) -> bool:
    """Quickly verify a candidate interpreter has all _REQUIRED_LAUNCH_MODULES installed."""
    probe = (
        "import importlib.util, sys; "
        f"mods = {_REQUIRED_LAUNCH_MODULES!r}; "
        "sys.exit(0 if all(importlib.util.find_spec(m) is not None for m in mods) else 1)"
    )
    try:
        proc = subprocess.run(
            [str(python_exe), "-I", "-c", probe],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=timeout_s,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _discover_project_python() -> Path | None:
    """Locate a project virtual or conda Python interpreter with required dependencies."""
    candidates: list[Path] = []
    for cfg_name in ("runtime_settings.json", "runtime.local.json"):
        cfg_path = APP_ROOT / "config" / cfg_name
        if not cfg_path.is_file():
            continue
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
            raw = str(data.get("python") or data.get("python_executable") or "").strip()
            if raw:
                candidates.append(Path(raw))
        except (OSError, ValueError):
            pass

    conda_prefix = os.environ.get("CONDA_PREFIX", "").strip()
    if conda_prefix:
        candidates.extend([Path(conda_prefix) / "python.exe", Path(conda_prefix) / "bin" / "python"])

    candidates.extend(
        [
            APP_ROOT / ".venv" / "Scripts" / "python.exe",
            APP_ROOT / ".venv" / "bin" / "python",
        ]
    )
    for env_root in _conda_env_roots():
        candidates.extend([env_root / "python.exe", env_root / "bin" / "python"])

    current = Path(sys.executable).resolve()
    seen: set[str] = set()
    for cand in candidates:
        try:
            if not cand.is_file():
                continue
            resolved = cand.resolve()
        except OSError:
            continue
        key = os.path.normcase(str(resolved))
        if resolved == current or key in seen:
            continue
        seen.add(key)
        if _python_has_runtime_deps(resolved):
            return resolved
    return None


def _reexec_if_needed() -> None:
    if _has_runtime_deps():
        return
    alt = _discover_project_python()
    if alt is not None:
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["NMA_REEXEC_DONE"] = "1"
        if os.environ.get("NMA_REEXEC_DONE") != "1":
            rc = subprocess.call([str(alt), str(Path(__file__).resolve()), *sys.argv[1:]], env=env, cwd=str(APP_ROOT))
            raise SystemExit(rc)


def _format_http_url(host: str, port: int) -> str:
    display_host = f"[{host}]" if ":" in host and not host.startswith("[") else host
    return f"http://{display_host}:{port}"


def _port_is_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.35):
            return True
    except OSError:
        return False


def _normalize_root_key(raw: str | Path) -> str:
    try:
        resolved = str(Path(raw).resolve())
    except OSError:
        resolved = str(raw)
    return os.path.normcase(resolved)


def _probe_json(url: str, timeout: float = 1.5) -> dict[str, Any] | None:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            return data if isinstance(data, dict) else None
    except Exception:
        return None


def _probe_live(url: str) -> dict[str, Any] | None:
    data = _probe_json(f"{url}/api/health/live")
    if data and data.get("status") == "alive":
        return data
    return None


def _live_ok(url: str) -> bool:
    return _probe_live(url) is not None


def _health_ok(url: str) -> bool:
    data = _probe_json(f"{url}/api/health/ready")
    return bool(data and data.get("status") == "ok" and data.get("ready") is True)


def _same_app_instance(url: str, app_root: Path) -> bool:
    """Return True only when the running server on url belongs to app_root."""
    live = _probe_live(url)
    if not live:
        return False
    remote_root = str(live.get("app_root") or "").strip()
    if not remote_root:
        doctor = _probe_json(f"{url}/api/health/doctor")
        if doctor:
            remote_root = str(doctor.get("app_root") or "").strip()
    if not remote_root:
        return False
    return _normalize_root_key(remote_root) == _normalize_root_key(app_root)


def _choose_port(host: str, preferred: int, app_root: Path | None = None) -> tuple[int, bool]:
    """Return (port, already_running_same_service)."""
    target_root = app_root or APP_ROOT
    for port in range(preferred, preferred + 15):
        if not _port_is_open(host, port):
            return port, False
        base = _format_http_url(host, port)
        if _same_app_instance(base, target_root):
            return port, True
    raise RuntimeError(f"No available port found in range {preferred}..{preferred + 14}.")


def _find_web_package_manager() -> tuple[str, list[str], list[str]] | None:
    """Locate pnpm (preferred) or npm executable for automatic frontend build."""
    candidates = (
        ("pnpm", ("pnpm.cmd", "pnpm") if os.name == "nt" else ("pnpm",)),
        ("npm", ("npm.cmd", "npm") if os.name == "nt" else ("npm",)),
    )
    for pm_name, bins in candidates:
        for exe in bins:
            found = shutil.which(exe)
            if found:
                return pm_name, [found, "install"], [found, "run", "build"]
    return None


def _web_build_needed(web: Path) -> bool:
    index = web / "dist" / "index.html"
    if not index.is_file():
        return True
    built = index.stat().st_mtime_ns
    inputs = [web / name for name in ("package.json", "pnpm-lock.yaml", "vite.config.ts", "index.html", "tsconfig.json")]
    inputs.extend((web / "src").rglob("*"))
    return any(path.is_file() and path.stat().st_mtime_ns > built for path in inputs)


def _ensure_web_dist(app_root: Path, *, force_rebuild: bool = False) -> tuple[bool, str]:
    """Build missing or stale assets, installing new direct dependencies on upgrades."""
    web_dir = app_root / "web"
    index_html = web_dir / "dist" / "index.html"
    if not force_rebuild and not _web_build_needed(web_dir):
        return True, "already_built"
    if not (web_dir / "package.json").is_file():
        return False, "未找到 web/package.json"

    pm = _find_web_package_manager()
    if pm is None:
        return False, "未检测到 pnpm 或 npm，请安装 Node.js / pnpm 后执行 pnpm --dir web install && pnpm --dir web run build"

    pm_name, install_cmd, build_cmd = pm
    action_label = "重新构建" if force_rebuild else "首次自动构建"
    print(f"[前端] 正在使用 {pm_name} {action_label}前端静态产物 (web/dist)...")

    modules = web_dir / "node_modules"
    try:
        manifest = json.loads((web_dir / "package.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return False, f"web/package.json 解析失败：{exc}"
    if not isinstance(manifest, dict):
        return False, "web/package.json 根节点必须为 JSON 对象"
    deps = {**(manifest.get("dependencies") or {}), **(manifest.get("devDependencies") or {})}
    if not modules.is_dir() or any(not (modules / name / "package.json").is_file() for name in deps):
        print(f"[前端] 检测到缺少依赖，正在执行 {pm_name} install...")
        if pm_name == "pnpm" and (web_dir / "pnpm-lock.yaml").is_file():
            install_cmd = [*install_cmd, "--frozen-lockfile"]
        try:
            proc_install = subprocess.run(install_cmd, cwd=str(web_dir), check=False, timeout=300)
        except Exception as exc:
            return False, f"{pm_name} install 启动失败：{exc}"
        if proc_install.returncode != 0:
            return False, f"{pm_name} install 失败（退出码 {proc_install.returncode}）"

    print(f"[前端] 正在执行 {pm_name} run build...")
    try:
        proc_build = subprocess.run(build_cmd, cwd=str(web_dir), check=False, timeout=300)
    except Exception as exc:
        return False, f"{pm_name} run build 启动失败：{exc}"
    if proc_build.returncode != 0:
        return False, f"{pm_name} run build 失败（退出码 {proc_build.returncode}）"

    if not index_html.is_file():
        return False, "构建命令已退出，但未生成 web/dist/index.html"

    print(f"[OK] 前端静态产物构建完成：{index_html}")
    return True, "built"


def _open_browser_when_ready(url: str, stop_event: threading.Event) -> None:
    deadline = time.monotonic() + 20.0
    while not stop_event.is_set() and time.monotonic() < deadline:
        if _live_ok(url):
            webbrowser.open(url)
            return
        time.sleep(0.35)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    _reexec_if_needed()

    ap = argparse.ArgumentParser(description="NewMathAgent 一键启动器")
    ap.add_argument("--host", default="127.0.0.1", help="监听地址（默认 127.0.0.1）")
    ap.add_argument("--port", type=int, default=8000, help="首选端口（默认 8000，占用时自动顺延）")
    ap.add_argument("--workers", type=int, default=1, help="工作进程数（仅支持单进程 1）")
    ap.add_argument("--no-browser", action="store_true", help="仅启动服务，不自动打开浏览器")
    ap.add_argument("--doctor", action="store_true", help="仅运行环境诊断后退出")
    ap.add_argument("--check-only", action="store_true", help="检查依赖与端口可用性后退出")
    ap.add_argument("--rebuild-web", action="store_true", help="强制重新构建 web/dist 前端静态产物")
    ap.add_argument("--no-auto-build", action="store_true", help="缺少 web/dist 时跳过自动构建前端")
    args = ap.parse_args(argv)

    os.environ["PYTHONUTF8"] = "1"
    os.chdir(str(APP_ROOT))

    from api.local_access import require_loopback_bind, require_single_worker
    from runtime.doctor import main as doctor_main
    from runtime.doctor import run_doctor

    if args.doctor:
        return doctor_main([])
    try:
        args.host = require_loopback_bind(args.host)
        require_single_worker(args.workers)
    except ValueError as exc:
        print(str(exc))
        return 2

    report = run_doctor()
    if not report["ok"]:
        print("[!] 检测到缺失关键运行依赖，请先修复以下项：")
        for row in report["checks"]:
            if row["status"] == "fail":
                print(f"    - {row['label']}: {row['detail']} ({row['hint']})")
        return 1

    port, already_running = _choose_port(args.host, args.port, APP_ROOT)
    url = _format_http_url(args.host, port)

    built_web_ok = False
    if not args.check_only and not args.no_auto_build and (args.rebuild_web or _web_build_needed(APP_ROOT / "web")):
        built_web_ok, build_detail = _ensure_web_dist(APP_ROOT, force_rebuild=args.rebuild_web)
        if not built_web_ok:
            print(f"[WARN] 前端自动构建失败：{build_detail}")
            print("       服务仍将启动；您可手动执行 pnpm --dir web install && pnpm --dir web run build 后刷新页面。")

    for row in report["checks"]:
        if row["status"] == "warn":
            if built_web_ok and row.get("id") == "web_dist":
                continue
            print(f"[提示] {row['label']}: {row['detail']}")
            if row["hint"]:
                print(f"       {row['hint']}")

    if args.check_only:
        state = "already_running" if already_running else "ready"
        print(json.dumps({"ok": True, "url": url, "state": state, "overall": report["overall"]}, ensure_ascii=False))
        return 0

    if already_running:
        print(f"[OK] NewMathAgent 已在运行：{url}")
        if not args.no_browser:
            webbrowser.open(url)
        return 0

    if port != args.port:
        print(f"[提示] 端口 {args.port} 已被占用（可能为其他服务或其他目录副本），已自动切换到 {url}")

    print(f"正在启动 NewMathAgent 服务：{url}")
    print("按 Ctrl+C 停止服务。")

    stop_evt = threading.Event()
    if not args.no_browser:
        threading.Thread(target=_open_browser_when_ready, args=(url, stop_evt), daemon=True).start()

    try:
        import uvicorn
        from api.app import create_app

        os.environ["NMA_PORT"] = str(port)
        application = create_app(service_port=port)
        uvicorn.run(application, host=args.host, port=port, log_level="info")
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        stop_evt.set()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
