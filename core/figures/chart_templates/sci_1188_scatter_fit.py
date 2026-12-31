# -*- coding: utf-8 -*-
"""六组面板。各组读数、横向抖动、均值与误差线均按参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return p[0], p[1 % len(p)]
    if os.getenv("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cm(.25), cm(.8)
    return "#008ee0", "#393939"

# 每项含横向偏移、读数、中心值和半误差
groups = [
    [
        ([-6,-3,0,4,6],[.1,.4,.9,.3,.1],.36,.18),
        ([-3,0,0,2,0],[26.8,29.5,28,24.7,23],26.4,1.65),
        ([-6,-3,0,3,5],[.4,.9,1.6,.8,.3],.8,.3),
        ([-6,-5,-3,0,1,3,6],[4.5,5,5.6,7.4,5.4,5.8,5],5.6,.55)
    ],
    [
        ([-7,-4,-2,1,5,8],[.8,1.9,.4,1.1,1,1.2],1.06,.26),
        ([-8,-5,-4,-3,0,0,0,4,5,8],[21.3,15.6,17.1,18.2,13.5,20.7,25,15.5,16.8,20.9],18.5,1.12),
        ([-8,-4,-2,0,0,0,2,5,8],[10.9,19.1,14.7,12.1,21.3,26.6,18.4,16.4,11.6],16.9,1.7),
        ([-8,-5,-3,0,3,5,8],[1.2,1.9,.8,2.4,1.6,.6,1.4],1.45,.3)
    ],
    [
        ([-7,-5,-3,0,2,4,6],[.4,1.9,3.9,.9,3.8,1.3,1],1.8,.7),
        ([-7,-5,-4,-3,-2,0,1,2,3,4,7],[23.1,21.6,18.4,30.1,24.3,22,26.8,30.4,19.1,22.6,23.2],23.2,1.7),
        ([-7,-4,-2,0,1,3,4,6],[6.4,5.7,1.1,3.7,5.4,4.7,6.2,7.9],5,1)
    ],
    [
        ([-5,-3,0,2,5],[.04,.1,.3,.1,.03],.1,.06),
        ([0,0,1,0,0],[.5,1.7,3.6,4.1,4.4],2.8,1.15),
        ([-6,-2,1,4,6],[.04,.1,.04,.17,.03],.08,.04),
        ([-6,-3,0,2,6],[.02,.1,.35,.18,.06],.14,.07)
    ],
    [
        ([-8,-5,-2,1,5,8],[.18,.56,.14,.48,.19,.41],.32,.1),
        ([-8,-5,-3,0,0,1,5,8,8],[3.3,2.8,1.2,10,4.5,3.1,3.7,2.4,3],3.7,1),
        ([-8,-8,-5,-3,0,0,1,5,8,8], [4.8,3.3,4.1,1.25,7,2.4,3.8,4,5.1,3.6],3.9,.48),
        ([-8,-6,-4,0,3,5,8],[.24,.65,.46,.3,.43,.24,.35],.39,.11)
    ],
    [
        ([-6,-3,0,2,5],[.6,.9,1.3,.5,.8],.82,.22),
        ([-7,-7,-7,-5,-3,0,0,0,2,6,7,7],[7.6,10.6,13.4,12.4,10.4,5.9,17.1,18.5,12.8,12.9,10.1,7],11.7,1.32),
        ([-7,-5,-4,-2,0,2,4,6,7,7],[2.8,2,.4,1.6,4.5,1.7,.8,2.5,1.9,1.1],1.85,.53)
    ]
]
# 组间比较的位置沿用原图的横向跨度和高度
comparisons = [
    [(114,142,129,4),(142,195,109,4),(168,195,208,1)],
    [(334,368,120,4),(368,401,100,0),(368,433,83,4)],
    [(575,606,113,4),(605,635,99,4)],
    [(114,142,344,1),(142,195,330,1)],
    [(334,368,319,2),(368,401,302,0),(368,433,284,3)],
    [(575,606,278,4),(605,635,265,4)]
]
labels = [
    ["基准","条件甲","基准","条件甲"],
    ["常规（基准）","常规（条件甲）","变体甲（条件甲）","变体乙（条件甲）"],
    ["对照（基准）","对照（条件甲＋乙）","变体（条件甲＋乙）"]
]

def draw():
    W,H = 787,585
    scale = .72
    fig = plt.figure(figsize=(W/100,H/100))
    canvas = fig.add_axes([0,0,1,1])
    canvas.set(xlim=(0,W),ylim=(H,0))
    canvas.axis("off")
    def txt(x,y,s,size=15,**kwargs):
        canvas.text(x,y,s,fontsize=size*scale,ha=kwargs.pop("ha","center"),va="center",**kwargs)
    def line(x1,y1,x2,y2,lw=2):
        canvas.plot([x1,x2],[y1,y2],color="#171717",lw=lw*scale,solid_capstyle="butt")
    palette = colors()
    for i,series in enumerate(groups):
        row,col=divmod(i,3)
        left,right,xs=[(98,212,[115,141,168,194]),(312,455,[334,367,400,433]),(558,653,[577,605,633])][col]
        top,bottom = [(102,244),(275,418)][row]
        maximum,step=[(40,10),(30,10),(40,10),(10,2),(15,5),(20,5)][i]
        ax=fig.add_axes([left/W,(H-bottom)/H,(right-left)/W,(bottom-top)/H])
        ax.set(xlim=(left,right),ylim=(0,maximum))
        ax.axis("off")
        line(left,top,left,bottom)
        line(left,bottom,right,bottom)
        for t in range(0,maximum+1,step):
            y=bottom-(bottom-top)*t/maximum
            line(left-6,y,left,y)
            txt(left-11,y,str(t),17,ha="right",fontfamily="DejaVu Sans")
        txt(left-46,(top+bottom)/2,"甲类占比（%）" if not row else "乙类占比（%）",16,rotation=90)
        for j,(x,(dx,vals,avg,err)) in enumerate(zip(xs,series)):
            line(x,bottom,x,bottom+6)
            ax.scatter(x+np.array(dx),vals,s=(5.6*scale)**2,c=[palette[row]],edgecolors="none",alpha=.83,clip_on=False)
            ax.errorbar(x,avg,yerr=err,color="#252525",elinewidth=1.2,capsize=3.6,capthick=1.15,fmt="none",clip_on=False)
            ax.plot([x-9,x+9],[avg,avg],color="#151515",lw=1.8,solid_capstyle="butt",clip_on=False)
            if row:
                label = TextPath((0,0),labels[col][j],size=14.7)
                box = label.get_extents()
                shift = Affine2D().translate(-box.xmax,-(box.ymin+box.ymax)/2)
                shift.scale(1,-1).rotate_deg(-45).translate(x+6,429)
                canvas.add_patch(PathPatch(label,transform=shift+canvas.transData,
                                            facecolor="black",edgecolor="none"))
        for a,b,y,n in comparisons[i]:
            line(a,y,b,y,2.3)
            if n:
                txt((a+b)/2,y-5,"*"*n,15,fontfamily="DejaVu Sans",weight="bold")
            else:
                txt((a+b)/2,y-9,"不显著",10)
    for x,name in [(127,"对照组"),(183,"变体组")]:
        line(x-17,472,x+17,472,2.4)
        txt(x,485,name,15)
    for x,s in [(240,"G"),(487,"H")]:
        txt(x,67,s,31,weight="bold",fontfamily="DejaVu Sans")
    for y,s,c in zip((114,142),("甲类","乙类"),palette):
        canvas.scatter([681],[y],s=(9*scale)**2,color=c)
        txt(694,y,s,18,ha="left")
    return fig

if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig=draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


