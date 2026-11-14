#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Soft panel-aspect policy: match the chart type to its slot shape.

The layout modes can express any mosaic, but a slot that is merely available
is not automatically a good fit.  A raincloud stretched to full width, a
single-series line in a 4:1 strip, or a six-cell table owning half the canvas
all read as "empty" even when every element is legal.  This checker reports
those mismatches; it never fails.

Rules:
  distribution family, width/height > 2.0   -> distribution_too_wide
  single-series line, width/height > 3.0    -> single_line_too_flat
  line family, width/height < 0.55          -> line_too_tall
  kind=table, table-bbox share > 0.32      -> sparse_table_large
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from custom_panels import family_of as custom_family
except ModuleNotFoundError:
    from director.custom_panels import family_of as custom_family

SINGLE_SERIES_ATLAS = {"D28", "D29", "D38", "D69", "D95"}
LINE_FAMILIES = {"line"}
DISTRIBUTION_FAMILY = "distribution"


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _taxonomy(root: Path) -> dict[str, str]:
    path = root / "skills" / "research-figures" / "atlas" / "taxonomy.json"
    data = _load(path)
    return {str(row.get("index")): str(row.get("family") or "")
            for row in (data.get("figures") or [])
            if isinstance(row, dict) and row.get("index")}


def _series_count(panel: dict) -> int:
    series = (panel.get("field_map") or {}).get("series")
    if isinstance(series, dict):
        y = series.get("y")
        if isinstance(y, list):
            return len(y)
        return 1 if y else 0
    if isinstance(series, list):
        return len(series)
    return 1 if series else 0


def check(map_doc: dict, plan_doc: dict, family_of: dict[str, str]) -> dict:
    plans = {str(f.get("figure_id")): f for f in plan_doc.get("figures") or []
             if isinstance(f, dict)}
    advisories = []
    counts = {"panels": 0, "by_code": {}}

    def add(code: str, where: str, message: str) -> None:
        advisories.append({"code": code, "where": where, "message": message})
        counts["by_code"][code] = counts["by_code"].get(code, 0) + 1

    for figure in map_doc.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "")
        plan = plans.get(fid) or {}
        width = float(plan.get("width_mm") or figure.get("width_mm") or 0)
        height = float(plan.get("height_mm") or figure.get("height_mm") or 0)
        canvas = width * height
        plan_panels = {str(p.get("panel_id")): p
                       for p in plan.get("panels") or [] if isinstance(p, dict)}
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            rect = (plan_panels.get(str(panel.get("panel_id"))) or {}).get("rect_mm")
            if not isinstance(rect, list) or len(rect) != 4:
                continue
            w, h = float(rect[2]), float(rect[3])
            if w <= 0 or h <= 0:
                continue
            counts["panels"] += 1
            atlas = str(panel.get("atlas") or "")
            family = family_of.get(atlas, "") or custom_family(atlas)
            aspect = w / h
            where = f"{fid}·{panel.get('panel_id')}·{atlas}"
            if family == DISTRIBUTION_FAMILY and aspect > 2.0:
                add("distribution_too_wide", where,
                    f"分布面板 {w:.0f}×{h:.0f} mm（宽高比 {aspect:.1f}）过宽；"
                    "云雨/小提琴适合小格，改上1下2 或左1右2 的小位")
            if atlas in SINGLE_SERIES_ATLAS and _series_count(panel) <= 1 \
                    and aspect > 3.0:
                add("single_line_too_flat", where,
                    f"单序列折线 {w:.0f}×{h:.0f} mm（宽高比 {aspect:.1f}）过扁；"
                    "改上2下1/左右并排，或加第二条序列/注释")
            if family in LINE_FAMILIES and aspect < 0.55:
                add("line_too_tall", where,
                    f"折线面板 {w:.0f}×{h:.0f} mm（宽高比 {aspect:.1f}）过瘦高；"
                    "N 点很少时会拉成竖线，改上2下1 或左右并排")
            options = panel.get("options") or {}
            if str(options.get("kind") or "") == "table" and canvas > 0:
                bbox = options.get("table_bbox")
                share = (w * h) / canvas
                if isinstance(bbox, list) and len(bbox) == 4:
                    share *= float(bbox[2]) * float(bbox[3])
                if share > 0.32:
                    add("sparse_table_large", where,
                        f"表格占画布 {share:.0%}；4–6 格的表不需要这么大，"
                        "缩表位或补表头/单位/注释把它撑起来")
    return {"checker": "panel_aspect", "ok": True,
            "issues": [], "advisories": advisories, "counts": counts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--plan", required=True, dest="plan_path")
    ap.add_argument("--root", default=".")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        root = Path(args.root)
        result = check(_load(Path(args.map_path)), _load(Path(args.plan_path)),
                       _taxonomy(root))
    except (OSError, ValueError) as exc:
        result = {"checker": "panel_aspect", "ok": False,
                  "issues": [str(exc)], "advisories": [], "counts": {}}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
