# -*- coding: utf-8 -*-
"""均值点图：有序位置的均值点与上下须线，可附一条参考线和少量文字注记。"""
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

ctx = studio.context(SKILL)

INDEX = "D70"
NAME = "均值点图"
STYLE = {
    "figsize": (7.6, 3.8),
    "dot_color": "#2456C4",
    "dot_size": 5.0,
    "error_color": "#B9C6DA",
    "error_width": 0.75,
    "reference_color": "#C25E1E",
    "annotation_color": "#C25E1E",
    "note_color": "#8A8A8A",
    "grid_color": "#ECECEC",
    "spine_color": "#333333",
    "spine_width": 0.8,
}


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
        "axes.linewidth": STYLE["spine_width"],
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def draw(ax, positions, mean, lower, upper, *, reference=None,
         annotation=None, note=None, xlabel=None, ylabel=None):
    if xlabel is None:
        xlabel = ctx.L("ordered_position")
    if ylabel is None:
        ylabel = ctx.L("mean")
    positions = np.asarray(positions, float).ravel()
    mean = np.asarray(mean, float).ravel()
    lower = np.asarray(lower, float).ravel()
    upper = np.asarray(upper, float).ravel()
    if not (positions.size == mean.size == lower.size == upper.size):
        raise ValueError("positions, mean, lower and upper must share a length")
    if positions.size < 2:
        raise ValueError("at least two ordered positions are needed")
    if np.any(lower > mean) or np.any(upper < mean):
        raise ValueError("lower <= mean <= upper must hold at every position")
    order = np.argsort(positions)
    positions, mean = positions[order], mean[order]
    lower, upper = lower[order], upper[order]

    yerr = np.vstack([mean - lower, upper - mean])
    ax.errorbar(positions, mean, yerr=yerr, fmt="o", linestyle="none",
                markersize=STYLE["dot_size"], color=STYLE["dot_color"],
                ecolor=STYLE["error_color"], elinewidth=STYLE["error_width"],
                capsize=0, markeredgecolor="white", markeredgewidth=0.25,
                zorder=3)
    if reference is not None:
        ax.axhline(float(reference), color=STYLE["reference_color"],
                   linestyle=(0, (4.5, 2.5)), linewidth=1.1, zorder=2)

    ax.set_xlim(0.0, float(positions.max()) + 1.5)
    tick_step = 10 if positions.max() > 20 else 5
    ticks = [1] + list(range(tick_step, int(positions.max()) + 1, tick_step))
    if ticks[-1] != int(positions.max()):
        ticks.append(int(positions.max()))
    ax.set_xticks(ticks)
    ax.set_xlabel(xlabel, labelpad=7)
    ax.set_ylabel(ylabel, labelpad=6)

    if annotation:
        ax.text(0.004, 0.975, annotation, transform=ax.transAxes,
                color=STYLE["annotation_color"],
                fontsize=mpl.rcParams["xtick.labelsize"] * 0.9,
                ha="left", va="top")
    if note:
        ax.text(0.996, 0.975, note, transform=ax.transAxes,
                color=STYLE["note_color"],
                fontsize=mpl.rcParams["xtick.labelsize"] * 0.9,
                ha="right", va="top")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["spine_color"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])
    ax.tick_params(direction="out", length=3.0, width=0.8,
                   colors=STYLE["spine_color"], pad=3)
    ax.grid(axis="y", color=STYLE["grid_color"], linewidth=0.6)
    ax.set_axisbelow(True)
    return ax


def demo_data():
    rng = np.random.default_rng(76)
    positions = np.arange(1, 51, dtype=float)
    mean = (0.85 - 0.0117 * (positions - 1)
            + 0.020 * np.exp(-((positions - 28.0) / 9.0) ** 2)
            + 0.004 * np.sin(positions * 0.9))
    mean = np.clip(mean, 0.10, 0.95)
    half = (0.05 + 0.20 * np.exp(-((positions - 27.0) / 17.0) ** 2)
            + 0.015 * np.sin(positions * 1.7))
    half = np.clip(half + rng.normal(0.0, 0.004, positions.size), 0.04, 0.30)
    lower = np.clip(mean - half, 0.0, None)
    upper = np.clip(mean + half, None, 1.10)
    return {
        "positions": positions,
        "mean": mean,
        "lower": lower,
        "upper": upper,
        "reference": 0.6,
    }


def main():
    configure()
    data = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.105, 0.160, 0.87, 0.79])
    draw(ax, data["positions"], data["mean"], data["lower"], data["upper"],
         reference=data["reference"],
         annotation="虚线：均值 0.6；均值 ≥0.6 的有 23/50",
         note="须线为前三成员范围",
         xlabel="50 个候选变量（按均值降序）", ylabel="均值")
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
