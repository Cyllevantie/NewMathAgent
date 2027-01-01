"""Editable vector SVG color parameterization, HTML SVG normalizer, PDF-to-SVG extraction, and Chromium vector export."""

from __future__ import annotations

import html as html_lib
import math
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

from core.figures.html_export import HtmlExportResult, export_html_to_pdf
from core.figures.palette_engine import (
    derive_role_slot,
    hex_to_rgb,
    mix_hex,
    normalize_hex,
    order_colors_for_diagram,
    relative_luminance,
    rgb_to_hex,
)
from lib.visualization.quality import encode_pdf_figure_metadata, read_pdf_figure_metadata

_NEUTRAL_HEXES = frozenset({
    "#000000", "#111827", "#0F172A", "#1E293B", "#334155", "#475569",
    "#64748B", "#94A3B8", "#CBD5E1", "#E2E8F0", "#F1F5F9", "#F8FAFC",
    "#FFFFFF", "#F9FAFB", "#F3F4F6", "#E5E7EB", "#D1D5DB", "#9CA3AF",
    "#6B7280", "#4B5563", "#374151", "#1F2937", "#18181B", "#27272A",
    "#3F3F46", "#52525B", "#71717A", "#A1A1AA", "#D4D4D8", "#E4E4E7",
    "#F4F4F5", "#FAFAFA", "#F5F5F5", "#EEEEEE", "#DDDDDD", "#CCCCCC",
    "#BBBBBB", "#AAAAAA", "#999999", "#888888", "#777777", "#666666",
    "#555555", "#444444", "#333333", "#222222", "#111111", "#262626",
})

_HEX_COLOR_RE = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_RGB_FUNC_RE = re.compile(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", re.IGNORECASE)
_SVG_ATTR_COLOR_RE = re.compile(
    r"""(\b(?:fill|stroke|stop-color|color)\s*=\s*["'])([^"']*)(["'])""",
    re.IGNORECASE,
)
_CSS_PROP_COLOR_RE = re.compile(
    r"""(\b(?:fill|stroke|stop-color|color|background-color|border-color)\s*:\s*)([^;"'<>}]+)""",
    re.IGNORECASE,
)
_SVG_BLOCK_RE = re.compile(r"<svg\b[\s\S]*?</svg>", re.IGNORECASE)


def _expand_hex(raw: str) -> str:
    s = raw.strip()
    if not s.startswith("#"):
        return ""
    h = s[1:]
    if len(h) == 3 and all(c in "0123456789abcdefABCDEF" for c in h):
        return f"#{h[0]*2}{h[1]*2}{h[2]*2}".upper()
    if len(h) == 6 and all(c in "0123456789abcdefABCDEF" for c in h):
        return f"#{h}".upper()
    return ""


def _parse_single_color(value: str) -> str:
    v = str(value or "").strip()
    if not v or "var(" in v or "url(" in v or v.lower() in ("none", "transparent", "currentcolor", "inherit"):
        return ""
    if v.startswith("#"):
        return _expand_hex(v)
    m = _RGB_FUNC_RE.fullmatch(v)
    if m:
        return rgb_to_hex(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return ""


def is_neutral_hex(hex_color: str) -> bool:
    """Return True for pure whites, blacks, slate grays, and neutral inks that should not be recolored."""
    h = _expand_hex(hex_color)
    if not h:
        return True
    if h in _NEUTRAL_HEXES:
        return True
    r, g, b = hex_to_rgb(h)
    hi = max(r, g, b)
    lo = min(r, g, b)
    span = hi - lo
    if span <= 22:
        return True
    if lo >= 238 and span <= 32:
        return True
    if hi <= 52 and span <= 28:
        return True
    return False


def _rgb_dist(a: str, b: str) -> float:
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return math.sqrt((ra - rb) ** 2 + (ga - gb) ** 2 + (ba - bb) ** 2)


def _sample_stops(stops: Sequence[str], n: int = 64) -> list[str]:
    clean = [normalize_hex(c) for c in stops if str(c).strip()]
    if len(clean) < 2:
        return []
    out: list[str] = []
    segs = len(clean) - 1
    for i in range(n):
        t = i / max(1, n - 1)
        pos = t * segs
        idx = min(segs - 1, int(math.floor(pos)))
        frac = pos - idx
        out.append(mix_hex(clean[idx], clean[idx + 1], frac))
    return out


def _collect_chromatic_counts(svg_text: str) -> Counter[str]:
    counts: Counter[str] = Counter()
    for m in _SVG_ATTR_COLOR_RE.finditer(svg_text):
        h = _parse_single_color(m.group(2))
        if h and not is_neutral_hex(h):
            counts[h] += 1
    for m in _CSS_PROP_COLOR_RE.finditer(svg_text):
        val = m.group(2).strip()
        if "var(" in val or "url(" in val:
            continue
        token = val.split()[0].strip() if val else ""
        h = _parse_single_color(token)
        if h and not is_neutral_hex(h):
            counts[h] += 1
    return counts


def parameterize_svg_palette(
    svg_text: str,
    palette_colors: Sequence[str] | None = None,
    cmap_stops: Sequence[str] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Bind chromatic hex/rgb fills & strokes in an SVG to live CSS vars (--c1..--c6 / --cmap-s*) with original fallbacks."""
    if not svg_text or "<svg" not in svg_text.lower():
        return svg_text, {"scope": "none", "discrete_count": 0, "cmap_count": 0, "color_map": {}}

    counts = _collect_chromatic_counts(svg_text)
    if not counts:
        has_disc = bool(re.search(r"var\(--c[1-6]\b", svg_text))
        has_cm = bool(re.search(r"var\(--cmap-", svg_text))
        scope = "both" if (has_disc and has_cm) else ("cmap" if has_cm else ("live" if has_disc else "none"))
        return svg_text, {"scope": scope, "discrete_count": 0, "cmap_count": 0, "color_map": {}}

    pal_clean = [normalize_hex(c) for c in (palette_colors or ()) if str(c).strip()][:6]
    slot_refs: list[tuple[str, str]] = []
    for idx, base_hex in enumerate(pal_clean, start=1):
        role = derive_role_slot(base_hex)
        slot_refs.append((f"--c{idx}", role["solid"]))
        slot_refs.append((f"--c{idx}-tint", role["tint"]))
        slot_refs.append((f"--c{idx}-soft", role["soft"]))
        slot_refs.append((f"--c{idx}-light", mix_hex(role["solid"], "#FFFFFF", 0.62)))
        slot_refs.append((f"--c{idx}-mid", mix_hex(role["solid"], "#FFFFFF", 0.34)))
        slot_refs.append((f"--c{idx}-dark", mix_hex(role["solid"], "#0F172A", 0.28)))
        slot_refs.append((f"--c{idx}-ink", role["ink"]))

    cmap_ramp = _sample_stops(cmap_stops or (), 64) if cmap_stops else []
    ordered_hexes = [h for h, _ in counts.most_common()]

    # Detect continuous colormap bands when many distinct chromatic shades track the active colormap
    color_map: dict[str, str] = {}
    cmap_mapped = 0
    discrete_mapped = 0

    if cmap_ramp and len(ordered_hexes) >= 10:
        cmap_candidates: dict[str, tuple[int, float]] = {}
        for h in ordered_hexes:
            best_i = 0
            best_d = 999.0
            for idx, ref_h in enumerate(cmap_ramp):
                d = _rgb_dist(h, ref_h)
                if d < best_d:
                    best_d = d
                    best_i = idx
            if best_d <= 52.0:
                cmap_candidates[h] = (best_i, best_d)
        if len(cmap_candidates) >= 8:
            for h, (best_i, _) in cmap_candidates.items():
                color_map[h] = f"var(--cmap-s{best_i}, {h})"
                cmap_mapped += 1

    # Match remaining chromatic colors against active discrete palette slots first
    unmatched: list[str] = []
    for h in ordered_hexes:
        if h in color_map:
            continue
        best_var = ""
        best_d = 999.0
        for var_name, ref_h in slot_refs:
            d = _rgb_dist(h, ref_h)
            if d < best_d:
                best_d = d
                best_var = var_name
        if best_var and best_d <= 54.0:
            color_map[h] = f"var({best_var}, {h})"
            discrete_mapped += 1
        else:
            unmatched.append(h)

    # Cluster any leftover chromatic colors by RGB similarity into slots 1..6 (preserving light/dark tone suffix)
    clusters: list[tuple[str, int]] = []  # (representative_hex, slot_idx_1_based)
    used_slots = {
        int(m.group(1))
        for expr in color_map.values()
        for m in [re.search(r"--c([1-6])\b", expr)]
        if m
    }
    free_slots = [s for s in range(1, 7) if s not in used_slots] or list(range(1, 7))
    slot_cursor = 0

    for h in unmatched:
        assigned_slot: int | None = None
        for rep_hex, s_idx in clusters:
            if _rgb_dist(h, rep_hex) <= 58.0:
                assigned_slot = s_idx
                break
        if assigned_slot is None:
            assigned_slot = free_slots[slot_cursor % len(free_slots)]
            slot_cursor += 1
            clusters.append((h, assigned_slot))
        lum = relative_luminance(h)
        if lum >= 0.80:
            suffix = "-soft"
        elif lum >= 0.62:
            suffix = "-tint"
        elif lum <= 0.11:
            suffix = "-ink"
        else:
            suffix = ""
        color_map[h] = f"var(--c{assigned_slot}{suffix}, {h})"
        discrete_mapped += 1

    def _replace_attr(match: re.Match[str]) -> str:
        prefix, val, quote = match.group(1), match.group(2), match.group(3)
        h = _parse_single_color(val)
        if h and h in color_map:
            return f"{prefix}{color_map[h]}{quote}"
        return match.group(0)

    def _replace_css(match: re.Match[str]) -> str:
        prefix, val = match.group(1), match.group(2)
        if "var(" in val or "url(" in val:
            return match.group(0)
        stripped = val.strip()
        parts = stripped.split(None, 1)
        if not parts:
            return match.group(0)
        h = _parse_single_color(parts[0])
        if h and h in color_map:
            tail = f" {parts[1]}" if len(parts) > 1 else ""
            return f"{prefix}{color_map[h]}{tail}"
        return match.group(0)

    updated = _SVG_ATTR_COLOR_RE.sub(_replace_attr, svg_text)
    updated = _CSS_PROP_COLOR_RE.sub(_replace_css, updated)

    has_disc = discrete_mapped > 0 or bool(re.search(r"var\(--c[1-6]\b", updated))
    has_cm = cmap_mapped > 0 or bool(re.search(r"var\(--cmap-", updated))
    scope = "both" if (has_disc and has_cm) else ("cmap" if has_cm else ("live" if has_disc else "none"))
    return updated, {
        "scope": scope,
        "discrete_count": discrete_mapped,
        "cmap_count": cmap_mapped,
        "color_map": color_map,
    }


def normalize_html_hardcoded_svg_colors(
    html_text: str,
    palette_colors: Sequence[str] | None = None,
    cmap_stops: Sequence[str] | None = None,
    *,
    diagram_role_order: bool = True,
) -> str:
    """Replace hardcoded chromatic hex colors inside inline <svg> blocks in an HTML figure with live palette CSS vars."""
    if not html_text or "<svg" not in html_text.lower():
        return html_text

    eff_palette = (
        order_colors_for_diagram(palette_colors)
        if (diagram_role_order and palette_colors)
        else palette_colors
    )

    def _rewrite_svg(match: re.Match[str]) -> str:
        block = match.group(0)
        updated, _ = parameterize_svg_palette(block, palette_colors=eff_palette, cmap_stops=cmap_stops)
        return updated

    return _SVG_BLOCK_RE.sub(_rewrite_svg, html_text)


_BROKEN_TEX_FONT_RE = re.compile(
    r'font-family\s*=\s*["\'][^"\']*(?:Computer\s*Modern|CMMI|CMSY|CMEX|CMR\d|LMMath|LMRoman|TeXGyre|Fandol)[^"\']*["\']',
    re.IGNORECASE,
)
_TEXT_TOFU_RE = re.compile(r"<text\b[^>]*>.*?(?:&#xfffd;|\ufffd)", re.IGNORECASE | re.DOTALL)


def svg_has_garbled_fonts(svg_text: str) -> bool:
    """Detect PyMuPDF text_as_path=False SVGs with unembedded TeX math fonts or replacement-char tofu."""
    if not svg_text or "<text" not in svg_text.lower():
        return False
    return bool(_TEXT_TOFU_RE.search(svg_text) or _BROKEN_TEX_FONT_RE.search(svg_text))


def _sanitize_path_svg(svg_text: str) -> str:
    return svg_text.replace(' data-text="&#xfffd;"', "").replace(' data-text="\ufffd"', "")


def extract_editable_svg_from_pdf(pdf_path: Path) -> str:
    """Extract a clean vector SVG from a single-page PDF, auto-outlining glyphs when TeX math fonts would garble."""
    if not pdf_path.is_file():
        return ""
    try:
        import pymupdf

        with pymupdf.open(str(pdf_path)) as doc:
            if len(doc) == 0:
                return ""
            page = doc[0]
            svg_txt = str(page.get_svg_image(text_as_path=False) or "")
            if not svg_txt or svg_has_garbled_fonts(svg_txt):
                outlined = str(page.get_svg_image(text_as_path=True) or "")
                if outlined:
                    return _sanitize_path_svg(outlined)
            return svg_txt
    except Exception:
        return ""


def parse_svg_pixel_dimensions(svg_text: str, default_w: int = 900, default_h: int = 560) -> tuple[int, int]:
    """Read intrinsic pixel width and height from root <svg> viewBox or width/height attributes."""
    if not svg_text:
        return default_w, default_h
    m_vb = re.search(r"""<svg\b[^>]*\bviewBox\s*=\s*["']\s*[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)\s*["']""", svg_text, re.IGNORECASE)
    if m_vb:
        w = max(120, int(round(float(m_vb.group(1)))))
        h = max(80, int(round(float(m_vb.group(2)))))
        return w, h
    m_w = re.search(r"""<svg\b[^>]*\bwidth\s*=\s*["']([\d.]+)(pt|px|mm|in)?["']""", svg_text, re.IGNORECASE)
    m_h = re.search(r"""<svg\b[^>]*\bheight\s*=\s*["']([\d.]+)(pt|px|mm|in)?["']""", svg_text, re.IGNORECASE)
    if m_w and m_h:
        def _to_px(v: float, unit: str | None) -> int:
            u = (unit or "px").lower()
            if u == "pt":
                return max(80, int(round(v * 96.0 / 72.0)))
            if u == "mm":
                return max(80, int(round(v * 96.0 / 25.4)))
            if u == "in":
                return max(80, int(round(v * 96.0)))
            return max(80, int(round(v)))

        return _to_px(float(m_w.group(1)), m_w.group(2)), _to_px(float(m_h.group(1)), m_h.group(2))
    return default_w, default_h


def _render_annotations_overlay_html(annotations: Sequence[dict[str, Any]] | None, art_w: int, art_h: int) -> str:
    if not annotations:
        return ""
    blocks: list[str] = []
    for ov in annotations:
        if not isinstance(ov, dict):
            continue
        kind = str(ov.get("kind") or "badge")
        x = float(ov.get("x") or 0)
        y = float(ov.get("y") or 0)
        w = float(ov.get("w") or 180)
        h = float(ov.get("h") or 46)
        col = html_lib.escape(str(ov.get("color") or "var(--c1, #1D4E89)"))
        bg = html_lib.escape(str(ov.get("bg") or "#FFFFFF"))
        fs = float(ov.get("fontSize") or 12)
        txt = html_lib.escape(str(ov.get("text") or ""))
        if kind == "highlight":
            blocks.append(
                f'<div style="position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px;'
                f'border:2px dashed {col};background:{bg};border-radius:8px;display:flex;align-items:flex-start;'
                f'justify-content:flex-end;padding:4px 7px;box-sizing:border-box;">'
                f'<span style="font-size:{fs:.1f}px;font-weight:700;color:{col};background:#FFFFFF;padding:1px 6px;border-radius:4px;">{txt}</span></div>'
            )
        elif kind in ("bracket", "star"):
            blocks.append(
                f'<div style="position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px;'
                f'display:flex;flex-direction:column;align-items:center;box-sizing:border-box;">'
                f'<span style="font-size:{fs:.1f}px;font-weight:700;color:{col};">{txt}</span>'
                f'<div style="width:100%;flex:1;border-top:2px solid {col};border-left:2px solid {col};border-right:2px solid {col};margin-top:2px;"></div></div>'
            )
        else:
            blocks.append(
                f'<div style="position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;min-height:{h:.1f}px;'
                f'background:{bg};border:1.6px solid {col};color:{col};border-radius:8px;padding:6px 10px;'
                f'font-size:{fs:.1f}px;font-weight:700;display:flex;align-items:center;justify-content:center;'
                f'text-align:center;box-sizing:border-box;">{txt}</div>'
            )
    if not blocks:
        return ""
    return f'<div style="position:absolute;inset:0;width:{art_w}px;height:{art_h}px;pointer-events:none;">{"".join(blocks)}</div>'


def export_svg_to_pdf_and_png(
    svg_text: str,
    out_pdf: Path,
    out_png: Path,
    *,
    width_mm: float = 160.0,
    palette_id: str = "",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    annotations: Sequence[dict[str, Any]] | None = None,
    config_dir: Path | None = None,
    dpi: int = 220,
    diagram_role_order: bool = False,
    stamp_html_subject: bool = False,
) -> HtmlExportResult:
    """Export an editable parameterized SVG (plus optional overlays) into true vector PDF + PNG via headless Chromium."""
    art_w, art_h = parse_svg_pixel_dimensions(svg_text)
    ratio = art_h / max(1.0, float(art_w))
    eff_height_mm = round(max(24.0, min(240.0, float(width_mm) * ratio)), 2)

    prior_meta: dict[str, Any] = {}
    if out_pdf.is_file():
        prior_meta = read_pdf_figure_metadata(out_pdf)
    elif out_pdf.parent.name.startswith(".workbench-"):
        installed_pdf = out_pdf.parent.parent / out_pdf.name
        if installed_pdf.is_file():
            prior_meta = read_pdf_figure_metadata(installed_pdf)
    prior_layout_issues = [str(item) for item in (prior_meta.get("layout_issues") or []) if str(item).strip()]
    eff_palette = str(palette_id or prior_meta.get("palette") or "").strip() or None
    meta_keywords = encode_pdf_figure_metadata(
        placed_width_mm=float(width_mm),
        layout_issues=prior_layout_issues or None,
        palette=eff_palette,
    )

    overlay_html = _render_annotations_overlay_html(annotations, art_w, art_h)
    wrapper_html = (
        "<!doctype html>\n<html lang='zh-CN'><head><meta charset='utf-8'/>\n"
        "<style>\n"
        f"@page {{ size: {width_mm:.2f}mm {eff_height_mm:.2f}mm; margin: 0; }}\n"
        "html, body { margin: 0; padding: 0; width: 100%; height: 100%; background: #FFFFFF; overflow: hidden; }\n"
        f".svg-stage {{ position: relative; width: {width_mm:.2f}mm; height: {eff_height_mm:.2f}mm; }}\n"
        f".svg-stage > svg {{ width: 100% !important; height: 100% !important; display: block; }}\n"
        "</style>\n</head><body>\n"
        f'<div class="svg-stage">{svg_text}'
        + (
            f'<div style="position:absolute;inset:0;transform-origin:top left;'
            f'transform:scale({(width_mm * 96.0 / 25.4) / max(1.0, art_w):.5f});">{overlay_html}</div>'
            if overlay_html
            else ""
        )
        + "</div>\n</body></html>"
    )
    with tempfile.TemporaryDirectory(prefix="nma_svg_exp_") as tmp:
        tmp_html = Path(tmp) / "figure_svg.html"
        tmp_html.write_text(wrapper_html, encoding="utf-8")
        return export_html_to_pdf(
            tmp_html,
            out_pdf,
            width_mm=width_mm,
            height_mm=eff_height_mm,
            palette=palette_id,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            cmap_id=cmap_id,
            custom_cmap_stops=custom_cmap_stops,
            config_dir=config_dir,
            out_png=out_png,
            dpi=dpi,
            preserve_html_height=False,
            run_dom_audit=False,
            diagram_role_order=diagram_role_order,
            stamp_html_subject=stamp_html_subject,
            pdf_keywords=meta_keywords,
        )
