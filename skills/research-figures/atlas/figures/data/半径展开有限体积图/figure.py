# -*- coding: utf-8 -*-
"""半径展开有限体积图：径向网格展开成条带，标节点、界面与环境边界。"""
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

INDEX = "D131"
NAME = "半径展开有限体积图"
STYLE = {"figsize": (6.4, 3.2), "axes_rect": [0.04, 0.08, 0.92, 0.82]}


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
    studio.radial_fv_strip(
        ax, ctx,
        radius=float(options.get("radius") or 2.0),
        n_cells=int(options.get("n_cells") or 20),
        labels=options.get("labels") or {},
        show_env=bool(options.get("show_env", True)),
        n_actual=options.get("n_actual"), n_display=options.get("n_display"),
        schematic=options.get("schematic", True),
        label_annotations=options.get("label_annotations"),
        title=options.get("title"))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    return {"radius": 2.0, "n_cells": 20, "labels": {}, "show_env": True}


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
