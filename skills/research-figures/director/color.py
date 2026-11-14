# -*- coding: utf-8 -*-
"""Materialize a reference colour family onto a custom atlas panel.

The library `apply_color_family.py` only knows the 113 D-index profiles.  A
director figure is a paper-specific composition, so it needs a literal-style
override: copy the panel Context, replace the categorical/semantic tokens with
the family's colours, and keep magnitude cmaps tied to the quantity registry.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import sys
from pathlib import Path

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
        tokens.setdefault("bars", {})["series"] = list(family["bar_series"])
    semantic = family.get("semantic") or {}
    palette.setdefault("semantic", {}).update({
        key: semantic[key] for key in ("ink", "line", "grid", "box", "warn",
                                       "positive", "highlight", "muted", "paper")
        if key in semantic
    })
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
