#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""⑦'s own visual-quality gate, before ⑧ sees the figures.

The mechanical checks here are deliberately narrow and reproducible:

* a registered figure may not carry ``auto_issues`` (missing legend, text
  overlap, low resolution, ...);
* a spec may not switch its legend off;
* a D72/D141 panel with an unused categorical field must colour by it
  instead of leaving every bar default-blue;
* a dense scatter may not pin an oversized explicit marker/line;
* a grid with an incomplete last row must centre that row.

People still have to open the PNG at final size.  This checker exists so ⑦
cannot hand ⑧ a figure whose obvious key/colour/density/layout defect is
already visible from the spec and render metadata.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_panel_plan import _grid_gap_y, _layout_rects  # noqa: E402
# build_panel_plan imports atlas_runtime, which prepends the data-figures
# scripts directory; put director back in front so ``build_specs`` is this
# package's claim-first builder, not the older bundle-first script.
if str(HERE) not in sys.path or sys.path[0] != str(HERE):
    sys.path.insert(0, str(HERE))
try:  # package import avoids a cached data-figures `build_specs` module
    from director.build_specs import _unused_categorical  # noqa: E402
except ImportError:  # direct script execution from this directory
    from build_specs import _unused_categorical  # noqa: E402

MARKER_TEMPLATES = {"D49": "point_size", "D122": "size", "D07": "point_size"}
DENSE_COUNT = 200
DENSE_MARKER_LIMIT = {"D49": 10.0, "D122": 10.0, "D07": 4.0}
DENSE_LINE_LIMIT = {"D07": 1.2}


def _load(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _count_from_meta(meta: dict, panel_id: str) -> int | None:
    counts = meta.get("counts")
    if isinstance(counts, dict):
        value = counts.get(panel_id)
        if isinstance(value, (int, float)):
            return int(value)
    sources = meta.get("source_data")
    if isinstance(sources, dict):
        rel = sources.get(panel_id)
        if isinstance(rel, str):
            path = Path(meta.get("_root") or "") / rel if meta.get("_root") else None
            if path and path.is_file():
                try:
                    with path.open("r", encoding="utf-8-sig", newline="") as fh:
                        return max(0, sum(1 for _ in csv.reader(fh)) - 1)
                except OSError:
                    return None
    return None


def _project_root(path: str | None) -> Path | None:
    """Walk up to the directory that owns ``reports/``."""
    if not path:
        return None
    current = Path(path).resolve()
    for parent in (current.parent, *current.parents):
        if parent.name.lower() == "reports":
            return parent.parent
    return current.parent


def _root_from(args) -> Path:
    if args.root and args.root != ".":
        return Path(args.root)
    return _project_root(args.claims) or _project_root(args.map_path) or Path(".")


def _check_manifest(root: Path, issues: list[str], advisories: list[str]) -> None:
    path = root / "figures" / "manifest.json"
    if not path.is_file():
        advisories.append("figures/manifest.json 尚未生成；登记后再做渲染后目检")
        return
    figures = _load(path).get("figures") or {}
    if not isinstance(figures, dict):
        issues.append("figures/manifest.json 的 figures 不是对象")
        return
    for fid, entry in sorted(figures.items()):
        if not isinstance(entry, dict):
            continue
        for item in entry.get("auto_issues") or []:
            issues.append(f"{fid}: 自动检查未通过：{item}")


def _check_specs(root: Path, issues: list[str], advisories: list[str]) -> None:
    spec_dir = root / "figures" / "spec"
    if not spec_dir.is_dir():
        return
    for path in sorted(spec_dir.glob("*.json")):
        spec = _load(path)
        fid = str(spec.get("figure_id") or path.stem)
        if spec.get("figure_legend"):
            issues.append(
                f"{fid}: spec.figure_legend 是整图级图例；图例必须放在对应面板上方")
        panels = [p for p in (spec.get("panels") or []) if isinstance(p, dict)]
        meta = _load(root / "figures" / f"{fid}.meta.json")
        meta["_root"] = str(root)
        for panel in panels:
            pid = str(panel.get("panel_id") or "?")
            options = panel.get("options") or {}
            if options.get("legend") is False:
                issues.append(f"{fid}/{pid}: spec 把图例关掉了；图例是编码的一部分")
            atlas = str(panel.get("atlas") or "")
            if atlas in {"D72", "D141"}:
                unused = _unused_categorical(root, panel)
                if unused:
                    has_color = (options.get("color_by") is not None
                                 or options.get("colors") is not None
                                 or options.get("color_map")
                                 or spec.get("color_map"))
                    if not has_color:
                        issues.append(
                            f"{fid}/{pid}: {atlas} 的字段 {unused[0]!r} 有 "
                            f"{len(set(unused[1]))} 组分类值，但 bars 没有 color_by/"
                            "colors/color_map；不同物理量会全部落成默认蓝")
            key = MARKER_TEMPLATES.get(atlas)
            if not key:
                continue
            count = _count_from_meta(meta, pid)
            if count is None:
                continue
            if count < DENSE_COUNT:
                continue
            size = options.get(key)
            if size is not None:
                try:
                    too_big = float(size) > DENSE_MARKER_LIMIT[atlas]
                except (TypeError, ValueError):
                    too_big = False
                if too_big:
                    issues.append(
                        f"{fid}/{pid}: {count} 个点仍显式使用 {key}={size}；"
                        "稠密散点会糊成一坨，交给模板按点数缩放或写更小的值")
            line_limit = DENSE_LINE_LIMIT.get(atlas)
            if line_limit is not None:
                for line_key in ("median_lw", "line_width", "pair_lw"):
                    value = options.get(line_key)
                    if value is None:
                        continue
                    try:
                        too_thick = float(value) > line_limit
                    except (TypeError, ValueError):
                        too_thick = False
                    if too_thick:
                        issues.append(
                            f"{fid}/{pid}: {count} 个点仍显式使用 {line_key}={value}；"
                            "线会压过点，稠密配对图应减小线宽")


def _check_layout(root: Path, issues: list[str]) -> None:
    map_doc = _load(root / "reports" / "figure_map.json")
    plan_doc = _load(root / "reports" / "panel_plan.json")
    figures = [f for f in (map_doc.get("figures") or []) if isinstance(f, dict)]
    plans = {str(f.get("figure_id")): f for f in (plan_doc.get("figures") or [])
             if isinstance(f, dict)}
    for figure in figures:
        fid = str(figure.get("figure_id") or "")
        layout = figure.get("layout") if isinstance(figure.get("layout"), dict) else {}
        if layout.get("mode") != "grid":
            continue
        if layout.get("last_row_full", True) is not False:
            continue
        if str(figure.get("layout_exception") or "").strip():
            continue
        raw_panels = [p for p in (figure.get("panels") or []) if isinstance(p, dict)]
        if not raw_panels:
            continue
        columns = int(layout.get("columns") or 2)
        if columns < 1 or len(raw_panels) % columns == 0:
            continue
        layout = dict(layout)
        if "gap_y_mm" not in layout:
            layout["gap_y_mm"] = _grid_gap_y(
                raw_panels, float(layout.get("gap_mm", 10.0)), columns)
        expected = _layout_rects(
            raw_panels, float(figure.get("width_mm") or 160.0),
            float(figure.get("height_mm") or 100.0), layout, {}, {})
        plan = plans.get(fid) or {}
        actual = {str(p.get("panel_id")): p.get("rect_mm")
                  for p in (plan.get("panels") or []) if isinstance(p, dict)}
        for panel, want in zip(raw_panels, expected):
            pid = str(panel.get("panel_id") or "")
            got = actual.get(pid)
            if not isinstance(got, (list, tuple)) or len(got) != 4:
                continue
            if any(abs(float(a) - float(b)) > 0.75
                   for a, b in zip(got, want)):
                issues.append(
                    f"{fid}/{pid}: grid 的不完整末行没有居中；"
                    f"plan rect={got}, 生成器期望={[round(float(v), 2) for v in want]}")
                break


def check(root: str | Path = ".") -> dict:
    root = Path(root)
    issues: list[str] = []
    advisories: list[str] = []
    _check_manifest(root, issues, advisories)
    _check_specs(root, issues, advisories)
    _check_layout(root, issues)
    return {
        "checker": "visual_quality",
        "issues": issues,
        "advisories": advisories,
        "issue_count": len(issues),
        "ok": not issues,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--claims")
    ap.add_argument("--map", dest="map_path")
    ap.add_argument("--out")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    result = check(_root_from(args))
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    elif not args.quiet:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
