# -*- coding: utf-8 -*-
"""圆柱径向传递双联图：圆柱几何与传递方向 + 径向环形微元。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patches
from matplotlib.patches import FancyArrowPatch, Rectangle

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

INK = '#1F2937'
LINE = '#475569'
GRID = '#CBD5E1'
HEAT = PALETTE[0]
MOIST = PALETTE[1]
ANNULUS = PALETTE[2]
CYL_FILL = '#EFF6FF'
CORE_FILL = '#F1F5F9'


def configure() -> None:
    plt.rcParams.update({
        'font.family': 'sans-serif',
        'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                            'PingFang SC', 'DejaVu Sans'],
        'axes.unicode_minus': False,
        'svg.fonttype': 'none',
        'pdf.fonttype': 42,
        'font.size': 9.0,
    })


def cylinder_radial_pair(ax, *, radius: float = 2.0, length: float = 25.0,
                         labels: dict | None = None):
    labels = dict(labels or {})
    radius = float(radius)
    length = float(length)
    if radius <= 0 or length <= 0:
        raise ValueError("radius/length 必须为正数")

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    left = ax.inset_axes([0.00, 0.12, 0.52, 0.76])
    right = ax.inset_axes([0.54, 0.12, 0.44, 0.76])

    # ---------------- (a) longitudinal cylinder ----------------
    left.set_xlim(0.0, 3.6)
    left.set_ylim(-0.45, 2.4)
    left.axis("off")

    x0, x1, yc, half = 0.55, 2.95, 1.1, 0.48
    left.add_patch(Rectangle((x0, yc - half), x1 - x0, 2 * half,
                             facecolor=CYL_FILL, edgecolor=INK, lw=1.0))
    left.add_patch(patches.Ellipse((x1, yc), 0.32, 2 * half, fill=False,
                                   ec=INK, lw=0.9))
    left.add_patch(patches.Arc((x0, yc), 0.32, 2 * half, theta1=90,
                               theta2=270, color=LINE, lw=0.8,
                               linestyle="--"))

    left.text((x0 + x1) / 2, yc + 0.06,
              labels.get("inside") or "多孔介质圆柱",
              ha="center", va="center", fontsize=9.0, color=INK)

    for x in np.linspace(x0 + 0.25, x1 - 0.25, 5):
        left.add_patch(FancyArrowPatch(
            (x, 2.18), (x, yc + half + 0.03), arrowstyle="-|>",
            mutation_scale=7, color=HEAT, lw=1.0, zorder=4))
        left.add_patch(FancyArrowPatch(
            (x, yc - half - 0.03), (x, 0.18), arrowstyle="-|>",
            mutation_scale=7, color=MOIST, lw=1.0, zorder=4))

    left.text((x0 + x1) / 2, 2.26,
              labels.get("heat") or "热风 / 热流",
              ha="center", va="bottom", fontsize=8.5, color=HEAT)
    left.text(x1 - 0.05, 1.98, "h", fontsize=9.0, color=HEAT, ha="left")
    left.text(x1 - 0.05, 0.08, r"$h_m$", fontsize=9.0, color=MOIST, ha="left")

    left.annotate("", xy=(x0, yc + half + 0.22), xytext=(x0, yc),
                  arrowprops={"arrowstyle": "<->", "color": HEAT,
                              "lw": 0.8}, annotation_clip=False)
    left.text(x0 - 0.08, yc + half + 0.12, f"R0: {radius:g} cm",
              ha="right", va="center", fontsize=8.5, color=HEAT)

    left.annotate("", xy=(x1, yc - half - 0.62), xytext=(x0, yc - half - 0.62),
                  arrowprops={"arrowstyle": "<->", "color": LINE, "lw": 0.8})
    left.text((x0 + x1) / 2, yc - half - 0.70,
              f"L: {length:g} cm", ha="center", va="top",
              fontsize=8.5, color=LINE)

    left.text((x0 + x1) / 2, yc - half + 0.12,
              labels.get("props", r"$\rho,\ c_p,\ k,\ D$"), ha="center",
              va="bottom", fontsize=8.5, color=LINE)

    # ---------------- (b) radial annulus control volume ----------------
    right.set_xlim(-1.35, 1.35)
    right.set_ylim(-1.35, 1.35)
    right.set_aspect("equal")
    right.axis("off")

    R = 0.95
    inner = 0.66
    right.add_patch(patches.Circle((0, 0), R, facecolor=CORE_FILL,
                                   edgecolor=INK, lw=1.0))
    right.add_patch(patches.Wedge((0, 0), R, 0, 360, width=R - inner,
                                  facecolor=ANNULUS, edgecolor=ANNULUS,
                                  lw=0.9, alpha=0.55))
    right.add_patch(patches.Circle((0, 0), inner, fill=False,
                                   edgecolor=LINE, lw=0.7,
                                   linestyle="--"))
    right.add_patch(patches.Circle((0, 0), 0.025, color=INK, zorder=5))
    right.text(0.03, -0.08, "O", fontsize=9.0, color=INK, ha="left")

    right.annotate("", xy=(R, 0), xytext=(0, 0),
                   arrowprops={"arrowstyle": "->", "color": LINE, "lw": 0.9})
    right.text(R * 0.55, 0.10, "r", fontsize=9.0, color=INK,
               bbox={"facecolor": "white", "edgecolor": "none",
                     "alpha": 0.72, "pad": 0.5})
    right.text(R * 0.82, -0.20, "R", fontsize=9.0, color=HEAT, ha="left",
               bbox={"facecolor": "white", "edgecolor": "none",
                     "alpha": 0.72, "pad": 0.5})

    for angle in (65, 90, 115):
        rad = np.deg2rad(angle)
        x, y = R * np.cos(rad), R * np.sin(rad)
        right.add_patch(FancyArrowPatch(
            (x * 1.28, y * 1.28), (x, y), arrowstyle="-|>",
            mutation_scale=7, color=HEAT, lw=1.0, zorder=4))
    for angle in (245, 270, 295):
        rad = np.deg2rad(angle)
        x, y = R * np.cos(rad), R * np.sin(rad)
        right.add_patch(FancyArrowPatch(
            (x, y), (x * 1.25, y * 1.25), arrowstyle="-|>",
            mutation_scale=7, color=MOIST, lw=1.0, zorder=4))

    right.text(0.0, 1.20, labels.get("heat_in") or "热量传入",
               ha="center", fontsize=8.5, color=HEAT)
    right.text(0.0, -1.24, labels.get("moisture_out") or "水分迁出",
               ha="center", fontsize=8.5, color=MOIST)
    right.text(-0.95, 0.62, labels.get("annular_cv") or "环形微元",
               fontsize=8.5, color=ANNULUS, ha="left",
               bbox={"facecolor": "white", "edgecolor": "none",
                     "alpha": 0.78, "pad": 0.8})
    right.text(0.0, -1.38, labels.get("axis_symmetry") or "轴对称",
               ha="center", va="top", fontsize=8.5, color=LINE)

    # ---------------- legend key ----------------
    ax.plot([0.06, 0.12], [0.035, 0.035], color=HEAT, lw=1.4,
            transform=ax.transAxes, clip_on=False)
    ax.text(0.13, 0.035,
            labels.get("heat_legend") or "热传导",
            transform=ax.transAxes, va="center", fontsize=8.5,
            color=HEAT)
    ax.plot([0.56, 0.62], [0.035, 0.035], color=MOIST, lw=1.4,
            transform=ax.transAxes, clip_on=False)
    ax.text(0.63, 0.035,
            labels.get("moisture_legend") or "水分传递",
            transform=ax.transAxes, va="center", fontsize=8.5,
            color=MOIST)

    # panel labels
    ax.text(0.02, 0.97, "(a) 圆柱纵剖几何与传递方向", transform=ax.transAxes,
            ha="left", va="top", fontsize=9.5, fontweight="bold", color=INK)
    ax.text(0.54, 0.97, "(b) 径向环形微元", transform=ax.transAxes,
            ha="left", va="top", fontsize=9.5, fontweight="bold", color=INK)


def main() -> None:
    configure()
    fig = plt.figure(figsize=(8.2, 4.2), facecolor="#FFFFFF")
    ax = fig.add_axes([0.02, 0.04, 0.96, 0.88])
    ax.set_facecolor("#FFFFFF")
    for spine in ax.spines.values():
        spine.set_visible(False)

    cylinder_radial_pair(ax, radius=2.0, length=25.0)

    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1
                    else 'cylinder_radial_pair.png'))
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
