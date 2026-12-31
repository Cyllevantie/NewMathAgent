"""HTTP routes for scientific palettes/colormaps, reference pool, HTML flowchart templates, Matplotlib vector charts, Figure Workbench, and Figure Studio."""

from __future__ import annotations

import base64
import mimetypes
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import anyio
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from api.deps import app_paths, require_workspace, sse_hub
from api.services.provider_credentials import read_profile_credential
from core.workspace.store import WorkspaceStore
from core.figures.color_context import resolve_effective_color_context
from core.figures.display_planner import get_planned_form_spec, run_display_planner
from core.figures.figure_match import load_chart_catalog, load_recipes, load_template_scene, load_templates
from core.figures.palette_engine import (
    load_custom_color_prefs,
    load_icons_catalog,
    load_palettes_catalog,
    save_custom_color_prefs,
)
from core.figures.paperdraw_studio import (
    candidates_root,
    list_figure_candidates,
    regenerate_single_figure_version,
    rollback_studio_state,
    run_parallel_artists,
    run_studio_proof,
    run_studio_propose,
    run_studio_recolour,
    run_studio_refine,
    run_studio_say,
    studio_root,
    switch_figure_candidate,
)
from core.figures.reference_pool import (
    add_user_reference,
    delete_user_reference,
    get_reference_image_path,
    list_reference_pool,
)
from core.figures.scene_renderer import render_scene_to_svg
from core.figures.table_studio import render_designed_table
from core.figures.workbench_service import load_workbench_figure, save_workbench_figure
from core.runner.profile_router import load_workspace_model_profile

router = APIRouter(tags=["figures"])
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_ARTIST_RE = re.compile(r"^(?:artist_[1-4]|v\d+|wb_\d+)$")
_ASSET_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}\.png$")
_REGEN_JOBS_LOCK = threading.Lock()
_REGEN_JOBS: dict[str, dict[str, Any]] = {}


def _sync_regenerated_figure_to_paper(ws: Any, fig_id: str) -> tuple[bool, str]:
    """Sync the active figure version into the paper (resolving renamed local includes) and rebuild."""
    from api.services.figure_paper_sync import sync_figure_to_paper

    result = sync_figure_to_paper(ws, fig_id)
    return bool(result.get("paper_synced")), str(result.get("note") or "")


def _attach_paper_sync(ws: Any, fig_id: str, res: dict[str, Any]) -> dict[str, Any]:
    """Run paper sync after any figure mutation and attach its outcome to the API response."""
    try:
        paper_synced, paper_note = _sync_regenerated_figure_to_paper(ws, fig_id)
    except Exception as exc:  # noqa: BLE001
        paper_synced, paper_note = False, f"论文源图同步失败：{exc}"
    res["paper_synced"] = paper_synced
    res["paper_sync_note"] = paper_note
    return res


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
    """Trigger Studio drafting (4-artist first_figure, 1-artist default experiment or 2nd form on demand, appendix)."""

    topic: str = ""
    section: str = "model_formulation"
    caption: str = ""
    context: str = ""
    instruction: str = ""
    regions: list[dict[str, Any]] = Field(default_factory=list)
    kind: str = "first_figure"
    render_engine: str = "auto"
    form_variant: str = "first"
    artist_count: int | None = None
    target_artist_id: str | None = None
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
    template_mode: str = "auto"
    preferred_ref_ids: list[str] | None = None


class StudioSayRequest(BaseModel):
    """Natural-language targeted revision (`say`) with optional attached reference images."""

    instruction: str
    artist_id: str | None = None
    given_images: list[dict[str, str]] = Field(default_factory=list)
    palette_id: str | None = None
    custom_colors: list[str] | None = None
    alpha_pct: float | None = None
    cmap_id: str | None = None
    custom_cmap_stops: list[str] | None = None


class StudioRefineRequest(BaseModel):
    """Run 1+3 parallel refinement around the selected draft."""

    artist_id: str | None = None
    palette_id: str | None = None
    custom_colors: list[str] | None = None
    alpha_pct: float | None = None
    cmap_id: str | None = None
    custom_cmap_stops: list[str] | None = None


class StudioRecolourRequest(BaseModel):
    """Lock composition & text and produce 4 coordinated scientific palette variations."""

    artist_id: str | None = None
    palette_ids: list[str] | None = None
    cmap_id: str | None = None
    alpha_pct: float | None = None


class StudioProposeRequest(BaseModel):
    """Critically inspect the active draft without editing it and return <= 6 checkable improvements."""

    artist_id: str | None = None


class StudioProofRequest(BaseModel):
    """Run independent dual proofread + mechanical/DOM audit with optional surgical correction."""

    artist_id: str | None = None
    auto_correct: bool = True


class StudioRollbackRequest(BaseModel):
    """Restore an artist to a previous state snapshot #N."""

    artist_id: str
    state_num: int


class DisplayPlanRequest(BaseModel):
    """Trigger whole-paper Display Planner to coordinate figures and designed tables."""

    palette_id: str | None = None
    cmap_id: str | None = None
    look_figure_id: str = ""
    explicit_figures: list[dict[str, Any]] | None = None


class DesignedTableRequest(BaseModel):
    """Render a publication-grade designed table into HTML, vector PDF, PNG, and booktabs LaTeX."""

    table_id: str
    title: str
    caption: str = ""
    columns: list[str]
    rows: list[list[Any]]
    higher_is_better: list[bool | None] | None = None
    inline_bar_cols: list[int] | None = None
    highlight_rows: list[int] | None = None
    width_mm: float | None = None
    palette_id: str | None = None
    cmap_id: str | None = None


class ReferenceUploadRequest(BaseModel):
    """Upload a user PNG/JPEG/WEBP reference image (base64 encoded) to the persistent reference pool."""

    filename: str
    data_base64: str
    name: str = ""
    grammar: str = "custom"
    style_tags: list[str] = Field(default_factory=list)
    notes: str = ""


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
    """Return full scientific figure catalog: palettes, colormaps, icons, HTML flowcharts, Matplotlib SVG charts, ref pool, and prefs."""
    paths = app_paths(request)
    fig_dir = _figures_dir(request)
    pal_cat = load_palettes_catalog(fig_dir)
    icon_cat = load_icons_catalog(fig_dir)
    templates = load_templates(fig_dir)
    charts = load_chart_catalog(fig_dir)
    recipes = load_recipes(fig_dir)
    prefs = load_custom_color_prefs(paths.config_dir, fig_dir)
    refs = list_reference_pool(paths.config_dir, figures_dir=fig_dir)

    flowcharts: list[dict[str, Any]] = []
    for tpl in templates:
        tid = str(tpl.get("id") or "")
        item = {**tpl}
        if include_scenes and tid:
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
        "reference_pool": [
            {**r, "image_url": f"/api/figures/reference-pool/{r['id']}/image"}
            for r in refs
        ],
        "prefs": prefs,
        "counts": {
            "palettes": len(pal_cat.get("palettes") or []),
            "colormaps": len(pal_cat.get("colormaps") or []),
            "icons": len(icon_cat.get("icons") or []),
            "flowcharts": len(flowcharts),
            "charts": len(charts),
            "recipes": len(recipes),
            "references": len(refs),
        },
    }


@router.get("/api/figures/reference-pool")
def get_reference_pool_list(request: Request) -> dict[str, Any]:
    """List bundled CC-BY-4.0 reference seeds and user-uploaded reference PNGs."""
    paths = app_paths(request)
    refs = list_reference_pool(paths.config_dir, figures_dir=_figures_dir(request))
    return {
        "references": [
            {**r, "image_url": f"/api/figures/reference-pool/{r['id']}/image"}
            for r in refs
        ]
    }


@router.get("/api/figures/reference-pool/{ref_id}/image")
def get_reference_pool_image(ref_id: str, request: Request) -> FileResponse:
    """Serve one reference pool image."""
    paths = app_paths(request)
    img_path = get_reference_image_path(ref_id, config_dir=paths.config_dir, figures_dir=_figures_dir(request))
    if img_path is None:
        raise HTTPException(status_code=404, detail="Reference image not found.")
    return FileResponse(path=img_path, media_type="image/png", content_disposition_type="inline")


@router.post("/api/figures/reference-pool/upload")
def upload_reference_pool_image(body: ReferenceUploadRequest, request: Request) -> dict[str, Any]:
    """Store a user-uploaded reference PNG/JPEG/WEBP into config/figure_reference_pool/."""
    paths = app_paths(request)
    b64 = str(body.data_base64 or "").strip()
    if "," in b64:
        b64 = b64.split(",", 1)[1]
    try:
        raw = base64.b64decode(b64)
        entry = add_user_reference(
            paths.config_dir,
            image_bytes=raw,
            filename=body.filename,
            name=body.name,
            grammar=body.grammar,
            style_tags=body.style_tags,
            notes=body.notes,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "reference": {**entry, "image_url": f"/api/figures/reference-pool/{entry['id']}/image"}}


@router.delete("/api/figures/reference-pool/{ref_id}")
def delete_reference_pool_image(ref_id: str, request: Request) -> dict[str, Any]:
    """Delete a user-uploaded reference image (bundled CC-BY-4.0 seeds cannot be deleted)."""
    paths = app_paths(request)
    removed = delete_user_reference(paths.config_dir, ref_id)
    if not removed:
        raise HTTPException(status_code=404, detail="未找到可删除的自定义参考图。")
    return {"ok": True, "deleted_id": ref_id}


@router.get("/api/figures/scenes/{template_id}")
def get_flowchart_scene(template_id: str, request: Request) -> dict[str, Any]:
    """Return the structured DiagramScene v1 JSON for a single flowchart template."""
    if not _ID_RE.fullmatch(template_id):
        raise HTTPException(status_code=400, detail="Invalid template_id.")
    scene = load_template_scene(template_id, _figures_dir(request))
    if scene is None:
        raise HTTPException(status_code=404, detail=f"Scene not found: {template_id}")
    return {"id": template_id, "scene": scene}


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


@router.get("/api/figures/preview/flowchart/{template_id}")
def preview_flowchart_svg(template_id: str, request: Request, palette: str = "") -> Response:
    """Render an instant standalone vector preview of one flowchart template (Scene SVG or standalone HTML)."""
    if not _ID_RE.fullmatch(template_id):
        raise HTTPException(status_code=400, detail="Invalid template_id.")
    paths = app_paths(request)
    fig_dir = _figures_dir(request)
    scene = load_template_scene(template_id, fig_dir)
    if scene is None:
        html_path = (fig_dir / "html_templates" / f"{template_id}.html").resolve()
        if html_path.is_file():
            return Response(
                content=html_path.read_text(encoding="utf-8", errors="replace"),
                media_type="text/html; charset=utf-8",
            )
        raise HTTPException(status_code=404, detail=f"Template not found: {template_id}")
    ctx = resolve_effective_color_context(palette_id=palette or None, app_paths=paths, respect_env=False)
    svg = render_scene_to_svg(
        scene,
        palette_id=ctx.palette_id,
        custom_colors=list(ctx.raw_colors),
        alpha_pct=ctx.alpha_pct,
        cmap_id=ctx.cmap_id,
        custom_cmap_stops=list(ctx.cmap_stops),
        config_dir=paths.config_dir,
        use_css_vars=False,
    )
    return Response(content=svg, media_type="image/svg+xml; charset=utf-8")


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
    paths = app_paths(request)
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
        await anyio.to_thread.run_sync(_attach_paper_sync, ws, fig_id, res)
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



def _reject_if_workspace_running(ws: Any) -> None:
    """Prevent concurrent figure rewrites/selection from racing the active main pipeline."""
    from core.orchestrator.run_lock import inspect_run_lock
    try:
        lock = inspect_run_lock(ws)
    except Exception:
        return
    if lock.locked and not lock.stale:
        unit = str(getattr(lock, "unit", "") or "当前阶段")
        raise HTTPException(
            status_code=409,
            detail=f"当前工作区正在运行（{unit}），为避免与主流程并发写图或触发上游哈希回退，请在阶段结束/停止后再重新生成或切换版本。",
        )


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/candidates/select")
def post_workspace_figure_candidate_select(
    project_id: str,
    fig_id: str,
    body: CandidateSelectRequest,
    request: Request,
) -> dict[str, Any]:
    """Switch active workspace figure to one of the preserved artist drafts (creates undoable snapshot)."""
    _, ws, _ = require_workspace(request, project_id)
    _reject_if_workspace_running(ws)
    paths = app_paths(request)
    try:
        res = switch_figure_candidate(ws, fig_id=fig_id, artist_id=body.artist_id, app_paths=paths)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _attach_paper_sync(ws, fig_id, res)
    return res


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/candidates/generate")
async def post_workspace_figure_candidates_generate(
    project_id: str,
    fig_id: str,
    body: CandidateGenerateRequest,
    request: Request,
) -> dict[str, Any]:
    """Run publication Studio drafting (4-artist first_figure, 1-artist default experiment or 2nd form on demand, appendix)."""
    _, ws, _ = require_workspace(request, project_id)
    _reject_if_workspace_running(ws)
    paths = app_paths(request)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    topic = body.topic.strip() or fig_id

    eff_kind = str(body.kind or "first_figure").strip().lower()
    form_variant = str(body.form_variant or "first").strip().lower()
    form_spec = get_planned_form_spec(ws, fig_id, variant=form_variant) if eff_kind == "experiment" else None
    target_aid = body.target_artist_id or ("artist_2" if (eff_kind == "experiment" and form_variant == "second") else None)

    try:
        res = await anyio.to_thread.run_sync(
            lambda: run_parallel_artists(
                ws,
                app_paths=paths,
                fig_id=fig_id,
                topic=topic,
                section=body.section,
                caption=body.caption or topic,
                context_text=body.context,
                palette_id=body.palette_id,
                custom_colors=body.custom_colors,
                alpha_pct=body.alpha_pct,
                cmap_id=body.cmap_id,
                custom_cmap_stops=body.custom_cmap_stops,
                width_mm=body.width_mm,
                reference_template_id=body.reference_template_id,
                template_mode=body.template_mode,
                kind=eff_kind,
                render_engine=body.render_engine,
                form_spec=form_spec,
                artist_count=body.artist_count,
                target_artist_id=target_aid,
                preferred_ref_ids=body.preferred_ref_ids,
                profile=profile,
                api_key=api_key,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not res.get("ok"):
        raise HTTPException(status_code=422, detail=res.get("error") or "画手构图失败。")
    _attach_paper_sync(ws, fig_id, res)
    return {**res, **list_figure_candidates(ws, project_id, fig_id)}


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/regenerate")
async def post_workspace_figure_regenerate(
    project_id: str,
    fig_id: str,
    body: CandidateGenerateRequest,
    request: Request,
) -> dict[str, Any]:
    """Generate ONE brand-new redesigned version at identical print size and append it to figure history."""
    _, ws, _ = require_workspace(request, project_id)
    _reject_if_workspace_running(ws)
    paths = app_paths(request)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    try:
        res = await anyio.to_thread.run_sync(
            lambda: regenerate_single_figure_version(
                ws,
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
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not res.get("ok"):
        raise HTTPException(status_code=422, detail=res.get("error") or "重新生成图件失败。")
    _attach_paper_sync(ws, fig_id, res)
    return {**res, **list_figure_candidates(ws, project_id, fig_id)}


@router.get("/api/workspaces/{project_id}/figures/regenerate/active")
def get_workspace_active_regenerations(project_id: str, request: Request) -> dict[str, Any]:
    """Return all currently running background figure regeneration jobs for this workspace (supports parallel UI recovery)."""
    require_workspace(request, project_id)
    now_ts = time.time()
    active: list[dict[str, Any]] = []
    with _REGEN_JOBS_LOCK:
        for job in _REGEN_JOBS.values():
            if job.get("project_id") != project_id or job.get("status") != "running":
                continue
            started = float(job.get("started_at") or now_ts)
            active.append(
                {
                    "job_id": str(job.get("job_id") or ""),
                    "fig_id": str(job.get("fig_id") or ""),
                    "base_artist_id": str(job.get("base_artist_id") or ""),
                    "base_label": str(job.get("base_label") or ""),
                    "topic": str(job.get("topic") or ""),
                    "instruction": str(job.get("instruction") or ""),
                    "elapsed_s": round(max(0.0, now_ts - started), 1),
                }
            )
    return {"project_id": project_id, "jobs": active}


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
    _reject_if_workspace_running(ws)
    store = WorkspaceStore(ws)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)

    display_title = str(body.topic or fig_id).strip()
    user_instr = str(body.instruction or "").strip()
    base_aid = str(body.base_artist_id or "").strip()
    base_lbl = str(body.base_label or "").strip()

    job_id = uuid.uuid4().hex[:16]
    now_ts = time.time()
    job_rec: dict[str, Any] = {
        "job_id": job_id,
        "project_id": project_id,
        "fig_id": fig_id,
        "base_artist_id": base_aid,
        "base_label": base_lbl,
        "topic": display_title,
        "instruction": user_instr,
        "status": "running",
        "started_at": now_ts,
        "finished_at": None,
        "error": "",
        "result": None,
    }
    with _REGEN_JOBS_LOCK:
        if len(_REGEN_JOBS) >= 64:
            oldest = sorted(_REGEN_JOBS.items(), key=lambda kv: float(kv[1].get("started_at") or 0.0))[:16]
            for old_k, _ in oldest:
                _REGEN_JOBS.pop(old_k, None)
        _REGEN_JOBS[job_id] = job_rec

    if body.record_user_chat:
        if user_instr:
            user_msg = user_instr
        elif base_lbl:
            user_msg = f"基于历史版本「{base_lbl}」重新生成「{display_title}」（保持原论文版面尺寸不变）。"
        else:
            user_msg = f"基于当前图重新生成「{display_title}」（保持原论文版面尺寸不变）。"
        stacks = body.chat_stacks
        if not stacks:
            stacks = [
                {
                    "stack_id": "slot_1",
                    "label": display_title,
                    "items": [
                        {
                            "kind": "figure",
                            "id": fig_id,
                            "fig_id": fig_id,
                            "tpl_id": body.reference_template_id or "",
                            "palette": body.palette_id or "",
                            "title": f"{display_title} · {base_lbl}" if base_lbl else display_title,
                            "file_path": f"figures/{fig_id}.png",
                        }
                    ],
                }
            ]
        try:
            store.append_chat_event(
                {
                    "role": "user",
                    "message": user_msg,
                    "regions": list(body.regions or []),
                    "stacks": stacks,
                    "event": "figure_regenerate_request",
                    "job_id": job_id,
                    "fig_id": fig_id,
                }
            )
        except Exception:
            pass

    def _worker() -> None:
        try:
            res = regenerate_single_figure_version(
                ws,
                app_paths=paths,
                fig_id=fig_id,
                topic=body.topic,
                section=body.section,
                caption=body.caption,
                context_text=body.context,
                instruction=user_instr,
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
            if not res.get("ok"):
                err_txt = str(res.get("error") or "重新生成图件失败。")
                if body.record_assistant_chat:
                    try:
                        store.append_chat_event(
                            {
                                "role": "assistant",
                                "ok": False,
                                "error": f"「{display_title}」重新生成失败：{err_txt}",
                                "action": "direct_local_patch",
                                "event": "figure_regenerate_result",
                                "job_id": job_id,
                                "fig_id": fig_id,
                            }
                        )
                    except Exception:
                        pass
                with _REGEN_JOBS_LOCK:
                    job_rec["status"] = "error"
                    job_rec["error"] = err_txt
                    job_rec["finished_at"] = time.time()
                hub.publish(project_id, "figure_regenerated", {"fig_id": fig_id, "job_id": job_id, "ok": False, "error": err_txt})
                return
            paper_synced, paper_note = False, ""
            try:
                paper_synced, paper_note = _sync_regenerated_figure_to_paper(ws, fig_id)
            except Exception as exc:
                paper_note = f"论文源图同步失败：{exc}"
            res["paper_synced"] = paper_synced
            res["paper_sync_note"] = paper_note
            merged = {**res, **list_figure_candidates(ws, project_id, fig_id)}
            ver_obj = res.get("version") if isinstance(res.get("version"), dict) else {}
            ver_title = str(ver_obj.get("artist_title") or res.get("selected_candidate") or "新版本")
            model_id = str(ver_obj.get("model_id") or "")
            total_vers = len(merged.get("candidates") or [])
            reply_txt = (
                f"已完成「{display_title}」重新生成，新增 **{ver_title}** 并已切换为当前图库选中版本"
                f"（共保留 {total_vers} 个历史版本，可在「历史绘图」中随时切换对比，原论文排版尺寸保持不变）。"
                + (paper_note or "论文成品 PDF 尚未重编译；如需同步请重跑 U5 排版或重新编译。")
            )
            # Persist the chat result before exposing the terminal job status so pollers
            # never observe "done" ahead of the corresponding assistant message.
            if body.record_assistant_chat:
                try:
                    store.append_chat_event(
                        {
                            "role": "assistant",
                            "ok": True,
                            "reply": reply_txt,
                            "model_id": model_id,
                            "action": "direct_local_patch",
                            "event": "figure_regenerate_result",
                            "job_id": job_id,
                            "fig_id": fig_id,
                            "selected_candidate": str(res.get("selected_candidate") or ""),
                        }
                    )
                except Exception:
                    pass
            with _REGEN_JOBS_LOCK:
                job_rec["status"] = "done"
                job_rec["result"] = merged
                job_rec["finished_at"] = time.time()
            hub.publish(
                project_id,
                "figure_regenerated",
                {
                    "fig_id": fig_id,
                    "job_id": job_id,
                    "ok": True,
                    "selected_candidate": str(res.get("selected_candidate") or ""),
                },
            )
        except Exception as exc:
            err_txt = str(exc) or "重新生成图件失败。"
            if body.record_assistant_chat:
                try:
                    store.append_chat_event(
                        {
                            "role": "assistant",
                            "ok": False,
                            "error": f"「{display_title}」重新生成失败：{err_txt}",
                            "action": "direct_local_patch",
                            "event": "figure_regenerate_result",
                            "job_id": job_id,
                            "fig_id": fig_id,
                        }
                    )
                except Exception:
                    pass
            with _REGEN_JOBS_LOCK:
                job_rec["status"] = "error"
                job_rec["error"] = err_txt
                job_rec["finished_at"] = time.time()
            hub.publish(project_id, "figure_regenerated", {"fig_id": fig_id, "job_id": job_id, "ok": False, "error": err_txt})

    threading.Thread(target=_worker, name=f"fig-regen-{job_id}", daemon=True).start()
    return {"ok": True, "job_id": job_id, "status": "running", "elapsed_s": 0.0}


@router.get("/api/workspaces/{project_id}/figures/{fig_id}/regenerate/status/{job_id}")
def get_workspace_figure_regenerate_status(
    project_id: str,
    fig_id: str,
    job_id: str,
    request: Request,
) -> dict[str, Any]:
    """Poll status of an async single-figure regeneration job."""
    require_workspace(request, project_id)
    with _REGEN_JOBS_LOCK:
        job = _REGEN_JOBS.get(job_id)
        if not job or job.get("project_id") != project_id or job.get("fig_id") != fig_id:
            raise HTTPException(status_code=404, detail="未找到对应的重新生成任务。")
        status = str(job.get("status") or "running")
        started = float(job.get("started_at") or time.time())
        ended = float(job.get("finished_at") or time.time())
        return {
            "job_id": job_id,
            "status": status,
            "elapsed_s": round(max(0.0, ended - started), 1),
            "error": str(job.get("error") or ""),
            "result": job.get("result") if status == "done" else None,
        }


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/studio/say")
async def post_workspace_figure_studio_say(
    project_id: str,
    fig_id: str,
    body: StudioSayRequest,
    request: Request,
) -> dict[str, Any]:
    """Run targeted natural-language revision (`say`) on the selected artist draft."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    try:
        res = await anyio.to_thread.run_sync(
            lambda: run_studio_say(
                ws,
                app_paths=paths,
                fig_id=fig_id,
                instruction=body.instruction,
                artist_id=body.artist_id,
                given_images=body.given_images,
                palette_id=body.palette_id,
                custom_colors=body.custom_colors,
                alpha_pct=body.alpha_pct,
                cmap_id=body.cmap_id,
                custom_cmap_stops=body.custom_cmap_stops,
                profile=profile,
                api_key=api_key,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _attach_paper_sync(ws, fig_id, res)
    return {**res, **list_figure_candidates(ws, project_id, fig_id)}


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/studio/refine")
async def post_workspace_figure_studio_refine(
    project_id: str,
    fig_id: str,
    body: StudioRefineRequest,
    request: Request,
) -> dict[str, Any]:
    """Run 1+3 parallel refinement (original + colour / structure / density emphases)."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    try:
        res = await anyio.to_thread.run_sync(
            lambda: run_studio_refine(
                ws,
                app_paths=paths,
                fig_id=fig_id,
                artist_id=body.artist_id,
                palette_id=body.palette_id,
                custom_colors=body.custom_colors,
                alpha_pct=body.alpha_pct,
                cmap_id=body.cmap_id,
                custom_cmap_stops=body.custom_cmap_stops,
                profile=profile,
                api_key=api_key,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not res.get("ok"):
        raise HTTPException(status_code=422, detail=res.get("error") or "三维度打磨失败。")
    _attach_paper_sync(ws, fig_id, res)
    return {**res, **list_figure_candidates(ws, project_id, fig_id)}


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/studio/recolour")
async def post_workspace_figure_studio_recolour(
    project_id: str,
    fig_id: str,
    body: StudioRecolourRequest,
    request: Request,
) -> dict[str, Any]:
    """Lock composition & text and produce 4 coordinated scientific palette variations."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    try:
        res = await anyio.to_thread.run_sync(
            lambda: run_studio_recolour(
                ws,
                app_paths=paths,
                fig_id=fig_id,
                artist_id=body.artist_id,
                palette_ids=body.palette_ids,
                cmap_id=body.cmap_id,
                alpha_pct=body.alpha_pct,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not res.get("ok"):
        raise HTTPException(status_code=422, detail=res.get("error") or "四色板换色失败。")
    _attach_paper_sync(ws, fig_id, res)
    return {**res, **list_figure_candidates(ws, project_id, fig_id)}


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/studio/propose")
async def post_workspace_figure_studio_propose(
    project_id: str,
    fig_id: str,
    body: StudioProposeRequest,
    request: Request,
) -> dict[str, Any]:
    """Critically inspect the active draft without editing it and return <= 6 checkable improvement proposals."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    try:
        res = await anyio.to_thread.run_sync(
            lambda: run_studio_propose(
                ws,
                app_paths=paths,
                fig_id=fig_id,
                artist_id=body.artist_id,
                profile=profile,
                api_key=api_key,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return res


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/studio/proof")
async def post_workspace_figure_studio_proof(
    project_id: str,
    fig_id: str,
    body: StudioProofRequest,
    request: Request,
) -> dict[str, Any]:
    """Run independent dual proofread + mechanical/DOM audit -> optional surgical correction + before-after sheet."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    try:
        res = await anyio.to_thread.run_sync(
            lambda: run_studio_proof(
                ws,
                app_paths=paths,
                fig_id=fig_id,
                artist_id=body.artist_id,
                auto_correct=body.auto_correct,
                profile=profile,
                api_key=api_key,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _attach_paper_sync(ws, fig_id, res)
    return {**res, **list_figure_candidates(ws, project_id, fig_id)}


@router.post("/api/workspaces/{project_id}/figures/{fig_id}/studio/rollback")
def post_workspace_figure_studio_rollback(
    project_id: str,
    fig_id: str,
    body: StudioRollbackRequest,
    request: Request,
) -> dict[str, Any]:
    """Restore an artist to a previous state snapshot #N and reinstall into work/figures/."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    try:
        res = rollback_studio_state(
            ws,
            fig_id=fig_id,
            artist_id=body.artist_id,
            state_num=body.state_num,
            app_paths=paths,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _attach_paper_sync(ws, fig_id, res)
    return {**res, **list_figure_candidates(ws, project_id, fig_id)}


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


@router.post("/api/workspaces/{project_id}/figures/plan-displays")
async def post_workspace_plan_displays(
    project_id: str,
    body: DisplayPlanRequest,
    request: Request,
) -> dict[str, Any]:
    """Run whole-paper Display Planner and save FIGURE_PLAN.json + DISPLAY_PLAN.md."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    profile = load_workspace_model_profile(ws, paths)
    api_key = _safe_profile_key(paths, profile, ws=ws)
    return await anyio.to_thread.run_sync(
        lambda: run_display_planner(
            ws,
            app_paths=paths,
            profile=profile if body.explicit_figures is None else None,
            api_key=api_key,
            explicit_figures=body.explicit_figures,
            palette_id=body.palette_id,
            cmap_id=body.cmap_id,
            look_figure_id=body.look_figure_id,
        )
    )


@router.post("/api/workspaces/{project_id}/figures/tables/render")
async def post_workspace_render_designed_table(
    project_id: str,
    body: DesignedTableRequest,
    request: Request,
) -> dict[str, Any]:
    """Render a publication-grade designed table into HTML, vector PDF, PNG, and booktabs LaTeX."""
    _, ws, _ = require_workspace(request, project_id)
    paths = app_paths(request)
    try:
        return await anyio.to_thread.run_sync(
            lambda: render_designed_table(
                ws,
                table_id=body.table_id,
                title=body.title,
                caption=body.caption,
                columns=body.columns,
                rows=body.rows,
                higher_is_better=body.higher_is_better,
                inline_bar_cols=body.inline_bar_cols,
                highlight_rows=body.highlight_rows,
                width_mm=body.width_mm,
                palette_id=body.palette_id,
                cmap_id=body.cmap_id,
                app_paths=paths,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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
