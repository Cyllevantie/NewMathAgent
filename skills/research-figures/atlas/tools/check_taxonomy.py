# -*- coding: utf-8 -*-
"""Validate family/tag fields on every figure and the composition recipes."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {"line", "distribution", "category", "matrix", "field3d", "circular", "mechanism"}
WEIGHTS = {"light", "medium", "heavy"}
ROLES = {"main", "support", "both", "standalone"}
MODES = {"atomic", "overlay", "stitch"}
DRAWING_MODES = {"line", "distribution", "category", "matrix", "field",
                 "surface3d", "axonometric", "wireframe", "section", "solid",
                 "polar_ring", "network", "schematic_2d", "construction_2d"}
VIEWS = {"2d", "3d", "matrix", "radial", "network", "whole", "cutaway",
         "section"}
STYLE_PACKS = {"statistical", "mechanism_schematic", "mechanism_line",
               "mechanism_section", "mechanism_solid"}
PRIMITIVES = set(json.loads(
    (ROOT / "grammar" / "primitives.json").read_text(encoding="utf-8"))["ids"])
LAYOUTS = {item["id"]: item for item in json.loads(
    (ROOT / "grammar" / "layouts.json").read_text(encoding="utf-8"))["layouts"]}
INTENTS = set(json.loads(
    (ROOT / "grammar" / "stitch_intents.json").read_text(
        encoding="utf-8"))["intents"])
COLOR_PROFILES = json.loads(
    (ROOT / "grammar" / "color_profiles.json").read_text(
        encoding="utf-8"))["figures"]
COLOR_BINDINGS = set(json.loads(
    (ROOT / "grammar" / "color_bindings.json").read_text(
        encoding="utf-8"))["bindings"])
COLOR_FAMILIES = {json.loads(path.read_text(encoding="utf-8"))["id"]
                  for path in (ROOT / "grammar" / "color_families").rglob("*.json")
                  if path.name != "schema.json"}


def main() -> int:
    problems = []
    figures = {}
    for mf in sorted((ROOT / "figures" / "data").glob("*/manifest.json")):
        m = json.loads(mf.read_text(encoding="utf-8"))
        idx = m.get("index", "")
        figures[idx] = m
        if m.get("family") not in FAMILIES:
            problems.append(f"{idx} family={m.get('family')!r}")
        if m.get("weight") not in WEIGHTS:
            problems.append(f"{idx} weight={m.get('weight')!r}")
        if m.get("stitch_role") not in ROLES:
            problems.append(f"{idx} stitch_role={m.get('stitch_role')!r}")
        if m.get("composition") not in MODES:
            problems.append(f"{idx} composition={m.get('composition')!r}")
        modes = m.get("drawing_mode")
        if not isinstance(modes, list) or not modes:
            problems.append(f"{idx} drawing_mode missing")
        elif not set(modes) <= DRAWING_MODES:
            problems.append(f"{idx} drawing_mode={modes!r}")
        if m.get("view") not in VIEWS:
            problems.append(f"{idx} view={m.get('view')!r}")
        if m.get("style_pack") not in STYLE_PACKS:
            problems.append(f"{idx} style_pack={m.get('style_pack')!r}")
        prims = m.get("primitives")
        if not isinstance(prims, list) or not prims:
            problems.append(f"{idx} primitives missing")
        elif not all(isinstance(item, str) and item for item in prims):
            problems.append(f"{idx} primitives={prims!r}")
        elif not set(prims) <= PRIMITIVES:
            problems.append(f"{idx} primitives unknown {sorted(set(prims) - PRIMITIVES)}")
        cap = m.get("label_capacity") or {}
        lo, hi = cap.get("min", 0), cap.get("max", 0)
        if not isinstance(lo, int) or not isinstance(hi, int) or lo < 0 or hi < lo:
            problems.append(f"{idx} label_capacity={cap!r}")
    ids = {m.get("id") for m in figures.values()}
    relation_fields = ("overlay_ok", "stitch_ok", "alternative_of")
    for idx, m in figures.items():
        for field in relation_fields:
            values = m.get(field)
            if not isinstance(values, list):
                problems.append(f"{idx} {field} must be a list")
                continue
            if len(values) != len(set(values)):
                problems.append(f"{idx} {field} has duplicates")
            for other in values:
                if other not in ids:
                    problems.append(f"{idx} {field} unknown id {other!r}")
                if other == m.get("id"):
                    problems.append(f"{idx} {field} points to itself")
        if "overlay_with" in m:
            problems.append(f"{idx} still has legacy overlay_with")
        for req in m.get("requires") or []:
            if req not in figures:
                problems.append(f"{idx} requires unknown {req}")
        profile = COLOR_PROFILES.get(idx)
        if not profile:
            problems.append(f"{idx} missing color profile")
        else:
            if profile.get("scope") not in {"locked", "fixed", "magnitude",
                                            "series", "category"}:
                problems.append(f"{idx} color scope={profile.get('scope')!r}")
            if profile.get("binding") not in COLOR_BINDINGS:
                problems.append(f"{idx} color binding={profile.get('binding')!r}")
            for family in profile.get("families") or []:
                if family not in COLOR_FAMILIES:
                    problems.append(f"{idx} color family {family!r} unknown")

    recipes_path = ROOT / "recipes" / "compositions.json"
    if not recipes_path.is_file():
        problems.append("recipes/compositions.json missing")
        recipes = []
    else:
        recipes = json.loads(recipes_path.read_text(encoding="utf-8")).get("recipes") or []
    seen = set()
    for r in recipes:
        rid = r.get("id")
        if not rid or rid in seen:
            problems.append(f"recipe id missing/duplicate: {rid!r}")
        seen.add(rid)
        if r.get("mode") not in {"overlay", "stitch", "custom"}:
            problems.append(f"{rid} mode={r.get('mode')!r}")
        if r.get("mode") == "stitch":
            if r.get("intent") not in INTENTS:
                problems.append(f"{rid} intent={r.get('intent')!r}")
            layout_id = r.get("layout_id")
            if layout_id != "custom" and layout_id not in LAYOUTS:
                problems.append(f"{rid} layout_id={layout_id!r}")
            panel_count = r.get("panel_count")
            if layout_id in LAYOUTS:
                if panel_count != LAYOUTS[layout_id]["panel_count"]:
                    problems.append(
                        f"{rid} panel_count={panel_count!r} != "
                        f"{layout_id} {LAYOUTS[layout_id]['panel_count']}")
            elif layout_id == "custom":
                if not (isinstance(panel_count, int) or panel_count == "dynamic"):
                    problems.append(f"{rid} panel_count={panel_count!r}")
        ex = r.get("example")
        if ex and ex != "new" and ex not in figures:
            problems.append(f"{rid} example unknown {ex!r}")
        for req in r.get("requires") or []:
            if req not in figures:
                problems.append(f"{rid} requires unknown {req}")

    tax_path = ROOT / "taxonomy.json"
    if tax_path.is_file():
        tax = json.loads(tax_path.read_text(encoding="utf-8"))
        if tax.get("figure_count") != len(figures):
            problems.append("taxonomy.json figure_count mismatch")
    else:
        problems.append("taxonomy.json missing")

    from collections import Counter
    fam = Counter(m.get("family") for m in figures.values())
    comp = Counter(m.get("composition") for m in figures.values())
    print(f"figures: {len(figures)}")
    print("families:", dict(fam))
    print("composition:", dict(comp))
    print(f"recipes: {len(recipes)}")
    if problems:
        print("problems:")
        for p in problems:
            print(" -", p)
        return 1
    print("all taxonomy fields valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
