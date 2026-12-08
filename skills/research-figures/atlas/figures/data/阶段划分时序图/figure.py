# -*- coding: utf-8 -*-
"""阶段划分时序图：一条时序曲线 + 阶段底色、顶部区间括号与转折线。"""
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

INDEX = "D112"
NAME = "阶段划分时序图"
STYLE = {"figsize": (8.0, 4.2), "axes_rect": [0.10, 0.16, 0.84, 0.76]}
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
    studio.phase_timeline(
        ax, options["x"], options["y"], options.get("phases") or [], ctx,
        xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
        reference=options.get("reference"),
        transition=options.get("transition"),
        title=options.get("title"))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    t = np.linspace(0.0, 4.0, 80)
    y = 50.0 - 22.0 * np.exp(-t / 0.7)
    return {
        "x": t.tolist(),
        "y": y.tolist(),
        "phases": [
            {"start": 0.0, "end": 2.0, "label": "预热平衡"},
            {"start": 2.0, "end": 4.0, "label": "恒温干燥"},
        ],
        "reference": {"value": 50.0, "label": "恒温参考值 50 °C"},
        "transition": {"x": 2.0, "label": "t = 2.00 h"},
        "xlabel": "时间 / h",
        "ylabel": "环境温度 / °C",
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
