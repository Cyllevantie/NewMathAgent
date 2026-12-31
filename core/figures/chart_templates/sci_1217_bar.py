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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.12, .55, .88])
    return ["#ff0000", "#808080", "#0000ff"]


# 数量与强度按各自纵轴估读，水平位置按各区段的不等距分布保留。
# 依次为面板边界、柱宽、两轴单位高度与刻度、编号、位置、数量、强度、
# 上轴刻线、上轴标注及增强区标记。上排中图右端数值照录原图。
PANELS = [
    ((284,158,825,495),36.3,(1.505,[0,100,200]),(80,[0,2,4]),
     [525,527,60,530],[359,455,522,722],[90,213,144,5],[3.02,3.65,3.93,2.68],
     [318,463,609,754],[(319,"140.32"),(548,"区段7（兆）"),(754,"140.38")],None),
    ((1206,152,2055,490),30,(2.93,[0,50,100]),(100,[0,2]),
     [129,130,131,132,133,134],[1274,1337,1444,1716,1817,1986],
     [21,64,110,16,7,2],[3.14,2.76,3.14,3.21,2.62,2.95],
     np.linspace(1216,1968,6),[(1231,"38.050"),(1652,"区段17（兆）"),(1983,"3.8175")],None),
    ((2415,166,3250,504),22.5,(1.22,[0,100,200]),(114.5,[0,1,2]),
     [165,166,167,168,169],[2476,2834,2959,3028,3190],
     [10,263,128,100,5],[2.81,2.77,2.65,2.40,2.68],
     np.linspace(2431,3105,4),[(2431,"19.40"),(2858,"区段16（兆）"),(3105,"19.55")],None),
    ((300,834,972,1200),17.8,(1.13,[0,200]),(115,[0,2]),
     [360,361,362,366],[371,434,505,913],[42,25,305,34],[2.59,3.00,2.80,2.98],
     np.linspace(300,833,4),[(344,"37.05"),(602,"区段2（兆）"),(877,"37.20")],
     (578,1169,711,1094,"甲型信号增强区")),
    ((1369,826,2279,1188),23.7,(2.5,[0,50,100]),(87.8,[0,2,4]),
     [287,286,285,284,283],[1434,1496,1903,2033,2214],[7,114,138,22,20],
     [2.98,3.04,3.17,2.99,3.93],[1593,1830,2066],
     [(1593,"98.25"),(1842,"区段15（兆）"),(2066,"98.35")],
     (1657,1164,1710,1094,"乙型信号增强区")),
    ((2687,814,3262,1170),17.4,(.858,[0,200,400]),(106,[0,2]),
     [1510,1509,1508,1507],[2729,2869,2919,3015],[11,113,169,394],
     [2.76,2.42,2.94,3.19],[2858,3032,3205],
     [(2827,"52.45"),(3035,"区段14（兆）"),(3215,"52.55")],
     (3199,1142,3154,1057,"丙型\n增强区")),
]

W, H, PT = 3444, 1456, 72/240
red, gray, blue = colors()
fig = plt.figure(figsize=(W/240,H/240),dpi=240)


def label(x,y,s,size=44,**kw):
    fig.text(x/W,1-y/H,s,fontsize=size*PT,ha="center",va="center",**kw)


def panel(i, box, width, count_scale, strength_scale, ids, xs, counts, strengths, ticks, titles, mark):
    l,t,r,b = box
    ax = fig.add_axes([l/W,1-b/H,(r-l)/W,(b-t)/H])
    right = ax.twinx()
    ax.set_xlim(l,r)
    size = 44 if i<3 else 46
    ax.set_xticks(xs,[f"指标{k}" for k in ids],rotation=90)
    ax.tick_params(axis="x",length=11*PT,width=.63,pad=(3 if i<3 else 16)*PT,labelsize=(40 if i==5 else size)*PT)
    for side, scale, values, color, direction in [(ax,count_scale,counts,red,-1),(right,strength_scale,strengths,gray,1)]:
        unit,yticks = scale
        side.set_ylim(0,(b-t)/unit)
        side.set_yticks(yticks)
        side.tick_params(axis="y",length=11*PT,width=.63,pad=10*PT,labelsize=size*PT)
        side.bar(xs,values,width=direction*width,align="edge",color=color,linewidth=0)
        for spine in side.spines.values():
            spine.set_linewidth(.63)
            spine.set_visible(side is ax)
    ax.vlines(ticks,1,1+12/(b-t),transform=ax.get_xaxis_transform(),clip_on=False,color="black",lw=.63)
    for x,s in titles:
        label(x,t-37,s,37 if "区段" in s and i==5 else size)
    label(l-139,(b+t)/2,"有效监测单元数量",size,rotation=90,color=red)
    label(r+[76,76,75,75,86,79][i],(b+t)/2,"指标平均响应强度",size-3,rotation=90,color=gray)
    if mark:
        x,y,tx,ty,caption = mark
        ax.scatter([x],[(b-y)/count_scale[0]],s=(54*PT)**2,c=[blue],linewidths=0)
        label(tx,ty,caption,45,color=blue)


for index, data in enumerate(PANELS):
    panel(index,*data)
label(92,96,"J",61,weight="bold")
label(99,761,"K",61,weight="bold")
fig.text(24/W,24/H," ",fontsize=1,va="bottom")
fig.text(1-24/W,1-24/H," ",fontsize=1,va="top",ha="right")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

