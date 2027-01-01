# -*- coding: utf-8 -*-
"""双工况消耗量比较。数值按参考图的位置估读。"""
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(2)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.24, .78])
    return ["#A7A9AC", "#EAB78F"]


def main():
    # 横坐标沿用原图的排版单位，纵坐标用每周消耗量。
    ink = "#231F20"
    colors = _resolve_colors()
    fig = plt.figure(figsize=(537/144 - .2, 527/144 - .2))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(14.4, 522.6), ylim=(-67.6/16.67, 430.6/16.67))
    ax.set_axis_off()

    def line(x, y, width=.72):
        ax.plot(x, y, color=ink, lw=width, solid_capstyle="butt", zorder=3)

    def label(x, y, s, size=12, **kwargs):
        ax.text(x, y, s, fontsize=size, color=ink, ha="center", va="center", **kwargs)

    for origin, end, ticks in [(140.3, 256, [198.2]), (283.1, 485, [345.2, 448.9])]:
        line([origin, origin, end], [20, 0, 0])
        for value in range(0, 21, 5):
            line([origin-16.5, origin], [value, value], .65)
            if origin < 200 and value != 10:
                label(106 if value < 10 else 99, value, str(value), 12.5, family="Arial")
        for x in ticks:
            line([x, x], [0, -.66], .65)

    label(55, 10, r"系统物料消耗量（克·周$^{-1}$）", 12, rotation=90)
    label(210, 23.7, "常规组")
    label(394, 23.7, "强化组")
    for x, s in zip([198, 345, 449], ["基料", "基料", "强化料"]):
        label(x, -1.87, s)

    control = np.array([18.90, 11.30, 7.91])
    paired = np.array([[.88, 18.24], [1.36, 17.65], [1.19, 15.42]])
    for i, (x, height, center, err) in enumerate([
        (200.3, 12.71, 12.77, 3.25), (343.9, 1.14, 1.20, .15),
        (449, 17.10, 17.16, .86)
    ]):
        ax.bar(x, height, width=67.7, color=colors[min(i, 1)], edgecolor=ink, lw=.75)
        ax.errorbar([x-.5], [center], yerr=[err], fmt="none", ecolor=ink,
                    elinewidth=.75, capsize=8.75, capthick=.75, zorder=4)

    for row in paired:
        line([343.3, 448.8], row, .8)
    for x, samples in zip([199.8, 343.3, 448.8], [control, *paired.T]):
        ax.scatter(np.full(len(samples), x), samples, s=37, linewidths=.8,
                   edgecolors=ink, facecolors="none", zorder=5)

    line([351, 351, 448, 448.9], [11.1, 21.17, 21.17, 19.36], .64)
    label(401, 21.46, "**", 13, family="Arial", weight="bold")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

