"""Publish complete reports and checkpoints with a bounded retry on Windows file locks."""

import time
import uuid
from pathlib import Path


def atomic_write_bytes(path: Path, raw: bytes) -> None:
    """Preserve the previous file when a writer cannot replace it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(uuid.uuid4().hex[:16] + ".tmp")
    try:
        temp.write_bytes(raw)
        for delay in (0.02, 0.05, 0.1, 0):
            try:
                temp.replace(path)
                return
            except PermissionError as exc:
                if not delay or getattr(exc, "winerror", None) not in (5, 32, 33):
                    raise
                time.sleep(delay)
    finally:
        temp.unlink(missing_ok=True)
