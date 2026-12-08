# -*- coding: utf-8 -*-
"""带数值标签的条形图：有序类别的竖向柱，柱顶直接标出数值，类别名竖排。"""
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
from matplotlib.ticker import MaxNLocator

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D72"
NAME = "带数值标签的条形图"
STYLE = {
    "figsize": (6.3, 4.35),
    "bar_color": "#5B8FF9",
    "bar_width": 0.55,
    "value_color": "#1F2937",
    "value_pt": 7.5,
    "value_offset_pt": 2.6,
    "grid_color": "#E2E8F0",
    "ink": "#1F2937",
    "spine_width": 0.8,
    "grid_width": 0.55,
    "stack_labels": True,
    "axes_rect": [0.098, 0.155, 0.885, 0.805],
}


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "axes.linewidth": STYLE["spine_width"],
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def _stack(label: str) -> str:
    """把纯中文类别名拆成一字一行，窄栏里也能完整读出。"""
    text = str(label)
    if not STYLE["stack_labels"] or "\n" in text or not text:
        return text
    if all("一" <= ch <= "鿿" for ch in text):
        return "\n".join(text)
    return text


def _bar_colors(categories, *, color=None, colors=None, color_map=None,
                color_by=None):
    base = studio._geom_color(ctx, color, STYLE["bar_color"]) if color else STYLE["bar_color"]
    if colors is not None:
        if len(colors) != len(categories):
            raise ValueError("colors 必须与 categories 等长")
        return [studio._geom_color(ctx, item, base) for item in colors]
    if color_by is not None:
        groups = list(dict.fromkeys(str(value) for value in color_by))
        palette = studio._series(ctx)
        chosen = {}
        for index, group in enumerate(groups):
            picked = (color_map or {}).get(group)
            if picked:
                chosen[group] = studio._geom_color(ctx, picked, base)
            else:
                chosen[group] = palette[index % len(palette)]
        return [chosen[str(value)] for value in color_by]
    if color_map:
        out = []
        for category in categories:
            text = str(category)
            key = text.split()[0] if text else ""
            picked = color_map.get(text) or color_map.get(key)
            out.append(studio._geom_color(ctx, picked, base) if picked else base)
        return out
    return base


def draw(fig, data, *, ylabel=None, value_fmt=None, stack_labels=None,
         color=None, colors=None, color_map=None, color_by=None,
         legend=None):
    categories = [str(c) for c in data["categories"]]
    value_fmt = value_fmt or data.get("value_fmt") or "{:.0f}"
    values = np.asarray(data["values"], float).ravel()
    if values.size != len(categories):
        raise ValueError("categories 与 values 必须等长")
    if values.size == 0:
        raise ValueError("至少需要一个类别")
    if color_by is None:
        color_by = data.get("color_by")
    if color_by is not None:
        color_by = [str(value) for value in color_by]
        if len(color_by) != len(categories):
            # A display slice may reorder or aggregate categories; colouring
            # by a different row order would silently mislabel the bars.
            color_by = None
    if legend is None:
        legend = data.get("legend", True)
    groups = list(dict.fromkeys(color_by)) if color_by is not None else []
    if len(groups) < 2:
        legend = False

    stack = data.get("stack_labels", stack_labels)
    stack = STYLE["stack_labels"] if stack is None else bool(stack)
    tick_labels = [_stack(c) if stack else c for c in categories]
    x = np.arange(values.size, dtype=float)

    ax = fig.add_axes(STYLE["axes_rect"])
    lo = min(0.0, float(values.min()))
    hi = max(0.0, float(values.max()))
    span = (hi - lo) or 1.0
    lower = lo - 0.14 * span if lo < 0 else 0.0
    ax.set_xlim(-0.7, values.size - 0.3)
    ax.set_ylim(lower, hi + 0.11 * span)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))

    ax.grid(axis="y", color=STYLE["grid_color"], linewidth=STYLE["grid_width"])
    ax.set_axisbelow(True)
    bar_colors = _bar_colors(categories, color=color, colors=colors,
                             color_map=color_map, color_by=color_by)
    ax.bar(x, values, width=STYLE["bar_width"], color=bar_colors,
           linewidth=0, zorder=3)
    if legend and len(groups) > 1:
        handles = [Patch(facecolor=bar_colors[color_by.index(group)],
                         label=str(group).replace("_", " "))
                   for group in groups]
        ax.legend(handles=handles, loc="lower center",
                  bbox_to_anchor=(0.5, 1.0), ncol=min(len(groups), 4),
                  frameon=False, fontsize=mpl.rcParams["legend.fontsize"] * 0.9,
                  handlelength=1.2, columnspacing=0.9, borderaxespad=0.2)

    for pos, value in zip(x, values):
        up = value >= 0
        ax.annotate(value_fmt.format(value), xy=(pos, value),
                    xytext=(0, STYLE["value_offset_pt"] if up
                            else -STYLE["value_offset_pt"]),
                    textcoords="offset points", ha="center",
                    va="bottom" if up else "top",
                    fontsize=STYLE["value_pt"], color=STYLE["value_color"],
                    zorder=4)

    ax.set_xticks(x, tick_labels)
    ax.tick_params(axis="x", length=3.0, width=0.8, color=STYLE["ink"], pad=4,
                   labelsize=mpl.rcParams["xtick.labelsize"] * 0.9)
    rotate = str(data.get("rotate_labels", "auto")).strip().lower()
    if rotate in {"90", "vertical"}:
        angle = 90.0
    elif rotate in {"45"}:
        angle = 45.0
    elif rotate == "auto" and values.size > 8 and any(
            "\n" not in str(t) for t in tick_labels):
        angle = 90.0
    else:
        angle = 0.0
    if angle:
        for tick in ax.get_xticklabels():
            tick.set_rotation(angle)
            tick.set_ha("right" if angle == 45.0 else "center")
    ax.tick_params(axis="y", length=3.0, width=0.8, color=STYLE["ink"], pad=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])
    ax.set_ylabel(ylabel or data.get("ylabel", ctx.L("value")), labelpad=5)
    return ax


def demo_data():
    return {
        # 示例：时政 / 财经 / 体育 / 娱乐 / 科技 / 教育 / 健康 / 军事 …
        "categories": [f"类别 {i:02d}" for i in range(1, 25)],
        "values": [412, 586, 355, 738, 268, 195, 260, 148,
                   330, 231, 495, 302, 168, 209, 122, 274,
                   545, 386, 233, 97, 181, 128, 86, 44],
        "ylabel": "浏览量求和",
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
