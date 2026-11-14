#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""A synth panel in figure_map must come from panel_candidates.json.

The pool is the audit trail for why a temporary template exists.  A
``custom:synth`` atlas written directly into figure_map bypasses the budget and
the plan/IR provenance, so it is a hard failure here.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def check(map_path: str | Path) -> dict:
    map_path = Path(map_path)
    data = _load(map_path)
    issues: list[str] = []
    advisories: list[str] = []
    counts = {"figures": 0, "synth_panels": 0, "pool_synth": 0}
    if not isinstance(data, dict):
        return {"checker": "synthesis_pool", "issues": ["figure_map 不可读"],
                "advisories": [], "counts": counts, "issue_count": 1,
                "ok": False}
    panels = []
    for figure in data.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        counts["figures"] += 1
        fid = str(figure.get("figure_id") or "")
        for panel in figure.get("panels") or []:
            if isinstance(panel, dict) and str(
                    panel.get("atlas") or "").startswith("custom:synth:"):
                panels.append((fid, panel))
    counts["synth_panels"] = len(panels)
    if not panels:
        return {"checker": "synthesis_pool", "issues": [], "advisories": [],
                "counts": counts, "issue_count": 0, "ok": True}
    pool_path = map_path.parent / "panel_candidates.json"
    pool = _load(pool_path)
    if not isinstance(pool, dict):
        issues.append(f"{pool_path.name} 缺失；synth 面板没有候选池来源")
        return {"checker": "synthesis_pool", "issues": issues,
                "advisories": [], "counts": counts,
                "issue_count": len(issues), "ok": False}
    allowed = set()
    for claim in pool.get("claims") or []:
        for item in claim.get("candidates") or []:
            if not isinstance(item, dict):
                continue
            atlas = str(item.get("atlas") or "")
            if atlas.startswith("custom:synth:"):
                allowed.add(atlas)
                counts["pool_synth"] += 1
                if not isinstance((item.get("synth") or {}).get("ir"), dict):
                    advisories.append(f"{atlas}: 候选池条目没有 synth.ir")
    for fid, panel in panels:
        pid = str(panel.get("panel_id") or "")
        atlas = str(panel.get("atlas") or "")
        where = f"{fid}/{pid}"
        if atlas not in allowed:
            issues.append(f"{where}: {atlas} 不在 panel_candidates.json 的候选池")
    return {"checker": "synthesis_pool", "issues": issues,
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
