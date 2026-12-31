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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)], matplotlib.colors.to_rgba(pal[0], .4)
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.8), cmap(.2), cmap(.5)
    return "#E94345", "#006EB3", "#818181"


# 依照原图估读，按天数记录同一水平上的观测个数。
groups = [
    [(72,1),(71,1),(70,2),(68,2),(67,3),(66,4),(65,3),(64,1)],
    [(70,1),(69,1),(68,1),(67,4),(66,2),(65,4),(64,2),(63,4)],
    [(72,2),(71,4),(70,3),(69,1),(68,2)],
    [(77,1),(74,2),(72,5),(71,1),(69,1),(67,1)],
    [(72,1),(71,1),(70,3),(69,1),(68,5),(67,3),(66,1)],
    [(71,1),(70,2),(69,1),(68,2),(67,5),(66,2),(65,1)],
    [(67,3),(66,4),(65,6),(64,4)],
    [(68,2),(66,3),(65,1),(64,3),(63,1)],
]
centers = [163,196,229,262,295,328.5,361.5,394.5]
means = [66.45,65.55,70.15,71.95,68.2,67.2,65.25,65.1]
errors = [2.75,2.35,1.45,2.65,1.7,1.9,1.0,1.7]
# 局部平移保留散点簇在各柱上方的错落位置。
offsets = [
    [-4,3,-1,0,2,0,0,0], [-4,3,0,1,0,0,0,0],
    [-7,2,-3,0,0], [-2,0,-.2,-2,-2,-2],
    [4,1,0,0,0,0,-2], [2,1,0,1,0,0,-5],
    [2,1,0,1], [0,4,-11,0,-4],
]
red, blue, gray = _resolve_colors()
unit = .6
fig = plt.figure(figsize=(468/120,427/120), dpi=120)
ax = fig.add_axes([0,0,1,1], xlim=(0,468), ylim=(427,0))
ax.set_axis_off()


def y(days):
    return 327.5 - (days - 40)*4.82


def label(x, v, s, size=20, **kwargs):
    ax.text(x,v,s,fontsize=size*unit,ha="center",va="center",**kwargs)


def line(xs, ys, width=2.4):
    ax.plot(xs,ys,color="black",linewidth=width*unit,solid_capstyle="projecting",
            solid_joinstyle="miter",zorder=2)


label(48,50,"E",27,fontweight="bold",fontfamily="DejaVu Sans")
label(285,83,"第五代样本（乙组）",19)
label(76,237,"达到目标所需天数",19.5,rotation=90)
line([137,137],[y(80),y(40)])
line([137,426],[y(40)]*2)
for tick in range(40,81,10):
    line([130.5,137],[y(tick)]*2)
    label(113,y(tick),str(tick),19.5,fontfamily="DejaVu Sans")
for mid in (177.5,246.5,319,386):
    line([mid-14.5,mid-14.5,mid+14.5,mid+14.5],[152,137,137,141 if mid == 246.5 else 152])
    label(mid,122,"不显著",14.2)
for i,(x,avg,err,rows) in enumerate(zip(centers,means,errors,groups)):
    ax.bar(x,y(avg)-y(40),bottom=y(40),width=24.5,color=gray if i%2==0 else "white",
           edgecolor="black",linewidth=2.4*unit)
    line([x,x],[y(40),333.5])
    line([x,x],[y(avg-err),y(avg+err)])
    for edge in (avg-err,avg+err):
        line([x-5.5,x+5.5],[y(edge)]*2)
    for (days,n),dx in zip(rows,offsets[i]):
        positions = x + dx + (np.arange(n)-(n-1)/2)*min(6,24/max(n-1,1))
        ax.scatter(positions,np.full(n,y(days)),s=(4.9*unit)**2,
                   edgecolors=(red,blue)[i%2],facecolors="none",linewidths=2.35*unit,zorder=3)
    label(x,315,str(sum(n for _,n in rows)),17.5,fontfamily="DejaVu Sans")
    name = ("甲","乙")[i%2] + str([1,2,4,5][i//2])
    label(x-11,362,name,17.8,rotation=45)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

