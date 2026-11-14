#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Print-size audit for synth IR panels.

Uses the same rows the source CSV would export, so the check is about what is
actually drawn, not a guessed shape.  It does not render an image.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import synthesis_ir as I  # noqa: E402

PROFILES = Path(__file__).resolve().parents[3] / "config" / "template_profiles.json"
MIN_CELL_MM = 4.0
MAX_SERIES = 8
MAX_GROUPS = 8
MAX_INTERVAL_LABELS = 12
MAX_SCATTER_VARIABLES = 4
MAX_CIRCULAR_LABELS = 12
MAX_CIRCULAR_GROUPS = 6


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _unique(rows, index: int) -> int:
    return len({str(row[index]) for row in rows})


def _check_one(ir: dict, root: Path, profile: dict) -> list[str]:
    issues: list[str] = []
    mark = ir.get("mark") or {}
    kind = str(mark.get("type") or "")
    layout = ir.get("layout") or {}
    try:
        header, rows = I.export_rows(ir, root)
    except Exception as exc:  # noqa: BLE001 - report, don't crash the gate
        return [f"source rows 导出失败：{type(exc).__name__}: {exc}"]
    if kind == "series_line":
        series = _unique(rows, header.index("series"))
        cap = int((profile.get("label_capacity") or {}).get("max") or MAX_SERIES)
        if series > min(cap, MAX_SERIES):
            issues.append(f"series {series} > 可读上限 {min(cap, MAX_SERIES)}")
    elif kind in {"groups", "ecdf"}:
        group_index = header.index("group")
        groups = _unique(rows, group_index)
        if groups > MAX_GROUPS:
            issues.append(f"groups {groups} > {MAX_GROUPS}")
        if kind == "ecdf":
            counts = {}
            for row in rows:
                key = str(row[group_index])
                counts[key] = counts.get(key, 0) + 1
            if any(value < 3 for value in counts.values()):
                issues.append(f"ecdf 每组至少 3 个观测；实际：{counts}")
        variant = str(mark.get("variant") or "")
        if kind == "groups" and variant in {
                "box", "box_mean_line", "raincloud", "violin", "histogram",
                "hist_kde", "ridgeline", "split_raincloud"}:
            counts = {}
            for row in rows:
                key = str(row[group_index])
                counts[key] = counts.get(key, 0) + 1
            small = {key: value for key, value in counts.items() if value < 4}
            if small:
                issues.append(
                    f"{variant} 每组至少 4 个观测；不足：{small}")
    elif kind == "interval":
        labels = _unique(rows, header.index("label"))
        if labels > MAX_INTERVAL_LABELS:
            issues.append(f"interval labels {labels} > {MAX_INTERVAL_LABELS}")
    elif kind in {"lollipop", "dot_rank", "tornado"}:
        labels = _unique(rows, header.index("label"))
        if labels > MAX_INTERVAL_LABELS:
            issues.append(f"{kind} labels {labels} > {MAX_INTERVAL_LABELS}")
    elif kind == "bar_label":
        labels = _unique(rows, header.index("label"))
        if labels > 30:
            issues.append(f"bar_label labels {labels} > 30")
    elif kind == "grouped_bar":
        labels = _unique(rows, header.index("label"))
        series = _unique(rows, header.index("series"))
        if labels > 12 or series > 5:
            issues.append(f"grouped_bar {series} series × {labels} groups 超过可读上限")
    elif kind == "circular_bars":
        labels = _unique(rows, header.index("label"))
        groups = _unique(rows, header.index("group"))
        if labels > MAX_CIRCULAR_LABELS:
            issues.append(
                f"circular labels {labels} > {MAX_CIRCULAR_LABELS}")
        if groups > MAX_CIRCULAR_GROUPS:
            issues.append(
                f"circular groups {groups} > {MAX_CIRCULAR_GROUPS}")
    elif kind in {"matrix", "matrix_encoding", "bars3d", "bars3d_grouped"}:
        row_count = _unique(rows, 0)
        col_count = _unique(rows, 1)
        width = float(layout.get("width_mm") or 85.0)
        height = float(layout.get("height_mm") or 58.0)
        if row_count and col_count:
            cell_w = width / col_count
            cell_h = height / row_count
            if min(cell_w, cell_h) < MIN_CELL_MM:
                issues.append(
                    f"matrix cell {cell_w:.1f}×{cell_h:.1f} mm < {MIN_CELL_MM:g} mm")
    elif kind == "scatter_matrix":
        variables = _unique(rows, 0) if rows else 0
        if variables > MAX_SCATTER_VARIABLES:
            issues.append(
                f"scatter_matrix {variables} 变量 > P2 可读上限 "
                f"{MAX_SCATTER_VARIABLES}")
    return issues


def check(map_path: str | Path) -> dict:
    map_path = Path(map_path)
    data = _load(map_path)
    profiles = (_load(PROFILES) or {}).get("profiles") or {}
    issues: list[str] = []
    counts = {"synth_panels": 0, "candidate_synth": 0, "checked": 0}
    if not isinstance(data, dict):
        return {"checker": "synthesis_print", "issues": ["figure_map 不可读"],
                "counts": counts, "issue_count": 1, "ok": False}
    root = map_path.parent.parent
    for figure in data.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "")
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            synth = panel.get("synth")
            if not isinstance(synth, dict) or not isinstance(synth.get("ir"), dict):
                continue
            counts["synth_panels"] += 1
            ir = synth["ir"]
            profile = profiles.get(str(ir.get("based_on") or "")) or {}
            pid = str(panel.get("panel_id") or "")
            for issue in _check_one(ir, root, profile):
                issues.append(f"{fid}/{pid}: {issue}")
            counts["checked"] += 1
    pool = _load(root / "reports" / "panel_candidates.json")
    if isinstance(pool, dict):
        for claim in pool.get("claims") or []:
            if not isinstance(claim, dict):
                continue
            cid = str(claim.get("claim_id") or "")
            for index, item in enumerate(claim.get("candidates") or []):
                if not isinstance(item, dict):
                    continue
                synth = item.get("synth")
                if not isinstance(synth, dict) or not isinstance(
                        synth.get("ir"), dict):
                    continue
                counts["candidate_synth"] += 1
                ir = synth["ir"]
                profile = profiles.get(str(ir.get("based_on") or "")) or {}
                for issue in _check_one(ir, root, profile):
                    issues.append(f"pool/{cid}[{index}] {ir.get('based_on')}: {issue}")
    return {"checker": "synthesis_print", "issues": issues,
            "counts": counts, "issue_count": len(issues), "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--claims", help="ignored; gate passes a common CLI")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    result = check(args.map_path)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    elif not args.quiet:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
