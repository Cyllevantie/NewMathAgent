# -*- coding: utf-8 -*-
"""弹簧振子：左墙经水平弹簧连接地面物块，虚线标平衡位置并给出水平位移 x。"""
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
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch, Rectangle

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D86"
NAME = "弹簧振子"
STYLE = {
    "figsize": (6.0, 4.4),
    "axes_rect": [0.02, 0.02, 0.96, 0.96],
    "xlim": (-0.8, 8.8),
    "ylim": (-1.17, 5.87),
    "ink": "#1F2937",
    "block_fill": "#E8EEF7",
    "hatch_color": "#B6C2CF",
    "motion_color": "#2F5F8F",
    "aux_color": "#64748B",
    "object_width": 1.4,
    "spring_width": 1.4,
    "hatch_width": 0.8,
    "dash_width": 0.9,
    "dash_pattern": (4.0, 2.6),
    "arrow_width": 1.2,
    "arrow_scale": 10.0,
    "wall": {
        "x": 0.55,
        "top": 5.0,
        "hatch_dx": 0.30,
        "hatch_dy": 0.30,
        "hatch_step": 0.27,
        "hatch_start": 0.36,
    },
    "ground": {
        "y": 0.0,
        "x0": 0.0,
        "x1": 8.0,
        "hatch_dx": 0.30,
        "hatch_dy": 0.30,
        "hatch_step": 0.30,
        "hatch_start": 0.34,
    },
    "block": {"left": 5.60, "right": 7.30, "bottom": 0.0, "height": 1.90},
    "spring": {"y": 1.05, "amplitude": 0.30, "coils": 8, "lead": 0.38},
    "equilibrium": {"x": 4.35, "top": 3.30},
    "arrow_y": 1.55,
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
        "axes.unicode_minus": False,
        "legend.frameon": False,
    })


def _hatch(ax, segments) -> None:
    ax.add_collection(LineCollection(
        segments,
        colors=STYLE["hatch_color"],
        linewidths=STYLE["hatch_width"],
        zorder=1,
    ))


def _draw_wall(ax) -> None:
    wall = STYLE["wall"]
    x, top = wall["x"], wall["top"]
    ax.plot([x, x], [0.0, top], color=STYLE["ink"],
            lw=STYLE["object_width"], solid_capstyle="butt", zorder=2)
    ys = np.arange(wall["hatch_start"], top - 0.10, wall["hatch_step"])
    _hatch(ax, [((x, y), (x - wall["hatch_dx"], y - wall["hatch_dy"])) for y in ys])


def _draw_ground(ax) -> None:
    ground = STYLE["ground"]
    y = ground["y"]
    ax.plot([ground["x0"], ground["x1"]], [y, y], color=STYLE["ink"],
            lw=STYLE["object_width"], solid_capstyle="butt", zorder=2)
    xs = np.arange(ground["hatch_start"], ground["x1"], ground["hatch_step"])
    _hatch(ax, [((x, y), (x - ground["hatch_dx"], y - ground["hatch_dy"])) for x in xs])


def _spring_points(wall_x: float, block_left: float):
    sp = STYLE["spring"]
    axis_y, amp = sp["y"], sp["amplitude"]
    xa = wall_x + sp["lead"]
    xb = block_left - sp["lead"]
    step = (xb - xa) / (2.0 * sp["coils"])
    xs = [wall_x, xa]
    ys = [axis_y, axis_y]
    for i in range(2 * sp["coils"]):
        xs.append(xa + (i + 0.5) * step)
        ys.append(axis_y + (amp if i % 2 == 0 else -amp))
    xs.extend([xb, block_left])
    ys.extend([axis_y, axis_y])
    return np.asarray(xs), np.asarray(ys)


def draw(ax, data):
    mass_label = data.get("mass_label", "m")
    spring_label = data.get("spring_label", "k")
    show_equilibrium = bool(data.get("show_equilibrium", True))
    typo = studio._typo(ctx)

    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_xlim(*STYLE["xlim"])
    ax.set_ylim(*STYLE["ylim"])

    _draw_wall(ax)
    _draw_ground(ax)

    eq = STYLE["equilibrium"]
    if show_equilibrium:
        ax.plot([eq["x"], eq["x"]], [STYLE["ground"]["y"], eq["top"]],
                color=STYLE["aux_color"], lw=STYLE["dash_width"],
                dashes=STYLE["dash_pattern"], zorder=1.5)
        ax.text(eq["x"], eq["top"] + 0.10, ctx.L("equilibrium"), ha="center", va="bottom",
                fontsize=typo["tick_pt"], color=STYLE["aux_color"], zorder=6)

    block = STYLE["block"]
    width = block["right"] - block["left"]
    ax.add_patch(Rectangle(
        (block["left"], block["bottom"]), width, block["height"],
        facecolor=STYLE["block_fill"], edgecolor=STYLE["ink"],
        linewidth=STYLE["object_width"], zorder=4,
    ))

    xs, ys = _spring_points(STYLE["wall"]["x"], block["left"])
    ax.plot(xs, ys, color=STYLE["ink"], lw=STYLE["spring_width"],
            solid_capstyle="round", solid_joinstyle="miter", zorder=3)

    if mass_label:
        ax.text((block["left"] + block["right"]) / 2.0,
                block["bottom"] + block["height"] / 2.0, str(mass_label),
                ha="center", va="center", fontsize=typo["body_pt"],
                color=STYLE["ink"], zorder=6)

    if spring_label:
        spring_mid = (STYLE["wall"]["x"] + block["left"]) / 2.0
        ax.text(spring_mid, STYLE["spring"]["y"] + STYLE["spring"]["amplitude"] + 0.16,
                str(spring_label), ha="center", va="bottom",
                fontsize=typo["body_pt"], color=STYLE["ink"], zorder=6)

    arrow_y = STYLE["arrow_y"]
    ax.add_patch(FancyArrowPatch(
        (eq["x"], arrow_y), (block["left"], arrow_y),
        arrowstyle="-|>", mutation_scale=STYLE["arrow_scale"],
        linewidth=STYLE["arrow_width"], color=STYLE["motion_color"],
        shrinkA=0.0, shrinkB=0.0, zorder=5,
    ))
    ax.text((eq["x"] + block["left"]) / 2.0, arrow_y + 0.08, "x",
            ha="center", va="bottom", fontsize=typo["body_pt"],
            color=STYLE["ink"], zorder=6)
    return ax


def demo_data():
    return {
        "mass_label": "m",
        "spring_label": "k",
        "show_equilibrium": True,
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
