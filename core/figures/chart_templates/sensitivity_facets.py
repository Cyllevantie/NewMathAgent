# -*- coding: utf-8 -*-
"""单因素敏感性小倍图：1×N 个独立 x 轴的单因素曲线，带误差棒与零线。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.labelsize"] = 9.5
plt.rcParams["xtick.labelsize"] = 8.5
plt.rcParams["ytick.labelsize"] = 8.5
plt.rcParams["legend.fontsize"] = 8.5
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = "#334155"
plt.rcParams["axes.linewidth"] = 0.8

SPINE_COLOR = "#334155"
MUTED = "#94A3B8"


def _clean_axes(ax, grid_axis="y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE_COLOR)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE_COLOR, width=0.8, length=3.0)
    if grid_axis:
        ax.grid(axis=grid_axis, color="#E2E8F0", lw=0.6, ls="-", zorder=0)
        ax.set_axisbelow(True)


def demo_data():
    rng = np.random.default_rng(42)
    factors = [
        ("截面比例", [0.30, 0.35, 0.40], [0.0, 0.0, -0.5], "截面比例 $f$"),
        ("基线长度", [60, 80, 100], [0.0, 0.0, 0.2], "基线长度 / m"),
        ("共享阈值", [0.05, 0.10, 0.20], [0.0, 0.0, 0.1], "共享阈值 $\\tau$"),
    ]
    panels = []
    for title, xs, means, xlabel in factors:
        series = []
        for _ in range(14):
            offset = rng.uniform(-2.0, 2.0)
            slope = rng.uniform(-0.8, 0.8)
            series.append({
                "y": [offset + slope * (v - xs[1]) for v in xs],
                "highlight": False,
            })
        series.append({
            "y": means,
            "highlight": True,
            "label": "布局均值",
            "yerr": [0.35, 0.30, 0.45],
        })
        panels.append({
            "title": title,
            "x": xs,
            "series": series,
            "xlabel": xlabel,
        })
    return {"panels": panels}


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("单因素敏感性小倍图需要 panels 列表")

    count = len(panels)
    left, right, bottom, top, gap = 0.075, 0.025, 0.24, 0.86, 0.10
    width = (1 - left - right - gap * (count - 1)) / count

    panel_colors = [PALETTE[i % len(PALETTE)] for i in range(count)]
    axes = []

    for index, panel in enumerate(panels):
        ax = fig.add_axes([
            left + index * (width + gap), bottom, width, top - bottom
        ])
        accent = panel_colors[index]

        series_list = panel.get("series")
        if not series_list:
            series_list = [{
                "x": panel.get("x"),
                "y": panel.get("y"),
                "yerr": panel.get("yerr"),
                "highlight": True,
            }]

        for series in series_list:
            x = np.asarray(series.get("x", panel.get("x")), float)
            y = np.asarray(series["y"], float)
            if x.size != y.size:
                raise ValueError("series 的 x 与 y 必须等长")

            highlight = bool(series.get("highlight", len(series_list) == 1))
            color = accent if highlight else MUTED
            lw = float(series.get("lw", 1.7 if highlight else 0.8))
            alpha = float(series.get("alpha", 1.0 if highlight else 0.35))
            marker = series.get("marker", "o" if highlight else None)
            ms = float(series.get("ms", 3.6 if highlight else 0.0))

            ax.plot(
                x, y, color=color, lw=lw, alpha=alpha,
                marker=marker, ms=ms,
                label=series.get("label"),
                zorder=float(series.get("zorder", 4 if highlight else 2)),
            )

            yerr = series.get("yerr")
            if yerr is None and len(series_list) == 1:
                yerr = panel.get("yerr")
            if yerr is not None:
                ax.errorbar(
                    x, y, yerr=np.asarray(yerr, float), fmt="none",
                    ecolor=color, elinewidth=0.8, capsize=2.4,
                    alpha=alpha, zorder=2,
                )

        handles, labels = ax.get_legend_handles_labels()
        if handles and panel.get("legend", True):
            ax.legend(
                handles, labels, loc=panel.get("legend_loc", "upper right"),
                frameon=False, handlelength=1.4,
                ncol=int(panel.get("legend_ncol", 1)),
            )

        if panel.get("zero", True):
            ax.axhline(0.0, color=MUTED, lw=0.8, ls="--", zorder=1)

        for note in panel.get("annotations") or []:
            ax.annotate(
                str(note.get("text", "")),
                xy=(float(note["x"]), float(note["y"])),
                xytext=(0, float(note.get("dy", 7))),
                textcoords="offset points",
                ha=note.get("ha", "center"), va="bottom",
                fontsize=8.5, color=accent,
            )

        ax.set_xlabel(panel.get("xlabel") or "")
        if index == 0:
            ax.set_ylabel(panel.get("ylabel") or "相对变化 / %")
        else:
            ax.tick_params(axis="y", labelleft=False)

        if panel.get("title"):
            ax.set_title(
                f"({chr(ord('a') + index)}) {panel['title']}",
                loc="left", pad=4, fontsize=9.5, fontweight="bold",
                color="#1E293B",
            )

        _clean_axes(ax, grid_axis="y")
        ax.margins(x=0.10)
        axes.append(ax)

    return axes


def main():
    cid = "sensitivity_facets"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig = plt.figure(figsize=(7.6, 3.2), facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
