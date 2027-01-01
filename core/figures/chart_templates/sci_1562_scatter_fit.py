# -*- coding: utf-8 -*-
"""两组样本的相对占比。点位按公开图示估读，非原始观测值。"""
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


def palette():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in (1, 0, 3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.15, .8, .6])
    return ["#000000", "#ff0000", "#ff3817"]


# 每行自上至下列出估读值和横向错位量，避免密集处的点完全遮挡。
def series(levels, offsets):
    assert len(levels) == len(offsets)
    return np.array(levels), np.array(offsets)


control = series(
    [.365,.296,.273,.258,.237,.205,.203,.193,.175,.161,.157,.129,.12,.089,.073,.046,.023],
    [0,17,-6,6,29,-6,17,6,-17,29,-29,6,17,-17,17,6,-17])
low = series(
    [1.08,.46,.433,.429,.407,.391,.258,.251,.243,.236,.222,.211,.20,.192,.18,.17,.161,.15,.142,.137,.125,.118,.11,.108,.096,.085],
    [0,11,-12,-6,5,0,-12,6,11,0,21,-23,1,-3,-10,19,-22,7,-15,24,0,15,-25,-5,8,23])
high = series(
    [1.545,1.519,1.44,1.318,1.296,1.20,.752,.56,.538,.512,.42,.39,.37,.35,.33,.32,.315,.30,.292,.279,.274,.263,.255,.25,.246,.24,.235,.23,.226,.22,.212,.209,.202,.198,.19,.185,.18,.179,.175,.169,.164,.161,.158,.151,.148,.14,.136,.13,.129,.126,.123,.12,.118,.115,.11,.103],
    [2,-2,0,2,-2,0,0,-1,-1,2,-2,0,2,6,-6,0,4,-11,9,-4,3,10,-10,0,6,15,-16,21,-8,2,-22,14,-13,-3,24,-21,11,-7,1,20,-15,26,-24,7,15,-20,22,3,-12,11,-5,19,-24,26,-14,9])
merged = np.sort(np.r_[low[0],high[0]])[::-1]
# 总组与两个子组使用相同的观测值。
all_group = series(merged, [0]*8 + [-2,2,1,0,-4,4,0,-5,5,1,-6,6,0] +
                   [0,10,-10,20,-20,5,-5,15,-15,25,-25]*5 + [0,10,-10,20,-20,4])
base = series(
    [10.3,3.30,3.06,2.01,1.98,1.63,1.55,1.46,1.29,1.2,1.1,1.01,.94,.87,.82,.77,.68,.62,.55,.48,.43,.36,.33,.31,.29,.25,.22,.2,.18,.15,.13,.12,.11,.09,.08,.065,.05,.03,.02],
    [0,0,0,-2,2,-7,-1,7,3,-4,1,-12,9,-4,14,-9,4,-2,-28,-9,6,24,-21,-14,-5,4,12,19,-26,-8,8,26,-18,17,1,-31,29,-11,11])
test = series(
    [10.95,7.61,7.19,6.81,6.59,5.99,5.7,5.07,4.65,4.56,3.6,3.2,2.81,2.78,2.61,2.58,2.19,1.94,1.93,1.19,.71,.62,.46,.4,.31,.28,.2,.07,.05],
    [0,10,0,-10,0,-10,0,-10,0,10,-10,0,-20,-10,0,10,-10,0,10,0,-31,10,-20,0,-10,21,-31,10,31])


def draw():
    black, red, vermilion = palette()
    W, H = 1365, 796
    fig = plt.figure(figsize=(W/120,H/120),dpi=120)
    ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
    ax.set_axis_off()

    def label(x,y,s,size,**kw):
        ax.text(x,y,s,ha="center",va="center",fontsize=size*.6,**kw)

    def line(x,y,color="black",width=3.4):
        ax.plot(x,y,color=color,lw=width*.6,solid_capstyle="butt")

    for x,y,letter,mid,num in [(69,94,"I",482,2),(924,83,"J",1152,3)]:
        label(x,y,letter,64,weight="bold",family="Arial")
        label(mid,97,f"样本队列 {num}",38)
        label(mid,160,"目标信号甲",34,style="italic",weight="bold")

    panels = [
        (193,434,597,177.3,79,319,"0.05",
         [(261,control,.17,.27,"基准","对照组",black),(365,all_group,.325,.67,"综合","测试组",vermilion)]),
        (613.5,856,592,176,510,764,"0.05",
         [(682,low,.23,.46,"状态甲","",black),(786,high,.36,.75,"状态乙","",black)]),
        (1043.5,1303,595,26,963,1182,"0.001",
         [(1117,base,.9,2.75,"基准","对照组",black),(1229,test,3.1,6.04,"综合","测试组",red)])]
    for i,(left,right,y0,scale,lx,px,p,groups) in enumerate(panels):
        ticks = range(0,16,5) if i==2 else np.arange(0,2.01,.5)
        line([left,left],[y0-ticks[-1]*scale,y0],width=4 if i==2 else 3.1)
        line([left,right],[y0]*2,width=4 if i==2 else 3.1)
        for t in ticks:
            y = y0-scale*t
            line([left-16,left],[y,y],width=4 if i==2 else 3)
            ax.text(left-21,y+(-5 if t==0 else 7 if t==ticks[-1] and i!=2 else 3),
                  str(t) if i==2 else f"{t:.1f}",fontsize=21,ha="right",va="center",family="Arial")
        label(lx,413 if i==2 else 418,"目标信号相对占比" if i==2 else "目标信号相对占比（%）",38,rotation=90)
        label(px,272,r"$\mathit{P}$ < "+p,31,family="Arial")
        for j,(x,(values,offset),mean,cap,name,sub,c) in enumerate(groups):
            edge = black if i==1 or not j else c
            fill = ("#858585" if j==0 else "#ff5946") if not any(os.getenv(a) for a in ["NMA_FIG_PALETTE","NMA_FIG_CUSTOM_COLORS","NMA_FIG_CMAP"]) else (black if not j else vermilion)
            w = 68 if i==2 else 64
            ybar,ytop = y0-scale*mean, y0-scale*cap
            ax.add_patch(plt.Rectangle((x-w/2,ybar),w,y0-ybar,edgecolor=edge,
                facecolor=fill if i==1 else "none",lw=[2.9,3.1,3.5][i],joinstyle="miter"))
            line([x,x],[ytop,ybar],edge,1.8)
            line([x-19,x+19],[ytop]*2,edge,1.8)
            line([x,x],[y0,y0+16],width=4 if i==2 else 3.2)
            ax.scatter(x+offset,y0-scale*values,s=(.6*[10.2,10.6,11.8][i])**2,
                       color=c,linewidths=0,zorder=4)
            tx = [[260,405],[671,800],[1101,1234]][i][j]
            label(tx,631 if i==2 else 628,name,32)
            if sub:
                label(tx,674 if i==2 else 671,sub,32)
            label(tx,[717,673,720][i],f"(n={len(values)})",35,family="Arial")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
