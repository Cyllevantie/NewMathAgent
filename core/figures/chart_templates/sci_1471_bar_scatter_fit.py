# -*- coding: utf-8 -*-
"""三个运行状态的配对比例。柱高和点位分别按原图刻度估读。"""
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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cm(.18), cm(.8)
    return "#7B7E7F", "#0095B0"


def draw():
    ink = "#231F20"
    colors = _resolve_colors()
    # 左侧两个状态共用主刻度，第三个状态独立使用右侧刻度。
    fig = plt.figure(figsize=(388/144, 430/144), dpi=144)
    left = fig.add_axes([132.5/388, 110/430, 99/388, 256/430])
    right = fig.add_axes([241/388, 110/430, 51.7/388, 256/430])
    for ax, xlim, ymax, side, ticks, names in (
        (left, (132.5, 231.5), 1, "left", [155, 207.5], ["活跃期", "平稳期"]),
        (right, (241, 292.7), .08, "right", [267], ["波动期"]),
    ):
        ax.set(xlim=xlim, ylim=(0, ymax))
        ax.spines[:].set_visible(False)
        for edge in (side, "bottom"):
            ax.spines[edge].set_visible(True)
            ax.spines[edge].set_color(ink)
            ax.spines[edge].set_linewidth(.65)
        ax.yaxis.set_ticks_position(side)
        vals = np.linspace(0, ymax, 5)
        ax.set_yticks(vals, ["0"] + [f"{v:.2f}" for v in vals[1:]], fontfamily="Arial")
        ax.set_xticks(ticks, names, rotation=45, ha="right", va="center", rotation_mode="anchor")
        ax.tick_params(axis="both", width=.65, length=5.5, colors=ink, labelsize=10.5, pad=4)
        ax.tick_params(axis="x", labelsize=8.9, pad=5)
    left.set_ylabel("状态占比", color=ink, fontsize=10.5, labelpad=6)

    # 每行是一对观测。重合的零值保留，不做横向扰动。
    groups = [
        (left, [145.2, 165], [.711, .242], [
            [.997, .467], [.842, .294], [.778, .249], [.696, .269],
            [.608, .211], [.585, .214], [.535, .171], [.531, .132]]),
        (left, [197.6, 217.6], [.255, .751], [
            [.000, .530], [.147, .707], [.206, .751], [.278, .730],
            [.293, .786], [.357, .784], [.382, .830], [.428, .865]]),
        (right, [256.5, 278.2], [.0204, 0], [
            [.0387, 0], [.0332, 0], [.0310, 0], [.0270, 0],
            [.0143, 0], [.0138, 0], [.0091, 0], [.000, 0]]),
    ]
    for ax, x, heights, pairs in groups:
        ax.bar(x, heights, width=10.9, color=colors, edgecolor=ink, linewidth=.65)
        ax.plot(x, np.array(pairs).T, color=ink, lw=.61, marker="o", ms=3.2,
                markeredgewidth=0, clip_on=False, zorder=4)

    for center, y in [(155, 1.039), (207.5, .905)]:
        left.plot([center-10, center+10], [y, y], color=ink, lw=.65,
                  clip_on=False, solid_capstyle="butt")
        left.text(center, y+.016, "****", fontfamily="Arial", fontsize=13,
                  color=ink, va="center", ha="center", clip_on=False)
    # 保留原始边距。
    fig.text(.001, .001, " ", fontsize=.1, va="bottom")
    fig.text(.999, .999, " ", fontsize=.1, ha="right", va="top")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

