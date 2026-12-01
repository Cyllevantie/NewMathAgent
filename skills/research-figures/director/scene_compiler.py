# -*- coding: utf-8 -*-
"""Compile a high-level scene description into a ``studio.geom_panel`` spec.

The scene names objects and relations (``intersection``, ``tangent``,
``hull``); this compiler resolves them to concrete coordinates with
:mod:`geometry_kernel`.  Models should author this scene, not raw polygon
vertices.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parents[2]) not in sys.path:
    sys.path.insert(0, str(HERE.parents[2]))

from lib.visualization.render_facts import scene_items

from geom_design import apply_design, assign_roles, layout_spec
from geometry_kernel import (angle_in_arc, arc_arc_intersections,
                             arc_line_intersections, bbox,
                             circle_circle_intersections, circle_polygon,
                             circumcircle, convex_hull, difference_objects,
                             farthest_pair, intersect_objects,
                             line_circle_intersections, line_line_intersection,
                             offset_polygon, perpendicular_foot,
                             point_in_polygon, polygon_area, polygon_centroid,
                             polygon_of_object, ring_sites, signed_area,
                             tangent_points, union_objects, voronoi_cells)


_LOCAL_KEYS = {"label", "text", "caption", "summary",
               "legend_label", "center_label", "boundary_label"}


def localize(value, language: str):
    """Pick `<key>_en` for rendered labels/text when the template is English."""
    if language != "en":
        return value
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if key.endswith("_en"):
                continue
            if key in _LOCAL_KEYS and f"{key}_en" in value:
                out[key] = value[f"{key}_en"]
            else:
                out[key] = localize(item, language)
        return out
    if isinstance(value, list):
        return [localize(item, language) for item in value]
    return value


def _xy(value, objects):
    if isinstance(value, str):
        obj = objects.get(value)
        if obj is None:
            raise ValueError(f"unknown object reference {value!r}")
        kind = str(obj.get("type") or "").lower()
        if kind == "point":
            return _xy(obj.get("at"), objects)
        if kind in {"circle", "sector"}:
            return (float(obj["center"][0]), float(obj["center"][1]))
        if kind in {"polygon", "intersection", "hull"}:
            polygon = polygon_of_object(obj, objects)
            return polygon_centroid(polygon)
        raise ValueError(f"object {value!r} has no point location")
    if isinstance(value, dict):
        if "site" in value:
            host = objects.get(str(value["site"]))
            if host is None or str(host.get("type")).lower() != "ring_voronoi":
                raise ValueError(
                    f"unknown ring_voronoi reference {value['site']!r}")
            sites = ring_sites(host.get("center") or (0.0, 0.0),
                               float(host["ring_r"]), int(host["n"]),
                               float(host.get("start_angle", 90.0)))
            index = int(value.get("index", 0))
            if not -len(sites) <= index < len(sites):
                raise ValueError(
                    f"site index {index} out of range for {value['site']!r}")
            offset = value.get("offset") or (0.0, 0.0)
            return (float(sites[index][0]) + float(offset[0]),
                    float(sites[index][1]) + float(offset[1]))
        return float(value["x"]), float(value["y"])
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return float(value[0]), float(value[1])
    raise ValueError(f"cannot resolve point from {value!r}")


def _scene_has_outside(scene: dict) -> bool:
    """True when a legend or axes-fraction text is anchored off the axes."""
    bbox = scene.get("legend_bbox")
    if bbox:
        try:
            bx, by = float(bbox[0]), float(bbox[1])
        except (IndexError, TypeError, ValueError):
            return False
        if not (0.0 < bx < 1.0 and 0.0 < by < 1.0):
            return True
    for obj in scene.get("objects") or []:
        if not isinstance(obj, dict):
            continue
        if str(obj.get("type") or "").lower() != "text":
            continue
        if str(obj.get("coords") or "data").lower() != "axes":
            continue
        at = obj.get("at")
        try:
            x, y = float(at[0]), float(at[1])
        except (IndexError, TypeError, ValueError):
            continue
        if not (0.0 < x < 1.0 and 0.0 < y < 1.0):
            return True
    return False


def _style(obj, defaults=None):
    out = dict(defaults or {})
    for key in ("face", "edge", "alpha", "edge_alpha", "lw", "ls", "hatch",
                "label", "legend_label", "label_pos", "label_size",
                "label_color", "zorder"):
        if key in obj and obj[key] is not None:
            out[key] = obj[key]
    return out


def _region(kind, obj, objects, defaults=None, role=None):
    spec = {"kind": kind, **_style(obj, defaults)}
    if role:
        spec["_role"] = role
    if kind == "circle":
        center = obj["center"]
        if isinstance(center, dict):
            center = _xy(center, objects)
        spec.update(center=list(center), r=float(obj["r"]))
    elif kind in {"polygon", "hull"}:
        if kind == "hull":
            points = [ _xy(ref, objects) for ref in obj.get("of") or [] ]
            if not points:
                points = [tuple(map(float, p)) for p in obj.get("points") or []]
            spec["xy"] = [list(p) for p in convex_hull(points)]
        else:
            if obj.get("of"):
                points = [_xy(ref, objects) for ref in obj["of"]]
            else:
                points = [tuple(map(float, p)) for p in obj.get("points") or []]
            spec["xy"] = [list(p) for p in points]
    elif kind == "sector":
        center = [float(obj["center"][0]), float(obj["center"][1])]
        theta1 = float(obj.get("theta1", 0.0))
        theta2 = float(obj.get("theta2", 360.0))
        spec.update(center=center, r=float(obj["r"]),
                    theta1=theta1, theta2=theta2)
        if spec.get("label") and "label_pos" not in spec:
            mid = math.radians((theta1 + theta2) / 2.0)
            spec["label_pos"] = [
                center[0] + 0.62 * float(obj["r"]) * math.cos(mid),
                center[1] + 0.62 * float(obj["r"]) * math.sin(mid),
            ]
            spec["_auto_label"] = True
    return spec


def _label_point(group):
    center = polygon_centroid(group["xy"])
    if not any(point_in_polygon(center, hole) for hole in group["holes"]):
        return center
    xs = [point[0] for point in group["xy"]]
    ys = [point[1] for point in group["xy"]]
    middle = (min(ys) + max(ys)) / 2.0
    for x in (min(xs) + 0.12 * (max(xs) - min(xs)),
              max(xs) - 0.12 * (max(xs) - min(xs))):
        candidate = (x, middle)
        if point_in_polygon(candidate, group["xy"]) \
                and not any(point_in_polygon(candidate, hole)
                            for hole in group["holes"]):
            return candidate
    return center


def _group_polygon_loops(loops):
    loops = [loop for loop in loops
             if len(loop) >= 3 and polygon_area(loop) > 1e-9]
    outers = [loop for loop in loops if signed_area(loop) >= 0]
    holes = [loop for loop in loops if signed_area(loop) < 0]
    groups = [{"xy": outer, "holes": []} for outer in outers]
    for hole in holes:
        probe = hole[0]
        containers = [group for group in groups
                      if point_in_polygon(probe, group["xy"])]
        if containers:
            target = min(containers,
                         key=lambda group: polygon_area(group["xy"]))
            target["holes"].append(hole)
        else:
            groups.append({"xy": list(reversed(hole)), "holes": []})
    groups.sort(key=lambda group: -polygon_area(group["xy"]))
    return groups


def _add_polygon_regions(spec, obj, loops, defaults, role=None):
    groups = _group_polygon_loops(loops)
    if not groups:
        return
    for index, group in enumerate(groups):
        region = {"kind": "polygon", **_style(obj, defaults),
                  "xy": [[float(x), float(y)] for x, y in group["xy"]]}
        if role:
            region["_role"] = role
        if group["holes"]:
            region["holes"] = [
                [[float(x), float(y)] for x, y in hole]
                for hole in group["holes"]]
        if index > 0:
            region.pop("label", None)
        elif obj.get("label") and not region.get("label_pos"):
            region["label_pos"] = list(_label_point(group))
            region["_auto_label"] = True
        spec["regions"].append(region)


def _radial_label(center, angle_deg, radius):
    theta = math.radians(angle_deg)
    return [center[0] + radius * math.cos(theta),
            center[1] + radius * math.sin(theta)]


def _add_ring_voronoi(spec, ident, obj, role):
    """Emit a centre site plus n ring sites and their Voronoi partition."""
    center = (float((obj.get("center") or [0.0, 0.0])[0]),
              float((obj.get("center") or [0.0, 0.0])[1]))
    ring_r = float(obj["ring_r"])
    count = int(obj["n"])
    if ring_r <= 0.0:
        raise ValueError(f"ring_voronoi {ident!r}: ring_r must be > 0")
    start = float(obj.get("start_angle", 90.0))
    segments = int(obj.get("boundary_segments", 180))
    sites = ring_sites(center, ring_r, count, start)
    boundary = obj.get("boundary")
    if boundary:
        disk = [(float(point[0]), float(point[1])) for point in boundary]
        if len(disk) < 3:
            raise ValueError(
                f"ring_voronoi {ident!r}: boundary needs >= 3 points")
        boundary_r = max(math.hypot(x - center[0], y - center[1])
                         for x, y in disk)
    elif obj.get("boundary_r") is not None:
        boundary_r = float(obj["boundary_r"])
        if boundary_r <= 0.0:
            raise ValueError(
                f"ring_voronoi {ident!r}: boundary_r must be > 0")
        disk = circle_polygon(center, boundary_r, segments)
    else:
        raise ValueError(
            f"ring_voronoi {ident!r}: needs boundary or boundary_r")
    cells = voronoi_cells(sites, disk,
                          min_area=1e-12 * polygon_area(disk))
    labels = [str(value) for value in obj.get("labels") or []]
    centre_label = obj.get("center_label") or obj.get("label")
    site_labels = [str(value) for value in obj.get("site_labels") or []]
    cell_faces = obj.get("cell_faces") or []

    if obj.get("boundary", True):
        boundary = {"kind": "polygon", **_style(obj,
                                                {"face": "none",
                                                 "edge": "slate",
                                                 "lw": 1.0}),
                    "xy": [[float(x), float(y)] for x, y in disk],
                    "_role": "outline"}
        for key in ("label", "label_pos", "legend_label"):
            boundary.pop(key, None)
        boundary["face"] = "none"
        if obj.get("boundary_label"):
            boundary["legend_label"] = str(obj["boundary_label"])
        spec["regions"].append(boundary)

    for index, cell in cells:
        region = {"kind": "polygon",
                  **_style(obj, {"face": "blue", "alpha": 0.12,
                                 "edge": "slate", "lw": 0.9}),
                  "xy": [[float(x), float(y)] for x, y in cell],
                  "_role": role, "_cell": int(index)}
        for key in ("label", "label_pos", "legend_label"):
            region.pop(key, None)
        if 0 <= index < len(cell_faces):
            region["face"] = cell_faces[index]
        if index == 0 and centre_label:
            region["label"] = str(centre_label)
        elif 0 < index <= len(labels):
            region["label"] = labels[index - 1]
        if region.get("label"):
            if index == 0 and obj.get("center_label_pos"):
                pos = obj["center_label_pos"]
                anchor = [float(pos[0]), float(pos[1])]
                limit = None
            elif index == 0:
                anchor = _radial_label(center, start,
                                       0.55 * 0.5 * ring_r)
                limit = 0.5 * boundary_r
            else:
                angle = start + 360.0 * (index - 1) / count
                anchor = _radial_label(center, angle,
                                       0.5 * (ring_r + boundary_r))
                limit = 0.82 * boundary_r
            dx = anchor[0] - center[0]
            dy = anchor[1] - center[1]
            distance = math.hypot(dx, dy)
            if limit is not None and distance > limit and distance > 0.0:
                anchor = [center[0] + dx * limit / distance,
                          center[1] + dy * limit / distance]
            region["label_pos"] = anchor
        spec["regions"].append(region)

    if obj.get("sites", True):
        for index, (x, y) in enumerate(sites):
            point = {"x": float(x), "y": float(y),
                     "color": obj.get("site_color", "ink"),
                     "size": float(obj.get("site_size", 42.0)),
                     "marker": obj.get("site_marker", "o"),
                     "hollow": bool(obj.get("site_hollow", True)),
                     "_role": "point"}
            if index < len(site_labels):
                point["text"] = site_labels[index]
            spec["points"].append(point)

    areas = [polygon_area(cell) for _, cell in cells]
    spec.setdefault("_derived", {})[ident] = {
        "sites": [[float(x), float(y)] for x, y in sites],
        "areas": areas,
        "area_sum": sum(areas),
        "boundary_area": polygon_area(disk),
    }


def _auto_place_labels(spec, scene) -> None:
    """Greedy label offsets for points without an explicit dx/dy."""
    mode = str((scene or {}).get("label_layout", "auto")).lower()
    if mode == "manual":
        return
    points = spec.get("points") or []
    if not points:
        return
    xlim = spec.get("xlim")
    ylim = spec.get("ylim")
    xs = [float(point["x"]) for point in points]
    ys = [float(point["y"]) for point in points]
    spans = [max(max(xs) - min(xs), max(ys) - min(ys), 1.0)]
    if xlim:
        spans.append(abs(float(xlim[1]) - float(xlim[0])))
    if ylim:
        spans.append(abs(float(ylim[1]) - float(ylim[0])))
    span = max(spans)
    base = 0.034 * span
    occupied = [(float(point["x"]), float(point["y"])) for point in points]
    for region in spec.get("regions") or []:
        pos = region.get("label_pos")
        if pos and region.get("label"):
            occupied.append((float(pos[0]), float(pos[1])))
    for item in spec.get("texts") or []:
        if str(item.get("coords") or "data").lower() == "axes":
            continue
        occupied.append((float(item["x"]), float(item["y"])))
    for dim in spec.get("dims") or []:
        if not dim.get("text"):
            continue
        if dim.get("text_x") is not None and dim.get("text_y") is not None:
            occupied.append((float(dim["text_x"]), float(dim["text_y"])))
        elif dim.get("p0") and dim.get("p1"):
            occupied.append(((float(dim["p0"][0]) + float(dim["p1"][0])) / 2,
                             (float(dim["p0"][1]) + float(dim["p1"][1])) / 2))
    for angle in spec.get("angles") or []:
        if not angle.get("text"):
            continue
        center = angle.get("center") or (0.0, 0.0)
        radius = float(angle.get("r", 1.0)) * 1.22
        mid = math.radians((float(angle.get("a0", 0.0))
                            + float(angle.get("a1", 90.0))) / 2.0)
        occupied.append((float(center[0]) + radius * math.cos(mid),
                         float(center[1]) + radius * math.sin(mid)))
    for point in points:
        text = point.get("text", point.get("label"))
        if not text:
            continue
        if ("dx" in point or "dy" in point) and mode != "force":
            continue
        label = str(text)
        distance = base * (1.0 + min(1.2, 0.07 * len(label)))
        best = None
        for step in range(12):
            theta = math.radians(step * 30.0)
            dx = distance * math.cos(theta)
            dy = distance * math.sin(theta)
            cx = float(point["x"]) + dx
            cy = float(point["y"]) + dy
            penalty = 0.0
            margin = 0.02 * span
            if xlim:
                lo, hi = sorted((float(xlim[0]), float(xlim[1])))
                if cx < lo + margin or cx > hi - margin:
                    penalty += 2.0 * span
            if ylim:
                lo, hi = sorted((float(ylim[0]), float(ylim[1])))
                if cy < lo + margin or cy > hi - margin:
                    penalty += 2.0 * span
            nearest = min(math.hypot(cx - ox, cy - oy)
                          for ox, oy in occupied)
            score = (nearest - penalty
                     + 0.03 * span * (math.cos(theta) + math.sin(theta)))
            if best is None or score > best[0]:
                best = (score, dx, dy)
        _, dx, dy = best
        point["dx"] = dx
        point["dy"] = dy
        point["ha"] = "left" if dx > 0 else "right"
        point["va"] = "bottom" if dy > 0 else ("top" if dy < 0 else "center")
        occupied.append((float(point["x"]) + dx, float(point["y"]) + dy))


def _line_points(ident: str, objects: dict) -> tuple[tuple[float, float], tuple[float, float]]:
    obj = objects.get(ident)
    if obj is None:
        raise ValueError(f"unknown line reference {ident!r}")
    kind = str(obj.get("type") or "").lower()
    if kind == "line":
        if obj.get("through"):
            return _xy(obj["through"][0], objects), _xy(obj["through"][1], objects)
        return _xy(obj.get("p0"), objects), _xy(obj.get("p1"), objects)
    if kind == "ray":
        origin = _xy(obj.get("origin"), objects)
        angle = math.radians(float(obj.get("angle", 0.0)))
        length = float(obj.get("length", 5.0))
        return origin, (origin[0] + length * math.cos(angle),
                        origin[1] + length * math.sin(angle))
    raise ValueError(f"object {ident!r} is not a line/ray")


def _precompute(objects: dict) -> None:
    for ident, obj in objects.items():
        kind = str(obj.get("type") or "").lower()
        if kind == "line_intersection":
            refs = obj.get("of") or []
            if len(refs) != 2:
                raise ValueError("line_intersection needs two line ids")
            p0, p1 = _line_points(refs[0], objects)
            q0, q1 = _line_points(refs[1], objects)
            point = line_line_intersection(p0, p1, q0, q1)
            if point is None:
                raise ValueError(f"line_intersection {ident!r} is parallel")
            obj["type"] = "point"
            obj["at"] = list(point)
        elif kind == "circumcircle":
            refs = obj.get("through") or []
            if len(refs) != 3:
                raise ValueError("circumcircle needs three point ids")
            points = [_xy(ref, objects) for ref in refs]
            circle = circumcircle(*points)
            if circle is None:
                raise ValueError(f"circumcircle {ident!r} is degenerate")
            center, radius = circle
            obj["type"] = "circle"
            obj["center"] = list(center)
            obj["r"] = radius
            obj.setdefault("face", "none")
            obj.setdefault("edge", "slate")
            obj.setdefault("ls", "--")
        elif kind == "dim" and obj.get("of") and not obj.get("p0"):
            polygon = polygon_of_object(objects[str(obj["of"])], objects)
            xmin, ymin, xmax, ymax = bbox(polygon)
            pad = float(obj.get("pad", 0.12)) * max(ymax - ymin, 1e-6)
            axis = str(obj.get("axis", "x")).lower()
            if axis == "y":
                x = xmin - pad if obj.get("side", "left") == "left" else xmax + pad
                obj["p0"], obj["p1"] = [x, ymin], [x, ymax]
            else:
                y = ymin - pad if obj.get("side", "bottom") == "bottom" else ymax + pad
                obj["p0"], obj["p1"] = [xmin, y], [xmax, y]


def _arc_tuple(obj):
    return ((float(obj["center"][0]), float(obj["center"][1])),
            float(obj["r"]), float(obj.get("theta1", 0.0)),
            float(obj.get("theta2", 360.0)))


def _polyline_band(points, distance: float):
    """Band polygon around an open polyline (piecewise-linear offset)."""
    loop = [(float(x), float(y)) for x, y in points]
    if len(loop) < 2:
        raise ValueError("polyline offset needs at least two points")
    distance = float(distance)

    def normal(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if length < 1e-12:
            raise ValueError("polyline offset has a zero-length segment")
        return -dy / length, dx / length

    left, right = [], []
    for index, point in enumerate(loop):
        if index == 0:
            unit = normal(loop[0], loop[1])
        elif index == len(loop) - 1:
            unit = normal(loop[-2], loop[-1])
        else:
            first = normal(loop[index - 1], loop[index])
            second = normal(loop[index], loop[index + 1])
            mx, my = first[0] + second[0], first[1] + second[1]
            length = math.hypot(mx, my)
            if length < 1e-9:
                unit = first
            else:
                unit = mx / length, my / length
                cosine = abs(unit[0] * first[0] + unit[1] * first[1])
                if cosine < 1e-6:
                    raise ValueError("polyline offset has a 180-degree turn")
                unit = unit[0] / cosine, unit[1] / cosine
        left.append((point[0] + distance * unit[0],
                     point[1] + distance * unit[1]))
        right.append((point[0] - distance * unit[0],
                      point[1] - distance * unit[1]))
    band = left + list(reversed(right))
    if polygon_area(band) < 1e-12:
        raise ValueError("polyline offset collapsed")
    return band


def _add_intersection_points(spec, points, obj):
    labels = [str(value) for value in obj.get("labels") or []]
    for index, point in enumerate(points):
        entry = {"x": float(point[0]), "y": float(point[1]),
                 "marker": obj.get("marker", "o"),
                 "color": obj.get("point_color", "accent"),
                 "size": float(obj.get("point_size", 26)),
                 "_role": "intersection_point"}
        if index < len(labels):
            entry["text"] = labels[index]
        spec["points"].append(entry)


def compile_scene(scene: dict, *, design: str | None = "paper",
                  width_mm: float | None = None) -> dict:
    """Return a geom_panel spec (regions/lines/points/rays/angles/dims/texts)."""
    if not isinstance(scene, dict):
        raise ValueError("scene must be a mapping")
    objects = {}
    for obj in scene.get("objects") or []:
        if not isinstance(obj, dict) or not obj.get("id"):
            raise ValueError("every scene object needs an id")
        objects[str(obj["id"])] = obj
    _precompute(objects)
    roles = assign_roles(scene.get("objects") or [])

    spec = {
        "xlim": scene.get("xlim"),
        "ylim": scene.get("ylim"),
        "equal": scene.get("equal"),
        "xlabel": scene.get("xlabel"),
        "ylabel": scene.get("ylabel"),
        "title": scene.get("title"),
        "subtitle": scene.get("subtitle"),
        "grid": scene.get("grid"),
        "legend": scene.get("legend"),
        "legend_loc": scene.get("legend_loc"),
        "legend_bbox": scene.get("legend_bbox"),
        "legend_ncol": scene.get("legend_ncol"),
        "xticks": scene.get("xticks"),
        "yticks": scene.get("yticks"),
        "regions": [], "lines": [], "arrows": [], "rays": [],
        "points": [], "angles": [], "arcs": [], "dims": [], "texts": [],
        "_outside": _scene_has_outside(scene),
    }
    for ident, obj in scene_items(objects, spec):
        kind = str(obj.get("type") or "").lower()
        if kind in {"circle", "polygon", "sector"}:
            spec["regions"].append(
                _region(kind, obj, objects, role=roles.get(ident)))
        elif kind in {"intersection", "union", "difference"}:
            if kind == "intersection":
                polygon = intersect_objects(obj.get("of") or [], objects)
                loops = [polygon] if len(polygon) >= 3 else []
            elif kind == "union":
                loops = union_objects(obj.get("of") or [], objects)
            else:
                loops = difference_objects(obj.get("of") or [], objects)
            _add_polygon_regions(spec, obj, loops,
                                 {"face": "red", "alpha": 0.42,
                                  "edge": "red", "lw": 1.0},
                                 role=roles.get(ident))
        elif kind == "hull":
            spec["regions"].append(
                _region("hull", obj, objects, role=roles.get(ident)))
        elif kind == "ring_voronoi":
            _add_ring_voronoi(spec, ident, obj, roles.get(ident) or "base")
        elif kind == "point":
            x, y = _xy(obj.get("at"), objects)
            point_color = str(obj.get("color") or "")
            point_role = ("accent"
                          if point_color in {"red", "warn"}
                          or obj.get("marker") in {"*", "x"}
                          else "point")
            point = {"x": x, "y": y,
                     "marker": obj.get("marker", "o"),
                     "color": obj.get("color", "blue"),
                     "size": float(obj.get("size", 24)),
                     "label": obj.get("label"),
                     "_role": point_role}
            if "text" in obj:
                point["text"] = obj["text"]
            if obj.get("legend_label"):
                point["legend_label"] = obj["legend_label"]
            for key in ("dx", "dy", "ha", "va", "fontsize", "hollow",
                        "edge_width"):
                if key in obj and obj[key] is not None:
                    point[key] = obj[key]
            spec["points"].append(point)
        elif kind == "ray":
            origin = _xy(obj.get("origin"), objects)
            spec["rays"].append({
                "origin": list(origin),
                "angle": float(obj.get("angle", 0.0)),
                "length": float(obj.get("length", 5.0)),
                "color": obj.get("color", "slate"),
                "ls": obj.get("ls", "--"),
                "lw": float(obj.get("lw", 0.9)),
                "label": obj.get("label"),
                "label_at": float(obj.get("label_at", 0.65)),
                "arrow": bool(obj.get("arrow", False)),
                "_role": "ray",
            })
        elif kind == "cover_circle":
            polygon = polygon_of_object(objects[str(obj["of"])], objects)
            center = (tuple(map(float, obj["center"])) if obj.get("center")
                      else polygon_centroid(polygon))
            radius = max(math.hypot(x - center[0], y - center[1])
                         for x, y in polygon)
            region = {"kind": "circle", "center": list(center),
                      "r": float(radius), **_style(obj), "_role": "outline"}
            spec["regions"].append(region)
            spec.setdefault("_derived", {})[ident] = {
                "center": list(center), "radius": float(radius)}
        elif kind == "farthest_pair":
            polygon = polygon_of_object(objects[str(obj["of"])], objects)
            (p0, p1), distance = farthest_pair(polygon)
            spec["lines"].append({
                "x": [p0[0], p1[0]], "y": [p0[1], p1[1]],
                "color": obj.get("color", "orange"),
                "lw": float(obj.get("lw", 1.1)),
                "ls": obj.get("ls", "--"),
                "label": obj.get("label"),
                "legend_label": obj.get("legend_label"),
                "arrow": False,
                "_role": "line",
            })
            spec.setdefault("_derived", {})[ident] = {
                "distance": distance,
                "endpoints": [list(p0), list(p1)]}
            if obj.get("show_points", True):
                labels = obj.get("labels") or [None, None]
                offsets = obj.get("label_offsets") or [[0.18, 0.18],
                                                       [0.18, -0.18]]
                for index, point in enumerate((p0, p1)):
                    spec["points"].append({
                        "x": point[0], "y": point[1],
                        "marker": obj.get("marker", "o"),
                        "color": obj.get("point_color",
                                         obj.get("color", "orange")),
                        "size": float(obj.get("point_size", 34)),
                        "text": labels[index],
                        "dx": float(offsets[index][0]),
                        "dy": float(offsets[index][1]),
                        "_role": "point",
                    })
        elif kind == "line":
            if obj.get("through"):
                p0 = _xy(obj["through"][0], objects)
                p1 = _xy(obj["through"][1], objects)
            else:
                p0 = _xy(obj.get("p0"), objects)
                p1 = _xy(obj.get("p1"), objects)
            spec["lines"].append({
                "x": [p0[0], p1[0]], "y": [p0[1], p1[1]],
                "color": obj.get("color", "slate"),
                "lw": float(obj.get("lw", 1.0)),
                "ls": obj.get("ls", "-"),
                "label": obj.get("label"),
                "legend_label": obj.get("legend_label"),
                "arrow": bool(obj.get("arrow", False)),
                "_role": "line",
            })
        elif kind == "polyline":
            points = [_xy(point, objects) for point in obj.get("points") or []]
            if len(points) < 2:
                raise ValueError(f"polyline {ident!r}: needs two points")
            for index in range(len(points) - 1):
                spec["lines"].append({
                    "x": [points[index][0], points[index + 1][0]],
                    "y": [points[index][1], points[index + 1][1]],
                    "color": obj.get("color", "slate"),
                    "lw": float(obj.get("lw", 1.0)),
                    "ls": obj.get("ls", "-"),
                    "label": (obj.get("label") if index == 0 else None),
                    "legend_label": (obj.get("legend_label")
                                     if index == 0 else None),
                    "arrow": False,
                    "_role": "line",
                })
        elif kind == "tangent":
            point = _xy(obj.get("from"), objects)
            target = objects[str(obj.get("to"))]
            center = target["center"]
            radius = float(target["r"])
            tangents = tangent_points(point, center, radius)
            if not tangents:
                raise ValueError(f"point {obj.get('from')!r} is inside the circle")
            if str(obj.get("side", "both")).lower() in {"left", "right"}:
                tangents = tangents[:1] if obj.get("side") == "left" else tangents[1:]
            for index, tangency in enumerate(tangents):
                spec["lines"].append({
                    "x": [point[0], tangency[0]],
                    "y": [point[1], tangency[1]],
                    "color": obj.get("color", "orange"),
                    "lw": float(obj.get("lw", 1.1)),
                    "ls": obj.get("ls", "--"),
                    "arrow": False,
                    "_role": "tangent",
                })
                spec["points"].append({
                    "x": tangency[0], "y": tangency[1],
                    "marker": "o", "color": obj.get("point_color", "red"),
                    "size": float(obj.get("point_size", 22)),
                    "text": (obj.get("point_labels") or ["T1", "T2"])[index]
                    if obj.get("label_points", True) else None,
                    "dx": 0.16 if index == 0 else 0.2,
                    "dy": 0.16 if index == 0 else -0.25,
                    "_role": "tangent_point",
                })
        elif kind == "line_circle":
            line_id = str(obj.get("line"))
            p0, p1 = _line_points(line_id, objects)
            circle = objects[str(obj.get("circle"))]
            center = circle["center"]
            radius = float(circle["r"])
            is_ray = str(objects[line_id].get("type") or "").lower() == "ray"
            hits = line_circle_intersections(
                p0, p1, center, radius,
                segment=bool(obj.get("segment", is_ray)))
            which = str(obj.get("which", "both")).lower()
            if which == "near":
                hits = hits[:1]
            elif which == "far":
                hits = hits[-1:]
            if not hits and not obj.get("allow_empty"):
                raise ValueError(
                    f"line_circle {ident!r} has no intersection")
            labels = obj.get("labels") or ["P1", "P2"]
            for index, hit in enumerate(hits):
                point = {
                    "x": hit[0], "y": hit[1],
                    "marker": obj.get("marker", "o"),
                    "color": obj.get("color", "red"),
                    "size": float(obj.get("point_size", 22)),
                    "_role": "accent" if obj.get("color") == "red" else "point",
                }
                if obj.get("label_points", True) and index < len(labels):
                    point["text"] = labels[index]
                spec["points"].append(point)
        elif kind == "circle_circle":
            refs = [str(ref) for ref in obj.get("of") or []]
            if len(refs) != 2:
                raise ValueError("circle_circle needs exactly two circle ids")
            first = objects[refs[0]]
            second = objects[refs[1]]
            hits = circle_circle_intersections(
                first["center"], float(first["r"]),
                second["center"], float(second["r"]))
            if not hits and not obj.get("allow_empty"):
                raise ValueError(
                    f"circle_circle {ident!r} has no intersection")
            which = str(obj.get("which", "both")).lower()
            if which in {"near", "far"} and hits:
                near = (_xy(obj.get("near"), objects)
                        if obj.get("near") is not None else (0.0, 0.0))
                hits.sort(key=lambda point: math.hypot(
                    point[0] - near[0], point[1] - near[1]))
                hits = hits[:1] if which == "near" else hits[-1:]
            labels = obj.get("labels") or ["V1", "V2"]
            for index, hit in enumerate(hits):
                point = {
                    "x": hit[0], "y": hit[1],
                    "marker": obj.get("marker", "o"),
                    "color": obj.get("color", "ink"),
                    "size": float(obj.get("point_size", 24)),
                    "_role": "point",
                }
                if obj.get("label_points", True) and index < len(labels):
                    point["text"] = labels[index]
                spec["points"].append(point)
        elif kind == "foot":
            source = _xy(obj.get("from"), objects)
            line_id = str(obj.get("to"))
            p0, p1 = _line_points(line_id, objects)
            foot = perpendicular_foot(source, p0, p1)
            spec["points"].append({
                "x": foot[0], "y": foot[1],
                "marker": obj.get("marker", "o"),
                "color": obj.get("color", "red"),
                "size": float(obj.get("point_size", 20)),
                "text": obj.get("label"),
                "_role": "foot",
            })
            if obj.get("draw"):
                spec["lines"].append({
                    "x": [source[0], foot[0]], "y": [source[1], foot[1]],
                    "color": obj.get("draw_color", "slate"),
                    "lw": float(obj.get("draw_lw", 0.9)),
                    "ls": obj.get("draw_ls", ":"),
                    "_role": "helper",
                })
        elif kind == "angle":
            center = _xy(obj.get("center"), objects)
            spec["angles"].append({
                "center": list(center), "r": float(obj.get("r", 1.0)),
                "a0": float(obj.get("a0", 0.0)),
                "a1": float(obj.get("a1", 90.0)),
                "text": obj.get("text"), "color": obj.get("color", "muted"),
            })
        elif kind == "arc":
            center = _xy(obj.get("center"), objects)
            spec["arcs"].append({
                "center": list(center), "r": float(obj["r"]),
                "theta1": float(obj.get("theta1", 0.0)),
                "theta2": float(obj.get("theta2", 360.0)),
                "color": obj.get("color", "line"),
                "lw": float(obj.get("lw", 1.0)),
                "ls": obj.get("ls", "-"),
                "legend_label": obj.get("legend_label"),
                "zorder": float(obj.get("zorder", 3)),
                "_role": roles.get(ident) or "line",
            })
        elif kind in {"line_arc", "arc_arc"}:
            if kind == "line_arc":
                line_ref = obj.get("line")
                if isinstance(line_ref, str):
                    p0, p1 = _line_points(line_ref, objects)
                else:
                    p0 = _xy(obj.get("p0"), objects)
                    p1 = _xy(obj.get("p1"), objects)
                arc_id = str(obj.get("arc"))
                arc_obj = objects.get(arc_id)
                if arc_obj is None or str(arc_obj.get("type")).lower() != "arc":
                    raise ValueError(f"line_arc {ident!r}: unknown arc {arc_id!r}")
                center, radius, theta1, theta2 = _arc_tuple(arc_obj)
                points = arc_line_intersections(
                    p0, p1, center, radius, theta1, theta2,
                    segment=bool(obj.get("segment", False)))
            else:
                refs = [str(ref) for ref in obj.get("of") or []]
                if len(refs) != 2:
                    raise ValueError(f"arc_arc {ident!r}: needs two arcs")
                arcs = []
                for ref in refs:
                    arc_obj = objects.get(ref)
                    if arc_obj is None or str(arc_obj.get("type")).lower() != "arc":
                        raise ValueError(f"arc_arc {ident!r}: unknown arc {ref!r}")
                    arcs.append(_arc_tuple(arc_obj))
                points = arc_arc_intersections(arcs[0], arcs[1])
            _add_intersection_points(spec, points, obj)
        elif kind == "extrude":
            host = objects.get(str(obj.get("of")))
            if host is None:
                raise ValueError(
                    f"extrude {ident!r}: unknown object {obj.get('of')!r}")
            offset = obj.get("offset") or [0.0, 0.0]
            dx, dy = float(offset[0]), float(offset[1])
            if abs(dx) + abs(dy) < 1e-9:
                raise ValueError(f"extrude {ident!r}: offset must be nonzero")
            base = polygon_of_object(host, objects)
            top = [(x + dx, y + dy) for x, y in base]
            side_style = _style(obj, {
                "face": obj.get("side_face", "teal"),
                "alpha": float(obj.get("side_alpha", 0.16)),
                "edge": obj.get("edge", "slate"),
                "lw": float(obj.get("lw", 1.0))})
            side_style["face"] = obj.get("side_face", "teal")
            side_style["alpha"] = float(obj.get("side_alpha", 0.16))
            for key in ("label", "label_pos", "legend_label"):
                side_style.pop(key, None)
            side_area = 0.0
            for index in range(len(base)):
                p = base[index]
                q = base[(index + 1) % len(base)]
                quad = [[p[0], p[1]], [q[0], q[1]],
                        [q[0] + dx, q[1] + dy], [p[0] + dx, p[1] + dy]]
                spec["regions"].append({
                    "kind": "polygon", **side_style,
                    "xy": [[float(x), float(y)] for x, y in quad],
                    "_role": "secondary", "_extrude": "side"})
                side_area += abs(
                    (q[0] - p[0]) * (p[1] + dy - p[1])
                    - (q[1] - p[1]) * (p[0] + dx - p[0]))
            top_style = _style(obj, {
                "face": obj.get("top_face", "blue"),
                "alpha": float(obj.get("top_alpha", 0.22)),
                "edge": obj.get("edge", "slate"),
                "lw": float(obj.get("lw", 1.0))})
            top_region = {"kind": "polygon", **top_style,
                          "xy": [[float(x), float(y)] for x, y in top],
                          "_role": roles.get(ident) or "base",
                          "_extrude": "top"}
            if top_region.get("label") and not top_region.get("label_pos"):
                top_region["label_pos"] = list(polygon_centroid(top))
            spec["regions"].append(top_region)
            spec.setdefault("_derived", {})[ident] = {
                "offset": [dx, dy],
                "top_area": polygon_area(top),
                "side_area": side_area}
        elif kind == "offset":
            host = objects.get(str(obj.get("of")))
            if host is None:
                raise ValueError(f"offset {ident!r}: unknown object {obj.get('of')!r}")
            distance = float(obj.get("distance", 0.0))
            host_kind = str(host.get("type")).lower()
            if host_kind == "arc":
                radius = float(host["r"]) + distance
                if radius <= 0.0:
                    raise ValueError(f"offset {ident!r}: arc collapsed")
                style = _style(obj, {"color": "line", "lw": 1.0, "ls": "--"})
                spec["arcs"].append({
                    "center": [float(host["center"][0]),
                               float(host["center"][1])],
                    "r": radius,
                    "theta1": float(host.get("theta1", 0.0)),
                    "theta2": float(host.get("theta2", 360.0)),
                    "color": style.get("color", "line"),
                    "lw": float(style.get("lw", 1.0)),
                    "ls": style.get("ls", "--"),
                    "legend_label": style.get("legend_label"),
                    "zorder": float(style.get("zorder", 3)),
                    "_role": roles.get(ident) or "line",
                })
                span = (float(host.get("theta2", 360.0))
                        - float(host.get("theta1", 0.0))) % 360.0
                if span < 1e-9:
                    span = 360.0
                spec.setdefault("_derived", {})[ident] = {
                    "distance": distance, "radius": radius,
                    "length": math.radians(span) * radius}
            elif host_kind == "polyline":
                band = _polyline_band(
                    [_xy(point, objects) for point in host.get("points") or []],
                    distance)
                region = {"kind": "polygon",
                          **_style(obj, {"face": "blue", "alpha": 0.12,
                                         "edge": "line", "lw": 1.0}),
                          "xy": [[float(x), float(y)] for x, y in band],
                          "_role": roles.get(ident)}
                if region.get("label") and not region.get("label_pos"):
                    region["label_pos"] = list(polygon_centroid(band))
                spec["regions"].append(region)
                spec.setdefault("_derived", {})[ident] = {
                    "distance": distance, "area": polygon_area(band)}
            elif host_kind == "circle":
                radius = float(host["r"]) + distance
                if radius <= 0.0:
                    raise ValueError(f"offset {ident!r}: circle collapsed")
                region = _region(
                    "circle",
                    {"type": "circle", "center": host["center"], "r": radius},
                    objects, {"face": "none", "edge": "line",
                              "lw": 1.0, "ls": "--"},
                    role=roles.get(ident))
                region.update(_style(obj))
                spec["regions"].append(region)
                spec.setdefault("_derived", {})[ident] = {
                    "distance": distance, "radius": radius,
                    "area": math.pi * radius * radius}
            elif host_kind in {"polygon", "hull", "intersection"}:
                polygon = offset_polygon(
                    polygon_of_object(host, objects), distance)
                region = {"kind": "polygon",
                          **_style(obj, {"face": "none", "edge": "line",
                                         "lw": 1.0, "ls": "--"}),
                          "xy": [[float(x), float(y)] for x, y in polygon],
                          "_role": roles.get(ident)}
                if region.get("label") and not region.get("label_pos"):
                    region["label_pos"] = list(polygon_centroid(polygon))
                spec["regions"].append(region)
                spec.setdefault("_derived", {})[ident] = {
                    "distance": distance, "area": polygon_area(polygon)}
            else:
                raise ValueError(
                    f"offset {ident!r}: unsupported host type {host_kind!r}")
        elif kind == "dim":
            p0 = _xy(obj.get("p0"), objects)
            p1 = _xy(obj.get("p1"), objects)
            dimension = {
                "p0": list(p0), "p1": list(p1),
                "text": obj.get("text"), "offset": float(obj.get("offset", 7.0)),
                "color": obj.get("color", "muted"),
            }
            for key in ("fontsize", "shrink"):
                if obj.get(key) is not None:
                    value = float(obj[key])
                    if not math.isfinite(value) or value < 0 or (key == "fontsize" and value == 0):
                        raise ValueError(f"dim {ident!r}: invalid {key}")
                    dimension[key] = value
            spec["dims"].append(dimension)
        elif kind == "text":
            coords = str(obj.get("coords") or "data").lower()
            if coords not in {"data", "axes"}:
                raise ValueError(
                    f"text {ident!r}: coords must be 'data' or 'axes'")
            x, y = _xy(obj.get("at"), objects)
            entry = {
                "x": x, "y": y, "text": obj.get("text", ""),
                "ha": obj.get("ha", "center"), "va": obj.get("va", "center"),
                "bbox": bool(obj.get("bbox", False)),
                "fontsize": obj.get("fontsize"),
            }
            if coords == "axes":
                entry["coords"] = "axes"
                if "clip_on" in obj:
                    entry["clip_on"] = bool(obj["clip_on"])
            spec["texts"].append(entry)
        elif kind == "arrow":
            start = _xy(obj.get("start"), objects)
            end = _xy(obj.get("end"), objects)
            spec["arrows"].append({
                "start": list(start), "end": list(end),
                "color": obj.get("color", "blue"),
                "label": obj.get("label"),
            })
        else:
            raise ValueError(f"unsupported scene object type {kind!r}")
    if design:
        apply_design(spec, preset=design, scene=scene, width_mm=width_mm)
        layout_spec(spec, preset=design, scene=scene, width_mm=width_mm)
    _auto_place_labels(spec, scene)
    # drop empty keys so geom_panel uses its defaults
    return {key: value for key, value in spec.items()
            if value not in (None, [])}


SCENES_PATH = Path(__file__).resolve().parent / "scenes" / "index.json"


def load_scenes() -> list[dict]:
    data = json.loads(SCENES_PATH.read_text(encoding="utf-8-sig"))
    return list(data.get("scenes") or [])


def scene_payload(entry: dict) -> dict:
    """Load the scene JSON behind one index entry."""
    path = SCENES_PATH.parent / str(entry.get("file"))
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_scene_ir(scene: dict, *, scene_id: str = "scene",
                   claim_id: str | None = None) -> dict:
    """Wrap a scene as a schematic synthesis IR (validated at build time)."""
    compile_scene(scene)
    digest = hashlib.sha1(json.dumps(
        {"scene": scene, "scene_id": scene_id},
        ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:10]
    mark = {"type": "schematic", "kind": "scene", "params": scene,
            "template": "scene:" + str(scene_id)}
    return {
        "schema_version": 1,
        "id": "synth:scene:" + digest,
        "based_on": "scene:" + str(scene_id),
        "family": "mechanism",
        "bundle": "",
        "mark": mark,
        "bindings": {"schematic": {"kind": "literal",
                                   "value": str(scene_id)}},
        "ops": [],
        "layout": {"width_mm": 110.0, "height_mm": 82.0},
        "provenance": {"claim_id": claim_id,
                       "template": "scene:" + str(scene_id),
                       "template_name": "scene preset",
                       "plan_cost": 0,
                       "plan_reasons": ["scene:literal-preset"]},
    }


def select_scene(claim: dict, *, limit: int = 3) -> list[dict]:
    """Rank scene presets by keyword hits in a claim statement.

    A preset needs a distinctive ``core`` hit, or two generic keyword hits;
    a single word such as "交集" must not pull in a geometry scene.
    """
    text = str((claim or {}).get("statement") or "")
    for key in ("description", "mechanism", "visual_intent"):
        value = (claim or {}).get(key)
        if isinstance(value, str):
            text += " " + value
    scored = []
    for entry in load_scenes():
        hits = [word for word in entry.get("keywords") or []
                if word and word in text]
        core = [word for word in entry.get("core") or []
                if word and word in text]
        if not core and len(hits) < 2:
            continue
        scored.append({**entry,
                       "score": len(hits) + 0.5 * len(core),
                       "hits": hits, "core": core})
    scored.sort(key=lambda item: (-item["score"], item["id"]))
    return scored[:max(1, int(limit))]


def scene_for_claim(claim: dict) -> dict | None:
    """Return the file payload for the best matching preset, or None."""
    matches = select_scene(claim, limit=1)
    if not matches:
        return None
    return scene_payload(matches[0])
