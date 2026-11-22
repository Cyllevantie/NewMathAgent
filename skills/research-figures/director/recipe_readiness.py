# -*- coding: utf-8 -*-
"""Pure preconditions shared by recommendation and recipe execution."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np


def _result(status: str, reasons=(), bindings=None) -> dict:
    return {"status": status, "reasons": list(reasons),
            "bindings": bindings or {}}


def _roles(entry: dict, role: str) -> list[str]:
    return [name for name, meta in (entry.get("fields") or {}).items()
            if isinstance(meta, dict) and role in (meta.get("roles") or [])
            and (role != "series" or "auxiliary" not in (meta.get("roles") or []))]


def _vector(value) -> np.ndarray | None:
    try:
        array = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        return None
    if array.ndim != 1 or array.size < 2 or not np.isfinite(array).all():
        return None
    return array


def _series_x(entry: dict, name: str) -> set[str]:
    coordinates = set()
    for structure in entry.get("structures") or []:
        if not isinstance(structure, dict) or structure.get("kind") != "series":
            continue
        targets = structure.get("series") or structure.get("value") or []
        if isinstance(targets, str):
            targets = [targets]
        if isinstance(targets, dict):
            targets = list(targets.values())
        if name in targets:
            coordinate = structure.get("x") or structure.get("time")
            if isinstance(coordinate, str):
                coordinates.add(coordinate)
    return coordinates


def _same_x(entry: dict, values: dict, names: tuple[str, str], x: str) -> bool:
    fields = entry.get("fields") or {}
    unit = str((fields.get(x) or {}).get("unit") or "")
    for name in names:
        for coordinate in _series_x(entry, name):
            array = _vector(values.get(coordinate))
            if (array is None or array.shape != np.shape(values[x])
                    or str((fields.get(coordinate) or {}).get("unit") or "") != unit
                    or not np.array_equal(array, values[x])):
                return False
    return True


def dual_axis_line(entry: dict, values: dict | None, ref: dict | None = None) -> dict:
    """Require two numeric series with distinct units on the same coordinate."""
    if values is None:
        return _result("needs_binding", ["workspace_data_not_checked"])
    fields = entry.get("fields") or {}
    series = [name for name in _roles(entry, "series")
              if name in values and _vector(values[name]) is not None]
    if len(series) < 2:
        return _result("unsupported", ["dual_axis:needs_two_numeric_series"])
    explicit = ((ref or {}).get("fields") or {}).get("x")
    coordinates = ([explicit] if isinstance(explicit, str) else [])
    coordinates += [name for role in ("x", "time", "spatial")
                    for name in _roles(entry, role) if name not in coordinates]
    pairs = []
    for index, left in enumerate(series):
        for right in series[index + 1:]:
            unit_l = str((fields.get(left) or {}).get("unit") or "").strip()
            unit_r = str((fields.get(right) or {}).get("unit") or "").strip()
            if not unit_l or not unit_r or unit_l == unit_r:
                continue
            if np.shape(values[left]) != np.shape(values[right]):
                continue
            for x in coordinates:
                array = _vector(values.get(x))
                if array is None or array.shape != np.shape(values[left]):
                    continue
                if not _same_x(entry, values, (left, right), x):
                    continue
                pairs.append({"x": x, "left": left, "right": right,
                              "unit_left": unit_l, "unit_right": unit_r})
                break
    if not pairs:
        return _result("unsupported", ["dual_axis:units_shape_or_coordinate_mismatch"])
    return _result("ready", bindings={"pairs": pairs})


def series_line(entry: dict, values: dict | None, ref: dict | None = None) -> dict:
    """Check the numeric coordinate/value pair for a plain line candidate."""
    if values is None:
        return _result("needs_binding", ["workspace_data_not_checked"])
    mapped = (ref or {}).get("fields") or {}
    target = mapped.get("series") or mapped.get("value") or mapped.get("y")
    targets = ([target] if isinstance(target, str) else target
               if isinstance(target, list) else _roles(entry, "series"))
    coordinate = mapped.get("x")
    coordinates = ([coordinate] if isinstance(coordinate, str) else [])
    coordinates += [name for role in ("x", "time", "spatial")
                    for name in _roles(entry, role) if name not in coordinates]
    for y in targets:
        array = _vector(values.get(y))
        if array is None:
            continue
        for x in coordinates:
            axis = _vector(values.get(x))
            if (axis is not None and axis.shape == array.shape
                    and _same_x(entry, values, (y, y), x)):
                return _result("ready", bindings={"x": x, "y": y, "field_map": {
                    "series": {"form": "list", "x": x, "y": [y], "label": [y]}}})
    return _result("unsupported", ["line:needs_matching_numeric_coordinate_and_series"])


PREDICATES = {"dual_axis_line": dual_axis_line}


def recipe(name: str, entry: dict, values: dict | None, ref=None) -> dict:
    """Unknown recipe preconditions remain unverified instead of claiming ready."""
    predicate = PREDICATES.get(name)
    if predicate is None:
        return _result("needs_binding", ["recipe_preconditions_not_checked"])
    return predicate(entry, values, ref)


def inputs(root: str | Path | None, refs: list[dict], figures: dict) -> list[dict]:
    """Load each referenced bundle once without deriving or writing any files."""
    cache = {}
    out = []
    for ref in refs:
        bundle = str(ref.get("bundle") or "")
        entry = figures.get(bundle)
        if not isinstance(entry, dict):
            continue
        if bundle not in cache:
            cache[bundle] = None
            if root is not None and re.fullmatch(r"(?:derived/)?[A-Za-z0-9_-]+", bundle):
                path = Path(root) / "figures" / "data" / f"{bundle}.npz"
                try:
                    with np.load(path, allow_pickle=False) as data:
                        cache[bundle] = {name: data[name] for name in data.files}
                except (OSError, ValueError, TypeError):
                    pass
        out.append({"bundle": bundle, "entry": entry,
                    "values": cache[bundle], "ref": ref})
    return out


def candidate(atlas: str, strategy: str, recipe_name: str, sources: list[dict]) -> dict:
    """Verify one concrete input bundle; never merge roles across bundles."""
    results = []
    for source in sources:
        if atlas == "D95":
            result = series_line(source["entry"], source["values"], source["ref"])
        else:
            result = recipe(recipe_name, source["entry"], source["values"], source["ref"])
        result = {**result, "bundle": source["bundle"]}
        if result["status"] == "ready":
            return result
        results.append(result)
    for result in results:
        if result["status"] == "needs_binding":
            return result
    if results:
        return _result("unsupported", sorted({reason for item in results
                                               for reason in item["reasons"]}))
    return _result("needs_binding", ["concrete_bundle_not_bound"])
