"""Unified facade over .workspace/ JSON/JSONL state files with per-workspace locking and health summaries."""

from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from core.contracts.schemas import (
    DecisionsLedger,
    DepGraph,
    PinAnchors,
    ProjectMeta,
    SessionRegistryData,
    utc_now_iso,
)
from core.contracts.state_io import (
    CorruptStateFileError,
    atomic_write_json,
    atomic_write_text,
    load_validated_json,
    save_validated_json,
)
from core.orchestrator.ledger import UnitLedger, UnitLedgerData
from core.orchestrator.run_lock import RunLockStatus, inspect_run_lock
from core.workspace.paths import WorkspacePaths

_LOCKS_GUARD = threading.Lock()
_WORKSPACE_LOCKS: dict[Path, threading.RLock] = {}


def workspace_lock_for(root: Path) -> threading.RLock:
    """Return a process-wide re-entrant lock keyed by canonical workspace root path."""
    key = root.resolve()
    with _LOCKS_GUARD:
        lock = _WORKSPACE_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _WORKSPACE_LOCKS[key] = lock
        return lock


@dataclass(frozen=True)
class CorruptFileInfo:
    """Structured diagnostic descriptor for a quarantined corrupt state file."""

    file: str
    backup: str
    message: str

    @classmethod
    def from_error(cls, exc: CorruptStateFileError) -> CorruptFileInfo:
        return cls(
            file=exc.path.name,
            backup=exc.backup_path.name if exc.backup_path else "",
            message=str(exc),
        )

    def to_dict(self) -> dict[str, str]:
        return {"file": self.file, "backup": self.backup, "message": self.message}


@dataclass(frozen=True)
class WorkspaceHealth:
    """Aggregated integrity and lock status across a workspace's .workspace/ state files."""

    degraded: bool
    corrupt_files: list[CorruptFileInfo] = field(default_factory=list)
    lock_status: RunLockStatus | None = None
    running_units: list[str] = field(default_factory=list)
    paused_confirm_unit: str | None = None
    unreconciled_run: bool = False


class WorkspaceStore:
    """Thin coordinated facade over .workspace/ metadata, ledgers, chat history, and rolling memory."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws
        self._lock = workspace_lock_for(ws.root)
        self._ledger = UnitLedger(ws)

    @contextmanager
    def locked(self) -> Iterator[None]:
        """Acquire the per-workspace re-entrant lock for coordinated multi-file updates."""
        with self._lock:
            yield

    # ---- Structured JSON state files (fail-closed) ----

    def load_project(self) -> ProjectMeta:
        if not self.ws.project_json.is_file():
            raise FileNotFoundError(f"Workspace project metadata not found: {self.ws.project_json}")
        return load_validated_json(
            self.ws.project_json,
            ProjectMeta,
            default_factory=lambda: ProjectMeta(project_id=self.ws.root.name, name=self.ws.root.name, contest="cumcm"),
        )

    def save_project(self, meta: ProjectMeta) -> Path:
        with self._lock:
            return save_validated_json(self.ws.project_json, meta)

    def load_ledger(self) -> UnitLedgerData:
        return self._ledger.load()

    def save_ledger(self, data: UnitLedgerData) -> Path:
        with self._lock:
            return self._ledger.save(data)

    def running_units(self) -> list[str]:
        return sorted(u for u, cp in self.load_ledger().units.items() if cp.status == "running")

    def paused_confirm_unit(self) -> str | None:
        return next((u for u, cp in self.load_ledger().units.items() if cp.status == "paused_confirm"), None)

    def load_decisions(self) -> DecisionsLedger:
        return load_validated_json(self.ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger)

    def save_decisions(self, ledger: DecisionsLedger) -> Path:
        with self._lock:
            return save_validated_json(self.ws.decisions_json, ledger)

    def load_dep_graph(self) -> DepGraph:
        return load_validated_json(self.ws.dep_graph_json, DepGraph, default_factory=DepGraph)

    def save_dep_graph(self, graph: DepGraph) -> Path:
        with self._lock:
            return save_validated_json(self.ws.dep_graph_json, graph)

    def load_sessions(self) -> SessionRegistryData:
        return load_validated_json(
            self.ws.session_registry_json,
            SessionRegistryData,
            default_factory=SessionRegistryData,
        )

    def save_sessions(self, data: SessionRegistryData) -> Path:
        with self._lock:
            return save_validated_json(self.ws.session_registry_json, data)

    def load_pin_anchors(self) -> PinAnchors:
        return load_validated_json(self.ws.pin_anchors_json, PinAnchors, default_factory=PinAnchors)

    def save_pin_anchors(self, anchors: PinAnchors) -> Path:
        with self._lock:
            return save_validated_json(self.ws.pin_anchors_json, anchors)

    def inspect_lock(self) -> RunLockStatus:
        return inspect_run_lock(self.ws)

    def preflight_validate(self) -> None:
        """Fail closed immediately if any critical workspace state file is corrupt."""
        self.load_decisions()
        self.load_ledger()

    def health_snapshot(self, *, in_process_active: bool = False) -> WorkspaceHealth:
        """Inspect ledger, decisions, and run lock and aggregate corrupt-state diagnostics."""
        corrupt: list[CorruptFileInfo] = []
        ledger = UnitLedgerData()
        try:
            ledger = self.load_ledger()
        except CorruptStateFileError as exc:
            corrupt.append(CorruptFileInfo.from_error(exc))
        try:
            self.load_decisions()
        except CorruptStateFileError as exc:
            corrupt.append(CorruptFileInfo.from_error(exc))

        lock_status = self.inspect_lock()
        running = sorted(u for u, cp in ledger.units.items() if cp.status == "running")
        paused = next((u for u, cp in ledger.units.items() if cp.status == "paused_confirm"), None)
        unreconciled = (
            False
            if (corrupt or in_process_active)
            else bool((lock_status.locked and not lock_status.owner_alive) or running)
        )
        return WorkspaceHealth(
            degraded=bool(corrupt),
            corrupt_files=corrupt,
            lock_status=lock_status,
            running_units=running,
            paused_confirm_unit=paused,
            unreconciled_run=unreconciled,
        )

    # ---- Permanent chat display history & rolling discussion memory ----

    def append_chat_event(self, entry: dict[str, Any]) -> dict[str, Any]:
        """Append one permanent display event to .workspace/chat_history.jsonl."""
        record = {"timestamp": utc_now_iso(), **entry}
        line = json.dumps(record, ensure_ascii=False) + "\n"
        with self._lock:
            self.ws.chat_history_jsonl.parent.mkdir(parents=True, exist_ok=True)
            with self.ws.chat_history_jsonl.open("a", encoding="utf-8") as fh:
                fh.write(line)
        return record

    def read_chat_history(self, *, limit: int = 200) -> list[dict[str, Any]]:
        """Read the most recent permanent UI chat records from .workspace/chat_history.jsonl."""
        path = self.ws.chat_history_jsonl
        if not path.is_file():
            return []
        entries: list[dict[str, Any]] = []
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return []
        for raw in lines:
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                item = json.loads(stripped)
            except ValueError:
                continue
            if isinstance(item, dict):
                entries.append(item)
        if limit > 0 and len(entries) > limit:
            return entries[-limit:]
        return entries

    def read_chat_memory(self) -> str:
        """Read rolling cross-epoch discussion memory from .workspace/chat_memory.md."""
        path = self.ws.chat_memory_md
        if not path.is_file():
            return ""
        try:
            return path.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return ""

    def write_chat_memory(self, markdown: str) -> Path:
        """Atomically overwrite .workspace/chat_memory.md."""
        with self._lock:
            content = markdown.replace("\r\n", "\n").strip()
            return atomic_write_text(self.ws.chat_memory_md, (content + "\n") if content else "")

    def append_chat_memory_summary(
        self,
        *,
        epoch_id: str,
        reason: str,
        bullets: list[str],
        max_chars: int = 3600,
    ) -> Path:
        """Append a 3-5 line structured epoch summary to .workspace/chat_memory.md, compacting older blocks."""
        clean_bullets = [f"- {b.strip().lstrip('-').strip()}" for b in bullets if str(b).strip()][:5]
        if not clean_bullets:
            return self.ws.chat_memory_md
        block = (
            f"### Epoch `{epoch_id}` ({reason}, {utc_now_iso()[:19]}Z)\n"
            + "\n".join(clean_bullets)
        )
        with self._lock:
            existing = self.read_chat_memory()
            combined = f"{existing}\n\n{block}".strip() if existing else block
            if len(combined) > max_chars:
                sections = [s.strip() for s in combined.split("\n\n### Epoch ") if s.strip()]
                normalized: list[str] = []
                for idx, sec in enumerate(sections):
                    normalized.append(sec if idx == 0 or sec.startswith("### Epoch ") else f"### Epoch {sec}")
                while len("\n\n".join(normalized)) > max_chars and len(normalized) > 1:
                    normalized.pop(0)
                combined = "\n\n".join(normalized)[-max_chars:]
            return atomic_write_text(self.ws.chat_memory_md, combined + "\n")

    def load_chat_epoch_raw(self) -> dict[str, Any] | None:
        """Read active discussion epoch metadata from .workspace/chat_epoch.json if present."""
        path = self.ws.chat_epoch_json
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None

    def save_chat_epoch_raw(self, payload: dict[str, Any]) -> Path:
        """Atomically persist active discussion epoch metadata."""
        with self._lock:
            return atomic_write_json(self.ws.chat_epoch_json, payload)

    def clear_chat_epoch(self) -> None:
        """Remove active discussion epoch file when recycled."""
        with self._lock:
            self.ws.chat_epoch_json.unlink(missing_ok=True)
