"""Frozen workflow, intervention, focus-patch, figure-template, and assistant route mounts."""

from __future__ import annotations

import json
import mimetypes
from pathlib import Path
from typing import Any

import pymupdf
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.state_io import CorruptStateFileError
from core.patch.intervention import record_intervention
from core.workspace.manager import WorkspaceManager
from core.workspace.paths import WorkspacePathViolationError

router = APIRouter(tags=["workflow"])


class InterveneRequest(BaseModel):
    """Natural-language user intervention recorded into decisions.json and pin_anchors.json."""

    unit: str = "U2"
    scope: list[str] = Field(default_factory=list)
    user_raw_text: str
    accepted: list[str] = Field(default_factory=list)
    rejected: list[str] = Field(default_factory=list)


class RunWorkflowRequest(BaseModel):
    """Trigger execution of the full pipeline or a target unit."""

    start_unit: str = "U1"
    u1_confirm_mode: str | None = None


class ConfirmRequest(BaseModel):
    """Approve or adjust a U1/U2 confirmation card."""

    unit: str = "U1"
    approved: bool = True
    notes: str = ""
    overrides: dict[str, Any] = Field(default_factory=dict)


class FocusPatchRequest(BaseModel):
    """Request or confirm a targeted dependency-scoped hotfix."""

    target_nodes: list[str] = Field(default_factory=list)
    instruction: str = ""
    proposal_revision: str = ""
    confirmed: bool = False


class UndoRequest(BaseModel):
    """Rollback a previous localized patch snapshot."""

    patch_id: str


class AssistantRequest(BaseModel):
    """Chat turn directed at the workspace-bound assistant."""

    message: str


class FigureRedoRequest(BaseModel):
    """Single-figure sandbox redraw request."""

    instruction: str = ""
    template_id: str = ""
    palette: str = ""
    sandbox_dir: str = ""
    adopt: bool = False
    manual_reviewed: bool = False
    caption: str = ""


def _ensure_workspace(request: Request, project_id: str) -> WorkspaceManager:
    manager: WorkspaceManager = request.app.state.workspace_manager
    try:
        manager.get_workspace(project_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc
    return manager


def _invoke_hook(request: Request, hook_name: str, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    hooks: dict[str, Any] = getattr(request.app.state, "workflow_hooks", {})
    fn = hooks.get(hook_name)
    if callable(fn):
        return fn(project_id, payload)
    return {
        "accepted": False,
        "implemented": False,
        "hook": hook_name,
        "project_id": project_id,
        "message": f"Workflow handler '{hook_name}' is not mounted in this runtime stage.",
    }


@router.get("/api/figures/templates")
def get_figure_templates(request: Request) -> dict[str, Any]:
    """Return available HTML diagram templates, palettes, and chart recipes."""
    paths: AppPaths = request.app.state.app_paths
    fig_dir = paths.root / "core" / "figures"
    if not (fig_dir / "templates.json").is_file():
        fig_dir = Path(__file__).resolve().parents[2] / "core" / "figures"
    templates_file = fig_dir / "templates.json"
    recipes_file = fig_dir / "recipes.json"
    templates: list[dict[str, Any]] = []
    recipes: list[dict[str, Any]] = []
    if templates_file.is_file():
        try:
            raw = json.loads(templates_file.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                templates = raw
            elif isinstance(raw, dict) and isinstance(raw.get("templates"), list):
                templates = raw["templates"]
        except (OSError, ValueError):
            templates = []
    if recipes_file.is_file():
        try:
            raw_r = json.loads(recipes_file.read_text(encoding="utf-8"))
            if isinstance(raw_r, dict) and isinstance(raw_r.get("recipes"), list):
                recipes = raw_r["recipes"]
        except (OSError, ValueError):
            recipes = []
    normalized_templates: list[dict[str, Any]] = []
    for item in templates:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or item.get("name") or item.get("id") or "")
        section = str(item.get("section") or item.get("category") or "diagram")
        kws = [str(k) for k in (item.get("keywords") or [])]
        desc = str(item.get("description") or f"适用章节：{section}；关键词：{' / '.join(kws[:5])}")
        normalized_templates.append(
            {
                **item,
                "title": title,
                "name": title,
                "section": section,
                "category": section,
                "keywords": kws,
                "description": desc,
            }
        )

    normalized_recipes: list[dict[str, Any]] = []
    for item in recipes:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or item.get("name") or item.get("id") or "")
        cat = str(item.get("category") or "general")
        highlights = [str(h) for h in (item.get("highlights") or [])]
        desc = str(item.get("description") or f"内置叙事高亮：{', '.join(highlights)}")
        normalized_recipes.append(
            {
                **item,
                "title": title,
                "name": title,
                "category": cat,
                "highlights": highlights,
                "description": desc,
            }
        )

    return {
        "templates": normalized_templates,
        "recipes": normalized_recipes,
        "palettes": ["ink", "blue", "mist", "print"],
        "count": len(normalized_templates),
        "recipe_count": len(normalized_recipes),
    }


@router.post("/api/workspaces/{project_id}/intervene")
def post_workspace_intervene(project_id: str, body: InterveneRequest, request: Request) -> dict[str, Any]:
    """Parse and record a user intervention into decisions.json, refresh pin_anchors.json, and push SSE."""
    manager = _ensure_workspace(request, project_id)
    ws = manager.workspace_paths(project_id)

    try:
        entry = record_intervention(
            ws,
            unit=body.unit,
            user_raw_text=body.user_raw_text,
            scope=body.scope,
            accepted=body.accepted,
            rejected=body.rejected,
        )
    except CorruptStateFileError as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "corrupt_state_file",
                "degraded": True,
                "message": str(exc),
                "file": exc.path.name,
                "backup": exc.backup_path.name if exc.backup_path else "",
            },
        ) from exc
    hub: SSEHub = request.app.state.sse_hub
    hub.publish(project_id, "intervention", entry.model_dump(mode="json"))

    hooks: dict[str, Any] = getattr(request.app.state, "workflow_hooks", {})
    if callable(hooks.get("intervene")):
        return hooks["intervene"](project_id, entry.model_dump(mode="json"))
    return {"recorded": True, "entry": entry.model_dump(mode="json")}


@router.get("/api/workspaces/{project_id}/status")
def get_workspace_workflow_status(project_id: str, request: Request) -> dict[str, Any]:
    """Return unit execution states, judge verdicts, and recent patch undo snapshots."""
    _ensure_workspace(request, project_id)
    return _invoke_hook(request, "status", project_id, {})


@router.post("/api/workspaces/{project_id}/run")
def post_workspace_run(project_id: str, body: RunWorkflowRequest, request: Request) -> dict[str, Any]:
    """Start or resume workflow execution for one workspace."""
    _ensure_workspace(request, project_id)
    return _invoke_hook(request, "run", project_id, body.model_dump(mode="json"))


@router.post("/api/workspaces/{project_id}/cancel")
def post_workspace_cancel(project_id: str, request: Request) -> dict[str, Any]:
    """Cancel an active or unreconciled workflow execution for one workspace."""
    _ensure_workspace(request, project_id)
    return _invoke_hook(request, "cancel", project_id, {})


@router.post("/api/workspaces/{project_id}/confirm")
def post_workspace_confirm(project_id: str, body: ConfirmRequest, request: Request) -> dict[str, Any]:
    """Submit user confirmation for a paused confirmation card."""
    _ensure_workspace(request, project_id)
    return _invoke_hook(request, "confirm", project_id, body.model_dump(mode="json"))


@router.post("/api/workspaces/{project_id}/focus-patch")
def post_workspace_focus_patch(project_id: str, body: FocusPatchRequest, request: Request) -> dict[str, Any]:
    """Propose or execute a dependency-graph scoped hotfix."""
    _ensure_workspace(request, project_id)
    return _invoke_hook(request, "focus_patch", project_id, body.model_dump(mode="json"))


@router.post("/api/workspaces/{project_id}/undo")
def post_workspace_undo(project_id: str, body: UndoRequest, request: Request) -> dict[str, Any]:
    """Undo a localized patch snapshot."""
    _ensure_workspace(request, project_id)
    return _invoke_hook(request, "undo", project_id, body.model_dump(mode="json"))


@router.post("/api/workspaces/{project_id}/assistant")
def post_workspace_assistant(project_id: str, body: AssistantRequest, request: Request) -> dict[str, Any]:
    """Send a chat message to the workspace-bound assistant."""
    _ensure_workspace(request, project_id)
    return _invoke_hook(request, "assistant", project_id, body.model_dump(mode="json"))


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/redo")
def post_figure_redo(project_id: str, fig_id: str, body: FigureRedoRequest, request: Request) -> dict[str, Any]:
    """Trigger single-figure sandbox redraw or adopt a sandboxed redraw."""
    _ensure_workspace(request, project_id)
    payload = body.model_dump(mode="json")
    payload["fig_id"] = fig_id
    return _invoke_hook(request, "figure_redo", project_id, payload)


@router.get("/api/workspaces/{project_id}/figures")
def list_workspace_figures(project_id: str, request: Request) -> dict[str, Any]:
    """List workspace figures from registry and work/figures/ with preview URLs."""
    manager = _ensure_workspace(request, project_id)
    ws = manager.workspace_paths(project_id)

    registry_map: dict[str, dict[str, Any]] = {}
    if ws.figures_registry_json.is_file():
        try:
            loaded = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("figures"), dict):
                registry_map = {str(k): v for k, v in loaded["figures"].items() if isinstance(v, dict)}
        except (OSError, ValueError):
            pass

    discovered: dict[str, dict[str, Any]] = {}
    if ws.figures_dir.is_dir():
        for pdf in sorted(ws.figures_dir.glob("*.pdf")):
            fid = pdf.stem
            png = pdf.with_suffix(".png")
            rel_pdf = pdf.relative_to(ws.root).as_posix()
            rel_png = png.relative_to(ws.root).as_posix() if png.is_file() else rel_pdf
            discovered[fid] = {
                "fig_id": fid,
                "pdf_path": rel_pdf,
                "png_path": rel_png,
                "preview_url": f"/api/workspaces/{project_id}/figures/preview?path={rel_png}",
            }

    for fid, rec in registry_map.items():
        base = discovered.get(fid, {"fig_id": fid})
        merged = {**base, **rec}
        rel_preview = str(merged.get("png_path") or merged.get("pdf_path") or "")
        if rel_preview:
            merged["preview_url"] = f"/api/workspaces/{project_id}/figures/preview?path={rel_preview}"
        discovered[fid] = merged

    items = sorted(discovered.values(), key=lambda x: str(x.get("fig_id") or ""))
    return {"project_id": project_id, "count": len(items), "figures": items}


@router.get("/api/workspaces/{project_id}/figures/preview")
def preview_workspace_figure(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
) -> FileResponse:
    """Serve a PNG preview strictly from work/figures/ or .workspace/_sandbox/."""
    manager = _ensure_workspace(request, project_id)
    ws = manager.workspace_paths(project_id)
    try:
        target = ws.ensure_within_workspace(path)
    except WorkspacePathViolationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    allowed_roots = (ws.figures_dir.resolve(), ws.sandbox_dir.resolve())
    if not any(root == target or root in target.parents for root in allowed_roots):
        raise HTTPException(status_code=403, detail="Preview path must reside under work/figures/ or .workspace/_sandbox/.")
    if target.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".svg", ".pdf"}:
        raise HTTPException(status_code=400, detail="Unsupported figure preview file type.")
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Figure preview not found: {path}")

    if target.suffix.lower() == ".pdf":
        png_target = target.with_suffix(".png")
        if not png_target.is_file() or png_target.stat().st_mtime < target.stat().st_mtime:
            with pymupdf.open(str(target)) as doc:
                if len(doc) == 0:
                    raise HTTPException(status_code=400, detail="PDF has no pages.")
                doc[0].get_pixmap(dpi=160).save(str(png_target))
        target = png_target

    media_type, _ = mimetypes.guess_type(target.name)
    return FileResponse(path=target, media_type=media_type or "image/png", content_disposition_type="inline")
