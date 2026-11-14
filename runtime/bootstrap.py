# -*- coding: utf-8 -*-
"""首次运行引导：建项目 venv、装 requirements、写 config/runtime.local.json。

为什么单开这一层（参考 easyread 的 start.cmd / MathModelAgent 的 uv sync）：
  · 新机器上“先建 venv、再 pip install、再手改 runtime.local.json”是三步手工活，
    漏一步就会在阶段里以缺包/找错解释器的形式爆出来；
  · `run.bat` 是双击入口，最好能在第一次运行时自动把环境准备好；
  · 本脚本只做**可重复的本地安装**，不写全局 PATH、不改全局 pip 配置。

用法：
    python runtime/bootstrap.py                  # 首次安装 + 写配置
    python runtime/bootstrap.py --skip-install   # 只写配置（测试/已有环境）
    python runtime/bootstrap.py --exact          # 用 requirements.lock.txt
    python runtime/bootstrap.py --force          # 重建 .venv
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
CONFIG = ROOT / "config" / "runtime.local.json"


def venv_python(root=None):
    """项目 venv 里的解释器路径（按平台）。"""
    root = Path(root or ROOT)
    if os.name == "nt":
        return root / ".venv" / "Scripts" / "python.exe"
    return root / ".venv" / "bin" / "python"


def _say(msg=""):
    try:
        print(msg, flush=True)
    except Exception:                       # noqa: BLE001
        pass


def _run(cmd):
    _say("+ " + " ".join(str(x) for x in cmd))
    subprocess.run([str(x) for x in cmd], cwd=str(ROOT), check=True)


def _has_uv():
    return shutil.which("uv") is not None


def _base_python():
    """优先 Python 3.11（lock 的认证版本）；没有就交回当前解释器并提示。"""
    if sys.version_info[:2] == (3, 11):
        return Path(sys.executable)
    # Windows 的 py launcher / POSIX 的 python3.11 都试一下。
    candidates = []
    if os.name == "nt" and shutil.which("py"):
        candidates.append(["py", "-3.11", "-c", "import sys; print(sys.executable)"])
    for name in ("python3.11", "python3"):
        if shutil.which(name):
            candidates.append([name, "-c", "import sys; print(sys.executable)"])
    for cmd in candidates:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=30)
            if out.returncode == 0 and out.stdout.strip():
                return Path(out.stdout.strip().splitlines()[-1])
        except (OSError, subprocess.SubprocessError):
            continue
    _say("⚠ 没找到 Python 3.11；用当前解释器建 venv。doctor 会按 environment.lock 报版本不符。")
    return Path(sys.executable)


def create_venv(root=None, force=False):
    """创建 `.venv`；有 uv 就让它下载 3.11，否则用当前解释器。"""
    root = Path(root or ROOT)
    py = venv_python(root)
    if py.is_file() and not force:
        return py
    if force and (root / ".venv").exists():
        shutil.rmtree(root / ".venv")
    if _has_uv():
        try:
            _run(["uv", "venv", str(root / ".venv"), "--python", "3.11"])
            if py.is_file():
                return py
        except subprocess.CalledProcessError:
            _say("⚠ uv 建 3.11 venv 失败，退回当前解释器。")
    _run([str(_base_python()), "-m", "venv", str(root / ".venv")])
    return py


def install(py, root=None, exact=False):
    root = Path(root or ROOT)
    req = root / ("requirements.lock.txt" if exact else "requirements.txt")
    if not req.is_file():
        raise FileNotFoundError(req)
    if _has_uv():
        _run(["uv", "pip", "install", "--python", str(py), "-r", str(req)])
    else:
        _run([str(py), "-m", "pip", "install", "-r", str(req)])


def write_runtime_config(py, root=None, tool_dirs=None):
    """写 `config/runtime.local.json`，保留已有 tool_directories（除非显式给）。"""
    root = Path(root or ROOT)
    cfg_path = root / "config" / "runtime.local.json"
    cfg = {}
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            cfg = {}
    cfg["python"] = str(Path(py))
    if tool_dirs is not None:
        cfg["tool_directories"] = [str(x) for x in tool_dirs]
    else:
        cfg.setdefault("tool_directories", [])
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    return cfg_path


def main(argv=None):
    ap = argparse.ArgumentParser(description="首次运行：建 venv、装依赖、写 runtime.local.json")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--python", default="", help="直接指定解释器（跳过建 venv）")
    ap.add_argument("--skip-install", action="store_true", help="只写配置，不装包")
    ap.add_argument("--exact", action="store_true", help="用 requirements.lock.txt")
    ap.add_argument("--force", action="store_true", help="重建 .venv")
    ap.add_argument("--tools", nargs="*", default=None,
                    help="xelatex/pandoc/drawio 所在目录；不填保留已有配置")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        # runtime.local.json is machine-local and is read from any working
        # directory; store an absolute interpreter path even if the user typed
        # a relative one.
        py = Path(a.python).resolve() if a.python else venv_python(root)
        if not py.is_file():
            py = create_venv(root, force=a.force)
        if not a.skip_install:
            install(py, root, exact=a.exact)
        cfg = write_runtime_config(py, root, a.tools)
        _say(f"✓ 项目解释器：{py}")
        _say(f"✓ 已写配置：{cfg}")
        _say("下一步：双击 run.bat；或 `run.ps1 runtime/doctor.py` 检查外部工具/字体。")
        return 0
    except Exception as exc:                # noqa: BLE001
        _say(f"✗ 初始化失败：{type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:                       # noqa: BLE001
        pass
    raise SystemExit(main())
