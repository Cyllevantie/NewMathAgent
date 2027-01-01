# -*- coding: utf-8 -*-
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        colors = list(get_palette("auto"))
        return [colors[i % len(colors)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.18,.55,.82])
    return ["#b9afe0", "#ffe59a", "#c5ddb3"]


# 从图中估读的纵向位置。每组依次是柱顶、三个观测点，横向错开的点记作 (偏移, 位置)。
samples = [
    [[(83,71,81,97),(112,98,110,124),(104,90,(-4,109),(4,113)),
      (118,85,118,128),(112,81,113,139),(79,(-3,71),(4,76),91)],
     [(118,97,117,129),(139,119,(-3,132),(4,137)),(128,111,128,142),
      (112,(-4,109),(4,110),125),(135,109,132,149),(123,109,118,128)],
     [(83,72,80,97),(103,(-4,91),(3,98),113),(94,63,89,100),
      (104,68,104,112),(94,(-4,81),(5,76),(2,119)),(105,63,89,105),(126,90,119,139)]],
    [[(256,243,255,268),(253,(-4,245),(3,250),261),(288,255,280,289),
      (276,(-4,269),(4,275),(-3,282)),(288,270,(-3,289),(4,289)),(280,(-4,269),(4,276),284)],
     [(301,291,(-4,300),(4,305)),(289,275,(-3,283),(4,285)),(289,262,271,285),
      (303,(-4,290),(4,296),309),(284,(-4,276),(4,280),289),(285,262,275,286)],
     [(259,242,253,268),(255,237,245,268),(294,267,286,294),(269,(-4,262),(4,255),(4,267)),
      (289,268,277,290),(283,(-3,270),(5,272),(1,279)),(264,249,259,278)]],
    [[(446,426,440,453),(466,441,458,466),(440,426,436,452),
      (437,(-4,417),431,(4,437)),(419,403,412,420),(447,(-4,436),(4,440),450)],
     [(441,411,431,440),(432,416,425,432),(426,407,416,424),(408,396,406,421),
      (416,(-4,399),(3,405),421),(414,399,(-3,412),(4,416))],
     [(442,427,439,454),(437,418,427,435),(453,435,446,454),(444,(-4,432),(4,437),446),
      (442,(-4,425),(4,426),438),(425,395,412,421),(420,)]]
]
limits = [(30,5),(60,10),(450,50)]
titles = ["形态特征", "外层结构", "组分甲"]
ylabels = ["目标识别率（%）","单元失效率（%）","信号浓度（皮克/毫升）"]
labels = [
    ["基准1344","形态变体一","形态变体二","形态变体三","形态变体四","形态变体五"],
    ["基准1","结构变体一","结构变体二","结构变体三","结构变体四","结构变体五"],
    ["基准1344","组分变体一","组分变体二","组分变体三","组分变体四","参照组一","参照组二"]
]
W,H = 694,648
unit = 72/100
fig = plt.figure(figsize=(W/100,H/100),dpi=100)
colors = _resolve_colors()


def label(x,y,s,size,**kw):
    fig.text(x/W,1-y/H,s,fontsize=size*unit,va="center",ha=kw.pop("ha","center"),**kw)


for col,(left,right,xs) in enumerate([
        (104,263,[118,145.5,173,200.5,228,256]),
        (280,440,[294,321.5,349,376.5,404,431.5]),
        (467,649,[481,508,534.5,561,588,614.5,641.5])]):
    label((left+right)/2,46,titles[col],16.5)
    for i,x in enumerate(xs):
        label(x+2,531,labels[col][i],12,rotation=76,rotation_mode="anchor",ha="right")
    for row,(ymax,step) in enumerate(limits):
        bottom = [[200,200,201],[361,361,362],[523,522,522]][row][col]
        top = [[57,59,59],[217,221,221],[379,377,378]][row][col]
        height = bottom-top
        ax = fig.add_axes([left/W,1-bottom/H,(right-left)/W,height/H])
        ax.set(xlim=(left,right),ylim=(0,ymax),xticks=[],yticks=np.arange(0,ymax+1,step))
        ax.spines[["top","right"]].set_visible(False)
        ax.spines["left"].set_linewidth(1.45*unit)
        ax.spines["bottom"].set_linewidth(.95*unit)
        ax.tick_params(axis="y",length=4*unit,width=1.25*unit,pad=6*unit,labelsize=16*unit,labelleft=col==0)
        if not col:
            label([56,54,49][row],(bottom+top)/2,ylabels[row],[17,17,14][row],rotation=90)

        def value(y):
            return (bottom-np.asarray(y))*ymax/height

        for x,(bar,*points) in zip(xs,samples[row][col]):
            px,py = zip(*[p if isinstance(p,tuple) else (0,p) for p in points]) if points else ([],[])
            error = np.std(py,ddof=1)/np.sqrt(len(py)) if py else 9
            ax.bar(x,value(bar),width=8.5,color=colors[col],zorder=1)
            ax.errorbar(x,value(bar),yerr=error*ymax/height,color="#585858",lw=.85*unit,
                        capsize=3.5*unit,capthick=.85*unit,fmt="none",zorder=2)
            ax.scatter(x+np.asarray(px),value(py),s=(8.1*unit)**2,facecolor="white",
                       edgecolor="black",linewidth=1.3*unit,zorder=3)

        start = [[59,60,58.5],[222.5,223.5,222.5],[379,380,382]][row][col]
        for a,b,y in [(0,3,start),(1,-1,start+4)]:
            y0 = (points_y := samples[row][col][0][1])-9 if a==0 else y+5
            ax.plot([xs[a],xs[a],xs[b],xs[b]],value([y0,y,y,y+4]),lw=1.35*unit,
                    color="black",clip_on=False,solid_capstyle="butt")
        note_x = {(0, 2): 517, (2, 1): 354}.get((row, col), (xs[1]+xs[-1])/2)
        label(note_x,start+14,"不显著",8.4 if (row, col) == (0, 2) else 9.5)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches=fig.bbox_inches,facecolor="#FFFFFF")
plt.close(fig)
