# -*- coding: utf-8 -*-
"""几何构造图：三角形、辅助线、垂足、角度弧与尺寸标注的通用画布。"""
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

INDEX = "D119"
NAME = "几何构造图"
STYLE = {"figsize": (5.4, 4.8), "axes_rect": [0.09, 0.12, 0.84, 0.80]}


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
    design_scene = options.pop("design_scene", {"label_layout": "auto"})
    studio.geom_panel(ax, style_spec(options, scene=design_scene), ctx)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    a, b, c = (-4.0, 0.0), (4.0, 0.0), (0.2, 5.0)
    foot = (0.2, 0.0)
    return {
        "xlim": [-6.0, 6.0],
        "ylim": [-2.0, 7.0],
        "xlabel": "x / m",
        "ylabel": "y / m",
        "axis": False,
        "ticks": False,
        "regions": [
            {"kind": "circle", "center": [0.1, 1.05], "r": 4.16,
             "face": "none", "edge": "slate", "alpha": 1.0, "lw": 0.9,
             "ls": "--", "label": ctx.L("circumcircle", "外接圆"),
             "label_pos": [-2.2, 6.4]},
        ],
        "lines": [
            {"x": [a[0], b[0], c[0], a[0]],
             "y": [a[1], b[1], c[1], a[1]], "color": "blue", "lw": 1.8,
             "label": ctx.L("triangle", "三角形")},
            {"x": [c[0], foot[0]], "y": [c[1], foot[1]], "color": "orange",
             "lw": 1.0, "ls": "--", "label": ctx.L("altitude", "高")},
            {"x": [a[0], c[0]], "y": [a[1], c[1]], "color": "teal",
             "lw": 1.0, "ls": ":", "label": ctx.L("side_ac", "边 AC")},
        ],
        "points": [
            {"x": a[0], "y": a[1], "marker": "o", "color": "blue",
             "text": "A", "dx": -0.45, "dy": -0.35},
            {"x": b[0], "y": b[1], "marker": "o", "color": "blue",
             "text": "B", "dx": 0.3, "dy": -0.35},
            {"x": c[0], "y": c[1], "marker": "o", "color": "blue",
             "text": "C", "dx": 0.3, "dy": 0.3},
            {"x": foot[0], "y": foot[1], "marker": "s", "color": "orange",
             "size": 20, "text": "H", "dx": -0.18, "dy": 0.32,
             "ha": "right",
             "text_color": "orange"},
        ],
        "angles": [
            {"center": a, "r": 1.2, "a0": 0.0, "a1": 51.3,
             "text": "α", "color": "teal"},
            {"center": foot, "r": 0.7, "a0": 0.0, "a1": 90.0,
             "text": "90°", "color": "orange"},
        ],
        "dims": [
            {"p0": a, "p1": b, "text": ctx.L("base_length", "底边 c"),
             "offset": -22},
            {"p0": c, "p1": foot, "text": ctx.L("height_h", "高 h"),
             "offset": 8},
        ],
        "texts": [
            {"x": -5.6, "y": 6.4,
             "text": ctx.L("construction_note", "辅助线只保留证明所需的几条"),
             "ha": "left", "va": "top", "fontsize": 7.6, "color": "muted"},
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
