# -*- coding: utf-8 -*-
"""气泡矩阵图：行列交叉处一枚固定大小圆点，颜色编码发散数值。

适合中等规模矩阵看整体模式和少数强格；点大小不承载信息，避免面积判读误差。
"""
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
from matplotlib.ticker import FormatStrFormatter

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D64"
NAME = "气泡矩阵图"
# 点径固定：面积不编码数值，避免把大小误读成第二个量。
STYLE = {
    "figsize": (8.0, 4.8),
    "axes_rect": (0.302, 0.304, 0.493, 0.555),
    "cmap": "RdBu_r",
    "vmin": -1.0,
    "vmax": 1.0,
    "dot_size": 33,
    "dot_alpha": 1.0,
    "ink": "#1A1A1A",
    "spine_width": 0.8,
    "tick_length": 3.5,
    "tick_width": 0.8,
    "tick_pad": 4.0,
    "xlabel_pad": 1.0,
    "ylabel_pad": 20.0,
    "cbar_width": 0.029,
    "cbar_pad": 0.006,
    "cbar_height": 0.80,
    "cbar_label_pad": 7.0,
    "cbar_tick_pad": 5.0,
    "cbar_edge": "#333333",
    "cbar_edge_width": 0.7,
}


def configure():
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.titlesize": typo["panel_title_pt"],
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "axes.unicode_minus": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def draw(ax, data, *, cmap=None, vmin=None, vmax=None, colorbar=True,
         colorbar_label=None, xlabel=None, ylabel=None, dot_size=None):
    """在 ax 上画 rows × columns 的点矩阵；data 需含 rows/columns/values。"""
    if xlabel is None:
        xlabel = ctx.L("category_by_count")
    if colorbar_label is None:
        colorbar_label = ctx.L("z_mean")
    rows = [str(item) for item in data["rows"]]
    columns = [str(item) for item in data["columns"]]
    values = np.asarray(data["values"], dtype=float)
    if values.shape != (len(rows), len(columns)):
        raise ValueError("values must be a 2D array shaped rows x columns")
    if not rows or not columns:
        raise ValueError("rows and columns must not be empty")

    cmap = mpl.colormaps[cmap or STYLE["cmap"]]
    vmin = STYLE["vmin"] if vmin is None else float(vmin)
    vmax = STYLE["vmax"] if vmax is None else float(vmax)
    if vmin >= vmax:
        raise ValueError("vmin must be smaller than vmax")

    xx, yy = np.meshgrid(np.arange(len(columns)), np.arange(len(rows)))
    visible = np.isfinite(values)
    sc = ax.scatter(xx[visible], yy[visible], c=values[visible],
                    cmap=cmap, vmin=vmin, vmax=vmax,
                    s=STYLE["dot_size"] if dot_size is None else dot_size,
                    marker="o", edgecolors="none", linewidths=0,
                    alpha=STYLE["dot_alpha"], zorder=3)

    # 四周留 0.6 格：点不贴边框，行列标签与点阵保持同一中心。
    ax.set_xlim(-0.6, len(columns) - 0.4)
    ax.set_ylim(len(rows) - 0.4, -0.6)
    ax.set_xticks(np.arange(len(columns)))
    ax.set_xticklabels(columns, rotation=90, ha="center", va="top")
    ax.set_yticks(np.arange(len(rows)))
    ax.set_yticklabels(rows)

    ax.tick_params(axis="both", which="major", direction="out",
                   length=STYLE["tick_length"], width=STYLE["tick_width"],
                   colors=STYLE["ink"], pad=STYLE["tick_pad"])
    ax.grid(False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])

    ax.set_xlabel(xlabel, labelpad=STYLE["xlabel_pad"])
    if ylabel is None:
        ylabel = ctx.L("metrics_count").format(n=len(rows))
    ax.set_ylabel(ylabel, labelpad=STYLE["ylabel_pad"])

    if colorbar:
        # 色标单独占一条窄轴：高 0.8 倍主图、紧贴右侧，不压缩点阵宽度。
        pos = ax.get_position()
        cax = ax.figure.add_axes([
            pos.x1 + STYLE["cbar_pad"] * pos.width,
            pos.y0 + 0.5 * (1.0 - STYLE["cbar_height"]) * pos.height,
            STYLE["cbar_width"] * pos.width,
            STYLE["cbar_height"] * pos.height,
        ])
        cb = ax.figure.colorbar(sc, cax=cax, extend="both",
                                ticks=np.linspace(vmin, vmax, 5))
        cb.set_label(colorbar_label, labelpad=STYLE["cbar_label_pad"])
        cb.ax.yaxis.set_major_formatter(FormatStrFormatter("%.1f"))
        cb.ax.tick_params(length=STYLE["tick_length"],
                          width=STYLE["tick_width"],
                          pad=STYLE["cbar_tick_pad"],
                          labelsize=mpl.rcParams["xtick.labelsize"])
        cb.outline.set_edgecolor(STYLE["cbar_edge"])
        cb.outline.set_linewidth(STYLE["cbar_edge_width"])
    return ax


def demo_data():
    # 示例：香气强度 / 甜感 / 苦感 / 酸感 / 鲜味 / 质地 / 余味 / 总体偏好；列：清雅 / 醇厚型 / …
    rows = [f"指标 {i}" for i in range(1, 9)]
    columns = [f"类别 {i:02d}" for i in range(1, 23)]

    # 矩阵以多数近零、少数强格为主：低幅底噪 + 稀疏强信号。
    rng = np.random.default_rng(78)
    base = rng.normal(0.0, 0.11, size=(len(rows), len(columns)))
    base += np.array([-0.18, 0.02, -0.14, 0.0, 0.01, 0.0, 0.0, 0.01])[:, None]
    base += rng.normal(0.0, 0.05, size=(1, len(columns)))
    strong = {
        (0, 2): 0.96, (0, 5): 0.99, (0, 8): 0.93, (0, 10): 1.00,
        (0, 13): 0.91, (0, 15): 0.98, (0, 17): 0.96, (0, 19): 0.55,
        (1, 3): 0.98, (1, 9): -0.96, (1, 10): -1.00, (1, 12): -0.56,
        (1, 15): 0.86, (1, 18): 0.42, (1, 21): -0.91,
        (2, 4): 0.97, (2, 7): 1.00, (2, 11): 0.98, (2, 14): 0.94,
        (2, 16): 1.00, (2, 18): 0.89, (2, 20): 0.71,
        (3, 6): 0.46, (3, 12): 0.43, (3, 17): 0.96, (3, 21): 0.51,
        (4, 4): 0.36, (4, 8): 0.53, (4, 15): 0.41, (4, 20): 0.86,
        (5, 9): 0.51, (5, 16): 0.66, (5, 21): 0.43,
        (6, 5): 0.81, (6, 11): 0.63, (6, 16): 0.91, (6, 21): 0.56,
        (7, 2): 0.36, (7, 9): 0.31, (7, 14): -0.91, (7, 19): 0.71,
        (7, 21): -0.66,
    }
    for (row, col), value in strong.items():
        base[row, col] = value
    return {"rows": rows, "columns": columns,
            "values": np.clip(base, STYLE["vmin"], STYLE["vmax"])}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
