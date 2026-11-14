#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Audit synth candidates against config/synth_budget.json.

The budget is per claim, per family and across unique templates.  This is a
pool audit, not a template-quality judgement: it stops a run from silently
multiplying temporary templates.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import synthesis_ir as I  # noqa: E402


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def check(map_path: str | Path) -> dict:
    map_path = Path(map_path)
    pool = _load(map_path.parent / "panel_candidates.json")
    issues: list[str] = []
    advisories: list[str] = []
    counts = {"claims": 0, "synth_candidates": 0, "unique_templates": 0}
    if not isinstance(pool, dict):
        return {"checker": "synthesis_budget", "issues": [], "advisories": [],
                "counts": counts, "issue_count": 0, "ok": True}
    budget = _load(map_path.parent.parent / "config" / "synth_budget.json") or {}
    per_claim = int(budget.get("per_claim") or 6)
    per_family = int(budget.get("per_family") or 3)
    max_templates = int(budget.get("max_templates") or 101)
    templates = set()
    for claim in pool.get("claims") or []:
        if not isinstance(claim, dict):
            continue
        counts["claims"] += 1
        cid = str(claim.get("claim_id") or "")
        items = [item for item in claim.get("candidates") or []
                 if isinstance(item, dict)
                 and str(item.get("atlas") or "").startswith("custom:synth:")]
        counts["synth_candidates"] += len(items)
        if len(items) > per_claim:
            issues.append(f"{cid}: synth 候选 {len(items)} > 预算 {per_claim}")
        families = Counter(str(item.get("family") or "") for item in items)
        for family, count in sorted(families.items()):
            if count > per_family:
                issues.append(f"{cid}/{family}: synth 候选 {count} > 每族 {per_family}")
        for item in items:
            templates.add(str(item.get("atlas") or ""))
            ir = (item.get("synth") or {}).get("ir")
            if not isinstance(ir, dict):
                issues.append(f"{cid}: {item.get('atlas')} 缺 synth.ir")
                continue
            result = I.validate_ir(ir)
            for issue in result["issues"]:
                issues.append(f"{cid}/{item.get('atlas')}: {issue}")
    counts["unique_templates"] = len(templates)
    if len(templates) > max_templates:
        issues.append(f"synth 模板 {len(templates)} > 上限 {max_templates}")
    return {"checker": "synthesis_budget", "issues": issues,
            "advisories": advisories, "counts": counts,
            "issue_count": len(issues), "ok": not issues}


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
