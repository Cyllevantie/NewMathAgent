# -*- coding: utf-8 -*-
"""路径规划图：一条带方向的路径、站点标记与目标边界，可读作航迹/巡回。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D118"
NAME = "路径规划图"
STYLE = {"figsize": (5.4, 4.8), "axes_rect": [0.10, 0.12, 0.84, 0.80]}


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
    studio.geom_panel(ax, options, ctx)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    route_x = [-7.6, -3.2, 1.4, 5.8, 3.0, -1.6, -5.2, -7.6]
    route_y = [1.2, 6.2, 5.4, 2.0, -2.8, -5.6, -3.0, 1.2]
    return {
        "xlim": [-11.0, 11.0],
        "ylim": [-10.0, 10.0],
        "xlabel": "x / km",
        "ylabel": "y / km",
        "grid": "xy",
        "regions": [
            {"kind": "circle", "center": [0.0, 0.0], "r": 9.2,
             "face": "none", "edge": "slate", "alpha": 1.0, "lw": 1.1,
             "ls": "--", "label": ctx.L("target_boundary", "目标边界")},
        ],
        "lines": [
            {"x": route_x, "y": route_y, "color": "blue", "lw": 1.8,
             "marker": "o", "ms": 3.6, "label": ctx.L("route", "实际路径"),
             "arrow": True},
        ],
        "points": [
            {"x": route_x[0], "y": route_y[0], "marker": "*", "color": "blue",
             "size": 120, "text": ctx.L("start_point", "起点"), "dx": 0.3,
             "dy": 0.5, "text_color": "blue"},
            {"x": route_x[-2], "y": route_y[-2], "marker": "D", "color": "ink",
             "size": 34, "text": ctx.L("end_point", "终点"), "dx": 0.3,
             "dy": -0.5},
            {"x": 4.2, "y": -0.8, "marker": "x", "color": "red", "size": 42,
             "text": ctx.L("failed_point", "失败点"), "dx": 0.3, "dy": 0.3,
             "text_color": "red"},
        ],
        "texts": [
            {"x": -10.4, "y": 9.4,
             "text": ctx.L("route_note", "节点按访问顺序连接，箭头只标主方向"),
             "ha": "left", "va": "bottom", "fontsize": 7.6, "color": "muted"},
        ],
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
