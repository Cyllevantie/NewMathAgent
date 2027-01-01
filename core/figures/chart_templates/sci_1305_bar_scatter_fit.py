# -*- coding: utf-8 -*-
"""四组均值、误差与单次测量。数据及散点横向偏移按参考图估读。"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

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
        return [palette[i % len(palette)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.13, .83, 4))
    return ["#000000"] * 4


# 每组依次为均值、误差、观测值与对应的水平位移
GROUPS = [
    (21.5, 3.1, [41.9,36.2,29.0,28.7,28.3,26.8,26.2,19.2,16.7,12.8,8.0,7.1,2.9],
     [0,0,0,-12,23,12,-23,12,0,0,-6,5,0]),
    (48.5, 5.2, [83.4,81.8,68.7,62.4,54.4,53.1,46.0,40.4,39.2,37.2,30.9,30.6,29.9,22.2],
     [11,-12,0,0,11,-12,0,0,23,0,-23,23,0,0]),
    (44.2, 5.3, [68.7,53.1,51.2,44.3,33.1,30.5,29.0], [0,-9,10,0,-9,10,-9]),
    (67.2, 5.0, [88.8,76.0,71.0,69.4,58.8,58.0,49.9], [0,0,-9,9,-9,9,0])
]


def main():
    fig = plt.figure(figsize=(560/120, 845/120), dpi=120)
    ax = fig.add_axes([0, 0, 1, 1])
    scale = 257/90
    ax.set(xlim=(0, 560), ylim=((536.3-845)/scale, 536.3/scale))
    ax.set_axis_off()

    def height(row):
        return (536.3-row)/scale

    def label(x, row, value, size, **kwargs):
        ax.text(x, height(row), value, fontsize=size*.6, va=kwargs.pop("va", "center"),
                ha=kwargs.pop("ha", "center"), **kwargs)

    def line(x1, x2, y, width=1.8):
        ax.plot([x1, x2], [y, y], color="black", lw=.6*width, solid_capstyle="butt")

    ax.plot([185,185], [0,90], color="black", lw=1.32)
    for y in [0,30,60,90]:
        line(172.5, 519.5 if y == 0 else 185, y, 2.2)
        label(169, 536.3-y*scale, str(y), 46, family="Arial", ha="right")
    label(92, 408, "信号强度（单位/毫升）", 41, rotation=90)
    label(65, 65, "K", 64, family="Arial", weight="bold")
    label(349, 160, "指标17A", 44)

    for i, (color, group) in enumerate(zip(_resolve_colors(), GROUPS)):
        x = 225.5 + 83.2*i
        mean, error, values, offsets = group
        ax.bar(x, mean, width=52.8, facecolor="white", edgecolor=color, lw=1.32)
        ax.errorbar(x, mean, yerr=error, fmt="none", ecolor=color,
                    elinewidth=1.3, capsize=8, capthick=1.3)
        ax.scatter(x+np.asarray(offsets), values, s=50, c=[color], lw=0, zorder=4)
        ax.plot([x+1,x+1], [0,-12.5/scale], lw=1.32, color="black", solid_capstyle="butt")
        label(x, 551, ("对照组","干预处理组")[i%2], 39, rotation=90, va="top") 

    for start, end, row, stars in [(230.8,468,222,3),(230.3,387.5,249,1),
                                   (396.5,469,249.3,1),(230.8,303.3,278,3)]:
        line(start, end, height(row))
        label((start+end)/2, row+2, "*"*stars, 53, family="Arial", weight="bold")
    for start, end, title in [(199,335,"工况甲"), (366.5,502.2,"工况乙")]:
        line(start, end, height(755.5))
        label((start+end)/2, 785, title, 36)

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
