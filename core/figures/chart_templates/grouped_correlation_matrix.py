# -*- coding: utf-8 -*-
"""下三角相关矩阵：方块大小/颜色表示相关强度，右侧括号标组。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette, get_colormap

CMAP = get_colormap()
PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9.0
plt.rcParams["axes.labelsize"] = 9.5
plt.rcParams["xtick.labelsize"] = 8.5
plt.rcParams["ytick.labelsize"] = 8.5
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

EDGE = "#222222"
GROUP_COLORS = ["#2f7e91", "#c7474d", "#3f9d54", "#8b5cf6", "#d97706"]


def _bracket(ax, start, end, x, color, label):
    ax.plot([x, x], [start, end], color=color, lw=1.3, clip_on=False)
    ax.plot([x - 0.95, x], [start, start], color=color, lw=1.3, clip_on=False)
    ax.plot([x - 0.95, x], [end, end], color=color, lw=1.3, clip_on=False)
    ax.text(x + 0.20, (start + end) / 2, label, color=color,
            fontsize=8.5, fontweight="bold", fontstyle="italic", va="center")


def draw(fig, corr, variables, *, groups=None, group_colors=None):
    corr = np.asarray(corr, float)
    n = corr.shape[0]
    if corr.shape != (len(variables), len(variables)):
        raise ValueError("corr must be square and match variables")

    cmap = CMAP
    norm = mpl.colors.Normalize(-1, 1)

    ax = fig.add_axes([0.09, 0.14, 0.78, 0.78])
    ax.set_xlim(-0.5, n + 4.3)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_aspect("equal")
    ax.set_xticks(np.arange(n))
    ax.set_xticklabels(variables, rotation=90, fontsize=8.5, fontweight="bold")
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(variables, fontsize=8.5, fontweight="bold")
    ax.tick_params(axis="both", length=0, pad=2)
    for spine in ax.spines.values():
        spine.set_visible(False)

    for row in range(n):
        for col in range(row):
            value = float(corr[row, col])
            size = 0.12 + 0.70 * abs(value)
            ax.add_patch(plt.Rectangle(
                (col - size / 2, row - size / 2), size, size,
                facecolor=cmap(norm(value)), edgecolor=EDGE, linewidth=0.55))
            if abs(value) < 0.10:
                ax.plot(col, row, marker="s", ms=1.4, color="#333333", alpha=0.75)

    colors = group_colors or GROUP_COLORS
    for idx, group in enumerate(groups or []):
        start, end, label = group
        _bracket(ax, start, end, x=n + 0.7 + idx * 1.1,
                 color=colors[idx % len(colors)], label=label)

    cax = fig.add_axes([0.885, 0.18, 0.025, 0.68])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label("相关系数", fontsize=8.5, labelpad=6)
    cbar.set_ticks(np.linspace(-1, 1, 9))
    cbar.ax.tick_params(labelsize=8.5, length=2)


def demo_data():
    rng = np.random.default_rng(42)
    n = 120
    latent = rng.normal(size=(3, n))
    mat = np.column_stack([
        0.9 * latent[0] + rng.normal(0, 0.45, n),
        0.75 * latent[0] + rng.normal(0, 0.6, n),
        0.9 * latent[0] + rng.normal(0, 0.5, n),
        0.8 * latent[1] + rng.normal(0, 0.5, n),
        0.75 * latent[1] + rng.normal(0, 0.5, n),
        0.8 * latent[1] + rng.normal(0, 0.5, n),
        0.8 * latent[2] + rng.normal(0, 0.5, n),
        0.7 * latent[2] + rng.normal(0, 0.55, n),
    ])
    variables = ["温度", "压力", "流量", "浓度", "湿度", "风速", "光照", "噪声"]
    return np.corrcoef(mat, rowvar=False), variables


def main():
    cid = "grouped_correlation_matrix"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    corr, variables = demo_data()
    fig = plt.figure(figsize=(6.2, 6.0), facecolor="#FFFFFF")
    draw(fig, corr, variables,
         groups=[(0, 2.5, "组 A"), (3, 5.5, "组 B"), (6, 7.5, "组 C")])
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
