# -*- coding: utf-8 -*-
"""Data-adaptation recipes for description-first figure composition.

A recipe is the bridge between a template chosen for its purpose and the
fields a claim actually has.  It may copy columns, derive a difference, split a
field, or turn a grid into groups; the result is a normal panel dict with a
derived bundle and a field_map, so the existing binder/renderer/audit chain
does not need a special case.

Recipes are deliberately data-shaped internally: the *choice* of recipe is
semantic (claim tags vs template purpose), but the *adaptation* must know where
the numbers live.  That is the split the old pool conflated.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_DATA_SCRIPTS = HERE.parent / "data-figures" / "scripts"
if str(_DATA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_DATA_SCRIPTS))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import derive_views  # noqa: E402
import intent  # noqa: E402
import recipe_readiness  # noqa: E402
from check_common import applicable_level  # noqa: E402
from custom_panels import family_of as custom_family  # noqa: E402

RECIPE_TAGS = {
    "profile_contrast": {"profile", "baseline", "bars", "contrast"},
    "field_front": {"field", "front", "ordered"},
    "event_timeline": {"timeline", "front", "threshold"},
    "ordered_ridgeline": {"distribution", "ordered", "profile"},
    "paired_distribution": {"paired", "distribution", "contrast"},
    "split_raincloud": {"distribution", "contrast", "ordered"},
    "contribution_waterfall": {"composition", "bars", "contrast"},
    "sensitivity_tornado": {"sensitivity", "baseline", "ranking"},
    "profile_family": {"profile", "ordered", "timeline"},
    "ecdf_groups": {"distribution", "timeline", "threshold"},
    "grouped_box": {"distribution", "ranking", "contrast"},
    "full_violin": {"distribution", "contrast", "ordered"},
    "group_raincloud": {"distribution", "contrast", "ordered"},
    "raincloud": {"distribution", "contrast", "ordered"},
    "double_histogram": {"distribution", "contrast"},
    "regression_scatter": {"calibration", "correlation", "contrast"},
    "density_scatter": {"calibration", "correlation", "distribution"},
    "convergence_curve": {"convergence", "ordered"},
    "interval_points": {"ranking", "contrast", "distribution"},
    "faceted_profiles": {"profile", "ordered", "contrast"},
    "sampled_bars": {"profile", "bars", "contrast"},
    "box_mean_line": {"distribution", "ordered", "trend"},
    "paired_dumbbell": {"paired", "contrast", "distribution"},
    "histogram_density": {"distribution", "profile"},
    "sensitivity_points": {"sensitivity", "ranking", "contrast"},
    "ranking_bars": {"ranking", "bars", "contrast"},
    "correlation_matrix": {"correlation", "matrix", "heatmap", "contrast"},
    "scatter_matrix": {"correlation", "matrix", "distribution"},
    "small_scatter_matrix": {"correlation", "matrix", "distribution"},
    "bubble_matrix": {"correlation", "matrix", "heatmap"},
    "dot_matrix": {"matrix", "heatmap", "ranking"},
    "matrix_heatmap": {"matrix", "heatmap", "field", "surface"},
    "matrix_bars_3d": {"matrix", "surface", "field"},
    "heatmap_side_bars": {"matrix", "heatmap", "composition", "field"},
    "profile_waterfall": {"profile", "timeline", "ordered"},
    "density_contour": {"field", "distribution", "density", "surface"},
    "circular_bars": {"sensitivity", "ranking", "composition"},
    "overlaid_histogram": {"distribution", "contrast", "shape"},
    "paired_half_violin": {"paired", "distribution", "contrast"},
    "grouped_paired_raincloud": {"paired", "distribution", "contrast"},
    "interval_panels": {"ranking", "interval", "distribution", "contrast"},
    "mean_point_plot": {"ranking", "trend", "contrast"},
    "dual_axis_bands": {"trend", "contrast", "bars"},
    "multi_series_line": {"timeline", "profile", "contrast"},
    "dual_axis_line": {"trend", "contrast", "timeline"},
    "phase_timeline": {"timeline", "trend", "threshold"},
    "polar_field_section": {"field", "spatial", "profile", "section"},
    "pareto_bars": {"ranking", "composition", "bars", "trend"},
}
RECIPE_ATLAS = {
    "profile_contrast": "D62",
    "field_front": "D66",
    "event_timeline": "D29",
    "ordered_ridgeline": "D39",
    "paired_distribution": "D07",
    "split_raincloud": "D12",
    "contribution_waterfall": "D45",
    "sensitivity_tornado": "D46",
    "profile_family": "D05",
    "ecdf_groups": "D38",
    "grouped_box": "D09",
    "full_violin": "D36",
    "group_raincloud": "D10",
    "raincloud": "D52",
    "double_histogram": "D58",
    "regression_scatter": "D49",
    "density_scatter": "D65",
    "convergence_curve": "D28",
    "interval_points": "D14",
    "faceted_profiles": "D06",
    "sampled_bars": "D15",
    "box_mean_line": "D53",
    "paired_dumbbell": "D08",
    "histogram_density": "D54",
    "sensitivity_points": "D71",
    "ranking_bars": "D72",
    "correlation_matrix": "D19",
    "scatter_matrix": "D20",
    "small_scatter_matrix": "D60",
    "bubble_matrix": "D64",
    "dot_matrix": "D43",
    "matrix_heatmap": "D18",
    "matrix_bars_3d": "D73",
    "heatmap_side_bars": "D77",
    "profile_waterfall": "D96",
    "density_contour": "D97",
    "circular_bars": "D74",
    "overlaid_histogram": "D37",
    "paired_half_violin": "D55",
    "grouped_paired_raincloud": "D59",
    "interval_panels": "D63",
    "mean_point_plot": "D70",
    "dual_axis_bands": "D78",
    "multi_series_line": "D69",
    "dual_axis_line": "D111",
    "phase_timeline": "D112",
    "polar_field_section": "D113",
    "pareto_bars": "D78",
}
FAMILY = {
    "D62": "line", "D66": "field3d", "D29": "line",
    "D39": "distribution", "D07": "distribution", "D46": "category",
    "D12": "distribution", "D45": "category",
    "D05": "line", "D38": "line", "D09": "distribution",
    "D36": "distribution", "D10": "distribution", "D52": "distribution",
    "D58": "distribution", "D49": "line", "D65": "line",
    "D28": "line", "D14": "category",
    "D06": "line", "D15": "category", "D53": "distribution",
    "D08": "distribution", "D54": "distribution",
    "D71": "category", "D72": "category",
    "D19": "matrix", "D20": "matrix", "D60": "matrix", "D64": "matrix",
    "D43": "matrix", "D18": "matrix", "D77": "matrix",
    "D73": "field3d", "D96": "field3d", "D97": "field3d",
    "D74": "circular", "D37": "distribution", "D55": "distribution",
    "D59": "distribution", "D63": "category", "D70": "line",
    "D78": "category", "D69": "line",
    "D111": "line", "D112": "line", "D113": "field3d",
}


def _load(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def _bundle(root: Path, name: str) -> dict:
    path = root / "figures" / "data" / f"{name}.npz"
    with derive_views.open_npz(root, path) as npz:
        return {key: npz[key] for key in npz.files}


def _field_set(entry: dict) -> set[str]:
    return set((entry.get("fields") or {}).keys())


def _role_fields(entry: dict, role: str) -> list[str]:
    return [name for name, meta in (entry.get("fields") or {}).items()
            if isinstance(meta, dict) and role in (meta.get("roles") or [])]


def _field_roles(entry: dict, name: str) -> set[str]:
    meta = (entry.get("fields") or {}).get(name) or {}
    return set(meta.get("roles") or []) if isinstance(meta, dict) else set()


def _series_fields(entry: dict) -> list[str]:
    """Series that are plot targets; ``auxiliary`` marks coordinates/indices."""
    return [name for name in _role_fields(entry, "series")
            if "auxiliary" not in _field_roles(entry, name)]


def _sensitivity_pairs(entry: dict) -> list[tuple[str, str, str]]:
    """Relative-change series + their category labels, discovered by name.

    A bundle may store one sensitivity group per prefix (``q3_pct`` with
    ``cats3``); do not hardcode a particular paper's group names.
    """
    fields = _field_set(entry)
    pairs: list[tuple[str, str, str]] = []
    for value in sorted(fields):
        match = re.match(r"^(?P<prefix>[A-Za-z]+\d+)_pct$", value)
        if not match:
            continue
        prefix = match.group("prefix")
        digits = "".join(ch for ch in prefix if ch.isdigit())
        candidates = (f"cats{digits}", f"{prefix}_cats",
                      f"labels{digits}", f"{prefix}_labels")
        label = next((name for name in candidates if name in fields), "")
        if label:
            pairs.append((prefix.upper(), label, value))
    return pairs


def _sensitivity_label(entry: dict, value: str) -> str:
    """Category field paired with a ``*_pct`` series, else the series itself."""
    for _group, label, candidate in _sensitivity_pairs(entry):
        if candidate == value:
            return label
    return value


def _structures(entry: dict, kind: str) -> list[dict]:
    return [s for s in (entry.get("structures") or [])
            if isinstance(s, dict) and str(s.get("kind")) == kind]


def _series_for_ref(entry: dict, ref: dict, available) -> list[str]:
    """Series named by the ref, or those sharing the ref value's prefix.

    A grid claim names one value field; do not pull a different quantity's
    series into the panel just because they live in the same bundle.
    """
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    all_series = [name for name in _series_fields(entry) if name in available]
    wanted = ref_fields.get("series")
    if isinstance(wanted, list) and wanted:
        return [str(x) for x in wanted if str(x) in all_series]
    value = str(ref_fields.get("value") or "")
    if value in all_series:
        return [value]
    prefix = value.split("_", 1)[0] + "_" if "_" in value else ""
    if prefix:
        return [name for name in all_series if name.startswith(prefix)]
    return list(all_series)


def _token(value: str) -> str:
    return (str(value).replace("/", "_").replace("\\", "_")
            .replace(".", "_").replace("-", "_"))


def _numeric(name: str) -> tuple[int, str]:
    digits = "".join(ch for ch in str(name) if ch.isdigit())
    return (int(digits) if digits else 10 ** 9, str(name))


_FIELD_SUFFIX_LABELS = {"center": "中心", "surface": "表面",
                        "mean": "平均", "field": "场"}


def _field_label(name: str, claim: dict | None = None) -> str:
    """Field label: claim labels first, else a generic suffix split."""
    text = str(name)
    labels = (claim or {}).get("labels")
    if isinstance(labels, dict) and text in labels:
        return str(labels[text])
    base, sep, tail = text.rpartition("_")
    suffix = _FIELD_SUFFIX_LABELS.get(tail.lower())
    if sep and suffix:
        return f"{suffix} {base}"
    return text


def _value_label(name: str) -> str:
    """Generic value label: only unit-free transforms, else the raw name."""
    lower = str(name).lower()
    if lower.endswith("_pct") or "percent" in lower:
        return "相对变化 / %"
    if lower.endswith("_ratio") or lower == "ratio":
        return "比值"
    return str(name)


def _display_scale(matrix) -> float:
    """Pick a power-of-ten display scale for a matrix with tiny/huge values."""
    values = np.asarray(matrix, float)
    finite = values[np.isfinite(values)]
    peak = float(np.nanmax(np.abs(finite))) if finite.size else 0.0
    if peak == 0.0:
        return 1.0
    if peak < 1e-6:
        return 1e9
    if peak < 1e-3:
        return 1e6
    if peak < 1.0:
        return 1e3
    if peak > 1e4:
        return 1e-3
    return 1.0


def _axis_field_label(entry: dict, name: str) -> str:
    """Axis label from field metadata: role picks the noun, unit the suffix."""
    meta = (entry.get("fields") or {}).get(name) or {}
    roles = set(meta.get("roles") or [])
    unit = str(meta.get("unit") or "")
    if "time" in roles:
        label = "时间"
    elif "spatial" in roles:
        label = "位置"
    else:
        label = str(name)
    return f"{label} / {unit}" if unit else label


def _scaled_label(name: str, scale: float) -> str:
    label = _value_label(name)
    if scale == 1.0:
        return label
    exponent = int(round(np.log10(scale)))
    return f"{label} ×10^{exponent}"


def _level(root: Path, bundle: str, entry: dict) -> float | None:
    values = _bundle(root, bundle)
    for name in ("level", "threshold"):
        if name in values:
            try:
                return float(np.asarray(values[name]).reshape(-1)[0])
            except (TypeError, ValueError, IndexError):
                return None
    return None


def _derive(root: Path, name: str, op: str, source: str, params: dict) -> dict:
    return derive_views.derive(root, name, op, source, params)


def _ref_value(entry: dict, ref: dict) -> str:
    """The grid value the claim names, or one implied by its value/series name."""
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    grid_values = [str(structure.get("value") or "")
                   for kind in ("grid", "response_surface")
                   for structure in _structures(entry, kind)]
    value = str(ref_fields.get("value") or "")
    series = ref_fields.get("series")
    names = ([str(item) for item in series]
             if isinstance(series, list) and series else [])
    if value:
        names = [value] + names
    for name in names:
        if name in grid_values:
            return name
        prefix = name.split("_", 1)[0] + "_" if "_" in name else ""
        if prefix:
            match = next((candidate for candidate in grid_values
                          if candidate.startswith(prefix)), "")
            if match:
                return match
    return ""


def _matrix_spec(entry: dict, ref: dict, values: dict) -> dict | None:
    """Find a rows x columns numeric matrix and its two label columns.

    A response surface (x, y, z) and a declared matrix (row, column, matrix)
    are the same shape for drawing; this keeps the matrix recipes from caring
    which one the bundle author used.
    """
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    wanted = _ref_value(entry, ref) or str(ref_fields.get("matrix") or "")
    candidates = []
    for structure in _structures(entry, "matrix"):
        rows = str(structure.get("row") or structure.get("rows") or "")
        columns = str(structure.get("column") or structure.get("columns") or "")
        matrix = str(structure.get("matrix") or structure.get("value") or "")
        if rows in values and columns in values and matrix in values:
            candidates.append((matrix, rows, columns, "matrix"))
    for kind in ("response_surface", "grid"):
        for structure in _structures(entry, kind):
            x_name = str(structure.get("x") or "")
            y_name = str(structure.get("y") or "")
            z_name = str(structure.get("value") or "")
            if x_name in values and y_name in values and z_name in values:
                candidates.append((z_name, y_name, x_name, kind))
    if wanted:
        if not any(item[0] == wanted for item in candidates):
            return None
        candidates.sort(key=lambda item: 0 if item[0] == wanted else 1)
    for matrix, rows, columns, kind in candidates:
        array = np.asarray(values[matrix])
        if array.ndim != 2:
            continue
        if array.shape == (np.size(values[rows]), np.size(values[columns])):
            return {"matrix": matrix, "rows": rows, "columns": columns,
                    "kind": kind, "transpose": False}
        if array.shape == (np.size(values[columns]), np.size(values[rows])):
            return {"matrix": matrix, "rows": rows, "columns": columns,
                    "kind": kind, "transpose": True}
    return None


def _series_variables(entry: dict, ref: dict, values: dict,
                      limit: int = 6) -> tuple[list[str], str]:
    """Same-length numeric series usable as the variables of a pair plot."""
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    all_series = [name for name in _series_fields(entry) if name in values]
    wanted = ref_fields.get("series")
    if isinstance(wanted, list) and wanted:
        preferred = [str(name) for name in wanted if str(name) in all_series]
    else:
        value = str(ref_fields.get("value") or "")
        prefix = value.split("_", 1)[0] + "_" if "_" in value else ""
        preferred = [name for name in all_series if prefix and name.startswith(prefix)]
        # A claim naming T_field must not fall back to the C_* profiles in the
        # same bundle just because the T_* profiles were not pre-cut.
        if prefix and not preferred:
            return [], ""
    series = preferred if len(preferred) >= 2 else list(all_series)
    if not series:
        return [], ""
    sizes = {}
    for name in series:
        sizes[np.size(values[name])] = sizes.get(np.size(values[name]), 0) + 1
    size = max(sizes, key=sizes.get)
    series = [name for name in series if np.size(values[name]) == size]
    varied = []
    for name in series:
        array = np.asarray(values[name], float).reshape(-1)
        if array.size >= 5 and np.isfinite(array).any() and np.nanstd(array) > 0:
            varied.append(name)
    series = sorted(varied, key=_numeric)
    if len(series) > limit:
        picks = sorted(set(np.linspace(0, len(series) - 1, limit)
                           .round().astype(int).tolist()))
        series = [series[index] for index in picks]
    x_name = str(ref_fields.get("x") or "")
    if x_name not in values or np.size(values[x_name]) != size:
        x_fields = (_role_fields(entry, "x") + _role_fields(entry, "time")
                    + _role_fields(entry, "spatial"))
        x_name = next((name for name in x_fields
                       if name in values and np.size(values[name]) == size), "")
    return series, x_name


def _correlation_bundle(root: Path, figure: dict, claim: dict, bundle: str,
                        series: list[str], suffix: str) -> tuple[str, list[str]] | None:
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_{suffix}")
    try:
        derived = _derive(
            root, name, "correlation", f"{bundle}:{series[0]}",
            {"sources": [f"{bundle}:{item}" for item in series]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    if not {"variables", "matrix"} <= set(fields):
        return None
    return f"derived/{name}", fields


def _split_feature_bundle(root: Path, figure: dict, claim: dict, bundle: str,
                          entry: dict, ref: dict, suffix: str):
    """Grid -> time windows x (center, surface) -> paired features."""
    grids = _structures(entry, "grid") + _structures(entry, "response_surface")
    if not grids:
        return None
    wanted = _ref_value(entry, ref)
    grid = next((item for item in grids
                 if str(item.get("value")) == wanted), grids[0])
    if wanted and str(grid.get("value")) != wanted:
        return None
    x_name = str(grid.get("x") or "")
    y_name = str(grid.get("y") or "")
    z_name = str(wanted or grid.get("value") or "")
    values = _bundle(root, bundle)
    if not all(name in values for name in (x_name, y_name, z_name)):
        return None
    x = np.asarray(values[x_name], float)
    z = np.asarray(values[z_name], float)
    if x.size < 4 or z.ndim != 2 or x.size != z.shape[1]:
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_{suffix}")
    try:
        split = _derive(
            root, name + "_split", "split_groups", f"{bundle}:{z_name}",
            {"x": f"{bundle}:{x_name}", "y": f"{bundle}:{y_name}",
             "axis": 0, "n": 4, "split_at": float(np.median(x)),
             "sides": ["中心区", "表面区"], "balanced": True})
        features = _derive(
            root, name, "features", f"derived/{name}_split:value",
            {"group": f"derived/{name}_split:group",
             "side": f"derived/{name}_split:side"})
        with derive_views.open_npz(root, root / features["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    if not {"feature", "a", "b"} <= set(fields):
        return None
    return f"derived/{name}", fields, z_name


def _panel(claim_id: str, atlas: str, bundle: str, fields: list[str],
           field_map: dict, options: dict, why: str, role: str = "support") -> dict:
    return {
        "panel_id": "",
        "role": role,
        "claim_id": claim_id,
        "atlas": atlas,
        "bundle": bundle,
        "fields": list(fields),
        "field_map": field_map,
        "options": options,
        "family": FAMILY.get(atlas) or custom_family(atlas),
        "why": why,
    }


def _profile_contrast(root: Path, figure: dict, claim: dict,
                      bundle: str, entry: dict, ref: dict) -> dict | None:
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    values = _bundle(root, bundle)
    all_series = _series_fields(entry)
    x_candidates = _role_fields(entry, "x") + _role_fields(entry, "spatial")
    if ref_fields.get("x"):
        x_candidates = [str(ref_fields["x"])] + x_candidates
    grid = _structures(entry, "grid")

    def _pick_x(length: int | None, spatial_only: bool = False) -> str | None:
        for name in dict.fromkeys(x_candidates):
            if name not in values:
                continue
            if length is not None and np.size(values[name]) != length:
                continue
            roles = set(((entry.get("fields") or {}).get(name) or {}).get("roles") or [])
            if spatial_only and "spatial" not in roles:
                continue
            if not spatial_only and not (roles & {"spatial", "time"}) \
                    and not any(token in name.lower()
                                for token in ("r_", "r0", "t_", "time", "cm", "h")):
                continue
            return name
        return None

    # Series mode: the claim names two profiles or two time histories.
    wanted = ref_fields.get("series")
    if isinstance(wanted, list) and wanted:
        series = [str(x) for x in wanted if str(x) in all_series]
    else:
        value = str(ref_fields.get("value") or "")
        prefix = value.split("_", 1)[0] + "_" if "_" in value else ""
        series = ([name for name in all_series if name.startswith(prefix)]
                  if prefix else [])
    series = [name for name in series if name in values]
    if len(series) >= 2:
        ordered = sorted(series, key=_numeric)
        initial, final = ordered[0], ordered[-1]
        x_name = _pick_x(np.size(values[initial]))
        if x_name and initial != final \
                and np.shape(values[initial]) == np.shape(values[final]):
            name = (f"view_{_token(figure.get('figure_id'))}_"
                    f"{_token(claim.get('claim_id'))}_{_token(bundle)}_profile")
            try:
                derived = _derive(
                    root, name, "columns", f"{bundle}:{x_name}",
                    {"sources": [f"{bundle}:{x_name}", f"{bundle}:{initial}",
                                 f"{bundle}:{final}"],
                     "derived": [{"source": f"{bundle}:{initial}",
                                  "op": "difference",
                                  "params": {"other": f"{bundle}:{final}"},
                                  "prefix": "drop_"}]})
                with derive_views.open_npz(root, root / derived["path"]) as npz:
                    fields = list(npz.files)
            except (OSError, ValueError, KeyError):
                fields = []
            field_map = {"x": x_name, "profile": final, "baseline": initial,
                         "bars": "drop_value"}
            if set(field_map.values()) <= set(fields):
                xlabel = _axis_field_label(entry, x_name)
                return _panel(
                    str(claim.get("claim_id")), "D62", f"derived/{name}",
                    fields, field_map,
                    {"xlabel": xlabel, "ylabel": _value_label(final),
                     "xtick_step": 10, "bar_step": 5},
                    f"由 {bundle} 的 {initial} 与 {final} 两条序列派生差值柱："
                    "最终剖面为线、初始剖面为基线、每点降幅为背景柱。",
                    role="comparison")

    # Grid mode: the claim names a grid value, not two pre-cut series.  Take
    # the first and last profile along the grid's y axis and derive the drop
    # bars; this is the "split one shape into two" path.
    value = str(ref_fields.get("value") or "")
    if not value and grid:
        value = str(grid[0].get("value") or "")
    if value not in values or not grid:
        return None
    grid_entry = next((g for g in grid if str(g.get("value")) == value), grid[0])
    x_name = str(grid_entry.get("x") or "")
    y_name = str(grid_entry.get("y") or "")
    if x_name not in values or y_name not in values:
        return None
    x_name = _pick_x(np.size(values[x_name]), spatial_only=True) or x_name
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_profile")
    try:
        profiles = _derive(
            root, name + "_p", "profiles", f"{bundle}:{value}",
            {"x": f"{bundle}:{x_name}", "y": f"{bundle}:{y_name}", "n": 2})
        with derive_views.open_npz(root, root / profiles["path"]) as npz:
            profile_fields = list(npz.files)
        if "profile_0" not in profile_fields or "profile_1" not in profile_fields:
            return None
        derived = _derive(
            root, name, "columns", f"derived/{name}_p:profile_0",
            {"sources": [f"derived/{name}_p:x",
                         f"derived/{name}_p:profile_0",
                         f"derived/{name}_p:profile_1"],
             "names": {f"derived/{name}_p:x": x_name},
             "derived": [{"source": f"derived/{name}_p:profile_0",
                          "op": "difference",
                          "params": {"other": f"derived/{name}_p:profile_1"},
                          "prefix": "drop_"}]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
            profile_values = np.asarray(npz["profile_1"], float)
            change_values = np.asarray(npz["drop_value"], float)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"x": x_name, "profile": "profile_1",
                 "baseline": "profile_0", "bars": "drop_value"}
    if not set(field_map.values()) <= set(fields):
        return None
    # Bars start at zero.  If the profile lives far above its own change
    # (temperature in °C vs a few °C of change), the bars dominate the axis
    # and flatten the curve; that is the template's documented "量纲差太远"
    # failure, so leave D62 for a same-scale quantity.
    change_max = float(np.nanmax(np.abs(change_values))) if change_values.size else 0.0
    if change_max > 0 and float(np.nanmin(profile_values)) > 3.0 * change_max:
        return None
    xlabel = _axis_field_label(entry, x_name)
    return _panel(
        str(claim.get("claim_id")), "D62", f"derived/{name}", fields, field_map,
        {"xlabel": xlabel, "ylabel": _value_label(value),
         "xtick_step": 10, "bar_step": 5},
        f"把 {bundle} 的 {value} 沿 {y_name} 取首末两条剖面，"
        "派生差值柱：末态剖面、初态基线、每点变化量三种形状同屏。",
        role="comparison")


def _field_front(root: Path, figure: dict, claim: dict,
                 bundle: str, entry: dict, ref: dict) -> dict | None:
    grids = _structures(entry, "grid")
    if not grids:
        return None
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    value = str(ref_fields.get("value") or "")
    grid = next((g for g in grids if str(g.get("value")) == value), grids[0])
    x_name, y_name, z_name = (str(ref_fields.get("x") or grid.get("x") or ""),
                              str(ref_fields.get("y") or grid.get("y") or ""),
                              str(ref_fields.get("value") or grid.get("value") or ""))
    if not all((x_name, y_name, z_name)):
        return None
    level = _level(root, bundle, entry)
    if level is None:
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_front")
    try:
        derived = _derive(
            root, name, "columns", f"{bundle}:{z_name}",
            {"sources": [f"{bundle}:{x_name}", f"{bundle}:{y_name}",
                         f"{bundle}:{z_name}"],
             "derived": [{"source": f"{bundle}:{z_name}", "op": "front",
                          "params": {"x": f"{bundle}:{x_name}",
                                     "y": f"{bundle}:{y_name}",
                                     "level": level}}]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
            z = np.asarray(npz[z_name], float)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {
        "x": x_name, "y": y_name, "z": z_name,
        "mask_boundary": {"x": "mask_x", "y": "mask_y"},
        "front": {"x": "front_x", "y": "front_y"},
    }
    if not set(["mask_x", "mask_y", "front_x", "front_y"]) <= set(fields):
        return None
    lo, hi = float(np.nanmin(z)), float(np.nanmax(z))
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return None
    # Put several bands below the threshold: in a drying field most cells are
    # dry, so an even min..max ladder paints the whole domain the same pale
    # colour and hides the front.
    ladder = [lo, level * 0.5, level, level * 2,
              hi * 0.25, hi * 0.5, hi * 0.75, hi]
    levels = sorted({round(float(v), 6) for v in ladder
                     if lo <= float(v) <= hi})
    if len(levels) < 4:
        levels = sorted({round(float(v), 6) for v in
                         np.linspace(lo, hi, 8).tolist() + [level]})
    xlabel = _axis_field_label(entry, x_name)
    ylabel = _axis_field_label(entry, y_name)
    zunit = str(((entry.get("fields") or {}).get(z_name) or {}).get("unit") or "")
    return _panel(
        str(claim.get("claim_id")), "D66", f"derived/{name}", fields, field_map,
        {"levels": levels, "cbar_label": _value_label(z_name),
         "xlabel": xlabel, "ylabel": ylabel, "show_mask": False},
        f"由 {bundle} 的 {z_name} 在 {level:g}{' ' + zunit if zunit else ''} "
        "处派生前沿曲线：场值、掩膜边界与阈值前沿同屏，直接读前沿推进。",
        role="hero")


def _event_timeline(root: Path, figure: dict, claim: dict,
                    bundle: str, entry: dict, ref: dict) -> dict | None:
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    all_series = _series_fields(entry)
    wanted = ref_fields.get("series")
    if isinstance(wanted, list) and wanted:
        series = [str(x) for x in wanted if str(x) in all_series]
    elif str(ref_fields.get("value") or "") in all_series:
        series = [str(ref_fields["value"])]
    else:
        series = list(all_series)
    times = _role_fields(entry, "time") + _role_fields(entry, "x")
    # A timeline with one event is a point on a line; the line/zoom already
    # shows it.  Only build a timeline when there are several events to order.
    if len(series) < 2 or not times:
        return None
    level = _level(root, bundle, entry)
    if level is None:
        return None
    time_name = str(ref_fields.get("time") or times[0])
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_events")
    labels = [_series_label(name) for name in series]
    try:
        derived = _derive(
            root, name, "events", f"{bundle}:{series[0]}",
            {"sources": [f"{bundle}:{s}" for s in series],
             "time": f"{bundle}:{time_name}", "level": level,
             "labels": labels})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
            event_count = int(np.asarray(npz["event"]).size)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"events": {"labels": "event", "times": "time"}}
    panel = _panel(
        str(claim.get("claim_id")), "D29", f"derived/{name}", fields, field_map,
        {"xlabel": _axis_field_label(entry, time_name)},
        f"对 {bundle} 的 {len(series)} 条时程分别求首次穿越 {level:g} 的时刻，"
        "按时间排成事件轴，直接读先后顺序。",
        role="comparison")
    panel["_events"] = event_count
    return panel


def _ordered_ridgeline(root: Path, figure: dict, claim: dict,
                       bundle: str, entry: dict, ref: dict) -> dict | None:
    grids = _structures(entry, "grid")
    if not grids:
        return None
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    value = str(ref_fields.get("value") or "")
    grid = next((g for g in grids if str(g.get("value")) == value), grids[0])
    x_name, y_name, z_name = (str(ref_fields.get("x") or grid.get("x") or ""),
                              str(ref_fields.get("y") or grid.get("y") or ""),
                              str(ref_fields.get("value") or grid.get("value") or ""))
    if not all((x_name, y_name, z_name)):
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_ridge")
    try:
        derived = _derive(
            root, name, "groups", f"{bundle}:{z_name}",
            {"axis": 0, "n": 6, "labels": f"{bundle}:{y_name}"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"groups": {"group": "group", "value": "value"}}
    return _panel(
        str(claim.get("claim_id")), "D39", f"derived/{name}", fields, field_map,
        {"xlabel": _value_label(z_name), "overlap": 1.5},
        f"把 {bundle} 的 {z_name} 按 {y_name} 切成 6 组分布，沿时间堆成山脊；"
        "读分布整体迁移而不是逐格取值。",
        role="comparison")


def _paired_distribution(root: Path, figure: dict, claim: dict,
                         bundle: str, entry: dict, ref: dict) -> dict | None:
    series = _series_fields(entry)
    values = _bundle(root, bundle)
    # Prefer two long, same-length series (a per-radius pair) over a two-row
    # summary table; a dumbbell with two points is not a distribution.
    if len(series) == 2:
        a, b = sorted(series, key=_numeric)
        try:
            if np.asarray(values[a]).size > 10 \
                    and np.shape(values[a]) == np.shape(values[b]):
                return _panel(
                    str(claim.get("claim_id")), "D07", bundle, [a, b],
                    {"before": a, "after": b},
                    {"labels": ["前", "后"], "ylabel": "值"},
                    "同一网格上的两组配对值画成配对云雨，逐对读两组的差。",
                    role="comparison")
        except KeyError:
            pass
    paired = _structures(entry, "paired")
    if paired:
        a, b = str(paired[0].get("a") or ""), str(paired[0].get("b") or "")
        if a and b:
            return _panel(
                str(claim.get("claim_id")), "D07", bundle, [a, b],
                {"before": a, "after": b},
                {"labels": ["前", "后"], "ylabel": "值"},
                "同一组配对值画成配对云雨，逐对读两组的差。",
                role="comparison")
    return None


def _split_raincloud(root: Path, figure: dict, claim: dict,
                     bundle: str, entry: dict, ref: dict) -> dict | None:
    """D12: one grid -> time windows -> center/surface paired distributions."""
    if any(str(p.get("atlas")) in {"D11", "D12", "D13"}
           for p in figure.get("panels") or []):
        return None
    grids = _structures(entry, "grid")
    if not grids:
        return None
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    value = str(ref_fields.get("value") or "")
    grid = next((g for g in grids if str(g.get("value")) == value), grids[0])
    # A split is defined on the grid's spatial axis, not on the claim's
    # series/time axis; use the grid declaration as the source of truth.
    x_name, y_name, z_name = (str(grid.get("x") or ""),
                              str(grid.get("y") or ""),
                              str(ref_fields.get("value") or grid.get("value") or ""))
    values = _bundle(root, bundle)
    if not all(name in values for name in (x_name, y_name, z_name)):
        return None
    x = np.asarray(values[x_name], float)
    z = np.asarray(values[z_name], float)
    if x.size < 4 or z.ndim != 2 or x.size != z.shape[1]:
        return None
    split_at = float(np.median(x))
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_split")
    try:
        derived = _derive(
            root, name, "split_groups", f"{bundle}:{z_name}",
            {"x": f"{bundle}:{x_name}", "y": f"{bundle}:{y_name}",
             "axis": 0, "n": 4, "split_at": split_at,
             "sides": ["中心区", "表面区"]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"groups": {"group": "group", "value": "value",
                            "side": "side", "form": "pairs"}}
    return _panel(
        str(claim.get("claim_id")), "D12", f"derived/{name}", fields, field_map,
        {"labels": ["中心区", "表面区"], "xlabel": _value_label(z_name)},
        f"把 {bundle} 的 {z_name} 按 {y_name} 切成 4 个时间窗，"
        f"每窗按 {x_name} 中位数 {split_at:g} 分成中心/表面两组，画背靠背半小提琴。",
        role="comparison")


def _ordered_ridgeline(root: Path, figure: dict, claim: dict,
                       bundle: str, entry: dict, ref: dict) -> dict | None:
    """D39: ordered group -> ridgelines; reject near-constant groups."""
    fields = _field_set(entry)
    if {"group", "value"} <= fields:
        field_map = {"groups": {"group": "group", "value": "value"}}
        return _panel(
            str(claim.get("claim_id")), "D39", bundle, sorted(fields), field_map,
            {"xlabel": "值"},
            "多组分布沿有序维度堆成山脊，直接看位置/宽度迁移。",
            role="comparison")
    grids = _structures(entry, "grid")
    if not grids:
        return None
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    # A series ref (C_center/C_surface) implies the C_field grid; do not fall
    # back to grids[0], which is often the temperature field in the same bundle.
    value = _ref_value(entry, ref)
    grid = next((g for g in grids if str(g.get("value")) == value), None)
    if grid is None:
        if value:
            return None
        grid = grids[0]
    x_name, y_name, z_name = (str(ref_fields.get("x") or grid.get("x") or ""),
                              str(ref_fields.get("y") or grid.get("y") or ""),
                              str(grid.get("value") or ""))
    values = _bundle(root, bundle)
    if z_name not in values or y_name not in values:
        return None
    # Reject near-constant groups before writing a derived view; otherwise a
    # rejected ridge would remain in derived_manifest and be reused.
    field = np.asarray(values[z_name], float)
    axis = np.asarray(values[y_name], float).reshape(-1)
    if field.ndim != 2 or field.shape[0] != axis.size or axis.size < 2:
        return None
    edges = np.linspace(0, axis.size, 7).round().astype(int)
    spans = []
    for index in range(6):
        start, stop = int(edges[index]), int(edges[index + 1])
        chunk = field[start:stop, :].ravel()
        if chunk.size > 1:
            spans.append(float(np.nanstd(chunk)))
    if not spans or float(np.median(spans)) < 0.12 * max(
            float(np.nanmax(field) - np.nanmin(field)), 1e-12):
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_ridge")
    try:
        derived = _derive(
            root, name, "groups", f"{bundle}:{z_name}",
            {"axis": 0, "n": 6, "labels": f"{bundle}:{y_name}"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields_out = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"groups": {"group": "group", "value": "value"}}
    return _panel(
        str(claim.get("claim_id")), "D39", f"derived/{name}", fields_out,
        field_map, {"xlabel": _value_label(z_name), "overlap": 1.5},
        f"把 {bundle} 的 {z_name} 按 {y_name} 切成 6 组分布，沿时间堆成山脊。",
        role="comparison")


def _contribution_waterfall(root: Path, figure: dict, claim: dict,
                            bundle: str, entry: dict, ref: dict) -> dict | None:
    """D45: only an additive decomposition may become a waterfall."""
    fields = _field_set(entry)
    if {"steps", "deltas"} <= fields:
        return _panel(
            str(claim.get("claim_id")), "D45", bundle, ["steps", "deltas"],
            {"steps": "steps", "deltas": "deltas"},
            {"baseline": 0.0}, "各分量按顺序累加成整体。",
            role="comparison")
    if not {"categories", "values"} <= fields:
        return None
    values = _bundle(root, bundle)
    cats = np.asarray(values["categories"]).reshape(-1)
    vals = np.asarray(values["values"], float).reshape(-1)
    if cats.size != vals.size or vals.size < 2:
        return None
    baseline = 1.0
    deltas = vals - baseline
    if abs(float(baseline + deltas.sum()) - float(vals[-1])) > 1e-6:
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_waterfall")
    try:
        derived = _derive(
            root, name, "columns", f"{bundle}:categories",
            {"sources": [f"{bundle}:categories", f"{bundle}:values"],
             "names": {f"{bundle}:categories": "steps"},
             "derived": [{"source": f"{bundle}:values", "op": "offset",
                          "params": {"value": baseline}}]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields_out = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"steps": "steps", "deltas": "value"}
    return _panel(
        str(claim.get("claim_id")), "D45", f"derived/{name}", fields_out,
        field_map, {"baseline": baseline},
        "各分量相对基准的增量逐步累加，最后一项与总量对齐。",
        role="comparison")


def _sensitivity_tornado(root: Path, figure: dict, claim: dict,
                         bundle: str, entry: dict, ref: dict) -> dict | None:
    """D46: concatenate signed changes from several groups into one tornado."""
    available = _sensitivity_pairs(entry)
    if not available:
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_tornado")
    try:
        cat = _derive(
            root, name + "_cat", "concat", f"{bundle}:{available[0][2]}",
            {"sources": [f"{bundle}:{value}" for _, _, value in available],
             "label_sources": [f"{bundle}:{label}" for _, label, _ in available],
             "groups": [group for group, _, _ in available],
             "prefix_groups": True})
        derived = _derive(
            root, name, "columns", f"derived/{name}_cat:value",
            {"sources": [f"derived/{name}_cat:label",
                         f"derived/{name}_cat:value"],
             "names": {f"derived/{name}_cat:label": "params",
                       f"derived/{name}_cat:value": "pct"},
             "derived": [{"source": f"derived/{name}_cat:value",
                          "op": "signed_bounds"}]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields_out = list(npz.files)
            low = np.asarray(npz["low"], float)
            high = np.asarray(npz["high"], float)
    except (OSError, ValueError, KeyError):
        return None
    if low.size < 2 or low.size != high.size:
        return None
    field_map = {"params": "params", "low": "low", "high": "high"}
    return _panel(
        str(claim.get("claim_id")), "D46", f"derived/{name}", fields_out,
        field_map,
        {"baseline": 0.0, "xlabel": "相对变化 / %",
         "limits": [-5.0, 5.0], "top_n": 8},
        "把各组敏感性变体拼成一条龙卷风，按 |Δ| 排序并标出 ±5% 参考线。",
        role="comparison")


def _profile_family(root: Path, figure: dict, claim: dict,
                    bundle: str, entry: dict, ref: dict) -> dict | None:
    """D05: several pre-cut profiles on one ordered axis."""
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    all_series = _series_fields(entry)
    wanted = ref_fields.get("series")
    if isinstance(wanted, list) and wanted:
        series = [str(x) for x in wanted if str(x) in all_series]
    else:
        value = str(ref_fields.get("value") or "")
        prefix = value.split("_", 1)[0] + "_" if "_" in value else ""
        series = [name for name in all_series if name.startswith(prefix)]             if prefix else list(all_series)
    if len(series) < 2:
        return None
    x_fields = _role_fields(entry, "x") + _role_fields(entry, "spatial")
    values = _bundle(root, bundle)
    x_name = str(ref_fields.get("x") or (x_fields[0] if x_fields else ""))
    if x_name not in values:
        return None
    if any(np.size(values[name]) != np.size(values[x_name]) for name in series):
        return None
    field_map = {"r": x_name,
                 "series": {"form": "values", "y": series,
                            "label": series}}
    return _panel(
        str(claim.get("claim_id")), "D05", bundle, sorted(entry.get("fields") or {}),
        field_map,
        {"xlabel": _axis_field_label(entry, x_name),
         "ylabel": _value_label(series[0])},
        f"把 {bundle} 的 {len(series)} 条已切剖面画在同一有序轴上，直接比较形状。",
        role="comparison")


def _ecdf_groups(root: Path, figure: dict, claim: dict,
                 bundle: str, entry: dict, ref: dict) -> dict | None:
    """D38: series -> ECDF groups, with an optional threshold line."""
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    all_series = _series_fields(entry)
    wanted = ref_fields.get("series")
    if isinstance(wanted, list) and wanted:
        series = [str(x) for x in wanted if str(x) in all_series]
    elif str(ref_fields.get("value") or "") in all_series:
        series = [str(ref_fields["value"])]
    else:
        series = list(all_series)
    if not series:
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_ecdf")
    try:
        derived = _derive(
            root, name, "concat", f"{bundle}:{series[0]}",
            {"sources": [f"{bundle}:{s}" for s in series],
             "groups": series})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    options = {"xlabel": _value_label(series[0]), "ylabel": "累计比例"}
    level = _level(root, bundle, entry)
    if level is not None:
        options["level"] = level
    return _panel(
        str(claim.get("claim_id")), "D38", f"derived/{name}", fields,
        {"groups": {"group": "group", "value": "value"}}, options,
        f"把 {bundle} 的 {len(series)} 条序列画成 ECDF，直接读低于阈值的比例。",
        role="comparison")


def _group_panel(root: Path, figure: dict, claim: dict,
                 bundle: str, entry: dict, ref: dict, atlas: str) -> dict | None:
    """D09/D36/D10/D52/D58: one long group/value table -> distribution panel."""
    if any(str(p.get("atlas")) in {"D07", "D11", "D12", "D13"}
           for p in figure.get("panels") or []):
        return None
    fields = _field_set(entry)
    group_name, value_name = "group", "value"
    if not {"group", "value"} <= fields:
        grids = _structures(entry, "grid")
        if grids:
            grid = grids[0]
            z_name = str(grid.get("value") or "")
            y_name = str(grid.get("y") or "")
            if z_name not in fields or y_name not in fields:
                return None
            name = (f"view_{_token(figure.get('figure_id'))}_"
                    f"{_token(claim.get('claim_id'))}_{_token(bundle)}_{_token(atlas)}")
            try:
                derived = _derive(root, name, "groups", f"{bundle}:{z_name}",
                                  {"axis": 0, "n": 6, "labels": f"{bundle}:{y_name}"})
                with derive_views.open_npz(root, root / derived["path"]) as npz:
                    fields_out = list(npz.files)
                    grp = np.asarray(npz["group"])
                    vals = np.asarray(npz["value"], float)
            except (OSError, ValueError, KeyError):
                return None
            sizes = [int(np.sum(grp == g)) for g in np.unique(grp)]
            if not sizes or min(sizes) < 4:
                return None
            return _panel(
                str(claim.get("claim_id")), atlas, f"derived/{name}", fields_out,
                {"groups": {"group": "group", "value": "value"}},
                {"xlabel": _value_label(z_name)},
                f"把 {bundle} 的 {z_name} 按 {y_name} 分组，比较分布位置与宽度。",
                role="comparison")
        paired = _structures(entry, "paired")
        if not paired:
            return None
        a, b = str(paired[0].get("a") or ""), str(paired[0].get("b") or "")
        if not a or not b:
            return None
        name = (f"view_{_token(figure.get('figure_id'))}_"
                f"{_token(claim.get('claim_id'))}_{_token(bundle)}_{_token(atlas)}")
        try:
            derived = _derive(
                root, name, "concat", f"{bundle}:{a}",
                {"sources": [f"{bundle}:{a}", f"{bundle}:{b}"],
                 "groups": ["A", "B"]})
            with derive_views.open_npz(root, root / derived["path"]) as npz:
                fields_out = list(npz.files)
        except (OSError, ValueError, KeyError):
            return None
        return _panel(
            str(claim.get("claim_id")), atlas, f"derived/{name}", fields_out,
            {"groups": {"group": "group", "value": "value"}},
            {"xlabel": _value_label(a)},
            "把两组配对值按条件分组，比较分布位置与形状。",
            role="comparison")
    return _panel(
        str(claim.get("claim_id")), atlas, bundle, sorted(fields),
        {"groups": {"group": group_name, "value": value_name}},
        {"xlabel": _value_label(value_name)},
        "把分组表画成分布面板，比较组间位置与宽度。",
        role="comparison")


def _grouped_box(root, figure, claim, bundle, entry, ref):
    return _group_panel(root, figure, claim, bundle, entry, ref, "D09")


def _full_violin(root, figure, claim, bundle, entry, ref):
    return _group_panel(root, figure, claim, bundle, entry, ref, "D36")


def _group_raincloud(root, figure, claim, bundle, entry, ref):
    return _group_panel(root, figure, claim, bundle, entry, ref, "D10")


def _raincloud(root, figure, claim, bundle, entry, ref):
    return _group_panel(root, figure, claim, bundle, entry, ref, "D52")


def _double_histogram(root, figure, claim, bundle, entry, ref):
    return _group_panel(root, figure, claim, bundle, entry, ref, "D58")


def _scatter_panel(root: Path, figure: dict, claim: dict,
                   bundle: str, entry: dict, ref: dict, atlas: str) -> dict | None:
    """D49/D65: two paired or same-length series -> scatter + fit."""
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    paired = _structures(entry, "paired")
    if paired:
        a, b = str(paired[0].get("a") or ""), str(paired[0].get("b") or "")
    else:
        series = _series_fields(entry)
        if len(series) < 2:
            return None
        a, b = series[0], series[1]
    if not a or not b:
        return None
    # A grid claim names its value family; do not pair a temperature claim
    # with two series from another quantity just because they are adjacent.
    value = str(ref_fields.get("value") or "")
    prefix = value.split("_", 1)[0] + "_" if "_" in value else ""
    if prefix and not (a.startswith(prefix) and b.startswith(prefix)):
        return None
    values = _bundle(root, bundle)
    if a not in values or b not in values:
        return None
    if np.size(values[a]) != np.size(values[b]) or np.size(values[a]) < 5:
        return None
    return _panel(
        str(claim.get("claim_id")), atlas, bundle, [a, b],
        {"x": a, "y": b},
        {"xlabel": _value_label(a), "ylabel": _value_label(b)},
        f"把 {a} 与 {b} 画成散点并拟合，读一致性/偏离。",
        role="comparison")


def _regression_scatter(root, figure, claim, bundle, entry, ref):
    return _scatter_panel(root, figure, claim, bundle, entry, ref, "D49")


def _density_scatter(root, figure, claim, bundle, entry, ref):
    return _scatter_panel(root, figure, claim, bundle, entry, ref, "D65")


def _convergence_curve(root: Path, figure: dict, claim: dict,
                       bundle: str, entry: dict, ref: dict) -> dict | None:
    """D28: resolution × values with the last value as the reference."""
    fields = _field_set(entry)
    if "N" not in fields and "resolution" not in fields:
        return None
    resolution = "N" if "N" in fields else "resolution"
    values = _bundle(root, bundle)
    candidates = [name for name in _series_fields(entry) if name in values]
    if not candidates:
        return None
    value_name = candidates[0]
    arr = np.asarray(values[value_name], float).reshape(-1)
    if arr.size < 3:
        return None
    return _panel(
        str(claim.get("claim_id")), "D28", bundle, [resolution, value_name],
        {"resolution": resolution, "values": value_name,
         "reference": {"literal": float(arr[-1])}},
        {"xlabel": "分辨率", "ylabel": _value_label(value_name)},
        f"{value_name} 随分辨率 {resolution} 的收敛曲线，末档值作参考线。",
        role="comparison")


def _interval_points(root: Path, figure: dict, claim: dict,
                     bundle: str, entry: dict, ref: dict) -> dict | None:
    """D14: long group/value -> mean + interval per group."""
    if any(str(p.get("atlas")) in {"D07", "D11", "D12", "D13"}
           for p in figure.get("panels") or []):
        return None
    fields = _field_set(entry)
    group_name, value_name = "group", "value"
    if not {"group", "value"} <= fields:
        grids = _structures(entry, "grid")
        if not grids:
            return None
        grid = grids[0]
        z_name, y_name = str(grid.get("value") or ""), str(grid.get("y") or "")
        if z_name not in fields or y_name not in fields:
            return None
        base = (f"view_{_token(figure.get('figure_id'))}_"
                f"{_token(claim.get('claim_id'))}_{_token(bundle)}_interval")
        try:
            src = _derive(root, base + "_g", "groups", f"{bundle}:{z_name}",
                          {"axis": 0, "n": 6, "labels": f"{bundle}:{y_name}"})
            derived = _derive(
                root, base, "interval", f"derived/{base}_g:value",
                {"by": f"derived/{base}_g:group", "low_q": 0.1, "high_q": 0.9})
            with derive_views.open_npz(root, root / derived["path"]) as npz:
                fields_out = list(npz.files)
        except (OSError, ValueError, KeyError):
            return None
        return _panel(
            str(claim.get("claim_id")), "D14", f"derived/{base}", fields_out,
            {"labels": "labels", "values": "values",
             "low": "low", "high": "high"},
            {"reference": 0.0, "xlabel": _value_label(z_name)},
            "按时间窗给均值与 10–90% 区间，读趋势与不确定性。",
            role="comparison")
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_interval")
    try:
        derived = _derive(
            root, name, "interval", f"{bundle}:{value_name}",
            {"by": f"{bundle}:{group_name}", "low_q": 0.1, "high_q": 0.9})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields_out = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    return _panel(
        str(claim.get("claim_id")), "D14", f"derived/{name}", fields_out,
        {"labels": "labels", "values": "values",
         "low": "low", "high": "high"},
        {"reference": 0.0, "xlabel": _value_label(value_name)},
        "按组给均值与区间，读组间差异。",
        role="comparison")


def _group_table(root: Path, figure: dict, claim: dict, bundle: str,
                 entry: dict, atlas: str, ref: dict | None = None,
                 n_groups: int = 6):
    """Return (bundle_name, fields, group_field, value_field, options) or None."""
    fields = _field_set(entry)
    if {"group", "value"} <= fields:
        return bundle, sorted(fields), "group", "value", {}
    grids = _structures(entry, "grid")
    if grids:
        wanted = _ref_value(entry, ref) if isinstance(ref, dict) else ""
        grid = next((item for item in grids
                     if str(item.get("value")) == wanted), grids[0])
        if wanted and str(grid.get("value")) != wanted:
            return None
        z_name, y_name = str(grid.get("value") or ""), str(grid.get("y") or "")
        if z_name in fields and y_name in fields:
            name = (f"view_{_token(figure.get('figure_id'))}_"
                    f"{_token(claim.get('claim_id'))}_{_token(bundle)}_{_token(atlas)}")
            try:
                derived = _derive(root, name, "groups", f"{bundle}:{z_name}",
                                  {"axis": 0, "n": int(n_groups),
                                   "labels": f"{bundle}:{y_name}"})
                with derive_views.open_npz(root, root / derived["path"]) as npz:
                    out = list(npz.files)
            except (OSError, ValueError, KeyError):
                return None
            return f"derived/{name}", out, "group", "value", {
                "xlabel": _value_label(z_name)}
    paired = _structures(entry, "paired")
    if paired:
        a, b = str(paired[0].get("a") or ""), str(paired[0].get("b") or "")
        if a and b:
            name = (f"view_{_token(figure.get('figure_id'))}_"
                    f"{_token(claim.get('claim_id'))}_{_token(bundle)}_{_token(atlas)}")
            try:
                derived = _derive(
                    root, name, "concat", f"{bundle}:{a}",
                    {"sources": [f"{bundle}:{a}", f"{bundle}:{b}"],
                     "groups": ["A", "B"]})
                with derive_views.open_npz(root, root / derived["path"]) as npz:
                    out = list(npz.files)
            except (OSError, ValueError, KeyError):
                return None
            return f"derived/{name}", out, "group", "value", {
                "xlabel": _value_label(a)}
    return None


def _faceted_profiles(root: Path, figure: dict, claim: dict,
                      bundle: str, entry: dict, ref: dict) -> dict | None:
    """D06: wide series -> 2-3 facets of profiles."""
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    values = _bundle(root, bundle)
    series = _series_for_ref(entry, ref, values)
    if len(series) < 3:
        return None
    x_fields = _role_fields(entry, "x") + _role_fields(entry, "spatial")
    x_name = str(ref_fields.get("x") or (x_fields[0] if x_fields else ""))
    if x_name not in values:
        return None
    count = min(3, max(2, len(series) // 3))
    chunks = np.array_split(np.asarray(series, dtype=object), count)
    facets = {f"组{i + 1}": [str(x) for x in chunk]
              for i, chunk in enumerate(chunks) if len(chunk)}
    field_map = {"r": x_name,
                 "series": {"form": "values", "y": series, "label": series},
                 "facets": {"literal": facets}}
    return _panel(
        str(claim.get("claim_id")), "D06", bundle,
        sorted(entry.get("fields") or {}), field_map,
        {"xlabel": _axis_field_label(entry, x_name),
         "ylabel": _value_label(series[0])},
        f"把 {bundle} 的 {len(series)} 条剖面分成 {len(facets)} 个分面，"
        "共享坐标看形状差异。",
        role="comparison")


def _sampled_bars(root: Path, figure: dict, claim: dict,
                  bundle: str, entry: dict, ref: dict) -> dict | None:
    """D15: series sampled at a few checkpoints as bars."""
    ref_fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
    values = _bundle(root, bundle)
    series = _series_for_ref(entry, ref, values)
    if not series:
        return None
    x_name = str(ref_fields.get("x") or "")
    if not x_name:
        x_fields = _role_fields(entry, "x") + _role_fields(entry, "time")
        x_name = x_fields[0] if x_fields else ""
    if x_name not in values:
        return None
    return _panel(
        str(claim.get("claim_id")), "D15", bundle,
        sorted(entry.get("fields") or {}),
        {"x": x_name, "series": {"form": "values", "y": series,
                                 "label": series}},
        {"xlabel": "时间", "ylabel": _value_label(series[0]), "n_samples": 5},
        f"在 {x_name} 上抽 5 个检查点，用柱比较各序列的取值。",
        role="comparison")


def _box_mean_line(root: Path, figure: dict, claim: dict,
                   bundle: str, entry: dict, ref: dict) -> dict | None:
    """D53: groups -> boxes + mean line."""
    if any(str(p.get("atlas")) in {"D07", "D11", "D12", "D13"}
           for p in figure.get("panels") or []):
        return None
    table = _group_table(root, figure, claim, bundle, entry, "D53", ref)
    if table is None:
        return None
    src, fields, group_name, value_name, options = table
    with derive_views.open_npz(root, root / "figures" / "data" / f"{src}.npz") as npz:
        groups = [str(x) for x in np.unique(npz[group_name])]
    return _panel(
        str(claim.get("claim_id")), "D53", src, fields,
        {"groups": {"group": group_name, "value": value_name,
                    "form": "arrays"},
         "labels": {"literal": groups}},
        options, "按组画箱线并连均值，读位置与趋势。",
        role="comparison")


def _paired_dumbbell(root: Path, figure: dict, claim: dict,
                     bundle: str, entry: dict, ref: dict) -> dict | None:
    """D08: small paired table -> dumbbell."""
    paired = _structures(entry, "paired")
    if paired:
        a, b = str(paired[0].get("a") or ""), str(paired[0].get("b") or "")
    else:
        series = _series_fields(entry)
        if len(series) < 2:
            return None
        a, b = series[0], series[1]
    values = _bundle(root, bundle)
    if a not in values or b not in values:
        return None
    if np.size(values[a]) != np.size(values[b]) or np.size(values[a]) > 15:
        return None
    field_map = {"before": a, "after": b}
    categories = [name for name in _role_fields(entry, "category")
                  if name in values and np.size(values[name]) == np.size(values[a])]
    if categories:
        field_map["row_labels"] = {"field": categories[0]}
    unit = str(((entry.get("fields") or {}).get(a) or {}).get("unit") or "")
    ylabel = {"kg/kg": "质量分数 / (kg/kg)", "°C": "温度 / °C",
              "K": "温度 / K", "cm": "半径 / cm"}.get(unit) or _value_label(a)
    return _panel(
        str(claim.get("claim_id")), "D08", bundle, [a, b, *categories],
        field_map,
        {"labels": ["前", "后"], "ylabel": ylabel,
         "show_delta": bool(np.size(values[a]) <= 6)},
        f"把 {a} 与 {b} 的 {np.size(values[a])} 对值画成哑铃，逐对读差值。",
        role="comparison")


def _histogram_density(root: Path, figure: dict, claim: dict,
                       bundle: str, entry: dict, ref: dict) -> dict | None:
    """D54: one value vector -> histogram + KDE."""
    fields = _field_set(entry)
    if "values" not in fields:
        return None
    values = _bundle(root, bundle)["values"]
    if np.size(values) < 3:
        return None
    return _panel(
        str(claim.get("claim_id")), "D54", bundle, sorted(fields),
        {"values": "values"}, {"xlabel": _value_label("values")},
        "单变量直方图叠 KDE，读偏态/双峰/离群。",
        role="comparison")


def _sensitivity_points(root: Path, figure: dict, claim: dict,
                        bundle: str, entry: dict, ref: dict) -> dict | None:
    """D71: groups -> mean point per group."""
    if any(str(p.get("atlas")) in {"D07", "D11", "D12", "D13"}
           for p in figure.get("panels") or []):
        return None
    table = _group_table(root, figure, claim, bundle, entry, "D71", ref)
    if table is None:
        return None
    src, fields, group_name, value_name, options = table
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_agg")
    try:
        derived = _derive(root, name, "aggregate", f"{src}:{value_name}",
                          {"by": f"{src}:{group_name}", "method": "mean"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            out = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    return _panel(
        str(claim.get("claim_id")), "D71", f"derived/{name}", out,
        {"labels": "label", "values": "value"},
        {**options, "xlabel": _value_label(value_name)},
        "每组均值画成水平点图，读组间高低。",
        role="comparison")


def _ranking_bars(root: Path, figure: dict, claim: dict,
                  bundle: str, entry: dict, ref: dict) -> dict | None:
    """D72: groups -> labelled bars with values."""
    if any(str(p.get("atlas")) in {"D07", "D11", "D12", "D13"}
           for p in figure.get("panels") or []):
        return None
    table = _group_table(root, figure, claim, bundle, entry, "D72", ref)
    if table is None:
        return None
    src, fields, group_name, value_name, options = table
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_rank")
    try:
        derived = _derive(root, name, "aggregate", f"{src}:{value_name}",
                          {"by": f"{src}:{group_name}", "method": "mean"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            out = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    return _panel(
        str(claim.get("claim_id")), "D72", f"derived/{name}", out,
        {"categories": "label", "values": "value"},
        {**options, "ylabel": _value_label(value_name)},
        "按类别画带数值标签的条形图，直接逐根读数。",
        role="comparison")


def _correlation_matrix(root: Path, figure: dict, claim: dict,
                        bundle: str, entry: dict, ref: dict) -> dict | None:
    """D19: same-length series -> lower-triangle correlation matrix."""
    values = _bundle(root, bundle)
    series, _ = _series_variables(entry, ref, values, limit=8)
    if len(series) < 2:
        return None
    built = _correlation_bundle(root, figure, claim, bundle, series, "corr")
    if built is None:
        return None
    src, fields = built
    return _panel(
        str(claim.get("claim_id")), "D19", src, fields,
        {"variables": "variables", "matrix": "matrix"},
        {"colorbar_label": "相关系数", "lower": True},
        f"把 {bundle} 的 {len(series)} 条同长序列两两求相关，"
        "下三角矩阵直接读哪些量同向/反向变化。",
        role="comparison")


def _scatter_matrix(root: Path, figure: dict, claim: dict,
                    bundle: str, entry: dict, ref: dict) -> dict | None:
    """D20: 3-6 same-length series -> full scatter-matrix subfigure."""
    values = _bundle(root, bundle)
    series, _ = _series_variables(entry, ref, values, limit=6)
    if len(series) < 3:
        return None
    return _panel(
        str(claim.get("claim_id")), "D20", bundle, series,
        {"data": {"dict": {name: name for name in series}}},
        {},
        f"把 {bundle} 的 {len(series)} 条同长序列画成散点矩阵，"
        "下三角看非线性/离群，对角看单变量分布。",
        role="comparison")


def _small_scatter_matrix(root: Path, figure: dict, claim: dict,
                          bundle: str, entry: dict, ref: dict) -> dict | None:
    """D60: 2-4 same-length series -> compact pair plot."""
    values = _bundle(root, bundle)
    series, _ = _series_variables(entry, ref, values, limit=4)
    if len(series) < 2:
        return None
    return _panel(
        str(claim.get("claim_id")), "D60", bundle, series,
        {"data": {"dict": {name: name for name in series}}},
        {},
        f"把 {bundle} 的 {len(series)} 条同长序列画成紧凑配对图："
        "下三角回归散点、对角直方图、上三角相关系数。",
        role="comparison")


def _bubble_matrix(root: Path, figure: dict, claim: dict,
                   bundle: str, entry: dict, ref: dict) -> dict | None:
    """D64: correlation matrix -> signed bubble matrix."""
    values = _bundle(root, bundle)
    series, _ = _series_variables(entry, ref, values, limit=8)
    if len(series) < 2:
        return None
    built = _correlation_bundle(root, figure, claim, bundle, series, "bubble")
    if built is None:
        return None
    src, fields = built
    return _panel(
        str(claim.get("claim_id")), "D64", src, fields,
        {"rows": "variables", "columns": "variables", "values": "matrix"},
        {"colorbar_label": "相关系数", "xlabel": "变量", "ylabel": "变量"},
        f"把 {bundle} 的 {len(series)} 条序列相关矩阵画成气泡矩阵："
        "点色编码 [-1,1] 的相关系数，直接扫强正/负相关格。",
        role="comparison")


def _matrix_heatmap(root: Path, figure: dict, claim: dict,
                    bundle: str, entry: dict, ref: dict) -> dict | None:
    """D18: a grid or declared matrix -> annotated heatmap."""
    values = _bundle(root, bundle)
    spec = _matrix_spec(entry, ref, values)
    if spec is None:
        return None
    matrix = np.asarray(values[spec["matrix"]], float)
    scale = _display_scale(matrix)
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_heat")
    try:
        derived = _derive(
            root, name, "matrix_view", f"{bundle}:{spec['matrix']}",
            {"x": f"{bundle}:{spec['columns']}", "y": f"{bundle}:{spec['rows']}",
             "n_rows": 10, "n_cols": 8, "scale": scale,
             "row_format": "%.2f", "col_format": "%.2f"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
            shown = np.asarray(npz["matrix"], float)
    except (OSError, ValueError, KeyError):
        return None
    options = {"value_fmt": "{:.2f}",
               "colorbar_label": _scaled_label(spec["matrix"], scale)}
    if shown.size < 6:
        options["kind"] = "table"
    return _panel(
        str(claim.get("claim_id")), "D18", f"derived/{name}", fields,
        {"rows": "rows", "columns": "columns", "matrix": "matrix"}, options,
        f"把 {bundle} 的 {spec['matrix']} 按 {spec['rows']} × {spec['columns']} "
        "抽样并格式化后画成带数字热力图，每格数值可读。",
        role="comparison")


def _dot_matrix(root: Path, figure: dict, claim: dict,
                bundle: str, entry: dict, ref: dict) -> dict | None:
    """D43: matrix -> dot area + colour, sampled to a readable grid."""
    values = _bundle(root, bundle)
    spec = _matrix_spec(entry, ref, values)
    if spec is None:
        return None
    scale = _display_scale(values[spec["matrix"]])
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_dots")
    try:
        derived = _derive(
            root, name, "matrix_view", f"{bundle}:{spec['matrix']}",
            {"x": f"{bundle}:{spec['columns']}", "y": f"{bundle}:{spec['rows']}",
             "n_rows": 10, "n_cols": 8, "encodings": True, "scale": scale,
             "row_format": "%.2f", "col_format": "%.2f"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"rows": "rows", "columns": "columns",
                 "size": "size", "color": "color"}
    if not set(field_map.values()) <= set(fields):
        return None
    return _panel(
        str(claim.get("claim_id")), "D43", f"derived/{name}", fields, field_map,
        {"size_label": "|值|", "color_label": _scaled_label(spec["matrix"], scale),
         "cmap": "viridis"},
        f"把 {bundle} 的 {spec['matrix']} 抽成 10×8 点阵：点面积编码绝对值、"
        "点色编码原值，大小与强度同时可见。",
        role="comparison")


def _matrix_bars_3d(root: Path, figure: dict, claim: dict,
                    bundle: str, entry: dict, ref: dict) -> dict | None:
    """D73: matrix -> two discrete dimensions + 3D bars."""
    values = _bundle(root, bundle)
    spec = _matrix_spec(entry, ref, values)
    if spec is None:
        return None
    scale = _display_scale(values[spec["matrix"]])
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_bars3d")
    try:
        derived = _derive(
            root, name, "matrix_view", f"{bundle}:{spec['matrix']}",
            {"x": f"{bundle}:{spec['columns']}", "y": f"{bundle}:{spec['rows']}",
             "n_rows": 6, "n_cols": 6, "scale": scale,
             "row_format": "%.1f", "col_format": "%.2f"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"months": "columns", "years": "rows", "values": "matrix"}
    if not set(field_map.values()) <= set(fields):
        return None
    return _panel(
        str(claim.get("claim_id")), "D73", f"derived/{name}", fields, field_map,
        {"xlabel": spec["columns"], "ylabel": spec["rows"],
         "zlabel": _scaled_label(spec["matrix"], scale)},
        f"把 {bundle} 的 {spec['matrix']} 抽成 6×6 网格，"
        "柱高和柱色同时编码数值，看两个离散维度的整体地形。",
        role="comparison")


def _heatmap_side_bars(root: Path, figure: dict, claim: dict,
                       bundle: str, entry: dict, ref: dict) -> dict | None:
    """D77: matrix + row summary + column groups."""
    values = _bundle(root, bundle)
    spec = _matrix_spec(entry, ref, values)
    if spec is None:
        return None
    matrix = np.asarray(values[spec["matrix"]], float)
    finite = matrix[np.isfinite(matrix)]
    # D77's colour scale is symmetric around zero; an all-positive field
    # (several different quantities) would render as a single red block.
    if finite.size and (float(finite.min()) >= 0.0
                        or float(finite.max()) <= 0.0):
        return None
    scale = _display_scale(matrix)
    columns = np.asarray(values[spec["columns"]])
    numeric_columns = np.issubdtype(columns.dtype, np.number)
    groups = ["低", "中", "高"] if numeric_columns else ["组1", "组2", "组3"]
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_side")
    try:
        derived = _derive(
            root, name, "matrix_view", f"{bundle}:{spec['matrix']}",
            {"x": f"{bundle}:{spec['columns']}", "y": f"{bundle}:{spec['rows']}",
             "n_rows": 8, "n_cols": 8, "side": True, "scale": scale,
             "row_format": "%.1f", "col_format": "%.2f",
             "groups": groups})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    field_map = {"rows": "rows", "columns": "columns", "matrix": "matrix",
                 "column_groups": "column_groups",
                 "side_values": "side_values"}
    if not set(field_map.values()) <= set(fields):
        return None
    return _panel(
        str(claim.get("claim_id")), "D77", f"derived/{name}", fields, field_map,
        {"side_label": f"行均值（{_scaled_label(spec['matrix'], scale)}）"},
        f"把 {bundle} 的 {spec['matrix']} 抽成 10×10 热图：顶部色带按列分低/中/高三组，"
        "右侧条形给同一行序的逐行均值。",
        role="comparison")


def _profile_waterfall(root: Path, figure: dict, claim: dict,
                       bundle: str, entry: dict, ref: dict) -> dict | None:
    """D96: several same-length profiles -> offset 3D waterfall."""
    values = _bundle(root, bundle)
    series, x_name = _series_variables(entry, ref, values, limit=7)
    if len(series) < 2 or x_name not in values:
        return None
    if any(np.size(values[name]) != np.size(values[x_name]) for name in series):
        return None
    labels = [name.split("_", 1)[-1] if "_" in name else name for name in series]
    return _panel(
        str(claim.get("claim_id")), "D96", bundle, [x_name] + series,
        {"series": {"form": "list", "x": x_name, "y": series,
                    "label": labels}},
        {"xlabel": _axis_field_label(entry, x_name),
         "batch_label": "时刻", "value_label": _value_label(series[0])},
        f"把 {bundle} 的 {len(series)} 条同长剖面沿时刻错位排布，"
        "半透明幕布叠出剖面形态随批次的变化。",
        role="comparison")


def _density_contour(root: Path, figure: dict, claim: dict,
                     bundle: str, entry: dict, ref: dict) -> dict | None:
    """D97: grid values -> (position, value) points -> 2D KDE contour."""
    values = _bundle(root, bundle)
    spec = _matrix_spec(entry, ref, values)
    if spec is None:
        return None
    scale = _display_scale(values[spec["matrix"]])
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_kde")
    try:
        derived = _derive(
            root, name, "points", f"{bundle}:{spec['matrix']}",
            {"x": f"{bundle}:{spec['columns']}", "n": 2000, "scale": scale})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    if "points" not in fields:
        return None
    return _panel(
        str(claim.get("claim_id")), "D97", f"derived/{name}", fields,
        {"points": "points"},
        {"xlabel": _axis_field_label(entry, spec["columns"]),
         "ylabel": _scaled_label(spec["matrix"], scale)},
        f"把 {bundle} 的 {spec['matrix']} 铺成 ({spec['columns']}, 值) 散点，"
        "用二维 KDE 等高线看场值在空间上的聚集带。",
        role="comparison")


def _circular_bars(root: Path, figure: dict, claim: dict,
                   bundle: str, entry: dict, ref: dict) -> dict | None:
    """D74: sensitivity variants -> grouped circular bars."""
    pairs = _sensitivity_pairs(entry)
    if len(pairs) < 2:
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_circular")
    try:
        joined = _derive(
            root, name + "_cat", "concat", f"{bundle}:{pairs[0][2]}",
            {"sources": [f"{bundle}:{value}" for _, _, value in pairs],
             "label_sources": [f"{bundle}:{label}" for _, label, _ in pairs],
             "groups": [group for group, _, _ in pairs], "label_max": 8})
        derived = _derive(
            root, name, "columns", f"derived/{name}_cat:value",
            {"sources": [f"derived/{name}_cat:group",
                         f"derived/{name}_cat:label",
                         f"derived/{name}_cat:value"],
             "derived": [{"source": f"derived/{name}_cat:value",
                          "op": "abs", "prefix": "abs_"}]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
            abs_values = np.asarray(npz["abs_value"], float)
    except (OSError, ValueError, KeyError):
        return None
    if not {"group", "label", "abs_value"} <= set(fields):
        return None
    r_max = max(1.0, float(np.ceil(np.nanmax(abs_values) * 10.0) / 10.0))
    return _panel(
        str(claim.get("claim_id")), "D74", f"derived/{name}", fields,
        {"groups": {"group": "group", "value": "abs_value",
                    "label": "label", "form": "items"}},
        {"r_max": r_max},
        "把各组敏感性变体按组排成环形条形，条长取 |Δ|，"
        "多组同屏比较哪些口径偏离基准最多。",
        role="comparison")


def _overlaid_histogram(root: Path, figure: dict, claim: dict,
                        bundle: str, entry: dict, ref: dict) -> dict | None:
    """D37: ordered groups -> overlaid histograms."""
    if any(str(p.get("atlas")) in {"D07", "D11", "D12", "D13", "D58"}
           for p in figure.get("panels") or []):
        return None
    table = _group_table(root, figure, claim, bundle, entry, "D37", ref,
                         n_groups=3)
    if table is None:
        return None
    src, fields, group_name, value_name, options = table
    try:
        with derive_views.open_npz(root, root / "figures" / "data" / f"{src}.npz") as npz:
            if np.unique(npz[group_name]).size > 3:
                return None
    except (OSError, KeyError):
        return None
    return _panel(
        str(claim.get("claim_id")), "D37", src, fields,
        {"groups": {"group": group_name, "value": value_name}},
        {"bins": 24, "density": True, **options},
        "把有序组画成叠加直方图，直接比较分布形状与偏移。",
        role="comparison")


def _paired_half_violin(root: Path, figure: dict, claim: dict,
                        bundle: str, entry: dict, ref: dict) -> dict | None:
    """D55: grid -> time-window features, center vs surface half violins."""
    built = _split_feature_bundle(root, figure, claim, bundle, entry, ref, "half")
    if built is None:
        return None
    src, fields, z_name = built
    return _panel(
        str(claim.get("claim_id")), "D55", src, fields,
        {"features": {"feature": "feature", "a": "a", "b": "b"}},
        {"labels": ["中心区", "表面区"], "ncols": 2},
        f"把 {bundle} 的 {z_name} 按时间窗切成特征，每窗左右半小提琴对照"
        "中心区与表面区，读分布位置和宽度。",
        role="comparison")


def _grouped_paired_raincloud(root: Path, figure: dict, claim: dict,
                              bundle: str, entry: dict, ref: dict) -> dict | None:
    """D59: grid -> series of (center, surface) paired arrays."""
    built = _split_feature_bundle(root, figure, claim, bundle, entry, ref, "paired")
    if built is None:
        return None
    src, fields, z_name = built
    try:
        with derive_views.open_npz(root, root / "figures" / "data" / f"{src}.npz") as npz:
            pairs = {}
            for key in npz.files:
                if not key.startswith("name_"):
                    continue
                index = key.split("_", 1)[1]
                label = str(np.asarray(npz[key]).reshape(-1)[0])
                a_field = f"series_{index}_a"
                b_field = f"series_{index}_b"
                if a_field not in npz.files or b_field not in npz.files:
                    return None
                pairs[label] = {"list": [a_field, b_field]}
    except (OSError, ValueError):
        return None
    if len(pairs) < 1:
        return None
    return _panel(
        str(claim.get("claim_id")), "D59", src, fields,
        {"data": {"dict": pairs}},
        {"conditions": ["中心区", "表面区"],
         "ylabel": _value_label(z_name), "xlabel": "时间窗"},
        f"把 {bundle} 的 {z_name} 按时间窗分成多组，每组画中心/表面"
        "配对云雨，读前后条件的整体位移。",
        role="comparison")


def _interval_panels(root: Path, figure: dict, claim: dict,
                     bundle: str, entry: dict, ref: dict) -> dict | None:
    """D63: two grid quantities -> per-window mean and interval panels."""
    grids = _structures(entry, "grid") + _structures(entry, "response_surface")
    if not grids:
        return None
    wanted = _ref_value(entry, ref)
    ordered = ([item for item in grids if str(item.get("value")) == wanted]
               + [item for item in grids if str(item.get("value")) != wanted])
    values = _bundle(root, bundle)
    picked = []
    for item in ordered:
        z_name = str(item.get("value") or "")
        y_name = str(item.get("y") or "")
        if z_name in values and y_name in values:
            array = np.asarray(values[z_name])
            if array.ndim == 2 and array.shape[0] == np.size(values[y_name]):
                if not any(z_name == chosen[0] for chosen in picked):
                    picked.append((z_name, y_name))
        if len(picked) >= 2:
            break
    if len(picked) < 2:
        return None
    y_name = picked[0][1]
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_intervals")
    try:
        derived = _derive(
            root, name, "interval_panels", f"{bundle}:{picked[0][0]}",
            {"sources": [f"{bundle}:{item[0]}" for item in picked],
             "by": f"{bundle}:{y_name}", "n_windows": 4,
             "panels": [item[0] for item in picked],
             "low_q": 0.1, "high_q": 0.9})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    if not {"panel", "labels", "values", "low", "high"} <= set(fields):
        return None
    return _panel(
        str(claim.get("claim_id")), "D63", f"derived/{name}", fields,
        {"panels": {"panel": "panel", "labels": "labels", "values": "values",
                    "low": "low", "high": "high"}},
        {},
        f"把 {bundle} 的 {picked[0][0]} 与 {picked[1][0]} 按 {y_name} 分成 4 个窗口，"
        "每个窗口给均值与 10–90% 区间，两个指标共用左侧时间窗标签。",
        role="comparison")


def _mean_point_plot(root: Path, figure: dict, claim: dict,
                     bundle: str, entry: dict, ref: dict) -> dict | None:
    """D70: groups -> ordered mean + interval point plot."""
    if any(str(p.get("atlas")) in {"D07", "D11", "D12", "D13"}
           for p in figure.get("panels") or []):
        return None
    table = _group_table(root, figure, claim, bundle, entry, "D70", ref)
    if table is None:
        return None
    src, fields, group_name, value_name, options = table
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_mean")
    try:
        derived = _derive(
            root, name, "interval", f"{src}:{value_name}",
            {"by": f"{src}:{group_name}", "low_q": 0.1, "high_q": 0.9})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            out = list(npz.files)
            count = int(np.asarray(npz["labels"]).size)
    except (OSError, ValueError, KeyError):
        return None
    if count < 2:
        return None
    positions = list(range(1, count + 1))
    return _panel(
        str(claim.get("claim_id")), "D70", f"derived/{name}", out,
        {"positions": {"literal": positions}, "mean": "values",
         "lower": "low", "upper": "high"},
        {**options, "xlabel": _value_label(value_name), "ylabel": "均值",
         "reference": 0.0},
        "按有序位置画均值点与 10–90% 区间，读趋势和不确定性。",
        role="comparison")


def _dual_axis_bands(root: Path, figure: dict, claim: dict,
                     bundle: str, entry: dict, ref: dict) -> dict | None:
    """D78: time bands with one bar quantity and one line quantity."""
    values = _bundle(root, bundle)
    series = [name for name in _series_fields(entry) if name in values]
    line = next((name for name in series
                 if name.lower().startswith(("d_", "delta", "diff"))), "")
    bars = next((name for name in series
                 if name != line and "value" in _field_roles(entry, name)), "")
    time_fields = _role_fields(entry, "time")
    time_name = time_fields[0] if time_fields else ""
    if not line or not bars or time_name not in values:
        return None
    line_scale = _display_scale(values[line])
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_dual")
    try:
        derived = _derive(
            root, name, "band_means", f"{bundle}:{bars}",
            {"by": f"{bundle}:{time_name}", "n_bands": 8,
             "sources": [f"{bundle}:{bars}", f"{bundle}:{line}"],
             "scales": [1.0, line_scale],
             "labels": [f"窗{i + 1}" for i in range(8)]})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            fields = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    if not {"labels", "series_0", "series_1"} <= set(fields):
        return None
    return _panel(
        str(claim.get("claim_id")), "D78", f"derived/{name}", fields,
        {"x": "labels",
         "bars": {"dict": {_value_label(bars): "series_0"}},
         "lines": {"dict": {_value_label(line): "series_1"}}},
        {"xlabel": "时间窗", "ylabel_left": _value_label(bars),
         "ylabel_right": _scaled_label(line, line_scale)},
        f"把 {bundle} 的 {bars} 与 {line} 按 {time_name} 分 8 个时间窗，"
        "柱读左轴、折线读右轴，两个量纲同屏看趋势。",
        role="comparison")


def _series_label(name: str) -> str:
    tail = str(name).split("_", 1)[-1].lower()
    return {"center": "中心", "surface": "表面",
            "mean": "平均"}.get(tail, str(name))


def _multi_series_line(root: Path, figure: dict, claim: dict,
                       bundle: str, entry: dict, ref: dict) -> dict | None:
    """D69: several same-length series as a normal multi-series line."""
    values = _bundle(root, bundle)
    series, x_name = _series_variables(entry, ref, values, limit=6)
    if len(series) < 2 or x_name not in values:
        return None
    labels = [_series_label(name) for name in series]
    options = {"xlabel": _axis_field_label(entry, x_name),
               "ylabel": _value_label(series[0]), "legend_loc": "upper right"}
    level = _level(root, bundle, entry)
    if level is not None:
        options["reference"] = level
        options["reference_label"] = f"判据 {level:g}"
    return _panel(
        str(claim.get("claim_id")), "D69", bundle, [x_name] + series,
        {"series": {"x": x_name, "y": series, "label": labels}},
        options,
        f"把 {bundle} 的 {len(series)} 条同长序列画成多序列折线，"
        "颜色/标记/线型同时区分，参考线保留判据。",
        role="comparison")


def _x_name(entry: dict, values: dict, length: int) -> str:
    """Pick an ordered x column that matches the series length."""
    for role in ("x", "time", "spatial"):
        for name in _role_fields(entry, role):
            if name in values and np.size(values[name]) == length:
                return name
    return ""


def _dual_axis_line(root: Path, figure: dict, claim: dict,
                    bundle: str, entry: dict, ref: dict) -> dict | None:
    """D111: two series on one x with different units -> twin-axis lines."""
    values = _bundle(root, bundle)
    checked = recipe_readiness.recipe("dual_axis_line", entry, values, ref)
    if checked["status"] != "ready":
        return None
    pairs = checked["bindings"]["pairs"]
    text = str(claim.get("statement") or "")

    def _layer(name: str) -> float:
        suffix = str(name).rsplit("_", 1)[-1]
        try:
            return float(suffix)
        except ValueError:
            return -1.0

    def _mentioned(name: str) -> int:
        tokens = [token for token in re.split(r"[_/\s]+", str(name))
                  if len(token) > 1]
        return 1 if str(name) in text or any(token in text for token in tokens) else 0

    pairs.sort(key=lambda item: (-max(_layer(item["left"]), _layer(item["right"])),
                                -(_mentioned(item["left"]) + _mentioned(item["right"])),
                                item["left"], item["right"]))
    chosen = pairs[0]
    left, right, x = chosen["left"], chosen["right"], chosen["x"]
    unit_l, unit_r = chosen["unit_left"], chosen["unit_right"]
    xlabel = _axis_field_label(entry, x)
    left_label = _field_label(left, claim)
    right_label = _field_label(right, claim)
    return _panel(
        str(claim.get("claim_id")), "D111", bundle, [x, left, right],
        {"x": x,
         "left": {"dict": {left_label: str(left)}},
         "right": {"dict": {right_label: str(right)}}},
        {"xlabel": xlabel,
         "ylabel_left": f"{left_label} / {unit_l}",
         "ylabel_right": f"{right_label} / {unit_r}"},
        f"同一 {x} 上并置 {left} 与 {right}，两者量纲不同，分别读左右轴。",
        role="comparison")


def _phase_timeline(root: Path, figure: dict, claim: dict,
                    bundle: str, entry: dict, ref: dict) -> dict | None:
    """D112: one series + a claim-stated transition -> phase timeline."""
    text = str(claim.get("statement") or "")
    if not any(word in text for word in ("阶段", "转折", "临界", "切换")):
        return None
    values = _bundle(root, bundle)
    series = [name for name in _series_fields(entry) if name in values]
    if not series:
        return None
    yname = series[0]
    xname = _x_name(entry, values, int(np.size(values[yname])))
    if not xname:
        return None
    x = np.asarray(values[xname], float)
    match = re.search(r"(?:t\s*=\s*)?([0-9]+(?:\.[0-9]+)?)\s*"
                      r"(h|s|min|小时|秒|分钟)", text)
    if not match:
        return None
    split = float(match.group(1))
    unit = match.group(2)
    xunit = str(((entry.get("fields") or {}).get(xname) or {}).get("unit") or "")
    scale_from = {"s": 1.0, "秒": 1.0, "min": 60.0, "分钟": 60.0,
                  "h": 3600.0, "小时": 3600.0}.get(unit, 1.0)
    scale_to = {"s": 1.0, "秒": 1.0, "min": 60.0, "分钟": 60.0,
                "h": 3600.0, "小时": 3600.0}.get(xunit, scale_from)
    split = split * scale_from / scale_to
    if not (float(np.nanmin(x)) < split < float(np.nanmax(x))):
        return None
    labels = (claim or {}).get("labels") or {}
    names = (str(labels.get("phase_1") or "阶段 1"),
             str(labels.get("phase_2") or "阶段 2"))
    phases = [
        {"start": float(np.nanmin(x)), "end": split, "label": names[0]},
        {"start": split, "end": float(np.nanmax(x)), "label": names[1]},
    ]
    xlabel = _axis_field_label(entry, xname)
    unit_y = str(((entry.get("fields") or {}).get(yname) or {}).get("unit") or "")
    label_y = _field_label(yname, claim)
    ylabel = f"{label_y} / {unit_y}" if unit_y else label_y
    return _panel(
        str(claim.get("claim_id")), "D112", bundle, [xname, yname, "phases"],
        {"x": xname, "y": yname, "phases": {"literal": phases}},
        {"xlabel": xlabel, "ylabel": ylabel,
         "transition": {"x": split, "label": f"转折 {split:g} {xunit or unit}"}},
        f"在 {split:g} {xunit or unit} 处把 {yname} 分成 {names[0]} / {names[1]} "
        f"两个阶段，阶段边界来自 claim 的明确时刻。",
        role="comparison")


def _polar_field_section(root: Path, figure: dict, claim: dict,
                         bundle: str, entry: dict, ref: dict) -> dict | None:
    """D113: one row of a space-time grid -> circular section contour."""
    values = _bundle(root, bundle)
    grids = _structures(entry, "grid")
    if not grids:
        return None
    wanted = _ref_value(entry, ref)
    grid = next((item for item in grids
                 if str(item.get("value") or "") == wanted), grids[0])
    xname = str(grid.get("x") or "")
    yname = str(grid.get("y") or "")
    vname = str(grid.get("value") or "")
    if not xname or not yname or not vname:
        return None
    if not all(name in values for name in (xname, yname, vname)):
        return None
    z = np.asarray(values[vname], float)
    if z.ndim != 2 or z.shape != (np.size(values[yname]), np.size(values[xname])):
        return None
    time = np.asarray(values[yname], float)
    index = int(np.argmin(np.abs(time - float(time[-1]))))
    yunit = str(((entry.get("fields") or {}).get(yname) or {}).get("unit") or "")
    scale_to = {"s": 1.0, "秒": 1.0, "min": 60.0, "分钟": 60.0,
                "h": 3600.0, "小时": 3600.0}.get(yunit, 1.0)
    for value, unit in re.findall(
            r"([0-9]+(?:\.[0-9]+)?)\s*(h|s|min|小时|秒|分钟)",
            str(claim.get("statement") or "")):
        seconds = float(value) * {"s": 1.0, "秒": 1.0, "min": 60.0,
                                  "分钟": 60.0, "h": 3600.0,
                                  "小时": 3600.0}.get(unit, 1.0)
        target = seconds / scale_to if scale_to else seconds
        if float(np.nanmin(time)) <= target <= float(np.nanmax(time)):
            index = int(np.argmin(np.abs(time - target)))
            break
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_polar")
    try:
        derived = _derive(root, name, "radial_slice", f"{bundle}:{vname}",
                          {"x": f"{bundle}:{xname}", "index": index})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            out = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    vmeta = (entry.get("fields") or {}).get(vname) or {}
    unit = str(vmeta.get("unit") or "")
    quantity = str(vmeta.get("quantity") or "value")
    yunit = str(((entry.get("fields") or {}).get(yname) or {}).get("unit") or "")
    return _panel(
        str(claim.get("claim_id")), "D113", f"derived/{name}", out,
        {"r": "r", "values": "values"},
        {"quantity": quantity, "unit": unit,
         "title": f"{time[index]:g} {yunit} 截面"},
        f"取 {yname}={time[index]:g} {yunit} 的一行，把 {vname} 的径向剖面"
        f"还原为圆截面填色等值线。",
        role="comparison")



def _pareto_bars(root: Path, figure: dict, claim: dict,
                 bundle: str, entry: dict, ref: dict) -> dict | None:
    """D78: category values -> Pareto bars + cumulative percentage line."""
    values = _bundle(root, bundle)
    categories = [name for name in _role_fields(entry, "category")
                  if name in values]
    fields_meta = entry.get("fields") or {}
    numeric = [name for name, meta in fields_meta.items()
               if name in values and "value" in (meta.get("roles") or [])
               and np.size(values[name]) <= 30
               and np.asarray(values[name]).ndim == 1]
    if not categories or not numeric:
        return None
    label = categories[0]
    value = numeric[0]
    if np.size(values[label]) != np.size(values[value]):
        return None
    name = (f"view_{_token(figure.get('figure_id'))}_"
            f"{_token(claim.get('claim_id'))}_{_token(bundle)}_pareto")
    try:
        derived = _derive(root, name, "pareto", f"{bundle}:{value}",
                          {"labels": f"{bundle}:{label}"})
        with derive_views.open_npz(root, root / derived["path"]) as npz:
            out = list(npz.files)
    except (OSError, ValueError, KeyError):
        return None
    unit = str((fields_meta.get(value) or {}).get("unit") or "")
    return _panel(
        str(claim.get("claim_id")), "D78", f"derived/{name}", out,
        {"x": "categories", "bars": {"dict": {"数值": "bars"}},
         "lines": {"dict": {"累计 %": "cumulative"}}},
        {"xlabel": str(label), "ylabel_left": f"{value} / {unit}" if unit
         else str(value), "ylabel_right": "累计 / %"},
        f"按 {value} 从大到小排序画柱，右轴折线给累计百分比。",
        role="comparison")



RECIPES = {
    "profile_contrast": _profile_contrast,
    "field_front": _field_front,
    "event_timeline": _event_timeline,
    "paired_distribution": _paired_distribution,
    "split_raincloud": _split_raincloud,
    "ordered_ridgeline": _ordered_ridgeline,
    "contribution_waterfall": _contribution_waterfall,
    "sensitivity_tornado": _sensitivity_tornado,
    "profile_family": _profile_family,
    "ecdf_groups": _ecdf_groups,
    "grouped_box": _grouped_box,
    "full_violin": _full_violin,
    "group_raincloud": _group_raincloud,
    "raincloud": _raincloud,
    "double_histogram": _double_histogram,
    "regression_scatter": _regression_scatter,
    "density_scatter": _density_scatter,
    "convergence_curve": _convergence_curve,
    "interval_points": _interval_points,
    "faceted_profiles": _faceted_profiles,
    "sampled_bars": _sampled_bars,
    "box_mean_line": _box_mean_line,
    "paired_dumbbell": _paired_dumbbell,
    "histogram_density": _histogram_density,
    "sensitivity_points": _sensitivity_points,
    "ranking_bars": _ranking_bars,
    "correlation_matrix": _correlation_matrix,
    "scatter_matrix": _scatter_matrix,
    "small_scatter_matrix": _small_scatter_matrix,
    "bubble_matrix": _bubble_matrix,
    "dot_matrix": _dot_matrix,
    "matrix_heatmap": _matrix_heatmap,
    "matrix_bars_3d": _matrix_bars_3d,
    "heatmap_side_bars": _heatmap_side_bars,
    "profile_waterfall": _profile_waterfall,
    "density_contour": _density_contour,
    "circular_bars": _circular_bars,
    "overlaid_histogram": _overlaid_histogram,
    "paired_half_violin": _paired_half_violin,
    "grouped_paired_raincloud": _grouped_paired_raincloud,
    "interval_panels": _interval_panels,
    "mean_point_plot": _mean_point_plot,
    "dual_axis_bands": _dual_axis_bands,
    "multi_series_line": _multi_series_line,
    "dual_axis_line": _dual_axis_line,
    "phase_timeline": _phase_timeline,
    "polar_field_section": _polar_field_section,
    "pareto_bars": _pareto_bars,
}


def _claim_ids(figure: dict) -> list[str]:
    out = []
    if figure.get("primary_claim"):
        out.append(str(figure["primary_claim"]))
    out.extend(str(x) for x in (figure.get("supporting_claim_ids") or []))
    for panel in figure.get("panels") or []:
        if isinstance(panel, dict) and panel.get("claim_id"):
            out.append(str(panel["claim_id"]))
    return list(dict.fromkeys(out))


def candidates(root: str | Path, figure: dict, claims: dict,
               figures_manifest: dict, *, used_atlas: set[str] | None = None,
               max_panels: int = 4) -> list[dict]:
    """Return adaptation candidates for one figure, best first."""
    root = Path(root)
    used_atlas = {str(x) for x in (used_atlas or set())}
    figures = figures_manifest.get("figures") or {}
    existing = [str(p.get("atlas")) for p in figure.get("panels") or []
                if isinstance(p, dict)]
    out = []
    for claim_id in _claim_ids(figure):
        claim = claims.get(claim_id)
        if not isinstance(claim, dict):
            continue
        tags = intent.claim_tags(claim, figures)
        for ref in claim.get("evidence_refs") or []:
            if not isinstance(ref, dict):
                continue
            bundle = str(ref.get("bundle") or "")
            entry = figures.get(bundle) or {}
            if not bundle or not entry:
                continue
            for recipe, fn in RECIPES.items():
                atlas = RECIPE_ATLAS[recipe]
                if atlas in existing:
                    continue
                panel = fn(root, figure, claim, bundle, entry, ref)
                if panel is None:
                    continue
                overlap, hits = intent.overlap(
                    tags, {tag: 1 for tag in RECIPE_TAGS[recipe]})
                level = applicable_level(atlas, str(claim.get("claim_type") or ""))
                score = overlap
                score += 2.0 if level == "hero" else (0.5 if level == "support" else 0.0)
                score += 0.4 if atlas not in used_atlas else -0.8
                if str(claim.get("claim_id")) == str(figure.get("primary_claim")):
                    score += 2.5
                if atlas in existing:
                    score -= 2.0
                if len(existing) >= max_panels:
                    score -= 0.6
                panel["_score"] = round(score, 3)
                panel["_recipe"] = recipe
                panel["_hits"] = hits
                panel["_level"] = level
                out.append(panel)
    seen = set()
    unique = []
    for panel in out:
        key = (panel["atlas"], panel["claim_id"], panel["bundle"],
               json.dumps(panel["field_map"], ensure_ascii=False, sort_keys=True))
        if key in seen:
            continue
        seen.add(key)
        unique.append(panel)
    unique.sort(key=lambda p: (-p["_score"], p["atlas"], p["claim_id"]))
    return unique
