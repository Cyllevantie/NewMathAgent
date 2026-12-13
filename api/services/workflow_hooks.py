"""Default FastAPI workflow hooks wiring OrchestratorEngine, FocusPatch, Custody, and Assistant."""

from __future__ import annotations

import json
import subprocess
import threading
from typing import Any

from fastapi import HTTPException

from api.services.provider_credentials import read_profile_credential
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.ledger import UnitLedger
from core.patch.assistant import WorkspaceAssistant
from core.patch.focus_patch import FocusPatchEngine, RevisionMismatchError
from core.patch.intervention import record_intervention
from core.patch.versions import VersionStore
from core.workspace.manager import WorkspaceManager


def _load_profile(app_paths: AppPaths) -> ModelProfile:
    if app_paths.model_profile_file.is_file():
        try:
            return ModelProfile.model_validate_json(app_paths.model_profile_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    if app_paths.model_profile_example_file.is_file():
        try:
            return ModelProfile.model_validate_json(app_paths.model_profile_example_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return ModelProfile()


def build_default_workflow_hooks(
    app_paths: AppPaths,
    workspace_manager: WorkspaceManager,
    sse_hub: SSEHub,
) -> dict[str, Any]:
    """Build live workflow hook callbacks mounted onto FastAPI app.state.workflow_hooks."""
    active_runs: dict[str, threading.Thread] = {}
    run_lock = threading.RLock()
    active_edits: set[str] = set()

    def _running(pid: str) -> bool:
        worker = active_runs.get(pid)
        return pid in active_edits or bool(worker and worker.is_alive())

    def _exclusive(fn):
        def wrapped(project_id: str, payload: dict[str, Any]):
            with run_lock:
                if _running(project_id):
                    raise HTTPException(409, "工作区正在运行，请等待当前任务结束。")
                active_edits.add(project_id)
            try:
                return fn(project_id, payload)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            finally:
                with run_lock:
                    active_edits.discard(project_id)
        return wrapped

    def _make_engine(project_id: str) -> OrchestratorEngine:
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
        )

    def hook_run(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        meta = workspace_manager.get_workspace(project_id)
        start_unit = str(payload.get("start_unit") or "U1").upper()
        confirm_mode = str(payload.get("u1_confirm_mode") or meta.u1_confirm_mode or "manual")

        with run_lock:
            if start_unit not in ("U1", "U2", "U3", "U4", "U5") or confirm_mode not in ("auto", "manual"):
                raise HTTPException(422, "无效的执行单元或确认模式。")
            if _running(project_id):
                return {"accepted": False, "running": True, "project_id": project_id, "message": "Pipeline already running."}

            def _worker() -> None:
                try:
                    engine = _make_engine(project_id)
                    engine.run_pipeline(start_unit=start_unit, confirm_mode=confirm_mode)  # type: ignore[arg-type]
                except Exception as exc:
                    message = f"启动失败，请检查模型与工作区配置。{type(exc).__name__}"
                    ws = workspace_manager.workspace_paths(project_id)
                    ledger = UnitLedger(ws)
                    failed = next((u for u, cp in ledger.load().units.items() if cp.status == "running"), start_unit)
                    ledger.update(failed, status="failed", notes=message)
                    sse_hub.publish(project_id, "unit_status", {"unit": failed, "status": "failed", "error": message})
                finally:
                    with run_lock:
                        active_runs.pop(project_id, None)
                    sse_hub.publish(project_id, "workflow_done", {"running": False})

            t = threading.Thread(target=_worker, name=f"nma-run-{project_id}", daemon=True)
            active_runs[project_id] = t
            t.start()
        return {"accepted": True, "project_id": project_id, "start_unit": start_unit, "confirm_mode": confirm_mode}

    def hook_confirm(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        unit = str(payload.get("unit") or "U1").upper()
        approved = bool(payload.get("approved", True))
        notes = str(payload.get("notes") or "")
        with run_lock:
            if _running(project_id):
                raise HTTPException(409, "请等待当前任务结束。")
            try:
                res = _make_engine(project_id).confirm_unit(unit, approved=approved, notes=notes)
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
                if unit in ("U1", "U2") and UnitLedger(ws).get(unit).status == "paused_confirm":
                    scheduled = hook_run(project_id, {"start_unit": unit, "u1_confirm_mode": "manual"})["accepted"]
            return {"recorded": True, "entry": payload, "scheduled": scheduled}
        entry = record_intervention(
            ws,
            unit=str(payload.get("unit") or "U2"),
            user_raw_text=str(payload.get("user_raw_text") or ""),
            scope=payload.get("scope") or [],
            accepted=payload.get("accepted") or [],
            rejected=payload.get("rejected") or [],
        )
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
        ledger = UnitLedger(ws).load()
        snaps = VersionStore(ws).list_snapshots()
        pending = next((u for u, cp in ledger.units.items() if cp.status == "paused_confirm"), None)
        preview = ws.intake_report_md if pending == "U1" else ws.reports_dir / "MODEL_DESIGN.md"
        summary = preview.read_text(encoding="utf-8-sig")[:1500] if pending and preview.is_file() else ""
        return {
            "running": _running(project_id),
            "confirmation_summary": summary,
            "project_id": project_id,
            "units": {k: v.model_dump(mode="json") for k, v in ledger.units.items()},
            "snapshots": snaps[:10],
        }

    return {
        "run": hook_run,
        "confirm": hook_confirm,
        "intervene": hook_intervene,
        "focus_patch": _exclusive(hook_focus_patch),
        "undo": _exclusive(hook_undo),
        "assistant": _exclusive(hook_assistant),
        "figure_redo": _exclusive(hook_figure_redo),
        "status": hook_status,
    }
