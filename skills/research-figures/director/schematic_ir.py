# -*- coding: utf-8 -*-
"""Declarative IR for mechanism / geometry schematics.

These templates are illustrations, not data plots: dimensions and labels are
explicit literals (or clearly marked demo defaults), never guessed from a
numeric bundle.  The renderer draws a small, fixed set of primitives so a
future claim can select the schematic by its mechanism description.

Label/text fields may carry an `_en` sibling; `draw_ir` selects it when the
paper template is English.
"""
from __future__ import annotations

import hashlib
import json

SCHEMATIC_KINDS = {"incline", "block", "pulley", "cylinder_section",
                   "force_diagram", "flange", "concentric", "nozzle",
                   "quarter_sphere", "spring", "connected_blocks", "cart",
                   "three_force", "polar_rose", "cycloid", "conic_panels",
                   "conic_section", "entity_graph", "cylinder_assembly",
                   "radial_cylinder", "quadric3d", "transparent_cylinder",
                   "oblique_section", "hollow_cylinder", "sphere_assembly",
                   "quarter_sphere_section", "radial_control_volumes",
                   "radial_fv_strip", "radial_fv_pair",
                   "cylinder_radial_pair", "region_overlap",
                   "coverage_layout", "sector_region", "route_map",
                   "geometry_construction", "axonometric_sketch",
                   "process_steps", "graph_count"}

DEFAULTS = {
    "incline": {"angle": 30.0, "mass_label": "m",
                "force_labels": ["mg", "N", "f"]},
    "block": {"angle": 0.0, "mass_label": "m",
              "force_labels": ["N", "mg", "f"]},
    "pulley": {"movable_label": "m"},
    "cylinder_section": {"R": 2.0, "r": 1.2, "L": 25.0,
                         "labels": ["R", "r", "L"]},
    "force_diagram": {"body_label": "m", "force_labels": ["F1", "F2"]},
    "flange": {"R": 2.0, "r": 0.8, "r_bolt": 1.4, "r_hole": 0.18,
               "n_bolt": 8},
    "concentric": {"radii": [2.0, 1.5, 1.0], "labels": ["R3", "R2", "R1"]},
    "nozzle": {"r_in": 1.1, "r_throat": 0.55, "r_exit": 1.5, "L": 3.0},
    "quarter_sphere": {"R": 2.0},
    "spring": {"mass_label": "m", "spring_label": "k"},
    "connected_blocks": {"mass_labels": ["A", "B"], "force_label": "F"},
    "cart": {"velocity_label": "v", "show_flag": True},
    "three_force": {"angle": 35.0, "mass_label": "m"},
    "polar_rose": {"a": 1.0, "petals": 4},
    "cycloid": {"r": 1.0, "periods": 1},
    "conic_panels": {"kinds": ["ellipse", "parabola", "hyperbola"]},
    "conic_section": {"section": "ellipse"},
    "entity_graph": {"entities": ["A", "B", "C"],
                     "relations": ["→", "—"]},
    "cylinder_assembly": {"R1": 1.8, "R2": 1.1, "L1": 1.4, "L2": 1.2},
    "radial_cylinder": {"R": 2.0, "L": 25.0, "labels": ["r", "R", "L"]},
    "quadric3d": {"surface": "paraboloid"},
    "transparent_cylinder": {"R": 2.0, "r": 1.0, "L": 25.0},
    "oblique_section": {"R": 2.0, "L": 25.0, "angle": 25.0},
    "hollow_cylinder": {"R": 2.0, "r": 1.2, "L": 25.0},
    "sphere_assembly": {"R": 2.0, "r": 1.0},
    "quarter_sphere_section": {"R": 2.0, "r": 1.0},
    "radial_control_volumes": {"radius": 2.0, "n_rings": 10,
                               "labels": {}, "show_flux": True},
    "radial_fv_strip": {"radius": 2.0, "n_cells": 20, "labels": {}},
    "radial_fv_pair": {"radius": 2.0, "n_rings": 10, "n_cells": 20,
                       "labels": {}},
    "cylinder_radial_pair": {"radius": 2.0, "length": 25.0,
                             "labels": {}},
    "region_overlap": {
        "xlim": [-4.5, 5.5], "ylim": [-3.5, 4.5],
        "xlabel": "x / m", "ylabel": "y / m", "grid": "xy",
        "regions": [
            {"kind": "circle", "center": [-1.0, 0.0], "r": 2.8,
             "face": "blue", "alpha": 0.22, "label": "A"},
            {"kind": "circle", "center": [1.2, 0.0], "r": 2.8,
             "face": "teal", "alpha": 0.22, "label": "B"},
        ],
        "texts": [{"x": 3.8, "y": 3.8, "text": "公共区域取交集", "text_en": "Common region from intersection",
                   "ha": "left", "va": "top", "bbox": True}],
    },
    "coverage_layout": {
        "xlim": [-12.0, 12.0], "ylim": [-10.0, 10.0],
        "xlabel": "x / m", "ylabel": "y / m", "grid": "xy",
        "regions": [
            {"kind": "circle", "center": [0.0, 0.0], "r": 9.0,
             "face": "none", "edge": "slate", "ls": "--",
             "label": "目标区域", "label_en": "Target region"},
            {"kind": "circle", "center": [-4.0, 0.0], "r": 4.5,
             "face": "blue", "alpha": 0.12, "label": "覆盖圆", "label_en": "Coverage circle"},
            {"kind": "circle", "center": [4.0, 0.0], "r": 4.5,
             "face": "blue", "alpha": 0.12},
        ],
        "points": [{"x": -4.0, "y": 0.0, "label": "站点", "label_en": "Station"},
                   {"x": 4.0, "y": 0.0, "label": "站点", "label_en": "Station"},
                   {"x": 0.5, "y": 1.0, "marker": "*", "color": "red",
                    "text": "目标", "text_en": "Target"}],
    },
    "sector_region": {
        "xlim": [-2.0, 12.0], "ylim": [-6.0, 6.0],
        "xlabel": "x / m", "ylabel": "y / m", "grid": "xy",
        "regions": [
            {"kind": "sector", "center": [0.0, 0.0], "r": 10.0,
             "theta1": -20.0, "theta2": 20.0, "face": "orange",
             "alpha": 0.16, "label": "目标扇区", "label_en": "Target sector"},
            {"kind": "sector", "center": [0.0, 0.0], "r": 8.0,
             "theta1": -30.0, "theta2": 30.0, "face": "blue",
             "alpha": 0.12, "label": "保证区域", "label_en": "Guaranteed region"},
        ],
        "rays": [{"origin": [0.0, 0.0], "angle": 20.0, "length": 10.4,
                  "color": "orange", "ls": "--"},
                 {"origin": [0.0, 0.0], "angle": -20.0, "length": 10.4,
                  "color": "orange", "ls": "--"}],
        "angles": [{"center": [0.0, 0.0], "r": 2.0, "a0": -20.0, "a1": 0.0,
                    "text": "20°", "color": "orange"}],
        "points": [{"x": 0.0, "y": 0.0, "color": "red", "text": "S"}],
    },
    "route_map": {
        "xlim": [-9.0, 9.0], "ylim": [-8.0, 8.0],
        "xlabel": "x / km", "ylabel": "y / km", "grid": "xy",
        "regions": [{"kind": "circle", "center": [0.0, 0.0], "r": 7.5,
                     "face": "none", "edge": "slate", "ls": "--",
                     "label": "目标边界", "label_en": "Target boundary"}],
        "lines": [{"x": [-6.0, -1.0, 4.0, 2.0, -4.0, -6.0],
                   "y": [1.0, 5.0, 2.0, -3.0, -4.0, 1.0],
                   "color": "blue", "lw": 1.7, "marker": "o",
                   "label": "路径", "label_en": "Path", "arrow": True}],
        "points": [{"x": -6.0, "y": 1.0, "marker": "*", "color": "blue",
                    "text": "起点", "text_en": "Start"}],
    },
    "process_steps": {
        "cols": 3,
        "steps": [
            {"label": "1 构造", "label_en": "1 Construct", "spec": {"xlim": [-1, 1], "ylim": [-1, 1],
                                          "axis": False,
                                          "points": [{"x": 0, "y": 0,
                                                      "marker": "*",
                                                      "color": "red"}]}},
            {"label": "2 选择", "label_en": "2 Select", "spec": {"xlim": [-1, 1], "ylim": [-1, 1],
                                          "axis": False,
                                          "regions": [{"kind": "polygon",
                                                       "xy": [[-0.3, -0.4],
                                                              [0.5, -0.1],
                                                              [0.1, 0.5]],
                                                       "face": "teal",
                                                       "alpha": 0.24}]}},
        ],
    },
    "graph_count": {
        "groups": [
            {"nodes": [{"x": 0.0, "y": 0.0, "filled": True},
                       {"x": 1.0, "y": 0.0, "filled": True},
                       {"x": 0.5, "y": 0.87, "filled": False}],
             "edges": [[0, 1], [1, 2], [2, 0]],
             "caption": "三角形：2 台设备", "caption_en": "Triangle: 2 devices"},
            {"nodes": [{"x": 0.0, "y": 0.0, "filled": True},
                       {"x": 1.0, "y": 0.0, "filled": False}],
             "edges": [[0, 1]],
             "caption": "一条边：1 台设备", "caption_en": "One edge: 1 device"},
        ],
        "summary": "两类不共用设备，计数可以直接相加", "summary_en": "The two classes do not share devices; counts can be added.",
    },
    "axonometric_sketch": {
        "projection": [0.55, 0.30],
        "xlim": [-1.0, 4.5], "ylim": [-0.5, 3.8],
        "polygons": [{"points": [[0.0, 0.0, 0.0], [3.0, 0.0, 0.0],
                                 [3.0, 2.0, 1.2], [0.0, 2.0, 1.2]],
                      "face": "blue", "alpha": 0.18, "label": "平面", "label_en": "Plane"}],
        "lines": [{"points": [[0.0, 2.0, 1.2], [0.0, 0.0, 0.0]],
                   "color": "slate", "ls": "--", "label": "遮挡边", "label_en": "Hidden edge"}],
        "points": [{"x": 0.0, "y": 0.0, "z": 0.0, "text": "A"},
                   {"x": 3.0, "y": 0.0, "z": 0.0, "text": "B"}],
    },
    "geometry_construction": {
        "xlim": [-6.0, 6.0], "ylim": [-2.0, 7.0], "axis": False,
        "lines": [
            {"x": [-4.0, 4.0, 0.2, -4.0], "y": [0.0, 0.0, 5.0, 0.0],
             "color": "blue", "lw": 1.6, "label": "三角形", "label_en": "Triangle"},
            {"x": [0.2, 0.2], "y": [5.0, 0.0], "color": "orange",
             "lw": 0.9, "ls": "--", "label": "高", "label_en": "Height"},
        ],
        "points": [{"x": -4.0, "y": 0.0, "text": "A"},
                   {"x": 4.0, "y": 0.0, "text": "B"},
                   {"x": 0.2, "y": 5.0, "text": "C"}],
        "angles": [{"center": [-4.0, 0.0], "r": 1.2, "a0": 0.0,
                    "a1": 51.3, "text": "α", "color": "teal"}],
    },
}


def _hash(payload: dict) -> str:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def build_schematic(kind: str, *, template: str, params: dict | None = None,
                    claim_id: str | None = None) -> dict:
    kind = str(kind)
    if kind not in SCHEMATIC_KINDS:
        raise ValueError(f"unsupported schematic kind {kind!r}")
    merged = dict(DEFAULTS[kind])
    merged.update({str(key): value for key, value in (params or {}).items()})
    mark = {"type": "schematic", "kind": kind, "params": merged,
            "template": str(template)}
    payload = {"based_on": template, "family": "mechanism", "bundle": "",
               "mark": mark, "bindings": {"schematic": {"kind": "literal",
                                                        "value": kind}},
               "ops": []}
    return {
        "schema_version": 1,
        "id": f"synth:mechanism:{_hash(payload)}",
        "based_on": template,
        "family": "mechanism",
        "bundle": "",
        "mark": mark,
        "bindings": payload["bindings"],
        "ops": [],
        "layout": ({"width_mm": 160.0, "height_mm": 70.0}
                   if kind in {"radial_fv_pair", "cylinder_radial_pair",
                               "graph_count"}
                   else {"width_mm": 85.0, "height_mm": 62.0}),
        "provenance": {"claim_id": claim_id, "template": template,
                       "template_name": "mechanism schematic",
                       "plan_cost": 0,
                       "plan_reasons": ["schematic:literal-defaults"]},
    }
