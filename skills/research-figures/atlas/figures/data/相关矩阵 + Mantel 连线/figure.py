# -*- coding: utf-8 -*-
"""相关矩阵 + Mantel 连线：下三角相关矩阵按 Pearson r 着色，右侧分组节点用 Mantel 曲线连接。"""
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
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MplPath

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D79"
NAME = "相关矩阵 + Mantel 连线"
STYLE = {
    "figsize": (10.2, 6.6),
    "axes_rect": [0.225, 0.105, 0.765, 0.870],
    "legend_rect": [0.010, 0.060, 0.148, 0.900],
    "cbar_rect": [0.028, 0.112, 0.020, 0.285],
    "cmap": "RdBu_r",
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
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": 0.7,
        "axes.unicode_minus": False,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _mantel_width(r) -> float:
    """Map the magnitude of a Mantel r to one of three line widths."""
    magnitude = abs(float(r))
    if magnitude < 0.2:
        return 0.55
    if magnitude < 0.4:
        return 1.15
    return 2.30


def _link_path(x0: float, y0: float, x1: float, y1: float) -> MplPath:
    """Cubic curve that leaves the diagonal horizontally and settles into a node."""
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
    cmap = mpl.colormaps[STYLE["cmap"]]
    norm = mpl.colors.Normalize(vmin, vmax)
    scale = max(abs(vmin), abs(vmax))
    for row in range(n):
        for col in range(row):
            value = float(corr[row, col])
            side = 0.12 + 0.80 * min(abs(value) / scale, 1.0)
            ax.add_patch(Rectangle((col - side / 2, row - side / 2), side, side,
                                   facecolor=cmap(norm(value)),
                                   edgecolor=STYLE["matrix_edge"],
                                   linewidth=STYLE["matrix_edge_width"],
                                   zorder=3))
    ax.plot(np.arange(n), np.arange(n), linestyle="none", marker="o",
            markersize=STYLE["diagonal_size"], markerfacecolor=STYLE["diagonal_color"],
            markeredgecolor="white", markeredgewidth=0.45, zorder=6)
    return norm, cmap


def _draw_legends(fig, norm, cmap):
    typo = studio._typo(ctx)
    entry_pt = typo["legend_pt"]
    title_pt = typo["legend_pt"] + 0.5
    lax = fig.add_axes(STYLE["legend_rect"])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")

    lax.text(0.0, 0.930, ctx.L("mantel_p"), fontsize=title_pt, fontweight="bold",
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

    lax.text(0.0, 0.655, ctx.L("mantel_r"), fontsize=title_pt, fontweight="bold",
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

    lax.text(0.0, 0.405, ctx.L("pearson_r"), fontsize=title_pt, fontweight="bold",
             color=STYLE["ink"], ha="left", va="top")

    cax = fig.add_axes(STYLE["cbar_rect"])
    scalar = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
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
    """Draw the matrix and its Mantel links.

    ``corr`` is an n x n Pearson matrix, ``variables`` holds n labels,
    ``groups`` holds m external node labels, and ``mantel_r`` / ``mantel_p``
    are n x m arrays.  Link colour encodes the Mantel p value and link width
    encodes |Mantel r|; the continuous colour scale is Pearson r.
    """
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
    norm, cmap = _draw_matrix(ax, corr, n, lo, hi)

    ax.plot(np.full(m, node_x), node_y, linestyle="none", marker="o",
            markersize=STYLE["node_size"], markerfacecolor=STYLE["node_color"],
            markeredgecolor="white", markeredgewidth=0.55, zorder=7)
    for label, y in zip(groups, node_y):
        ax.text(node_x + 0.36, y, label, ha="left", va="center",
                fontsize=mpl.rcParams["legend.fontsize"], color=STYLE["ink"])

    _draw_legends(fig, norm, cmap)


def demo_data():
    rng = np.random.default_rng(93)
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

    # 示例：温度 / 湿度 / 风速 / 降水 / 气压 / 光照 / PM2.5 …；分组：城区 / 郊区 / 山区 / 湿地
    variables = [f"指标 {i}" for i in range(1, 15)]
    groups = [f"分组 {i}" for i in range(1, 5)]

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
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, **demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", pad_inches=0.05,
                facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
