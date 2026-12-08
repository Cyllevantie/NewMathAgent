# -*- coding: utf-8 -*-
"""圆柱径向传递双联图：圆柱几何与传递方向 + 径向环形微元。"""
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

INDEX = "D114"
NAME = "圆柱径向传递双联图"
STYLE = {"figsize": (8.2, 4.2), "axes_rect": [0.02, 0.04, 0.96, 0.88]}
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
    options = dict(data or {})
    options.update(kwargs)
    studio.cylinder_radial_pair(
        ax, ctx,
        radius=float(options.get("radius") or 2.0),
        length=float(options.get("length") or 25.0),
        labels=options.get("labels") or {},
        title=options.get("title"))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    return {"radius": 2.0, "length": 25.0, "labels": {}}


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
