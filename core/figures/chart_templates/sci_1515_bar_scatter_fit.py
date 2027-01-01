# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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
    base = ["#dedede", "#aabcc9", "#89aaa3", "#edbf93",
            "#d6d6d6", "#ffd781", "#ebb483"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, len(base)))
    return base


# 由图估读，各组依次为柱高、向上误差和样本（横向错开位置、测量值）。
SERIES = [
    [(164, 10, [(0,204),(0,195),(8.5,186),(-8.5,183),(8.5,169),(-8.5,165),
               (8.5,158),(0,148),(0,137),(0,110)]),
     (163, 12, [(0,238),(0,192),(0,183),(8.5,171),(-8.5,165),(0,159),
               (8.5,157),(0,149),(0,113),(0,101)]),
     (137, 6, [(0,171),(8.5,149),(-8.5,144),(0,141),(8.5,138),(-8.5,135),
               (0,126),(-8.5,115),(8.5,115),(0,119)]),
     (95, 5, [(-4,110),(1,103),(8,101),(-8,98),(-4,99),(2,96),
              (8,93),(0,91),(2,79),(-2.5,73)])],
    [(151, 11, [(0,193),(0,186),(8.5,171),(0,167),(-8.5,165),(0,150),
                (-8.5,135),(8.5,132),(0,130),(0,89)]),
     (146, 14, [(0,216),(4,170),(-4,169),(8.5,152),(-8.5,150),(0,146),
                (-8.5,140),(8.5,133),(0,130),(0,76)]),
     (114, 6, [(0,146),(0,137),(-8.5,124),(0,121),(4,119),(8.5,117),
               (-8.5,115),(-8.5,105),(0,103),(8.5,104),(0,85)]),
     (90, 6, [(0,126),(3,115),(-3,112),(8.5,89),(3,85),(-8.5,83),
              (-3,78),(8.5,74),(-8.5,72),(3,71)])]
]


def draw_panel(fig, left, high, label, groups, colors):
    ax = fig.add_axes([left/958, 57/363, 154/958, 230.5/363])
    ax.set(xlim=(0, 154), ylim=(0, high), xticks=[], yticks=np.arange(0,251,50))
    for side in ("right", "top"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(1.35)
        ax.spines[side].set_capstyle("butt")
    ax.tick_params(axis="y", length=5.1, width=1.35, pad=3, labelsize=12.6)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    ax.set_ylabel(label + r" (mg dl$^{-1}$)", fontsize=12.4, labelpad=7)
    for i, (height, err, points) in enumerate(groups):
        center = 23.5 + i * 35.3
        ax.bar(center, height, width=22.3, color=colors[i], edgecolor='black', lw=.94)
        ax.vlines(center, height, height+err, color='black', lw=.94)
        ax.hlines(height+err, center-6.2, center+6.2, color='black', lw=.94)
        dx, values = np.array(points).T
        ax.scatter(center+dx, values, s=4.1**2, facecolor='white', edgecolor='black',
                   linewidth=.87, zorder=4)
    marks = ([(58.8,129.4,259,4),(94.1,129.4,186,2),(132,132,119,4)]
             if high == 280 else [(58.8,129.4,232,3),(94,94,162,1),(130,130,143,4)])
    for a,b,y,n in marks:
        if a != b:
            ax.hlines(y, a, b, color='black', linewidth=1.5)
        ax.text((a+b)/2, y, "*" * n, ha="center", va="center", fontsize=15.7,
                fontfamily="Arial", clip_on=False)


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(958/120, 363/120), dpi=120)
    draw_panel(fig, 171.5, 280, "系统甲测量浓度", SERIES[0], colors)
    draw_panel(fig, 519.2, 250, "系统乙测量浓度", SERIES[1], colors)
    for x, letter in zip([39.5,393.5,749.5], "ghi"):
        fig.text(x/958, 1-53/363, letter, fontsize=20, fontweight="black",
                 fontfamily="DejaVu Sans", color="#272727", va="center")
    for j, (top, h, name) in enumerate([(113,43,"对照组"),(175,42,"限量组"),(236,44,"联合调节组")]):
        fig.add_artist(Rectangle((748/958, 1-(top+h)/363), 170/958, h/363,
                                 transform=fig.transFigure, fc=colors[j+4], ec="none"))
        fig.text(833/958, 1-(top+h/2)/363, name, fontsize=12.3, ha="center", va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 保留原画布的外边距，避免紧裁取决于译文长度。
    fig.text(12/958, 12/363, " ", fontsize=1, ha="left", va="bottom")
    fig.text(946/958, 351/363, " ", fontsize=1, ha="right", va="top")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=12/120, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

