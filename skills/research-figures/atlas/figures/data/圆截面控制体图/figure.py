# -*- coding: utf-8 -*-
"""圆截面控制体图：中心/内部/表面控制体与热湿边界箭头。"""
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

INDEX = "D130"
NAME = "圆截面控制体图"
STYLE = {"figsize": (4.8, 4.6), "axes_rect": [0.04, 0.04, 0.90, 0.90]}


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
    studio.radial_control_volumes(
        ax, ctx,
        radius=float(options.get("radius") or 2.0),
        n_rings=int(options.get("n_rings") or 10),
        labels=options.get("labels") or {},
        show_flux=bool(options.get("show_flux", True)),
        n_actual=options.get("n_actual"), n_display=options.get("n_display"),
        schematic=options.get("schematic", True),
        label_annotations=options.get("label_annotations"),
        title=options.get("title"))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    return {"radius": 2.0, "n_rings": 10, "labels": {}, "show_flux": True}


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
