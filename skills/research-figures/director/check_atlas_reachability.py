#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Report whether every panel/subfigure template can be bound automatically.

Counts:
  auto        recipe mapping or a single ``draw(ax|fig, data)`` argument
  wrapper     multi-argument draw signature; POSITIONAL_BINDERS names its data
  figure_only whole-page templates; rendered by bind_figure, not as a panel

A panel/subfigure that is neither auto nor wrapper is a gap: the catalog offers
a template the director cannot feed, which is how selection collapsed back to
the few familiar (and cheaply bound) types.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from bind_panel import binder_kind  # noqa: E402


def _medium(root: Path, atlas: str) -> str:
    path = root / "skills" / "research-figures" / "atlas" / "panel_registry.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    for entry in data.values():
        if isinstance(entry, dict) and str(entry.get("index")) == str(atlas):
            return str(entry.get("medium") or "")
    return ""


def check(root: str | Path) -> dict:
    root = Path(root)
    taxonomy = json.loads((root / "skills" / "research-figures" / "atlas" /
                           "taxonomy.json").read_text(encoding="utf-8-sig"))
    rows = []
    for row in taxonomy.get("figures") or []:
        if not isinstance(row, dict):
            continue
        atlas = str(row.get("index") or "")
        if not atlas:
            continue
        medium = _medium(root, atlas)
        kind = binder_kind(root, atlas)
        rows.append({"atlas": atlas, "name": row.get("name"),
                     "family": row.get("family"), "medium": medium, "kind": kind})

    auto = [r for r in rows if r["kind"] in ("recipe", "data") and r["medium"] != "figure"]
    wrapper = [r for r in rows if r["kind"] == "positional" and r["medium"] != "figure"]
    figure_only = [r for r in rows if r["medium"] == "figure"]
    gaps = [r for r in rows if r["medium"] in ("panel", "subfigure")
            and r["kind"] not in ("recipe", "data", "positional")]

    return {
        "checker": "atlas_reachability",
        "counts": {
            "templates": len(rows),
            "panel_subfigure": len(auto) + len(wrapper) + len(gaps),
            "auto": len(auto),
            "wrapper": len(wrapper),
            "figure_only": len(figure_only),
        },
        "auto": [r["atlas"] for r in auto],
        "wrapper": [r["atlas"] for r in wrapper],
        "figure_only": [r["atlas"] for r in figure_only],
        "gaps": gaps,
        "ok": (not gaps
               and len(auto) + len(wrapper) == len(rows) - len(figure_only)),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    result = check(args.root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        counts = result["counts"]
        print(f"auto={counts['auto']} wrapper={counts['wrapper']} "
              f"panel_subfigure={counts['panel_subfigure']} "
              f"figure_only={counts['figure_only']}")
        for gap in result["gaps"]:
            print(f"gap: {gap['atlas']} {gap['name']} ({gap['medium']})")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
