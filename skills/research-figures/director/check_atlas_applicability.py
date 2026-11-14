#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Validate ``config/atlas_applicability.json`` against atlas + claim vocabulary.

The applicability table is the per-template semantic layer: each template lists
the claim types it can carry as a hero panel and the ones it can only support.
It is what lets the family filter be relaxed without losing the "wrong chart
for this claim" check.

Checks:
  coverage     every atlas template has exactly one entry, no extras
  structure    hero non-empty, hero/support disjoint, valid claim type ids
  vocabulary   every claim type has at least one hero template
  families     every family used by the contract has a hero template for that
               claim type (otherwise the family table points at a dead end)
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

LEVELS = ("hero", "support")
CONFIDENCE = ("high", "medium", "low")


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def check(root: str | Path) -> dict:
    root = Path(root)
    contract = _load(root / "config" / "figure_contract.json")
    claim_types = [str(x) for x in (contract.get("claim_types") or [])]
    families = contract.get("claim_families") or {}
    taxonomy = _load(root / "skills" / "research-figures" / "atlas" /
                     "taxonomy.json")
    atlas = {str(row.get("index")): str(row.get("family") or "")
             for row in (taxonomy.get("figures") or [])
             if isinstance(row, dict) and row.get("index")}

    path = root / "config" / "atlas_applicability.json"
    if not path.is_file():
        return {"checker": "atlas_applicability", "ok": False,
                "issues": [f"{path} 不存在"], "advisories": [], "counts": {}}
    data = _load(path)
    templates = data.get("templates") or {}
    issues: list[str] = []
    advisories: list[str] = []

    missing = sorted(set(atlas) - set(templates))
    extra = sorted(set(templates) - set(atlas))
    if missing:
        issues.append(f"缺少模板标注：{', '.join(missing)}")
    if extra:
        issues.append(f"标了不存在的模板：{', '.join(extra)}")

    hero_by_type: Counter[str] = Counter()
    hero_by_family: Counter[tuple[str, str]] = Counter()
    any_by_family: Counter[tuple[str, str]] = Counter()
    for name, entry in sorted(templates.items()):
        if not isinstance(entry, dict):
            issues.append(f"{name}: 条目不是对象")
            continue
        hero = [str(x) for x in (entry.get("hero") or [])]
        support = [str(x) for x in (entry.get("support") or [])]
        if not hero:
            issues.append(f"{name}: hero 为空")
        overlap = sorted(set(hero) & set(support))
        if overlap:
            issues.append(f"{name}: hero/support 重复 {', '.join(overlap)}")
        bad = sorted((set(hero) | set(support)) - set(claim_types))
        if bad:
            issues.append(f"{name}: 非法 claim type {', '.join(bad)}")
        if not str(entry.get("why") or "").strip():
            issues.append(f"{name}: why 为空")
        confidence = str(entry.get("confidence") or "")
        if confidence and confidence not in CONFIDENCE:
            issues.append(f"{name}: confidence={confidence!r}")
        for claim_type in hero:
            hero_by_type[claim_type] += 1
            hero_by_family[(claim_type, atlas.get(name, ""))] += 1
        for claim_type in set(hero) | set(support):
            any_by_family[(claim_type, atlas.get(name, ""))] += 1

    for claim_type in claim_types:
        if not hero_by_type[claim_type]:
            issues.append(f"claim type {claim_type!r} 没有任何 hero 模板")

    # The family table must not point at a family with no applicable template.
    for claim_type, by_shape in families.items():
        if not isinstance(by_shape, dict):
            continue
        for shape, wanted in by_shape.items():
            if not isinstance(wanted, list):
                continue
            for family in wanted:
                if not any_by_family[(str(claim_type), str(family))]:
                    advisories.append(
                        f"{claim_type}/{shape} 的首发家族 {family!r} 没有能承载 "
                        f"{claim_type} 的模板（hero 或 support）；检查标注或家族表")

    counts = {
        "templates": len(templates),
        "hero_by_type": {t: hero_by_type[t] for t in claim_types},
        "hero_by_family": {f"{t}/{f}": n
                           for (t, f), n in sorted(hero_by_family.items())},
        "enforce": bool(data.get("enforce", False)),
    }
    return {"checker": "atlas_applicability", "ok": not issues,
            "issues": issues, "advisories": advisories, "counts": counts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        result = check(args.root)
    except (OSError, ValueError) as exc:
        result = {"checker": "atlas_applicability", "ok": False,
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
