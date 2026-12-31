# -*- coding: utf-8 -*-
"""四面板分组箱线图。五数概括和比较线端点均为原图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgb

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
    colors = ["#F5A979", "#54C4E2", "#FA863B", "#00B4E4", "#C5372B", "#FF9F00"]
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
    elif name:
        pal = list(plt.get_cmap(name)(np.linspace(.15, .85, 4)))
    else:
        return colors
    inks = [pal[i % len(pal)] for i in range(4)]
    return [.32 + .68 * np.array(to_rgb(c)) for c in inks[:2]] + inks


# 由低须、下四分位数、中位数、上四分位数、高须依次排列，组内两色交替。
BOXES = [
    [(.525,.607,.82,.965,1.246), (.55,.77,.93,1.08,1.29),
     (.846,.93,1.18,1.30,1.39), (1.365,1.395,1.47,1.63,1.75),
     (.58,.965,1.16,1.355,1.585), (1.13,1.38,1.64,1.695,1.71),
     (.62,.79,.95,1.075,1.49), (.887,.90,.91,1.295,1.49)],
    [(.91,.95,1.40,1.77,2.86), (.35,.495,.72,1.02,1.15),
     (.48,.635,.875,1.20,2.07), (.27,.35,.405,.80,1.05),
     (.48,.69,1.02,1.185,1.26), (.53,.76,1.01,1.53,2.09),
     (.39,.585,.74,1.35,2.41), (.22,.53,.89,1.23,2.19)],
    [(.44,.575,.66,.96,1.36), (.265,.41,.75,.94,1.01),
     (.17,.275,.305,.61,.695), (.28,.465,.815,1.595,1.84),
     (.305,.485,.55,.605,.69), (.80,.995,1.09,1.67,1.81),
     (.56,1.17,1.78,2.83,4.41), (.45,.87,1.92,2.77,3.72)],
    [(.30,.38,.75,1.18,1.87), (.32,.47,1.13,1.345,1.455),
     (.17,.30,.35,.585,.63), (.43,.78,.91,1.29,2.06),
     (.12,.145,.195,.41,.61), (.37,.60,.78,1.075,1.725),
     (.835,1.15,1.42,2.18,2.51), (1.965,2.27,2.60,3.00,4.005)]
]
# 原版尺寸坐标用于版式定位及不等长的比较线。
W, H = 1828, 791
PANELS = [
    (158.5,449,203.5,565,2,191,75.1,"簇群Ⅰ- 指标甲",304,151),
    (538.3,827,200,561.5,4,570.5,74.6,"簇群Ⅳ- 指标乙",683,149),
    (992.7,1280,204.5,565,5,1024.6,74.35,"簇群Ⅰ- 组合指标 14/16/18",1138,152),
    (1424,1713,204,565.5,5,1456.6,74.55,"簇群Ⅰ- 配对指标 18/18",1570,151),
]
BRACKETS = [
    [(254,283,223,294,232,'***'),(329,357,226,254,240,'**')],
    [(559.4,587.4,228,266,435,'**'),(633.4,661.6,228.5,329,435,'*')],
    [(1085.5,1113,228,497,418,'*'),(1159.5,1188.4,228,497,413,'**')],
    [(1519.5,1545.4,229.5,497,387,'**'),(1593,1622,229.5,497,387,'**'),
     (1667.4,1695.4,229.5,358,266,'**')]
]


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(W/160, H/160), dpi=160)
    pt = 72/160

    def label(x, y, s, size, **kwargs):
        fig.text(x/W, 1-y/H, s, ha="center", va="center", fontsize=size*pt, **kwargs)

    for x, letter in [(98,"D"),(872,"E")]:
        label(x,105,letter,63,fontfamily="Arial",weight="bold")
    for i, (left,right,top,bottom,high,x0,step,title,tx,ty) in enumerate(PANELS):
        label(tx,ty,title,33,weight="bold",color=colors[5 if i==1 else 4])
        label(left-69,(bottom+top)/2,"相对单位",25,rotation=90)
        ax = fig.add_axes([left/W,(H-bottom)/H,(right-left)/W,(bottom-top)/H])
        centers = x0 + step*np.arange(4)
        for j, vals in enumerate(BOXES[i]):
            c = j % 2
            stats = dict(zip(("whislo","q1","med","q3","whishi"),vals))
            style = dict(color=colors[2+c],linewidth=2.3*pt,solid_capstyle="round")
            ax.bxp([stats],positions=[centers[j//2]+(2*c-1)*14], widths=16.8,
                   capwidths=9.7, patch_artist=True, showfliers=False,manage_ticks=False,
                   boxprops=dict(facecolor=colors[c],edgecolor=colors[2+c],linewidth=2.3*pt),
                   medianprops=style,whiskerprops=style,capprops=style)
        ax.set(xlim=(left,right), ylim=(0,high))
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["bottom","left"]].set_linewidth(2.35*pt)
        ax.set_xticks(centers,["低1时","低3时","低3天","常温"])
        ticks = np.arange(0,high+0.01,.5 if i==0 else 1)
        ax.set_yticks(ticks,[f"{t:.1f}" if i==0 else str(int(t)) for t in ticks],
                      fontfamily="Arial")
        ax.tick_params(length=15*pt,width=2.35*pt,pad=4*pt,labelsize=21*pt)
        ax.tick_params(axis="x",labelsize=24*pt,pad=6*pt)
        for x1,x2,y,a,b,stars in BRACKETS[i]:
            ax.plot([x1,x1,x2,x2],(bottom-np.array([a,y,y,b]))*high/(bottom-top),
                    color="black",lw=1.35*pt,solid_capstyle="butt")
            label((x1+x2)/2,y-8.5,stars,27,weight="bold",fontfamily="DejaVu Sans")
    fig.add_artist(Rectangle((144.7/W,1-713/H),1581.8/W,65/H,transform=fig.transFigure,
                             fill=False,edgecolor="#AEAEAE",linewidth=4.4*pt))
    label(935,679,"低1时，6 ℃ 持续 1 小时；低3时，6 ℃ 持续 3 小时；低3天，6 ℃ 持续 3 天；常温，28 ℃ 持续 3 天",34)
    fig.text(.001,.001," ",fontsize=1,va="bottom")
    fig.text(.999,.999," ",fontsize=1,va="top",ha="right")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

