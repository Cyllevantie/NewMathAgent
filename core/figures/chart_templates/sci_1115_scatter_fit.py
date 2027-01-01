# -*- coding: utf-8 -*-
"""分组计数与位置频率。示例点列及频率为图上估读值。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    colors = ["#009400","#db72ff","#006900","#dd73ff","#ff0000"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        colors = [palette[i % len(palette)] for i in [0,1,0,1,2]]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[2:4] = [cmap(.25),cmap(.74)]
    return colors


W,H = 993,525
colors = resolve_colors()
fig = plt.figure(figsize=(W/120,H/120),dpi=120)

def label(x,y,s,size=14,**kw):
    fig.text(x/W,1-y/H,s,ha="center",va="center",fontsize=size*.6,**kw)

def axes(x,top,w,bottom,xmax,ymax):
    ax = fig.add_axes([x/W,1-bottom/H,w/W,(bottom-top)/H])
    ax.set(xlim=(0,xmax),ylim=(0,ymax))
    ax.spines[["top","right"]].set_visible(False)
    for edge in ["bottom","left"]:
        ax.spines[edge].set_linewidth(.8)
    ax.tick_params(direction="out",width=.8,length=4,labelsize=8.5,pad=1.4)
    ax.tick_params(which="minor",length=2.2,width=.8)
    return ax

# 每行给出各整数计数所在点带的半宽，负值表示空行。
bands = [
    [[1,7,12,12,12,6,5,3,3,2],[0,3,5,8,11,12,12,10,8,7,4,3,1,0,0,0,0,-1,0]],
    [[7,11,12,5,7,2,1,0,0],[2,6,11,12,11,8,5,2,2,1,0,0,0]],
]
for i,(left,top,bottom,limit) in enumerate([(122,87.5,240,20),(315,88.5,241,15),(511,89,242,15),(730,87,240,10)]):
    ax = axes(left,top,101,bottom,101,limit)
    step = [10,5,5,5][i]
    ax.set_yticks(np.arange(0,limit+1,step))
    ax.set_yticks(np.arange(step/2,limit,step),minor=True)
    ax.set_xticks([29,73],["14","28"])
    label([51,254,459,674][i],52,"GHIJ"[i],25,fontfamily="Arial")
    label(left+39,54,f"系统 {1+i//2:02d} · 指标{'甲乙'[i%2]}")
    label(left-34,164,"指标"+"甲乙"[i%2]+"变化次数",rotation=90)
    label(left-4,bottom+18,"天数",13)
    for j,center in enumerate([29,73]):
        xs,ys = [],[]
        if i<2:
            for y,width in enumerate(bands[i][j]):
                if width<0:
                    continue
                offsets = np.linspace(-width,width,1+round(width/2.25))
                if width >= 1:
                    offsets = np.concatenate([offsets,offsets[::2]+.9])
                xs.extend(center+offsets)
                ys.extend([y]*len(offsets))
        elif j:
            rows = ([1,0,3,1,4,1,4,1,1,1] if i==2 else [1,0,5,2,6])
            for y,count in enumerate(rows):
                xs.extend(center+(np.arange(count)-(count-1)/2)*(8 if i==2 else 4.8))
                ys.extend([y]*count)
        if xs:
            ax.scatter(xs,ys,s=8.2,edgecolors=colors[i//2],facecolors="none",
                       linewidths=.67,clip_on=False,zorder=3)
            mean = [[3.5,5.6],[2.3,3.6],[0,4.6],[0,3.1]][i][j]
            ax.plot([center-14,center+14],[mean,mean],color="black",lw=.85,zorder=4)
    if i<2:
        level = [19.8,13.4][i]
        ax.plot([29,29,73,73],[level-limit*.05,level,level,level-limit*.05],color="black",lw=.8)
        label(left+51,81+15*i,"∗∗∗∗",14,fontfamily="DejaVu Sans",fontweight="bold")

# 离散位置上的频率峰值，未标出的位置保留低幅起伏或零值。
peaks = [
    {4:1,13:3.4,16:.7,21:1.3,23:2.7,27:10,29:1.5,30:2,31:6,32:20.5,
     33:5,34:1,36:8,41:14.5,44:3.2,48:1,51:7.7,52:4.6,53:11.5,54:6.2,
     55:4.5,57:22,58:4.3,59:2,60:1.6,61:3.6,65:2.8,66:1.6,68:1,69:3.6,
     70:6.4,72:11.6,74:6,76:2.6,77:2.6,78:.9,82:9.2,83:3.7,84:25.4,
     85:1.2,86:1.7,95:4.7,97:3.5,98:6.4,99:7,100:4,101:9.2,102:1.4,
     106:4.9,107:5.8,111:4.5,112:15,114:11.8,116:8,121:2.1,124:1.4},
    {12:5.9,14:5.9,23:23.5,28:17.6,31:23.5,48:5.9,52:17.6,54:11.8,56:11.8,
     60:5.9,62:11.8,63:17.6,65:5.9,70:5.9,71:5.9,72:5.9,76:5.9,78:23.5,
     79:17.6,82:29.4,91:5.9,93:5.9,95:11.8,99:11.8,100:7,104:5.9,128:5.9}
]
for i,(left,xmax,ymax,spans,marks) in enumerate([
    (114.5,130,40,[(25,35),(51,60),(96,119)],[27]),
    (579,140,50,[(25,33.5),(50.5,60),(99,123.5)],[31,52])]):
    ax = axes(left,340.5,361,430.5,xmax,ymax)
    ax.set_xticks(np.arange(0,xmax+1,20))
    ax.set_xticks(np.arange(10,xmax,20),minor=True)
    ax.set_yticks([0,ymax/2,ymax])
    ax.set_yticks([ymax/4,ymax*.75],minor=True)
    label(50+449*i,285,"KL"[i],25,fontfamily="Arial")
    label(277+458*i,306,f"系统 {i+1:02d}",14.5)
    label(142+466*i,326,["样本数 984","样本数 17"][i],13)
    label(left-39,384,"指标乙变化频率（%）",13.5,rotation=90)
    label(264+474*i,466,"指标乙位置")
    vals = np.random.default_rng(8645).uniform(0,.92,xmax+1) if i==0 else np.zeros(xmax+1)
    for k,v in peaks[i].items():
        vals[k] = v
    ax.fill_between(np.arange(xmax+1),vals,color=colors[2+i],lw=0)
    for start,end in spans:
        ax.axvspan(start,end,0,1.03,facecolor="#000000",alpha=.20,lw=0,clip_on=False,zorder=2)
    for j,k in enumerate(marks):
        ax.plot([k,k],[vals[k],ymax*1.03],ls=(0,(1,2.1)),lw=1,color="black",clip_on=False)
        label(left+361*k/xmax,328,"①②"[j],13,color=colors[4])

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.text(12/W,12/H," ",fontsize=1,va="bottom")
fig.text(1-12/W,1-12/H," ",fontsize=1,ha="right",va="top")
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

