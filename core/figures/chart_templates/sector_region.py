# -*- coding: utf-8 -*-
"""扇形区间图：目标扇区、保证接收区域与环带候选区，带方位角与距离标注。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.patches as patches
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
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"

INK = "#1F2937"
MUTED = "#64748B"
GRID = "#E2E8F0"
SPINE = "#334155"


def _c(idx: int) -> str:
    return PALETTE[idx % len(PALETTE)]


def draw_sector_region(ax) -> None:
    """绘制扇形区间几何示意图。"""
    # 颜色分配
    c_target = _c(0)      # 目标扇区
    c_guar = _c(1)        # 保证接收区域
    c_cand = _c(2)        # 候选区域
    c_ray = _c(3)         # 边界射线
    c_axis = _c(4)        # 中心轴
    c_point = _c(5)       # 关键点

    # ---- 区域 ----------------------------------------------------------
    # 目标扇区
    ax.add_patch(patches.Wedge(
        (0.0, 0.0), 12.0, -18.0, 18.0, width=12.0,
        facecolor=mpl.colors.to_rgba(c_target, 0.16),
        edgecolor=mpl.colors.to_rgba(c_target, 0.55),
        lw=1.0, zorder=1,
    ))
    # 保证接收区域
    ax.add_patch(patches.Wedge(
        (0.0, 0.0), 10.0, -30.0, 30.0, width=10.0,
        facecolor=mpl.colors.to_rgba(c_guar, 0.12),
        edgecolor=mpl.colors.to_rgba(c_guar, 0.75),
        lw=1.1, zorder=2,
    ))
    # 候选环带
    ax.add_patch(patches.Wedge(
        (0.0, 0.0), 8.8, -24.0, 24.0, width=8.8 - 5.6,
        facecolor=mpl.colors.to_rgba(c_cand, 0.34),
        edgecolor=mpl.colors.to_rgba(c_cand, 0.85),
        lw=1.0, zorder=3,
    ))

    # ---- 射线 ----------------------------------------------------------
    for ang in (18.0, -18.0):
        rad = np.deg2rad(ang)
        ax.plot([0.0, 12.4 * np.cos(rad)], [0.0, 12.4 * np.sin(rad)],
                color=c_ray, lw=0.9, ls="--", zorder=4)
    # 中心轴（带箭头）
    ax.annotate("", xy=(13.0, 0.0), xytext=(0.0, 0.0),
                arrowprops={"arrowstyle": "-|>", "color": c_axis,
                            "lw": 1.0, "mutation_scale": 9},
                zorder=4)
    ax.plot([0.0, 13.0], [0.0, 0.0], color=c_axis, lw=1.0, ls=":", zorder=4)

    # ---- 角度弧 --------------------------------------------------------
    for r, a0, a1 in ((2.2, -18.0, 0.0), (2.8, 0.0, 18.0)):
        ax.add_patch(patches.Arc(
            (0.0, 0.0), 2 * r, 2 * r, theta1=a0, theta2=a1,
            color=c_ray, lw=1.0, zorder=5,
        ))
        mid = np.deg2rad((a0 + a1) / 2.0)
        ax.text(1.22 * r * np.cos(mid), 1.22 * r * np.sin(mid),
                r"$18^\circ$", ha="center", va="center",
                fontsize=8.5, color=c_ray, zorder=6)

    # ---- 辅助线 --------------------------------------------------------
    ax.plot([8.8, 9.8], [0.0, 0.0], color=MUTED, lw=0.8, ls="--", zorder=4)

    # ---- 关键点 --------------------------------------------------------
    ax.scatter([0.0], [0.0], s=44, marker="o", color=c_point,
               edgecolor="white", linewidth=0.6, zorder=7)
    ax.text(0.25, 0.35, "S1", ha="left", va="center",
            fontsize=9.0, color=c_point, zorder=8)

    ax.scatter([9.8], [0.0], s=96, marker="*", color=c_target,
               edgecolor="white", linewidth=0.6, zorder=7)
    ax.text(10.15, 0.35, "G", ha="left", va="center",
            fontsize=9.0, color=c_target, zorder=8)

    # ---- 区域标签 ------------------------------------------------------
    label_bbox = {"facecolor": "white", "edgecolor": "none",
                  "alpha": 0.55, "pad": 0.8}
    ax.text(9.4, 1.7, "目标扇区", ha="center", va="center",
            fontsize=9.0, color=INK, zorder=8, bbox=label_bbox)
    ax.text(4.2, 4.6, "保证接收区域", ha="center", va="center",
            fontsize=9.0, color=INK, zorder=8, bbox=label_bbox)
    ax.text(3.2, -3.9, "候选区域", ha="center", va="center",
            fontsize=9.0, color=INK, zorder=8, bbox=label_bbox)

    # ---- 注记 ----------------------------------------------------------
    ax.text(7.0, 0.7, "首次示向", ha="left", va="center",
            fontsize=8.5, color=MUTED, zorder=8)
    ax.text(8.8, -6.8, "径向范围 998–1000 m（示意）", ha="left", va="center",
            fontsize=8.5, color=MUTED, zorder=8)

    # ---- 坐标轴与网格 --------------------------------------------------
    ax.set_xlim(-2.0, 14.0)
    ax.set_ylim(-8.0, 8.0)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, color=GRID, linewidth=0.6, zorder=0)
    ax.set_xlabel("x / m")
    ax.set_ylabel("y / m")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, labelsize=9.0)


def main() -> None:
    fig = plt.figure(figsize=(5.8, 4.6), facecolor="#FFFFFF")
    ax = fig.add_axes([0.09, 0.12, 0.86, 0.80])
    draw_sector_region(ax)

    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else "sector_region.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
