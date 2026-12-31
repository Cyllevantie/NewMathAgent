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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1, .55, .88])
    return ["black", "#ff300c", "#797ffe"]

# 每行依次为须端、四分位数、中位数、四分位数、须端，以及各观测点的水平错位与估读值。
groups = [
    [
        ((41.7,42.0,42.7,43.5,43.9), [(-12,42.1),(-6,43.7),(0,42.2),(6,43.0),(12,43.9),(12,42.6),(12,41.7)]),
        ((13.8,23.5,30.8,41.2,41.7), [(0,13.8),(12,26.3),(-12,27.3),(0,34.3),(-12,41.3),(12,41.7)]),
        ((28.7,29.7,34.6,39.9,40.2), [(-12,28.7),(12,29.7),(0,31.2),(0,38.1),(-12,39.8),(12,40.2)])
    ],[
        ((12.7,12.9,13.6,14.0,14.1), [(-12,13.6),(-7,14.1),(-5,13.4),(0,13.6),(7,12.7),(7,13.9),(12,13.8)]),
        ((12.9,14.0,16.0,26.2,29.4), [(-12,12.9),(12,14.0),(-12,15.6),(12,16.3),(0,25.5),(0,29.4)]),
        ((14.7,15.1,15.6,38.2,38.7), [(-12,14.7),(4,14.9),(-4,16.1),(12,15.7),(-4,38.4),(4,38.7)])
    ]
]
comparisons = [
    [(0,1,45.9,48.9,44.1,"0.0205",325,208),(0,2,55.5,56.2,42.5,"0.0041",347,146)],
    [(0,1,16.7,39.2,33.5,"0.0856",766,276),(0,2,46.2,56.6,44.0,"0.0834",796,148)]
]
ink = colors()
fig = plt.figure(figsize=(1002/120,653/120), dpi=120)
ax = fig.add_axes([0,0,1,1], xlim=(0,1002), ylim=(653,0))
ax.set_axis_off()
ax.patch.set_visible(True)
def line(x, y, c="black", cap="butt"):
    ax.plot(x, y, color=c, lw=3.3, solid_capstyle=cap, solid_joinstyle="miter", zorder=2)

def label(x,y,s,size,**kwargs):
    ax.text(x,y,s,fontsize=size*.6,ha="center",va="center",**kwargs)

def box(x,y,w,h,c):
    ax.add_patch(Rectangle((x-w/2,y),w,h,facecolor=matplotlib.colors.to_rgba(c,.15),
                           edgecolor=c,linewidth=3.3))

def height(value):
    return 588.5-7.405*np.asarray(value)

label(128,72,"常规组",55)
label(622,72,"变化组（工况0771）",51)
for x,c in zip([325.5,927],ink[1:]):
    box(x,51.7,49,47.4,c)
for i,left in enumerate([241,691]):
    label(left-127,383,["指标甲 (%)","指标乙 (%)"][i],49,rotation=90)
    line([left-22,left,left,left+199],[height(50),height(50),588.5,588.5])
    for t in range(0,51,10):
        line([left-22,left],[height(t)]*2)
        label(left-56 if t else left-40,height(t)+1,str(t),51,fontfamily="Arial")
    for x in np.linspace(left,left+199,4):
        line([x,x],[586,611])
    centers = left+np.array([39.5,99.2,159.2])
    for x,c,(stats,points) in zip(centers,ink,groups[i]):
        bottom,low,mid,high,top = height(stats)
        box(x,high,35.6,low-high,c)
        line([x-18,x+18],[mid,mid],c)
        for tip,edge in [(bottom,low),(top,high)]:
            line([x,x],[tip,edge],c)
            line([x-10,x+10],[tip,tip],c,"round")
        dx,v = np.array(points).T
        ax.scatter(x+dx,height(v),s=96,color=c,linewidths=0,zorder=3)
    for a,b,v1,v2,v3,p,tx,ty in comparisons[i]:
        line([centers[a],centers[a],centers[b],centers[b]],height([v1,v2,v2,v3]),cap="round")
        label(tx,ty,p,42,fontfamily="Arial")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

