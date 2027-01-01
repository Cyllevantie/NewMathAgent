"""FastAPI application factory with single-port web/dist static hosting."""

from __future__ import annotations

from contextlib import asynccontextmanager
import html
import importlib.util
from pathlib import Path
import shutil
from typing import Any, AsyncIterator
import uuid

import anyio
from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.deps import corrupt_state_detail
from api.local_access import LocalOnlyMiddleware, build_cors_origins, resolve_allowed_ports
from api.routes.figures import router as figures_router
from api.routes.mcp_settings import router as mcp_settings_router
from api.routes.model_cards import router as model_cards_router
from api.routes.model_config import router as model_config_router
from api.routes.runtime_settings import router as runtime_settings_router
from api.routes.studio import router as studio_router
from api.routes.system_update import router as system_update_router
from api.routes.telemetry import router as telemetry_router
from api.routes.workflow import router as workflow_router
from api.routes.workspaces import router as workspaces_router
from api.services.sse_hub import SSEHub
from api.services.workflow_hooks import build_default_workflow_hooks
from core.contracts.app_paths import AppPaths
from core.contracts.state_io import CorruptStateFileError
from core.context.live_thinking import LiveThinkingStore
from core.logging_setup import close_logging_handlers, configure_logging, request_id_var
from core.runner.zcode_runner import detect_zcode_runtime
from core.workspace.manager import WorkspaceManager
from core.runner.doctor import REQUIRED_PY_PACKAGES, run_doctor

_READINESS_PY_PACKAGES: tuple[str, ...] = REQUIRED_PY_PACKAGES


class _WebAssets(StaticFiles):
    """Windows may register .mjs as text/plain, which browsers reject for PDF.js workers."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if path.lower().endswith((".mjs", ".js")) and response.status_code in (200, 206):
            response.headers["Content-Type"] = "text/javascript; charset=utf-8"
        return response


def _evaluate_readiness(paths: AppPaths) -> dict[str, Any]:
    """Check runtime readiness: ZCode bundle/CLI, Node executable, and core Python dependencies."""
    zcode_ok = False
    mode = "stock_fallback"
    source = "unavailable"
    uses_node = False
    det_command: list[str] = []
    try:
        det = detect_zcode_runtime(paths)
        mode, source = det.engine_mode, det.source
        if det.command:
            det_command = list(det.command)
            first_bin = Path(det.command[0]).name.lower()
            uses_node = first_bin in ("node", "node.exe")
            if uses_node and len(det.command) >= 2:
                zcode_ok = Path(det.command[1]).is_file()
            else:
                zcode_ok = True
    except FileNotFoundError:
        zcode_ok = False

    node_bin = ""
    if uses_node and det_command and Path(det_command[0]).is_file():
        node_bin = str(det_command[0])
    if not node_bin:
        node_bin = shutil.which("node.exe") or shutil.which("node") or ""
    node_ok = bool(node_bin) if (uses_node or not zcode_ok) else True
    missing_pkgs = [pkg for pkg in _READINESS_PY_PACKAGES if importlib.util.find_spec(pkg) is None]
    deps_ok = len(missing_pkgs) == 0

    ready = zcode_ok and node_ok and deps_ok
    return {
        "status": "ok" if ready else "unready",
        "ready": ready,
        "app_root": str(paths.root.resolve()),
        "engine_mode": mode,
        "engine_source": source,
        "has_web_dist": (paths.web_dist_dir / "index.html").is_file(),
        "checks": {
            "zcode_runtime": {"ok": zcode_ok, "mode": mode, "source": source},
            "node": {"ok": node_ok, "path": node_bin or ""},
            "python_packages": {"ok": deps_ok, "missing": missing_pkgs},
        },
    }


def _missing_web_dist_html(paths: AppPaths) -> str:
    """Render a self-contained fallback page when web/dist has not been built yet."""
    root_escaped = html.escape(str(paths.root.resolve()))
    return (
        "<!doctype html>"
        "<html lang='zh-CN'><head><meta charset='utf-8'/>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'/>"
        "<title>NewMathAgent - 前端尚未构建</title>"
        "<style>"
        "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif;"
        "background:#f6f7f9;color:#1f2328;margin:0;padding:48px 20px;line-height:1.65;}"
        ".card{max-width:680px;margin:0 auto;background:#fff;border:1px solid #d0d7de;border-radius:12px;"
        "padding:28px 32px;box-shadow:0 4px 18px rgba(31,35,40,.06);}"
        "h1{margin:0 0 12px;font-size:20px;}p{margin:8px 0;color:#424a53;}"
        "pre{background:#f0f3f6;border:1px solid #d8dee4;border-radius:8px;padding:12px 14px;overflow:auto;font-size:13px;}"
        ".meta{font-size:12px;color:#656d76;margin-top:16px;}"
        "</style></head><body><div class='card'>"
        "<h1>后端服务已启动，但前端静态产物尚未构建</h1>"
        "<p>当前目录缺少 <code>web/dist/index.html</code>（构建产物默认不随代码仓库分发）。</p>"
        "<p>请在项目根目录执行以下命令完成构建，完成后直接刷新此页面即可：</p>"
        "<pre>pnpm --dir web install\npnpm --dir web run build</pre>"
        "<p>或直接通过 <code>run.bat</code> / <code>python runtime/launch.py</code> 启动（会自动检测并构建前端）。</p>"
        f"<p class='meta'>项目根目录：{root_escaped}</p>"
        "</div></body></html>"
    )


def create_app(
    app_paths: AppPaths | None = None,
    *,
    workflow_hooks: dict[str, Any] | None = None,
    service_port: int | None = None,
) -> FastAPI:
    """Create the FastAPI application wired to AppPaths, WorkspaceManager, SSEHub, and static SPA."""
    paths = app_paths or AppPaths.default()
    log_file = configure_logging(paths)
    allowed_ports = resolve_allowed_ports(service_port)
    cors_origins = build_cors_origins(service_port)

    @asynccontextmanager
    async def _lifespan(application: FastAPI) -> AsyncIterator[None]:
        pub = getattr(application.state, "live_thinking_publisher", None)
        if pub is not None:
            LiveThinkingStore.set_publisher(pub)
        try:
            yield
        finally:
            if pub is not None:
                with LiveThinkingStore._lock:
                    if LiveThinkingStore._publisher is pub:
                        LiveThinkingStore.set_publisher(None)
            hub = getattr(application.state, "sse_hub", None)
            if hub is not None and hasattr(hub, "close_all"):
                hub.close_all()
            shutdown_fn = getattr(application.state, "shutdown_workflows", None)
            if callable(shutdown_fn):
                await anyio.to_thread.run_sync(shutdown_fn)
            close_logging_handlers()

    app = FastAPI(title="NewMathAgent", version="2.0.0", lifespan=_lifespan)
    app.state.log_file = log_file

    @app.exception_handler(CorruptStateFileError)
    async def _handle_corrupt_state_file(_request: Request, exc: CorruptStateFileError) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": corrupt_state_detail(exc)})

    class _RequestIdMiddleware:
        """Pure ASGI middleware attaching X-Request-ID without buffering SSE streams."""

        def __init__(self, asgi_app: Any) -> None:
            self.asgi_app = asgi_app

        async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
            if scope.get("type") != "http":
                await self.asgi_app(scope, receive, send)
                return
            req_id = ""
            for raw_k, raw_v in scope.get("headers") or ():
                if raw_k.lower() == b"x-request-id":
                    req_id = raw_v.decode("latin-1", errors="ignore").strip()[:32]
                    break
            if not req_id:
                req_id = uuid.uuid4().hex[:12]
            token = request_id_var.set(req_id)

            async def _send_with_request_id(message: dict[str, Any]) -> None:
                if message.get("type") == "http.response.start":
                    headers = list(message.get("headers") or [])
                    headers = [(k, v) for k, v in headers if k.lower() != b"x-request-id"]
                    headers.append((b"x-request-id", req_id.encode("latin-1")))
                    message = {**message, "headers": headers}
                await send(message)

            try:
                await self.asgi_app(scope, receive, _send_with_request_id)
            finally:
                request_id_var.reset(token)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(LocalOnlyMiddleware, allowed_ports=allowed_ports)
    app.add_middleware(_RequestIdMiddleware)

    app.state.app_paths = paths
    app.state.allowed_ports = allowed_ports
    app.state.cors_origins = cors_origins
    app.state.workspace_manager = WorkspaceManager(paths)
    app.state.sse_hub = SSEHub()

    def _publish_live_thinking(key: str, snapshot: dict[str, Any]) -> None:
        # Reuse the existing per-workspace /events stream instead of opening extra EventSource
        # connections per stage/chat; browsers cap HTTP/1.1 at 6 connections per origin, and
        # multiple tabs with dedicated live-thinking streams exhausted the pool and froze the UI.
        project_id, _, channel = key.rpartition(":")
        if project_id:
            app.state.sse_hub.publish(
                project_id, "live_thinking", {"channel": channel or "primary", "snapshot": snapshot}
            )

    app.state.live_thinking_publisher = _publish_live_thinking
    LiveThinkingStore.set_publisher(_publish_live_thinking)
    default_hooks = build_default_workflow_hooks(paths, app.state.workspace_manager, app.state.sse_hub)
    workflow_service = default_hooks.pop("_service", None)
    shutdown_fn = default_hooks.pop("_shutdown", None)
    if workflow_hooks:
        default_hooks.update(workflow_hooks)
    app.state.workflow_service = workflow_service
    app.state.run_coordinator = workflow_service.coordinator if workflow_service is not None else None
    app.state.workflow_hooks = default_hooks
    app.state.shutdown_workflows = shutdown_fn

    app.include_router(figures_router)
    app.include_router(model_cards_router)
    app.include_router(model_config_router)
    app.include_router(studio_router)
    app.include_router(runtime_settings_router)
    app.include_router(mcp_settings_router)
    app.include_router(system_update_router)
    app.include_router(telemetry_router)
    app.include_router(workspaces_router)
    app.include_router(workflow_router)

    @app.get("/api/health/live")
    def health_live() -> dict[str, Any]:
        """Process liveness probe; returns 200 whenever the HTTP process is responding."""
        return {
            "status": "alive",
            "app_root": str(paths.root.resolve()),
            "has_web_dist": (paths.web_dist_dir / "index.html").is_file(),
        }

    @app.get("/api/health/ready")
    def health_ready() -> JSONResponse:
        """Readiness probe verifying ZCode runtime, Node.js, and required Python packages."""
        payload = _evaluate_readiness(paths)
        return JSONResponse(status_code=200 if payload["ready"] else 503, content=payload)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        payload = _evaluate_readiness(paths)
        return {
            "status": "ok" if payload["ready"] else "degraded",
            "ready": payload["ready"],
            "app_root": payload["app_root"],
            "engine_mode": payload["engine_mode"],
            "engine_source": payload["engine_source"],
            "has_web_dist": payload["has_web_dist"],
        }

    @app.get("/api/health/doctor")
    def health_doctor(deep: bool = False) -> dict[str, Any]:
        return run_doctor(paths, deep=deep)

    dist_dir = paths.web_dist_dir
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", _WebAssets(directory=str(assets_dir)), name="web_assets")

    index_html = dist_dir / "index.html"

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_exception(request: Request, exc: StarletteHTTPException) -> Any:
        path = request.url.path or "/"
        is_api = path == "/api" or path.startswith("/api/")
        if exc.status_code == 404 and not is_api and request.method in ("GET", "HEAD"):
            if not index_html.is_file():
                return HTMLResponse(content=_missing_web_dist_html(paths), status_code=503)
            rel_path = path.lstrip("/")
            dist_resolved = dist_dir.resolve()
            candidate = (dist_dir / rel_path).resolve()
            if rel_path and candidate.is_file() and dist_resolved in candidate.parents:
                return FileResponse(candidate)
            if rel_path.startswith("assets/"):
                return await http_exception_handler(
                    request, StarletteHTTPException(status_code=404, detail="Asset not found")
                )
            return FileResponse(
                index_html,
                headers={"Cache-Control": "no-store, no-cache, must-revalidate", "Pragma": "no-cache"},
            )
        return await http_exception_handler(request, exc)

    return app

