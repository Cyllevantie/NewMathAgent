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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.85, .55, .15])
    return ["#ff9f00", "#ff272b", "#583e2a"]

orange, red, brown = _resolve_colors()
W, H = 617, 466
fig = plt.figure(figsize=(W/120, H/120))
page = fig.add_axes([0, 0, 1, 1])
page.set(xlim=(0,W), ylim=(H,0))
page.axis("off")

def label(x,y,s,size=23,**kwargs):
    page.text(x,y,s,fontsize=.6*size,va="center",ha="center",**kwargs)

def axes_at(x,top,w,h,ylim,yticks,yticklabels):
    ax = fig.add_axes([x/W, (H-top-h)/H, w/W,h/H])
    ax.patch.set_visible(False)
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks,yticklabels)
    ax.set_xticks([])
    ax.spines[["right","top"]].set_visible(False)
    ax.spines[["left","bottom"]].set_linewidth(1.4)
    ax.tick_params(direction="in",length=2.6,width=1.4,labelsize=14.3,pad=3.8)
    for t in ax.get_yticklabels():
        t.set_fontfamily("Arial")
    return ax

label(266,54,"h",35,fontweight="bold",fontfamily="Arial")
label(178,52,"$n$ = 100",25,fontfamily="Arial")
label(178,78,"次置换",21)
label(67,173,"平均选择指数",21,rotation=90)
label(50,336,"不同区域",21,rotation=90)
label(79,336,"出现概率",21,rotation=90)
label(264,241,"靠近中心的",22,rotation=90)
label(293,235,"入选项占比（%）",22,rotation=90)
label(442,74,"单元选择性",23)
label(563,235,"含义特异性",23,rotation=90)
label(439,416,"选择指数",21)

for start,end in [((425,98),(483,98)), ((540,297),(540,176))]:
    page.arrow(*start,end[0]-start[0],end[1]-start[1],width=2.4,head_length=15,head_width=12,
        color="black",lw=0,length_includes_head=True,overhang=.32)

# 置换样本为据图估算的分布，固定种子保证每次重绘相同。
rng = np.random.default_rng(9182)
a = axes_at(135.5,100.5,70.5,145.3,(.2,.6),np.arange(2,7)/10,[f"0.{i}" for i in range(2,7)])
b = axes_at(137.5,301,62.5,71.8,(0,.5),[0,.25,.5],["0","","0.5"])
vals = np.r_[np.clip(rng.normal(.325,.024,94),.267,.392),.247,.252,.405,.389,.384,.272]
probs = np.r_[np.zeros(89),[.003,.005,.004,.003,.015,.03,.01,.08,.009,.006,.002]]
for ax,values,avg,err in [(a,vals,.325,.006),(b,probs,.006,.017)]:
    ax.set_xlim(-1,1)
    offset = np.clip(rng.normal(0,.31,len(values)), -.73,.78)
    ax.scatter(offset, values, s=7.7, facecolors="none",edgecolors=orange,linewidths=.7,clip_on=False)
    ax.hlines(avg,-.6,.6,color=red,lw=1.15,zorder=3)
    ax.errorbar(0,avg,yerr=err,fmt="none",color="k",capsize=3.8,elinewidth=.8,capthick=.8,zorder=4)

# 四组点位、中心及区间独立估读，纵向偏移仅表现散点错开的位置。
groups = [
    (25, .58, .37,.79,[(.24,-1),(.307,4.5),(.45,-.6),(.54,1.3),(.785,.1),(.79,1.8),(1,.4)]),
    (50, .43, .37,.50,[(.17,-.3),(.25,.7),(.25,2.3),(.28,.9),(.30,-.4),(.37,.5),(.4,-2.3),(.41,-.2),(.41,2.6),(.46,.1),(.51,3.6),(.57,.7),(.62,-.6),(.68,-2),(.75,-.1)]),
    (75, .355,.29,.42,[(.125,1),(.125,1.8),(.16,-1),(.19,1.2),(.215,-1),(.224,2.2),(.26,-2),(.27,-.1),(.305,.4),(.38,-3.3),(.38,-.6),(.41,1),(.43,-2.2),(.45,.5),(.475,-.4),(.49,0),(.5,2),(.54,-.1),(.64,.1)]),
    (100,.25,.18,.315,[(.04,1.7),(.1,-.5),(.116,-1.2),(.13,2.4),(.18,1.6),(.2,-1.7),(.27,-.5),(.28,.7),(.319,2.5),(.38,-1),(.39,.3),(.41,-.3),(.44,1.3)])]
main = axes_at(354,95,176,278.5,(113.2,9.8),[25,50,75,100],["25","50","75","100"])
main.set_xlim(0,1.027)
main.set_xticks([0,1],["0","1"],fontfamily="Arial")
for (pct,mid,lo,hi,points),alpha in zip(groups,[.86,.64,.42,.22]):
    xs,offsets = np.array(points).T
    main.scatter(xs,pct+offsets,s=9.7,color=brown,edgecolors="#aaa6a2",linewidths=.85,alpha=alpha)
    main.vlines(mid,pct-6.8,pct+6.8,color=red,lw=1.26,zorder=3)
    main.errorbar((lo+hi)/2,pct,xerr=(hi-lo)/2,fmt="none",ecolor="black",capsize=2,capthick=1.32,elinewidth=1.32,zorder=4)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)


