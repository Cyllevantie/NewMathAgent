# -*- coding: utf-8 -*-
"""热图 + 侧条形图：列分组色带在上、逐行热图居中、行汇总条形在右。"""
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
from matplotlib.colors import Normalize
from matplotlib.patches import Rectangle
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D77"
NAME = "热图 + 侧条形图"
STYLE = {
    "figsize": (8.2, 4.7),
    "heatmap_cmap": "RdBu_r",
    "group_colors": ["#1D4ED8", "#0F766E", "#6D28D9"],
    "bar_color": "#B45309",
    "bar_edge": "#FFFFFF",
    "ink": "#1F2937",
    "frame_color": "#CBD5E1",
    "cell_edge": "#FFFFFF",
    "cell_linewidth": 0.45,
    "bar_edge_width": 0.35,
    "bar_height": 0.72,
    "spine_width": 0.8,
    "frame_width": 0.6,
    "heat_rect": [0.205, 0.135, 0.415, 0.755],
    "strip_rect": [0.205, 0.897, 0.415, 0.025],
    "bar_rect": [0.652, 0.135, 0.155, 0.755],
    "cbar_rect": [0.825, 0.610, 0.010, 0.280],
    "legend_rect": [0.892, 0.660, 0.100, 0.230],
    "legend_swatch": [0.36, 0.18],
    "legend_text_x": 0.46,
    "legend_row_gap": 0.30,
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
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": STYLE["spine_width"],
        "legend.frameon": False,
    })


def _group_runs(groups):
    runs = []
    start = 0
    for idx in range(1, len(groups) + 1):
        if idx == len(groups) or groups[idx] != groups[start]:
            runs.append((groups[start], start, idx))
            start = idx
    return runs


def _group_colors(groups):
    colors = {}
    for name in groups:
        if name not in colors:
            colors[name] = STYLE["group_colors"][len(colors) % len(STYLE["group_colors"])]
    return colors


def draw(fig, data, *, side_label=None):
    rows = [str(v) for v in data["rows"]]
    columns = [str(v) for v in data["columns"]]
    matrix = np.asarray(data["matrix"], float)
    groups = [str(v) for v in data["column_groups"]]
    side = np.asarray(data["side_values"], float).ravel()

    if matrix.ndim != 2:
        raise ValueError("matrix 必须是二维矩阵")
    n_rows, n_cols = matrix.shape
    if len(rows) != n_rows or len(side) != n_rows:
        raise ValueError("rows、matrix 与 side_values 的行数必须一致")
    if len(columns) != n_cols or len(groups) != n_cols:
        raise ValueError("columns、column_groups 与 matrix 的列数必须一致")
    if np.any(~np.isfinite(matrix)) or np.any(~np.isfinite(side)):
        raise ValueError("matrix 与 side_values 不能含缺失值")

    group_colors = _group_colors(groups)
    lim = float(np.abs(matrix).max())
    lim = lim if lim > 0 else 1.0
    norm = Normalize(vmin=-lim, vmax=lim)
    cmap = plt.get_cmap(STYLE["heatmap_cmap"])

    heat = fig.add_axes(STYLE["heat_rect"])
    x_edges = np.arange(n_cols + 1) - 0.5
    y_edges = np.arange(n_rows + 1) - 0.5
    mesh = heat.pcolormesh(x_edges, y_edges, matrix, cmap=cmap, norm=norm,
                           edgecolors=STYLE["cell_edge"],
                           linewidth=STYLE["cell_linewidth"])
    heat.set_xlim(-0.5, n_cols - 0.5)
    heat.set_ylim(n_rows - 0.5, -0.5)
    heat.set_xticks(np.arange(n_cols), columns)
    heat.set_yticks(np.arange(n_rows), rows)
    heat.tick_params(axis="x", length=0, pad=4,
                     labelsize=mpl.rcParams["xtick.labelsize"] * 0.9,
                     colors=STYLE["ink"])
    heat.tick_params(axis="y", length=0, pad=5,
                     labelsize=mpl.rcParams["xtick.labelsize"],
                     colors=STYLE["ink"])
    for label in heat.get_xticklabels():
        label.set_rotation(90)
        label.set_ha("center")
        label.set_va("top")
    for spine in heat.spines.values():
        spine.set_visible(False)

    strip = fig.add_axes(STYLE["strip_rect"])
    strip.set_xlim(-0.5, n_cols - 0.5)
    strip.set_ylim(0.0, 1.0)
    strip.axis("off")
    for name, start, stop in _group_runs(groups):
        strip.add_patch(Rectangle((start - 0.5, 0.0), stop - start, 1.0,
                                  facecolor=group_colors[name],
                                  edgecolor=STYLE["cell_edge"],
                                  linewidth=0.5, clip_on=False))

    bar = fig.add_axes(STYLE["bar_rect"])
    bar.barh(np.arange(n_rows), side, height=STYLE["bar_height"],
             color=STYLE["bar_color"], edgecolor=STYLE["bar_edge"],
             linewidth=STYLE["bar_edge_width"])
    bar.set_ylim(n_rows - 0.5, -0.5)
    bar.set_yticks([])
    bar.xaxis.set_major_locator(MaxNLocator(nbins=3, steps=[1, 2, 2.5, 5, 10]))
    bar.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    bar.tick_params(axis="x", length=2.8, width=0.7, pad=3,
                    labelsize=mpl.rcParams["xtick.labelsize"] * 0.9,
                    colors=STYLE["ink"])
    bar.set_xlabel(side_label or data.get("side_label", ctx.L("row_total")),
                   fontsize=mpl.rcParams["axes.labelsize"], color=STYLE["ink"],
                   labelpad=5)
    for spine in bar.spines.values():
        spine.set_color(STYLE["frame_color"])
        spine.set_linewidth(STYLE["frame_width"])

    cax = fig.add_axes(STYLE["cbar_rect"])
    cbar = fig.colorbar(mesh, cax=cax)
    cbar.outline.set_edgecolor(STYLE["frame_color"])
    cbar.outline.set_linewidth(STYLE["frame_width"])
    cbar.ax.yaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
    cbar.ax.yaxis.set_major_formatter(FormatStrFormatter("%.1f"))
    cbar.ax.tick_params(length=2.2, width=0.6, pad=3,
                        labelsize=mpl.rcParams["xtick.labelsize"] * 0.9,
                        colors=STYLE["ink"])

    legend = fig.add_axes(STYLE["legend_rect"])
    legend.axis("off")
    swatch_w, swatch_h = STYLE["legend_swatch"]
    for idx, (name, color) in enumerate(group_colors.items()):
        top = 0.94 - idx * STYLE["legend_row_gap"]
        legend.add_patch(Rectangle((0.0, top - swatch_h), swatch_w, swatch_h,
                                   transform=legend.transAxes,
                                   facecolor=color, edgecolor="white",
                                   linewidth=0.5, clip_on=False))
        legend.text(STYLE["legend_text_x"], top - swatch_h / 2.0, name,
                    transform=legend.transAxes, ha="left", va="center",
                    fontsize=mpl.rcParams["xtick.labelsize"] * 0.9,
                    color=STYLE["ink"])
    return {"heatmap": heat, "strip": strip, "bars": bar,
            "colorbar": cbar, "legend": legend}


def demo_data():
    rng = np.random.default_rng(91)
    n_rows, n_cols = 14, 24
    columns = [f"S{idx:02d}" for idx in range(1, n_cols + 1)]
    # 示例：低温组 / 中温组 / 高温组；行：密度 / 粘度 / 粒径 / …
    groups = ["组 A"] * 8 + ["组 B"] * 8 + ["组 C"] * 8

    matrix = rng.normal(-0.05, 0.55, (n_rows, n_cols))
    blocks = [
        (0, 5, {"组 A": -0.6, "组 B": 1.35, "组 C": 0.15}),
        (5, 10, {"组 A": 1.05, "组 B": -0.5, "组 C": 0.4}),
        (10, 14, {"组 A": 0.25, "组 B": 0.35, "组 C": -1.25}),
    ]
    starts = {"组 A": 0, "组 B": 8, "组 C": 16}
    for row_start, row_stop, effects in blocks:
        for name, shift in effects.items():
            col = starts[name]
            matrix[row_start:row_stop, col:col + 8] += shift
    matrix += rng.normal(0.0, 0.28, (n_rows, 1))

    side = (0.18 + 0.55 * np.mean(np.abs(matrix), axis=1)
            + rng.uniform(0.0, 0.42, n_rows))
    order = np.argsort(-side)
    matrix = np.clip(matrix[order], -3.6, 3.6)
    side = side[order]

    return {
        "rows": [f"特征项 {idx:02d}" for idx in range(1, n_rows + 1)],
        "columns": columns,
        "matrix": matrix,
        "column_groups": groups,
        "side_values": side,
        "side_label": "行汇总值",
    }


def main():
    configure()
    data = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
