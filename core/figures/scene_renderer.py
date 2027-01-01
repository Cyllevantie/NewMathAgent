"""DiagramScene v1 validator, semantic vector SVG/HTML renderer, PDF exporter, and HTML-to-Scene extractor."""

from __future__ import annotations

import html
import json
import math
import re
from pathlib import Path
from typing import Any, Sequence

from core.figures.html_export import HtmlExportResult, export_html_to_pdf
from core.figures.palette_engine import (
    css_vars_block,
    derive_palette_tokens,
    load_icons_catalog,
    normalize_hex,
)

_SLOT_RE = re.compile(r"^slot-([1-6])$")


def _icon_inner_svg(icon_id: str) -> str:
    if not icon_id:
        return ""
    cat = load_icons_catalog()
    for item in cat.get("icons") or []:
        if item.get("id") == icon_id:
            return str(item.get("d") or "")
    return ""


def normalize_scene(scene: dict[str, Any]) -> dict[str, Any]:
    """Normalize a DiagramScene payload to schema_version 1 with safe defaults."""
    canvas_raw = scene.get("canvas") if isinstance(scene.get("canvas"), dict) else {}
    canvas = {
        "w": max(320, min(2400, int(canvas_raw.get("w") or 760))),
        "h": max(200, min(1800, int(canvas_raw.get("h") or 460))),
        "paper_width_mm": max(60.0, min(260.0, float(canvas_raw.get("paper_width_mm") or 160.0))),
        "bg": normalize_hex(str(canvas_raw.get("bg") or "#FFFFFF"), "#FFFFFF"),
    }
    groups: list[dict[str, Any]] = []
    for idx, g in enumerate(scene.get("groups") or []):
        if not isinstance(g, dict):
            continue
        groups.append(
            {
                "id": str(g.get("id") or f"g{idx + 1}"),
                "label": str(g.get("label") or ""),
                "x": float(g.get("x") or 0),
                "y": float(g.get("y") or 0),
                "w": max(40.0, float(g.get("w") or 160)),
                "h": max(32.0, float(g.get("h") or 120)),
                "role": str(g.get("role") or "slot-1"),
                "dashed": bool(g.get("dashed", True)),
                "fill": str(g.get("fill") or ""),
                "stroke": str(g.get("stroke") or ""),
                "hidden": bool(g.get("hidden", False)),
                "locked": bool(g.get("locked", False)),
            }
        )

    nodes: list[dict[str, Any]] = []
    for idx, n in enumerate(scene.get("nodes") or []):
        if not isinstance(n, dict):
            continue
        st = n.get("style") if isinstance(n.get("style"), dict) else {}
        nodes.append(
            {
                "id": str(n.get("id") or f"n{idx + 1}"),
                "kind": str(n.get("kind") or "card"),
                "x": float(n.get("x") or 40),
                "y": float(n.get("y") or 40),
                "w": max(24.0, float(n.get("w") or 150)),
                "h": max(8.0, float(n.get("h") or 56)),
                "label": str(n.get("label") or ""),
                "secondary": str(n.get("secondary") or ""),
                "formula": str(n.get("formula") or ""),
                "icon": str(n.get("icon") or ""),
                "role": str(n.get("role") or "slot-1"),
                "rotate": float(n.get("rotate") or 0.0),
                "hidden": bool(n.get("hidden", False)),
                "locked": bool(n.get("locked", False)),
                "style": {
                    "fill": str(st.get("fill") or ""),
                    "stroke": str(st.get("stroke") or ""),
                    "textColor": str(st.get("textColor") or ""),
                    "sw": float(st.get("sw") if st.get("sw") is not None else 1.5),
                    "r": float(st.get("r") if st.get("r") is not None else 9),
                    "dash": bool(st.get("dash", False)),
                    "alpha": max(5.0, min(100.0, float(st.get("alpha") if st.get("alpha") is not None else 100))),
                    "fontFamily": str(st.get("fontFamily") or "sans"),
                    "fontSize": float(st.get("fontSize") or 12),
                    "bold": bool(st.get("bold", True)),
                    "italic": bool(st.get("italic", False)),
                    "underline": bool(st.get("underline", False)),
                    "align": str(st.get("align") or "center"),
                    "emphasized": bool(st.get("emphasized", False)),
                },
            }
        )

    edges: list[dict[str, Any]] = []
    for idx, e in enumerate(scene.get("edges") or []):
        if not isinstance(e, dict):
            continue
        edges.append(
            {
                "id": str(e.get("id") or f"e{idx + 1}"),
                "from": str(e.get("from") or ""),
                "to": str(e.get("to") or ""),
                "fromPort": str(e.get("fromPort") or "right"),
                "toPort": str(e.get("toPort") or "left"),
                "kind": str(e.get("kind") or "ortho"),
                "arrow": str(e.get("arrow") or "end"),
                "dashed": bool(e.get("dashed", False)),
                "sw": float(e.get("sw") or 1.6),
                "color": str(e.get("color") or ""),
                "label": str(e.get("label") or ""),
                "offset": float(e.get("offset") or 0.0),
                "hidden": bool(e.get("hidden", False)),
            }
        )

    return {
        "schema_version": 1,
        "canvas": canvas,
        "groups": groups,
        "nodes": nodes,
        "edges": edges,
    }


def _slot_index(role: str) -> int:
    m = _SLOT_RE.match(str(role or "slot-1"))
    return max(0, min(5, int(m.group(1)) - 1)) if m else 0


def _role_colors(role: str, tokens: dict[str, Any], use_css_vars: bool) -> dict[str, str]:
    idx = _slot_index(role)
    if use_css_vars:
        k = idx + 1
        return {
            "solid": f"var(--c{k}-solid)",
            "tint": f"var(--c{k}-tint)",
            "soft": f"var(--c{k}-soft)",
            "ink": f"var(--c{k}-ink)",
        }
    slots = tokens.get("slots") or []
    return slots[idx % len(slots)] if slots else {"solid": "#1D4E89", "tint": "#DBEAFE", "soft": "#EFF6FF", "ink": "#1E3A8A"}


def _port_coords(node: dict[str, Any], port: str) -> tuple[float, float]:
    x, y, w, h = node["x"], node["y"], node["w"], node["h"]
    if port == "top":
        return x + w / 2.0, y
    if port == "bottom":
        return x + w / 2.0, y + h
    if port == "left":
        return x, y + h / 2.0
    return x + w, y + h / 2.0


def _edge_path(edge: dict[str, Any], node_map: dict[str, dict[str, Any]]) -> tuple[str, tuple[float, float]]:
    a = node_map.get(edge["from"])
    b = node_map.get(edge["to"])
    if not a or not b:
        return "", (0.0, 0.0)
    x1, y1 = _port_coords(a, edge.get("fromPort") or "right")
    x2, y2 = _port_coords(b, edge.get("toPort") or "left")
    kind = edge.get("kind") or "ortho"
    off = float(edge.get("offset") or 0.0)
    if kind == "straight":
        return f"M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}", ((x1 + x2) / 2.0, (y1 + y2) / 2.0)
    if kind == "curve":
        mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        horiz = edge.get("fromPort") in ("left", "right")
        if horiz:
            c1x, c1y = mx + off, y1
            c2x, c2y = mx + off, y2
        else:
            c1x, c1y = x1, my + off
            c2x, c2y = x2, my + off
        return f"M{x1:.1f},{y1:.1f} C{c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {x2:.1f},{y2:.1f}", (mx + off * 0.4, my)
    # Orthogonal elbow routing
    fp = edge.get("fromPort") or "right"
    tp = edge.get("toPort") or "left"
    if fp in ("left", "right") and tp in ("left", "right"):
        mx = (x1 + x2) / 2.0 + off
        return f"M{x1:.1f},{y1:.1f} L{mx:.1f},{y1:.1f} L{mx:.1f},{y2:.1f} L{x2:.1f},{y2:.1f}", (mx, (y1 + y2) / 2.0)
    if fp in ("top", "bottom") and tp in ("top", "bottom"):
        my = (y1 + y2) / 2.0 + off
        return f"M{x1:.1f},{y1:.1f} L{x1:.1f},{my:.1f} L{x2:.1f},{my:.1f} L{x2:.1f},{y2:.1f}", ((x1 + x2) / 2.0, my)
    if fp in ("left", "right"):
        return f"M{x1:.1f},{y1:.1f} L{x2:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}", (x2, y1)
    return f"M{x1:.1f},{y1:.1f} L{x1:.1f},{y2:.1f} L{x2:.1f},{y2:.1f}", (x1, y2)


def _font_stack(family_key: str) -> str:
    if family_key == "serif":
        return "'Roboto Serif', 'Songti SC', 'SimSun', Georgia, serif"
    if family_key == "mono":
        return "'JetBrains Mono', 'Cascadia Mono', Consolas, monospace"
    return "'Lexend', 'Microsoft YaHei', 'PingFang SC', sans-serif"


def render_scene_to_svg(
    scene: dict[str, Any],
    *,
    palette_id: str = "qinglan",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str = "parula",
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    use_css_vars: bool = True,
    tokens: dict[str, Any] | None = None,
    marker_prefix: str = "nm",
    width_mm: float | None = None,
) -> str:
    """Render a DiagramScene v1 dictionary into a crisp vector SVG string."""
    sc = normalize_scene(scene)
    tok = tokens or derive_palette_tokens(
        palette_id,
        cmap_id=cmap_id,
        custom_colors=custom_colors,
        custom_stops=custom_cmap_stops,
        alpha_pct=alpha_pct,
        config_dir=config_dir,
    )
    w, h = sc["canvas"]["w"], sc["canvas"]["h"]
    eff_w_mm = float(width_mm or sc["canvas"].get("paper_width_mm") or 160.0)
    pt_per_px = (eff_w_mm * 72.0 / 25.4) / max(1.0, float(w))
    min_px = 8.4 / max(0.1, pt_per_px)
    group_fs = round(max(13.5, min_px), 1)
    edge_fs = round(max(12.5, min_px), 1)
    wire = "var(--wire-stroke, #475569)" if use_css_vars else tok["neutral"]["wireStroke"]
    ink_primary = "var(--ink-primary, #111827)" if use_css_vars else tok["neutral"]["inkPrimary"]
    ink_muted = "var(--ink-muted, #64748B)" if use_css_vars else tok["neutral"]["inkMuted"]
    canvas_bg = "var(--canvas-bg, #FFFFFF)" if use_css_vars else sc["canvas"]["bg"]
    arr_end = f"{marker_prefix}_arr_end"
    arr_start = f"{marker_prefix}_arr_start"

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" height="100%" preserveAspectRatio="xMidYMid meet">',
        "<defs>",
        f'<marker id="{arr_end}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
        f'<path d="M1,1.5 L8.8,5 L1,8.5 z" fill="{wire}"/></marker>',
        f'<marker id="{arr_start}" viewBox="0 0 10 10" refX="1.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">',
        f'<path d="M9,1.5 L1.2,5 L9,8.5 z" fill="{wire}"/></marker>',
        "</defs>",
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="{canvas_bg}" rx="6"/>',
    ]

    # Groups layer
    for g in sc["groups"]:
        if g.get("hidden"):
            continue
        rc = _role_colors(g["role"], tok, use_css_vars)
        fill = g["fill"] or rc["soft"]
        stroke = g["stroke"] or rc["solid"]
        dash_attr = ' stroke-dasharray="6 4"' if g.get("dashed", True) else ""
        parts.append(
            f'<g data-group="{html.escape(g["id"])}">'
            f'<rect x="{g["x"]:.1f}" y="{g["y"]:.1f}" width="{g["w"]:.1f}" height="{g["h"]:.1f}" rx="10" '
            f'fill="{fill}" stroke="{stroke}" stroke-opacity="0.55" stroke-width="1.35"{dash_attr}/>'
        )
        if g.get("label"):
            parts.append(
                f'<text x="{g["x"] + 12:.1f}" y="{g["y"] + group_fs + 7:.1f}" font-size="{group_fs:.1f}" font-weight="700" '
                f'fill="{rc["ink"]}" font-family="{_font_stack("sans")}">{html.escape(g["label"])}</text>'
            )
        parts.append("</g>")

    node_map = {n["id"]: n for n in sc["nodes"] if not n.get("hidden")}

    # Edges layer
    for e in sc["edges"]:
        if e.get("hidden"):
            continue
        d, (mx, my) = _edge_path(e, node_map)
        if not d:
            continue
        stroke = e["color"] or wire
        dash_attr = ' stroke-dasharray="5 4"' if e.get("dashed") else ""
        m_end = f' marker-end="url(#{arr_end})"' if e.get("arrow") in ("end", "both") else ""
        m_start = f' marker-start="url(#{arr_start})"' if e.get("arrow") == "both" else ""
        parts.append(
            f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{e["sw"]:.2f}" '
            f'stroke-linecap="round" stroke-linejoin="round"{dash_attr}{m_start}{m_end}/>'
        )
        if e.get("label"):
            lbl = html.escape(e["label"])
            pill_h = max(20.0, edge_fs + 7.0)
            pill_w = max(36.0, min(168.0, len(e["label"]) * (edge_fs * 0.88) + 16.0))
            parts.append(
                f'<rect x="{mx - pill_w / 2:.1f}" y="{my - pill_h / 2:.1f}" width="{pill_w:.1f}" height="{pill_h:.1f}" rx="{pill_h / 2:.1f}" '
                f'fill="{canvas_bg}" stroke="{stroke}" stroke-opacity="0.35" stroke-width="0.9"/>'
                f'<text x="{mx:.1f}" y="{my + edge_fs * 0.34:.1f}" text-anchor="middle" font-size="{edge_fs:.1f}" font-weight="600" '
                f'fill="{ink_muted}" font-family="{_font_stack("sans")}">{lbl}</text>'
            )

    # Nodes layer
    for n in sc["nodes"]:
        if n.get("hidden"):
            continue
        st = n["style"]
        rc = _role_colors(n["role"], tok, use_css_vars)
        x, y, nw, nh = n["x"], n["y"], n["w"], n["h"]
        cx, cy = x + nw / 2.0, y + nh / 2.0
        kind = n["kind"]
        emph = bool(st.get("emphasized", False))
        fill = st["fill"] or (rc["solid"] if (emph or kind == "pill") else ("#FFFFFF" if kind == "card" else (rc["soft"] if kind == "math" else rc["tint"])))
        stroke = st["stroke"] or rc["solid"]
        txt_col = st["textColor"] or ("#FFFFFF" if (emph or kind == "pill") else (ink_primary if kind == "title" else rc["ink"]))
        opacity_attr = f' opacity="{st["alpha"] / 100.0:.2f}"' if st["alpha"] < 99.5 else ""
        rot = float(n.get("rotate") or 0.0)
        tf_attr = f' transform="rotate({rot:.1f} {cx:.1f} {cy:.1f})"' if abs(rot) > 0.1 else ""
        dash_attr = ' stroke-dasharray="5 3"' if st.get("dash") else ""
        ff = _font_stack(st["fontFamily"])
        fw = "700" if st.get("bold", True) else "400"
        fs = "italic" if st.get("italic") else "normal"
        td = "underline" if st.get("underline") else "none"
        fsize = max(round(min_px + 0.8, 1), st["fontSize"])

        parts.append(f'<g data-node="{html.escape(n["id"])}"{opacity_attr}{tf_attr}>')
        if kind == "rule":
            parts.append(
                f'<line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + nw:.1f}" y2="{cy:.1f}" '
                f'stroke="{stroke}" stroke-width="{max(1.2, st["sw"]):.2f}"{dash_attr}/>'
            )
        elif kind == "title":
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + fsize * 0.35:.1f}" text-anchor="middle" font-size="{fsize:.1f}" '
                f'font-weight="{fw}" font-style="{fs}" text-decoration="{td}" fill="{txt_col}" font-family="{ff}">'
                f'{html.escape(n["label"])}</text>'
            )
        elif kind == "diamond":
            pts = f"{cx:.1f},{y:.1f} {x + nw:.1f},{cy:.1f} {cx:.1f},{y + nh:.1f} {x:.1f},{cy:.1f}"
            parts.append(
                f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{st["sw"]:.2f}"{dash_attr}/>'
            )
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + 4:.1f}" text-anchor="middle" font-size="{fsize:.1f}" '
                f'font-weight="{fw}" font-style="{fs}" fill="{txt_col}" font-family="{ff}">{html.escape(n["label"])}</text>'
            )
        else:
            rx = nh / 2.0 if kind == "pill" else min(st["r"], nh / 2.0)
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{nw:.1f}" height="{nh:.1f}" rx="{rx:.1f}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{st["sw"]:.2f}"{dash_attr}/>'
            )
            if kind == "card":
                bar_r = min(rx, 5.0)
                parts.append(
                    f'<path d="M{x + bar_r:.1f},{y:.1f} H{x + nw - bar_r:.1f} '
                    f'Q{x + nw:.1f},{y:.1f} {x + nw:.1f},{y + bar_r:.1f} V{y + 5.5:.1f} '
                    f'H{x:.1f} V{y + bar_r:.1f} Q{x:.1f},{y:.1f} {x + bar_r:.1f},{y:.1f} Z" fill="{stroke}"/>'
                )

            icon_svg = _icon_inner_svg(n.get("icon") or "")
            has_icon = bool(icon_svg)
            if has_icon:
                ix = x + (12.0 if kind == "card" else 10.0)
                iy = y + (nh - 16.0) / 2.0
                parts.append(
                    f'<g transform="translate({ix:.1f},{iy:.1f}) scale(0.67)" fill="none" stroke="{txt_col}" '
                    f'stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">{icon_svg}</g>'
                )

            align = st.get("align") or "center"
            if align == "left":
                tx = x + (34.0 if has_icon else 12.0)
                anchor = "start"
            elif align == "right":
                tx = x + nw - 12.0
                anchor = "end"
            else:
                tx = cx + (8.0 if has_icon else 0.0)
                anchor = "middle"

            has_sub = bool(n.get("secondary") or n.get("formula"))
            sub_fs = max(round(min_px, 1), round(fsize - 2.0, 1))
            y_shift = 2.0 if kind == "card" else 0.0
            main_y = cy + y_shift - (sub_fs * 0.48 if has_sub else -fsize * 0.34)
            parts.append(
                f'<text x="{tx:.1f}" y="{main_y:.1f}" text-anchor="{anchor}" font-size="{fsize:.1f}" '
                f'font-weight="{fw}" font-style="{fs}" text-decoration="{td}" fill="{txt_col}" font-family="{ff}">'
                f'{html.escape(n["label"])}</text>'
            )
            sub_txt = n.get("formula") or n.get("secondary") or ""
            if sub_txt:
                sub_col = "#E2E8F0" if (emph or kind == "pill") else ink_muted
                sub_ff = _font_stack("serif" if n.get("formula") else "sans")
                parts.append(
                    f'<text x="{tx:.1f}" y="{cy + y_shift + sub_fs * 0.92:.1f}" text-anchor="{anchor}" font-size="{sub_fs:.1f}" '
                    f'font-style="{"italic" if n.get("formula") else "normal"}" fill="{sub_col}" font-family="{sub_ff}">'
                    f'{html.escape(sub_txt)}</text>'
                )
        parts.append("</g>")

    parts.append("</svg>")
    return "".join(parts)


def render_scene_to_html(
    scene: dict[str, Any],
    *,
    title: str = "Academic Diagram",
    width_mm: float | None = None,
    palette_id: str = "qinglan",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str = "parula",
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
) -> tuple[str, float, float]:
    """Build a standalone print-ready HTML document for a DiagramScene v1 diagram."""
    sc = normalize_scene(scene)
    w_px = sc["canvas"]["w"]
    h_px = sc["canvas"]["h"]
    eff_w = float(width_mm or sc["canvas"]["paper_width_mm"] or 160.0)
    eff_h = round(eff_w * (h_px / max(1.0, float(w_px))), 2)
    tokens = derive_palette_tokens(
        palette_id,
        cmap_id=cmap_id,
        custom_colors=custom_colors,
        custom_stops=custom_cmap_stops,
        alpha_pct=alpha_pct,
        config_dir=config_dir,
    )
    svg = render_scene_to_svg(sc, tokens=tokens, use_css_vars=True, width_mm=eff_w)
    css_block = css_vars_block(tokens, selector=":root, body")
    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)}</title>
<style>
@page {{ size: {eff_w:.1f}mm {eff_h:.1f}mm; margin: 0; }}
{css_block}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; width: {eff_w:.1f}mm; height: {eff_h:.1f}mm; background: var(--canvas-bg, #ffffff); overflow: hidden; }}
.scene-stage {{ width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }}
.scene-stage svg {{ width: 100%; height: 100%; display: block; }}
</style>
</head>
<body data-palette="{html.escape(palette_id)}">
<div class="scene-stage">{svg}</div>
</body>
</html>
"""
    return html_doc, eff_w, eff_h


def export_scene_to_pdf(
    scene: dict[str, Any],
    out_pdf: Path,
    *,
    title: str = "Academic Diagram",
    width_mm: float | None = None,
    palette_id: str = "qinglan",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str = "parula",
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    save_scene_path: Path | None = None,
    save_html_path: Path | None = None,
    dpi: int = 200,
) -> HtmlExportResult:
    """Render a DiagramScene v1 to HTML, twin .scene.json, vector PDF, and raster PNG."""
    sc = normalize_scene(scene)
    html_doc, eff_w, eff_h = render_scene_to_html(
        sc,
        title=title,
        width_mm=width_mm,
        palette_id=palette_id,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        config_dir=config_dir,
    )
    out_pdf = out_pdf.resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_target = (save_html_path or out_pdf.with_suffix(".html")).resolve()
    html_target.write_text(html_doc, encoding="utf-8")
    scene_target = (save_scene_path or out_pdf.with_suffix(".scene.json")).resolve()
    scene_target.write_text(json.dumps(sc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return export_html_to_pdf(
        html_target,
        out_pdf,
        width_mm=eff_w,
        height_mm=eff_h,
        palette=palette_id,
        custom_colors=list(custom_colors) if custom_colors else None,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=list(custom_cmap_stops) if custom_cmap_stops else None,
        config_dir=config_dir,
        dpi=dpi,
    )


def extract_scene_from_html(html_text: str, *, fallback_title: str = "流程图") -> dict[str, Any]:
    """Extract an editable DiagramScene v1 structure from a plain HTML flowchart document."""
    # Extract clean text snippets from semantic elements (data-slot, h1-h4, .card, .box, .pill, .node, .step).
    text_items: list[tuple[str, str]] = []
    block_re = re.compile(
        r"<(?P<tag>div|section|article|li|span|h1|h2|h3|h4)\b(?P<attrs>[^>]*)>(?P<body>.*?)</(?P=tag)>",
        re.IGNORECASE | re.DOTALL,
    )
    for m in block_re.finditer(html_text or ""):
        attrs = m.group("attrs") or ""
        if not any(
            k in attrs.lower()
            for k in ("data-slot", "node", "card", "box", "pill", "step", "stage", "panel", "title", "heading")
        ):
            continue
        inner = re.sub(r"<[^>]+>", " ", m.group("body") or "")
        inner = html.unescape(re.sub(r"\s+", " ", inner)).strip()
        if 2 <= len(inner) <= 80:
            kind = "pill" if "pill" in attrs.lower() else ("title" if "title" in attrs.lower() or m.group("tag").lower() in ("h1", "h2") else "card")
            if all(existing != inner for _, existing in text_items):
                text_items.append((kind, inner))
        if len(text_items) >= 12:
            break

    if not text_items:
        stripped = re.sub(r"<(script|style)\b.*?</\1>", " ", html_text or "", flags=re.IGNORECASE | re.DOTALL)
        stripped = html.unescape(re.sub(r"<[^>]+>", "\n", stripped))
        for line in stripped.splitlines():
            clean = re.sub(r"\s+", " ", line).strip()
            if 2 <= len(clean) <= 60 and not clean.startswith(("@", "{", "}", ".", "#")):
                text_items.append(("card", clean))
            if len(text_items) >= 8:
                break

    if not text_items:
        text_items = [
            ("pill", fallback_title),
            ("card", "输入数据与约束条件"),
            ("card", "核心模型求解模块"),
            ("card", "验证评估与结果输出"),
        ]

    cols = min(4, max(2, math.ceil(math.sqrt(len(text_items)))))
    rows = math.ceil(len(text_items) / cols)
    nw, nh = 160.0, 58.0
    gx, gy = 34.0, 42.0
    canvas_w = max(720, int(cols * (nw + gx) + 80))
    canvas_h = max(360, int(rows * (nh + gy) + 120))
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    for idx, (kind, label) in enumerate(text_items):
        r, c = divmod(idx, cols)
        x = 48.0 + c * (nw + gx)
        y = 58.0 + r * (nh + gy)
        role = f"slot-{(idx % 5) + 1}"
        nodes.append(
            {
                "id": f"n{idx + 1}",
                "kind": "card" if kind == "title" else kind,
                "x": x,
                "y": y,
                "w": nw,
                "h": nh,
                "label": label[:36],
                "secondary": label[36:72] if len(label) > 36 else "",
                "role": role,
                "style": {"fontSize": 12, "bold": True, "r": 10},
            }
        )
        if idx > 0:
            prev_r = (idx - 1) // cols
            edges.append(
                {
                    "id": f"e{idx}",
                    "from": f"n{idx}",
                    "to": f"n{idx + 1}",
                    "fromPort": "right" if r == prev_r else "bottom",
                    "toPort": "left" if r == prev_r else "top",
                    "kind": "ortho",
                    "arrow": "end",
                    "sw": 1.6,
                }
            )
    return normalize_scene(
        {
            "canvas": {"w": canvas_w, "h": canvas_h, "paper_width_mm": 160.0, "bg": "#FFFFFF"},
            "groups": [
                {
                    "id": "g1",
                    "label": fallback_title,
                    "x": 24,
                    "y": 24,
                    "w": canvas_w - 48,
                    "h": canvas_h - 48,
                    "role": "slot-1",
                    "dashed": True,
                }
            ],
            "nodes": nodes,
            "edges": edges,
        }
    )
