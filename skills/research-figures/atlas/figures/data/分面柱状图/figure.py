# -*- coding: utf-8 -*-
"""分面柱状图：1×N 个柱状/直方图面板，共享类别或各自数值轴。"""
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

INDEX = "D140"
NAME = "分面柱状图"
STYLE = {"figsize": (7.4, 3.2), "left": 0.07, "right": 0.03,
         "bottom": 0.22, "top": 0.86, "gap": 0.07}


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


def _facet_color(panel, color_map):
    if not color_map:
        return None
    labels = panel.get("categories") or panel.get("labels") or []
    if not labels:
        return None
    text = str(labels[0])
    key = text.split()[0] if text else ""
    return color_map.get(text) or color_map.get(key)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    color_map = options.get("color_map") or {}
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("分面柱状图需要 panels 列表")
    count = len(panels)
    width = (1 - STYLE["left"] - STYLE["right"]
             - STYLE["gap"] * (count - 1)) / count
    axes = []
    for index, panel in enumerate(panels):
        ax = fig.add_axes([STYLE["left"] + index * (width + STYLE["gap"]),
                           STYLE["bottom"], width,
                           STYLE["top"] - STYLE["bottom"]])
        values = np.asarray(panel["values"], float)
        color = studio._geom_color(
            ctx, panel.get("color") or _facet_color(panel, color_map),
            studio._series(ctx)[index % len(studio._series(ctx))])
        colors = panel.get("colors") or panel.get("bar_colors")
        if colors is not None:
            if len(colors) != values.size:
                raise ValueError("panel 的 colors 必须与 values 等长")
            colors = [studio._geom_color(ctx, item, color) for item in colors]
        else:
            colors = color
        if panel.get("x") is not None:
            x = np.asarray(panel["x"], float)
            if x.size != values.size:
                raise ValueError("panel 的 x 与 values 必须等长")
            ax.bar(x, values, width=float(panel.get("bar_width", 0.9)),
                   color=colors, edgecolor="white", linewidth=0.5, zorder=3)
            if panel.get("xticks") is not None:
                ax.set_xticks(panel["xticks"])
        else:
            categories = [str(v) for v in panel.get("categories") or []]
            if len(categories) != values.size:
                raise ValueError("panel 的 categories 与 values 必须等长")
            ax.bar(np.arange(values.size), values,
                   width=float(panel.get("bar_width", 0.72)),
                   color=colors, edgecolor="white", linewidth=0.5, zorder=3)
            ax.set_xticks(np.arange(values.size), categories,
                          rotation=float(panel.get("rotate", 30)),
                          ha="right" if panel.get("rotate", 30) else "center")
        if panel.get("reference") is not None:
            ax.axhline(float(panel["reference"]),
                       color=studio._semantic(ctx, "muted"), lw=0.8,
                       ls="--", zorder=4)
        if panel.get("value_labels", False):
            fmt = str(panel.get("value_fmt", "{:g}"))
            texts = panel.get("value_texts")
            for pos, value in enumerate(values):
                label = (texts[pos] if texts and pos < len(texts)
                         else fmt.format(value))
                ax.annotate(str(label), xy=(pos, value),
                            xytext=(0, 2), textcoords="offset points",
                            ha="center", va="bottom",
                            fontsize=mpl.rcParams["font.size"] * 0.72)
        if panel.get("title"):
            ax.set_title(str(panel["title"]), loc="left", pad=3,
                         fontsize=float(studio._typo(ctx)["panel_title_pt"]) * 0.9)
        if panel.get("ylabel") and index == 0:
            ax.set_ylabel(str(panel["ylabel"]))
        if panel.get("xlabel"):
            ax.set_xlabel(str(panel["xlabel"]))
        studio.clean(ax, grid="y")
        ax.margins(x=0.03)
        axes.append(ax)
    return axes


def demo_data():
    bins = [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95]
    panels = []
    for title, heights, color in (
            ("B2 上周同日", [0.10, 0.09, 0.09, 0.10, 0.10, 0.10, 0.10, 0.11, 0.10, 0.12], "blue"),
            ("T4 近4同类日", [0.11, 0.10, 0.09, 0.10, 0.09, 0.10, 0.10, 0.10, 0.10, 0.11], "teal"),
            ("A1 年均气候态", [0.20, 0.12, 0.08, 0.06, 0.05, 0.06, 0.07, 0.08, 0.12, 0.18], "slate")):
        panels.append({"x": bins, "values": heights, "title": title,
                       "bar_width": 0.1, "reference": 0.1,
                       "xticks": [0, 0.5, 1.0], "xlabel": "PIT",
                       "ylabel": "频率", "color": color})
    return {"panels": panels}


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
