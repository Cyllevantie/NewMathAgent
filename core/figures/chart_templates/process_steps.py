# -*- coding: utf-8 -*-
"""分步流程示意图：2×3 个几何小步，按阅读顺序讲完一个策略。"""
from __future__ import annotations

import math
import os
import sys
from collections.abc import Mapping

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors as mcolors
from matplotlib import patches
from matplotlib.patches import FancyArrowPatch, PathPatch
from matplotlib.path import Path as MplPath

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.labelsize"] = 9.5
plt.rcParams["xtick.labelsize"] = 8.5
plt.rcParams["ytick.labelsize"] = 8.5
plt.rcParams["legend.fontsize"] = 8.5
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"

INK = "#1F2937"
MUTED = "#64748B"
GRID = "#CBD5E1"
BOX = "#94A3B8"

# Semantic colour aliases mapped onto the shared palette.
_COLOR_ALIASES = {
    "ink": INK,
    "muted": MUTED,
    "slate": "#64748B",
    "blue": PALETTE[0 % len(PALETTE)],
    "teal": PALETTE[1 % len(PALETTE)],
    "orange": PALETTE[2 % len(PALETTE)],
    "red": PALETTE[3 % len(PALETTE)],
    "green": PALETTE[4 % len(PALETTE)],
    "purple": PALETTE[5 % len(PALETTE)],
    "gold": PALETTE[6 % len(PALETTE)],
    "gray": "#94A3B8",
}


def _geom_color(value, default):
    """Resolve a semantic colour name or literal colour into a matplotlib colour."""
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    key = text.lower()
    if key in _COLOR_ALIASES:
        return _COLOR_ALIASES[key]
    try:
        mcolors.to_rgba(text)
        return text
    except (ValueError, TypeError):
        return default


def _geom_hull(points):
    """Monotone-chain convex hull for a small set of 2-D points."""
    pts = np.asarray(points, dtype=float)
    if pts.ndim != 2 or pts.shape[0] < 3:
        return pts.tolist()
    pts = np.unique(pts, axis=0)
    if pts.shape[0] < 3:
        return pts.tolist()
    pts = pts[np.lexsort((pts[:, 1], pts[:, 0]))]

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in pts[::-1]:
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.asarray(lower[:-1] + upper[:-1], dtype=float).tolist()


def geom_panel(ax, spec: Mapping):
    """Draw a declarative 2-D geometry diagram from a mapping spec."""
    if not isinstance(spec, Mapping):
        raise ValueError("geom_panel needs a mapping spec")

    accent = PALETTE[0 % len(PALETTE)]
    grid = spec.get("grid")

    # ---------------------------------------------------------------- regions
    for region in spec.get("regions") or []:
        if not isinstance(region, Mapping):
            continue
        kind = str(region.get("kind") or "polygon").lower()
        edge = _geom_color(region.get("edge"), accent)
        face = _geom_color(region.get("face"), "#DBEAFE")
        fill_alpha = float(region.get("alpha", 0.38))
        edge_alpha = float(region.get("edge_alpha", fill_alpha))
        face_is_none = str(region.get("face") or "").strip().lower() in {"", "none"}
        face_color = "none" if face_is_none else mcolors.to_rgba(face, fill_alpha)
        common = {
            "facecolor": face_color,
            "edgecolor": mcolors.to_rgba(edge, edge_alpha),
            "lw": float(region.get("lw", 1.0)),
            "ls": region.get("ls", "-"),
            "hatch": region.get("hatch"),
            "zorder": float(region.get("zorder", 1)),
        }
        patch = None
        if kind == "circle":
            center = region.get("center") or (0.0, 0.0)
            patch = patches.Circle(
                (float(center[0]), float(center[1])), float(region["r"]), **common
            )
        elif kind in {"polygon", "band"}:
            rings = [np.asarray(region.get("xy") or [], float)]
            rings += [np.asarray(hole, float) for hole in region.get("holes") or []]
            rings = [ring for ring in rings if len(ring) >= 3]
            if len(rings) > 1:
                verts, codes = [], []
                for ring in rings:
                    verts.extend(ring.tolist())
                    verts.append(ring[0].tolist())
                    codes.extend(
                        [MplPath.MOVETO]
                        + [MplPath.LINETO] * (len(ring) - 1)
                        + [MplPath.CLOSEPOLY]
                    )
                patch = PathPatch(MplPath(np.asarray(verts, float), codes), **common)
            elif rings:
                patch = patches.Polygon(rings[0], closed=True, **common)
        elif kind == "hull":
            hull = _geom_hull(region.get("points") or region.get("xy") or [])
            if len(hull) >= 3:
                patch = patches.Polygon(np.asarray(hull, float), closed=True, **common)
        elif kind in {"sector", "annulus"}:
            center = region.get("center") or (0.0, 0.0)
            outer = float(region.get("r_outer", region.get("r", 1.0)))
            inner = float(region.get("r_inner", 0.0)) if kind == "annulus" else 0.0
            theta1 = float(region.get("theta1", 0.0))
            theta2 = float(region.get("theta2", 360.0))
            if theta2 < theta1:
                theta1, theta2 = theta2, theta1
            patch = patches.Wedge(
                (float(center[0]), float(center[1])),
                outer,
                theta1,
                theta2,
                width=outer - inner,
                **common,
            )
        if patch is None:
            continue
        ax.add_patch(patch)
        if region.get("label"):
            pos = region.get("label_pos")
            if pos is None:
                pos = region.get("center") or (0.0, 0.0)
            anchor = region.get("label_anchor")
            if region.get("label_leader") and anchor:
                ax.plot(
                    [float(anchor[0]), float(pos[0])],
                    [float(anchor[1]), float(pos[1])],
                    color=region.get("label_color", INK),
                    lw=0.6,
                    alpha=0.75,
                    zorder=float(region.get("zorder", 1)) + 4,
                )
            ax.text(
                float(pos[0]),
                float(pos[1]),
                str(region["label"]),
                ha=region.get("label_ha", "center"),
                va=region.get("label_va", "center"),
                fontsize=float(region.get("label_size", 8.8)),
                color=region.get("label_color", INK),
                zorder=float(region.get("zorder", 1)) + 5,
                bbox=(
                    {"facecolor": "white", "edgecolor": "none", "alpha": 0.55, "pad": 0.8}
                    if region.get("label_bbox", True)
                    else None
                ),
            )

    # ------------------------------------------------------------------ lines
    for line in spec.get("lines") or []:
        if not isinstance(line, Mapping):
            continue
        xs = np.asarray(line.get("x") or [], float)
        ys = np.asarray(line.get("y") or [], float)
        if xs.size < 2 or xs.size != ys.size:
            continue
        color = _geom_color(line.get("color"), INK)
        lw = float(line.get("lw", 1.3))
        ax.plot(
            xs,
            ys,
            color=color,
            lw=lw,
            ls=line.get("ls", "-"),
            alpha=float(line.get("alpha", 1.0)),
            marker=line.get("marker"),
            ms=float(line.get("ms", 4.0)),
            zorder=float(line.get("zorder", 3)),
        )
        if line.get("arrow") and xs.size >= 2:
            ax.annotate(
                "",
                xy=(xs[-1], ys[-1]),
                xytext=(xs[-2], ys[-2]),
                arrowprops={
                    "arrowstyle": "-|>",
                    "color": color,
                    "lw": lw,
                    "mutation_scale": 9,
                },
                zorder=float(line.get("zorder", 3)) + 1,
            )

    # ----------------------------------------------------------------- arrows
    for arrow in spec.get("arrows") or []:
        if not isinstance(arrow, Mapping):
            continue
        start = arrow.get("start") or arrow.get("p0")
        end = arrow.get("end") or arrow.get("p1")
        if not start or not end:
            continue
        color = _geom_color(arrow.get("color"), accent)
        ax.annotate(
            "",
            xy=(float(end[0]), float(end[1])),
            xytext=(float(start[0]), float(start[1])),
            arrowprops={
                "arrowstyle": arrow.get("style", "-|>"),
                "color": color,
                "lw": float(arrow.get("lw", 1.1)),
                "mutation_scale": float(arrow.get("scale", 9)),
            },
            zorder=float(arrow.get("zorder", 4)),
        )
        if arrow.get("label"):
            tx = float(arrow.get("text_x", (float(start[0]) + float(end[0])) / 2))
            ty = float(arrow.get("text_y", (float(start[1]) + float(end[1])) / 2))
            ax.text(
                tx,
                ty,
                str(arrow["label"]),
                ha=arrow.get("ha", "center"),
                va=arrow.get("va", "bottom"),
                fontsize=float(arrow.get("fontsize", 8.8)),
                color=color,
                zorder=float(arrow.get("zorder", 4)) + 1,
            )

    # ------------------------------------------------------------------- rays
    for ray in spec.get("rays") or []:
        if not isinstance(ray, Mapping):
            continue
        origin = ray.get("origin") or (0.0, 0.0)
        angle = np.deg2rad(float(ray.get("angle", 0.0)))
        length = float(ray.get("length", 1.0))
        x1 = float(origin[0]) + length * np.cos(angle)
        y1 = float(origin[1]) + length * np.sin(angle)
        color = _geom_color(ray.get("color"), accent)
        ax.plot(
            [float(origin[0]), x1],
            [float(origin[1]), y1],
            color=color,
            lw=float(ray.get("lw", 1.1)),
            ls=ray.get("ls", "-"),
            zorder=float(ray.get("zorder", 3)),
        )
        if ray.get("arrow"):
            ax.annotate(
                "",
                xy=(x1, y1),
                xytext=(float(origin[0]), float(origin[1])),
                arrowprops={
                    "arrowstyle": "-|>",
                    "color": color,
                    "lw": float(ray.get("lw", 1.1)),
                    "mutation_scale": 8,
                },
            )
        if ray.get("label"):
            at = float(ray.get("label_at", 0.62))
            lx = float(origin[0]) + at * (x1 - float(origin[0]))
            ly = float(origin[1]) + at * (y1 - float(origin[1]))
            ax.text(
                lx,
                ly,
                str(ray["label"]),
                ha=ray.get("ha", "center"),
                va=ray.get("va", "bottom"),
                fontsize=float(ray.get("fontsize", 8.8)),
                color=color,
                zorder=float(ray.get("zorder", 3)) + 1,
            )

    # ------------------------------------------------------------ circular arcs
    for arc in spec.get("arcs") or []:
        if not isinstance(arc, Mapping):
            continue
        center = arc.get("center") or (0.0, 0.0)
        radius = float(arc.get("r", 1.0))
        color = _geom_color(arc.get("color"), MUTED)
        ax.add_patch(
            patches.Arc(
                (float(center[0]), float(center[1])),
                2 * radius,
                2 * radius,
                theta1=float(arc.get("theta1", 0.0)),
                theta2=float(arc.get("theta2", 360.0)),
                color=color,
                lw=float(arc.get("lw", 1.0)),
                ls=arc.get("ls", "-"),
                zorder=float(arc.get("zorder", 3)),
            )
        )

    # ------------------------------------------------------------------ points
    for point in spec.get("points") or []:
        if not isinstance(point, Mapping):
            continue
        x = float(point["x"])
        y = float(point["y"])
        color = _geom_color(point.get("color"), INK)
        size = float(point.get("size", 22.0))
        marker = point.get("marker", "o")
        unfilled = marker in {"x", "+", "1", "2", "3", "4"}
        scatter_kw = {
            "s": size,
            "marker": marker,
            "color": color,
            "zorder": float(point.get("zorder", 6)),
        }
        if point.get("hollow"):
            scatter_kw.update(
                facecolor="none",
                edgecolor=color,
                linewidths=float(point.get("edge_width", 1.0)),
            )
        elif not unfilled:
            scatter_kw.update(
                edgecolor=point.get("edge", "white"),
                linewidth=float(point.get("edge_width", 0.6)),
            )
        ax.scatter([x], [y], **scatter_kw)
        text_value = point["text"] if "text" in point else point.get("label")
        if text_value:
            ax.text(
                x + float(point.get("dx", 0.0)),
                y + float(point.get("dy", 0.0)),
                str(text_value),
                ha=point.get("ha", "left"),
                va=point.get("va", "center"),
                fontsize=float(point.get("fontsize", 8.8)),
                color=point.get("text_color", color),
                zorder=float(point.get("zorder", 6)) + 1,
            )

    # -------------------------------------------------------------- angle arcs
    for angle in spec.get("angles") or []:
        if not isinstance(angle, Mapping):
            continue
        center = angle.get("center") or (0.0, 0.0)
        radius = float(angle.get("r", 1.0))
        a0 = float(angle.get("a0", 0.0))
        a1 = float(angle.get("a1", 90.0))
        if a1 < a0:
            a0, a1 = a1, a0
        color = _geom_color(angle.get("color"), MUTED)
        ax.add_patch(
            patches.Arc(
                (float(center[0]), float(center[1])),
                2 * radius,
                2 * radius,
                theta1=a0,
                theta2=a1,
                color=color,
                lw=float(angle.get("lw", 1.0)),
                zorder=float(angle.get("zorder", 4)),
            )
        )
        if angle.get("text"):
            mid = np.deg2rad((a0 + a1) / 2.0)
            ax.text(
                float(center[0]) + 1.22 * radius * np.cos(mid),
                float(center[1]) + 1.22 * radius * np.sin(mid),
                str(angle["text"]),
                ha="center",
                va="center",
                fontsize=float(angle.get("fontsize", 8.5)),
                color=color,
                zorder=float(angle.get("zorder", 4)) + 1,
            )

    # -------------------------------------------------------------- dimensions
    for dim in spec.get("dims") or []:
        if not isinstance(dim, Mapping):
            continue
        p0 = dim.get("p0") or dim.get("start")
        p1 = dim.get("p1") or dim.get("end")
        if not p0 or not p1:
            continue
        color = _geom_color(dim.get("color"), MUTED)
        shrink = float(dim.get("shrink", 2.0))
        ax.add_patch(
            FancyArrowPatch(
                (float(p0[0]), float(p0[1])),
                (float(p1[0]), float(p1[1])),
                arrowstyle="<->",
                mutation_scale=float(dim.get("scale", 8)),
                color=color,
                lw=float(dim.get("lw", 0.9)),
                shrinkA=shrink,
                shrinkB=shrink,
                zorder=float(dim.get("zorder", 4)),
            )
        )
        if dim.get("text"):
            dim_bbox = {"facecolor": "white", "edgecolor": "none", "alpha": 0.78, "pad": 0.5}
            if dim.get("text_x") is not None and dim.get("text_y") is not None:
                tx, ty = float(dim["text_x"]), float(dim["text_y"])
                ax.text(
                    tx,
                    ty,
                    str(dim["text"]),
                    ha=dim.get("ha", "center"),
                    va=dim.get("va", "center"),
                    fontsize=float(dim.get("fontsize", 8.5)),
                    color=color,
                    zorder=float(dim.get("zorder", 4)) + 1,
                    bbox=dim_bbox,
                )
                dx, dy = float(p1[0]) - float(p0[0]), float(p1[1]) - float(p0[1])
                length_sq = dx * dx + dy * dy
                if length_sq > 1e-12:
                    t = max(
                        0.0,
                        min(
                            1.0,
                            ((tx - float(p0[0])) * dx + (ty - float(p0[1])) * dy)
                            / length_sq,
                        ),
                    )
                    cx = float(p0[0]) + t * dx
                    cy = float(p0[1]) + t * dy
                    span = max(abs(float(v)) for v in (p0[0], p1[0], p0[1], p1[1])) or 1.0
                    if math.hypot(tx - cx, ty - cy) > 0.03 * span:
                        ax.plot(
                            [cx, tx],
                            [cy, ty],
                            color=color,
                            lw=0.5,
                            ls=":",
                            alpha=0.8,
                            zorder=float(dim.get("zorder", 4)),
                        )
            else:
                ax.annotate(
                    str(dim["text"]),
                    xy=(
                        (float(p0[0]) + float(p1[0])) / 2,
                        (float(p0[1]) + float(p1[1])) / 2,
                    ),
                    xytext=(0, float(dim.get("offset", 7))),
                    textcoords="offset points",
                    ha=dim.get("ha", "center"),
                    va=dim.get("va", "bottom"),
                    fontsize=float(dim.get("fontsize", 8.5)),
                    color=color,
                    zorder=float(dim.get("zorder", 4)) + 1,
                    bbox=dim_bbox,
                )

    # -------------------------------------------------------------- text boxes
    for text in spec.get("texts") or []:
        if not isinstance(text, Mapping):
            continue
        extra = {}
        if str(text.get("coords") or "data").lower() == "axes":
            extra = {
                "transform": ax.transAxes,
                "clip_on": bool(text.get("clip_on", False)),
            }
        ax.text(
            float(text["x"]),
            float(text["y"]),
            str(text.get("text", "")),
            ha=text.get("ha", "center"),
            va=text.get("va", "center"),
            fontsize=float(text.get("fontsize", 8.8)),
            color=_geom_color(text.get("color"), INK),
            rotation=float(text.get("rotation", 0.0)),
            zorder=float(text.get("zorder", 7)),
            bbox=(
                {
                    "boxstyle": "round,pad=0.30",
                    "facecolor": "white",
                    "edgecolor": BOX,
                    "alpha": 0.92,
                }
                if text.get("bbox")
                else None
            ),
            **extra,
        )

    # -------------------------------------------------------- frame and limits
    if spec.get("xlim") is not None:
        ax.set_xlim(*[float(v) for v in spec["xlim"]])
    if spec.get("ylim") is not None:
        ax.set_ylim(*[float(v) for v in spec["ylim"]])
    if spec.get("equal", True):
        ax.set_aspect("equal", adjustable="box")
    if spec.get("ticks", True):
        ax.tick_params(labelsize=plt.rcParams["xtick.labelsize"])
    else:
        ax.set_xticks([])
        ax.set_yticks([])
    if spec.get("xticks") is not None:
        ax.set_xticks([float(value) for value in spec["xticks"]])
    if spec.get("yticks") is not None:
        ax.set_yticks([float(value) for value in spec["yticks"]])
    if not spec.get("axis", True):
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.axis("off")
    else:
        if grid:
            ax.grid(
                True,
                axis="both" if str(grid) in {"xy", "both"} else str(grid),
                color=GRID,
                linewidth=0.6,
            )
        for side in ("top", "right"):
            ax.spines[side].set_visible(bool(spec.get("frame")))
        for side in ("left", "bottom"):
            ax.spines[side].set_color("#334155")
            ax.spines[side].set_linewidth(0.8)
        if spec.get("xlabel"):
            ax.set_xlabel(str(spec["xlabel"]))
        if spec.get("ylabel"):
            ax.set_ylabel(str(spec["ylabel"]))
    ax.margins(0.03)
    return ax


# ---------------------------------------------------------------------------
# Figure layout
# ---------------------------------------------------------------------------
STYLE = {
    "figsize": (7.4, 4.8),
    "left": 0.03,
    "right": 0.03,
    "bottom": 0.04,
    "top": 0.94,
    "gap_x": 0.02,
    "gap_y": 0.04,
}


def _point_spec(extra):
    spec = {
        "xlim": [-1.0, 1.0],
        "ylim": [-1.0, 1.0],
        "regions": [],
        "points": [],
        "lines": [],
    }
    spec.update(extra)
    return spec


def demo_data():
    return {
        "steps": [
            {
                "label": "1 构造候选集",
                "spec": _point_spec(
                    {
                        "regions": [
                            {
                                "kind": "circle",
                                "center": [0.0, 0.0],
                                "r": 0.55,
                                "face": "blue",
                                "alpha": 0.16,
                                "label": None,
                            }
                        ],
                        "points": [
                            {"x": 0.0, "y": 0.0, "marker": "*", "color": "red", "size": 90}
                        ],
                    }
                ),
            },
            {
                "label": "2 联合选择",
                "spec": _point_spec(
                    {
                        "regions": [
                            {
                                "kind": "polygon",
                                "xy": [[-0.1, -0.45], [0.55, -0.1], [0.2, 0.45]],
                                "face": "teal",
                                "alpha": 0.24,
                                "label": None,
                            }
                        ],
                        "points": [
                            {
                                "x": -0.7,
                                "y": -0.6,
                                "marker": "o",
                                "color": "red",
                                "text": "S",
                                "dx": -0.18,
                                "dy": -0.18,
                                "ha": "right",
                            },
                            {
                                "x": 0.8,
                                "y": 0.6,
                                "marker": "o",
                                "color": "ink",
                                "text": "P",
                                "dx": 0.12,
                                "dy": 0.12,
                            },
                        ],
                        "lines": [
                            {
                                "x": [-0.7, 0.8],
                                "y": [-0.6, 0.6],
                                "color": "slate",
                                "ls": "--",
                            }
                        ],
                    }
                ),
            },
            {
                "label": "3 回补圆",
                "spec": _point_spec(
                    {
                        "regions": [
                            {
                                "kind": "circle",
                                "center": [0.0, 0.0],
                                "r": 0.42,
                                "face": "orange",
                                "alpha": 0.30,
                                "label": None,
                            },
                            {
                                "kind": "annulus",
                                "center": [0.0, 0.0],
                                "r_inner": 0.42,
                                "r_outer": 0.58,
                                "theta1": -30,
                                "theta2": 30,
                                "face": "teal",
                                "alpha": 0.22,
                            },
                        ],
                        "points": [{"x": 0.0, "y": 0.0, "marker": "o", "color": "red"}],
                    }
                ),
            },
            {
                "label": "4 优化路径",
                "spec": _point_spec(
                    {
                        "points": [
                            {
                                "x": -0.8,
                                "y": -0.6,
                                "marker": "*",
                                "color": "blue",
                                "text": "S",
                                "dx": -0.18,
                                "dy": -0.18,
                                "ha": "right",
                            },
                            {
                                "x": 0.6,
                                "y": 0.5,
                                "marker": "D",
                                "color": "ink",
                                "text": "P",
                                "dx": 0.12,
                                "dy": 0.12,
                            },
                        ],
                        "lines": [
                            {
                                "x": [-0.8, -0.2, 0.3, 0.6],
                                "y": [-0.6, 0.4, 0.1, 0.5],
                                "color": "blue",
                                "lw": 1.5,
                                "marker": "o",
                                "arrow": True,
                            }
                        ],
                    }
                ),
            },
            {
                "label": "5 执行并更新",
                "spec": _point_spec(
                    {
                        "regions": [
                            {
                                "kind": "circle",
                                "center": [0.0, 0.0],
                                "r": 0.65,
                                "face": "blue",
                                "alpha": 0.10,
                            },
                            {
                                "kind": "circle",
                                "center": [0.2, 0.0],
                                "r": 0.42,
                                "face": "teal",
                                "alpha": 0.18,
                                "label": None,
                            },
                        ],
                        "points": [{"x": 0.2, "y": 0.0, "marker": "o", "color": "red"}],
                    }
                ),
            },
            {
                "label": "6 检查结束条件",
                "spec": _point_spec(
                    {
                        "regions": [
                            {
                                "kind": "polygon",
                                "xy": [[0.0, 0.55], [0.75, 0.0], [0.0, -0.55], [-0.75, 0.0]],
                                "face": "orange",
                                "alpha": 0.16,
                                "edge": "orange",
                                "ls": "-",
                            }
                        ],
                        "texts": [
                            {
                                "x": 0.0,
                                "y": 0.0,
                                "text": "N 或任务空？",
                                "ha": "center",
                                "va": "center",
                            }
                        ],
                    }
                ),
            },
        ],
        "cols": 3,
    }


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    steps = options.get("steps") or []
    if not steps:
        raise ValueError("分步流程示意图需要 steps 列表")
    cols = int(options.get("cols", 3))
    rows = (len(steps) + cols - 1) // cols
    width = (1 - STYLE["left"] - STYLE["right"] - STYLE["gap_x"] * (cols - 1)) / cols
    height = (STYLE["top"] - STYLE["bottom"] - STYLE["gap_y"] * (rows - 1)) / rows
    axes = []
    rects = []
    for index, step in enumerate(steps):
        row, col = divmod(index, cols)
        rect = [
            STYLE["left"] + col * (width + STYLE["gap_x"]),
            STYLE["top"] - (row + 1) * height - row * STYLE["gap_y"],
            width,
            height,
        ]
        rects.append(rect)
        ax = fig.add_axes(rect)
        spec = dict(step.get("spec") or {})
        spec.setdefault("axis", False)
        spec.setdefault("ticks", False)
        spec.setdefault("equal", True)
        spec.setdefault("legend", False)
        geom_panel(ax, spec)
        label = step.get("label")
        if label:
            ax.text(
                0.02,
                0.98,
                str(label),
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize=plt.rcParams["font.size"] * 0.9,
                color=INK,
                zorder=9,
            )
        axes.append(ax)

    for index in range(len(rects) - 1):
        left, right = rects[index], rects[index + 1]
        if index % cols == cols - 1:
            if cols == 1:
                x = left[0] + left[2] * 0.5
                start = (x, left[1] - STYLE["gap_y"] * 0.18)
                end = (x, right[1] + right[3] + STYLE["gap_y"] * 0.18)
            else:
                y = left[1] - STYLE["gap_y"] * 0.5
                start = (left[0] + left[2] - STYLE["gap_y"] * 0.18, y)
                end = (right[0] + STYLE["gap_y"] * 0.18, y)
            fig.add_artist(
                FancyArrowPatch(
                    start,
                    end,
                    transform=fig.transFigure,
                    arrowstyle="-|>",
                    mutation_scale=7,
                    color="#94A3B8",
                    lw=0.8,
                    shrinkA=0,
                    shrinkB=0,
                )
            )
            continue
        x0 = left[0] + left[2] + STYLE["gap_x"] * 0.18
        x1 = right[0] - STYLE["gap_x"] * 0.18
        y = left[1] + left[3] * 0.5
        fig.add_artist(
            FancyArrowPatch(
                (x0, y),
                (x1, y),
                transform=fig.transFigure,
                arrowstyle="-|>",
                mutation_scale=7,
                color="#94A3B8",
                lw=0.8,
            )
        )
    return axes


def main() -> None:
    cid = "process_steps"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
