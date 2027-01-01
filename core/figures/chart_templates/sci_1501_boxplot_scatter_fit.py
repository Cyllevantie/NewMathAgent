# -*- coding: utf-8 -*-
"""双指标随时间的箱线对比。箱线和离群值均为读图估计。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D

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

# 各行依次为下须、下四分位数、中位数、上四分位数、上须和离群点。
PANELS = [
    ("振幅（归一化）", 185, 851, [
        (.303, .351, .441, .475, .544, [.219,.250,.267,.291,.556,.587,.604,.681]),
        (.663, .720, .766, .797, .867, [.620,.626,.642,.873,.894,.905,.932]),
        (.556, .623, .665, .705, .759, [.416,.422,.429,.553,.760,.774,.798,.812]),
        (.270, .304, .363, .461, .538, [.161,.214,.249,.258,.548,.553,.626,.637])
    ]),
    ("占空比", 742, 848, [
        (.294, .342, .423, .461, .501, [.173,.228,.247,.293,.501,.510,.529,.534]),
        (.438, .510, .542, .575, .645, [.355,.420,.425,.645,.659,.669]),
        (.370, .398, .436, .454, .507, [.343,.350,.369,.505,.521,.526,.557]),
        (.221, .290, .356, .425, .470, [.177,.191,.204,.220,.497,.515,.536,.587])
    ])
]
LABELS = ["-20–0 分钟", "0–35 分钟", "35–70 分钟", ">70 分钟"]


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [(p[i % len(p)], .60*np.array(to_rgb(p[i % len(p)]))+.4) for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [(cm(t), cm(t-.18)) for t in (.25,.85,.65,.45)]
    return list(zip(["#214D87","#242424","#234F87","#4C70A0"],
                    ["#D5DDE8","#5D7AA1","#849ABA","#ADBBD0"]))


def draw():
    fig = plt.figure(figsize=(11.88,10.76))
    ax = fig.add_axes([0,0,1,1], xlim=(0,1188), ylim=(1076,0))
    ax.axis("off")
    pt = 72/100
    def line(x, y, c="black", w=3.7, cap="butt"):
        ax.plot(x, y, color=c, lw=w*pt, solid_capstyle=cap, solid_joinstyle="miter")

    def label(x, y, s, size=43, **kwargs):
        ax.text(x,y,s,fontsize=size*pt,va="center",ha="center",**kwargs)

    label(66,120,"L",62,fontweight="bold",fontfamily="Arial")
    palette = colors()
    for j,(name,left,zero,rows) in enumerate(PANELS):
        top = zero-511
        line([left,left,left+391],[top-2,zero,zero],cap="round")
        label(left-67,zero-264,name,45,rotation=90)
        for val in [0,.5,1]:
            y = zero-val*511
            line([left-(12 if val==.5 else 22),left],[y,y],cap="round")
            if val != .5:
                label(left-36,y-1,str(val),44,fontfamily="Arial")
        for i,(row,(edge,fill)) in enumerate(zip(rows,palette)):
            x = left+59.4+i*89.7
            lo,q1,med,q3,hi = zero-511*np.array(row[:5])
            line([x,x],[zero,zero+22],cap="round")
            # 将倾斜标签按真实字形边界右对齐，留出刻度末端间隙。
            glyphs = TextPath((0,0), LABELS[i], size=39)
            bounds = glyphs.get_extents()
            placement = (Affine2D().translate(-bounds.x1, -bounds.y0-bounds.height/2)
                         .scale(1,-1).rotate_deg(-45).translate(x+15,zero+40))
            ax.add_patch(PathPatch(glyphs, transform=placement+ax.transData,
                                   facecolor="black", edgecolor="none"))
            line([x,x],[lo,hi],edge)
            for end in (lo,hi):
                line([x-15,x+15],[end,end],edge)
            ax.add_patch(Rectangle((x-28.4,q3),56.8,q1-q3,fc=fill,ec=edge,
                                   lw=3.8*pt,joinstyle="round",zorder=3))
            ax.plot([x-28.4,x+28.4],[med,med],c=edge,lw=3.8*pt,zorder=4,solid_capstyle="butt")
            ys = zero-511*np.array(row[5])
            ax.scatter(np.full_like(ys,x),ys,s=(10*pt)**2,edgecolors=edge,
                       facecolors=fill,linewidths=3.7*pt,alpha=.73,zorder=5)
        for k in range(1,4):
            start = left+59.4
            end = start+k*89.7
            y = (314 if j==0 else 445)-(k-1)*107.5
            line([start,start,end,end],[y+30,y,y,y+30],cap="round")
            mid = (start+end)/2
            if j==1 and k==2:
                label(mid,y-39,"不显著",34)
            else:
                for cx in mid+np.array([-46,-14,18,50]):
                    for angle in np.deg2rad([30,90,150]):
                        dx,dy = 11.6*np.array([np.cos(angle),np.sin(angle)])
                        line([cx-dx,cx+dx],[y-34-dy,y-34+dy],w=4.4)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
