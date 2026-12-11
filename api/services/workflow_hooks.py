"""Default FastAPI workflow hooks wiring OrchestratorEngine, FocusPatch, Custody, and Assistant."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from api.services.env_store import read_secret
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.checker import inspect_figure
from core.figures.custody import SandboxRedrawHandle, adopt_sandbox_figure, start_figure_sandbox
from core.figures.html_export import export_html_to_pdf
from core.figures.vision_client import make_vision_callback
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
        fig_id = str(payload.get("fig_id") or "").strip()
        adopt = bool(payload.get("adopt", False))
        palette = str(payload.get("palette") or "blue").strip() or "blue"
        template_id = str(payload.get("template_id") or "").strip()
        instruction = str(payload.get("instruction") or "").strip()

        reg_entry: dict[str, Any] = {}
        if ws.figures_registry_json.is_file():
            try:
                loaded = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("figures"), dict):
                    val = loaded["figures"].get(fig_id)
                    if isinstance(val, dict):
                        reg_entry = val
            except (OSError, ValueError):
                pass

        orig_src: Path | None = None
        if reg_entry.get("src_path"):
            cand = ws.root / str(reg_entry["src_path"])
            if cand.is_file():
                orig_src = cand
        if orig_src is None:
            for ext in (".html", ".py"):
                for cand in (ws.figures_dir / f"{fig_id}{ext}", ws.figures_dir / f"gen_{fig_id}{ext}"):
                    if cand.is_file():
                        orig_src = cand
                        break
                if orig_src is not None:
                    break

        orig_pdf = (ws.root / str(reg_entry["pdf_path"])) if reg_entry.get("pdf_path") else (ws.figures_dir / f"{fig_id}.pdf")
        width_mm = float(reg_entry.get("width_mm") or 160.0)

        if adopt:
            sandbox_dir_raw = str(payload.get("sandbox_dir") or "").strip()
            if not sandbox_dir_raw:
                matches = sorted(ws.sandbox_dir.glob(f"fig_patch_{fig_id}_*"))
                if not matches:
                    return {"accepted": False, "error": f"No sandbox found for figure {fig_id}."}
                sandbox_dir = matches[-1]
            else:
                sandbox_dir = Path(sandbox_dir_raw).resolve()
                if ws.sandbox_dir.resolve() not in sandbox_dir.parents and sandbox_dir != ws.sandbox_dir.resolve():
                    return {"accepted": False, "error": "sandbox_dir must reside under .workspace/_sandbox/."}

            sb_src: Path | None = None
            target_orig_src = orig_src
            for ext in (".html", ".py"):
                cand = sandbox_dir / f"{fig_id}{ext}"
                if cand.is_file():
                    sb_src = cand
                    if target_orig_src is None:
                        target_orig_src = ws.figures_dir / cand.name
                    break
            if sb_src is None and orig_src is not None and (sandbox_dir / orig_src.name).is_file():
                sb_src = sandbox_dir / orig_src.name

            handle = SandboxRedrawHandle(
                fig_id=fig_id,
                sandbox_dir=sandbox_dir,
                sandbox_src=sb_src,
                sandbox_pdf=sandbox_dir / orig_pdf.name,
                sandbox_png=sandbox_dir / orig_pdf.with_suffix(".png").name,
                original_src=target_orig_src,
                original_pdf=orig_pdf,
                original_png=orig_pdf.with_suffix(".png"),
            )
            adopted = adopt_sandbox_figure(ws, handle)
            track = "html_katex" if (target_orig_src and target_orig_src.suffix.lower() == ".html") else str(reg_entry.get("track") or "matplotlib")
            inspect_figure(
                ws,
                fig_id=fig_id,
                pdf_path=orig_pdf,
                src_path=target_orig_src,
                track=track,
                expected_width_mm=width_mm,
                update_registry=True,
            )
            sse_hub.publish(project_id, "figure_adopted", {"fig_id": fig_id, "ok": True})
            return {"accepted": True, "adopted": adopted}

        sandbox = start_figure_sandbox(ws, fig_id=fig_id, src_path=orig_src, pdf_path=orig_pdf)
        redraw_mode = "staged"
        redraw_error = ""
        check_summary: dict[str, Any] | None = None

        # Mode A: HTML template or existing HTML source -> real vector PDF+PNG render inside sandbox.
        tpl_path: Path | None = None
        if template_id:
            for base_root in (app_paths.root, Path(__file__).resolve().parents[2]):
                cand = base_root / "core" / "figures" / "html_templates" / f"{template_id}.html"
                if cand.is_file():
                    tpl_path = cand
                    break
        html_source: Path | None = None
        if tpl_path is not None and tpl_path.is_file():
            html_source = sandbox.sandbox_dir / f"{fig_id}.html"
            shutil.copy2(tpl_path, html_source)
            redraw_mode = "html_template"
        elif sandbox.sandbox_src is not None and sandbox.sandbox_src.suffix.lower() == ".html":
            html_source = sandbox.sandbox_src
            redraw_mode = "html_source"

        if html_source is not None:
            if instruction:
                text = html_source.read_text(encoding="utf-8", errors="replace")
                note = f"\n<!-- sandbox_instruction: {instruction.replace('-->', '')} -->\n"
                html_source.write_text(text + note, encoding="utf-8")
            exp = export_html_to_pdf(
                html_source,
                sandbox.sandbox_pdf,
                width_mm=width_mm,
                height_mm=72.0,
                palette=palette,
                out_png=sandbox.sandbox_png,
            )
            if not exp.ok:
                redraw_error = exp.error
            else:
                vfn = make_vision_callback(mode="figure", app_paths=app_paths)
                check_res = inspect_figure(
                    ws,
                    fig_id=fig_id,
                    pdf_path=sandbox.sandbox_pdf,
                    src_path=html_source,
                    track="html_katex",
                    expected_width_mm=width_mm,
                    vision_fn=vfn,
                    update_registry=False,
                )
                check_summary = check_res.to_dict()
        elif sandbox.sandbox_src is not None and sandbox.sandbox_src.suffix.lower() == ".py":
            redraw_mode = "python_script"
            env = dict(os.environ)
            env["PYTHONUTF8"] = "1"
            env["NMA_FIG_OUT_PDF"] = str(sandbox.sandbox_pdf)
            env["NMA_FIG_OUT_PNG"] = str(sandbox.sandbox_png)
            env["NMA_FIG_PALETTE"] = palette
            env["NMA_FIG_INSTRUCTION"] = instruction
            proc = subprocess.run(
                [sys.executable, str(sandbox.sandbox_src)],
                cwd=str(sandbox.sandbox_dir),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
            )
            if proc.returncode != 0:
                redraw_error = (proc.stderr or proc.stdout or f"Script exited with {proc.returncode}")[-600:]
            elif sandbox.sandbox_pdf.is_file():
                vfn = make_vision_callback(mode="figure", app_paths=app_paths)
                check_res = inspect_figure(
                    ws,
                    fig_id=fig_id,
                    pdf_path=sandbox.sandbox_pdf,
                    src_path=sandbox.sandbox_src,
                    track=str(reg_entry.get("track") or "matplotlib"),
                    expected_width_mm=width_mm,
                    vision_fn=vfn,
                    update_registry=False,
                )
                check_summary = check_res.to_dict()
        elif sandbox.sandbox_pdf.is_file():
            check_res = inspect_figure(
                ws,
                fig_id=fig_id,
                pdf_path=sandbox.sandbox_pdf,
                track=str(reg_entry.get("track") or "matplotlib"),
                expected_width_mm=width_mm,
                update_registry=False,
            )
            check_summary = check_res.to_dict()

        before_rel = (
            sandbox.original_png.relative_to(ws.root).as_posix()
            if sandbox.original_png.is_file()
            else (sandbox.original_pdf.relative_to(ws.root).as_posix() if sandbox.original_pdf.is_file() else "")
        )
        after_rel = (
            sandbox.sandbox_png.relative_to(ws.root).as_posix()
            if sandbox.sandbox_png.is_file()
            else (sandbox.sandbox_pdf.relative_to(ws.root).as_posix() if sandbox.sandbox_pdf.is_file() else "")
        )
        before_url = f"/api/workspaces/{project_id}/figures/preview?path={before_rel}" if before_rel else ""
        after_url = f"/api/workspaces/{project_id}/figures/preview?path={after_rel}" if after_rel else ""

        sse_hub.publish(
            project_id,
            "figure_sandbox_created",
            {"fig_id": fig_id, "sandbox_dir": str(sandbox.sandbox_dir), "mode": redraw_mode},
        )
        return {
            "accepted": not bool(redraw_error),
            "mode": redraw_mode,
            "error": redraw_error,
            **sandbox.to_dict(),
            "before_preview_url": before_url,
            "after_preview_url": after_url,
            "check_result": check_summary,
            "instruction": instruction,
            "template_id": template_id,
            "palette": palette,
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
