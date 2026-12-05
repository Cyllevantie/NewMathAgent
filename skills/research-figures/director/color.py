# -*- coding: utf-8 -*-
"""Materialize a reference colour family onto a custom atlas panel.

The library `apply_color_family.py` only knows the 113 D-index profiles.  A
director figure is a paper-specific composition, so it needs a literal-style
override: copy the panel Context, replace the categorical data colours with
the family's colours, and keep magnitude cmaps tied to the quantity registry.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import sys
from collections import Counter
from collections.abc import Mapping
from itertools import cycle
from pathlib import Path

import unicodedata

ATLAS = Path(__file__).resolve().parents[1] / "atlas"
FAMILY_DIR = ATLAS / "grammar" / "color_families"
if str(ATLAS / "tools") not in sys.path:
    sys.path.insert(0, str(ATLAS / "tools"))


def load_family(family_id: str) -> dict:
    candidates = [FAMILY_DIR / f"{family_id}.json",
                  *sorted(FAMILY_DIR.glob(f"{family_id}_*.json")),
                  *sorted(FAMILY_DIR.glob(f"generated/{family_id}_*.json"))]
    path = next((c for c in candidates if c.is_file()), None)
    if path is None:
        raise KeyError(f"unknown colour family {family_id!r}")
    return json.loads(path.read_text(encoding="utf-8"))


def _series_key(label) -> str:
    return " ".join(unicodedata.normalize("NFC", str(label)).split())


def _series_names(panel, groups) -> tuple[str, ...]:
    options = panel.get("options") or {}
    explicit = {"color_family", "color_scope", "colors", "color", "bar_colors", "palette"}
    if explicit.intersection(options) or explicit.intersection(panel):
        return ()
    from color_family_lib import load_profiles

    atlas = panel.get("atlas")
    profile = load_profiles().get(atlas, {})
    # D05 uses named series for its profiles despite the atlas demo's locked style.
    if atlas != "D05" and profile.get("scope") not in {"category", "series"}:
        return ()
    fields = panel.get("field_map") or {}
    binding = fields.get("series") or fields.get("groups")
    if not isinstance(binding, Mapping):
        return ()
    labels = binding.get("label")
    if isinstance(binding.get("dict"), Mapping):
        labels = binding["dict"]
    elif isinstance(binding.get("group"), str):
        labels = groups(panel.get("bundle"), binding["group"])
    elif not isinstance(labels, (list, tuple)):
        labels = binding.get("y")
    if not isinstance(labels, (list, tuple, Mapping)):
        return ()
    return tuple(dict.fromkeys(key for label in labels if (key := _series_key(label))))


def _named_swatches():
    from check_color_families import contrast

    # Prefer the visibly distinct anchors, then use the full vetted line palettes.
    families = [load_family(f"C{number}") for number in (1, 4, 5, 2, 6, 3, 8, 10, 9, 7)]
    pairs = [(family["categorical_line"][0], family["bar_series"][0])
             for family in families]
    for family in families:
        pairs.extend(zip(family["categorical_line"], cycle(family["categorical_fill"])))
    used_lines = set()
    used_fills = set()
    for line, fill in pairs:
        if (line.lower() in used_lines or fill.lower() in used_fills
                or contrast(line) < 3.0):
            continue
        used_lines.add(line.lower())
        used_fills.add(fill.lower())
        yield {"line": line, "fill": fill}


def named_panel_series(figures, root):
    """Discover the bound series names for each panel."""
    groups_cache = {}

    def group_names(bundle, field):
        if not root or not isinstance(bundle, str) or Path(bundle).name != bundle:
            return ()
        key = (bundle, field)
        if key not in groups_cache:
            import numpy as np

            path = Path(root) / "figures" / "data" / f"{bundle}.npz"
            labels = ()
            if path.is_file():
                try:
                    with np.load(path, allow_pickle=False) as data:
                        values = data[field]
                        if values.ndim == 1:
                            labels = tuple(str(value) for value in values)
                except (KeyError, OSError, ValueError):
                    pass  # The binder reports missing or malformed data.
            groups_cache[key] = labels
        return groups_cache[key]

    panel_names = {}
    for figure in figures:
        for index, panel in enumerate(figure.get("panels") or []):
            if not isinstance(panel, Mapping):
                continue
            if "color_family" not in figure:
                names = _series_names(panel, group_names)
                if names:
                    panel_names[(figure.get("figure_id"), index)] = names
    return panel_names


def allocate_series_colors(names, *, fixed=None):
    """Allocate only new names. Preserve every accepted line/fill pair."""
    colors = dict(fixed or {})
    missing = list(dict.fromkeys(name for name in names if name not in colors))
    if not missing:
        return colors
    swatches = list(_named_swatches())
    lines = Counter(str(pair["line"]).lower() for pair in colors.values())
    fills = Counter(str(pair["fill"]).lower() for pair in colors.values())
    for name in missing:
        pair = min(swatches, key=lambda s: (max(lines[s["line"].lower()],
                                                fills[s["fill"].lower()]),
                                           lines[s["line"].lower()] + fills[s["fill"].lower()]))
        colors[name] = pair
        lines[pair["line"].lower()] += 1
        fills[pair["fill"].lower()] += 1
    return colors


def apply_named(ctx, names, colors):
    """Apply known colours in binding order; assign a fallback only to unknown names."""
    if not colors:
        return ctx
    # The mapping's order is the fallback for templates with parallel arrays.
    keys = [_series_key(name) for name in names] if names else list(colors)
    colors = allocate_series_colors(keys, fixed=colors)
    tokens = copy.deepcopy(ctx.tokens)
    tokens.setdefault("palette", {})["series"] = [colors[name]["line"] for name in keys]
    bars = tokens.setdefault("bars", {})
    bars["series"] = [colors[name]["fill"] for name in keys]
    bars["gradient_color"] = bars["series"][0]
    return dataclasses.replace(ctx, tokens=tokens)


def bound_series_names(data):
    if not isinstance(data, Mapping):
        return ()
    for key in ("series", "groups"):
        values = data.get(key)
        if isinstance(values, Mapping):
            return tuple(values)
        if isinstance(values, (list, tuple)) and values and all(
                isinstance(value, Mapping) and value.get("label") is not None for value in values):
            return tuple(value["label"] for value in values)
    return ()


def apply(ctx, family_id: str | None, scope: str = "category"):
    """Return a Context copy with family colours; magnitude/locked pass through."""
    if not family_id or scope in {"magnitude", "locked", "fixed"}:
        return ctx
    family = load_family(family_id)
    tokens = copy.deepcopy(ctx.tokens)
    palette = tokens.setdefault("palette", {})
    if scope in {"category", "series"}:
        palette["series"] = list(family["categorical_line"])
    if scope == "category":
        bars = tokens.setdefault("bars", {})
        bars["series"] = list(family["bar_series"])
        bars["gradient_color"] = bars["series"][0]
    return dataclasses.replace(ctx, tokens=tokens)


def validate(family_id: str) -> dict:
    """Contrast/CVD/grayscale checks for one family's line palette."""
    import check_color_families as ccf
    family = load_family(family_id)
    line = list(family["categorical_line"])
    contrasts = [round(ccf.contrast(c), 2) for c in line]
    normal = [ccf.delta_e(a, b) for i, a in enumerate(line) for b in line[i + 1:]]
    cvd = [ccf.delta_e(ccf._cvd(a), ccf._cvd(b))
           for i, a in enumerate(line) for b in line[i + 1:]]
    lums = [ccf._luminance(c) for c in line]
    issues, warnings = [], []
    level = warnings if family.get("role") == "reference" else issues
    if min(contrasts) < 3.0:
        level.append(f"min contrast {min(contrasts):.2f} < 3.0")
    if normal and min(normal) < 8:
        level.append(f"min normal deltaE {min(normal):.1f} < 8")
    if cvd and min(cvd) < 6:
        level.append(f"min CVD deltaE {min(cvd):.1f} < 6")
    if lums and max(lums) - min(lums) < 0.22:
        level.append(f"grayscale spread {max(lums)-min(lums):.2f} < 0.22")
    return {"family": family_id, "role": family.get("role"),
            "contrasts": contrasts,
            "min_normal_deltaE": round(min(normal), 1) if normal else None,
            "min_cvd_deltaE": round(min(cvd), 1) if cvd else None,
            "grayscale_spread": round(max(lums) - min(lums), 2) if lums else None,
            "issues": issues, "warnings": warnings}
