# -*- coding: utf-8 -*-
"""剖面曲线 + 背景柱：有序剖面的折线叠在背景柱上，另有一条对照基线与一条阈值线。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FormatStrFormatter

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["legend.frameon"] = False
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"

STYLE = {
    "figsize": (8.2, 5.3),
    "axes_rect": [0.085, 0.145, 0.885, 0.790],
    "bar_width": 0.52,
    "grid_color": "#F2F5FA",
    "spine_color": "#334155",
    "ink_color": "#1C2436",
    "tick_color": "#4B5563",
    "profile_width": 1.35,
    "baseline_width": 1.05,
    "threshold_width": 1.7,
    "profile_marker": 2.7,
    "baseline_marker": 2.1,
    "xtick_step": 5,
}


def demo_data():
    x = np.arange(1.0, 51.0)
    rng = np.random.default_rng(42)
    bars = (
        4.65
        + 0.65 * np.sin(x / 2.35)
        + 0.48 * np.sin(x / 0.95 + 0.6)
        - 2.45 * np.exp(-((x - 39.0) / 4.4) ** 2)
        + rng.normal(0.0, 0.26, x.size)
    )
    bars = np.clip(bars, 1.2, 5.95)
    profile = (
        2.50
        + 1.20 * np.sin(x / 1.60)
        + 0.70 * np.sin(x / 0.74 + 1.0)
        + rng.normal(0.0, 0.32, x.size)
    )
    profile = np.clip(profile, 0.15, 4.90)
    baseline = (
        2.50
        + 1.05 * np.sin(x / 1.50 + 0.4)
        + 0.62 * np.sin(x / 0.68 + 2.2)
        + rng.normal(0.0, 0.28, x.size)
    )
    baseline = np.clip(baseline, 0.10, 4.80)
    return {
        "x": x,
        "profile": profile,
        "baseline": baseline,
        "bars": bars,
        "threshold": 32.0,
    }


def draw(
    ax,
    x,
    profile,
    baseline=None,
    bars=None,
    *,
    threshold=None,
    xlabel=None,
    ylabel=None,
    xtick_step=None,
    bar_step=1,
):
    profile_color = PALETTE[0]
    bar_color = PALETTE[1]
    core_color = PALETTE[2]
    baseline_color = PALETTE[3]
    threshold_color = PALETTE[4]

    x = np.asarray(x, float)
    profile = np.asarray(profile, float)
    baseline = None if baseline is None else np.asarray(baseline, float)
    bars = None if bars is None else np.abs(np.asarray(bars, float))

    series = [x, profile]
    if baseline is not None:
        series.append(baseline)
    if bars is not None:
        series.append(bars)
    if any(a.ndim != 1 for a in series) or len({a.size for a in series}) != 1:
        raise ValueError("x/profile/baseline/bars must be 1-D arrays of equal length")
    if x.size < 3:
        raise ValueError("need at least three x positions")
    if not all(np.all(np.isfinite(a)) for a in series):
        raise ValueError("x/profile/baseline/bars must be finite")

    spacing = float(np.median(np.diff(x)))
    half = 0.5 * spacing
    width = STYLE["bar_width"] * spacing

    if bars is not None:
        stride = max(1, int(bar_step or 1))
        bx, bb = x[::stride], bars[::stride]
        ax.bar(
            bx,
            bb,
            width=width * stride,
            color=bar_color,
            edgecolor="none",
            linewidth=0,
            zorder=1,
            label="背景强度",
        )
        if baseline is not None:
            core = np.minimum(bb, np.clip(baseline[::stride], 0.0, None))
            ax.bar(
                bx,
                core,
                width=width * stride,
                color=core_color,
                edgecolor="none",
                linewidth=0,
                zorder=1.1,
                label="基线以下部分",
            )

    peak = max(float(np.max(a)) for a in series)
    top = max(1.0, float(np.ceil(peak * 2.0 - 1e-9) / 2.0))
    step = 1.0 if top <= 8.0 else float(np.ceil(top / 8.0))
    yticks = np.arange(0.0, top + 1e-9, step)
    ax.set_ylim(0.0, top)
    ax.set_yticks(yticks)
    ax.set_xlim(x[0] - half, x[-1] + half)
    ax.grid(axis="y", color=STYLE["grid_color"], linewidth=0.55, zorder=1.5)
    ax.set_axisbelow("line")

    if baseline is not None:
        ax.plot(
            x,
            baseline,
            color=baseline_color,
            linewidth=STYLE["baseline_width"],
            linestyle=(0, (3.0, 1.7)),
            marker="o",
            markersize=STYLE["baseline_marker"],
            markeredgewidth=0,
            zorder=3,
            label="对照基线",
        )
    ax.plot(
        x,
        profile,
        color=profile_color,
        linewidth=STYLE["profile_width"],
        linestyle="-",
        marker="o",
        markersize=STYLE["profile_marker"],
        markeredgewidth=0,
        zorder=4,
        label="剖面曲线",
    )

    if threshold is not None:
        ax.axvline(
            float(threshold),
            color=threshold_color,
            linewidth=STYLE["threshold_width"],
            zorder=5,
            label="阈值位置",
        )

    step = max(1, int(xtick_step or STYLE["xtick_step"]))
    ticks = list(x[::step])
    if x[-1] - ticks[-1] >= 0.6 * step * spacing:
        ticks.append(x[-1])
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(FormatStrFormatter("%g"))

    ax.set_xlabel(xlabel or "指标序号", color=STYLE["ink_color"], labelpad=5)
    ax.set_ylabel(ylabel or "评分", color=STYLE["ink_color"], labelpad=6)
    ax.tick_params(
        axis="both",
        length=2.6,
        width=0.6,
        color=STYLE["spine_color"],
        labelcolor=STYLE["tick_color"],
        pad=3,
    )
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["spine_color"])
        ax.spines[side].set_linewidth(0.8)

    ax.legend(loc="upper left", ncol=2, handlelength=1.8, columnspacing=1.2)
    return ax


def main():
    data = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    ax = fig.add_axes(STYLE["axes_rect"], facecolor="#FFFFFF")
    draw(ax, **data, xlabel="指标序号（1-50）", ylabel="评分")

    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else "profile_with_bars.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
