# -*- coding: utf-8 -*-
"""④'s gate and ⑤'s D-line: can each claim actually be drawn?

Reads ``reports/CLAIMS.json``, ``figures/DATA_MANIFEST.json`` and the
``claim_min_data`` table in ``config/figure_contract.json``.  ``min_drawable``
is a hard gate (④ must补数据 or 降级 claim before ⑦); ``recommended`` is an
advisory quality target.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[2]


def _load(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _contract(root: Path) -> dict:
    return _load(root / "config" / "figure_contract.json", {}) or {}


def _bundle(root: Path, name: str) -> dict:
    path = root / "figures" / "data" / f"{name}.npz"
    if not path.is_file():
        return {}
    with np.load(path) as npz:
        return {key: npz[key] for key in npz.files}


def _unique(values) -> list:
    out = []
    for value in values:
        if value not in out:
            out.append(value)
    return out


def _structure_stats(root: Path, bundle: str, structure: dict,
                     fields_meta: dict) -> dict:
    data = _bundle(root, bundle)
    kind = str(structure.get("kind") or "")

    def field(name):
        value = structure.get(name)
        return data.get(str(value)) if value is not None else None

    stats = {"kind": kind}
    if kind in ("grid", "response_surface"):
        x, y = field("x"), field("y")
        if x is not None:
            stats["grid"] = True
            stats["grid_cols"] = len(np.unique(x))
            stats["ordered_points"] = len(x)
        if y is not None:
            stats["grid_rows"] = len(np.unique(y))
    if kind in ("series", "event"):
        x = field("x")
        if x is None:
            x = field("time")
        if x is not None:
            stats["ordered_points"] = len(np.unique(x))
            stats["resolutions"] = len(np.unique(x))
    if kind in ("distribution", "groups", "ranking", "composition"):
        group = field("group")
        if group is None:
            group = field("category")
        if group is not None:
            names = _unique(group)
            stats["groups"] = len(names)
            stats["items"] = len(names)
            stats["perturbation_levels"] = len(names)
            stats["resolutions"] = len(names)
            value = field("value")
            if value is not None and len(value) == len(group):
                sizes = [int(np.sum(np.asarray(group) == name)) for name in names]
                stats["per_group"] = min(sizes) if sizes else 0
    if kind == "paired":
        group = field("group")
        if group is not None:
            stats["groups"] = len(_unique(group))
        stats["value_fields"] = sum(
            1 for key in ("a", "b") if structure.get(key))
        lengths = []
        for key in ("a", "b"):
            name = structure.get(key)
            if name and str(name) in data:
                lengths.append(len(data[str(name)]))
        stats["pairs"] = min(lengths) if lengths else 0
    if kind == "matrix":
        rows, columns = field("row"), field("column")
        if rows is not None:
            stats["grid_rows"] = len(rows)
        if columns is not None:
            stats["grid_cols"] = len(columns)
        if rows is not None and columns is not None:
            stats["rows"], stats["cols"] = len(rows), len(columns)
    if kind == "geometry":
        stats["geometry"] = True
        stats["geometry_or_labels"] = True
    if kind == "event":
        level = structure.get("level")
        stats["level"] = level is not None
        value = field("field")
        if value is None:
            value = field("value")
        if value is not None and level is not None:
            lo, hi = float(np.nanmin(value)), float(np.nanmax(value))
            stats["crossing"] = lo <= float(level) <= hi
    if structure.get("kind") == "composition":
        stats["parts"] = max(1, len([key for key in ("value", "category")
                                     if structure.get(key)]))
        stats["summable"] = stats["parts"] >= 2
    return stats


def _merge(into: dict, stats: dict) -> None:
    for key, value in stats.items():
        if isinstance(value, bool):
            into[key] = into.get(key, False) or value
        elif isinstance(value, (int, float)):
            into[key] = max(into.get(key, 0), value)
        elif key not in into:
            into[key] = value


def _check_checks(checks: list[dict], stats: dict, mode: str) -> bool:
    results = []
    for check in checks:
        ok = True
        for key, expected in check.items():
            if isinstance(expected, bool):
                if not bool(stats.get(key)):
                    ok = False
            elif key == "per_group":
                if int(stats.get("per_group") or 0) < int(expected):
                    ok = False
            elif key in ("ordered_points", "groups", "items", "pairs",
                         "grid_rows", "grid_cols", "parts",
                         "perturbation_levels", "resolutions"):
                if int(stats.get(key) or 0) < int(expected):
                    ok = False
            elif key in ("rows", "cols"):
                if int(stats.get(key) or stats.get(f"grid_{key}") or 0) < int(expected):
                    ok = False
            elif not stats.get(key):
                ok = False
        results.append(ok)
    return any(results) if mode == "any" else all(results)


def check(root: str | Path = PROJECT) -> dict:
    root = Path(root)
    claims_doc = _load(root / "reports" / "CLAIMS.json", {}) or {}
    manifest = _load(root / "figures" / "DATA_MANIFEST.json", {}) or {}
    table = _contract(root).get("claim_min_data") or {}
    figures = manifest.get("figures") if isinstance(manifest, dict) else {}
    if not isinstance(figures, dict):
        figures = {}
    claims = [c for c in (claims_doc.get("claims") or []) if isinstance(c, dict)]
    issues, advisories, counts = [], [], {"claims": len(claims)}
    for claim in claims:
        cid = str(claim.get("claim_id") or "")
        ctype = str(claim.get("claim_type") or "")
        rule = table.get(ctype)
        if not rule:
            issues.append(f"{cid}: claim_type {ctype!r} 没有 min_data 规则")
            continue
        stats = {}
        for ref in claim.get("evidence_refs") or []:
            if not isinstance(ref, dict):
                continue
            bundle = str(ref.get("bundle") or "")
            entry = figures.get(bundle) or {}
            fields_meta = entry.get("fields") or {}
            structures = [s for s in (entry.get("structures") or [])
                          if isinstance(s, dict)]
            structure = next((s for s in structures
                              if str(s.get("kind")) == str(ref.get("structure"))), None)
            if structure is None:
                structure = {"kind": str(ref.get("structure") or "")}
            _merge(stats, _structure_stats(root, bundle, structure, fields_meta))
        min_rule = rule.get("min_drawable") or {}
        ok = _check_checks(min_rule.get("checks") or [], stats,
                           str(min_rule.get("mode") or "all"))
        if not ok:
            issues.append(
                f"{cid}: 数据不满足 {ctype} 的 min_drawable（{rule.get('rule')}）；"
                f"实测 {stats}；④ 补数据或降级 claim")
        recommended = rule.get("recommended") or {}
        if recommended and not _check_checks(
                [recommended], stats, "all"):
            advisories.append(
                f"{cid}: 低于 recommended（{recommended}）；⑤ 写统计 caveat")
    return {"checker": "claim_data_sufficiency", "issues": issues,
            "advisories": advisories, "counts": counts, "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=PROJECT)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    result = check(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
          else ("PASS" if result["ok"] else "FAIL"))
    for issue in result["issues"]:
        print(" -", issue)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
