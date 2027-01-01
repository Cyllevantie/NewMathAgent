# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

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
    base = ["#90959e", "#3f9939", "#416db4", "#e46123", "#efa31b"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 5))
    return base


# 由图中刻度估读的柱高、误差半宽和三个观测点。括号标注沿用原图。
panels = [
    (159.8, 256.6, 150, [0, 1, 2, 3, 4],
     [(30, .5, [29.5,30,29.5]), (90, 6.5, [96,77,96]), (83, .6, [83,84,83]),
      (43.5,11,[33,64,36]), (56,1,[55,56,56])],
     [(1,3,124,"0.0009"), (3,4,158,"0.5778")]),
    (505.3, 257, 15, [0,1,2,3,4],
     [(6.7,.7,[8.2,6.7,5.4]), (4.9,.9,[6.5,4.7,3.7]), (6.4,2.25,[10.8,5.1,3.6]),
      (11.15,.2,[10.9,11.5,10.9]), (4.6,.75,[5.5,3.25,5.3])],
     [(1,3,107,"0.0233"),(3,4,143,"0.0169")]),
    (163.8, 567.6, 150, [0,1,2,3,4],
     [(27,.4,[26.5,27.5,27]), (97,.5,[96,98,97]), (86,.4,[86,86,86]),
      (33,1.8,[32,36,33]), (62,1.5,[60.5,64,62.5])],
     [(1,3,431,"<0.0001"), (3,4,468,"<0.0001")]),
    (506.4, 567.2, 15, [0,1,2,3,4],
     [(5.9,.25,[6.3,5.9,5.4]), (5.3,.6,[4.8,6.6,4.8]), (2,.2,[1.75,2.35,2]),
      (10,1.25,[8.8,12.4,9.25]), (4.3,1.05,[6.2,4.9,2.2])],
     [(1,3,413,"0.0113"),(3,4,445,"0.0031")])
]


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(764/144,634/144))
    ax = fig.add_axes([0,0,1,1], xlim=(0,764), ylim=(634,0))
    ax.axis("off")

    def label(x,y,s,size=20,**kw):
        ax.text(x,y,s,va="center",ha=kw.pop("ha","center"),fontsize=size/2,**kw)

    def line(xs,ys,width=1.25):
        ax.plot(xs,ys,lw=width/2,color="black",solid_capstyle="butt",zorder=2)

    label(46,52,"i",32,fontweight="bold",fontfamily="DejaVu Sans")
    for y,sites,name in [(55,[172.5,260.8,380.5,590],"条件甲＋限制器一"),
                         (366.5,[174.2,259,371,580.5],"条件甲＋限制器二")]:
        for k,(x,title) in enumerate(zip(sites,["基准","条件甲",name,"条件甲＋模块"])):
            ax.add_patch(Rectangle((x,y-8),21,16,color=colors[k],lw=0))
            label(x+35,y,title,18,ha="left")

    for index,(left,bottom,limit,order,bars,tests) in enumerate(panels):
        scale=127/limit
        centers=left+27+40.2*np.arange(5)
        line([left,left,left+216],[bottom-127,bottom,bottom])
        for tick in range(4):
            y=bottom-tick*127/3
            line([left-9.5,left],[y,y])
            label(left-19,y,str(tick*limit//3),20,ha="right",fontfamily="Arial")
        for x,s in zip([53,80] if limit==150 else [406,435],
                       ["指标甲达标项","占第三组比例 (%)"] if limit==150 else ["调节类项目","占第四组比例 (%)"]):
            label(x,bottom-63,s,19,rotation=90)
        for k,(center,(value,err,points)) in enumerate(zip(centers,bars)):
            top=bottom-value*scale
            color=colors[order[k]]
            ax.add_patch(Rectangle((center-12.45,top),24.9,value*scale,
                                   fc=color,ec="black",lw=.65))
            lo,hi=top-err*scale,top+err*scale
            line([center,center],[lo,hi])
            for level in [lo,hi]:
                line([center-6.8,center+6.8],[level,level])
            offsets=[-9,0,9]
            if (index==1 and k<3) or (index==3 and k==4):
                offsets=[0,0,0]
            if index==3 and k==0:
                offsets=[-9,9,-9]
            ax.scatter(center+np.array(offsets),bottom-np.array(points)*scale,
                       s=3.85**2,facecolor=color,edgecolor="black",lw=.85,zorder=3)
        for start,end,y,caption in tests:
            a,b=centers[start],centers[end]
            if index%2:
                b-=4
                if start==3:
                    a+=4
            line([a,a,b,b],[y+9,y,y,y+9])
            label((a+b)/2,y-(10 if index==3 else 13),caption,21,fontfamily="Arial")

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

