"""FastAPI application factory with single-port web/dist static hosting."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.local_access import LocalOnlyMiddleware
from api.routes.model_config import router as model_config_router
from api.routes.telemetry import router as telemetry_router
from api.routes.workflow import router as workflow_router
from api.routes.workspaces import router as workspaces_router
from api.services.sse_hub import SSEHub
from api.services.workflow_hooks import build_default_workflow_hooks
from core.contracts.app_paths import AppPaths
from core.runner.zcode_runner import detect_zcode_runtime
from core.workspace.manager import WorkspaceManager
from runtime.doctor import run_doctor


def create_app(
    app_paths: AppPaths | None = None,
    *,
    workflow_hooks: dict[str, Any] | None = None,
) -> FastAPI:
    """Create the FastAPI application wired to AppPaths, WorkspaceManager, SSEHub, and static SPA."""
    paths = app_paths or AppPaths.default()
    app = FastAPI(title="NewMathAgent", version="2.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(LocalOnlyMiddleware)

    app.state.app_paths = paths
    app.state.workspace_manager = WorkspaceManager(paths)
    app.state.sse_hub = SSEHub()
    default_hooks = build_default_workflow_hooks(paths, app.state.workspace_manager, app.state.sse_hub)
    if workflow_hooks:
        default_hooks.update(workflow_hooks)
    app.state.workflow_hooks = default_hooks

    app.include_router(model_config_router)
    app.include_router(telemetry_router)
    app.include_router(workspaces_router)
    app.include_router(workflow_router)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        try:
            det = detect_zcode_runtime(paths)
            mode, source = det.engine_mode, det.source
        except FileNotFoundError:
            mode, source = "stock_fallback", "unavailable"
        return {
            "status": "ok",
            "engine_mode": mode,
            "engine_source": source,
            "has_web_dist": (paths.web_dist_dir / "index.html").is_file(),
        }

    @app.get("/api/health/doctor")
    def health_doctor() -> dict[str, Any]:
        return run_doctor(paths)

    dist_dir = paths.web_dist_dir
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="web_assets")

    index_html = dist_dir / "index.html"
    if index_html.is_file():
        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="API route not found")
            candidate = (dist_dir / full_path).resolve()
            if full_path and candidate.is_file() and dist_dir.resolve() in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(index_html)

    return app


app = create_app()
