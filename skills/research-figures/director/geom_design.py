# -*- coding: utf-8 -*-
"""Design layer for geometry scenes: role colours, label layout, QA.

``scene_compiler`` resolves geometry; this module decides how it looks.  The
split keeps the geometry kernel independent of style and gives templates a
single place to opt into the paper-grade geometry look later.

Roles are semantic, not aesthetic: ``base``/``secondary``/``tertiary`` are the
operands, ``support`` is an intermediate result used by another result,
``result`` is the answer, and ``exclusion`` is a subtracted region.
"""
from __future__ import annotations

import itertools
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from geometry_kernel import (circle_polygon, intersect_objects,
                             point_in_polygon, polygon_area, polygon_centroid,
                             sector_polygon, union_objects)

PROJECT = Path(__file__).resolve().parents[3]
TOKENS_PATH = (PROJECT / "skills" / "research-figures" / "atlas" / "assets"
               / "style.tokens.json")

ROLE_CYCLE = ("base", "secondary", "tertiary")

LEGEND_LOCS = {"best", "upper right", "upper left", "lower left",
               "lower right", "right", "center left", "center right",
               "lower center", "upper center", "center"}

# Half-width type is measured from the national-award plates: the panel is
# 80 mm wide, title glyphs are about 2.8 mm tall, and body labels stay just
# above the 7 pt floor.  These are absolute points on the target canvas.
HALF_FONT_PT = {"title": 8.6, "subtitle": 7.6, "label": 7.9, "point": 7.8,
                "note": 7.5, "dim": 7.2, "tiny": 7.0}
HALF_MAX_MM = 90.0


def _load_tokens() -> tuple[list[str], dict]:
    try:
        data = json.loads(TOKENS_PATH.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        data = {}
    palette = data.get("palette") or {}
    return list(palette.get("series") or []), dict(palette.get("semantic") or {})


def design_tokens(preset: str = "paper",
                  width_mm: float | None = None) -> dict:
    """Return the resolved design tokens for a preset.

    The base colours come from ``style.tokens.json``; geometry-specific roles
    live here because no data figure uses an intersection/answer colour.
    """
    series, semantic = _load_tokens()
    series = series or ["#1D4ED8", "#0F766E", "#6D28D9", "#B45309"]
    roles = {
        "base": series[0],
        "secondary": series[1 % len(series)],
        "tertiary": series[2 % len(series)],
        "result": "#E9C46A",
        "result_edge": "#A9782A",
        "exclusion": semantic.get("highlight", "#D97706"),
        "line": semantic.get("line", "#475569"),
        "ink": semantic.get("ink", "#1F2937"),
        "muted": semantic.get("muted", "#94A3B8"),
        "accent": series[7] if len(series) > 7 else "#BE123C",
        "paper": semantic.get("paper", "#FFFFFF"),
    }
    tokens = {
        "roles": roles,
        "alpha": {"base": 0.08, "result": 0.62, "support": 0.18,
                  "exclusion": 0.0, "band": 0.16},
        # Region outlines carry the construction, so they stay at full strength
        # while the fill is tinted; reference plates read the boundary first.
        "alpha_edge": {"base": 1.0, "secondary": 1.0, "tertiary": 1.0,
                       "result": 1.0, "support": 1.0, "exclusion": 1.0,
                       "outline": 1.0, "band": 1.0},
        "lw": {"base": 1.0, "result": 1.3, "support": 1.0,
               "exclusion": 1.0, "line": 1.0, "tangent": 1.2,
               "ray": 0.7, "dim": 0.8, "note": 0.7},
        "font_pt": {"title": 9.0, "subtitle": 8.0, "label": 8.5,
                    "point": 8.3, "note": 8.0, "dim": 7.6, "tiny": 7.3},
        "grid": None,
        "axis": False,
        "ticks": False,
        "legend": False,
        # Long enough to show several full dash periods; short samples read
        # as dash-dot because the final dash is truncated.
        "legend_handlelength": 2.6,
        "axes_inches": (5.5, 4.5),
        "label_margin": 0.035,
        "collision_pad": 0.012,
        "scale_bar": True,
    }
    if width_mm is not None and float(width_mm) <= HALF_MAX_MM:
        tokens["font_pt"] = {**tokens["font_pt"], **HALF_FONT_PT}
    return tokens


RESULT_WORDS = ("公共", "交集", "覆盖段", "剩余", "并集", "结果", "可用",
                "交叠", "候选")
EXCLUSION_WORDS = ("禁布", "遮挡", "扣除", "障碍", "排除")


def infer_roles(spec: dict) -> None:
    """Assign roles to an already-compiled template spec.

    Templates encode semantic differences through their original fill names
    (blue/teal/orange); preserve that ordering while promoting labelled
    answer regions to ``result``.
    """
    regions = list(spec.get("regions") or [])
    if any(region.get("_role") for region in regions):
        return
    distinct = []
    for region in regions:
        face = str(region.get("face") or "").lower()
        if face not in {"", "none"} and face not in distinct:
            distinct.append(face)
    mapping = {face: ROLE_CYCLE[index % len(ROLE_CYCLE)]
               for index, face in enumerate(distinct)}
    for region in regions:
        label = str(region.get("label") or "")
        face = str(region.get("face") or "").lower()
        if any(word in label for word in EXCLUSION_WORDS):
            role = "exclusion"
        elif any(word in label for word in RESULT_WORDS):
            role = "result"
        elif face in {"", "none"}:
            role = "outline"
        else:
            role = mapping.get(face, "base")
        region["_role"] = role


def _region_object(region: dict) -> dict | None:
    kind = str(region.get("kind") or "").lower()
    if kind == "circle":
        return {"type": "circle", "center": region["center"],
                "r": float(region["r"])}
    if kind in {"polygon", "hull"}:
        return {"type": "polygon",
                "points": region.get("xy") or region.get("points") or []}
    if kind == "sector":
        return {"type": "sector", "center": region["center"],
                "r": float(region["r"]),
                "theta1": float(region.get("theta1", 0.0)),
                "theta2": float(region.get("theta2", 360.0))}
    return None


def resolve_region_relations(spec: dict) -> dict:
    """Resolve ``intersection``/``union`` template regions to polygon vertices.

    Templates historically drew the common region as a hand-authored polygon;
    this lets a spec name the operands instead, using the same kernel as scenes.
    """
    regions = list(spec.get("regions") or [])
    objects = {}
    for region in regions:
        ident = region.get("id")
        obj = _region_object(region)
        if ident and obj:
            objects[str(ident)] = obj
    extras = []
    for region in regions:
        kind = str(region.get("kind") or "").lower()
        if kind not in {"intersection", "union"}:
            continue
        refs = [str(ref) for ref in region.get("of") or []]
        if not refs:
            continue
        loops = ([intersect_objects(refs, objects)]
                 if kind == "intersection" else union_objects(refs, objects))
        loops = [loop for loop in loops if len(loop) >= 3]
        loops.sort(key=lambda loop: polygon_area(loop), reverse=True)
        if not loops:
            region["kind"] = "polygon"
            region["xy"] = []
            region.pop("of", None)
            continue
        region["kind"] = "polygon"
        region["xy"] = [[float(x), float(y)] for x, y in loops[0]]
        region.pop("of", None)
        for loop in loops[1:]:
            extra = dict(region)
            extra["xy"] = [[float(x), float(y)] for x, y in loop]
            extra.pop("label", None)
            extras.append(extra)
    if extras:
        spec.setdefault("regions", []).extend(extras)
    return spec


STEP_REGION = {
    "blue": ("#1D4ED8", 0.18),
    "teal": ("#0F766E", 0.20),
    "orange": ("#D97706", 0.28),
    "red": ("#BE123C", 0.22),
    "green": ("#15803D", 0.20),
}
STEP_LINE = {
    "blue": "#1D4ED8", "slate": "#475569", "red": "#BE123C",
    "teal": "#0F766E", "orange": "#D97706", "ink": "#1F2937",
}
STEP_POINT = {
    "red": "#BE123C", "blue": "#1D4ED8", "ink": "#1F2937",
    "teal": "#0F766E", "orange": "#D97706",
}


def step_style(spec: dict) -> dict:
    """Style a small process-step panel.

    The paper preset is deliberately faint; in a 2×3 step figure that turns
    the fills grey and loses the per-step colour semantics.  Steps keep
    stronger fills and a fixed face-name → colour map, so step 1 blue and
    step 5 blue mean the same thing.
    """
    resolve_region_relations(spec)
    ink = "#1F2937"
    for region in spec.get("regions") or []:
        face = str(region.get("face") or "").lower()
        if face in {"", "none"}:
            region["face"] = "none"
            region["edge"] = STEP_LINE.get(str(region.get("edge") or "").lower(),
                                           "#475569")
            region["alpha"] = 1.0
        else:
            color, alpha = STEP_REGION.get(face, (face, 0.20))
            region["face"] = color
            region["edge"] = color
            region["alpha"] = alpha
        region["label_color"] = ink
        region["label_bbox"] = False
        if region.get("label"):
            region["label_size"] = float(region.get("label_size") or 8.2)
    for line in spec.get("lines") or []:
        color = STEP_LINE.get(str(line.get("color") or "").lower())
        if color:
            line["color"] = color
        line["lw"] = max(float(line.get("lw", 1.0)), 1.2)
    xlim = spec.get("xlim")
    ylim = spec.get("ylim")
    span = 2.0
    if xlim and ylim:
        span = max(abs(float(xlim[1]) - float(xlim[0])),
                   abs(float(ylim[1]) - float(ylim[0])), 1.0)
    for point in spec.get("points") or []:
        color = STEP_POINT.get(str(point.get("color") or "").lower())
        if color:
            point["color"] = color
        if point.get("text"):
            point["text_color"] = ink
            point["fontsize"] = float(point.get("fontsize") or 8.2)
            if "dx" not in point and "dy" not in point:
                point["dx"] = 0.06 * span
                point["dy"] = 0.06 * span
                point["ha"] = "left"
                point["va"] = "bottom"
    for text in spec.get("texts") or []:
        text["color"] = ink
        text["bbox"] = False
        text["fontsize"] = float(text.get("fontsize") or 8.0)
    spec["axis"] = False
    spec["ticks"] = False
    spec["grid"] = None
    spec["legend"] = False
    spec["scale_bar"] = False
    spec["design"] = "step"
    return spec


def style_spec(spec: dict, *, preset: str = "paper",
               scene: dict | None = None,
               width_mm: float | None = None) -> dict:
    """Apply the design layer to a template-authored geom spec."""
    for region in spec.get("regions") or []:
        if isinstance(region, dict):
            for key in ("xy", "points"):
                if isinstance(region.get(key), np.ndarray):
                    region[key] = region[key].tolist()
    resolve_region_relations(spec)
    infer_roles(spec)
    apply_design(spec, preset=preset, scene=scene, template=True,
                 width_mm=width_mm)
    layout_spec(spec, preset=preset,
                scene=scene if scene is not None else {"label_layout": "auto"},
                width_mm=width_mm)
    return spec


def assign_roles(objects: list[dict]) -> dict[str, str]:
    """Assign a semantic role to every scene object id."""
    ids = [str(obj.get("id")) for obj in objects if obj.get("id")]
    result_ids = set()
    cutters = set()
    for obj in objects:
        kind = str(obj.get("type") or "").lower()
        ident = str(obj.get("id"))
        if kind in {"intersection", "union", "difference"}:
            result_ids.add(ident)
            refs = [str(ref) for ref in obj.get("of") or []]
            if kind == "difference" and len(refs) > 1:
                cutters.update(refs[1:])
    consumed = set()
    for obj in objects:
        kind = str(obj.get("type") or "").lower()
        if kind in {"intersection", "union", "difference"}:
            for ref in obj.get("of") or []:
                if str(ref) in result_ids:
                    consumed.add(str(ref))
    roles = {}
    base_index = 0
    for ident in ids:
        if ident in result_ids:
            roles[ident] = "support" if ident in consumed else "result"
        elif ident in cutters:
            roles[ident] = "exclusion"
        else:
            roles[ident] = ROLE_CYCLE[base_index % len(ROLE_CYCLE)]
            base_index += 1
    return roles


# Apply styles


def _style_region(region: dict, tokens: dict, preserve: bool) -> None:
    roles = tokens["roles"]
    role = str(region.get("_role") or "base")
    face_was_none = str(region.get("face") or "").strip().lower() in {"", "none"}
    if role == "result":
        fill = roles["result"]
        edge = roles["result_edge"]
        alpha = tokens["alpha"]["result"]
        lw = tokens["lw"]["result"]
    elif role == "support":
        # An intermediate result is an outline, not a second fill: filling it
        # in the same hue as the answer makes K and K-minus-E indistinguishable.
        fill = "none"
        edge = roles["result_edge"]
        alpha = 1.0
        lw = tokens["lw"]["support"]
        region["ls"] = "--"
    elif role == "exclusion":
        fill = "none"
        edge = roles["exclusion"]
        alpha = 1.0
        lw = tokens["lw"]["exclusion"]
        region["ls"] = "--"
    elif role == "outline":
        fill = "none"
        edge = roles["base"]
        alpha = 1.0
        lw = tokens["lw"]["base"]
    else:
        fill = roles.get(role, roles["base"])
        edge = fill
        alpha = tokens["alpha"]["base"]
        lw = tokens["lw"]["base"]
    if face_was_none:
        fill = "none"
        alpha = 1.0
        # Outline-only regions should not inherit the faint fill alpha; the
        # reference figures keep their circles at full edge opacity.
        region["alpha"] = 1.0
    if not preserve:
        region["face"] = fill
        region["edge"] = edge
        region["alpha"] = alpha
        region["edge_alpha"] = tokens["alpha_edge"].get(
            role, 1.0 if fill == "none" else alpha)
        region["lw"] = lw
    if region.get("label"):
        region["label_size"] = float(region.get("label_size")
                                     or tokens["font_pt"]["label"])
        region["label_color"] = roles["ink"]
        region["label_bbox"] = False
        region["zorder"] = max(float(region.get("zorder", 1)), 2)


def apply_design(spec: dict, *, preset: str = "paper",
                 scene: dict | None = None, template: bool = False,
                 width_mm: float | None = None) -> dict:
    """Apply role colours, line weights and canvas policy to a geom spec."""
    scene = scene or {}
    design = scene.get("design") or {}
    tokens = design_tokens(preset, width_mm=width_mm)
    roles = {**tokens["roles"], **(design.get("roles") or {})}
    tokens = dict(tokens)
    tokens["roles"] = roles
    preserve = bool(design.get("preserve_colors"))
    local = dict(tokens)
    local["alpha"] = {**tokens["alpha"], **(design.get("alpha") or {})}
    local["alpha_edge"] = {**tokens["alpha_edge"],
                           **(design.get("alpha_edge") or {})}
    local["lw"] = {**tokens["lw"], **(design.get("lw") or {})}

    for region in spec.get("regions") or []:
        _style_region(region, local, preserve)

    for line in spec.get("lines") or []:
        role = str(line.get("_role") or "line")
        if role == "tangent":
            color = roles["result_edge"]
            lw = tokens["lw"]["tangent"]
        elif role == "helper":
            color = roles["muted"]
            lw = 0.8
        else:
            color = roles["line"]
            lw = tokens["lw"]["line"]
        if not preserve:
            line["color"] = color
            line["lw"] = lw

    for ray in spec.get("rays") or []:
        if not preserve:
            ray["color"] = roles["line"]
            ray["lw"] = tokens["lw"]["ray"]

    for arc in spec.get("arcs") or []:
        if not preserve:
            arc["color"] = roles["line"]
            arc["lw"] = tokens["lw"]["line"]

    for point in spec.get("points") or []:
        role = str(point.get("_role") or "point")
        if role in {"accent", "intersection_point"}:
            color = roles["accent"]
        elif role == "tangent_point":
            color = roles["result_edge"]
        else:
            color = roles["ink"]
        if not preserve:
            point["color"] = color
        if point.get("text"):
            point["fontsize"] = float(point.get("fontsize")
                                      or tokens["font_pt"]["point"])
            point["text_color"] = roles["ink"]

    for angle in spec.get("angles") or []:
        if not preserve:
            angle["color"] = roles["muted"]
            angle["lw"] = 0.8

    for dim in spec.get("dims") or []:
        if not preserve:
            dim["color"] = roles["line"]
            dim["lw"] = tokens["lw"]["dim"]
            dim["fontsize"] = float(dim.get("fontsize")
                                    or tokens["font_pt"]["dim"])

    for text in spec.get("texts") or []:
        if not preserve:
            text["color"] = roles["ink"]
            text["bbox"] = bool(design.get("note_bbox", False))
        text["fontsize"] = float(text.get("fontsize") or tokens["font_pt"]["note"])

    for arrow in spec.get("arrows") or []:
        if not preserve:
            arrow["color"] = roles["result_edge"]

    axes = bool(design.get("axes", tokens["axis"]))
    unit = str(design.get("unit") or scene.get("unit") or "").strip()
    if not unit:
        for value in (spec.get("xlabel"), spec.get("ylabel")):
            if value and "/" in str(value):
                unit = str(value).rsplit("/", 1)[-1].strip()
                break
    spec["axis"] = axes
    spec["ticks"] = bool(design.get("ticks", axes))
    spec["frame"] = bool(design.get("frame", False)) if axes else False
    spec["grid"] = design.get("grid", tokens["grid"]) if axes else None
    spec["_grid_explicit"] = "grid" in design
    if not axes:
        spec["xlabel"] = None
        spec["ylabel"] = None
        spec["scale_bar"] = bool(design.get("scale_bar",
                                              tokens["scale_bar"]))
        spec["_unit"] = unit
    else:
        spec["scale_bar"] = False
    if "legend" in design:
        legend = bool(design["legend"])
    elif template:
        # Templates identify construction lines through the legend; dropping it
        # without an inline replacement loses information.
        legend = any(line.get("label") for line in spec.get("lines") or [])
        if legend:
            spec["_legend_has_lines"] = True
    else:
        legend = bool(tokens["legend"])
    spec["legend"] = legend
    # Direct labels should not silently duplicate into the legend; scenes with
    # many in-plot labels opt into explicit legend entries only.
    spec["legend_explicit"] = bool(design.get("legend_explicit", False))
    spec["legend_handlelength"] = float(
        design.get("legend_handlelength", tokens["legend_handlelength"]))
    spec["_palette_mode"] = str(design.get("palette_mode") or "")
    spec["_text_metrics"] = str(design.get("text_metrics") or "")
    if spec.get("title"):
        spec["title_size"] = float(design.get("title_size")
                                   or tokens["font_pt"]["title"])
    if spec.get("subtitle"):
        spec["subtitle_size"] = float(design.get("subtitle_size")
                                      or tokens["font_pt"]["subtitle"])
    spec["design"] = preset
    spec["_design_axes"] = axes
    return spec


# Label geometry helpers


def _region_polygon(region: dict) -> list[tuple[float, float]]:
    kind = str(region.get("kind") or "").lower()
    if kind == "circle":
        return circle_polygon(region["center"], float(region["r"]))
    if kind in {"polygon", "hull"}:
        return [(float(x), float(y))
                for x, y in (region.get("points") or region.get("xy") or [])]
    if kind == "sector":
        return sector_polygon(region["center"], float(region["r"]),
                              float(region.get("theta1", 0.0)),
                              float(region.get("theta2", 360.0)))
    if kind == "annulus":
        return sector_polygon(region["center"], float(region["r_outer"]),
                              float(region.get("theta1", 0.0)),
                              float(region.get("theta2", 360.0)))
    return []


def _annulus_clearance(point, region: dict) -> float:
    cx, cy = float(region["center"][0]), float(region["center"][1])
    dx, dy = float(point[0]) - cx, float(point[1]) - cy
    distance = math.hypot(dx, dy)
    r_inner = float(region.get("r_inner", 0.0))
    r_outer = float(region["r_outer"])
    radial = min(distance - r_inner, r_outer - distance)
    if radial < 0.0:
        return radial
    theta1 = float(region.get("theta1", 0.0))
    theta2 = float(region.get("theta2", 360.0))
    span = theta2 - theta1
    if span >= 360.0:
        return radial
    angle = math.degrees(math.atan2(dy, dx))
    while angle < theta1:
        angle += 360.0
    if angle <= theta2:
        angular = min(angle - theta1, theta2 - angle)
    else:
        angular = -min(angle - theta2, theta1 + 360.0 - angle)
    if angular < 0.0:
        return angular
    return min(radial, math.radians(angular) * max(distance, 1e-6))


def _clearance(point, region: dict) -> float:
    if str(region.get("kind") or "").lower() == "annulus":
        return _annulus_clearance(point, region)
    return _boundary_distance(point, _region_polygon(region))


def _spans(spec: dict) -> tuple[float, float]:
    xlim = spec.get("xlim")
    ylim = spec.get("ylim")
    if xlim and ylim:
        return (abs(float(xlim[1]) - float(xlim[0])),
                abs(float(ylim[1]) - float(ylim[0])))
    xs, ys = [], []
    for region in spec.get("regions") or []:
        poly = _region_polygon(region)
        xs.extend(p[0] for p in poly)
        ys.extend(p[1] for p in poly)
    for point in spec.get("points") or []:
        xs.append(float(point["x"]))
        ys.append(float(point["y"]))
    for arc in spec.get("arcs") or []:
        center = arc.get("center") or (0.0, 0.0)
        radius = float(arc.get("r", 0.0))
        xs.extend([float(center[0]) - radius, float(center[0]) + radius])
        ys.extend([float(center[1]) - radius, float(center[1]) + radius])
    for text in spec.get("texts") or []:
        if str(text.get("coords") or "data").lower() == "axes":
            continue
        xs.append(float(text["x"]))
        ys.append(float(text["y"]))
    if not xs or not ys:
        return (1.0, 1.0)
    return (max(max(xs) - min(xs), 1.0), max(max(ys) - min(ys), 1.0))


def _text_units(text: str) -> float:
    """Approximate advance width in em: CJK is one em, Latin about 0.58."""
    value = str(text)
    # Count the visible symbols of a mathtext segment, not its TeX source;
    # otherwise '$\mathcal{K}_c$' is measured as a 16-character label.
    value = re.sub(r"\$[^$]*\$", "MM", value)
    return sum(1.0 if ord(char) >= 0x2E80 else 0.58
               for char in value) or 1.0


def _text_units_path(text: str, font_pt: float) -> float:
    """Measured advance width in em, using matplotlib's text path."""
    try:
        from matplotlib.font_manager import FontProperties
        from matplotlib.textpath import TextPath
        path = TextPath((0, 0), str(text), size=float(font_pt),
                        prop=FontProperties())
        return max(0.05, path.get_extents().width / float(font_pt))
    except Exception:                       # noqa: BLE001 — font/mathtext edge
        return _text_units(text)


def _text_size(text: str, font_pt: float, spec: dict,
               tokens: dict) -> tuple[float, float]:
    xspan, yspan = _spans(spec)
    axes_w, axes_h = tokens["axes_inches"]
    units = (_text_units_path(text, font_pt)
             if spec.get("_text_metrics") == "path" else _text_units(text))
    width = (units * font_pt / 72.0
             * xspan / max(axes_w, 0.1))
    height = font_pt / 72.0 * yspan / max(axes_h, 0.1)
    return max(width, 0.02), max(height, 0.02)


def _label_box(x: float, y: float, text: str, font_pt: float, spec: dict,
               tokens: dict) -> tuple[float, float, float, float]:
    width, height = _text_size(text, font_pt, spec, tokens)
    return (x - width / 2.0, y - height / 2.0,
            x + width / 2.0, y + height / 2.0)


def _overlap(a, b, pad: float = 0.0) -> bool:
    return not (a[2] + pad < b[0] or b[2] + pad < a[0]
                or a[3] + pad < b[1] or b[3] + pad < a[1])


def _segment_distance(point, start, end) -> float:
    px, py = float(point[0]), float(point[1])
    ax, ay = float(start[0]), float(start[1])
    bx, by = float(end[0]), float(end[1])
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq <= 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _line_segments(spec: dict) -> list[tuple[tuple[float, float],
                                             tuple[float, float]]]:
    segments = []
    for line in spec.get("lines") or []:
        xs = list(line.get("x") or [])
        ys = list(line.get("y") or [])
        for index in range(min(len(xs), len(ys)) - 1):
            segments.append(((float(xs[index]), float(ys[index])),
                             (float(xs[index + 1]), float(ys[index + 1]))))
    for ray in spec.get("rays") or []:
        origin = ray.get("origin") or (0.0, 0.0)
        angle = math.radians(float(ray.get("angle", 0.0)))
        length = float(ray.get("length", 0.0))
        segments.append(((float(origin[0]), float(origin[1])),
                         (float(origin[0]) + length * math.cos(angle),
                          float(origin[1]) + length * math.sin(angle))))
    for dim in spec.get("dims") or []:
        if dim.get("p0") and dim.get("p1"):
            segments.append((tuple(dim["p0"]), tuple(dim["p1"])))
    return segments


def _boundary_distance(point, polygon) -> float:
    if len(polygon) < 2:
        return 0.0
    px, py = float(point[0]), float(point[1])
    best = float("inf")
    for index, start in enumerate(polygon):
        end = polygon[(index + 1) % len(polygon)]
        ax, ay = float(start[0]), float(start[1])
        bx, by = float(end[0]), float(end[1])
        dx, dy = bx - ax, by - ay
        length_sq = dx * dx + dy * dy
        if length_sq <= 1e-12:
            distance = math.hypot(px - ax, py - ay)
        else:
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
            distance = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
        best = min(best, distance)
    return best


def _box_corners(box) -> list[tuple[float, float]]:
    x0, y0, x1, y1 = box
    inset_x = 0.08 * (x1 - x0)
    inset_y = 0.08 * (y1 - y0)
    return [(x0 + inset_x, y0 + inset_y), (x1 - inset_x, y0 + inset_y),
            (x0 + inset_x, y1 - inset_y), (x1 - inset_x, y1 - inset_y)]


def _expand_box(box, pad: float):
    return (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)


def _box_inside(box, region: dict) -> bool:
    """True when the whole label box sits inside the region.

    A centre-only check lets a wide label hang over the narrow tip of a lens or
    sector.  The four inset corners are a cheap conservative approximation.
    """
    return all(_inside(corner, region) for corner in _box_corners(box))


def _box_hits_result(box, region: dict, all_regions, span: float) -> bool:
    role = str(region.get("_role") or "base")
    if role not in {"base", "secondary", "tertiary", "outline", "support"}:
        return False
    expanded = _expand_box(box, 0.02 * span)
    return any(
        _inside(corner, other)
        for corner in _box_corners(expanded)
        for other in all_regions
        if other is not region
        and str(other.get("_role") or "") in {"result", "support"})


def _inside(point, region: dict, margin: float = 0.0) -> bool:
    kind = str(region.get("kind") or "").lower()
    if kind == "circle":
        distance = math.hypot(float(point[0]) - float(region["center"][0]),
                              float(point[1]) - float(region["center"][1]))
        return distance <= float(region["r"]) - margin
    if kind == "annulus":
        return _annulus_clearance(point, region) >= margin
    polygon = _region_polygon(region)
    if len(polygon) < 3:
        return False
    if not point_in_polygon(point, polygon):
        return False
    for hole in region.get("holes") or []:
        if point_in_polygon(point, hole):
            return False
        if margin > 0.0 and _boundary_distance(point, hole) < margin:
            return False
    return _boundary_distance(point, polygon) >= margin


def _region_anchor(region: dict):
    if str(region.get("kind") or "").lower() == "annulus":
        center = (float(region["center"][0]), float(region["center"][1]))
        radius = 0.5 * (float(region.get("r_inner", 0.0))
                        + float(region["r_outer"]))
        angle = math.radians((float(region.get("theta1", 0.0))
                              + float(region.get("theta2", 360.0))) / 2.0)
        return (center[0] + radius * math.cos(angle),
                center[1] + radius * math.sin(angle))
    polygon = _region_polygon(region)
    if polygon and _inside(polygon_centroid(polygon), region):
        return polygon_centroid(polygon)
    if polygon:
        for point in polygon:
            if _inside(point, region):
                return point
    return polygon_centroid(polygon) if polygon else (0.0, 0.0)


def _candidates(region: dict, spec: dict, half_w: float, half_h: float,
                tokens: dict) -> list[tuple[float, float]]:
    kind = str(region.get("kind") or "").lower()
    margin = math.hypot(half_w, half_h) * 0.8
    points = []
    if kind == "circle":
        center = (float(region["center"][0]), float(region["center"][1]))
        radius = float(region["r"])
        points.append(center)
        fractions = [0.35, 0.55, 0.72]
        if str(region.get("_role") or "") == "outline":
            fractions += [0.86, 0.93]
        for fraction in fractions:
            for step in range(16):
                angle = math.radians(step * 22.5)
                points.append((center[0] + fraction * radius * math.cos(angle),
                               center[1] + fraction * radius * math.sin(angle)))
    elif kind == "annulus":
        center = (float(region["center"][0]), float(region["center"][1]))
        r_inner = float(region.get("r_inner", 0.0))
        r_outer = float(region["r_outer"])
        theta1 = float(region.get("theta1", 0.0))
        theta2 = float(region.get("theta2", 360.0))
        for fraction in (0.5, 0.3, 0.7):
            radius = r_inner + (r_outer - r_inner) * fraction
            for step in range(17):
                angle = math.radians(theta1 + (theta2 - theta1) * step / 16.0)
                points.append((center[0] + radius * math.cos(angle),
                               center[1] + radius * math.sin(angle)))
    else:
        polygon = _region_polygon(region)
        if not polygon:
            return []
        xs = [p[0] for p in polygon]
        ys = [p[1] for p in polygon]
        centroid = polygon_centroid(polygon)
        points.append(centroid)
        steps = 31
        for ix in range(steps):
            x = min(xs) + (max(xs) - min(xs)) * (ix + 0.5) / steps
            for iy in range(steps):
                y = min(ys) + (max(ys) - min(ys)) * (iy + 0.5) / steps
                points.append((x, y))
    filtered = [point for point in points if _inside(point, region, margin)]
    if not filtered:
        filtered = [point for point in points if _inside(point, region)]
    polygon = _region_polygon(region)
    centroid = polygon_centroid(polygon) if polygon else (0.0, 0.0)

    def score(point):
        return (_clearance(point, region)
                - 0.08 * math.hypot(point[0] - centroid[0],
                                    point[1] - centroid[1]))

    filtered.sort(key=score, reverse=True)
    if len(filtered) > 480:
        step = len(filtered) / 480.0
        filtered = [filtered[int(index * step)] for index in range(480)]
    return filtered


# Layout


def _boundary_anchor(region: dict, point):
    """The point on a region's outline closest to a label position."""
    polygon = _region_polygon(region)
    if not polygon:
        return _region_anchor(region)
    if str(region.get("kind") or "").lower() == "circle":
        center = (float(region["center"][0]), float(region["center"][1]))
        dx, dy = float(point[0]) - center[0], float(point[1]) - center[1]
        length = math.hypot(dx, dy) or 1.0
        # Sit a hair inside the outline: an anchor exactly on the circle can
        # land at r+1e-16 and fail the containment audit.
        radius = float(region["r"]) * (1.0 - 1e-6)
        return (center[0] + radius * dx / length,
                center[1] + radius * dy / length)
    return min(polygon, key=lambda vertex: math.hypot(
        float(vertex[0]) - float(point[0]),
        float(vertex[1]) - float(point[1])))


def _canvas_limits(spec: dict):
    xlim, ylim = spec.get("xlim"), spec.get("ylim")
    if xlim and ylim:
        return (float(min(xlim)), float(max(xlim)),
                float(min(ylim)), float(max(ylim)))
    xs, ys = [], []
    for region in spec.get("regions") or []:
        for x, y in _region_polygon(region):
            xs.append(float(x))
            ys.append(float(y))
    if not xs or not ys:
        return None
    margin_x = 0.18 * max(max(xs) - min(xs), 1.0)
    margin_y = 0.18 * max(max(ys) - min(ys), 1.0)
    return (min(xs) - margin_x, max(xs) + margin_x,
            min(ys) - margin_y, max(ys) + margin_y)


def _leader_position(region: dict, label: str, font: float,
                     half_w: float, half_h: float,
                     occupied, spec: dict, all_regions, tokens: dict):
    """Place a label outside a region and return its leader anchor."""
    anchor = _region_anchor(region)
    polygon = _region_polygon(region)
    if len(polygon) < 3:
        return None
    xs = [point[0] for point in polygon]
    ys = [point[1] for point in polygon]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    distance = 0.5 * span + math.hypot(half_w, half_h) + 0.04 * max(_spans(spec))
    limits = _canvas_limits(spec)
    best = None
    for step in range(24):
        angle = math.radians(step * 15.0)
        point = (anchor[0] + distance * math.cos(angle),
                 anchor[1] + distance * math.sin(angle))
        if limits:
            x0, x1, y0, y1 = limits
            margin = 0.04 * max(x1 - x0, y1 - y0)
            if not (x0 + margin < point[0] < x1 - margin
                    and y0 + margin < point[1] < y1 - margin):
                continue
        if _inside(point, region):
            continue
        box = _label_box(point[0], point[1], label, font, spec, tokens)
        collisions = sum(1 for _, other in occupied
                         if _overlap(box, other, tokens["collision_pad"]))
        cover = 0.0
        for other in all_regions:
            if other is region:
                continue
            other_role = str(other.get("_role") or "")
            if _inside(point, other):
                if other_role in {"result", "support"}:
                    cover += 2.0
                elif other_role == "exclusion":
                    cover += 4.0
                else:
                    cover += 0.6
        score = -100.0 * collisions - 4.0 * cover - 0.02 * math.hypot(
            point[0] - anchor[0], point[1] - anchor[1])
        if best is None or score > best[0]:
            best = (score, point, box)
    if best is None:
        return None
    _, point, box = best
    return point, box, _boundary_anchor(region, point)


def _dim_anchor(dim: dict, fraction: float, offset_pt: float,
                spec: dict, tokens: dict):
    p0 = (float(dim["p0"][0]), float(dim["p0"][1]))
    p1 = (float(dim["p1"][0]), float(dim["p1"][1]))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    xspan, yspan = _spans(spec)
    _, axes_h = tokens["axes_inches"]
    offset = offset_pt / 72.0 * yspan / max(axes_h, 0.1)
    nx, ny = (0.0, 0.0) if length <= 1e-12 else (-dy / length, dx / length)
    return (p0[0] + fraction * dx + nx * offset,
            p0[1] + fraction * dy + ny * offset)


def _place_regions_global(regions, occupied, all_regions, spec, tokens,
                          span, pad) -> bool:
    """Exhaustive label placement over a bounded candidate set.

    Only small figures (up to four auto labels) use it; larger ones fall back
    to the greedy pass.  Returns True when it placed every auto label.
    """
    if not 1 <= len(regions) <= 4:
        return False
    fixed = list(occupied)
    pools = []
    for region in regions:
        role = str(region.get("_role") or "base")
        if role in {"outline", "support"}:
            return False
        label = str(region["label"])
        font = float(region.get("label_size") or tokens["font_pt"]["label"])
        half_w, half_h = _text_size(label, font, spec, tokens)
        half_w /= 2.0
        half_h /= 2.0
        current = region.get("label_pos")
        if current and not region.get("_auto_label"):
            fixed.append((label, _label_box(
                float(current[0]), float(current[1]), label, font, spec,
                tokens)))
            continue
        candidates = []
        for point in _candidates(region, spec, half_w, half_h, tokens):
            box = _label_box(point[0], point[1], label, font, spec, tokens)
            if not _box_inside(box, region):
                continue
            if _box_hits_result(box, region, all_regions, span):
                continue
            candidates.append((point, box))
            if len(candidates) >= 12:
                break
        if not candidates:
            return False
        pools.append((region, label, candidates))
    if not pools:
        return False
    best = None
    ranges = [range(len(pool[2])) for pool in pools]
    for combo in itertools.product(*ranges):
        boxes = [pools[index][2][choice][1]
                 for index, choice in enumerate(combo)]
        cost = 0.0
        for index, box in enumerate(boxes):
            cost += 100.0 * sum(
                1 for _, other in fixed if _overlap(box, other, pad))
            cost += 100.0 * sum(
                1 for other in boxes[:index] if _overlap(box, other, pad))
            cost += 0.02 * combo[index]
        if best is None or cost < best[0]:
            best = (cost, combo)
    for (region, label, candidates), choice in zip(pools, best[1]):
        point, box = candidates[choice]
        region["label_pos"] = [float(point[0]), float(point[1])]
        region["_auto_label"] = True
        occupied.append((label, box))
    return True


def layout_spec(spec: dict, *, preset: str = "paper",
                scene: dict | None = None,
                width_mm: float | None = None) -> dict:
    """Place region labels and dimension labels without collisions."""
    scene = scene or {}
    if str(scene.get("label_layout", "auto")).lower() == "manual":
        return spec
    tokens = design_tokens(preset, width_mm=width_mm)
    axes_inches = (scene.get("design") or {}).get("axes_inches")
    if axes_inches:
        tokens["axes_inches"] = tuple(float(value) for value in axes_inches)
    pad = tokens["collision_pad"]
    occupied: list[tuple[str, tuple[float, float, float, float]]] = []

    for text in spec.get("texts") or []:
        if str(text.get("coords") or "data").lower() == "axes":
            continue
        if not text.get("text"):
            continue
        box = _label_box(float(text["x"]), float(text["y"]), str(text["text"]),
                         float(text.get("fontsize") or tokens["font_pt"]["note"]),
                         spec, tokens)
        occupied.append((str(text["text"]), box))

    for point in spec.get("points") or []:
        px = float(point["x"]) + float(point.get("dx", 0.0))
        py = float(point["y"]) + float(point.get("dy", 0.0))
        value = point.get("text")
        if value:
            box = _label_box(px, py, str(value),
                             float(point.get("fontsize")
                                   or tokens["font_pt"]["point"]),
                             spec, tokens)
            occupied.append((str(value), box))
        else:
            radius = 0.02 * max(_spans(spec))
            occupied.append(("", (px - radius, py - radius,
                                  px + radius, py + radius)))

    for angle in spec.get("angles") or []:
        value = angle.get("text")
        if not value:
            continue
        center = angle.get("center") or (0.0, 0.0)
        radius = float(angle.get("r", 1.0)) * 1.22
        mid = math.radians((float(angle.get("a0", 0.0))
                            + float(angle.get("a1", 90.0))) / 2.0)
        x = float(center[0]) + radius * math.cos(mid)
        y = float(center[1]) + radius * math.sin(mid)
        occupied.append((str(value), _label_box(
            x, y, str(value),
            float(angle.get("fontsize") or tokens["font_pt"]["tiny"]),
            spec, tokens)))

    for ray in spec.get("rays") or []:
        value = ray.get("label")
        if not value:
            continue
        origin = ray.get("origin") or (0.0, 0.0)
        angle = math.radians(float(ray.get("angle", 0.0)))
        length = float(ray.get("length", 0.0)) * float(ray.get("label_at", 0.62))
        x = float(origin[0]) + length * math.cos(angle)
        y = float(origin[1]) + length * math.sin(angle)
        occupied.append((str(value), _label_box(
            x, y, str(value),
            float(ray.get("fontsize") or tokens["font_pt"]["tiny"]),
            spec, tokens)))

    all_regions = list(spec.get("regions") or [])
    span = max(_spans(spec))
    segments = _line_segments(spec)
    regions = [region for region in all_regions if region.get("label")]
    # Small regions first: a label inside a small exclusion circle must be
    # placed before a big container chooses the same spot.
    regions.sort(key=_polygon_area)
    if (str((scene or {}).get("label_layout", "auto")).lower() == "global"
            and _place_regions_global(regions, occupied, all_regions,
                                      spec, tokens, span, pad)):
        regions = []
    for region in regions:
        label = str(region["label"])
        font = float(region.get("label_size") or tokens["font_pt"]["label"])
        half_w, half_h = _text_size(label, font, spec, tokens)
        half_w /= 2.0
        half_h /= 2.0
        current = region.get("label_pos")
        if current and not region.get("_auto_label"):
            box = _label_box(float(current[0]), float(current[1]), label,
                             font, spec, tokens)
            collides = any(_overlap(box, other, pad)
                           for _, other in occupied)
            if (_box_inside(box, region) and not collides
                    and not _box_hits_result(box, region, all_regions, span)):
                occupied.append((label, box))
                continue
        best = None
        role = str(region.get("_role") or "base")
        if role == "support":
            leader = _leader_position(region, label, font, half_w, half_h,
                                      occupied, spec, all_regions, tokens)
            if leader:
                point, box, anchor = leader
                region["label_pos"] = [float(point[0]), float(point[1])]
                region["label_leader"] = True
                region["label_anchor"] = [float(anchor[0]), float(anchor[1])]
                region["_auto_label"] = True
                occupied.append((label, box))
                continue
        duplicates = [
            (float(point["x"]), float(point["y"]))
            for point in spec.get("points") or []
            if point.get("text") and (
                str(point["text"]) in label or label in str(point["text"]))
        ]
        for point in _candidates(region, spec, half_w, half_h, tokens):
            box = _label_box(point[0], point[1], label, font, spec, tokens)
            if not _box_inside(box, region):
                continue
            if _box_hits_result(box, region, all_regions, span):
                # A base label belongs on the part of the operand that is not
                # already the answer; otherwise it reads as an answer label.
                continue
            collisions = sum(1 for _, other in occupied
                             if _overlap(box, other, pad))
            # A base label must not sit on top of the answer; an answer label
            # must not sit on top of another answer.  Without this, a large
            # base circle wins on boundary distance and parks its label in the
            # middle of the intersection.
            cover = 0.0
            for other in all_regions:
                if other is region:
                    continue
                other_role = str(other.get("_role") or "")
                if _inside(point, other):
                    if other_role == "exclusion":
                        cover += 4.0
                    elif other_role in {"result", "support"}:
                        cover += 2.0
                    else:
                        cover += 0.6
                elif other_role == "exclusion":
                    clearance = _boundary_distance(
                        point, _region_polygon(other))
                    cover += max(0.0, 0.06 * span - clearance) * 2.0
            boundary = _clearance(point, region)
            if role in {"outline", "support"} or duplicates:
                # A construction circle is identified at its arc, not at the
                # centre where the construction lines live.  The same applies
                # when the region label duplicates a point label at the centre.
                boundary = -boundary
            line_gap = min((_segment_distance(point, start, end)
                            for start, end in segments), default=1e9)
            line_cost = max(0.0, 0.035 * span - line_gap)
            duplicate_cost = sum(
                max(0.0, 0.12 * span - math.hypot(point[0] - dx,
                                                  point[1] - dy))
                for dx, dy in duplicates)
            score = (-100.0 * collisions - 4.0 * cover + boundary
                     - 3.0 * line_cost - 6.0 * duplicate_cost
                     - 0.02 * math.hypot(point[0] - _region_anchor(region)[0],
                                         point[1] - _region_anchor(region)[1]))
            if best is None or score > best[0]:
                best = (score, point, box)
        leader = None
        if best is None:
            leader = _leader_position(region, label, font, half_w, half_h,
                                      occupied, spec, all_regions, tokens)
        if leader:
            point, box, anchor = leader
            region["label_leader"] = True
            region["label_anchor"] = [float(anchor[0]), float(anchor[1])]
        elif best is None:
            point = current or _region_anchor(region)
            box = _label_box(float(point[0]), float(point[1]), label,
                             font, spec, tokens)
        else:
            _, point, box = best
        region["label_pos"] = [float(point[0]), float(point[1])]
        region["_auto_label"] = True
        occupied.append((label, box))

    weighted = [(_region_anchor(region), _polygon_area(region))
                for region in all_regions]
    total_area = sum(area for _, area in weighted) or 1.0
    figure_centroid = (
        sum(anchor[0] * area for anchor, area in weighted) / total_area,
        sum(anchor[1] * area for anchor, area in weighted) / total_area)

    for dim in spec.get("dims") or []:
        if not dim.get("text"):
            continue
        font = float(dim.get("fontsize") or tokens["font_pt"]["dim"])
        best = None
        for fraction in (0.5, 0.35, 0.65, 0.22, 0.78):
            for offset in (14.0, -14.0, 22.0, -22.0, 30.0, -30.0):
                point = _dim_anchor(dim, fraction, offset, spec, tokens)
                box = _label_box(point[0], point[1], str(dim["text"]),
                                 font, spec, tokens)
                collisions = sum(1 for _, other in occupied
                                 if _overlap(box, other, pad))
                nearest = min(
                    (math.hypot(point[0] - (other[0] + other[2]) / 2.0,
                                point[1] - (other[1] + other[3]) / 2.0)
                     for _, other in occupied), default=1e9)
                proximity = max(0.0, 0.08 * span - nearest)
                # Put a dimension outside the construction, not inside it.
                outward = math.hypot(point[0] - figure_centroid[0],
                                     point[1] - figure_centroid[1])
                score = (-100.0 * collisions - abs(offset) * 0.02
                         - 4.0 * proximity + 0.03 * outward)
                if best is None or score > best[0]:
                    best = (score, point, box)
        _, point, box = best
        dim["text_x"] = float(point[0])
        dim["text_y"] = float(point[1])
        occupied.append((str(dim["text"]), box))

    return spec


def _polygon_area(region: dict) -> float:
    if str(region.get("kind") or "").lower() == "annulus":
        r_inner = float(region.get("r_inner", 0.0))
        r_outer = float(region["r_outer"])
        span = math.radians(float(region.get("theta2", 360.0))
                            - float(region.get("theta1", 0.0)))
        return 0.5 * (r_outer ** 2 - r_inner ** 2) * span
    polygon = _region_polygon(region)
    if len(polygon) < 3:
        return 0.0
    total = 0.0
    for index, start in enumerate(polygon):
        end = polygon[(index + 1) % len(polygon)]
        total += (float(start[0]) * float(end[1])
                  - float(end[0]) * float(start[1]))
    return abs(total) / 2.0


# QA


def _fill_alpha(region: dict) -> float:
    if str(region.get("face") or "").strip().lower() in {"", "none"}:
        return 0.0
    return float(region.get("alpha", 0.38))


def _sample_bounds(spec: dict):
    xspan, yspan = _spans(spec)
    xlim = spec.get("xlim") or [0.0, xspan]
    ylim = spec.get("ylim") or [0.0, yspan]
    return (min(xlim), max(xlim), min(ylim), max(ylim))


def audit_spec(spec: dict, *, preset: str = "paper",
               width_mm: float | None = None) -> list[dict]:
    """Return hard/soft design issues for a compiled geom spec."""
    tokens = design_tokens(preset, width_mm=width_mm)
    span = max(_spans(spec))
    issues: list[dict] = []

    def add(code, severity, detail):
        issues.append({"code": code, "severity": severity, "detail": detail})

    legend_loc = spec.get("legend_loc")
    if legend_loc is not None and not (
            isinstance(legend_loc, int) and 0 <= legend_loc <= 10):
        if str(legend_loc).strip().lower() not in LEGEND_LOCS:
            add("legend_loc_invalid", "hard",
                f"unknown legend location {legend_loc!r}")
    legend_bbox = spec.get("legend_bbox")
    if legend_bbox is not None:
        try:
            bx, by = (float(value) for value in legend_bbox)
        except (TypeError, ValueError):
            add("legend_bbox_invalid", "hard",
                "legend_bbox must be two numbers in axes fraction")
        else:
            if not (math.isfinite(bx) and math.isfinite(by)):
                add("legend_bbox_invalid", "hard",
                    "legend_bbox must be finite")
            elif 0.0 < bx < 1.0 and 0.0 < by < 1.0:
                add("legend_bbox_inside", "soft",
                    "legend_bbox points inside the axes")
            elif bx > 1.0 or by < 0.0:
                add("legend_outside_margin", "soft",
                    "outside legend: reserve space right of or below the "
                    "axes in the panel rect; export clips at the canvas edge")

    for text in spec.get("texts") or []:
        coords = str(text.get("coords") or "data").lower()
        if coords not in {"data", "axes"}:
            add("text_coords_invalid", "hard",
                f"text {text.get('text')!r} uses coords={coords!r}")
        elif coords == "axes":
            try:
                tx, ty = float(text["x"]), float(text["y"])
            except (KeyError, TypeError, ValueError):
                add("text_coords_invalid", "hard",
                    "axes text needs numeric x/y")
            else:
                if 0.0 < tx < 1.0 and 0.0 < ty < 1.0:
                    add("axes_text_inside", "soft",
                        f"axes-fraction text {text.get('text')!r} sits inside "
                        "the data area; collision checks skip it")

    labels = []
    for region in spec.get("regions") or []:
        label = region.get("label")
        if not label:
            continue
        pos = region.get("label_pos")
        if pos is None:
            pos = _region_anchor(region)
        font = float(region.get("label_size") or tokens["font_pt"]["label"])
        box = _label_box(float(pos[0]), float(pos[1]), str(label), font,
                         spec, tokens)
        labels.append((str(label), box, region, tuple(float(v) for v in pos)))
        if region.get("label_leader"):
            anchor = region.get("label_anchor") or _region_anchor(region)
            if not _inside(anchor, region):
                add("label_leader_outside", "hard",
                    f"{label!r} leader anchor is outside its region")
        else:
            if not _box_inside(box, region):
                add("label_outside", "hard",
                    f"{label!r} label box hangs outside its region")
            if _box_hits_result(box, region,
                                spec.get("regions") or [], span):
                add("label_on_result", "hard",
                    f"{label!r} sits on a result region")
        if font < 7.0:
            add("label_tiny", "soft", f"{label!r} uses {font:.1f} pt")

    for point in spec.get("points") or []:
        value = point.get("text")
        if not value:
            continue
        x = float(point["x"]) + float(point.get("dx", 0.0))
        y = float(point["y"]) + float(point.get("dy", 0.0))
        font = float(point.get("fontsize") or tokens["font_pt"]["point"])
        labels.append((str(value), _label_box(x, y, str(value), font, spec, tokens),
                       None, (x, y)))

    for text in spec.get("texts") or []:
        if str(text.get("coords") or "data").lower() == "axes":
            continue
        value = text.get("text")
        if not value:
            continue
        font = float(text.get("fontsize") or tokens["font_pt"]["note"])
        labels.append((str(value), _label_box(float(text["x"]), float(text["y"]),
                                              str(value), font, spec, tokens),
                       None, (float(text["x"]), float(text["y"]))))

    for dim in spec.get("dims") or []:
        value = dim.get("text")
        if not value:
            continue
        if dim.get("text_x") is not None and dim.get("text_y") is not None:
            x, y = float(dim["text_x"]), float(dim["text_y"])
        else:
            x = (float(dim["p0"][0]) + float(dim["p1"][0])) / 2.0
            y = (float(dim["p0"][1]) + float(dim["p1"][1])) / 2.0
        font = float(dim.get("fontsize") or tokens["font_pt"]["dim"])
        labels.append((str(value), _label_box(x, y, str(value), font, spec, tokens),
                       None, (x, y)))

    for angle in spec.get("angles") or []:
        value = angle.get("text")
        if not value:
            continue
        center = angle.get("center") or (0.0, 0.0)
        radius = float(angle.get("r", 1.0)) * 1.22
        mid = math.radians((float(angle.get("a0", 0.0))
                            + float(angle.get("a1", 90.0))) / 2.0)
        x = float(center[0]) + radius * math.cos(mid)
        y = float(center[1]) + radius * math.sin(mid)
        labels.append((str(value), _label_box(
            x, y, str(value),
            float(angle.get("fontsize") or tokens["font_pt"]["tiny"]),
            spec, tokens), None, (x, y)))

    for ray in spec.get("rays") or []:
        value = ray.get("label")
        if not value:
            continue
        origin = ray.get("origin") or (0.0, 0.0)
        angle = math.radians(float(ray.get("angle", 0.0)))
        length = float(ray.get("length", 0.0)) * float(ray.get("label_at", 0.62))
        x = float(origin[0]) + length * math.cos(angle)
        y = float(origin[1]) + length * math.sin(angle)
        labels.append((str(value), _label_box(
            x, y, str(value),
            float(ray.get("fontsize") or tokens["font_pt"]["tiny"]),
            spec, tokens), None, (x, y)))

    for index, (name_a, box_a, _, _) in enumerate(labels):
        for name_b, box_b, _, _ in labels[index + 1:]:
            if _overlap(box_a, box_b, tokens["collision_pad"]):
                add("label_collision", "hard", f"{name_a!r} overlaps {name_b!r}")

    legend_labels = set()
    for group in ("regions", "points", "lines", "arcs"):
        for item in spec.get(group) or []:
            if item.get("legend_label"):
                legend_labels.add(str(item["legend_label"]))
    in_plot = set()
    for group in ("regions", "points", "texts"):
        for item in spec.get(group) or []:
            if (group == "texts"
                    and str(item.get("coords") or "data").lower() == "axes"):
                continue
            value = item.get("label") or item.get("text")
            if value:
                in_plot.add(str(value))
    if (spec.get("legend") and not spec.get("_legend_has_lines")
            and legend_labels & in_plot):
        add("legend_duplicate", "hard",
            "legend repeats a label already drawn in the plot")

    if spec.get("grid") and not spec.get("_grid_explicit"):
        add("grid_heavy", "soft", "geometry preset asks for no grid")
    if (spec.get("axis") or spec.get("ticks")) and not spec.get("_design_axes"):
        add("axis_clutter", "soft", "geometry preset asks for no axes")
    if (spec.get("xlabel") or spec.get("ylabel")) and not spec.get("_design_axes"):
        add("axis_clutter", "soft", "axis titles on an axis-free geometry figure")

    fills = [region for region in spec.get("regions") or []
             if _fill_alpha(region) > 0.0]
    faces = {str(region.get("face")).lower() for region in fills}
    if len(faces) > 4 and spec.get("_palette_mode") != "partition":
        add("palette_overload", "soft", f"{len(faces)} fill colours")

    x0, x1, y0, y1 = _sample_bounds(spec)
    worst_total = 0.0
    worst_strong = 0
    for ix in range(41):
        x = x0 + (x1 - x0) * (ix + 0.5) / 41.0
        for iy in range(41):
            y = y0 + (y1 - y0) * (iy + 0.5) / 41.0
            alphas = [_fill_alpha(region) for region in fills
                      if _inside((x, y), region)]
            worst_total = max(worst_total, sum(alphas))
            # Several low-alpha tints of the same answer are fine; two strong
            # fills of different hues on top of each other are what reads as
            # mud.
            worst_strong = max(worst_strong,
                               sum(1 for alpha in alphas if alpha >= 0.25))
    if worst_strong >= 2 or worst_total > 1.15:
        add("alpha_muddy", "hard",
            f"max fill alpha {worst_total:.2f}, "
            f"{worst_strong} strong fills overlap")

    for dim in spec.get("dims") or []:
        font = float(dim.get("fontsize") or tokens["font_pt"]["dim"])
        if font < 7.0:
            add("label_tiny", "soft", f"dimension label {font:.1f} pt")

    return issues
