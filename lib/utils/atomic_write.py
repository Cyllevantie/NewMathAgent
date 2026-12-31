"""Atomic file publication helpers with unique temp files, fsync, and bounded Windows lock retries."""

from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

_WINDOWS_RETRY_DELAYS = (0.02, 0.05, 0.1, 0.0)


def replace_with_retry(temp: Path, target: Path) -> None:
    """Replace target with temp, retrying briefly on transient Windows sharing violations."""
    for delay in _WINDOWS_RETRY_DELAYS:
        try:
            temp.replace(target)
            return
        except PermissionError as exc:
            if not delay or getattr(exc, "winerror", None) not in (5, 32, 33):
                raise
            time.sleep(delay)


def atomic_write_bytes(
    path: Path,
    raw: bytes,
    *,
    fsync: bool = True,
    mode: int | None = None,
) -> Path:
    """Atomically write raw bytes to path via a unique sibling temp file and fsync."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the sibling name short so staged workspace paths stay within Win32 limits.
    temp = path.with_name(f".{uuid.uuid4().hex[:12]}.tmp")
    try:
        with temp.open("wb") as fh:
            fh.write(raw)
            fh.flush()
            if fsync:
                try:
                    os.fsync(fh.fileno())
                except OSError:
                    pass
        if mode is not None:
            try:
                os.chmod(temp, mode)
            except OSError:
                pass
        replace_with_retry(temp, path)
        return path
    finally:
        temp.unlink(missing_ok=True)


def atomic_write_text(
    path: Path,
    text: str,
    *,
    encoding: str = "utf-8",
    fsync: bool = True,
    mode: int | None = None,
) -> Path:
    """Atomically write UTF-8 text using exact byte encoding without CRLF translation."""
    return atomic_write_bytes(path, text.encode(encoding), fsync=fsync, mode=mode)


def atomic_write_json(
    path: Path,
    payload: Any,
    *,
    indent: int = 2,
    ensure_ascii: bool = False,
    trailing_newline: bool = True,
    fsync: bool = True,
    mode: int | None = None,
) -> Path:
    """Atomically serialize a JSON payload with UTF-8 encoding and fsync."""
    serialized = json.dumps(payload, ensure_ascii=ensure_ascii, indent=indent)
    if trailing_newline:
        serialized += "\n"
    return atomic_write_text(path, serialized, fsync=fsync, mode=mode)


def atomic_copy_file(src: Path, dst: Path, *, fsync: bool = True) -> Path:
    """Copy src into dst atomically via a unique sibling temp file."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    temp = dst.with_name(f".{dst.name}.{uuid.uuid4().hex[:12]}.tmp")
    try:
        shutil.copy2(src, temp)
        if fsync:
            try:
                with temp.open("rb+") as fh:
                    os.fsync(fh.fileno())
            except OSError:
                pass
        replace_with_retry(temp, dst)
        return dst
    finally:
        temp.unlink(missing_ok=True)
