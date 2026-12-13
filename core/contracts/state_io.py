"""Fail-closed JSON state loading with automatic .corrupt.<timestamp> quarantine backups."""

from __future__ import annotations

import hashlib
import logging
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, TypeVar

from pydantic import BaseModel

from lib.utils.atomic_write import atomic_write_bytes, atomic_write_json, atomic_write_text

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class CorruptStateFileError(ValueError):
    """Raised when an existing configuration or ledger file cannot be read or validated."""

    def __init__(
        self,
        path: Path,
        *,
        backup_path: Path | None = None,
        cause: Exception | None = None,
    ) -> None:
        self.path = path
        self.backup_path = backup_path
        self.cause = cause
        detail = f"关键状态文件已损坏，已阻止静默降级：{path.name}"
        if backup_path is not None:
            detail += f"（备份：{backup_path.name}）"
        super().__init__(detail)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def backup_corrupt_file(path: Path) -> Path | None:
    """Copy a corrupt file to `<name>.corrupt.<ts>` without deleting the original so retries fail closed."""
    if not path.is_file():
        return None
    try:
        current_hash = _sha256_file(path)
        for existing in sorted(path.parent.glob(f"{path.name}.corrupt.*"), reverse=True):
            if existing.is_file():
                try:
                    if _sha256_file(existing) == current_hash:
                        return existing
                except OSError:
                    continue
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        candidate = path.with_name(f"{path.name}.corrupt.{stamp}")
        if candidate.exists():
            candidate = path.with_name(f"{path.name}.corrupt.{stamp}.{uuid.uuid4().hex[:6]}")
        shutil.copy2(path, candidate)
        return candidate
    except OSError:
        return None


def load_validated_json(
    path: Path,
    model_cls: type[T],
    *,
    default_factory: Callable[[], T],
) -> T:
    """Load a Pydantic JSON state file, returning default only if absent and failing closed if corrupt."""
    if not path.is_file():
        return default_factory()
    try:
        raw_text = path.read_text(encoding="utf-8-sig")
        return model_cls.model_validate_json(raw_text)
    except (OSError, ValueError) as exc:
        backup = backup_corrupt_file(path)
        logger.exception("Corrupt state file %s (backup=%s)", path, backup)
        raise CorruptStateFileError(path, backup_path=backup, cause=exc) from exc


def save_validated_json(
    path: Path,
    model: BaseModel,
    *,
    by_alias: bool = False,
    indent: int = 2,
) -> Path:
    """Atomically persist a Pydantic model as UTF-8 JSON with fsync."""
    return atomic_write_text(path, model.model_dump_json(by_alias=by_alias, indent=indent) + "\n")


__all__ = [
    "CorruptStateFileError",
    "atomic_write_bytes",
    "atomic_write_json",
    "atomic_write_text",
    "backup_corrupt_file",
    "load_validated_json",
    "save_validated_json",
]
