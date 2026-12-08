# -*- coding: utf-8 -*-
"""敏感性点图：一组方案在单一指标上的水平点图，红线给出参照值。"""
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
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D71"
NAME = "敏感性点图"
STYLE = {
    "figsize": (5.4, 3.8),
    "dot_color": "#1D4ED8",
    "reference_color": "#EF4444",
    "grid_color": "#E2E8F0",
    "ink": "#1F2937",
    "dot_size": 33,
    "spine_width": 0.8,
    "grid_width": 0.55,
    "reference_width": 1.0,
    "reference_dashes": (4.3, 2.4),
    "axes_rect": [0.285, 0.155, 0.665, 0.790],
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


def _decimals(ticks) -> int:
    ticks = np.asarray(ticks, float)
    for digits in range(2, 5):
        if np.allclose(ticks, np.round(ticks, digits), atol=1e-9):
            return digits
    return 4


def draw(fig, data, *, xlabel=None, highlight=None):
    labels = [str(v) for v in data["labels"]]
    values = np.asarray(data["values"], float)
    if values.ndim != 1 or values.size != len(labels):
        raise ValueError("labels 与 values 必须等长")
    reference = data.get("reference")
    y = np.arange(values.size)

    ax = fig.add_axes(STYLE["axes_rect"])
    lo, hi = float(values.min()), float(values.max())
    if reference is not None:
        lo, hi = min(lo, float(reference)), max(hi, float(reference))
    pad = 0.08 * ((hi - lo) or 1.0)
    ax.set_xlim(lo - pad, hi + pad)
    ax.set_ylim(values.size - 0.5, -0.5)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.xaxis.set_major_formatter(
        FormatStrFormatter(f"%.{_decimals(ax.get_xticks())}f"))

    ax.grid(axis="x", color=STYLE["grid_color"], linewidth=STYLE["grid_width"])
    ax.set_axisbelow(True)
    if reference is not None:
        ax.axvline(float(reference), color=STYLE["reference_color"],
                   linewidth=STYLE["reference_width"],
                   dashes=STYLE["reference_dashes"], zorder=2)
    ax.scatter(values, y, s=STYLE["dot_size"], color=STYLE["dot_color"],
               edgecolor="white", linewidth=0.5, zorder=3)
    ax.set_yticks(y, labels)
    for idx, tick in enumerate(ax.get_yticklabels()):
        tick.set_fontsize(mpl.rcParams["ytick.labelsize"])
        if highlight is not None and idx == highlight:
            tick.set_fontweight("bold")
    unit = str(data.get("unit") or "")
    fallback = ctx.L("metric_value") + (f" / {unit}" if unit else "")
    ax.set_xlabel(xlabel or data.get("xlabel") or fallback)
    ax.tick_params(axis="y", length=3.2, width=0.8, color=STYLE["ink"], pad=4)
    ax.tick_params(axis="x", length=3.2, width=0.8, color=STYLE["ink"], pad=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])
    return ax


def demo_data():
    return {
        # 示例：完整样本 / 剔除含缺失样本 / 剔除含异常样本 / 剔除重复样本 …
        "labels": [f"方案 {i}" for i in range(1, 7)],
        "values": [0.7420, 0.7468, 0.7506, 0.7479, 0.7441, 0.7186],
        "reference": 0.7400,
        "xlabel": "折外平均秩相关",
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data(), highlight=0)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
