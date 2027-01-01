"""Fast 40ms PyMuPDF geometric audit for vector figure PDFs (fonts, clipping, overlap, strokes, cutouts)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pymupdf

from core.figures.policy import MIN_DATA_FIGURE_FONT_PT, MIN_HTML_DIAGRAM_FONT_PT

_PT_PER_MM = 72.0 / 25.4
_HTML_DIAGRAM_MIN_PRINTED_FONT_PT = MIN_HTML_DIAGRAM_FONT_PT
_MATH_FONT_PREFIXES: tuple[str, ...] = (
    "KaTeX_",
    "STIX",
    "CMMI",
    "CMSY",
    "CMEX",
    "CMR",
    "MSAM",
    "MSBM",
    "EUFM",
    "RSFS",
    "DejaVuMath",
    "LatinModernMath",
    "TeXGyre",
    "LMROMAN",
    "LMRoman",
    "LMMath",
    "CambriaMath",
    "NewComputerModernMath",
    "XITSMath",
    "AsanaMath",
)
_MATH_FONT_PREFIXES_LOWER: tuple[str, ...] = tuple(p.lower() for p in _MATH_FONT_PREFIXES)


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
    words = re.findall(r"[A-Za-z]{3,}", s)
    return len(words) == 0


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
            else (_HTML_DIAGRAM_MIN_PRINTED_FONT_PT if is_html_diagram else MIN_DATA_FIGURE_FONT_PT)
        )
        page = doc[0]
        rect = page.rect
        width_mm = rect.width / _PT_PER_MM
        height_mm = rect.height / _PT_PER_MM
        scale = (expected_width_mm / width_mm) if (expected_width_mm and width_mm > 1.0) else 1.0

        min_font = 999.0
        min_math_script = 999.0
        span_boxes: list[tuple[tuple[float, float, float, float], str]] = []
        line_boxes: list[tuple[tuple[float, float, float, float], str, int, int, bool, bool]] = []
        stroke_text_boxes: list[tuple[tuple[float, float, float, float], str]] = []

        text_dict = page.get_text("dict")
        for bi, block in enumerate(text_dict.get("blocks") or []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines") or []:
                line_spans = []
                line_colors: dict[int, int] = {}
                line_is_katex = True
                line_is_math_script = True
                for span in line.get("spans") or []:
                    raw_txt = str(span.get("text") or "")
                    txt = re.sub(r"[\u200b\u200c\u200d\ufeff]+", "", raw_txt).strip()
                    if not txt:
                        continue
                    size_pt = float(span.get("size") or 0.0) * scale
                    font_name = str(span.get("font") or "")
                    font_base = font_name.split("+", 1)[1] if "+" in font_name else font_name
                    font_base_low = font_base.lower()
                    is_katex = font_base.startswith("KaTeX_")
                    is_math_font = is_katex or font_base_low.startswith(_MATH_FONT_PREFIXES_LOWER)
                    if not is_katex:
                        line_is_katex = False
                    is_math_script = is_math_font and len(txt) <= 8 and size_pt < eff_min_printed_font_pt
                    if not is_math_script:
                        line_is_math_script = False
                    if size_pt > 0.1:
                        if is_math_script:
                            min_math_script = min(min_math_script, size_pt)
                        else:
                            min_font = min(min_font, size_pt)
                    bbox = tuple(float(v) for v in span.get("bbox") or (0, 0, 0, 0))
                    line_spans.append((bbox, txt, size_pt))
                    col_int = int(span.get("color") or 0)
                    line_colors[col_int] = line_colors.get(col_int, 0) + len(txt)
                    if len(txt) >= 2 and not is_katex and not is_math_script:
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
                    if not _is_math_fragment_text(ltxt) and not line_is_math_script:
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
                    oy_same = min(ay1, by1) - max(ay0, by0)
                    if oy_same / max(1.0, min(ah, max(1.0, by1 - by0))) < 0.60:
                        continue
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
                if h > 1.8 * w:
                    core = (ax0 + 0.08 * w, ay0 + 0.12 * h, ax1 - 0.08 * w, ay1 - 0.12 * h)
                else:
                    core = (ax0 + 0.18 * w, ay0 + 0.28 * h, ax1 - 0.18 * w, ay1 - 0.28 * h)
                if core[0] >= core[2] or core[1] >= core[3]:
                    continue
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
