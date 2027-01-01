"""Shared workspace-bounded path resolution, SHA-256 hashing, and atomic JSON/text IO helpers."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lib.utils.atomic_write import atomic_write_json


def path_in(root: Path | str, rel: str | Path) -> Path:
    """Resolve `rel` strictly inside `root`, rejecting path traversal escapes."""
    base = Path(root).resolve()
    target = (base / rel).resolve()
    if not target.is_relative_to(base):
        raise ValueError(f"Path escapes project: {rel}")
    return target


def sha(path: Path | str) -> str:
    """Compute hex SHA-256 digest of a file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_text(path: Path | str, *, encoding: str = "utf-8-sig", errors: str = "replace") -> str:
    """Read a text file with UTF-8 BOM support."""
    return Path(path).read_text(encoding=encoding, errors=errors)


def read_json(path: Path | str) -> Any:
    """Parse a JSON file using UTF-8 BOM-safe decoding."""
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path: Path | str, data: Any) -> None:
    """Replace one JSON file atomically, tolerating transient Windows file locks."""
    atomic_write_json(Path(path), data, indent=2, ensure_ascii=False, trailing_newline=False)
