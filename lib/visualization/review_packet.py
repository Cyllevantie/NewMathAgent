# -*- coding: utf-8 -*-
"""Independent PDF/SVG + source_data + layout evidence packet for stage 8."""
from __future__ import annotations

import copy
import csv
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Sequence

from .evidence import audit, load, path_in, write_json

SVG_NS = "{http://www.w3.org/2000/svg}"


def _read_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _norm_label(text: str) -> str:
    return " ".join(str(text or "").split())


def inspect_artifacts(svg_path: str | Path | None,
                      pdf_path: str | Path | None) -> dict:
    """Extract rendered text labels, vector/raster body counts, and PDF bounds."""
    svg_p = Path(svg_path) if svg_path is not None else None
    pdf_p = Path(pdf_path) if pdf_path is not None else None

    svg_inspected = False
    texts: list[str] = []
    plot_path_count = 0
    plot_path_styles: list[str] = []
    svg_image_count = 0
    if svg_p is not None and svg_p.is_file():
        try:
            root = ET.parse(svg_p).getroot()
        except (ET.ParseError, OSError):
            svg_inspected = False
        else:
            svg_inspected = True
            texts = [
                lbl for node in root.iter(SVG_NS + "text")
                if (lbl := "".join(node.itertext()).strip())
            ]
            styles_seen: set[str] = set()
            for node in root.iter(SVG_NS + "path"):
                if "clip-path" in node.attrib:
                    plot_path_count += 1
                    style = str(node.get("style", "") or "").strip()
                    if style and ("fill:" in style or "stroke:" in style):
                        styles_seen.add(style)
            plot_path_styles = sorted(styles_seen)[:12]
            svg_image_count = sum(1 for _ in root.iter(SVG_NS + "image"))

    pdf_inspected = False
    pdf_inspector = "none"
    spans: list[tuple[str, float, object]] = []
    outside_pdf_labels: list[str] = []
    pdf_drawing_count: int | None = None
    pdf_image_count: int | None = None

    if pdf_p is not None and pdf_p.is_file():
        pymupdf = None
        try:
            import pymupdf as _pm  # type: ignore
            pymupdf = _pm
            pdf_inspector = "pymupdf"
        except ImportError:
            try:
                import fitz as _pm  # type: ignore
                pymupdf = _pm
                pdf_inspector = "fitz"
            except ImportError:
                pdf_inspector = "unavailable"
        if pymupdf is not None:
            try:
                with pymupdf.open(pdf_p) as pdf:
                    pdf_inspected = True
                    if len(pdf) > 0:
                        page = pdf[0]
                        spans = [
                            (s["text"].strip(), float(s["size"]), pymupdf.Rect(s["bbox"]))
                            for block in page.get_text("dict").get("blocks", [])
                            if "lines" in block
                            for line in block["lines"]
                            for s in line.get("spans", [])
                            if str(s.get("text") or "").strip()
                        ]
                        rect = page.rect
                        outside_pdf_labels = [
                            lbl for lbl, _, box in spans
                            if (box.x0 < rect.x0 - 1.0 or box.y0 < rect.y0 - 1.0
                                or box.x1 > rect.x1 + 1.0 or box.y1 > rect.y1 + 1.0)
                        ]
                        pdf_drawing_count = len(page.get_drawings())
                        pdf_image_count = len(page.get_images())
                    else:
                        pdf_drawing_count = 0
                        pdf_image_count = 0
            except Exception:
                pdf_inspected = False
                spans = []
                outside_pdf_labels = []
                pdf_drawing_count = None
                pdf_image_count = None

    pdf_texts = Counter(_norm_label(lbl) for lbl, _, _ in spans if _norm_label(lbl))
    svg_texts = Counter(_norm_label(lbl) for lbl in texts if _norm_label(lbl))
    if svg_inspected and pdf_inspected:
        only_in_pdf = list((pdf_texts - svg_texts).elements())
        only_in_svg = list((svg_texts - pdf_texts).elements())
    else:
        only_in_pdf = []
        only_in_svg = []

    has_visual_body = (
        plot_path_count > 0
        or svg_image_count > 0
        or (pdf_drawing_count or 0) > 0
        or (pdf_image_count or 0) > 0
    )
    empty_body = bool((svg_inspected or pdf_inspected) and not has_visual_body)
    min_pdf_pt = round(min((sz for _, sz, _ in spans), default=0.0), 2) if spans else None

    return {
        "svg_inspected": svg_inspected,
        "pdf_inspected": pdf_inspected,
        "pdf_inspector": pdf_inspector,
        "labels": texts,
        "pdf_label_count": len(spans) if pdf_inspected else None,
        "min_pdf_pt": min_pdf_pt,
        "outside_pdf_labels": outside_pdf_labels,
        "only_in_pdf": only_in_pdf,
        "only_in_svg": only_in_svg,
        "plot_path_count": plot_path_count,
        "plot_path_styles": plot_path_styles,
        "svg_image_count": svg_image_count,
        "pdf_drawing_count": pdf_drawing_count,
        "pdf_image_count": pdf_image_count,
        "empty_body": empty_body,
    }


def _summarize_source_data(root: Path, meta: dict | None) -> dict:
    summary: dict = {}
    if not isinstance(meta, dict):
        return summary
    source_data = meta.get("source_data")
    if not isinstance(source_data, dict):
        return summary
    for panel_id, rel in sorted(source_data.items()):
        try:
            csv_path = path_in(root, str(rel))
        except ValueError:
            continue
        if not csv_path.is_file():
            summary[str(panel_id)] = {"path": str(rel), "missing": True}
            continue
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            headers = next(reader, [])
            mins: dict[str, float] = {}
            maxs: dict[str, float] = {}
            rows = 0
            for row in reader:
                rows += 1
                if rows <= 5000:
                    for col, cell in zip(headers, row):
                        try:
                            val = float(cell)
                        except (TypeError, ValueError):
                            continue
                        if not math.isfinite(val):
                            continue
                        mins[col] = val if col not in mins else min(mins[col], val)
                        maxs[col] = val if col not in maxs else max(maxs[col], val)
        ranges = {
            col: [round(mins[col], 6), round(maxs[col], 6)]
            for col in headers if col in mins
        }
        summary[str(panel_id)] = {
            "path": str(rel),
            "rows": rows,
            "columns": list(headers),
            "numeric_ranges": ranges,
        }
    return summary


def _expected_design_for(fmap: dict, pplan: dict, fid: str) -> tuple[dict, dict] | None:
    raw = next((copy.deepcopy(row) for row in (fmap.get("figures") or [])
                if isinstance(row, dict) and row.get("figure_id") == fid), None)
    plan = next((copy.deepcopy(row) for row in (pplan.get("figures") or [])
                 if isinstance(row, dict) and row.get("figure_id") == fid), None)
    if raw is None or plan is None:
        return None
    raw_by_id = {
        str(panel.get("panel_id")): panel
        for panel in (raw.get("panels") or [])
        if isinstance(panel, dict) and panel.get("panel_id") is not None
    }
    for panel in plan.get("panels") or []:
        if not isinstance(panel, dict):
            continue
        raw_panel = raw_by_id.get(str(panel.get("panel_id") or "")) or {}
        override = raw_panel.get("panel_rect_mm") or raw_panel.get("trial_rect_mm")
        if isinstance(override, (list, tuple)) and len(override) == 4:
            panel["rect_mm"] = [float(v) for v in override]
    return raw, plan


def _stale_designs(root: Path) -> set[str]:
    design_dir = root / "figures" / "design"
    if not design_dir.is_dir():
        return set()
    files = sorted(design_dir.glob("*.json"))
    if not files:
        return set()
    fmap = _read_json(root / "reports" / "figure_map.json") or {}
    pplan = _read_json(root / "reports" / "panel_plan.json") or {}
    stale: set[str] = set()
    for path in files:
        fid = path.stem
        stored = _read_json(path)
        expected = _expected_design_for(fmap, pplan, fid)
        if stored is None or expected is None:
            stale.add(fid)
            continue
        raw, plan = expected
        if stored.get("figure") != raw or stored.get("plan") != plan:
            stale.add(fid)
    return stale


def figure_evidence(root: Path, manifest_figures: dict, fid: str, *,
                    stale_designs: set[str] | None = None) -> dict:
    """Assemble per-figure rendered, layout, and source_data evidence."""
    root = Path(root).resolve()
    entry = manifest_figures.get(fid)
    if not isinstance(entry, dict):
        return {"figure_id": fid, "registered": False}
    svg = path_in(root, f"figures/{fid}.svg")
    pdf = path_in(root, f"figures/{fid}.pdf")
    meta = _read_json(path_in(root, f"figures/{fid}.meta.json"))
    layout = _read_json(path_in(root, f"reports/FIGURE_LAYOUT_{fid}.json"))
    design_path = path_in(root, f"figures/design/{fid}.json")
    stale_set = stale_designs if stale_designs is not None else set()
    rendered = inspect_artifacts(svg, pdf) if (svg.is_file() or pdf.is_file()) else None
    layout_summary = None
    if layout is not None:
        layout_summary = {
            "warnings": layout.get("warnings") or [],
            "outside_text_count": layout.get("outside_text_count"),
            "layout_text_count": len(layout.get("layout_text") or []),
        }
    meta_summary = None
    if meta is not None:
        meta_summary = {
            "language": meta.get("language"),
            "width_mm": meta.get("width_mm"),
            "counts": meta.get("counts"),
            "intervals": meta.get("intervals"),
            "exclusions": meta.get("exclusions"),
            "outside_warnings": meta.get("outside_warnings"),
        }
    return {
        "figure_id": fid,
        "registered": True,
        "included": bool(entry.get("included", True)),
        "claim": entry.get("claim"),
        "caption": entry.get("caption"),
        "files": list(entry.get("artifacts") or []),
        "size_mm": [entry.get("width_mm"), entry.get("height_mm")],
        "auto_issues": list(entry.get("auto_issues") or []),
        "review_status": (entry.get("review") or {}).get("status"),
        "design_locked": design_path.is_file(),
        "design_stale": fid in stale_set,
        "rendered_evidence": rendered,
        "layout_telemetry": layout_summary,
        "meta_summary": meta_summary,
        "source_data_summary": _summarize_source_data(root, meta),
    }


def build_review_packet(root: str | Path, *,
                        figure_ids: Sequence[str] | None = None,
                        write_path: str | Path | None = None) -> dict:
    """Collect full mechanical + PDF/SVG/source_data review evidence for stage 8."""
    root_path = Path(root).resolve()
    audit_issues = audit(root_path)
    try:
        manifest = load(root_path)
        manifest_figures = manifest.get("figures") or {}
    except (OSError, ValueError):
        manifest_figures = {}
    stale_designs = _stale_designs(root_path)
    if figure_ids is None:
        targets = sorted(manifest_figures)
    else:
        targets = list(dict.fromkeys(str(fid) for fid in figure_ids))
    figures = [
        figure_evidence(root_path, manifest_figures, fid, stale_designs=stale_designs)
        for fid in targets
    ]
    empty_body_figures = [
        fig["figure_id"] for fig in figures
        if fig.get("included", True)
        and isinstance(fig.get("rendered_evidence"), dict)
        and fig["rendered_evidence"].get("empty_body")
    ]
    outside_label_figures = [
        fig["figure_id"] for fig in figures
        if fig.get("included", True)
        and isinstance(fig.get("rendered_evidence"), dict)
        and fig["rendered_evidence"].get("outside_pdf_labels")
    ]
    packet_flags = {
        "empty_body_figures": empty_body_figures,
        "outside_label_figures": outside_label_figures,
        "stale_design_figures": sorted(stale_designs),
    }
    ok = (
        not audit_issues
        and not stale_designs
        and not empty_body_figures
    )
    payload = {
        "schema_version": 1,
        "ok": ok,
        "mechanical": {
            "ok": not audit_issues,
            "issues": audit_issues,
        },
        "packet_flags": packet_flags,
        "figures": figures,
    }
    if write_path is not None:
        out_p = Path(write_path)
        target = out_p if out_p.is_absolute() else path_in(root_path, str(out_p))
        write_json(target, payload)
    return payload


def hard_issues(root: str | Path) -> list[str]:
    """Return hard stage-8 gate failures from rendered packet inspection."""
    root_path = Path(root).resolve()
    stale_designs = _stale_designs(root_path)
    manifest_path = root_path / "figures" / "manifest.json"
    manifest_figures: dict = {}
    if manifest_path.is_file():
        try:
            manifest = load(root_path)
            if isinstance(manifest, dict) and isinstance(manifest.get("figures"), dict):
                manifest_figures = manifest["figures"]
        except (OSError, ValueError):
            manifest_figures = {}
    if not manifest_figures and not stale_designs:
        return []
    out: list[str] = []
    for fid in sorted(stale_designs):
        out.append(
            f"figure_design stale: {fid}（figures/design/{fid}.json 与当前 "
            "figure_map/panel_plan 不一致，请重渲该图）"
        )
    for fid, entry in sorted(manifest_figures.items()):
        if not isinstance(entry, dict) or not entry.get("included", True):
            continue
        svg = path_in(root_path, f"figures/{fid}.svg")
        pdf = path_in(root_path, f"figures/{fid}.pdf")
        if not (svg.is_file() or pdf.is_file()):
            continue
        rendered = inspect_artifacts(svg, pdf)
        if rendered.get("empty_body"):
            out.append(
                f"figure_empty_body: {fid}（渲染产物 SVG/PDF 仅含文字或空白画布，"
                "无有效图形/图像体）"
            )
    return list(dict.fromkeys(out))
