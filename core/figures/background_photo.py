"""MCM/ICM Section 1.1 open-licensed background photograph composition & PDF staging."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Sequence

from PIL import Image, ImageOps

from core.figures.policy import PT_PER_MM
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes

BG_CANDIDATES_DIRNAME = "_bg_candidates"
BG_CANDIDATES_INDEX = "candidates.json"


def bg_candidates_dir(ws: WorkspacePaths) -> Path:
    return ws.figures_dir / BG_CANDIDATES_DIRNAME


def load_bg_candidates(ws: WorkspacePaths) -> dict[str, Any]:
    """Read staged open-licensed Section 1.1 background image candidates if present."""
    idx = bg_candidates_dir(ws) / BG_CANDIDATES_INDEX
    if not idx.is_file():
        return {"schema_version": 1, "candidates": []}
    try:
        data = json.loads(idx.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict) and isinstance(data.get("candidates"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"schema_version": 1, "candidates": []}


def compose_background_photo_pdf(
    ws: WorkspacePaths,
    candidate_ids: Sequence[str],
    *,
    fig_id: str = "fig_background",
    width_mm: float = 150.0,
    max_height_mm: float = 105.0,
    border_pt: float = 0.5,
) -> dict[str, Any]:
    """Compose 1 or 2 vetted open-license background photos into a print-ready PDF + preview PNG.

    The resulting PDF is placed at ``work/figures/<fig_id>.pdf`` (with sibling ``.png``)
    so U4 can immediately inspect it through ``mcp_check_figure`` (Vision audit for watermarks,
    blur, and topic relevance) and register it into ``figures/registry.json``.
    """
    import pymupdf

    catalog = load_bg_candidates(ws)
    by_id = {
        str(c.get("candidate_id") or ""): c
        for c in catalog.get("candidates") or []
        if isinstance(c, dict) and c.get("candidate_id")
    }
    chosen: list[dict[str, Any]] = []
    for cid in candidate_ids:
        rec = by_id.get(str(cid).strip())
        if rec is None:
            return {"ok": False, "error": f"Background candidate not found: {cid!r}"}
        local_rel = str(rec.get("local_path") or "").strip()
        img_path = ws.ensure_within_workspace(local_rel) if local_rel else None
        if img_path is None or not img_path.is_file():
            return {"ok": False, "error": f"Candidate image file missing: {local_rel!r}"}
        chosen.append({**rec, "_abs_path": img_path})

    if not chosen or len(chosen) > 2:
        return {"ok": False, "error": "compose_background_photo_pdf requires 1 or 2 candidate_ids."}

    loaded: list[tuple[dict[str, Any], Image.Image]] = []
    for rec in chosen:
        with Image.open(rec["_abs_path"]) as raw_im:
            im = ImageOps.exif_transpose(raw_im).convert("RGB")
            loaded.append((rec, im))

    width_pt = max(140.0, float(width_mm) * PT_PER_MM)
    max_h_pt = max(90.0, float(max_height_mm) * PT_PER_MM)
    gap_pt = 8.0 if len(loaded) == 2 else 0.0
    pad_pt = 2.0

    if len(loaded) == 1:
        _, im = loaded[0]
        iw, ih = max(1, im.width), max(1, im.height)
        draw_w = width_pt - 2 * pad_pt
        draw_h = min(max_h_pt - 2 * pad_pt, draw_w * ih / iw)
        draw_w = min(draw_w, draw_h * iw / ih)
        page_w = draw_w + 2 * pad_pt
        page_h = draw_h + 2 * pad_pt
        rects = [pymupdf.Rect(pad_pt, pad_pt, pad_pt + draw_w, pad_pt + draw_h)]
    else:
        slot_w = (width_pt - 2 * pad_pt - gap_pt) / 2.0
        target_h = min(
            max_h_pt - 2 * pad_pt,
            min(slot_w * max(1, im.height) / max(1, im.width) for _, im in loaded),
        )
        page_w = width_pt
        page_h = target_h + 2 * pad_pt
        rects = [
            pymupdf.Rect(pad_pt, pad_pt, pad_pt + slot_w, pad_pt + target_h),
            pymupdf.Rect(pad_pt + slot_w + gap_pt, pad_pt, pad_pt + 2 * slot_w + gap_pt, pad_pt + target_h),
        ]

    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    out_pdf = ws.figures_dir / f"{fig_id}.pdf"
    out_png = ws.figures_dir / f"{fig_id}.png"

    doc = pymupdf.open()
    try:
        page = doc.new_page(width=page_w, height=page_h)
        for (_, im), rect in zip(loaded, rects):
            if len(loaded) == 2:
                # Center-crop cleanly to uniform slot aspect so paired photos align cleanly
                target_ratio = rect.width / max(1.0, rect.height)
                cur_ratio = im.width / max(1.0, im.height)
                if cur_ratio > target_ratio * 1.03:
                    new_w = max(1, int(im.height * target_ratio))
                    left = (im.width - new_w) // 2
                    im = im.crop((left, 0, left + new_w, im.height))
                elif cur_ratio < target_ratio * 0.97:
                    new_h = max(1, int(im.width / target_ratio))
                    top = (im.height - new_h) // 2
                    im = im.crop((0, top, im.width, top + new_h))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=92, optimize=True)
            page.insert_image(rect, stream=buf.getvalue(), keep_proportion=True)
            if border_pt > 0:
                page.draw_rect(rect, color=(0.75, 0.78, 0.82), width=border_pt)
        pdf_bytes = doc.tobytes(deflate=True)
        png_bytes = page.get_pixmap(dpi=160).tobytes("png")
    finally:
        doc.close()

    atomic_write_bytes(out_pdf, pdf_bytes)
    atomic_write_bytes(out_png, png_bytes)

    return {
        "ok": True,
        "fig_id": fig_id,
        "track": "web_photo",
        "pdf_path": out_pdf.relative_to(ws.root).as_posix(),
        "png_path": out_png.relative_to(ws.root).as_posix(),
        "width_mm": round(page_w / PT_PER_MM, 1),
        "height_mm": round(page_h / PT_PER_MM, 1),
        "attributions": [
            {
                "candidate_id": rec["candidate_id"],
                "title": rec.get("title", ""),
                "creator": rec.get("creator", ""),
                "license": rec.get("license", ""),
                "source": rec.get("source", ""),
                "source_url": rec.get("source_url", ""),
                "suggested_cite_key": rec.get("suggested_cite_key", ""),
                "suggested_ieee_bibitem": rec.get("suggested_ieee_bibitem", ""),
            }
            for rec, _ in loaded
        ],
    }
