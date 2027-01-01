# -*- coding: utf-8 -*-
"""相关矩阵 + Mantel 连线：下三角相关矩阵按 Pearson r 着色，右侧分组节点用 Mantel 曲线连接。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MplPath

from core.figures.plot_utils import get_colormap, get_palette

CMAP = get_colormap()
PALETTE = get_palette("auto")

STYLE = {
    "figsize": (10.2, 6.6),
    "axes_rect": [0.225, 0.105, 0.765, 0.870],
    "legend_rect": [0.010, 0.060, 0.148, 0.900],
    "cbar_rect": [0.028, 0.112, 0.020, 0.285],
    "vmin": -0.6,
    "vmax": 0.9,
    "matrix_edge": "#CBD5E1",
    "matrix_edge_width": 0.55,
    "diagonal_color": "#BE123C",
    "diagonal_size": 5.0,
    "node_color": "#BE123C",
    "node_size": 6.5,
    "link_orange": "#B45309",
    "link_green": "#0F766E",
    "link_grey": "#C7D2DE",
    "legend_grey": "#CBD5E1",
    "ink": "#1F2937",
    "node_gap": 3.55,
    "grey_width": 0.36,
    "grey_alpha": 0.90,
    "colored_alpha": 0.90,
    "curve_rise": 0.24,
    "curve_arrive": 0.16,
}


def configure() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC",
                            "PingFang SC", "DejaVu Sans"],
        "font.size": 10.0,
        "axes.labelsize": 10.5,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 9.0,
        "axes.linewidth": 0.8,
        "axes.unicode_minus": False,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    })


def _mantel_width(r) -> float:
    magnitude = abs(float(r))
    if magnitude < 0.2:
        return 0.55
    if magnitude < 0.4:
        return 1.15
    return 2.30


def _link_path(x0: float, y0: float, x1: float, y1: float) -> MplPath:
    dx = x1 - x0
    vertices = [
        (x0, y0),
        (x0 + 0.38 * dx, y0 - STYLE["curve_rise"]),
        (x0 + 0.74 * dx, y1 + STYLE["curve_arrive"]),
        (x1, y1),
    ]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    return MplPath(vertices, codes)


def _draw_links(ax, n, node_x, node_y, mantel_r, mantel_p):
    grey_paths = []
    colored_paths = []
    for row in range(n):
        for col in range(len(node_y)):
            path = _link_path(row + 0.12, float(row),
                              node_x - 0.20, float(node_y[col]))
            p_value = float(mantel_p[row, col])
            r_value = float(mantel_r[row, col])
            if p_value >= 0.05:
                grey_paths.append(path)
            else:
                colored_paths.append((path, r_value, p_value))

    for path in grey_paths:
        ax.add_patch(PathPatch(path, facecolor="none",
                               edgecolor=STYLE["link_grey"],
                               linewidth=STYLE["grey_width"],
                               alpha=STYLE["grey_alpha"], zorder=1))
    for path, r_value, p_value in sorted(colored_paths, key=lambda item: abs(item[1])):
        color = STYLE["link_orange"] if p_value < 0.01 else STYLE["link_green"]
        ax.add_patch(PathPatch(path, facecolor="none", edgecolor=color,
                               linewidth=_mantel_width(r_value),
                               alpha=STYLE["colored_alpha"], zorder=2))


def _draw_matrix(ax, corr, n, vmin, vmax):
    norm = mpl.colors.Normalize(vmin, vmax)
    scale = max(abs(vmin), abs(vmax))
    for row in range(n):
        for col in range(row):
            value = float(corr[row, col])
            side = 0.12 + 0.80 * min(abs(value) / scale, 1.0)
            ax.add_patch(Rectangle((col - side / 2, row - side / 2), side, side,
                                   facecolor=CMAP(norm(value)),
                                   edgecolor=STYLE["matrix_edge"],
                                   linewidth=STYLE["matrix_edge_width"],
                                   zorder=3))
    ax.plot(np.arange(n), np.arange(n), linestyle="none", marker="o",
            markersize=STYLE["diagonal_size"], markerfacecolor=STYLE["diagonal_color"],
            markeredgecolor="white", markeredgewidth=0.45, zorder=6)
    return norm


def _draw_legends(fig, norm):
    entry_pt = 9.0
    title_pt = 9.5
    lax = fig.add_axes(STYLE["legend_rect"])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")

    lax.text(0.0, 0.930, "Mantel p", fontsize=title_pt, fontweight="bold",
             color=STYLE["ink"], ha="left", va="top")
    p_rows = [
        (STYLE["link_orange"], "< 0.01"),
        (STYLE["link_green"], "0.01 - 0.05"),
        (STYLE["legend_grey"], "≥ 0.05"),
    ]
    y = 0.865
    for color, label in p_rows:
        lax.plot([0.02, 0.31], [y, y], color=color, linewidth=1.35,
                 solid_capstyle="round", clip_on=False)
        lax.text(0.38, y, label, fontsize=entry_pt, color=STYLE["ink"],
                 ha="left", va="center")
        y -= 0.062

    lax.text(0.0, 0.655, "Mantel r", fontsize=title_pt, fontweight="bold",
             color=STYLE["ink"], ha="left", va="top")
    r_rows = [(0.10, "< 0.2"), (0.30, "0.2 - 0.4"), (0.50, "≥ 0.4")]
    y = 0.597
    for r_value, label in r_rows:
        lax.plot([0.02, 0.31], [y, y], color=STYLE["ink"],
                 linewidth=_mantel_width(r_value), solid_capstyle="butt",
                 clip_on=False)
        lax.text(0.38, y, label, fontsize=entry_pt, color=STYLE["ink"],
                 ha="left", va="center")
        y -= 0.062

    lax.text(0.0, 0.405, "Pearson r", fontsize=title_pt, fontweight="bold",
             color=STYLE["ink"], ha="left", va="top")

    cax = fig.add_axes(STYLE["cbar_rect"])
    scalar = mpl.cm.ScalarMappable(norm=norm, cmap=CMAP)
    cbar = fig.colorbar(scalar, cax=cax, orientation="vertical")
    step = 0.4
    ticks = np.arange(np.ceil(norm.vmin / step) * step,
                      norm.vmax + 1e-9, step)
    cbar.set_ticks(ticks)
    cbar.ax.set_yticklabels([f"{tick:.1f}" for tick in ticks])
    cbar.ax.tick_params(length=0, pad=3, labelsize=entry_pt)
    cbar.outline.set_visible(False)


def draw(fig, corr, variables, *, groups, mantel_r, mantel_p,
         vmin=None, vmax=None):
    variables = [str(item) for item in variables]
    groups = [str(item) for item in groups]
    corr = np.asarray(corr, dtype=float)
    mantel_r = np.asarray(mantel_r, dtype=float)
    mantel_p = np.asarray(mantel_p, dtype=float)
    n = len(variables)
    m = len(groups)
    if n < 2:
        raise ValueError("at least two variables are required")
    if corr.shape != (n, n):
        raise ValueError("corr must be square and match variables")
    if not np.all(np.isfinite(corr)):
        raise ValueError("corr must be finite")
    if np.any(np.abs(corr) > 1.0 + 1e-9):
        raise ValueError("corr entries must lie in [-1, 1]")
    if m == 0:
        raise ValueError("groups must contain at least one node")
    if mantel_r.shape != (n, m) or mantel_p.shape != (n, m):
        raise ValueError("mantel_r and mantel_p must both be n x m")
    if not np.all(np.isfinite(mantel_r)) or not np.all(np.isfinite(mantel_p)):
        raise ValueError("mantel_r and mantel_p must be finite")
    if np.any(mantel_p < 0) or np.any(mantel_p > 1):
        raise ValueError("mantel_p values must lie in [0, 1]")

    lo = STYLE["vmin"] if vmin is None else float(vmin)
    hi = STYLE["vmax"] if vmax is None else float(vmax)
    if hi <= lo:
        raise ValueError("vmax must be greater than vmin")

    if m == 1:
        node_y = np.array([(n - 1) / 2.0])
    else:
        node_y = np.linspace(1.6, max(1.6, n - 2.0), m)
    node_x = n + STYLE["node_gap"]

    ax = fig.add_axes(STYLE["axes_rect"])
    ax.set_xlim(-0.5, node_x + 2.2)
    ax.set_ylim(n - 0.5, -0.9)
    ax.set_aspect("equal")
    ax.set_xticks(np.arange(n))
    ax.set_xticklabels(variables, rotation=90)
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(variables)
    ax.tick_params(axis="both", length=0, pad=4,
                   labelsize=mpl.rcParams["xtick.labelsize"],
                   labelcolor=STYLE["ink"])
    for spine in ax.spines.values():
        spine.set_visible(False)

    _draw_links(ax, n, node_x, node_y, mantel_r, mantel_p)
    norm = _draw_matrix(ax, corr, n, lo, hi)

    ax.plot(np.full(m, node_x), node_y, linestyle="none", marker="o",
            markersize=STYLE["node_size"], markerfacecolor=STYLE["node_color"],
            markeredgecolor="white", markeredgewidth=0.55, zorder=7)
    for label, y in zip(groups, node_y):
        ax.text(node_x + 0.36, y, label, ha="left", va="center",
                fontsize=mpl.rcParams["legend.fontsize"], color=STYLE["ink"])

    _draw_legends(fig, norm)


def demo_data():
    rng = np.random.default_rng(42)
    n_sample = 180
    latent = rng.normal(size=(3, n_sample))
    columns = []
    for _ in range(4):
        columns.append(0.88 * latent[0] + rng.normal(0, 0.42, n_sample))
    for _ in range(5):
        columns.append(0.82 * latent[1] + rng.normal(0, 0.50, n_sample))
    for _ in range(2):
        columns.append(-0.45 * latent[0] + 0.72 * latent[2]
                       + rng.normal(0, 0.55, n_sample))
    for _ in range(3):
        columns.append(0.80 * latent[2] + rng.normal(0, 0.48, n_sample))
    corr = np.corrcoef(np.column_stack(columns), rowvar=False)

    variables = ["温度", "湿度", "风速", "降水", "气压", "光照", "PM2.5",
                 "PM10", "NO2", "SO2", "O3", "CO", "能见度", "辐射"]
    groups = ["城区", "郊区", "山区", "湿地"]

    raw = rng.random((len(variables), len(groups)))
    mantel_p = np.where(raw < 0.20, rng.uniform(0.0008, 0.0095, raw.shape),
                        np.where(raw < 0.45, rng.uniform(0.012, 0.047, raw.shape),
                                 rng.uniform(0.08, 0.90, raw.shape)))
    significant = mantel_p < 0.05
    magnitude_class = rng.random(raw.shape)
    significant_r = np.where(
        magnitude_class < 0.25, rng.uniform(0.10, 0.19, raw.shape),
        np.where(magnitude_class < 0.72, rng.uniform(0.20, 0.39, raw.shape),
                 rng.uniform(0.40, 0.58, raw.shape)))
    mantel_r = np.where(significant, significant_r,
                        rng.uniform(0.02, 0.24, raw.shape))

    return {
        "corr": corr,
        "variables": variables,
        "groups": groups,
        "mantel_r": mantel_r,
        "mantel_p": mantel_p,
    }


def main():
    configure()
    cid = "corr_mantel"
    out_path = (os.environ.get("NMA_FIG_OUT_PNG")
                or os.environ.get("NMA_FIG_OUT_PDF")
                or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png"))
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, **demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
