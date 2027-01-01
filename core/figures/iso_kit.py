"""Zero-dependency 2.5D isometric projection, 2D orthographic sub-panel, and 3D geometry audit kit.

Designed for Flat-3D (2.5D matte isometric HTML + SVG + KaTeX) scientific mechanism figures.
Inspired by MIT-licensed ``wheresryan22/anatomy`` (``iso-kit.mjs`` + ``audit.mjs``), adapted
for academic modeling papers with live CSS palette tokens (``var(--c1..--c6)``), unified
global canvas coordinates, and Figure Workbench 2D flat editing compatibility.
"""

from __future__ import annotations

import hashlib
import html as _html
import json
import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

Point2 = tuple[float, float]
Point3 = tuple[float, float, float]
Point3Ref = Point3 | str

DEFAULT_AZIMUTH = 45.0
DEFAULT_ELEVATION = 30.0
_EPS = 1e-6


def is_draft_cli() -> bool:
    """Return True when the current builder invocation requested clay/grey-box draft mode (``--draft`` or ``NMA_ISO_DRAFT=1``)."""
    return ("--draft" in sys.argv[1:]) or (os.environ.get("NMA_ISO_DRAFT", "").strip().lower() in ("1", "true", "yes"))

# Palette tokens mapped to runtime CSS custom properties with crisp publication fallbacks.
_TONE_CSS: dict[str, dict[str, str]] = {
    "c1": {
        "top": "var(--c1-soft, #EFF6FF)",
        "light": "var(--c1-light, #BFDBFE)",
        "mid": "var(--c1-mid, #60A5FA)",
        "dark": "var(--c1-dark, #1E3A8A)",
        "solid": "var(--c1, #2563EB)",
        "ink": "var(--c1-ink, #1E3A8A)",
    },
    "c2": {
        "top": "var(--c2-soft, #FEF2F2)",
        "light": "var(--c2-light, #FECACA)",
        "mid": "var(--c2-mid, #F87171)",
        "dark": "var(--c2-dark, #991B1B)",
        "solid": "var(--c2, #E64B35)",
        "ink": "var(--c2-ink, #991B1B)",
    },
    "c3": {
        "top": "var(--c3-soft, #F0FDFA)",
        "light": "var(--c3-light, #99F6E4)",
        "mid": "var(--c3-mid, #2DD4BF)",
        "dark": "var(--c3-dark, #115E59)",
        "solid": "var(--c3, #0D9488)",
        "ink": "var(--c3-ink, #115E59)",
    },
    "c4": {
        "top": "var(--c4-soft, #FFFBEB)",
        "light": "var(--c4-light, #FDE68A)",
        "mid": "var(--c4-mid, #FBBF24)",
        "dark": "var(--c4-dark, #92400E)",
        "solid": "var(--c4, #D97706)",
        "ink": "var(--c4-ink, #92400E)",
    },
    "c5": {
        "top": "var(--c5-soft, #F5F3FF)",
        "light": "var(--c5-light, #DDD6FE)",
        "mid": "var(--c5-mid, #A78BFA)",
        "dark": "var(--c5-dark, #5B21B6)",
        "solid": "var(--c5, #7C3AED)",
        "ink": "var(--c5-ink, #5B21B6)",
    },
    "c6": {
        "top": "var(--c6-soft, #FDF2F8)",
        "light": "var(--c6-light, #FBCFE8)",
        "mid": "var(--c6-mid, #F472B6)",
        "dark": "var(--c6-dark, #9D174D)",
        "solid": "var(--c6, #DB2777)",
        "ink": "var(--c6-ink, #9D174D)",
    },
    "neutral": {
        "top": "#F8FAFC",
        "light": "#E2E8F0",
        "mid": "#CBD5E1",
        "dark": "#94A3B8",
        "solid": "#64748B",
        "ink": "#334155",
    },
    "slate": {
        "top": "#F1F5F9",
        "light": "#CBD5E1",
        "mid": "#94A3B8",
        "dark": "#475569",
        "solid": "#475569",
        "ink": "#1E293B",
    },
}


def tone_css(tone: str, role: str = "solid") -> str:
    """Resolve a semantic palette tone (``c1``..``c6``, ``neutral``, ``slate``) to a CSS color token."""
    key = str(tone or "c1").strip().lower()
    if key in _TONE_CSS:
        return _TONE_CSS[key].get(role, _TONE_CSS[key]["solid"])
    return str(tone)


def _fmt(v: float) -> str:
    val = round(float(v), 1)
    if val == 0.0:
        return "0"
    txt = f"{val:.1f}"
    return txt[:-2] if txt.endswith(".0") else txt


def _pts_attr(pts: Sequence[Point2]) -> str:
    return " ".join(f"{_fmt(x)},{_fmt(y)}" for x, y in pts)


def _path_d(pts: Sequence[Point2], closed: bool = False) -> str:
    if not pts:
        return ""
    parts = [f"M{_fmt(pts[0][0])} {_fmt(pts[0][1])}"]
    parts.extend(f"L{_fmt(x)} {_fmt(y)}" for x, y in pts[1:])
    if closed:
        parts.append("Z")
    return "".join(parts)


def _signed_area(ring: Sequence[Point2]) -> float:
    area = 0.0
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        area += x0 * y1 - x1 * y0
    return 0.5 * area


def _ensure_ccw(ring: Sequence[Point2]) -> list[Point2]:
    pts = [(float(x), float(y)) for x, y in ring]
    if len(pts) >= 3 and _signed_area(pts) < 0.0:
        pts.reverse()
    return pts


def rounded_rect_ring(x: float, y: float, w: float, d: float, r: float = 0.0, steps: int = 5) -> list[Point2]:
    """Return a CCW 2D floor polygon for an axis-aligned rectangle (optionally rounded)."""
    rad = max(0.0, min(float(r), 0.5 * w, 0.5 * d))
    if rad <= 1e-6:
        return [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]
    corners = (
        (x + w - rad, y + rad, -90.0),
        (x + w - rad, y + d - rad, 0.0),
        (x + rad, y + d - rad, 90.0),
        (x + rad, y + rad, 180.0),
    )
    out: list[Point2] = []
    cnt = max(2, int(steps))
    for cx, cy, start_deg in corners:
        for s in range(cnt + 1):
            ang = math.radians(start_deg + 90.0 * s / cnt)
            out.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return out


def circle_ring(cx: float, cy: float, radius: float, steps: int = 36) -> list[Point2]:
    """Return a CCW 2D circle polygon."""
    n = max(12, int(steps))
    return [
        (cx + radius * math.cos(2.0 * math.pi * i / n), cy + radius * math.sin(2.0 * math.pi * i / n))
        for i in range(n)
    ]


def _vec3_sub(a: Point3, b: Point3) -> Point3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec3_add(a: Point3, b: Point3) -> Point3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vec3_scale(a: Point3, s: float) -> Point3:
    return (a[0] * s, a[1] * s, a[2] * s)


def _vec3_dot(a: Point3, b: Point3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vec3_cross(a: Point3, b: Point3) -> Point3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vec3_norm(a: Point3) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _vec3_unit(a: Point3) -> Point3:
    n = _vec3_norm(a)
    if n < 1e-9:
        return (0.0, 0.0, 1.0)
    return (a[0] / n, a[1] / n, a[2] / n)


def reflect_2d(incident: Point2, normal: Point2) -> Point2:
    """Compute exact 2D mirror reflection vector given incoming direction toward mirror and outward normal."""
    nx, ny = normal
    nlen = math.hypot(nx, ny) or 1.0
    nx, ny = nx / nlen, ny / nlen
    ix, iy = incident
    ilen = math.hypot(ix, iy) or 1.0
    ix, iy = ix / ilen, iy / ilen
    dot_in = ix * nx + iy * ny
    return (ix - 2.0 * dot_in * nx, iy - 2.0 * dot_in * ny)


def _point_in_poly_2d(px: float, py: float, poly: Sequence[Point2]) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > py) != (y1 > py):
            x_int = x0 + (py - y0) * (x1 - x0) / ((y1 - y0) or 1e-12)
            if px < x_int:
                inside = not inside
    return inside


def _dist_point_to_seg_2d(px: float, py: float, a: Point2, b: Point2) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    if l2 <= 1e-12:
        return math.hypot(px - a[0], py - a[1])
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / l2))
    return math.hypot(px - (a[0] + t * dx), py - (a[1] + t * dy))


def _poly_signed_distance(px: float, py: float, poly: Sequence[Point2]) -> float:
    """Return signed 2D distance to polygon boundary (negative = strictly inside)."""
    best = 1e9
    n = len(poly)
    for i in range(n):
        d = _dist_point_to_seg_2d(px, py, poly[i], poly[(i + 1) % n])
        if d < best:
            best = d
    return -best if _point_in_poly_2d(px, py, poly) else best


def _segs_strictly_intersect_2d(a0: Point2, a1: Point2, b0: Point2, b1: Point2) -> bool:
    def _orient(p: Point2, q: Point2, r: Point2) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    o1 = _orient(a0, a1, b0)
    o2 = _orient(a0, a1, b1)
    o3 = _orient(b0, b1, a0)
    o4 = _orient(b0, b1, a1)
    return (o1 * o2 < -1e-6) and (o3 * o4 < -1e-6)


@dataclass
class IsoCamera:
    """Unified orthographic 2.5D isometric camera mapping world ``(x, y, z)`` -> global canvas ``(sx, sy)``."""

    origin: Point2 = (300.0, 280.0)
    scale: float = 1.0
    azimuth: float = DEFAULT_AZIMUTH
    elevation: float = DEFAULT_ELEVATION

    def _trig(self) -> tuple[float, float, float, float]:
        a = math.radians(self.azimuth)
        e = math.radians(self.elevation)
        return math.sin(a), math.cos(a), math.sin(e), math.cos(e)

    @property
    def toward_viewer(self) -> Point2:
        sin_a, cos_a, _, _ = self._trig()
        return (cos_a, sin_a)

    def project(self, pt: Point3) -> Point2:
        x, y, z = float(pt[0]), float(pt[1]), float(pt[2])
        sin_a, cos_a, sin_e, cos_e = self._trig()
        ox, oy = self.origin
        sx = ox + (x * sin_a - y * cos_a) * self.scale
        sy = oy + ((x * cos_a + y * sin_a) * sin_e - z * cos_e) * self.scale
        return (sx, sy)

    def depth_of(self, pt: Point3) -> float:
        x, y, z = float(pt[0]), float(pt[1]), float(pt[2])
        sin_a, cos_a, sin_e, cos_e = self._trig()
        return (x * cos_a + y * sin_a) * cos_e + z * sin_e

    def screen_x_normal(self, nx: float, ny: float) -> float:
        sin_a, cos_a, _, _ = self._trig()
        return nx * sin_a - ny * cos_a

    def fit(
        self,
        points: Sequence[Point3],
        region: tuple[float, float, float, float],
        *,
        pad: float = 24.0,
    ) -> None:
        """Auto-compute ``origin`` and ``scale`` so all 3D points fit cleanly inside ``region=(x, y, w, h)``.

        When exactly 2 points ``[min_pt, max_pt]`` are supplied, they are automatically expanded into all
        8 corners of the 3D bounding box so isometric horizontal span is always computed accurately.
        """
        if not points:
            return
        eff_points: list[Point3] = [(float(p[0]), float(p[1]), float(p[2])) for p in points]
        if len(eff_points) == 2:
            (x0, y0, z0), (x1, y1, z1) = eff_points
            eff_points = [
                (x, y, z)
                for x in (min(x0, x1), max(x0, x1))
                for y in (min(y0, y1), max(y0, y1))
                for z in (min(z0, z1), max(z0, z1))
            ]
        rx, ry, rw, rh = region
        sin_a, cos_a, sin_e, cos_e = self._trig()
        ux = [p[0] * sin_a - p[1] * cos_a for p in eff_points]
        uy = [(p[0] * cos_a + p[1] * sin_a) * sin_e - p[2] * cos_e for p in eff_points]
        min_u, max_u = min(ux), max(ux)
        min_v, max_v = min(uy), max(uy)
        span_u = max(1e-3, max_u - min_u)
        span_v = max(1e-3, max_v - min_v)
        avail_w = max(20.0, rw - 2.0 * pad)
        avail_h = max(20.0, rh - 2.0 * pad)
        self.scale = min(avail_w / span_u, avail_h / span_v)
        mid_u = 0.5 * (min_u + max_u)
        mid_v = 0.5 * (min_v + max_v)
        self.origin = (
            rx + 0.5 * rw - mid_u * self.scale,
            ry + 0.5 * rh - mid_v * self.scale,
        )


@dataclass
class SolidRecord:
    """3D solid footprint & elevation record used for topological depth sorting and static geometry auditing."""

    name: str
    ring_xy: list[Point2]
    z0: float
    z1: float
    role: str = "solid"  # solid | fixed | floating | ghost | ambient
    group: str = ""
    support: tuple[str, ...] = ()
    allow_overlap: tuple[str, ...] = ()
    allow_cantilever: bool = False
    is_circle: bool = False
    circle_center: Point2 = (0.0, 0.0)
    circle_radius: float = 0.0
    custom_center: Point3 | None = None

    @property
    def bbox_xy(self) -> tuple[float, float, float, float]:
        xs = [p[0] for p in self.ring_xy]
        ys = [p[1] for p in self.ring_xy]
        return (min(xs), max(xs), min(ys), max(ys))

    @property
    def center3(self) -> Point3:
        if self.custom_center is not None:
            return self.custom_center
        x0, x1, y0, y1 = self.bbox_xy
        return (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (self.z0 + self.z1))

    def anchor_point(self, slot: str = "center") -> Point3:
        """Return a canonical 3D anchor point on this solid (e.g. ``center``, ``top``, ``bottom``, ``front``, ``back``, ``left``, ``right``)."""
        x0, x1, y0, y1 = self.bbox_xy
        cx, cy, cz = self.center3
        key = str(slot or "center").strip().lower()
        mapping: dict[str, Point3] = {
            "center": (cx, cy, cz),
            "top": (cx, cy, self.z1),
            "bottom": (cx, cy, self.z0),
            "bot": (cx, cy, self.z0),
            "left": (x0, cy, cz),
            "x0": (x0, cy, cz),
            "right": (x1, cy, cz),
            "x1": (x1, cy, cz),
            "back": (cx, y0, cz),
            "y0": (cx, y0, cz),
            "front": (cx, y1, cz),
            "y1": (cx, y1, cz),
            "top_front": (cx, y1, self.z1),
            "top_back": (cx, y0, self.z1),
            "top_left": (x0, cy, self.z1),
            "top_right": (x1, cy, self.z1),
            "bot_front": (cx, y1, self.z0),
            "bottom_front": (cx, y1, self.z0),
            "bot_back": (cx, y0, self.z0),
            "bottom_back": (cx, y0, self.z0),
            "bot_left": (x0, cy, self.z0),
            "bottom_left": (x0, cy, self.z0),
            "bot_right": (x1, cy, self.z0),
            "bottom_right": (x1, cy, self.z0),
        }
        if key not in mapping:
            raise ValueError(f"Unknown anchor slot '{slot}' for solid '{self.name}'; expected one of {sorted(mapping)}.")
        return mapping[key]

    def signed_xy_distance(self, px: float, py: float) -> float:
        if self.is_circle:
            return math.hypot(px - self.circle_center[0], py - self.circle_center[1]) - self.circle_radius
        return _poly_signed_distance(px, py, self.ring_xy)

    def contains_3d(self, pt: Point3, *, tol: float = 0.4) -> bool:
        x, y, z = pt
        if z <= self.z0 + tol or z >= self.z1 - tol:
            return False
        x0, x1, y0, y1 = self.bbox_xy
        if x <= x0 + tol or x >= x1 - tol or y <= y0 + tol or y >= y1 - tol:
            return False
        return self.signed_xy_distance(x, y) < -tol

    def distance_to_point_3d(self, pt: Point3) -> float:
        x, y, z = pt
        dz = 0.0
        if z < self.z0:
            dz = self.z0 - z
        elif z > self.z1:
            dz = z - self.z1
        dxy = max(0.0, self.signed_xy_distance(x, y))
        return math.hypot(dxy, dz)


@dataclass
class _SegmentRecord:
    name: str
    start: Point3
    end: Point3
    allow_through: tuple[str, ...] = ()
    attach_start: str | None = None
    attach_end: str | None = None


@dataclass
class _DrawableItem:
    item_id: str
    kind: str  # skeleton | solid | arrow | coil_back | coil_front | field | force | leader
    depth: float
    svg_chunks: list[str]
    screen_points: list[Point2]
    layer: str = "solids"  # skeleton | solids | fields | forces | leaders
    visible_in_final: bool = True
    solid: SolidRecord | None = None
    anchor_solid: str | None = None
    z_bias: float = 0.0
    world_bbox: tuple[float, float, float, float, float, float] | None = None
    allow_through: tuple[str, ...] = ()
    on_top: bool = False


@dataclass
class AuditReport:
    """Result of deterministic 3D + 2D geometric auditing."""

    ok: bool
    issues: list[dict[str, Any]]
    solid_count: int = 0
    segment_count: int = 0

    def to_dict(self, *, html_sha256: str = "") -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": self.ok,
            "solid_count": self.solid_count,
            "segment_count": self.segment_count,
            "issues": self.issues,
        }
        if html_sha256:
            payload["html_sha256"] = html_sha256
        return payload

    def summary(self) -> str:
        if self.ok:
            return f"ISO_AUDIT: PASS ({self.solid_count} solids, {self.segment_count} segments, 0 issues)"
        lines = [f"ISO_AUDIT: FAIL ({len(self.issues)} issues across {self.solid_count} solids)"]
        for iss in self.issues[:10]:
            lines.append(f"  - [{iss.get('code')}] {iss.get('description')}")
        return "\n".join(lines)


def _xy_footprints_overlap(a: SolidRecord, b: SolidRecord, *, tol: float = 0.5) -> bool:
    ax0, ax1, ay0, ay1 = a.bbox_xy
    bx0, bx1, by0, by1 = b.bbox_xy
    if min(ax1, bx1) - max(ax0, bx0) <= tol or min(ay1, by1) - max(ay0, by0) <= tol:
        return False
    if a.is_circle and b.is_circle:
        dist = math.hypot(a.circle_center[0] - b.circle_center[0], a.circle_center[1] - b.circle_center[1])
        return dist < (a.circle_radius + b.circle_radius - tol)
    # Test vertices & edge midpoints of A strictly inside B and vice versa (handles concave U-cores / F-rails accurately).
    for ring_src, target in ((a.ring_xy, b), (b.ring_xy, a)):
        n = len(ring_src)
        for i in range(n):
            p0 = ring_src[i]
            p1 = ring_src[(i + 1) % n]
            if target.signed_xy_distance(p0[0], p0[1]) < -tol:
                return True
            mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            if target.signed_xy_distance(mx, my) < -tol:
                return True
    # Test centroid of intersection box (catches crossed thin bars with no vertices inside each other).
    cx = 0.5 * (max(ax0, bx0) + min(ax1, bx1))
    cy = 0.5 * (max(ay0, by0) + min(ay1, by1))
    if a.signed_xy_distance(cx, cy) < -tol and b.signed_xy_distance(cx, cy) < -tol:
        return True
    # Edge-edge strict crossing check
    na, nb = len(a.ring_xy), len(b.ring_xy)
    for i in range(na):
        a0, a1 = a.ring_xy[i], a.ring_xy[(i + 1) % na]
        for j in range(nb):
            b0, b1 = b.ring_xy[j], b.ring_xy[(j + 1) % nb]
            if _segs_strictly_intersect_2d(a0, a1, b0, b1):
                return True
    return False


def _xy_footprints_touch_or_overlap(a: SolidRecord, b: SolidRecord, *, tol: float = 1.5) -> bool:
    ax0, ax1, ay0, ay1 = a.bbox_xy
    bx0, bx1, by0, by1 = b.bbox_xy
    if min(ax1, bx1) - max(ax0, bx0) < -tol or min(ay1, by1) - max(ay0, by0) < -tol:
        return False
    if _xy_footprints_overlap(a, b, tol=-tol):
        return True
    for p in a.ring_xy:
        if b.signed_xy_distance(p[0], p[1]) <= tol:
            return True
    for p in b.ring_xy:
        if a.signed_xy_distance(p[0], p[1]) <= tol:
            return True
    return False


class IsoScene:
    """Declarative 2.5D isometric scene builder with automatic Painter's Order and 3D geometry auditing."""

    def __init__(
        self,
        width: float = 960.0,
        height: float = 520.0,
        *,
        azimuth: float = DEFAULT_AZIMUTH,
        elevation: float = DEFAULT_ELEVATION,
        origin: Point2 | None = None,
        scale: float = 1.0,
        floor_z: float | None = None,
    ) -> None:
        self.width = float(width)
        self.height = float(height)
        self.camera = IsoCamera(
            origin=origin or (width * 0.34, height * 0.58),
            scale=float(scale),
            azimuth=float(azimuth),
            elevation=float(elevation),
        )
        self.floor_z = floor_z
        self._defs: list[str] = []
        self._items: list[_DrawableItem] = []
        self._solids: dict[str, SolidRecord] = {}
        self._segments: list[_SegmentRecord] = []
        self._anchors: dict[str, Point3] = {}
        self._fit_region_rect: tuple[float, float, float, float] | None = None
        self._grad_counter = 0

    def _next_id(self, prefix: str) -> str:
        self._grad_counter += 1
        return f"iso_{prefix}_{self._grad_counter}"

    def fit_region(
        self,
        points: Sequence[Point3],
        region: tuple[float, float, float, float],
        *,
        pad: float = 24.0,
    ) -> None:
        """Fit camera projection so ``points`` sit neatly inside global rectangle ``(x, y, w, h)``."""
        self._fit_region_rect = (float(region[0]), float(region[1]), float(region[2]), float(region[3]))
        self.camera.fit(points, region, pad=pad)

    def anchor(
        self,
        name: str,
        pt: Point3Ref,
        *,
        dx: float = 0.0,
        dy: float = 0.0,
        dz: float = 0.0,
    ) -> Point3:
        """Register a named 3D skeleton anchor (optionally offset from another anchor or ``part.slot``)."""
        resolved = self.pt(pt, dx=dx, dy=dy, dz=dz)
        key = str(name or "").strip()
        if not key:
            raise ValueError("Anchor name must be non-empty.")
        self._anchors[key] = resolved
        return resolved

    def part_anchor(
        self,
        part_name: str,
        slot: str = "center",
        *,
        dx: float = 0.0,
        dy: float = 0.0,
        dz: float = 0.0,
    ) -> Point3:
        """Return a canonical 3D anchor on an existing solid (``center``, ``top``, ``bottom``, ``front``, ``back``, ``left``, ``right``)."""
        if part_name not in self._solids:
            raise KeyError(f"Unknown solid '{part_name}'. Available solids: {sorted(self._solids)}")
        bx, by, bz = self._solids[part_name].anchor_point(slot)
        return (bx + float(dx), by + float(dy), bz + float(dz))

    def pt(
        self,
        ref: Point3Ref,
        dx: float = 0.0,
        dy: float = 0.0,
        dz: float = 0.0,
    ) -> Point3:
        """Resolve a 3D point from a raw ``(x, y, z)``, registered anchor name, or dotted ``part.slot`` reference."""
        if isinstance(ref, str):
            key = ref.strip()
            if key in self._anchors:
                bx, by, bz = self._anchors[key]
            elif "." in key:
                pname, slot = key.split(".", 1)
                bx, by, bz = self.part_anchor(pname.strip(), slot.strip())
            elif key in self._solids:
                bx, by, bz = self._solids[key].center3
            else:
                raise KeyError(
                    f"Unknown 3D anchor or solid '{ref}'. "
                    f"Registered anchors={sorted(self._anchors)}, solids={sorted(self._solids)}"
                )
        else:
            bx, by, bz = float(ref[0]), float(ref[1]), float(ref[2])
        return (bx + float(dx), by + float(dy), bz + float(dz))

    def project(self, pt: Point3Ref) -> Point2:
        """Project a 3D world point (or anchor name / ``part.slot``) to global canvas ``(sx, sy)`` coordinates."""
        return self.camera.project(self.pt(pt))

    def label_pos(self, pt: Point3Ref, dx: float = 0.0, dy: float = 0.0) -> Point2:
        """Return global ``(left, top)`` canvas position offset from a projected 3D anchor."""
        sx, sy = self.project(pt)
        return (round(sx + dx, 1), round(sy + dy, 1))

    def skeleton_line(
        self,
        name: str,
        start: Point3Ref,
        end: Point3Ref,
        *,
        tone: str = "slate",
        width: float = 1.15,
        dashed: bool = True,
        visible_in_final: bool = False,
    ) -> None:
        """Add a 3D construction/alignment guide line in the ``skeleton`` layer (always shown in clay draft mode)."""
        s3 = self.pt(start)
        e3 = self.pt(end)
        p0 = self.camera.project(s3)
        p1 = self.camera.project(e3)
        col = tone_css(tone, "solid")
        dash_attr = ' stroke-dasharray="5 3.5"' if dashed else ""
        chunks = [
            f'<g data-iso-part="{_html.escape(name, quote=True)}" data-iso-role="skeleton">',
            f'<line x1="{_fmt(p0[0])}" y1="{_fmt(p0[1])}" x2="{_fmt(p1[0])}" y2="{_fmt(p1[1])}" '
            f'style="stroke: {col}" stroke-width="{_fmt(width)}" stroke-linecap="round"{dash_attr} opacity="0.72"/>',
            "</g>",
        ]
        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="skeleton",
                layer="skeleton",
                visible_in_final=bool(visible_in_final),
                depth=-1e6,
                svg_chunks=chunks,
                screen_points=[p0, p1],
            )
        )

    def skeleton_box(
        self,
        name: str,
        x: float,
        y: float,
        w: float,
        d: float,
        z: float,
        h: float,
        *,
        visible_in_final: bool = False,
    ) -> None:
        """Add a 3D wireframe bounding frame in the ``skeleton`` layer for draft-stage clearance verification."""
        c = [
            (x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z),
            (x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h),
        ]
        scr = [self.camera.project(p) for p in c]
        edges = (
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        )
        chunks = [f'<g data-iso-part="{_html.escape(name, quote=True)}" data-iso-role="skeleton">']
        for i0, i1 in edges:
            a, b = scr[i0], scr[i1]
            chunks.append(
                f'<line x1="{_fmt(a[0])}" y1="{_fmt(a[1])}" x2="{_fmt(b[0])}" y2="{_fmt(b[1])}" '
                f'stroke="#64748B" stroke-width="0.95" stroke-dasharray="4 3" opacity="0.58"/>'
            )
        chunks.append("</g>")
        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="skeleton",
                layer="skeleton",
                visible_in_final=bool(visible_in_final),
                depth=-1e6,
                svg_chunks=chunks,
                screen_points=scr,
            )
        )

    def _side_tone(self, nx: float, ny: float, tone: str) -> str:
        sxn = self.camera.screen_x_normal(nx, ny)
        if sxn < -0.22:
            return tone_css(tone, "light")
        if sxn <= 0.22:
            return tone_css(tone, "mid")
        return tone_css(tone, "dark")

    def _normalize_names(self, value: str | Sequence[str] | None) -> tuple[str, ...]:
        if value is None:
            return ()
        if isinstance(value, str):
            s = value.strip()
            return (s,) if s else ()
        return tuple(str(v).strip() for v in value if str(v).strip())

    def extrude(
        self,
        name: str,
        ring_xy: Sequence[Point2],
        z: float,
        h: float,
        *,
        tone: str = "c1",
        bevel: bool = True,
        shadow: bool = False,
        stroke_width: float = 1.0,
        role: str = "solid",
        group: str = "",
        support: str | Sequence[str] | None = None,
        allow_overlap: str | Sequence[str] | None = None,
        allow_cantilever: bool = False,
    ) -> SolidRecord:
        """Extrude any 2D floor polygon (convex OR concave, e.g. F-rail or U-core) from ``z`` to ``z + h``."""
        ring = _ensure_ccw(ring_xy)
        z0, z1 = float(z), float(z + h)
        if z1 < z0:
            z0, z1 = z1, z0
        rec = SolidRecord(
            name=name,
            ring_xy=ring,
            z0=z0,
            z1=z1,
            role=role,
            group=str(group or "").strip(),
            support=self._normalize_names(support),
            allow_overlap=self._normalize_names(allow_overlap),
            allow_cantilever=allow_cantilever,
        )
        self._solids[name] = rec

        vx, vy = self.camera.toward_viewer
        top_pts = [self.camera.project((x, y, z1)) for x, y in ring]
        bot_pts = [self.camera.project((x, y, z0)) for x, y in ring]
        stroke_col = tone_css(tone, "dark") if tone in _TONE_CSS else "#475569"
        top_fill = tone_css(tone, "top")

        grp_attr = f' data-group="{_html.escape(rec.group, quote=True)}"' if rec.group else ""
        chunks: list[str] = [
            f'<g data-iso-part="{_html.escape(name, quote=True)}" data-role="{_html.escape(role, quote=True)}"{grp_attr}>'
        ]
        if shadow:
            sh_pts = [self.camera.project((x + 3.0, y + 3.0, z0)) for x, y in ring]
            chunks.append(f'<polygon points="{_pts_attr(sh_pts)}" fill="#94A3B8" opacity="0.16"/>')

        # Collect visible side quads and depth-sort them back-to-front (essential for concave extrusions!)
        n = len(ring)
        visible_quads: list[tuple[float, list[Point2], str, Point2, Point2]] = []
        for i in range(n):
            ax, ay = ring[i]
            bx, by = ring[(i + 1) % n]
            dx, dy = bx - ax, by - ay
            elen = math.hypot(dx, dy) or 1.0
            nx, ny = dy / elen, -dx / elen  # outward normal for CCW ring
            if nx * vx + ny * vy > 1e-6:
                d_val = self.camera.depth_of((0.5 * (ax + bx), 0.5 * (ay + by), 0.5 * (z0 + z1)))
                quad = [top_pts[i], top_pts[(i + 1) % n], bot_pts[(i + 1) % n], bot_pts[i]]
                fill_col = self._side_tone(nx, ny, tone)
                visible_quads.append((d_val, quad, fill_col, top_pts[i], top_pts[(i + 1) % n]))

        visible_quads.sort(key=lambda q: q[0])
        for _, quad, fill_col, _, _ in visible_quads:
            chunks.append(
                f'<polygon points="{_pts_attr(quad)}" '
                f'style="fill: {fill_col}; stroke: {stroke_col}" '
                f'stroke-width="{_fmt(stroke_width)}" stroke-linejoin="round"/>'
            )

        # Top face
        chunks.append(
            f'<polygon points="{_pts_attr(top_pts)}" '
            f'style="fill: {top_fill}; stroke: {stroke_col}" '
            f'stroke-width="{_fmt(stroke_width)}" stroke-linejoin="round"/>'
        )
        # Subtle matte top fold highlight along visible near top edges
        if bevel and visible_quads:
            crease_parts = [f"M{_fmt(p0[0])} {_fmt(p0[1])}L{_fmt(p1[0])} {_fmt(p1[1])}" for _, _, _, p0, p1 in visible_quads]
            chunks.append(
                f'<path d="{"".join(crease_parts)}" fill="none" stroke="rgba(255,255,255,0.72)" '
                f'stroke-width="1.15" stroke-linecap="round"/>'
            )
        chunks.append("</g>")

        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="solid",
                depth=self.camera.depth_of(rec.center3),
                svg_chunks=chunks,
                screen_points=top_pts + bot_pts,
                solid=rec,
            )
        )
        return rec

    def box(
        self,
        name: str,
        x: float,
        y: float,
        w: float,
        d: float,
        z: float,
        h: float,
        *,
        tone: str = "c1",
        r: float = 0.0,
        bevel: bool = True,
        shadow: bool = False,
        stroke_width: float = 1.0,
        role: str = "solid",
        group: str = "",
        support: str | Sequence[str] | None = None,
        allow_overlap: str | Sequence[str] | None = None,
        allow_cantilever: bool = False,
    ) -> SolidRecord:
        """Add an axis-aligned 3D box (or rounded slab when ``r > 0``)."""
        ring = rounded_rect_ring(x, y, w, d, r=r, steps=5)
        return self.extrude(
            name,
            ring,
            z,
            h,
            tone=tone,
            bevel=bevel,
            shadow=shadow,
            stroke_width=stroke_width,
            role=role,
            group=group,
            support=support,
            allow_overlap=allow_overlap,
            allow_cantilever=allow_cantilever,
        )

    def cylinder(
        self,
        name: str,
        cx: float,
        cy: float,
        radius: float,
        z: float,
        h: float,
        *,
        tone: str = "c1",
        steps: int = 36,
        cutaway_deg: tuple[float, float] | None = None,
        core_tone: str = "cmap",
        shadow: bool = False,
        stroke_width: float = 1.0,
        role: str = "solid",
        group: str = "",
        support: str | Sequence[str] | None = None,
        allow_overlap: str | Sequence[str] | None = None,
        allow_cantilever: bool = False,
    ) -> SolidRecord:
        """Add a smooth-shaded vertical cylinder (or quarter-cutaway cylinder when ``cutaway_deg=(a0, a1)``)."""
        z0, z1 = float(z), float(z + h)
        if z1 < z0:
            z0, z1 = z1, z0
        ring = circle_ring(cx, cy, radius, steps=steps)
        rec = SolidRecord(
            name=name,
            ring_xy=ring,
            z0=z0,
            z1=z1,
            role=role,
            group=str(group or "").strip(),
            support=self._normalize_names(support),
            allow_overlap=self._normalize_names(allow_overlap),
            allow_cantilever=allow_cantilever,
            is_circle=True,
            circle_center=(float(cx), float(cy)),
            circle_radius=float(radius),
        )
        self._solids[name] = rec

        grad_id = self._next_id("cyl")
        self._defs.append(
            f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0%" style="stop-color: {tone_css(tone, "light")}"/>'
            f'<stop offset="30%" style="stop-color: {tone_css(tone, "top")}"/>'
            f'<stop offset="72%" style="stop-color: {tone_css(tone, "mid")}"/>'
            f'<stop offset="100%" style="stop-color: {tone_css(tone, "dark")}"/>'
            f"</linearGradient>"
        )
        stroke_col = tone_css(tone, "dark") if tone in _TONE_CSS else "#475569"
        az_rad = math.radians(self.camera.azimuth)
        t_right = az_rad - 0.5 * math.pi
        t_left = az_rad + 0.5 * math.pi

        grp_attr = f' data-group="{_html.escape(rec.group, quote=True)}"' if rec.group else ""
        chunks: list[str] = [
            f'<g data-iso-part="{_html.escape(name, quote=True)}" data-role="{_html.escape(role, quote=True)}"{grp_attr}>'
        ]
        screen_pts: list[Point2] = []

        if shadow:
            sh_pts = [self.camera.project((px + 3.0, py + 3.0, z0)) for px, py in ring]
            chunks.append(f'<polygon points="{_pts_attr(sh_pts)}" fill="#94A3B8" opacity="0.15"/>')

        if cutaway_deg is None:
            arc_n = max(20, int(steps // 2))
            top_arc = [
                self.camera.project(
                    (
                        cx + radius * math.cos(t_right + (t_left - t_right) * i / arc_n),
                        cy + radius * math.sin(t_right + (t_left - t_right) * i / arc_n),
                        z1,
                    )
                )
                for i in range(arc_n + 1)
            ]
            bot_arc = [
                self.camera.project(
                    (
                        cx + radius * math.cos(t_left - (t_left - t_right) * i / arc_n),
                        cy + radius * math.sin(t_left - (t_left - t_right) * i / arc_n),
                        z0,
                    )
                )
                for i in range(arc_n + 1)
            ]
            shell_pts = top_arc + bot_arc
            top_ring = [self.camera.project((px, py, z1)) for px, py in ring]
            screen_pts.extend(shell_pts)
            screen_pts.extend(top_ring)

            chunks.append(
                f'<path d="{_path_d(shell_pts, closed=True)}" fill="url(#{grad_id})" '
                f'style="stroke: {stroke_col}" stroke-width="{_fmt(stroke_width)}" stroke-linejoin="round"/>'
            )
            chunks.append(
                f'<polygon points="{_pts_attr(top_ring)}" '
                f'style="fill: {tone_css(tone, "top")}; stroke: {stroke_col}" '
                f'stroke-width="{_fmt(stroke_width)}" stroke-linejoin="round"/>'
            )
            chunks.append(
                f'<path d="{_path_d(top_arc, closed=False)}" fill="none" '
                f'stroke="rgba(255,255,255,0.72)" stroke-width="1.15" stroke-linecap="round"/>'
            )
        else:
            # Cutaway cylinder: remove angular wedge [a0, a1] (degrees) and expose two flat radial cut faces.
            a0 = math.radians(cutaway_deg[0]) % (2.0 * math.pi)
            a1 = math.radians(cutaway_deg[1]) % (2.0 * math.pi)

            def _in_cut(ang: float) -> bool:
                ang_n = ang % (2.0 * math.pi)
                if a0 <= a1:
                    return a0 < ang_n < a1
                return ang_n > a0 or ang_n < a1

            # Render outer front shell segments outside cut wedge
            arc_n = max(32, int(steps))
            seg_angles: list[list[float]] = []
            cur_seg: list[float] = []
            for i in range(arc_n + 1):
                ang = t_right + (t_left - t_right) * i / arc_n
                if not _in_cut(ang):
                    cur_seg.append(ang)
                elif cur_seg:
                    if len(cur_seg) >= 2:
                        seg_angles.append(cur_seg)
                    cur_seg = []
            if len(cur_seg) >= 2:
                seg_angles.append(cur_seg)

            for seg in seg_angles:
                t_pts = [self.camera.project((cx + radius * math.cos(a), cy + radius * math.sin(a), z1)) for a in seg]
                b_pts = [
                    self.camera.project((cx + radius * math.cos(a), cy + radius * math.sin(a), z0))
                    for a in reversed(seg)
                ]
                screen_pts.extend(t_pts + b_pts)
                chunks.append(
                    f'<path d="{_path_d(t_pts + b_pts, closed=True)}" fill="url(#{grad_id})" '
                    f'style="stroke: {stroke_col}" stroke-width="{_fmt(stroke_width)}" stroke-linejoin="round"/>'
                )

            # Exposed radial cutaway faces at a0 and a1
            if core_tone == "cmap":
                core_grad = self._next_id("core")
                self._defs.append(
                    f'<linearGradient id="{core_grad}" x1="0" y1="0" x2="1" y2="0">'
                    f'<stop offset="0%" style="stop-color: var(--cmap-2, #2B6CB0)"/>'
                    f'<stop offset="55%" style="stop-color: var(--cmap-5, #38B99E)"/>'
                    f'<stop offset="100%" style="stop-color: var(--cmap-8, #F9FB0E)"/>'
                    f"</linearGradient>"
                )
                cut_fill_0 = f"url(#{core_grad})"
                cut_fill_1 = f"url(#{core_grad})"
            else:
                cut_fill_0 = tone_css(core_tone, "light")
                cut_fill_1 = tone_css(core_tone, "mid")

            c_top = self.camera.project((cx, cy, z1))
            c_bot = self.camera.project((cx, cy, z0))
            for ang, cfill in ((a0, cut_fill_0), (a1, cut_fill_1)):
                p_top = self.camera.project((cx + radius * math.cos(ang), cy + radius * math.sin(ang), z1))
                p_bot = self.camera.project((cx + radius * math.cos(ang), cy + radius * math.sin(ang), z0))
                quad = [c_top, p_top, p_bot, c_bot]
                screen_pts.extend(quad)
                fill_attr = f'fill="{cfill}"' if cfill.startswith("url(") else f'style="fill: {cfill}"'
                chunks.append(
                    f'<polygon points="{_pts_attr(quad)}" {fill_attr} '
                    f'opacity="0.9" stroke="{stroke_col}" stroke-width="{_fmt(stroke_width)}"/>'
                )

            # Top pie-wedge face (remaining solid arc)
            span_solid = (a0 - a1) % (2.0 * math.pi)
            if span_solid < 1e-4:
                span_solid = 2.0 * math.pi
            wedge_pts: list[Point2] = [c_top]
            for i in range(max(12, steps)):
                ang = a1 + span_solid * i / max(11, steps - 1)
                wedge_pts.append(self.camera.project((cx + radius * math.cos(ang), cy + radius * math.sin(ang), z1)))
            screen_pts.extend(wedge_pts)
            chunks.append(
                f'<polygon points="{_pts_attr(wedge_pts)}" '
                f'style="fill: {tone_css(tone, "top")}; stroke: {stroke_col}" '
                f'stroke-width="{_fmt(stroke_width)}" stroke-linejoin="round"/>'
            )
            chunks.append(
                f'<line x1="{_fmt(c_top[0])}" y1="{_fmt(c_top[1])}" x2="{_fmt(c_bot[0])}" y2="{_fmt(c_bot[1])}" '
                f'stroke="rgba(255,255,255,0.82)" stroke-width="1.25"/>'
            )

        chunks.append("</g>")
        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="solid",
                depth=self.camera.depth_of(rec.center3),
                svg_chunks=chunks,
                screen_points=screen_pts,
                solid=rec,
            )
        )
        return rec

    def tilted_plate(
        self,
        name: str,
        center: Point3Ref,
        width: float,
        height: float,
        normal: Point3,
        *,
        thickness: float = 2.5,
        tone: str = "c1",
        show_normal: bool = False,
        normal_length: float = 28.0,
        normal_tone: str = "c1",
        role: str = "solid",
        group: str = "",
        support: str | Sequence[str] | None = None,
        allow_overlap: str | Sequence[str] | None = None,
    ) -> SolidRecord:
        """Add an oriented 3D flat plate (heliostat mirror, solar panel, baffle) with exact perpendicular normal."""
        center_pt = self.pt(center)
        n_vec = _vec3_unit(normal)
        up_ref = (0.0, 0.0, 1.0) if abs(n_vec[2]) < 0.95 else (0.0, 1.0, 0.0)
        u_vec = _vec3_unit(_vec3_cross(up_ref, n_vec))
        v_vec = _vec3_unit(_vec3_cross(n_vec, u_vec))

        hw, hh = 0.5 * float(width), 0.5 * float(height)
        front_3d = [
            _vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, -hw), _vec3_scale(v_vec, -hh))),
            _vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, hw), _vec3_scale(v_vec, -hh))),
            _vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, hw), _vec3_scale(v_vec, hh))),
            _vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, -hw), _vec3_scale(v_vec, hh))),
        ]
        back_off = _vec3_scale(n_vec, -max(0.5, float(thickness)))
        back_3d = [_vec3_add(p, back_off) for p in front_3d]
        all_3d = front_3d + back_3d

        xs = [p[0] for p in all_3d]
        ys = [p[1] for p in all_3d]
        zs = [p[2] for p in all_3d]
        ring_xy = [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))]
        rec = SolidRecord(
            name=name,
            ring_xy=ring_xy,
            z0=min(zs),
            z1=max(zs),
            role=role,
            group=str(group or "").strip(),
            support=self._normalize_names(support),
            allow_overlap=self._normalize_names(allow_overlap),
            allow_cantilever=True,
            custom_center=center_pt,
        )
        self._solids[name] = rec

        f_scr = [self.camera.project(p) for p in front_3d]
        b_scr = [self.camera.project(p) for p in back_3d]
        stroke_col = tone_css(tone, "dark") if tone in _TONE_CSS else "#334155"
        grp_attr = f' data-group="{_html.escape(rec.group, quote=True)}"' if rec.group else ""
        chunks: list[str] = [
            f'<g data-iso-part="{_html.escape(name, quote=True)}" data-role="{_html.escape(role, quote=True)}"{grp_attr}>'
        ]
        front_closer = self.camera.depth_of(center_pt) >= self.camera.depth_of(_vec3_add(center_pt, back_off))
        side_quads = [
            f'<polygon points="{_pts_attr([f_scr[i], f_scr[(i + 1) % 4], b_scr[(i + 1) % 4], b_scr[i]])}" '
            f'style="fill: {tone_css(tone, "dark")}; stroke: {stroke_col}" stroke-width="0.9"/>'
            for i in range(4)
        ]
        s0 = self.camera.project(_vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, -hw * 0.55), _vec3_scale(v_vec, -hh * 0.92))))
        s1 = self.camera.project(_vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, -hw * 0.18), _vec3_scale(v_vec, -hh * 0.92))))
        s2 = self.camera.project(_vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, -hw * 0.18), _vec3_scale(v_vec, hh * 0.92))))
        s3 = self.camera.project(_vec3_add(center_pt, _vec3_add(_vec3_scale(u_vec, -hw * 0.55), _vec3_scale(v_vec, hh * 0.92))))
        front_chunks = [
            f'<polygon points="{_pts_attr(f_scr)}" '
            f'style="fill: {tone_css(tone, "light")}; stroke: {stroke_col}" stroke-width="1.3"/>',
            f'<polygon points="{_pts_attr([s0, s1, s2, s3])}" fill="#FFFFFF" opacity="0.46"/>',
        ]
        back_chunk = (
            f'<polygon points="{_pts_attr(b_scr)}" '
            f'style="fill: {tone_css(tone, "mid")}; stroke: {stroke_col}" stroke-width="1.1"/>'
        )
        if front_closer:
            chunks.append(back_chunk)
            chunks.extend(side_quads)
            chunks.extend(front_chunks)
        else:
            chunks.extend(front_chunks)
            chunks.extend(side_quads)
            chunks.append(back_chunk)
        chunks.append("</g>")

        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="solid",
                layer="solids",
                depth=self.camera.depth_of(center_pt),
                svg_chunks=chunks,
                screen_points=f_scr + b_scr,
                solid=rec,
            )
        )
        if show_normal:
            tip = _vec3_add(center_pt, _vec3_scale(n_vec, float(normal_length)))
            self.arrow3d(
                f"{name}_normal",
                center_pt,
                tip,
                tone=normal_tone,
                width=1.6,
                dashed=True,
                head_size=5.5,
                allow_through=(name,),
                attach_start=name,
            )
        return rec

    def coil(
        self,
        name: str,
        cx: float,
        cy: float,
        radius: float,
        z0: float,
        z1: float,
        *,
        turns: int = 6,
        tone: str = "c2",
        wire_width: float = 2.6,
        core_name: str | None = None,
    ) -> None:
        """Add a true 3D helical coil split into ``{back, front}`` halves so windings wrap cleanly around a core."""
        vx, vy = self.camera.toward_viewer
        total_steps = max(48, int(turns) * 24)
        back_runs: list[list[Point2]] = []
        front_runs: list[list[Point2]] = []
        cur_run: list[Point2] = []
        cur_is_front: bool | None = None

        for i in range(total_steps + 1):
            frac = i / total_steps
            ang = 2.0 * math.pi * turns * frac
            x = cx + radius * math.cos(ang)
            y = cy + radius * math.sin(ang)
            z = z0 + (z1 - z0) * frac
            pt2 = self.camera.project((x, y, z))
            is_front = (math.cos(ang) * vx + math.sin(ang) * vy) >= 0.0
            if cur_is_front is None:
                cur_is_front = is_front
                cur_run = [pt2]
            elif is_front == cur_is_front:
                cur_run.append(pt2)
            else:
                cur_run.append(pt2)
                (front_runs if cur_is_front else back_runs).append(cur_run)
                cur_is_front = is_front
                cur_run = [pt2]
        if len(cur_run) >= 2 and cur_is_front is not None:
            (front_runs if cur_is_front else back_runs).append(cur_run)

        base_depth = self.camera.depth_of((cx, cy, 0.5 * (z0 + z1)))
        if core_name and core_name in self._solids:
            base_depth = self.camera.depth_of(self._solids[core_name].center3)

        back_col = tone_css(tone, "dark")
        front_col = tone_css(tone, "solid")
        hi_col = tone_css(tone, "light")

        back_svg = [f'<g data-iso-part="{_html.escape(name, quote=True)}_back" data-iso-role="coil">']
        back_pts: list[Point2] = []
        for run in back_runs:
            back_pts.extend(run)
            back_svg.append(
                f'<path d="{_path_d(run)}" fill="none" style="stroke: {back_col}" '
                f'stroke-width="{_fmt(wire_width)}" stroke-linecap="round" opacity="0.72"/>'
            )
        back_svg.append("</g>")

        front_svg = [f'<g data-iso-part="{_html.escape(name, quote=True)}_front" data-iso-role="coil">']
        front_pts: list[Point2] = []
        for run in front_runs:
            front_pts.extend(run)
            front_svg.append(
                f'<path d="{_path_d(run)}" fill="none" style="stroke: {front_col}" '
                f'stroke-width="{_fmt(wire_width)}" stroke-linecap="round"/>'
            )
            front_svg.append(
                f'<path d="{_path_d(run)}" fill="none" style="stroke: {hi_col}" '
                f'stroke-width="{_fmt(max(0.7, wire_width * 0.34))}" stroke-linecap="round" opacity="0.75"/>'
            )
        front_svg.append("</g>")

        self._items.append(
            _DrawableItem(
                item_id=f"{name}__back",
                kind="coil_back",
                depth=base_depth - 0.05,
                svg_chunks=back_svg,
                screen_points=back_pts,
                anchor_solid=core_name,
                z_bias=-1.0,
            )
        )
        self._items.append(
            _DrawableItem(
                item_id=f"{name}__front",
                kind="coil_front",
                depth=base_depth + 0.05,
                svg_chunks=front_svg,
                screen_points=front_pts,
                anchor_solid=core_name,
                z_bias=1.0,
            )
        )

    def _arrow_head_svg(self, p0: Point2, p1: Point2, *, color: str, size: float = 7.0) -> str:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 1e-4:
            return ""
        ux, uy = dx / length, dy / length
        px, py = -uy, ux
        base_x = p1[0] - ux * size
        base_y = p1[1] - uy * size
        half_w = size * 0.42
        pts = [
            p1,
            (base_x + px * half_w, base_y + py * half_w),
            (base_x - px * half_w, base_y - py * half_w),
        ]
        return f'<polygon points="{_pts_attr(pts)}" style="fill: {color}"/>'

    def arrow3d(
        self,
        name: str,
        start: Point3Ref,
        end: Point3Ref,
        *,
        tone: str = "c2",
        width: float = 2.0,
        dashed: bool = False,
        head_size: float = 7.0,
        opacity: float = 1.0,
        allow_through: str | Sequence[str] | None = None,
        attach_start: str | None = None,
        attach_end: str | None = None,
        record_audit: bool = True,
        on_top: bool = True,
    ) -> None:
        """Draw a projected 3D vector arrow with depth-aware occlusion and pass-through / loose-end auditing."""
        s3 = self.pt(start)
        e3 = self.pt(end)
        p0 = self.camera.project(s3)
        p1 = self.camera.project(e3)
        col = tone_css(tone, "solid")
        dash_attr = ' stroke-dasharray="5 3.5"' if dashed else ""
        op_attr = f' opacity="{_fmt(opacity)}"' if opacity < 0.99 else ""
        chunks = [
            f'<g data-iso-part="{_html.escape(name, quote=True)}" data-iso-role="arrow"{op_attr}>',
            f'<line x1="{_fmt(p0[0])}" y1="{_fmt(p0[1])}" x2="{_fmt(p1[0])}" y2="{_fmt(p1[1])}" '
            f'style="stroke: {col}" stroke-width="{_fmt(width)}" stroke-linecap="round"{dash_attr}/>',
        ]
        if head_size > 0.0:
            chunks.append(self._arrow_head_svg(p0, p1, color=col, size=head_size))
        chunks.append("</g>")
        allow_t = self._normalize_names(allow_through)
        wb = (
            min(float(s3[0]), float(e3[0])),
            max(float(s3[0]), float(e3[0])),
            min(float(s3[1]), float(e3[1])),
            max(float(s3[1]), float(e3[1])),
            min(float(s3[2]), float(e3[2])),
            max(float(s3[2]), float(e3[2])),
        )
        mid3 = (
            0.5 * (float(s3[0]) + float(e3[0])),
            0.5 * (float(s3[1]) + float(e3[1])),
            0.5 * (float(s3[2]) + float(e3[2])),
        )
        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="force" if on_top else "arrow",
                layer="forces" if on_top else "solids",
                depth=self.camera.depth_of(mid3) + (50.0 if on_top else 0.1),
                svg_chunks=chunks,
                screen_points=[p0, p1],
                world_bbox=wb,
                allow_through=allow_t,
                on_top=on_top,
            )
        )
        if record_audit:
            self._segments.append(
                _SegmentRecord(
                    name=name,
                    start=s3,
                    end=e3,
                    allow_through=allow_t,
                    attach_start=attach_start,
                    attach_end=attach_end,
                )
            )

    def flux_loop(
        self,
        name: str,
        points: Sequence[Point3Ref],
        *,
        tone: str = "c3",
        width: float = 2.0,
        dashed: bool = True,
        head_size: float = 6.5,
        closed: bool = True,
        allow_through: str | Sequence[str] | None = None,
    ) -> None:
        """Draw a continuous closed 3D flux/circulation loop with guaranteed consistent midpoint arrow sense."""
        if len(points) < 2:
            return
        pts3 = [self.pt(p) for p in points]
        col = tone_css(tone, "solid")
        dash_attr = ' stroke-dasharray="5 3.5"' if dashed else ""
        scr = [self.camera.project(p) for p in pts3]
        chunks = [
            f'<g data-iso-part="{_html.escape(name, quote=True)}" data-iso-role="field">',
            f'<path d="{_path_d(scr, closed=closed)}" fill="none" style="stroke: {col}" '
            f'stroke-width="{_fmt(width)}" stroke-linejoin="round"{dash_attr}/>',
        ]
        edge_count = len(pts3) if closed else len(pts3) - 1
        allow_t = self._normalize_names(allow_through)
        for i in range(edge_count):
            a3 = pts3[i]
            b3 = pts3[(i + 1) % len(pts3)]
            a2 = scr[i]
            b2 = scr[(i + 1) % len(scr)]
            mid = (0.5 * (a2[0] + b2[0]), 0.5 * (a2[1] + b2[1]))
            pre = (0.42 * a2[0] + 0.58 * b2[0], 0.42 * a2[1] + 0.58 * b2[1])
            if math.hypot(b2[0] - a2[0], b2[1] - a2[1]) >= 14.0:
                chunks.append(self._arrow_head_svg(mid, pre, color=col, size=head_size))
            self._segments.append(_SegmentRecord(name=f"{name}_edge{i}", start=a3, end=b3, allow_through=allow_t))
        chunks.append("</g>")
        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="field",
                layer="fields",
                depth=max(self.camera.depth_of(p) for p in pts3) + 40.0,
                svg_chunks=chunks,
                screen_points=scr,
            )
        )

    def ray_fan(
        self,
        name: str,
        apex: Point3Ref,
        direction: Point3,
        half_angle_deg: float,
        length: float,
        *,
        count: int = 5,
        plane_normal: Point3 = (0.0, 1.0, 0.0),
        tone: str = "c4",
        fill_opacity: float = 0.22,
        stroke_width: float = 1.4,
        dashed_outer: bool = False,
        incoming: bool = False,
        attach_apex: str | None = None,
        allow_through: str | Sequence[str] | None = None,
    ) -> list[Point3]:
        """Draw a symmetric, strictly equal-length 3D ray cone radiating from (or converging to) ``apex``."""
        apex3 = self.pt(apex)
        axis = _vec3_unit(direction)
        p_norm = _vec3_unit(plane_normal)
        spread_vec = _vec3_cross(p_norm, axis)
        if _vec3_norm(spread_vec) < 1e-5:
            spread_vec = _vec3_cross((0.0, 0.0, 1.0), axis)
        spread_vec = _vec3_unit(spread_vec)

        n_rays = max(2, int(count))
        tips: list[Point3] = []
        for i in range(n_rays):
            t = -1.0 + 2.0 * i / (n_rays - 1)
            ang = math.radians(t * half_angle_deg)
            ray_dir = _vec3_add(_vec3_scale(axis, math.cos(ang)), _vec3_scale(spread_vec, math.sin(ang)))
            tips.append(_vec3_add(apex3, _vec3_scale(ray_dir, float(length))))

        apex_2 = self.camera.project(apex3)
        tips_2 = [self.camera.project(p) for p in tips]
        col = tone_css(tone, "solid")
        fill_col = tone_css(tone, "light")
        chunks = [f'<g data-iso-part="{_html.escape(name, quote=True)}" data-iso-role="field">']
        if fill_opacity > 0.0:
            cone_poly = [apex_2, tips_2[0], tips_2[-1]]
            chunks.append(
                f'<polygon points="{_pts_attr(cone_poly)}" style="fill: {fill_col}" opacity="{_fmt(fill_opacity)}"/>'
            )

        allow_t = self._normalize_names(allow_through)
        for idx, (tip3, tip2) in enumerate(zip(tips, tips_2)):
            is_outer = idx in (0, n_rays - 1)
            dash_attr = ' stroke-dasharray="4 3"' if (dashed_outer and is_outer) else ""
            sw = stroke_width * (1.15 if idx == n_rays // 2 else 0.9)
            p_start, p_end = (tip2, apex_2) if incoming else (apex_2, tip2)
            chunks.append(
                f'<line x1="{_fmt(p_start[0])}" y1="{_fmt(p_start[1])}" x2="{_fmt(p_end[0])}" y2="{_fmt(p_end[1])}" '
                f'style="stroke: {col}" stroke-width="{_fmt(sw)}" stroke-linecap="round"{dash_attr}/>'
            )
            if idx == n_rays // 2:
                mid = (0.55 * p_start[0] + 0.45 * p_end[0], 0.55 * p_start[1] + 0.45 * p_end[1])
                nxt = (0.45 * p_start[0] + 0.55 * p_end[0], 0.45 * p_start[1] + 0.55 * p_end[1])
                chunks.append(self._arrow_head_svg(mid, nxt, color=col, size=6.0))
            self._segments.append(
                _SegmentRecord(
                    name=f"{name}_ray{idx}",
                    start=apex3,
                    end=tip3,
                    allow_through=allow_t,
                    attach_start=attach_apex,
                )
            )
        chunks.append("</g>")
        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="field",
                layer="fields",
                depth=max(self.camera.depth_of(apex3), *(self.camera.depth_of(p) for p in tips)) + 40.0,
                svg_chunks=chunks,
                screen_points=[apex_2] + tips_2,
            )
        )
        return tips

    def leader(
        self,
        name: str,
        target: Point3Ref | Point2,
        label_xy: Point2,
        *,
        stroke: str = "#64748B",
        dot_radius: float = 2.4,
    ) -> None:
        """Draw a hairline dot-ended leader line in the unified global canvas coordinate system."""
        if isinstance(target, str):
            t2 = self.project(target)
        elif len(target) == 3:
            t2 = self.camera.project(target)
        else:
            t2 = (float(target[0]), float(target[1]))
        l2 = (float(label_xy[0]), float(label_xy[1]))
        chunks = [
            f'<g data-iso-part="{_html.escape(name, quote=True)}">',
            f'<line x1="{_fmt(l2[0])}" y1="{_fmt(l2[1])}" x2="{_fmt(t2[0])}" y2="{_fmt(t2[1])}" '
            f'stroke="{stroke}" stroke-width="1.15" stroke-linecap="round"/>',
            f'<circle cx="{_fmt(t2[0])}" cy="{_fmt(t2[1])}" r="{_fmt(dot_radius)}" fill="{stroke}"/>',
            "</g>",
        ]
        self._items.append(
            _DrawableItem(
                item_id=name,
                kind="leader",
                layer="leaders",
                depth=1e6,
                svg_chunks=chunks,
                screen_points=[t2, l2],
            )
        )

    @staticmethod
    def _screen_bbox(pts: Sequence[Point2], *, pad: float = 0.0) -> tuple[float, float, float, float]:
        if not pts:
            return (0.0, 0.0, 0.0, 0.0)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad)

    @staticmethod
    def _item_world_bbox(item: _DrawableItem) -> tuple[float, float, float, float, float, float] | None:
        if item.solid is not None:
            x0, x1, y0, y1 = item.solid.bbox_xy
            return (x0, x1, y0, y1, item.solid.z0, item.solid.z1)
        return item.world_bbox

    def _ordered_items(self) -> list[_DrawableItem]:
        """Compute exact 3-axis (X + Y + Z) screen-overlap separating-plane Painter's Order.

        Handles long beams/rails behind foreground columns, vertical stacking (below -> above),
        depth-aware 3D arrows (tucking behind occluding solids while staying visible over allowed targets),
        and helical coil ``back -> core -> front`` wrapping.
        """
        spatial = [it for it in self._items if it.kind in ("solid", "arrow")]
        other = [it for it in self._items if it.kind not in ("solid", "arrow")]

        sin_a, cos_a, sin_e, cos_e = self.camera._trig()
        vx, vy, vz = cos_a * cos_e, sin_a * cos_e, sin_e
        tol = 0.5

        n = len(spatial)
        sboxes = [self._screen_bbox(it.screen_points, pad=(4.0 if it.kind == "arrow" else 0.0)) for it in spatial]
        wboxes = [self._item_world_bbox(it) for it in spatial]

        adj: list[list[int]] = [[] for _ in range(n)]
        indeg = [0] * n

        def _add_edge(u: int, v: int) -> None:
            if v not in adj[u]:
                adj[u].append(v)
                indeg[v] += 1

        for i in range(n):
            wa = wboxes[i]
            if wa is None:
                continue
            sa_x0, sa_x1, sa_y0, sa_y1 = sboxes[i]
            ia = spatial[i]
            for j in range(i + 1, n):
                wb = wboxes[j]
                if wb is None:
                    continue
                sb_x0, sb_x1, sb_y0, sb_y1 = sboxes[j]
                # Only establish precedence when 2D screen bounding boxes actually overlap.
                if min(sa_x1, sb_x1) <= max(sa_x0, sb_x0) + 0.5 or min(sa_y1, sb_y1) <= max(sa_y0, sb_y0) + 0.5:
                    continue
                ib = spatial[j]

                # Explicit allow_through: an arrow intentionally acting on/piercing a target solid paints over it.
                if ia.kind == "arrow" and ib.kind == "solid" and ib.item_id in ia.allow_through:
                    _add_edge(j, i)
                    continue
                if ib.kind == "arrow" and ia.kind == "solid" and ia.item_id in ib.allow_through:
                    _add_edge(i, j)
                    continue

                ax0, ax1, ay0, ay1, az0, az1 = wa
                bx0, bx1, by0, by1, bz0, bz1 = wb
                a_before_b = False
                b_before_a = False

                if vx > 1e-6:
                    if ax1 <= bx0 + tol:
                        a_before_b = True
                    elif bx1 <= ax0 + tol:
                        b_before_a = True
                elif vx < -1e-6:
                    if ax0 >= bx1 - tol:
                        a_before_b = True
                    elif bx0 >= ax1 - tol:
                        b_before_a = True

                if vy > 1e-6:
                    if ay1 <= by0 + tol:
                        a_before_b = True
                    elif by1 <= ay0 + tol:
                        b_before_a = True
                elif vy < -1e-6:
                    if ay0 >= by1 - tol:
                        a_before_b = True
                    elif by0 >= ay1 - tol:
                        b_before_a = True

                if vz > 1e-6:
                    if az1 <= bz0 + tol:
                        a_before_b = True
                    elif bz1 <= az0 + tol:
                        b_before_a = True
                elif vz < -1e-6:
                    if az0 >= bz1 - tol:
                        a_before_b = True
                    elif bz0 >= az1 - tol:
                        b_before_a = True

                if a_before_b and not b_before_a:
                    _add_edge(i, j)
                elif b_before_a and not a_before_b:
                    _add_edge(j, i)

        # Kahn's topological sort with deterministic cycle breaking (lowest depth first).
        ordered_spatial: list[_DrawableItem] = []
        visited: set[int] = set()
        ready = sorted([i for i in range(n) if indeg[i] == 0], key=lambda idx: spatial[idx].depth)
        while len(visited) < n:
            if not ready:
                rem_idx = min((i for i in range(n) if i not in visited), key=lambda idx: spatial[idx].depth)
                ready.append(rem_idx)
            cur = ready.pop(0)
            if cur in visited:
                continue
            visited.add(cur)
            ordered_spatial.append(spatial[cur])
            for nxt in adj[cur]:
                if nxt not in visited:
                    indeg[nxt] -= 1
                    if indeg[nxt] <= 0:
                        ready.append(nxt)
            ready.sort(key=lambda idx: spatial[idx].depth)

        # Interleave coil back/front halves tightly around their anchor core solid
        solids_ordered: list[_DrawableItem] = []
        skeleton_items = [it for it in other if it.layer == "skeleton"]
        coils_back = [it for it in other if it.kind == "coil_back"]
        coils_front = [it for it in other if it.kind == "coil_front"]
        fields_items = [it for it in other if it.layer == "fields"]
        forces_items = [it for it in other if it.layer == "forces"]
        leaders_items = [it for it in other if it.layer == "leaders"]

        placed_coils: set[str] = set()
        for s_item in ordered_spatial:
            if s_item.kind == "solid":
                for cb in coils_back:
                    if cb.anchor_solid == s_item.item_id and cb.item_id not in placed_coils:
                        solids_ordered.append(cb)
                        placed_coils.add(cb.item_id)
            solids_ordered.append(s_item)
            if s_item.kind == "solid":
                for cf in coils_front:
                    if cf.anchor_solid == s_item.item_id and cf.item_id not in placed_coils:
                        solids_ordered.append(cf)
                        placed_coils.add(cf.item_id)

        unplaced_coils = [it for it in (coils_back + coils_front) if it.item_id not in placed_coils]
        unplaced_coils.sort(key=lambda it: it.depth)
        solids_ordered.extend(unplaced_coils)

        fields_items.sort(key=lambda it: it.depth)
        forces_items.sort(key=lambda it: it.depth)
        leaders_items.sort(key=lambda it: it.depth)
        return skeleton_items + solids_ordered + fields_items + forces_items + leaders_items

    def _build_draft_overlay_svg(self) -> str:
        """Build clay-draft diagnostic overlay: fit-region frame, skeleton anchor crosshairs, and part-ID badges."""
        chunks: list[str] = []
        if self._fit_region_rect is not None:
            rx, ry, rw, rh = self._fit_region_rect
            chunks.append(
                f'<rect x="{_fmt(rx)}" y="{_fmt(ry)}" width="{_fmt(rw)}" height="{_fmt(rh)}" '
                f'fill="none" stroke="#0284C7" stroke-width="1" stroke-dasharray="6 4" opacity="0.55"/>'
            )

        # Registered 3D skeleton anchors (cyan crosshairs + @name tag)
        for aname, apt in self._anchors.items():
            sx, sy = self.camera.project(apt)
            if sx < -20 or sx > self.width + 20 or sy < -20 or sy > self.height + 20:
                continue
            esc = _html.escape(f"@{aname}")
            chunks.append(
                f'<g data-draft-anchor="{_html.escape(aname, quote=True)}">'
                f'<line x1="{_fmt(sx - 5)}" y1="{_fmt(sy)}" x2="{_fmt(sx + 5)}" y2="{_fmt(sy)}" stroke="#0284C7" stroke-width="1.2"/>'
                f'<line x1="{_fmt(sx)}" y1="{_fmt(sy - 5)}" x2="{_fmt(sx)}" y2="{_fmt(sy + 5)}" stroke="#0284C7" stroke-width="1.2"/>'
                f'<circle cx="{_fmt(sx)}" cy="{_fmt(sy)}" r="2.6" fill="#FFFFFF" stroke="#0284C7" stroke-width="1.1"/>'
                f'<text x="{_fmt(sx + 6)}" y="{_fmt(sy - 4)}" font-family="Consolas, monospace" font-size="9.5" '
                f'fill="#0369A1" font-weight="600">{esc}</text>'
                f"</g>"
            )

        # Solid part-ID callouts arranged cleanly in LEFT / RIGHT margin lanes outside the 3D silhouette
        # so clay geometry remains 100% unobstructed and zero badges collide!
        visible_solids = [s for s in self._solids.values() if s.role not in ("ghost", "ambient")]
        if visible_solids:
            projected = [(s, self.camera.project(s.center3)) for s in visible_solids]
            if self._fit_region_rect is not None:
                rx, ry, rw, rh = self._fit_region_rect
            else:
                xs_all = [p[0] for _, p in projected]
                ys_all = [p[1] for _, p in projected]
                rx = max(6.0, min(xs_all) - 80.0)
                ry = max(24.0, min(ys_all) - 24.0)
                rw = min(self.width - rx - 6.0, (max(xs_all) - min(xs_all)) + 160.0)
                rh = min(self.height - ry - 10.0, (max(ys_all) - min(ys_all)) + 48.0)

            mid_x = rx + 0.5 * rw
            left_items = sorted([it for it in projected if it[1][0] <= mid_x], key=lambda it: it[1][1])
            right_items = sorted([it for it in projected if it[1][0] > mid_x], key=lambda it: it[1][1])

            def _spread_ys(items: list[tuple[SolidRecord, Point2]], min_y: float, max_y: float, step: float = 16.0) -> list[float]:
                if not items:
                    return []
                ys = [max(min_y, min(max_y, p[1])) for _, p in items]
                for i in range(1, len(ys)):
                    if ys[i] < ys[i - 1] + step:
                        ys[i] = ys[i - 1] + step
                overflow = ys[-1] - max_y
                if overflow > 0.0:
                    ys = [y - overflow for y in ys]
                    if ys[0] < min_y:
                        span = max(1.0, max_y - min_y)
                        n_it = len(ys)
                        ys = [min_y + span * (i / max(1, n_it - 1)) for i in range(n_it)]
                return ys

            min_lane_y = max(16.0, ry + 12.0)
            max_lane_y = min(self.height - 14.0, ry + rh - 12.0)

            for side, lane_items in (("left", left_items), ("right", right_items)):
                lane_ys = _spread_ys(lane_items, min_lane_y, max_lane_y, step=15.5)
                for (s, (sx, sy)), ly in zip(lane_items, lane_ys):
                    tag = f"{s.name} [F]" if s.role == "fixed" else s.name
                    if len(tag) > 20:
                        tag = tag[:18] + ".."
                    bw = max(36.0, len(tag) * 5.9 + 10.0)
                    bh = 13.5
                    if side == "left":
                        bx = max(4.0, rx + 4.0)
                        lx_edge = bx + bw
                    else:
                        bx = min(self.width - bw - 4.0, rx + rw - bw - 4.0)
                        lx_edge = bx
                    stroke_c = "#0F172A" if s.role == "fixed" else "#475569"
                    fill_c = "rgba(226,232,240,0.92)" if s.role == "fixed" else "rgba(255,255,255,0.90)"
                    chunks.append(
                        f'<g data-draft-part-id="{_html.escape(s.name, quote=True)}">'
                        f'<line x1="{_fmt(lx_edge)}" y1="{_fmt(ly)}" x2="{_fmt(sx)}" y2="{_fmt(sy)}" '
                        f'stroke="#94A3B8" stroke-width="0.75" stroke-dasharray="2.5 2.5" opacity="0.65"/>'
                        f'<circle cx="{_fmt(sx)}" cy="{_fmt(sy)}" r="1.8" fill="#64748B" opacity="0.72"/>'
                        f'<rect x="{_fmt(bx)}" y="{_fmt(ly - bh * 0.5)}" width="{_fmt(bw)}" height="{_fmt(bh)}" '
                        f'rx="3" fill="{fill_c}" stroke="{stroke_c}" stroke-width="0.75"/>'
                        f'<text x="{_fmt(bx + bw * 0.5)}" y="{_fmt(ly + 3.2)}" text-anchor="middle" '
                        f'font-family="Consolas, monospace" font-size="9.2" fill="#0F172A">{_html.escape(tag)}</text>'
                        f"</g>"
                    )
        return "".join(chunks)

    def render_svg(self, *, css_class: str = "scene", draft: bool = False) -> str:
        """Render the complete PS-layered, depth-sorted 2.5D ``<svg>`` element sharing the global canvas viewBox."""
        defs_block = f"<defs>{''.join(self._defs)}</defs>" if self._defs else ""
        ordered = self._ordered_items()

        layer_buckets: dict[str, list[str]] = {
            "skeleton": [],
            "solids": [],
            "fields": [],
            "forces": [],
            "leaders": [],
        }
        for item in ordered:
            if item.layer == "skeleton" and (not draft) and (not item.visible_in_final):
                continue
            if item.layer == "leaders" and draft:
                continue
            bucket = layer_buckets.get(item.layer, layer_buckets["solids"])
            bucket.extend(item.svg_chunks)

        layer_xml = [
            f'<g data-layer="skeleton">{"".join(layer_buckets["skeleton"])}</g>',
            f'<g data-layer="solids">{"".join(layer_buckets["solids"])}</g>',
            f'<g data-layer="fields">{"".join(layer_buckets["fields"])}</g>',
            f'<g data-layer="forces">{"".join(layer_buckets["forces"])}</g>',
        ]
        if not draft:
            layer_xml.append(f'<g data-layer="leaders">{"".join(layer_buckets["leaders"])}</g>')
        else:
            layer_xml.append(f'<g data-layer="draft_overlay">{self._build_draft_overlay_svg()}</g>')

        return (
            f'<svg class="{_html.escape(css_class, quote=True)}" '
            f'viewBox="0 0 {_fmt(self.width)} {_fmt(self.height)}" '
            f'width="{_fmt(self.width)}" height="{_fmt(self.height)}" '
            f'xmlns="http://www.w3.org/2000/svg">'
            f"{defs_block}{''.join(layer_xml)}</svg>"
        )

    def audit(
        self,
        *,
        overlap_tol: float = 0.6,
        support_tol: float = 1.6,
        attach_tol: float = 3.0,
        viewbox_tol: float = 6.0,
    ) -> AuditReport:
        """Run deterministic static 3D geometry + projection bounds verification."""
        issues: list[dict[str, Any]] = []
        solids = list(self._solids.values())
        solid_names = set(self._solids.keys())

        # 1) Solid-solid 3D penetration (sunk/overlap)
        for i in range(len(solids)):
            a = solids[i]
            if a.role in ("ghost", "ambient"):
                continue
            for j in range(i + 1, len(solids)):
                b = solids[j]
                if b.role in ("ghost", "ambient"):
                    continue
                if b.name in a.allow_overlap or a.name in b.allow_overlap:
                    continue
                oz = min(a.z1, b.z1) - max(a.z0, b.z0)
                if oz > overlap_tol and _xy_footprints_overlap(a, b, tol=overlap_tol):
                    issues.append(
                        {
                            "code": "iso_solid_overlap",
                            "severity": "major",
                            "description": (
                                f"3D solids '{a.name}' and '{b.name}' interpenetrate "
                                f"(z-overlap {oz:.1f} units); separate z-elevations or XY footprints."
                            ),
                        }
                    )

        # 2) Unsupported / floating solids + off-center single-pillar cantilever check
        floor_z = self.floor_z if self.floor_z is not None else (min((s.z0 for s in solids), default=0.0))
        for s in solids:
            if s.role in ("fixed", "floating", "ghost", "ambient"):
                continue
            if "fixed" in s.support:
                continue
            if s.z0 <= floor_z + support_tol:
                continue

            if s.support:
                sup_matches = [self._solids[n] for n in s.support if n in solid_names]
                touching = [
                    u
                    for u in sup_matches
                    if (
                        abs(u.z1 - s.z0) <= support_tol
                        or (min(u.z1, s.z1) >= max(u.z0, s.z0) - support_tol)
                    )
                    and _xy_footprints_touch_or_overlap(s, u, tol=support_tol)
                ]
            else:
                touching = [
                    u
                    for u in solids
                    if u.name != s.name
                    and u.role not in ("ghost", "ambient")
                    and abs(u.z1 - s.z0) <= support_tol
                    and _xy_footprints_touch_or_overlap(s, u, tol=support_tol)
                ]

            if not touching:
                issues.append(
                    {
                        "code": "iso_unsupported_solid",
                        "severity": "major",
                        "description": (
                            f"3D solid '{s.name}' floats at z={s.z0:.1f} with no touching support beneath it "
                            f"(set role='fixed' for external fixed guideways/rails, or seat it flush on its support)."
                        ),
                    }
                )
            elif len(touching) == 1 and not s.allow_cantilever:
                u = touching[0]
                if abs(u.z1 - s.z0) <= support_tol:
                    sx0, sx1, sy0, sy1 = s.bbox_xy
                    ux0, ux1, uy0, uy1 = u.bbox_xy
                    sw, sd = max(1e-3, sx1 - sx0), max(1e-3, sy1 - sy0)
                    uw, ud = ux1 - ux0, uy1 - uy0
                    scx, scy = 0.5 * (sx0 + sx1), 0.5 * (sy0 + sy1)
                    ucx, ucy = 0.5 * (ux0 + ux1), 0.5 * (uy0 + uy1)
                    narrow_x = uw < 0.72 * sw and abs(ucx - scx) > 0.34 * sw
                    narrow_y = ud < 0.72 * sd and abs(ucy - scy) > 0.34 * sd
                    if narrow_x or narrow_y:
                        issues.append(
                            {
                                "code": "iso_cantilever_instability",
                                "severity": "major",
                                "description": (
                                    f"3D solid '{s.name}' is balanced off-center on single narrow support '{u.name}' "
                                    f"(center offset dx={ucx - scx:.1f}, dy={ucy - scy:.1f}); center the support or add symmetric supports."
                                ),
                            }
                        )

        # 3) Ray / arrow pass-through non-target solids & loose attached endpoints
        for seg in self._segments:
            dx = seg.end[0] - seg.start[0]
            dy = seg.end[1] - seg.start[1]
            dz = seg.end[2] - seg.start[2]
            seg_len = math.sqrt(dx * dx + dy * dy + dz * dz)
            if seg_len > 1e-4:
                for s in solids:
                    if s.role in ("ghost", "ambient") or s.name in seg.allow_through:
                        continue
                    # Sample interior points (skipping exact boundary endpoints)
                    hit = False
                    for step in range(1, 20):
                        t = 0.05 + 0.90 * (step / 20.0)
                        pt = (seg.start[0] + t * dx, seg.start[1] + t * dy, seg.start[2] + t * dz)
                        if s.contains_3d(pt, tol=overlap_tol):
                            hit = True
                            break
                    if hit:
                        issues.append(
                            {
                                "code": "iso_ray_through_solid",
                                "severity": "major",
                                "description": (
                                    f"3D ray/arrow '{seg.name}' cuts through solid '{s.name}'; "
                                    "reroute around the solid, terminate at its surface, or list it in allow_through if intentional."
                                ),
                            }
                        )

            for end_label, end_pt, target_name in (
                ("start", seg.start, seg.attach_start),
                ("end", seg.end, seg.attach_end),
            ):
                if not target_name:
                    continue
                if target_name == "any":
                    candidates = [s for s in solids if s.role not in ("ghost", "ambient")]
                elif target_name in self._solids:
                    candidates = [self._solids[target_name]]
                else:
                    candidates = []
                if not candidates:
                    continue
                min_dist = min(c.distance_to_point_3d(end_pt) for c in candidates)
                if min_dist > attach_tol:
                    issues.append(
                        {
                            "code": "iso_loose_line_end",
                            "severity": "major",
                            "description": (
                                f"3D ray/arrow '{seg.name}' {end_label} point stops {min_dist:.1f} units in mid-air "
                                f"away from target '{target_name}'."
                            ),
                        }
                    )

        # 4) Screen viewBox clipping check across all final-visible projected items
        for item in self._items:
            if not item.screen_points:
                continue
            if item.layer == "skeleton" and not item.visible_in_final:
                continue
            xs = [p[0] for p in item.screen_points]
            ys = [p[1] for p in item.screen_points]
            if (
                min(xs) < -viewbox_tol
                or max(xs) > self.width + viewbox_tol
                or min(ys) < -viewbox_tol
                or max(ys) > self.height + viewbox_tol
            ):
                issues.append(
                    {
                        "code": "iso_out_of_viewbox",
                        "severity": "major",
                        "description": (
                            f"2.5D element '{item.item_id}' projects outside canvas [0..{self.width:.0f}, 0..{self.height:.0f}] "
                            f"(bounds x=[{min(xs):.0f}..{max(xs):.0f}], y=[{min(ys):.0f}..{max(ys):.0f}])."
                        ),
                    }
                )

        return AuditReport(
            ok=len(issues) == 0,
            issues=issues,
            solid_count=len(solids),
            segment_count=len(self._segments),
        )


class OrthoPanel:
    """Parametric 2D orthographic sub-panel ``<svg data-edit="illustration">`` with local/global coordinate sync."""

    def __init__(
        self,
        panel_id: str,
        *,
        left: float,
        top: float,
        width: float,
        height: float,
    ) -> None:
        self.panel_id = panel_id
        self.left = float(left)
        self.top = float(top)
        self.width = float(width)
        self.height = float(height)
        self._chunks: list[str] = []
        self._coords: list[tuple[str, float, float]] = []

    def to_global(self, lx: float, ly: float) -> Point2:
        """Convert local sub-panel coordinates to global ``.fig`` coordinates for aligned ``<div class="lbl">``."""
        return (round(self.left + lx, 1), round(self.top + ly, 1))

    def _track(self, tag: str, pts: Sequence[Point2]) -> None:
        for x, y in pts:
            self._coords.append((tag, float(x), float(y)))

    def raw(self, svg_markup: str) -> None:
        self._chunks.append(svg_markup)

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        tone: str = "c1",
        role: str = "light",
        rx: float = 2.0,
        stroke_width: float = 1.2,
        opacity: float = 1.0,
    ) -> None:
        fill = tone_css(tone, role)
        stroke = tone_css(tone, "dark") if tone in _TONE_CSS else "#475569"
        op_attr = f' opacity="{_fmt(opacity)}"' if opacity < 0.99 else ""
        self._chunks.append(
            f'<rect data-ortho-layer="solids" x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" rx="{_fmt(rx)}" '
            f'style="fill: {fill}; stroke: {stroke}" stroke-width="{_fmt(stroke_width)}"{op_attr}/>'
        )
        self._track("rect", [(x, y), (x + w, y + h)])

    def circle(
        self,
        cx: float,
        cy: float,
        r: float,
        *,
        tone: str = "c1",
        role: str = "light",
        stroke_width: float = 1.2,
    ) -> None:
        fill = tone_css(tone, role)
        stroke = tone_css(tone, "dark") if tone in _TONE_CSS else "#475569"
        self._chunks.append(
            f'<circle data-ortho-layer="solids" cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="{_fmt(r)}" '
            f'style="fill: {fill}; stroke: {stroke}" stroke-width="{_fmt(stroke_width)}"/>'
        )
        self._track("circle", [(cx - r, cy - r), (cx + r, cy + r)])

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        *,
        tone: str = "slate",
        width: float = 1.3,
        dashed: bool = False,
    ) -> None:
        col = tone_css(tone, "solid")
        dash = ' stroke-dasharray="4 3"' if dashed else ""
        self._chunks.append(
            f'<line data-ortho-layer="fields" x1="{_fmt(x1)}" y1="{_fmt(y1)}" x2="{_fmt(x2)}" y2="{_fmt(y2)}" '
            f'style="stroke: {col}" stroke-width="{_fmt(width)}" stroke-linecap="round"{dash}/>'
        )
        self._track("line", [(x1, y1), (x2, y2)])

    def arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        *,
        tone: str = "c2",
        width: float = 1.8,
        dashed: bool = False,
        head_size: float = 6.5,
    ) -> None:
        col = tone_css(tone, "solid")
        dash = ' stroke-dasharray="4 3"' if dashed else ""
        self._chunks.append(
            f'<line data-ortho-layer="forces" x1="{_fmt(x1)}" y1="{_fmt(y1)}" x2="{_fmt(x2)}" y2="{_fmt(y2)}" '
            f'style="stroke: {col}" stroke-width="{_fmt(width)}" stroke-linecap="round"{dash}/>'
        )
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy)
        if ln > 1e-4 and head_size > 0.0:
            ux, uy = dx / ln, dy / ln
            px, py = -uy, ux
            bx, by = x2 - ux * head_size, y2 - uy * head_size
            hw = head_size * 0.42
            pts = [(x2, y2), (bx + px * hw, by + py * hw), (bx - px * hw, by - py * hw)]
            self._chunks.append(f'<polygon data-ortho-layer="forces" points="{_pts_attr(pts)}" style="fill: {col}"/>')
        self._track("arrow", [(x1, y1), (x2, y2)])

    def ray_fan(
        self,
        apex: Point2,
        center_angle_deg: float,
        half_angle_deg: float,
        length: float,
        *,
        count: int = 5,
        tone: str = "c4",
        fill_opacity: float = 0.22,
        incoming: bool = False,
        dashed_outer: bool = False,
    ) -> list[Point2]:
        """Draw a strictly symmetric, equal-length 2D ray cone from one shared vertex."""
        ax, ay = apex
        n = max(2, int(count))
        tips: list[Point2] = []
        for i in range(n):
            t = -1.0 + 2.0 * i / (n - 1)
            ang = math.radians(center_angle_deg + t * half_angle_deg)
            tips.append((ax + length * math.cos(ang), ay + length * math.sin(ang)))
        if fill_opacity > 0.0:
            self._chunks.append(
                f'<polygon data-ortho-layer="fields" points="{_pts_attr([apex, tips[0], tips[-1]])}" '
                f'style="fill: {tone_css(tone, "light")}" opacity="{_fmt(fill_opacity)}"/>'
            )
        for idx, tip in enumerate(tips):
            p0, p1 = (tip, apex) if incoming else (apex, tip)
            is_mid = idx == n // 2
            is_outer = idx in (0, n - 1)
            if is_mid:
                self.arrow(p0[0], p0[1], p1[0], p1[1], tone=tone, width=1.6, head_size=6.0)
            else:
                self.line(p0[0], p0[1], p1[0], p1[1], tone=tone, width=1.2, dashed=(dashed_outer and is_outer))
        self._track("ray_fan", [apex] + tips)
        return tips

    def reflect_pair(
        self,
        apex: Point2,
        incident_angle_from_normal_deg: float,
        cone_half_angle_deg: float,
        length: float,
        *,
        normal_deg: float = -90.0,
        incident_tone: str = "c4",
        reflected_tone: str = "c3",
        normal_tone: str = "slate",
    ) -> None:
        """Draw an optically exact incidence + reflection cone pair strictly symmetric about the surface normal."""
        ax, ay = apex
        nr = math.radians(normal_deg)
        nx_end = ax + (length * 1.06) * math.cos(nr)
        ny_end = ay + (length * 1.06) * math.sin(nr)
        self.line(ax, ay, nx_end, ny_end, tone=normal_tone, width=1.3, dashed=True)
        # Incident rays arrive from normal_deg - theta toward apex; reflected rays leave along normal_deg + theta.
        self.ray_fan(
            apex,
            normal_deg - incident_angle_from_normal_deg,
            cone_half_angle_deg,
            length,
            count=3,
            tone=incident_tone,
            incoming=True,
        )
        self.ray_fan(
            apex,
            normal_deg + incident_angle_from_normal_deg,
            cone_half_angle_deg,
            length,
            count=3,
            tone=reflected_tone,
            incoming=False,
        )

    def closed_flux_loop(
        self,
        points: Sequence[Point2],
        *,
        tone: str = "c3",
        width: float = 2.0,
        dashed: bool = False,
        head_size: float = 6.0,
    ) -> None:
        """Draw a continuous closed 2D magnetic-flux / fluid loop with consistent edge midpoint arrows."""
        if len(points) < 3:
            return
        col = tone_css(tone, "solid")
        dash = ' stroke-dasharray="4 3"' if dashed else ""
        self._chunks.append(
            f'<path data-ortho-layer="fields" d="{_path_d(points, closed=True)}" fill="none" style="stroke: {col}" '
            f'stroke-width="{_fmt(width)}" stroke-linejoin="round"{dash}/>'
        )
        n = len(points)
        for i in range(n):
            a, b = points[i], points[(i + 1) % n]
            if math.hypot(b[0] - a[0], b[1] - a[1]) < 14.0:
                continue
            mid = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
            nxt = (0.42 * a[0] + 0.58 * b[0], 0.42 * a[1] + 0.58 * b[1])
            dx, dy = nxt[0] - mid[0], nxt[1] - mid[1]
            ln = math.hypot(dx, dy) or 1.0
            ux, uy = dx / ln, dy / ln
            px, py = -uy, ux
            bx, by = nxt[0] - ux * head_size, nxt[1] - uy * head_size
            hw = head_size * 0.42
            pts = [nxt, (bx + px * hw, by + py * hw), (bx - px * hw, by - py * hw)]
            self._chunks.append(f'<polygon data-ortho-layer="fields" points="{_pts_attr(pts)}" style="fill: {col}"/>')
        self._track("flux_loop", points)

    def audit(self, *, tol: float = 6.0) -> list[dict[str, Any]]:
        """Check that all local primitives remain inside this panel's own ``viewBox``."""
        issues: list[dict[str, Any]] = []
        for tag, x, y in self._coords:
            if x < -tol or x > self.width + tol or y < -tol or y > self.height + tol:
                issues.append(
                    {
                        "code": "iso_out_of_viewbox",
                        "severity": "major",
                        "description": (
                            f"2D panel '{self.panel_id}' <{tag}> vertex ({x:.1f}, {y:.1f}) falls outside "
                            f"local viewBox [0..{self.width:.0f}, 0..{self.height:.0f}] "
                            "(check local vs global canvas coordinates)."
                        ),
                    }
                )
                break
        return issues

    def render_svg(self, *, draft: bool = False) -> str:
        draft_frame = ""
        if draft:
            tag = _html.escape(f"{self.panel_id} ({int(round(self.width))}x{int(round(self.height))})")
            draft_frame = (
                f'<g data-layer="draft_overlay">'
                f'<rect x="1" y="1" width="{_fmt(max(2.0, self.width - 2.0))}" height="{_fmt(max(2.0, self.height - 2.0))}" '
                f'fill="none" stroke="#0284C7" stroke-width="1" stroke-dasharray="5 3" opacity="0.72"/>'
                f'<rect x="4" y="4" width="{_fmt(max(56.0, len(tag) * 6.0 + 10.0))}" height="14" rx="3" '
                f'fill="rgba(224,242,254,0.92)" stroke="#0284C7" stroke-width="0.7"/>'
                f'<text x="9" y="14" font-family="Consolas, monospace" font-size="9.5" fill="#0369A1">{tag}</text>'
                f"</g>"
            )
        return (
            f'<svg data-edit="illustration" data-panel-id="{_html.escape(self.panel_id, quote=True)}" '
            f'viewBox="0 0 {_fmt(self.width)} {_fmt(self.height)}" '
            f'style="position:absolute; left:{_fmt(self.left)}px; top:{_fmt(self.top)}px; '
            f'width:{_fmt(self.width)}px; height:{_fmt(self.height)}px;" '
            f'xmlns="http://www.w3.org/2000/svg">'
            f"{''.join(self._chunks)}{draft_frame}</svg>"
        )


_DRAFT_CLAY_CSS = """
  .fig.draft-clay svg.scene,
  .fig.draft-clay svg[data-edit="illustration"] {
    --c1-soft: #F8FAFC; --c1-light: #E2E8F0; --c1-mid: #CBD5E1; --c1-dark: #64748B; --c1: #475569; --c1-ink: #334155;
    --c2-soft: #F8FAFC; --c2-light: #E2E8F0; --c2-mid: #CBD5E1; --c2-dark: #64748B; --c2: #475569; --c2-ink: #334155;
    --c3-soft: #F8FAFC; --c3-light: #E2E8F0; --c3-mid: #CBD5E1; --c3-dark: #64748B; --c3: #475569; --c3-ink: #334155;
    --c4-soft: #F8FAFC; --c4-light: #E2E8F0; --c4-mid: #CBD5E1; --c4-dark: #64748B; --c4: #475569; --c4-ink: #334155;
    --c5-soft: #F8FAFC; --c5-light: #E2E8F0; --c5-mid: #CBD5E1; --c5-dark: #64748B; --c5: #475569; --c5-ink: #334155;
    --c6-soft: #F8FAFC; --c6-light: #E2E8F0; --c6-mid: #CBD5E1; --c6-dark: #64748B; --c6: #475569; --c6-ink: #334155;
    --cmap-2: #CBD5E1; --cmap-5: #E2E8F0; --cmap-8: #F1F5F9;
  }
  .fig.draft-clay [data-role="fixed"] {
    --c1-soft: #E2E8F0; --c1-light: #CBD5E1; --c1-mid: #94A3B8; --c1-dark: #334155; --c1: #334155;
    --c2-soft: #E2E8F0; --c2-light: #CBD5E1; --c2-mid: #94A3B8; --c2-dark: #334155; --c2: #334155;
    --c3-soft: #E2E8F0; --c3-light: #CBD5E1; --c3-mid: #94A3B8; --c3-dark: #334155; --c3: #334155;
    --c4-soft: #E2E8F0; --c4-light: #CBD5E1; --c4-mid: #94A3B8; --c4-dark: #334155; --c4: #334155;
    --c5-soft: #E2E8F0; --c5-light: #CBD5E1; --c5-mid: #94A3B8; --c5-dark: #334155; --c5: #334155;
    --c6-soft: #E2E8F0; --c6-light: #CBD5E1; --c6-mid: #94A3B8; --c6-dark: #334155; --c6: #334155;
  }
  .fig.draft-clay [data-iso-role="coil"] {
    --c1: #EA580C; --c1-light: #FDBA74; --c1-dark: #9A3412;
    --c2: #EA580C; --c2-light: #FDBA74; --c2-dark: #9A3412;
    --c3: #EA580C; --c3-light: #FDBA74; --c3-dark: #9A3412;
    --c4: #EA580C; --c4-light: #FDBA74; --c4-dark: #9A3412;
    --c5: #EA580C; --c5-light: #FDBA74; --c5-dark: #9A3412;
    --c6: #EA580C; --c6-light: #FDBA74; --c6-dark: #9A3412;
  }
  .fig.draft-clay [data-layer="fields"],
  .fig.draft-clay [data-ortho-layer="fields"] {
    --c1: #0284C7; --c1-light: #7DD3FC;
    --c2: #DC2626; --c2-light: #FCA5A5;
    --c3: #0D9488; --c3-light: #5EEAD4;
    --c4: #D97706; --c4-light: #FDE68A;
    --c5: #7C3AED; --c5-light: #DDD6FE;
    --c6: #DB2777; --c6-light: #FBCFE8;
  }
  .fig.draft-clay [data-layer="forces"],
  .fig.draft-clay [data-iso-role="arrow"],
  .fig.draft-clay [data-ortho-layer="forces"] {
    --c1: #2563EB; --c2: #DC2626; --c3: #059669; --c4: #D97706; --c5: #7C3AED; --c6: #DB2777;
  }
  .fig.draft-clay [data-layer="skeleton"] line,
  .fig.draft-clay [data-layer="skeleton"] path {
    stroke: #0284C7 !important;
  }
  .draft-banner {
    position: absolute; right: 12px; top: 8px; padding: 3px 9px; border-radius: 4px;
    background: rgba(15, 23, 42, 0.86); color: #F8FAFC; font-family: Consolas, monospace;
    font-size: 11px; letter-spacing: 0.2px; z-index: 20;
  }
  .draft-banner.fail { background: rgba(185, 28, 28, 0.92); }
"""


def build_svg25d_html(
    scene: IsoScene,
    *,
    panels: Sequence[OrthoPanel] = (),
    labels: Sequence[dict[str, Any]] = (),
    legend_items: Sequence[tuple[str, str]] = (),
    extra_css: str = "",
    title: str = "2.5D Mechanism Schematic",
    draft: bool = False,
) -> tuple[str, AuditReport]:
    """Assemble a complete Workbench-compatible Flat-2.5D HTML+SVG+KaTeX document and its audit report.

    When ``draft=True``, renders a monochrome architectural clay/grey-box diagnostic draft (visible skeleton
    guides + anchor crosshairs + part-ID badges + vivid rays/flux/forces, with prose labels & legend suppressed)
    for fast Step-1 geometric verification before painting final palette colors and labels.
    """
    report = scene.audit()
    all_issues = list(report.issues)
    for p in panels:
        all_issues.extend(p.audit())
    combined_report = AuditReport(
        ok=len(all_issues) == 0,
        issues=all_issues,
        solid_count=report.solid_count,
        segment_count=report.segment_count,
    )

    label_divs: list[str] = []
    if not draft:
        for lb in labels:
            text = str(lb.get("text") or "")
            left = float(lb.get("left") or 0.0)
            top = float(lb.get("top") or 0.0)
            kind = str(lb.get("kind") or "text").strip().lower()
            align = str(lb.get("align") or "left").strip().lower()
            tone = str(lb.get("tone") or "").strip()
            width = lb.get("width")
            data_edit = "formula" if kind == "formula" else "text"
            cls = "lbl panel-title" if kind == "panel" else "lbl"
            style_bits = [f"left:{_fmt(left)}px", f"top:{_fmt(top)}px"]
            if align in ("center", "right"):
                style_bits.append(f"text-align:{align}")
                if align == "center":
                    style_bits.append("transform:translateX(-50%)")
                elif align == "right":
                    style_bits.append("transform:translateX(-100%)")
            if tone:
                style_bits.append(f"color:{tone_css(tone, 'ink')}")
            if width is not None:
                style_bits.append(f"width:{_fmt(float(width))}px")
            label_divs.append(f'<div class="{cls}" data-edit="{data_edit}" style="{"; ".join(style_bits)};">{text}</div>')

    legend_html = ""
    if legend_items and not draft:
        chips: list[str] = []
        for tone_key, desc in legend_items:
            sw_col = tone_css(tone_key, "solid")
            chips.append(
                f'<span class="lg-item"><span class="lg-sw" style="background:{sw_col};"></span>'
                f"{_html.escape(desc)}</span>"
            )
        legend_html = f'<div class="legend-bar" data-edit="card">{"".join(chips)}</div>'

    draft_banner_html = ""
    if draft:
        st_cls = "draft-banner" if combined_report.ok else "draft-banner fail"
        st_txt = (
            f"DRAFT CLAY · {combined_report.solid_count} solids · ISO_AUDIT: PASS"
            if combined_report.ok
            else f"DRAFT CLAY · {combined_report.solid_count} solids · ISO_AUDIT: FAIL ({len(combined_report.issues)})"
        )
        draft_banner_html = f'<div class="{st_cls}">{_html.escape(st_txt)}</div>'

    fig_cls = "fig draft-clay" if draft else "fig"
    draft_css = _DRAFT_CLAY_CSS if draft else ""
    w_px = _fmt(scene.width)
    h_px = _fmt(scene.height)
    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{_html.escape(title)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #FFFFFF; font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", Arial, sans-serif; color: #1E293B; }}
  .fig {{ position: relative; width: {w_px}px; height: {h_px}px; background: #FFFFFF; overflow: hidden; }}
  .fig svg.scene {{ position: absolute; left: 0; top: 0; width: {w_px}px; height: {h_px}px; }}
  .lbl {{ position: absolute; font-size: 17px; line-height: 1.32; color: #1E293B; white-space: nowrap; }}
  .lbl.panel-title {{ font-size: 18px; font-weight: 700; color: #0F172A; }}
  .lbl .sub {{ font-size: 16.5px; color: #475569; }}
  .katex {{ font-size: 1.05em !important; }}
  .legend-bar {{ position: absolute; left: 24px; bottom: 10px; display: flex; gap: 16px; align-items: center; padding: 5px 12px; border: 1px solid #E2E8F0; border-radius: 6px; background: #F8FAFC; font-size: 16px; color: #334155; }}
  .lg-item {{ display: inline-flex; align-items: center; gap: 6px; }}
  .lg-sw {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
  {draft_css}
  {extra_css}
</style>
</head>
<body>
<div class="{fig_cls}">
  {scene.render_svg(css_class="scene", draft=draft)}
  {"".join(p.render_svg(draft=draft) for p in panels)}
  {"".join(label_divs)}
  {legend_html}
  {draft_banner_html}
</div>
</body>
</html>
"""
    return html_doc, combined_report


def write_svg25d_html(
    html_path: str | Path,
    scene: IsoScene,
    *,
    panels: Sequence[OrthoPanel] = (),
    labels: Sequence[dict[str, Any]] = (),
    legend_items: Sequence[tuple[str, str]] = (),
    extra_css: str = "",
    title: str = "2.5D Mechanism Schematic",
    draft: bool | None = None,
) -> AuditReport:
    """Write ``picture.html`` (or ``draft.html`` in clay mode) AND a hash-bound ``iso_audit.json`` sidecar.

    When ``draft is None``, automatically inspects ``--draft`` in ``sys.argv`` (or ``NMA_ISO_DRAFT=1``).
    If auto-activated via CLI on ``picture.html``, redirects output to ``draft.html`` + ``draft_iso_audit.json``
    so running ``python build_svg.py --draft`` never overwrites ``picture.html``.
    """
    eff_draft = is_draft_cli() if draft is None else bool(draft)
    out_path = Path(html_path)
    if draft is None and eff_draft and out_path.name == "picture.html":
        out_path = out_path.parent / "draft.html"

    html_text, report = build_svg25d_html(
        scene,
        panels=panels,
        labels=labels,
        legend_items=legend_items,
        extra_css=extra_css,
        title=title,
        draft=eff_draft,
    )
    out_bytes = html_text.encode("utf-8")
    out_path.write_bytes(out_bytes)
    digest = hashlib.sha256(out_bytes).hexdigest()
    audit_name = f"{out_path.stem}_iso_audit.json" if eff_draft else "iso_audit.json"
    audit_path = out_path.parent / audit_name
    audit_path.write_text(json.dumps(report.to_dict(html_sha256=digest), ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def load_matching_iso_audit(html_path: Path) -> list[dict[str, Any]]:
    """Load matching ``iso_audit.json`` (or ``<stem>_iso_audit.json``) sidecar issues when SHA-256 matches ``html_path``."""
    if not html_path.is_file():
        return []
    candidates = [
        html_path.parent / f"{html_path.stem}_iso_audit.json",
        html_path.parent / "iso_audit.json",
    ]
    actual_hash: str | None = None
    for audit_path in candidates:
        if not audit_path.is_file():
            continue
        try:
            payload = json.loads(audit_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(payload, dict):
            continue
        recorded_hash = str(payload.get("html_sha256") or "").strip()
        if recorded_hash:
            if actual_hash is None:
                actual_hash = hashlib.sha256(html_path.read_bytes()).hexdigest()
            if recorded_hash != actual_hash:
                continue
        raw_issues = payload.get("issues")
        if isinstance(raw_issues, list):
            return [dict(i) for i in raw_issues if isinstance(i, dict)]
    return []
