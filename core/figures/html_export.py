"""Headless Chromium HTML-to-vector-PDF exporter and 40ms geometric PDF quality checker."""

from __future__ import annotations

import base64
import json
import mimetypes
import re
import shutil
import subprocess
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

import pymupdf

from core.contracts.app_paths import AppPaths
from core.figures.pdf_geometry import (
    _HTML_DIAGRAM_MIN_PRINTED_FONT_PT,
    _PT_PER_MM,
    check_pdf_geometry,
)
from core.runner.runtime_config import load_runtime, manual_executable
from lib.utils.atomic_write import replace_with_retry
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


def _extract_declared_page_size(html_text: str) -> tuple[float, float, str, str] | None:
    """Parse ``@page { size: W H; }`` into ``(width_mm, height_mm, unit_w, unit_h)`` when present."""
    m = re.search(
        r"@page\s*\{[^}]*?\bsize\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*(mm|cm|pt|px|in)\s+([0-9]+(?:\.[0-9]+)?)\s*(mm|cm|pt|px|in)",
        html_text,
        re.IGNORECASE | re.DOTALL,
    )
    if not m:
        return None
    u_w = m.group(2).lower().strip()
    u_h = m.group(4).lower().strip()
    decl_w = _parse_css_length_to_mm(float(m.group(1)), u_w)
    decl_h = _parse_css_length_to_mm(float(m.group(3)), u_h)
    return decl_w, decl_h, u_w, u_h


def _extract_declared_page_height_mm(html_text: str, width_mm: float, fallback_height_mm: float) -> float:
    """Read custom @page height from artist HTML, keeping width fixed and height safely clamped."""
    parsed = _extract_declared_page_size(html_text)
    if parsed is None:
        return max(48.0, min(225.0, float(fallback_height_mm)))
    decl_w, decl_h, _, _ = parsed
    if decl_w > 10.0 and abs(decl_w - width_mm) > 2.0:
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
    declared_page = _extract_declared_page_size(html_text) if has_declared_page else None
    has_fig_el = bool(re.search(r"""\bclass\s*=\s*["'][^"']*\bfig\b[^"']*["']""", html_text, re.IGNORECASE))
    fig_dims = _extract_fig_px_dims(html_text) if (has_fig_el or not has_declared_page) else None
    target_w_px = width_mm * 96.0 / 25.4
    fit_css = ""

    fallback_h = float(height_mm) if height_mm is not None else round(width_mm * 0.67, 2)
    if fig_dims is not None:
        fw, fh = fig_dims
        if preserve_html_height or height_mm is None:
            raw_scale = target_w_px / fw
            eff_height_mm = round(max(32.0, min(225.0, fh * raw_scale * 25.4 / 96.0)), 2)
            target_h_px = eff_height_mm * 96.0 / 25.4
            scale = min(target_w_px / fw, target_h_px / fh)
            dx_px = max(0.0, (target_w_px - fw * scale) / 2.0)
            dy_px = max(0.0, (target_h_px - fh * scale) / 2.0)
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
        if declared_page is not None:
            decl_w_mm, decl_h_mm, _, _ = declared_page
            needs_page_scale = decl_w_mm > 10.0 and decl_h_mm > 10.0 and (
                abs(decl_w_mm - width_mm) > 2.0
                or (not preserve_html_height and height_mm is not None and abs(decl_h_mm - eff_height_mm) > 2.0)
            )
            if needs_page_scale:
                decl_w_px = decl_w_mm * 96.0 / 25.4
                decl_h_px = decl_h_mm * 96.0 / 25.4
                target_h_px = eff_height_mm * 96.0 / 25.4
                scale = min(target_w_px / decl_w_px, target_h_px / decl_h_px)
                dx_px = max(0.0, (target_w_px - decl_w_px * scale) / 2.0)
                dy_px = max(0.0, (target_h_px - decl_h_px * scale) / 2.0)
                off_x = dx_px / max(1e-6, scale)
                off_y = dy_px / max(1e-6, scale)
                fit_css = (
                    f"html {{ display: block !important; min-height: 0 !important; min-width: 0 !important; "
                    f"margin: 0 !important; padding: 0 !important; width: {width_mm:.2f}mm !important; "
                    f"height: {eff_height_mm:.2f}mm !important; overflow: hidden !important; background: var(--canvas-bg, #ffffff) !important; }}\n"
                    f"body {{ box-sizing: border-box !important; margin: {off_y:.2f}px 0 0 {off_x:.2f}px !important; "
                    f"width: {decl_w_px:.2f}px !important; height: {decl_h_px:.2f}px !important; "
                    f"min-width: 0 !important; min-height: 0 !important; overflow: hidden !important; "
                    f"zoom: {scale:.5f} !important; }}"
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
      svg_primitive_overflows: [],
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
        var vbX = 0, vbY = 0, vbW = sr.width, vbH = sr.height;
        if (vb.length === 4 && vb[2] > 0 && vb[3] > 0) {
          scale = Math.min(sr.width / vb[2], sr.height / vb[3]);
          vbX = vb[0]; vbY = vb[1]; vbW = vb[2]; vbH = vb[3];
        }

        // 5-geom) SVG geometric primitive viewBox bounds check (catches global coords written into local sub-panel <svg>)
        if (sr.width >= 48 && sr.height >= 48 && out.svg_primitive_overflows.length < 8) {
          var stSvg = getComputedStyle(svg);
          var svgClips = (stSvg.overflow !== "visible" && stSvg.overflowX !== "visible");
          var primTol = svgClips ? Math.max(8, 0.03 * Math.max(vbW, vbH)) : Math.max(24, 0.12 * Math.max(vbW, vbH));
          var svgInv = null;
          try {
            var sCtm = svg.getScreenCTM();
            if (sCtm) svgInv = sCtm.inverse();
          } catch (_eCtm) {}
          var panelLabel = svg.getAttribute("data-panel-id") || svg.getAttribute("class") || ("svg#" + s);
          var geomNodes = svg.querySelectorAll("line, polyline, polygon, path, rect, circle, ellipse");
          for (var gIdx = 0; gIdx < geomNodes.length && out.svg_primitive_overflows.length < 8; gIdx++) {
            var gn = geomNodes[gIdx];
            if (gn.closest && gn.closest("defs, clipPath, mask, marker, pattern, symbol")) continue;
            var gTag = gn.tagName ? gn.tagName.toLowerCase() : "";
            var gs = getComputedStyle(gn);
            if (gs.display === "none" || gs.visibility === "hidden" || parseFloat(gs.opacity) < 0.05) continue;
            var gFill = (gs.fill || "").trim();
            var gStroke = (gs.stroke || "").trim();
            var gSw = parseFloat(gs.strokeWidth) || 0;
            if ((gFill === "none" || gFill === "") && (gStroke === "none" || gStroke === "" || gSw <= 0)) continue;
            var clippedByAnc = false;
            var anc = gn;
            while (anc && anc !== svg) {
              if (anc.getAttribute && anc.getAttribute("clip-path")) { clippedByAnc = true; break; }
              try {
                var aCp = getComputedStyle(anc).clipPath;
                if (aCp && aCp !== "none") { clippedByAnc = true; break; }
              } catch (_eCp) {}
              anc = anc.parentNode;
            }
            if (clippedByAnc) continue;
            var bb = null;
            try { bb = gn.getBBox(); } catch (_eBb) {}
            if (!bb) continue;
            if (bb.width === 0 && bb.height === 0 && gTag !== "line") continue;
            var minX = bb.x, maxX = bb.x + bb.width, minY = bb.y, maxY = bb.y + bb.height;
            if (svgInv) {
              try {
                var nCtm = gn.getScreenCTM();
                if (nCtm) {
                  var m = svgInv.multiply(nCtm);
                  var corners = [
                    [bb.x, bb.y],
                    [bb.x + bb.width, bb.y],
                    [bb.x, bb.y + bb.height],
                    [bb.x + bb.width, bb.y + bb.height]
                  ];
                  minX = Infinity; maxX = -Infinity; minY = Infinity; maxY = -Infinity;
                  for (var ci = 0; ci < 4; ci++) {
                    var tx = m.a * corners[ci][0] + m.c * corners[ci][1] + m.e;
                    var ty = m.b * corners[ci][0] + m.d * corners[ci][1] + m.f;
                    if (tx < minX) minX = tx;
                    if (tx > maxX) maxX = tx;
                    if (ty < minY) minY = ty;
                    if (ty > maxY) maxY = ty;
                  }
                }
              } catch (_eMul) {}
            }
            var over = Math.max(vbX - minX, maxX - (vbX + vbW), vbY - minY, maxY - (vbY + vbH));
            var fullyOut = (maxX < vbX || minX > vbX + vbW || maxY < vbY || minY > vbY + vbH);
            if (fullyOut || over > primTol) {
              out.svg_primitive_overflows.push({
                tag: gTag,
                panel_id: String(panelLabel).slice(0, 28),
                vb: [Math.round(vbX), Math.round(vbY), Math.round(vbW), Math.round(vbH)],
                min_x: Math.round(minX),
                max_x: Math.round(maxX),
                min_y: Math.round(minY),
                max_y: Math.round(maxY),
                over_px: Math.round(over),
                fully_outside: fullyOut
              });
            }
          }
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
          if (effPt < __MIN_SVG_FONT_PT__ && out.svg_small_text.length < 8) {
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
    browser_executable: str | None = None,
    app_paths: AppPaths | None = None,
) -> dict[str, Any]:
    """Run fast headless-Chromium Live-DOM geometry (--geom-check) and print-norm (--norm-check) audit."""
    def _dom_audit_fail(msg: str) -> dict[str, Any]:
        return {
            "ok": False,
            "skipped": False,
            "error": msg,
            "issues": [
                {
                    "code": "dom_audit_failed",
                    "severity": "major",
                    "description": msg,
                }
            ],
        }

    if not html_path.is_file():
        return _dom_audit_fail(f"HTML file not found for Live-DOM audit: {html_path}")
    browser = browser_executable or find_headless_browser(app_paths)
    if not browser:
        return {"ok": True, "skipped": True, "issues": []}

    rendered_html, eff_height_mm = _inject_page_width_and_palette(
        inline_local_images_in_html(html_path.read_text(encoding="utf-8-sig", errors="replace"), html_path.parent),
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
    audit_js = _DOM_AUDIT_JS.replace("__MIN_SVG_FONT_PT__", f"{float(min_printed_font_pt):.2f}")
    if "</body>" in rendered_html:
        audited_html = rendered_html.replace("</body>", audit_js + "\n</body>", 1)
    else:
        audited_html = rendered_html + "\n" + audit_js

    win_w = max(320, int(round(width_mm * 96.0 / 25.4)))
    win_h = max(200, int(round(eff_height_mm * 96.0 / 25.4)))
    stage_dir = Path(tempfile.mkdtemp(prefix="nma_dom_stage_"))
    staged = stage_dir / f"{html_path.stem}.html"
    staged.write_bytes(audited_html.encode("utf-8"))
    themes_src = Path(__file__).resolve().parent / "html_templates" / "themes.css"
    if themes_src.is_file():
        shutil.copy2(themes_src, stage_dir / "themes.css")
    profile_dir = Path(tempfile.mkdtemp(prefix="nma_dom_"))
    stdout_path = profile_dir / "dom_stdout.html"
    stderr_path = profile_dir / "dom_stderr.log"
    returncode = 0
    stderr_tail = ""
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
        # Redirect stdout/stderr to files instead of pipes to prevent Windows Chrome child pipe hangs.
        with stdout_path.open("wb") as out_fp, stderr_path.open("wb") as err_fp:
            proc = subprocess.run(cmd, stdout=out_fp, stderr=err_fp, timeout=30, check=False)
        returncode = int(getattr(proc, "returncode", 0))
        dom_text = stdout_path.read_text(encoding="utf-8", errors="replace") if stdout_path.is_file() else ""
        stderr_tail = stderr_path.read_text(encoding="utf-8", errors="replace")[-300:].strip() if stderr_path.is_file() else ""
    except subprocess.TimeoutExpired as exc:
        return _dom_audit_fail(f"Headless Chromium Live-DOM audit timed out after 30s: {exc}")
    except Exception as exc:
        return _dom_audit_fail(f"Headless Chromium Live-DOM audit failed to execute: {exc}")
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)
        shutil.rmtree(profile_dir, ignore_errors=True)

    if returncode != 0:
        detail = f": {stderr_tail}" if stderr_tail else ""
        return _dom_audit_fail(f"Headless Chromium Live-DOM audit exited with code {returncode}{detail}")

    m = re.search(r'<script[^>]*id="nma-audit-out"[^>]*>(.*?)</script>', dom_text, re.DOTALL | re.IGNORECASE)
    if not m:
        detail = f" (stderr: {stderr_tail})" if stderr_tail else ""
        return _dom_audit_fail(f"Headless Chromium Live-DOM audit produced no nma-audit-out payload{detail}")
    try:
        raw = json.loads(m.group(1))
    except ValueError as exc:
        return _dom_audit_fail(f"Headless Chromium Live-DOM audit returned invalid JSON: {exc}")
    if not isinstance(raw, dict):
        return _dom_audit_fail("Headless Chromium Live-DOM audit returned non-object JSON payload.")

    issues: list[dict[str, Any]] = []
    if raw.get("error"):
        issues.append(
            {
                "code": "dom_audit_failed",
                "severity": "major",
                "description": f"Live-DOM audit script error: {raw.get('error')}",
            }
        )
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
    for spo in raw.get("svg_primitive_overflows") or []:
        vb = spo.get("vb") or [0, 0, 0, 0]
        issues.append(
            {
                "code": "svg_primitive_out_of_viewbox",
                "severity": "major",
                "description": (
                    f"SVG <{spo.get('tag')}> in '{spo.get('panel_id')}' extends outside its viewBox "
                    f"[{vb[0]}..{vb[0] + vb[2]}, {vb[1]}..{vb[1] + vb[3]}] "
                    f"(bounds x=[{spo.get('min_x')}..{spo.get('max_x')}], y=[{spo.get('min_y')}..{spo.get('max_y')}], "
                    f"+{spo.get('over_px')}px). Likely global canvas coordinates were written inside a local sub-panel <svg>; "
                    "use local viewBox coordinates or iso_kit.OrthoPanel."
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
    stamp_html_subject: bool = True,
    pdf_keywords: str | None = None,
    browser_executable: str | None = None,
    app_paths: AppPaths | None = None,
) -> HtmlExportResult:
    """Export an HTML diagram to true vector PDF via headless Chrome/Edge with width metadata and geometry audit."""
    browser = browser_executable or find_headless_browser(app_paths)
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
        inline_local_images_in_html(html_src.read_text(encoding="utf-8-sig", errors="replace"), html_src.parent),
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
    stage_dir = Path(tempfile.mkdtemp(prefix="nma_html_stage_"))
    staged_html = stage_dir / f"{out_pdf.stem}.html"
    staged_html.write_bytes(rendered_html.encode("utf-8"))
    themes_src = Path(__file__).resolve().parent / "html_templates" / "themes.css"
    if themes_src.is_file():
        shutil.copy2(themes_src, stage_dir / "themes.css")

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
        shutil.rmtree(stage_dir, ignore_errors=True)

    # Stamp expected print width metadata; only trim trailing pages when they are visually blank.
    png_target = out_png.resolve() if out_png else out_pdf.with_suffix(".png")
    overflow_pages: list[int] = []
    tmp_pdf = out_pdf.with_name(f".{out_pdf.stem}.{uuid.uuid4().hex[:8]}.meta.pdf")
    try:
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
            if stamp_html_subject:
                meta["subject"] = f"nma:width_mm={width_mm:.2f};palette={palette}"
            elif str(meta.get("subject") or "").startswith("nma:width_mm="):
                meta["subject"] = ""
            if pdf_keywords:
                meta["keywords"] = str(pdf_keywords)
            doc.set_metadata(meta)
            doc.save(str(tmp_pdf))
            doc[0].get_pixmap(dpi=dpi).save(str(png_target))
        replace_with_retry(tmp_pdf, out_pdf)
    finally:
        tmp_pdf.unlink(missing_ok=True)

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
            browser_executable=browser,
            app_paths=app_paths,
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
