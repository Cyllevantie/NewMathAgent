"""Headless Chromium HTML-to-vector-PDF exporter and 40ms geometric PDF quality checker."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pymupdf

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
    error: str = ""


def find_headless_browser() -> str | None:
    """Locate Chrome or Edge on PATH or standard Windows install directories."""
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


def _inject_page_width_and_palette(html_text: str, width_mm: float, height_mm: float, palette: str) -> str:
    page_rule = f"@page {{ size: {width_mm:.1f}mm {height_mm:.1f}mm; margin: 0; }}"
    updated = re.sub(r"@page\s*\{[^}]*\}", page_rule, html_text, count=1)
    if "@page" not in updated:
        updated = updated.replace("</head>", f"<style>{page_rule}</style>\n</head>", 1)
    if palette:
        if 'data-palette="' in updated:
            updated = re.sub(r'data-palette="[^"]*"', f'data-palette="{palette}"', updated, count=1)
        else:
            updated = updated.replace("<body", f'<body data-palette="{palette}"', 1)

    # Rewrite relative katex/ asset paths to absolute file:// URIs so HTML stored anywhere in work/ renders offline.
    kd = _katex_dir()
    if has_local_katex():
        katex_uri = kd.as_uri().rstrip("/")
        updated = updated.replace('href="katex/', f'href="{katex_uri}/')
        updated = updated.replace('src="katex/', f'src="{katex_uri}/')
        if "katex.min.css" not in updated and ("$" in updated or "math-tex" in updated):
            katex_head = (
                f'<link rel="stylesheet" href="{katex_uri}/katex.min.css" />\n'
                f'<script src="{katex_uri}/katex.min.js"></script>\n'
                f'<script src="{katex_uri}/contrib/auto-render.min.js"></script>\n'
            )
            updated = updated.replace("</head>", katex_head + "</head>", 1)
        if "renderMathInElement" not in updated and "katex.min.js" in updated:
            katex_boot = (
                "<script>document.addEventListener('DOMContentLoaded',function(){"
                "if(window.renderMathInElement){renderMathInElement(document.body,{"
                "delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],"
                "throwOnError:false});}});</script>\n"
            )
            updated = updated.replace("</body>", katex_boot + "</body>", 1)
    return updated


def check_pdf_geometry(
    pdf_path: Path,
    *,
    expected_width_mm: float | None = None,
    min_printed_font_pt: float = 8.0,
) -> dict[str, Any]:
    """Perform a fast ~40ms geometric audit on a figure PDF: printed font size, clipping, and text overlap."""
    if not pdf_path.is_file():
        return {"ok": False, "error": f"PDF not found: {pdf_path}", "issues": []}

    issues: list[dict[str, Any]] = []
    with pymupdf.open(str(pdf_path)) as doc:
        if len(doc) == 0:
            return {"ok": False, "error": "PDF has 0 pages", "issues": []}
        page = doc[0]
        rect = page.rect
        width_mm = rect.width / _PT_PER_MM
        height_mm = rect.height / _PT_PER_MM
        scale = (expected_width_mm / width_mm) if (expected_width_mm and width_mm > 1.0) else 1.0

        min_font = 999.0
        min_math_script = 999.0
        span_boxes: list[tuple[tuple[float, float, float, float], str]] = []
        text_dict = page.get_text("dict")
        for block in text_dict.get("blocks") or []:
            if block.get("type") != 0:
                continue
            for line in block.get("lines") or []:
                for span in line.get("spans") or []:
                    raw_txt = str(span.get("text") or "")
                    txt = re.sub(r"[\u200b\u200c\u200d\ufeff]+", "", raw_txt).strip()
                    if not txt:
                        continue
                    size_pt = float(span.get("size") or 0.0) * scale
                    font_name = str(span.get("font") or "")
                    is_math_script = font_name.startswith("KaTeX_") and len(txt) <= 8 and size_pt < min_printed_font_pt
                    if size_pt > 0.1:
                        if is_math_script:
                            min_math_script = min(min_math_script, size_pt)
                        else:
                            min_font = min(min_font, size_pt)
                    bbox = tuple(float(v) for v in span.get("bbox") or (0, 0, 0, 0))
                    # Ignore decorative arrow glyphs and math scripts for pairwise text overlap checks.
                    if len(txt) >= 2 and not font_name.startswith("KaTeX_"):
                        span_boxes.append((bbox, txt))
                    if bbox[0] < -1.0 or bbox[1] < -1.0 or bbox[2] > rect.width + 1.5 or bbox[3] > rect.height + 1.5:
                        issues.append(
                            {
                                "code": "edge_clipping",
                                "severity": "major",
                                "description": f"Text '{txt[:24]}' extends outside page bounds.",
                            }
                        )

        if min_font < 999.0 and min_font < min_printed_font_pt:
            issues.append(
                {
                    "code": "font_too_small",
                    "severity": "major",
                    "description": f"Printed minimum font {min_font:.2f}pt is below {min_printed_font_pt:.1f}pt at {expected_width_mm or width_mm:.1f}mm width.",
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

        # Pairwise text bounding-box overlap check (ignore negligible sub-pixel touching).
        overlap_count = 0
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
                        overlap_count += 1
                        if overlap_count <= 5:
                            issues.append(
                                {
                                    "code": "text_overlap",
                                    "severity": "major",
                                    "description": f"Text '{span_boxes[i][1][:20]}' overlaps '{span_boxes[j][1][:20]}'.",
                                }
                            )

    return {
        "ok": len(issues) == 0,
        "width_mm": round(width_mm, 2),
        "height_mm": round(height_mm, 2),
        "min_font_pt": round(min_font, 2) if min_font < 999.0 else 0.0,
        "issues": issues,
    }


def export_html_to_pdf(
    html_path: Path,
    out_pdf: Path,
    *,
    width_mm: float = 160.0,
    height_mm: float = 65.0,
    palette: str = "blue",
    out_png: Path | None = None,
    dpi: int = 200,
) -> HtmlExportResult:
    """Export an HTML diagram to true vector PDF via headless Chrome/Edge with width metadata and geometry audit."""
    browser = find_headless_browser()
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
    rendered_html = _inject_page_width_and_palette(
        html_src.read_text(encoding="utf-8"), width_mm=width_mm, height_mm=height_mm, palette=palette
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
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-sync",
                "--disable-crash-reporter",
                "--disable-breakpad",
                f"--user-data-dir={profile_dir}",
                "--no-pdf-header-footer",
                "--virtual-time-budget=2000",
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
                    height_mm=float(height_mm),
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
    return HtmlExportResult(
        ok=True,
        pdf_path=str(out_pdf),
        png_path=str(png_target),
        width_mm=float(geom.get("width_mm") or width_mm),
        height_mm=float(geom.get("height_mm") or height_mm),
        min_font_pt=float(geom.get("min_font_pt") or 0.0),
        geometry_issues=list(geom.get("issues") or []),
    )
