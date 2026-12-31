# -*- coding: utf-8 -*-
"""双区域分阶段角度分布。轮廓和各区间点数均据示意图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Arc, FancyArrow, PathPatch
from matplotlib.path import Path as MPath
from scipy.interpolate import PchipInterpolator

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
    base = ["#ffa500", "#ff3300", "#009e73", "#0066ff", "#56c2ff", "#ff0000", "#10bd70"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.92,len(base)))
    return base

colors = _resolve_colors()
fig = plt.figure(figsize=(12.68, 6.07))
canvas = fig.add_axes([0,0,1,1], xlim=(0,1268), ylim=(607,0))
canvas.axis("off")

def label(x,y,s,size=23,**kw):
    canvas.text(x,y,s,fontsize=.72*size,ha=kw.pop("ha","center"),va="center",**kw)

def line(x,y,color="black",w=1.5,**kw):
    canvas.plot(x,y,color=color,lw=w*.72,solid_capstyle="butt",**kw)

def emblem(x,side):
    edge = "#aeaeae"
    def path(points,codes,ec=edge,fc="none",w=1.3):
        p = MPath(np.array(points) + [x,0], codes)
        canvas.add_patch(PathPatch(p, facecolor=fc,edgecolor=ec,lw=w*.72))
    path([(-15,67),(-28,76),(-36,128),(0,129),(36,128),(28,76),(15,67)], [1]+[4]*6)
    path([(-12,71),(-24,65),(-15,53),(-6,56),(-3,53),(3,53),(6,56),(15,53),(22,65),(12,71),
          (24,92),(27,124),(0,124),(-27,124),(-24,92),(-12,71)], [1]+[4]*15)
    path([(-19,96),(-8,99),(6,98),(20,91),(23,109),(18,123),(0,124),(-15,124),(-22,112),(-19,96)], [1]+[4]*9,fc="#d4ffff")
    for dx,dy in [(-19,100),(-19,105),(-17,110),(-13,116),(-7,122),(0,124),(6,123),(14,118),(18,112),(20,105),(20,97)]:
        line([x+1,x+dx],[105,dy],edge,1)
    if side:
        path([(-19,96),(-22,112),(-15,124),(0,124),(18,123),(23,109),(20,91)], [1]+[4]*6,colors[6],w=1.8)
    else:
        path([(-19,96),(-8,99),(6,98),(20,91)], [1,4,4,4],colors[5],w=1.8)
    canvas.add_patch(Ellipse((x+1,102),5,15,angle=-10,ec=edge,fc="white",lw=.9,zorder=3))
    label(x+(34 if side else 31),108 if side else 91,"乙区" if side else "甲区",19,color=colors[6 if side else 5],ha="left")

def orientation(x,y,a,curved):
    v=np.array([np.cos(np.deg2rad(a)),np.sin(np.deg2rad(a))])
    if curved:
        canvas.add_patch(Arc((620,y-34),100,92,theta1=5,theta2=94,lw=1.15))
    else:
        line([98,149],[136 if y<200 else 447]*2)
    canvas.add_patch(Ellipse((x,y),36,12,angle=a,edgecolor="black",facecolor="#beffff",linestyle=(0,(1.6,1.4)),lw=1.1))
    line(x+np.array([-17,17])*v[0],y+np.array([-17,17])*v[1],colors[1],1.7)
    dx,dy=([21,23] if curved else [0,-(23 if y<200 else 40)])
    canvas.add_patch(FancyArrow(x,y,dx,dy,width=1.9,head_width=10,head_length=12,length_includes_head=True,shape="full",overhang=.25,color=colors[6],lw=.25,zorder=3))
    canvas.plot(x,y,"k.",ms=3,zorder=4)

# Half-width estimates at ten-degree intervals, with an extra sample at 85°.
profiles = [
    [[1,4,9,11,12,11,13,18,21,19,14],[1,3,7,10,12,12,12,18,22,21,15],
     [1,2,3,7,10,11,14,21,25,23,16],[2,5,5,7,10,13,15,19,22,21,16],
     [2,4,6,9,10,11,13,20,23,21,15],[4,6,7,5,3,5,10,17,26,26,22]],
    [[1,5,10,13,14,13,14,18,19,17,12],[1,5,10,12,12,12,13,18,20,18,13],
     [3,8,13,14,13,12,12,13,14,13,11],[5,12,15,15,13,10,10,11,12,12,10],
     [5,13,15,15,13,11,10,12,13,13,12],[11,22,27,21,12,9,7,6,5,4,2]]]
counts = [
    [[16,38,64,62,44,51,61,87,115],[22,46,69,76,74,65,82,107,135],
     [7,10,12,23,23,16,28,39,57],[8,9,13,14,19,19,24,31,40],[4,3,6,8,7,8,10,19,23],[4,2,1,1,2,3,5,11,24]],
    [[39,61,91,106,89,88,110,139,157],[42,67,81,93,87,100,111,143,154],
     [47,88,104,96,77,70,94,97,117],[56,107,112,102,86,73,70,77,78],
     [53,101,105,89,70,62,65,84,90],[71,113,86,36,20,19,12,12,9]]]
mix = [[.54,.42,.04,0,0],[.38,.44,.15,.03,0],[.04,.15,.43,.38,0],[0,0,.43,.48,.09],[0,0,0,.77,.23],[0,0,0,0,1]]
medians = [[65.5,68.5,71,67,68,78],[61.5,62.5,49.5,42.5,42.5,24.5]]
rng = np.random.default_rng(8656)
for p,left in enumerate([168,684.5]):
    label(left-104 if not p else left-98,74,"cd"[p],40,fontweight="black",fontfamily="DejaVu Sans")
    emblem(353 if not p else 866,p)
    if p:
        orientation(648,138,-37,True)
        orientation(640,451,50,True)
    else:
        orientation(124,142,0,False)
        orientation(124,465,90,False)
    ax=fig.add_axes([left/1268,172/607,378/1268,277.5/607], xlim=(-.64,5.74),ylim=(-5,95))
    ax.set_yticks([0,30,60,90])
    ax.set_xticks(range(6),[f"[{15*i+15},{15*i+29}]" for i in range(6)],rotation=45,ha="right",rotation_mode="anchor")
    ax.tick_params(length=7,width=.9,pad=7,labelsize=13.6)
    ax.tick_params(axis="x",labelsize=12.3)
    for spine in ax.spines.values():
        spine.set_linewidth(.9)
    label(left+185,544,"系统单元数量",22)
    label(left-84,296,"单元朝向与\n"+("甲" if not p else "乙")+"区边界的夹角 (°)",20,rotation=90,linespacing=1.3)
    for i,profile in enumerate(profiles[p]):
        low = [[2.5,4,5.7,5.5,5,1.5],[.6,1,.7,.7,.8,2]][p][i]
        high = 90 - .17*i
        h = np.array([low,10,20,30,40,50,60,70,80,85,high])
        t=np.linspace(low,high,180)
        w=PchipInterpolator(h,profile)(t)/59.25
        ax.fill_betweenx(t,i-w,i+w,facecolor="none",edgecolor="black",linewidth=1.7)
        vals=np.concatenate([rng.uniform(max(low,10*k),min(high,10*k+10),n) for k,n in enumerate(counts[p][i])])
        groups = rng.choice(5,len(vals),p=mix[i])
        ax.scatter(i+rng.uniform(-.205,.205,len(vals)),vals,s=14.6,linewidths=0,c=[colors[j] for j in groups],alpha=.6)
        ax.plot([i-.30,i+.30],[medians[p][i]]*2,c=colors[5],lw=2.35,solid_capstyle="butt")
        if i:
            label(left+38+59.25*i,140 if i==1 or not p else 144,"不显著" if i==1 or not p else "***",14.5 if i==1 or not p else 25,fontweight="normal" if i==1 or not p else "bold")
label(1142,182,"系统运行阶段",22)
for j in range(5):
    canvas.plot(1092,211+28*j,"o",ms=4.6,mew=0,c=colors[j])
    label(1114,210+28*j,f"阶段{j+1}",21,ha="left")
line([1081,1104],[352,352],colors[5],3.5)
label(1114,351,"中位数",22,ha="left")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

