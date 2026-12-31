"""Headless Chromium HTML-to-vector-PDF exporter and 40ms geometric PDF quality checker."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

import pymupdf

from core.contracts.app_paths import AppPaths
from core.runner.runtime_config import load_runtime, manual_executable

_PT_PER_MM = 72.0 / 25.4
_WINDOWS_BROWSERS = (
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)


@dataclass(frozen=True)
class HtmlExportResult:
    """Result of exporting an HTML diagram to vector PDF and PNG preview."""

    ok: bool
    pdf_path: str
    png_path: str
    width_mm: float
    height_mm: float
    min_font_pt: float
    geometry_issues: list[dict[str, Any]] = field(default_factory=list)
    dom_audit: dict[str, Any] = field(default_factory=dict)
    error: str = ""


def find_headless_browser(paths: AppPaths | None = None) -> str | None:
    """Locate Chrome or Edge on PATH or standard Windows install directories."""
    configured = load_runtime(paths).browser
    if configured:
        try:
            return manual_executable("browser", configured)
        except (ValueError, OSError):
            return None
    for name in ("chrome", "chrome.exe", "google-chrome", "msedge", "msedge.exe", "chromium"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in _WINDOWS_BROWSERS:
        if candidate.is_file():
            return str(candidate)
    return None


def _katex_dir() -> Path:
    return Path(__file__).resolve().parent / "html_templates" / "katex"


def has_local_katex() -> bool:
    """Return True when the bundled offline KaTeX CSS/JS/auto-render assets exist."""
    kd = _katex_dir()
    return (kd / "katex.min.css").is_file() and (kd / "katex.min.js").is_file() and (kd / "contrib" / "auto-render.min.js").is_file()


def _fonts_dir() -> Path:
    return Path(__file__).resolve().parent / "html_templates" / "fonts"


def _bundled_font_face_css() -> str:
    """Build offline @font-face CSS rules for bundled publication fonts (Lexend & Roboto Serif)."""
    fdir = _fonts_dir()
    if not fdir.is_dir():
        return ""
    uri = fdir.as_uri().rstrip("/")
    specs = (
        ("Lexend", "Lexend-Regular.ttf", 400, "normal"),
        ("Lexend", "Lexend-SemiBold.ttf", 600, "normal"),
        ("Lexend", "Lexend-Bold.ttf", 700, "normal"),
        ("Roboto Serif", "RobotoSerif-Regular.ttf", 400, "normal"),
        ("Roboto Serif", "RobotoSerif-Italic.ttf", 400, "italic"),
        ("Roboto Serif", "RobotoSerif-SemiBold.ttf", 600, "normal"),
        ("Roboto Serif", "RobotoSerif-Bold.ttf", 700, "normal"),
        ("Roboto Serif", "RobotoSerif-BoldItalic.ttf", 700, "italic"),
    )
    rules: list[str] = []
    for family, fname, weight, style in specs:
        if (fdir / fname).is_file():
            rules.append(
                f"@font-face {{ font-family: '{family}'; src: url('{uri}/{fname}') format('truetype'); "
                f"font-weight: {weight}; font-style: {style}; font-display: block; }}"
            )
    return "\n".join(rules)


def _parse_css_length_to_mm(value: float, unit: str) -> float:
    u = unit.lower().strip()
    if u == "mm":
        return value
    if u == "cm":
        return value * 10.0
    if u == "pt":
        return value * 25.4 / 72.0
    if u == "px":
        return value * 25.4 / 96.0
    if u == "in":
        return value * 25.4
    return value


def _extract_declared_page_height_mm(html_text: str, width_mm: float, fallback_height_mm: float) -> float:
    """Read custom @page height from artist HTML, keeping width fixed and height safely clamped."""
    m = re.search(
        r"@page\s*\{[^}]*?\bsize\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*(mm|cm|pt|px|in)\s+([0-9]+(?:\.[0-9]+)?)\s*(mm|cm|pt|px|in)",
        html_text,
        re.IGNORECASE | re.DOTALL,
    )
    if not m:
        return max(48.0, min(225.0, float(fallback_height_mm)))
    decl_w = _parse_css_length_to_mm(float(m.group(1)), m.group(2))
    decl_h = _parse_css_length_to_mm(float(m.group(3)), m.group(4))
    if decl_w > 10.0 and abs(decl_w - width_mm) > 8.0:
        decl_h = decl_h * (width_mm / decl_w)
    return round(max(48.0, min(225.0, decl_h)), 2)


def _extract_fig_px_dims(html_text: str) -> tuple[float, float] | None:
    """Detect fixed pixel canvas dimensions on .fig when an HTML template omits @page."""
    for m in re.finditer(r"\.fig\s*\{([^}]*)\}", html_text, re.IGNORECASE | re.DOTALL):
        blk = m.group(1)
        wm = re.search(r"\bwidth\s*:\s*([0-9]+(?:\.[0-9]+)?)px", blk, re.IGNORECASE)
        hm = re.search(r"\bheight\s*:\s*([0-9]+(?:\.[0-9]+)?)px", blk, re.IGNORECASE)
        if wm and hm:
            w, h = float(wm.group(1)), float(hm.group(1))
            if 240.0 <= w <= 4000.0 and 120.0 <= h <= 4000.0:
                return w, h
    return None


_LOCAL_IMG_SRC_RE = re.compile(
    r"""(<(?:img|image)\b[^>]*?\b(?:src|xlink:href|href)\s*=\s*["'])([^"']+)(["'])""",
    re.IGNORECASE,
)


def inline_local_images_in_html(html_text: str, base_dir: Path | None) -> str:
    """Embed local relative PNG/JPG/WEBP/SVG images as base64 data URIs so figures remain self-contained."""
    if not html_text or base_dir is None:
        return html_text
    try:
        root = Path(base_dir).resolve()
    except OSError:
        return html_text
    if not root.is_dir():
        return html_text

    def _embed(match: re.Match[str]) -> str:
        prefix, raw_ref, quote = match.group(1), match.group(2).strip(), match.group(3)
        low = raw_ref.lower()
        if (
            not raw_ref
            or low.startswith(("data:", "http://", "https://", "file://", "/api/", "#", "katex/"))
            or ".." in Path(raw_ref).parts
        ):
            return match.group(0)
        cand = (root / raw_ref.lstrip("./")).resolve()
        if root not in cand.parents or not cand.is_file():
            return match.group(0)
        suffix = cand.suffix.lower()
        if suffix not in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"):
            return match.group(0)
        try:
            raw_bytes = cand.read_bytes()
        except OSError:
            return match.group(0)
        if len(raw_bytes) > 10_000_000:
            return match.group(0)
        mime, _ = mimetypes.guess_type(cand.name)
        if suffix == ".svg":
            mime = "image/svg+xml"
        elif not mime:
            mime = "image/png"
        b64 = base64.b64encode(raw_bytes).decode("ascii")
        return f"{prefix}data:{mime};base64,{b64}{quote}"

    return _LOCAL_IMG_SRC_RE.sub(_embed, html_text)


def _inject_page_width_and_palette(
    html_text: str,
    width_mm: float,
    height_mm: float | None,
    palette: str,
    *,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    preserve_html_height: bool = False,
    diagram_role_order: bool = True,
) -> tuple[str, float]:
    from core.figures.color_context import resolve_effective_color_context
    from core.figures.palette_engine import css_vars_block, derive_palette_tokens

    has_declared_page = bool(re.search(r"@page\s*\{", html_text, re.IGNORECASE))
    fig_dims = None if has_declared_page else _extract_fig_px_dims(html_text)
    target_w_px = width_mm * 96.0 / 25.4
    fit_css = ""

    fallback_h = float(height_mm) if height_mm is not None else round(width_mm * 0.67, 2)
    if fig_dims is not None:
        fw, fh = fig_dims
        if preserve_html_height or height_mm is None:
            scale = target_w_px / fw
            eff_height_mm = round(max(32.0, min(225.0, fh * scale * 25.4 / 96.0)), 2)
            dx_px, dy_px = 0.0, 0.0
        else:
            eff_height_mm = float(height_mm)
            target_h_px = eff_height_mm * 96.0 / 25.4
            scale = min(target_w_px / fw, target_h_px / fh)
            dx_px = max(0.0, (target_w_px - fw * scale) / 2.0)
            dy_px = max(0.0, (target_h_px - fh * scale) / 2.0)
        fit_css = (
            f"html, body {{ display: block !important; min-height: 0 !important; min-width: 0 !important; "
            f"margin: 0 !important; padding: 0 !important; width: {width_mm:.2f}mm !important; "
            f"height: {eff_height_mm:.2f}mm !important; overflow: hidden !important; background: var(--canvas-bg, #ffffff) !important; }}\n"
            f".fig {{ margin: 0 !important; transform-origin: top left !important; "
            f"transform: translate({dx_px:.2f}px, {dy_px:.2f}px) scale({scale:.5f}) !important; }}"
        )
    else:
        eff_height_mm = (
            _extract_declared_page_height_mm(html_text, width_mm, fallback_h)
            if (preserve_html_height or height_mm is None)
            else float(height_mm)
        )
    page_rule = f"@page {{ size: {width_mm:.2f}mm {eff_height_mm:.2f}mm; margin: 0; }}"
    updated = re.sub(r"@page\s*\{[^}]*\}", page_rule, html_text, count=1)
    if "@page" not in updated:
        if "</head>" in updated:
            updated = updated.replace("</head>", f"<style>{page_rule}</style>\n</head>", 1)
        else:
            updated = f"<style>{page_rule}</style>\n" + updated

    extra_css_parts: list[str] = [
        "* { -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }"
    ]
    if fit_css:
        extra_css_parts.append(fit_css)
    font_css = _bundled_font_face_css()
    if font_css and "@font-face" not in updated:
        extra_css_parts.append(font_css)

    pal_clean = str(palette or "").strip().lower()
    if pal_clean == "native":
        # Explicitly preserve the HTML template's own native :root palette colors untouched.
        pass
    elif palette or custom_colors or cmap_id or custom_cmap_stops or config_dir is not None:
        color_ctx = resolve_effective_color_context(
            palette_id=palette or None,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            cmap_id=cmap_id or None,
            custom_cmap_stops=custom_cmap_stops,
            config_dir=config_dir,
            respect_env=True,
        )
        pal_id = color_ctx.palette_id
        if 'data-palette="' in updated:
            updated = re.sub(r'data-palette="[^"]*"', f'data-palette="{pal_id}"', updated, count=1)
        elif "<body" in updated:
            updated = updated.replace("<body", f'<body data-palette="{pal_id}"', 1)
        eff_tokens = (
            derive_palette_tokens(
                pal_id,
                cmap_id=color_ctx.cmap_id,
                custom_colors=list(color_ctx.raw_colors) if color_ctx.raw_colors else None,
                custom_stops=list(color_ctx.cmap_stops) if color_ctx.cmap_stops else None,
                alpha_pct=color_ctx.alpha_pct,
                config_dir=color_ctx.config_dir,
                diagram_role_order=True,
            )
            if diagram_role_order
            else color_ctx.tokens
        )
        extra_css_parts.append(css_vars_block(eff_tokens, selector=":root, body, body[data-palette], .fig, .canvas"))

    if extra_css_parts:
        style_tag = "<style id=\"nma-injected-theme\">\n" + "\n".join(extra_css_parts) + "\n</style>\n"
        if "</head>" in updated:
            updated = updated.replace("</head>", style_tag + "</head>", 1)
        else:
            updated = style_tag + updated

    # Rewrite relative and API-served katex/ asset paths to absolute file:// URIs so HTML renders offline.
    kd = _katex_dir()
    if has_local_katex():
        katex_uri = kd.as_uri().rstrip("/")
        updated = updated.replace('href="/api/figures/html-assets/katex/', f'href="{katex_uri}/')
        updated = updated.replace('src="/api/figures/html-assets/katex/', f'src="{katex_uri}/')
        updated = updated.replace('href="katex/', f'href="{katex_uri}/')
        updated = updated.replace('src="katex/', f'src="{katex_uri}/')
        if "katex.min.css" not in updated and ("$" in updated or "math-tex" in updated):
            katex_head = (
                f'<link rel="stylesheet" href="{katex_uri}/katex.min.css" />\n'
                f'<script src="{katex_uri}/katex.min.js"></script>\n'
                f'<script src="{katex_uri}/contrib/auto-render.min.js"></script>\n'
            )
            if "</head>" in updated:
                updated = updated.replace("</head>", katex_head + "</head>", 1)
            else:
                updated = katex_head + updated
        if "renderMathInElement" not in updated and "katex.min.js" in updated:
            katex_boot = (
                "<script>document.addEventListener('DOMContentLoaded',function(){"
                "if(window.renderMathInElement){renderMathInElement(document.body,{"
                "delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],"
                "throwOnError:false});}});</script>\n"
            )
            if "</body>" in updated:
                updated = updated.replace("</body>", katex_boot + "</body>", 1)
            else:
                updated = updated + katex_boot
    return updated, eff_height_mm


def _segment_intersects_rect(
    p: tuple[float, float],
    q: tuple[float, float],
    rect: tuple[float, float, float, float],
) -> bool:
    """Liang-Barsky line segment vs axis-aligned rectangle intersection test."""
    t0, t1 = 0.0, 1.0
    x0, y0, x1, y1 = rect
    for d, lo, hi, s in ((q[0] - p[0], x0, x1, p[0]), (q[1] - p[1], y0, y1, p[1])):
        if abs(d) < 1e-9:
            if s < lo or s > hi:
                return False
            continue
        a, b = sorted(((lo - s) / d, (hi - s) / d))
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return False
    return True


def _cubic_bezier_pt(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    t: float,
) -> tuple[float, float]:
    u = 1.0 - t
    u2 = u * u
    t2 = t * t
    return (
        u2 * u * p0[0] + 3.0 * u2 * t * p1[0] + 3.0 * u * t2 * p2[0] + t2 * t * p3[0],
        u2 * u * p0[1] + 3.0 * u2 * t * p1[1] + 3.0 * u * t2 * p2[1] + t2 * t * p3[1],
    )


def _blended_lum_sat(color: Any, opacity: Any) -> tuple[float, float]:
    """Compute effective luminance and chroma saturation of an RGB/gray PDF color blended over white."""
    if not isinstance(color, (list, tuple)) or not color:
        return 1.0, 0.0
    if len(color) == 1:
        r = g = b = float(color[0])
    elif len(color) >= 3:
        r, g, b = float(color[0]), float(color[1]), float(color[2])
    else:
        return 1.0, 0.0
    op = 1.0 if opacity is None else max(0.0, min(1.0, float(opacity)))
    er = r * op + (1.0 - op)
    eg = g * op + (1.0 - op)
    eb = b * op + (1.0 - op)
    lum = 0.2126 * er + 0.7152 * eg + 0.0722 * eb
    sat = max(er, eg, eb) - min(er, eg, eb)
    return lum, sat


def _is_math_fragment_text(txt: str) -> bool:
    s = txt.strip()
    if len(s) <= 2 and re.fullmatch(r"[0-9+\-−=<>()\[\]{}.,/|:^_′'·]+", s):
        return True
    return False


def _is_tex_script_fragment(txt: str) -> bool:
    """Detect TeX math sub/superscript fragments split across PDF blocks (e.g. 'r 2', 'i+1/2', 'i-1/2')."""
    s = txt.strip()
    if not s or len(s) > 14 or re.search(r"[\u4e00-\u9fff]", s):
        return False
    # Mostly short math tokens (1-2 letter vars, digits, operators, subscripts/superscripts)
    words = re.findall(r"[A-Za-z]{3,}", s)
    return len(words) == 0


_HTML_DIAGRAM_MIN_PRINTED_FONT_PT = 6.5


def check_pdf_geometry(
    pdf_path: Path,
    *,
    expected_width_mm: float | None = None,
    min_printed_font_pt: float | None = None,
) -> dict[str, Any]:
    """Perform a fast geometric audit on a figure PDF: font size, clipping, text overlap/crowding, and line-over-text."""
    if not pdf_path.is_file():
        return {"ok": False, "error": f"PDF not found: {pdf_path}", "issues": []}

    issues: list[dict[str, Any]] = []
    with pymupdf.open(str(pdf_path)) as doc:
        if len(doc) == 0:
            return {"ok": False, "error": "PDF has 0 pages", "issues": []}
        is_html_diagram = str((doc.metadata or {}).get("subject") or "").startswith("nma:width_mm=")
        eff_min_printed_font_pt = (
            float(min_printed_font_pt)
            if min_printed_font_pt is not None
            else (_HTML_DIAGRAM_MIN_PRINTED_FONT_PT if is_html_diagram else 8.0)
        )
        page = doc[0]
        rect = page.rect
        width_mm = rect.width / _PT_PER_MM
        height_mm = rect.height / _PT_PER_MM
        scale = (expected_width_mm / width_mm) if (expected_width_mm and width_mm > 1.0) else 1.0

        min_font = 999.0
        min_math_script = 999.0
        span_boxes: list[tuple[tuple[float, float, float, float], str]] = []
        # Logical text lines: (bbox, text, dominant_color, block_idx, is_katex, is_vertical)
        line_boxes: list[tuple[tuple[float, float, float, float], str, int, int, bool, bool]] = []
        # Span boxes for line-through-text checks (includes meaningful single-char symbols like r, T, C)
        stroke_text_boxes: list[tuple[tuple[float, float, float, float], str]] = []

        text_dict = page.get_text("dict")
        for bi, block in enumerate(text_dict.get("blocks") or []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines") or []:
                line_spans = []
                line_colors: dict[int, int] = {}
                line_is_katex = True
                for span in line.get("spans") or []:
                    raw_txt = str(span.get("text") or "")
                    txt = re.sub(r"[\u200b\u200c\u200d\ufeff]+", "", raw_txt).strip()
                    if not txt:
                        continue
                    size_pt = float(span.get("size") or 0.0) * scale
                    font_name = str(span.get("font") or "")
                    is_katex = font_name.startswith("KaTeX_")
                    is_math_font = is_katex or any(
                        tok in font_name for tok in ("STIX", "CMMI", "CMSY", "CMEX", "CMR", "LMMath", "LMRoman")
                    )
                    if not is_katex:
                        line_is_katex = False
                    is_math_script = is_math_font and len(txt) <= 8 and size_pt < eff_min_printed_font_pt
                    if size_pt > 0.1:
                        if is_math_script:
                            min_math_script = min(min_math_script, size_pt)
                        else:
                            min_font = min(min_font, size_pt)
                    bbox = tuple(float(v) for v in span.get("bbox") or (0, 0, 0, 0))
                    line_spans.append((bbox, txt, size_pt))
                    col_int = int(span.get("color") or 0)
                    line_colors[col_int] = line_colors.get(col_int, 0) + len(txt)
                    # Ignore decorative arrow glyphs and math scripts for pairwise text overlap checks.
                    if len(txt) >= 2 and not is_katex:
                        span_boxes.append((bbox, txt))
                    if not _is_math_fragment_text(txt) and size_pt >= 5.5 and (len(txt) >= 2 or re.fullmatch(r"[A-Za-z\u4e00-\u9fff]", txt)):
                        stroke_text_boxes.append((bbox, txt))
                    if bbox[0] < -1.0 or bbox[1] < -1.0 or bbox[2] > rect.width + 1.5 or bbox[3] > rect.height + 1.5:
                        issues.append(
                            {
                                "code": "edge_clipping",
                                "severity": "major",
                                "description": f"Text '{txt[:24]}' extends outside page bounds.",
                            }
                        )
                if line_spans:
                    lx0 = min(b[0] for b, _, _ in line_spans)
                    ly0 = min(b[1] for b, _, _ in line_spans)
                    lx1 = max(b[2] for b, _, _ in line_spans)
                    ly1 = max(b[3] for b, _, _ in line_spans)
                    ltxt = " ".join(t for _, t, _ in line_spans).strip()
                    dom_col = max(line_colors.items(), key=lambda kv: kv[1])[0] if line_colors else 0
                    ldir = line.get("dir") or (1.0, 0.0)
                    is_vertical = abs(float(ldir[1])) > 0.5
                    if not _is_math_fragment_text(ltxt):
                        line_boxes.append(((lx0, ly0, lx1, ly1), ltxt, dom_col, bi, line_is_katex, is_vertical))

        if min_font < 999.0 and min_font < eff_min_printed_font_pt:
            issues.append(
                {
                    "code": "font_too_small",
                    "severity": "major",
                    "description": f"Printed minimum font {min_font:.2f}pt is below {eff_min_printed_font_pt:.1f}pt at {expected_width_mm or width_mm:.1f}mm width.",
                }
            )
        if min_math_script < 999.0 and min_math_script < 5.5:
            issues.append(
                {
                    "code": "math_script_too_small",
                    "severity": "major",
                    "description": f"Printed math subscript/superscript {min_math_script:.2f}pt is below 5.5pt.",
                }
            )

        # Pairwise text bounding-box overlap check on spans + logical lines (catches both heavy overlap & side-by-side label collisions).
        overlap_count = 0
        reported_pairs: set[tuple[str, str]] = set()
        for i in range(len(span_boxes)):
            ax0, ay0, ax1, ay1 = span_boxes[i][0]
            a_area = max(1e-3, (ax1 - ax0) * (ay1 - ay0))
            for j in range(i + 1, len(span_boxes)):
                bx0, by0, bx1, by1 = span_boxes[j][0]
                ix0, iy0 = max(ax0, bx0), max(ay0, by0)
                ix1, iy1 = min(ax1, bx1), min(ay1, by1)
                if ix1 - ix0 > 2.0 and iy1 - iy0 > 2.0:
                    inter = (ix1 - ix0) * (iy1 - iy0)
                    b_area = max(1e-3, (bx1 - bx0) * (by1 - by0))
                    if inter / min(a_area, b_area) > 0.22:
                        pair_key = (span_boxes[i][1][:16], span_boxes[j][1][:16])
                        if pair_key in reported_pairs:
                            continue
                        reported_pairs.add(pair_key)
                        overlap_count += 1
                        if overlap_count <= 5:
                            issues.append(
                                {
                                    "code": "text_overlap",
                                    "severity": "major",
                                    "description": f"Text '{span_boxes[i][1][:20]}' overlaps '{span_boxes[j][1][:20]}'.",
                                }
                            )

        crowding_count = 0
        for i in range(len(line_boxes)):
            (ax0, ay0, ax1, ay1), atxt, acol, ablk, akatex, avert = line_boxes[i]
            if akatex or len(atxt) < 3:
                continue
            ah = max(1.0, ay1 - ay0)
            a_area = max(1.0, (ax1 - ax0) * ah)
            for j in range(i + 1, len(line_boxes)):
                (bx0, by0, bx1, by1), btxt, bcol, bblk, bkatex, bvert = line_boxes[j]
                if bkatex or len(btxt) < 3:
                    continue
                if ablk == bblk:
                    # Consecutive lines in the same text block are checked only if they share the same row.
                    oy_same = min(ay1, by1) - max(ay0, by0)
                    if oy_same / max(1.0, min(ah, max(1.0, by1 - by0))) < 0.60:
                        continue
                # Skip TeX math superscript/subscript fragments of the same formula (same color, no words/CJK).
                if acol == bcol and _is_tex_script_fragment(atxt) and _is_tex_script_fragment(btxt):
                    continue
                bh = max(1.0, by1 - by0)
                b_area = max(1.0, (bx1 - bx0) * bh)
                ox = min(ax1, bx1) - max(ax0, bx0)
                oy = min(ay1, by1) - max(ay0, by0)
                v_ratio = oy / max(1.0, min(ah, bh))
                if ox > 2.0 and oy > 2.5 and ((ox * oy) / min(a_area, b_area) > 0.14 or (ox > 2.5 and v_ratio > 0.48)):
                    pair_key = (atxt[:16], btxt[:16])
                    if pair_key not in reported_pairs:
                        reported_pairs.add(pair_key)
                        overlap_count += 1
                        if overlap_count <= 6:
                            issues.append(
                                {
                                    "code": "text_overlap",
                                    "severity": "major",
                                    "description": f"Labels '{atxt[:22]}' and '{btxt[:22]}' overlap ({ox:.1f}pt).",
                                }
                            )
                elif ablk != bblk and avert == bvert and v_ratio > 0.58:
                    # Ignore normal spacing between rotated y-axis title and numeric axis ticks (already excluded by avert == bvert).
                    gap_x = max(ax0, bx0) - min(ax1, bx1)
                    if -2.5 <= gap_x < 1.8 and (acol != bcol or (len(atxt) >= 5 and len(btxt) >= 5)):
                        pair_key = (atxt[:16], btxt[:16])
                        if pair_key not in reported_pairs:
                            reported_pairs.add(pair_key)
                            crowding_count += 1
                            if crowding_count <= 4:
                                issues.append(
                                    {
                                        "code": "text_crowding",
                                        "severity": "major",
                                        "description": f"Labels '{atxt[:22]}' and '{btxt[:22]}' crowd tightly (gap {gap_x:.1f}pt).",
                                    }
                                )

        # Font embedding and Type 3 glyph checks.
        type3_count = 0
        unembedded_fonts: list[str] = []
        for font_info in page.get_fonts(full=True):
            ext = str(font_info[1] or "")
            kind = str(font_info[2] or "")
            base_name = str(font_info[3] or "")
            if kind == "Type3":
                type3_count += 1
            elif ext == "n/a" and base_name and base_name not in unembedded_fonts:
                unembedded_fonts.append(base_name)
        for fname in unembedded_fonts[:4]:
            issues.append(
                {
                    "code": "font_not_embedded",
                    "severity": "info",
                    "description": f"Font '{fname}' is not embedded in the PDF.",
                }
            )
        if type3_count > 0:
            issues.append(
                {
                    "code": "type3_font_warning",
                    "severity": "info",
                    "description": f"PDF contains {type3_count} Type 3 glyph program(s); prefer TrueType/OpenType outlines.",
                }
            )

        # Stroke weight audit (<0.4pt hairline warning) and line-through-text geometric intersection check.
        # Each segment stores (p0, p1, seqno) after filtering faint background gridlines and white halo boxes.
        segments: list[tuple[tuple[float, float], tuple[float, float], int]] = []
        halo_rects: list[tuple[tuple[float, float, float, float], int, bool]] = []
        min_stroke_pt = 999.0
        drawings_list = page.get_drawings()
        drawing_count = len(drawings_list)
        page_area = max(1.0, float(rect.width) * float(rect.height))
        content_x0, content_y0 = rect.width, rect.height
        content_x1, content_y1 = 0.0, 0.0
        for bbox, _ in span_boxes:
            content_x0 = min(content_x0, max(0.0, bbox[0]))
            content_y0 = min(content_y0, max(0.0, bbox[1]))
            content_x1 = max(content_x1, min(rect.width, bbox[2]))
            content_y1 = max(content_y1, min(rect.height, bbox[3]))
        for d_idx, drawing in enumerate(drawings_list):
            seqno = int(drawing.get("seqno") if drawing.get("seqno") is not None else d_idx)
            dr = drawing.get("rect")
            if dr is not None:
                # Ignore full-page white canvas backdrop rectangles when computing content bounds.
                is_page_bg = (
                    dr.width >= rect.width * 0.96
                    and dr.height >= rect.height * 0.96
                    and drawing.get("color") is None
                )
                if not is_page_bg and dr.width > 0.5 and dr.height > 0.5:
                    content_x0 = min(content_x0, max(0.0, float(dr.x0)))
                    content_y0 = min(content_y0, max(0.0, float(dr.y0)))
                    content_x1 = max(content_x1, min(rect.width, float(dr.x1)))
                    content_y1 = max(content_y1, min(rect.height, float(dr.y1)))
                # Record opaque white/near-white label halo backgrounds (e.g. TikZ fill=white or Matplotlib bbox).
                fill_col = drawing.get("fill")
                if fill_col is not None and not is_page_bg and (dr.width * dr.height) < page_area * 0.22:
                    flum, fsat = _blended_lum_sat(fill_col, drawing.get("fill_opacity"))
                    fop = 1.0 if drawing.get("fill_opacity") is None else float(drawing.get("fill_opacity"))
                    if flum > 0.90 and fsat < 0.08 and fop >= 0.70:
                        is_borderless = drawing.get("color") is None
                        halo_rects.append(((float(dr.x0), float(dr.y0), float(dr.x1), float(dr.y1)), seqno, is_borderless))

            stroke_w = drawing.get("width")
            stroke_col = drawing.get("color")
            if stroke_col is not None and isinstance(stroke_w, (int, float)) and stroke_w > 0:
                eff_w = float(stroke_w) * scale
                if eff_w < min_stroke_pt:
                    min_stroke_pt = eff_w
                slum, ssat = _blended_lum_sat(stroke_col, drawing.get("stroke_opacity"))
                # Skip faint neutral gray gridlines so labels placed cleanly over subtle gridlines do not false-fail.
                is_faint_grid = slum > 0.72 and ssat < 0.09
                if is_faint_grid:
                    continue
                for item in drawing.get("items") or ():
                    if not item:
                        continue
                    op_kind = item[0]
                    if op_kind == "l" and len(item) >= 3:
                        p0, p1 = item[1], item[2]
                        segments.append(((float(p0.x), float(p0.y)), (float(p1.x), float(p1.y)), seqno))
                    elif op_kind == "c" and len(item) >= 5:
                        pts = [
                            _cubic_bezier_pt(
                                (float(item[1].x), float(item[1].y)),
                                (float(item[2].x), float(item[2].y)),
                                (float(item[3].x), float(item[3].y)),
                                (float(item[4].x), float(item[4].y)),
                                k / 4.0,
                            )
                            for k in range(5)
                        ]
                        for k in range(4):
                            segments.append((pts[k], pts[k + 1], seqno))
                    elif op_kind == "re" and len(item) >= 2:
                        rr = item[1]
                        rx0, ry0, rx1, ry1 = float(rr.x0), float(rr.y0), float(rr.x1), float(rr.y1)
                        if (rx1 - rx0) > 2.0 and (ry1 - ry0) > 2.0 and (rx1 - rx0) < rect.width * 0.94:
                            segments.append(((rx0, ry0), (rx1, ry0), seqno))
                            segments.append(((rx1, ry0), (rx1, ry1), seqno))
                            segments.append(((rx1, ry1), (rx0, ry1), seqno))
                            segments.append(((rx0, ry1), (rx0, ry0), seqno))

        blank_bottom_ratio = (
            max(0.0, (rect.height - content_y1) / rect.height)
            if (rect.height > 1.0 and content_y1 > content_y0)
            else 0.0
        )
        fill_width_ratio = (
            max(0.0, min(1.0, (content_x1 - content_x0) / rect.width))
            if (rect.width > 1.0 and content_x1 > content_x0)
            else 0.0
        )
        fill_height_ratio = (
            max(0.0, min(1.0, (content_y1 - content_y0) / rect.height))
            if (rect.height > 1.0 and content_y1 > content_y0)
            else 0.0
        )
        recommended_height_mm = round(((content_y1 + 6.0) / _PT_PER_MM), 1) if content_y1 > 20.0 else round(height_mm, 1)
        page_count = len(doc)

        if min_stroke_pt < 999.0 and min_stroke_pt < 0.38:
            issues.append(
                {
                    "code": "stroke_too_thin",
                    "severity": "info",
                    "description": f"Minimum printed stroke width {min_stroke_pt:.2f}pt is below 0.40pt and may faint in print.",
                }
            )

        line_hits = 0
        reported_line_texts: set[str] = set()
        if segments and stroke_text_boxes:
            max_dim = max(rect.width, rect.height)
            for bbox, txt in stroke_text_boxes:
                ax0, ay0, ax1, ay1 = bbox
                w = ax1 - ax0
                h = ay1 - ay0
                if w <= 2.2 or h <= 3.0:
                    continue
                # For vertical/rotated text (tall & narrow bbox), keep tighter horizontal margins so
                # card borders or strokes grazing/cutting the rotated glyph edges are never missed.
                if h > 1.8 * w:
                    core = (ax0 + 0.08 * w, ay0 + 0.12 * h, ax1 - 0.08 * w, ay1 - 0.12 * h)
                else:
                    core = (ax0 + 0.18 * w, ay0 + 0.28 * h, ax1 - 0.18 * w, ay1 - 0.28 * h)
                if core[0] >= core[2] or core[1] >= core[3]:
                    continue
                # Find the highest-z halo rectangle masking this text box (if any).
                mask_seq = -1
                for (hx0, hy0, hx1, hy1), hseq, _is_bl in halo_rects:
                    if hx0 <= core[0] and hy0 <= core[1] and hx1 >= core[2] and hy1 >= core[3]:
                        if hseq > mask_seq:
                            mask_seq = hseq
                hit = False
                for p0, p1, seg_seq in segments:
                    if mask_seq >= 0 and seg_seq < mask_seq:
                        continue
                    seg_len = ((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2) ** 0.5
                    if seg_len < 2.2 or seg_len > max_dim * 0.88:
                        continue
                    # Ignore short horizontal math fraction bars / underlines.
                    if abs(p1[1] - p0[1]) < 0.5 and seg_len < 16.0:
                        continue
                    if _segment_intersects_rect(p0, p1, core):
                        hit = True
                        break
                if hit:
                    key_txt = txt[:24]
                    if key_txt in reported_line_texts:
                        continue
                    reported_line_texts.add(key_txt)
                    line_hits += 1
                    if line_hits <= 5:
                        issues.append(
                            {
                                "code": "line_through_text",
                                "severity": "major",
                                "description": (
                                    f"Vector stroke passes through text '{key_txt}'. Move label into open whitespace "
                                    "with a thin leader line (add_clean_callout), or use patheffects.withStroke ONLY "
                                    "for tiny 1-4 char inline symbols (never large white rectangular patches)."
                                ),
                            }
                        )

        # Reject oversized or multi-line borderless white rectangular patches ("band-aids") punching holes through lines/beams.
        patch_hits = 0
        reported_patches: set[str] = set()
        if segments and halo_rects and stroke_text_boxes:
            max_dim = max(rect.width, rect.height)
            for (hx0, hy0, hx1, hy1), hseq, is_borderless in halo_rects:
                if not is_borderless:
                    continue
                hw = hx1 - hx0
                hh = hy1 - hy0
                if hw < 24.0 or hh < 12.0:
                    continue
                inside_spans: list[tuple[tuple[float, float, float, float], str]] = []
                for tbox, txt in stroke_text_boxes:
                    cx = 0.5 * (tbox[0] + tbox[2])
                    cy = 0.5 * (tbox[1] + tbox[3])
                    if hx0 <= cx <= hx1 and hy0 <= cy <= hy1:
                        inside_spans.append((tbox, txt))
                if not inside_spans:
                    continue
                # Distinguish a tight text-bbox white patch from an inset axes or subplot panel background:
                # inset/subplot canvases contain plotted strokes drawn AFTER hseq strictly inside the rect.
                tx0 = min(b[0] for b, _ in inside_spans)
                ty0 = min(b[1] for b, _ in inside_spans)
                tx1 = max(b[2] for b, _ in inside_spans)
                ty1 = max(b[3] for b, _ in inside_spans)
                if (ty1 - ty0) / hh < 0.32 or (tx1 - tx0) / hw < 0.30:
                    continue
                inner_rect = (hx0 + 1.5, hy0 + 1.5, hx1 - 1.5, hy1 - 1.5)
                has_later_inner_strokes = False
                slices_earlier_stroke = False
                if inner_rect[0] < inner_rect[2] and inner_rect[1] < inner_rect[3]:
                    for p0, p1, seg_seq in segments:
                        seg_len = ((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2) ** 0.5
                        if seg_len < 2.2 or seg_len > max_dim * 0.88:
                            continue
                        if abs(p1[1] - p0[1]) < 0.5 and seg_len < 16.0:
                            continue
                        if _segment_intersects_rect(p0, p1, inner_rect):
                            if seg_seq > hseq:
                                has_later_inner_strokes = True
                                break
                            if seg_seq < hseq:
                                slices_earlier_stroke = True
                if has_later_inner_strokes or not slices_earlier_stroke:
                    continue
                # Count distinct horizontal text rows inside the white patch.
                y_centers = sorted(0.5 * (b[1] + b[3]) for b, _ in inside_spans)
                line_rows = 1
                last_y = y_centers[0]
                for yc in y_centers[1:]:
                    if yc - last_y >= 6.5:
                        line_rows += 1
                        last_y = yc
                is_ugly_patch = (line_rows >= 2 and hh >= 24.0) or (hw >= 132.0)
                if not is_ugly_patch:
                    continue
                snippet = " ".join(t for _, t in inside_spans)[:28].strip()
                if snippet in reported_patches:
                    continue
                reported_patches.add(snippet)
                patch_hits += 1
                if patch_hits <= 4:
                    issues.append(
                        {
                            "code": "opaque_label_patch",
                            "severity": "major",
                            "description": (
                                f"Borderless white rectangle behind '{snippet}' punches a visible cutout through underlying "
                                "lines/beams. Move the annotation into open whitespace with a thin leader line "
                                "(add_clean_callout), move long formulas to paper prose/caption, or use patheffects.withStroke "
                                "ONLY for tiny 1-4 char inline symbols."
                            ),
                        }
                    )

    blocking_issues = [i for i in issues if i.get("severity", "major") != "info"]
    return {
        "ok": len(blocking_issues) == 0,
        "page_count": page_count,
        "width_mm": round(width_mm, 2),
        "height_mm": round(height_mm, 2),
        "width_pt": round(float(rect.width), 1),
        "height_pt": round(float(rect.height), 1),
        "min_font_pt": round(min_font, 2) if min_font < 999.0 else 0.0,
        "min_stroke_pt": round(min_stroke_pt, 2) if min_stroke_pt < 999.0 else 0.0,
        "drawing_count": drawing_count,
        "fill_width_ratio": round(fill_width_ratio, 3),
        "fill_height_ratio": round(fill_height_ratio, 3),
        "blank_bottom_ratio": round(blank_bottom_ratio, 3),
        "recommended_height_mm": recommended_height_mm,
        "issues": issues,
    }


_DOM_AUDIT_JS = r"""
<script id="nma-dom-audit-script">
(function() {
  function runAudit() {
    var out = {
      overflows: [],
      clipping: [],
      overlaps: [],
      border_overlaps: [],
      svg_overlaps: [],
      svg_small_text: [],
      align_issues: [],
      contrast_issues: [],
      svg_contrast_issues: [],
      text_hygiene: [],
      min_html_font_pt: 999,
      min_svg_font_pt: 999,
      content_box_count: 0,
      canvas_w_px: 0,
      canvas_h_px: 0,
      content_bottom_px: 0
    };
    try {
      var body = document.body;
      var br = body.getBoundingClientRect();
      var pageW = br.width || window.innerWidth || 605;
      var pageH = br.height || window.innerHeight || 405;
      out.canvas_w_px = Math.round(pageW * 10) / 10;
      out.canvas_h_px = Math.round(pageH * 10) / 10;

      function parseRGBA(str) {
        if (!str) return null;
        var m = str.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([0-9.]+))?\)/i);
        if (!m) return null;
        return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
      }
      function lum(c) {
        var vals = [c.r, c.g, c.b].map(function(v) {
          v = v / 255;
          return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
        });
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2];
      }
      function contrast(a, b) {
        var la = lum(a), lb = lum(b);
        return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
      }
      function effectiveBg(el) {
        var cur = el;
        while (cur && cur.nodeType === 1) {
          var bg = parseRGBA(getComputedStyle(cur).backgroundColor);
          if (bg && bg.a > 0.15) {
            if (bg.a < 0.99) {
              return {
                r: Math.round(bg.r * bg.a + 255 * (1 - bg.a)),
                g: Math.round(bg.g * bg.a + 255 * (1 - bg.a)),
                b: Math.round(bg.b * bg.a + 255 * (1 - bg.a)),
                a: 1
              };
            }
            return bg;
          }
          cur = cur.parentElement;
        }
        return { r: 255, g: 255, b: 255, a: 1 };
      }

      var leakPatterns = [
        { code: "internal_jargon_leak", re: /\b(TASK_CONTRACT|DATA_FREEZE|U[1-5]_DIGEST|FIGURE_PLAN|MODEL_DESIGN)\b/ },
        { code: "internal_jargon_cn", re: /(硬约束清单|整改台账|审计台账|修正项\s*[A-Z]?\d+)/ },
        { code: "raw_latex_leak", re: /\\(textbf|textit|scriptsize|footnotesize|mathrm|mathbf|begin\{|end\{)/ },
        { code: "ellipsis_truncation", re: /(\u2026|\.\.\.)\s*$/ }
      ];
      var asciiMathRe = /(?:^|[\s(,;:/=+\-−])([A-Za-z\u0370-\u03ff]{1,4}\*?_[A-Za-z0-9]{1,5})(?=$|[\s),;:/=+\-−.\u4e00-\u9fff])/;
      var asciiSafeRe = /^(fig|tab|gen|sci|rc|flow|eq|sec|app|sub|csv|json|pdf|png|svg)_/i;

      function straddlesRectBorder(tr, rr, penX, penY, spanMin) {
        if (tr.right <= rr.left || tr.left >= rr.right || tr.bottom <= rr.top || tr.top >= rr.bottom) return "";
        var ovY = Math.min(tr.bottom, rr.bottom) - Math.max(tr.top, rr.top);
        var ovX = Math.min(tr.right, rr.right) - Math.max(tr.left, rr.left);
        if (ovY >= spanMin) {
          if (tr.left < rr.left - penX && tr.right > rr.left + penX) return "left";
          if (tr.left < rr.right - penX && tr.right > rr.right + penX) return "right";
        }
        if (ovX >= spanMin) {
          if (tr.top < rr.top - penY && tr.bottom > rr.top + penY) return "top";
          if (tr.top < rr.bottom - penY && tr.bottom > rr.bottom + penY) return "bottom";
        }
        return "";
      }

      var textBoxes = [];
      var htmlCardBoxes = [];
      var htmlContentBoxCount = 0;
      var svgContentBoxCount = 0;
      var allEls = body.querySelectorAll("*");
      for (var i = 0; i < allEls.length; i++) {
        var el = allEls[i];
        var tag = el.tagName ? el.tagName.toLowerCase() : "";
        if (tag === "script" || tag === "style" || tag === "defs" || tag === "marker") continue;
        if (el.closest && el.closest("svg") && tag !== "svg") continue;
        var st = getComputedStyle(el);
        if (st.display === "none" || st.visibility === "hidden" || parseFloat(st.opacity) < 0.05) continue;
        var r = el.getBoundingClientRect();
        if (r.width < 1 || r.height < 1) continue;
        if (r.bottom > out.content_bottom_px && r.width < pageW * 0.99) {
          out.content_bottom_px = Math.round(r.bottom * 10) / 10;
        }

        var directText = "";
        for (var c = 0; c < el.childNodes.length; c++) {
          if (el.childNodes[c].nodeType === 3) directText += el.childNodes[c].textContent || "";
        }
        directText = directText.replace(/\s+/g, " ").trim();
        var fullText = (el.textContent || "").replace(/\s+/g, " ").trim();

        // 1) Box overflow check on clipped AND visually bordered/tinted card containers (catches visible nowrap text poking out of boxes)
        var isClippedBox = (st.overflowX === "hidden" || st.overflowY === "hidden" || st.overflow === "hidden");
        var hasBorder = (parseFloat(st.borderLeftWidth) >= 0.5 || parseFloat(st.borderRightWidth) >= 0.5 || parseFloat(st.borderTopWidth) >= 0.5 || parseFloat(st.borderBottomWidth) >= 0.5);
        var bgCol = parseRGBA(st.backgroundColor);
        var hasTintedBg = !!(bgCol && bgCol.a > 0.08 && !(bgCol.r >= 252 && bgCol.g >= 252 && bgCol.b >= 252));
        var isVisualBox = (tag !== "body" && tag !== "html" && tag !== "svg" && (hasBorder || hasTintedBg) && el.clientWidth > 18 && el.clientWidth < pageW * 0.92 && el.clientHeight > 14);
        if (hasBorder && tag !== "body" && tag !== "html" && tag !== "svg" && r.width >= 36 && r.height >= 24 && r.width < pageW * 0.92 && htmlCardBoxes.length < 120) {
          htmlCardBoxes.push({ el: el, r: r });
        }
        if ((hasBorder || hasTintedBg) && tag !== "body" && tag !== "html" && tag !== "svg" && r.width >= 38 && r.height >= 20 && !(r.width >= pageW * 0.92 && r.height >= pageH * 0.92)) {
          htmlContentBoxCount += 1;
        }
        if (fullText && (isClippedBox || isVisualBox)) {
          var ow = el.scrollWidth - el.clientWidth;
          var oh = el.scrollHeight - el.clientHeight;
          var xTol = isClippedBox ? 3 : 5;
          var yTol = isClippedBox ? 3 : 6;
          if ((ow > xTol || oh > yTol) && el.clientWidth > 12 && el.clientHeight > 10 && out.overflows.length < 8) {
            out.overflows.push({
              tag: tag,
              text: fullText.slice(0, 32),
              overflow_x: Math.round(ow),
              overflow_y: Math.round(oh)
            });
          }
        }

        // 2) Canvas boundary clipping check
        if ((directText || tag === "svg") && (r.left < -2 || r.top < -2 || r.right > pageW + 2.5 || r.bottom > pageH + 2.5)) {
          if (out.clipping.length < 8) {
            out.clipping.push({
              tag: tag,
              text: (directText || tag).slice(0, 28),
              right_over: Math.round(r.right - pageW),
              bottom_over: Math.round(r.bottom - pageH)
            });
          }
        }

        // 3) Direct text typography, contrast, hygiene & collision capture
        if (directText && !el.closest(".katex")) {
          var fsPx = parseFloat(st.fontSize) || 0;
          var fsPt = fsPx * 72 / 96;
          if (fsPt > 1 && fsPt < out.min_html_font_pt) out.min_html_font_pt = Math.round(fsPt * 100) / 100;

          var fg = parseRGBA(st.color);
          var bg = effectiveBg(el);
          if (fg && bg) {
            var cr = contrast(fg, bg);
            var isLarge = fsPt >= 14 || (fsPt >= 11.5 && parseInt(st.fontWeight, 10) >= 700);
            var floor = isLarge ? 3.0 : 4.5;
            if (cr < floor && out.contrast_issues.length < 6) {
              out.contrast_issues.push({
                text: directText.slice(0, 24),
                ratio: Math.round(cr * 100) / 100,
                required: floor
              });
            }
          }

          for (var lp = 0; lp < leakPatterns.length; lp++) {
            if (leakPatterns[lp].re.test(directText) && out.text_hygiene.length < 8) {
              out.text_hygiene.push({
                code: leakPatterns[lp].code,
                text: directText.slice(0, 36)
              });
            }
          }
          var am = asciiMathRe.exec(directText);
          if (am && !asciiSafeRe.test(am[1]) && out.text_hygiene.length < 8) {
            out.text_hygiene.push({
              code: "raw_ascii_math",
              text: am[1] + " in '" + directText.slice(0, 28) + "'"
            });
          }
          if (directText.length <= 28 && (directText.match(/\u00b7/g) || []).length >= 2 && out.text_hygiene.length < 8) {
            out.text_hygiene.push({ code: "middle_dot_chaining", text: directText.slice(0, 36) });
          }

          if (directText.length >= 2 && r.width > 8 && r.height > 8 && textBoxes.length < 180) {
            var selfBg = parseRGBA(st.backgroundColor);
            var hasOpaqueSelfBg = !!(selfBg && selfBg.a >= 0.72);
            textBoxes.push({ el: el, r: r, text: directText.slice(0, 22), opaqueBg: hasOpaqueSelfBg });
          }
        }
      }

      // 4) Non-ancestor text element overlap check + HTML text crossing sibling card borders
      for (var a = 0; a < textBoxes.length; a++) {
        for (var b = a + 1; b < textBoxes.length; b++) {
          var ea = textBoxes[a], eb = textBoxes[b];
          if (ea.el.contains(eb.el) || eb.el.contains(ea.el)) continue;
          var ix = Math.min(ea.r.right, eb.r.right) - Math.max(ea.r.left, eb.r.left);
          var iy = Math.min(ea.r.bottom, eb.r.bottom) - Math.max(ea.r.top, eb.r.top);
          if (ix > 2.5 && iy > 2.5) {
            var inter = ix * iy;
            var minArea = Math.min(ea.r.width * ea.r.height, eb.r.width * eb.r.height);
            if (minArea > 1 && inter / minArea > 0.22 && out.overlaps.length < 6) {
              out.overlaps.push({ a: ea.text, b: eb.text });
            }
          }
        }
        if (!textBoxes[a].opaqueBg && out.border_overlaps.length < 8) {
          for (var cIdx = 0; cIdx < htmlCardBoxes.length; cIdx++) {
            var hc = htmlCardBoxes[cIdx];
            if (hc.el.contains(textBoxes[a].el) || textBoxes[a].el.contains(hc.el)) continue;
            var hEdge = straddlesRectBorder(textBoxes[a].r, hc.r, 1.5, 1.5, 4.0);
            if (hEdge) {
              out.border_overlaps.push({ kind: "dom_text_border_overlap", text: textBoxes[a].text, edge: hEdge });
              break;
            }
          }
        }
      }

      // 5) Inline SVG live-DOM audit: viewBox-scaled font, text-over-border collision, text overlap, hygiene, and invisible contrast
      var svgs = body.querySelectorAll("svg");
      for (var s = 0; s < svgs.length; s++) {
        var svg = svgs[s];
        var sr = svg.getBoundingClientRect();
        if (sr.width < 4 || sr.height < 4) continue;
        var vb = (svg.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(parseFloat);
        var scale = 1.0;
        if (vb.length === 4 && vb[2] > 0 && vb[3] > 0) {
          scale = Math.min(sr.width / vb[2], sr.height / vb[3]);
        }

        var svgCardRects = [];
        var svgOpaqueMasks = [];
        var svgTextBoxes = [];
        var svgNodes = svg.querySelectorAll("rect, circle, ellipse, polygon, text");
        for (var nIdx = 0; nIdx < svgNodes.length; nIdx++) {
          var node = svgNodes[nIdx];
          if (node.closest && node.closest("defs, clipPath, mask, marker, pattern")) continue;
          var nTag = node.tagName ? node.tagName.toLowerCase() : "";
          var ns = getComputedStyle(node);
          if (ns.display === "none" || ns.visibility === "hidden" || parseFloat(ns.opacity) < 0.05) continue;
          var nr = node.getBoundingClientRect();
          if (nr.width < 1.5 || nr.height < 1.5) continue;

          if (nTag !== "text") {
            var isFullCanvasBg = (nTag === "rect" && nr.width >= sr.width * 0.92 && nr.height >= sr.height * 0.92);
            var fillRaw = (ns.fill || "").trim();
            var fillOp = parseFloat(ns.fillOpacity);
            if (isNaN(fillOp)) fillOp = 1.0;
            var fillRgba = parseRGBA(fillRaw);
            var isGradFill = fillRaw.indexOf("url(") === 0;
            var effFillA = fillRgba ? (fillRgba.a * fillOp) : (isGradFill ? fillOp : 0);
            if (!isFullCanvasBg && fillRaw && fillRaw !== "none" && effFillA >= 0.65) {
              var blendedFill = null;
              if (fillRgba && !isGradFill) {
                blendedFill = {
                  r: Math.round(fillRgba.r * effFillA + 255 * (1 - effFillA)),
                  g: Math.round(fillRgba.g * effFillA + 255 * (1 - effFillA)),
                  b: Math.round(fillRgba.b * effFillA + 255 * (1 - effFillA)),
                  a: 1
                };
              }
              svgOpaqueMasks.push({ order: nIdx, r: nr, isGrad: isGradFill, rgb: blendedFill });
            }
            if (nTag === "rect" && !isFullCanvasBg && nr.width >= 26 && nr.height >= 16) {
              var strokeRaw = (ns.stroke || "").trim();
              var strokeW = parseFloat(ns.strokeWidth) || 0;
              var strokeOp = parseFloat(ns.strokeOpacity);
              if (isNaN(strokeOp)) strokeOp = 1.0;
              if (strokeRaw && strokeRaw !== "none" && strokeW >= 0.4 && strokeOp >= 0.12) {
                svgCardRects.push({ order: nIdx, r: nr });
                if (nr.width >= 38 && nr.height >= 20) {
                  svgContentBoxCount += 1;
                }
              }
            }
            continue;
          }

          var txt = (node.textContent || "").replace(/\s+/g, " ").trim();
          if (!txt) continue;
          var rawPx = parseFloat(node.getAttribute("font-size") || ns.fontSize) || 12;
          var effPt = rawPx * scale * (72 / 96);
          if (effPt > 0.5 && effPt < out.min_svg_font_pt) out.min_svg_font_pt = Math.round(effPt * 100) / 100;
          if (effPt < 7.8 && out.svg_small_text.length < 8) {
            out.svg_small_text.push({
              text: txt.slice(0, 24),
              eff_pt: Math.round(effPt * 100) / 100,
              raw_px: Math.round(rawPx * 10) / 10,
              svg_scale: Math.round(scale * 100) / 100
            });
          }

          // 5a) SVG text hygiene (raw ASCII subscripts, leaked internal tokens, raw LaTeX)
          for (var slp = 0; slp < leakPatterns.length; slp++) {
            if (leakPatterns[slp].re.test(txt) && out.text_hygiene.length < 8) {
              out.text_hygiene.push({ code: leakPatterns[slp].code, text: txt.slice(0, 36) });
            }
          }
          var sam = asciiMathRe.exec(txt);
          if (sam && !asciiSafeRe.test(sam[1]) && out.text_hygiene.length < 8) {
            out.text_hygiene.push({
              code: "raw_ascii_math",
              text: sam[1] + " in '" + txt.slice(0, 28) + "'"
            });
          }

          // 5b) SVG text crossing a bordered card rect (e.g. rotated vertical arrow labels hitting card edges, or text overflowing a box)
          if (out.border_overlaps.length < 8 && nr.width >= 3 && nr.height >= 3) {
            for (var sc = 0; sc < svgCardRects.length; sc++) {
              var card = svgCardRects[sc];
              var sEdge = straddlesRectBorder(nr, card.r, 1.2, 1.5, 3.5);
              if (!sEdge) continue;
              // Allow intentional pill/header badges layered cleanly on top of an outer dashed group border
              var maskedByPill = false;
              for (var sm = 0; sm < svgOpaqueMasks.length; sm++) {
                var mk = svgOpaqueMasks[sm];
                if (mk.order > card.order && mk.order < nIdx) {
                  if (
                    mk.r.left <= nr.left + 1.5 &&
                    mk.r.right >= nr.right - 1.5 &&
                    mk.r.top <= nr.top + 1.5 &&
                    mk.r.bottom >= nr.bottom - 1.5
                  ) {
                    maskedByPill = true;
                    break;
                  }
                }
              }
              if (!maskedByPill) {
                out.border_overlaps.push({
                  kind: "svg_text_border_overlap",
                  text: txt.slice(0, 24),
                  edge: sEdge
                });
                break;
              }
            }
          }

          // 5c) SVG invisible text contrast (catches CSS .badge { fill:#fff } overriding attribute fill on white circle)
          var tFg = parseRGBA(ns.fill);
          if (tFg && tFg.a >= 0.4 && out.svg_contrast_issues.length < 6) {
            var tcx = nr.left + nr.width / 2;
            var tcy = nr.top + nr.height / 2;
            var topBg = null;
            var hitGrad = false;
            for (var bgIdx = svgOpaqueMasks.length - 1; bgIdx >= 0; bgIdx--) {
              var sh = svgOpaqueMasks[bgIdx];
              if (sh.order >= nIdx) continue;
              if (tcx >= sh.r.left && tcx <= sh.r.right && tcy >= sh.r.top && tcy <= sh.r.bottom) {
                if (sh.isGrad) {
                  hitGrad = true;
                } else if (sh.rgb) {
                  topBg = sh.rgb;
                }
                break;
              }
            }
            if (!hitGrad && topBg) {
              var scr = contrast(tFg, topBg);
              if (scr < 1.85) {
                out.svg_contrast_issues.push({
                  text: txt.slice(0, 24),
                  ratio: Math.round(scr * 100) / 100
                });
              }
            }
          }

          if (txt.length >= 2 && nr.width > 6 && nr.height > 6 && svgTextBoxes.length < 180) {
            svgTextBoxes.push({ el: node, r: nr, text: txt.slice(0, 22) });
          }
        }

        // 5d) Pairwise SVG text-to-text collision
        for (var sa = 0; sa < svgTextBoxes.length; sa++) {
          for (var sb = sa + 1; sb < svgTextBoxes.length; sb++) {
            var sea = svgTextBoxes[sa], seb = svgTextBoxes[sb];
            if (sea.el.contains(seb.el) || seb.el.contains(sea.el)) continue;
            var six = Math.min(sea.r.right, seb.r.right) - Math.max(sea.r.left, seb.r.left);
            var siy = Math.min(sea.r.bottom, seb.r.bottom) - Math.max(sea.r.top, seb.r.top);
            if (six > 2.5 && siy > 2.5) {
              var sinter = six * siy;
              var sminArea = Math.min(sea.r.width * sea.r.height, seb.r.width * seb.r.height);
              if (sminArea > 1 && sinter / sminArea > 0.22 && out.svg_overlaps.length < 6) {
                out.svg_overlaps.push({ a: sea.text, b: seb.text });
              }
            }
          }
        }
      }

      out.content_box_count = htmlContentBoxCount + svgContentBoxCount;
      // 6) Declarative alignment check (data-align-col / data-align-row)
      var cols = {}, rows = {};
      body.querySelectorAll("[data-align-col]").forEach(function(el) {
        var k = el.getAttribute("data-align-col");
        if (!k) return;
        var r = el.getBoundingClientRect();
        (cols[k] = cols[k] || []).push(r.left + r.width / 2);
      });
      body.querySelectorAll("[data-align-row]").forEach(function(el) {
        var k = el.getAttribute("data-align-row");
        if (!k) return;
        var r = el.getBoundingClientRect();
        (rows[k] = rows[k] || []).push(r.top + r.height / 2);
      });
      Object.keys(cols).forEach(function(k) {
        var vals = cols[k];
        if (vals.length >= 2) {
          var spread = Math.max.apply(null, vals) - Math.min.apply(null, vals);
          if (spread > 4.5) out.align_issues.push({ axis: "col", group: k, spread_px: Math.round(spread * 10) / 10 });
        }
      });
      Object.keys(rows).forEach(function(k) {
        var vals = rows[k];
        if (vals.length >= 2) {
          var spread = Math.max.apply(null, vals) - Math.min.apply(null, vals);
          if (spread > 4.5) out.align_issues.push({ axis: "row", group: k, spread_px: Math.round(spread * 10) / 10 });
        }
      });
    } catch (err) {
      out.error = String(err);
    }
    var tagOut = document.createElement("script");
    tagOut.id = "nma-audit-out";
    tagOut.type = "application/json";
    tagOut.textContent = JSON.stringify(out);
    document.body.appendChild(tagOut);
  }
  if (document.readyState === "complete") runAudit();
  else window.addEventListener("load", runAudit);
})();
</script>
"""


def audit_html_dom_and_norms(
    html_path: Path,
    *,
    width_mm: float = 160.0,
    height_mm: float | None = None,
    palette: str = "",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    preserve_html_height: bool = True,
    max_aspect_ratio: float = 1.08,
    min_printed_font_pt: float = _HTML_DIAGRAM_MIN_PRINTED_FONT_PT,
    diagram_role_order: bool = True,
) -> dict[str, Any]:
    """Run fast headless-Chromium Live-DOM geometry (--geom-check) and print-norm (--norm-check) audit."""
    browser = find_headless_browser()
    if not browser or not html_path.is_file():
        return {"ok": True, "skipped": True, "issues": []}

    rendered_html, eff_height_mm = _inject_page_width_and_palette(
        inline_local_images_in_html(html_path.read_text(encoding="utf-8", errors="replace"), html_path.parent),
        width_mm=width_mm,
        height_mm=height_mm,
        palette=palette,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        config_dir=config_dir,
        preserve_html_height=preserve_html_height,
        diagram_role_order=diagram_role_order,
    )
    if "</body>" in rendered_html:
        audited_html = rendered_html.replace("</body>", _DOM_AUDIT_JS + "\n</body>", 1)
    else:
        audited_html = rendered_html + "\n" + _DOM_AUDIT_JS

    win_w = max(320, int(round(width_mm * 96.0 / 25.4)))
    win_h = max(200, int(round(eff_height_mm * 96.0 / 25.4)))
    staged = html_path.parent / f".dom_audit_{html_path.stem}.html"
    staged.write_bytes(audited_html.encode("utf-8"))
    profile_dir = Path(tempfile.mkdtemp(prefix="nma_dom_"))
    try:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--allow-file-access-from-files",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-background-networking",
            f"--user-data-dir={profile_dir}",
            f"--window-size={win_w},{win_h}",
            "--virtual-time-budget=3500",
            "--dump-dom",
            staged.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=False)
        dom_text = proc.stdout or ""
    except Exception as exc:
        return {"ok": True, "skipped": True, "error": str(exc), "issues": []}
    finally:
        staged.unlink(missing_ok=True)
        shutil.rmtree(profile_dir, ignore_errors=True)

    m = re.search(r'<script[^>]*id="nma-audit-out"[^>]*>(.*?)</script>', dom_text, re.DOTALL | re.IGNORECASE)
    if not m:
        return {"ok": True, "skipped": True, "issues": []}
    try:
        raw = json.loads(m.group(1))
    except ValueError:
        return {"ok": True, "skipped": True, "issues": []}

    issues: list[dict[str, Any]] = []
    for ov in raw.get("overflows") or []:
        issues.append(
            {
                "code": "dom_text_overflow",
                "severity": "major",
                "description": (
                    f"Element <{ov.get('tag')}> ('{ov.get('text')}') overflows its box "
                    f"(+{ov.get('overflow_x')}px X, +{ov.get('overflow_y')}px Y)."
                ),
            }
        )
    for cl in raw.get("clipping") or []:
        issues.append(
            {
                "code": "dom_edge_clipping",
                "severity": "major",
                "description": (
                    f"Element <{cl.get('tag')}> ('{cl.get('text')}') clips outside canvas "
                    f"(right +{cl.get('right_over')}px, bottom +{cl.get('bottom_over')}px)."
                ),
            }
        )
    for ovp in raw.get("overlaps") or []:
        issues.append(
            {
                "code": "dom_text_collision",
                "severity": "major",
                "description": f"Text '{ovp.get('a')}' collides with '{ovp.get('b')}' in live DOM.",
            }
        )
    for sovp in raw.get("svg_overlaps") or []:
        issues.append(
            {
                "code": "svg_text_collision",
                "severity": "major",
                "description": f"SVG text '{sovp.get('a')}' collides with '{sovp.get('b')}' in live DOM.",
            }
        )
    for bo in raw.get("border_overlaps") or []:
        issues.append(
            {
                "code": str(bo.get("kind") or "text_border_overlap"),
                "severity": "major",
                "description": (
                    f"Text '{bo.get('text')}' crosses a card/box {bo.get('edge') or ''} border line. "
                    "For connector labels between columns, prefer horizontal arrow pills above/below arrows; "
                    "if using rotated vertical text, widen the inter-column gap to >=52px (>=2.2x font-size) "
                    "and set dominant-baseline='central'."
                ),
            }
        )
    for sct in raw.get("svg_contrast_issues") or []:
        issues.append(
            {
                "code": "svg_invisible_text",
                "severity": "major",
                "description": (
                    f"SVG text '{sct.get('text')}' is virtually invisible against its background shape "
                    f"(contrast {sct.get('ratio')}:1 < 1.85:1). Remember CSS class `fill` overrides SVG "
                    "presentation attribute `fill=\"...\"`; use inline `style=\"fill:...\"` or a dedicated class."
                ),
            }
        )
    for stx in raw.get("svg_small_text") or []:
        issues.append(
            {
                "code": "svg_viewbox_font_too_small",
                "severity": "major",
                "description": (
                    f"SVG text '{stx.get('text')}' prints at {stx.get('eff_pt')}pt (<{min_printed_font_pt:.1f}pt) "
                    f"after viewBox scale {stx.get('svg_scale')}x (raw font-size={stx.get('raw_px')}px)."
                ),
            }
        )
    for al in raw.get("align_issues") or []:
        issues.append(
            {
                "code": "declarative_alignment_drift",
                "severity": "info",
                "description": f"Aligned {al.get('axis')} group '{al.get('group')}' drifts by {al.get('spread_px')}px (>4.5px).",
            }
        )
    for ct in raw.get("contrast_issues") or []:
        issues.append(
            {
                "code": "low_wcag_contrast",
                "severity": "info",
                "description": f"Text '{ct.get('text')}' contrast {ct.get('ratio')}:1 is below {ct.get('required')}:1.",
            }
        )
    raw_ascii_count = sum(1 for hyg in (raw.get("text_hygiene") or []) if str(hyg.get("code") or "") == "raw_ascii_math")
    for hyg in raw.get("text_hygiene") or []:
        code = str(hyg.get("code") or "text_hygiene")
        sev = (
            "major"
            if code in ("internal_jargon_leak", "internal_jargon_cn", "raw_latex_leak")
            or (code == "raw_ascii_math" and raw_ascii_count >= 3)
            else "info"
        )
        issues.append(
            {
                "code": code,
                "severity": sev,
                "description": f"Text hygiene warning [{code}]: '{hyg.get('text')}'.",
            }
        )

    aspect = eff_height_mm / max(1.0, width_mm)
    if aspect > max_aspect_ratio:
        issues.append(
            {
                "code": "aspect_ratio_too_tall",
                "severity": "info",
                "description": f"Figure height/width ratio {aspect:.2f} exceeds {max_aspect_ratio:.2f}; consider a more compact horizontal layout.",
            }
        )

    min_html = float(raw.get("min_html_font_pt") or 999.0)
    min_svg = float(raw.get("min_svg_font_pt") or 999.0)
    eff_min = min(min_html, min_svg)
    if eff_min < 999.0 and eff_min < min_printed_font_pt:
        # Avoid duplicating if svg_small_text already reported
        if not any(i["code"] == "svg_viewbox_font_too_small" for i in issues):
            issues.append(
                {
                    "code": "norm_font_too_small",
                    "severity": "major",
                    "description": f"Minimum rendered DOM/SVG font is {eff_min:.2f}pt (<{min_printed_font_pt:.1f}pt at {width_mm:.1f}mm width).",
                }
            )

    blocking = [i for i in issues if i.get("severity", "major") != "info"]
    return {
        "ok": len(blocking) == 0,
        "skipped": False,
        "width_mm": round(width_mm, 2),
        "height_mm": round(eff_height_mm, 2),
        "aspect_ratio": round(aspect, 3),
        "min_html_font_pt": round(min_html, 2) if min_html < 999.0 else 0.0,
        "min_svg_font_pt": round(min_svg, 2) if min_svg < 999.0 else 0.0,
        "content_box_count": int(raw.get("content_box_count") or 0),
        "issues": issues,
    }


def export_html_to_pdf(
    html_path: Path,
    out_pdf: Path,
    *,
    width_mm: float = 160.0,
    height_mm: float | None = 65.0,
    palette: str = "blue",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    out_png: Path | None = None,
    dpi: int = 200,
    preserve_html_height: bool = False,
    run_dom_audit: bool = False,
    max_aspect_ratio: float = 1.08,
    diagram_role_order: bool = True,
    browser_executable: str | None = None,
) -> HtmlExportResult:
    """Export an HTML diagram to true vector PDF via headless Chrome/Edge with width metadata and geometry audit."""
    browser = browser_executable or find_headless_browser()
    if not browser:
        return HtmlExportResult(
            ok=False,
            pdf_path="",
            png_path="",
            width_mm=0.0,
            height_mm=0.0,
            min_font_pt=0.0,
            error="No Chrome or Edge browser executable found for HTML vector export.",
        )

    out_pdf = out_pdf.resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_src = html_path.resolve()
    rendered_html, eff_height_mm = _inject_page_width_and_palette(
        inline_local_images_in_html(html_src.read_text(encoding="utf-8"), html_src.parent),
        width_mm=width_mm,
        height_mm=height_mm,
        palette=palette,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        config_dir=config_dir,
        preserve_html_height=preserve_html_height,
        diagram_role_order=diagram_role_order,
    )
    staged_html = html_src.parent / f".staged_{out_pdf.stem}.html"
    staged_html.write_bytes(rendered_html.encode("utf-8"))

    # Copy themes.css beside staged HTML if referenced relatively and absent.
    themes_src = Path(__file__).resolve().parent / "html_templates" / "themes.css"
    themes_dst = html_src.parent / "themes.css"
    created_themes = False
    if themes_src.is_file() and not themes_dst.exists():
        shutil.copy2(themes_src, themes_dst)
        created_themes = True

    try:
        last_err = ""
        exported = False
        for attempt in range(2):
            profile_dir = Path(tempfile.mkdtemp(prefix="nma_chrome_"))
            stderr_path = profile_dir / "chrome_stderr.log"
            cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--allow-file-access-from-files",
                "--hide-scrollbars",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-sync",
                "--disable-crash-reporter",
                "--disable-breakpad",
                f"--user-data-dir={profile_dir}",
                "--no-pdf-header-footer",
                "--virtual-time-budget=5000",
                "--run-all-compositor-stages-before-draw",
                f"--print-to-pdf={out_pdf}",
                staged_html.as_uri(),
            ]
            try:
                # Redirect stderr to a file instead of a pipe so Windows Chrome helper children
                # cannot hold pipe handles open and trigger a false subprocess.TimeoutExpired.
                with stderr_path.open("wb") as stderr_fp:
                    proc = subprocess.run(
                        cmd,
                        stdout=subprocess.DEVNULL,
                        stderr=stderr_fp,
                        timeout=45,
                        check=False,
                    )
                if proc.returncode == 0 and out_pdf.is_file() and out_pdf.stat().st_size > 0:
                    exported = True
                    break
                stderr_tail = stderr_path.read_text(encoding="utf-8", errors="replace")[-300:] if stderr_path.is_file() else ""
                last_err = f"Headless browser export failed (rc={proc.returncode}): {stderr_tail}"
            except subprocess.TimeoutExpired:
                last_err = f"Headless browser export timed out on attempt {attempt + 1}"
            finally:
                shutil.rmtree(profile_dir, ignore_errors=True)
        if not exported:
            return HtmlExportResult(
                ok=False,
                pdf_path="",
                png_path="",
                width_mm=0.0,
                height_mm=0.0,
                min_font_pt=0.0,
                error=last_err or "Headless browser export failed.",
            )
    finally:
        staged_html.unlink(missing_ok=True)
        if created_themes:
            themes_dst.unlink(missing_ok=True)

    # Stamp expected print width metadata; only trim trailing pages when they are visually blank.
    png_target = out_png.resolve() if out_png else out_pdf.with_suffix(".png")
    overflow_pages: list[int] = []
    with pymupdf.open(str(out_pdf)) as doc:
        if len(doc) > 1:
            for idx in range(1, len(doc)):
                page = doc[idx]
                has_text = bool(page.get_text().strip())
                has_images = bool(page.get_images(full=True))
                has_drawings = bool(page.get_drawings())
                pix = page.get_pixmap(dpi=48, colorspace=pymupdf.csGRAY)
                has_pixels = any(sample < 245 for sample in pix.samples)
                if has_text or has_images or has_drawings or has_pixels:
                    overflow_pages.append(idx + 1)
            if overflow_pages:
                return HtmlExportResult(
                    ok=False,
                    pdf_path=str(out_pdf),
                    png_path="",
                    width_mm=float(width_mm),
                    height_mm=float(eff_height_mm),
                    min_font_pt=0.0,
                    geometry_issues=[
                        {"code": "nonempty_overflow_pages", "pages": overflow_pages}
                    ],
                    error=f"HTML 图件导出产生非空溢出页（第 {overflow_pages} 页），请调整布局后重试。",
                )
            doc.select([0])
        meta = dict(doc.metadata or {})
        meta["subject"] = f"nma:width_mm={width_mm:.2f};palette={palette}"
        doc.set_metadata(meta)
        tmp_pdf = out_pdf.with_suffix(".meta.pdf")
        doc.save(str(tmp_pdf))
        doc[0].get_pixmap(dpi=dpi).save(str(png_target))
    os.replace(tmp_pdf, out_pdf)

    geom = check_pdf_geometry(out_pdf, expected_width_mm=width_mm)
    combined_issues = list(geom.get("issues") or [])
    dom_audit: dict[str, Any] = {}
    if run_dom_audit:
        dom_audit = audit_html_dom_and_norms(
            html_src,
            width_mm=width_mm,
            height_mm=eff_height_mm,
            palette=palette,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            cmap_id=cmap_id,
            custom_cmap_stops=custom_cmap_stops,
            config_dir=config_dir,
            preserve_html_height=preserve_html_height,
            max_aspect_ratio=max_aspect_ratio,
            diagram_role_order=diagram_role_order,
        )
        for item in dom_audit.get("issues") or []:
            combined_issues.append(item)

    return HtmlExportResult(
        ok=True,
        pdf_path=str(out_pdf),
        png_path=str(png_target),
        width_mm=float(geom.get("width_mm") or width_mm),
        height_mm=float(geom.get("height_mm") or eff_height_mm),
        min_font_pt=float(geom.get("min_font_pt") or 0.0),
        geometry_issues=combined_issues,
        dom_audit=dom_audit,
    )
