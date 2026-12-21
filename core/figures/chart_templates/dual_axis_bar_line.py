# -*- coding: utf-8 -*-
"""双轴柱线组合图：柱序列读左轴，折线序列读右轴，同一月份并列呈现两种量纲。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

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
plt.rcParams["xtick.labelsize"] = 9.5
plt.rcParams["ytick.labelsize"] = 9.5
plt.rcParams["legend.fontsize"] = 9.5
plt.rcParams["legend.frameon"] = False
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"

STYLE = {
    "figsize": (7.9, 5.25),
    "bar_width": 0.28,
    "bar_gap": 0.04,
    "bar_edge_color": "#FFFFFF",
    "bar_edge_width": 0.4,
    "line_width": 1.35,
    "marker_size": 4.8,
    "markers": ["o", "s", "^", "D"],
    "grid_color": "#E8EDF2",
    "spine_color": "#334155",
    "ink_color": "#1C2436",
    "tick_color": "#4B5563",
    "spine_width": 0.8,
}


def _as_series(values, n, kind):
    arr = np.asarray(values, float).ravel()
    if arr.size != n:
        raise ValueError(f"{kind} series length {arr.size} does not match x length {n}")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{kind} series must contain finite values")
    return arr


def _limits(values, include_zero=True):
    if include_zero:
        lo = min(0.0, float(np.min(values)))
        hi = max(0.0, float(np.max(values)))
    else:
        lo = float(np.min(values))
        hi = float(np.max(values))
    span = hi - lo
    pad = 0.12 * span if span > 0 else 1.0
    return lo - pad, hi + pad


def draw(
    ax,
    x,
    bars,
    lines,
    *,
    xlabel=None,
    ylabel_left=None,
    ylabel_right=None,
    legend=True,
    bar_axis="left",
    stacked=False,
    allow_negative=False,
    line_step=False,
    hlines=None,
    bar_value_labels=False,
    line_value_labels=False,
    bar_colors=None,
    line_colors=None,
    bar_width=None,
    bar_gap=None,
):
    """Draw bars and lines on two y axes."""
    if xlabel is None:
        xlabel = "月份"
    if ylabel_left is None:
        ylabel_left = "数值"
    if ylabel_right is None:
        ylabel_right = "比率"

    labels = list(x)
    n = len(labels)
    if n < 2:
        raise ValueError("need at least two x categories")
    if not bars or not lines:
        raise ValueError("bars and lines must each contain at least one series")

    bar_series = [(name, _as_series(vals, n, "bar")) for name, vals in bars.items()]
    line_series = [(name, _as_series(vals, n, "line")) for name, vals in lines.items()]
    if not allow_negative:
        for name, vals in bar_series:
            if np.any(vals < 0.0):
                raise ValueError(f"bar series {name!r} must be non-negative")

    pos = np.arange(n, dtype=float)
    ax2 = ax.twinx()
    if str(bar_axis).lower() == "right":
        bar_ax, line_ax = ax2, ax
    else:
        bar_ax, line_ax = ax, ax2

    bcol = list(bar_colors) if bar_colors else [PALETTE[i % len(PALETTE)] for i in range(len(bar_series))]
    lcol = list(line_colors) if line_colors else [
        PALETTE[(len(bar_series) + i) % len(PALETTE)] for i in range(len(line_series))
    ]
    width = float(bar_width if bar_width is not None else STYLE["bar_width"])
    gap = float(bar_gap if bar_gap is not None else STYLE["bar_gap"])

    bar_handles = []
    if stacked:
        bottom = np.zeros(n)
        for i, (name, vals) in enumerate(bar_series):
            color = bcol[i % len(bcol)]
            bar_ax.bar(
                pos,
                vals,
                bottom=bottom,
                width=width,
                color=color,
                edgecolor=STYLE["bar_edge_color"],
                linewidth=STYLE["bar_edge_width"],
                label=name,
                zorder=2.0 + 0.05 * i,
            )
            if bar_value_labels:
                for j, value in enumerate(vals):
                    if abs(float(value)) > 0:
                        bar_ax.text(
                            pos[j],
                            bottom[j] + value / 2.0,
                            f"{value:g}",
                            ha="center",
                            va="center",
                            fontsize=8.5,
                            color="white",
                            zorder=5,
                        )
            bottom += vals
            bar_handles.append(Patch(facecolor=color, edgecolor="none", label=name))
        bar_extent = bottom
    else:
        count = len(bar_series)
        step = width + gap
        offsets = (np.arange(count) - 0.5 * (count - 1)) * step
        for i, (name, vals) in enumerate(bar_series):
            color = bcol[i % len(bcol)]
            bar_ax.bar(
                pos + offsets[i],
                vals,
                width=width,
                color=color,
                edgecolor=STYLE["bar_edge_color"],
                linewidth=STYLE["bar_edge_width"],
                label=name,
                zorder=2.0 + 0.05 * i,
            )
            if bar_value_labels:
                for j, value in enumerate(vals):
                    va = "bottom" if value >= 0 else "top"
                    dy = 2 if value >= 0 else -2
                    bar_ax.annotate(
                        f"{value:g}",
                        xy=(pos[j] + offsets[i], value),
                        xytext=(0, dy),
                        textcoords="offset points",
                        ha="center",
                        va=va,
                        clip_on=False,
                        fontsize=8.5,
                    )
            bar_handles.append(Patch(facecolor=color, edgecolor="none", label=name))
        bar_extent = np.concatenate([np.ravel(v[1]) for v in bar_series])

    line_handles = []
    for j, (name, vals) in enumerate(line_series):
        color = lcol[j % len(lcol)]
        marker = STYLE["markers"][j % len(STYLE["markers"])]
        line_ax.plot(
            pos,
            vals,
            color=color,
            linewidth=STYLE["line_width"],
            drawstyle="steps-post" if line_step else "default",
            marker=marker,
            markersize=STYLE["marker_size"],
            markerfacecolor=color,
            markeredgecolor="white",
            markeredgewidth=0.4,
            label=name,
            zorder=3.0 + 0.1 * j,
        )
        if line_value_labels:
            for jj, value in enumerate(vals):
                line_ax.annotate(
                    f"{value:g}",
                    xy=(pos[jj], value),
                    xytext=(0, 5),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    clip_on=False,
                    fontsize=8.5,
                )
        line_handles.append(
            Line2D(
                [],
                [],
                color=color,
                linewidth=STYLE["line_width"],
                marker=marker,
                markersize=STYLE["marker_size"],
                markeredgecolor="white",
                markeredgewidth=0.4,
                label=name,
            )
        )

    bar_lo, bar_hi = _limits(bar_extent, include_zero=True)
    line_values = np.concatenate([np.ravel(v[1]) for v in line_series])
    line_lo, line_hi = _limits(line_values, include_zero=False)

    if bar_ax is ax:
        ax.set_ylim(bar_lo, bar_hi)
        ax2.set_ylim(line_lo, line_hi)
    else:
        ax.set_ylim(line_lo, line_hi)
        ax2.set_ylim(bar_lo, bar_hi)

    ax.set_ylabel(ylabel_left, color=STYLE["ink_color"], labelpad=6)
    ax2.set_ylabel(ylabel_right, color=STYLE["ink_color"], labelpad=8)

    ax.set_xlim(-0.62, n - 0.38)
    ax.set_xticks(pos, labels)
    ax.set_xlabel(xlabel, color=STYLE["ink_color"], labelpad=6)
    ax.grid(axis="y", color=STYLE["grid_color"], linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)

    if isinstance(hlines, dict):
        hlines = [{"y": value, "label": name} for name, value in hlines.items()]
    for item in hlines or []:
        if isinstance(item, dict):
            value = item.get("y", item.get("value"))
            label = item.get("label")
            color = item.get("color", lcol[0])
        else:
            value, label, color = item, None, lcol[0]
        if value is None:
            continue
        line_ax.axhline(float(value), color=color, lw=0.8, ls="--", zorder=1, label=label)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["spine_color"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])
    for side in ("top", "left", "bottom"):
        ax2.spines[side].set_visible(False)
    ax2.spines["right"].set_color(STYLE["spine_color"])
    ax2.spines["right"].set_linewidth(STYLE["spine_width"])

    ax.tick_params(
        axis="both",
        direction="out",
        length=2.8,
        width=0.6,
        color=STYLE["spine_color"],
        labelcolor=STYLE["tick_color"],
        pad=3,
    )
    ax2.tick_params(
        axis="y",
        direction="out",
        length=2.8,
        width=0.6,
        color=STYLE["spine_color"],
        labelcolor=STYLE["tick_color"],
        pad=3,
    )

    if legend:
        handles = bar_handles + line_handles
        ax.legend(
            handles=handles,
            loc="lower center",
            bbox_to_anchor=(0.5, 1.015),
            ncol=min(4, len(handles)),
            handlelength=1.8,
            handletextpad=0.5,
            columnspacing=1.7,
            borderaxespad=0.2,
            frameon=False,
        )
    return ax


def demo_data():
    rng = np.random.default_rng(42)
    months = [f"{i}月" for i in range(1, 13)]
    base_a = np.array([62, 58, 71, 76, 83, 90, 96, 93, 85, 78, 69, 64], dtype=float)
    base_b = np.array([48, 45, 57, 62, 68, 74, 81, 77, 70, 63, 54, 50], dtype=float)
    bars = {
        "方案 A 产量": np.round(base_a + rng.normal(0, 1.2, 12), 1),
        "方案 B 产量": np.round(base_b + rng.normal(0, 1.2, 12), 1),
    }
    lines = {
        "方案 A 良品率": np.round(
            np.array([86.4, 86.9, 87.5, 88.2, 89.0, 90.1, 91.2, 90.8, 89.7, 88.6, 87.4, 86.6])
            + rng.normal(0, 0.15, 12),
            1,
        ),
        "方案 B 良品率": np.round(
            np.array([82.1, 82.8, 83.6, 84.4, 85.5, 86.7, 87.9, 87.5, 86.2, 85.0, 83.7, 82.9])
            + rng.normal(0, 0.15, 12),
            1,
        ),
    }
    return {"x": months, "bars": bars, "lines": lines}


def main():
    data = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    ax = fig.add_axes([0.088, 0.132, 0.842, 0.782])
    ax.set_facecolor("#FFFFFF")
    draw(
        ax,
        **data,
        xlabel="月份",
        ylabel_left="月产量 / 件",
        ylabel_right="良品率 / %",
    )

    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else "dual_axis_bar_line.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
