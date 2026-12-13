"""Default FastAPI workflow hooks wiring OrchestratorEngine, FocusPatch, Custody, and Assistant."""

from __future__ import annotations

import json
import logging
import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from fastapi import HTTPException

from api.services.provider_credentials import read_profile_credential
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.contracts.state_io import CorruptStateFileError
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.lifecycle import UnitCancelledError
from core.orchestrator.run_lock import (
    WorkspaceBusyError,
    WorkspaceRunLock,
    inspect_run_lock,
    reconcile_stale_run_lock,
)
from core.patch.assistant import WorkspaceAssistant
from core.patch.focus_patch import FocusPatchEngine, RevisionMismatchError
from core.patch.intervention import load_decisions, record_intervention
from core.patch.versions import VersionStore
from core.runner.profile_router import load_model_profile
from core.runner.task_registry import TaskRegistry, terminate_pid_tree
from core.workspace.manager import WorkspaceManager

logger = logging.getLogger(__name__)


@dataclass
class _ActiveRun:
    """In-process handle for a running workspace pipeline worker thread."""

    project_id: str
    run_id: str
    start_unit: str
    cancel_event: threading.Event
    lock: WorkspaceRunLock
    thread: threading.Thread | None = None
    engine: OrchestratorEngine | None = None
    child_pids: set[int] = field(default_factory=set)
    done_emitted: bool = False


def _load_profile(app_paths: AppPaths) -> ModelProfile:
    """Load config/model_profile.json fail-closed so corrupt configuration never silently degrades."""
    return load_model_profile(app_paths)


def _corrupt_http_error(exc: CorruptStateFileError) -> HTTPException:
    return HTTPException(
        status_code=500,
        detail={
            "code": "corrupt_state_file",
            "degraded": True,
            "message": str(exc),
            "file": exc.path.name,
            "backup": exc.backup_path.name if exc.backup_path else "",
        },
    )


def build_default_workflow_hooks(
    app_paths: AppPaths,
    workspace_manager: WorkspaceManager,
    sse_hub: SSEHub,
) -> dict[str, Any]:
    """Build live workflow hook callbacks mounted onto FastAPI app.state.workflow_hooks."""
    active_runs: dict[str, _ActiveRun] = {}
    run_lock = threading.RLock()
    active_edits: set[str] = set()

    def _in_process_active(pid: str) -> _ActiveRun | None:
        entry = active_runs.get(pid)
        if entry is not None and entry.thread is not None and entry.thread.is_alive():
            return entry
        return None

    def _running_ledger_units(pid: str) -> list[str]:
        ws = workspace_manager.workspace_paths(pid)
        return sorted(u for u, cp in UnitLedger(ws).load().units.items() if cp.status == "running")

    def _running(pid: str) -> bool:
        if pid in active_edits or _in_process_active(pid) is not None:
            return True
        ws = workspace_manager.workspace_paths(pid)
        status = inspect_run_lock(ws)
        return status.locked and status.owner_alive

    def _has_unreconciled(pid: str) -> bool:
        if pid in active_edits or _in_process_active(pid) is not None:
            return False
        ws = workspace_manager.workspace_paths(pid)
        status = inspect_run_lock(ws)
        if status.locked and not status.owner_alive:
            return True
        return bool(_running_ledger_units(pid))

    def _exclusive(fn):
        def wrapped(project_id: str, payload: dict[str, Any]):
            with run_lock:
                if _running(project_id):
                    raise HTTPException(409, "工作区正在运行，请等待当前任务结束。")
                if _has_unreconciled(project_id):
                    raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再继续。")
                active_edits.add(project_id)
            try:
                return fn(project_id, payload)
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            finally:
                with run_lock:
                    active_edits.discard(project_id)
        return wrapped

    def _make_engine(
        project_id: str,
        *,
        cancel_event: threading.Event | None = None,
        ws_lock: WorkspaceRunLock | None = None,
        on_process_start: Any = None,
        on_process_exit: Any = None,
    ) -> OrchestratorEngine:
        ws = workspace_manager.workspace_paths(project_id)
        profile = _load_profile(app_paths)
        api_key = read_profile_credential(app_paths, profile)
        return OrchestratorEngine(
            ws,
            profile,
            api_key,
            project_id=project_id,
            app_paths=app_paths,
            event_publisher=sse_hub.publish,
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
            run_lock=ws_lock,
        )

    def _terminate_active_run(active: _ActiveRun) -> list[int]:
        active.cancel_event.set()
        killed: set[int] = set()
        if active.engine is not None:
            killed.update(active.engine.cancel())
        with run_lock:
            tracked = set(active.child_pids)
        tracked.update(active.lock.snapshot_child_pids())
        for pid in sorted(tracked):
            if pid > 0:
                terminate_pid_tree(pid)
                killed.add(pid)
        ws = workspace_manager.workspace_paths(active.project_id)
        bg_dir = ws.tmp_dir / "bg_tasks"
        if (bg_dir / "registry.json").is_file():
            TaskRegistry(bg_dir).kill_all_running()
        return sorted(killed)

    def _corrupt_entry(exc: CorruptStateFileError) -> dict[str, str]:
        return {
            "file": exc.path.name,
            "backup": exc.backup_path.name if exc.backup_path else "",
            "message": str(exc),
        }

    def _try_running_ledger_units(pid: str) -> tuple[list[str], dict[str, str] | None]:
        try:
            return _running_ledger_units(pid), None
        except CorruptStateFileError as exc:
            return [], _corrupt_entry(exc)

    def _mark_running_units_cancelled(project_id: str, note: str) -> list[str]:
        ws = workspace_manager.workspace_paths(project_id)
        ledger = UnitLedger(ws)
        running_units = sorted(u for u, cp in ledger.load().units.items() if cp.status == "running")
        for unit in running_units:
            ledger.update(unit, status="cancelled", notes=note)
            sse_hub.publish(project_id, "unit_status", {"unit": unit, "status": "cancelled", "message": note})
        return running_units

    def _try_mark_running_units_cancelled(project_id: str, note: str) -> tuple[list[str], dict[str, str] | None]:
        try:
            return _mark_running_units_cancelled(project_id, note), None
        except CorruptStateFileError as exc:
            return [], _corrupt_entry(exc)

    def hook_run(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        meta = workspace_manager.get_workspace(project_id)
        start_unit = str(payload.get("start_unit") or "U1").upper()
        confirm_mode = str(payload.get("u1_confirm_mode") or meta.u1_confirm_mode or "manual")

        with run_lock:
            if start_unit not in ("U1", "U2", "U3", "U4", "U5") or confirm_mode not in ("auto", "manual"):
                raise HTTPException(422, "无效的执行单元或确认模式。")
            ws = workspace_manager.workspace_paths(project_id)
            try:
                _load_profile(app_paths)
                load_decisions(ws)
                UnitLedger(ws).load()
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            if _running(project_id):
                raise HTTPException(409, "工作区正在运行，请等待当前任务结束。")
            if _has_unreconciled(project_id):
                raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再启动。")

            ws_lock = WorkspaceRunLock(ws, unit=start_unit)
            try:
                ws_lock.acquire()
            except WorkspaceBusyError as exc:
                raise HTTPException(409, str(exc)) from exc

            cancel_event = threading.Event()
            active = _ActiveRun(
                project_id=project_id,
                run_id=ws_lock.run_id,
                start_unit=start_unit,
                cancel_event=cancel_event,
                lock=ws_lock,
            )

            def _on_pid_start(child_pid: int) -> None:
                with run_lock:
                    active.child_pids.add(child_pid)

            def _on_pid_exit(child_pid: int) -> None:
                with run_lock:
                    active.child_pids.discard(child_pid)

            def _worker() -> None:
                try:
                    if cancel_event.is_set():
                        UnitLedger(ws).update(start_unit, status="cancelled", notes="任务已取消")
                        sse_hub.publish(project_id, "unit_status", {"unit": start_unit, "status": "cancelled", "message": "任务已取消"})
                        return
                    engine = _make_engine(
                        project_id,
                        cancel_event=cancel_event,
                        ws_lock=ws_lock,
                        on_process_start=_on_pid_start,
                        on_process_exit=_on_pid_exit,
                    )
                    with run_lock:
                        active.engine = engine
                    if cancel_event.is_set():
                        engine.cancel()
                        UnitLedger(ws).update(start_unit, status="cancelled", notes="任务已取消")
                        sse_hub.publish(project_id, "unit_status", {"unit": start_unit, "status": "cancelled", "message": "任务已取消"})
                        return
                    engine.run_pipeline(start_unit=start_unit, confirm_mode=confirm_mode)  # type: ignore[arg-type]
                except UnitCancelledError:
                    _try_mark_running_units_cancelled(project_id, "任务已取消")
                except Exception as exc:
                    if cancel_event.is_set():
                        _try_mark_running_units_cancelled(project_id, "任务已取消")
                    else:
                        logger.exception("Workflow pipeline execution failed for project %s (unit=%s)", project_id, start_unit)
                        error_code = (
                            "corrupt_state_file"
                            if isinstance(exc, CorruptStateFileError)
                            else "workflow_execution_failed"
                        )
                        message = str(exc) if isinstance(exc, CorruptStateFileError) else "工作流启动或执行失败，请检查模型与工作区配置并查看后台日志。"
                        ledger = UnitLedger(ws)
                        failed = start_unit
                        try:
                            failed = next((u for u, cp in ledger.load().units.items() if cp.status == "running"), start_unit)
                            ledger.update(failed, status="failed", notes=message)
                        except CorruptStateFileError:
                            logger.warning("Skipping ledger failure update because unit_ledger.json is corrupt for %s", project_id)
                        sse_hub.publish(
                            project_id,
                            "unit_status",
                            {"unit": failed, "status": "failed", "error_code": error_code, "error": message},
                        )
                finally:
                    ws_lock.release()
                    should_emit = False
                    with run_lock:
                        if active_runs.get(project_id) is active:
                            active_runs.pop(project_id, None)
                        if not active.done_emitted:
                            active.done_emitted = True
                            should_emit = True
                    if should_emit:
                        sse_hub.publish(
                            project_id,
                            "workflow_done",
                            {"running": False, "cancelled": cancel_event.is_set()},
                        )

            t = threading.Thread(target=_worker, name=f"nma-run-{project_id}", daemon=True)
            active.thread = t
            active_runs[project_id] = active
            t.start()
        return {
            "accepted": True,
            "project_id": project_id,
            "run_id": ws_lock.run_id,
            "start_unit": start_unit,
            "confirm_mode": confirm_mode,
        }

    def hook_cancel(project_id: str, _payload: dict[str, Any]) -> dict[str, Any]:
        reconciling_stale = False
        with run_lock:
            active = _in_process_active(project_id)
            if active is None:
                if project_id in active_edits:
                    raise HTTPException(409, "当前有局部修订或助手操作正在执行，请等待其结束后再试。")
                active_edits.add(project_id)
                reconciling_stale = True

        if active is not None:
            pre_running, corrupt_info = _try_running_ledger_units(project_id)
            killed_pids = _terminate_active_run(active)
            if active.thread is not None:
                active.thread.join(timeout=5.0)
            still_alive = active.thread is not None and active.thread.is_alive()
            if still_alive:
                return {
                    "accepted": True,
                    "cancelled": True,
                    "still_stopping": True,
                    "project_id": project_id,
                    "run_id": active.run_id,
                    "killed_pids": killed_pids,
                    "cancelled_units": [],
                }
            updated_units, post_corrupt = _try_mark_running_units_cancelled(project_id, "任务已取消")
            corrupt_info = post_corrupt or corrupt_info
            cancelled_set = set(updated_units)
            if pre_running and corrupt_info is None:
                ws = workspace_manager.workspace_paths(project_id)
                try:
                    ledger_units = UnitLedger(ws).load().units
                    for u in pre_running:
                        if u in ledger_units and ledger_units[u].status == "cancelled":
                            cancelled_set.add(u)
                except CorruptStateFileError as exc:
                    corrupt_info = _corrupt_entry(exc)
            active.lock.release()
            should_emit = False
            with run_lock:
                if active_runs.get(project_id) is active:
                    active_runs.pop(project_id, None)
                if not active.done_emitted:
                    active.done_emitted = True
                    should_emit = True
            if should_emit:
                sse_hub.publish(project_id, "workflow_done", {"running": False, "cancelled": True})
            res_active: dict[str, Any] = {
                "accepted": True,
                "cancelled": True,
                "project_id": project_id,
                "run_id": active.run_id,
                "killed_pids": killed_pids,
                "cancelled_units": sorted(cancelled_set),
            }
            if corrupt_info is not None:
                res_active["degraded"] = True
                res_active["corrupt_files"] = [corrupt_info]
            return res_active

        try:
            ws = workspace_manager.workspace_paths(project_id)
            status = inspect_run_lock(ws)
            running_units, corrupt_info = _try_running_ledger_units(project_id)
            if status.locked or running_units:
                try:
                    rec = reconcile_stale_run_lock(ws)
                except WorkspaceBusyError as exc:
                    raise HTTPException(409, str(exc)) from exc
                cancelled_units: list[str] = []
                if corrupt_info is None:
                    cancelled_units, corrupt_info = _try_mark_running_units_cancelled(
                        project_id, "上次任务未正常收尾，已取消清理"
                    )
                sse_hub.publish(project_id, "workflow_done", {"running": False, "cancelled": True})
                res_stale: dict[str, Any] = {
                    "accepted": True,
                    "cancelled": True,
                    "recovered_stale": True,
                    "project_id": project_id,
                    "run_id": rec["previous_run_id"],
                    "killed_pids": rec["killed_pids"],
                    "cancelled_units": cancelled_units,
                }
                if corrupt_info is not None:
                    res_stale["degraded"] = True
                    res_stale["corrupt_files"] = [corrupt_info]
                return res_stale

            res_idle: dict[str, Any] = {
                "accepted": True,
                "cancelled": False,
                "already_stopped": True,
                "project_id": project_id,
                "killed_pids": [],
                "cancelled_units": [],
            }
            if corrupt_info is not None:
                res_idle["degraded"] = True
                res_idle["corrupt_files"] = [corrupt_info]
            return res_idle
        finally:
            if reconciling_stale:
                with run_lock:
                    active_edits.discard(project_id)

    def shutdown_all(timeout_s: float = 8.0) -> None:
        """Cancel and join all active in-process runs during application shutdown."""
        with run_lock:
            entries = list(active_runs.values())
        if not entries:
            return
        for entry in entries:
            _terminate_active_run(entry)
        deadline = time.monotonic() + max(0.5, float(timeout_s))
        for entry in entries:
            remaining = max(0.0, deadline - time.monotonic())
            if entry.thread is not None and entry.thread.is_alive():
                entry.thread.join(timeout=remaining)
            if entry.thread is not None and entry.thread.is_alive():
                logger.warning(
                    "Worker thread for project %s did not finish before shutdown timeout; keeping .run.lock",
                    entry.project_id,
                )
                continue
            _try_mark_running_units_cancelled(entry.project_id, "服务关闭，任务已中止")
            entry.lock.release()
            with run_lock:
                if active_runs.get(entry.project_id) is entry:
                    active_runs.pop(entry.project_id, None)

    def hook_confirm(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        unit = str(payload.get("unit") or "U1").upper()
        approved = bool(payload.get("approved", True))
        notes = str(payload.get("notes") or "")
        with run_lock:
            if _running(project_id):
                raise HTTPException(409, "请等待当前任务结束。")
            try:
                if _has_unreconciled(project_id):
                    raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再确认。")
                res = _make_engine(project_id).confirm_unit(unit, approved=approved, notes=notes)
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
            if approved:
                following = "U2" if unit == "U1" else "U3"
                hook_run(project_id, {"start_unit": following, "u1_confirm_mode": "manual"})
                res["continued_from"] = following
        return {"accepted": True, "project_id": project_id, **res}

    def hook_intervene(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        if "id" in payload and "timestamp" in payload:
            unit = payload.get("unit")
            scheduled = False
            with run_lock:
                try:
                    paused = unit in ("U1", "U2") and UnitLedger(ws).get(unit).status == "paused_confirm"
                except CorruptStateFileError as exc:
                    raise _corrupt_http_error(exc) from exc
                if paused:
                    try:
                        scheduled = bool(hook_run(project_id, {"start_unit": unit, "u1_confirm_mode": "manual"})["accepted"])
                    except HTTPException:
                        scheduled = False
            return {"recorded": True, "entry": payload, "scheduled": scheduled}
        try:
            entry = record_intervention(
                ws,
                unit=str(payload.get("unit") or "U2"),
                user_raw_text=str(payload.get("user_raw_text") or ""),
                scope=payload.get("scope") or [],
                accepted=payload.get("accepted") or [],
                rejected=payload.get("rejected") or [],
            )
        except CorruptStateFileError as exc:
            raise _corrupt_http_error(exc) from exc
        return {"recorded": True, "entry": entry.model_dump(mode="json")}

    def hook_focus_patch(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        fpe = FocusPatchEngine(ws)
        targets = payload.get("target_nodes") or []
        instruction = str(payload.get("instruction") or "")
        confirmed = bool(payload.get("confirmed", False))
        expected_rev = str(payload.get("proposal_revision") or "")

        if not confirmed:
            proposal = fpe.propose(targets, instruction=instruction)
            sse_hub.publish(project_id, "focus_patch_proposal", proposal.__dict__)
            return {"accepted": True, "mode": "proposal", "proposal": proposal.__dict__}

        engine = _make_engine(project_id)

        def _scoped_unit(unit_id: Any, scope: list[str], locked: list[str], instr: str) -> bool:
            res = engine.run_unit(
                unit_id,
                confirm_mode="auto",
                focus_scope=scope,
                locked_paths=locked,
                task_instruction=instr,
                force=True,
            )
            return res.status in ("passed", "skipped")

        try:
            result = fpe.execute(
                target_nodes=targets,
                instruction=instruction,
                expected_revision=expected_rev,
                unit_executor=_scoped_unit,
            )
        except RevisionMismatchError as exc:
            return {"accepted": False, "error": str(exc), "stale_revision": True}

        sse_hub.publish(project_id, "focus_patch_result", result.__dict__)
        return {"accepted": result.ok, "mode": "executed", "result": result.__dict__}

    def hook_undo(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        patch_id = str(payload.get("patch_id") or "")
        res = VersionStore(ws).undo_patch(patch_id)
        sse_hub.publish(project_id, "patch_undone", res.__dict__)
        return {"accepted": res.ok, "result": res.__dict__}

    def hook_assistant(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        profile = _load_profile(app_paths)
        api_key = read_profile_credential(app_paths, profile)
        assistant = WorkspaceAssistant(ws, profile, api_key, project_id=project_id, app_paths=app_paths)
        reply = assistant.chat(str(payload.get("message") or ""))
        return {"accepted": reply.ok, "reply": reply.reply, "session_id": reply.session_id, "error": reply.error}

    def hook_figure_redo(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        from core.figures.redraw import redraw_figure

        ws = workspace_manager.workspace_paths(project_id)
        profile = _load_profile(app_paths)
        try:
            api_key = read_profile_credential(app_paths, profile) if payload.get("instruction") else ""
            result = redraw_figure(ws, app_paths, project_id, payload, profile, api_key)
        except (ValueError, OSError, RuntimeError, SyntaxError, subprocess.TimeoutExpired) as exc:
            return {"accepted": False, "error": str(exc)}
        if result["accepted"]:
            event = "figure_adopted" if payload.get("adopt") else "figure_sandbox_created"
            sse_hub.publish(project_id, event, {"fig_id": payload.get("fig_id"), "mode": result.get("mode")})
        return result

    def hook_status(project_id: str, _payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        corrupt_files: list[dict[str, str]] = []
        try:
            ledger = UnitLedger(ws).load()
        except CorruptStateFileError as exc:
            corrupt_files.append({"file": exc.path.name, "backup": exc.backup_path.name if exc.backup_path else "", "message": str(exc)})
            from core.orchestrator.ledger import UnitLedgerData

            ledger = UnitLedgerData()
        try:
            load_decisions(ws)
        except CorruptStateFileError as exc:
            corrupt_files.append({"file": exc.path.name, "backup": exc.backup_path.name if exc.backup_path else "", "message": str(exc)})
        snaps = VersionStore(ws).list_snapshots()
        lock_status = inspect_run_lock(ws)
        pending = next((u for u, cp in ledger.units.items() if cp.status == "paused_confirm"), None)
        preview = ws.intake_report_md if pending == "U1" else ws.reports_dir / "MODEL_DESIGN.md"
        summary = preview.read_text(encoding="utf-8-sig")[:1500] if pending and preview.is_file() else ""
        return {
            "running": _running(project_id),
            "unreconciled_run": False if corrupt_files else _has_unreconciled(project_id),
            "degraded": bool(corrupt_files),
            "corrupt_files": corrupt_files,
            "active_run_id": lock_status.record.run_id if lock_status.record else "",
            "confirmation_summary": summary,
            "project_id": project_id,
            "units": {k: v.model_dump(mode="json") for k, v in ledger.units.items()},
            "snapshots": snaps[:10],
        }

    return {
        "run": hook_run,
        "cancel": hook_cancel,
        "confirm": hook_confirm,
        "intervene": hook_intervene,
        "focus_patch": _exclusive(hook_focus_patch),
        "undo": _exclusive(hook_undo),
        "assistant": _exclusive(hook_assistant),
        "figure_redo": _exclusive(hook_figure_redo),
        "status": hook_status,
        "_shutdown": shutdown_all,
    }
