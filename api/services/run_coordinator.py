"""Thread-safe coordinator for active pipeline runs, cancellable operations, and confirmation timers."""

from __future__ import annotations

from contextlib import contextmanager
import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator

from api.services.sse_hub import SSEHub
from core.contracts.schemas import utc_now_iso
from core.orchestrator.run_lock import WorkspaceRunLock, inspect_run_lock
from core.runner.task_registry import TaskRegistry, TaskRegistryCorruptError, terminate_pid_tree
from core.workspace.manager import WorkspaceManager
from core.workspace.store import WorkspaceStore

logger = logging.getLogger(__name__)

DEFAULT_CONFIRM_TIMEOUT_S = 300.0
_FIGURE_MUTATION_KINDS: tuple[str, ...] = ("figure_regenerate", "figure_mutate")


@dataclass
class ActiveRun:
    """In-process handle for a running workspace pipeline worker thread."""

    project_id: str
    run_id: str
    start_unit: str
    cancel_event: threading.Event
    lock: WorkspaceRunLock
    thread: threading.Thread | None = None
    engine: Any = None
    child_pids: set[int] = field(default_factory=set)
    done_emitted: bool = False


@dataclass
class ActiveOperation:
    """In-process handle for a cancellable long-running API operation."""

    op_id: str
    project_id: str
    kind: str
    exclusive: bool = True
    cancel_event: threading.Event = field(default_factory=threading.Event)
    child_pids: set[int] = field(default_factory=set)
    started_at: str = field(default_factory=utc_now_iso)
    thread: threading.Thread | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def register_pid(self, pid: int) -> None:
        if pid > 0:
            with self._lock:
                self.child_pids.add(int(pid))

    def unregister_pid(self, pid: int) -> None:
        with self._lock:
            self.child_pids.discard(int(pid))

    def snapshot_pids(self) -> list[int]:
        with self._lock:
            return sorted(self.child_pids)

    def to_summary(self) -> dict[str, Any]:
        return {
            "op_id": self.op_id,
            "project_id": self.project_id,
            "kind": self.kind,
            "exclusive": self.exclusive,
            "cancelled": self.cancel_event.is_set(),
            "started_at": self.started_at,
        }


@dataclass
class _ConfirmTimerState:
    """Mutable timer state for one workspace's confirmation auto-advance countdown."""

    project_id: str
    unit: str
    total_s: float
    remaining_s: float
    state: str  # running | paused | expired | cancelled
    on_expire: Callable[[str, str], None]
    started_monotonic: float = 0.0
    timer: threading.Timer | None = None
    reason: str = ""

    def compute_remaining(self) -> float:
        if self.state == "running":
            elapsed = max(0.0, time.monotonic() - self.started_monotonic)
            return max(0.0, self.remaining_s - elapsed)
        return max(0.0, self.remaining_s)

    def to_payload(self) -> dict[str, Any]:
        return {
            "unit": self.unit,
            "state": self.state,
            "total_seconds": round(self.total_s, 2),
            "remaining_seconds": round(self.compute_remaining(), 2),
            "reason": self.reason,
        }


class RunCoordinator:
    """Coordinates active runs, cancellable operations, lock state, and confirmation countdowns."""

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        sse_hub: SSEHub,
        *,
        confirm_timeout_s: float = DEFAULT_CONFIRM_TIMEOUT_S,
    ) -> None:
        self.workspace_manager = workspace_manager
        self.sse_hub = sse_hub
        self.confirm_timeout_s = max(0.05, float(confirm_timeout_s))
        self.lock = threading.RLock()
        self._active_runs: dict[str, ActiveRun] = {}
        self._active_ops: dict[str, ActiveOperation] = {}
        self._confirm_timers: dict[str, _ConfirmTimerState] = {}
        self._deleting: set[str] = set()

    def begin_delete_workspace(self, project_id: str) -> bool:
        """Atomically reserve a workspace for deletion once it is idle."""
        with self.lock:
            if project_id in self._deleting:
                return False
            if self.is_workspace_running(project_id) or self.has_active_operation(project_id):
                return False
            self._deleting.add(project_id)
            return True

    def end_delete_workspace(self, project_id: str) -> None:
        with self.lock:
            self._deleting.discard(project_id)

    def is_deleting(self, project_id: str) -> bool:
        with self.lock:
            return project_id in self._deleting

    # ---- Active runs & busy probes ----

    def in_process_active_run(self, project_id: str) -> ActiveRun | None:
        with self.lock:
            entry = self._active_runs.get(project_id)
            if entry is not None and entry.thread is not None and entry.thread.is_alive():
                return entry
            return None

    def has_global_exclusive_operation(self) -> bool:
        """Return whether a server-wide exclusive operation (e.g. system_update) is active."""
        with self.lock:
            return any(
                op.project_id == "__global__" and op.exclusive
                for op in self._active_ops.values()
            )

    def has_exclusive_operation(self, project_id: str) -> bool:
        with self.lock:
            return any(
                op.project_id == project_id and op.exclusive
                for op in self._active_ops.values()
            )

    def has_active_operation(self, project_id: str, kinds: tuple[str, ...] | None = None) -> bool:
        """Return whether the workspace has any active tracked operation (optionally matching kinds)."""
        with self.lock:
            return any(
                op.project_id == project_id and (kinds is None or op.kind in kinds)
                for op in self._active_ops.values()
            )

    def begin_global_exclusive_operation(
        self,
        kind: str,
        *,
        emit_sse: bool = False,
        exclude_kinds: tuple[str, ...] = ("system_update", "model_test"),
    ) -> tuple[ActiveOperation | None, list[dict[str, Any]]]:
        """Atomically verify no active tasks exist and register a server-wide exclusive operation."""
        with self.lock:
            if self.has_global_exclusive_operation():
                raise RuntimeError("已有全局维护或更新任务正在执行，请稍候。")
            active_tasks = self.list_active_tasks(exclude_kinds=exclude_kinds)
            if active_tasks:
                return None, active_tasks
            op = ActiveOperation(
                op_id=f"op_{uuid.uuid4().hex[:10]}",
                project_id="__global__",
                kind=kind,
                exclusive=True,
            )
            self._active_ops[op.op_id] = op
            return op, []

    def begin_discussion_operation(
        self,
        project_id: str,
        kind: str,
        *,
        emit_sse: bool = True,
    ) -> ActiveOperation | None:
        """Atomically start one per-workspace discussion operation, returning None if another is in-flight."""
        discussion_kinds = ("discussion_chat", "discussion_commit", "discussion_reset")
        op = ActiveOperation(
            op_id=f"op_{uuid.uuid4().hex[:10]}",
            project_id=project_id,
            kind=kind,
            exclusive=False,
        )
        with self.lock:
            if project_id in self._deleting or self.has_global_exclusive_operation():
                return None
            if any(
                existing.project_id == project_id and existing.kind in discussion_kinds
                for existing in self._active_ops.values()
            ):
                return None
            self._active_ops[op.op_id] = op
        if emit_sse and project_id != "__global__":
            self.sse_hub.publish(project_id, "operation_started", op.to_summary())
        return op

    def purge_project(self, project_id: str) -> None:
        """Evict timers and residual tracking records after deleting a workspace."""
        self.cancel_confirm_countdown(project_id, reason="workspace_deleted")
        with self.lock:
            self._active_runs.pop(project_id, None)
            stale_ops = [oid for oid, op in self._active_ops.items() if op.project_id == project_id]
            for oid in stale_ops:
                self._active_ops.pop(oid, None)

    def is_workspace_running(self, project_id: str, *, include_figure_ops: bool = True) -> bool:
        with self.lock:
            if project_id in self._deleting:
                return True
            if self.has_global_exclusive_operation():
                return True
            if self.has_exclusive_operation(project_id) or self.in_process_active_run(project_id) is not None:
                return True
            if include_figure_ops and self.has_active_operation(project_id, _FIGURE_MUTATION_KINDS):
                return True
        ws = self.workspace_manager.workspace_paths(project_id)
        status = inspect_run_lock(ws)
        return status.locked and status.owner_alive

    def list_active_tasks(self, *, exclude_kinds: tuple[str, ...] = ("system_update", "model_test")) -> list[dict[str, Any]]:
        """Return a snapshot of all running pipelines, active operations, and live external workspace locks."""
        tasks: list[dict[str, Any]] = []
        seen_projects: set[str] = set()
        name_cache: dict[str, str] = {}

        def _workspace_name(pid: str) -> str:
            if not pid or pid == "__global__":
                return ""
            if pid not in name_cache:
                try:
                    meta = self.workspace_manager.get_workspace(pid)
                    name_cache[pid] = meta.name or pid
                except Exception:
                    name_cache[pid] = pid
            return name_cache[pid]

        with self.lock:
            for pid, entry in list(self._active_runs.items()):
                if entry.thread is not None and entry.thread.is_alive():
                    seen_projects.add(pid)
                    tasks.append(
                        {
                            "kind": "pipeline",
                            "project_id": pid,
                            "project_name": _workspace_name(pid),
                            "unit": entry.start_unit,
                        }
                    )
            for op in list(self._active_ops.values()):
                if op.kind in exclude_kinds:
                    continue
                tasks.append(
                    {
                        "kind": op.kind,
                        "project_id": op.project_id,
                        "project_name": _workspace_name(op.project_id),
                        "unit": "",
                    }
                )

        # Also inspect cross-process workspace run locks so external runs are never disrupted.
        try:
            for meta in self.workspace_manager.list_workspaces():
                pid = meta.project_id
                if pid in seen_projects:
                    continue
                ws = self.workspace_manager.workspace_paths(pid)
                status = inspect_run_lock(ws)
                if status.locked and status.owner_alive:
                    tasks.append(
                        {
                            "kind": "external_pipeline",
                            "project_id": pid,
                            "project_name": meta.name or pid,
                            "unit": meta.current_unit or "",
                        }
                    )
        except Exception:
            logger.debug("Cross-process run lock scan failed during active task check", exc_info=True)
        return tasks

    def has_unreconciled_run(self, project_id: str) -> bool:
        with self.lock:
            if self.has_exclusive_operation(project_id) or self.in_process_active_run(project_id) is not None:
                return False
        ws = self.workspace_manager.workspace_paths(project_id)
        status = inspect_run_lock(ws)
        if status.locked and not status.owner_alive:
            return True
        return bool(WorkspaceStore(ws).running_units())

    def register_run(self, active: ActiveRun) -> None:
        with self.lock:
            self._active_runs[active.project_id] = active

    def unregister_run(self, active: ActiveRun) -> bool:
        """Remove active run if still current and return True if workflow_done should be emitted."""
        with self.lock:
            if self._active_runs.get(active.project_id) is active:
                self._active_runs.pop(active.project_id, None)
            if not active.done_emitted:
                active.done_emitted = True
                return True
            return False

    def add_run_child_pid(self, active: ActiveRun, pid: int) -> None:
        if pid > 0:
            with self.lock:
                active.child_pids.add(int(pid))

    def remove_run_child_pid(self, active: ActiveRun, pid: int) -> None:
        with self.lock:
            active.child_pids.discard(int(pid))

    def terminate_active_run(self, active: ActiveRun) -> list[int]:
        """Signal cancellation on an active run and terminate all tracked OS child process trees."""
        active.cancel_event.set()
        killed: set[int] = set()
        if active.engine is not None:
            killed.update(active.engine.cancel())
        with self.lock:
            tracked = set(active.child_pids)
        tracked.update(active.lock.snapshot_child_pids())
        for pid in sorted(tracked):
            if pid > 0:
                terminate_pid_tree(pid)
                killed.add(pid)
        ws = self.workspace_manager.workspace_paths(active.project_id)
        bg_dir = ws.tmp_dir / "bg_tasks"
        if (bg_dir / "registry.json").is_file():
            try:
                TaskRegistry(bg_dir).kill_all_running()
            except (TaskRegistryCorruptError, OSError, ValueError) as exc:
                logger.warning(
                    "Skipping background task cleanup for %s because bg_tasks/registry.json is unreadable: %s",
                    active.project_id,
                    exc,
                )
        return sorted(killed)

    # ---- Cancellable long-running operations ----

    def begin_operation(
        self,
        project_id: str,
        kind: str,
        *,
        exclusive: bool = True,
        emit_sse: bool = True,
        reject_if_running: bool = False,
        reject_if_exclusive: bool = False,
        reject_if_any_operation: bool = False,
        include_figure_ops: bool = True,
    ) -> ActiveOperation:
        """Register a cancellable operation handle and emit an operation_started SSE event."""
        op = ActiveOperation(
            op_id=f"op_{uuid.uuid4().hex[:10]}",
            project_id=project_id,
            kind=kind,
            exclusive=exclusive,
        )
        with self.lock:
            if project_id in self._deleting:
                raise RuntimeError(f"Workspace is being deleted: {project_id}")
            if self.has_global_exclusive_operation():
                raise RuntimeError("系统正在执行全局维护或更新操作，请等待完成后再试。")
            if project_id != "__global__":
                if reject_if_exclusive and self.has_exclusive_operation(project_id):
                    raise RuntimeError("当前工作区正在执行独占操作，请等待完成后再试。")
                if reject_if_any_operation and self.has_active_operation(project_id):
                    raise RuntimeError("当前工作区正在执行其他任务，请等待完成后再试。")
                if reject_if_running and self.is_workspace_running(
                    project_id, include_figure_ops=include_figure_ops
                ):
                    raise RuntimeError("当前工作区正在运行任务或系统正在维护，请等待任务结束后再试。")
            self._active_ops[op.op_id] = op
        if emit_sse and project_id != "__global__":
            self.sse_hub.publish(project_id, "operation_started", op.to_summary())
        return op

    @contextmanager
    def operation(
        self,
        project_id: str,
        kind: str,
        *,
        exclusive: bool = True,
        emit_sse: bool = True,
        reject_if_running: bool = False,
        reject_if_exclusive: bool = False,
        reject_if_any_operation: bool = False,
        include_figure_ops: bool = True,
    ) -> Iterator[ActiveOperation]:
        """Context manager that atomically acquires and releases a tracked operation."""
        op = self.begin_operation(
            project_id,
            kind,
            exclusive=exclusive,
            emit_sse=emit_sse,
            reject_if_running=reject_if_running,
            reject_if_exclusive=reject_if_exclusive,
            reject_if_any_operation=reject_if_any_operation,
            include_figure_ops=include_figure_ops,
        )
        ok_terminal = False
        err_txt = ""
        try:
            yield op
            ok_terminal = True
        except Exception as exc:
            err_txt = str(exc)
            raise
        finally:
            self.end_operation(
                op,
                ok=ok_terminal,
                cancelled=bool(op.cancel_event.is_set()),
                error=err_txt,
                emit_sse=emit_sse,
            )

    def emit_operation_progress(self, op: ActiveOperation, detail: dict[str, Any]) -> None:
        if op.project_id != "__global__":
            self.sse_hub.publish(
                op.project_id,
                "operation_progress",
                {"op_id": op.op_id, "kind": op.kind, **detail},
            )

    def end_operation(
        self,
        op: ActiveOperation,
        *,
        ok: bool = True,
        cancelled: bool = False,
        error: str = "",
        emit_sse: bool = True,
    ) -> None:
        with op._lock:
            if getattr(op, "_ended", False):
                return
            op._ended = True
        with self.lock:
            self._active_ops.pop(op.op_id, None)
        if not emit_sse or op.project_id == "__global__":
            return
        if cancelled or op.cancel_event.is_set():
            self.sse_hub.publish(op.project_id, "operation_cancelled", {"op_id": op.op_id, "kind": op.kind})
        elif ok:
            self.sse_hub.publish(op.project_id, "operation_completed", {"op_id": op.op_id, "kind": op.kind})
        else:
            self.sse_hub.publish(
                op.project_id,
                "operation_failed",
                {"op_id": op.op_id, "kind": op.kind, "error": error},
            )

    def cancel_operation(self, project_id: str, op_id: str | None = None) -> dict[str, Any]:
        """Cancel one specific operation or all active operations for a project."""
        with self.lock:
            if op_id:
                op = self._active_ops.get(op_id)
                targets = [op] if (op is not None and op.project_id == project_id) else []
            else:
                targets = [op for op in self._active_ops.values() if op.project_id == project_id]
        killed: set[int] = set()
        cancelled_ids: list[str] = []
        for op in targets:
            op.cancel_event.set()
            cancelled_ids.append(op.op_id)
            for pid in op.snapshot_pids():
                terminate_pid_tree(pid)
                killed.add(pid)
            if project_id != "__global__":
                self.sse_hub.publish(project_id, "operation_cancel_requested", {"op_id": op.op_id, "kind": op.kind})
        return {
            "cancelled": bool(cancelled_ids),
            "operation_ids": cancelled_ids,
            "killed_pids": sorted(killed),
        }

    def list_operations(self, project_id: str) -> list[dict[str, Any]]:
        with self.lock:
            return [op.to_summary() for op in self._active_ops.values() if op.project_id == project_id]

    # ---- 5-minute confirmation auto-advance countdown ----

    def _schedule_timer_locked(self, state: _ConfirmTimerState) -> None:
        if state.timer is not None:
            state.timer.cancel()
        delay = max(0.01, state.remaining_s)
        state.started_monotonic = time.monotonic()
        state.state = "running"

        def _fire() -> None:
            callback: Callable[[str, str], None] | None = None
            unit = state.unit
            with self.lock:
                current = self._confirm_timers.get(state.project_id)
                if current is not state or current.state != "running":
                    return
                current.remaining_s = 0.0
                current.state = "expired"
                current.timer = None
                self._confirm_timers.pop(state.project_id, None)
                callback = current.on_expire
            self.sse_hub.publish(state.project_id, "confirm_countdown", state.to_payload())
            if callback is not None:
                try:
                    callback(state.project_id, unit)
                except Exception:
                    logger.exception("Auto-confirm callback failed for %s (%s)", state.project_id, unit)

        timer = threading.Timer(delay, _fire)
        timer.daemon = True
        state.timer = timer
        timer.start()

    def start_confirm_countdown(
        self,
        project_id: str,
        unit: str,
        *,
        on_expire: Callable[[str, str], None],
        timeout_s: float | None = None,
    ) -> dict[str, Any]:
        """Start or reset the confirmation auto-advance countdown for a paused unit."""
        duration = max(0.05, float(timeout_s if timeout_s is not None else self.confirm_timeout_s))
        with self.lock:
            prev = self._confirm_timers.pop(project_id, None)
            if prev is not None and prev.timer is not None:
                prev.timer.cancel()
            state = _ConfirmTimerState(
                project_id=project_id,
                unit=unit,
                total_s=duration,
                remaining_s=duration,
                state="running",
                on_expire=on_expire,
            )
            self._confirm_timers[project_id] = state
            self._schedule_timer_locked(state)
            payload = state.to_payload()
        self.sse_hub.publish(project_id, "confirm_countdown", payload)
        return payload

    def pause_confirm_countdown(self, project_id: str, *, reason: str = "discussion_active") -> dict[str, Any] | None:
        """Pause a running confirmation countdown so user exploration does not trigger auto-advance."""
        with self.lock:
            state = self._confirm_timers.get(project_id)
            if state is None or state.state != "running":
                return state.to_payload() if state is not None else None
            state.remaining_s = state.compute_remaining()
            if state.timer is not None:
                state.timer.cancel()
                state.timer = None
            state.state = "paused"
            state.reason = reason
            payload = state.to_payload()
        self.sse_hub.publish(project_id, "confirm_countdown", payload)
        return payload

    def resume_confirm_countdown(self, project_id: str, *, reason: str = "discussion_ended") -> dict[str, Any] | None:
        """Resume a paused confirmation countdown with its remaining budget."""
        with self.lock:
            state = self._confirm_timers.get(project_id)
            if state is None or state.state != "paused":
                return state.to_payload() if state is not None else None
            state.reason = reason
            self._schedule_timer_locked(state)
            payload = state.to_payload()
        self.sse_hub.publish(project_id, "confirm_countdown", payload)
        return payload

    def reset_confirm_countdown(self, project_id: str, *, timeout_s: float | None = None) -> dict[str, Any] | None:
        """Reset an existing confirmation countdown back to full duration after a committed edit."""
        with self.lock:
            state = self._confirm_timers.get(project_id)
            if state is None:
                return None
            duration = max(0.05, float(timeout_s if timeout_s is not None else state.total_s))
            state.total_s = duration
            state.remaining_s = duration
            state.reason = "post_commit_reset"
            self._schedule_timer_locked(state)
            payload = state.to_payload()
        self.sse_hub.publish(project_id, "confirm_countdown", payload)
        return payload

    def cancel_confirm_countdown(self, project_id: str, *, reason: str = "confirmed") -> dict[str, Any] | None:
        """Cancel and remove any pending confirmation countdown."""
        with self.lock:
            state = self._confirm_timers.pop(project_id, None)
            if state is None:
                return None
            if state.timer is not None:
                state.timer.cancel()
                state.timer = None
            state.remaining_s = 0.0
            state.state = "cancelled"
            state.reason = reason
            payload = state.to_payload()
        self.sse_hub.publish(project_id, "confirm_countdown", payload)
        return payload

    def countdown_snapshot(self, project_id: str) -> dict[str, Any] | None:
        with self.lock:
            state = self._confirm_timers.get(project_id)
            return state.to_payload() if state is not None else None

    # ---- Application shutdown ----

    def shutdown_all(
        self,
        *,
        on_run_stopped: Callable[[str], None] | None = None,
        timeout_s: float = 8.0,
    ) -> None:
        """Cancel all timers, active operations, and active pipeline runs during server shutdown."""
        with self.lock:
            timers = list(self._confirm_timers.values())
            self._confirm_timers.clear()
            ops = list(self._active_ops.values())
            runs = list(self._active_runs.values())

        for tstate in timers:
            if tstate.timer is not None:
                tstate.timer.cancel()

        for op in ops:
            op.cancel_event.set()
            for pid in op.snapshot_pids():
                terminate_pid_tree(pid)

        deadline = time.monotonic() + max(0.5, float(timeout_s))
        for op in ops:
            if op.thread is not None and op.thread.is_alive():
                remaining = max(0.0, deadline - time.monotonic())
                op.thread.join(timeout=remaining)

        if not runs:
            return
        for entry in runs:
            try:
                self.terminate_active_run(entry)
            except Exception:
                logger.exception("Failed to terminate active run for project %s during shutdown", entry.project_id)

        for entry in runs:
            remaining = max(0.0, deadline - time.monotonic())
            if entry.thread is not None and entry.thread.is_alive():
                entry.thread.join(timeout=remaining)
            if entry.thread is not None and entry.thread.is_alive():
                logger.warning(
                    "Worker thread for project %s did not finish before shutdown timeout; keeping .run.lock",
                    entry.project_id,
                )
                continue
            if on_run_stopped is not None:
                on_run_stopped(entry.project_id)
            entry.lock.release()
            with self.lock:
                if self._active_runs.get(entry.project_id) is entry:
                    self._active_runs.pop(entry.project_id, None)
