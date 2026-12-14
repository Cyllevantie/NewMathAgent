"""Strongly typed workflow orchestration, focus-patch, figure-redraw, and discussion service."""

from __future__ import annotations

import json
import logging
import subprocess
import threading
from typing import Any, Callable

from fastapi import HTTPException

from api.services.provider_credentials import CredentialScopeError, read_profile_credential
from api.services.run_coordinator import ActiveOperation, ActiveRun, RunCoordinator
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, UnitId
from core.contracts.state_io import CorruptStateFileError
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.ledger import UnitLedger, UnitLedgerData
from core.orchestrator.message_bus import MessageBus
from core.orchestrator.run_lock import (
    WorkspaceBusyError,
    WorkspaceRunLock,
    inspect_run_lock,
    reconcile_stale_run_lock,
)
from core.patch.assistant import WorkspaceAssistant
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
from core.patch.focus_patch import FocusPatchEngine, RevisionMismatchError
from core.patch.intervention import load_decisions, record_intervention
from core.patch.versions import VersionStore
from core.runner.profile_router import load_model_profile
from core.workspace.manager import WorkspaceManager
from core.workspace.store import CorruptFileInfo, WorkspaceStore

logger = logging.getLogger(__name__)


def _corrupt_http_error(exc: CorruptStateFileError) -> HTTPException:
    info = CorruptFileInfo.from_error(exc)
    return HTTPException(
        status_code=500,
        detail={
            "code": "corrupt_state_file",
            "degraded": True,
            "message": info.message,
            "file": info.file,
            "backup": info.backup,
        },
    )


class WorkflowService:
    """Typed service coordinating workflow runs, localized edits, and front-desk discussion epochs."""

    def __init__(
        self,
        app_paths: AppPaths,
        workspace_manager: WorkspaceManager,
        sse_hub: SSEHub,
        coordinator: RunCoordinator | None = None,
        *,
        engine_factory: Callable[[], type[OrchestratorEngine]] | None = None,
        focus_patch_factory: Callable[[], type[FocusPatchEngine]] | None = None,
        assistant_factory: Callable[[], type[WorkspaceAssistant]] | None = None,
        discussion_factory: Callable[[], type[DiscussionSubAgent]] | None = None,
    ) -> None:
        self.app_paths = app_paths
        self.workspace_manager = workspace_manager
        self.sse_hub = sse_hub
        self.coordinator = coordinator or RunCoordinator(workspace_manager, sse_hub)
        self._engine_factory = engine_factory or (lambda: OrchestratorEngine)
        self._focus_patch_factory = focus_patch_factory or (lambda: FocusPatchEngine)
        self._assistant_factory = assistant_factory or (lambda: WorkspaceAssistant)
        self._discussion_factory = discussion_factory or (lambda: DiscussionSubAgent)

    def _load_profile(self) -> ModelProfile:
        return load_model_profile(self.app_paths)

    def _store(self, project_id: str) -> WorkspaceStore:
        return WorkspaceStore(self.workspace_manager.workspace_paths(project_id))

    def _try_running_ledger_units(self, project_id: str) -> tuple[list[str], dict[str, str] | None]:
        try:
            return self._store(project_id).running_units(), None
        except CorruptStateFileError as exc:
            return [], CorruptFileInfo.from_error(exc).to_dict()

    def _mark_running_units_cancelled(self, project_id: str, note: str) -> list[str]:
        ws = self.workspace_manager.workspace_paths(project_id)
        ledger = UnitLedger(ws)
        running_units = sorted(u for u, cp in ledger.load().units.items() if cp.status == "running")
        for unit in running_units:
            ledger.update(unit, status="cancelled", notes=note)
            self.sse_hub.publish(project_id, "unit_status", {"unit": unit, "status": "cancelled", "message": note})
        return running_units

    def _try_mark_running_units_cancelled(self, project_id: str, note: str) -> tuple[list[str], dict[str, str] | None]:
        try:
            return self._mark_running_units_cancelled(project_id, note), None
        except CorruptStateFileError as exc:
            return [], CorruptFileInfo.from_error(exc).to_dict()

    def _auto_confirm_after_timeout(self, project_id: str, unit: str) -> None:
        """Auto-approve a paused confirmation unit once the 5-minute countdown expires untouched."""
        try:
            ws = self.workspace_manager.workspace_paths(project_id)
            if UnitLedger(ws).get(unit).status != "paused_confirm":
                return
            self.confirm_unit(
                project_id,
                {"unit": unit, "approved": True, "notes": "5分钟确认倒计时结束，自动进入下一阶段"},
            )
        except HTTPException:
            logger.info("Skipping auto-confirm for %s (%s): workspace busy or state changed", project_id, unit)

    def _make_event_publisher(self, project_id: str) -> Callable[[str, str, dict[str, Any]], None]:
        def _publish(pid: str, event_type: str, payload: dict[str, Any]) -> None:
            self.sse_hub.publish(pid, event_type, payload)
            if event_type == "confirm_required":
                unit = str(payload.get("unit") or "").upper()
                if unit in ("U1", "U2"):
                    self.coordinator.start_confirm_countdown(
                        pid,
                        unit,
                        on_expire=self._auto_confirm_after_timeout,
                    )
            elif event_type == "unit_status" and payload.get("status") == "running":
                unit = str(payload.get("unit") or "").upper()
                if unit in ("U1", "U2", "U3", "U4", "U5"):
                    if self.coordinator.has_active_operation(
                        pid, ("discussion_chat", "discussion_commit", "discussion_reset")
                    ):
                        return
                    try:
                        ws = self.workspace_manager.workspace_paths(pid)
                        sub = self._discussion_factory()(ws, ModelProfile(), "", project_id=pid, app_paths=self.app_paths)
                        sub.maybe_recycle_on_stage_advance(unit)  # type: ignore[arg-type]
                    except Exception:
                        logger.debug("Skipping stage-advance epoch recycle for %s", pid, exc_info=True)

        return _publish

    def _make_engine(
        self,
        project_id: str,
        *,
        cancel_event: threading.Event | None = None,
        ws_lock: WorkspaceRunLock | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
    ) -> OrchestratorEngine:
        ws = self.workspace_manager.workspace_paths(project_id)
        profile = self._load_profile()
        api_key = read_profile_credential(self.app_paths, profile)
        engine_cls = self._engine_factory()
        return engine_cls(
            ws,
            profile,
            api_key,
            project_id=project_id,
            app_paths=self.app_paths,
            event_publisher=self._make_event_publisher(project_id),
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
            run_lock=ws_lock,
        )

    def _run_exclusive_op(
        self,
        project_id: str,
        kind: str,
        fn: Callable[[ActiveOperation], dict[str, Any]],
    ) -> dict[str, Any]:
        with self.coordinator.lock:
            if self.coordinator.is_workspace_running(project_id):
                raise HTTPException(409, "工作区正在运行，请等待当前任务结束。")
            try:
                if self.coordinator.has_unreconciled_run(project_id):
                    raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再继续。")
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            op = self.coordinator.begin_operation(project_id, kind, exclusive=True)
        try:
            result = fn(op)
            self.coordinator.end_operation(op, ok=True)
            return result
        except UnitCancelledError as exc:
            self.coordinator.end_operation(op, ok=False, cancelled=True)
            return {"accepted": False, "cancelled": True, "op_id": op.op_id, "error": str(exc)}
        except CorruptStateFileError as exc:
            self.coordinator.end_operation(op, ok=False, error=str(exc))
            raise _corrupt_http_error(exc) from exc
        except ValueError as exc:
            self.coordinator.end_operation(op, ok=False, error=str(exc))
            raise HTTPException(422, str(exc)) from exc
        except HTTPException:
            self.coordinator.end_operation(op, ok=False)
            raise
        except Exception as exc:
            self.coordinator.end_operation(op, ok=False, error=type(exc).__name__)
            raise

    # ---- Pipeline run / cancel / confirm / intervene ----

    def start_run(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        meta = self.workspace_manager.get_workspace(project_id)
        start_unit = str(payload.get("start_unit") or "U1").upper()
        confirm_mode = str(payload.get("u1_confirm_mode") or meta.u1_confirm_mode or "manual")

        with self.coordinator.lock:
            if start_unit not in ("U1", "U2", "U3", "U4", "U5") or confirm_mode not in ("auto", "manual"):
                raise HTTPException(422, "无效的执行单元或确认模式。")
            ws = self.workspace_manager.workspace_paths(project_id)
            try:
                self._load_profile()
                self._store(project_id).preflight_validate()
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            if self.coordinator.is_workspace_running(project_id):
                raise HTTPException(409, "工作区正在运行，请等待当前任务结束。")
            if self.coordinator.has_unreconciled_run(project_id):
                raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再启动。")

            self.coordinator.cancel_confirm_countdown(project_id, reason="run_started")
            ws_lock = WorkspaceRunLock(ws, unit=start_unit)
            try:
                ws_lock.acquire()
            except WorkspaceBusyError as exc:
                raise HTTPException(409, str(exc)) from exc

            cancel_event = threading.Event()
            active = ActiveRun(
                project_id=project_id,
                run_id=ws_lock.run_id,
                start_unit=start_unit,
                cancel_event=cancel_event,
                lock=ws_lock,
            )

            def _worker() -> None:
                try:
                    if cancel_event.is_set():
                        UnitLedger(ws).update(start_unit, status="cancelled", notes="任务已取消")
                        self.sse_hub.publish(
                            project_id, "unit_status", {"unit": start_unit, "status": "cancelled", "message": "任务已取消"}
                        )
                        return
                    engine = self._make_engine(
                        project_id,
                        cancel_event=cancel_event,
                        ws_lock=ws_lock,
                        on_process_start=lambda pid: self.coordinator.add_run_child_pid(active, pid),
                        on_process_exit=lambda pid: self.coordinator.remove_run_child_pid(active, pid),
                    )
                    with self.coordinator.lock:
                        active.engine = engine
                    if cancel_event.is_set():
                        engine.cancel()
                        UnitLedger(ws).update(start_unit, status="cancelled", notes="任务已取消")
                        self.sse_hub.publish(
                            project_id, "unit_status", {"unit": start_unit, "status": "cancelled", "message": "任务已取消"}
                        )
                        return
                    engine.run_pipeline(start_unit=start_unit, confirm_mode=confirm_mode)  # type: ignore[arg-type]
                except UnitCancelledError:
                    self._try_mark_running_units_cancelled(project_id, "任务已取消")
                except Exception as exc:
                    if cancel_event.is_set():
                        self._try_mark_running_units_cancelled(project_id, "任务已取消")
                    else:
                        logger.exception("Workflow pipeline execution failed for project %s (unit=%s)", project_id, start_unit)
                        error_code = (
                            "corrupt_state_file"
                            if isinstance(exc, CorruptStateFileError)
                            else "workflow_execution_failed"
                        )
                        message = (
                            str(exc)
                            if isinstance(exc, CorruptStateFileError)
                            else "工作流启动或执行失败，请检查模型与工作区配置并查看后台日志。"
                        )
                        ledger = UnitLedger(ws)
                        failed = start_unit
                        try:
                            failed = next((u for u, cp in ledger.load().units.items() if cp.status == "running"), start_unit)
                            ledger.update(failed, status="failed", notes=message)
                        except CorruptStateFileError:
                            logger.warning("Skipping ledger failure update because unit_ledger.json is corrupt for %s", project_id)
                        self.sse_hub.publish(
                            project_id,
                            "unit_status",
                            {"unit": failed, "status": "failed", "error_code": error_code, "error": message},
                        )
                finally:
                    ws_lock.release()
                    if self.coordinator.unregister_run(active):
                        self.sse_hub.publish(
                            project_id,
                            "workflow_done",
                            {"running": False, "cancelled": cancel_event.is_set()},
                        )

            worker = threading.Thread(target=_worker, name=f"nma-run-{project_id}", daemon=True)
            active.thread = worker
            self.coordinator.register_run(active)
            worker.start()

        return {
            "accepted": True,
            "project_id": project_id,
            "run_id": ws_lock.run_id,
            "start_unit": start_unit,
            "confirm_mode": confirm_mode,
        }

    def cancel_run(self, project_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        self.coordinator.cancel_confirm_countdown(project_id, reason="cancelled")
        reconcile_op: ActiveOperation | None = None
        with self.coordinator.lock:
            active = self.coordinator.in_process_active_run(project_id)
            if active is None:
                if self.coordinator.has_exclusive_operation(project_id):
                    raise HTTPException(409, "当前有局部修订或助手操作正在执行，请等待其结束后再试。")
                reconcile_op = self.coordinator.begin_operation(
                    project_id, "reconcile_cancel", exclusive=True, emit_sse=False
                )

        if active is not None:
            pre_running, corrupt_info = self._try_running_ledger_units(project_id)
            killed_pids = self.coordinator.terminate_active_run(active)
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
            # Guard post-join ledger update so a newly started run cannot be marked cancelled.
            with self.coordinator.lock:
                current_run = self.coordinator.in_process_active_run(project_id)
                same_run_or_idle = current_run is None or current_run is active
            if same_run_or_idle:
                updated_units, post_corrupt = self._try_mark_running_units_cancelled(project_id, "任务已取消")
            else:
                updated_units, post_corrupt = [], None
            corrupt_info = post_corrupt or corrupt_info
            cancelled_set = set(updated_units)
            if pre_running and corrupt_info is None:
                ws = self.workspace_manager.workspace_paths(project_id)
                try:
                    ledger_units = UnitLedger(ws).load().units
                    for u in pre_running:
                        if u in ledger_units and ledger_units[u].status == "cancelled":
                            cancelled_set.add(u)
                except CorruptStateFileError as exc:
                    corrupt_info = CorruptFileInfo.from_error(exc).to_dict()
            active.lock.release()
            if self.coordinator.unregister_run(active):
                self.sse_hub.publish(project_id, "workflow_done", {"running": False, "cancelled": True})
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
            ws = self.workspace_manager.workspace_paths(project_id)
            status = inspect_run_lock(ws)
            running_units, corrupt_info = self._try_running_ledger_units(project_id)
            if status.locked or running_units:
                try:
                    rec = reconcile_stale_run_lock(ws)
                except WorkspaceBusyError as exc:
                    raise HTTPException(409, str(exc)) from exc
                cancelled_units: list[str] = []
                if corrupt_info is None:
                    cancelled_units, corrupt_info = self._try_mark_running_units_cancelled(
                        project_id, "上次任务未正常收尾，已取消清理"
                    )
                self.sse_hub.publish(project_id, "workflow_done", {"running": False, "cancelled": True})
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
            if reconcile_op is not None:
                self.coordinator.end_operation(reconcile_op, ok=True, emit_sse=False)

    def confirm_unit(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        unit = str(payload.get("unit") or "U1").upper()
        approved = bool(payload.get("approved", True))
        notes = str(payload.get("notes") or "")
        with self.coordinator.lock:
            if self.coordinator.is_workspace_running(project_id):
                raise HTTPException(409, "请等待当前任务结束。")
            try:
                if self.coordinator.has_unreconciled_run(project_id):
                    raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再确认。")
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            confirm_op = self.coordinator.begin_operation(project_id, "confirm_unit", exclusive=True, emit_sse=False)
        try:
            try:
                res = self._make_engine(project_id).confirm_unit(unit, approved=approved, notes=notes)  # type: ignore[arg-type]
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
            self.coordinator.cancel_confirm_countdown(project_id, reason="approved" if approved else "rejected")
        finally:
            self.coordinator.end_operation(confirm_op, ok=True, emit_sse=False)

        if approved:
            following = "U2" if unit == "U1" else "U3"
            self.start_run(project_id, {"start_unit": following, "u1_confirm_mode": "manual"})
            res["continued_from"] = following
        return {"accepted": True, "project_id": project_id, **res}

    def intervene(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = self.workspace_manager.workspace_paths(project_id)
        if "id" in payload and "timestamp" in payload:
            unit = payload.get("unit")
            scheduled = False
            with self.coordinator.lock:
                try:
                    paused = unit in ("U1", "U2") and UnitLedger(ws).get(unit).status == "paused_confirm"
                except CorruptStateFileError as exc:
                    raise _corrupt_http_error(exc) from exc
                if paused:
                    try:
                        scheduled = bool(
                            self.start_run(project_id, {"start_unit": unit, "u1_confirm_mode": "manual"})["accepted"]
                        )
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

    # ---- Cancellable localized edit & redraw operations ----

    def focus_patch(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        def _exec(op: ActiveOperation) -> dict[str, Any]:
            ws = self.workspace_manager.workspace_paths(project_id)
            fpe = self._focus_patch_factory()(ws)
            targets = payload.get("target_nodes") or []
            instruction = str(payload.get("instruction") or "")
            confirmed = bool(payload.get("confirmed", False))
            expected_rev = str(payload.get("proposal_revision") or "")

            if not confirmed:
                proposal = fpe.propose(targets, instruction=instruction)
                self.sse_hub.publish(project_id, "focus_patch_proposal", proposal.__dict__)
                return {"accepted": True, "mode": "proposal", "op_id": op.op_id, "proposal": proposal.__dict__}

            engine = self._make_engine(
                project_id,
                cancel_event=op.cancel_event,
                on_process_start=op.register_pid,
                on_process_exit=op.unregister_pid,
            )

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
                    cancel_event=op.cancel_event,
                    on_process_start=op.register_pid,
                    on_process_exit=op.unregister_pid,
                    on_progress=lambda info: self.coordinator.emit_operation_progress(op, info),
                )
            except RevisionMismatchError as exc:
                return {"accepted": False, "error": str(exc), "stale_revision": True, "op_id": op.op_id}

            self.sse_hub.publish(project_id, "focus_patch_result", result.__dict__)
            return {"accepted": result.ok, "mode": "executed", "op_id": op.op_id, "result": result.__dict__}

        return self._run_exclusive_op(project_id, "focus_patch", _exec)

    def undo_patch(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        def _exec(op: ActiveOperation) -> dict[str, Any]:
            ws = self.workspace_manager.workspace_paths(project_id)
            patch_id = str(payload.get("patch_id") or "")
            res = VersionStore(ws).undo_patch(patch_id)
            self.sse_hub.publish(project_id, "patch_undone", res.__dict__)
            return {"accepted": res.ok, "op_id": op.op_id, "result": res.__dict__}

        return self._run_exclusive_op(project_id, "undo", _exec)

    def assistant_chat(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        def _exec(op: ActiveOperation) -> dict[str, Any]:
            ws = self.workspace_manager.workspace_paths(project_id)
            profile = self._load_profile()
            api_key = read_profile_credential(self.app_paths, profile)
            assistant = self._assistant_factory()(ws, profile, api_key, project_id=project_id, app_paths=self.app_paths)
            reply = assistant.chat(
                str(payload.get("message") or ""),
                cancel_event=op.cancel_event,
                on_process_start=op.register_pid,
                on_process_exit=op.unregister_pid,
            )
            return {
                "accepted": reply.ok,
                "op_id": op.op_id,
                "reply": reply.reply,
                "session_id": reply.session_id,
                "error": reply.error,
            }

        return self._run_exclusive_op(project_id, "assistant", _exec)

    def figure_redo(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        def _exec(op: ActiveOperation) -> dict[str, Any]:
            from core.figures.redraw import redraw_figure

            ws = self.workspace_manager.workspace_paths(project_id)
            profile = self._load_profile()
            try:
                api_key = read_profile_credential(self.app_paths, profile) if payload.get("instruction") else ""
                result = redraw_figure(
                    ws,
                    self.app_paths,
                    project_id,
                    payload,
                    profile,
                    api_key,
                    cancel_event=op.cancel_event,
                    on_process_start=op.register_pid,
                    on_process_exit=op.unregister_pid,
                )
            except UnitCancelledError:
                raise
            except (ValueError, OSError, RuntimeError, SyntaxError, subprocess.TimeoutExpired) as exc:
                return {"accepted": False, "op_id": op.op_id, "error": str(exc)}
            if result["accepted"]:
                event = "figure_adopted" if payload.get("adopt") else "figure_sandbox_created"
                self.sse_hub.publish(project_id, event, {"fig_id": payload.get("fig_id"), "mode": result.get("mode")})
            return {**result, "op_id": op.op_id}

        return self._run_exclusive_op(project_id, "figure_redo", _exec)

    # ---- Front-desk ephemeral fork discussion sub-agent ----

    def discussion_chat(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle a unified front-desk chat turn using a read-only forked sub-agent (non-blocking mid-run)."""
        op = self.coordinator.begin_discussion_operation(project_id, "discussion_chat", emit_sse=True)
        if op is None:
            raise HTTPException(409, "当前工作区已有讨论或修改提案正在处理中，请稍候。")
        self.coordinator.pause_confirm_countdown(project_id, reason="discussion_active")
        try:
            ws = self.workspace_manager.workspace_paths(project_id)
            profile = self._load_profile()
            try:
                api_key = read_profile_credential(self.app_paths, profile)
            except CredentialScopeError as exc:
                raise HTTPException(409, str(exc)) from exc
            req = DiscussionRequest.model_validate(payload)
            agent = self._discussion_factory()(ws, profile, api_key, project_id=project_id, app_paths=self.app_paths)
            reply = agent.chat(
                req,
                cancel_event=op.cancel_event,
                on_process_start=op.register_pid,
                on_process_exit=op.unregister_pid,
                on_progress=lambda info: self.coordinator.emit_operation_progress(op, info),
            )
            data = reply.model_dump(mode="json")
            self.sse_hub.publish(
                project_id,
                "discussion_reply",
                {
                    "op_id": op.op_id,
                    "epoch_id": reply.epoch_id,
                    "action": reply.action,
                    "has_proposal": reply.proposal is not None,
                    "base_source": reply.base_source,
                    "base_unit": reply.base_unit,
                },
            )
            self.coordinator.end_operation(op, ok=reply.ok, cancelled=op.cancel_event.is_set(), error=reply.error)
            direct_exec: dict[str, Any] | None = None
            if reply.ok and reply.action == "direct_local_patch" and reply.direct_patch:
                direct_exec = self._try_dispatch_direct_patch(project_id, reply.direct_patch)
            return {
                "accepted": reply.ok,
                "op_id": op.op_id,
                "countdown": self.coordinator.countdown_snapshot(project_id),
                "direct_patch_execution": direct_exec,
                **data,
            }
        except CorruptStateFileError as exc:
            self.coordinator.end_operation(op, ok=False, error=str(exc))
            raise _corrupt_http_error(exc) from exc
        except ValueError as exc:
            self.coordinator.end_operation(op, ok=False, error=str(exc))
            raise HTTPException(422, str(exc)) from exc
        except Exception as exc:
            self.coordinator.end_operation(op, ok=False, error=type(exc).__name__)
            raise

    def discussion_history(self, project_id: str, *, limit: int = 200) -> dict[str, Any]:
        """Return permanent UI chat history, active discussion epoch, pending proposal, and countdown."""
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        agent = self._discussion_factory()(ws, ModelProfile(), "", project_id=project_id, app_paths=self.app_paths)
        epoch = agent.load_epoch()
        return {
            "project_id": project_id,
            "history": store.read_chat_history(limit=limit),
            "memory": store.read_chat_memory(),
            "epoch": epoch.model_dump(mode="json") if epoch is not None else None,
            "pending_proposal": (
                epoch.pending_proposal.model_dump(mode="json")
                if (epoch is not None and epoch.pending_proposal is not None)
                else None
            ),
            "countdown": self.coordinator.countdown_snapshot(project_id),
        }

    def commit_discussion_proposal(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Commit or dismiss a pending discussion proposal via automatic 3-tier execution routing."""
        op = self.coordinator.begin_discussion_operation(project_id, "discussion_commit", emit_sse=False)
        if op is None:
            raise HTTPException(409, "当前工作区已有讨论或提案正在处理中，请勿重复提交。")
        try:
            return self._commit_discussion_proposal_locked(project_id, payload)
        finally:
            self.coordinator.end_operation(op, ok=True, emit_sse=False)

    def _commit_discussion_proposal_locked(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        approved = bool(payload.get("approved", True))
        proposal_id = str(payload.get("proposal_id") or "").strip()
        agent = self._discussion_factory()(ws, ModelProfile(), "", project_id=project_id, app_paths=self.app_paths)
        epoch = agent.load_epoch()
        proposal = epoch.pending_proposal if epoch is not None else None
        if proposal is None or proposal.status != "pending":
            raise HTTPException(404, "当前没有待确认的修改提案。")
        if proposal_id and proposal.proposal_id != proposal_id:
            raise HTTPException(409, "修改提案已过期或与当前活跃提案不匹配。")

        if not approved:
            agent.dismiss_proposal(proposal.proposal_id)
            countdown = self.coordinator.resume_confirm_countdown(project_id, reason="proposal_dismissed")
            self.sse_hub.publish(
                project_id,
                "discussion_proposal_resolved",
                {"proposal_id": proposal.proposal_id, "status": "dismissed"},
            )
            return {
                "accepted": True,
                "committed": False,
                "dismissed": True,
                "proposal_id": proposal.proposal_id,
                "countdown": countdown,
            }

        # Record accepted/rejected decision cleanly before executing the selected routing tier.
        decision = record_intervention(
            ws,
            unit=proposal.target_unit,
            user_raw_text=proposal.instruction or proposal.summary,
            scope=proposal.target_nodes,
            accepted=proposal.accepted,
            rejected=proposal.rejected,
            entry_type="patch",
        )
        mode = str(payload.get("execution_mode") or proposal.execution_mode)
        running_now = self.coordinator.is_workspace_running(project_id)
        if mode == "running_mailbox" and not running_now:
            mode = "focus_patch"

        outcome: dict[str, Any]
        if mode == "running_mailbox":
            bus = MessageBus(ws)
            route = bus.dispatch(
                sender_agent="discussion_subagent",
                recipient_agent=f"{proposal.target_unit.lower()}_primary",
                unit=proposal.target_unit,
                kind="user_intervention",
                payload={
                    "decision_id": decision.id,
                    "proposal_id": proposal.proposal_id,
                    "summary": proposal.summary,
                    "instruction": proposal.instruction,
                    "target_nodes": proposal.target_nodes,
                },
                running_task_id=f"{proposal.target_unit.lower()}_primary",
            )
            outcome = {"mode": "running_mailbox", "mailbox_path": route.mailbox_path, "dispatched": True}
        elif mode == "abort_and_restart":
            if running_now:
                cancel_res = self.cancel_run(project_id, {})
                if cancel_res.get("still_stopping"):
                    raise HTTPException(409, "当前阶段仍在停止中，请稍后重试。")
            UnitLedger(ws).update(
                proposal.target_unit,
                status="pending",
                output_hash="",
                confirm_approved=False,
                confirmation_input_hash="",
                notes=proposal.summary[:200],
            )
            self.sse_hub.publish(
                project_id,
                "unit_restarted",
                {"unit": proposal.target_unit, "decision_id": decision.id, "reason": proposal.summary},
            )
            run_resp = self.start_run(project_id, {"start_unit": proposal.target_unit, "u1_confirm_mode": "manual"})
            outcome = {"mode": "abort_and_restart", "restarted_unit": proposal.target_unit, "run": run_resp}
        else:
            if proposal.target_nodes:
                prop_res = self.focus_patch(
                    project_id,
                    {
                        "target_nodes": proposal.target_nodes,
                        "instruction": proposal.instruction or proposal.summary,
                        "confirmed": False,
                    },
                )
                rev = str((prop_res.get("proposal") or {}).get("proposal_revision") or "")
                exec_res = self.focus_patch(
                    project_id,
                    {
                        "target_nodes": proposal.target_nodes,
                        "instruction": proposal.instruction or proposal.summary,
                        "proposal_revision": rev,
                        "confirmed": True,
                    },
                )
                outcome = {"mode": "focus_patch", "result": exec_res}
            else:
                outcome = {"mode": "decision_recorded", "decision_id": decision.id}

        proposal.status = "committed"
        store.append_chat_event(
            {
                "role": "system",
                "epoch_id": epoch.epoch_id if epoch else "",
                "event": "proposal_committed",
                "proposal_id": proposal.proposal_id,
                "execution_mode": outcome["mode"],
                "decision_id": decision.id,
            }
        )
        agent.recycle_epoch(
            reason="commit",
            extra_bullets=[f"已提交修改({outcome['mode']}): {proposal.summary[:120]}"],
        )
        self.sse_hub.publish(
            project_id,
            "discussion_proposal_resolved",
            {
                "proposal_id": proposal.proposal_id,
                "status": "committed",
                "execution_mode": outcome["mode"],
                "decision_id": decision.id,
            },
        )

        # If paused on a confirmation card, re-emit confirm_required and reset the 5-minute countdown.
        countdown: dict[str, Any] | None = None
        paused_unit = store.paused_confirm_unit()
        if paused_unit in ("U1", "U2"):
            countdown = self.coordinator.start_confirm_countdown(
                project_id,
                paused_unit,
                on_expire=self._auto_confirm_after_timeout,
            )
            self.sse_hub.publish(
                project_id,
                "confirm_required",
                {"unit": paused_unit, "status": "paused_confirm", "reset_after_commit": True},
            )

        return {
            "accepted": True,
            "committed": True,
            "proposal_id": proposal.proposal_id,
            "decision_id": decision.id,
            "execution": outcome,
            "epoch_recycled": True,
            "countdown": countdown,
        }

    def _try_dispatch_direct_patch(self, project_id: str, direct_patch: dict[str, Any]) -> dict[str, Any]:
        """Dispatch a low-risk local edit when the workspace is idle and targets resolve cleanly."""
        if self.coordinator.is_workspace_running(project_id):
            return {"dispatched": False, "reason": "workspace_running"}
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        fig_id = str(direct_patch.get("fig_id") or "").strip()
        target_nodes = [str(n).strip() for n in (direct_patch.get("target_nodes") or []) if str(n).strip()]
        instruction = str(direct_patch.get("instruction") or "").strip()

        try:
            if fig_id:
                has_fig = (ws.figures_dir / f"{fig_id}.pdf").is_file() or (ws.figures_dir / f"{fig_id}.png").is_file()
                if not has_fig and ws.figures_registry_json.is_file():
                    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))
                    has_fig = isinstance(reg, dict) and fig_id in (reg.get("figures") or {})
                if not has_fig:
                    return {"dispatched": False, "reason": "figure_not_found", "fig_id": fig_id}
                res = self.figure_redo(
                    project_id,
                    {
                        "fig_id": fig_id,
                        "instruction": instruction,
                        "template_id": str(direct_patch.get("template_id") or ""),
                        "palette": str(direct_patch.get("palette") or ""),
                    },
                )
                dispatched = bool(res.get("accepted"))
                outcome: dict[str, Any] = {"dispatched": dispatched, "mode": "figure_redo", "result": res}
            elif target_nodes:
                graph = store.load_dep_graph()
                valid = [n for n in target_nodes if n in graph.nodes]
                if not valid:
                    return {"dispatched": False, "reason": "nodes_not_found", "target_nodes": target_nodes}
                prop_res = self.focus_patch(
                    project_id,
                    {"target_nodes": valid, "instruction": instruction, "confirmed": False},
                )
                rev = str((prop_res.get("proposal") or {}).get("proposal_revision") or "")
                exec_res = self.focus_patch(
                    project_id,
                    {"target_nodes": valid, "instruction": instruction, "proposal_revision": rev, "confirmed": True},
                )
                dispatched = bool(exec_res.get("accepted"))
                outcome = {"dispatched": dispatched, "mode": "focus_patch", "result": exec_res}
            else:
                return {"dispatched": False, "reason": "no_target"}
        except (HTTPException, ValueError, OSError, RuntimeError) as exc:
            detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
            return {"dispatched": False, "error": str(detail)}

        if outcome.get("dispatched"):
            paused_unit = store.paused_confirm_unit()
            if paused_unit in ("U1", "U2"):
                self.coordinator.start_confirm_countdown(
                    project_id,
                    paused_unit,
                    on_expire=self._auto_confirm_after_timeout,
                )
                self.sse_hub.publish(
                    project_id,
                    "confirm_required",
                    {"unit": paused_unit, "status": "paused_confirm", "reset_after_commit": True},
                )
        return outcome

    def reset_discussion_epoch(self, project_id: str, *, reason: str = "manual_reset") -> dict[str, Any]:
        op = self.coordinator.begin_discussion_operation(project_id, "discussion_reset", emit_sse=False)
        if op is None:
            raise HTTPException(409, "当前讨论子代理正在执行中，请先停止后再开启新话题。")
        try:
            ws = self.workspace_manager.workspace_paths(project_id)
            agent = self._discussion_factory()(ws, ModelProfile(), "", project_id=project_id, app_paths=self.app_paths)
            recycled = agent.recycle_epoch(reason=reason)
            self.sse_hub.publish(project_id, "discussion_epoch_reset", {"recycled": recycled, "reason": reason})
            return {"accepted": True, "project_id": project_id, "recycled": recycled}
        finally:
            self.coordinator.end_operation(op, ok=True, emit_sse=False)

    # ---- Status & lifecycle ----

    def get_status(self, project_id: str, _payload: dict[str, Any] | None = None) -> dict[str, Any]:
        ws = self.workspace_manager.workspace_paths(project_id)
        store = WorkspaceStore(ws)
        in_proc = self.coordinator.has_exclusive_operation(project_id) or (
            self.coordinator.in_process_active_run(project_id) is not None
        )
        health = store.health_snapshot(in_process_active=in_proc)
        corrupt_dicts = [c.to_dict() for c in health.corrupt_files]
        try:
            ledger = store.load_ledger()
            stage_durations = UnitLedger(ws).stage_durations()
        except CorruptStateFileError:
            ledger = UnitLedgerData()
            stage_durations = {u: 0 for u in ("U1", "U2", "U3", "U4", "U5")}

        snaps = VersionStore(ws).list_snapshots()
        pending = health.paused_confirm_unit
        preview = ws.intake_report_md if pending == "U1" else ws.reports_dir / "MODEL_DESIGN.md"
        summary = preview.read_text(encoding="utf-8-sig")[:1500] if pending and preview.is_file() else ""
        epoch_raw = store.load_chat_epoch_raw()

        return {
            "running": self.coordinator.is_workspace_running(project_id),
            "unreconciled_run": health.unreconciled_run,
            "degraded": health.degraded,
            "corrupt_files": corrupt_dicts,
            "active_run_id": health.lock_status.record.run_id if (health.lock_status and health.lock_status.record) else "",
            "active_operations": self.coordinator.list_operations(project_id),
            "confirm_countdown": self.coordinator.countdown_snapshot(project_id),
            "discussion_epoch": (
                {
                    "epoch_id": epoch_raw.get("epoch_id", ""),
                    "base_unit": epoch_raw.get("base_unit", ""),
                    "base_source": epoch_raw.get("base_source", ""),
                    "has_pending_proposal": bool(
                        isinstance(epoch_raw.get("pending_proposal"), dict)
                        and epoch_raw["pending_proposal"].get("status") == "pending"
                    ),
                }
                if epoch_raw
                else None
            ),
            "confirmation_summary": summary,
            "project_id": project_id,
            "units": {k: v.model_dump(mode="json") for k, v in ledger.units.items()},
            "stage_durations": stage_durations,
            "snapshots": snaps[:10],
        }

    def shutdown_all(self, timeout_s: float = 8.0) -> None:
        self.coordinator.shutdown_all(
            on_run_stopped=lambda pid: self._try_mark_running_units_cancelled(pid, "服务关闭，任务已中止"),
            timeout_s=timeout_s,
        )

    def as_hook_dict(self) -> dict[str, Any]:
        """Expose legacy callback dictionary for route/test hook overrides."""
        return {
            "run": self.start_run,
            "cancel": self.cancel_run,
            "confirm": self.confirm_unit,
            "intervene": self.intervene,
            "focus_patch": self.focus_patch,
            "undo": self.undo_patch,
            "assistant": self.assistant_chat,
            "figure_redo": self.figure_redo,
            "chat": self.discussion_chat,
            "chat_commit": self.commit_discussion_proposal,
            "status": self.get_status,
            "_shutdown": self.shutdown_all,
        }
