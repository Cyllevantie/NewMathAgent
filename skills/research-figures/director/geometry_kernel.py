# -*- coding: utf-8 -*-
"""Deterministic 2-D geometry operations for scene presets.

The renderer (``studio.geom_panel``) draws shapes; this module computes the
points the renderer cannot invent: circle intersections, polygon clipping,
tangent points, hulls, and sector polygons.  Pure numpy, no plotting.
"""
from __future__ import annotations

import math

import numpy as np


def circle_polygon(center, radius: float, segments: int = 180) -> list[tuple[float, float]]:
    """Approximate a circle by a CCW polygon (used for clipping)."""
    cx, cy = float(center[0]), float(center[1])
    angles = np.linspace(0.0, 2.0 * math.pi, max(24, int(segments)),
                         endpoint=False)
    return [(cx + float(radius) * math.cos(a),
             cy + float(radius) * math.sin(a)) for a in angles]


def signed_area(points) -> float:
    """Positive for CCW loops, negative for CW loops (holes)."""
    pts = np.asarray(points, float)
    if len(pts) < 3:
        return 0.0
    x, y = pts[:, 0], pts[:, 1]
    return float(0.5 * (np.dot(x, np.roll(y, -1))
                        - np.dot(y, np.roll(x, -1))))


def polygon_area(points) -> float:
    return abs(signed_area(points))


def orient_ccw(points):
    """Return the loop in counter-clockwise order."""
    loop = [(float(x), float(y)) for x, y in points]
    return loop if signed_area(loop) >= 0 else list(reversed(loop))


def polygon_centroid(points) -> tuple[float, float]:
    pts = np.asarray(points, float)
    if len(pts) == 0:
        return 0.0, 0.0
    if len(pts) < 3:
        return float(pts[:, 0].mean()), float(pts[:, 1].mean())
    x, y = pts[:, 0], pts[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    area = cross.sum() / 2.0
    if abs(area) < 1e-12:
        return float(x.mean()), float(y.mean())
    cx = ((x + np.roll(x, -1)) * cross).sum() / (6.0 * area)
    cy = ((y + np.roll(y, -1)) * cross).sum() / (6.0 * area)
    return float(cx), float(cy)


def circle_circle_intersections(c1, r1: float, c2, r2: float) -> list[tuple[float, float]]:
    """Analytic intersection points of two circles (0, 1, or 2)."""
    c1 = np.asarray(c1, float)
    c2 = np.asarray(c2, float)
    delta = c2 - c1
    d = float(np.linalg.norm(delta))
    r1, r2 = float(r1), float(r2)
    if d < 1e-12 or d > r1 + r2 + 1e-9 or d < abs(r1 - r2) - 1e-9:
        return []
    a = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d)
    h2 = r1 * r1 - a * a
    if h2 < -1e-9:
        return []
    h = math.sqrt(max(0.0, h2))
    base = c1 + a * delta / d
    perp = np.array([-delta[1], delta[0]]) / d
    if h < 1e-9:
        return [(float(base[0]), float(base[1]))]
    p1 = base + h * perp
    p2 = base - h * perp
    return [(float(p1[0]), float(p1[1])), (float(p2[0]), float(p2[1]))]


def _inside(point, a, b) -> bool:
    return ((b[0] - a[0]) * (point[1] - a[1])
            - (b[1] - a[1]) * (point[0] - a[0])) >= -1e-12


def _line_intersection(p, q, a, b):
    px, py = p
    qx, qy = q
    ax, ay = a
    bx, by = b
    denom = (qx - px) * (by - ay) - (qy - py) * (bx - ax)
    if abs(denom) < 1e-12:
        return q
    t = ((ax - px) * (by - ay) - (ay - py) * (bx - ax)) / denom
    return (px + t * (qx - px), py + t * (qy - py))


def clip_polygon(subject, clip) -> list[tuple[float, float]]:
    """Sutherland–Hodgman clipping of a polygon by a convex CCW polygon."""
    output = [tuple(map(float, p)) for p in subject]
    clip = [tuple(map(float, p)) for p in clip]
    for index in range(len(clip)):
        if not output:
            break
        a = clip[index]
        b = clip[(index + 1) % len(clip)]
        current = output
        output = []
        previous = current[-1]
        for point in current:
            if _inside(point, a, b):
                if not _inside(previous, a, b):
                    output.append(_line_intersection(previous, point, a, b))
                output.append(point)
            elif _inside(previous, a, b):
                output.append(_line_intersection(previous, point, a, b))
            previous = point
    return output


def clip_halfplane(subject, a, b) -> list[tuple[float, float]]:
    """Keep the part of ``subject`` left of the directed line a->b."""
    current = [tuple(map(float, p)) for p in subject]
    if not current:
        return []
    output = []
    previous = current[-1]
    for point in current:
        if _inside(point, a, b):
            if not _inside(previous, a, b):
                output.append(_line_intersection(previous, point, a, b))
            output.append(point)
        elif _inside(previous, a, b):
            output.append(_line_intersection(previous, point, a, b))
        previous = point
    return output


def convex_hull(points) -> list[tuple[float, float]]:
    pts = sorted({(float(x), float(y)) for x, y in points})
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return ((a[0] - o[0]) * (b[1] - o[1])
                - (a[1] - o[1]) * (b[0] - o[0]))

    lower = []
    for point in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    upper = []
    for point in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return lower[:-1] + upper[:-1]


def tangent_points(point, center, radius: float) -> list[tuple[float, float]]:
    """Tangency points from an external point to a circle."""
    point = np.asarray(point, float)
    center = np.asarray(center, float)
    delta = point - center
    d = float(np.linalg.norm(delta))
    r = float(radius)
    if d <= r + 1e-12:
        return []
    base = center + (r * r / (d * d)) * delta
    h = r * math.sqrt(d * d - r * r) / d
    perp = np.array([-delta[1], delta[0]]) / d
    p1 = base + h * perp
    p2 = base - h * perp
    return [(float(p1[0]), float(p1[1])), (float(p2[0]), float(p2[1]))]


def sector_polygon(center, radius: float, theta1: float, theta2: float,
                   segments: int = 120) -> list[tuple[float, float]]:
    """CCW sector polygon; angles in degrees."""
    cx, cy = float(center[0]), float(center[1])
    a0 = math.radians(float(theta1))
    a1 = math.radians(float(theta2))
    if a1 < a0:
        a0, a1 = a1, a0
    angles = np.linspace(a0, a1, max(8, int(segments)))
    points = [(cx, cy)]
    points += [(cx + float(radius) * math.cos(a),
                cy + float(radius) * math.sin(a)) for a in angles]
    return points


def polygon_of_object(obj: dict, objects: dict[str, dict]) -> list[tuple[float, float]]:
    """Return a polygon approximation for a scene object."""
    kind = str(obj.get("type") or "").lower()
    if kind == "circle":
        return circle_polygon(obj["center"], float(obj["r"]))
    if kind == "polygon":
        return [tuple(map(float, p)) for p in obj.get("points") or obj.get("xy") or []]
    if kind == "sector":
        return sector_polygon(obj["center"], float(obj["r"]),
                              float(obj.get("theta1", 0.0)),
                              float(obj.get("theta2", 360.0)))
    if kind == "intersection":
        # clip_polygon expects CCW clips; an intersection object may be built
        # from polygons authored in either winding.
        parts = [orient_ccw(polygon_of_object(objects[ref], objects))
                 for ref in obj.get("of") or []]
        if not parts:
            return []
        result = parts[0]
        for clip in parts[1:]:
            result = clip_polygon(result, clip)
            if len(result) < 3:
                return []
        return result
    if kind == "union":
        loops = union_objects(obj.get("of") or [], objects)
        if len(loops) != 1:
            raise ValueError("union object has multiple pieces; use it as a region")
        return loops[0]
    if kind == "difference":
        loops = difference_objects(obj.get("of") or [], objects)
        if len(loops) != 1 or signed_area(loops[0]) < 0:
            raise ValueError(
                "difference object has holes or multiple pieces; "
                "use it as a region")
        return loops[0]
    raise ValueError(f"object type {kind!r} has no polygon approximation")


def intersect_objects(refs, objects: dict[str, dict]) -> list[tuple[float, float]]:
    # clip_polygon expects a CCW clip; callers may author either winding.
    parts = [orient_ccw(polygon_of_object(objects[ref], objects))
             for ref in refs]
    if not parts:
        return []
    result = parts[0]
    for clip in parts[1:]:
        result = clip_polygon(result, clip)
        if len(result) < 3:
            return []
    return result


def verified_convex_overlap(left, right, reported_area) -> list[tuple[float, float]]:
    """Return a positive intersection only when strict convex boundaries and area agree."""
    try:
        arrays = [np.asarray(points, dtype=float) for points in (left, right)]
        area = np.asarray(reported_area, dtype=float)
    except (TypeError, ValueError):
        return []
    if (area.size != 1 or not 0 < area.item() < math.inf
            or any(points.ndim != 2 or points.shape[1] != 2 or len(points) < 3
                   or not np.isfinite(points).all() for points in arrays)):
        return []

    # Translate before comparing areas to avoid cancellation far from the origin.
    origin = arrays[0][0]
    boundaries = []
    for points in arrays:
        if np.array_equal(points[0], points[-1]):
            points = points[:-1]
        loop = orient_ccw(points - origin)
        hull = convex_hull(loop)
        if len(hull) < 3 or len(hull) != len(loop):
            return []
        first = loop.index(hull[0])
        if loop[first:] + loop[:first] != hull:
            return []
        boundaries.append(hull)

    intersection = clip_polygon(*boundaries)
    calculated = polygon_area(intersection)
    if not (calculated > 0 and math.isclose(calculated, area.item(), rel_tol=1e-8)):
        return []
    return [(float(x + origin[0]), float(y + origin[1])) for x, y in intersection]


def ring_sites(center, ring_radius: float, n: int,
               start_angle: float = 90.0) -> list[tuple[float, float]]:
    """One centre site plus ``n`` equally spaced sites on a circle."""
    cx, cy = float(center[0]), float(center[1])
    count = int(n)
    if count < 1:
        raise ValueError("ring_sites needs n >= 1")
    sites = [(cx, cy)]
    for index in range(count):
        angle = math.radians(float(start_angle) + 360.0 * index / count)
        sites.append((cx + float(ring_radius) * math.cos(angle),
                      cy + float(ring_radius) * math.sin(angle)))
    return sites


def _is_convex_loop(loop) -> bool:
    scale = 0.0
    for x, y in loop:
        scale = max(scale, abs(x), abs(y))
    tolerance = 1e-9 * max(1.0, scale) ** 2
    count = len(loop)
    for index in range(count):
        ax, ay = loop[index]
        bx, by = loop[(index + 1) % count]
        cx, cy = loop[(index + 2) % count]
        cross = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
        if cross < -tolerance:
            return False
    return True


def voronoi_cells(sites, boundary, *, min_area: float = 0.0):
    """Voronoi cells of ``sites`` clipped to a convex ``boundary`` polygon.

    Returns ``[(site_index, cell), ...]`` in site order.  The boundary is
    re-oriented to CCW because sequential half-plane clipping assumes it.
    """
    boundary = [tuple(map(float, p)) for p in boundary]
    if len(boundary) < 3:
        raise ValueError("voronoi_cells needs a polygon boundary")
    boundary = orient_ccw(boundary)
    if not _is_convex_loop(boundary):
        raise ValueError("voronoi_cells needs a convex boundary polygon")
    sites = [(float(x), float(y)) for x, y in sites]
    span = max([1.0]
               + [abs(x) for x, _ in sites + boundary]
               + [abs(y) for _, y in sites + boundary])
    for index, site in enumerate(sites):
        for other in sites[index + 1:]:
            if math.hypot(site[0] - other[0],
                          site[1] - other[1]) <= 1e-9 * span:
                raise ValueError("voronoi_cells needs distinct sites")
    cells = []
    for index, site in enumerate(sites):
        cell = list(boundary)
        for other_index, other in enumerate(sites):
            if other_index == index:
                continue
            mx = 0.5 * (site[0] + other[0])
            my = 0.5 * (site[1] + other[1])
            dx, dy = other[0] - site[0], other[1] - site[1]
            # Rotating (dx, dy) by +90 deg puts this site left of a->b.
            cell = clip_halfplane(cell, (mx, my), (mx - dy, my + dx))
            if len(cell) < 3:
                break
        if len(cell) >= 3:
            cell = _dedupe_loop(cell)
        if len(cell) >= 3 and polygon_area(cell) > min_area:
            cells.append((index, cell))
    return cells


def _angle_deg(point, center) -> float:
    return math.degrees(math.atan2(float(point[1]) - float(center[1]),
                                   float(point[0]) - float(center[0])))


def angle_in_arc(angle, theta1, theta2, tolerance: float = 1e-9) -> bool:
    """Whether an angle (degrees) lies on the CCW arc theta1 -> theta2."""
    start = float(theta1) % 360.0
    span = (float(theta2) - float(theta1)) % 360.0
    if span < tolerance:
        span = 360.0
    delta = (float(angle) - start) % 360.0
    return delta <= span + tolerance


def arc_arc_intersections(arc1, arc2):
    """Intersections of two circular arcs.

    Each arc is ``(center, radius, theta1, theta2)`` with angles in degrees,
    sweeping CCW from ``theta1`` to ``theta2``.
    """
    c1, r1, a1, b1 = arc1
    c2, r2, a2, b2 = arc2
    points = circle_circle_intersections(c1, r1, c2, r2)
    return [point for point in points
            if angle_in_arc(_angle_deg(point, c1), a1, b1)
            and angle_in_arc(_angle_deg(point, c2), a2, b2)]


def arc_line_intersections(p0, p1, center, radius: float,
                           theta1: float, theta2: float,
                           *, segment: bool = False):
    """Intersections of a line/segment with one circular arc."""
    points = line_circle_intersections(p0, p1, center, radius,
                                       segment=segment)
    return [point for point in points
            if angle_in_arc(_angle_deg(point, center), theta1, theta2)]


def offset_polygon(points, distance: float):
    """Offset a convex CCW polygon outward (positive) or inward (negative).

    Edges are moved along their outward normals and adjacent offset lines are
    intersected.  Non-convex polygons and collapses are rejected.
    """
    loop = orient_ccw(points)
    if len(loop) < 3:
        raise ValueError("offset_polygon needs a polygon")
    if not _is_convex_loop(loop):
        raise ValueError("offset_polygon needs a convex polygon")
    distance = float(distance)
    count = len(loop)
    lines = []
    for index in range(count):
        ax_, ay_ = loop[index]
        bx_, by_ = loop[(index + 1) % count]
        dx, dy = bx_ - ax_, by_ - ay_
        length = math.hypot(dx, dy)
        if length < 1e-12:
            raise ValueError("offset_polygon has a zero-length edge")
        # CCW polygon: the outward normal is (dy, -dx).
        nx, ny = dy / length, -dx / length
        lines.append(((ax_ + nx * distance, ay_ + ny * distance),
                      (bx_ + nx * distance, by_ + ny * distance)))
    result = []
    for index in range(count):
        prev = lines[index - 1]
        current = lines[index]
        point = line_line_intersection(prev[0], prev[1], current[0], current[1])
        if point is None:
            point = current[0]
        result.append((float(point[0]), float(point[1])))
    if polygon_area(result) < 1e-12:
        raise ValueError("offset_polygon collapsed to zero area")
    for index in range(len(result)):
        a = result[index]
        b = result[(index + 1) % len(result)]
        c = result[(index + 2) % len(result)]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cross < -1e-9:
            raise ValueError("offset_polygon produced a self-intersection")
    return result


def line_line_intersection(p0, p1, q0, q1):
    """Intersection of two infinite lines; returns None when parallel."""
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    q0 = np.asarray(q0, float)
    q1 = np.asarray(q1, float)
    r = p1 - p0
    s = q1 - q0
    denom = r[0] * s[1] - r[1] * s[0]
    if abs(denom) < 1e-12:
        return None
    t = ((q0[0] - p0[0]) * s[1] - (q0[1] - p0[1]) * s[0]) / denom
    point = p0 + t * r
    return float(point[0]), float(point[1])


def circumcircle(a, b, c):
    """Circle through three points; returns (center, radius) or None."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    c = np.asarray(c, float)
    d = 2.0 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1])
               + c[0] * (a[1] - b[1]))
    if abs(d) < 1e-12:
        return None
    aa = float(a @ a)
    bb = float(b @ b)
    cc = float(c @ c)
    ux = (aa * (b[1] - c[1]) + bb * (c[1] - a[1])
          + cc * (a[1] - b[1])) / d
    uy = (aa * (c[0] - b[0]) + bb * (a[0] - c[0])
          + cc * (b[0] - a[0])) / d
    center = (float(ux), float(uy))
    radius = float(np.linalg.norm(a - np.asarray(center)))
    return center, radius


def bbox(points):
    pts = np.asarray(points, float)
    return (float(pts[:, 0].min()), float(pts[:, 1].min()),
            float(pts[:, 0].max()), float(pts[:, 1].max()))


def farthest_pair(points):
    """Return ``((p, q), distance)`` for the farthest vertex pair.

    Claims such as "the farthest pair AB" must be derived from the polygon,
    not hand-placed, or the marked segment can be shorter than another
    diagonal.
    """
    pts = [(float(x), float(y)) for x, y in points]
    best = None
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            distance = math.hypot(pts[i][0] - pts[j][0],
                                  pts[i][1] - pts[j][1])
            if best is None or distance > best[1]:
                best = ((pts[i], pts[j]), float(distance))
    if best is None:
        raise ValueError("farthest_pair needs at least two points")
    return best


def line_circle_intersections(p0, p1, center, radius: float,
                              *, segment: bool = False):
    """Intersections of a line (or segment) with a circle, ordered along it.

    ``segment=True`` keeps only points between ``p0`` and ``p1``; the default
    treats the line as infinite.
    """
    dx = float(p1[0]) - float(p0[0])
    dy = float(p1[1]) - float(p0[1])
    fx = float(p0[0]) - float(center[0])
    fy = float(p0[1]) - float(center[1])
    a = dx * dx + dy * dy
    if a < 1e-15:
        return []
    b = 2.0 * (fx * dx + fy * dy)
    c = fx * fx + fy * fy - float(radius) ** 2
    disc = b * b - 4.0 * a * c
    if disc < -1e-9:
        return []
    disc = max(0.0, disc)
    root = math.sqrt(disc)
    ts = [(-b - root) / (2.0 * a)]
    if root > 1e-9:
        ts.append((-b + root) / (2.0 * a))
    points = []
    for t in ts:
        if segment and not (-1e-9 <= t <= 1.0 + 1e-9):
            continue
        points.append((float(p0[0]) + t * dx, float(p0[1]) + t * dy))
    return points


def perpendicular_foot(point, p0, p1) -> tuple[float, float]:
    """Foot of the perpendicular from ``point`` to the line through p0/p1."""
    dx = float(p1[0]) - float(p0[0])
    dy = float(p1[1]) - float(p0[1])
    denom = dx * dx + dy * dy
    if denom < 1e-15:
        return float(p0[0]), float(p0[1])
    t = ((float(point[0]) - float(p0[0])) * dx
         + (float(point[1]) - float(p0[1])) * dy) / denom
    return float(p0[0]) + t * dx, float(p0[1]) + t * dy


class BooleanGeometryError(ValueError):
    """Raised when a boolean result cannot be represented as simple loops."""


def _dot(a, b) -> float:
    return float(a[0] * b[0] + a[1] * b[1])


def _cross(a, b) -> float:
    return float(a[0] * b[1] - a[1] * b[0])


def point_in_polygon(point, polygon, *, boundary: bool = True,
                     eps: float = 1e-9) -> bool:
    """Even-odd containment; ``boundary`` decides points lying on an edge."""
    points = [(float(x), float(y)) for x, y in polygon]
    if len(points) < 3:
        return False
    x, y = float(point[0]), float(point[1])
    inside = False
    count = len(points)
    for index in range(count):
        x1, y1 = points[index]
        x2, y2 = points[(index + 1) % count]
        if (min(x1, x2) - eps <= x <= max(x1, x2) + eps
                and min(y1, y2) - eps <= y <= max(y1, y2) + eps):
            if abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) <= eps:
                return boundary
        if (y1 > y) != (y2 > y):
            x_cross = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_cross:
                inside = not inside
    return inside


def _edge_cut_params(p0, p1, q0, q1, eps: float = 1e-9):
    """Return (t, u) pairs where edge p and edge q meet (collinear included)."""
    r = (float(p1[0]) - float(p0[0]), float(p1[1]) - float(p0[1]))
    s = (float(q1[0]) - float(q0[0]), float(q1[1]) - float(q0[1]))
    qp = (float(q0[0]) - float(p0[0]), float(q0[1]) - float(p0[1]))
    denom = _cross(r, s)
    if abs(denom) > 1e-12:
        t = _cross(qp, s) / denom
        u = _cross(qp, r) / denom
        if -eps <= t <= 1.0 + eps and -eps <= u <= 1.0 + eps:
            return [(min(1.0, max(0.0, t)), min(1.0, max(0.0, u)))]
        return []
    if abs(_cross(qp, r)) > 1e-9:
        return []
    rr = _dot(r, r)
    ss = _dot(s, s)
    if rr < 1e-15 or ss < 1e-15:
        return []
    cuts = []
    for point in (q0, q1):
        t = _dot((float(point[0]) - float(p0[0]),
                  float(point[1]) - float(p0[1])), r) / rr
        if eps < t < 1.0 - eps:
            cuts.append((t, 0.0))
    for point in (p0, p1):
        u = _dot((float(point[0]) - float(q0[0]),
                  float(point[1]) - float(q0[1])), s) / ss
        if eps < u < 1.0 - eps:
            cuts.append((0.0, u))
    return cuts


def _split_edges(polygon, cuts) -> list:
    points = [(float(x), float(y)) for x, y in polygon]
    segments = []
    count = len(points)
    for index in range(count):
        p0 = points[index]
        p1 = points[(index + 1) % count]
        params = sorted({0.0, 1.0} | {float(t) for t in cuts[index]})
        for t0, t1 in zip(params, params[1:]):
            if t1 - t0 <= 1e-9:
                continue
            segments.append((_lerp(p0, p1, t0), _lerp(p0, p1, t1)))
    return segments


def _lerp(p0, p1, t):
    return (float(p0[0]) + t * (float(p1[0]) - float(p0[0])),
            float(p0[1]) + t * (float(p1[1]) - float(p0[1])))


def _segment_key(point):
    return (round(float(point[0]), 7), round(float(point[1]), 7))


def _dedupe_segments(segments):
    seen = set()
    unique = []
    for p, q in segments:
        key = (_segment_key(p), _segment_key(q))
        reverse = (_segment_key(q), _segment_key(p))
        if key in seen or reverse in seen:
            continue
        seen.add(key)
        unique.append((p, q))
    return unique


def _dedupe_loop(loop):
    cleaned = []
    for point in loop:
        if not cleaned or _segment_key(point) != _segment_key(cleaned[-1]):
            cleaned.append(point)
    if len(cleaned) >= 2 and _segment_key(cleaned[0]) == _segment_key(cleaned[-1]):
        cleaned.pop()
    # Drop collinear midpoints with a scale-aware tolerance; an absolute
    # threshold decimates genuinely small geometry.
    scale = max([abs(value) for point in cleaned for value in point] or [1.0])
    collinear = 1e-10 * max(scale, 1e-9) ** 2
    changed = True
    while changed and len(cleaned) >= 3:
        changed = False
        kept = []
        count = len(cleaned)
        for index in range(count):
            prev = cleaned[index - 1]
            cur = cleaned[index]
            nxt = cleaned[(index + 1) % count]
            if abs((cur[0] - prev[0]) * (nxt[1] - cur[1])
                   - (cur[1] - prev[1]) * (nxt[0] - cur[0])) <= collinear:
                changed = True
                continue
            kept.append(cur)
        cleaned = kept
    return cleaned


def _stitch_segments(segments):
    segments = _dedupe_segments(segments)
    buckets: dict[tuple[float, float], list[int]] = {}
    for index, (p, _) in enumerate(segments):
        buckets.setdefault(_segment_key(p), []).append(index)
    used = [False] * len(segments)
    loops = []
    for start in range(len(segments)):
        if used[start]:
            continue
        used[start] = True
        first = segments[start][0]
        loop = [first, segments[start][1]]
        current = segments[start][1]
        closed = False
        while True:
            if _segment_key(current) == _segment_key(first):
                closed = True
                break
            candidates = [i for i in buckets.get(_segment_key(current), [])
                          if not used[i]]
            if not candidates:
                break
            nxt = candidates[0]
            used[nxt] = True
            current = segments[nxt][1]
            loop.append(current)
        if not closed:
            continue
        loop = _dedupe_loop(loop)
        if len(loop) >= 3 and polygon_area(loop) > 1e-9:
            loops.append(loop)
    return loops


def polygon_boolean(a, b, op: str) -> list:
    """Boolean of two simple polygons; returns a list of closed loops.

    ``op`` is ``union``, ``intersection`` or ``difference`` (a minus b).
    Difference can return an outer CCW loop plus CW hole loops.
    """
    op = str(op).lower()
    if op not in {"union", "intersection", "difference"}:
        raise ValueError(f"unknown polygon boolean op {op!r}")
    a = orient_ccw(a)
    b = orient_ccw(b)
    if len(a) < 3:
        return [b] if op == "union" and len(b) >= 3 else []
    if len(b) < 3:
        return [a] if op in {"union", "difference"} else []

    cuts_a = [set() for _ in a]
    cuts_b = [set() for _ in b]
    crossing = False
    for i in range(len(a)):
        a0 = a[i]
        a1 = a[(i + 1) % len(a)]
        for j in range(len(b)):
            b0 = b[j]
            b1 = b[(j + 1) % len(b)]
            for t, u in _edge_cut_params(a0, a1, b0, b1):
                # Endpoint hits still mean the boundaries meet; they must not
                # fall through to the containment branch.
                crossing = True
                if 1e-9 < t < 1.0 - 1e-9:
                    cuts_a[i].add(t)
                if 1e-9 < u < 1.0 - 1e-9:
                    cuts_b[j].add(u)
    if not crossing:
        a_in_b = all(point_in_polygon(v, b, boundary=True) for v in a)
        b_in_a = all(point_in_polygon(v, a, boundary=True) for v in b)
        if a_in_b and b_in_a:
            return [] if op == "difference" else [a]
        if a_in_b:
            if op == "intersection":
                return [a]
            if op == "union":
                return [b]
            return []
        if b_in_a:
            if op == "intersection":
                return [b]
            if op == "union":
                return [a]
            return [a, list(reversed(b))]
        if op == "intersection":
            return []
        if op == "union":
            return [a, b]
        return [a]

    segments = []
    for p, q in _split_edges(a, cuts_a):
        if point_in_polygon(((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0),
                            b, boundary=True):
            if op == "intersection":
                segments.append((p, q))
        elif op in {"union", "difference"}:
            segments.append((p, q))
    for p, q in _split_edges(b, cuts_b):
        inside = point_in_polygon(
            ((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0), a, boundary=True)
        if op == "intersection" and inside:
            segments.append((p, q))
        elif op == "union" and not inside:
            segments.append((p, q))
        elif op == "difference" and inside:
            segments.append((q, p))
    return _stitch_segments(segments)


def union_objects(refs, objects: dict[str, dict]) -> list:
    parts = [polygon_of_object(objects[ref], objects) for ref in refs]
    if not parts:
        return []
    loops = [parts[0]]
    for part in parts[1:]:
        merged = []
        for loop in loops:
            merged.extend(polygon_boolean(loop, part, "union"))
        loops = merged
    return loops


def difference_objects(refs, objects: dict[str, dict]) -> list:
    refs = list(refs)
    if not refs:
        return []
    first = objects[refs[0]]
    if str(first.get("type") or "").lower() == "difference":
        loops = difference_objects(first.get("of") or [], objects)
    else:
        loops = [polygon_of_object(first, objects)]
    for ref in refs[1:]:
        cutter = polygon_of_object(objects[ref], objects)
        cutter_area = polygon_area(cutter)
        outers = [loop for loop in loops if signed_area(loop) >= 0]
        holes = [loop for loop in loops if signed_area(loop) < 0]
        # A cutter wholly inside an existing hole changes nothing.
        inside_hole = False
        for hole in holes:
            inter = polygon_boolean(hole, cutter, "intersection")
            if abs(sum(polygon_area(loop) for loop in inter)
                   - cutter_area) <= 1e-9 * max(cutter_area, 1.0):
                inside_hole = True
                break
        if inside_hole:
            continue
        kept_holes = []
        for hole in holes:
            inter = polygon_boolean(hole, cutter, "intersection")
            area_inter = sum(polygon_area(loop) for loop in inter)
            hole_area = polygon_area(hole)
            if area_inter <= 1e-12:
                kept_holes.append(hole)
            elif abs(area_inter - hole_area) <= 1e-9 * max(hole_area, 1.0):
                # The cutter covers this hole; dropping it is correct.
                continue
            else:
                raise BooleanGeometryError(
                    "cutter intersects a hole; split the difference")
        remaining = []
        for loop in outers:
            remaining.extend(polygon_boolean(loop, cutter, "difference"))
        loops = remaining + kept_holes
    return loops
