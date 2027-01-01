"""Shared FastAPI state dependencies and structured error builders for API routes."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request

from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ProjectMeta
from core.contracts.state_io import CorruptStateFileError
from core.workspace.manager import WorkspaceManager, WorkspaceMetadataCorruptError
from core.workspace.paths import WorkspacePaths
from core.workspace.store import CorruptFileInfo


def app_paths(request: Request) -> AppPaths:
    """Return the AppPaths bound to this FastAPI application."""
    return request.app.state.app_paths


def workspace_manager(request: Request) -> WorkspaceManager:
    """Return the WorkspaceManager bound to this FastAPI application."""
    return request.app.state.workspace_manager


def sse_hub(request: Request) -> SSEHub:
    """Return the SSEHub bound to this FastAPI application."""
    return request.app.state.sse_hub


def run_coordinator(request: Request) -> Any | None:
    """Return the RunCoordinator bound to this FastAPI application, if present."""
    return getattr(request.app.state, "run_coordinator", None)


def require_workspace(request: Request, project_id: str) -> tuple[WorkspaceManager, WorkspacePaths, ProjectMeta]:
    """Resolve an existing workspace or raise HTTP 404."""
    manager = workspace_manager(request)
    try:
        meta = manager.get_workspace(project_id)
    except WorkspaceMetadataCorruptError as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "workspace_metadata_corrupt",
                "degraded": True,
                "message": str(exc),
                "file": exc.path.name,
                "backup": exc.backup_path.name if exc.backup_path else "",
                "project_id": project_id,
            },
        ) from exc
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=f"Workspace not found: {project_id}") from exc
    return manager, manager.workspace_paths(project_id), meta


def corrupt_state_detail(exc: CorruptStateFileError) -> dict[str, Any]:
    """Build the canonical fail-closed JSON detail payload for a corrupt state file."""
    info = CorruptFileInfo.from_error(exc)
    return {
        "code": "corrupt_state_file",
        "degraded": True,
        "message": info.message,
        "file": info.file,
        "backup": info.backup,
    }


def corrupt_http_error(exc: CorruptStateFileError) -> HTTPException:
    """Wrap a CorruptStateFileError in a structured HTTP 500 exception."""
    return HTTPException(status_code=500, detail=corrupt_state_detail(exc))
