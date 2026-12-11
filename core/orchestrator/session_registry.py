"""Persistent per-workspace session registry tracking agent_id -> session_id and context usage."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from core.contracts.schemas import SessionRecord, SessionRegistryData, utc_now_iso
from core.workspace.paths import WorkspacePaths


class SessionRegistry:
    """Manages .workspace/session_registry.json and home directory mapping for warm --resume."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws
        self._home_map_path = ws.tmp_dir / "session_homes.json"

    def load(self) -> SessionRegistryData:
        """Load session registry from disk or return an empty registry."""
        if not self.ws.session_registry_json.is_file():
            return SessionRegistryData()
        try:
            return SessionRegistryData.model_validate_json(
                self.ws.session_registry_json.read_text(encoding="utf-8")
            )
        except ValueError:
            return SessionRegistryData()

    def save(self, data: SessionRegistryData) -> Path:
        """Atomically persist .workspace/session_registry.json."""
        target = self.ws.session_registry_json
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".json.tmp")
        tmp.write_bytes((data.model_dump_json(indent=2) + "\n").encode("utf-8"))
        os.replace(tmp, target)
        return target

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
            hard_threshold=max(16_000, int(hard_threshold)),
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
            raw: Any = json.loads(self._home_map_path.read_text(encoding="utf-8"))
            return {str(k): str(v) for k, v in raw.items()} if isinstance(raw, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_home_dir(self, agent_id: str, home_dir: Path) -> None:
        mapping = self._load_home_map()
        mapping[agent_id] = str(home_dir.resolve())
        self._home_map_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._home_map_path.with_suffix(".json.tmp")
        tmp.write_bytes((json.dumps(mapping, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.replace(tmp, self._home_map_path)
