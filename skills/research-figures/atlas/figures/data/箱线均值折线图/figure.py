# -*- coding: utf-8 -*-
"""箱线均值折线图：有序组的箱线（25–75%、1.5IQR 须、中位线）+ 均值折线。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with
an ordered sequence of observation arrays.
"""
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
from matplotlib.patches import Rectangle

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D53"
NAME = "箱线均值折线图"

STYLE = {
    "figsize": (8.0, 4.4),
    "colors": ["#34485b", "#557280", "#759b9d", "#95bdae", "#c8ded4"],
    "box_width": 0.64,
    "grid": "#efefef",
    "line_width": 0.75,
    "mean_color": "#d44d5d",
    "line_color": "#2f6791",
    "median_color": "#315f5e",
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
        "axes.linewidth": STYLE["line_width"],
        "xtick.major.width": 0.65,
        "ytick.major.width": 0.65,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })

def draw(ax, groups, *, labels=None, ylabel=None, title=None,
         colors=None, color_map=None):
    if ylabel is None:
        ylabel = ctx.L("metric_value")
    groups = [np.asarray(g, float) for g in groups]
    groups = [g[np.isfinite(g)] for g in groups]
    if not groups or any(g.size == 0 for g in groups):
        raise ValueError("each group needs at least one finite observation")
    n = len(groups)
    labels = list(labels or [str(i) for i in range(1, n + 1)])
    if len(labels) != n:
        raise ValueError("labels and groups must share a length")
    means = []
    palette = list(colors or STYLE["colors"])
    cmap = dict(color_map or {})
    half = STYLE["box_width"] / 2
    for idx, values in enumerate(groups, start=1):
        group_name = str(labels[idx - 1]) if labels is not None else str(idx - 1)
        color = studio._geom_color(
            ctx, cmap.get(group_name), palette[(idx - 1) % len(palette)])
        q1, med, q3 = np.percentile(values, [25, 50, 75])
        iqr = q3 - q1
        lo = float(np.min(values[values >= q1 - 1.5 * iqr]))
        hi = float(np.max(values[values <= q3 + 1.5 * iqr]))
        means.append(float(np.mean(values)))
        ax.plot([idx, idx], [lo, hi], color="#a0a0a0", lw=0.65, zorder=1)
        ax.plot([idx - 0.17, idx + 0.17], [lo, lo], color="#a0a0a0", lw=0.65, zorder=1)
        ax.plot([idx - 0.17, idx + 0.17], [hi, hi], color="#a0a0a0", lw=0.65, zorder=1)
        ax.add_patch(Rectangle((idx - half, q1), STYLE["box_width"], q3 - q1,
                               facecolor=color, edgecolor="white",
                               linewidth=0.5, alpha=0.78, zorder=2))
        ax.plot([idx - half + 0.02, idx + half - 0.02], [med, med],
                color=STYLE["median_color"], lw=1.0, zorder=3)
        ax.scatter(idx, means[-1], marker="^", s=14, color=STYLE["mean_color"],
                   edgecolor="white", linewidth=0.25, zorder=4)
    ax.plot(np.arange(1, n + 1), means, color=STYLE["line_color"],
            lw=0.75, alpha=0.72, zorder=3)
    ax.set_xlim(0.3, n + 0.7)
    ax.set_xticks(np.arange(1, n + 1), labels)
    if n > 12:
        ax.tick_params(axis="x", labelrotation=45, labelsize=7)
        for label in ax.get_xticklabels():
            label.set_ha("right")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color=STYLE["grid"], lw=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)

def demo_data():
    rng = np.random.default_rng(19)
    return [rng.normal(3.0 + 0.12 * i, 0.75, 80) for i in range(12)]

def main():
    configure()
    groups = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.08, 0.15, 0.90, 0.78])
    draw(ax, groups)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main()
