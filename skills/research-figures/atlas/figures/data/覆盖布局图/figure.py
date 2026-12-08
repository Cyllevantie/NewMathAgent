# -*- coding: utf-8 -*-
"""覆盖布局图：站点、覆盖圆、目标边界与近站凸包同屏。"""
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

DIRECTOR = SKILL.parent / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))
from geom_design import style_spec  # noqa: E402

ctx = studio.context(SKILL)

INDEX = "D116"
NAME = "覆盖布局图"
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
    design_scene = options.pop(
        "design_scene",
        {"label_layout": "auto", "design": {"axes": True}})
    studio.geom_panel(ax, style_spec(options, scene=design_scene), ctx)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    centers = [
        (-8.0, 0.0), (-4.0, 6.5), (4.0, 6.5), (8.0, 0.0),
        (4.0, -6.5), (-4.0, -6.5), (0.0, 0.0),
    ]
    coverage = []
    for index, (x, y) in enumerate(centers):
        coverage.append({
            "kind": "circle", "center": [x, y], "r": 4.6,
            "face": "blue", "alpha": 0.10, "lw": 0.8,
            "label": ctx.L("coverage_region", "覆盖圆") if index == 0 else None,
            "label_pos": [-12.0, 9.6] if index == 0 else None,
        })
    stations = []
    for index, (x, y) in enumerate(centers):
        stations.append({
            "x": x, "y": y, "marker": "o", "color": "blue", "size": 24,
            "label": ctx.L("station", "站点") if index == 0 else None,
            "text": "" if index == 0 else None,
        })
    return {
        "xlim": [-14.0, 14.0],
        "ylim": [-12.0, 12.0],
        "xlabel": "x / m",
        "ylabel": "y / m",
        "grid": "xy",
        "regions": [
            {"kind": "circle", "center": [0.0, 0.0], "r": 12.0,
             "face": "none", "edge": "slate", "alpha": 1.0, "lw": 1.2,
             "ls": "--", "label": ctx.L("target_region", "目标区域"),
             "label_pos": [-11.6, 5.6]},
            {"kind": "hull", "points": [[-4.0, 6.5], [4.0, 6.5],
                                        [8.0, 0.0], [4.0, -6.5],
                                        [-4.0, -6.5], [-8.0, 0.0]],
             "face": "teal", "edge": "teal", "alpha": 0.16, "lw": 0.9,
             "label": ctx.L("near_hull", "近站凸包"),
             "label_pos": [0.0, -9.2]},
            *coverage,
        ],
        "points": [
            *stations,
            {"x": 2.0, "y": 2.2, "marker": "*", "color": "red", "size": 110,
             "label": ctx.L("target_point", "目标"), "text": None},
        ],
        "texts": [
            {"x": 9.2, "y": -10.4, "text": ctx.L("layout_note",
                                                 "覆盖半径与目标边界同量纲"),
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
