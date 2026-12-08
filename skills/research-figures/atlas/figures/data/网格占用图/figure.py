# -*- coding: utf-8 -*-
"""网格占用图：行列都是分类标签的离散方格，占用格按组着色。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D143"
NAME = "网格占用图"
STYLE = {"figsize": (6.4, 4.2), "axes_rect": [0.14, 0.15, 0.80, 0.76]}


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
    rows = [str(value) for value in options.get("rows") or []]
    columns = [str(value) for value in options.get("columns") or []]
    cells = options.get("cells") or []
    if not rows or not columns:
        raise ValueError("网格占用图需要 rows 和 columns")
    default_group = str(options.get("default_group") or "占用")
    groups = list(options.get("groups") or [])
    if not groups:
        groups = list(dict.fromkeys(
            str(cell.get("group", default_group)) for cell in cells))
    if not groups:
        groups = [default_group]
    colors = studio._series(ctx)
    semantic = {
        "占用": colors[1], "occupied": colors[1],
        "空闲": "white", "空": "white", "empty": "white",
    }
    explicit = options.get("colors") or {}
    color_of = {
        name: studio._geom_color(ctx, explicit.get(name),
                                 semantic.get(str(name).lower(),
                                              colors[i % len(colors)]))
        for i, name in enumerate(groups)
    }
    grid = {}
    for cell in cells:
        grid[(int(cell["row"]), int(cell["column"]))] = str(
            cell.get("group", default_group))
    empty = options.get("empty_color", "white")
    edge = options.get("grid_color", studio._semantic(ctx, "grid"))
    for row in range(len(rows)):
        for column in range(len(columns)):
            group = grid.get((row, column))
            face = color_of.get(group, empty) if group is not None else empty
            ax.add_patch(Rectangle(
                (column, row), 1, 1, facecolor=face, edgecolor=edge,
                linewidth=float(options.get("cell_lw", 0.5)),
                alpha=float(options.get("alpha", 1.0)),
                zorder=2 if group is not None else 1))
    ax.set_xlim(0, len(columns))
    ax.set_ylim(len(rows), 0)
    ax.set_aspect("equal")
    ax.set_xticks([i + 0.5 for i in range(len(columns))], columns,
                  rotation=float(options.get("rotate", 0)))
    ax.set_yticks([i + 0.5 for i in range(len(rows))], rows)
    ax.tick_params(length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xlabel(options.get("xlabel") or "")
    ax.set_ylabel(options.get("ylabel") or "")
    if options.get("title"):
        ax.set_title(str(options["title"]), loc="left", pad=4,
                     fontsize=studio._typo(ctx)["panel_title_pt"] * 0.9)
    if options.get("legend", len(groups) > 1):
        label_of = options.get("group_labels") or {}
        handles = [Patch(facecolor=color_of[name], edgecolor="none",
                         label=str(label_of.get(name, name)))
                   for name in groups]
        ax.legend(handles=handles,
                  loc=options.get("legend_loc", "upper center"),
                  bbox_to_anchor=(0.5, 1.12), ncol=len(handles),
                  frameon=False)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    rows = [str(value) for value in range(10)]
    columns = [str(value) for value in range(15)]
    cells = [{"row": 0, "column": column, "group": "占用"}
             for column in range(1, 13)]
    cells += [{"row": 9, "column": column, "group": "占用"}
              for column in range(0, 12)]
    return {
        "rows": rows,
        "columns": columns,
        "cells": cells,
        "groups": ["占用"],
        "group_labels": {"占用": ctx.L("occupied", "占用")},
        "legend": False,
        "xlabel": ctx.L("quotient_q", "商坐标 q（t = 10q + r）"),
        "ylabel": ctx.L("remainder_r", "余数 r"),
        "title": ctx.L("grid_occupancy_demo", "离散网格占用示意"),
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
