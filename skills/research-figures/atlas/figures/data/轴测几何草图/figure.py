# -*- coding: utf-8 -*-
"""轴测几何草图：固定斜投影下的三维点/线/面示意，虚线可作遮挡边。"""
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

INDEX = "D129"
NAME = "轴测几何草图"
STYLE = {"figsize": (5.6, 4.4), "axes_rect": [0.05, 0.08, 0.86, 0.84]}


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
    studio.axonometric_panel(ax, options, ctx)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    return {
        "projection": [0.55, 0.30],
        "xlim": [-1.2, 4.8],
        "ylim": [-0.8, 4.2],
        "polygons": [
            {"points": [[0.0, 0.0, 0.0], [3.2, 0.0, 0.0],
                        [3.2, 2.4, 1.6], [0.0, 2.4, 1.6]],
             "face": "blue", "alpha": 0.18, "edge": "blue",
             "label": ctx.L("plane", "平面")},
            {"points": [[3.2, 0.0, 0.0], [3.2, 2.4, 0.0],
                        [3.2, 2.4, 1.6]],
             "face": "teal", "alpha": 0.16, "edge": "teal"},
        ],
        "lines": [
            {"points": [[0.0, 2.4, 1.6], [0.0, 0.0, 0.0],
                        [0.0, 2.4, 0.0]],
             "color": "slate", "ls": "--", "lw": 0.9,
             "label": ctx.L("hidden_edge", "遮挡边")},
            {"points": [[1.6, 1.2, 0.8], [1.6, 1.2, 3.2]],
             "color": "orange", "lw": 1.1, "arrow": True,
             "label": ctx.L("normal", "法向")},
        ],
        "points": [
            {"x": 0.0, "y": 0.0, "z": 0.0, "text": "A",
             "dx": -0.16, "dy": -0.12},
            {"x": 3.2, "y": 0.0, "z": 0.0, "text": "B",
             "dx": 0.12, "dy": -0.10},
            {"x": 0.0, "y": 2.4, "z": 1.6, "text": "C",
             "dx": -0.14, "dy": 0.10},
            {"x": 1.6, "y": 1.2, "z": 0.8, "marker": "*",
             "color": "red", "size": 90, "text": "G",
             "dx": 0.12, "dy": 0.12},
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
