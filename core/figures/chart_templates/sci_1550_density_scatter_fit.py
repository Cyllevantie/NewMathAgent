# -*- coding: utf-8 -*-
"""分组信号分布。纵轴分两段显示，观测值由原图估读。"""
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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return p[0], p[1 % len(p)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.23), cmap(.74)
    return "#808080", "#C06000"


# 每组记录名称、样本量、横线的对数高度、组内水平偏移和检出值的十进对数。
GROUPS = [
    ("对照组", 22, 4.96,
     [12,-12,-25,25,-15,15,-5,5,25,-25,15,-15,5,-5,0,0,0],
     [5.98,5.80,5.58,5.58,5.40,5.40,5.37,5.37,5.21,5.01,4.96,4.93,4.92,4.90,4.28,3.52,3.18]),
    ("标准方案", 23, 5.01,
     [12,-12,25,-25,15,-15,5,-5,25,-25,17,-18,10,-11,3,-4,0,0],
     [5.71,5.65,5.49,5.46,5.38,5.28,5.19,5.14,5.10,5.05,5.05,5.01,4.96,4.93,4.73,4.69,4.41,4.01]),
    ("方案一", 21, 4.97,
     [12,-12,25,-25,15,-15,5,-5,-25,25,15,-15,5,-4,12,-12,0],
     [5.88,5.63,5.44,5.40,5.33,5.24,5.22,5.17,5.03,5.03,5.00,4.94,4.91,4.70,4.45,4.26,3.14]),
    ("方案二", 22, 4.94,
     [12,-12,25,-25,15,-15,5,-5,25,-25,17,-18,10,-11,-4,3,0],
     [5.79,5.73,5.44,5.23,5.21,5.19,5.19,5.14,5.12,5.05,5.05,4.82,4.75,4.73,4.66,4.66,3.97]),
    ("方案三", 21, 5.04,
     [25,-25,15,-15,5,-5,25,-25,-18,17,10,-11,-4,3,12,-12,0,0],
     [5.54,5.51,5.46,5.42,5.33,5.23,5.19,5.14,5.12,5.12,5.05,4.89,4.82,4.82,4.25,4.11,3.48,3.00]),
]


def draw():
    unit = .6
    fig = plt.figure(figsize=(707*unit/72, 514*unit/72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0,707), ylim=(514,0))
    ax.set_axis_off()

    def line(xs, ys, width=1):
        ax.plot(xs, ys, color="black", lw=unit*width, solid_capstyle="butt")

    def label(x, y, text, size=20, **kwargs):
        ax.text(x, y, text, ha=kwargs.pop("ha","center"), va="center",
                fontsize=unit*size, **kwargs)

    def upper(log_value):
        return 73.5 + (8-np.asarray(log_value))*43.35

    def lower(log_value):
        return 366.5 - np.asarray(log_value)*18.1

    line([175,175], [73.5,upper(3)])
    line([167.5,182.5], [upper(3)]*2)
    line([175,175], [lower(3),366.5])
    line([162,665], [366.5]*2)
    for scale, ticks, major in [(upper, range(3,8), [4,6,8]), (lower, range(3), [0,1,2,3])]:
        for n in ticks:
            for k in [2,4,6,10]:
                line([168,175], [scale(n+np.log10(k))]*2)
        for n in major:
            y = scale(n)
            line([162,175], [y]*2)
            label(147,y+1,"10",18.5,ha="right",fontfamily="DejaVu Sans")
            label(156,y-7,str(n),12.8,ha="right",fontfamily="DejaVu Sans")

    ax.scatter(np.arange(175,664,8.92), np.full(55,lower(3)), s=(3.65*unit)**2,
               c="black", linewidths=0)
    label(647,328,"检出限",17.5)
    label(50,51,"乙",29,weight="bold")
    label(85,219,"每个采样单元的\n信号拷贝数",20,rotation=90,linespacing=1.22)
    control, treatment = colors()
    for i,(name,total,level,jitter,logs) in enumerate(GROUPS):
        x = 236 + 91.45*i
        n = len(logs)
        below = total - n
        line([x,x],[366.5,379])
        line([x-30.6,x+30.6],[upper(level)]*2,2)
        ax.scatter(x+np.r_[jitter,np.linspace(-24.5,24.5,below)],
                   np.r_[upper(logs),np.full(below,lower(0))],
                   s=(unit*11.9)**2,facecolors="none",linewidths=2*unit,
                   edgecolors=treatment if i else control,zorder=3)
        if i:
            label(x,61,"不显著",18)
        label(x,84,f"{100*n/total:.1f}%",20.4)
        label(x,107,f"{n}/{total}",20.4)
        label(x+6,391,name,20,ha="right",rotation=45,rotation_mode="anchor")
    line([301.7,639],[449.5]*2,2)
    label(470,466,"目标信号干预组",19)
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

