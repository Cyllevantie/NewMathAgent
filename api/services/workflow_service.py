"""Strongly typed workflow orchestration, focus-patch, figure-redraw, and discussion service."""

from __future__ import annotations

import json
import logging
import subprocess
import threading
from typing import Any, Callable

from fastapi import HTTPException

from api.deps import corrupt_http_error as _corrupt_http_error
from api.services.discussion_service import DiscussionService
from api.services.provider_credentials import (
    CredentialScopeError,
    read_profile_credential,
    read_profile_slot_credential,
)
from api.services.run_coordinator import ActiveOperation, ActiveRun, RunCoordinator
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, UnitId
from core.contracts.state_io import CorruptStateFileError
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.ledger import UnitLedger, UnitLedgerData
from core.orchestrator.run_lock import (
    WorkspaceBusyError,
    WorkspaceRunLock,
    inspect_run_lock,
    reconcile_stale_run_lock,
)
from core.patch.discussion_agent import DiscussionSubAgent
from core.patch.focus_patch import FocusPatchEngine, RevisionMismatchError
from core.patch.intervention import load_decisions, record_intervention
from core.patch.versions import VersionStore
from core.runner.profile_router import load_model_profile, load_workspace_model_profile
from core.workspace.manager import WorkspaceManager
from core.workspace.store import CorruptFileInfo, WorkspaceStore

logger = logging.getLogger(__name__)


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
        discussion_factory: Callable[[], type[DiscussionSubAgent]] | None = None,
    ) -> None:
        self.app_paths = app_paths
        self.workspace_manager = workspace_manager
        self.sse_hub = sse_hub
        self.coordinator = coordinator or RunCoordinator(workspace_manager, sse_hub)
        self._engine_factory = engine_factory or (lambda: OrchestratorEngine)
        self._focus_patch_factory = focus_patch_factory or (lambda: FocusPatchEngine)
        self._discussion_factory = discussion_factory or (lambda: DiscussionSubAgent)
        self.discussion_service = DiscussionService(
            app_paths=self.app_paths,
            workspace_manager=self.workspace_manager,
            sse_hub=self.sse_hub,
            coordinator=self.coordinator,
            load_profile=self._load_profile,
            discussion_factory=lambda: self._discussion_factory(),
            start_run=self.start_run,
            cancel_run=self.cancel_run,
            focus_patch=self.focus_patch,
            figure_redo=self.figure_redo,
            on_confirm_expire=self._auto_confirm_after_timeout,
            dispatch_focus_patch_async=self.dispatch_focus_patch_async,
            dispatch_figure_redo_async=self.dispatch_figure_redo_async,
        )

    def _load_profile(self, project_id: str | None = None) -> ModelProfile:
        if project_id:
            ws = self.workspace_manager.workspace_paths(project_id)
            return load_workspace_model_profile(ws, self.app_paths)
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
            if event_type == "unit_status" and payload.get("status") == "running":
                active = self.coordinator.in_process_active_run(pid)
                if active is not None:
                    payload = {**payload, "run_id": active.run_id}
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
                self.coordinator.cancel_confirm_countdown(pid, reason="run_started")
                unit = str(payload.get("unit") or "").upper()
                if unit in ("U1", "U2", "U3", "U4", "U5"):
                    self.discussion_service.maybe_recycle_on_stage_advance(pid, unit)

        return _publish

    def _make_engine(
        self,
        project_id: str,
        *,
        start_unit: str = "U1",
        cancel_event: threading.Event | None = None,
        ws_lock: WorkspaceRunLock | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
        require_credentials: bool = True,
    ) -> OrchestratorEngine:
        ws = self.workspace_manager.workspace_paths(project_id)
        profile = self._load_profile(project_id)
        if require_credentials:
            read_profile_slot_credential(self.app_paths, profile, start_unit, required=True, ws=ws)
        api_key = read_profile_credential(self.app_paths, profile, required=False, ws=ws)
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
            ok = bool(result.get("accepted", True)) if isinstance(result, dict) else True
            self.coordinator.end_operation(op, ok=ok, error="" if ok else str((result or {}).get("error") or ""))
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

    def _run_exclusive_op_async(
        self,
        project_id: str,
        kind: str,
        fn: Callable[[ActiveOperation], dict[str, Any]],
        *,
        preflight: Callable[[], Any] | None = None,
        on_complete: Callable[[ActiveOperation, dict[str, Any] | None, str, bool], None] | None = None,
    ) -> tuple[ActiveOperation, Any]:
        """Atomically acquire an exclusive operation slot and run fn in a managed daemon thread."""
        with self.coordinator.lock:
            if self.coordinator.is_workspace_running(project_id):
                raise HTTPException(409, "工作区正在运行，请等待当前任务结束。")
            try:
                if self.coordinator.has_unreconciled_run(project_id):
                    raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再继续。")
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            preflight_result: Any = None
            if preflight is not None:
                try:
                    preflight_result = preflight()
                except CorruptStateFileError as exc:
                    raise _corrupt_http_error(exc) from exc
                except ValueError as exc:
                    raise HTTPException(422, str(exc)) from exc
            op = self.coordinator.begin_operation(project_id, kind, exclusive=True)

        def _bg() -> None:
            result: dict[str, Any] | None = None
            err_text = ""
            cancelled = False
            ok = False
            try:
                result = fn(op)
                ok = bool(result.get("accepted", True)) if isinstance(result, dict) else True
                if not ok:
                    err_text = str((result or {}).get("error") or "")
                cancelled = bool(op.cancel_event.is_set() or (isinstance(result, dict) and result.get("cancelled")))
            except UnitCancelledError as exc:
                cancelled = True
                err_text = str(exc)
            except HTTPException as exc:
                err_text = str(exc.detail)
            except Exception as exc:
                logger.exception("Async exclusive operation %s failed for %s", kind, project_id)
                err_text = str(exc) or type(exc).__name__
            finally:
                self.coordinator.end_operation(op, ok=ok and not cancelled, cancelled=cancelled, error=err_text)
                if on_complete is not None:
                    try:
                        on_complete(op, result, err_text, cancelled)
                    except Exception:
                        logger.exception("Async completion callback failed for %s (%s)", project_id, kind)

        worker = threading.Thread(target=_bg, name=f"nma-op-{kind}-{project_id}", daemon=True)
        op.thread = worker
        try:
            worker.start()
        except Exception:
            self.coordinator.end_operation(op, ok=False, error="worker_start_failed")
            raise
        return op, preflight_result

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
                profile = self._load_profile(project_id)
                self._store(project_id).preflight_validate()
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            integrity = self.workspace_manager.verify_raw_data_integrity(project_id)
            if not integrity.ok:
                raise HTTPException(
                    409,
                    {
                        "message": "原始数据与创建时记录的 SHA256 清单不一致，已暂停启动。请确认数据版本后再继续。",
                        "missing": integrity.missing,
                        "tampered": integrity.tampered,
                        "extra": integrity.extra,
                    },
                )
            if self.coordinator.is_workspace_running(project_id):
                raise HTTPException(409, "工作区正在运行，请等待当前任务结束。")
            if self.coordinator.has_unreconciled_run(project_id):
                raise HTTPException(409, "检测到上次任务未正常收尾，请先执行取消/清理后再启动。")
            try:
                read_profile_slot_credential(self.app_paths, profile, start_unit, required=True, ws=ws)
            except CredentialScopeError as exc:
                raise HTTPException(409, str(exc)) from exc

            # Leave a pending confirmation timer untouched if this is an idempotent resume.
            # It is cancelled by the first actual unit start, after checkpoint validation.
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

            def _cancel_before_start() -> None:
                ledger = UnitLedger(ws)
                previous = ledger.get(start_unit)
                if previous.status in ("passed", "paused_confirm"):
                    return
                ledger.update(start_unit, status="cancelled", notes="任务已取消")
                self.sse_hub.publish(project_id, "unit_status",
                                     {"unit": start_unit, "status": "cancelled", "message": "任务已取消"})

            def _worker() -> None:
                try:
                    if cancel_event.is_set():
                        _cancel_before_start()
                        return
                    engine = self._make_engine(
                        project_id,
                        start_unit=start_unit,
                        cancel_event=cancel_event,
                        ws_lock=ws_lock,
                        on_process_start=lambda pid: self.coordinator.add_run_child_pid(active, pid),
                        on_process_exit=lambda pid: self.coordinator.remove_run_child_pid(active, pid),
                    )
                    with self.coordinator.lock:
                        active.engine = engine
                    if cancel_event.is_set():
                        engine.cancel()
                        _cancel_before_start()
                        return
                    engine.run_pipeline(
                        start_unit=start_unit, confirm_mode=confirm_mode,  # type: ignore[arg-type]
                        force_start=bool(payload.get("force_start")),
                    )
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
                            if ledger.get(failed).status not in ("passed", "paused_confirm"):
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
                            {"running": False, "cancelled": cancel_event.is_set(), "run_id": active.run_id},
                        )
                    if not cancel_event.is_set():
                        try:
                            self.discussion_service.drain_pending_direct_patches(project_id)
                        except Exception:
                            logger.exception("Failed to drain pending direct patches after run for %s", project_id)

            worker = threading.Thread(target=_worker, name=f"nma-run-{project_id}", daemon=True)
            active.thread = worker
            self.coordinator.register_run(active)
            try:
                worker.start()
            except Exception as exc:
                ws_lock.release()
                self.coordinator.unregister_run(active)
                logger.exception("Failed to start run worker for project %s", project_id)
                self.sse_hub.publish(
                    project_id,
                    "unit_status",
                    {"unit": start_unit, "status": "failed", "error_code": "worker_start_failed", "error": str(exc)},
                )
                self.sse_hub.publish(
                    project_id,
                    "workflow_done",
                    {"running": False, "cancelled": False, "run_id": active.run_id},
                )
                raise HTTPException(500, "无法启动工作线程。") from exc

        return {
            "accepted": True,
            "project_id": project_id,
            "run_id": ws_lock.run_id,
            "start_unit": start_unit,
            "confirm_mode": confirm_mode,
        }

    def cancel_run(self, project_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        expected = str((payload or {}).get("run_id") or "")
        with self.coordinator.lock:
            active = self.coordinator.in_process_active_run(project_id)
            if expected and (active is None or active.run_id != expected):
                raise HTTPException(409, "运行已结束或已切换，请刷新后再操作。")
            if active is None and self.coordinator.has_exclusive_operation(project_id):
                raise HTTPException(409, "当前有局部修订或助手操作正在执行，请等待其结束后再试。")
            # The worker may release its run lock while this request is still terminating
            # background tasks or reconciling the ledger. Block restarts until both finish.
            reconcile_op = self.coordinator.begin_operation(
                project_id, "reconcile_cancel", exclusive=True, emit_sse=False
            )
        try:
            self.coordinator.cancel_confirm_countdown(project_id, reason="cancelled")
            if active is not None:
                return self._cancel_active_run(project_id, active)
            return self._reconcile_idle_run(project_id)
        finally:
            self.coordinator.end_operation(reconcile_op, emit_sse=False)

    def _cancel_active_run(self, project_id: str, active: ActiveRun) -> dict[str, Any]:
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
            self.sse_hub.publish(project_id, "workflow_done",
                                 {"running": False, "cancelled": True, "run_id": active.run_id})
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

    def _reconcile_idle_run(self, project_id: str) -> dict[str, Any]:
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
            self.sse_hub.publish(project_id, "workflow_done",
                                 {"running": False, "cancelled": True, "run_id": rec["previous_run_id"]})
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
                res = self._make_engine(project_id, require_credentials=False).confirm_unit(unit, approved=approved, notes=notes)  # type: ignore[arg-type]
            except CorruptStateFileError as exc:
                raise _corrupt_http_error(exc) from exc
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
            self.coordinator.cancel_confirm_countdown(project_id, reason="approved" if approved else "rejected")
        finally:
            self.coordinator.end_operation(confirm_op, ok=True, emit_sse=False)

        if approved:
            following = "U2" if unit == "U1" else "U3"
            meta = self.workspace_manager.get_workspace(project_id)
            confirm_mode = str(meta.u1_confirm_mode or "manual")
            self.start_run(project_id, {"start_unit": following, "u1_confirm_mode": confirm_mode})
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

    def _execute_focus_patch_op(self, project_id: str, payload: dict[str, Any], op: ActiveOperation) -> dict[str, Any]:
        ws = self.workspace_manager.workspace_paths(project_id)
        fpe = self._focus_patch_factory()(ws)
        targets = payload.get("target_nodes") or []
        instruction = str(payload.get("instruction") or "")
        confirmed = bool(payload.get("confirmed", False))
        expected_rev = str(payload.get("proposal_revision") or "")
        source_region = payload.get("source_region") if isinstance(payload.get("source_region"), dict) else None
        source_regions = [r for r in (payload.get("source_regions") or []) if isinstance(r, dict)]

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
                source_region=source_region,
                source_regions=source_regions,
            )
        except RevisionMismatchError as exc:
            return {"accepted": False, "error": str(exc), "stale_revision": True, "op_id": op.op_id}

        self.sse_hub.publish(project_id, "focus_patch_result", result.__dict__)
        return {"accepted": result.ok, "mode": "executed", "op_id": op.op_id, "result": result.__dict__}

    def focus_patch(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._run_exclusive_op(
            project_id,
            "focus_patch",
            lambda op: self._execute_focus_patch_op(project_id, payload, op),
        )

    def dispatch_focus_patch_async(
        self,
        project_id: str,
        payload: dict[str, Any],
        *,
        on_complete: Callable[[ActiveOperation, dict[str, Any] | None, str, bool], None] | None = None,
    ) -> dict[str, Any]:
        """Atomically propose and launch a confirmed focus_patch asynchronously, returning immediately with op_id."""
        targets = [str(n).strip() for n in (payload.get("target_nodes") or []) if str(n).strip()]
        instruction = str(payload.get("instruction") or "")
        ws = self.workspace_manager.workspace_paths(project_id)

        def _preflight() -> Any:
            fpe = self._focus_patch_factory()(ws)
            return fpe.propose(targets, instruction=instruction)

        proposal_holder: dict[str, Any] = {}

        def _preflight_capture() -> Any:
            prop = _preflight()
            proposal_holder["proposal"] = prop
            return prop

        def _exec_confirmed(op: ActiveOperation) -> dict[str, Any]:
            prop = proposal_holder["proposal"]
            exec_payload = {
                **payload,
                "target_nodes": prop.target_nodes,
                "instruction": instruction,
                "proposal_revision": prop.proposal_revision,
                "confirmed": True,
            }
            return self._execute_focus_patch_op(project_id, exec_payload, op)

        op, proposal = self._run_exclusive_op_async(
            project_id,
            "focus_patch",
            _exec_confirmed,
            preflight=_preflight_capture,
            on_complete=on_complete,
        )
        return {
            "accepted": True,
            "async": True,
            "op_id": op.op_id,
            "proposal": proposal.__dict__,
        }

    def undo_patch(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        def _exec(op: ActiveOperation) -> dict[str, Any]:
            ws = self.workspace_manager.workspace_paths(project_id)
            patch_id = str(payload.get("patch_id") or "")
            res = VersionStore(ws).undo_patch(patch_id)
            if res.ok:
                self.sse_hub.publish(project_id, "patch_undone", res.__dict__)
            else:
                self.sse_hub.publish(project_id, "patch_undo_failed", {**res.__dict__, "patch_id": patch_id})
            return {"accepted": res.ok, "op_id": op.op_id, "result": res.__dict__}

        return self._run_exclusive_op(project_id, "undo", _exec)

    def _execute_figure_redo_op(self, project_id: str, payload: dict[str, Any], op: ActiveOperation) -> dict[str, Any]:
        ws = self.workspace_manager.workspace_paths(project_id)
        profile = self._load_profile(project_id)
        fid = str(payload.get("fig_id") or "").strip()

        # Option A unified path: chat-driven single-figure revisions go directly through the v5
        # figure_regen + figure_history pipeline so every revision adapts paper context and enters History.
        if payload.get("unified_regen") and fid and not payload.get("sandbox_dir") and not payload.get("adopt"):
            from core.figures.figure_regen import regenerate_single_figure_version

            # Pass only the primary credential as explicit_key so resolve_route_credential
            # resolves artist_1 / U4 / primary strictly by scope without cross-endpoint key bleed.
            try:
                api_key = read_profile_credential(self.app_paths, profile, required=False, ws=ws)
            except Exception:
                api_key = ""
            try:
                regen_res = regenerate_single_figure_version(
                    ws,
                    app_paths=self.app_paths,
                    fig_id=fid,
                    instruction=str(payload.get("instruction") or ""),
                    palette_id=str(payload.get("palette") or "") or None,
                    reference_template_id=str(payload.get("template_id") or ""),
                    profile=profile,
                    api_key=api_key,
                    cancel_event=op.cancel_event,
                )
            except UnitCancelledError:
                raise
            except (ValueError, OSError, RuntimeError, SyntaxError, subprocess.TimeoutExpired) as exc:
                return {"accepted": False, "op_id": op.op_id, "error": str(exc)}
            if not regen_res.get("ok"):
                return {"accepted": False, "op_id": op.op_id, "error": str(regen_res.get("error") or "重新生成失败。")}
            self.sse_hub.publish(
                project_id,
                "figure_adopted",
                {"fig_id": fid, "mode": "unified_regen", "selected_candidate": regen_res.get("selected_candidate", "")},
            )
            paper_synced, paper_note = False, ""
            try:
                from api.services.figure_paper_sync import sync_figure_to_paper

                sync = sync_figure_to_paper(ws, fid)
                paper_synced = bool(sync.get("paper_synced"))
                paper_note = str(sync.get("note") or "")
            except Exception as exc:  # noqa: BLE001
                paper_note = f"论文源图同步失败：{exc}"
            return {
                "accepted": True,
                "adopted": True,
                "mode": "unified_regen",
                "fig_id": fid,
                "selected_candidate": regen_res.get("selected_candidate", ""),
                "patch_id": regen_res.get("patch_id", ""),
                "paper_synced": paper_synced,
                "paper_sync_note": paper_note,
                "op_id": op.op_id,
            }

        from core.figures.redraw import redraw_figure

        try:
            api_key = (
                read_profile_slot_credential(self.app_paths, profile, "U4", ws=ws)
                if payload.get("instruction")
                else ""
            )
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
            if payload.get("adopt") and payload.get("fig_id"):
                try:
                    from api.services.figure_paper_sync import sync_figure_to_paper

                    sync = sync_figure_to_paper(ws, str(payload["fig_id"]))
                    result["paper_synced"] = bool(sync.get("paper_synced"))
                    result["paper_sync_note"] = str(sync.get("note") or "")
                except Exception as exc:  # noqa: BLE001
                    result["paper_synced"] = False
                    result["paper_sync_note"] = f"论文源图同步失败：{exc}"
        return {**result, "op_id": op.op_id}

    def figure_redo(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._run_exclusive_op(
            project_id,
            "figure_redo",
            lambda op: self._execute_figure_redo_op(project_id, payload, op),
        )

    def dispatch_figure_redo_async(
        self,
        project_id: str,
        payload: dict[str, Any],
        *,
        on_complete: Callable[[ActiveOperation, dict[str, Any] | None, str, bool], None] | None = None,
    ) -> dict[str, Any]:
        """Launch single-figure redraw asynchronously under an exclusive operation handle."""
        op, _ = self._run_exclusive_op_async(
            project_id,
            "figure_redo",
            lambda active_op: self._execute_figure_redo_op(project_id, payload, active_op),
            on_complete=on_complete,
        )
        return {"accepted": True, "async": True, "op_id": op.op_id, "fig_id": payload.get("fig_id", "")}

    # ---- Front-desk ephemeral fork discussion sub-agent ----

    def discussion_chat(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle a unified front-desk chat turn using a read-only forked sub-agent (non-blocking mid-run)."""
        return self.discussion_service.chat(project_id, payload)

    def discussion_history(self, project_id: str, *, limit: int = 200) -> dict[str, Any]:
        """Return permanent UI chat history, active discussion epoch, pending proposal, and countdown."""
        return self.discussion_service.history(project_id, limit=limit)

    def commit_discussion_proposal(self, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Commit or dismiss a pending discussion proposal via automatic 3-tier execution routing."""
        return self.discussion_service.commit_proposal(project_id, payload)

    def _try_dispatch_direct_patch(self, project_id: str, direct_patch: dict[str, Any]) -> dict[str, Any]:
        return self.discussion_service.try_dispatch_direct_patch(project_id, direct_patch)

    def reset_discussion_epoch(self, project_id: str, *, reason: str = "manual_reset") -> dict[str, Any]:
        return self.discussion_service.reset_epoch(project_id, reason=reason)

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
            ledger_view = UnitLedger(ws)
            stage_durations = ledger_view.stage_durations()
            units_payload = ledger_view.unit_payloads()
        except CorruptStateFileError:
            ledger = UnitLedgerData()
            stage_durations = {u: 0 for u in ("U1", "U2", "U3", "U4", "U5")}
            units_payload = {}

        snaps = VersionStore(ws).list_snapshots()
        pending = health.paused_confirm_unit
        preview = ws.intake_report_md if pending == "U1" else ws.reports_dir / "MODEL_DESIGN.md"
        summary = ""
        if pending and preview.is_file():
            try:
                with preview.open("r", encoding="utf-8-sig", errors="replace") as fh:
                    summary = fh.read(1500)
            except OSError:
                summary = ""
        epoch_raw = store.load_chat_epoch_raw()

        return {
            "running": self.coordinator.is_workspace_running(project_id),
            "unreconciled_run": health.unreconciled_run,
            "degraded": health.degraded,
            "corrupt_files": corrupt_dicts,
            "active_run_id": health.lock_status.record.run_id if (health.lock_status and health.lock_status.record) else "",
            "active_operations": self.coordinator.list_operations(project_id),
            "pending_direct_patches": store.load_pending_direct_patches(),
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
            "units": units_payload,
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
            "figure_redo": self.figure_redo,
            "chat": self.discussion_chat,
            "chat_commit": self.commit_discussion_proposal,
            "status": self.get_status,
            "_shutdown": self.shutdown_all,
        }
