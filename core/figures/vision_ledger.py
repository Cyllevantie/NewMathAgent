"""SHA256-keyed visual inspection ledger to avoid redundant vision model calls."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from core.contracts.schemas import utc_now_iso


def sha256_file(path: Path) -> str:
    """Compute hex SHA256 digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65_536), b""):
            h.update(chunk)
    return h.hexdigest()


class VisionLedger:
    """Persistent SHA256-indexed figure inspection cache stored in work/figures/vision_ledger.json."""

    def __init__(self, ledger_path: Path) -> None:
        self.path = ledger_path.resolve()

    def _load(self) -> dict[str, Any]:
        if not self.path.is_file():
            return {"schema_version": 1, "entries": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                return data
        except (OSError, ValueError):
            pass
        return {"schema_version": 1, "entries": {}}

    def _save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.replace(tmp, self.path)

    def lookup(self, digest: str) -> dict[str, Any] | None:
        """Return cached inspection result for an exact PNG/PDF SHA256 digest if present."""
        data = self._load()
        hit = data["entries"].get(digest)
        return dict(hit) if isinstance(hit, dict) else None

    def record(
        self,
        *,
        digest: str,
        fig_id: str,
        exit_code: int,
        issues: list[dict[str, Any]],
        reviewer: str = "mechanical+vision",
        vision_checked: bool = False,
    ) -> dict[str, Any]:
        """Store one figure inspection verdict keyed by SHA256 digest."""
        data = self._load()
        entry = {
            "fig_id": fig_id,
            "sha256": digest,
            "exit_code": int(exit_code),
            "issues": issues,
            "reviewer": reviewer,
            "vision_checked": bool(vision_checked),
            "updated_at": utc_now_iso(),
        }
        data["entries"][digest] = entry
        self._save(data)
        return entry
