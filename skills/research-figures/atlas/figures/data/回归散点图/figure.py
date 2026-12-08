# -*- coding: utf-8 -*-
"""回归散点图：散点 + 线性拟合 + 95% 置信带。"""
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
from atlas_runtime.stat_common import fit_line_with_ci
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D49"
NAME = "回归散点图"
STYLE = {
    "figsize": (5.4, 4.6),
    "point_color": "#11779c",
    "line_color": "#9a4bb3",
    "band_color": "#e8a8d1",
    "point_size": 22,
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


def draw(ax, x, y=None, *, xlabel=None, ylabel=None, title=None,
         point_size=None, color=None, colorbar_label=None, fit=True,
         cmap="viridis"):
    # ``render_panels`` calls draw(ax, data); keep the positional x/y form for
    # the template demo and existing callers.
    if y is None and isinstance(x, dict):
        data = x
        x = data["x"]
        y = data["y"]
        xlabel = data.get("xlabel", xlabel)
        ylabel = data.get("ylabel", ylabel)
        title = data.get("title", title)
        point_size = data.get("point_size", point_size)
        color = data.get("color", color)
        colorbar_label = data.get("colorbar_label", colorbar_label)
        fit = data.get("fit", fit)
        cmap = data.get("cmap", cmap)
    if xlabel is None:
        xlabel = ctx.L("independent")
    if ylabel is None:
        ylabel = ctx.L("dependent")
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if x.shape != y.shape or x.ndim != 1:
        raise ValueError("x and y must be paired 1D arrays")
    keep = np.isfinite(x) & np.isfinite(y)
    if color is not None:
        color = np.asarray(color, float)
        if color.shape != keep.shape:
            raise ValueError("color must be paired with x/y")
        keep &= np.isfinite(color)
    x, y = x[keep], y[keep]
    if color is not None:
        color = color[keep]
    if point_size is None:
        # Marker area is in points².  A fixed 22 pt² is right for a few dozen
        # points but turns a few hundred points into a solid blob; scale down
        # with the count, leaving a floor that still prints above 300 dpi.
        point_size = max(4.0, min(float(STYLE["point_size"]),
                                  1600.0 / max(int(x.size), 1)))
    point_size = float(point_size)
    if color is not None:
        sc = ax.scatter(x, y, c=color, cmap=cmap, s=point_size,
                        alpha=0.78, edgecolors="none", zorder=2)
        cb = ax.figure.colorbar(sc, ax=ax, fraction=0.055, pad=0.03)
        if colorbar_label:
            cb.set_label(colorbar_label)
    else:
        ax.scatter(x, y, s=point_size,
                   color=STYLE["point_color"], alpha=0.78,
                   edgecolors="none", zorder=2)
    if fit:
        grid = np.linspace(float(x.min()), float(x.max()), 160)
        y_fit, low, high = fit_line_with_ci(x, y, grid)
        ax.fill_between(grid, low, high, color=STYLE["band_color"], alpha=0.34,
                        linewidth=0, zorder=1)
        ax.plot(grid, y_fit, color=STYLE["line_color"], lw=STYLE["line_width"],
                zorder=3)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(color=STYLE["grid"], lw=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)


def demo_data():
    rng = np.random.default_rng(23)
    x = rng.normal(size=120)
    y = 0.85 * x + rng.normal(0, 0.55, size=x.size)
    return x, y


def main():
    configure()
    x, y = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.14, 0.13, 0.82, 0.80])
    draw(ax, x, y)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
