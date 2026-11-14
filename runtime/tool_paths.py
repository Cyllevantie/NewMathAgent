# -*- coding: utf-8 -*-
"""Locate external tools whose installers do not put them on PATH.

Git for Windows installs `bash.exe` under `Git\\bin` or `Git\\usr\\bin`, while
its installer normally adds only `Git\\cmd` to the user PATH.  `doctor` and the
launcher therefore look in the standard install roots before giving up.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def _git_roots():
    roots = []
    for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        value = os.environ.get(key)
        if value:
            roots.append(Path(value))
    # The variables are absent in some services; keep the conventional defaults.
    roots.extend((Path(r"C:\Program Files"), Path(r"C:\Program Files (x86)")))
    seen, out = set(), []
    for root in roots:
        key = str(root).rstrip("\\/").lower()
        if key not in seen:
            seen.add(key)
            out.append(root)
    return out


def git_bash_candidates():
    """Yield the usual Git-for-Windows bash locations, most specific first."""
    for root in _git_roots():
        yield root / "Git" / "bin" / "bash.exe"
        yield root / "Git" / "usr" / "bin" / "bash.exe"
        yield root / "Programs" / "Git" / "bin" / "bash.exe"


def find_git_bash():
    """Return Git Bash, preferring the bash already on PATH.

    A custom Git install on PATH must not be overridden by a second copy in
    Program Files.  Only when PATH has no Git/MSYS bash do we probe the usual
    install roots; WSL's System32 bash is a last resort.
    """
    found = shutil.which("bash")
    if found:
        low = found.lower().replace("/", "\\")
        if os.name != "nt" or "git" in low or "usr\\bin" in low:
            return found
    if os.name == "nt":
        for path in git_bash_candidates():
            if path.is_file():
                return str(path)
    return found


def git_bash_directory():
    """Directory to prepend to PATH so `bash ...` works from PowerShell/cmd."""
    found = find_git_bash()
    return str(Path(found).resolve().parent) if found else ""
