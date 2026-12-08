# -*- coding: utf-8 -*-
"""径向离散双联图：圆截面控制体 + 半径展开有限体积网格。"""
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
from styles.typography import TYPOGRAPHY

INDEX = "D110"
NAME = "径向离散双联图"
STYLE = {
    "figsize": (8.2, 4.2),
    "axes_rect": [0.02, 0.04, 0.96, 0.86],
}
ctx = studio.context(SKILL)


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.unicode_minus": False,
    })


def draw(ax, data, **kwargs):
    """Draw the control-volume circle and the unwrapped FV grid side by side."""
    options = dict(data or {})
    options.update(kwargs)
    studio.radial_fv_pair(
        ax, ctx,
        radius=float(options.get("radius") or 2.0),
        n_rings=int(options.get("n_rings") or 10),
        n_cells=int(options.get("n_cells") or 20),
        labels=options.get("labels") or {},
        n_actual=options.get("n_actual"), n_display=options.get("n_display"),
        schematic=options.get("schematic", True),
        label_annotations=options.get("label_annotations"),
        title=options.get("title"))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    return {"radius": 2.0, "n_rings": 10, "n_cells": 20, "labels": {}}


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=200,
                facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
