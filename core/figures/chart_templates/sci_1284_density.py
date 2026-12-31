# -*- coding: utf-8 -*-
"""两种工况下的配对强度分布。示例数据由图形估读，统计标注沿用原图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle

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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in (0, 1)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(.18), cmap(.78)]
    return ["#357FBA", "#E81819"]

counts = [45,19,22,19,18,16,16,19,2,20,18,15,22,25,21,24,20,19,4,18,21,17,7,8,21]
# 两列对应同一批样本在两种工况下的估读对数强度。
examples = {
    ("b",3): [
        [5,5,5,5,5,5,5,5,5.22,5.6,5.65,5.74,5.81,5.96,6.15,6.29,6.37,6.84,6.99],
        [6.08,6.18,6.01,6.45,5,6.2,5.96,6.36,6.91,6.08,6.44,5.72,6.59,6.88,6.21,6.05,7.12,6.97,6.14]],
    ("c",8): [[5.47,5.83],[5.66,4.98]],
    ("c",10): [
        [5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5.32,5.91],
        [5.52,5.75,5.91,5,5.73,5.3,5.8,5.83,5.96,5.67,5.4,5.78,5.51,5.84,5.97,5.77,6.02,5.68]]
}
stats = {"b": (3,153,124,"2.54","−3"), "c": (10,406,372,"8.56","−6")}
W,H = 2133,586
pt = 72/160
colors = _resolve_colors()
rng = np.random.default_rng(8820)
fig = plt.figure(figsize=((W-32)/160,(H-32)/160), facecolor="white")
ax = fig.add_axes([0,0,1,1], xlim=(16,W-16), ylim=(H-16,16))
ax.set_axis_off()

def label(x,y,s,size=21,**kw):
    ax.text(x,y,s,fontsize=size*pt,ha="center",va="center",**kw)

def box(x,ys,color):
    low,q1,median,q3,high = np.percentile(ys,[0,25,50,75,100])
    ax.plot([x,x],[low,high],color=color,lw=4.6*pt,zorder=4)
    ax.add_patch(Rectangle((x-5.7,q1),11.4,q3-q1,ec=color,fc="none",lw=4.6*pt,zorder=4))
    ax.plot([x-5.7,x+5.7],[median]*2,color=color,lw=4.6*pt,zorder=4)

def panel(letter,title,x0,step,y0,scale,heading,group_y):
    label(85,heading-3,letter,34,fontfamily="DejaVu Sans",weight="bold",color="#251B19")
    label(987 if letter=="b" else 998,heading,title,20.5)
    ax.plot([x0,x0],[y0-67,y0+5],color="black",lw=1.3*pt)
    for k in range(3):
        label(x0-14,y0-k*scale,str(k+5),20.5)
    label(x0-72,y0-27,r"$\mathregular{log}_{10}$",21,rotation=90)
    label(x0-47,y0-32,"（信号强度）",18,rotation=90)
    for i,n in enumerate(counts):
        center=x0+step*(i+.54)
        separator=x0+step*(i+1.05)
        ax.plot([separator]*2,[y0+6,y0-67],lw=2.3*pt,ls=(0,(3.7,3.6)),color="black")
        label(center,group_y,f"组别{i+1:02d}",20)
        label(center,group_y+25,f"($\\mathit{{n}}$ = {n})",20)
        values=np.array(examples.get((letter,i),rng.normal(5,.014 if letter=="b" else .018,(2,n))))
        ys=y0-(values-5)*scale
        xs=center+np.array([[-18.8],[18.8]])
        for j,c in enumerate(colors):
            points=xs[j,0]+rng.uniform(-14.5,14.5,n)
            ax.scatter(points,ys[j],s=(6.5*pt)**2,c="black",alpha=.49,linewidths=0,zorder=3)
            box(xs[j,0],ys[j],c)
        if (letter,i) in examples and n>2:
            for j,c in enumerate(colors):
                mask=values[1]>values[0] if j else values[1]<=values[0]
                segments=[[(xs[0,0],a),(xs[1,0],b)] for a,b in ys[:,mask].T]
                ax.add_collection(LineCollection(segments,colors=c,alpha=.18,linewidths=4*pt))
    idx,y,ty,mant,exponent=stats[letter]
    x=x0+step*(idx+.54)
    ax.plot([x-19,x-19,x+19,x+19],[y+2,y,y,y+2],lw=1.4*pt,color="black")
    label(x,ty,mant+" × 10$^{"+exponent+"}$",20.6)


panel("b","指标编号 02548 · 信号组 05 · 特征序列甲",157,75.4,204.3,22.2,92,230)
panel("c","指标编号 08015 · 信号组 01 · 特征序列乙",163,75.7,449.3,39,334,473)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
plt.close(fig)

