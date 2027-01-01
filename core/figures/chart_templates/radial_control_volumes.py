# -*- coding: utf-8 -*-
"""圆截面控制体图：中心/内部/表面控制体与热湿边界箭头。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")

import numpy as np
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.patches import FancyArrowPatch

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9.0
plt.rcParams["axes.labelsize"] = 9.5
plt.rcParams["xtick.labelsize"] = 8.5
plt.rcParams["ytick.labelsize"] = 8.5
plt.rcParams["legend.fontsize"] = 8.5
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

INK = "#1F2937"
LINE = "#475569"
GRID = "#CBD5E1"

C_CENTER_FILL = "#FDE68A"
C_CENTER_EDGE = "#B45309"
C_INTERIOR_FILL = "#CCFBF1"
C_INTERIOR_EDGE = "#0F766E"
C_SURFACE_FILL = "#FECACA"
C_SURFACE_EDGE = "#B91C1C"
C_HEAT = "#B45309"
C_MOIST = "#0F4D92"


def radial_control_volumes(ax, *, radius: float = 2.0, n_rings: int = 10,
                           labels: dict | None = None,
                           show_flux: bool = True) -> None:
    """Circular cross-section with centre / interior / surface control volumes."""
    labels = dict(labels or {})
    radius = float(radius)
    if radius <= 0:
        raise ValueError("radius 必须为正数")
    n = max(4, int(n_rings))
    scale = 1.0 / radius
    R = radius * scale
    dr = R / n
    cx = cy = 0.0

    for index in range(1, n + 1):
        ax.add_patch(patches.Circle((cx, cy), index * dr, fill=False,
                                    ec=GRID, lw=0.55, zorder=1))

    ax.add_patch(patches.Circle((cx, cy), dr / 2.0, facecolor=C_CENTER_FILL,
                                edgecolor=C_CENTER_EDGE, lw=0.9, zorder=2))

    j = max(1, n // 2)
    lo, hi = (j - 0.5) * dr, (j + 0.5) * dr
    ax.add_patch(patches.Wedge((cx, cy), hi, 0, 360, width=hi - lo,
                               facecolor=C_INTERIOR_FILL,
                               edgecolor=C_INTERIOR_EDGE, lw=0.9, zorder=2))

    ax.add_patch(patches.Wedge((cx, cy), R, 0, 360, width=dr,
                               facecolor=C_SURFACE_FILL,
                               edgecolor=C_SURFACE_EDGE, lw=0.9,
                               alpha=0.85, zorder=2))

    ax.add_patch(patches.Circle((cx, cy), R, fill=False, ec=INK, lw=1.2,
                                zorder=3))

    ax.annotate("", xy=(R * 0.96, 0.0), xytext=(0.0, 0.0),
                arrowprops={"arrowstyle": "->", "color": LINE, "lw": 0.9,
                            "linestyle": (0, (3, 2))}, zorder=4)
    ax.text(R * 0.55, 0.06, "r", color=INK, fontsize=8.5)
    ax.text(0.02, -0.08, "O", color=INK, fontsize=8.5, ha="left")

    def _leader(text: str, xy, xytext, color: str, ha: str = "left") -> None:
        ax.annotate(str(text), xy=xy, xytext=xytext, color=color,
                    fontsize=8.5, ha=ha, va="center",
                    arrowprops={"arrowstyle": "-", "color": color,
                                "lw": 0.6, "shrinkA": 2, "shrinkB": 2},
                    zorder=6)

    _leader(labels.get("center") or "中心控制体",
            (dr * 0.22, dr * 0.22), (-1.02, 0.82), C_CENTER_EDGE, ha="right")
    _leader(labels.get("interior") or "内部控制体",
            (hi * np.cos(np.pi / 5), hi * np.sin(np.pi / 5)),
            (1.02, 0.98), C_INTERIOR_EDGE)
    _leader(labels.get("surface") or "表面控制体",
            (R * np.cos(-np.pi / 5), R * np.sin(-np.pi / 5)),
            (1.02, -0.94), C_SURFACE_EDGE)

    if show_flux:
        heat = labels.get("heat") or "热流 $q$"
        moisture = labels.get("moisture") or "湿流 $j$"
        for x in (-0.55, 0.0, 0.55):
            ytop = np.sqrt(max(R * R - x * x, 0.0))
            ybot = -ytop
            ax.add_patch(FancyArrowPatch(
                (x, 1.30), (x, ytop + 0.06), arrowstyle="-|>",
                mutation_scale=8, color=C_HEAT, lw=1.0, zorder=5,
                clip_on=False))
            ax.add_patch(FancyArrowPatch(
                (x, ybot - 0.06), (x, -1.30), arrowstyle="-|>",
                mutation_scale=8, color=C_MOIST, lw=1.0, zorder=5,
                clip_on=False))
        ax.text(0.0, 1.36, heat, ha="center", va="bottom",
                color=C_HEAT, fontsize=8.5)
        ax.text(0.0, -1.36, moisture, ha="center", va="top",
                color=C_MOIST, fontsize=8.5)

    ax.set_xlim(-1.32, 1.86)
    ax.set_ylim(-1.62, 1.52)
    ax.set_aspect("equal")
    ax.axis("off")


def main() -> None:
    cid = "radial_control_volumes"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig = plt.figure(figsize=(4.8, 4.6), facecolor="#FFFFFF")
    ax = fig.add_axes([0.04, 0.04, 0.90, 0.90])
    ax.set_facecolor("#FFFFFF")

    radial_control_volumes(ax, radius=2.0, n_rings=10, show_flux=True)

    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
