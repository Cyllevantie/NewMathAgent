# -*- coding: utf-8 -*-
"""相轨迹 — 状态随时间的相平面轨迹（按时间着色）"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from core.figures.plot_utils import get_palette, get_colormap

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = "#334155"
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["xtick.color"] = "#334155"
plt.rcParams["ytick.color"] = "#334155"
plt.rcParams["text.color"] = "#1F2937"
plt.rcParams["axes.labelcolor"] = "#1F2937"
plt.rcParams["font.size"] = 9.5

CMAP = get_colormap()
PALETTE = get_palette("auto")

INK = "#1F2937"
MUTED = "#94A3B8"
POSITIVE = "#15803D"
WARN = "#EF4444"
GRID = "#E2E8F0"


def _clean_axes(ax):
    """隐藏上/右边框，加淡网格。"""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#334155")
        ax.spines[side].set_linewidth(0.8)
    ax.grid(True, color=GRID, linewidth=0.6, alpha=0.9, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9, width=0.8, length=3.5)


def demo_data():
    """合成相轨迹数据：阻尼振荡的 (x, y) 状态随时间演化。"""
    rng = np.random.default_rng(42)
    t = np.linspace(0.0, 1.0, 180)
    x = np.sin(6 * np.pi * t) * np.exp(-1.5 * t)
    y = np.cos(4 * np.pi * t) * np.exp(-1.2 * t)
    # 轻微测量噪声，使轨迹更接近真实观测
    x = x + rng.normal(0.0, 0.012, size=t.size)
    y = y + rng.normal(0.0, 0.012, size=t.size)
    return {"t": t, "x": x, "y": y}


def draw_trajectory(ax, data, stride=1, point_size=16.0):
    """绘制按时间着色的相轨迹，并标注起点/终点。"""
    t = np.asarray(data["t"], float)
    x = np.asarray(data["x"], float)
    y = np.asarray(data["y"], float)

    step = max(1, int(stride))
    sc = ax.scatter(
        x[::step], y[::step], c=t[::step], cmap=CMAP,
        s=point_size, linewidths=0.0, zorder=2,
    )
    ax.plot(x, y, color=MUTED, lw=0.7, alpha=0.65, zorder=1)

    # 起点 / 终点
    ax.scatter([x[0]], [y[0]], s=46, color=POSITIVE, edgecolor="#FFFFFF",
               linewidth=0.8, zorder=4)
    ax.scatter([x[-1]], [y[-1]], s=46, color=WARN, edgecolor="#FFFFFF",
               linewidth=0.8, zorder=4)

    ax.annotate(
        "起点", xy=(x[0], y[0]), xytext=(6, 8), textcoords="offset points",
        fontsize=9, color=POSITIVE, fontweight="bold",
    )
    ax.annotate(
        "终点", xy=(x[-1], y[-1]), xytext=(6, -14), textcoords="offset points",
        fontsize=9, color=WARN, fontweight="bold",
    )

    ax.set_xlabel(r"状态 $x$", fontsize=10)
    ax.set_ylabel(r"状态 $y$", fontsize=10)
    _clean_axes(ax)

    cb = ax.figure.colorbar(sc, ax=ax, shrink=0.85, pad=0.02)
    cb.set_label(r"时间 $t$ (归一化)", fontsize=9.5)
    cb.ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=5))
    cb.ax.tick_params(labelsize=8.5, width=0.8)
    cb.outline.set_edgecolor("#334155")
    cb.outline.set_linewidth(0.8)
    return ax


def main():
    cid = "trajectory"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    draw_trajectory(ax, demo_data())
    fig.tight_layout()

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
