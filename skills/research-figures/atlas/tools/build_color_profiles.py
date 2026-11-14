# -*- coding: utf-8 -*-
"""Build grammar/color_profiles.json from manifests + STYLE keys.

Scope is intentionally conservative: locked/fixed figures never change;
magnitude figures keep their physical-quantity cmap; only category/series
figures consume the reference color families.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"
OUT = ROOT / "grammar" / "color_profiles.json"

FAMILIES = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "C10"]

# Figures whose colour is part of the object/material, not data encoding.
FIXED = {"D101"}

# Large-area categorical figures. These are the only ones that rotate families.
CATEGORY = {
    "D07", "D09", "D10", "D11", "D12", "D13", "D15", "D16", "D17",
    "D31", "D32", "D35", "D36", "D37", "D39", "D45", "D46", "D51", "D52",
    "D53", "D54", "D55", "D56", "D58", "D59", "D61", "D62",
    "D72", "D74", "D75", "D76", "D78",
}

# Multi-series / identity figures: change series colours, not cmaps.
SERIES = {
    "D08", "D14", "D21", "D22", "D23", "D24", "D28", "D30", "D38", "D48",
    "D63", "D68", "D69", "D71", "D80", "D81", "D95",
}

# Single-colour line/point figures: no family rotation.
LOCKED_LINE = {"D03", "D05", "D06", "D27", "D29", "D40", "D44", "D47",
               "D49", "D65", "D70"}

# Custom bindings for figures whose STYLE keys are not covered by flat/statistical.
CUSTOM = {
    "D21": "custom:D21",
    "D23": "custom:D23",
    "D32": "custom:D32",
    "D33": "custom:D33",
    "D50": "custom:D50",
    "D51": "custom:D51",
    "D52": "custom:D52",
    "D53": "custom:D53",
    "D55": "custom:D55",
    "D56": "custom:D56",
    "D58": "custom:D58",
    "D59": "custom:D59",
    "D61": "custom:D61",
    "D69": "custom:D69",
    "D74": "custom:D74",
    "D76": "custom:D76",
    "D77": "custom:D77",
    "D78": "custom:D78",
    "D80": "custom:D80",
    "D81": "custom:D81",
}

SEMANTIC_KEYS = {
    "D19": "correlation", "D34": "correlation", "D50": "correlation",
    "D60": "correlation", "D79": "correlation",
    "D25": "response_surface", "D26": "response_surface",
    "D57": "shap", "D77": "heatmap",
}


def _style_keys(path: Path) -> set[str]:
    src = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "STYLE"
                for t in node.targets):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                return set()
            return set(value) if isinstance(value, dict) else set()
    return set()


def _binding(index: str, family: str, keys: set[str]) -> str:
    if index in FIXED:
        return "locked"
    if index in CUSTOM:
        return CUSTOM[index]
    if family == "mechanism":
        return "locked"
    if "palette" in keys and "quantity_cmap" in keys:
        return "statistical"
    if "palette" in keys:
        return "palette"
    if any(key in keys for key in ("colors", "series_colors", "bar_colors",
                                   "bar_color", "color_a", "color_b",
                                   "group_colors", "dot_color", "point_color",
                                   "series")):
        return "flat"
    return "locked"


def _scope(index: str, family: str, binding: str) -> str:
    if index in FIXED:
        return "fixed"
    if family == "mechanism":
        return "locked"
    if index in CATEGORY:
        return "category"
    if family in {"field3d", "matrix"}:
        return "magnitude"
    if binding == "locked":
        return "locked"
    if index in SERIES:
        return "series"
    if index in LOCKED_LINE:
        return "locked"
    if family == "distribution":
        return "category"
    if family == "category":
        return "category"
    if family == "line":
        return "series"
    if family == "circular":
        return "category" if index in {"D32", "D74", "D76", "D80", "D81"} else "magnitude"
    return "locked"


def main() -> int:
    figures = {}
    for mf in sorted(DATA.glob("*/manifest.json")):
        data = json.loads(mf.read_text(encoding="utf-8"))
        index = data.get("index", "")
        family = data.get("family", "")
        keys = _style_keys(mf.parent / "figure.py")
        binding = _binding(index, family, keys)
        scope = _scope(index, family, binding)
        if scope in {"locked", "fixed"}:
            families = []
        elif scope == "magnitude":
            families = (["C1"] if binding in {"statistical", "locked"}
                        else list(FAMILIES))
        else:
            families = list(FAMILIES)
        figures[index] = {
            "name": data.get("name", ""),
            "family": family,
            "scope": scope,
            "binding": binding,
            "families": families,
            "default": "C1" if families else None,
            "semantic_key": SEMANTIC_KEYS.get(index),
            "locked": ["quantity_cmap"] if scope == "magnitude" else [],
            "review": "auto",
        }
    OUT.write_text(json.dumps({
        "schema_version": 1,
        "source": "manifest family/drawing_mode + AST STYLE keys; review auto",
        "families": FAMILIES,
        "figures": figures,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    from collections import Counter
    counts = Counter(item["scope"] for item in figures.values())
    print(f"wrote {OUT} figures={len(figures)} scopes={dict(counts)}")
    print("category:", [k for k, v in figures.items() if v["scope"] == "category"])
    print("series:", [k for k, v in figures.items() if v["scope"] == "series"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
