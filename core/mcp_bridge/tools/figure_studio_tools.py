"""Streaming figure_studio MCP tools: template/planner prefetch, Studio drafting/refinement/tables, HTML render, check & view."""

from __future__ import annotations

import math
from pathlib import Path
import posixpath
from typing import Any
import uuid

import mcp.types as types

from core.mcp_bridge.protocol import ToolSpec, image_and_json_result, json_result
from core.mcp_bridge.server import MCPBridgeContext
from lib.utils.atomic_write import atomic_write_bytes


def handle_pick_figure_template(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Run whole-paper Display Planner, fetch/stage template code into work/figures/_template_refs/, or rank templates & charts."""
    from core.figures.color_context import resolve_effective_color_context
    from core.figures.display_planner import run_display_planner
    from core.figures.figure_match import rank_chart_catalog, rank_templates
    from core.figures.plan_contract import (
        plan_and_prefetch_figures,
        read_template_for_figure,
        record_template_read,
        stage_single_chart_script,
        stage_single_html_template,
        template_refs_dir,
    )
    from core.runner.profile_router import load_workspace_model_profile

    req_palette = str(args.get("palette") or "").strip() or None
    req_cmap = str(args.get("cmap") or "").strip() or None
    color_ctx = resolve_effective_color_context(
        palette_id=req_palette,
        cmap_id=req_cmap,
        ws=ctx.ws,
        app_paths=ctx.app_paths,
        respect_env=True,
    )

    mode = str(args.get("mode") or "").strip().lower()
    req_fig_id = str(args.get("fig_id") or "").strip()
    req_chart_id = str(args.get("chart_id") or "").strip()
    req_template_id = str(args.get("template_id") or "").strip()
    if mode in ("read_template", "read"):
        res = read_template_for_figure(
            ctx.ws,
            fig_id=req_fig_id,
            chart_id=req_chart_id,
            template_id=req_template_id,
        )
        if res.get("ok"):
            res["active_color_context"] = color_ctx.to_dict()
        return res
    if mode == "fetch" or req_chart_id or req_template_id:
        fetched_chart = stage_single_chart_script(ctx.ws, req_chart_id) if req_chart_id else None
        fetched_tpl = stage_single_html_template(ctx.ws, req_template_id) if req_template_id else None
        if not fetched_chart and not fetched_tpl:
            return {
                "ok": False,
                "mode": "fetch_template",
                "error": f"Template or chart ID not found: chart_id={req_chart_id!r}, template_id={req_template_id!r}",
            }
        record_template_read(
            ctx.ws,
            fig_id=req_fig_id,
            chart_id=req_chart_id if fetched_chart else "",
            template_id=req_template_id if fetched_tpl else "",
        )
        return {
            "ok": True,
            "mode": "fetch_template",
            "read_recorded": True,
            "active_color_context": color_ctx.to_dict(),
            "chart": fetched_chart,
            "template": fetched_tpl,
        }

    if mode == "plan_displays":
        profile = load_workspace_model_profile(ctx.ws, ctx.app_paths)
        # Resolve the credential from this workspace's profile/card inside the planner;
        # never reuse a process-global env key that could belong to another project's provider.
        api_key = ""
        plan_specs = args.get("figure_plan") if isinstance(args.get("figure_plan"), list) else None
        return run_display_planner(
            ctx.ws,
            app_paths=ctx.app_paths,
            profile=profile if plan_specs is None else None,
            api_key=api_key,
            explicit_figures=plan_specs,
            palette_id=req_palette,
            cmap_id=req_cmap,
            look_figure_id=str(args.get("look_figure_id") or ""),
        )

    plan_specs = args.get("figure_plan")
    if isinstance(plan_specs, list) and plan_specs:
        plan_bundle = plan_and_prefetch_figures(
            ctx.ws,
            specs=plan_specs,
            palette_id=color_ctx.palette_id,
            cmap_id=color_ctx.cmap_id,
            custom_colors=list(color_ctx.raw_colors),
            custom_cmap_stops=list(color_ctx.cmap_stops),
            alpha_pct=color_ctx.alpha_pct,
            config_dir=color_ctx.config_dir,
        )
        return {
            "ok": True,
            "mode": "plan_prefetch",
            "recipes_bundle_md": plan_bundle.get("recipes_bundle_md", ""),
            "recipes_bundle_work_path": plan_bundle.get("recipes_bundle_work_path", ""),
            "plan": plan_bundle,
        }

    scene = str(args.get("scene") or "")
    section = str(args.get("section") or "")
    keywords = str(args.get("keywords") or "")
    top_k = int(args.get("top_k") or 3)
    matches = rank_templates(
        scene=scene,
        section=section,
        keywords=keywords,
        top_k=top_k,
    )
    chart_matches = rank_chart_catalog(
        family=str(args.get("family") or ""),
        keywords=f"{scene} {section} {keywords}",
        top_k=top_k,
    )

    # Stage top matched chart Python scripts and qualified flowchart HTML into work/figures/_template_refs/
    staged_chart_rows: list[dict[str, Any]] = []
    for idx, ch in enumerate(chart_matches):
        row = dict(ch)
        if idx < 2 and (int(ch.get("semantic_hits") or 0) >= 1 or idx == 0):
            st = stage_single_chart_script(ctx.ws, str(ch.get("id") or ""))
            if st:
                row["staged_script_path"] = st["staged_script_path"]
                row["staged_script_work_path"] = st["work_rel_path"]
        staged_chart_rows.append(row)

    staged_match_rows: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        row = m.to_dict()
        if idx < 2 and m.semantic_hits >= 1 and m.score >= 3.8:
            st = stage_single_html_template(ctx.ws, m.id)
            if st:
                row["staged_html_path"] = st["staged_html_path"]
                row["staged_html_work_path"] = st["work_rel_path"]
        staged_match_rows.append(row)

    refs_dir = template_refs_dir(ctx.ws)
    return {
        "ok": True,
        "active_color_context": color_ctx.to_dict(),
        "palettes": list(color_ctx.favorite_palettes) or [color_ctx.palette_id],
        "featured_palettes": list(color_ctx.favorite_palettes),
        "featured_colormaps": list(color_ctx.favorite_colormaps),
        "template_refs_dir": refs_dir.resolve().relative_to(ctx.ws.root.resolve()).as_posix() if refs_dir.is_dir() else "",
        "diagram_policy": (
            "Flowcharts (fig_roadmap) use Style-First, Content-Driven adaptation: read the staged "
            "work/figures/_template_refs/<template_id>.html template + ICONS_GUIDE.md (120 bundled vector SVG icons), "
            "strictly inherit the template's CSS visual style while freely adding/removing boxes to fit this paper's true logic, "
            "strip irrelevant decorative outer shells (e.g. desktop windows/shelves/unrelated motifs), export via mcp_render_html_figure "
            "(pass palette='native' to keep original colors or let the engine semantically order the paper palette), and inspect via mcp_check_figure. "
            "Do NOT call mcp_paperdraw_parallel for flowcharts; reserve mcp_paperdraw_parallel(kind='mechanism') strictly for "
            "custom physical/geometric mechanism figures (Python + TikZ dual-vector selection). Plan 10-14 high-density multi-panel "
            "figures defaulting to placement='main' (hard-locking fig_roadmap and mechanism figures to main; reserving placement='appendix' "
            "strictly for 0-2 P3 supplemental exhibits and writing \\paperfigure by default in latex_includes.tex), starting every data script "
            "from staged work/figures/_template_refs/<chart_id>.py skeletons with <=3 categorical bar charts across the whole paper."
        ),
        "matches": staged_match_rows,
        "chart_catalog": staged_chart_rows,
    }


def _normalize_fig_lock_key(args: dict[str, Any]) -> str:
    """Normalize out_pdf into a canonical lock key so figures/a.pdf, work/figures/a.pdf, and work\\figures\\a.pdf serialize together."""
    raw = str(args.get("out_pdf") or "").strip().replace("\\", "/")
    while raw.startswith("./"):
        raw = raw[2:]
    if raw.startswith("work/"):
        raw = raw[len("work/"):]
    raw = raw.lstrip("/")
    if raw:
        raw = posixpath.normpath(raw)
        if raw.startswith("work/"):
            raw = raw[len("work/"):]
    return f"fig:{raw}"


def _resolve_work_path(ctx: MCPBridgeContext, raw_path: str) -> Path:
    """Resolve a path strictly inside workspace work/, accepting work/-prefixed or work-relative paths."""
    cleaned = raw_path.strip().replace("\\", "/")
    p = Path(cleaned)
    if p.is_absolute():
        return ctx.ws.ensure_within_work(p)
    rel = cleaned[len("work/") :] if cleaned.startswith("work/") else cleaned.lstrip("/")
    return ctx.ws.ensure_within_work(rel)


def handle_render_html_figure(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Export an HTML diagram file, structured DiagramScene v1 JSON, or built-in template_id to vector PDF and PNG."""
    import re

    from core.figures.checker import contest_page_width, scan_pdf_cjk_leakage
    from core.figures.color_context import resolve_effective_color_context
    from core.figures.html_export import export_html_to_pdf
    from core.figures.scene_renderer import export_scene_to_pdf

    out_rel = str(args.get("out_pdf") or "").strip()
    if not out_rel:
        return {"ok": False, "error": "out_pdf path inside workspace is required."}
    out_pdf = _resolve_work_path(ctx, out_rel)

    req_lang = str(args.get("lang") or "").strip().lower()
    if req_lang:
        eff_lang = req_lang
    else:
        from lib.paper_profile import resolve_contest_identity

        _, eff_lang = resolve_contest_identity(ctx.ws.work_dir, project_json=ctx.ws.project_json, default_lang="zh")

    def _en_cjk_issues(pdf_file: Path) -> list[dict[str, Any]]:
        if not eff_lang.startswith("en") or not pdf_file.is_file():
            return []
        cjk_hits = scan_pdf_cjk_leakage(pdf_file)
        if not cjk_hits:
            return []
        return [
            {
                "code": "cjk_in_en_figure",
                "severity": "major",
                "description": (
                    f"English-contest figure `{pdf_file.name}` contains Chinese characters: "
                    f"{', '.join(cjk_hits[:4])}. Replace ALL text labels, titles, and legends with 100% academic English."
                ),
            }
        ]

    raw_width = args.get("width_mm")
    if raw_width is None or raw_width == "":
        width_mm = float(contest_page_width(ctx.ws))
    else:
        if isinstance(raw_width, bool):
            return {"ok": False, "error": f"Invalid width_mm: {raw_width!r}. Must be a positive number."}
        try:
            width_mm = float(raw_width)
        except (TypeError, ValueError):
            return {"ok": False, "error": f"Invalid width_mm: {raw_width!r}. Must be a positive number."}
        if not math.isfinite(width_mm) or width_mm <= 0:
            return {"ok": False, "error": f"width_mm must be > 0, got {width_mm}."}

    raw_height = args.get("height_mm")
    if raw_height is None or raw_height == "":
        height_mm: float | None = None
    else:
        if isinstance(raw_height, bool):
            return {"ok": False, "error": f"Invalid height_mm: {raw_height!r}. Must be a positive number."}
        try:
            height_mm = float(raw_height)
        except (TypeError, ValueError):
            return {"ok": False, "error": f"Invalid height_mm: {raw_height!r}. Must be a positive number."}
        if not math.isfinite(height_mm) or height_mm <= 0:
            return {"ok": False, "error": f"height_mm must be > 0, got {height_mm}."}
    custom_colors = args.get("custom_colors")
    colors_list = [str(c) for c in custom_colors] if isinstance(custom_colors, list) and custom_colors else None
    custom_stops = args.get("custom_cmap_stops")
    stops_list = [str(c) for c in custom_stops] if isinstance(custom_stops, list) and custom_stops else None

    req_palette_raw = str(args.get("palette") or "").strip()
    is_native_palette = req_palette_raw.lower() == "native"
    color_ctx = resolve_effective_color_context(
        palette_id=(None if is_native_palette else (req_palette_raw or None)),
        custom_colors=colors_list,
        alpha_pct=float(args["alpha_pct"]) if isinstance(args.get("alpha_pct"), (int, float)) else None,
        cmap_id=str(args.get("cmap") or "") or None,
        custom_cmap_stops=stops_list,
        ws=ctx.ws,
        app_paths=ctx.app_paths,
        respect_env=True,
    )

    bg_candidate_ids = args.get("bg_candidate_ids")
    if isinstance(bg_candidate_ids, list) and bg_candidate_ids:
        from core.figures.background_photo import compose_background_photo_pdf

        res_bg = compose_background_photo_pdf(
            ctx.ws,
            [str(cid) for cid in bg_candidate_ids if str(cid).strip()],
            fig_id=out_pdf.stem,
            width_mm=width_mm,
            max_height_mm=float(height_mm) if height_mm is not None else 105.0,
        )
        return res_bg

    tikz_code = str(args.get("tikz_code") or "").strip()
    tikz_rel = str(args.get("tikz_path") or "").strip()
    if tikz_code or tikz_rel:
        from core.figures.tikz_engine import export_tikz_to_pdf

        src_input: str | Path = _resolve_work_path(ctx, tikz_rel) if tikz_rel else tikz_code
        res_tk = export_tikz_to_pdf(
            src_input,
            out_pdf,
            width_mm=width_mm,
            lang=eff_lang,
            palette=color_ctx.palette_id,
            custom_colors=list(color_ctx.raw_colors),
            alpha_pct=color_ctx.alpha_pct,
            cmap_id=color_ctx.cmap_id,
            custom_cmap_stops=list(color_ctx.cmap_stops),
            config_dir=color_ctx.config_dir,
        )
        tk_issues = list(res_tk.geometry_issues)
        if res_tk.ok:
            tk_issues.extend(_en_cjk_issues(out_pdf))
        tk_blocking = [i for i in tk_issues if str(i.get("severity", "major")) != "info"]
        tk_ok = bool(res_tk.ok) and not any(i.get("code") == "cjk_in_en_figure" for i in tk_blocking)
        tk_err = res_tk.error
        if not tk_ok and not tk_err:
            tk_err = "；".join(str(i.get("code") or i.get("description") or "geometry issue") for i in tk_blocking[:4])
        return {
            "ok": tk_ok,
            "engine": "tikz",
            "pdf_path": res_tk.pdf_path,
            "png_path": res_tk.png_path,
            "svg_path": res_tk.svg_path,
            "width_mm": res_tk.width_mm,
            "height_mm": res_tk.height_mm,
            "min_font_pt": res_tk.min_font_pt,
            "geometry_issues": tk_issues,
            "error": tk_err,
        }

    scene_json = args.get("scene_json")
    if isinstance(scene_json, dict):
        res = export_scene_to_pdf(
            scene_json,
            out_pdf,
            title=str(args.get("title") or out_pdf.stem),
            width_mm=width_mm,
            palette_id=color_ctx.palette_id,
            custom_colors=list(color_ctx.raw_colors),
            alpha_pct=color_ctx.alpha_pct,
            cmap_id=color_ctx.cmap_id,
            custom_cmap_stops=list(color_ctx.cmap_stops),
            config_dir=color_ctx.config_dir,
        )
        sc_issues = list(res.geometry_issues)
        if res.ok:
            sc_issues.extend(_en_cjk_issues(out_pdf))
        sc_cjk_bad = [i for i in sc_issues if i.get("code") == "cjk_in_en_figure"]
        sc_ok = bool(res.ok) and not sc_cjk_bad
        sc_err = res.error or (str(sc_cjk_bad[0].get("description") or "cjk_in_en_figure") if sc_cjk_bad else "")
        return {
            "ok": sc_ok,
            "pdf_path": res.pdf_path,
            "png_path": res.png_path,
            "scene_path": str(out_pdf.with_suffix(".scene.json")),
            "width_mm": res.width_mm,
            "height_mm": res.height_mm,
            "min_font_pt": res.min_font_pt,
            "geometry_issues": sc_issues,
            "error": sc_err,
        }

    html_rel = str(args.get("html_path") or "").strip()
    template_id = str(args.get("template_id") or "").strip()
    if html_rel:
        html_path = _resolve_work_path(ctx, html_rel)
    elif template_id:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", template_id):
            return {"ok": False, "error": f"Invalid template_id: {template_id!r}"}
        tpl_root = (Path(__file__).resolve().parents[2] / "figures" / "html_templates").resolve()
        html_path = (tpl_root / f"{template_id}.html").resolve()
        if tpl_root not in html_path.parents:
            return {"ok": False, "error": f"Invalid template_id: {template_id!r}"}
    else:
        return {"ok": False, "error": "Either scene_json, html_path, or template_id is required."}

    if not html_path.is_file():
        return {"ok": False, "error": f"HTML source not found: {html_path}"}

    res = export_html_to_pdf(
        html_path,
        out_pdf,
        width_mm=width_mm,
        height_mm=height_mm,
        palette=("native" if is_native_palette else color_ctx.palette_id),
        custom_colors=(None if is_native_palette else list(color_ctx.raw_colors)),
        alpha_pct=(0.0 if is_native_palette else color_ctx.alpha_pct),
        cmap_id=(None if is_native_palette else color_ctx.cmap_id),
        custom_cmap_stops=(None if is_native_palette else list(color_ctx.cmap_stops)),
        config_dir=(None if is_native_palette else color_ctx.config_dir),
        preserve_html_height=(height_mm is None),
        run_dom_audit=True,
        diagram_role_order=True,
    )
    combined_geom = list(res.geometry_issues)
    if res.ok:
        combined_geom.extend(_en_cjk_issues(out_pdf))
    dom_audit = dict(res.dom_audit) if isinstance(res.dom_audit, dict) else {}
    if (
        html_rel
        and "roadmap" in out_pdf.stem.lower()
        and res.width_mm >= 130.0
        and 0.0 < res.height_mm < 70.0
        and (res.width_mm / max(1.0, res.height_mm)) > 2.25
    ):
        shallow_issue = {
            "code": "roadmap_too_shallow",
            "severity": "major",
            "description": (
                f"Full-paper roadmap `{out_pdf.stem}` rendered too flat/small ({res.width_mm:.1f}x{res.height_mm:.1f}mm, "
                f"w/h={res.width_mm / res.height_mm:.2f}, below 70mm floor). Expand `.fig` canvas height to >=80mm printed "
                "(no upper cap) with >=10 distinct content boxes (>=2–3 progressive sub-boxes per core question/stage)."
            ),
        }
        combined_geom.append(shallow_issue)
        dom_issues = list(dom_audit.get("issues") or [])
        dom_issues.append(shallow_issue)
        dom_audit["issues"] = dom_issues
        dom_audit["ok"] = False
    box_cnt = int(dom_audit.get("content_box_count") or 0)
    if html_rel and "roadmap" in out_pdf.stem.lower() and 0 < box_cnt < 8:
        sparse_issue = {
            "code": "roadmap_too_sparse",
            "severity": "info",
            "description": (
                f"Full-paper roadmap `{out_pdf.stem}` detected only {box_cnt} distinct content boxes "
                "(recommend >=10 boxes total and >=2–3 progressive sub-boxes per core question/stage, uncapped)."
            ),
        }
        combined_geom.append(sparse_issue)
        dom_issues = list(dom_audit.get("issues") or [])
        dom_issues.append(sparse_issue)
        dom_audit["issues"] = dom_issues

    blocking = [i for i in combined_geom if str(i.get("severity", "major")) != "info"]
    ok = bool(res.ok) and not blocking
    return {
        "ok": ok,
        "passed": ok,
        "pdf_path": res.pdf_path,
        "png_path": res.png_path,
        "width_mm": res.width_mm,
        "height_mm": res.height_mm,
        "min_font_pt": res.min_font_pt,
        "geometry_issues": combined_geom,
        "dom_audit": dom_audit,
        "error": res.error or ("；".join(str(i.get("code") or i.get("description") or "geometry issue") for i in blocking[:4]) if blocking else ""),
    }


def handle_paperdraw_parallel(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Run dedicated dual-vector physical/geometric mechanism drafting (Python + XeLaTeX/TikZ) or designed table rendering."""
    from core.figures.mechanism_studio import run_mechanism_parallel
    from core.figures.table_studio import render_designed_table
    from core.runner.profile_router import load_workspace_model_profile

    action = str(args.get("action") or "draw").strip().lower()
    fig_id = str(args.get("fig_id") or args.get("table_id") or "").strip()
    if not fig_id:
        return {"ok": False, "error": "fig_id (or table_id) is required."}

    profile = load_workspace_model_profile(ctx.ws, ctx.app_paths)
    api_key = ""
    palette_arg = str(args.get("palette") or "") or None
    cmap_arg = str(args.get("cmap") or "") or None

    try:
        if action == "table":
            return render_designed_table(
                ctx.ws,
                table_id=fig_id,
                title=str(args.get("topic") or args.get("title") or fig_id),
                columns=list(args.get("columns") or []),
                rows=list(args.get("rows") or []),
                caption=str(args.get("caption") or ""),
                higher_is_better=args.get("higher_is_better"),
                inline_bar_cols=args.get("inline_bar_cols"),
                highlight_rows=args.get("highlight_rows"),
                width_mm=float(args["width_mm"]) if isinstance(args.get("width_mm"), (int, float)) else None,
                palette_id=palette_arg,
                cmap_id=cmap_arg,
                app_paths=ctx.app_paths,
            )
        if action != "draw":
            return {
                "ok": False,
                "fig_id": fig_id,
                "error": f"Unsupported action={action!r}; mcp_paperdraw_parallel supports only 'draw' (kind='mechanism') and 'table'.",
            }

        topic = str(args.get("topic") or args.get("title") or "").strip()
        if not topic:
            return {"ok": False, "error": "topic is required for draw action."}
        kind = str(args.get("kind") or "mechanism").strip().lower()
        if kind != "mechanism":
            return {
                "ok": False,
                "fig_id": fig_id,
                "error": (
                    "mcp_paperdraw_parallel 仅用于物理/几何机理图 (kind='mechanism')；"
                    "总路线图/流程图请直接改写预取 HTML 模板并调 mcp_render_html_figure，数据图请直接编写 Matplotlib 脚本。"
                ),
            }

        return run_mechanism_parallel(
            ctx.ws,
            app_paths=ctx.app_paths,
            fig_id=fig_id,
            topic=topic,
            section=str(args.get("section") or "model_formulation"),
            caption=str(args.get("caption") or topic),
            context_text=str(args.get("context") or ""),
            palette_id=palette_arg,
            cmap_id=cmap_arg,
            width_mm=float(args["width_mm"]) if isinstance(args.get("width_mm"), (int, float)) else None,
            reference_template_id=str(args.get("reference_template_id") or ""),
            render_engine=str(args.get("render_engine") or "auto"),
            profile=profile,
            api_key=api_key,
        )
    except Exception as exc:
        return {"ok": False, "fig_id": fig_id, "error": str(exc)}


def handle_check_figure(ctx: MCPBridgeContext, args: dict[str, Any]) -> types.CallToolResult:
    """Inspect a figure immediately after rendering and return JSON + native PNG ImageContent."""
    fig_id = str(args.get("fig_id") or "").strip()
    pdf_rel = str(args.get("pdf") or args.get("pdf_path") or "").strip()
    src_rel = str(args.get("src") or args.get("src_path") or "").strip()
    track = str(args.get("track") or "").strip()
    expected_width = args.get("width_mm")

    if not fig_id or not pdf_rel:
        return json_result({"ok": False, "exit_code": 2, "error": "fig_id and pdf are required."}, is_error=True)

    pdf_path = _resolve_work_path(ctx, pdf_rel)

    src_path: Path | None = None
    if src_rel:
        src_path = _resolve_work_path(ctx, src_rel)

    from core.figures.checker import inspect_figure, is_vision_disabled_for_workspace
    from core.figures.plan_contract import lookup_planned_template_id
    from core.figures.vision_client import make_vision_callback

    use_vision = bool(args.get("use_vision", True))
    vision_disabled = is_vision_disabled_for_workspace(ctx.ws, ctx.app_paths)
    vision_fn = (
        make_vision_callback(mode="figure", app_paths=ctx.app_paths, ws=ctx.ws)
        if (use_vision and not vision_disabled)
        else None
    )
    eff_template_id = str(args.get("template_id") or "").strip() or lookup_planned_template_id(ctx.ws, fig_id)
    result = inspect_figure(
        ctx.ws,
        fig_id=fig_id,
        pdf_path=pdf_path,
        src_path=src_path,
        track=track,
        expected_width_mm=float(expected_width) if isinstance(expected_width, (int, float)) else None,
        vision_fn=vision_fn,
        require_vision=(use_vision and not vision_disabled),
        vision_disabled=vision_disabled,
        title=str(args.get("title") or "").strip(),
        caption=str(args.get("caption") or "").strip(),
        template_id=eff_template_id,
        placement=str(args.get("placement") or "").strip(),
        app_paths=ctx.app_paths,
    )
    images = [Path(result.png_path)] if result.png_path and Path(result.png_path).is_file() else []
    return image_and_json_result(result.to_dict(), images, is_error=(result.exit_code == 2))


def handle_view_figure(ctx: MCPBridgeContext, args: dict[str, Any]) -> types.CallToolResult:
    """Load an existing figure preview PNG and return it as a native MCP ImageContent block."""
    fig_id = str(args.get("fig_id") or "").strip()
    path_arg = str(args.get("path") or "").strip()

    target: Path | None = None
    if path_arg:
        try:
            candidate = _resolve_work_path(ctx, path_arg)
            if candidate.is_file():
                target = candidate
        except Exception:
            target = None
        if target is None:
            try:
                cleaned = path_arg.replace("\\", "/")
                if not cleaned.startswith(("\\\\", "//")):
                    candidates = [cleaned]
                    if cleaned.startswith("../") or cleaned == "..":
                        candidates.insert(0, str(ctx.ws.work_dir / cleaned))
                    for raw_cand in candidates:
                        try:
                            candidate = ctx.ws.ensure_within_workspace(raw_cand)
                            if candidate.is_file():
                                target = candidate
                                break
                        except Exception:
                            continue
            except Exception:
                target = None
    elif fig_id:
        for candidate in (
            ctx.ws.figures_dir / f"{fig_id}.png",
            ctx.ws.figures_dir / f"{fig_id}.pdf",
            ctx.ws.tmp_dir / "pdf_pages" / f"{fig_id}.png",
        ):
            if candidate.is_file():
                target = candidate
                break

    if target is None or not target.is_file():
        return json_result(
            {
                "ok": False,
                "error": f"Figure not found: {fig_id or path_arg}. "
                "Pass path=work/figures/<id>.png or path=.workspace/_tmp/pdf_pages/<page>.png.",
            },
            is_error=True,
        )

    eff_fig_id = fig_id or target.stem
    if target.suffix.lower() == ".pdf":
        target_resolved = target.resolve()
        figures_root = ctx.ws.figures_dir.resolve()
        sibling_png = target_resolved.with_suffix(".png")
        in_figures_dir = target_resolved.is_relative_to(figures_root)
        if (
            in_figures_dir
            and sibling_png.is_file()
            and sibling_png.stat().st_mtime_ns >= target_resolved.stat().st_mtime_ns
        ):
            target = sibling_png
        else:
            import pymupdf

            cache_dir = ctx.ws.tmp_dir / "view_figure_cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            rendered_png = cache_dir / f"{target_resolved.stem}_{uuid.uuid4().hex[:8]}.png"
            with pymupdf.open(str(target_resolved)) as doc:
                if len(doc) == 0:
                    return json_result({"ok": False, "error": f"PDF has 0 pages: {target_resolved.name}"}, is_error=True)
                png_bytes = doc[0].get_pixmap(dpi=160).tobytes("png")
            atomic_write_bytes(rendered_png, png_bytes, fsync=False)
            target = rendered_png

    try:
        rel_png = target.resolve().relative_to(ctx.ws.root.resolve()).as_posix()
    except ValueError:
        rel_png = target.name

    return image_and_json_result(
        {"ok": True, "fig_id": eff_fig_id, "png_path": rel_png},
        [target],
    )


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for the 5 figure_studio tools (kept within U4's 6-tool budget with mcp_lookup_fact)."""
    return [
        ToolSpec(
            name="mcp_pick_figure_template",
            description=(
                "Run whole-paper Display Planner (mode='plan_displays'), read a single figure's staged template source & record it in the read ledger "
                "(mode='read_template', fig_id=... — MANDATORY before drafting each data figure), fetch a specific chart_id/template_id (mode='fetch'), "
                "or rank & stage matching templates and charts into work/figures/_template_refs/."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "mode": {"type": "string", "enum": ["match", "plan_displays", "read_template", "fetch"]},
                    "fig_id": {"type": "string"},
                    "scene": {"type": "string"},
                    "section": {"type": "string"},
                    "family": {"type": "string"},
                    "keywords": {"type": "string"},
                    "chart_id": {"type": "string"},
                    "template_id": {"type": "string"},
                    "top_k": {"type": "integer", "default": 3},
                    "palette": {"type": "string"},
                    "cmap": {"type": "string"},
                    "look_figure_id": {"type": "string"},
                    "figure_plan": {"type": "array", "items": {"type": "object"}},
                },
            },
            handler=handle_pick_figure_template,
            is_write=True,
            lock_key_fn=lambda _a: "figure_template_refs",
        ),
        ToolSpec(
            name="mcp_render_html_figure",
            description="Render a DiagramScene v1 JSON, HTML file, standalone XeLaTeX/TikZ schematic (tikz_code/tikz_path), MCM Section 1.1 background photos (bg_candidate_ids), or built-in template_id to vector PDF, PNG, and audit.",
            input_schema={
                "type": "object",
                "properties": {
                    "scene_json": {"type": "object"},
                    "title": {"type": "string"},
                    "html_path": {"type": "string"},
                    "tikz_code": {"type": "string"},
                    "tikz_path": {"type": "string"},
                    "bg_candidate_ids": {"type": "array", "items": {"type": "string"}, "description": "MCM/ICM Section 1.1 ONLY: 1 or 2 staged candidate_ids from work/figures/_bg_candidates/candidates.json to compose into a clean print-ready PDF+PNG."},
                    "lang": {"type": "string", "description": "Optional language override ('zh' or 'en'); auto-detected from workspace contract when omitted."},
                    "template_id": {"type": "string"},
                    "out_pdf": {"type": "string"},
                    "width_mm": {"type": "number"},
                    "height_mm": {"type": "number"},
                    "palette": {"type": "string"},
                    "cmap": {"type": "string"},
                    "custom_colors": {"type": "array", "items": {"type": "string"}},
                    "custom_cmap_stops": {"type": "array", "items": {"type": "string"}},
                    "alpha_pct": {"type": "number"},
                },
                "required": ["out_pdf"],
            },
            handler=handle_render_html_figure,
            is_write=True,
            lock_key_fn=_normalize_fig_lock_key,
        ),
        ToolSpec(
            name="mcp_paperdraw_parallel",
            description=(
                "Multi-vector physical/geometric mechanism figure engine (kind='mechanism', 3-engine pool: Python Matplotlib, "
                "XeLaTeX/TikZ, and Flat-2.5D HTML+SVG+KaTeX with smart 2-slot pairing & physical plausibility vision audit) "
                "and designed table renderer (action='table'). Do NOT use for flowcharts (adapt staged HTML templates directly with mcp_render_html_figure instead)."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["draw", "table"],
                        "default": "draw",
                    },
                    "fig_id": {"type": "string"},
                    "kind": {"type": "string", "enum": ["mechanism"], "default": "mechanism"},
                    "topic": {"type": "string"},
                    "section": {"type": "string", "default": "model_formulation"},
                    "caption": {"type": "string"},
                    "context": {"type": "string"},
                    "reference_template_id": {"type": "string"},
                    "render_engine": {"type": "string", "enum": ["auto", "python", "tikz", "svg25d"], "default": "auto"},
                    "palette": {"type": "string"},
                    "cmap": {"type": "string"},
                    "width_mm": {"type": "number"},
                    "columns": {"type": "array", "items": {"type": "string"}},
                    "rows": {"type": "array", "items": {"type": "array"}},
                    "higher_is_better": {"type": "array"},
                    "inline_bar_cols": {"type": "array", "items": {"type": "integer"}},
                    "highlight_rows": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["fig_id"],
            },
            handler=handle_paperdraw_parallel,
            is_write=True,
            lock_key_fn=lambda a: f"fig_studio:{a.get('fig_id', '')}",
        ),
        ToolSpec(
            name="mcp_check_figure",
            description="Inspect a rendered figure for font size >=8pt, overlap, clipping, and AST hardcoding; returns PNG ImageContent.",
            input_schema={
                "type": "object",
                "properties": {
                    "fig_id": {"type": "string"},
                    "pdf": {"type": "string"},
                    "src": {"type": "string"},
                    "title": {"type": "string"},
                    "caption": {"type": "string"},
                    "placement": {"type": "string", "enum": ["main", "appendix"]},
                    "template_id": {"type": "string"},
                    "track": {"type": "string", "enum": ["html_katex", "matplotlib", "tikz", "mechanism", "physical3d", "spec_ai", "web_photo"], "default": "matplotlib"},
                    "width_mm": {"type": "number"},
                },
                "required": ["fig_id", "pdf"],
            },
            handler=handle_check_figure,
            is_write=True,
            lock_key_fn=lambda _a: "figure_registry",
        ),
        ToolSpec(
            name="mcp_view_figure",
            description="Return a workspace figure preview as a native PNG ImageContent block.",
            input_schema={
                "type": "object",
                "properties": {
                    "fig_id": {"type": "string"},
                    "path": {"type": "string"},
                },
            },
            handler=handle_view_figure,
            is_write=False,
        ),
    ]
