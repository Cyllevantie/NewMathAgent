# -*- coding: utf-8 -*-
"""时频占用图：左侧全局占用，右侧局部放大，共用一套组图例。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Rectangle

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

INK = "#1F2937"
SPINE = "#334155"
WARN = "#DC2626"

FIG_SIZE = (8.6, 4.0)
GLOBAL_RECT = [0.065, 0.16, 0.52, 0.70]
ZOOM_RECT = [0.665, 0.16, 0.315, 0.70]


def configure() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC",
                            "PingFang SC", "DejaVu Sans"],
        "font.size": 10.0,
        "axes.labelsize": 10.5,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 9.0,
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    })


def _clean(ax, grid: bool = True) -> None:
    ax.set_facecolor("#FFFFFF")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, width=0.8, length=3.0)
    if grid:
        ax.grid(True, which="major", color="#CBD5E1", linewidth=0.5,
                alpha=0.7, zorder=0)
        ax.set_axisbelow(True)


def _draw_blocks(ax, blocks, color_of, options) -> None:
    for block in blocks:
        x0 = float(block["x0"])
        x1 = float(block["x1"])
        y0 = float(block["y0"])
        y1 = float(block["y1"])
        group = str(block.get("group", ""))
        ax.add_patch(Rectangle(
            (x0, y0), max(x1 - x0, 1e-9), max(y1 - y0, 1e-9),
            facecolor=color_of.get(group, PALETTE[0]),
            edgecolor=options.get("block_edge", "white"),
            linewidth=float(options.get("block_lw", 0.45)),
            alpha=float(options.get("alpha", 0.92)), zorder=3))


def _panel_label(ax, text: str) -> None:
    ax.text(0.015, 0.985, text, transform=ax.transAxes,
            ha="left", va="top", fontsize=mpl.rcParams["font.size"] * 0.9,
            color=INK, zorder=8)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    blocks = options.get("blocks") or []
    if not blocks:
        raise ValueError("时频占用图需要 blocks 列表")
    groups = list(options.get("groups") or [])
    if not groups:
        groups = sorted({str(block.get("group", "")) for block in blocks})
    color_of = {name: PALETTE[i % len(PALETTE)]
                for i, name in enumerate(groups)}
    label_of = options.get("group_labels") or {}

    gax = fig.add_axes(GLOBAL_RECT)
    _draw_blocks(gax, blocks, color_of, options)
    gax.set_xlim(*[float(v) for v in options.get("xlim", [0, 1])])
    gax.set_ylim(*[float(v) for v in options.get("ylim", [0, 1])])
    gax.set_xlabel(options.get("xlabel") or "时间")
    gax.set_ylabel(options.get("ylabel") or "资源")
    _clean(gax, grid=bool(options.get("grid", True)))
    _panel_label(gax, options.get("global_label") or "全局")
    axes = [gax]

    zoom = options.get("zoom")
    if zoom:
        zax = fig.add_axes(ZOOM_RECT)
        _draw_blocks(zax, blocks, color_of, options)
        zax.set_xlim(*[float(v) for v in zoom["xlim"]])
        zax.set_ylim(*[float(v) for v in zoom["ylim"]])
        zax.set_xlabel(options.get("xlabel") or "时间")
        zax.tick_params(labelsize=mpl.rcParams["xtick.labelsize"] * 0.9)
        _clean(zax, grid=bool(options.get("grid", True)))
        _panel_label(zax, zoom.get("title") or "局部放大")
        rect = Rectangle((zoom["xlim"][0], zoom["ylim"][0]),
                         zoom["xlim"][1] - zoom["xlim"][0],
                         zoom["ylim"][1] - zoom["ylim"][0],
                         fill=False, edgecolor=WARN,
                         lw=0.9, ls="--", zorder=6)
        if zoom.get("connectors", False):
            gax.indicate_inset_zoom(zax, edgecolor=WARN, alpha=0.35)
        else:
            gax.add_patch(rect)
        axes.append(zax)

    handles = [Patch(facecolor=color_of[name], edgecolor="none",
                     label=str(label_of.get(name, name))) for name in groups]
    for ax in axes:
        ax.legend(handles=handles, loc="lower center",
                  bbox_to_anchor=(0.5, 1.0),
                  ncol=min(len(groups), 2 if ax is not gax else len(groups)),
                  frameon=False, handlelength=1.2, columnspacing=1.4,
                  fontsize=mpl.rcParams["legend.fontsize"], borderaxespad=0.1)
    return axes


def demo_data() -> dict:
    rng = np.random.default_rng(42)
    groups = ["A", "B", "C", "D"]
    centers = [8.0, 31.0, 54.0, 77.0]
    blocks = []
    for step in range(0, 620, 9):
        for band in range(4):
            if rng.random() < 0.42:
                continue
            group = groups[(step // 9 + band) % len(groups)]
            x0 = float(step + rng.uniform(-1.4, 1.4))
            width = float(rng.uniform(2.4, 5.2))
            y0 = float(np.clip(centers[band] + rng.uniform(-3.0, 2.0),
                               2.0, 88.0))
            height = float(rng.uniform(5.0, 13.0))
            blocks.append({"x0": x0, "x1": x0 + width, "y0": y0,
                           "y1": min(98.0, y0 + height), "group": group})
    return {
        "blocks": blocks,
        "groups": groups,
        "group_labels": {
            "A": "A 类",
            "B": "B 类",
            "C": "C 类",
            "D": "共用",
        },
        "xlim": [0.0, 620.0],
        "ylim": [0.0, 100.0],
        "xlabel": r"时间 / $\Delta t$",
        "ylabel": r"频率 / $\Delta f$",
        "zoom": {"xlim": [200.0, 280.0], "ylim": [20.0, 46.0],
                 "title": "局部放大"},
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=FIG_SIZE, facecolor="#FFFFFF")
    draw(fig, demo_data())
    out_path = (os.environ.get("NMA_FIG_OUT_PNG")
                or os.environ.get("NMA_FIG_OUT_PDF")
                or (sys.argv[1] if len(sys.argv) > 1
                    else "time_frequency_occupancy.png"))
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
