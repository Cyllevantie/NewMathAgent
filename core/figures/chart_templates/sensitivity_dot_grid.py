# -*- coding: utf-8 -*-
"""敏感性点图小倍图：2×2 水平点图，逐面板比较各方案的指标值，红色虚线给出参照值。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

# ---------------------------------------------------------------- style
STYLE = {
    "figsize": (8.0, 5.07),
    "reference_color": "#EF4444",
    "grid_color": "#E2E8F0",
    "ink": "#334155",
    "dot_size": 33,
    "spine_width": 0.8,
    "grid_width": 0.55,
    "reference_width": 1.0,
    "reference_dashes": (4.3, 2.4),
    "layout": {
        "left": 0.243,
        "right": 0.955,
        "bottom": 0.140,
        "top": 0.879,
        "wspace": 0.55,
        "hspace": 0.295,
    },
}


def configure() -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [
                "Microsoft YaHei",
                "SimHei",
                "Noto Sans CJK SC",
                "PingFang SC",
                "DejaVu Sans",
            ],
            "axes.unicode_minus": False,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "font.size": 9.5,
            "axes.labelsize": 9.5,
            "xtick.labelsize": 9.0,
            "ytick.labelsize": 9.0,
            "axes.linewidth": STYLE["spine_width"],
            "xtick.major.width": 0.8,
            "ytick.major.width": 0.8,
            "legend.frameon": False,
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
        }
    )


def _decimals(ticks) -> int:
    """取能精确写出所有刻度值的最少小数位。"""
    ticks = np.asarray(ticks, float)
    for digits in range(1, 5):
        if np.allclose(ticks, np.round(ticks, digits), atol=1e-9):
            return digits
    return 4


def _panel(ax, panel, xlabel, highlight, color):
    labels = [str(v) for v in panel["labels"]]
    values = np.asarray(panel["values"], float)
    if values.ndim != 1 or values.size != len(labels):
        raise ValueError("labels 与 values 必须等长")
    reference = panel.get("reference")
    y = np.arange(values.size)

    lo, hi = float(values.min()), float(values.max())
    if reference is not None:
        lo, hi = min(lo, float(reference)), max(hi, float(reference))
    pad = 0.08 * ((hi - lo) or 1.0)
    ax.set_xlim(lo - pad, hi + pad)
    ax.set_ylim(values.size - 0.5, -0.5)

    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.xaxis.set_major_formatter(
        FormatStrFormatter(f"%.{_decimals(ax.get_xticks())}f")
    )

    ax.grid(axis="x", color=STYLE["grid_color"], linewidth=STYLE["grid_width"])
    ax.set_axisbelow(True)

    if reference is not None:
        ax.axvline(
            float(reference),
            color=STYLE["reference_color"],
            linewidth=STYLE["reference_width"],
            dashes=STYLE["reference_dashes"],
            zorder=2,
        )

    ax.scatter(
        values,
        y,
        s=STYLE["dot_size"],
        color=color,
        edgecolor="white",
        linewidth=0.5,
        zorder=3,
    )

    ax.set_yticks(y, labels)
    label_pt = mpl.rcParams["xtick.labelsize"] if len(labels) <= 6 else mpl.rcParams["xtick.labelsize"] * 0.9
    for idx, tick in enumerate(ax.get_yticklabels()):
        tick.set_fontsize(label_pt)
        if highlight is not None and idx == highlight:
            tick.set_fontweight("bold")

    ax.set_xlabel(xlabel)
    ax.tick_params(axis="y", length=3.2, width=0.8, color=STYLE["ink"], pad=4)
    ax.tick_params(axis="x", length=3.2, width=0.8, color=STYLE["ink"], pad=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])


def draw(fig, data, *, xlabel=None, ncols=2, highlight=0, colors=None):
    if not isinstance(data, dict) or not data.get("panels"):
        raise ValueError("data 必须包含非空的 panels 列表")
    panels = list(data["panels"])
    ncols = max(1, int(ncols))
    nrows = int(np.ceil(len(panels) / ncols))

    layout = dict(STYLE["layout"])
    for key in ("left", "right", "bottom", "top", "wspace", "hspace"):
        value = data.get(key)
        if value is not None:
            layout[key] = float(value)

    grid = fig.add_gridspec(
        nrows,
        ncols,
        left=layout["left"],
        right=layout["right"],
        bottom=layout["bottom"],
        top=layout["top"],
        wspace=layout["wspace"],
        hspace=layout["hspace"],
    )

    default_label = xlabel if xlabel is not None else data.get("xlabel", "折外平均秩相关")

    shared = {}
    for idx, panel in enumerate(panels):
        row, col = divmod(idx, ncols)
        labels = [str(v) for v in panel.get("labels") or []]
        first = panels[row * ncols]
        same = labels == [str(v) for v in first.get("labels") or []]
        shared_row = col and same and row in shared

        ax = fig.add_subplot(
            grid[row, col], **({"sharey": shared[row]} if shared_row else {})
        )
        if col == 0:
            shared[row] = ax

        panel_color = panel.get("color") or (
            colors[idx] if colors and idx < len(colors) else PALETTE[idx % len(PALETTE)]
        )
        _panel(ax, panel, panel.get("xlabel", default_label), highlight, panel_color)

        if shared_row:
            ax.tick_params(axis="y", labelleft=False)

    for idx in range(len(panels), nrows * ncols):
        fig.add_subplot(grid[idx // ncols, idx % ncols]).set_axis_off()


def demo_data():
    rng = np.random.default_rng(42)
    base = np.array([0.7420, 0.7468, 0.7506, 0.7479, 0.7441, 0.7186])
    panels = []
    refs = [0.7400, 0.7440, 0.7350, 0.7410]
    for k in range(4):
        vals = base + rng.normal(0.0, 0.006, size=base.size)
        panels.append(
            {
                "labels": [f"方案 {i}" for i in range(1, 7)],
                "values": [round(float(v), 4) for v in vals],
                "reference": refs[k],
            }
        )
    return {"xlabel": "折外平均秩相关", "panels": panels}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())

    cid = "sensitivity_dot_grid"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
