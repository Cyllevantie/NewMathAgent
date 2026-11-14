#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Check the P1 synthesis grammar against the planner and derive_views.

The grammar is data, but it names executable transforms.  A transform that has
no applier, or a derive op that does not exist, would only fail at planning
time; this checker makes that a static error instead.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import synthesis_planner as P  # noqa: E402

FAMILIES = {"line", "distribution", "matrix", "category", "field3d", "circular"}
OPS = {"derive", "literal", "reshape", "split", "substitute", "drop_optional", "sample"}


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _derive_ops(root: Path) -> set[str]:
    path = root / "skills" / "research-figures" / "data-figures" / "scripts" / "derive_views.py"
    if not path.is_file():
        return set()
    spec = importlib.util.spec_from_file_location("_derive_views_for_check", path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:  # noqa: BLE001 - a missing optional dep is an issue below
        return set()
    return set(getattr(module, "OPS", ()))


def check(root: str | Path = ".") -> dict:
    root = Path(root)
    grammar = _load(root / P.GRAMMAR_REL)
    profiles = P.load_profiles(root)
    issues: list[str] = []
    advisories: list[str] = []
    if not isinstance(grammar, dict):
        return {"checker": "synthesis_grammar", "issues": ["语法文件缺失或不是对象"],
                "advisories": [], "counts": {}, "issue_count": 1, "ok": False}
    if grammar.get("schema_version") != 1:
        issues.append(f"schema_version={grammar.get('schema_version')!r}")
    derive_ops = _derive_ops(root)
    if not derive_ops:
        issues.append("derive_views.OPS 不可读，无法核对 derive_op")
    families = grammar.get("families")
    if not isinstance(families, dict):
        return {"checker": "synthesis_grammar", "issues": issues + ["缺 families"],
                "advisories": [], "counts": {}, "issue_count": len(issues) + 1,
                "ok": False}
    for family in sorted(FAMILIES - set(families)):
        issues.append(f"缺家族 {family}")
    eligible_families = {str(profile.get("family")) for profile in profiles.values()
                         if (profile.get("synthesis") or {}).get("eligible")}
    for family in sorted(eligible_families - set(families)):
        issues.append(f"可合成模板用到没有语法的家族 {family}")

    transform_count = 0
    for family, spec in sorted(families.items()):
        if not isinstance(spec, dict):
            issues.append(f"{family}: 家族条目不是对象")
            continue
        transforms = spec.get("transforms")
        if not isinstance(transforms, list) or not transforms:
            issues.append(f"{family}: 没有 transforms")
            continue
        if not spec.get("constraints"):
            issues.append(f"{family}: 没有 constraints")
        seen = set()
        for transform in transforms:
            if not isinstance(transform, dict):
                issues.append(f"{family}: transform 不是对象")
                continue
            transform_count += 1
            tid = str(transform.get("id") or "")
            if not tid:
                issues.append(f"{family}: transform 缺 id")
                continue
            if tid in seen:
                issues.append(f"{family}: transform id 重复 {tid}")
            seen.add(tid)
            if tid not in P.APPLIERS:
                issues.append(f"{family}: {tid} 没有规划器实现")
            op = str(transform.get("op") or "")
            if op not in OPS:
                issues.append(f"{family}: {tid} op={op!r} 不在 {sorted(OPS)}")
            if op == "derive":
                derive_op = str(transform.get("derive_op") or "")
                if derive_op not in derive_ops:
                    issues.append(f"{family}: {tid} derive_op={derive_op!r} 不在 derive_views.OPS")
            produces = transform.get("produces")
            if not isinstance(produces, list) or not produces:
                issues.append(f"{family}: {tid} 缺 produces")
            requires = transform.get("requires")
            if not isinstance(requires, list):
                issues.append(f"{family}: {tid} 缺 requires")
            cost = transform.get("cost")
            if not isinstance(cost, int) or cost < 0:
                issues.append(f"{family}: {tid} cost={cost!r}")
            if tid in {"grid_to_groups_split"} and not any(
                    str(item).startswith("option:") for item in requires or []):
                advisories.append(f"{family}: {tid} 需要 option 前置条件")
    counts = {
        "families": len(families),
        "transforms": transform_count,
        "derive_ops": len(derive_ops),
        "profiles": len(profiles),
    }
    return {"checker": "synthesis_grammar", "issues": issues,
            "advisories": advisories, "counts": counts,
            "issue_count": len(issues), "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--claims", help="ignored; gate passes a common CLI")
    ap.add_argument("--map", dest="map_path", help="ignored; gate passes a common CLI")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    root = Path(args.root)
    if args.root == "." and args.claims:
        claims = Path(args.claims).resolve()
        if claims.parent.name.lower() == "reports":
            root = claims.parent.parent
        elif claims.parent.parent.name.lower() == "reports":
            root = claims.parent.parent.parent
    result = check(root)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    elif not args.quiet:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
