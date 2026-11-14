#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build static profiles for every panel/subfigure template.

The profiles are the dictionary for the temporary-template synthesizer.  They
describe what a template is for, which data slots it needs, which slots are
optional, how it is bound, and whether its family is in the first synthesis
wave.  Nothing here renders a figure or invents data.

Facts come from four sources, in this order:

  taxonomy.json        family / grammar / applicability / label capacity
  panel_registry.json  medium (panel, subfigure, figure)
  manifest.json        data_shape, required/optional fields, purpose
  figure.py            draw signature, and ``data[...]`` keys when a manifest
                       forgot to declare them

``config/template_profiles.json`` is generated; edit this builder or the
upstream manifests, not the JSON by hand.
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import intent  # noqa: E402

ATLAS_REL = Path("skills") / "research-figures" / "atlas"
ADAPT_REL = Path("config") / "template_adaptation.json"
OUT_REL = Path("config") / "template_profiles.json"
PROFILE_VERSION = 1

MVP_FAMILIES = {"line", "distribution", "matrix"}
P4_FAMILIES = {"field3d", "circular"}
LATER_FAMILIES = {"category"}
CATEGORY_SYNTH = {"D14", "D15", "D16", "D68", "D71", "D72", "D78"}
EXCLUDED_FAMILIES = {"mechanism"}
# Templates that exist as atlas panels but have no bundle recipe yet; keeping
# them out of the synthesis pool avoids candidates the planner cannot bind.
NON_SYNTH_TEMPLATES = {"D112", "D144"}

WAVE_BY_FAMILY = {
    **{family: "mvp" for family in MVP_FAMILIES},
    **{family: "later" for family in LATER_FAMILIES},
    **{family: "p4" for family in P4_FAMILIES},
    **{family: "excluded" for family in EXCLUDED_FAMILIES},
}
RENDERER_BY_FAMILY = {
    "line": "line",
    "distribution": "distribution",
    "matrix": "matrix",
    "category": "category",
    "field3d": "field",
    "circular": "circular",
    "mechanism": "geometry",
}
OPERATIONS_BY_FAMILY = {
    "line": ["drop_optional", "split", "derive", "reshape", "substitute",
             "literal", "sample"],
    "distribution": ["drop_optional", "split", "derive", "reshape",
                     "substitute", "literal", "sample"],
    "matrix": ["drop_optional", "split", "derive", "reshape", "substitute",
               "sample"],
    "category": ["drop_optional", "derive", "reshape", "substitute",
                 "literal", "sample"],
}

# Slots whose job is presentation, not data.  A missing one can always be
# dropped; a synthesizer must never invent a data slot because it looks like
# an option.
OPTION_NAMES = {
    "title", "xlabel", "ylabel", "zlabel", "legend", "legend_loc",
    "legend_bbox", "legend_ncol", "logx", "logy", "xlim", "ylim", "colors",
    "markers", "markevery", "direct", "divide_by_value", "normalize",
    "hline", "hline_label", "annotations", "ncols", "sharey", "horizontal",
    "value_fmt", "hatches", "order", "overlap", "fill", "sort", "show_total",
    "total_label", "limits", "bins", "highlight", "stack_labels", "seed",
    "show_points", "reference_label", "isoline_label_levels",
    "isoline_label_positions", "quantity", "unit", "levels", "contours",
    "spans", "transition", "reference", "show_flux", "show_env", "note",
    "n_rings", "n_cells", "show_delta", "delta_fmt", "ylabel_left", "ylabel_right",
    "lognorm", "isoline_levels", "isoline_labels", "colorbar_label",
    "level", "level_label", "grid", "ticks", "axis", "equal", "zoom",
    "connectors", "centroids", "bar_height", "min_label", "group_labels",
    "quadrant_labels", "x_threshold", "y_threshold", "legend_anchor",
    "global_label", "block_edge", "block_lw", "alpha", "cols", "projection",
    "band", "lower_label", "upper_label", "states", "state_labels",
    "error", "errors", "jitter", "mean_half_width", "mean_label", "mean_style",
    "point_label", "group_width", "rotate", "zero", "highlight_color",
    "highlight_index", "bar_width", "default_group", "empty_color",
    "grid_color", "cell_lw", "step", "drawstyle", "ls", "lw", "marker",
    "ms", "fill_base", "tag", "hspan", "vspan", "yerr", "zorder",
    "cmap", "main_title", "zoom_title", "marks", "zoom_box",
    "vmin_main", "vmax_main", "vmin_zoom", "vmax_zoom", "zoom_lognorm",
    "summary", "node_color", "node_size", "edge_color", "edge_lw",
    "caption_size",
    "bar_colors", "value_texts", "left_step", "right_step", "left_fill", "right_fill", "fill_alpha", "fill_base", "ls_left", "ls_right", "bar_axis", "stacked", "allow_negative", "line_step", "hlines", "bar_value_labels", "line_value_labels", "line_colors", "bar_width", "bar_gap",
    "stats_text", "stats_pos", "stats_size", "stats_linespacing",
    "date_axis", "date_format", "date_fmt", "date_rotate", "category_positions",
    "trajectories", "trajectory_color", "trajectory_alpha", "trajectory_lw",
    "trajectory_marker", "trajectory_ms", "trajectory_label", "range_band",
    "identity", "identity_color", "arrows",
    "band_color", "band_alpha", "range_label", "value_labels", "value_offset",
    "value_size", "note_color", "note_size",
}

# role, kind, axis.  ``axis`` is the visual channel, not a unit.
SLOT_ROLES: dict[str, tuple[str, str, str | None]] = {
    # ordered coordinates
    "x": ("position", "array", "x"),
    "y": ("value", "array", "y"),
    "z": ("value", "array", "z"),
    "r": ("position", "array", "radial"),
    "t": ("position", "array", "time"),
    "time": ("position", "array", "time"),
    "months": ("position", "array", "x"),
    "years": ("position", "array", "y"),
    "positions": ("position", "array", "x"),
    "resolution": ("position", "array", "scale"),
    "times": ("position", "array", "time"),
    "radius": ("scalar", "scalar", "radial"),
    "angle": ("scalar", "scalar", "angle"),
    "periods": ("scalar", "scalar", None),
    "a": ("scalar", "scalar", None),
    # measured values
    "values": ("value", "array", None),
    "mean": ("value", "array", None),
    "profile": ("value", "array", None),
    "field": ("value", "matrix", None),
    "deltas": ("value", "array", None),
    "leaf_counts": ("value", "array", None),
    "abundance": ("value", "array", None),
    "proportion": ("value", "array", None),
    "side_values": ("value", "array", None),
    "effect": ("value", "array", None),
    "p": ("value", "array", None),
    "contributions": ("value", "array", None),
    "observations": ("value", "collection", None),
    "trend": ("value", "array", None),
    "seasonal": ("value", "array", None),
    "residual": ("value", "array", None),
    # series bundles
    "series": ("series", "collection", None),
    "curves": ("series", "collection", None),
    "lines": ("series", "array", None),
    "bars": ("series", "array", None),
    "curve": ("series", "object", None),
    "left": ("series", "object", None),
    "right": ("series", "object", None),
    "phases": ("group", "collection", None),
    "zoom": ("interval", "object", None),
    "rows": ("group", "array", "y"),
    "columns": ("group", "array", "x"),
    "cells": ("group", "collection", None),
    "default_group": ("group", "text", None),
    "empty_color": ("encoding", "text", None),
    "grid_color": ("encoding", "text", None),
    "cell_lw": ("encoding", "scalar", None),
    # grouping
    "groups": ("group", "collection", None),
    "categories": ("group", "array", None),
    "before": ("group", "array", None),
    "after": ("group", "array", None),
    "features": ("group", "array", None),
    "components": ("group", "collection", None),
    "part_a": ("group", "array", None),
    "part_b": ("group", "array", None),
    "variable1": ("group", "array", None),
    "variable2": ("group", "array", None),
    "column_groups": ("group", "array", None),
    "params": ("group", "array", None),
    "steps": ("group", "array", None),
    # matrices
    "matrix": ("matrix", "matrix", None),
    "corr": ("matrix", "matrix", None),
    "rows": ("matrix_axis", "array", None),
    "columns": ("matrix_axis", "array", None),
    "variables": ("matrix_axis", "array", None),
    "data": ("bundle", "object", None),
    # labels and text
    "labels": ("label", "array", None),
    "mass_labels": ("label", "array", None),
    "anchor_labels": ("label", "array", None),
    "clade_names": ("label", "array", None),
    "metrics": ("label", "array", None),
    "value_labels": ("label", "array", None),
    "row_labels": ("label", "array", None),
    "series_labels": ("label", "array", None),
    "subject_id": ("identifier", "array", None),
    "level_label": ("label", "text", None),
    "mass_label": ("label", "text", None),
    "top_label": ("label", "text", None),
    "force_labels": ("label", "array", None),
    "fixed_label": ("label", "text", None),
    "movable_label": ("label", "text", None),
    "spring_label": ("label", "text", None),
    "velocity_label": ("label", "text", None),
    "body_label": ("label", "text", None),
    # collections that own a layout
    "panels": ("panel", "collection", None),
    "facets": ("panel", "array", None),
    "diagnostics": ("panel", "collection", None),
    "main": ("panel", "object", None),
    # networks
    "nodes": ("network", "collection", None),
    "edges": ("network", "collection", None),
    "links": ("network", "collection", None),
    "entities": ("network", "collection", None),
    "relations": ("network", "collection", None),
    # model outputs
    "y_true": ("model", "array", None),
    "y_score": ("model", "array", None),
    "observed": ("model", "array", None),
    "predicted": ("model", "array", None),
    "importances": ("model", "array", None),
    "shap_values": ("model", "matrix", None),
    "shap_by_class": ("model", "matrix", None),
    # intervals
    "low": ("interval", "array", None),
    "high": ("interval", "array", None),
    "lower": ("interval", "array", None),
    "upper": ("interval", "array", None),
    # geometry dimensions
    "R": ("geometry", "scalar", None),
    "L": ("geometry", "scalar", None),
    "w0": ("geometry", "scalar", None),
    "w1": ("geometry", "scalar", None),
    "r_in": ("geometry", "scalar", None),
    "r_throat": ("geometry", "scalar", None),
    "r_exit": ("geometry", "scalar", None),
    "x_throat": ("geometry", "scalar", None),
    "r_center": ("geometry", "scalar", None),
    "r_bolt": ("geometry", "scalar", None),
    "r_bolt_hole": ("geometry", "scalar", None),
    "radii": ("geometry", "array", None),
    "length": ("geometry", "scalar", None),
    "n_rings": ("geometry", "scalar", None),
    "n_cells": ("geometry", "scalar", None),
    "radius_cm": ("geometry", "scalar", None),
    "length_cm": ("geometry", "scalar", None),
    # scalar thresholds and references
    "level": ("scalar", "scalar", None),
    "reference": ("scalar", "scalar", None),
    "threshold": ("scalar", "scalar", None),
    "baseline": ("scalar", "scalar", None),
    "mantel_r": ("scalar", "scalar", None),
    "mantel_p": ("scalar", "scalar", None),
    "section": ("scalar", "scalar", None),
    "kind": ("scalar", "scalar", None),
    "n_samples": ("scalar", "scalar", None),
    # encodings, vectors and boundaries
    "size": ("encoding", "array", None),
    "color": ("encoding", "array", None),
    "feature_values": ("encoding", "array", None),
    "u": ("vector", "array", None),
    "v": ("vector", "array", None),
    "forces": ("vector", "collection", None),
    "mask_boundary": ("boundary", "array", None),
    "front": ("boundary", "array", None),
    "path": ("trajectory", "array", None),
    "points": ("points", "collection", None),
    "events": ("event", "collection", None),
    # mechanism flags
    "show_friction": ("option", "flag", None),
    "show_acceleration": ("option", "flag", None),
    "show_equilibrium": ("option", "flag", None),
    "show_flag": ("option", "flag", None),
    "show_normal": ("option", "flag", None),
    "show_gravity": ("option", "flag", None),
    "show_applied": ("option", "flag", None),
    "stacked": ("option", "flag", None),
    "track_marks": ("option", "flag", None),
    # geometry schematics
    "regions": ("geometry", "collection", None),
    "rays": ("geometry", "array", "angle"),
    "angles": ("geometry", "array", "angle"),
    "dims": ("geometry", "array", None),
    "arrows": ("geometry", "array", None),
    "texts": ("label", "collection", None),
    "blocks": ("value", "array", None),
    "tasks": ("event", "collection", None),
    "polygons": ("geometry", "collection", None),
    "slots": ("event", "collection", None),
    "totals": ("value", "array", None),
    "label": ("label", "text", None),
}

GEOMETRY_FIELDS = {
    "R", "L", "w0", "w1", "r_in", "r_throat", "r_exit", "x_throat",
    "r_center", "r_bolt", "r_bolt_hole", "radii", "radius_cm", "length_cm",
}
PHASE_IDS = {"D27", "D41", "D67"}


def _load(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def _normalise(name: str) -> str:
    return str(name).split("[", 1)[0].split(".", 1)[0].strip()


def _draw_info(path: Path) -> dict:
    """Signature and ``data[...]`` keys read by the draw function."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return {"params": [], "data_keys": []}
    draw = next((node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "draw"),
                None)
    if draw is None:
        return {"params": [], "data_keys": []}
    keys: list[str] = []
    for node in ast.walk(draw):
        if (isinstance(node, ast.Subscript)
                and isinstance(node.value, ast.Name)
                and node.value.id == "data"
                and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, str)):
            keys.append(node.slice.value)
        elif (isinstance(node, ast.Call)
              and isinstance(node.func, ast.Attribute)
              and isinstance(node.func.value, ast.Name)
              and node.func.value.id == "data"
              and node.func.attr == "get"
              and node.args
              and isinstance(node.args[0], ast.Constant)
              and isinstance(node.args[0].value, str)):
            keys.append(node.args[0].value)
    return {"params": [arg.arg for arg in draw.args.args],
            "data_keys": list(OrderedDict.fromkeys(keys))}


def _slot_role(name: str, family: str, atlas: str, fields: set[str]
               ) -> tuple[str, str, str | None]:
    if name in {"r", "t"}:
        if family == "mechanism" or (fields & (GEOMETRY_FIELDS - {"r", "t"})):
            return "geometry", "scalar", None
    if name == "y" and ({"z"} & fields or atlas in PHASE_IDS):
        return "position", "array", "y"
    if name == "values" and atlas in {"D33", "D73", "D75"}:
        return "value", "matrix", None
    return SLOT_ROLES.get(name, ("other", "array", None))


def _slot(name: str, expressions: list[str], source: str, family: str,
          atlas: str, fields: set[str]) -> dict:
    role, kind, axis = _slot_role(name, family, atlas, fields)
    out = {"name": name, "role": role, "kind": kind}
    if axis:
        out["axis"] = axis
    out["expressions"] = list(OrderedDict.fromkeys(expressions))
    out["source"] = source
    return out


def _purpose(manifest: dict, row: dict, name: str) -> str:
    return str(manifest.get("description") or row.get("when")
               or manifest.get("when") or manifest.get("data_shape")
               or name)


def _shape_kind(family: str, required: set[str]) -> str:
    if family == "mechanism":
        return "geometry"
    if {"nodes", "edges"} <= required or {"nodes", "links"} <= required \
            or {"entities", "relations"} <= required:
        return "network"
    if {"y_true", "y_score"} <= required \
            or {"observed", "predicted"} <= required \
            or "shap_values" in required or "importances" in required \
            or "contributions" in required \
            or {"effect", "p"} <= required:
        return "model"
    if {"rows", "columns"} <= required or "matrix" in required \
            or "corr" in required:
        return "matrix"
    if {"variable1", "variable2"} <= required \
            or {"months", "years"} <= required:
        return "matrix_like"
    if "panels" in required or "facets" in required:
        return "panel_collection"
    if {"x", "y", "z"} <= required:
        return "field"
    if {"u", "v"} <= required:
        return "vector_field"
    if {"before", "after"} <= required:
        return "paired"
    if "components" in required or {"part_a", "part_b"} <= required \
            or {"steps", "deltas"} <= required:
        return "composition"
    if {"low", "high"} <= required or {"lower", "upper"} <= required:
        return "interval"
    if "groups" in required or "categories" in required \
            or "features" in required or "params" in required:
        return "groups"
    if "series" in required or "curves" in required \
            or "lines" in required or "bars" in required:
        return "series"
    if "events" in required:
        return "event"
    if "path" in required:
        return "trajectory"
    if "curve" in required:
        return "polar"
    if {"x", "y"} <= required:
        return "xy"
    if "points" in required:
        return "points"
    if "values" in required or "mean" in required or "deltas" in required:
        return "values"
    if "data" in required:
        return "bundle"
    return "other"


def _synthesis(family: str, status: str, core: list[dict],
               atlas: str = "") -> dict:
    wave = WAVE_BY_FAMILY.get(family, "later")
    if family == "category" and atlas in CATEGORY_SYNTH \
            and status in {"bind", "recipe"} and core:
        wave = "category"
    if atlas in NON_SYNTH_TEMPLATES:
        wave = "later"
    renderer = RENDERER_BY_FAMILY.get(family, "unknown")
    eligible = (wave in {"mvp", "category"}
                and status in {"bind", "recipe"} and bool(core))
    p4_eligible = (wave == "p4" and status in {"bind", "recipe"}
                   and bool(core))
    if eligible:
        reason = ("eligible:category" if family == "category"
                  else "eligible:mvp")
    elif p4_eligible:
        reason = "eligible:p4"
    elif status == "needs_model":
        reason = "needs_model:不是 bundle 可派生的对象"
    elif status == "geometry" or family == "mechanism":
        reason = "geometry:需要几何参数，不从数据合成"
    elif not core:
        reason = "profile:没有可识别核心槽位"
    else:
        reason = f"wave:{wave}"
    return {
        "wave": wave,
        "eligible": eligible,
        "p4_eligible": p4_eligible,
        "renderer": renderer,
        "operations": list(OPERATIONS_BY_FAMILY.get(family, [])) if eligible else [],
        "reason": reason,
    }


def _binding(status: str, params: list[str]) -> dict:
    data_params = [name for name in params[1:]
                   if name not in {"style", "ctx", "ax", "fig"}]
    if status == "recipe":
        kind = "recipe"
    elif not data_params:
        kind = "none"
    elif len(data_params) == 1:
        kind = "data" if data_params[0] == "data" else "single"
    else:
        kind = "positional"
    return {
        "kind": kind,
        "draw_params": params,
        "data_params": data_params,
    }


def _profile(row: dict, medium: dict, adaptation: dict, atlas_root: Path) -> dict:
    atlas = str(row.get("index") or "")
    family = str(row.get("family") or "")
    folder = atlas_root / str(row.get("folder") or "")
    manifest = _load(folder / "manifest.json") \
        if (folder / "manifest.json").is_file() else {}
    draw = _draw_info(folder / "figure.py")
    entry = adaptation.get(atlas) if isinstance(adaptation, dict) else {}
    entry = entry if isinstance(entry, dict) else {}

    required = [str(x) for x in (manifest.get("required_fields") or [])]
    core: OrderedDict[str, dict] = OrderedDict()
    for expression in required:
        name = _normalise(expression)
        if not name:
            continue
        if name in core:
            core[name]["expressions"] = list(OrderedDict.fromkeys(
                core[name]["expressions"] + [expression]))
        else:
            core[name] = _slot(name, [expression], "required_fields",
                               family, atlas, set())
    core_source = "required_fields"
    if not required:
        core_source = "draw_body"
        for name in draw["data_keys"]:
            if name in OPTION_NAMES or name in core:
                continue
            core[name] = _slot(name, [f'data["{name}"]'], "draw_body",
                               family, atlas, set())
    fields = set(core) | {str(x) for x in (manifest.get("optional_fields") or [])}
    for spec in core.values():
        role, kind, axis = _slot_role(spec["name"], family, atlas, fields)
        spec["role"], spec["kind"] = role, kind
        if axis:
            spec["axis"] = axis
        elif "axis" in spec:
            del spec["axis"]

    optional_expr: OrderedDict[str, list[str]] = OrderedDict()
    optional_source: dict[str, set[str]] = {}
    for source, values in (
            ("optional_fields", manifest.get("optional_fields") or []),
            ("adaptation.optional", entry.get("optional") or [])):
        for expression in values:
            name = _normalise(expression)
            if not name or name in core:
                continue
            optional_expr.setdefault(name, [])
            optional_expr[name] = list(OrderedDict.fromkeys(
                optional_expr[name] + [str(expression)]))
            optional_source.setdefault(name, set()).add(source)
    optional = []
    options = set()
    for name, expressions in optional_expr.items():
        if name in OPTION_NAMES:
            options.add(name)
            continue
        sources = sorted(optional_source.get(name) or [])
        optional.append(_slot(name, expressions,
                              "both" if len(sources) > 1 else sources[0],
                              family, atlas, fields))
    options.update(spec["name"] for spec in core.values()
                   if spec.get("role") == "option")

    purpose = _purpose(manifest, row, str(row.get("name") or atlas))
    data_shape = str(manifest.get("data_shape") or "")
    shape = _shape_kind(family, set(core))
    tags = intent.template_tags({
        "name": row.get("name"), "when": row.get("when"),
        "description": purpose, "data_shape": data_shape,
        "primitives": row.get("primitives") or [],
        "drawing_mode": row.get("drawing_mode") or [],
    })

    gaps = []
    if not required:
        gaps.append("manifest:required_fields_empty")
        if core:
            gaps.append("slots:from_draw_body")
    if not data_shape:
        gaps.append("manifest:data_shape_empty")
    if not purpose or purpose == str(row.get("name") or ""):
        gaps.append("purpose:name_only")
    if any(spec.get("role") == "other" for spec in list(core.values()) + optional):
        gaps.append("slot:unknown_role")

    status = str(entry.get("status") or "")
    synthesis = _synthesis(family, status, list(core.values()), atlas)
    profile = {
        "atlas": atlas,
        "id": str(row.get("id") or ""),
        "name": str(row.get("name") or manifest.get("name") or atlas),
        "family": family,
        "medium": str(medium.get("medium") or ""),
        "axes": medium.get("axes"),
        "projection": medium.get("projection"),
        "weight": str(row.get("weight") or ""),
        "stitch_role": str(row.get("stitch_role") or ""),
        "composition": str(row.get("composition") or ""),
        "view": str(row.get("view") or ""),
        "drawing_mode": list(row.get("drawing_mode") or []),
        "primitives": list(row.get("primitives") or []),
        "style_pack": str(row.get("style_pack") or ""),
        "label_capacity": dict(row.get("label_capacity") or {}),
        "overlay_ok": list(row.get("overlay_ok") or []),
        "stitch_ok": list(row.get("stitch_ok") or []),
        "alternative_of": list(row.get("alternative_of") or []),
        "requires": list(row.get("requires") or []),
        "purpose": purpose,
        "when": str(row.get("when") or manifest.get("when") or ""),
        "avoid": str(row.get("avoid") or manifest.get("avoid") or ""),
        "data_shape": data_shape,
        "shape_kind": shape,
        "tags": dict(sorted(tags.items())),
        "slots": {
            "core": list(core.values()),
            "optional": optional,
            "core_source": core_source,
        },
        "options": sorted(options),
        "adaptation": {
            "status": status,
            "status_reason": str(entry.get("status_reason") or ""),
        },
        "binding": _binding(status, draw["params"]),
        "bundle_keys": draw["data_keys"],
        "synthesis": synthesis,
    }
    for key in ("recipe", "fallback"):
        if entry.get(key):
            profile["adaptation"][key] = str(entry[key])
    if gaps:
        profile["gaps"] = gaps
    return profile


def build(root: str | Path = ".") -> dict:
    root = Path(root)
    atlas_root = root / ATLAS_REL
    taxonomy = _load(atlas_root / "taxonomy.json")
    registry = _load(atlas_root / "panel_registry.json")
    adaptation = _load(root / ADAPT_REL).get("templates") or {}
    medium_by_index = {
        str(entry.get("index")): entry
        for entry in registry.values() if isinstance(entry, dict)
    }
    profiles = {}
    excluded = []
    for row in taxonomy.get("figures") or []:
        if not isinstance(row, dict):
            continue
        atlas = str(row.get("index") or "")
        medium = medium_by_index.get(atlas) or {}
        if medium.get("medium") == "figure":
            excluded.append(atlas)
            continue
        if medium.get("medium") not in ("panel", "subfigure"):
            continue
        profiles[atlas] = _profile(row, medium, adaptation, atlas_root)

    families = Counter(p["family"] for p in profiles.values())
    media = Counter(p["medium"] for p in profiles.values())
    waves = Counter(p["synthesis"]["wave"] for p in profiles.values())
    statuses = Counter(p["adaptation"]["status"] for p in profiles.values())
    bindings = Counter(p["binding"]["kind"] for p in profiles.values())
    gaps: dict[str, list[str]] = {}
    for atlas, profile in profiles.items():
        for gap in profile.get("gaps") or []:
            gaps.setdefault(gap, []).append(atlas)
    return {
        "schema_version": PROFILE_VERSION,
        "description": "131 panel/subfigure template profiles for the "
                       "temporary-template synthesizer",
        "sources": {
            "taxonomy": "skills/research-figures/atlas/taxonomy.json",
            "panel_registry": "skills/research-figures/atlas/panel_registry.json",
            "manifests": "skills/research-figures/atlas/figures/data/*/manifest.json",
            "figure_py": "skills/research-figures/atlas/figures/data/*/figure.py",
            "adaptation": "config/template_adaptation.json",
        },
        "scope": {
            "mediums": ["panel", "subfigure"],
            "template_count": len(profiles),
        },
        "summary": {
            "templates": len(profiles),
            "families": dict(sorted(families.items())),
            "media": dict(sorted(media.items())),
            "waves": dict(sorted(waves.items())),
            "statuses": dict(sorted(statuses.items())),
            "bindings": dict(sorted(bindings.items())),
            "eligible": sum(1 for p in profiles.values()
                            if p["synthesis"]["eligible"]),
            "p4_eligible": sum(1 for p in profiles.values()
                               if p["synthesis"].get("p4_eligible")),
            "gaps": {key: value for key, value in sorted(gaps.items())},
        },
        "excluded_figure_only": sorted(excluded),
        "profiles": dict(sorted(profiles.items())),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    data = build(args.root)
    if args.write:
        path = Path(args.root) / OUT_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(data["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
