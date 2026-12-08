# -*- coding: utf-8 -*-
"""直方图 + 密度曲线：频数直方图叠加 KDE 曲线。"""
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
from atlas_runtime.stat_common import kde_1d
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D54"
NAME = "直方图 + 密度曲线"
STYLE = {
    "figsize": (5.2, 4.2),
    "bar_color": "#9ecae1",
    "bar_edge": "#2b5d73",
    "line_color": "#225d78",
    "bins": 14,
    "line_width": 1.2,
    "grid": "#efefef",
}

def configure():
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": 0.75,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })

def draw(ax, values, *, xlabel=None, ylabel=None, title=None, bins=None):
    if xlabel is None:
        xlabel = ctx.L("value")
    if ylabel is None:
        ylabel = ctx.L("frequency")
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        raise ValueError("histogram needs at least two observations")
    counts, bins, _ = ax.hist(values, bins=int(bins or STYLE["bins"]),
                              color=STYLE["bar_color"], edgecolor=STYLE["bar_edge"],
                              linewidth=0.55, alpha=0.90)
    grid = np.linspace(float(values.min()) - 0.05 * float(np.ptp(values) or 1),
                       float(values.max()) + 0.05 * float(np.ptp(values) or 1), 240)
    density = kde_1d(values, grid)
    scaled = density * (max(counts) if density.max() > 0 else 1.0)
    ax.plot(grid, scaled, color=STYLE["line_color"], lw=STYLE["line_width"])
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color=STYLE["grid"], lw=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)

def demo_data():
    return np.random.default_rng(29).normal(0.0, 1.0, 240)

def main():
    configure()
    values = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.15, 0.15, 0.81, 0.78])
    draw(ax, values)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main()
