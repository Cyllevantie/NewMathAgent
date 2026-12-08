# -*- coding: utf-8 -*-
"""截面场云图：由一条径向剖面生成圆截面的填色等值线。"""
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

INDEX = "D113"
NAME = "截面场云图"
STYLE = {"figsize": (5.4, 4.6), "axes_rect": [0.04, 0.06, 0.78, 0.84]}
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
    studio.polar_field_section(
        ax, options["r"], options["values"], ctx,
        quantity=str(options.get("quantity") or "moisture"),
        unit=str(options.get("unit") or ""),
        levels=int(options.get("levels") or 12),
        contours=bool(options.get("contours", True)),
        title=options.get("title"))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    r = np.linspace(0.0, 2.0, 81)
    values = 36.8 - 3.2 * (r / 2.0) ** 2
    return {
        "r": r.tolist(),
        "values": values.tolist(),
        "quantity": "temperature",
        "unit": "°C",
        "title": "1800 s 截面温度",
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
