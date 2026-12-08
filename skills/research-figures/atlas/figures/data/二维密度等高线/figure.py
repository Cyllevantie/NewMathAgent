# -*- coding: utf-8 -*-
"""二维密度等高线：由散点估计二维高斯 KDE，填色等高线叠加细等值线与候选点。"""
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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D97"
NAME = "二维密度等高线"
STYLE = {
    "figsize": (5.6, 4.2),
    "ink": "#1F2937",
    "curve_color": "#2F5F8F",
    "accent": "#C0504D",
    "auxiliary": "#94A3B8",
    "grid_color": "#E2E8F0",
    "fill_stops": ["#FFF6E8", "#FBE4CE", "#F5CDA8", "#EBB084",
                   "#DE926A", "#C97457", "#B2594A"],
    "fill_positions": (0.10, 1.00),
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


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "axes.linewidth": STYLE["spine_width"],
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "legend.frameon": False,
    })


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


def _fill_colors(count: int):
    cmap = LinearSegmentedColormap.from_list("density_warm", STYLE["fill_stops"])
    lo, hi = STYLE["fill_positions"]
    return [cmap(pos) for pos in np.linspace(lo, hi, count)]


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
                         colors=_fill_colors(levels.size - 1),
                         antialiased=False, zorder=1)
    ax.contour(grid_x, grid_y, density, levels=levels[:-1],
               colors=STYLE["curve_color"], linewidths=STYLE["isoline_width"],
               alpha=STYLE["isoline_alpha"], zorder=2)

    marker = data.get("marker")
    if marker is None:
        row, col = np.unravel_index(int(np.argmax(density)), density.shape)
        mx, my = float(xs[col]), float(ys[row])
    else:
        mx, my = (float(value) for value in marker)
    ax.scatter([mx], [my], s=STYLE["marker_size"], marker="*",
               facecolor="white", edgecolor=STYLE["accent"],
               linewidth=STYLE["marker_edge_width"], zorder=5)

    ax.set_xlim(xs[0], xs[-1])
    ax.set_ylim(ys[0], ys[-1])
    ax.set_xlabel(xlabel or data.get("xlabel", ctx.L("variable_1")))
    ax.set_ylabel(ylabel or data.get("ylabel", ctx.L("variable_2")))
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.xaxis.set_major_formatter(
        FormatStrFormatter(f"%.{_decimals(ax.get_xticks())}f"))
    ax.yaxis.set_major_formatter(
        FormatStrFormatter(f"%.{_decimals(ax.get_yticks())}f"))
    ax.tick_params(axis="both", length=3.2, width=0.8, color=STYLE["ink"],
                   labelcolor=STYLE["ink"], pad=3)
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])

    cax = fig.add_axes(STYLE["cbar_rect"])
    cbar = fig.colorbar(filled, cax=cax)
    cbar.ax.set_title(ctx.L("density"), loc="left", fontsize=mpl.rcParams["axes.labelsize"],
                      color=STYLE["ink"], pad=6)
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor(STYLE["ink"])
    ticks = _nice_ticks(float(levels[0]), peak)
    cbar.set_ticks(ticks)
    cbar.ax.yaxis.set_major_formatter(
        FormatStrFormatter(f"%.{max(_decimals(ticks), 2)}f"))
    cbar.ax.tick_params(length=2.8, width=0.6, color=STYLE["ink"],
                        labelcolor=STYLE["ink"],
                        labelsize=mpl.rcParams["xtick.labelsize"], pad=3)
    return ax


def demo_data():
    rng = np.random.default_rng(20261103)
    groups = [
        # 示例：主簇 / 次簇 / 小簇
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
        # 示例：经度 / 纬度；温度 / 湿度；负荷 / 风速
        "xlabel": "变量 1",
        "ylabel": "变量 2",
        "marker": (0.22, 0.14),
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
