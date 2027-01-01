"""Workspace-scoped background process registry with PID-tree termination and checkpoints."""

from __future__ import annotations

import ctypes
import json
import logging
import math
import os
import signal
import subprocess
import time
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from core.contracts.schemas import utc_now_iso
from lib.utils.atomic_write import atomic_write_json

logger = logging.getLogger(__name__)


class TaskRegistryCorruptError(RuntimeError):
    """Raised when registry.json exists but cannot be parsed, after preserving a backup."""

    def __init__(self, path: Path, backup: Path | None, cause: Exception) -> None:
        self.path = path
        self.backup_path = backup
        self.cause = cause
        detail = f"Background task registry is corrupt: {path.name}"
        if backup is not None:
            detail += f" (backup: {backup.name})"
        super().__init__(detail)

_WIN_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_WIN_STILL_ACTIVE = 259
_WIN_ERROR_ACCESS_DENIED = 5

if os.name == "nt":
    from ctypes import wintypes

    _KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _KERNEL32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _KERNEL32.OpenProcess.restype = wintypes.HANDLE
    _KERNEL32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    _KERNEL32.GetExitCodeProcess.restype = wintypes.BOOL
    _KERNEL32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    _KERNEL32.GetProcessTimes.restype = wintypes.BOOL
    _KERNEL32.CloseHandle.argtypes = [wintypes.HANDLE]
    _KERNEL32.CloseHandle.restype = wintypes.BOOL
else:
    _KERNEL32 = None


def _process_start(pid: int) -> str:
    """Identify the original process if a task is recovered after an MCP restart."""
    if pid <= 0:
        return ""
    if os.name == "nt":
        assert _KERNEL32 is not None
        handle = _KERNEL32.OpenProcess(_WIN_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ""
        try:
            times = [wintypes.FILETIME() for _ in range(4)]
            if _KERNEL32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
                return str(times[0].dwHighDateTime << 32 | times[0].dwLowDateTime)
        finally:
            _KERNEL32.CloseHandle(handle)
        return ""
    try:
        # Linux stat field 22 is the start time in ticks since boot. The name can contain spaces.
        return Path(f"/proc/{pid}/stat").read_bytes().rsplit(b")", 1)[1].split()[19].decode("ascii")
    except (OSError, ValueError, IndexError):
        return ""


def is_pid_alive(pid: int) -> bool:
    """Return True if the given OS process ID is currently alive."""
    if pid <= 0:
        return False
    if os.name == "nt":
        assert _KERNEL32 is not None
        ctypes.set_last_error(0)
        handle = _KERNEL32.OpenProcess(_WIN_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return ctypes.get_last_error() == _WIN_ERROR_ACCESS_DENIED
        try:
            exit_code = ctypes.c_ulong(0)
            if not _KERNEL32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return False
            return exit_code.value == _WIN_STILL_ACTIVE
        finally:
            _KERNEL32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    except OSError:
        return False
    try:
        stat_text = Path(f"/proc/{pid}/stat").read_text(encoding="ascii", errors="replace")
        state = stat_text.rsplit(")", 1)[1].split()[0]
        if state in ("Z", "X", "x"):
            return False
    except (OSError, IndexError):
        pass
    return True


_OWNED_PROCESS_GROUPS: set[int] = set()


def register_owned_process_group(pgid: int) -> None:
    if pgid > 0 and os.name != "nt":
        _OWNED_PROCESS_GROUPS.add(int(pgid))


def terminate_pid_tree(pid: int) -> None:
    """Terminate a specific subprocess and its verified dedicated process group."""
    if pid <= 0:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=15,
            )
        except (subprocess.TimeoutExpired, OSError):
            logger.warning("Failed to terminate Windows PID tree %s via taskkill", pid, exc_info=True)
        return
    pgid: int | None = None
    try:
        candidate = os.getpgid(pid)
        if candidate != os.getpgrp() and (candidate in _OWNED_PROCESS_GROUPS or candidate == pid):
            pgid = candidate
    except ProcessLookupError:
        return
    except OSError:
        pgid = None
    try:
        if pgid is not None:
            os.killpg(pgid, signal.SIGTERM)
        else:
            os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    except OSError:
        return
    deadline = time.monotonic() + 1.0
    while time.monotonic() < deadline and is_pid_alive(pid):
        time.sleep(0.05)
    if is_pid_alive(pid):
        try:
            if pgid is not None:
                os.killpg(pgid, signal.SIGKILL)
            else:
                os.kill(pid, signal.SIGKILL)
        except OSError:
            return


@dataclass
class BgTaskRecord:
    """Persistent state of one managed background computation task."""

    task_id: str
    command: list[str]
    cwd: str
    pid: int
    log_path: str
    checkpoint_path: str
    label: str = ""
    status: str = "running"
    exit_code: int | None = None
    keepalive_seq: int = 0
    last_progress_seq: int = 0
    progress_high: dict[str, float] = field(default_factory=dict)
    process_start: str = ""
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "command": self.command,
            "cwd": self.cwd,
            "pid": self.pid,
            "log_path": self.log_path,
            "checkpoint_path": self.checkpoint_path,
            "label": self.label,
            "status": self.status,
            "exit_code": self.exit_code,
            "keepalive_seq": self.keepalive_seq,
            "last_progress_seq": self.last_progress_seq,
            "progress_high": self.progress_high,
            "process_start": self.process_start,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> BgTaskRecord:
        return cls(
            task_id=str(data["task_id"]),
            command=[str(x) for x in data.get("command") or []],
            cwd=str(data.get("cwd") or ""),
            pid=int(data.get("pid") or 0),
            log_path=str(data.get("log_path") or ""),
            checkpoint_path=str(data.get("checkpoint_path") or ""),
            label=str(data.get("label") or ""),
            status=str(data.get("status") or "running"),
            exit_code=data.get("exit_code"),
            keepalive_seq=int(data.get("keepalive_seq") or 0),
            last_progress_seq=int(data.get("last_progress_seq") or 0),
            progress_high=dict(data.get("progress_high") or {}),
            process_start=str(data.get("process_start") or ""),
            created_at=str(data.get("created_at") or utc_now_iso()),
            updated_at=str(data.get("updated_at") or utc_now_iso()),
        )


class TaskRegistry:
    """Manage background task processes, output logs, and checkpoints inside one workspace."""

    def __init__(self, state_dir: Path) -> None:
        self.state_dir = state_dir.resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self._registry_file = self.state_dir / "registry.json"
        # MCP can poll one solver on the read pool while starting another solver.
        # Serialize registry updates, never the full keepalive wait.
        self._lock = threading.RLock()
        self._procs: dict[str, subprocess.Popen[Any]] = {}
        self._handles: dict[str, Any] = {}

    def _load_all(self) -> dict[str, BgTaskRecord]:
        if not self._registry_file.is_file():
            return {}
        raw_bytes = self._registry_file.read_bytes()
        try:
            raw = json.loads(raw_bytes.decode("utf-8-sig"))
        except (OSError, ValueError) as exc:
            backup: Path | None = None
            try:
                stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
                candidate = self._registry_file.with_name(f"registry.json.corrupt.{stamp}")
                if not candidate.exists():
                    candidate.write_bytes(raw_bytes)
                backup = candidate
            except OSError:
                pass
            raise TaskRegistryCorruptError(self._registry_file, backup, exc) from exc
        if not isinstance(raw, dict):
            raise TaskRegistryCorruptError(self._registry_file, None, ValueError("registry root is not an object"))
        try:
            return {k: BgTaskRecord.from_dict(v) for k, v in raw.items() if isinstance(v, dict)}
        except (KeyError, TypeError, ValueError) as exc:
            raise TaskRegistryCorruptError(self._registry_file, None, exc) from exc

    def _save_all(self, records: Mapping[str, BgTaskRecord]) -> None:
        payload = {k: v.to_dict() for k, v in records.items()}
        atomic_write_json(self._registry_file, payload)

    def start_task(
        self,
        command: list[str],
        cwd: Path,
        *,
        env: Mapping[str, str] | None = None,
        label: str = "",
        checkpoint_path: Path | None = None,
    ) -> BgTaskRecord:
        """Spawn a background subprocess and register its exact PID, log file, and checkpoint path."""
        # Validate existing registry before spawning so a corrupt registry fails closed cleanly.
        with self._lock:
            self._load_all()
        task_id = f"bg_{uuid.uuid4().hex[:10]}"
        log_path = self.state_dir / f"{task_id}.log"
        ckpt_path = checkpoint_path.resolve() if checkpoint_path else (self.state_dir / f"{task_id}.checkpoint.json")

        child_env = os.environ.copy()
        if env:
            child_env.update({str(k): str(v) for k, v in env.items()})
        child_env["PYTHONUTF8"] = "1"
        child_env["NMA_TASK_ID"] = task_id
        child_env["NMA_CHECKPOINT_FILE"] = str(ckpt_path)

        log_handle = log_path.open("wb")
        popen_kwargs: dict[str, Any] = {
            "cwd": str(cwd),
            "env": child_env,
            "stdout": log_handle,
            "stderr": subprocess.STDOUT,
            "stdin": subprocess.DEVNULL,
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            popen_kwargs["start_new_session"] = True

        try:
            proc = subprocess.Popen(command, **popen_kwargs)
        except Exception:
            logger.exception("Failed to launch background task %s", task_id)
            log_handle.close()
            raise
        if os.name != "nt":
            register_owned_process_group(proc.pid)

        record = BgTaskRecord(
            task_id=task_id,
            command=[str(c) for c in command],
            cwd=str(cwd),
            pid=int(proc.pid),
            process_start=_process_start(proc.pid),
            log_path=str(log_path),
            checkpoint_path=str(ckpt_path),
            label=label,
            status="running",
        )
        try:
            with self._lock:
                # Reload inside lock after Popen so concurrent start/poll/kill updates are never clobbered.
                existing = self._load_all()
                self._procs[task_id] = proc
                self._handles[task_id] = log_handle
                existing[task_id] = record
                self._save_all(existing)
        except Exception:
            try:
                proc.terminate()
            except OSError:
                pass
            with self._lock:
                self._procs.pop(task_id, None)
                self._close_handle(task_id)
                if not log_handle.closed:
                    try:
                        log_handle.close()
                    except OSError:
                        pass
            raise
        return record

    def poll_task(self, task_id: str) -> BgTaskRecord:
        """Refresh a task's status from its active process handle and persist changes."""
        with self._lock:
            records = self._load_all()
            if task_id not in records:
                raise KeyError(f"Unknown background task: {task_id}")
            rec = records[task_id]
            proc = self._procs.get(task_id)
            if proc is not None:
                rc = proc.poll()
                if rc is not None:
                    rec.exit_code = int(rc)
                    rec.status = "completed" if rc == 0 else "failed"
                    rec.updated_at = utc_now_iso()
                    self._close_handle(task_id)
                    self._procs.pop(task_id, None)
                    records[task_id] = rec
                    self._save_all(records)
            elif rec.status in ("running", "stalled"):
                # A vanished process or reused PID cannot establish a successful exit.
                start = _process_start(rec.pid) if rec.process_start else ""
                if is_pid_alive(rec.pid) and not (start and start != rec.process_start):
                    return rec
                rec.status = "interrupted"
                rec.updated_at = utc_now_iso()
                records[task_id] = rec
                self._save_all(records)
            return rec

    def update_task(self, task_id: str, *, status: str | None = None, keepalive_seq: int | None = None) -> BgTaskRecord:
        """Update persisted metadata fields on an existing background task record."""
        with self._lock:
            records = self._load_all()
            if task_id not in records:
                raise KeyError(f"Unknown background task: {task_id}")
            rec = records[task_id]
            if rec.status != "running":
                return rec  # A stale heartbeat must never revive a stalled, cancelled or completed task.
            if status is not None:
                rec.status = status
            if keepalive_seq is not None:
                rec.keepalive_seq = max(rec.keepalive_seq, int(keepalive_seq))
            rec.updated_at = utc_now_iso()
            records[task_id] = rec
            self._save_all(records)
            return rec

    def heartbeat(self, task_id: str, checkpoint: dict | None, *, limit: int, timeout: bool) -> BgTaskRecord:
        """Count consecutive unproductive waits, without resetting on a log line or clock tick."""
        with self._lock:
            records = self._load_all()
            rec = records[task_id]
            if rec.status != "running":
                return rec
            rec.keepalive_seq += 1
            for name in ("iter", "iteration", "step", "epoch", "completed", "processed", "progress", "percent"):
                value = (checkpoint or {}).get(name)
                if type(value) not in (int, float) or not 0 <= value <= 1e20 or not math.isfinite(value):
                    continue
                if value > rec.progress_high.get(name, 0):
                    rec.progress_high[name] = value
                    rec.last_progress_seq = rec.keepalive_seq
            if timeout and rec.keepalive_seq - rec.last_progress_seq >= limit:
                rec.status = "stalled"
            rec.updated_at = utc_now_iso()
            self._save_all(records)
            return rec

    def kill_task(self, task_id: str) -> BgTaskRecord:
        """Terminate a managed task's PID tree and mark it killed."""
        with self._lock:
            records = self._load_all()
            if task_id not in records:
                raise KeyError(f"Unknown background task: {task_id}")
            rec = records[task_id]
            if rec.status not in ("running", "stalled"):
                return rec
            proc = self._procs.get(task_id)
            if proc is not None and proc.poll() is not None:
                self._procs.pop(task_id, None)
                self._close_handle(task_id)
                rec.exit_code = proc.returncode
                rec.status = "completed" if proc.returncode == 0 else "failed"
                records[task_id] = rec
                self._save_all(records)
                return rec
            if proc is None:
                # A persisted PID alone is not authority to terminate a possibly unrelated process.
                if not rec.process_start or _process_start(rec.pid) != rec.process_start:
                    return self.poll_task(task_id)
            terminate_pid_tree(rec.pid)
            if proc is not None:
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    return rec
                self._procs.pop(task_id, None)
            elif is_pid_alive(rec.pid) and _process_start(rec.pid) == rec.process_start:
                return rec
            self._close_handle(task_id)
            rec.status = "killed"
            rec.exit_code = proc.returncode if proc is not None else -1
            rec.updated_at = utc_now_iso()
            records[task_id] = rec
            self._save_all(records)
            return rec

    def read_tail(self, task_id: str, lines: int = 20) -> str:
        """Return the last N lines of a background task's combined output log."""
        rec = self.poll_task(task_id)
        log_path = Path(rec.log_path)
        if not log_path.is_file():
            return ""
        text = log_path.read_text(encoding="utf-8", errors="replace")
        chunks = text.splitlines()
        return "\n".join(chunks[-max(1, lines) :])

    def write_checkpoint(self, task_id: str, payload: dict[str, Any]) -> Path:
        """Atomically persist a progress checkpoint JSON file for a background task."""
        rec = self.poll_task(task_id)
        ckpt_path = Path(rec.checkpoint_path)
        return atomic_write_json(ckpt_path, payload)

    def read_checkpoint(self, task_id: str) -> dict[str, Any] | None:
        """Read the latest checkpoint JSON for a background task if present."""
        rec = self.poll_task(task_id)
        ckpt_path = Path(rec.checkpoint_path)
        if not ckpt_path.is_file():
            return None
        try:
            data = json.loads(ckpt_path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None

    def list_tasks(self) -> list[BgTaskRecord]:
        """List all tracked background tasks after refreshing active processes."""
        with self._lock:
            records = self._load_all()
        return [self.poll_task(tid) if rec.status in ("running", "stalled") else rec
                for tid, rec in sorted(records.items())]

    def kill_all_running(self) -> list[str]:
        """Terminate every persisted background task still marked running and return killed task IDs."""
        killed: list[str] = []
        with self._lock:
            records = self._load_all()
        for tid, rec in sorted(records.items()):
            if rec.status in ("running", "stalled") and self.poll_task(tid).status in ("running", "stalled"):
                if self.kill_task(tid).status == "killed":
                    killed.append(tid)
        return killed

    def _close_handle(self, task_id: str) -> None:
        handle = self._handles.pop(task_id, None)
        if handle is not None:
            try:
                handle.flush()
                handle.close()
            except OSError:
                pass
