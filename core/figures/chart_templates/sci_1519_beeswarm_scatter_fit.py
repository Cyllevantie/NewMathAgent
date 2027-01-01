# -*- coding: utf-8 -*-
"""四个时间点的信号强度。示例分布按参考图的蜂群轮廓重建。"""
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


def marker_color():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        return get_palette("auto")[0]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.45)
    return "#f62200"


# 各时间点的局部半宽（以分段纵轴上的位置为节点）。
PROFILES = [
    [(160,0),(175,0),(191,3),(200,0),(212,3),(222,1),(238,4),
     (251,5),(266,8),(280,6),(294,3),(300,0)],
    [(149,0),(169,1),(181,3),(189,0),(201,4),(216,7),(230,4),
     (237,6),(243,4),(256,9),(270,7),(284,6),(291,5),(296,0),(303,0)],
    [(149,0),(164,0),(181,2),(201,3),(214,1),(223,5),(232,1),
     (245,3),(253,9),(257,4),(264,2),(276,4),(290,3),(299,0)],
    [(149,0),(160,0),(178,2),(192,2),(200,0),(209,5),(222,3),
     (238,2),(252,4),(262,1),(275,8),(282,6),(292,8),(297,4),(302,0)],
]
UPPER = [[116,123,126,130,132,133], [115,121,125,128,131,133],
         [113,119,122,125,128,131,133], [104,111,115,119,123,126,129,132,133]]


def swarm(ax, center, index, color, rng):
    y, width = np.array(PROFILES[index]).T
    points = []
    for row in np.arange(y[0], y[-1], 3.05):
        if index == 3 and 150 < row < 158:
            continue
        if index == 1 and 296 < row < 302:
            continue
        w = max(0, np.interp(row, y, width) + rng.normal(0, 0.65))
        count = 1 + int(round(w / 1.75))
        for dx in (np.linspace(-w,w,count) if count > 1 else [0]):
            points.append((center+dx+rng.normal(0,.48), row+rng.normal(0,.8)))
    points.append((center, y[-1]))
    for row in UPPER[index]:
        w = max(0, (2,5,6,8)[index] * ((row-103)/30)**4)
        count = 1 + round(w/2)
        for dx in (np.linspace(-w,w,count) if count > 1 else [0]):
            points.append((center+dx+rng.normal(0,.28), row+rng.normal(0,.48)))
    rng.shuffle(points)
    ax.scatter(*np.array(points).T, s=3.1**2, facecolors=color,
               edgecolors="#301509", linewidths=.26, zorder=2)


def main():
    fig = plt.figure(figsize=(385/120,395/120), dpi=240)
    ax = fig.add_axes([0,0,1,1], xlim=(0,385), ylim=(395,0))
    ax.set_axis_off()

    def line(x1,y1,x2,y2,width=2):
        ax.plot([x1,x2],[y1,y2],color="black",lw=width*.6,
                solid_capstyle="butt",zorder=3)

    def label(x,y,txt,size=20,**opts):
        ax.text(x,y,txt,fontsize=size*.6,ha="center",va="center",**opts)

    label(44,51,"I",32,weight="bold",fontfamily="DejaVu Sans")
    label(74,201,r"信号强度变化率 ($\Delta F/F_0$)",20,rotation=90)
    label(333,212,r"信号频率 (分钟$^{-1}$)",20,rotation=90)
    line(150,96,150,134)
    line(150,147,150,312)
    line(144,311.7,293,311.7)
    for y in [134,147]:
        line(142.5,y,158,y)
    for y,t in [(107.5,"2"),(128,"1"),(147,"0.8"),(188.5,"0.6"),
                (229.5,"0.4"),(270.5,"0.2"),(311,"0")]:
        if y not in (147,311):
            line(143.8,y,150,y)
        label(123 if "." in t else 131,y-1,t,18.5)

    rng = np.random.default_rng(9070)
    color = marker_color()
    for i,(x,mean) in enumerate(zip([172,205,238,271],[245.5,230.5,218.5,221])):
        swarm(ax,x,i,color,rng)
        line(x,312,x,318)
        label(x-8,339,f"{[40,60,70,80][i]}天",15.6,rotation=45)
        line(x-13.6,mean,x+13.6,mean)
        line(x,mean-3.2,x,mean+3.2,1.6)
        for y in (mean-3.2,mean+3.2):
            line(x-6,y,x+6,y,1.6)
    line(171.5,102.5,205.5,102.5,1)
    line(204.5,76.5,238.5,76.5,1)
    label(193,89,"<0.0001",19)
    label(222,64,"0.0182",19)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

