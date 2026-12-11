"""Frozen workflow, intervention, focus-patch, figure-template, and assistant route mounts."""

from __future__ import annotations

import json
import os
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from api.services.sse_hub import SSEHub
from core.context.pin_anchors import refresh_pin_anchors
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import DecisionEntry, DecisionsLedger, utc_now_iso
from core.workspace.manager import WorkspaceManager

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
    adopt: bool = False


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
    return {
        "templates": templates,
        "recipes": recipes,
        "palettes": ["ink", "blue", "mist", "print"],
        "count": len(templates),
        "recipe_count": len(recipes),
    }


@router.post("/api/workspaces/{project_id}/intervene")
def post_workspace_intervene(project_id: str, body: InterveneRequest, request: Request) -> dict[str, Any]:
    """Record a user intervention into .workspace/decisions.json, refresh pin anchors, and push SSE."""
    manager = _ensure_workspace(request, project_id)
    ws = manager.workspace_paths(project_id)

    ledger = DecisionsLedger()
    if ws.decisions_json.is_file():
        try:
            ledger = DecisionsLedger.model_validate_json(ws.decisions_json.read_text(encoding="utf-8"))
        except ValueError:
            ledger = DecisionsLedger()

    entry = DecisionEntry(
        id=f"dec_{uuid.uuid4().hex[:8]}",
        unit=body.unit,
        scope=body.scope,
        type="intervention",
        user_raw_text=body.user_raw_text,
        accepted=body.accepted,
        rejected=body.rejected,
        timestamp=utc_now_iso(),
    )
    ledger.entries.append(entry)
    tmp = ws.decisions_json.with_suffix(".json.tmp")
    tmp.write_bytes((ledger.model_dump_json(indent=2) + "\n").encode("utf-8"))
    os.replace(tmp, ws.decisions_json)

    refresh_pin_anchors(ws)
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
