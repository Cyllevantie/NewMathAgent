# -*- coding: utf-8 -*-
"""双面板相对吸收曲线。数据及波动范围由参考图估读。"""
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
plt.rcParams["savefig.pad_inches"] = 0

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.25,.58,.85])
    return ["#999999", "#4072CB", "#F47C29"]

gray, blue, orange = colors()
fig = plt.figure(figsize=(918/144,1396/144))
ax = fig.add_axes([0,0,1,1], xlim=(0,918), ylim=(1396,0))
ax.set_axis_off()

def label(x,y,s,size=48,align="center",color="black",**kw):
    ax.text(x,y,s,fontsize=size/2,ha=align,va="center",color=color,**kw)

def line(coords,width=8):
    ax.plot(*zip(*coords),color="black",lw=width/2,solid_capstyle="butt",zorder=3)

def inset(offset,second):
    # 以编号替换原图的结构节点，保留两种构型的分支差异。
    def edge(*points):
        line([(x,y+offset) for x,y in points],1.6)
    def wedge(points):
        ax.fill(*zip(*[(x,y+offset) for x,y in points]),color="black",lw=0)
    edge((419,414),(419,445),(442,458))
    edge((427,402),(453,387),(487,406),(487,445),(464,458))
    edge((482,409),(482,442))
    for x in (451,456):
        edge((x,356),(x,388))
    for y in (443,448):
        edge((419,y),(392,y+15))
    if not second:
        edge((487,406),(521,387))
    wedge([(449,472),(457,472),(453,504)])
    edge((429,486),(453,503),(441,540),(402,540),(389,504),(414,486))
    wedge([(389,505),(389,503),(354,489),(348,495)])
    edge((354,490),(328,514))
    for x,d in [(401,-1),(442,1)][:1+int(second)]:
        for t in np.linspace(.12,1,9):
            xc,yc=x+17*d*t,541+24*t
            edge((xc-4*t,yc+3*d*t),(xc+4*t,yc-3*d*t))
    nodes=[(453,343),(405,401),(381,468),(453,459),(421,475),(308,522),(366,577)]
    if second:
        nodes.append((478,577))
    for i,(x,y) in enumerate(nodes,1):
        label(x,y+offset,f"{i:02}",24,fontfamily="Arial")

# 首个时刻单列，后续按对数时间排列。
def curve(xs,baseline,values,spread,c):
    ys=baseline-4.62*np.array(values)
    delta=np.array(spread)*4.62
    ax.fill_between(xs,ys-delta,ys+delta,facecolor=c,alpha=.30,lw=0)
    ax.plot(xs,ys,color=c,linewidth=2,marker="o",ms=8.2,mew=0)

curve([250,311,517,615,677,738,799],662.7,[98.5,97.8,98.6,97.8,97,96.6,96],[1.4,1.4,1.7,1.6,.75,.9,.85],gray)
curve([250,311,517,615,677,738,799],662.7,[98.5,99.9,91.4,87.9,82.3,76.8,65.6],[1.9,.6,.52,.95,.4,1.42,2.2],blue)
curve([260,320,521,617,677,740,799],1225.5,[100,99.8,99.1,100.5,99.2,99.1,97.4],[1.1,1,1.1,.35,.7,.7,.65],gray)
curve([260,320,521,617,677,740,799],1225.5,[100,92.7,71,48.1,35.5,26.3,13.8],[0,.7,2.9,.25,.3,.3,.3],orange)
line([(251.7,109),(251.7,1230)])
for base in (662.7,1225.5):
    line([(243,base),(801.5,base)])
    for x in (313,518,722):
        line([(x,base),(x,base+9.4)])
    for p in range(0,101,20):
        y=base-4.62*p
        line([(242.5,y),(252,y)])
        label(234,y+2,f"{p}%",48,"right",fontfamily="Arial")

for x,txt in zip((251,313,518,723),("0","1","10","100")):
    label(x,1260,txt,fontfamily="Arial")
label(83,83,"D",64,fontfamily="Arial",weight="bold")
label(77,726,"330 纳米处的相对吸收率",47,rotation=90)
label(542,1312,"照射时间 [ 秒 ]",47)
for i,(y,c) in enumerate(((431,blue),(813,orange))):
    inset(i*562,i==1)
    label(566,y,("样品甲（水相）","样品乙（水相）")[i],38,"left")
    label(566,y+47,"365 纳米紫外灯",38,"left",gray)
    label(566,y+95,"365 纳米紫外灯珠",37,"left",c)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)
