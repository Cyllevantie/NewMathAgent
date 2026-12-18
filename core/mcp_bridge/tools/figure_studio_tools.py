"""Streaming figure_studio MCP tools: mcp_pick_figure_template, mcp_render_html_figure, mcp_check_figure, mcp_view_figure."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import mcp.types as types

from core.mcp_bridge.protocol import ToolSpec, image_and_json_result, json_result
from core.mcp_bridge.server import MCPBridgeContext


def handle_pick_figure_template(_ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Score and return top HTML+KaTeX diagram templates and matching Matplotlib chart recipes."""
    from core.figures.figure_match import rank_recipes, rank_templates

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
    recipe_matches = rank_recipes(
        category=section if scene == "chart" else "",
        keywords=f"{scene} {section} {keywords}",
        top_k=top_k,
    )
    return {
        "ok": True,
        "palettes": ["ink", "blue", "mist", "print"],
        "matches": [m.to_dict() for m in matches],
        "recipes": recipe_matches,
    }


def _resolve_work_path(ctx: MCPBridgeContext, raw_path: str) -> Path:
    """Resolve a path strictly inside workspace work/, accepting work/-prefixed or work-relative paths."""
    cleaned = raw_path.strip().replace("\\", "/")
    p = Path(cleaned)
    if p.is_absolute():
        return ctx.ws.ensure_within_work(p)
    rel = cleaned[len("work/") :] if cleaned.startswith("work/") else cleaned.lstrip("/")
    return ctx.ws.ensure_within_work(rel)


def handle_render_html_figure(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Export an HTML diagram file (or built-in template_id) to vector PDF and PNG preview."""
    import re

    from core.figures.checker import contest_page_width
    from core.figures.html_export import export_html_to_pdf

    out_rel = str(args.get("out_pdf") or "").strip()
    if not out_rel:
        return {"ok": False, "error": "out_pdf path inside workspace is required."}
    out_pdf = _resolve_work_path(ctx, out_rel)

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
        return {"ok": False, "error": "Either html_path or template_id is required."}

    if not html_path.is_file():
        return {"ok": False, "error": f"HTML source not found: {html_path}"}

    width_mm = float(args.get("width_mm") or contest_page_width(ctx.ws))
    height_mm = float(args.get("height_mm") or 62.0)
    palette = str(args.get("palette") or "blue")
    res = export_html_to_pdf(
        html_path,
        out_pdf,
        width_mm=width_mm,
        height_mm=height_mm,
        palette=palette,
    )
    return {
        "ok": res.ok,
        "pdf_path": res.pdf_path,
        "png_path": res.png_path,
        "width_mm": res.width_mm,
        "height_mm": res.height_mm,
        "min_font_pt": res.min_font_pt,
        "geometry_issues": res.geometry_issues,
        "error": res.error,
    }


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

    from core.figures.checker import inspect_figure
    from core.figures.vision_client import make_vision_callback

    use_vision = bool(args.get("use_vision", True))
    vision_fn = make_vision_callback(mode="figure", app_paths=ctx.app_paths) if use_vision else None
    result = inspect_figure(
        ctx.ws,
        fig_id=fig_id,
        pdf_path=pdf_path,
        src_path=src_path,
        track=track,
        expected_width_mm=float(expected_width) if isinstance(expected_width, (int, float)) else None,
        vision_fn=vision_fn,
        require_vision=use_vision,
        caption=str(args.get("caption") or "").strip(),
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
            # Rendered page images live under .workspace/_tmp/... which is workspace-relative,
            # not work-relative. Accept that path too, still confined to the workspace root.
            try:
                cleaned = path_arg.replace("\\", "/")
                if not cleaned.startswith(("\\\\", "//")):
                    candidate = ctx.ws.ensure_within_workspace(cleaned)
                    if candidate.is_file():
                        target = candidate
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
        return json_result({"ok": False, "error": f"Figure not found: {fig_id or path_arg}. "
                            "Pass path=work/figures/<id>.png or path=.workspace/_tmp/pdf_pages/<page>.png."},
                           is_error=True)

    if target.suffix.lower() == ".pdf":
        import pymupdf

        png_path = target.with_suffix(".png")
        with pymupdf.open(str(target)) as doc:
            doc[0].get_pixmap(dpi=160).save(str(png_path))
        target = png_path

    return image_and_json_result(
        {"ok": True, "fig_id": fig_id or target.stem, "png_path": target.relative_to(ctx.ws.root).as_posix()},
        [target],
    )


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for mcp_pick_figure_template, mcp_render_html_figure, mcp_check_figure, and mcp_view_figure."""
    return [
        ToolSpec(
            name="mcp_pick_figure_template",
            description="Rank and return Top-3 HTML+CSS diagram templates with palette options and match reasons.",
            input_schema={
                "type": "object",
                "properties": {
                    "scene": {"type": "string"},
                    "section": {"type": "string"},
                    "keywords": {"type": "string"},
                    "top_k": {"type": "integer", "default": 3},
                },
            },
            handler=handle_pick_figure_template,
            is_write=False,
        ),
        ToolSpec(
            name="mcp_render_html_figure",
            description="Render an HTML diagram or built-in template_id via headless browser to vector PDF and PNG.",
            input_schema={
                "type": "object",
                "properties": {
                    "html_path": {"type": "string"},
                    "template_id": {"type": "string"},
                    "out_pdf": {"type": "string"},
                    "width_mm": {"type": "number"},
                    "height_mm": {"type": "number", "default": 62.0},
                    "palette": {"type": "string", "enum": ["ink", "blue", "mist", "print"], "default": "blue"},
                },
                "required": ["out_pdf"],
            },
            handler=handle_render_html_figure,
            is_write=True,
            lock_key_fn=lambda a: f"fig:{a.get('out_pdf', '')}",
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
                    "caption": {"type": "string"},
                    "track": {"type": "string", "enum": ["html_katex", "matplotlib", "physical3d", "spec_ai"], "default": "matplotlib"},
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
