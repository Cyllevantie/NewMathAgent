# -*- coding: utf-8 -*-
"""Validate color families, profiles and bindings.

Checks are deliberately conservative: reference families may carry historical
exceptions; generated families must pass contrast, separation and grayscale
gates before they are accepted.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from color_family_lib import (  # noqa: E402
    FAMILY_DIR, GENERATED_DIR, get_profile, load_bindings, load_families,
    load_profiles,
)

DATA = ROOT / "figures" / "data"

HEX = set("0123456789abcdefABCDEF")
REQUIRED = [
    "schema_version", "id", "label", "role", "description", "anchor_pair",
    "anchor_pair_fill", "categorical_line", "categorical_fill",
    "bar_series", "semantic", "sequential", "diverging", "surface",
]
SEMANTIC_KEYS = ["ink", "line", "grid", "box", "warn", "positive",
                 "highlight", "muted", "paper"]
SCOPES = {"locked", "fixed", "magnitude", "series", "category"}
BAD_CMAPS = {"jet", "rainbow", "hsv", "gist_rainbow", "turbo"}
GOOD_DIVERGING = {"RdBu_r", "RdYlBu_r", "coolwarm", "Spectral_r", "PuOr_r",
                  "RdYlGn_r", "seismic"}
# Historical reference colours below 3:1 are not used as new line colours.
REFERENCE_EXCEPTIONS = {
    "C1": {"#60A5FA"},
}


def _rgb(hex_color: str):
    text = hex_color.lstrip("#")
    return tuple(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02X}" for c in rgb)


def _linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _luminance(hex_color: str) -> float:
    r, g, b = (_linear(c) for c in _rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(hex_color: str, background: str = "#FFFFFF") -> float:
    a, b = _luminance(hex_color), _luminance(background)
    high, low = max(a, b), min(a, b)
    return (high + 0.05) / (low + 0.05)


def _xyz(hex_color: str):
    r, g, b = (_linear(c) for c in _rgb(hex_color))
    return (r * 0.4124 + g * 0.3576 + b * 0.1805,
            r * 0.2126 + g * 0.7152 + b * 0.0722,
            r * 0.0193 + g * 0.1192 + b * 0.9505)


def _lab(hex_color: str):
    x, y, z = _xyz(hex_color)
    xn, yn, zn = 0.95047, 1.0, 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x / xn), f(y / yn), f(z / zn)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(a: str, b: str) -> float:
    la, aa, ba = _lab(a)
    lb, ab, bb = _lab(b)
    return math.sqrt((la - lb) ** 2 + (aa - ab) ** 2 + (ba - bb) ** 2)


def _cvd(hex_color: str) -> str:
    # Viénot-style deuteranopia approximation on linear RGB.
    r, g, b = (_linear(c) for c in _rgb(hex_color))
    r2 = 0.367322 * r + 0.860646 * g - 0.227968 * b
    g2 = 0.280085 * r + 0.672501 * g + 0.047413 * b
    b2 = -0.011820 * r + 0.042940 * g + 0.968881 * b
    def gamma(c):
        c = max(0.0, min(1.0, c))
        return 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c
    return _hex((gamma(r2), gamma(g2), gamma(b2)))


def _is_hex(value) -> bool:
    return (isinstance(value, str) and len(value) == 7 and value[0] == "#"
            and all(ch in HEX for ch in value[1:]))


def _check_colors(family: dict, issues: list[str], warnings: list[str]):
    name = family.get("id", "?")
    reference = family.get("role") == "reference"
    for key in ("categorical_line", "categorical_fill", "bar_series"):
        values = family.get(key)
        if not isinstance(values, list) or not 6 <= len(values) <= 12:
            issues.append(f"{name}: {key} must have 6–12 colors")
            continue
        if not all(_is_hex(value) for value in values):
            issues.append(f"{name}: {key} has invalid hex")
    line = [value for value in family.get("categorical_line", []) if _is_hex(value)]
    if len(set(line)) != len(line):
        issues.append(f"{name}: categorical_line has duplicates")
    exceptions = REFERENCE_EXCEPTIONS.get(name, set()) if reference else set()
    level = warnings if reference else issues
    for color in line:
        value = contrast(color)
        if value < 3.0 and color not in exceptions:
            level.append(f"{name}: {color} contrast {value:.2f} < 3.0")
    normal = [delta_e(a, b) for i, a in enumerate(line) for b in line[i + 1:]]
    if normal and min(normal) < 8:
        level.append(f"{name}: categorical_line min ΔE {min(normal):.1f} < 8")
    cvd = [delta_e(_cvd(a), _cvd(b)) for i, a in enumerate(line) for b in line[i + 1:]]
    if cvd and min(cvd) < 6:
        level.append(f"{name}: deuteranopia min ΔE {min(cvd):.1f} < 6")
    lums = [_luminance(color) for color in line]
    if lums and max(lums) - min(lums) < 0.22:
        level.append(f"{name}: categorical_line grayscale spread "
                     f"{max(lums) - min(lums):.2f} < 0.22")
    for key in ("anchor_pair", "anchor_pair_fill"):
        pair = family.get(key)
        if not isinstance(pair, list) or len(pair) != 2 or not all(_is_hex(c) for c in pair):
            issues.append(f"{name}: {key} must be two hex colors")
    sequential = family.get("sequential")
    if sequential in BAD_CMAPS:
        issues.append(f"{name}: sequential={sequential!r} is banned")
    diverging = family.get("diverging")
    if diverging == "Spectral":
        issues.append(f"{name}: unreversed Spectral flips positive/negative")
    elif diverging not in GOOD_DIVERGING:
        warnings.append(f"{name}: diverging={diverging!r} is not in the vetted set")
    semantic = family.get("semantic")
    if not isinstance(semantic, dict) or not all(key in semantic for key in SEMANTIC_KEYS):
        issues.append(f"{name}: semantic must contain {SEMANTIC_KEYS}")
    elif not all(_is_hex(semantic[key]) for key in SEMANTIC_KEYS):
        issues.append(f"{name}: semantic has invalid hex")


def check_family(family: dict) -> tuple[list[str], list[str]]:
    issues, warnings = [], []
    for key in REQUIRED:
        if key not in family:
            issues.append(f"{family.get('id', '?')}: missing {key}")
    if issues:
        return issues, warnings
    if family.get("schema_version") != 1:
        issues.append("schema_version must be 1")
    if family.get("role") not in {"reference", "generated"}:
        issues.append("role must be reference/generated")
    _check_colors(family, issues, warnings)
    return issues, warnings


def check_profiles() -> tuple[list[str], list[str]]:
    issues, warnings = [], []
    bindings = load_bindings()
    figures = load_profiles()
    for index, profile in figures.items():
        scope = profile.get("scope")
        if scope not in SCOPES:
            issues.append(f"{index}: scope={scope!r}")
        binding = profile.get("binding")
        if binding not in bindings:
            issues.append(f"{index}: binding={binding!r} not in color_bindings")
        families = profile.get("families") or []
        for family in families:
            if family not in load_families():
                issues.append(f"{index}: unknown family {family!r}")
        if scope in {"locked", "fixed"} and families:
            warnings.append(f"{index}: {scope} should not list families")
    return issues, warnings


def check_duplicate_ids() -> list[str]:
    seen = {}
    issues = []
    for path in list(FAMILY_DIR.glob("*.json")) + list(GENERATED_DIR.glob("*.json")):
        if path.name == "schema.json":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            issues.append(f"{path.name}: cannot read ({exc})")
            continue
        family_id = data.get("id")
        if not family_id:
            issues.append(f"{path.name}: missing id")
        elif family_id in seen:
            issues.append(f"duplicate family id {family_id}: {seen[family_id]} and {path.name}")
        else:
            seen[family_id] = path.name
    return issues


def check_coverage() -> list[str]:
    """Every category/series figure must actually match C2 STYLE paths."""
    from apply_color_family import _style_and_end
    from color_family_lib import resolve
    issues = []
    for manifest in DATA.glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        index = data.get("index", "")
        profile = get_profile(index)
        if profile.get("scope") not in {"category", "series"}:
            continue
        try:
            style, _ = _style_and_end(
                (manifest.parent / "figure.py").read_text(encoding="utf-8"),
                manifest.parent / "figure.py")
        except Exception as exc:  # noqa: BLE001 - report which figure fails
            issues.append(f"{index}: cannot read STYLE ({exc})")
            continue
        updates, _ = resolve(index, "C2", style)
        binding_name = profile.get("binding")
        if not updates:
            issues.append(f"{index}: C2 matched no STYLE paths (binding={binding_name})")
            continue
        binding = load_bindings().get(binding_name, {})
        data_roles = ("series", "bars", "bar_a", "bar_b", "pair", "fill_pairs")
        data_paths = {path for role in data_roles for path in binding.get(role, [])}
        if not (set(updates) & data_paths):
            issues.append(f"{index}: C2 only updated chrome paths "
                          f"(binding={binding_name})")
    return issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--family", help="validate one family JSON")
    ap.add_argument("--coverage", action="store_true",
                    help="check that every category/series figure matches C2 paths")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args(argv)
    if not (args.all or args.family):
        ap.error("give --all or --family PATH")
    issues, warnings = [], []
    if args.family:
        path = Path(args.family)
        data = json.loads(path.read_text(encoding="utf-8"))
        issues, warnings = check_family(data)
        label = path.name
    else:
        issues += check_duplicate_ids()
        for family_id, family in load_families().items():
            fam_issues, fam_warnings = check_family(family)
            issues += fam_issues
            warnings += fam_warnings
        prof_issues, prof_warnings = check_profiles()
        issues += prof_issues
        warnings += prof_warnings
        if args.coverage:
            issues += check_coverage()
        label = f"{len(load_families())} families, {len(load_profiles())} profiles"
    for issue in issues:
        print("FAIL", issue)
    for warning in warnings:
        print("WARN", warning)
    print(f"checked {label}: fail={len(issues)} warn={len(warnings)}")
    return 1 if issues or (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
