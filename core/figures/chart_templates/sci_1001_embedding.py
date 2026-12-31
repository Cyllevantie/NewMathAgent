# -*- coding: utf-8 -*-
"""根据图示轮廓模拟二维嵌入分布，坐标仅用于版式复刻。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as Polygon
from matplotlib.patches import Ellipse, Rectangle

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

def colors():
    base = ["#dedede", "#00ffff", "#00ff00", "#e20084", "#c3b962"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.88,5))
    return base

rng = np.random.default_rng(8526)
# 图示坐标下的主体边界，按顺时针排列。用局部密度控制中部和分支的疏密。
outline = [
    (404,350),(411,287),(427,259),(466,200),(512,175),(529,164),
    (554,164),(565,174),(567,194),(597,219),(608,228),(638,206),
    (654,208),(643,223),(680,219),(705,201),(725,210),(738,235),
    (735,260),(711,302),(761,335),(798,390),(828,411),(858,459),
    (874,490),(887,557),(881,607),(866,623),(848,616),(809,575),
    (793,537),(782,477),(752,417),(708,392),(677,381),(653,390),
    (628,427),(616,456),(577,495),(560,540),(547,604),(555,661),
    (578,790),(548,806),(522,803),(498,785),(469,740),(437,677),
    (404,624),(393,576),(398,533),(410,513),(426,454),(428,407),(421,370)
]

def cloud(vertices, n, main=False):
    border = Polygon(vertices)
    chunks = []
    remaining = n
    while remaining:
        p = rng.uniform(np.min(vertices, axis=0), np.max(vertices, axis=0),
                        (max(512, remaining*4), 2))
        p = p[border.contains_points(p)]
        if main:
            x,y = p.T
            weight = np.interp(x,[410,470,515,560,612,720,820],
                               [1,.9,.66,.81,.57,.52,.95])
            for cx,cy,sx,sy,depth in [(519,390,30,40,.75),(580,220,28,48,.65),
                                       (604,318,22,40,.58),(711,355,43,21,.62),
                                       (498,489,28,23,.53),(667,260,24,22,.39)]:
                weight *= 1-depth*np.exp(-.5*(((x-cx)/sx)**2+((y-cy)/sy)**2))
            p = p[rng.random(len(p)) < weight]
        p = p[:remaining]
        chunks.append(p)
        remaining -= len(p)
    return np.vstack(chunks)+rng.normal(0,2.15,(n,2))

def streak(a,b,n,sigma):
    return rng.uniform(size=(n,1))*(np.subtract(b,a))+a+rng.normal(0,sigma,(n,2))

def plot():
    grey, cyan, green, pink, gold = colors()
    fig = plt.figure(figsize=(968/144,1006/144))
    ax = fig.add_axes([0,0,1,1],xlim=(0,968),ylim=(1006,0))
    ax.axis("off")
    def points(p,c,alpha=.88,d=4.8):
        ax.scatter(*p.T,s=(d/2)**2,linewidths=0,c=[c],alpha=alpha,zorder=1)
    def line(x,y,c="black",width=5):
        ax.plot(x,y,c=c,lw=width/2,solid_capstyle="butt",zorder=2)
    def label(x,y,t,size=41,c="black",ha="center",**kw):
        ax.text(x,y,t,fontsize=size/2,color=c,ha=ha,va="center",**kw)

    small = [(232,209),(251,193),(261,199),(269,235),(251,233),
             (241,228),(224,245),(236,222)]
    groups = [
        (cloud(small,182),cyan,.79),
        (streak((260,231),(291,254),26,1),cyan,.72),
        (streak((349,430),(391,436),31,2.3),grey,.85),
        (streak((365,432),(390,436),8,1.6),cyan,.61),
        (streak((344,441),(334,470),23,3.1),grey,.8),
        (streak((343,441),(337,459),11,1.4),green,.74),
        (rng.normal((331,486),(7,4),(35,2)),grey,.85),
        (rng.normal((331,486),(7,4),(6,2)),green,.81),
        (rng.normal((326,488),(4,3),(5,2)),gold,.72),
        (streak((371,525),(393,554),28,2.4),grey,.83),
        (streak((371,526),(383,538),10,1),pink,.83),
        (rng.normal((393,544),(6,8),(9,2)),pink,.76),
        (rng.normal((605,310),(5,16),(37,2)),"#f8ec78" if isinstance(gold,str) and gold=="#c3b962" else gold,.43),
        (rng.normal((495,492),(8,6),(7,2)),cyan,.43),
        (rng.normal((514,367),(4,2),(4,2)),cyan,.52)]
    points(cloud(outline,30074-sum(len(g[0]) for g in groups),True),grey,.83,4.53)
    for g in groups:
        points(*g,d=4.25)

    line([191.5,191.5,923],[128,841.5,841.5])
    for v in range(-10,11,5):
        x,y = 559.5+29.05*v,439.5-35.5*v
        line([x,x],[841,857])
        if v <= 5: line([175,192],[y,y])
        label(x,886,str(v),41,fontfamily="Arial")
        if v <= 5: label(163,y,str(v),41,ha="right",fontfamily="Arial")
    label(558,945,"降维坐标 1",40)
    label(71,486,"降维坐标 2",40,rotation=90)
    label(61,68,"B",62,fontweight="bold",fontfamily="Arial")
    label(558,75,"粗粒度分类器 – 系统 1/2",53)
    label(215,798,"30,074 个样本",40,ha="left")
    ax.add_patch(Rectangle((673,726),40,40,facecolor=grey,edgecolor="none"))
    label(730,745,"主簇群",40,ha="left")
    for x,y,w,h,angle in [(332,472,80,80,0),(393,542,80,80,0),(604,321,73,130,-13)]:
        ax.add_patch(Ellipse((x,y),w,h,angle=angle,fill=False,ec="black",
                             lw=2.95,ls=(0,(3.8,3.1)),zorder=3))
    line([250,250],[228,313],cyan,5.5)
    line([312,292],[508,581],width=6)
    line([431,485],[551,590],width=6)
    line([618,652],[383,458],width=6)
    label(204,340,"初始状态",40,cyan,"left")
    label(204,393,"簇群 1",40,cyan,"left")
    label(298,608,"簇群 2",41,green)
    label(568,594,"簇群 3",41,pink)
    label(690,489,"簇群 4",41,gold)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="white")
    plt.close(fig)

if __name__ == "__main__":
    plot()

