# -*- coding: utf-8 -*-
"""正负堆叠柱图：同一类别下正/负分量分向堆叠，菱形标总变化。"""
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

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D142"
NAME = "正负堆叠柱图"
STYLE = {"figsize": (6.4, 3.6), "axes_rect": [0.13, 0.20, 0.80, 0.70]}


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
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    categories = [str(v) for v in options.get("categories") or []]
    components = options.get("components") or []
    if not categories or not components:
        raise ValueError("正负堆叠柱图需要 categories 和 components")
    size = len(categories)
    colors = studio._series(ctx)
    positive = np.zeros(size)
    negative = np.zeros(size)
    for index, component in enumerate(components):
        values = np.asarray(component.get("values", []), float)
        if values.size != size:
            raise ValueError("每个 component 的 values 必须与 categories 等长")
        color = studio._geom_color(ctx, component.get("color"),
                                   colors[index % len(colors)])
        bottom = np.where(values >= 0, positive, negative)
        ax.bar(np.arange(size), values, bottom=bottom,
               width=float(options.get("bar_width", 0.52)),
               color=color, edgecolor="white", linewidth=0.5,
               label=str(component.get("label", "")), zorder=3)
        positive = positive + np.where(values >= 0, values, 0.0)
        negative = negative + np.where(values < 0, values, 0.0)
    totals = options.get("totals")
    if totals is None:
        totals = positive + negative
    totals = np.asarray(totals, float)
    ax.scatter(np.arange(size), totals, marker="D",
               s=float(options.get("total_size", 34)),
               color=studio._semantic(ctx, "ink"), edgecolor="white",
               linewidth=0.5, zorder=5,
               label=options.get("total_label", "总变化"))
    for index, total in enumerate(totals):
        ax.annotate(f"{total:g}", xy=(index, total), xytext=(0, 6),
                    textcoords="offset points", ha="center", va="bottom",
                    fontsize=mpl.rcParams["font.size"] * 0.78,
                    color=studio._semantic(ctx, "ink"), zorder=6)
    ax.axhline(0.0, color=studio._semantic(ctx, "line"), lw=0.8, zorder=2)
    ax.set_xticks(np.arange(size), categories,
                  rotation=float(options.get("rotate", 0)))
    ax.set_ylabel(options.get("ylabel") or ctx.L("relative_change", "相对变化"))
    studio.clean(ax, grid="y")
    ax.legend(loc=options.get("legend_loc", "upper left"), frameon=False,
              ncol=int(options.get("legend_ncol", len(components) + 1)),
              handlelength=1.1)
    ax.margins(y=0.16)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    return {
        "categories": [ctx.L("joint_scenario", "联合场景"),
                       ctx.L("inner_price", "内生化电价"),
                       ctx.L("attachment_price", "附件1电价")],
        "components": [
            {"label": ctx.L("planned_cost", "计划费变化"),
             "values": [4.6, -1.0, 1.6], "color": "blue"},
            {"label": ctx.L("emergency_cost", "紧急费变化"),
             "values": [-8.0, 0.2, 0.4], "color": "orange"},
        ],
        "totals": [-3.4, -0.8, 1.2],
        "ylabel": ctx.L("relative_cost", "相对独立场景的费用变化 / 万元"),
        "total_label": ctx.L("total_change", "总费用变化"),
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
