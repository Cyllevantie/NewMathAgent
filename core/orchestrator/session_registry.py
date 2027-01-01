"""Persistent per-workspace session registry tracking agent_id -> session_id and context usage."""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Any, Iterable

from core.contracts.schemas import SessionRecord, SessionRegistryData, utc_now_iso
from core.contracts.state_io import load_validated_json, save_validated_json
from core.runner.zcode_runner import clone_session_home
from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json
from lib.utils.safe_walk import windows_long_path


class SessionRegistry:
    """Manages .workspace/session_registry.json and home directory mapping for warm --resume."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws
        self._home_map_path = ws.tmp_dir / "session_homes.json"
        self._checkpoints_index_path = ws.tmp_dir / "turn_checkpoints.json"

    def load(self) -> SessionRegistryData:
        """Load session registry from disk, failing closed when the file is corrupt."""
        return load_validated_json(
            self.ws.session_registry_json,
            SessionRegistryData,
            default_factory=SessionRegistryData,
        )

    def save(self, data: SessionRegistryData) -> Path:
        """Atomically persist .workspace/session_registry.json."""
        return save_validated_json(self.ws.session_registry_json, data)

    def upsert(
        self,
        *,
        agent_id: str,
        session_id: str,
        unit: str,
        role: str = "primary",
        target_artifact: str = "",
        status: str = "idle",
        context_used: int = 0,
        hard_threshold: int = 450_000,
        home_dir: Path | None = None,
    ) -> SessionRecord:
        """Register or update one agent session record and its isolated ZCode home directory."""
        with workspace_lock_for(self.ws.root):
            data = self.load()
            existing = data.sessions.get(agent_id)
            now = utc_now_iso()
            valid_status = status if status in ("running", "idle", "completed", "failed", "handed_off") else "idle"
            rec = SessionRecord(
                agent_id=agent_id,
                session_id=session_id,
                unit=unit,
                role=role,
                target_artifact=target_artifact or (existing.target_artifact if existing else ""),
                status=valid_status,  # type: ignore[arg-type]
                context_used=max(0, int(context_used)),
                hard_threshold=max(0, int(hard_threshold)),
                created_at=existing.created_at if existing else now,
                updated_at=now,
            )
            data.sessions[agent_id] = rec
            self.save(data)

            if home_dir is not None:
                self._save_home_dir(agent_id, home_dir)
            return rec

    def get(self, agent_id: str) -> SessionRecord | None:
        """Look up a SessionRecord by agent_id."""
        return self.load().sessions.get(agent_id)

    def find_by_artifact(self, artifact_path: str) -> SessionRecord | None:
        """Find the most recently updated agent session responsible for a given artifact."""
        wanted = artifact_path.strip().replace("\\", "/")
        matches = [
            rec
            for rec in self.load().sessions.values()
            if rec.target_artifact and rec.target_artifact.replace("\\", "/") == wanted
        ]
        if not matches:
            return None
        matches.sort(key=lambda r: r.updated_at, reverse=True)
        return matches[0]

    def get_home_dir(self, agent_id: str) -> Path | None:
        """Return the materialized isolated ZCode home directory recorded for an agent."""
        mapping = self._load_home_map()
        raw = mapping.get(agent_id)
        return Path(raw) if raw else None

    def _load_home_map(self) -> dict[str, str]:
        if not self._home_map_path.is_file():
            return {}
        try:
            raw: Any = json.loads(self._home_map_path.read_text(encoding="utf-8-sig"))
            return {str(k): str(v) for k, v in raw.items()} if isinstance(raw, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_home_dir(self, agent_id: str, home_dir: Path) -> None:
        mapping = self._load_home_map()
        mapping[agent_id] = str(home_dir.resolve())
        atomic_write_json(self._home_map_path, mapping)

    def find_latest_idle_unit_session(self, unit: str) -> tuple[SessionRecord, Path] | None:
        """Return the most recent quiescent (idle/completed) primary session and existing home_dir for a unit."""
        target_unit = unit.upper()
        data = self.load()
        candidates = [
            rec
            for rec in data.sessions.values()
            if rec.unit.upper() == target_unit
            and rec.role in ("primary", f"{target_unit}:primary")
            and rec.status in ("idle", "completed")
            and rec.session_id
        ]
        if not candidates:
            candidates = [
                rec
                for rec in data.sessions.values()
                if rec.unit.upper() == target_unit
                and rec.status in ("idle", "completed")
                and rec.session_id
            ]
        candidates.sort(key=lambda r: r.updated_at, reverse=True)
        for rec in candidates:
            home = self.get_home_dir(rec.agent_id)
            if home is not None and home.is_dir():
                return rec, home
        return None

    def _load_turn_checkpoints(self) -> dict[str, list[dict[str, Any]]]:
        if not self._checkpoints_index_path.is_file():
            return {}
        try:
            raw: Any = json.loads(self._checkpoints_index_path.read_text(encoding="utf-8-sig"))
            if isinstance(raw, dict):
                return {
                    str(k).upper(): [item for item in v if isinstance(item, dict)]
                    for k, v in raw.items()
                    if isinstance(v, list)
                }
        except (OSError, ValueError):
            pass
        return {}

    def _save_turn_checkpoints(self, index: dict[str, list[dict[str, Any]]]) -> None:
        atomic_write_json(self._checkpoints_index_path, index)

    def record_turn_checkpoint(
        self,
        *,
        unit: str,
        agent_id: str,
        session_id: str,
        source_home_dir: Path,
        max_keep: int = 2,
    ) -> dict[str, Any] | None:
        """Clone a quiescent unit home_dir as a safe turn checkpoint for lock-free mid-run forking."""
        src = Path(source_home_dir).resolve()
        if not session_id or not src.is_dir():
            return None
        ckpt_root = self.ws.turn_checkpoints_dir.resolve()
        if src == ckpt_root or src in ckpt_root.parents or ckpt_root in src.parents:
            return None
        unit_key = unit.upper()
        with workspace_lock_for(self.ws.root):
            index = self._load_turn_checkpoints()
            existing = index.get(unit_key, [])
            next_turn = (max((int(item.get("turn_index") or 0) for item in existing), default=0)) + 1
            ckpt_dir = self.ws.turn_checkpoints_dir / unit_key / f"turn_{next_turn:03d}_{uuid.uuid4().hex[:6]}"
            cloned = clone_session_home(src, ckpt_dir, unpublished=True)
            record = {
                "unit": unit_key,
                "agent_id": agent_id,
                "session_id": session_id,
                "home_dir": str(cloned),
                "turn_index": next_turn,
                "created_at": utc_now_iso(),
            }
            keep = max(1, max_keep)
            entries = [*existing, record]
            index[unit_key] = entries[-keep:]
            try:
                self._save_turn_checkpoints(index)
            except OSError:
                shutil.rmtree(windows_long_path(cloned), ignore_errors=True)
                raise
            # A failed index write must leave *all* prior checkpoints usable.
            for dropped in entries[:-keep]:
                old_dir = Path(str(dropped.get("home_dir") or ""))
                if (old_dir.is_dir() and old_dir.resolve().parent == ckpt_dir.parent.resolve()
                        and old_dir.name.startswith("turn_") and old_dir.resolve() != cloned):
                    shutil.rmtree(windows_long_path(old_dir), ignore_errors=True)
            return record

    def latest_turn_checkpoint(self, unit: str) -> dict[str, Any] | None:
        """Return the newest intact turn checkpoint metadata for a unit, or None if absent."""
        with workspace_lock_for(self.ws.root):
            entries = self._load_turn_checkpoints().get(unit.upper(), [])
            for entry in reversed(entries):
                home = Path(str(entry.get("home_dir") or ""))
                if entry.get("session_id") and home.is_dir():
                    return entry
            return None

    def prune_unregistered_homes(self, *, extra_keep: Iterable[Path] = ()) -> int:
        """Remove turn-local zcode_home/run_* dirs not bound to any surviving session."""
        with workspace_lock_for(self.ws.root):
            root = self.ws.zcode_home_dir
            if not root.is_dir():
                return 0
            keep = {Path(v).resolve() for v in self._load_home_map().values() if v}
            keep.update(Path(p).resolve() for p in extra_keep if p)
            removed = 0
            try:
                candidates = list(root.iterdir())
            except OSError:
                return 0
            for path in candidates:
                if not path.is_dir() or not path.name.startswith("run_"):
                    continue
                try:
                    resolved = path.resolve()
                except OSError:
                    continue
                if resolved in keep or any(parent in resolved.parents for parent in keep):
                    continue
                shutil.rmtree(windows_long_path(path), ignore_errors=True)
                if not path.exists():
                    removed += 1
            return removed
