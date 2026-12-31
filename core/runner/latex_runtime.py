"""Shared XeLaTeX discovery and isolated Windows TeX Live font configuration."""

from __future__ import annotations

import hashlib
import os
import shutil
import string
from pathlib import Path
from xml.sax.saxutils import escape

from core.contracts.app_paths import AppPaths
from core.runner.runtime_config import load_runtime, manual_executable
from lib.utils.atomic_write import atomic_write_text

_COMMON_XELATEX_PATHS: tuple[str, ...] = (
    # macOS / Linux common paths
    "/Library/TeX/texbin/xelatex",
)


def _windows_drive_candidates() -> list[Path]:
    """Scan standard TeX Live / MiKTeX locations on all fixed Windows drives."""
    if os.name != "nt":
        return []
    roots: list[Path] = []
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    roots.append(Path(program_files) / "MiKTeX" / "miktex" / "bin" / "x64" / "xelatex.exe")
    try:
        import ctypes

        drive_type = ctypes.windll.kernel32.GetDriveTypeW
        for letter in string.ascii_uppercase:
            root = Path(f"{letter}:\\")
            if drive_type(str(root)) != 3:  # DRIVE_FIXED
                continue
            for year in ("2026", "2025", "2024"):
                roots.append(root / "texlive" / year / "bin" / "windows" / "xelatex.exe")
            roots.append(root / "texlive" / "bin" / "windows" / "xelatex.exe")
            roots.append(root / "MiKTeX" / "miktex" / "bin" / "x64" / "xelatex.exe")
    except (AttributeError, OSError):
        pass
    return roots


def _iter_candidate_xelatex_paths() -> list[Path]:
    """Build ordered candidate xelatex paths including user-local MiKTeX and TinyTeX installs."""
    cands: list[Path] = _windows_drive_candidates() + [Path(p) for p in _COMMON_XELATEX_PATHS]
    local_app = os.environ.get("LOCALAPPDATA", "").strip()
    roaming_app = os.environ.get("APPDATA", "").strip()
    home = Path.home()
    if local_app:
        cands.extend(
            [
                Path(local_app) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64" / "xelatex.exe",
                Path(local_app) / "MiKTeX" / "miktex" / "bin" / "x64" / "xelatex.exe",
                Path(local_app) / "TinyTeX" / "bin" / "windows" / "xelatex.exe",
            ]
        )
    if roaming_app:
        cands.extend(
            [
                Path(roaming_app) / "TinyTeX" / "bin" / "windows" / "xelatex.exe",
                Path(roaming_app) / "TinyTeX" / "bin" / "win32" / "xelatex.exe",
            ]
        )
    cands.extend(
        [
            home / ".TinyTeX" / "bin" / "windows" / "xelatex.exe",
            home / "Library" / "TinyTeX" / "bin" / "universal-darwin" / "xelatex",
            home / ".TinyTeX" / "bin" / "x86_64-linux" / "xelatex",
            home / ".TinyTeX" / "bin" / "aarch64-linux" / "xelatex",
        ]
    )
    return cands


def find_xelatex(paths: AppPaths | None = None) -> str | None:
    """Locate an installed xelatex binary on PATH, TeX Live, MiKTeX, or TinyTeX install locations."""
    configured = load_runtime(paths).xelatex
    if configured:
        try:
            return manual_executable("xelatex", configured)
        except (ValueError, OSError):
            return None
    found = shutil.which("xelatex")
    if found:
        return found
    for cand in _iter_candidate_xelatex_paths():
        if cand.is_file():
            return str(cand)
    return None



def _windows_texlive_fonts(
    executable: str, env: dict[str, str], cache_root: Path,
) -> None:
    install = Path(executable).resolve().parent.parent.parent
    texmf = install / "texmf-dist"
    if not texmf.is_dir():
        return

    texmf_var = Path(env.get("TEXMFVAR") or install / "texmf-var")
    repair_cache = not env.get("TEXMFVAR") and not (texmf_var / "fonts" / "cache").is_dir()
    configured_fonts = env.get("FONTCONFIG_FILE") or env.get("FONTCONFIG_PATH")
    repair_config = not configured_fonts and (
        repair_cache or not (texmf_var / "fonts" / "conf" / "fonts.conf").is_file()
    )
    if not repair_cache and not repair_config:
        return

    install_key = hashlib.sha256(os.path.normcase(str(install)).encode("utf-8")).hexdigest()[:12]
    runtime_dir = cache_root.resolve() / install_key
    private_var = runtime_dir / "texmf-var"
    font_cache = private_var / "fonts" / "cache"
    font_cache.mkdir(parents=True, exist_ok=True)
    if repair_cache:
        env["TEXMFVAR"] = private_var.as_posix()
    if not repair_config:
        return

    windows = Path(env.get("WINDIR") or env.get("SystemRoot") or r"C:\Windows")
    font_dirs = [windows / "Fonts", texmf / "fonts" / "opentype", texmf / "fonts" / "truetype"]
    if env.get("LOCALAPPDATA"):
        font_dirs.append(Path(env["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts")

    entries = [f"  <dir>{escape(path.as_posix())}</dir>" for path in font_dirs if path.is_dir()]
    entries.append(f"  <cachedir>{escape(font_cache.as_posix())}</cachedir>")
    xml = '<?xml version="1.0"?>\n<fontconfig>\n' + "\n".join(entries) + "\n</fontconfig>\n"
    config = runtime_dir / "fonts.conf"
    if not config.is_file() or config.read_text(encoding="utf-8") != xml:
        atomic_write_text(config, xml)
    env["FONTCONFIG_FILE"] = config.as_posix()


def xelatex_environment(executable: str, *, cache_root: Path | None = None) -> dict[str, str]:
    """Build the compiler's environment without changing installation files or process globals."""
    env = dict(os.environ)
    if os.name == "nt":
        _windows_texlive_fonts(executable, env, cache_root or AppPaths.default().logs_dir / "xelatex")
    env.update({"openin_any": "p", "openout_any": "p", "shell_escape": "f"})
    return env


def xelatex_command(executable: str, source: str) -> list[str]:
    return [executable, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", source]


def xelatex_failure(stdout: str, stderr: str, returncode: int) -> str:
    """Prefer the actual TeX error or engine stderr over routine package load messages."""
    messages = [line.strip() for line in stdout.splitlines() if line.lstrip().startswith(("! ", "xdvipdfmx:fatal"))]
    messages.extend(line.strip() for line in stderr.splitlines() if line.strip())
    if not messages:
        messages = [line.strip() for line in stdout.splitlines() if line.strip()][-3:]
    detail = " | ".join(dict.fromkeys(messages))
    return detail[:520] or f"XeLaTeX exit code {returncode}"
