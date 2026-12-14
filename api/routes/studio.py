"""Studio HTTP route adapters for app defaults, local dirs, OS reveal, logs, documents, and revisions."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

from api.deps import app_paths, require_workspace, workspace_manager
from api.services.studio_service import (
    browse_dirs_payload,
    get_settings_payload,
    list_documents_payload,
    list_revisions_payload,
    read_document_content,
    read_workspace_logs,
    reveal_location,
    save_settings_payload,
    update_output_dir_payload,
)
from core.contracts.schemas import AppSettings

router = APIRouter(tags=["studio"])


class OpenLocationRequest(BaseModel):
    """Reveal a workspace file or folder in the native operating system file explorer."""

    project_id: str = ""
    path: str = ""
    dry_run: bool = False


class OutputDirRequest(BaseModel):
    """Update a workspace deliverable mirror path and optionally synchronize immediately."""

    output_dir: str = ""
    sync_now: bool = False


@router.get("/api/studio/settings")
def get_studio_settings(request: Request) -> dict[str, Any]:
    """Return persisted application defaults for output directory, contest, and confirmation mode."""
    return get_settings_payload(app_paths(request))


@router.post("/api/studio/settings")
def save_studio_settings(body: AppSettings, request: Request) -> dict[str, Any]:
    """Validate and atomically persist Studio workspace defaults to config/app_settings.json."""
    return save_settings_payload(app_paths(request), body)


@router.get("/api/studio/dirs")
def browse_local_dirs(
    request: Request,
    path: str = Query(default=""),
) -> dict[str, Any]:
    """Safe read-only local directory listing for selecting an output folder."""
    return browse_dirs_payload(app_paths(request), path=path)


@router.post("/api/studio/open-location")
def open_file_location(body: OpenLocationRequest, request: Request) -> dict[str, Any]:
    """Reveal a workspace file or directory in the OS file manager strictly within allowed roots."""
    return reveal_location(
        app_paths(request),
        workspace_manager(request),
        project_id=body.project_id,
        raw_path=body.path,
        dry_run=body.dry_run,
    )


@router.get("/api/workspaces/{project_id}/logs")
def get_workspace_logs(
    project_id: str,
    request: Request,
    after_seq: int = Query(default=0, ge=0),
    limit: int = Query(default=400, ge=1, le=2000),
) -> dict[str, Any]:
    """Return structured execution logs persisted in run.log.jsonl, grouped by stage U1..U5."""
    _, ws, _ = require_workspace(request, project_id)
    return read_workspace_logs(project_id, ws, after_seq=after_seq, limit=limit)


@router.get("/api/workspaces/{project_id}/documents")
def list_workspace_documents(project_id: str, request: Request) -> dict[str, Any]:
    """List reports, code, and deliverables across work/ and 产物/, plus parsed stage_docs previews."""
    _, ws, _ = require_workspace(request, project_id)
    return list_documents_payload(project_id, ws)


@router.get("/api/workspaces/{project_id}/documents/content")
def get_workspace_document_content(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
) -> dict[str, Any]:
    """Read UTF-8 text content of one workspace file inside work/ or 产物/."""
    _, ws, _ = require_workspace(request, project_id)
    return read_document_content(project_id, ws, path)


@router.get("/api/workspaces/{project_id}/revisions")
def list_workspace_revisions(project_id: str, request: Request) -> dict[str, Any]:
    """Return real persisted revision history with before/after diffs from .workspace/versions/."""
    _, ws, _ = require_workspace(request, project_id)
    return list_revisions_payload(project_id, ws)


@router.post("/api/workspaces/{project_id}/output-dir")
def update_workspace_output_dir(
    project_id: str,
    body: OutputDirRequest,
    request: Request,
) -> dict[str, Any]:
    """Update a workspace deliverable mirror folder and optionally sync current 产物/ immediately."""
    manager, ws, _ = require_workspace(request, project_id)
    return update_output_dir_payload(
        manager,
        ws,
        project_id,
        output_dir=body.output_dir,
        sync_now=body.sync_now,
    )
