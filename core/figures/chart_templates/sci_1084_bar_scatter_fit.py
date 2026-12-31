# -*- coding: utf-8 -*-
"""三联分组柱图。柱高、误差端点及观测点按参考图估读，供版式演示。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def _resolve_colors():
    base = ["#009492", "#F37371", "#543697", "#FF8D24", "#3049AC", "#FFBF24"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06, .94, len(base)))
    return base

# 每组依次为中心、均值、误差上界、点的横向偏移和纵轴读数
panels = [
    [(169,31,45,[-3,-1,-8,0,6,-7,-2,6,-8,0],[53,49,42,38,36,31,29,16,17,23]),
     (203,41,56,[0,0,-2,-8,-7,-2,6,2],[63,55,48,40,35,31,38,32]),
     (249,36,49,[0,-6,8,1,-8,3,-2,-2],[55,47,44,41,36,31,29,21]),
     (284,102,129,[0,0,4,-6,-3,4,7,-2,-8,2],[159,142,111,109,101,96,87,90,78,84])],
    [(446,3,7, [0,0,-7,8,-4,4,0,-7,8,-4,4],[13,7,4,4,3,3,2,0,0,1,1]),
     (480,10,17.4,[1,1,-1,-2,8,-7,-4,4,2,0,-2],[28,15,13,12,11,10,9,8,7,5,4]),
     (527,7.3,11.6,[0,1,-2,7,-7,0,0,0,-4,4],[19,10,8,7,6,6,5,1,0,0]),
     (561,16.3,23,[0,0,0,-5,0,8,-7,1,0,-1],[29,25,23,18,17,16,17,16,15,13])],
    [(790,1.1,1.68,[-5,5,-11,0,10,0,0],[1.84,1.8,1.1,1.2,1,.76,.22]),
     (831,1.72,2.63,[5,-5,-11,10,0,10,-11],[3,2.88,1.7,1.7,1.36,1.2,.97])]
]
W,H = 897,543
ink = "#231f20"
colors = _resolve_colors()
fig = plt.figure(figsize=(W/100,H/100),dpi=100)
def label(x,y,value,size=19,**kw):
    fig.text(x/W,1-y/H,value,ha="center",va="center",color=ink,fontsize=size,**kw)

for i,(x,y,title) in enumerate([(100,50,"区域一"),(100,91,"区域二"),(326,50,"区域三"),(326,91,"区域四")]):

    fig.add_artist(plt.Line2D([x/W],[1-y/H],transform=fig.transFigure,marker="o",
                              ms=12.3,mec=colors[i],mfc="#d1d1d1",mew=.9))
    label(x+72,y,title)
label(45,140,"i",27,fontweight="bold",fontfamily="DejaVu Sans")
label(655,132,"j",27,fontweight="bold",fontfamily="DejaVu Sans")
for k,(left,right,top,bottom,limit,step) in enumerate([(147,305,183,368,160,40),(425,583,184,369,30,10),(764,857,184,369,4,1)]):
    ax = fig.add_axes([left/W,1-bottom/H,(right-left)/W,(bottom-top)/H])
    ax.set(xlim=(left,right),ylim=(0,limit),yticks=np.arange(0,limit+1,step))
    ax.set_xticks([row[0] for row in panels[k]],labels=[""]*len(panels[k]))
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["left","bottom"]].set(color=ink,linewidth=.96,zorder=6)
    ax.tick_params(length=6.8,width=.94,colors=ink,pad=9,labelsize=16.8)
    for j,(x,mean,upper,dx,values) in enumerate(panels[k]):
        c = colors[2*k+(j//2 if k<2 else j)]
        ax.bar(x,mean,width=25 if k<2 else 32,edgecolor=c,color="#ecebeb",linewidth=1.05)
        ax.plot([x,x],[mean,upper],color=ink,lw=.88,zorder=2)
        ax.plot([x-8.5,x+8.5],[upper]*2,color=ink,lw=.93,zorder=2)
        ax.scatter(x+np.array(dx),values,s=130,facecolors=(.93,.93,.93,.45),
                   edgecolors=c,linewidths=1.02,clip_on=False,zorder=4)
        if k<2:
            label(x,397,"+" if j%2==0 else "−",17)
            label(x,434,"−" if j%2==0 else "+",17)
    for a,b,y,p in [[(167,203,167,"0.0439"),(249,286,165,"<0.0001")],
                    [(444,481,168,"0.0011"),(527,564,166,"<0.0001")],
                    [(789,831,168,"0.0826")]][k]:
        ax.plot([a,b],[(bottom-y)*limit/(bottom-top)]*2,color=ink,lw=1,clip_on=False)
        label((a+b)/2,145 if k<2 else 149,p,16.4)
label(55,276,"目标单元数量",rotation=90)
label(96,398,"工况甲",17)
label(96,435,"工况乙",17)
label(675,277,"区域一\n重量（克）",rotation=90,linespacing=1.18)
fig.text(820/W,1-409/H,"仅启用主项\n主项与附加项",ha="right",va="center",
         rotation=45,rotation_mode="anchor",color=ink,fontsize=16.5,linespacing=1.12)
# 为紧裁切的导出器保留原有页边距
for margin in (10,W-10):
    fig.text(margin/W,10/H if margin==10 else 1-10/H," ",fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,facecolor="white")
fig.savefig(out_png.with_suffix(".svg"),facecolor="white")
plt.close(fig)


