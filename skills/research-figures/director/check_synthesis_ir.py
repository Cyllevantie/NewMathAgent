#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Static gate for ``synth.ir`` payloads in figure_map.json.

A synthesis panel is reproducible only if its IR is well-formed and its id
matches the canonical hash.  This checker does not render or load data.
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


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def check(map_path: str | Path) -> dict:
    data = _load(Path(map_path))
    issues: list[str] = []
    advisories: list[str] = []
    counts = {"figures": 0, "panels": 0, "synth_panels": 0}
    if not isinstance(data, dict):
        return {"checker": "synthesis_ir", "issues": ["figure_map 不可读"],
                "advisories": [], "counts": counts, "issue_count": 1,
                "ok": False}
    for fi, figure in enumerate(data.get("figures") or []):
        if not isinstance(figure, dict):
            continue
        counts["figures"] += 1
        fid = str(figure.get("figure_id") or f"figures[{fi}]")
        for pi, panel in enumerate(figure.get("panels") or []):
            if not isinstance(panel, dict):
                continue
            counts["panels"] += 1
            synth = panel.get("synth")
            atlas = str(panel.get("atlas") or "")
            pid = str(panel.get("panel_id") or f"panels[{pi}]")
            where = f"{fid}/{pid}"
            if not isinstance(synth, dict):
                if atlas.startswith("custom:synth:"):
                    issues.append(f"{where}: 缺 synth.ir")
                continue
            ir = synth.get("ir")
            if not isinstance(ir, dict):
                issues.append(f"{where}: synth.ir 不是对象")
                continue
            counts["synth_panels"] += 1
            result = I.validate_ir(ir)
            for issue in result["issues"]:
                issues.append(f"{where}: {issue}")
            if atlas != "custom:" + str(ir.get("id") or ""):
                issues.append(f"{where}: atlas 与 IR id 不一致")
    return {"checker": "synthesis_ir", "issues": issues,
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
