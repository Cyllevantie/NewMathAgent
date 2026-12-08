# -*- coding: utf-8 -*-
"""雨云图：半小提琴密度 + 箱线 + 散点，按组比较分布形状。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with
a mapping of group label -> observations.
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

INDEX = "D52"
NAME = "雨云图"

STYLE = {
    "figsize": (7.0, 5.0),
    "colors": ["#34485b", "#557280", "#759b9d", "#95bdae", "#c8ded4"],
    "density_height": 0.53,
    "point_size": 2.0,
    "grid": "#ececec",
    "line_width": 0.65,
    "label_size": 8.0,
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

def kde_1d(values: np.ndarray, grid: np.ndarray) -> np.ndarray:
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.zeros_like(grid)
    std = max(float(np.std(values, ddof=1)), 1e-9)
    bandwidth = max(1.06 * std * values.size ** (-1 / 5), std * 0.16, 1e-6)
    z = (grid[:, None] - values[None, :]) / bandwidth
    density = np.exp(-0.5 * z ** 2).mean(axis=1) / (bandwidth * np.sqrt(2 * np.pi))
    peak = float(density.max())
    return density / peak if peak > 0 else density

def draw(ax, groups, *, xlabel=None, title=None, order=None, seed=7,
         colors=None, color_map=None):
    if xlabel is None:
        xlabel = ctx.L("metric_value")
    names = list(order or groups)
    values = [np.asarray(groups[n], float) for n in names]
    values = [v[np.isfinite(v)] for v in values]
    if any(v.size == 0 for v in values):
        raise ValueError("each group needs at least one finite observation")
    lo = min(float(v.min()) for v in values)
    hi = max(float(v.max()) for v in values)
    pad = max((hi - lo) * 0.06, 1e-9)
    grid = np.linspace(lo - pad, hi + pad, 320)
    rng = np.random.default_rng(seed)
    palette = list(colors or STYLE["colors"])
    cmap = dict(color_map or {})
    n = len(names)
    for row, (name, v) in enumerate(zip(names, values)):
        y = n - 1 - row
        color = studio._geom_color(
            ctx, cmap.get(str(name)), palette[row % len(palette)])
        density = kde_1d(v, grid) * STYLE["density_height"]
        ax.fill_between(grid, y, y + density, color=color, alpha=0.95, linewidth=0)
        ax.plot(grid, y + density, color="#53666a", lw=0.65)
        ax.hlines(y, grid[0], grid[-1], color="#cfcfcf", lw=0.6)
        sample = v if v.size < 330 else rng.choice(v, 330, replace=False)
        jitter = rng.uniform(-0.24, -0.08, size=sample.size)
        ax.scatter(sample, y + jitter, s=STYLE["point_size"], color="#333333",
                   alpha=0.46, linewidths=0, zorder=2)
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        iqr = q3 - q1
        wlo = float(np.min(v[v >= q1 - 1.5 * iqr]))
        whi = float(np.max(v[v <= q3 + 1.5 * iqr]))
        ax.plot([wlo, whi], [y + 0.08, y + 0.08], color="#3f3f3f", lw=0.6, zorder=3)
        ax.add_patch(Rectangle((q1, y + 0.08 - 0.09), q3 - q1, 0.18,
                               facecolor=color, edgecolor="#3f3f3f",
                               linewidth=0.55, zorder=4))
        ax.plot([med, med], [y - 0.01, y + 0.17], color="white", lw=0.8, zorder=5)
    ax.set_xlim(grid[0], grid[-1])
    ax.set_ylim(-0.55, n - 0.22)
    ax.set_yticks(range(n), list(reversed(names)))
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color=STYLE["grid"], lw=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)

def demo_data():
    rng = np.random.default_rng(11)
    return {f"组 {i}": rng.normal(3.0 + 0.25 * i, 0.65 + 0.05 * i, 120)
            for i in range(1, 6)}

def main():
    configure()
    groups = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.14, 0.13, 0.82, 0.80])
    draw(ax, groups)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main()
