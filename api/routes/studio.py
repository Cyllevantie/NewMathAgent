"""Studio HTTP route adapters for app defaults, local dirs, OS reveal, logs, documents, and revisions."""

from __future__ import annotations

import json
import mimetypes
import queue
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel

from api.deps import app_paths, require_workspace, workspace_manager
from api.services.file_preview_service import (
    list_archive_entries,
    read_archive_text_preview,
    read_excel_preview,
    resolve_workspace_any_file,
)
from api.services.studio_service import (
    browse_dirs_payload,
    get_settings_payload,
    list_documents_payload,
    workspace_versions,
    list_revisions_payload,
    read_document_content,
    read_workspace_logs,
    reveal_location,
    save_settings_payload,
    update_output_dir_payload,
)
from core.contracts.schemas import AppSettings
from core.context.live_thinking import LiveThinkingStore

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


class TeamNumberRequest(BaseModel):
    """Set or clear the contestant team number for an existing workspace."""

    team_number: str = ""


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
    limit: int = Query(default=400, ge=1, le=200000),
    full: bool = Query(default=False),
    unit_limit: int = Query(default=1000, ge=0, le=200000),
) -> dict[str, Any]:
    """Return structured execution logs persisted in run.log.jsonl, grouped by stage U1..U5."""
    _, ws, _ = require_workspace(request, project_id)
    return read_workspace_logs(project_id, ws, after_seq=after_seq, limit=limit, full=full, unit_limit=unit_limit)


@router.get("/api/workspaces/{project_id}/review-tree")
def get_workspace_review_tree(project_id: str, request: Request) -> dict[str, Any]:
    """Lightweight per-stage sub-agent review tree aggregated from real run logs and verdicts."""
    from api.services.review_tree_service import build_review_tree

    _, ws, _ = require_workspace(request, project_id)
    return build_review_tree(ws)


@router.get("/api/workspaces/{project_id}/versions")
def get_workspace_versions(project_id: str, request: Request) -> dict[str, str]:
    """Cheap change detector for local writes, missed SSE events and reconnects."""
    _, ws, _ = require_workspace(request, project_id)
    return workspace_versions(ws)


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


@router.get("/api/workspaces/{project_id}/documents/raw")
def get_workspace_document_raw(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
    entry: str = Query(default=""),
    inline: bool = Query(default=True),
) -> Response:
    """Serve any workspace file inside work/ or 产物/, optionally one entry inside a zip."""
    from api.services.file_preview_service import read_archive_entry

    _, ws, _ = require_workspace(request, project_id)
    target = resolve_workspace_any_file(ws, path)
    if entry:
        raw, info = read_archive_entry(ws, path, entry)
        media_type, _ = mimetypes.guess_type(info.filename)
        disposition = "inline" if inline else "attachment"
        filename = quote(entry.replace("\\", "/").split("/")[-1], safe="")
        return Response(
            content=raw,
            media_type=media_type or "application/octet-stream",
            headers={"Content-Disposition": f"{disposition}; filename*=utf-8''{filename}", "Cache-Control": "no-store"},
        )
    media_type, _ = mimetypes.guess_type(target.name)
    return FileResponse(
        path=target,
        media_type=media_type or "application/octet-stream",
        filename=target.name,
        content_disposition_type="inline" if inline else "attachment",
    )


@router.get("/api/workspaces/{project_id}/documents/archive")
def get_workspace_document_archive(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
    prefix: str = Query(default=""),
) -> dict[str, Any]:
    """List direct children of one directory inside a workspace zip archive."""
    _, ws, _ = require_workspace(request, project_id)
    return list_archive_entries(ws, path, prefix=prefix)


@router.get("/api/workspaces/{project_id}/documents/archive/text")
def get_workspace_document_archive_text(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
    entry: str = Query(..., min_length=1),
) -> dict[str, Any]:
    """Return text content preview for one entry inside a workspace archive."""
    _, ws, _ = require_workspace(request, project_id)
    return read_archive_text_preview(ws, path, entry)


@router.get("/api/workspaces/{project_id}/documents/excel")
def get_workspace_document_excel(
    project_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
    entry: str = Query(default=""),
    sheet: str = Query(default=""),
) -> dict[str, Any]:
    """Return bounded sheet-grid JSON for an Excel file in the workspace or zip entry."""
    _, ws, _ = require_workspace(request, project_id)
    return read_excel_preview(ws, path, entry=entry, sheet=sheet)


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


@router.post("/api/workspaces/{project_id}/team-number")
def update_workspace_team_number(
    project_id: str,
    body: TeamNumberRequest,
    request: Request,
) -> dict[str, Any]:
    """Persist team number and optionally recompile/republish the paper with it."""
    from api.services.team_number_service import sync_team_number_to_paper

    manager, ws, _ = require_workspace(request, project_id)
    return sync_team_number_to_paper(ws, manager, project_id, body.team_number)


@router.get("/api/workspaces/{project_id}/live-thinking")
def get_workspace_live_thinking(
    project_id: str,
    request: Request,
    channel: str = Query(default="primary", max_length=32),
) -> dict[str, Any]:
    """Return the in-memory reasoning stream for a running chat turn or stage (never persisted)."""
    require_workspace(request, project_id)
    safe_channel = channel if channel.replace("_", "").replace("-", "").isalnum() else "primary"
    return LiveThinkingStore.snapshot(LiveThinkingStore.key(project_id, safe_channel))


@router.get("/api/workspaces/{project_id}/live-thinking/stream")
def stream_workspace_live_thinking(
    project_id: str,
    request: Request,
    channel: str = Query(default="primary", max_length=32),
) -> StreamingResponse:
    """Push reasoning snapshots as they arrive (SSE) so the UI can render deltas without polling."""
    require_workspace(request, project_id)
    safe_channel = channel if channel.replace("_", "").replace("-", "").isalnum() else "primary"
    key = LiveThinkingStore.key(project_id, safe_channel)

    def _events():
        listener = LiveThinkingStore.subscribe(key)
        try:
            yield f"data: {json.dumps(LiveThinkingStore.snapshot(key), ensure_ascii=False)}\n\n"
            while True:
                try:
                    snapshot = listener.get(timeout=15.0)
                except queue.Empty:
                    # Keep proxies and the browser from considering the stream idle.
                    yield ": keepalive\n\n"
                    continue
                yield f"data: {json.dumps(snapshot, ensure_ascii=False)}\n\n"
        finally:
            LiveThinkingStore.unsubscribe(key, listener)

    return StreamingResponse(
        _events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )
