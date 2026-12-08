# -*- coding: utf-8 -*-
"""前后对比条形图：两根堆叠条 + 差值括号，直接读“改前/改后”。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Patch

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D128"
NAME = "前后对比条形图"
STYLE = {"figsize": (6.0, 3.0), "axes_rect": [0.20, 0.20, 0.70, 0.66]}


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


def _bar(ax, y, item, color_of):
    left = 0.0
    for segment in item.get("segments") or []:
        value = float(segment.get("value", 0.0))
        name = str(segment.get("label", ""))
        ax.barh(y, value, left=left, height=0.52,
                color=color_of[name], edgecolor="white", linewidth=0.7,
                zorder=3)
        if segment.get("text"):
            ax.text(left + value / 2, y, str(segment["text"]),
                    ha="center", va="center", color="white",
                    fontsize=mpl.rcParams["font.size"] * 0.85, zorder=4)
        left += value
    item["_total"] = left
    return left


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    before = options.get("before") or {}
    after = options.get("after") or {}
    if not before or not after:
        raise ValueError("前后对比条形图需要 before 和 after")
    names = []
    for item in (before, after):
        for segment in item.get("segments") or []:
            name = str(segment.get("label", ""))
            if name not in names:
                names.append(name)
    colors = studio._series(ctx)
    color_of = {name: colors[i % len(colors)] for i, name in enumerate(names)}
    total_before = _bar(ax, 1.0, before, color_of)
    total_after = _bar(ax, 0.0, after, color_of)
    ax.set_yticks([1.0, 0.0],
                  [str(before.get("label", "")), str(after.get("label", ""))])
    ax.set_ylim(-0.6, 1.6)
    ax.set_xlim(0.0, max(total_before, total_after) * 1.22)
    ax.set_xlabel(options.get("xlabel") or ctx.L("total_cost", "总费用"))
    studio.clean(ax, grid="x")
    ax.tick_params(axis="y", length=0)
    if total_after != total_before:
        x = max(total_before, total_after) * 1.04
        arrow = FancyArrowPatch((x, 1.0), (x, 0.0),
                                arrowstyle="<->", mutation_scale=8,
                                color=studio._semantic(ctx, "warn"), lw=0.9)
        ax.add_patch(arrow)
        delta = total_after - total_before
        text = f"{delta:+.2f}".rstrip("0").rstrip(".") if delta else "0"
        ax.text(x * 1.02, 0.5, text, ha="left", va="center",
                color=studio._semantic(ctx, "warn"),
                fontsize=mpl.rcParams["font.size"] * 0.85)
    handles = [Patch(facecolor=color_of[name], edgecolor="none", label=name)
               for name in names]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.18),
              ncol=len(names), frameon=False, handlelength=1.1,
              columnspacing=1.2)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    return {
        "before": {
            "label": ctx.L("before", "改前"),
            "segments": [
                {"label": ctx.L("move", "移动"), "value": 2.4, "text": "2.4"},
                {"label": ctx.L("detect", "检测"), "value": 1.1, "text": "1.1"},
                {"label": ctx.L("clear", "清除"), "value": 0.5},
            ],
        },
        "after": {
            "label": ctx.L("after", "改后"),
            "segments": [
                {"label": ctx.L("move", "移动"), "value": 1.8, "text": "1.8"},
                {"label": ctx.L("detect", "检测"), "value": 0.9, "text": "0.9"},
                {"label": ctx.L("clear", "清除"), "value": 0.4},
            ],
        },
        "xlabel": ctx.L("total_cost", "总费用 / 万元"),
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
