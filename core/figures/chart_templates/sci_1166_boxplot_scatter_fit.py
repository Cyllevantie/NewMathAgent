# -*- coding: utf-8 -*-
"""三项指标的分组比较。分位数和显著性由参考图估读，散点为模拟样本。"""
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
    colors = ["#e1e1e1", "#a48dbc", "#be5c87", "#fa6859"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(4)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .85, 4))
    return colors

# 每组按最小值、1%、5%、下四分位、中位、上四分位、95%、99%、最大值排列。
QUANTILES = [
    [[0,0,.003,.106,.188,.329,.575,.851,.998],
     [0,.028,.05,.104,.308,.452,.524,.646,.77],
     [0,.023,.099,.253,.391,.535,.673,.851,.948],
     [0,.079,.219,.328,.432,.591,.706,.754,.834]],
    [[-2.30,-1.98,-1.48,-1.02,-.82,-.66,-.48,.06,1.08],
     [-1.56,-1.37,-1.24,-.99,-.82,-.69,-.50,-.39,-.06],
     [-1.71,-1.45,-1.1,-.79,-.66,-.51,-.25,.00,.57],
     [-1.50,-1.36,-1.02,-.76,-.64,-.51,-.29,-.17,-.09]],
    [[-2.33,-1.74,-1.02,-.66,-.52,-.41,-.28,.02,.26],
     [-1.74,-1.06,-.80,-.65,-.54,-.40,-.21,-.15,.23],
     [-1.85,-1.59,-.82,-.57,-.46,-.35,-.13,-.08,.42],
     [-1.70,-1.18,-.57,-.50,-.42,-.24,-.05,.14,.44]],
]
SIZES = [[660,64,246,97],[536,49,208,83],[536,49,208,83]]
W, H = 1102, 646
UNIT = 72/110

def swarm(values, scale, rng):
    # 按局部点密度向两侧展开，尾部稀疏样本保持靠近须线。
    distances = np.abs(values[:,None]-values[None,:])*scale
    density = np.sum(np.exp(-.5*(distances/4)**2),axis=1)-1
    radius = np.minimum(14, density*1.65*(scale/326)**.65/(len(values)/100)**1.03)
    return rng.uniform(-1,1,len(values))*radius

def draw():
    fig = plt.figure(figsize=(W/110,H/110))
    fig.text(.011,.021," ",fontsize=1)
    fig.text(.988,.977," ",fontsize=1)
    rng = np.random.default_rng(8698)
    colors = _resolve_colors()
    def label(x,y,s,size=24,**kwargs):
        fig.text(x/W,1-y/H,s,fontsize=size*UNIT,va="center",**kwargs)

    label(46,58,"a",34,fontweight="black",fontfamily="DejaVu Sans")
    for y,caption in zip([512,551,589],["状态甲增强","状态乙减弱或缺失","样本量"]):
        label(231,y,caption,21,ha="right")
    for i,(left,bottom,zero,scale,title,ticks,annotations) in enumerate([
        (240,478,471.5,326.2,"系统变化比例",[0,.5,1],[(130,"*"),(107.5,"****"),(86.7,"****")]),
        (543.6,478,231.8,98.55,"信号强度甲",[-2,-1,0,1],[(110,"不显著"),(84.5,"****"),(63.7,"****")]),
        (845,476.8,182.7,117.6,"信号强度乙",[-2,-1,0,1],[(136,"不显著"),(112,"***"),(90.5,"****")]),
    ]):
        ax = fig.add_axes([left/W,1-bottom/H,209.5/W,(bottom-114)/H])
        ax.set_xlim(0,209.5)
        ax.set_ylim((zero-bottom)/scale,(zero-114)/scale)
        ax.spines[["right","top"]].set_visible(False)
        for sp in ax.spines.values():
            sp.set_linewidth(2.25*UNIT)
        centers = 31.7+np.arange(4)*48.35
        ax.set_xticks(centers,labels=[""]*4)
        major = np.array(ticks)
        if i==2:
            major = major[:-1]
        ax.set_yticks(major,labels=[("1.0" if i==0 and t==1 else f"{t:g}").replace("-","−") for t in major])
        minor = (major[1:]+major[:-1])/2
        ax.set_yticks(np.r_[minor,.5] if i==2 else minor,minor=True)
        ax.tick_params(length=14.7*UNIT,width=2.25*UNIT,pad=8*UNIT,labelsize=24*UNIT)
        ax.tick_params(which="minor",length=7.8*UNIT,width=2.25*UNIT)
        label(left-[85,75,75][i],296,title,24,rotation=90,ha="center")
        for j,(x,q,n,color) in enumerate(zip(centers,QUANTILES[i],SIZES[i],colors)):
            stats = dict(whislo=q[0],q1=q[3],med=q[4],q3=q[5],whishi=q[-1])
            pen = dict(color="black",linewidth=2.15*UNIT)
            ax.bxp([stats],positions=[x],widths=30.5,capwidths=17,
                   showfliers=False,manage_ticks=False,patch_artist=True,
                   boxprops=dict(facecolor=color,edgecolor="black",linewidth=2.2*UNIT),
                   medianprops=pen,capprops=pen,whiskerprops=pen)
            prob = np.linspace(0,1,n)
            prob[1:-1] += rng.uniform(-.49,.49,n-2)/(n-1)
            vals = np.interp(prob,[0,.01,.05,.25,.5,.75,.95,.99,1],q)
            ax.scatter(x+swarm(vals,scale,rng),vals,s=(3.65*UNIT)**2,
                       color="#414141",alpha=.74,linewidths=0,zorder=4)
            for y,txt in zip([514,553,589],["−+"[j%2],"−+"[j//2],str(n)]):
                label(left+x,y,txt,24,ha="center")
        for j,(y,txt) in enumerate(annotations,1):
            a,b = centers[0]-1,centers[j]-1
            ax.plot([a,a,b,b],(zero-np.array([y+6,y,y,y+6]))/scale,
                    color="black",lw=2.3*UNIT,clip_on=False)
            ns = txt=="不显著"
            label(left+(a+b)/2,y-(12 if ns else 7),txt,16 if ns else 24,ha="center")
    return fig

if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.39,facecolor="#FFFFFF")
    plt.close(fig)

