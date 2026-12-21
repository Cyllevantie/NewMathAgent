# -*- coding: utf-8 -*-
"""二维密度等高线：由散点估计二维高斯 KDE，填色等高线叠加细等值线与峰值标记。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from core.figures.plot_utils import get_palette, get_colormap

CMAP = get_colormap()
PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["xtick.major.width"] = 0.8
plt.rcParams["ytick.major.width"] = 0.8
plt.rcParams["legend.frameon"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"

INK = "#1F2937"
SPINE = "#334155"
ACCENT = "#C0504D"
ISOLINE_COLOR = "#2F5F8F"

STYLE = {
    "figsize": (5.6, 4.2),
    "level_fractions": [0.10, 0.16, 0.24, 0.34, 0.46, 0.60, 0.76, 1.00],
    "isoline_width": 0.45,
    "isoline_alpha": 0.50,
    "marker_size": 150,
    "marker_edge_width": 1.1,
    "grid_n": 80,
    "pad_frac": 0.08,
    "spine_width": 0.8,
    "axes_rect": [0.115, 0.135, 0.725, 0.785],
    "cbar_rect": [0.875, 0.135, 0.018, 0.740],
}


def _decimals(ticks, start: int = 0) -> int:
    ticks = np.asarray(ticks, float)
    for digits in range(start, 5):
        if np.allclose(ticks, np.round(ticks, digits), atol=1e-9):
            return digits
    return 4


def _nice_ticks(lo: float, hi: float, target: int = 5):
    span = hi - lo
    if span <= 0.0:
        return np.asarray([lo])
    base = 10.0 ** np.floor(np.log10(span / target))
    step = base
    for factor in (1.0, 2.0, 2.5, 5.0, 10.0):
        candidate = factor * base
        count = int(np.floor(hi / candidate) - np.ceil(lo / candidate)) + 1
        if 3 <= count <= 6:
            step = candidate
            break
    first = np.ceil(lo / step) * step
    return np.arange(first, hi + step * 1e-6, step)


def _bandwidth(points, override=None):
    if override is not None:
        width = np.asarray(override, float).reshape(-1)
        if width.size == 1:
            width = np.repeat(width, 2)
        if width.size != 2 or not np.all(np.isfinite(width)) or np.any(width <= 0):
            raise ValueError("bandwidth 必须是正数，或长度 2 的正数序列")
        return width
    std = np.maximum(points.std(axis=0, ddof=1), 1e-9)
    return np.maximum(std * points.shape[0] ** (-1.0 / 6.0), std * 0.18)


def _kde_grid(points, bandwidth=None):
    n = STYLE["grid_n"]
    lo = points.min(axis=0)
    hi = points.max(axis=0)
    span = np.where(hi - lo > 0.0, hi - lo, 1.0)
    lo = lo - STYLE["pad_frac"] * span
    hi = hi + STYLE["pad_frac"] * span
    xs = np.linspace(lo[0], hi[0], n)
    ys = np.linspace(lo[1], hi[1], n)
    grid_x, grid_y = np.meshgrid(xs, ys)
    hx, hy = _bandwidth(points, bandwidth)
    density = np.zeros_like(grid_x)
    for px, py in points:
        density += np.exp(-0.5 * (((grid_x - px) / hx) ** 2
                                  + ((grid_y - py) / hy) ** 2))
    density /= points.shape[0] * 2.0 * np.pi * hx * hy
    return xs, ys, grid_x, grid_y, density


def draw(fig, data, *, xlabel=None, ylabel=None):
    points = np.asarray(data["points"], float)
    if points.ndim != 2 or points.shape[1] != 2:
        raise ValueError("points 必须是 (N, 2) 数组")
    points = points[np.all(np.isfinite(points), axis=1)]
    if points.shape[0] < 3:
        raise ValueError("points 至少需要 3 个有效样本")

    xs, ys, grid_x, grid_y, density = _kde_grid(points, data.get("bandwidth"))
    peak = float(density.max())
    if peak <= 0.0:
        raise ValueError("密度场全为零，请检查 points 与 bandwidth")
    levels = np.asarray(STYLE["level_fractions"], float) * peak
    levels[-1] = peak * (1.0 + 1e-6)

    ax = fig.add_axes(STYLE["axes_rect"])
    filled = ax.contourf(grid_x, grid_y, density, levels=levels,
                         cmap=CMAP, antialiased=False, zorder=1)
    ax.contour(grid_x, grid_y, density, levels=levels[:-1],
               colors=ISOLINE_COLOR, linewidths=STYLE["isoline_width"],
               alpha=STYLE["isoline_alpha"], zorder=2)

    marker = data.get("marker")
    if marker is None:
        row, col = np.unravel_index(int(np.argmax(density)), density.shape)
        mx, my = float(xs[col]), float(ys[row])
    else:
        mx, my = (float(value) for value in marker)
    ax.scatter([mx], [my], s=STYLE["marker_size"], marker="*",
               facecolor="white", edgecolor=ACCENT,
               linewidth=STYLE["marker_edge_width"], zorder=5)

    ax.set_xlim(xs[0], xs[-1])
    ax.set_ylim(ys[0], ys[-1])
    ax.set_xlabel(xlabel or data.get("xlabel", "变量 1"))
    ax.set_ylabel(ylabel or data.get("ylabel", "变量 2"))
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.xaxis.set_major_formatter(
        FormatStrFormatter(f"%.{_decimals(ax.get_xticks())}f"))
    ax.yaxis.set_major_formatter(
        FormatStrFormatter(f"%.{_decimals(ax.get_yticks())}f"))
    ax.tick_params(axis="both", length=3.2, width=0.8, color=INK,
                   labelcolor=INK, pad=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("bottom", "left"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(STYLE["spine_width"])

    cax = fig.add_axes(STYLE["cbar_rect"])
    cbar = fig.colorbar(filled, cax=cax)
    cbar.ax.set_title("密度", loc="left", fontsize=mpl.rcParams["axes.labelsize"],
                      color=INK, pad=6)
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor(SPINE)
    ticks = _nice_ticks(float(levels[0]), peak)
    cbar.set_ticks(ticks)
    cbar.ax.yaxis.set_major_formatter(
        FormatStrFormatter(f"%.{max(_decimals(ticks), 2)}f"))
    cbar.ax.tick_params(length=2.8, width=0.6, color=INK,
                        labelcolor=INK,
                        labelsize=mpl.rcParams["xtick.labelsize"], pad=3)
    return ax


def demo_data():
    rng = np.random.default_rng(42)
    groups = [
        (190, (0.00, 0.00), (1.30, 1.05, 0.35)),
        (140, (2.85, 1.95), (0.85, 0.70, -0.25)),
        (90, (-2.35, 2.55), (0.70, 0.85, 0.10)),
    ]
    chunks = []
    for count, mean, (sx, sy, rho) in groups:
        cov = [[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]]
        chunks.append(rng.multivariate_normal(mean, cov, count))
    return {
        "points": np.vstack(chunks),
        "xlabel": "变量 1",
        "ylabel": "变量 2",
        "marker": (0.22, 0.14),
    }


def main():
    cid = "kde_contour"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
