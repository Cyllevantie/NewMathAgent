# -*- coding: utf-8 -*-
"""水平堆积条形图：同一类别由两段构成（A + B），类别之间并列比较。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with
the caller's categories and two additive parts.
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
from matplotlib.patches import Patch

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D51"
NAME = "水平堆积条形图"

STYLE = {
    "figsize": (7.2, 5.2),
    "bar_height": 0.72,
    "color_a": "#315f5e",
    "color_b": "#9a9a9a",
    "grid": "#e1e1e1",
    "line_width": 0.65,
    "label_size": 8.0,
}

def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": STYLE["line_width"],
        "xtick.major.width": 0.65,
        "ytick.major.width": 0.65,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })

def draw(ax, categories, part_a, part_b, *, label_a="A", label_b="B",
         xlabel=None, title=None, color_a=None, color_b=None,
         colors=None, color_map=None):
    if xlabel is None:
        xlabel = ctx.L("count")
    categories = [str(c) for c in categories]
    a = np.asarray(part_a, float)
    b = np.asarray(part_b, float)
    if not (len(categories) == len(a) == len(b)):
        raise ValueError("categories, part_a and part_b must share a length")
    cmap = dict(color_map or {})
    ca = studio._geom_color(
        ctx, color_a or (colors[0] if colors else None) or cmap.get(str(label_a)),
        STYLE["color_a"])
    cb = studio._geom_color(
        ctx, color_b or (colors[1] if colors and len(colors) > 1 else None)
        or cmap.get(str(label_b)), STYLE["color_b"])
    y = np.arange(len(categories))
    ax.barh(y, a, height=STYLE["bar_height"], color=ca,
            edgecolor="white", linewidth=0.45)
    ax.barh(y, b, left=a, height=STYLE["bar_height"], color=cb,
            edgecolor="white", linewidth=0.45)
    for yi, av, bv in zip(y, a, b):
        if av > 12:
            ax.text(av / 2, yi, f"{av:g}", ha="center", va="center",
                    color="white", fontsize=STYLE["label_size"])
        else:
            ax.text(av + 1.5, yi, f"{av:g}", ha="left", va="center",
                    color=ca, fontsize=STYLE["label_size"] - 1)
        if bv > 0:
            ax.text(av + bv / 2, yi, f"{bv:g}", ha="center", va="center",
                    color="white", fontsize=STYLE["label_size"])
    ax.set_yticks(y, categories)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    ax.set_xlim(0, float(np.max(a + b)) * 1.08)
    ax.grid(axis="x", color=STYLE["grid"], lw=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(handles=[Patch(facecolor=ca, label=label_a),
                       Patch(facecolor=cb, label=label_b)],
              loc="lower right")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)

def demo_data():
    # 示例：华北 / 东北 / 华东 / …；两段：城镇 / 农村
    categories = [f"类别 {i}" for i in range(1, 9)]
    a = np.array([95, 78, 62, 51, 44, 36, 28, 21], float)
    b = np.array([18, 15, 12, 9, 7, 5, 4, 3], float)
    return categories, a, b

def main():
    configure()
    categories, a, b = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.16, 0.11, 0.80, 0.82])
    draw(ax, categories, a, b, label_a="构成 A", label_b="构成 B")
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main()
