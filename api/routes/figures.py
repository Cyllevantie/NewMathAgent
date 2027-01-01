"""HTTP routes for scientific palettes/colormaps, reference pool, HTML flowchart templates, Matplotlib vector charts, Figure Workbench, and Figure Studio."""

from __future__ import annotations

import inspect
import mimetypes
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import anyio
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from api.deps import app_paths, require_workspace, run_coordinator, sse_hub
from api.services.figure_regen_service import (
    attach_paper_sync,
    figure_mutation_guard,
    get_regeneration_status,
    list_active_regenerations,
    start_figure_regeneration,
)
from api.services.provider_credentials import read_profile_credential
from core.figures.color_context import resolve_effective_color_context
from core.figures.figure_history import (
    candidates_root,
    list_figure_candidates,
    studio_root,
    switch_figure_candidate,
)
from core.figures.figure_match import load_chart_catalog, load_recipes, load_template_scene, load_templates
from core.figures.figure_regen import regenerate_single_figure_version
from core.figures.palette_engine import (
    load_custom_color_prefs,
    load_icons_catalog,
    load_palettes_catalog,
    save_custom_color_prefs,
)
from core.figures.workbench_service import load_workbench_figure, save_workbench_figure
from core.runner.profile_router import load_workspace_model_profile

router = APIRouter(tags=["figures"])
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_ARTIST_RE = re.compile(r"^(?:artist_[1-4]|v\d+|wb_\d+)$")
_ASSET_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}\.png$")


class ColorPrefsPayload(BaseModel):
    """Persist user custom scientific palettes, colormaps, active live alpha/colors, favorites, and renames."""

    active_palette_id: str | None = None
    active_cmap_id: str | None = None
    active_alpha_pct: float | None = None
    active_custom_colors: list[str] | None = None
    active_custom_cmap_stops: list[str] | None = None
    favorite_palettes: list[str] | None = None
    favorite_colormaps: list[str] | None = None
    custom_palettes: list[dict[str, Any]] | None = None
    custom_colormaps: list[dict[str, Any]] | None = None
    palette_renames: dict[str, str] | None = None
    colormap_renames: dict[str, str] | None = None


class WorkbenchSaveRequest(BaseModel):
    """Save Mode A DiagramScene JSON, Mode B data-chart overlay/styles, or live HTML edits back into work/figures/."""

    mode: str = "scene"
    title: str = ""
    caption: str = ""
    palette_id: str = ""
    custom_colors: list[str] | None = None
    alpha_pct: float = 0.0
    cmap_id: str = ""
    custom_cmap_stops: list[str] | None = None
    scene: dict[str, Any] | None = None
    html_content: str | None = None
    svg_content: str | None = None
    rendered_svg: str | None = None
    annotations: list[dict[str, Any]] = Field(default_factory=list)
    style_opts: dict[str, Any] = Field(default_factory=dict)
    rerun_script: bool = False
    summary: str = ""


class CandidateSelectRequest(BaseModel):
    """Switch active workspace figure to one of the preserved artist drafts."""

    artist_id: str


class CandidateGenerateRequest(BaseModel):
    """Trigger single-figure regeneration (appends one new redesigned version to history at identical print size)."""

    topic: str = ""
    section: str = "model_formulation"
    caption: str = ""
    context: str = ""
    instruction: str = ""
    regions: list[dict[str, Any]] = Field(default_factory=list)
    base_artist_id: str | None = None
    base_label: str = ""
    record_user_chat: bool = True
    record_assistant_chat: bool = True
    chat_stacks: list[dict[str, Any]] | None = None
    palette_id: str | None = None
    custom_colors: list[str] | None = None
    alpha_pct: float | None = None
    cmap_id: str | None = None
    custom_cmap_stops: list[str] | None = None
    width_mm: float | None = None
    reference_template_id: str = ""


def _figures_dir(request: Request) -> Path:
    paths = app_paths(request)
    candidate = paths.root / "core" / "figures"
    if (candidate / "palettes.json").is_file():
        return candidate
    return Path(__file__).resolve().parents[2] / "core" / "figures"


def _safe_profile_key(paths: Any, profile: Any, *, ws: Any = None) -> str:
    try:
        return read_profile_credential(paths, profile, ws=ws)
    except Exception:
        return ""


@router.get("/api/figures/catalog")
def get_figures_catalog(request: Request, include_scenes: bool = True) -> dict[str, Any]:
    """Return full scientific figure catalog: palettes, colormaps, icons, HTML flowcharts, Matplotlib SVG charts, and prefs."""
    paths = app_paths(request)
    fig_dir = _figures_dir(request)
    pal_cat = load_palettes_catalog(fig_dir)
    icon_cat = load_icons_catalog(fig_dir)
    templates = load_templates(fig_dir)
    charts = load_chart_catalog(fig_dir)
    recipes = load_recipes(fig_dir)
    prefs = load_custom_color_prefs(paths.config_dir, fig_dir)

    has_scenes_dir = (fig_dir / "scenes").is_dir()
    flowcharts: list[dict[str, Any]] = []
    for tpl in templates:
        tid = str(tpl.get("id") or "")
        item = {**tpl}
        if include_scenes and has_scenes_dir and tid:
            sc = load_template_scene(tid, fig_dir)
            if sc is not None:
                item["scene"] = sc
        flowcharts.append(item)

    return {
        "palettes": pal_cat.get("palettes") or [],
        "colormaps": pal_cat.get("colormaps") or [],
        "default_favorite_palettes": pal_cat.get("default_favorite_palettes") or [],
        "default_favorite_colormaps": pal_cat.get("default_favorite_colormaps") or [],
        "icons": icon_cat.get("icons") or [],
        "icon_categories": icon_cat.get("categories") or [],
        "flowcharts": flowcharts,
        "charts": charts,
        "recipes": recipes,
        "prefs": prefs,
        "counts": {
            "palettes": len(pal_cat.get("palettes") or []),
            "colormaps": len(pal_cat.get("colormaps") or []),
            "icons": len(icon_cat.get("icons") or []),
            "flowcharts": len(flowcharts),
            "charts": len(charts),
            "recipes": len(recipes),
        },
    }


@router.get("/api/figures/templates/html/{template_id}")
def get_flowchart_template_html(template_id: str, request: Request) -> Response:
    """Return a standalone live-palette HTML+SVG flowchart/architecture template."""
    if not _ID_RE.fullmatch(template_id):
        raise HTTPException(status_code=400, detail="Invalid template_id.")
    base_dir = (_figures_dir(request) / "html_templates").resolve()
    target = (base_dir / f"{template_id}.html").resolve()
    if base_dir not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail=f"Template HTML not found: {template_id}")
    st = target.stat()
    etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": "no-cache"})
    return Response(
        content=target.read_text(encoding="utf-8", errors="replace"),
        media_type="text/html; charset=utf-8",
        headers={"ETag": etag, "Cache-Control": "no-cache"},
    )


@router.get("/api/figures/charts/svg/{chart_id}")
def get_chart_template_svg(chart_id: str, request: Request) -> Response:
    """Return the pre-rendered real Matplotlib vector SVG preview with live CSS color variables for one chart."""
    if not _ID_RE.fullmatch(chart_id):
        raise HTTPException(status_code=400, detail="Invalid chart_id.")
    base_dir = (_figures_dir(request) / "chart_previews").resolve()
    target = (base_dir / f"{chart_id}.svg").resolve()
    if base_dir not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail=f"Chart SVG preview not found: {chart_id}")
    st = target.stat()
    etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": "no-cache"})
    return Response(
        content=target.read_text(encoding="utf-8", errors="replace"),
        media_type="image/svg+xml; charset=utf-8",
        headers={"ETag": etag, "Cache-Control": "no-cache"},
    )


@router.get("/api/figures/html-assets/{asset_path:path}")
def get_figure_html_asset(asset_path: str, request: Request) -> FileResponse:
    """Serve bundled offline CSS, KaTeX, and font assets strictly inside core/figures/html_templates/."""
    base_dir = (_figures_dir(request) / "html_templates").resolve()
    rel = str(asset_path or "").strip().lstrip("/\\")
    if not rel or ".." in Path(rel).parts:
        raise HTTPException(status_code=400, detail="Invalid asset path.")
    target = (base_dir / rel).resolve()
    if base_dir not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail="Asset not found.")
    media_type, _ = mimetypes.guess_type(target.name)
    if target.suffix.lower() == ".css":
        media_type = "text/css; charset=utf-8"
    elif target.suffix.lower() == ".js":
        media_type = "application/javascript; charset=utf-8"
    return FileResponse(path=target, media_type=media_type or "application/octet-stream")


@router.get("/api/figures/color-prefs")
def get_color_prefs(request: Request) -> dict[str, Any]:
    """Load persisted custom palettes, colormaps, favorites, and renames."""
    paths = app_paths(request)
    return {"prefs": load_custom_color_prefs(paths.config_dir, _figures_dir(request))}


@router.put("/api/figures/color-prefs")
def put_color_prefs(body: ColorPrefsPayload, request: Request) -> dict[str, Any]:
    """Atomically save custom palettes, colormaps, favorites, and renames."""
    paths = app_paths(request)
    saved = save_custom_color_prefs(
        paths.config_dir,
        body.model_dump(exclude_none=True),
        _figures_dir(request),
    )
    return {"ok": True, "prefs": saved}


@router.get("/api/workspaces/{project_id}/figures/{fig_id}/workbench")
def get_workspace_figure_workbench(
    project_id: str,
    fig_id: str,
    request: Request,
    artist_id: str = "",
) -> dict[str, Any]:
    """Load one workspace figure (or a specific historical version via `artist_id`) into the Figure Workbench."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    try:
        return load_workbench_figure(ws, project_id, fig_id, artist_id=artist_id, config_dir=paths.config_dir)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/workbench/save")
async def post_workspace_figure_workbench_save(
    project_id: str,
    fig_id: str,
    body: WorkbenchSaveRequest,
    request: Request,
) -> dict[str, Any]:
    """Save edited DiagramScene, HTML live edits, or data-chart overlay/styles back to work/figures/ with an undo snapshot."""
    _, ws, _ = require_workspace(request, project_id)
    coordinator = run_coordinator(request)
    paths = app_paths(request)
    with _tracked_figure_mutation(
        coordinator=coordinator,
        project_id=project_id,
        ws=ws,
        fig_id=fig_id,
        kind="figure_mutate",
        display_title=body.title or fig_id,
    ):
        ctx = resolve_effective_color_context(
            palette_id=body.palette_id or None,
            custom_colors=body.custom_colors,
            alpha_pct=body.alpha_pct,
            cmap_id=body.cmap_id or None,
            custom_cmap_stops=body.custom_cmap_stops,
            ws=ws,
            app_paths=paths,
            respect_env=False,
        )
        try:
            res = await anyio.to_thread.run_sync(
                lambda: save_workbench_figure(
                    ws,
                    project_id,
                    fig_id=fig_id,
                    mode=body.mode,
                    title=body.title,
                    caption=body.caption,
                    palette_id=body.palette_id or ctx.palette_id,
                    custom_colors=list(ctx.raw_colors),
                    alpha_pct=ctx.alpha_pct,
                    cmap_id=body.cmap_id or ctx.cmap_id,
                    custom_cmap_stops=list(ctx.cmap_stops),
                    scene=body.scene,
                    html_content=body.html_content,
                    svg_content=body.svg_content,
                    rendered_svg=body.rendered_svg,
                    annotations=body.annotations,
                    style_opts=body.style_opts,
                    rerun_script=body.rerun_script,
                    summary=body.summary,
                    config_dir=paths.config_dir,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if res["files"]["pdf"]:
            await anyio.to_thread.run_sync(attach_paper_sync, ws, fig_id, res)
        else:
            res.update(paper_synced=False, paper_sync_note="本次未生成 PDF")
        return res


@router.get("/api/workspaces/{project_id}/figures/{fig_id}/candidates")
def get_workspace_figure_candidates(project_id: str, fig_id: str, request: Request) -> dict[str, Any]:
    """List preserved artist drafts, state snapshots, proposals, and proofread status for one figure."""
    _, ws, _ = require_workspace(request, project_id)
    try:
        return list_figure_candidates(ws, project_id, fig_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



def _reject_if_workspace_running(
    ws: Any,
    *,
    coordinator: Any = None,
    project_id: str = "",
    allow_parallel_figure_ops: bool = False,
) -> None:
    """Prevent concurrent figure rewrites/selection from racing the active main pipeline or global maintenance."""
    if coordinator is not None and project_id:
        is_busy = False
        if hasattr(coordinator, "is_workspace_running"):
            try:
                sig = inspect.signature(coordinator.is_workspace_running)
                if "include_figure_ops" in sig.parameters:
                    is_busy = bool(
                        coordinator.is_workspace_running(
                            project_id,
                            include_figure_ops=not allow_parallel_figure_ops,
                        )
                    )
                else:
                    is_busy = bool(coordinator.is_workspace_running(project_id))
            except Exception:
                is_busy = bool(coordinator.is_workspace_running(project_id))
        if is_busy:
            raise HTTPException(
                status_code=409,
                detail="当前工作区正在运行任务或系统正在维护，为避免并发写图冲突，请在任务结束后再试。",
            )
    from core.orchestrator.run_lock import inspect_run_lock

    try:
        lock = inspect_run_lock(ws)
    except Exception:
        return
    if lock.locked and not lock.stale:
        rec = getattr(lock, "record", None)
        unit = str(getattr(rec, "unit", "") or getattr(lock, "unit", "") or "当前阶段")
        raise HTTPException(
            status_code=409,
            detail=f"当前工作区正在运行（{unit}），为避免与主流程并发写图或触发上游哈希回退，请在阶段结束/停止后再重新生成或切换版本。",
        )


@contextmanager
def _tracked_figure_mutation(
    *,
    coordinator: Any,
    project_id: str,
    ws: Any,
    fig_id: str,
    kind: str = "figure_mutate",
    display_title: str = "",
) -> Iterator[Any]:
    """Atomically guard against running pipelines, workspace deletion, and same-figure races."""
    op = None
    if coordinator is not None:
        with coordinator.lock:
            _reject_if_workspace_running(
                ws,
                coordinator=coordinator,
                project_id=project_id,
                allow_parallel_figure_ops=True,
            )
            try:
                op = coordinator.begin_operation(project_id, kind, exclusive=False, emit_sse=False)
            except RuntimeError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
    else:
        _reject_if_workspace_running(ws)

    ok_terminal = False
    err_txt = ""
    try:
        with figure_mutation_guard(project_id, fig_id, display_title=display_title):
            yield op
            ok_terminal = True
    except Exception as exc:
        err_txt = str(exc)
        raise
    finally:
        if coordinator is not None and op is not None:
            coordinator.end_operation(
                op,
                ok=ok_terminal,
                cancelled=bool(op.cancel_event.is_set()),
                error=err_txt,
                emit_sse=False,
            )


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/candidates/select")
async def post_workspace_figure_candidate_select(
    project_id: str,
    fig_id: str,
    body: CandidateSelectRequest,
    request: Request,
) -> dict[str, Any]:
    """Switch active workspace figure to one of the preserved artist drafts (creates undoable snapshot)."""
    _, ws, _ = require_workspace(request, project_id)
    coordinator = run_coordinator(request)
    paths = app_paths(request)
    with _tracked_figure_mutation(
        coordinator=coordinator,
        project_id=project_id,
        ws=ws,
        fig_id=fig_id,
        kind="figure_mutate",
    ):
        try:
            res = await anyio.to_thread.run_sync(
                lambda: switch_figure_candidate(ws, fig_id=fig_id, artist_id=body.artist_id, app_paths=paths)
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        await anyio.to_thread.run_sync(attach_paper_sync, ws, fig_id, res)
        return res


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/regenerate")
async def post_workspace_figure_regenerate(
    project_id: str,
    fig_id: str,
    body: CandidateGenerateRequest,
    request: Request,
) -> dict[str, Any]:
    """Generate ONE brand-new redesigned version at identical print size and append it to figure history."""
    _, ws, _ = require_workspace(request, project_id)
    coordinator = run_coordinator(request)
    paths = app_paths(request)
    with _tracked_figure_mutation(
        coordinator=coordinator,
        project_id=project_id,
        ws=ws,
        fig_id=fig_id,
        kind="figure_regenerate",
        display_title=body.topic or fig_id,
    ) as op:
        profile = load_workspace_model_profile(ws, paths)
        api_key = _safe_profile_key(paths, profile, ws=ws)
        regen_kwargs: dict[str, Any] = dict(
            app_paths=paths,
            fig_id=fig_id,
            topic=body.topic,
            section=body.section,
            caption=body.caption,
            context_text=body.context,
            instruction=body.instruction,
            regions=body.regions,
            base_artist_id=body.base_artist_id,
            palette_id=body.palette_id,
            custom_colors=body.custom_colors,
            alpha_pct=body.alpha_pct,
            cmap_id=body.cmap_id,
            custom_cmap_stops=body.custom_cmap_stops,
            reference_template_id=body.reference_template_id,
            profile=profile,
            api_key=api_key,
        )
        if op is not None:
            try:
                sig = inspect.signature(regenerate_single_figure_version)
                params = sig.parameters
                has_varkw = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
                if "cancel_event" in params or has_varkw:
                    regen_kwargs["cancel_event"] = op.cancel_event
                if "on_process_start" in params or has_varkw:
                    regen_kwargs["on_process_start"] = op.register_pid
                if "on_process_exit" in params or has_varkw:
                    regen_kwargs["on_process_exit"] = op.unregister_pid
            except (TypeError, ValueError):
                pass
        try:
            res = await anyio.to_thread.run_sync(
                lambda: regenerate_single_figure_version(ws, **regen_kwargs)
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not res.get("ok"):
            raise HTTPException(status_code=422, detail=res.get("error") or "重新生成图件失败。")
        await anyio.to_thread.run_sync(attach_paper_sync, ws, fig_id, res)
        return {**res, **list_figure_candidates(ws, project_id, fig_id)}


@router.get("/api/workspaces/{project_id}/figures/regenerate/active")
def get_workspace_active_regenerations(project_id: str, request: Request) -> dict[str, Any]:
    """Return all currently running background figure regeneration jobs for this workspace (supports parallel UI recovery)."""
    require_workspace(request, project_id)
    return {"project_id": project_id, "jobs": list_active_regenerations(project_id)}


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/regenerate/start")
def post_workspace_figure_regenerate_start(
    project_id: str,
    fig_id: str,
    body: CandidateGenerateRequest,
    request: Request,
) -> dict[str, Any]:
    """Start single-figure regeneration asynchronously (parallel-safe across figures) and persist unified chat context."""
    if not _ID_RE.fullmatch(fig_id):
        raise HTTPException(status_code=400, detail="Invalid fig_id.")
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    hub = sse_hub(request)
    coordinator = run_coordinator(request)
    _reject_if_workspace_running(ws, coordinator=coordinator, project_id=project_id, allow_parallel_figure_ops=True)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    return start_figure_regeneration(
        project_id=project_id,
        fig_id=fig_id,
        ws=ws,
        paths=paths,
        hub=hub,
        coordinator=coordinator,
        profile=profile,
        api_key=api_key,
        body=body,
        regen_fn=regenerate_single_figure_version,
        list_candidates_fn=list_figure_candidates,
    )


@router.get("/api/workspaces/{project_id}/figures/{fig_id}/regenerate/status/{job_id}")
def get_workspace_figure_regenerate_status(
    project_id: str,
    fig_id: str,
    job_id: str,
    request: Request,
) -> dict[str, Any]:
    """Poll status of an async single-figure regeneration job."""
    require_workspace(request, project_id)
    return get_regeneration_status(project_id, fig_id, job_id)


@router.get("/api/workspaces/{project_id}/figures/{fig_id}/studio/asset/{filename}")
def get_studio_shown_asset(project_id: str, fig_id: str, filename: str, request: Request) -> FileResponse:
    """Serve Studio comparison sheets (`before_after.png`, `sheet.png`) strictly inside work/figures/studios/<fig_id>/shown/."""
    _, ws, _ = require_workspace(request, project_id)
    if not _ID_RE.fullmatch(fig_id) or not _ASSET_RE.fullmatch(filename):
        raise HTTPException(status_code=400, detail="Invalid fig_id or asset filename.")
    target = studio_root(ws, fig_id) / "shown" / filename
    if not target.is_file():
        raise HTTPException(status_code=404, detail="Studio sheet asset not found.")
    return FileResponse(path=target, media_type="image/png", content_disposition_type="inline")


class HtmlLiveExportPngRequest(BaseModel):
    html_content: str = Field(default="", max_length=8_000_000)
    width_px: int = Field(default=720, ge=100, le=8000)
    height_px: int = Field(default=480, ge=60, le=8000)
    palette_id: str = "blue"
    custom_colors: list[str] | None = None
    alpha_pct: float = 0.0
    cmap_id: str = "parula"
    custom_cmap_stops: list[str] | None = None


@router.post("/api/workspaces/{project_id}/figures/export/png")
async def post_workspace_figure_export_png(
    project_id: str,
    body: HtmlLiveExportPngRequest,
    request: Request,
) -> Response:
    """Render the current in-memory HTML canvas content to a high-resolution PNG without touching paper figures."""
    _, ws, _ = require_workspace(request, project_id)
    if not body.html_content.strip():
        raise HTTPException(status_code=400, detail="画布内容为空，无法导出 PNG。")
    paths = app_paths(request)
    import tempfile

    from core.figures.html_export import export_html_to_pdf

    width_mm = round(max(32.0, min(420.0, body.width_px * 25.4 / 96.0)), 2)
    with tempfile.TemporaryDirectory(prefix="nma_fig_png_") as tmp_str:
        tmp_dir = Path(tmp_str)
        html_path = tmp_dir / "canvas.html"
        pdf_path = tmp_dir / "canvas.pdf"
        png_path = tmp_dir / "canvas.png"
        html_path.write_text(body.html_content, encoding="utf-8")
        palette_key = body.palette_id if body.palette_id and not body.palette_id.startswith("__custom") else "blue"

        def _render() -> str:
            res = export_html_to_pdf(
                html_path,
                pdf_path,
                width_mm=width_mm,
                height_mm=None,
                palette=palette_key,
                custom_colors=body.custom_colors,
                alpha_pct=body.alpha_pct,
                cmap_id=body.cmap_id or None,
                custom_cmap_stops=body.custom_cmap_stops,
                config_dir=paths.config_dir,
                out_png=png_path,
                dpi=220,
                preserve_html_height=True,
                run_dom_audit=False,
            )
            return "" if (res.ok and png_path.is_file()) else (res.error or "HTML 导出 PNG 失败")

        err = await anyio.to_thread.run_sync(_render)
        if err or not png_path.is_file():
            raise HTTPException(status_code=422, detail=err or "导出 PNG 失败")
        png_bytes = png_path.read_bytes()

    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": 'attachment; filename="figure_export.png"',
        },
    )


@router.get("/api/workspaces/{project_id}/figures/{fig_id}/candidates/{artist_id}/preview")
def get_candidate_preview(project_id: str, fig_id: str, artist_id: str, request: Request) -> FileResponse:
    """Serve PNG preview for one preserved artist candidate strictly inside work/figures/candidates/ or studios/."""
    _, ws, _ = require_workspace(request, project_id)
    if not _ID_RE.fullmatch(fig_id) or not _ARTIST_RE.fullmatch(artist_id):
        raise HTTPException(status_code=400, detail="Invalid fig_id or artist_id.")
    target = candidates_root(ws, fig_id) / artist_id / "figure.png"
    if not target.is_file():
        target = studio_root(ws, fig_id) / artist_id / "picture.png"
    if not target.is_file():
        raise HTTPException(status_code=404, detail="Candidate preview not found.")
    media_type, _ = mimetypes.guess_type(target.name)
    return FileResponse(path=target, media_type=media_type or "image/png", content_disposition_type="inline")
