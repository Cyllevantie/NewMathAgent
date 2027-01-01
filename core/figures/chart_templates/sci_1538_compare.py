# -*- coding: utf-8 -*-
"""三组指标在两小时后的变化倍数。点估计与误差端点根据原图读数近似还原。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.15, .50, .85])
    return ["#007FFF", "#FF8000", "#969696"]


def main():
    colors = _resolve_colors()
    width, height = 941, 754
    unit = .48
    fig = plt.figure(figsize=(width * unit / 72, height * unit / 72))
    ax = fig.add_axes([282 / width, 180 / height, 614.5 / width, 450.5 / height])
    ax.set_xlim(0, 10)
    ax.set_yscale("log")
    ax.set_ylim(np.exp(-225 / 247), np.exp(225.5 / 247))
    ax.set_yticks([.5, .75, 1, 1.5, 2], ["0.5", "0.75", "1", "1.5", "2"])
    ax.set_xticks(np.arange(11), [""] + ["1", "2", "3"] * 3 + [""])
    ax.minorticks_off()
    ax.tick_params(width=6.2 * unit, length=11.5 * unit, pad=7 * unit, labelsize=52 * unit)
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set_family(["Arial", "DejaVu Sans"])
    ax.spines[["top", "right"]].set_visible(False)
    for side in ["bottom", "left"]:
        ax.spines[side].set_linewidth(6.2 * unit)
    ax.axhline(1, color="#CDCDCD", lw=6.2 * unit, ls=(0, (2.73, 2.05)), zorder=0)

    # 各行依次为中心估计、误差下限、误差上限，纵坐标按对数刻度换算。
    values = np.array([
        [.579, .560, .600], [.596, .577, .616], [.457, .427, .488],
        [.990, .895, 1.086], [1.026, .949, 1.103], [1.014, .863, 1.166],
        [.869, .816, .926], [.810, .765, .858], [.888, .826, .955]
    ])
    for index, color in enumerate(colors):
        start = index * 3
        center, low, high = values[start:start+3].T
        ax.errorbar(np.arange(1, 4) + start, center, yerr=[center - low, high - center],
                    fmt="s", ms=20.5 * unit, mew=0, color=color,
                    capsize=4.6 * unit, elinewidth=3 * unit)
        # 单独设置端帽粗细，避免方形标记的边缘加宽。
        for cap in ax.containers[-1].lines[1]:
            cap.set_markeredgewidth(3 * unit)

    def label(x, y, string, size, color="black", weight="normal", rotation=0, numeric=False):
        options = {"family": ["Arial", "DejaVu Sans"]} if numeric else {}
        fig.text(x / width, 1 - y / height, string, fontsize=size * unit,
                 color=color, weight=weight, ha="center", va="center", rotation=rotation, **options)

    def stroke(x0, x1, y, thickness):
        fig.add_artist(plt.Line2D([x0 / width, x1 / width], [1 - y / height] * 2,
                                 transform=fig.transFigure, color="black", lw=thickness * unit,
                                 solid_capstyle="butt"))

    label(58, 85, "E", 64, weight="bold", numeric=True)
    label(605, 68, "2 小时", 55, weight="bold")
    label(111, 334, "变化倍数", 55, rotation=90)
    label(184, 613, "重复测量", 44)
    for i, (group, ratio, x) in enumerate(zip(["频率", "振幅", "时长"], ["0.54", "1.01", "0.86"], [389, 584, 770])):
        group_x = 410.5 + 186.2 * i
        stroke(group_x - 83.3, group_x + 83.3, 650.8, 6.2)
        label(group_x + 5, 688, group, 45, colors[i], "bold")
        label(x, 177 if i == 0 else 180, ratio, 52, colors[i], numeric=True)
    stroke(635, 661, 178, 6.5)
    for x in [454.5, 841.5]:
        stroke(x - 3.25, x + 3.25, 157, 30)
        fig.add_artist(Polygon([(a / width, 1 - b / height) for a, b in
                                [(x - 13, 171.5), (x + 13, 171.5), (x, 197)]],
                               transform=fig.transFigure, color="black", lw=0))
    fig.text(15 / width, 15 / height, " ", fontsize=1, va="bottom")
    fig.text(1 - 15 / width, 1 - 15 / height, " ", fontsize=1, ha="right", va="top")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.1, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

