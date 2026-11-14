# -*- coding: utf-8 -*-
"""Deterministically assign color families to a paper's figures.

Rules: ``max_families`` is a declared budget, not a fixed quota; exceeding it
is allowed when ``exception_reason`` is given. Same semantic_key stays in one
family; a section stays constant; adjacent category/series figures do not
share a family; magnitude figures keep the primary family and their physical
quantity cmap; locked/fixed figures get no family.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from color_family_lib import get_profile, load_families  # noqa: E402

DATA = ROOT / "figures" / "data"


def _resolve_index(ref: str) -> str:
    ref = ref.strip()
    if ref.upper().startswith("D") and ref[1:].isdigit():
        return ref.upper()
    for manifest in DATA.glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if ref in {data.get("index"), data.get("id"), data.get("name")}:
            return data["index"]
    raise KeyError(f"unknown figure ref {ref!r}")


def assign(plan: dict) -> dict:
    families = load_families()
    primary = plan.get("primary_family", "C1")
    secondary = plan.get("secondary_family")
    tertiary = plan.get("tertiary_family")
    max_families = int(plan.get("max_families", 2))
    if max_families < 1:
        raise ValueError("max_families must be >= 1")
    exception_reason = str(plan.get("exception_reason") or "").strip()
    warnings: list[str] = []
    available = [family for family in (primary, secondary, tertiary) if family]
    if len(set(available)) != len(available):
        raise ValueError("primary/secondary/tertiary must be distinct")
    for family in available:
        if family not in families:
            raise KeyError(f"unknown family {family!r}")
    if len(available) > max_families and not exception_reason:
        raise ValueError(f"max_families={max_families} but {len(available)} families supplied; "
                         "add exception_reason")
    if tertiary and not secondary:
        raise ValueError("tertiary_family needs secondary_family")

    section_family: dict[str, str] = {}
    semantic_family: dict[str, str] = {}
    used: list[str] = []
    previous_large: str | None = None

    def next_family(previous: str | None) -> str:
        if previous not in available:
            return available[0]
        return available[(available.index(previous) + 1) % len(available)]

    assignments = []
    for item in plan.get("figures", []):
        index = _resolve_index(item["ref"])
        profile = get_profile(index)
        scope = profile.get("scope")
        explicit = item.get("family")
        family = None
        reason = item.get("reason", "")
        if scope in {"locked", "fixed"}:
            reason = reason or f"{scope}: 不参与家族轮换"
        elif explicit:
            if explicit not in profile.get("families", []):
                raise ValueError(f"{index}: family {explicit!r} not allowed")
            if explicit not in available:
                if not exception_reason:
                    raise ValueError(
                        f"{index}: family {explicit!r} not in the paper's families; "
                        "add exception_reason")
                available.append(explicit)
            family = explicit
            section = item.get("section", "")
            if section:
                previous = section_family.get(section)
                if previous and previous != family:
                    raise ValueError(
                        f"{index}: section {section!r} already uses {previous}; "
                        f"explicit {family} would split the section")
                section_family.setdefault(section, family)
            semantic = item.get("semantic_key")
            if semantic:
                previous = semantic_family.get(semantic)
                if previous and previous != family:
                    raise ValueError(
                        f"{index}: semantic_key {semantic!r} already uses {previous}; "
                        f"explicit {family} would split the meaning")
                semantic_family.setdefault(semantic, family)
        else:
            semantic = item.get("semantic_key")
            if semantic and semantic in semantic_family:
                family = semantic_family[semantic]
                reason = reason or f"同语义 {semantic} 沿用 {family}"
            elif scope == "magnitude":
                family = primary
                reason = reason or "magnitude: cmap 由物理量决定，家族只影响分类叠层"
            elif scope in {"category", "series"}:
                section = item.get("section", "")
                if section in section_family:
                    family = section_family[section]
                else:
                    family = next_family(previous_large)
                    section_family[section] = family
                    reason = reason or f"按 section 轮换到 {family}"
                previous_large = family
            else:
                reason = reason or f"scope={scope}: 不分配家族"
        if family:
            if family not in used:
                used.append(family)
            if len(used) > max_families and not exception_reason:
                raise ValueError(
                    f"families used {used} exceed max_families={max_families}；"
                    "需要 exception_reason")
            if item.get("semantic_key"):
                semantic_family[item["semantic_key"]] = family
        assignments.append({
            "ref": index,
            "section": item.get("section", ""),
            "scope": scope,
            "semantic_key": item.get("semantic_key"),
            "family": family,
            "reason": reason,
        })
    if len(used) > max_families:
        warnings.append(
            f"families used {used} exceed max_families={max_families}；"
            "按 exception_reason 放行")
    return {
        "paper_id": plan.get("paper_id"),
        "chrome": plan.get("chrome", "paper"),
        "primary_family": primary,
        "secondary_family": secondary,
        "tertiary_family": tertiary,
        "max_families": max_families,
        "families_used": used,
        "warnings": list(dict.fromkeys(warnings)),
        "assignments": assignments,
    }


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"FAIL: cannot read plan: {exc}")
    try:
        result = assign(plan)
    except (KeyError, ValueError) as exc:
        raise SystemExit(f"FAIL: {exc}")
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print("wrote", args.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
