# -*- coding: utf-8 -*-
"""Turn a synthesis plan into a declarative IR, and materialise its bindings.

The IR is JSON only: no Python expressions, no eval, no hidden defaults.  A
binding either names a field in a bundle or a whitelisted ``derive_views`` op;
this module executes those ops in memory for the P2 renderer, without writing
derived files or touching the production figure map.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Mapping
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
DERIVE_DIR = HERE.parent / "data-figures" / "scripts"
if str(DERIVE_DIR) not in sys.path:
    sys.path.insert(0, str(DERIVE_DIR))

import derive_views as D  # noqa: E402
from lib.visualization.provenance import check_literals, require_literals  # noqa: E402


class SynthesisError(ValueError):
    """The plan cannot be expressed as a P2 IR."""


def _canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _hash(payload: dict) -> str:
    return hashlib.sha1(_canonical(payload).encode("utf-8")).hexdigest()[:10]


def _mark(profile: dict, bindings: dict) -> dict:
    atlas = str(profile.get("atlas") or "")
    ident = str(profile.get("id") or "")
    family = str(profile.get("family") or "")
    keys = set(bindings)

    if family == "line":
        if "series" in keys:
            return {"type": "series_line", "binding": "series",
                    "template": atlas}
        if {"resolution", "values"} <= keys:
            if str((bindings.get("values") or {}).get("kind")) == "series":
                return {"type": "series_line", "binding": "values",
                        "template": atlas}
            return {"type": "xy", "x": "resolution", "y": "values",
                    "mode": "line", "template": atlas}
        if {"x", "y", "z"} <= keys:
            return {"type": "grid_profiles", "x": "x", "y": "y", "z": "z",
                    "n": 4, "template": atlas}
        if {"x", "y"} <= keys or {"x", "profile"} <= keys:
            y = "y" if "y" in keys else "profile"
            mode = "scatter" if ident in {"regression_scatter",
                                          "density_scatter"} else "line"
            return {"type": "xy", "x": "x", "y": y, "mode": mode,
                    "template": atlas}
        if {"positions", "mean", "lower", "upper"} <= keys:
            return _interval_mark(profile)
        if {"labels", "values", "low", "high"} <= keys:
            return {"type": "interval", "labels": "labels", "values": "values",
                    "low": "low", "high": "high", "template": atlas}
        if "events" in keys:
            return {"type": "events", "binding": "events", "template": atlas}
        if "groups" in keys:
            return {"type": "ecdf", "binding": "groups", "template": atlas}
        raise SynthesisError(f"{atlas}: line 计划没有可表达的 mark")

    if family == "distribution":
        if {"before", "after"} <= keys:
            variant = "paired_dumbbell" if ident == "paired_dumbbell" \
                else "paired_raincloud"
            return {"type": variant, "before": "before",
                    "after": "after", "template": atlas}
        if {"positions", "mean", "lower", "upper"} <= keys:
            return _interval_mark(profile)
        if {"labels", "values", "low", "high"} <= keys:
            return {"type": "interval", "labels": "labels", "values": "values",
                    "low": "low", "high": "high", "template": atlas}
        if {"x", "y", "z"} <= keys:
            variant = "field_split_raincloud" \
                if ident == "field_split_raincloud" else "field_raincloud"
            return {"type": "field_groups", "variant": variant,
                    "x": "x", "y": "y", "z": "z", "template": atlas}
        if "features" in keys:
            return {"type": "features", "binding": "features",
                    "template": atlas}
        if "groups" in keys:
            variant = {
                "distribution_box": "box",
                "raincloud": "raincloud",
                "field_raincloud": "raincloud",
                "distribution_violin": "violin",
                "split_raincloud": "split_raincloud",
                "field_split_raincloud": "box",
                "histogram_distribution": "histogram",
                "hist_kde_compare": "hist_kde",
                "ecdf": "ecdf",
                "ridgeline": "ridgeline",
                "distribution_composite": "raincloud",
                "box_mean_line": "box_mean_line",
            }.get(ident, "raincloud")
            labels = None
            if variant == "split_raincloud":
                derive = (bindings.get("groups") or {}).get("derive") or {}
                if derive.get("op") != "split_groups":
                    variant = "box"
                else:
                    labels = (derive.get("params") or {}).get("sides")
            mark = {"type": "groups", "variant": variant,
                    "binding": "groups", "template": atlas}
            if labels:
                mark["labels"] = [str(item) for item in labels]
            return mark
        if "values" in keys:
            variant = "kde" if ident == "histogram_kde" else "plain"
            return {"type": "histogram", "variant": variant,
                    "binding": "values", "template": atlas}
        raise SynthesisError(f"{atlas}: distribution 计划没有可表达的 mark")

    if family == "field3d":
        if "points" in keys:
            return {"type": "density_contour", "binding": "points",
                    "template": atlas}
        if "values" in keys:
            mark = {"type": "bars3d_grouped" if "groups" in keys else "bars3d",
                    "binding": "values", "template": atlas}
            if "groups" in keys:
                mark["groups"] = "groups"
            return mark
        if {"x", "y", "z"} <= keys:
            variant = {
                "field_heatmap": "heatmap",
                "field_contour": "contour",
                "field_moving": "moving",
                "surface3d": "surface3d",
                "surface3d_projection": "surface3d",
                "field_front": "contour",
            }.get(ident, "heatmap")
            mark = {"type": "field", "variant": variant,
                    "x": "x", "y": "y", "z": "z", "template": atlas}
            if variant == "contour" and "level" in bindings:
                mark["level"] = "level"
            if variant == "moving" and "radius" in bindings:
                mark["radius"] = "radius"
            if ident == "surface3d_projection":
                mark["projection"] = True
            if "front" in keys:
                mark["front"] = "front"
            return mark
        if "series" in keys:
            return {"type": "waterfall3d", "binding": "series",
                    "template": atlas}
        raise SynthesisError(f"{atlas}: field3d 计划没有可表达的 mark")

    if family == "circular":
        if "groups" in keys:
            derive = (bindings["groups"].get("derive") or {})
            variant = "grouped" if derive.get("op") == "concat" else "single"
            return {"type": "circular_bars", "binding": "groups",
                    "variant": variant, "template": atlas}
        raise SynthesisError(f"{atlas}: circular 计划没有可表达的 mark")

    if family == "category":
        if {"bars", "lines"} <= keys:
            return {"type": "dual_axis", "binding": "bars", "template": atlas}
        if "panels" in keys:
            return {"type": "dot_grid", "binding": "panels", "template": atlas}
        if {"x", "series"} <= keys:
            return {"type": "step", "binding": "series", "template": atlas}
        if {"categories", "series"} <= keys:
            return {"type": "grouped_bar", "groups": "categories",
                    "series": "series", "template": atlas}
        if {"params", "low", "high"} <= keys:
            return {"type": "tornado", "labels": "params", "low": "low",
                    "high": "high", "template": atlas}
        if {"labels", "values", "low", "high"} <= keys:
            variant = "lollipop" if ident == "dot_interval" else "dot_rank"
            return {"type": variant, "labels": "labels", "values": "values",
                    "low": "low", "high": "high", "template": atlas}
        if {"labels", "values"} <= keys:
            return {"type": "dot_rank", "labels": "labels",
                    "values": "values", "template": atlas}
        if {"categories", "values"} <= keys:
            return {"type": "bar_label", "groups": "categories",
                    "values": "values", "template": atlas}
        raise SynthesisError(f"{atlas}: category 计划没有可表达的 mark")

    if family == "matrix":
        if "matrix" in keys or "values" in keys:
            binding = "matrix" if "matrix" in keys else "values"
            variant = {
                "annotated_heatmap": "heatmap",
                "correlation_matrix": "heatmap",
                "bubble_matrix": "bubble",
                "dot_matrix_heatmap": "bubble",
                "dotplot_matrix": "dot",
                "heatmap_side_bars": "heatmap",
                "heatmap_side_bar": "heatmap",
            }.get(ident, "heatmap")
            mark = {"type": "matrix", "variant": variant,
                    "binding": binding, "template": atlas}
            if ident == "annotated_heatmap":
                mark["annotate"] = True
            if ident == "correlation_matrix":
                mark["correlation"] = True
            if ident in {"heatmap_side_bars", "heatmap_side_bar"}:
                mark["side"] = "side_values" in keys
                mark["column_groups"] = "column_groups" in keys
            return mark
        if "data" in keys:
            return {"type": "scatter_matrix", "binding": "data",
                    "template": atlas}
        if {"size", "color"} <= keys:
            return {"type": "matrix_encoding", "size": "size",
                    "color": "color", "rows": "rows", "columns": "columns",
                    "template": atlas}
        raise SynthesisError(f"{atlas}: matrix 计划没有可表达的 mark")

    raise SynthesisError(f"{atlas}: 家族 {family!r} 不在 P2 范围")


def _interval_mark(profile: dict) -> dict:
    return {"type": "interval", "labels": "positions",
            "values": "mean", "low": "lower", "high": "upper",
            "template": str(profile.get("atlas") or "")}


def _spec_field(spec) -> str:
    text = str(spec or "")
    return text.split(":", 1)[-1] if text else ""


def _matrix_source_labels(binding: Mapping) -> tuple[str, str, str]:
    params = ((binding.get("derive") or {}).get("params") or {})
    if params:
        return (_spec_field(params.get("x")), _spec_field(params.get("y")),
                _spec_field(params.get("source")))
    return (str(binding.get("column") or ""), str(binding.get("row") or ""),
            str(binding.get("matrix") or binding.get("matrix_field") or ""))


def _mark_labels(mark: dict, bindings: Mapping) -> tuple[dict, dict]:
    kind = str(mark.get("type") or "")
    if kind in {"bars3d", "bars3d_grouped"}:
        x, y, z = _matrix_source_labels(bindings[mark["binding"]])
        params = ((bindings[mark["binding"]].get("derive") or {}).get("params") or {})
        return ({"x": x, "y": y, "z": z},
                {"x": params.get("x_unit") or "", "y": params.get("y_unit") or "",
                 "z": params.get("unit") or ""})
    if kind == "density_contour":
        params = ((bindings[mark["binding"]].get("derive") or {}).get("params") or {})
        return ({"x": _spec_field(params.get("x")),
                 "y": _spec_field(params.get("source"))},
                {"x": params.get("x_unit") or "", "y": params.get("unit") or ""})
    if kind == "field" and mark.get("front"):
        front = bindings[mark["front"]]
        params = ((front.get("derive") or {}).get("params") or {})
        return ({"x": _spec_field(params.get("x")),
                 "y": _spec_field(params.get("y")),
                 "z": _spec_field(params.get("source"))},
                {"x": params.get("x_unit") or "", "y": params.get("y_unit") or "",
                 "z": params.get("unit") or ""})
    return {}, {}


def build_ir(plan: dict, profile: dict, *, claim_id: str | None = None,
             options: dict | None = None) -> dict:
    if plan.get("mode") == "blocked":
        raise SynthesisError("blocked plan 不能生成 IR")
    options = options or {}
    bindings = plan.get("bindings") or {}
    mark = plan.get("mark_override") or _mark(profile, bindings)
    family = plan.get("family_override") or plan.get("family")
    if mark.get("type") == "field" and options.get("quantity"):
        mark["quantity"] = str(options["quantity"])
    labels, units = _mark_labels(mark, bindings)
    overrides = options.get("labels")
    if isinstance(overrides, dict):
        labels = {**labels, **{str(k): str(v) for k, v in overrides.items()
                               if k in {"x", "y", "z"} and v}}
    unit_overrides = options.get("units")
    if isinstance(unit_overrides, dict):
        units = {**units, **{str(k): str(v) for k, v in unit_overrides.items()
                             if k in {"x", "y", "z"} and v}}
    if labels:
        mark["labels"] = labels
    if any(units.values()):
        mark["units"] = units
    for key in ("lognorm", "isoline_levels", "isoline_labels"):
        if key in options:
            mark[key] = options[key]
    payload = {
        "based_on": profile.get("atlas"),
        "family": family,
        "bundle": plan.get("bundle"),
        "mark": mark,
        "bindings": bindings,
        "ops": plan.get("ops") or [],
    }
    width = float(options.get("width_mm") or 85.0)
    height = float(options.get("height_mm") or
                   (72.0 if plan.get("family") == "matrix" else 58.0))
    if mark.get("type") == "scatter_matrix":
        width = max(width, 160.0)
        height = max(height, 150.0)
    elif mark.get("type") in {"bars3d", "bars3d_grouped"}:
        width = max(width, 100.0)
        height = max(height, 78.0)
    elif mark.get("type") == "density_contour":
        height = max(height, 64.0)
    elif mark.get("type") == "field" and mark.get("projection"):
        width = max(width, 110.0)
        height = max(height, 70.0)
    elif mark.get("type") == "waterfall3d":
        width = max(width, 95.0)
        height = max(height, 68.0)
    elif mark.get("type") == "field" and mark.get("variant") == "surface3d":
        width = max(width, 115.0)
        height = max(height, 88.0)
    return {
        "schema_version": 1,
        "id": f"synth:{plan.get('family')}:{_hash(payload)}",
        "based_on": profile.get("atlas"),
        "family": family,
        "bundle": plan.get("bundle"),
        "mark": mark,
        "bindings": bindings,
        "ops": plan.get("ops") or [],
        "layout": {"width_mm": width, "height_mm": height},
        "provenance": {
            "claim_id": claim_id,
            "template": profile.get("atlas"),
            "template_name": profile.get("name"),
            "plan_cost": plan.get("cost"),
            "plan_reasons": plan.get("reasons") or [],
        },
    }


def _bundle(root: Path, name: str) -> dict:
    with np.load(Path(root) / "figures" / "data" / f"{name}.npz") as npz:
        return {key: npz[key] for key in npz.files}


def _direct(binding: Mapping, root: Path, default_bundle: str) -> dict:
    kind = str(binding.get("kind") or "")
    bundle = str(binding.get("bundle") or default_bundle)
    if kind == "field":
        data = _bundle(root, bundle)
        name = str(binding.get("name") or "")
        if name not in data:
            raise SynthesisError(f"{bundle} 没有字段 {name!r}")
        return {"value": data[name]}
    if kind == "dual_series":
        data = _bundle(root, bundle)
        x = str(binding.get("x") or "")
        bars = [str(name) for name in binding.get("bars") or []]
        lines = [str(name) for name in binding.get("lines") or []]
        if x not in data or any(name not in data for name in bars + lines):
            raise SynthesisError(f"{bundle} 缺双轴字段")
        return {"x": data[x],
                "bars": {name: data[name] for name in bars},
                "lines": {name: data[name] for name in lines}}
    if kind == "series":
        data = _bundle(root, bundle)
        x = str(binding.get("x") or "")
        names = [str(name) for name in binding.get("names") or []]
        if x not in data or any(name not in data for name in names):
            raise SynthesisError(f"{bundle} 缺 series 字段")
        return {"x": data[x], "series": {name: data[name] for name in names}}
    if kind == "paired_side":
        data = _bundle(root, bundle)
        side = str(binding.get("side") or "a")
        return {"value": data[str(binding[side])]}
    if kind == "paired":
        data = _bundle(root, bundle)
        return {"a": data[str(binding["a"])],
                "b": data[str(binding["b"])],
                "group": data.get(str(binding.get("group") or ""), None)}
    if kind == "features":
        data = _bundle(root, bundle)
        return {"feature": data[str(binding["feature"])],
                "a": data[str(binding["a"])], "b": data[str(binding["b"])]}
    if kind == "groups":
        data = _bundle(root, bundle)
        return {"category": data[str(binding["category"])],
                "value": data[str(binding["value"])]}
    if kind == "matrix":
        data = _bundle(root, bundle)
        row = str(binding.get("row") or "")
        column = str(binding.get("column") or "")
        matrix = str(binding.get("matrix") or "")
        return {"matrix": data[matrix],
                "rows": data.get(row), "columns": data.get(column)}
    if kind == "matrix_axis":
        data = _bundle(root, bundle)
        axis = str(binding.get("axis") or "row")
        key = str(binding.get("row") if axis == "row"
                  else binding.get("column") or "")
        return {"rows" if axis == "row" else "columns": data.get(key)}
    if kind == "interval":
        data = _bundle(root, bundle)
        return {key: data[str(binding[key])]
                for key in ("labels", "values", "low", "high")}
    if kind == "bundle":
        return {"data": _bundle(root, bundle)}
    if kind == "event":
        data = _bundle(root, bundle)
        return {"level": binding.get("level"),
                "time": data[str(binding.get("time") or "")],
                "value": data[str(binding.get("value") or "")]}
    if kind == "literal":
        return {"value": binding.get("value")}
    if kind in {"matrix_axis", "encoding_derived", "side_values",
                "column_groups", "option"}:
        return {}
    raise SynthesisError(f"未知 binding kind {kind!r}")


def _derived(binding: Mapping, root: Path) -> dict:
    derive = binding.get("derive") or {}
    op = str(derive.get("op") or "")
    params = derive.get("params") or {}
    source = str(binding.get("source") or params.get("source") or "")
    if not source and isinstance(params.get("sources"), list) and params["sources"]:
        source = str(params["sources"][0])
    source = source.split(",", 1)[0].strip()
    if not source:
        raise SynthesisError(f"{op}: 派生 binding 没有 source")
    _, _, values = D._source(root, source)
    return D._op_values(root, op, values, params)


MARK_TYPES = {"series_line", "xy", "grid_profiles", "groups", "field_groups",
              "events", "features", "paired_raincloud", "paired_dumbbell",
              "histogram", "interval", "ecdf", "matrix", "matrix_encoding",
              "scatter_matrix", "field", "waterfall3d", "circular_bars",
              "bars3d", "bars3d_grouped", "density_contour",
              "lollipop", "tornado", "dot_rank", "bar_label", "grouped_bar",
              "step", "dot_grid", "dual_axis", "schematic"}
FAMILY_MARKS = {
    "line": {"series_line", "xy", "grid_profiles", "interval", "events",
             "ecdf"},
    "distribution": {"groups", "paired_raincloud", "paired_dumbbell",
                     "features", "field_groups", "histogram", "interval",
                     "ecdf"},
    "matrix": {"matrix", "matrix_encoding", "scatter_matrix"},
    "field3d": {"field", "waterfall3d", "bars3d", "bars3d_grouped",
                "density_contour"},
    "circular": {"circular_bars"},
    "category": {"lollipop", "tornado", "dot_rank", "bar_label",
                 "grouped_bar", "step", "dot_grid", "dual_axis"},
    "mechanism": {"schematic"},
}
MARK_BINDINGS = {
    "series_line": ["binding"], "xy": ["x", "y"],
    "grid_profiles": ["x", "y", "z"], "groups": ["binding"],
    "field_groups": ["x", "y", "z"], "events": ["binding"],
    "features": ["binding"], "paired_raincloud": ["before", "after"],
    "paired_dumbbell": ["before", "after"], "histogram": ["binding"],
    "interval": ["labels", "values", "low", "high"], "ecdf": ["binding"],
    "matrix": ["binding"], "matrix_encoding": ["size", "color", "rows", "columns"],
    "scatter_matrix": ["binding"], "field": ["x", "y", "z"],
    "waterfall3d": ["binding"], "circular_bars": ["binding"],
    "bars3d": ["binding"], "bars3d_grouped": ["binding", "groups"],
    "density_contour": ["binding"],
    "lollipop": ["labels", "values", "low", "high"],
    "tornado": ["labels", "low", "high"],
    "dot_rank": ["labels", "values"],
    "bar_label": ["groups", "values"],
    "grouped_bar": ["groups", "series"],
    "step": ["binding"], "dot_grid": ["binding"],
    "dual_axis": ["binding"],
    "schematic": [],
}
BINDING_KINDS = {"field", "series", "groups", "paired", "paired_side",
                 "features", "matrix", "matrix_axis", "interval",
                 "interval_derive", "bundle", "literal", "event",
                 "matrix_encoding", "side_values", "column_groups", "option",
                 "encoding_derived", "encoding", "dual_series"}
OP_NAMES = {"derive", "literal", "reshape", "split", "substitute",
            "drop_optional", "sample"}


LABEL_SLOTS = {
    "interval": {"labels"}, "lollipop": {"labels"}, "tornado": {"labels"},
    "dot_rank": {"labels"}, "bar_label": {"groups"},
    "grouped_bar": {"groups"}, "bars3d_grouped": {"groups"},
    "matrix_encoding": {"rows", "columns"},
}


def literal_roles(ir: dict) -> dict:
    """Assign roles from a mark's use sites, independent of binding names."""
    mark = ir.get("mark") if isinstance(ir.get("mark"), dict) else {}
    kind = str(mark.get("type") or "")
    bindings = ir.get("bindings") if isinstance(ir.get("bindings"), dict) else {}
    uses = {}
    for slot in [*MARK_BINDINGS.get(kind, []), "level", "radius", "front"]:
        key = mark.get(slot)
        if not isinstance(key, str):
            continue
        role = ("label" if slot in LABEL_SLOTS.get(kind, ()) else
                "constant_or_empirical" if kind == "field" and slot == "level" else
                "empirical")
        uses.setdefault(key, set()).add(role)
    roles = {}
    for key in bindings:
        found = uses.get(key, set())
        roles[key] = ("empirical" if not found or "empirical" in found else
                      "constant_or_empirical" if "constant_or_empirical" in found else
                      "label")
    if "reference" in bindings and "reference" not in uses:
        roles["reference"] = "sourced_constant_or_empirical"
    if kind == "schematic" and "schematic" not in uses:
        roles["schematic"] = "geometry"
    return roles


def check_ir_literals(ir: dict, root=None) -> list[str]:
    """Check literal roles statically; verify source values when root is supplied."""
    roles = literal_roles(ir)
    issues = []
    bindings = ir.get("bindings") if isinstance(ir.get("bindings"), dict) else {}
    for key, binding in bindings.items():
        if not isinstance(binding, dict) or binding.get("kind") != "literal":
            continue
        role = roles.get(key, "empirical")
        kind = binding.get("literal_kind")
        source = binding.get("source") or binding.get("derived_from")
        compatible = (role != "label" and
                      (kind == "empirical" or
                       (kind == "constant" and role in {
                           "constant_or_empirical", "sourced_constant_or_empirical", "geometry"})))
        if root is None and compatible and isinstance(source, dict) and "unit" in binding:
            continue
        issues.extend(check_literals({key: binding}, {key: role}, root=root))
    return issues


def validate_ir(ir: dict, *, root=None) -> dict:
    """Check IR structure and roles; supplying root also verifies literal sources."""
    issues: list[str] = []
    if not isinstance(ir, dict):
        return {"issues": ["IR 不是对象"], "ok": False}
    if ir.get("schema_version") != 1:
        issues.append(f"schema_version={ir.get('schema_version')!r}")
    ident = str(ir.get("id") or "")
    if not ident.startswith("synth:"):
        issues.append(f"id={ident!r} 不是 synth:*")
    mark = ir.get("mark")
    if not isinstance(mark, dict) or mark.get("type") not in MARK_TYPES:
        issues.append(f"mark={mark!r} 不在 {sorted(MARK_TYPES)}")
    family = str(ir.get("family") or "")
    if isinstance(mark, dict) and family in FAMILY_MARKS \
            and mark.get("type") not in FAMILY_MARKS[family]:
        issues.append(f"mark={mark.get('type')!r} 不属于家族 {family!r}")
    bindings = ir.get("bindings")
    if not isinstance(bindings, dict) or not bindings:
        issues.append("bindings 不能为空")
        bindings = {}
    for key, binding in bindings.items():
        if not isinstance(binding, dict):
            issues.append(f"bindings.{key} 不是对象")
            continue
        kind = str(binding.get("kind") or "")
        if kind and kind not in BINDING_KINDS:
            issues.append(f"bindings.{key}.kind={kind!r}")
        derive = binding.get("derive")
        if derive is not None:
            if not isinstance(derive, dict):
                issues.append(f"bindings.{key}.derive 不是对象")
            elif str(derive.get("op") or "") not in D.OPS:
                issues.append(f"bindings.{key}.derive.op={derive.get('op')!r}")
    if isinstance(mark, dict):
        for key in MARK_BINDINGS.get(str(mark.get("type") or ""), []):
            ref = mark.get(key)
            if not isinstance(ref, str) or ref not in bindings:
                issues.append(f"mark.{key}={ref!r} 不是有效 binding")
        for key in ("level", "radius", "front"):
            ref = mark.get(key)
            if ref is not None and (not isinstance(ref, str)
                                    or ref not in bindings):
                issues.append(f"mark.{key}={ref!r} 不是有效 binding")
    ops = ir.get("ops") or []
    if not isinstance(ops, list):
        issues.append("ops 不是数组")
        ops = []
    for index, op in enumerate(ops):
        if not isinstance(op, dict):
            issues.append(f"ops[{index}] 不是对象")
            continue
        name = str(op.get("op") or "")
        if name not in OP_NAMES:
            issues.append(f"ops[{index}].op={name!r}")
        if name == "derive" and str(op.get("derive_op") or "") not in D.OPS:
            issues.append(f"ops[{index}].derive_op={op.get('derive_op')!r}")
    if ir.get("family") and ident.startswith("synth:"):
        payload = {
            "based_on": ir.get("based_on"),
            "family": ir.get("family"),
            "bundle": ir.get("bundle"),
            "mark": ir.get("mark"),
            "bindings": ir.get("bindings"),
            "ops": ir.get("ops") or [],
        }
        expected = f"synth:{ir.get('family')}:{_hash(payload)}"
        if ident != expected:
            issues.append(f"id hash 不匹配：{ident!r} != {expected!r}")
    issues.extend(check_ir_literals(ir, root=root))
    return {"issues": issues, "ok": not issues}


def materialize(binding: Mapping, root: str | Path, *,
                default_bundle: str = "", cache: dict | None = None,
                literal_role: str = "empirical") -> dict:
    """Load one binding; derived ops run in memory (no manifest writes)."""
    root = Path(root)
    cache = cache if cache is not None else {}
    if binding.get("kind") == "literal":
        require_literals({"value": binding}, {"value": literal_role}, root=root)
    if "derive" in binding:
        key = _canonical({"op": binding["derive"].get("op"),
                          "source": binding.get("source"),
                          "params": binding["derive"].get("params") or {}})
        if key not in cache:
            cache[key] = _derived(binding, root)
        return cache[key]
    return _direct(binding, root, default_bundle)


def _value(arrays: Mapping, key: str = "value"):
    if key in arrays:
        return arrays[key]
    return arrays.get("value")


def export_rows(ir: dict, root: str | Path) -> tuple[list[str], list[list]]:
    """Tidy rows for the numbers a synth mark actually draws."""
    root = Path(root)
    issues = check_ir_literals(ir, root=root)
    if issues:
        raise SynthesisError("; ".join(issues))
    roles = literal_roles(ir)
    mark = ir.get("mark") or {}
    kind = str(mark.get("type") or "")
    bindings = ir.get("bindings") or {}
    default_bundle = str(ir.get("bundle") or "")
    cache: dict = {}

    def load(key):
        return materialize(bindings[key], root, default_bundle=default_bundle,
                           cache=cache, literal_role=roles.get(key, "empirical"))

    if kind == "series_line":
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        rows = []
        for name, values in arrays["series"].items():
            values = np.asarray(values, float)
            if values.size != x.size:
                raise SynthesisError(f"series {name!r} 与 x 长度不同")
            for xx, yy in zip(x, values):
                rows.append([str(name), float(xx), float(yy)])
        return ["series", "x", "y"], rows
    if kind == "xy":
        x = np.asarray(_value(load(mark["x"])), float)
        y = np.asarray(_value(load(mark["y"])), float)
        if x.size != y.size:
            raise SynthesisError("xy 的 x/y 长度不同")
        return ["x", "y"], [[float(a), float(b)] for a, b in zip(x, y)]
    if kind == "grid_profiles":
        x = np.asarray(_value(load(mark["x"])), float)
        y = np.asarray(_value(load(mark["y"])), float)
        z = np.asarray(_value(load(mark["z"])), float)
        if z.ndim != 2 or z.shape != (y.size, x.size):
            raise SynthesisError("grid_profiles 的 z 形状与 x/y 不匹配")
        n = max(2, min(int(mark.get("n") or 4), z.shape[0]))
        picks = sorted(set(np.linspace(0, z.shape[0] - 1, n)
                           .round().astype(int).tolist()))
        rows = []
        for index in picks:
            for xx, yy in zip(x, z[index, :]):
                rows.append([float(xx), f"{float(y[index]):g}", float(yy)])
        return ["x", "profile", "value"], rows
    if kind in {"groups", "ecdf"}:
        arrays = load(mark["binding"])
        category = np.asarray(arrays.get("category", arrays.get("group"))).reshape(-1)
        value = np.asarray(arrays["value"], float).reshape(-1)
        if category.size != value.size:
            raise SynthesisError("groups 的 category/value 长度不同")
        if kind == "groups":
            return ["group", "value"], [
                [str(c), float(v)] for c, v in zip(category, value)]
        rows = []
        for name in dict.fromkeys(str(c) for c in category):
            vals = np.sort(value[category == name])
            for index, item in enumerate(vals):
                rows.append([name, float(item),
                             (index + 1) / max(vals.size, 1)])
        return ["group", "value", "cdf"], rows
    if kind == "field":
        x = np.asarray(_value(load(mark["x"])), float)
        y = np.asarray(_value(load(mark["y"])), float)
        z = np.asarray(_value(load(mark["z"])), float)
        if z.ndim != 2 or z.shape != (y.size, x.size):
            raise SynthesisError("field 的 z 形状与 x/y 不匹配")
        rows = [[float(xx), float(yy), float(zz)]
                for yy, row in zip(y, z) for xx, zz in zip(x, row)]
        return ["x", "y", "value"], rows
    if kind == "waterfall3d":
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        rows = []
        for name, values in arrays["series"].items():
            for xx, yy in zip(x, np.asarray(values, float)):
                rows.append([str(name), float(xx), float(yy)])
        return ["series", "x", "y"], rows
    if kind in {"bars3d", "bars3d_grouped"}:
        arrays = load(mark["binding"])
        matrix = np.asarray(arrays["matrix"], float)
        row_values = arrays.get("rows")
        column_values = arrays.get("columns")
        rows = (list(range(matrix.shape[0])) if row_values is None
                else list(np.asarray(row_values).reshape(-1)))
        columns = (list(range(matrix.shape[1])) if column_values is None
                   else list(np.asarray(column_values).reshape(-1)))
        groups = None
        if kind == "bars3d_grouped":
            groups = np.asarray(_value(load(mark["groups"])), float)
            if groups.shape != matrix.shape:
                raise SynthesisError("bars3d_grouped 的 groups 形状不匹配")
        out = []
        for i in range(matrix.shape[0]):
            for j in range(matrix.shape[1]):
                row = [str(rows[i]), str(columns[j]), float(matrix[i, j])]
                if groups is not None:
                    row.append(str(int(groups[i, j])))
                out.append(row)
        header = ["row", "column", "value"]
        if groups is not None:
            header.append("group")
        return header, out
    if kind == "density_contour":
        points = np.asarray(_value(load(mark["binding"]), "points"), float)
        return ["x", "y"], [[float(x), float(y)] for x, y in points]
    if kind == "field_groups":
        x = np.asarray(_value(load(mark["x"])), float)
        y = np.asarray(_value(load(mark["y"])), float)
        z = np.asarray(_value(load(mark["z"])), float)
        if z.ndim != 2 or z.shape != (y.size, x.size):
            raise SynthesisError("field_groups 的 z 形状与 x/y 不匹配")
        rows = [[float(xx), float(yy), float(zz)]
                for yy, row in zip(y, z) for xx, zz in zip(x, row)]
        return ["x", "y", "value"], rows
    if kind == "events":
        arrays = load(mark["binding"])
        level = float(arrays["level"])
        time = np.asarray(arrays["time"], float)
        value = np.asarray(arrays["value"], float)
        hit = np.flatnonzero(value <= level)
        name = str(bindings[mark["binding"]].get("value") or "event")
        return ["event", "time"], [[name, float(time[hit[0]])]] if hit.size else []
    if kind in {"paired_raincloud", "paired_dumbbell"}:
        before = np.asarray(_value(load(mark["before"])), float)
        after = np.asarray(_value(load(mark["after"])), float)
        binding = bindings[mark["before"]]
        group = None
        if binding.get("group"):
            group = _value(materialize(
                {"kind": "field", "name": binding["group"],
                 "bundle": binding.get("bundle") or default_bundle},
                root, default_bundle=default_bundle, cache=cache))
        rows = []
        for index, (b, a) in enumerate(zip(before, after)):
            label = (str(np.asarray(group)[index]) if group is not None
                     else str(index + 1))
            rows.extend([[label, "before", float(b)],
                         [label, "after", float(a)]])
        return ["group", "side", "value"], rows
    if kind == "features":
        arrays = load(mark["binding"])
        feature = np.asarray(arrays["feature"]).reshape(-1)
        a = np.asarray(arrays["a"], float).reshape(-1)
        b = np.asarray(arrays["b"], float).reshape(-1)
        rows = []
        for name, av, bv in zip(feature, a, b):
            rows.extend([[str(name), "a", float(av)],
                         [str(name), "b", float(bv)]])
        return ["feature", "side", "value"], rows
    if kind == "interval":
        label_arrays = load(mark["labels"])
        value_arrays = load(mark["values"])
        low_arrays = load(mark["low"])
        high_arrays = load(mark["high"])
        labels = np.asarray(_value(label_arrays, "labels")).reshape(-1)
        values = np.asarray(_value(value_arrays, "values"), float)
        low = np.asarray(_value(low_arrays, "low"), float)
        high = np.asarray(_value(high_arrays, "high"), float)
        return ["label", "value", "low", "high"], [
            [str(lab), float(val), float(lo), float(hi)]
            for lab, val, lo, hi in zip(labels, values, low, high)]
    if kind == "histogram":
        values = np.asarray(_value(load(mark["binding"])), float)
        return ["value"], [[float(item)] for item in values]
    if kind == "step":
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        rows = []
        for name, values in arrays["series"].items():
            values = np.asarray(values, float)
            if values.size != x.size:
                raise SynthesisError(f"step {name!r} 与 x 长度不同")
            for xx, yy in zip(x, values):
                rows.append([str(name), float(xx), float(yy)])
        return ["series", "x", "y"], rows
    if kind in {"lollipop", "dot_rank"}:
        labels = np.asarray(_value(load(mark["labels"]), "labels")).reshape(-1)
        values = np.asarray(_value(load(mark["values"]), "values"), float)
        low = np.asarray(_value(load(mark["low"]), "low"), float)             if mark.get("low") in bindings else values
        high = np.asarray(_value(load(mark["high"]), "high"), float)             if mark.get("high") in bindings else values
        return ["label", "value", "low", "high"], [
            [str(lab), float(val), float(lo), float(hi)]
            for lab, val, lo, hi in zip(labels, values, low, high)]
    if kind == "tornado":
        labels = np.asarray(_value(load(mark["labels"]), "labels")).reshape(-1)
        low = np.asarray(_value(load(mark["low"]), "low"), float)
        high = np.asarray(_value(load(mark["high"]), "high"), float)
        return ["label", "low", "high"], [
            [str(lab), float(lo), float(hi)]
            for lab, lo, hi in zip(labels, low, high)]
    if kind == "bar_label":
        arrays = load(mark["groups"])
        labels_arr = arrays.get("category")
        if labels_arr is None:
            labels_arr = arrays.get("group")
        if labels_arr is None:
            labels_arr = arrays.get("value")
        labels = np.asarray(labels_arr).reshape(-1)
        values = np.asarray(_value(load(mark["values"])), float)
        return ["label", "value"], [
            [str(lab), float(val)] for lab, val in zip(labels, values)]
    if kind == "grouped_bar":
        arrays = load(mark["groups"])
        labels_arr = arrays.get("category")
        if labels_arr is None:
            labels_arr = arrays.get("group")
        if labels_arr is None:
            labels_arr = arrays.get("value")
        labels = np.asarray(labels_arr).reshape(-1)
        series = load(mark["series"])
        series_binding = bindings.get(str(mark["series"])) or {}
        series_values = (series["series"] if "series" in series
                         else {str(series_binding.get(name) or name): series[name]
                               for name in ("a", "b")})
        rows = []
        for name, values in series_values.items():
            values = np.asarray(values, float)
            for lab, val in zip(labels, values):
                rows.append([str(lab), str(name), float(val)])
        return ["label", "series", "value"], rows
    if kind == "dual_axis":
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        rows = []
        for axis_name, group in (("bars", arrays["bars"]),
                                 ("lines", arrays["lines"])):
            for name, values in group.items():
                for xx, yy in zip(x, np.asarray(values, float)):
                    rows.append([str(name), axis_name, float(xx), float(yy)])
        return ["series", "axis", "x", "y"], rows
    if kind == "schematic":
        return ["kind"], [[str(mark.get("kind") or "")]]
    if kind == "dot_grid":
        arrays = load(mark["binding"])
        panel = np.asarray(arrays["panel"]).reshape(-1)
        label = np.asarray(arrays["label"]).reshape(-1)
        value = np.asarray(arrays["value"], float)
        return ["panel", "label", "value"], [
            [str(p), str(l), float(v)]
            for p, l, v in zip(panel, label, value)]
    if kind == "circular_bars":
        arrays = load(mark["binding"])
        if "label" in arrays and "group" in arrays:
            group = np.asarray(arrays["group"]).reshape(-1)
            label = np.asarray(arrays["label"]).reshape(-1)
            value = np.asarray(arrays["value"], float).reshape(-1)
            return ["group", "label", "value"], [
                [str(g), str(lab), float(val)]
                for g, lab, val in zip(group, label, value)]
        category = np.asarray(arrays.get("category", arrays.get("group"))).reshape(-1)
        value = np.asarray(arrays["value"], float).reshape(-1)
        return ["group", "label", "value"], [
            [str(c), str(c), float(v)] for c, v in zip(category, value)]
    if kind == "matrix":
        arrays = load(mark["binding"])
        matrix = np.asarray(arrays["matrix"], float)
        row_values = arrays.get("rows")
        column_values = arrays.get("columns")
        rows = list(range(matrix.shape[0]) if row_values is None else row_values)
        columns = list(range(matrix.shape[1]) if column_values is None
                       else column_values)
        return ["row", "column", "value"], [
            [str(rows[i]), str(columns[j]), float(matrix[i, j])]
            for i in range(matrix.shape[0]) for j in range(matrix.shape[1])]
    if kind == "matrix_encoding":
        row_values = load(mark["rows"]).get("rows")
        column_values = load(mark["columns"]).get("columns")
        rows = list(row_values) if row_values is not None else []
        columns = list(column_values) if column_values is not None else []
        size = np.asarray(load(mark["size"]).get("size"), float)
        color = np.asarray(load(mark["color"]).get("color"), float)
        return ["row", "column", "size", "color"], [
            [str(rows[i]), str(columns[j]), float(size[i, j]), float(color[i, j])]
            for i in range(size.shape[0]) for j in range(size.shape[1])]
    if kind == "scatter_matrix":
        data = load(mark["binding"])
        data = data.get("data") if isinstance(data.get("data"), dict) else data
        names = list(data)
        rows = []
        for i, left in enumerate(names):
            for right in names[i + 1:]:
                for a, b in zip(np.asarray(data[left], float),
                                np.asarray(data[right], float)):
                    rows.append([str(left), str(right), float(a), float(b)])
        return ["left", "right", "x", "y"], rows
    raise SynthesisError(f"{kind}: 还没有 source-row 导出")
