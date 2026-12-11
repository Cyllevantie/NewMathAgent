"""Environment diagnostics CLI and API probe for NewMathAgent V2 runtime dependencies."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from core.contracts.app_paths import AppPaths
from core.figures.html_export import find_headless_browser, has_local_katex
from core.runner.zcode_runner import detect_zcode_runtime

_REQUIRED_PACKAGES = (
    "fastapi",
    "uvicorn",
    "httpx",
    "pydantic",
    "pymupdf",
    "matplotlib",
    "numpy",
    "sympy",
    "PIL",
    "mcp",
)


def _check_command_version(cmd: list[str], timeout_s: float = 6.0) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s)
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0].strip() if out else ""
    except Exception:
        return ""


def _has_env_key(env_path: Path, key: str) -> bool:
    if os.environ.get(key, "").strip():
        return True
    if not env_path.is_file():
        return False
    try:
        for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            if k.strip() == key and v.strip().strip('"').strip("'"):
                return True
    except OSError:
        return False
    return False


def run_doctor(app_paths: AppPaths | None = None) -> dict[str, Any]:
    """Run non-destructive environment checks and return structured status items with fix hints."""
    paths = app_paths or AppPaths.default()
    checks: list[dict[str, Any]] = []

    py_ok = sys.version_info >= (3, 10)
    checks.append(
        {
            "id": "python",
            "label": "Python 解释器",
            "status": "ok" if py_ok else "fail",
            "detail": f"{sys.version.split()[0]} ({sys.executable})",
            "hint": "" if py_ok else "需要 Python 3.10 或更高版本。",
        }
    )

    missing_pkgs = []
    for pkg in _REQUIRED_PACKAGES:
        try:
            importlib.import_module(pkg)
        except Exception:
            missing_pkgs.append(pkg)
    checks.append(
        {
            "id": "python_packages",
            "label": "核心 Python 依赖包",
            "status": "ok" if not missing_pkgs else "fail",
            "detail": "全部已安装" if not missing_pkgs else f"缺失: {', '.join(missing_pkgs)}",
            "hint": "" if not missing_pkgs else "在项目环境中安装 requirements.txt 所列依赖。",
        }
    )

    node_bin = shutil.which("node") or shutil.which("node.exe")
    node_ver = _check_command_version([node_bin, "--version"]) if node_bin else ""
    checks.append(
        {
            "id": "node",
            "label": "Node.js 运行时",
            "status": "ok" if node_bin else "fail",
            "detail": f"{node_ver} ({node_bin})" if node_bin else "未找到 node 可执行文件",
            "hint": "" if node_bin else "请安装 Node.js 20+ 并确保 node 在 PATH 中。",
        }
    )

    try:
        det = detect_zcode_runtime(paths)
        z_status = "ok" if det.engine_mode == "custom" else "warn"
        z_detail = f"mode={det.engine_mode}, source={det.source}"
        z_hint = "" if det.engine_mode == "custom" else "未检测到定制 zcode-nma.cjs，将回退到标准运行模式。"
    except FileNotFoundError as exc:
        z_status = "fail"
        z_detail = str(exc)
        z_hint = "请确认 runtime/zcode-custom/zcode-nma.cjs 存在或运行构建脚本重新生成。"
    checks.append({"id": "zcode_runtime", "label": "内置 ZCode 引擎", "status": z_status, "detail": z_detail, "hint": z_hint})

    browser = find_headless_browser()
    checks.append(
        {
            "id": "headless_browser",
            "label": "无头浏览器 (Chrome/Edge)",
            "status": "ok" if browser else "warn",
            "detail": browser or "未检测到 Chrome 或 Edge",
            "hint": "" if browser else "HTML+KaTeX 矢量流程图导出需要 Chrome 或 Edge。",
        }
    )

    katex_ok = has_local_katex()
    checks.append(
        {
            "id": "katex_offline",
            "label": "离线 KaTeX 数学排版资源",
            "status": "ok" if katex_ok else "warn",
            "detail": "已就绪 (core/figures/html_templates/katex/)" if katex_ok else "未找到离线 KaTeX 资源",
            "hint": "" if katex_ok else "缺少离线 KaTeX 静态资源，HTML 流程图公式将无法离线排版。",
        }
    )

    xelatex = shutil.which("xelatex") or shutil.which("xelatex.exe")
    xe_ver = _check_command_version([xelatex, "--version"]) if xelatex else ""
    checks.append(
        {
            "id": "xelatex",
            "label": "XeLaTeX 编译器",
            "status": "ok" if xelatex else "warn",
            "detail": f"{xe_ver} ({xelatex})" if xelatex else "未找到 xelatex",
            "hint": "" if xelatex else "请安装 TeX Live 并将其 bin 目录加入 PATH。",
        }
    )

    web_ok = (paths.web_dist_dir / "index.html").is_file()
    checks.append(
        {
            "id": "web_dist",
            "label": "前端静态产物 (web/dist)",
            "status": "ok" if web_ok else "warn",
            "detail": str(paths.web_dist_dir / "index.html") if web_ok else "未构建 web/dist/index.html",
            "hint": "" if web_ok else "请执行 pnpm --dir web run build 生成前端静态文件。",
        }
    )

    has_key = _has_env_key(paths.env_file, "ZCODE_API_KEY")
    has_profile = paths.model_profile_file.is_file()
    checks.append(
        {
            "id": "model_config",
            "label": "模型配置与 API Key",
            "status": "ok" if (has_key and has_profile) else "warn",
            "detail": f"model_profile={'已配置' if has_profile else '默认模板'}, ZCODE_API_KEY={'已配置' if has_key else '未配置'}",
            "hint": "" if (has_key and has_profile) else "启动面板后请在「设置」页填入 API 地址与 Key 并保存。",
        }
    )

    overall = "fail" if any(c["status"] == "fail" for c in checks) else ("warn" if any(c["status"] == "warn" for c in checks) else "ok")
    return {
        "ok": overall != "fail",
        "overall": overall,
        "app_root": str(paths.root),
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="NewMathAgent 环境健康检查")
    ap.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    args = ap.parse_args(argv)
    report = run_doctor()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        icons = {"ok": "[OK]  ", "warn": "[WARN]", "fail": "[FAIL]"}
        print(f"NewMathAgent 环境自检 (根目录: {report['app_root']})")
        for row in report["checks"]:
            print(f"  {icons[row['status']]} {row['label']}: {row['detail']}")
            if row["hint"]:
                print(f"         -> {row['hint']}")
        print(f"总体状态: {report['overall'].upper()}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
