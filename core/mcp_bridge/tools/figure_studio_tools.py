"""Streaming figure_studio MCP tools: pick_figure_template, render_html_figure, check_figure, view_figure."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import mcp.types as types

from core.figures.checker import contest_page_width, inspect_figure
from core.figures.figure_match import rank_recipes, rank_templates
from core.figures.html_export import export_html_to_pdf
from core.figures.vision_client import make_vision_callback
from core.mcp_bridge.protocol import ToolSpec, image_and_json_result, json_result
from core.mcp_bridge.server import MCPBridgeContext


def handle_pick_figure_template(_ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Score and return top HTML+KaTeX diagram templates and matching Matplotlib chart recipes."""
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


def handle_render_html_figure(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Export an HTML diagram file (or built-in template_id) to vector PDF and PNG preview."""
    out_rel = str(args.get("out_pdf") or "").strip()
    if not out_rel:
        return {"ok": False, "error": "out_pdf path inside workspace is required."}
    if not out_rel.startswith("work/"):
        out_rel = f"work/{out_rel.lstrip('/')}"
    out_pdf = ctx.ws.ensure_within_workspace(out_rel)

    html_rel = str(args.get("html_path") or "").strip()
    template_id = str(args.get("template_id") or "").strip()
    if html_rel:
        if not html_rel.startswith("work/") and not Path(html_rel).is_absolute():
            html_rel = f"work/{html_rel.lstrip('/')}"
        html_path = ctx.ws.ensure_within_workspace(html_rel)
    elif template_id:
        html_path = (
            Path(__file__).resolve().parents[2] / "figures" / "html_templates" / f"{template_id}.html"
        )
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

    if not pdf_rel.startswith("work/") and not Path(pdf_rel).is_absolute():
        pdf_rel = f"work/{pdf_rel.lstrip('/')}"
    pdf_path = ctx.ws.ensure_within_workspace(pdf_rel)

    src_path: Path | None = None
    if src_rel:
        if not src_rel.startswith("work/") and not Path(src_rel).is_absolute():
            src_rel = f"work/{src_rel.lstrip('/')}"
        src_path = ctx.ws.ensure_within_workspace(src_rel)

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
        rel = path_arg if (path_arg.startswith("work/") or Path(path_arg).is_absolute()) else f"work/{path_arg}"
        target = ctx.ws.ensure_within_workspace(rel)
    elif fig_id:
        for ext in (".png", ".pdf"):
            cand = ctx.ws.figures_dir / f"{fig_id}{ext}"
            if cand.is_file():
                target = cand
                break

    if target is None or not target.is_file():
        return json_result({"ok": False, "error": f"Figure not found: {fig_id or path_arg}"}, is_error=True)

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
    """Return MCP ToolSpecs for pick_figure_template, render_html_figure, check_figure, and view_figure."""
    return [
        ToolSpec(
            name="pick_figure_template",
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
            name="render_html_figure",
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
            name="check_figure",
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
            name="view_figure",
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
