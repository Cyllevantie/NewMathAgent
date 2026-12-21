# -*- coding: utf-8 -*-
"""配对半小提琴组图：每个特征一栏，左右两组半小提琴 + 分位数虚线。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.0
plt.rcParams['axes.labelsize'] = 9.0
plt.rcParams['xtick.labelsize'] = 8.5
plt.rcParams['ytick.labelsize'] = 8.5
plt.rcParams['legend.fontsize'] = 8.5
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['legend.frameon'] = False
plt.rcParams['svg.fonttype'] = 'none'
plt.rcParams['pdf.fonttype'] = 42

CID = "paired_split_violin_grid"

STYLE = {
    "figsize": (7.6, 8.0),
    "density_height": 0.40,
    "ncols": 2,
    "log_features": [],
}


def kde_1d(values, grid):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.zeros_like(grid)
    std = max(float(np.std(values, ddof=1)), 1e-9)
    bandwidth = max(1.06 * std * values.size ** (-1 / 5), std * 0.16, 1e-6)
    z = (grid[:, None] - values[None, :]) / bandwidth
    density = np.exp(-0.5 * z ** 2).mean(axis=1) / (bandwidth * np.sqrt(2 * np.pi))
    peak = float(density.max())
    return density / peak if peak > 0 else density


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
    ax.axvline(0, color="#334155", lw=0.75, alpha=0.9)
    for values, color, side in ((left, left_color, -1), (right, right_color, 1)):
        q1, med, q3 = np.percentile(values, [25, 50, 75])
        ax.hlines([q1, med, q3], side * 0.04, side * 0.33, color=color,
                  linestyles="--", linewidth=0.75)
    ax.set_xlim(-0.45, 0.45)
    if log_scale:
        ax.set_yscale("log")
    ax.set_xticks([])
    ax.set_ylabel(label, fontsize=8.5, fontweight="bold", labelpad=2)
    ax.tick_params(axis="y", labelsize=8.5, length=2, width=0.6, pad=2)
    for spine in ax.spines.values():
        spine.set_linewidth(0.8)
        spine.set_color("#334155")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def draw(fig, features, *, labels=None, ncols=None, colors=None):
    labels = labels or ("对照组", "处理组")
    left_color = (colors[0] if colors and colors[0] else PALETTE[0])
    right_color = (colors[1] if colors and len(colors) > 1 and colors[1] else PALETTE[1])
    names = list(features)
    n = len(names)
    ncols = max(1, min(n, int(ncols or STYLE["ncols"])))
    nrows = max(1, int(np.ceil(n / ncols)))
    left, right = 0.075, 0.985
    bottom, top = 0.06, 0.94
    gap_x, gap_y = 0.045, 0.075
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
                  ncol=2, frameon=False, fontsize=8.5,
                  handlelength=1.2, borderaxespad=0.1)
    return axes


def demo_data():
    rng = np.random.default_rng(42)
    names = ["温度 (K)", "压力 (MPa)", "流量 (L/min)", "浓度 (mg/L)",
             "湿度 (%)", "速度 (m/s)", "负荷 (kN)", "功率 (kW)"]
    data = {}
    for i, name in enumerate(names):
        base = 3.0 + 0.35 * i
        data[name] = (rng.normal(base, 0.8, 120),
                      rng.normal(base + 0.25, 0.9, 90))
    return data


def main():
    out_path = os.environ.get('NMA_FIG_OUT_PNG') or os.environ.get('NMA_FIG_OUT_PDF') or (
        sys.argv[1] if len(sys.argv) > 1 else f'{CID}.png')
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
