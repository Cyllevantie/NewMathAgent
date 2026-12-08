# -*- coding: utf-8 -*-
"""双轴折线图：同一有序 x 上两组不同量纲折线，共用左右 y 轴。"""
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
from styles.typography import TYPOGRAPHY

INDEX = "D111"
NAME = "双轴折线图"
STYLE = {"figsize": (7.4, 4.4), "axes_rect": [0.10, 0.15, 0.80, 0.80]}
ctx = studio.context(SKILL)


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
    })


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    studio.dual_axis_line(
        ax, options["x"], options["left"], options["right"], ctx,
        xlabel=options.get("xlabel"),
        ylabel_left=options.get("ylabel_left"),
        ylabel_right=options.get("ylabel_right"),
        spans=options.get("spans"),
        reference=options.get("reference"),
        markers=bool(options.get("markers", True)),
        legend=bool(options.get("legend", True)),
        left_step=bool(options.get("left_step", False)),
        right_step=bool(options.get("right_step", False)),
        left_fill=bool(options.get("left_fill", False)),
        right_fill=bool(options.get("right_fill", False)),
        fill_alpha=float(options.get("fill_alpha", 0.18)),
        fill_base=float(options.get("fill_base", 0.0)),
        ls_left=str(options.get("ls_left", "-")),
        ls_right=str(options.get("ls_right", "--")),
        date_axis=bool(options.get("date_axis", False)),
        date_format=str(options.get("date_format", "%m-%d")),
        date_fmt=options.get("date_fmt"),
        date_rotate=float(options.get("date_rotate", 0.0)))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "comparison"}


def demo_data() -> dict:
    return {
        "x": [0.25, 0.50, 1.00, 2.00],
        "left": {"最大水分差": [0.00002, 0.00005, 0.00009, 0.00018]},
        "right": {"最大温度差": [0.0004, 0.0008, 0.0014, 0.0026]},
        "xlabel": "时间步长 / s",
        "ylabel_left": "最大水分差 / (kg/kg)",
        "ylabel_right": "最大温度差 / °C",
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=200,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
