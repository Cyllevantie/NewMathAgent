# -*- coding: utf-8 -*-
"""下三角相关矩阵：方块大小/颜色表示相关强度，可选分组括号。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D50"
NAME = "下三角相关矩阵"
STYLE = {
    "figsize": (6.2, 6.0),
    "cmap": "RdBu_r",
    "group_colors": ["#2f7e91", "#c7474d", "#3f9d54", "#8b5cf6", "#d97706"],
    "edge": "#222222",
}

def configure():
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "axes.linewidth": 0.7,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })

def _bracket(ax, start, end, x, color, label):
    ax.plot([x, x], [start, end], color=color, lw=1.3, clip_on=False)
    ax.plot([x - 0.95, x], [start, start], color=color, lw=1.3, clip_on=False)
    ax.plot([x - 0.95, x], [end, end], color=color, lw=1.3, clip_on=False)
    ax.text(x + 0.20, (start + end) / 2, label, color=color,
            fontsize=8, fontweight="bold", fontstyle="italic", va="center")

def draw(fig, corr, variables, *, groups=None, group_colors=None, color_map=None):
    corr = np.asarray(corr, float)
    n = corr.shape[0]
    if corr.shape != (len(variables), len(variables)):
        raise ValueError("corr must be square and match variables")
    cmap = mpl.colormaps[STYLE["cmap"]]
    norm = mpl.colors.Normalize(-1, 1)
    ax = fig.add_axes([0.09, 0.14, 0.78, 0.78])
    ax.set_xlim(-0.5, n + 4.3)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_aspect("equal")
    ax.set_xticks(np.arange(n), variables, rotation=90, fontsize=7, fontweight="bold")
    ax.set_yticks(np.arange(n), variables, fontsize=8, fontweight="bold")
    ax.tick_params(axis="both", length=0, pad=2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for row in range(n):
        for col in range(row):
            value = float(corr[row, col])
            size = 0.12 + 0.70 * abs(value)
            ax.add_patch(plt.Rectangle((col - size / 2, row - size / 2), size, size,
                                       facecolor=cmap(norm(value)), edgecolor=STYLE["edge"],
                                       linewidth=0.55))
            if abs(value) < 0.10:
                ax.plot(col, row, marker="s", ms=1.4, color="#333333", alpha=0.75)
    for idx, group in enumerate(groups or []):
        start, end, label = group
        _bracket(ax, start, end, x=n + 0.7 + idx * 1.1,
                 color=(group_colors or STYLE["group_colors"])[
                     idx % len(group_colors or STYLE["group_colors"])]
                 if not (color_map or {}).get(str(label))
                 else studio._geom_color(ctx, color_map[str(label)],
                                         STYLE["group_colors"][idx % len(STYLE["group_colors"])]),
                 label=label)
    cax = fig.add_axes([0.885, 0.18, 0.025, 0.68])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label(ctx.L("correlation"), fontsize=8, labelpad=6)
    cbar.set_ticks(np.linspace(-1, 1, 9))
    cbar.ax.tick_params(labelsize=6, length=2)

def demo_data():
    rng = np.random.default_rng(37)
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
    # 示例：温度 / 压力 / 流量 / 浓度 / 湿度 / 风速 / 光照 / 噪声
    variables = [f"变量 {i}" for i in range(1, 9)]
    return np.corrcoef(mat, rowvar=False), variables

def main():
    configure()
    corr, variables = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, corr, variables, groups=[(0, 2.5, "组 A"), (3, 5.5, "组 B"), (6, 7.5, "组 C")])
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main()
