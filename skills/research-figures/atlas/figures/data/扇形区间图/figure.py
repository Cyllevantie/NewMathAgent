# -*- coding: utf-8 -*-
"""扇形区间图：目标扇区、保证区域与环带候选区，带方位角与距离标注。"""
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

INDEX = "D117"
NAME = "扇形区间图"
STYLE = {"figsize": (5.8, 4.6), "axes_rect": [0.09, 0.12, 0.86, 0.80]}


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
        {"label_layout": "auto",
         "design": {"axes": True, "alpha": {"base": 0.14}}})
    studio.geom_panel(ax, style_spec(options, scene=design_scene), ctx)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    return {
        "xlim": [-2.0, 14.0],
        "ylim": [-8.0, 8.0],
        "xlabel": "x / m",
        "ylabel": "y / m",
        "grid": "xy",
        "regions": [
            {"kind": "sector", "center": [0.0, 0.0], "r": 12.0,
             "theta1": -18.0, "theta2": 18.0, "face": "orange",
             "alpha": 0.16, "label": ctx.L("target_sector", "目标扇区"),
             "label_pos": [9.4, 1.7]},
            {"kind": "sector", "center": [0.0, 0.0], "r": 10.0,
             "theta1": -30.0, "theta2": 30.0, "face": "blue",
             "alpha": 0.12, "edge": "blue", "lw": 1.1,
             "label": ctx.L("guaranteed_region", "保证接收区域"),
             "label_pos": [4.2, 4.6]},
            {"kind": "annulus", "center": [0.0, 0.0],
             "r_inner": 5.6, "r_outer": 8.8,
             "theta1": -24.0, "theta2": 24.0, "face": "teal",
             "alpha": 0.34, "edge": "teal", "lw": 1.0,
             "label": ctx.L("candidate_region", "候选区域"),
             "label_pos": [3.2, -3.9]},
        ],
        "rays": [
            {"origin": [0.0, 0.0], "angle": 18.0, "length": 12.4,
             "color": "orange", "ls": "--", "lw": 0.9},
            {"origin": [0.0, 0.0], "angle": -18.0, "length": 12.4,
             "color": "orange", "ls": "--", "lw": 0.9},
            {"origin": [0.0, 0.0], "angle": 0.0, "length": 13.0,
             "color": "slate", "ls": ":", "lw": 1.0, "arrow": True},
        ],
        "angles": [
            {"center": [0.0, 0.0], "r": 2.2, "a0": -18.0, "a1": 0.0,
             "text": "18°", "color": "orange"},
            {"center": [0.0, 0.0], "r": 2.8, "a0": 0.0, "a1": 18.0,
             "text": "18°", "color": "orange"},
        ],
        "lines": [
            {"x": [8.8, 9.8], "y": [0.0, 0.0], "color": "slate",
             "lw": 0.8, "ls": "--"},
        ],
        "points": [
            {"x": 0.0, "y": 0.0, "marker": "o", "color": "red", "size": 44,
             "text": "S1", "dx": 0.25, "dy": 0.35},
            {"x": 9.8, "y": 0.0, "marker": "*", "color": "orange", "size": 96,
             "text": "G", "dx": 0.35, "dy": 0.35},
        ],
        "texts": [
            {"x": 7.0, "y": 0.7, "text": ctx.L("first_direction", "首次示向"),
             "ha": "left", "va": "center", "fontsize": 8.0, "color": "slate"},
            {"x": 8.8, "y": -6.8,
             "text": ctx.L("range_note", "径向范围 998–1000 m（示意）"),
             "ha": "left", "va": "center", "fontsize": 7.8, "color": "muted"},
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
