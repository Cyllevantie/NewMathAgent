# -*- coding: utf-8 -*-
"""横向数值条形图：类别在 y、数值在 x，条端直接标数值。"""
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

ctx = studio.context(SKILL)

INDEX = "D141"
NAME = "横向数值条形图"
STYLE = {"figsize": (6.2, 3.6), "axes_rect": [0.28, 0.16, 0.64, 0.76]}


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
    values = np.asarray(options["values"], float)
    if not categories or len(categories) != values.size:
        raise ValueError("categories 与 values 必须等长且非空")
    colors = studio._series(ctx)
    color = studio._geom_color(ctx, options.get("color"), colors[0])
    color_by = options.get("color_by")
    if color_by is not None:
        color_by = [str(value) for value in color_by]
        if len(color_by) != len(categories):
            color_by = None
    groups = list(dict.fromkeys(color_by)) if color_by is not None else []
    if len(groups) < 2:
        color_by = None
    group_color = {}
    if color_by is not None:
        color_map = options.get("color_map") or {}
        for index, group in enumerate(groups):
            picked = color_map.get(group)
            group_color[group] = (studio._geom_color(ctx, picked, color)
                                  if picked else colors[index % len(colors)])
    highlight = options.get("highlight_index")
    bar_colors = [group_color[color_by[index]] if color_by is not None else
                  studio._geom_color(ctx, options.get("highlight_color"),
                                     colors[3]) if index == highlight else color
                  for index in range(values.size)]
    y = np.arange(values.size)
    ax.barh(y, values, height=float(options.get("bar_height", 0.55)),
            color=bar_colors, edgecolor="white", linewidth=0.5, zorder=3)
    for index, value in enumerate(values):
        ax.annotate(f"{value:g}", xy=(value, index), xytext=(4, 0),
                    textcoords="offset points", ha="left", va="center",
                    fontsize=mpl.rcParams["font.size"] * 0.82,
                    color=studio._semantic(ctx, "ink"), zorder=4)
    if color_by is not None and options.get("legend", True):
        handles = [Patch(facecolor=group_color[group],
                         label=str(group).replace("_", " "))
                   for group in groups]
        # Every horizontal bar owns a full row; an inside legend always covers
        # one of them.  Put the key in the row gap/top margin instead.
        ax.legend(handles=handles, loc="lower center",
                  bbox_to_anchor=(0.5, 1.0), ncol=min(len(groups), 3),
                  frameon=False, fontsize=mpl.rcParams["legend.fontsize"] * 0.9,
                  handlelength=1.2, columnspacing=0.8, borderaxespad=0.2)
    ax.set_yticks(y, categories)
    ax.invert_yaxis()
    ax.set_xlabel(options.get("xlabel") or ctx.L("value", "数值"))
    studio.clean(ax, grid="x")
    ax.tick_params(axis="y", length=0)
    ax.margins(x=0.12)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    return {
        "categories": [ctx.L("remaining_area", "剩余面积"),
                       ctx.L("twelve_blocks", "十二连块"),
                       ctx.L("adjacent_remainder", "相邻余数"),
                       ctx.L("candidate_modes", "候选与模类"),
                       ctx.L("candidate_runs", "候选与连续段"),
                       ctx.L("joint_resources", "联合资源计数")],
        "values": [673, 227, 199, 163, 149, 146],
        "xlabel": ctx.L("upper_bound_units", "新增数量上界（台）"),
        "highlight_index": 5,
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
