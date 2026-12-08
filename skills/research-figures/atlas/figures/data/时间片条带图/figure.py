# -*- coding: utf-8 -*-
"""时间片条带图：单行/多行离散时间片，按状态着色并标时刻。"""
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

INDEX = "D133"
NAME = "时间片条带图"
STYLE = {"figsize": (7.2, 2.8), "axes_rect": [0.10, 0.24, 0.86, 0.58]}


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
    slots = options.get("slots") or []
    if not slots:
        raise ValueError("时间片条带图需要 slots 列表")
    states = list(options.get("states") or
                  dict.fromkeys(str(slot.get("state", "")) for slot in slots))
    colors = studio._series(ctx)
    semantic = {
        "available": colors[0], "可用": colors[0],
        "limited": colors[3], "受限": colors[3],
        "blocked": colors[5], "不可用": colors[5],
        "unavailable": colors[5],
    }
    explicit = options.get("colors") or {}
    color_of = {
        name: studio._geom_color(ctx, explicit.get(name),
                                 semantic.get(str(name).lower(),
                                              colors[i % len(colors)]))
        for i, name in enumerate(states)
    }
    label_of = options.get("state_labels") or {}
    rows = int(options.get("rows", 1))
    for row in range(rows):
        y = float(rows - 1 - row)
        for slot in slots:
            if int(slot.get("row", 0)) != row:
                continue
            start = float(slot["start"])
            end = float(slot["end"])
            state = str(slot.get("state", ""))
            ax.add_patch(Rectangle(
                (start, y + 0.18), max(end - start, 1e-9), 0.64,
                facecolor=color_of.get(state, colors[0]),
                edgecolor=options.get("edge", "white"),
                linewidth=float(options.get("lw", 0.35)),
                alpha=float(options.get("alpha", 0.92)), zorder=3))
            if slot.get("label"):
                ax.text((start + end) / 2, y + 0.5, str(slot["label"]),
                        ha="center", va="center", color="white",
                        fontsize=mpl.rcParams["font.size"] * 0.72, zorder=4)
    ax.set_xlim(*[float(v) for v in options.get("xlim", [0, 1])])
    ax.set_ylim(-0.2, rows)
    ax.set_yticks([])
    ax.set_xlabel(options.get("xlabel") or ctx.L("time_h", "时间 / h"))
    studio.clean(ax, grid="x")
    ax.tick_params(axis="y", length=0)
    handles = [Patch(facecolor=color_of[name], edgecolor="none",
                     label=str(label_of.get(name, name))) for name in states]
    if handles:
        ax.legend(handles=handles, loc=options.get("legend_loc", "upper center"),
                  bbox_to_anchor=(0.5, 1.28), ncol=len(handles),
                  frameon=False, handlelength=1.1, columnspacing=1.2)
    ax.margins(x=0.01)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    slots = []
    for hour in range(72):
        state = "available"
        if 18 <= hour < 23:
            state = "limited"
        if 40 <= hour < 42:
            state = "blocked"
        slots.append({"start": hour, "end": hour + 1, "state": state,
                      "row": 0, "label": ""})
    return {
        "slots": slots,
        "states": ["available", "limited", "blocked"],
        "state_labels": {
            "available": ctx.L("available", "可用"),
            "limited": ctx.L("limited", "受限"),
            "blocked": ctx.L("blocked", "不可用"),
        },
        "xlim": [0.0, 72.0],
        "xlabel": ctx.L("time_h", "时间 / h"),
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
