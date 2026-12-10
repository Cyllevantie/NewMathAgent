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
import re
import shutil
import sys
from contextlib import contextmanager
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


@contextmanager
def _temporary_environment(values):
    """临时提供 doctor 从项目 `.env` 解析出的 CLI 配置，并恢复原环境。"""
    previous = {name: os.environ.get(name) for name in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def _kernel_dotenv_values(root=None, environ=None):
    root = Path(root or ROOT)
    env = os.environ if environ is None else environ
    values = {}
    for name in ("WEBDRIVER_ZCODE", "ZCODE_BIN"):
        direct = str(env.get(name) or "").strip()
        if direct:
            values[name] = direct
            continue
        dotenv_value, _ = _dotenv_value(name, root=root, environ={})
        if dotenv_value:
            values[name] = dotenv_value
    return values


def kernel_status(root=None, environ=None):
    """报告项目唯一的 ZCode CLI 是否可用。"""
    here = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(here))
    try:
        from lib.web import kernel as kernel_mod
    except Exception as exc:                      # noqa: BLE001 —— 报出来即可，别让 doctor 自己崩
        return {"status": "UNKNOWN", "available": False, "path": None,
                "detail": f"读不到 lib/web/kernel/：{exc}", "kernel": "zcode"}
    with _temporary_environment(_kernel_dotenv_values(root=root, environ=environ)):
        try:
            kernel = kernel_mod.ZCodeKernel()
            launcher = kernel.find_executable()
            resolver = getattr(kernel, "_resolve_launcher", None)
            argv = resolver() if callable(resolver) else None
            path = str(argv[-1] if argv and len(argv) > 1 else launcher) if launcher else None
            note = "" if launcher else "未找到 ZCode CLI；请在 .env 中设置 WEBDRIVER_ZCODE"
        except Exception as exc:
            launcher = None
            argv = None
            path = None
            note = f"ZCode CLI 探测失败：{type(exc).__name__}: {exc}"
    row = {"ok": bool(launcher), "exe": launcher, "path": path}
    if argv:
        row["launcher"] = [str(item) for item in argv]
    return {
        "status": "OK" if launcher else "MISSING",
        "available": bool(launcher),
        "path": path,
        "kernel": "zcode",
        "note": note,
        "kernels": {"zcode": row},
    }


def _dotenv_value(name, root=None, environ=None):
    """查找当前环境或项目 `.env` 中的一个非空值，不返回给报告调用方。"""
    env = os.environ if environ is None else environ
    value = str(env.get(name) or "").strip()
    if value:
        return value, "environment"

    dotenv = Path(root or ROOT) / ".env"
    try:
        lines = dotenv.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return "", None
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() != name:
            continue
        if value[:1].isspace() and value.lstrip().startswith("#"):
            value = ""
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        else:
            value = re.split(r"\s+#", value, 1)[0].strip()
        if value:
            return value, "dotenv"
    return "", None


def model_profile_status(root=None, environ=None):
    """报告 ZCode profile 的来源和凭据状态，永不返回凭据值。"""
    root = Path(root or ROOT)
    config_dir = root / "config"
    profile = None
    source = None
    parse_warnings = []
    for filename in ("model_profile.json", "model_profile.json.example"):
        path = config_dir / filename
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            parse_warnings.append(f"{filename} 无法读取：{type(exc).__name__}")
            continue
        if isinstance(data, dict):
            profile = data
            source = filename
            break
        parse_warnings.append(f"{filename} 顶层必须是 JSON 对象")

    if profile is None:
        return {
            "status": "MISSING",
            "source": None,
            "api_key_env": None,
            "api_key_present": False,
            "credential_source": None,
            "warnings": parse_warnings + ["没有可用的 model_profile.json 或 .example"],
        }

    provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
    env_key = str(provider.get("apiKeyEnv") or "").strip()
    model_id = str(profile.get("modelId") or "").strip().lower()
    base_url = str(provider.get("baseUrl") or "").strip().lower()
    api_key_present = False
    credential_source = None
    if env_key:
        key_value, credential_source = _dotenv_value(env_key, root=root, environ=environ)
        api_key_present = bool(key_value.strip())

    warnings = list(parse_warnings)
    if source == "model_profile.json.example":
        warnings.append("当前使用示例模型档案；请确认 provider 与 modelId 已按本机配置")
    if ("example.com" in base_url or "example.net" in base_url or "example.org" in base_url
            or base_url.endswith(".example") or base_url.endswith(".invalid")
            or model_id.startswith("example-") or "placeholder" in model_id):
        warnings.append("model_profile.json 中的 provider.baseUrl 或 modelId 仍是示例占位值")
    if profile.get("isolate", True) and not api_key_present:
        warnings.append("档案密钥环境变量未设置；ZCode 将尝试复用本机 provider 配置")

    return {
        "status": "WARN" if warnings else "OK",
        "source": source,
        "isolate": bool(profile.get("isolate", True)),
        "api_key_env": env_key or None,
        "api_key_present": api_key_present,
        "credential_source": credential_source,
        "warnings": warnings,
    }


def _check_tools(missing, warnings, tool_dirs, kernel=None):
    lock = _load_lock()
    specs = lock.get("tools") or {}
    found = {}
    for name, spec in specs.items():
        if name == "zcode":
            path = (kernel or {}).get("path") if (kernel or {}).get("status") == "OK" else None
        else:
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


def main():
    missing, warnings = [], []
    python_info = _check_python(missing, warnings)
    packages = _check_packages(missing, warnings)
    kernel = kernel_status()
    kernel_spec = (_load_lock().get("kernel") or {})
    if kernel_spec.get("required", True):
        policy = kernel_spec.get("policy")
        if policy != "zcode":
            missing.append("kernel")
            warnings.append(f"environment.lock.json 的 kernel policy 应为 'zcode'，实际为 {policy!r}")
    if kernel.get("note"):
        warnings.append(kernel["note"])
    tool_dirs = _tool_dirs()
    tools = _check_tools(missing, warnings, tool_dirs, kernel)
    if (kernel_spec.get("required", True) and kernel_spec.get("policy") == "zcode"
            and not kernel.get("available") and "zcode" not in missing):
        missing.append("kernel:zcode")
    fonts = _check_fonts(missing, warnings)
    profile = model_profile_status()
    warnings.extend(profile.get("warnings", []))
    print(json.dumps({
        "python": sys.executable,
        "python_info": python_info,
        "packages": packages,
        "missing": missing,
        "warnings": warnings,
        "kernel": kernel,
        "model_profile": profile,
        "external_tools": tools,
        "fonts": fonts,
        "environment_lock": {"path": LOCK_REL if (ROOT / LOCK_REL).is_file() else None},
        "note": "required=true 缺失进 missing；可选工具/补丁差异进 warnings。"
                "DrawIO 缺失允许 matplotlib 兜底，但 DRAWIO_REPORT.md 必须记录 renderer。"
                "API key values are never included. No installation performed.",
    }, ensure_ascii=True, indent=2))
    return bool(missing)


if __name__ == "__main__":
    raise SystemExit(main())
