"""Machine-local executable choices. Never change the parent process PATH or Python."""
from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from core.contracts.app_paths import AppPaths


class RuntimeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_max_length=1024)
    python: str = ""
    node: str = ""
    xelatex: str = ""
    browser: str = ""
    matlab: str = ""
    matlab_mcp: str = ""
    matlab_enabled: bool = False

    @field_validator("python", "node", "xelatex", "browser", "matlab", "matlab_mcp")
    @classmethod
    def local_paths(cls, value: str) -> str:
        value = value.strip().strip('"')
        if value and (value.startswith(("\\\\", "//")) or not Path(value).is_absolute()
                      or any(ord(c) < 32 for c in value) or '"' in value):
            raise ValueError("请填写本机绝对路径，留空可自动检测。")
        return value


def config_file(paths: AppPaths | None = None) -> Path:
    return (paths or AppPaths.default()).config_dir / "runtime_settings.json"


def load_runtime(paths: AppPaths | None = None, *, strict: bool = False) -> RuntimeConfig:
    try:
        return RuntimeConfig.model_validate_json(config_file(paths).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return RuntimeConfig()
    except (ValidationError, OSError, UnicodeError) as exc:
        if strict:
            raise ValueError("无法读取 config/runtime_settings.json，请检查文件内容或权限。") from exc
        # A broken optional override must not prevent startup or activate an external server.
        return RuntimeConfig()


_SUFFIX = ".exe" if os.name == "nt" else ""
_NAMES = {
    "python": ("python", "python3"),
    "node": ("node",),
    "xelatex": ("xelatex",),
    "browser": ("chrome", "msedge", "google-chrome", "google-chrome-stable", "chromium",
                "chromium-browser", "Google Chrome", "Microsoft Edge", "Chromium"),
    "matlab": ("matlab",),
    "matlab_mcp": ("matlab-mcp-server", "matlab-mcp-server-windows-x64", "matlab-mcp-server-linux-x64",
                   "matlab-mcp-server-macos-arm64", "matlab-mcp-server-macos-x64"),
}
TOOL_KEYS = tuple(_NAMES)


def manual_executable(key: str, value: str) -> str:
    """Accept a local executable or its installation folder, never a shell command."""
    if not value:
        return ""
    path = Path(value)
    names = [name + _SUFFIX for name in _NAMES[key]]
    if path.is_dir():
        folders = [path, path / "bin", path / "Scripts", path / "Contents" / "MacOS"]
        if key == "xelatex":
            folders.extend([path / "bin" / "windows", path / "miktex" / "bin" / "x64"])
        candidates = (d / name for d in folders for name in names)
    else:
        candidates = iter([path])
    for item in candidates:
        valid = item.name.lower() in {n.lower() for n in names}
        if key == "python":
            valid = bool(re.fullmatch(r"python(?:3(?:\.\d+)?)?" + re.escape(_SUFFIX), item.name.lower()))
        if not valid or not item.is_file() or not os.access(item, os.X_OK):
            continue
        # Keep the virtualenv/TeX symlink name. Resolving it can change interpreter behaviour.
        if item.resolve().as_posix().startswith("//"):
            continue
        if key == "matlab":
            root = item.resolve().parent.parent
            if not (root / "VersionInfo.xml").is_file() or item.resolve().parent.name.lower() != "bin":
                continue
            return str(item.resolve())
        return str(item)
    raise ValueError(f"{_NAMES[key][0]} 路径无效，请填写本机安装目录或对应可执行文件。")


def runtime_python(paths: AppPaths | None = None) -> str:
    return manual_executable("python", load_runtime(paths).python) or sys.executable


def runtime_node(paths: AppPaths | None = None) -> str | None:
    return manual_executable("node", load_runtime(paths).node) or shutil.which("node.exe") or shutil.which("node")


def _matlab_locations():
    for key in ("MATLAB_ROOT", "MATLABROOT", "MATLAB_HOME"):
        if os.environ.get(key):
            yield Path(os.environ[key])
    found = shutil.which("matlab")
    if found:
        yield Path(found).resolve()
    if os.name == "nt":
        import winreg
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\MathWorks\MATLAB") as key:
                    for index in reversed(range(winreg.QueryInfoKey(key)[0])):
                        with winreg.OpenKey(key, winreg.EnumKey(key, index)) as version:
                            yield Path(winreg.QueryValueEx(version, "MATLABROOT")[0])
            except OSError:
                pass
        for drive in ("C:", "D:", "E:"):
            for folder in ("Program Files/MATLAB", "MATLAB"):
                base = Path(drive + "/") / folder
                yield base
                yield from sorted(base.glob("R20??[ab]"), reverse=True)
    else:
        for folder in ("/Applications/MATLAB_R20??[ab].app", "/usr/local/MATLAB/R20??[ab]",
                       "/opt/MATLAB/R20??[ab]", "~/MATLAB/R20??[ab]"):
            path = Path(folder).expanduser()
            yield from sorted(path.parent.glob(path.name), reverse=True)


def matlab_install(config: RuntimeConfig) -> tuple[str, str]:
    """Return bin/matlab and release metadata without starting MATLAB or checking out a licence."""
    candidates = [Path(config.matlab)] if config.matlab else _matlab_locations()
    for candidate in candidates:
        try:
            exe = manual_executable("matlab", str(candidate))
            with (Path(exe).parent.parent / "VersionInfo.xml").open("rb") as stream:
                info = stream.read(16384)
            match = re.search(rb"<release>\s*(R20\d\d[ab])\s*</release>", info)
            if match:
                return exe, match[1].decode("ascii")
        except (ValueError, OSError):
            continue
    return "", ""
