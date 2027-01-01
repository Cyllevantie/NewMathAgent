# -*- coding: utf-8 -*-
"""阶段划分时序图：一条时序曲线 + 阶段底色、顶部区间括号与转折线。"""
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
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.5
plt.rcParams["ytick.labelsize"] = 9.5
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"

INK = "#1F2937"
LINE = "#334155"
GRID = "#E2E8F0"


def phase_timeline(
    ax,
    x,
    y,
    phases,
    *,
    xlabel=None,
    ylabel=None,
    reference=None,
    transition=None,
    colors=None,
):
    """One series with shaded phases, top brackets and a regime transition."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if x.size != y.size or x.size < 2:
        raise ValueError("x/y 必须等长且至少两个点")

    palette = list(colors or [PALETTE[i % len(PALETTE)] for i in range(4)])
    ax.plot(x, y, color=PALETTE[0], lw=1.6, zorder=3)

    ymin, ymax = float(np.nanmin(y)), float(np.nanmax(y))
    pad = 0.08 * (ymax - ymin or 1.0)
    bracket_y = ymax + 1.4 * pad

    for index, phase in enumerate(phases or []):
        try:
            start, end = float(phase["start"]), float(phase["end"])
        except (KeyError, TypeError, ValueError):
            continue
        ax.axvspan(
            start,
            end,
            color=palette[index % len(palette)],
            alpha=0.35,
            lw=0,
            zorder=0,
        )
        if phase.get("label"):
            ax.annotate(
                "",
                xy=(end, bracket_y),
                xytext=(start, bracket_y),
                arrowprops={"arrowstyle": "<->", "color": LINE, "lw": 0.8},
                annotation_clip=False,
            )
            ax.text(
                (start + end) / 2.0,
                bracket_y,
                str(phase["label"]),
                ha="center",
                va="bottom",
                fontsize=9.0,
                color=INK,
                clip_on=False,
            )

    ref_value, ref_label = None, None
    if isinstance(reference, dict):
        ref_value = reference.get("value")
        ref_label = reference.get("label")
    elif reference is not None:
        ref_value = reference

    if ref_value is not None:
        ax.axhline(
            float(ref_value),
            color=PALETTE[2 % len(PALETTE)],
            lw=1.0,
            ls="--",
            label=str(ref_label) if ref_label else None,
            zorder=2,
        )

    if isinstance(transition, dict) and transition.get("x") is not None:
        tx = float(transition["x"])
        ax.axvline(tx, color=PALETTE[3 % len(PALETTE)], lw=1.0, ls="--", zorder=2)
        if transition.get("label"):
            ax.text(
                tx,
                ymin - 0.6 * pad,
                str(transition["label"]),
                color=PALETTE[3 % len(PALETTE)],
                fontsize=9.0,
                ha="left",
                va="top",
            )

    ax.set_xlabel(xlabel or "")
    ax.set_ylabel(ylabel or "")
    ax.set_ylim(ymin - pad, bracket_y + 1.0 * pad)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(LINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=LINE, width=0.8)

    if ref_label:
        ax.legend(loc="best", frameon=False, fontsize=9.0)
    return ax


def demo_data():
    rng = np.random.default_rng(42)
    t = np.linspace(0.0, 4.0, 80)
    y = 50.0 - 22.0 * np.exp(-t / 0.7)
    y = y + rng.normal(0.0, 0.25, size=t.size)
    return {
        "x": t,
        "y": y,
        "phases": [
            {"start": 0.0, "end": 2.0, "label": "预热平衡"},
            {"start": 2.0, "end": 4.0, "label": "恒温干燥"},
        ],
        "reference": {"value": 50.0, "label": "恒温参考值 50 °C"},
        "transition": {"x": 2.0, "label": "t = 2.00 h"},
        "xlabel": "时间 / h",
        "ylabel": "环境温度 / °C",
    }


def main():
    data = demo_data()
    fig = plt.figure(figsize=(8.0, 4.2), facecolor="#FFFFFF")
    ax = fig.add_axes([0.10, 0.16, 0.84, 0.76])
    ax.set_facecolor("#FFFFFF")

    phase_timeline(
        ax,
        data["x"],
        data["y"],
        data["phases"],
        xlabel=data["xlabel"],
        ylabel=data["ylabel"],
        reference=data["reference"],
        transition=data["transition"],
    )

    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else "phase_timeline.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
