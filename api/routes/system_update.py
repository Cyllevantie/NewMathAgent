"""HTTP endpoints for checking and applying GitHub branch updates safely in-place."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from api.deps import app_paths as _app_paths
from api.services.updater_service import (
    ActiveTaskConflictError,
    apply_update,
    check_for_updates,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["system_update"])


class ApplyUpdateRequest(BaseModel):
    """Options for applying an in-place branch update."""

    rebuild_web: bool = True


@router.get("/api/system/update/check")
def get_update_status(
    request: Request,
    force: bool = Query(default=False),
) -> dict[str, Any]:
    """Check whether the tracked GitHub branch has newer commits and report active tasks."""
    paths = _app_paths(request)
    coordinator = getattr(request.app.state, "run_coordinator", None)
    return check_for_updates(paths, coordinator=coordinator, force=force)


@router.post("/api/system/update/apply")
def post_apply_update(
    request: Request,
    body: ApplyUpdateRequest | None = None,
) -> dict[str, Any]:
    """Clone and sync the latest GitHub branch in-place, preserving workspaces and configs."""
    paths = _app_paths(request)
    coordinator = getattr(request.app.state, "run_coordinator", None)
    rebuild_web = body.rebuild_web if body is not None else True
    try:
        return apply_update(paths, coordinator=coordinator, rebuild_web=rebuild_web)
    except ActiveTaskConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "active_tasks_running",
                "message": str(exc),
                "active_tasks": exc.active_tasks,
            },
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409 if "正在执行" in str(exc) else 500, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("System update failed")
        raise HTTPException(status_code=500, detail=f"更新失败：{exc}") from exc
