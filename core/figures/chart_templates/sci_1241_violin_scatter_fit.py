# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.15, .52, .82])
    return ["#907aca", "#66b5fc", "#25b96b"]


# 每组给出估读的（指标值，半宽）节点、等距直方图频数和稀疏尾部观测值。
# 轮廓用保形插值重建，点云由固定种子模拟，不代表原始观测。
panels = [
    (180, 239, 3, .5, [
        ([(0,32),(.018,30),(.095,10),(.15,3),(.35,1),(1.61,0)],
         [24,22,19,11,7,7,8,4,4,2,2,1], [1.24,1.34,1.46,1.51,1.61]),
        ([(0,32),(.05,31),(.36,11),(.6,7),(.93,6),(1.25,3),(2.1,2),(3.23,0)],
         [76,59,57,66,69,52,38,39,36,38,51,46,42,25,16,12], [3.14,3.23]),
        ([(0,31),(.08,32),(.64,17),(1.5,23),(2.04,19),(2.81,5),(3.3,0)],
         [23,17,12,18,19,22,32,37,21,22,24,15,9,6], [3.04,3.3])
    ]),
    (500.5, 238, 1.2, .2, [
        ([(0,32),(.01,30),(.055,5),(.1,1),(.25,.4),(1.035,0)],
         [16,12,10,7,10,8,4,3,3,4,1,1], [.69,.735,.78,.9,1.035]),
        ([(0,32),(.008,28),(.03,4),(.06,1),(.21,.3),(.885,0)],
         [13,12,10,8,6,4,3,4,4,3,2,4], [.625,.65,.885]),
        ([(0,32),(.012,29),(.07,4),(.12,1),(.45,.3),(1.215,0)],
         [6,1,3,0,2,4,2,0], [.965,1.215])
    ]),
    (818, 238.5, 2.5, .5, [
        ([(0,32),(.035,31),(.21,12),(.39,8),(.64,7),(1,4),(1.31,1),(2.18,0)],
         [63,62,31,23,38,42,48,29,21,16,10,12,6], [1.46,1.62,2.18]),
        ([(0,8),(.31,18),(.79,32),(1.12,30),(1.52,23),(2.04,7),(2.46,0)],
         [44,52,74,98,130,107,114,96,81,57,40,39,19,7], [2.32,2.46]),
        ([(0,7),(.36,12),(.88,27),(1.3,32),(1.95,12),(2.35,3),(2.67,0)],
         [9,9,18,46,40,43,50,47,33,29,14,10,5], [2.67])
    ]),
    (1114, 237.5, 5, 1, [
        ([(0,3),(.43,7),(1.04,27),(1.32,32),(2.04,6),(2.6,1),(3.79,0)],
         [10,11,19,41,86,103,84,55,33,15,8,5], [2.72,3.1,3.2,3.79]),
        ([(0,0),(.72,3),(1.97,22),(2.32,23),(3.14,32),(4.39,8),(5.34,0)],
         [0,1,5,17,30,51,64,82,61,48,67,81,116,115,88,60,48,31,20,12,6], [0,5.34]),
        ([(1.47,0),(2.21,5),(3.19,26),(3.91,32),(5.13,4),(5.46,0)],
         [0,0,0,0,0,0,3,6,10,10,13,23,29,23,29,37,34,30,19,16,6], [1.47,5.46])
    ])
]


def draw():
    fig = plt.figure(figsize=(1414/144, 777/144))
    rng = np.random.default_rng(8776)
    pal = colors()
    for i, (left, width, top, step, groups) in enumerate(panels):
        ax = fig.add_axes([left/1414, 143/777, width/1414, 530/777])
        unit = [145.7, 396, 180.5, 88.3][i]
        ax.set(xlim=(-.5,2.5), ylim=(-24/unit,506/unit), xticks=[0,1,2], xticklabels=[])
        ticks = np.arange(0, top+.01, step)
        ax.set_yticks(ticks, [f"{t:.0f}" if i==3 else f"{t:.1f}" for t in ticks], fontfamily="Arial")
        ax.tick_params(width=.85, length=3.4, labelsize=13.7, pad=3.4)
        for s in ax.spines.values():
            s.set_linewidth(.86)
        ax.set_title("指标" + "甲乙丙丁"[i], fontsize=16, pad=7, fontstyle="italic")
        if i == 0:
            ax.set_ylabel("信号表达水平", fontsize=17, labelpad=4)
        for j, (nodes, counts, tail) in enumerate(groups):
            levels, widths = np.array(nodes).T
            y = np.linspace(levels[0], levels[-1], 450)
            w = PchipInterpolator(levels, widths)(y)*3/width
            face = np.array(matplotlib.colors.to_rgb(pal[j]))*.80 + np.array([.13,.13,.13])
            ax.fill_betweenx(y,j-w,j+w,facecolor=face,edgecolor="#252525",linewidth=1.18)
            bins = np.repeat(np.arange(len(counts)), counts)
            vals = (bins + rng.random(len(bins))) * [.20,.05,.1 if j==0 else .16,.25][i]
            vals = np.r_[vals[(vals>=levels[0]) & (vals<=levels[-1])],tail]
            if i<2 or (i==2 and j==0):
                vals = np.r_[vals, np.zeros(35)]
            ax.scatter(j+rng.uniform(-.097,.097,len(vals)), vals, s=1.55, color="black",
                       alpha=.83, linewidths=0, zorder=3)
    fig.text(57/1414,1-86/777,"E", family="Arial", weight="bold",fontsize=31.5, va="center")
    legend = fig.add_axes([0,0,1,1],frameon=False)
    legend.set(xlim=(0,1414),ylim=(0,777))
    legend.axis("off")
    for x, label, color in zip([375,614,949], ["初始组","未响应组","响应组"],pal):
        legend.scatter([x],[86],s=535,c=[color],edgecolors="black",linewidths=1.3)
        legend.text(x+37,86,label,va="center",fontsize=17.3)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
