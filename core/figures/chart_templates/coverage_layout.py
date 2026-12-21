# -*- coding: utf-8 -*-
"""覆盖布局图：站点、覆盖圆、目标边界与近站凸包同屏。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.patches import FancyArrowPatch
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.labelsize"] = 10.0
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

INK = "#1F2937"
MUTED = "#64748B"
GRID = "#E2E8F0"
SPINE = "#334155"


def _convex_hull(points):
    """Monotone-chain convex hull of a 2-D point set."""
    pts = np.asarray(points, dtype=float)
    if pts.shape[0] < 3:
        return pts
    order = np.lexsort((pts[:, 1], pts[:, 0]))
    pts = pts[order]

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
    return np.asarray(lower[:-1] + upper[:-1], dtype=float)


def _rgba(color, alpha):
    return mpl.colors.to_rgba(color, alpha)


def draw_coverage_layout(ax, data):
    """Draw the coverage-layout geometry schematic."""
    xlim = data["xlim"]
    ylim = data["ylim"]

    # --- regions -----------------------------------------------------------
    for region in data.get("regions", []):
        kind = str(region.get("kind", "polygon")).lower()
        edge = region.get("edge", PALETTE[0])
        face = region.get("face", PALETTE[0])
        fill_alpha = float(region.get("alpha", 0.35))
        edge_alpha = float(region.get("edge_alpha", fill_alpha))
        face_is_none = str(face).strip().lower() in {"", "none"}
        face_color = "none" if face_is_none else _rgba(face, fill_alpha)
        common = {
            "facecolor": face_color,
            "edgecolor": _rgba(edge, edge_alpha),
            "lw": float(region.get("lw", 1.0)),
            "ls": region.get("ls", "-"),
            "zorder": float(region.get("zorder", 1)),
        }
        label = region.get("label")
        if label and not face_is_none:
            common["label"] = str(label)

        patch = None
        if kind == "circle":
            cx, cy = region.get("center", (0.0, 0.0))
            patch = patches.Circle((float(cx), float(cy)),
                                   float(region["r"]), **common)
        elif kind == "hull":
            hull = _convex_hull(region.get("points", []))
            if hull.shape[0] >= 3:
                patch = patches.Polygon(hull, closed=True, **common)
        elif kind == "polygon":
            xy = np.asarray(region.get("xy", []), dtype=float)
            if xy.shape[0] >= 3:
                patch = patches.Polygon(xy, closed=True, **common)

        if patch is None:
            continue
        ax.add_patch(patch)

        if label and face_is_none:
            ax.plot([], [], color=_rgba(edge, edge_alpha),
                    ls=region.get("ls", "-"),
                    lw=float(region.get("lw", 1.0)),
                    label=str(label))

        if label:
            pos = region.get("label_pos")
            if pos is None:
                pos = region.get("center", (0.0, 0.0))
            ax.text(float(pos[0]), float(pos[1]), str(label),
                    ha=region.get("label_ha", "center"),
                    va=region.get("label_va", "center"),
                    fontsize=float(region.get("label_size", 9.0)),
                    color=region.get("label_color", INK),
                    zorder=float(region.get("zorder", 1)) + 5,
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.55, "pad": 0.8})

    # --- points ------------------------------------------------------------
    for point in data.get("points", []):
        x = float(point["x"])
        y = float(point["y"])
        color = point.get("color", INK)
        size = float(point.get("size", 24.0))
        marker = point.get("marker", "o")
        label = point.get("label")
        scatter_kw = {
            "s": size, "marker": marker, "color": color,
            "zorder": float(point.get("zorder", 6)),
            "label": str(label) if label else None,
        }
        if marker not in {"x", "+", "1", "2", "3", "4"}:
            scatter_kw.update(edgecolor="white", linewidth=0.6)
        ax.scatter([x], [y], **scatter_kw)
        text_value = point.get("text")
        if text_value:
            ax.text(x + float(point.get("dx", 0.0)),
                    y + float(point.get("dy", 0.0)),
                    str(text_value),
                    ha=point.get("ha", "left"),
                    va=point.get("va", "center"),
                    fontsize=float(point.get("fontsize", 9.0)),
                    color=point.get("text_color", color),
                    zorder=float(point.get("zorder", 6)) + 1)

    # --- texts -------------------------------------------------------------
    for text in data.get("texts", []):
        ax.text(float(text["x"]), float(text["y"]),
                str(text.get("text", "")),
                ha=text.get("ha", "center"),
                va=text.get("va", "center"),
                fontsize=float(text.get("fontsize", 8.6)),
                color=text.get("color", MUTED),
                zorder=float(text.get("zorder", 7)))

    # --- frame -------------------------------------------------------------
    ax.set_xlim(*[float(v) for v in xlim])
    ax.set_ylim(*[float(v) for v in ylim])
    ax.set_aspect("equal", adjustable="box")

    if data.get("grid"):
        ax.grid(True, which="major", color=GRID, linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)

    if data.get("xlabel"):
        ax.set_xlabel(str(data["xlabel"]), color=INK)
    if data.get("ylabel"):
        ax.set_ylabel(str(data["ylabel"]), color=INK)

    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels, loc="upper right", frameon=False,
                  handlelength=1.8, columnspacing=1.2, labelspacing=0.5)

    return ax


def demo_data():
    centers = [
        (-8.0, 0.0), (-4.0, 6.5), (4.0, 6.5), (8.0, 0.0),
        (4.0, -6.5), (-4.0, -6.5), (0.0, 0.0),
    ]
    coverage = []
    for index, (x, y) in enumerate(centers):
        coverage.append({
            "kind": "circle", "center": [x, y], "r": 4.6,
            "face": PALETTE[0], "edge": PALETTE[0],
            "alpha": 0.10, "edge_alpha": 0.55, "lw": 0.8,
            "label": "覆盖圆" if index == 0 else None,
            "label_pos": [-12.0, 9.6] if index == 0 else None,
        })
    stations = []
    for index, (x, y) in enumerate(centers):
        stations.append({
            "x": x, "y": y, "marker": "o", "color": PALETTE[0], "size": 26,
            "label": "站点" if index == 0 else None,
            "text": None,
        })
    return {
        "xlim": [-14.0, 14.0],
        "ylim": [-12.0, 12.0],
        "xlabel": "x / m",
        "ylabel": "y / m",
        "grid": "xy",
        "regions": [
            {"kind": "circle", "center": [0.0, 0.0], "r": 12.0,
             "face": "none", "edge": PALETTE[1], "alpha": 1.0,
             "edge_alpha": 1.0, "lw": 1.2, "ls": "--",
             "label": "目标区域", "label_pos": [-11.6, 5.6]},
            {"kind": "hull",
             "points": [[-4.0, 6.5], [4.0, 6.5], [8.0, 0.0],
                        [4.0, -6.5], [-4.0, -6.5], [-8.0, 0.0]],
             "face": PALETTE[2], "edge": PALETTE[2],
             "alpha": 0.16, "edge_alpha": 0.85, "lw": 0.9,
             "label": "近站凸包", "label_pos": [0.0, -9.2]},
            *coverage,
        ],
        "points": [
            *stations,
            {"x": 2.0, "y": 2.2, "marker": "*", "color": PALETTE[3],
             "size": 120, "label": "目标", "text": None},
        ],
        "texts": [
            {"x": 9.2, "y": -10.4, "text": "覆盖半径与目标边界同量纲",
             "ha": "left", "va": "bottom", "fontsize": 8.6, "color": MUTED},
        ],
    }


def main():
    fig = plt.figure(figsize=(5.4, 4.8), facecolor="#FFFFFF")
    ax = fig.add_axes([0.10, 0.12, 0.84, 0.80])
    ax.set_facecolor("#FFFFFF")
    draw_coverage_layout(ax, demo_data())

    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else "coverage_layout.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
