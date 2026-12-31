# -*- coding: utf-8 -*-
"""四类系统双组评分分布。宽度节点由示意图估读，P 值沿用图中标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.65), cmap(.17)
    return "#a9a9a9", "#000000"


# 各列均为 (评分, 密度相对半宽)，从低分到高分。
PROFILES = [
    [(2.95,.27),(3.45,.12),(4,.23),(4.45,.12),(5,.56),(5.5,.13),
     (6,1),(6.52,.13),(7,.49),(7.5,.11),(8,.21),(8.46,.11),(9.04,.16)],
    [(0,.34),(1,.96),(1.45,.95),(2,1),(3,.91),(4,.64),(5,.46),
     (6,.22),(7,.34),(8.05,.19)],
    [(2.45,.35),(2.73,.13),(3,.84),(3.27,.16),(3.5,1),(3.76,.12),(4.05,.22)],
    [(0,.23),(.53,.33),(.93,.26),(1.5,.45),(1.86,.37),(2.5,.95),
     (2.72,.85),(3,1),(3.54,.24)],
    [(2.45,.28),(2.75,.13),(3,.35),(3.23,.14),(3.5,1),(3.79,.14),(4.05,.21)],
    [(0,.33),(.49,.20),(1,.25),(1.44,.24),(2,.35),(2.52,.28),
     (3.44,1),(4.04,.26)],
    [(1,.60),(1.53,.22),(2.1,.40),(2.62,.51),(3.06,1),(3.46,.60),(4.11,.28)],
    [(.5,1),(.79,.86),(1.04,.97),(1.49,.42),(2,.22),(2.55,.34),(3.6,.18)]
]


def draw():
    fig = plt.figure(figsize=(8.94,7.75), dpi=100)
    ax = fig.add_axes([147/894,107/775,701/894,466/775])
    ax.set_xlim(0,701)
    ax.set_ylim(0,10)
    ax.set_axis_off()
    pair = colors()
    ink = "#241916"

    def label(x,y,s,size=48,**kw):
        fig.text(x/894,1-y/775,s,fontsize=size*.72,ha="center",va="center",**kw)

    def line(x,y):
        ax.plot(x,y,color="black",lw=3.6,solid_capstyle="butt",clip_on=False,zorder=4)

    label(62,63,"H",62,fontfamily="Arial",fontweight="bold")
    for i,(x,title) in enumerate([(155,"甲组"),(378,"乙组")]):
        fig.add_artist(Rectangle((x/894,680/775),43/894,25/775,
                                 transform=fig.transFigure,fc=pair[i],ec="none"))
        label(x+118,80,title,43,color=ink)

    line([0,0],[0,10.05])
    line([0,701],[0,0])
    for v in range(0,11,2):
        line([-20,0],[v,v])
        label(106 if v==10 else 110,664-46.6*v,str(v),fontfamily="Arial",color=ink)
    label(70,418,"综合状态评分",43,rotation=90,color=ink)
    for x,name in zip([79,259,439.5,619.5],"一二三四"):
        line([x,x],[0,-.43])
        label(x+150,710,"系统"+name,40,color=ink)

    for j,(x,profile,mid) in enumerate(zip(
            [45,113,225,293,405.5,473,585.5,653.5],PROFILES,
            [6,3,3.5,2.5,3.5,3,3.07,1.05])):
        y,width = np.asarray(profile).T
        levels = np.linspace(y.min(),y.max(),420)
        radius = 21.2*PchipInterpolator(y,width)(levels)
        ax.fill_betweenx(levels,x-radius,x+radius,color=pair[j%2],lw=0)
        for delta in [-.087,.087]:
            ax.plot([x-14,x+14],[mid+delta]*2,lw=1.2,ls=(0,(6,4)),
                    color="black",solid_capstyle="butt")
        ax.scatter([x-7,x+7],[mid,mid],s=[64,46],marker="o",
                   linewidths=0,color="#888888" if j%2==0 else "#646464")
    for x,y in [(242,219),(400,446),(586,438),(771,435)]:
        label(x,y,"p<0.001",fontfamily="Arial")
    # 为紧边界导出预留原版页边距。 
    fig.text(10/894, 10/775, " ", fontsize=1, va="bottom")
    fig.text(1-10/894, 1-10/775, " ", fontsize=1, va="top", ha="right")
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)

