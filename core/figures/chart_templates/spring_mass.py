# -*- coding: utf-8 -*-
"""弹簧振子结构示意图：左墙经水平弹簧连接地面物块，虚线标出平衡位置并给出水平位移 x。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch, Rectangle

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["legend.frameon"] = False

INK = "#1F2937"
BLOCK_FILL = "#E8EEF7"
HATCH_COLOR = "#B6C2CF"
MOTION_COLOR = PALETTE[0]
AUX_COLOR = "#64748B"

OBJECT_LW = 1.4
SPRING_LW = 1.4
HATCH_LW = 0.8
DASH_LW = 0.9
DASH_PATTERN = (4.0, 2.6)
ARROW_LW = 1.2
ARROW_SCALE = 10.0

WALL = {
    "x": 0.55,
    "top": 5.0,
    "hatch_dx": 0.30,
    "hatch_dy": 0.30,
    "hatch_step": 0.27,
    "hatch_start": 0.36,
}
GROUND = {
    "y": 0.0,
    "x0": 0.0,
    "x1": 8.0,
    "hatch_dx": 0.30,
    "hatch_dy": 0.30,
    "hatch_step": 0.30,
    "hatch_start": 0.34,
}
BLOCK = {"left": 5.60, "right": 7.30, "bottom": 0.0, "height": 1.90}
SPRING = {"y": 1.05, "amplitude": 0.30, "coils": 8, "lead": 0.38}
EQUILIBRIUM = {"x": 4.35, "top": 3.30}
ARROW_Y = 1.55

XLIM = (-0.8, 8.8)
YLIM = (-1.17, 5.87)


def _hatch(ax, segments) -> None:
    ax.add_collection(
        LineCollection(
            segments,
            colors=HATCH_COLOR,
            linewidths=HATCH_LW,
            zorder=1,
        )
    )


def _draw_wall(ax) -> None:
    x, top = WALL["x"], WALL["top"]
    ax.plot(
        [x, x],
        [0.0, top],
        color=INK,
        lw=OBJECT_LW,
        solid_capstyle="butt",
        zorder=2,
    )
    ys = np.arange(WALL["hatch_start"], top - 0.10, WALL["hatch_step"])
    _hatch(
        ax,
        [((x, y), (x - WALL["hatch_dx"], y - WALL["hatch_dy"])) for y in ys],
    )


def _draw_ground(ax) -> None:
    y = GROUND["y"]
    ax.plot(
        [GROUND["x0"], GROUND["x1"]],
        [y, y],
        color=INK,
        lw=OBJECT_LW,
        solid_capstyle="butt",
        zorder=2,
    )
    xs = np.arange(GROUND["hatch_start"], GROUND["x1"], GROUND["hatch_step"])
    _hatch(
        ax,
        [((x, y), (x - GROUND["hatch_dx"], y - GROUND["hatch_dy"])) for x in xs],
    )


def _spring_points(wall_x: float, block_left: float):
    axis_y, amp = SPRING["y"], SPRING["amplitude"]
    xa = wall_x + SPRING["lead"]
    xb = block_left - SPRING["lead"]
    step = (xb - xa) / (2.0 * SPRING["coils"])
    xs = [wall_x, xa]
    ys = [axis_y, axis_y]
    for i in range(2 * SPRING["coils"]):
        xs.append(xa + (i + 0.5) * step)
        ys.append(axis_y + (amp if i % 2 == 0 else -amp))
    xs.extend([xb, block_left])
    ys.extend([axis_y, axis_y])
    return np.asarray(xs), np.asarray(ys)


def draw(ax, data):
    mass_label = data.get("mass_label", "m")
    spring_label = data.get("spring_label", "k")
    show_equilibrium = bool(data.get("show_equilibrium", True))

    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)

    _draw_wall(ax)
    _draw_ground(ax)

    if show_equilibrium:
        ax.plot(
            [EQUILIBRIUM["x"], EQUILIBRIUM["x"]],
            [GROUND["y"], EQUILIBRIUM["top"]],
            color=AUX_COLOR,
            lw=DASH_LW,
            dashes=DASH_PATTERN,
            zorder=1.5,
        )
        ax.text(
            EQUILIBRIUM["x"],
            EQUILIBRIUM["top"] + 0.10,
            "平衡位置",
            ha="center",
            va="bottom",
            fontsize=9.5,
            color=AUX_COLOR,
            zorder=6,
        )

    width = BLOCK["right"] - BLOCK["left"]
    ax.add_patch(
        Rectangle(
            (BLOCK["left"], BLOCK["bottom"]),
            width,
            BLOCK["height"],
            facecolor=BLOCK_FILL,
            edgecolor=INK,
            linewidth=OBJECT_LW,
            zorder=4,
        )
    )

    xs, ys = _spring_points(WALL["x"], BLOCK["left"])
    ax.plot(
        xs,
        ys,
        color=INK,
        lw=SPRING_LW,
        solid_capstyle="round",
        solid_joinstyle="miter",
        zorder=3,
    )

    if mass_label:
        ax.text(
            (BLOCK["left"] + BLOCK["right"]) / 2.0,
            BLOCK["bottom"] + BLOCK["height"] / 2.0,
            str(mass_label),
            ha="center",
            va="center",
            fontsize=11.0,
            color=INK,
            zorder=6,
        )

    if spring_label:
        spring_mid = (WALL["x"] + BLOCK["left"]) / 2.0
        ax.text(
            spring_mid,
            SPRING["y"] + SPRING["amplitude"] + 0.16,
            str(spring_label),
            ha="center",
            va="bottom",
            fontsize=11.0,
            color=INK,
            zorder=6,
        )

    ax.add_patch(
        FancyArrowPatch(
            (EQUILIBRIUM["x"], ARROW_Y),
            (BLOCK["left"], ARROW_Y),
            arrowstyle="-|>",
            mutation_scale=ARROW_SCALE,
            linewidth=ARROW_LW,
            color=MOTION_COLOR,
            shrinkA=0.0,
            shrinkB=0.0,
            zorder=5,
        )
    )
    ax.text(
        (EQUILIBRIUM["x"] + BLOCK["left"]) / 2.0,
        ARROW_Y + 0.08,
        "x",
        ha="center",
        va="bottom",
        fontsize=11.0,
        color=INK,
        zorder=6,
    )
    return ax


def demo_data():
    return {
        "mass_label": "m",
        "spring_label": "k",
        "show_equilibrium": True,
    }


def main():
    cid = "spring_mass"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig = plt.figure(figsize=(6.0, 4.4), facecolor="#FFFFFF")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_facecolor("#FFFFFF")
    draw(ax, demo_data())

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
