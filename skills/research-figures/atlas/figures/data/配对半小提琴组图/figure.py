# -*- coding: utf-8 -*-
"""配对半小提琴组图：每个特征一栏，左右两组半小提琴 + 分位数虚线。"""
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
from matplotlib.lines import Line2D

from atlas_runtime import studio
from atlas_runtime.stat_common import kde_1d
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D55"
NAME = "配对半小提琴组图"
STYLE = {
    "figsize": (7.6, 8.0),
    "left_color": "#2f7fa7",
    "right_color": "#b4162d",
    "density_height": 0.40,
    "ncols": 2,
    "log_features": [],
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
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": 0.8,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _panel(ax, left, right, label, *, log_scale=False, left_color=None, right_color=None):
    left = np.asarray(left, float)
    right = np.asarray(right, float)
    left_plot = np.log10(left) if log_scale else left
    right_plot = np.log10(right) if log_scale else right
    pooled = np.r_[left_plot, right_plot]
    pad = 0.08 * (float(pooled.max()) - float(pooled.min()) + 1e-6)
    grid = np.linspace(float(pooled.min()) - pad, float(pooled.max()) + pad, 240)
    ld = kde_1d(left_plot, grid) * STYLE["density_height"]
    rd = kde_1d(right_plot, grid) * STYLE["density_height"]
    y_grid = 10 ** grid if log_scale else grid
    ax.fill_betweenx(y_grid, -ld, 0, facecolor="none", edgecolor=left_color, linewidth=1.1)
    ax.fill_betweenx(y_grid, 0, rd, facecolor="none", edgecolor=right_color, linewidth=1.1)
    ax.plot(-ld, y_grid, color=left_color, lw=1.25)
    ax.plot(rd, y_grid, color=right_color, lw=1.25)
    ax.axvline(0, color=right_color, lw=0.75, alpha=0.9)
    for values, color, side in ((left, left_color, -1), (right, right_color, 1)):
        q1, med, q3 = np.percentile(values, [25, 50, 75])
        ax.hlines([q1, med, q3], side * 0.04, side * 0.33, color=color,
                  linestyles="--", linewidth=0.75)
    ax.set_xlim(-0.45, 0.45)
    if log_scale:
        ax.set_yscale("log")
    ax.set_xticks([])
    ax.set_ylabel(label, fontsize=7, fontweight="bold", labelpad=1)
    ax.tick_params(axis="y", labelsize=6, length=2, width=0.6, pad=1)
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)
        spine.set_color("#C9D0D6")


def draw(fig, features, *, labels=None, ncols=None, colors=None, color_map=None):
    labels = labels or (ctx.L("group_a"), ctx.L("group_b"))
    cmap = dict(color_map or {})
    left_color = studio._geom_color(
        ctx, (colors or [None])[0] or cmap.get(str(labels[0])), STYLE["left_color"])
    right_color = studio._geom_color(
        ctx, (colors[1] if colors and len(colors) > 1 else cmap.get(str(labels[1]))),
        STYLE["right_color"])
    names = list(features)
    n = len(names)
    ncols = max(1, min(n, int(ncols or STYLE["ncols"])))
    nrows = max(1, int(np.ceil(n / ncols)))
    left, right = 0.055, 0.985
    bottom, top = 0.10, 0.92
    gap_x, gap_y = 0.030, 0.050
    cell_w = (right - left - gap_x * (ncols - 1)) / ncols
    cell_h = (top - bottom - gap_y * (nrows - 1)) / nrows
    axes = []
    for idx, name in enumerate(names):
        row, col = divmod(idx, ncols)
        ax = fig.add_axes([left + col * (cell_w + gap_x),
                           top - (row + 1) * cell_h - row * gap_y,
                           cell_w, cell_h])
        pair = features[name]
        _panel(ax, pair[0], pair[1], name,
               log_scale=name in set(STYLE["log_features"]),
               left_color=left_color, right_color=right_color)
        axes.append(ax)
    handles = [Line2D([0], [0], color=left_color, lw=1.5, label=labels[0]),
               Line2D([0], [0], color=right_color, lw=1.5, label=labels[1])]
    for ax in axes:
        ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  ncol=2, frameon=False, fontsize=6.5,
                  handlelength=1.2, borderaxespad=0.1)


def demo_data():
    rng = np.random.default_rng(41)
    # 示例：温度 / 压力 / 流量 / 浓度 / 湿度 / 速度 / 负荷
    return {f"特征 {i}": (rng.normal(3 + 0.2 * i, 0.8, 120),
                          rng.normal(3.2 + 0.2 * i, 0.85, 90))
            for i in range(1, 5)}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
