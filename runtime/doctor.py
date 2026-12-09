"""Read-only dependency check; never install packages or launch models.

检查分三层：
  1. **项目解释器**：必须与 `config/runtime.local.json` 一致；用系统 python 跑本脚本
     会直接报 `python:config`，避免“doctor 全绿、阶段里的 python 却缺包”。
  2. **Python 包**：逐个实际 import，并对照 `requirements.lock.txt` 报版本差异。
  3. **外部工具 / 字体 / 项目技能注册**：按 `config/environment.lock.json` 检查；
     硬依赖缺失进 `missing`，可选依赖缺失进 `warnings`（相关阶段必须显式降级）。
"""
import importlib
import importlib.metadata
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK_REL = "config/environment.lock.json"
RUNTIME_CFG = ROOT / "config" / "runtime.local.json"

PACKAGES = {
    "numpy": "numpy", "scipy": "scipy", "pandas": "pandas", "matplotlib": "matplotlib",
    "sympy": "sympy", "sklearn": "scikit-learn", "openpyxl": "openpyxl", "pymupdf": "PyMuPDF",
    "PIL": "Pillow", "fastapi": "fastapi", "uvicorn": "uvicorn", "pydantic": "pydantic",
    "multipart": "python-multipart", "httpx": "httpx",
}

TOOL_ALIASES = {
    "drawio": ("drawio", "draw.io", "draw.io.exe"),
    "msedge": ("msedge", "chromium", "google-chrome", "chrome"),
}
EDGE_PATHS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)


def _load_lock():
    try:
        return json.loads((ROOT / LOCK_REL).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def _runtime_cfg():
    try:
        return json.loads(RUNTIME_CFG.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def _configured_python():
    return str((_runtime_cfg().get("python") or "")).strip()


def _tool_dirs():
    dirs = _runtime_cfg().get("tool_directories")
    return [str(d) for d in (dirs or []) if isinstance(d, str) and d.strip()]


def _which_tool(name, tool_dirs=None):
    """先 PATH，再 `config/runtime.local.json` 的 tool_directories，最后常见安装路径。"""
    if name == "bash":
        # Git for Windows usually puts only Git\cmd on PATH, not Git\bin where
        # bash.exe lives.  Do not report a hard dependency missing on a machine
        # that has Git Bash installed at the default location.
        try:
            from tool_paths import find_git_bash
        except ImportError:
            from runtime.tool_paths import find_git_bash
        found = find_git_bash()
        if found:
            return found
    names = TOOL_ALIASES.get(name, (name,))
    for candidate in names:
        found = shutil.which(candidate)
        if found:
            return found
    for d in (tool_dirs or []):
        base = Path(d)
        if not base.is_dir():
            continue
        for candidate in names:
            for p in (base / candidate, base / (candidate + ".exe")):
                if p.is_file():
                    return str(p)
    if name == "msedge":
        for p in EDGE_PATHS:
            if Path(p).is_file():
                return p
    return None


def _font_names():
    try:
        from matplotlib import font_manager
        return {f.name for f in font_manager.fontManager.ttflist}
    except Exception:                           # noqa: BLE001 —— matplotlib 缺了由 packages 报
        return set()


def _lock_versions():
    out = {}
    try:
        lines = (ROOT / "requirements.lock.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "==" not in line:
            continue
        name, version = line.split("==", 1)
        out[name.strip().lower()] = version.strip()
    return out


def _same_minor(a, b):
    def parts(v):
        try:
            return tuple(int(x) for x in v.split(".")[:2])
        except ValueError:
            return ()
    return bool(parts(a)) and parts(a) == parts(b)


def claude_status():
    """`claude` 可执行文件在不在 —— 与驱动**共用同一份实现**。

    为什么必须有这一项：驱动是在 **import 期**发现找不到 claude 就地退出的，而本脚本
      只看 Python 包与外部工具 ⇒ 查不出"doctor 全绿、驱动却起不来"这种组合。发现逻辑
      不在这里重写一遍，免得两处迟早漂移。
    """
    here = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(here / "lib" / "web"))
    try:
        from claude_bin import doctor_report
    except Exception as exc:                      # noqa: BLE001 —— 报出来即可，别让 doctor 自己崩
        return {"status": "UNKNOWN", "detail": f"读不到 lib/web/claude_bin.py：{exc}"}
    return doctor_report()


def kernel_status():
    """内核可执行文件在不在（zcode / claude 各自一条）。

    与驱动共用同一份实现：`lib/web/kernel/` 的 `available()`。**别在这里重写发现逻辑** ——
    两处迟早漂移，而漂移的表现是「doctor 全绿、驱动却起不来」。

    为什么两个都报：`FMA_KERNEL` 可切，`choose(allow_fallback=True)` 会在缺件时回退。
    只报当前那一个的话，回退发生后从 doctor 上完全看不出来。
    """
    here = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(here))
    try:
        from lib.web import kernel as kernel_mod
    except Exception as exc:                      # noqa: BLE001 —— 报出来即可，别让 doctor 自己崩
        return {"status": "UNKNOWN", "detail": f"读不到 lib/web/kernel/：{exc}", "kernels": {}}
    rows = kernel_mod.available()
    try:
        current = kernel_mod.kernel_name()
    except Exception:
        current = "?"
    ok_any = any(row.get("ok") for row in rows.values())
    return {"status": "OK" if ok_any else "MISSING", "current": current, "kernels": rows}


def _check_tools(missing, warnings, tool_dirs):
    lock = _load_lock()
    specs = lock.get("tools") or {}
    found = {}
    for name, spec in specs.items():
        if name == "claude":
            continue
        path = _which_tool(name, tool_dirs)
        found[name] = path
        required = bool(spec.get("required"))
        why = str(spec.get("why") or "")
        if not path and required:
            missing.append(name)
        elif not path:
            warnings.append(f"{name} 缺失：{why}")
    # 即使 lock 没写，也补齐这几个常见工具键：外部脚本按固定键读取，缺键会拿不到值。
    for name in ("xelatex", "pdftoppm", "pandoc", "drawio", "bash", "node", "msedge"):
        found.setdefault(name, _which_tool(name, tool_dirs))
    return found


def _check_fonts(missing, warnings):
    lock = _load_lock()
    spec = lock.get("fonts") or {}
    available = _font_names()
    result = {}
    for group in ("latex", "matplotlib"):
        names = [str(n) for n in (spec.get(group) or []) if str(n).strip()]
        rows = {n: (n in available) for n in names}
        result[group] = rows
        if not names:
            continue
        if group == "latex":
            for n, ok in rows.items():
                if not ok:
                    missing.append(f"font:{n}")
        elif not any(rows.values()):
            # 字体链里至少要有一个 CJK 字体；一个都没有时中文会静默变方框。
            missing.append("font:matplotlib-cjk")
        else:
            for n, ok in rows.items():
                if not ok:
                    warnings.append(f"字体 {n} 不在 matplotlib 字体链里；现有可用项："
                                    + "、".join(n for n, v in rows.items() if v))
    return result


def _check_python(missing, warnings):
    lock = _load_lock()
    info = lock.get("python") or {}
    version = f"{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}"
    if info:
        want = (int(info.get("major", 3)), int(info.get("minor", 11)))
        if tuple(sys.version_info[:2]) != want:
            missing.append(f"python:{want[0]}.{want[1]}")
            warnings.append(f"当前解释器 {version} 与 environment.lock 的 "
                            f"{want[0]}.{want[1]} 不一致；不要在未认证版本上跑整链。")
    want_path = _configured_python()
    matches = None
    if want_path:
        try:
            matches = Path(want_path).resolve() == Path(sys.executable).resolve()
        except OSError:
            matches = False
        if not matches:
            missing.append("python:config")
            warnings.append(f"当前解释器 {sys.executable} 不是 runtime.local.json 里的 "
                            f"{want_path}；阶段里的裸 `python` 也会落到别的环境。")
    else:
        warnings.append("config/runtime.local.json 没有 python；无法校验解释器身份。")
    return {"version": version, "configured": want_path or None, "matches_config": matches}


def _check_packages(missing, warnings):
    results = {}
    lock = _lock_versions()
    for module, package in PACKAGES.items():
        try:
            importlib.import_module(module)
            version = importlib.metadata.version(package)
            results[package] = {"status": "OK", "version": version}
            locked = lock.get(package.lower())
            if locked and version != locked:
                if _same_minor(version, locked):
                    warnings.append(f"{package} {version} != lock {locked}（补丁差异）")
                else:
                    warnings.append(f"{package} {version} != lock {locked}（主/次版本不一致）")
        except Exception as exc:
            results[package] = {"status": "MISSING_OR_BROKEN", "error": str(exc)}
            missing.append(package)
    return results


def _check_project_skills(warnings):
    try:
        sys.path.insert(0, str(ROOT / "runtime"))
        import sync_project_skills
        issues = sync_project_skills.sync(ROOT, write=False)
    except Exception as exc:                    # noqa: BLE001
        issues = [f"无法检查项目技能注册：{exc}"]
    if issues:
        warnings.append("项目技能未注册/漂移："
                        + "；".join(issues)[:600]
                        + "（跑 `python runtime/sync_project_skills.py --write`）")
    return {"status": "OK" if not issues else "WARN", "issues": issues}


def main():
    missing, warnings = [], []
    python_info = _check_python(missing, warnings)
    packages = _check_packages(missing, warnings)
    claude = claude_status()
    kernel = kernel_status()
    # 判据是「有一个内核能用」，不是「claude 能用」：内核已可切换（FMA_KERNEL=zcode|claude），
    #   把 claude 单独当硬依赖会让「只用 zcode」的机器永远红。
    if kernel.get("status") != "OK":
        # 与其余缺失项分开列：内核全缺 = **驱动根本起不来**，不是"某个功能用不了"。
        missing.append("kernel")
    elif claude.get("status") != "OK":
        warnings.append("claude 不可用（当前内核回退到 zcode 或已切走）；如需回退到 claude 内核请先修它")
    tool_dirs = _tool_dirs()
    tools = _check_tools(missing, warnings, tool_dirs)
    fonts = _check_fonts(missing, warnings)
    project_skills = _check_project_skills(warnings)
    print(json.dumps({
        "python": sys.executable,
        "python_info": python_info,
        "packages": packages,
        "missing": missing,
        "warnings": warnings,
        "claude": claude,
        "kernel": kernel,
        "external_tools": tools,
        "fonts": fonts,
        "project_skills": project_skills,
        "environment_lock": {"path": LOCK_REL if (ROOT / LOCK_REL).is_file() else None},
        "note": "required=true 缺失进 missing；可选工具/补丁差异进 warnings。"
                "DrawIO 缺失允许 matplotlib 兜底，但 DRAWIO_REPORT.md 必须记录 renderer。"
                "No installation performed.",
    }, ensure_ascii=True, indent=2))
    return bool(missing)


if __name__ == "__main__":
    raise SystemExit(main())
