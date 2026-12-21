# -*- coding: utf-8 -*-
"""网格占用图：行列都是分类标签的离散方格，占用格按组着色。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Rectangle

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"

EDGE_COLOR = "#334155"
GRID_COLOR = "#CBD5E1"


def build_demo_data():
    """构造离散网格占用演示数据（行=余数 r，列=商坐标 q）。"""
    rng = np.random.default_rng(42)
    n_rows, n_cols = 10, 15
    rows = [str(r) for r in range(n_rows)]
    columns = [str(q) for q in range(n_cols)]

    groups = ["占用", "预留", "空闲"]
    cells = []

    # 顶部与底部两条连续占用带（模拟 t = 10q + r 的边界占用）
    for c in range(1, 13):
        cells.append({"row": 0, "column": c, "group": "占用"})
    for c in range(0, 12):
        cells.append({"row": 9, "column": c, "group": "占用"})

    # 中部随机占用与预留格
    for r in range(1, 9):
        for c in range(n_cols):
            u = rng.random()
            if u < 0.16:
                cells.append({"row": r, "column": c, "group": "占用"})
            elif u < 0.30:
                cells.append({"row": r, "column": c, "group": "预留"})

    return {
        "rows": rows,
        "columns": columns,
        "cells": cells,
        "groups": groups,
        "group_labels": {"占用": "占用", "预留": "预留", "空闲": "空闲"},
        "xlabel": r"商坐标 $q$（$t = 10q + r$）",
        "ylabel": r"余数 $r$",
    }


def draw_grid_occupancy(ax, data):
    rows = [str(v) for v in data["rows"]]
    columns = [str(v) for v in data["columns"]]
    cells = data["cells"]
    groups = list(data.get("groups") or [])
    if not groups:
        groups = list(dict.fromkeys(str(c.get("group", "占用")) for c in cells))
    if not groups:
        groups = ["占用"]

    label_of = data.get("group_labels") or {}
    empty_color = "#FFFFFF"

    color_of = {}
    for i, name in enumerate(groups):
        if name in ("空闲", "空", "empty"):
            color_of[name] = empty_color
        else:
            color_of[name] = PALETTE[i % len(PALETTE)]

    grid = {}
    for cell in cells:
        grid[(int(cell["row"]), int(cell["column"]))] = str(
            cell.get("group", groups[0])
        )

    for r in range(len(rows)):
        for c in range(len(columns)):
            grp = grid.get((r, c))
            face = color_of.get(grp, empty_color) if grp is not None else empty_color
            ax.add_patch(
                Rectangle(
                    (c, r), 1, 1,
                    facecolor=face,
                    edgecolor=GRID_COLOR,
                    linewidth=0.6,
                    alpha=1.0,
                    zorder=2 if grp is not None else 1,
                )
            )

    ax.set_xlim(0, len(columns))
    ax.set_ylim(len(rows), 0)
    ax.set_aspect("equal")
    ax.set_xticks([i + 0.5 for i in range(len(columns))], columns)
    ax.set_yticks([i + 0.5 for i in range(len(rows))], rows)
    ax.tick_params(length=0, colors=EDGE_COLOR)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(EDGE_COLOR)
        ax.spines[side].set_linewidth(0.8)

    ax.set_xlabel(data.get("xlabel", ""), color=EDGE_COLOR)
    ax.set_ylabel(data.get("ylabel", ""), color=EDGE_COLOR)

    handles = [
        Patch(
            facecolor=color_of[name],
            edgecolor=EDGE_COLOR,
            linewidth=0.6,
            label=str(label_of.get(name, name)),
        )
        for name in groups
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.10),
        ncol=len(handles),
        frameon=False,
        handlelength=1.2,
        columnspacing=1.4,
    )
    return ax


def main():
    cid = "grid_occupancy"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    data = build_demo_data()

    fig = plt.figure(figsize=(6.6, 4.4), facecolor="#FFFFFF")
    ax = fig.add_axes([0.13, 0.14, 0.82, 0.74])
    draw_grid_occupancy(ax, data)

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
