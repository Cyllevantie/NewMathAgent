# -*- coding: utf-8 -*-
"""双分布直方图 + KDE 对比：两组观测的叠加直方图与密度曲线。"""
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

INDEX = "D58"
NAME = "双分布直方图 + KDE 对比"
STYLE = {
    "figsize": (6.4, 4.0),
    "colors": ["#9b59b6", "#e6c34a"],
    "bins": 12,
    "line_width": 1.4,
    "alpha": 0.14,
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
        "axes.linewidth": 1.1,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })

def draw(ax, groups, *, xlabel=None, ylabel=None, title=None,
         colors=None, color_map=None):
    if xlabel is None:
        xlabel = ctx.L("value")
    if ylabel is None:
        ylabel = ctx.L("frequency")
    names = list(groups)
    values = [np.asarray(groups[n], float) for n in names]
    values = [v[np.isfinite(v)] for v in values]
    if any(v.size < 2 for v in values):
        raise ValueError("each group needs at least two observations")
    all_values = np.concatenate(values)
    lo = float(all_values.min())
    hi = float(all_values.max())
    pad = 0.05 * (hi - lo or 1.0)
    grid = np.linspace(lo - pad, hi + pad, 240)
    palette = list(colors or STYLE["colors"])
    cmap = dict(color_map or {})
    for idx, (name, v) in enumerate(zip(names, values)):
        color = studio._geom_color(
            ctx, cmap.get(str(name)), palette[idx % len(palette)])
        ax.hist(v, bins=STYLE["bins"], density=False, histtype="stepfilled",
                facecolor=color, edgecolor=color, alpha=STYLE["alpha"],
                linewidth=STYLE["line_width"], label=str(name))
        density = kde_1d(v, grid)
        counts = np.histogram(v, bins=STYLE["bins"])[0]
        scaled = density * (max(counts) if density.max() > 0 else 1.0)
        ax.plot(grid, scaled, color=color, lw=STYLE["line_width"], label="_nolegend_")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper right")
    ax.grid(axis="y", color="#efefef", lw=0.45)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)
        spine.set_color("#C9D0D6")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)

def demo_data():
    rng = np.random.default_rng(47)
    # 示例：对照组 / 实验组
    return {"组 A": rng.normal(0.0, 1.0, 220),
            "组 B": rng.normal(0.5, 0.85, 180)}

def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.12, 0.15, 0.85, 0.78])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main()
