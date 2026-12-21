# -*- coding: utf-8 -*-
"""小型散点矩阵：下三角回归散点 + 对角直方图/KDE + 上三角相关系数。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_palette, get_colormap

CMAP = get_colormap()
PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False

STYLE = {
    "figsize": (6.8, 6.2),
    "point_size": 7,
    "bins": 10,
    "small_tick": 6.5,
    "label_size": 8.5,
    "corr_text": 9.0,
}


def _style_axes(ax, row, col, n):
    for spine in ax.spines.values():
        spine.set_color("#334155")
        spine.set_linewidth(0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=STYLE["small_tick"], pad=1.5, length=2.5,
                   colors="#334155")
    if row < n - 1:
        ax.set_xticklabels([])
    if col > 0:
        ax.set_yticklabels([])


def _draw_scatter(ax, x, y, xlabel, ylabel):
    ax.scatter(x, y, s=STYLE["point_size"], color=PALETTE[0], alpha=0.75,
               edgecolors="none", zorder=3)
    # 线性回归拟合线
    if np.std(x) > 0:
        slope, intercept = np.polyfit(x, y, 1)
        xs = np.linspace(x.min(), x.max(), 50)
        ax.plot(xs, slope * xs + intercept, color=PALETTE[1], lw=1.2, zorder=4)
    ax.set_xlabel(xlabel, fontsize=STYLE["label_size"], labelpad=2)
    ax.set_ylabel(ylabel, fontsize=STYLE["label_size"], labelpad=2)
    ax.grid(False)


def _draw_hist_kde(ax, x, xlabel):
    ax.hist(x, bins=STYLE["bins"], density=True, color=PALETTE[0],
            alpha=0.55, edgecolor="#FFFFFF", linewidth=0.6, zorder=2)
    if np.std(x) > 0:
        kde = gaussian_kde(x)
        xs = np.linspace(x.min(), x.max(), 200)
        ax.plot(xs, kde(xs), color=PALETTE[1], lw=1.4, zorder=3)
    ax.set_xlabel(xlabel, fontsize=STYLE["label_size"], labelpad=2)
    ax.set_yticklabels([])
    ax.grid(False)


def draw(fig, data, variables=None):
    if isinstance(data, dict):
        variables = list(variables or data)
        matrix = np.column_stack([np.asarray(data[v], float) for v in variables])
    else:
        matrix = np.asarray(data, float)
        if matrix.ndim != 2:
            raise ValueError("data must be a dict or a 2D array")
        variables = list(variables or [f"变量 {i}" for i in range(1, matrix.shape[1] + 1)])
    if matrix.ndim != 2 or matrix.shape[1] < 2:
        raise ValueError("a pairplot needs at least two variables")
    if matrix.shape[1] != len(variables):
        raise ValueError("variables must match the number of columns")

    n = matrix.shape[1]
    corr = np.corrcoef(matrix, rowvar=False)
    norm = mpl.colors.Normalize(-1, 1)

    grid = fig.add_gridspec(n, n, left=0.10, right=0.88, bottom=0.10,
                            top=0.96, wspace=0.12, hspace=0.12)
    for row in range(n):
        for col in range(n):
            ax = fig.add_subplot(grid[row, col])
            if row > col:
                xlabel = variables[col] if row == n - 1 else ""
                ylabel = variables[row] if col == 0 else ""
                _draw_scatter(ax, matrix[:, col], matrix[:, row], xlabel, ylabel)
                _style_axes(ax, row, col, n)
            elif row == col:
                xlabel = variables[col] if row == n - 1 else ""
                _draw_hist_kde(ax, matrix[:, col], xlabel)
                _style_axes(ax, row, col, n)
            else:
                value = float(corr[row, col])
                ax.set_facecolor(CMAP(norm(value)))
                ax.set_xticks([])
                ax.set_yticks([])
                for spine in ax.spines.values():
                    spine.set_color("#FFFFFF")
                    spine.set_linewidth(1.4)
                color = "#FFFFFF" if abs(value) >= 0.55 else "#1f1f1f"
                ax.text(0.5, 0.5, f"{value:.2f}", ha="center", va="center",
                        fontsize=STYLE["corr_text"], color=color,
                        transform=ax.transAxes)

    cax = fig.add_axes([0.905, 0.18, 0.022, 0.64])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=CMAP)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label("相关系数", fontsize=8.5, labelpad=6)
    cbar.set_ticks(np.linspace(-1, 1, 9))
    cbar.ax.tick_params(labelsize=6.5, length=2)
    cbar.outline.set_edgecolor("#334155")
    cbar.outline.set_linewidth(0.6)
    return fig


def demo_data():
    rng = np.random.default_rng(42)
    n = 120
    x1 = rng.normal(size=n)
    x2 = 0.8 * x1 + rng.normal(0, 0.6, n)
    x3 = -0.5 * x1 + 0.4 * x2 + rng.normal(0, 0.7, n)
    return {"温度": x1, "压力": x2, "流量": x3}


def main():
    cid = "pairplot_small"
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
