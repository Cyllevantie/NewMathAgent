# -*- coding: utf-8 -*-
"""分面柱状图：1×N 个柱状/直方图面板，共享类别或各自数值轴。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.5
plt.rcParams['axes.labelsize'] = 9.5
plt.rcParams['xtick.labelsize'] = 8.5
plt.rcParams['ytick.labelsize'] = 8.5
plt.rcParams['legend.fontsize'] = 8.5
plt.rcParams['pdf.fonttype'] = 42
plt.rcParams['svg.fonttype'] = 'none'

STYLE = {"figsize": (7.4, 3.2), "left": 0.07, "right": 0.03,
         "bottom": 0.22, "top": 0.86, "gap": 0.07}

MUTED = "#64748B"
SPINE = "#334155"


def _clean_axes(ax, grid="y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, width=0.8, length=3)
    if grid:
        ax.grid(axis=grid, color="#E2E8F0", linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("分面柱状图需要 panels 列表")
    count = len(panels)
    width = (1 - STYLE["left"] - STYLE["right"]
             - STYLE["gap"] * (count - 1)) / count
    axes = []
    for index, panel in enumerate(panels):
        ax = fig.add_axes([STYLE["left"] + index * (width + STYLE["gap"]),
                           STYLE["bottom"], width,
                           STYLE["top"] - STYLE["bottom"]])
        values = np.asarray(panel["values"], float)
        base_color = PALETTE[index % len(PALETTE)]
        colors = panel.get("colors") or panel.get("bar_colors")
        if colors is not None:
            if len(colors) != values.size:
                raise ValueError("panel 的 colors 必须与 values 等长")
            colors = list(colors)
        else:
            colors = base_color
        if panel.get("x") is not None:
            x = np.asarray(panel["x"], float)
            if x.size != values.size:
                raise ValueError("panel 的 x 与 values 必须等长")
            ax.bar(x, values, width=float(panel.get("bar_width", 0.9)),
                   color=colors, edgecolor="white", linewidth=0.5, zorder=3)
            if panel.get("xticks") is not None:
                ax.set_xticks(panel["xticks"])
        else:
            categories = [str(v) for v in panel.get("categories") or []]
            if len(categories) != values.size:
                raise ValueError("panel 的 categories 与 values 必须等长")
            ax.bar(np.arange(values.size), values,
                   width=float(panel.get("bar_width", 0.72)),
                   color=colors, edgecolor="white", linewidth=0.5, zorder=3)
            rot = float(panel.get("rotate", 30))
            ax.set_xticks(np.arange(values.size))
            ax.set_xticklabels(categories, rotation=rot,
                               ha="right" if rot else "center")
        if panel.get("reference") is not None:
            ax.axhline(float(panel["reference"]),
                       color=MUTED, lw=0.8, ls="--", zorder=4)
        if panel.get("value_labels", False):
            fmt = str(panel.get("value_fmt", "{:g}"))
            texts = panel.get("value_texts")
            for pos, value in enumerate(values):
                label = (texts[pos] if texts and pos < len(texts)
                         else fmt.format(value))
                ax.annotate(str(label), xy=(pos, value),
                            xytext=(0, 2), textcoords="offset points",
                            ha="center", va="bottom",
                            fontsize=8.5)
        if panel.get("title"):
            ax.set_title(str(panel["title"]), loc="left", pad=4,
                         fontsize=9.5, fontweight="bold", color=SPINE)
        if panel.get("ylabel") and index == 0:
            ax.set_ylabel(str(panel["ylabel"]), color=SPINE)
        if panel.get("xlabel"):
            ax.set_xlabel(str(panel["xlabel"]), color=SPINE)
        _clean_axes(ax, grid="y")
        ax.margins(x=0.03)
        axes.append(ax)
    return axes


def demo_data():
    bins = [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95]
    panels = []
    for title, heights in (
            ("B2 上周同日", [0.10, 0.09, 0.09, 0.10, 0.10, 0.10, 0.10, 0.11, 0.10, 0.12]),
            ("T4 近4同类日", [0.11, 0.10, 0.09, 0.10, 0.09, 0.10, 0.10, 0.10, 0.10, 0.11]),
            ("A1 年均气候态", [0.20, 0.12, 0.08, 0.06, 0.05, 0.06, 0.07, 0.08, 0.12, 0.18])):
        panels.append({"x": bins, "values": heights, "title": title,
                       "bar_width": 0.1, "reference": 0.1,
                       "xticks": [0, 0.5, 1.0], "xlabel": "PIT",
                       "ylabel": "频率"})
    return {"panels": panels}


def main() -> None:
    cid = "faceted_bars"
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
