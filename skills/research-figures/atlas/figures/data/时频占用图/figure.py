# -*- coding: utf-8 -*-
"""时频占用图：左侧全局占用，右侧局部放大，共用一套组图例。"""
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
from matplotlib.patches import Patch, Rectangle

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D121"
NAME = "时频占用图"
STYLE = {
    "figsize": (8.6, 4.0),
    "global_rect": [0.065, 0.16, 0.52, 0.70],
    "zoom_rect": [0.665, 0.16, 0.315, 0.70],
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
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _draw_blocks(ax, blocks, color_of, options):
    for block in blocks:
        x0 = float(block["x0"])
        x1 = float(block["x1"])
        y0 = float(block["y0"])
        y1 = float(block["y1"])
        group = str(block.get("group", ""))
        ax.add_patch(Rectangle(
            (x0, y0), max(x1 - x0, 1e-9), max(y1 - y0, 1e-9),
            facecolor=color_of.get(group, "#1D4ED8"),
            edgecolor=options.get("block_edge", "white"),
            linewidth=float(options.get("block_lw", 0.45)),
            alpha=float(options.get("alpha", 0.92)), zorder=3))


def _panel_label(ax, text):
    ax.text(0.015, 0.985, text, transform=ax.transAxes,
            ha="left", va="top", fontsize=mpl.rcParams["font.size"] * 0.9,
            color=studio._semantic(ctx, "ink"), zorder=8)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    blocks = options.get("blocks") or []
    if not blocks:
        raise ValueError("时频占用图需要 blocks 列表")
    groups = list(options.get("groups") or [])
    if not groups:
        groups = sorted({str(block.get("group", "")) for block in blocks})
    colors = studio._series(ctx)
    color_of = {name: colors[i % len(colors)]
                for i, name in enumerate(groups)}
    label_of = options.get("group_labels") or {}

    gax = fig.add_axes(STYLE["global_rect"])
    _draw_blocks(gax, blocks, color_of, options)
    gax.set_xlim(*[float(v) for v in options.get("xlim", [0, 1])])
    gax.set_ylim(*[float(v) for v in options.get("ylim", [0, 1])])
    gax.set_xlabel(options.get("xlabel") or ctx.L("time", "时间"))
    gax.set_ylabel(options.get("ylabel") or ctx.L("resource", "资源"))
    if options.get("grid", True):
        studio.clean(gax, grid="both")
    _panel_label(gax, options.get("global_label") or ctx.L("overview", "全局"))
    axes = [gax]

    zoom = options.get("zoom")
    if zoom:
        zax = fig.add_axes(STYLE["zoom_rect"])
        _draw_blocks(zax, blocks, color_of, options)
        zax.set_xlim(*[float(v) for v in zoom["xlim"]])
        zax.set_ylim(*[float(v) for v in zoom["ylim"]])
        zax.set_xlabel(options.get("xlabel") or ctx.L("time", "时间"))
        zax.tick_params(labelsize=mpl.rcParams["xtick.labelsize"] * 0.9)
        if options.get("grid", True):
            studio.clean(zax, grid="both")
        _panel_label(zax, zoom.get("title") or ctx.L("zoom", "局部放大"))
        rect = Rectangle((zoom["xlim"][0], zoom["ylim"][0]),
                         zoom["xlim"][1] - zoom["xlim"][0],
                         zoom["ylim"][1] - zoom["ylim"][0],
                         fill=False, edgecolor=studio._semantic(ctx, "warn"),
                         lw=0.9, ls="--", zorder=6)
        if zoom.get("connectors", False):
            gax.indicate_inset_zoom(zax, edgecolor=studio._semantic(ctx, "warn"),
                                    alpha=0.35)
        else:
            gax.add_patch(rect)
        axes.append(zax)

    handles = [Patch(facecolor=color_of[name], edgecolor="none",
                     label=str(label_of.get(name, name))) for name in groups]
    for ax in axes:
        ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  ncol=min(len(groups), 2 if ax is not gax else len(groups)),
                  frameon=False, handlelength=1.2, columnspacing=1.4,
                  fontsize=mpl.rcParams["legend.fontsize"], borderaxespad=0.1)
    return axes


def demo_data() -> dict:
    rng = np.random.default_rng(19)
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
            "A": ctx.L("group_a", "A 类"),
            "B": ctx.L("group_b", "B 类"),
            "C": ctx.L("group_c", "C 类"),
            "D": ctx.L("group_shared", "共用"),
        },
        "xlim": [0.0, 620.0],
        "ylim": [0.0, 100.0],
        "xlabel": ctx.L("time_step", "时间 / Δt"),
        "ylabel": ctx.L("frequency_step", "频率 / Δf"),
        "zoom": {"xlim": [200.0, 280.0], "ylim": [20.0, 46.0],
                 "title": ctx.L("zoom", "局部放大")},
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
