# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["hatch.linewidth"] = .85


def _resolve_colors():
    base = ["#00c8cc", "#f253ff", "#a3a3a7", "#ff6300"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.25, .77, .1, .56])
    return base


# 原图估读的柱高、误差半幅和单次观测值，按三种状态分别排列。
means = [[1,.64,1.49,.91], [1,1.01,1.91,1.18], [1,.71,2.37,.92]]
errors = [[.05,.07,.16,.10], [.05,.11,.20,.14], [.02,.15,.20,.17]]
observations = [
    [[1.20,1.10,1,.99,.90,.80], [.80,.80,.70,.70,.60,.40],
     [2,1.9,1.6,1.2,1.2,1.1], [1.2,1.1,1,.9,.9,.7,.6]],
    [[1.2,1,1,1,1,.8], [1.4,1.2,1,.9,.8,.8],
     [2.6,2.3,2,1.8,1.4,1.4], [1.7,1.5,1.3,1,.9,.7]],
    [[1.1,1,1,1,1,.9], [1.4,.7,.6,.6,.5,.4],
     [3.3,2.4,2.4,2.2,2.2,1.8], [1.6,1,.9,.9,.8,.4]]
]
offsets = [
    [[0,0,-5,5,0,0],[-5,5,-5,5,0,0],[0,0,0,-5,5,0],[0,0,0,-5,5,0,0]],
    [[0,-5,0,5,0,0],[0,0,0,0,-5,5],[0,0,0,0,-5,5],[0,0,0,0,0,0]],
    [[0,-5,0,5,0,0],[0,0,-5,5,0,0],[0,-5,5,-5,5,0],[0,0,-5,5,0,0]]
]
# 括号端点和顶部用版面坐标控制，避免不同高度的标签互相覆盖。
comparisons = [
    (108,127,199,267,"不显著"),(147,167,199,208,"不显著"),
    (109,148,176,182,"不显著"),(127,166,153.5,161,"不显著"),
    (108,167,131,159,"不显著"),
    (201,221,236,253,"不显著"),(202,239,194,216,"*"),
    (241,261,193.5,227,"**"),(222,261,153,162,"不显著"),
    (202,261,131,182,"不显著"),
    (295,315,236,253,"不显著"),(295,334,154,216,"**"),
    (336,355,154,235,"**"),(316,355,130,139,"不显著"),
]


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(490/72,446/72))
    ax = fig.add_axes([0,0,1,1])
    ax.set(xlim=(0,490),ylim=(446,0))
    ax.axis("off")

    def rect(x,y,w,h,i):
        ax.add_patch(Rectangle((x,y),w,h,facecolor="white",edgecolor=colors[i//2],
                               linewidth=1.25,hatch="///////" if i%2 else None))

    def line(x,y,c="black",lw=1.2):
        ax.plot(x,y,color=c,lw=lw,solid_capstyle="butt",zorder=2)

    for i,label in enumerate(["基准组 对照","基准组 信号抑制","增强组 对照","增强组 信号抑制"]):
        x,y = 100+159*(i//2),56.7+25*(i%2)
        rect(x,y-2.8,10.5,5.6,i)
        ax.text(x+15,y,label,va="center",fontsize=17,style="italic")

    def ycoord(v):
        return 375.7 - 81.75*np.asarray(v)

    for g in range(3):
        for i,x in enumerate(np.array([107.8,127.6,147.3,167])+94*g):
            top = ycoord(means[g][i])
            rect(x-7.1,top,14.2,ycoord(0)-top,i)
            bound = top + np.array([-1,1])*81.75*errors[g][i]
            line([x,x],bound,colors[i//2])
            for yy in bound:
                line([x-3.9,x+3.9],[yy,yy],colors[i//2])
            c = colors[2+i//2]
            ax.scatter(x+np.array(offsets[g][i]),ycoord(observations[g][i]),
                       marker="v" if i%2 else "o",s=13 if i%2 else 9.5,
                       facecolors=c if i%2 else "white",edgecolors=c,
                       linewidths=0 if i%2 else .9,zorder=3)
        ax.text(124+108.5*g,399,"指标79－"+("甲乙丙"[g]),ha="center",va="center",fontsize=16)
        line([139+93*g]*2,[375,382],lw=1.6)
    line([92.7,92.7,371],[48,375.7,375.7],lw=1.65)
    for tick in range(5):
        y = ycoord(tick)
        line([86.7,93],[y,y],lw=1.6)
        ax.text(83,y,str(tick),ha="right",va="center",fontsize=20,fontfamily="Arial")
    ax.text(48,212,"修饰信号与基准信号的相对比值",rotation=90,va="center",ha="center",fontsize=19)
    for x1,x2,top,bottom,label in comparisons:
        end = {108:143,202:143}.get(x1,bottom) if top==131 else bottom
        if bottom==267:
            end = 291
        if bottom==216:
            end = top+5
        start = top+5 if bottom in (227,235) else bottom
        line([x1,x1,x2,x2],[start,top,top,end])
        star = label.startswith("*")
        ax.text((x1+x2)/2,top-(5 if star else 9),label,ha="center",va="center",
                fontsize=16 if star else 10.6,fontfamily="Arial" if star else "sans-serif")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

