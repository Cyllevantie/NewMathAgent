"""Persistent per-workspace run lock for concurrency protection and crash recovery."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.contracts.schemas import utc_now_iso
from core.runner.task_registry import TaskRegistry, is_pid_alive, terminate_pid_tree
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes, replace_with_retry

logger = logging.getLogger(__name__)
_UNLINK_RETRY_DELAYS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.4, 0.8, 1.0)


def _unlink_with_retry(path: Path) -> None:
    """Remove a file, retrying transient Windows sharing violations from concurrent status readers."""
    for delay in _UNLINK_RETRY_DELAYS:
        try:
            path.unlink(missing_ok=True)
            return
        except PermissionError as exc:
            if getattr(exc, "winerror", None) not in (5, 32, 33):
                raise
            time.sleep(delay)
    path.unlink(missing_ok=True)


class WorkspaceBusyError(RuntimeError):
    """Raised when a workspace already has an active or unreconciled run lock."""

    def __init__(
        self,
        message: str,
        *,
        stale: bool = False,
        corrupt: bool = False,
        record: RunLockRecord | None = None,
        surviving_child_pids: list[int] | None = None,
    ) -> None:
        super().__init__(message)
        self.stale = stale
        self.corrupt = corrupt
        self.record = record
        self.surviving_child_pids = list(surviving_child_pids or [])


@dataclass
class RunLockRecord:
    """Serialized payload stored in workspaces/<project_id>/.run.lock."""

    run_id: str
    pid: int
    started_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    unit: str = ""
    child_pids: list[int] = field(default_factory=list)
    schema_version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "run_id": self.run_id,
            "pid": self.pid,
            "started_at": self.started_at,
            "updated_at": self.updated_at,
            "unit": self.unit,
            "child_pids": sorted({int(p) for p in self.child_pids if int(p) > 0}),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunLockRecord:
        run_id = str(data.get("run_id") or "").strip()
        pid = int(data["pid"])
        if not run_id or pid <= 0:
            raise ValueError("Invalid run lock metadata.")
        raw_children = data.get("child_pids") or []
        if not isinstance(raw_children, list):
            raise ValueError("child_pids must be a list.")
        return cls(
            schema_version=int(data.get("schema_version") or 1),
            run_id=run_id,
            pid=pid,
            started_at=str(data.get("started_at") or utc_now_iso()),
            updated_at=str(data.get("updated_at") or utc_now_iso()),
            unit=str(data.get("unit") or ""),
            child_pids=sorted({int(p) for p in raw_children if int(p) > 0}),
        )


@dataclass(frozen=True)
class RunLockStatus:
    """Point-in-time inspection of a workspace's persisted .run.lock file."""

    locked: bool
    owner_alive: bool
    stale: bool
    corrupt: bool
    record: RunLockRecord | None = None
    surviving_child_pids: tuple[int, ...] = ()


def _read_lock_record(lock_path: Path) -> tuple[RunLockRecord | None, bool]:
    """Read and parse .run.lock; returns (record, is_corrupt)."""
    for attempt in range(3):
        if not lock_path.is_file():
            return None, False
        try:
            text = lock_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None, False
        except OSError:
            if attempt < 2:
                time.sleep(0.01)
                continue
            return None, True
        try:
            raw = json.loads(text)
            if not isinstance(raw, dict):
                return None, True
            return RunLockRecord.from_dict(raw), False
        except (ValueError, KeyError, TypeError):
            return None, True
    return None, False


def inspect_run_lock(ws: WorkspacePaths) -> RunLockStatus:
    """Inspect .run.lock on disk and probe owner and child PID liveness."""
    lock_path = ws.run_lock_file
    if not lock_path.is_file():
        return RunLockStatus(locked=False, owner_alive=False, stale=False, corrupt=False)
    record, corrupt = _read_lock_record(lock_path)
    if corrupt:
        return RunLockStatus(locked=True, owner_alive=False, stale=True, corrupt=True)
    if record is None:
        # The lock file disappeared between the existence check and read (normal release race).
        return RunLockStatus(locked=False, owner_alive=False, stale=False, corrupt=False)
    owner_alive = is_pid_alive(record.pid)
    surviving = tuple(p for p in record.child_pids if is_pid_alive(p))
    return RunLockStatus(
        locked=True,
        owner_alive=owner_alive,
        stale=not owner_alive,
        corrupt=False,
        record=record,
        surviving_child_pids=surviving,
    )


def _quarantine_corrupt_lock(lock_path: Path) -> Path | None:
    if not lock_path.is_file():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = lock_path.with_name(f"{lock_path.name}.corrupt.{stamp}")
    try:
        replace_with_retry(lock_path, backup)
        return backup
    except OSError:
        try:
            _unlink_with_retry(lock_path)
        except OSError:
            logger.warning("Failed to remove corrupt run lock %s", lock_path, exc_info=True)
        return None


def reconcile_stale_run_lock(ws: WorkspacePaths) -> dict[str, Any]:
    """Terminate surviving child processes from a crashed run and remove its stale lock file."""
    status = inspect_run_lock(ws)
    killed_pids: list[int] = []
    previous_run_id = status.record.run_id if status.record else ""

    if status.locked and status.owner_alive and status.record is not None and status.record.pid != os.getpid():
        raise WorkspaceBusyError(
            "工作区任务正由其他活动进程持有，无法从当前实例强行清理。",
            stale=False,
            record=status.record,
            surviving_child_pids=list(status.surviving_child_pids),
        )

    if status.record is not None:
        for pid in status.record.child_pids:
            if is_pid_alive(pid):
                terminate_pid_tree(pid)
                killed_pids.append(pid)

    bg_dir = ws.tmp_dir / "bg_tasks"
    if (bg_dir / "registry.json").is_file():
        TaskRegistry(bg_dir).kill_all_running()

    backup_path: Path | None = None
    if status.corrupt:
        backup_path = _quarantine_corrupt_lock(ws.run_lock_file)
    elif status.locked:
        _unlink_with_retry(ws.run_lock_file)

    return {
        "recovered": status.locked,
        "previous_run_id": previous_run_id,
        "killed_pids": killed_pids,
        "corrupt_backup": str(backup_path) if backup_path else "",
    }


class WorkspaceRunLock:
    """Exclusive per-workspace lock persisted at workspaces/<project_id>/.run.lock."""

    def __init__(self, ws: WorkspacePaths, *, run_id: str = "", unit: str = "") -> None:
        self.ws = ws
        self.lock_path = ws.run_lock_file
        self.run_id = run_id or f"run_{uuid.uuid4().hex[:12]}"
        self._unit = unit
        self._pid = os.getpid()
        self._started_at = utc_now_iso()
        self._child_pids: set[int] = set()
        self._acquired = False
        self._guard = threading.Lock()

    @property
    def acquired(self) -> bool:
        return self._acquired

    def _build_record(self) -> RunLockRecord:
        return RunLockRecord(
            run_id=self.run_id,
            pid=self._pid,
            started_at=self._started_at,
            updated_at=utc_now_iso(),
            unit=self._unit,
            child_pids=sorted(self._child_pids),
        )

    def acquire(self) -> RunLockRecord:
        """Atomically create .run.lock or raise WorkspaceBusyError if active or unreconciled."""
        with self._guard:
            if self._acquired:
                return self._build_record()
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            self._started_at = utc_now_iso()
            record = self._build_record()
            payload = (json.dumps(record.to_dict(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            try:
                fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError as exc:
                status = inspect_run_lock(self.ws)
                if status.corrupt:
                    raise WorkspaceBusyError(
                        "检测到损坏的运行锁文件，请先执行取消/清理后再启动。",
                        stale=True,
                        corrupt=True,
                    ) from exc
                if status.owner_alive:
                    raise WorkspaceBusyError(
                        "工作区正在运行，请等待当前任务结束。",
                        stale=False,
                        record=status.record,
                        surviving_child_pids=list(status.surviving_child_pids),
                    ) from exc
                raise WorkspaceBusyError(
                    "检测到上次任务未正常收尾，请先执行取消/清理后再启动。",
                    stale=True,
                    record=status.record,
                    surviving_child_pids=list(status.surviving_child_pids),
                ) from exc
            write_error: BaseException | None = None
            try:
                view = memoryview(payload)
                while view:
                    written = os.write(fd, view)
                    if written <= 0:
                        raise OSError("Incomplete run lock write")
                    view = view[written:]
                os.fsync(fd)
            except BaseException as exc:
                write_error = exc
            finally:
                os.close(fd)
            if write_error is not None:
                try:
                    current, corrupt = _read_lock_record(self.lock_path)
                    if not corrupt and current is not None and current.run_id == self.run_id:
                        _unlink_with_retry(self.lock_path)
                except OSError:
                    pass
                raise write_error
            self._acquired = True
            return record

    def _persist_if_owned(self) -> None:
        if not self._acquired:
            return
        current, corrupt = _read_lock_record(self.lock_path)
        if corrupt or current is None or current.run_id != self.run_id:
            return
        payload = (json.dumps(self._build_record().to_dict(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        atomic_write_bytes(self.lock_path, payload)

    def set_unit(self, unit: str) -> None:
        """Record the currently executing unit in the persisted lock file."""
        with self._guard:
            self._unit = str(unit or "")
            self._persist_if_owned()

    def add_child_pid(self, pid: int) -> None:
        """Persist a newly spawned child subprocess PID for crash reconciliation."""
        if pid <= 0:
            return
        with self._guard:
            self._child_pids.add(int(pid))
            self._persist_if_owned()

    def remove_child_pid(self, pid: int) -> None:
        """Remove a completed child subprocess PID from the persisted lock file."""
        with self._guard:
            self._child_pids.discard(int(pid))
            self._persist_if_owned()

    def snapshot_child_pids(self) -> list[int]:
        """Return a snapshot of child PIDs currently registered on this lock."""
        with self._guard:
            return sorted(self._child_pids)

    def release(self) -> None:
        """Release .run.lock only if this instance still owns it."""
        with self._guard:
            if not self._acquired:
                return
            self._acquired = False
            current, corrupt = _read_lock_record(self.lock_path)
            if not corrupt and current is not None and current.run_id == self.run_id:
                try:
                    _unlink_with_retry(self.lock_path)
                except OSError:
                    logger.warning("Failed to remove run lock %s after retries", self.lock_path, exc_info=True)
