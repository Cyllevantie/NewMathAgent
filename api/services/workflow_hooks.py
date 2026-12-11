"""Default FastAPI workflow hooks wiring OrchestratorEngine, FocusPatch, Custody, and Assistant."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from api.services.env_store import read_secret
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.custody import SandboxRedrawHandle, adopt_sandbox_figure, start_figure_sandbox
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.ledger import UnitLedger
from core.patch.assistant import WorkspaceAssistant
from core.patch.focus_patch import FocusPatchEngine, RevisionMismatchError
from core.patch.intervention import record_intervention
from core.patch.versions import VersionStore
from core.workspace.manager import WorkspaceManager


def _load_profile(app_paths: AppPaths) -> ModelProfile:
    if app_paths.model_profile_json.is_file():
        try:
            return ModelProfile.model_validate_json(app_paths.model_profile_json.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    if app_paths.model_profile_example.is_file():
        try:
            return ModelProfile.model_validate_json(app_paths.model_profile_example.read_text(encoding="utf-8"))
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
    run_lock = threading.Lock()

    def _make_engine(project_id: str) -> OrchestratorEngine:
        ws = workspace_manager.workspace_paths(project_id)
        profile = _load_profile(app_paths)
        api_key = read_secret("ZCODE_API_KEY", app_paths)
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
            existing = active_runs.get(project_id)
            if existing is not None and existing.is_alive():
                return {"accepted": False, "running": True, "project_id": project_id, "message": "Pipeline already running."}

            def _worker() -> None:
                try:
                    engine = _make_engine(project_id)
                    engine.run_pipeline(start_unit=start_unit, confirm_mode=confirm_mode)  # type: ignore[arg-type]
                except Exception as exc:
                    sse_hub.publish(project_id, "error", {"message": str(exc)})

            t = threading.Thread(target=_worker, name=f"nma-run-{project_id}", daemon=True)
            active_runs[project_id] = t
            t.start()
        return {"accepted": True, "project_id": project_id, "start_unit": start_unit, "confirm_mode": confirm_mode}

    def hook_confirm(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        unit = str(payload.get("unit") or "U1").upper()
        approved = bool(payload.get("approved", True))
        notes = str(payload.get("notes") or "")
        engine = _make_engine(project_id)
        res = engine.confirm_unit(unit, approved=approved, notes=notes)  # type: ignore[arg-type]
        return {"accepted": True, "project_id": project_id, **res}

    def hook_intervene(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        if "id" in payload and "timestamp" in payload:
            return {"recorded": True, "entry": payload}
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
        api_key = read_secret("ZCODE_API_KEY", app_paths)
        assistant = WorkspaceAssistant(ws, profile, api_key, project_id=project_id, app_paths=app_paths)
        reply = assistant.chat(str(payload.get("message") or ""))
        return {"accepted": reply.ok, "reply": reply.reply, "session_id": reply.session_id, "error": reply.error}

    def hook_figure_redo(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        fig_id = str(payload.get("fig_id") or "")
        adopt = bool(payload.get("adopt", False))
        if adopt:
            sandbox_dir_raw = str(payload.get("sandbox_dir") or "")
            if not sandbox_dir_raw:
                matches = sorted(ws.sandbox_dir.glob(f"fig_patch_{fig_id}_*"))
                if not matches:
                    return {"accepted": False, "error": f"No sandbox found for figure {fig_id}."}
                sandbox_dir = matches[-1]
            else:
                sandbox_dir = Path(sandbox_dir_raw)
            orig_pdf = ws.figures_dir / f"{fig_id}.pdf"
            handle = SandboxRedrawHandle(
                fig_id=fig_id,
                sandbox_dir=sandbox_dir,
                sandbox_src=None,
                sandbox_pdf=sandbox_dir / orig_pdf.name,
                sandbox_png=sandbox_dir / orig_pdf.with_suffix(".png").name,
                original_src=None,
                original_pdf=orig_pdf,
                original_png=orig_pdf.with_suffix(".png"),
            )
            adopted = adopt_sandbox_figure(ws, handle)
            sse_hub.publish(project_id, "figure_adopted", {"fig_id": fig_id, "ok": True})
            return {"accepted": True, "adopted": adopted}

        sandbox = start_figure_sandbox(ws, fig_id=fig_id)
        sse_hub.publish(project_id, "figure_sandbox_created", {"fig_id": fig_id, "sandbox_dir": str(sandbox.sandbox_dir)})
        return {
            "accepted": True,
            **sandbox.to_dict(),
            "instruction": str(payload.get("instruction") or ""),
            "template_id": str(payload.get("template_id") or ""),
            "palette": str(payload.get("palette") or ""),
        }

    def hook_status(project_id: str, _payload: dict[str, Any]) -> dict[str, Any]:
        ws = workspace_manager.workspace_paths(project_id)
        ledger = UnitLedger(ws).load()
        snaps = VersionStore(ws).list_snapshots()
        return {
            "project_id": project_id,
            "units": {k: v.model_dump(mode="json") for k, v in ledger.units.items()},
            "snapshots": snaps[:10],
        }

    return {
        "run": hook_run,
        "confirm": hook_confirm,
        "intervene": hook_intervene,
        "focus_patch": hook_focus_patch,
        "undo": hook_undo,
        "assistant": hook_assistant,
        "figure_redo": hook_figure_redo,
        "status": hook_status,
    }
