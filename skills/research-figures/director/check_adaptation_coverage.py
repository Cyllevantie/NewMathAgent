#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Check that every panel/subfigure template has an adaptation status.

The registry is not a claim that every template can be synthesized.  It must
say, for each of the 131 panel/subfigure templates, whether the template has a
recipe, can bind directly, needs model output, needs geometry params, or is
figure-only.  A recipe status is valid only when the recipe function exists.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import adapt_recipes  # noqa: E402

ATLAS = HERE.parent / "atlas"
CONFIG = HERE.parents[2] / "config" / "template_adaptation.json"
STATUSES = {"recipe", "bind", "needs_model", "geometry", "figure_only"}


def _load(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def _templates() -> dict[str, str]:
    taxonomy = _load(ATLAS / "taxonomy.json")
    registry = _load(ATLAS / "panel_registry.json")
    medium = {str(v.get("index")): str(v.get("medium") or "")
              for v in registry.values() if isinstance(v, dict)}
    return {str(row.get("index")): medium.get(str(row.get("index")), "")
            for row in taxonomy.get("figures") or []
            if isinstance(row, dict) and row.get("index")}


def check() -> dict:
    entries = _load(CONFIG).get("templates") or {}
    recipe_by_atlas = {atlas: recipe
                       for recipe, atlas in adapt_recipes.RECIPE_ATLAS.items()}
    issues = []
    advisories = []
    counts = {"templates": 0, "panel_subfigure": 0, "statuses": {}}
    for atlas, medium in _templates().items():
        counts["templates"] += 1
        if medium not in ("panel", "subfigure"):
            continue
        counts["panel_subfigure"] += 1
        entry = entries.get(atlas)
        if not isinstance(entry, dict):
            issues.append(f"{atlas}: 缺适配条目")
            continue
        status = str(entry.get("status") or "")
        if status not in STATUSES:
            issues.append(f"{atlas}: status={status!r} 不在 {sorted(STATUSES)}")
            continue
        counts["statuses"][status] = counts["statuses"].get(status, 0) + 1
        recipe = str(entry.get("recipe") or recipe_by_atlas.get(atlas) or "")
        if status == "recipe":
            if not recipe:
                issues.append(f"{atlas}: status=recipe 但没写 recipe")
            elif recipe not in adapt_recipes.RECIPES:
                issues.append(f"{atlas}: recipe={recipe!r} 没有实现函数")
            elif adapt_recipes.RECIPE_ATLAS.get(recipe) != atlas:
                issues.append(f"{atlas}: recipe={recipe!r} 绑定到 "
                              f"{adapt_recipes.RECIPE_ATLAS.get(recipe)!r}")
        elif recipe and recipe in adapt_recipes.RECIPES:
            advisories.append(f"{atlas}: 有配方 {recipe!r} 但 status={status!r}")
    for atlas in entries:
        if atlas not in _templates():
            issues.append(f"{atlas}: 配置里有、atlas 里没有")
    return {"checker": "adaptation_coverage", "issues": issues,
            "advisories": advisories, "counts": counts,
            "issue_count": len(issues), "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--claims", help="ignored; gate passes a common CLI")
    ap.add_argument("--map", dest="map_path", help="ignored; gate passes a common CLI")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    result = check()
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
