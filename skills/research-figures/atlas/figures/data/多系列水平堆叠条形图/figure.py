# -*- coding: utf-8 -*-
"""多系列水平堆叠条形图：每个类别由多个组成部分堆叠，横向排列比较。"""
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
from matplotlib.patches import Patch

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D56"
NAME = "多系列水平堆叠条形图"
STYLE = {
    "figsize": (7.0, 5.4),
    "colors": ["#dbeafe", "#93c5fd", "#60a5fa", "#3b82f6", "#1d4ed8"],
    "bar_height": 0.66,
    "grid": "#e5e7eb",
    "edge": "white",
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
        "axes.linewidth": 0.7,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def draw(ax, categories, components, *, xlabel=None, title=None,
         colors=None, legend=True):
    if xlabel is None:
        xlabel = ctx.L("value")
    categories = [str(c) for c in categories]
    names = list(components)
    matrix = np.vstack([np.asarray(components[n], float) for n in names])
    if matrix.shape[1] != len(categories):
        raise ValueError("each component must share the category length")
    palette = list(colors or STYLE["colors"])
    y = np.arange(len(categories))
    left = np.zeros(len(categories))
    for idx, name in enumerate(names):
        color = palette[idx % len(palette)]
        ax.barh(y, matrix[idx], left=left, height=STYLE["bar_height"],
                color=color, edgecolor=STYLE["edge"], linewidth=0.4, label=str(name))
        left += matrix[idx]
    ax.set_yticks(y, categories)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    ax.set_xlim(0, float(left.max()) * 1.05)
    ax.grid(axis="x", color=STYLE["grid"], lw=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if legend:
        ax.legend(loc="lower right")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)


def demo_data():
    # 示例：华北 / 东北 / 华东 / …；组成：第一产业 / 第二产业 / 第三产业
    categories = [f"类别 {i}" for i in range(1, 9)]
    return categories, {
        "部分 A": np.array([38, 32, 27, 24, 21, 17, 14, 10], float),
        "部分 B": np.array([21, 18, 16, 13, 12, 10, 8, 6], float),
        "部分 C": np.array([12, 10, 9, 8, 7, 6, 5, 4], float),
    }


def main():
    configure()
    categories, components = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.17, 0.12, 0.79, 0.80])
    draw(ax, categories, components)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
