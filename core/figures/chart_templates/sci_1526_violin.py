# -*- coding: utf-8 -*-
"""十组单位采样点的指标数分布，按图示近似重建密度及分位数。"""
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
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(10)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08, .95, 10))
    return ["#f8fcff", "#dfedf7", "#c5dded", "#91bed5", "#5ca8d4",
            "#3384b7", "#196aa6", "#044c8a", "#042b59", "#1b222c"]


# 各组分布的高度、半宽控制点，使用原画布坐标，向下为正。
profiles = [
    [(283,0),(312,1),(321,4),(329,13),(339,23),(345,24.5),(365,17),(380,16),(401,9),(420,9),(465,1),(541,0)],
    [(276,0),(302,2),(322,6),(347,17),(360,17.5),(376,18),(410,11),(445,7),(481,1),(549,0)],
    [(282,0),(329,1),(346,4),(371,18),(393,19.5),(418,17.5),(434,14.5),(466,2),(486,1),(540,0)],
    [(342,0),(372,2),(381,6),(389,13),(402,26),(414,36),(425,31),(448,11),(468,3),(483,1),(538,0)],
    [(168,0),(236,1),(258,2.5),(293,7),(329,10),(360,10),(390,8),(430,9),(450,8),(488,2),(521,.5),(567,0)],
    [(126,0),(222,1),(244,3),(302,12.5),(328,13.5),(348,12.5),(380,8.5),(436,2),(461,1),(558,0)],
    [(187,0),(237,2),(280,4.5),(324,3),(349,8),(378,19),(388,19.5),(407,16.5),(422,13.5),(453,2),(469,.5),(494,0)],
    [(320,0),(389,1),(398,3),(406,13),(414,36),(424,49.5),(437,26),(444,23),(462,2),(537,0)],
    [(109,0),(412,1),(430,5),(443,13),(454,30),(463,38.5),(475,33),(487,18),(506,4),(525,0)],
    [(136,0),(363,1),(412,6),(428,9),(452,18),(464,20),(474,18.5),(492,12),(516,9.5),(537,1),(549,0)]
]
# 上四分位、中位、下四分位及两端离群点
boxes = [(348,370,401),(351,377,405),(378,401,426),(405,418,432),(324,368,422),
         (296,329,367),(355,384,408),(418,427,440),(453,466,479),(435,461,485)]
outliers = [
    [483,489,495,504,515,520,525], [489,496,527], [300,305,500,506,515,522],
    [353,358,362,475,481,486,490,496,501,507,513,519,523,527], [],
    [160,169,175,181,190,476,481,487,493,500,506,517,524],
    [210,218,225,*range(234,279,4)], [*range(330,387,4),*range(475,530,4)],
    [120,140,221,227,237,248,254,260,272,276,287,293,299,*range(309,416,5)],
    [159,174,196,207,239,244,254,259,265,*range(275,361,4)]
]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.getenv("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.rcParams["savefig.pad_inches"] = 0.0
    fig = plt.figure(figsize=(13.52,6.67), dpi=100)
    ax = fig.add_axes([0,0,1,1], xlim=(0,1352), ylim=(667,0))
    ax.set_axis_off()
    ink = "#2d2d2d"
    ax.add_patch(plt.Rectangle((188,96),1104,480,fill=False,lw=3))
    ax.text(80,83,"M",ha="center",va="center",fontsize=44,weight="bold",fontfamily="Arial")
    ax.text(81,308,"每个采样点的指标数量",rotation=90,ha="center",va="center",fontsize=22)
    for y, label in zip([101,240,384,528], ["15k","10k","5k","0"]):
        ax.plot([176,188],[y,y],lw=2.9,color="black")
        ax.text(174,y,label,ha="right",va="center",fontsize=24.5,fontfamily="Arial")
    centers = [239,349.7,460.4,570.9,681.4,792,902.7,1013.3,1124,1234.5]
    for i,(x,profile,quartiles,dots,color) in enumerate(zip(centers,profiles,boxes,outliers,_resolve_colors()),1):
        height, radius = np.array(profile).T
        y = np.linspace(height[0],height[-1],450)
        width = PchipInterpolator(height,radius)(y)
        ax.fill_betweenx(y,x-width,x+width,color=color,edgecolor=ink,lw=2.35)
        ax.plot([x,x],[y[0],y[-1]],color=ink,lw=2.35)
        q3,median,q1 = quartiles
        ax.add_patch(plt.Rectangle((x-5.7,q3),11.4,q1-q3,facecolor="white",edgecolor=ink,lw=2.5,zorder=3))
        ax.plot([x-6,x+6],[median,median],color=ink,lw=5,solid_capstyle="butt",zorder=4)
        ax.scatter(np.full(len(dots),x),dots,s=122,c=ink,linewidths=0,zorder=4)
        ax.text(x,598,str(i),ha="center",va="center",fontsize=24.5,fontfamily="Arial")
    ax.plot([188,1292],[370.8,370.8],color="#cc0000",lw=3,ls=(0,(3,1)),zorder=5)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()

