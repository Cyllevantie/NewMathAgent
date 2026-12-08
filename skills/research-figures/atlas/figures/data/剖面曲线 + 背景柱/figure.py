# -*- coding: utf-8 -*-
"""剖面曲线 + 背景柱：有序剖面的折线叠在背景柱上，另有一条对照基线与一条阈值线。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with
the caller's positions, profile, baseline and background-bar heights.
"""
from __future__ import annotations

INDEX = "D62"
NAME = "剖面曲线 + 背景柱"

STYLE = {
    "figsize": (8.2, 5.3),
    "axes_rect": [0.085, 0.145, 0.885, 0.790],
    "bar_width": 0.52,
    "bar_color": "#E4ECFD",
    "bar_core_color": "#BFDBFE",
    "profile_color": "#1D4ED8",
    "baseline_color": "#6B7280",
    "threshold_color": "#E11D48",
    "grid_color": "#F2F5FA",
    "spine_color": "#D5DBE3",
    "ink_color": "#1C2436",
    "tick_color": "#4B5563",
    "profile_width": 1.35,
    "baseline_width": 1.05,
    "threshold_width": 1.7,
    "profile_marker": 2.7,
    "baseline_marker": 2.1,
    "xtick_step": 5,
}

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
import numpy as np

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)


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
        "axes.titlesize": typo["panel_title_pt"] + 2.5,
        "axes.linewidth": 0.8,
        "axes.unicode_minus": False,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def draw(ax, x, profile, baseline=None, bars=None, *, threshold=None,
         xlabel=None, ylabel=None, title=None, xtick_step=None,
         bar_step=1, color=None, colors=None, color_map=None):
    """Draw the profile panel on ``ax``.

    ``x`` and ``profile`` are required; ``baseline`` and ``bars`` are optional
    layers.  Dropping either layer keeps the same visual grammar — the
    template degrades instead of rejecting the data.
    """
    if xlabel is None:
        xlabel = ctx.L("metric_index")
    if ylabel is None:
        ylabel = ctx.L("score")
    cmap = dict(color_map or {})
    profile_color = studio._geom_color(
        ctx, color or cmap.get("profile"), STYLE["profile_color"])
    bar_color = studio._geom_color(
        ctx, (colors or [None])[0], cmap.get("bars") or STYLE["bar_color"])
    core_override = colors[1] if colors and len(colors) > 1 else None
    core_color = studio._geom_color(
        ctx, core_override, cmap.get("bars_core") or STYLE["bar_core_color"])
    baseline_color = studio._geom_color(
        ctx, cmap.get("baseline"), STYLE["baseline_color"])
    x = np.asarray(x, float)
    profile = np.asarray(profile, float)
    baseline = None if baseline is None else np.asarray(baseline, float)
    # Bars encode the magnitude of the change; whether the profile rose or
    # fell is already visible from the profile/baseline pair.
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

    # 背景柱分两段：整柱浅色，低于对照基线的部分压深一档；柱高与基线位置同屏可读。
    if bars is not None:
        # A dense radial profile (80+ nodes) turns every bar into a picket;
        # plot every Nth bar while keeping the lines at full resolution.
        stride = max(1, int(bar_step or 1))
        bx, bb = x[::stride], bars[::stride]
        ax.bar(bx, bb, width=width * stride, color=bar_color,
               edgecolor="none", linewidth=0, zorder=1)
        if baseline is not None:
            core = np.minimum(bb, np.clip(baseline[::stride], 0.0, None))
            ax.bar(bx, core, width=width * stride, color=core_color,
                   edgecolor="none", linewidth=0, zorder=1.1)

    # 只画横向网格：纵向网格会和柱间空隙混成一片。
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
        ax.plot(x, baseline, color=baseline_color,
                linewidth=STYLE["baseline_width"], linestyle=(0, (3.0, 1.7)),
                marker="o", markersize=STYLE["baseline_marker"],
                markeredgewidth=0, zorder=3)
    ax.plot(x, profile, color=profile_color,
            linewidth=STYLE["profile_width"], linestyle="-",
            marker="o", markersize=STYLE["profile_marker"],
            markeredgewidth=0, zorder=4)

    # 阈值线盖在柱与折线之上：红色跨过全部图元，位置不被遮。
    if threshold is not None:
        ax.axvline(float(threshold), color=STYLE["threshold_color"],
                   linewidth=STYLE["threshold_width"], zorder=5)

    # 刻度从首位置起每 N 个一标，末位置补一标：50 个位置不挤成一片。
    step = max(1, int(xtick_step or STYLE["xtick_step"]))
    ticks = list(x[::step])
    if x[-1] - ticks[-1] >= 0.6 * step * spacing:
        ticks.append(x[-1])
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(FormatStrFormatter("%g"))

    ax.set_xlabel(xlabel, color=STYLE["ink_color"], labelpad=5)
    ax.set_ylabel(ylabel, color=STYLE["ink_color"], labelpad=6)
    ax.tick_params(axis="both", length=2.6, width=0.6,
                   color=STYLE["spine_color"], labelcolor=STYLE["tick_color"],
                   pad=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["spine_color"])
        ax.spines[side].set_linewidth(0.8)
    if title:
        ax.set_title(title, loc="left", fontweight="bold",
                     color=STYLE["ink_color"], pad=10)
    return ax


def demo_data():
    x = np.arange(1.0, 51.0)
    rng = np.random.default_rng(75)
    bars = (4.65 + 0.65 * np.sin(x / 2.35) + 0.48 * np.sin(x / 0.95 + 0.6)
            - 2.45 * np.exp(-((x - 39.0) / 4.4) ** 2)
            + rng.normal(0.0, 0.26, x.size))
    bars = np.clip(bars, 1.2, 5.95)
    profile = (2.50 + 1.20 * np.sin(x / 1.60) + 0.70 * np.sin(x / 0.74 + 1.0)
               + rng.normal(0.0, 0.32, x.size))
    profile = np.clip(profile, 0.15, 4.90)
    baseline = (2.50 + 1.05 * np.sin(x / 1.50 + 0.4) + 0.62 * np.sin(x / 0.68 + 2.2)
                + rng.normal(0.0, 0.28, x.size))
    baseline = np.clip(baseline, 0.10, 4.80)
    return {"x": x, "profile": profile, "baseline": baseline,
            "bars": bars, "threshold": 32.0}


def main():
    configure()
    data = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, **data, xlabel="指标序号（1-50）", ylabel="评分")
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
