"""Three-tier prompt-cache and context-health telemetry API."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request

from api.deps import require_workspace
from core.context.telemetry import TelemetryStore, build_cache_panel_payload

router = APIRouter(tags=["telemetry"])


@router.get("/api/telemetry/cache")
def get_cache_telemetry(
    request: Request,
    project_id: str = Query(..., min_length=1),
    unit: str | None = Query(default=None),
) -> dict[str, Any]:
    """Return 3-tier global, per-unit, and step-curve cache telemetry plus automated alerts."""
    _, ws, _ = require_workspace(request, project_id)
    store = TelemetryStore(ws.telemetry_steps_jsonl, project_id=project_id)
    steps = store.read_all()
    return build_cache_panel_payload(steps, project_id=project_id, unit_filter=unit)
