# -*- coding: utf-8 -*-
"""两种工况下的调整效率。各次测量及其误差范围由示意图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.78), cmap(.15)
    return "#d5c9e2", "#53009c"


DAYS = [0, 1, 2, 3, 4, 5, 6, 9]
# 每列对应一天，每个观测值的横向偏移仅用于分开重叠点。
SAMPLES = np.array([
    [0, 0, 0, 0, 0],
    [0, 0, .695, .75, 1.34],
    [0, .45, .91, 1.23, 1.585],
    [0, .80, 1.13, 2.305, 3.305],
    [0, .755, .815, .99, 1.04],
    [0, .14, .53, .63, .82],
    [0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0],
]).T
ZERO_SHIFT = [-7, 7, -3.5, 3.5, 0]
SHIFTS = [ZERO_SHIFT, [-7, 7, -7, 7, 0], [0]*5, [0, 0, 0, 0, -.7],
          [0, 7.2, -7.2, 7.2, -7.2], [0]*5, ZERO_SHIFT, ZERO_SHIFT]


def draw():
    fill, edge = _resolve_colors()
    unit = .6
    fig = plt.figure(figsize=(754/120, 565/120), dpi=120)
    canvas = fig.add_axes([12/754, 12/565, 730/754, 541/565])
    canvas.set(xlim=(12, 742), ylim=(553, 12))
    canvas.set_axis_off()

    def label(x, y, string, size, **kw):
        canvas.text(x, y, string, ha="center", va="center", fontsize=size*unit, **kw)

    label(52, 53, "C", 35, fontweight="bold", fontfamily="Arial")
    label(432, 509, "时间（天）", 24)
    label(86, 291, "信号调整效率（%）\n系统乙的目标位置", 23,
          rotation=90, linespacing=1.02)
    for i, (left, right, first, title) in enumerate([
        (152, 429.5, 173.2, "定向调整组"),
        (436.5, 714, 462.9, "非定向调整组")
    ]):
        canvas.plot([left+12.3+6*i, left+264.7+6*i], [111, 111],
                    color="#4b4d51", lw=1.5*unit)
        label(left+144.5, 90, title, 23, color="#4b4d51")
        ax = fig.add_axes([left/754, 107.5/565, (right-left)/754, 356/565])
        ax.patch.set_visible(False)
        ax.set(xlim=(0, right-left), ylim=(0, 3.5))
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines["left"].set_visible(i == 0)
        ax.spines[:].set_linewidth(1.85*unit)
        x = first-left + np.arange(len(DAYS))*32.66
        ax.set_xticks(x, DAYS)
        ax.set_yticks([0, 1, 2, 3] if i == 0 else [])
        ax.tick_params(length=7.7*unit, width=1.8*unit, pad=5*unit,
                       labelsize=26*unit)
        for tick in ax.get_xticklabels()+ax.get_yticklabels():
            tick.set_fontfamily("Arial")

        obs = SAMPLES.copy() if not i else np.zeros_like(SAMPLES)
        if not i:
            means = obs.mean(axis=0)[1:6]
            ax.bar(x[1:6], means, width=19.5, color=fill, edgecolor=edge,
                   linewidth=1.55*unit, zorder=2)
            upper = np.array([1.125, 1.46, 2.81, 1.14, .77])
            ax.vlines(x[1:6], means, upper, color="#333538", lw=1.65*unit)
            ax.hlines(upper, x[1:6]-6, x[1:6]+6, color="#333538", lw=1.65*unit)
        else:
            obs[:, -1] = [.016, .013, .006, 0, 0]
        for j, center in enumerate(x):
            offset = SHIFTS[j] if not i else (ZERO_SHIFT if j < 7 else [7, 4, 1, -3, 0])
            ax.scatter(center + np.array(offset), obs[:, j], s=(7.25*unit)**2,
                       facecolors="white", edgecolors=edge, linewidths=unit,
                       zorder=4, clip_on=False)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.getenv("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

