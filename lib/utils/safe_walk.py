"""Safe recursive filesystem traversal that never follows symlinks or Windows directory junctions."""

from __future__ import annotations

import os
import stat
from collections.abc import Iterator
from pathlib import Path


def windows_long_path(path: Path | str) -> str:
    """Use extended-length absolute paths for deep Windows copies and cleanup."""
    if os.name != "nt":
        return str(path)
    absolute = os.path.abspath(path)
    if absolute.startswith("\\\\?\\"):
        return absolute
    if absolute.startswith("\\\\"):
        return "\\\\?\\UNC\\" + absolute[2:]
    return "\\\\?\\" + absolute


def is_reparse_point(path: Path | str) -> bool:
    """Return True if path is a symlink or Windows directory junction (or unreadable)."""
    try:
        st = os.lstat(str(path))
    except OSError:
        return True
    attr = getattr(st, "st_file_attributes", 0)
    if attr & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        return True
    return stat.S_ISLNK(st.st_mode)


def walk_files(
    src: Path | str,
    *,
    skip_names: tuple[str, ...] = ("__pycache__",),
) -> Iterator[tuple[Path, str]]:
    """Yield ``(path, posix_rel_path)`` under ``src`` without following symlinks or junctions."""
    root = Path(src)
    if is_reparse_point(root):
        return
    stack = [root]
    while stack:
        cur = stack.pop()
        try:
            entries = sorted(cur.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for entry in entries:
            if entry.name in skip_names:
                continue
            if is_reparse_point(entry):
                continue
            if entry.is_dir():
                stack.append(entry)
            elif entry.is_file():
                yield entry, entry.relative_to(root).as_posix()
