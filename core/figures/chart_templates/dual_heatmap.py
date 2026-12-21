# -*- coding: utf-8 -*-
"""双热图对比：上下两张同 x 的热图，各自独立色标。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

STYLE = {
    "figsize": (7.4, 5.0),
    "left": 0.11,
    "right": 0.84,
    "bottom": 0.10,
    "top": 0.94,
    "gap": 0.10,
    "cbar_pad": 0.015,
}

SPINE_COLOR = "#334155"


def _clean_axes(ax: plt.Axes) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE_COLOR)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE_COLOR, width=0.8, length=3.0)


def draw(fig: plt.Figure, data: dict, **kwargs) -> list:
    options = dict(data or {})
    options.update(kwargs)
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("双热图对比需要 panels 列表")
    x = np.asarray(options["x"], float)
    n = len(panels)
    height = (STYLE["top"] - STYLE["bottom"] - STYLE["gap"] * (n - 1)) / n
    axes = []
    for index, panel in enumerate(panels):
        y_pos = STYLE["top"] - (index + 1) * height - index * STYLE["gap"]
        ax = fig.add_axes([
            STYLE["left"], y_pos,
            STYLE["right"] - STYLE["left"], height,
        ])
        matrix = np.asarray(panel["matrix"], float)
        rows = np.asarray(panel.get("y", np.arange(matrix.shape[0])), float)
        if matrix.shape != (rows.size, x.size):
            raise ValueError("matrix 形状必须是 len(y) × len(x)")
        vmin = panel.get("vmin", float(np.nanmin(matrix)))
        vmax = panel.get("vmax", float(np.nanmax(matrix)))
        mesh = ax.pcolormesh(
            x, rows, matrix, shading="auto", cmap=CMAP,
            vmin=vmin, vmax=vmax, zorder=2,
        )
        if panel.get("title"):
            ax.set_title(
                str(panel["title"]), loc="left",
                fontsize=9.5, pad=3, fontweight="bold",
            )
        ax.set_yticks(rows)
        if panel.get("ylabel"):
            ax.set_ylabel(str(panel["ylabel"]))
        if index == n - 1:
            ax.set_xlabel(options.get("xlabel") or "目标时刻 / h")
        else:
            ax.tick_params(axis="x", labelbottom=False)
        _clean_axes(ax)
        cax = fig.add_axes([
            STYLE["right"] + STYLE["cbar_pad"], y_pos, 0.018, height,
        ])
        cb = fig.colorbar(mesh, cax=cax)
        if panel.get("colorbar_label"):
            cb.ax.set_title(
                str(panel["colorbar_label"]),
                fontsize=8.5, pad=4,
            )
        cb.ax.tick_params(labelsize=8.5, colors=SPINE_COLOR, width=0.8)
        cb.outline.set_edgecolor(SPINE_COLOR)
        cb.outline.set_linewidth(0.8)
        axes.append(ax)
    return axes


def demo_data() -> dict:
    rng = np.random.default_rng(42)
    x = np.arange(24)
    y = np.arange(4, 20, 3)
    xx, yy = np.meshgrid(x, y)
    yy_norm = (yy - yy.min()) / max(1.0, yy.max() - yy.min())
    rmse = (
        120
        + 260 * np.exp(-((xx - 9) / 4.0) ** 2)
        + 90 * yy_norm
        + rng.normal(0, 8, size=xx.shape)
    )
    bias = (
        180 * np.sin((xx - 6) / 24.0 * 2 * np.pi) * (0.4 + 0.6 * yy_norm)
        + rng.normal(0, 6, size=xx.shape)
    )
    return {
        "x": x.tolist(),
        "panels": [
            {
                "matrix": rmse.tolist(),
                "y": y.tolist(),
                "title": "RMSE",
                "colorbar_label": "RMSE / kW",
                "ylabel": "发布时刻",
            },
            {
                "matrix": bias.tolist(),
                "y": y.tolist(),
                "title": "Bias",
                "colorbar_label": "Bias / kW",
                "ylabel": "发布时刻",
            },
        ],
        "xlabel": "目标时刻 / h",
    }


def main() -> None:
    cid = "dual_heatmap"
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
