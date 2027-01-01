# -*- coding: utf-8 -*-
"""五种工况下的交互次数与归一化比例。数据和散点位置据图估读。"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.28), cmap(.77)
    return "#A9A9A9", "#1271AE"

# 下须、第一四分位数、中位数、第三四分位数、上须
boxes = [(2,3,5.5,13,16), (0,0,.5,1,2), (0,1,2,3,5),
         (4,7,11,14.5,22), (0,0,1,2,3)]
# 每行对应一个次数，列表给出该行各样本的水平偏移，保留重复值。
samples = [
    {0:[-3],1:[3],2:[-6,1],3:[-11,5,11],4:[-3,14],5:[-14,-8,3,11],
     6:[-3],7:[3],8:[3],9:[-3],12:[-6,5],13:[0],14:[-6,0,5],16:[0],18:[0],24:[0]},
    {0:[-14,-10,-6,-2,2,6,10,15],1:[-16,-12,-8,1,6,12,15],2:[-2,2],3:[-1]},
    {0:[-6,0,4,8],1:[-9,-4,0],2:[-16,-12,-8,-4,0,4,8,12],3:[8,15],
     4:[-4,0],5:[4],6:[0],9:[0]},
    {3:[0],4:[-7,6],5:[0],6:[0],8:[-7,6],9:[0],10:[-7],11:[-13,-4,5,12],
     12:[-3],13:[3],16:[0],18:[0],20:[0],24:[0],29:[0]},
    {0:[-16,-6,-2,2,6,10,15],1:[-14,-10,-6,0,8],2:[-4,2],3:[3],4:[1],5:[-1]}
]
percentages = [69.7, 5.3, 21.3, 100, 8.7]

def main():
    grey, blue = colors()
    w, h = 726, 517
    pt = .5
    fig = plt.figure(figsize=(w/144, h/144))
    fig.add_artist(Rectangle((14.4/w,14.4/h),1-28.8/w,1-28.8/h,transform=fig.transFigure,fill=False,edgecolor="none"))
    ax = fig.add_axes([126.5/w,107/h,461/w,352.8/h])
    right = ax.twinx()
    ax.set(xlim=(-.5,4.5), ylim=(-.5,32.5))
    right.set_ylim(0,110)
    ax.set_xticks(np.arange(5), labels=[""]*5)
    ax.set_yticks(np.arange(0,31,5))
    ax.set_yticks(np.arange(2.5,33,5),minor=True)
    right.set_yticks(np.arange(0,101,20))
    right.set_yticks(np.arange(10,111,20),minor=True)
    for a, axes in ((ax,("left","bottom")), (right,("right",))):
        for side, spine in a.spines.items():
            spine.set_visible(side in axes)
            spine.set_linewidth(.67)
        a.tick_params(axis="y",labelsize=11.3,width=.67,length=5,pad=5)
        a.tick_params(axis="y",which="minor",width=.67,length=2.6)
        for tick in a.get_yticklabels():
            tick.set_fontfamily("Arial")
    ax.tick_params(axis="x",width=.67,length=4.5)
    centers = np.arange(5)-.218
    stats = [dict(zip(("whislo","q1","med","q3","whishi"), row)) for row in boxes]
    line = dict(color="black",linewidth=.86)
    ax.bxp(stats,positions=centers,widths=.365,capwidths=.10,manage_ticks=False,
           patch_artist=True,showfliers=False,boxprops=dict(facecolor=grey,edgecolor="black",linewidth=.86),
           whiskerprops=line,medianprops=line,capprops=line)
    for x, group in zip(centers,samples):
        points = [(x+dx/92.2,y) for y, offsets in group.items() for dx in offsets]
        ax.scatter(*zip(*points),s=15,color="black",linewidths=0,zorder=4)
    right.bar(np.arange(5)+.218,percentages,width=.365,facecolor=blue,edgecolor="black",linewidth=.88)
    right.errorbar(np.arange(5)+.218,percentages,yerr=[0,0,.08,.12,0],fmt="none",
                   capsize=2.5,elinewidth=.8,capthick=.8,color="black")

    def label(x,y,s,size=22,**kw):
        fig.text(x/w,1-y/h,s,fontsize=size*pt,ha=kw.pop("ha","center"),va="center",**kw)
    for x,y,txt,c in [(50.7,223,"每个单元中发生的交互次数",grey),
                      (672.4,226,"归一化后的交互事件百分比 (%)",blue)]:
        label(x,y,txt,22,rotation=90)
        cy = 371.7 if x<100 else 416.2
        fig.add_artist(Rectangle(((x-5)/w,1-(cy+5)/h),10/w,10/h,transform=fig.transFigure,
                                 facecolor=c,edgecolor="black",linewidth=.65))
    for y,txt,signs in [(434,"干预",["−","+","−","−","+"]),(469,"参数下调",["−","−","+","−","−"])]:
        label(136,y,txt,21,ha="right")
        for i,s in enumerate(signs):
            label(172.6+92.2*i,y,s,24,fontfamily="Arial")
    for x0,x1,y in [(151.5,340.8,55.4),(152,242.5,86.5),(425.3,520.8,55.4)]:
        fig.add_artist(plt.Line2D([x0/w,x1/w],[1-y/h]*2,transform=fig.transFigure,
                                  color="black",lw=1.13,solid_capstyle="butt"))
        label((x0+x1)/2,y-2,"****",27,fontfamily="Arial")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

