"""Pre-write snapshot store in .workspace/versions/ with millisecond atomic undo."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from core.contracts.schemas import utc_now_iso
from core.workspace.paths import WorkspacePaths


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class SnapshotRecord:
    """Metadata describing one pre-patch version snapshot."""

    patch_id: str
    snapshot_dir: Path
    files: list[str]
    created_at: str
    label: str = ""


@dataclass(frozen=True)
class UndoResult:
    """Outcome of restoring a previously captured patch snapshot."""

    ok: bool
    patch_id: str
    restored_files: list[str] = field(default_factory=list)
    removed_new_files: list[str] = field(default_factory=list)
    message: str = ""


class VersionStore:
    """Captures pre-write file bytes into .workspace/versions/<patch_id>/ and restores on undo."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws

    def _safe_id(self, patch_id: str) -> str:
        cleaned = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in patch_id.strip())
        if not cleaned:
            raise ValueError("patch_id must be non-empty.")
        return cleaned

    def snapshot_dir(self, patch_id: str) -> Path:
        """Return the isolated snapshot directory for one patch_id."""
        safe = self._safe_id(patch_id)
        return self.ws.ensure_within_dir(self.ws.versions_dir / safe, self.ws.versions_dir)

    def create_snapshot(
        self,
        patch_id: str,
        work_rel_paths: Iterable[str],
        *,
        label: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> SnapshotRecord:
        """Capture exact bytes of all target work/ files prior to applying a localized patch."""
        snap_dir = self.snapshot_dir(patch_id)
        files_dir = snap_dir / "files"
        files_dir.mkdir(parents=True, exist_ok=True)

        entries: list[dict[str, Any]] = []
        recorded_paths: list[str] = []
        for raw_rel in sorted(set(str(p).strip() for p in work_rel_paths if str(p).strip())):
            no_frag = raw_rel.split("#", 1)[0].strip()
            cleaned = no_frag[len("work/") :] if no_frag.startswith("work/") else no_frag
            if not cleaned or cleaned in recorded_paths:
                continue
            target = self.ws.ensure_within_work(cleaned)
            recorded_paths.append(cleaned)
            if target.is_file():
                data = target.read_bytes()
                backup = self.ws.ensure_within_dir(files_dir / cleaned, files_dir)
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_bytes(data)
                entries.append(
                    {
                        "rel_path": cleaned,
                        "existed": True,
                        "sha256": _sha256_bytes(data),
                        "size_bytes": len(data),
                    }
                )
            else:
                entries.append({"rel_path": cleaned, "existed": False, "sha256": "", "size_bytes": 0})

        created_at = utc_now_iso()
        manifest = {
            "schema_version": 1,
            "patch_id": self._safe_id(patch_id),
            "label": label,
            "created_at": created_at,
            "undone_at": "",
            "metadata": dict(metadata or {}),
            "files": entries,
        }
        manifest_path = snap_dir / "manifest.json"
        tmp = manifest_path.with_suffix(".json.tmp")
        tmp.write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.replace(tmp, manifest_path)

        return SnapshotRecord(
            patch_id=manifest["patch_id"],
            snapshot_dir=snap_dir,
            files=recorded_paths,
            created_at=created_at,
            label=label,
        )

    def undo_patch(self, patch_id: str) -> UndoResult:
        """Atomically restore all files captured in a patch snapshot and delete newly added targets."""
        snap_dir = self.snapshot_dir(patch_id)
        manifest_path = snap_dir / "manifest.json"
        if not manifest_path.is_file():
            return UndoResult(ok=False, patch_id=patch_id, message=f"Snapshot not found: {patch_id}")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files_dir = snap_dir / "files"
        restored: list[str] = []
        removed: list[str] = []

        for item in manifest.get("files") or []:
            rel = str(item.get("rel_path") or "")
            if not rel:
                continue
            target = self.ws.ensure_within_work(rel)
            if item.get("existed"):
                backup = self.ws.ensure_within_dir(files_dir / rel, files_dir)
                if not backup.is_file():
                    return UndoResult(ok=False, patch_id=patch_id, message=f"Backup blob missing: {rel}")
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp = target.with_name(target.name + ".undo.tmp")
                tmp.write_bytes(backup.read_bytes())
                os.replace(tmp, target)
                restored.append(f"work/{rel}")
            else:
                if target.is_file():
                    target.unlink()
                    removed.append(f"work/{rel}")

        manifest["undone_at"] = utc_now_iso()
        tmp_m = manifest_path.with_suffix(".json.tmp")
        tmp_m.write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.replace(tmp_m, manifest_path)

        return UndoResult(
            ok=True,
            patch_id=manifest["patch_id"],
            restored_files=restored,
            removed_new_files=removed,
            message=f"Restored {len(restored)} file(s) and removed {len(removed)} new file(s).",
        )

    def list_snapshots(self) -> list[dict[str, Any]]:
        """List available patch snapshots ordered newest first."""
        if not self.ws.versions_dir.is_dir():
            return []
        records: list[dict[str, Any]] = []
        for sub in sorted(self.ws.versions_dir.iterdir()):
            manifest_path = sub / "manifest.json"
            if sub.is_dir() and manifest_path.is_file():
                try:
                    data = json.loads(manifest_path.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        records.append(data)
                except (OSError, ValueError):
                    continue
        records.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
        return records
