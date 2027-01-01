# -*- coding: utf-8 -*-
"""分组分布与配对统计。数值据原图估读，密集散点用固定随机种子模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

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
plt.rcParams["savefig.pad_inches"] = 0
ink, red = "black", "#ff0000"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    ink, red = palette[0], palette[1 % len(palette)]
elif os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    ink, red = cmap(.5), cmap(.85)

W, H = 2917, 2613
fig = plt.figure(figsize=(W/240, H/240), dpi=240)
rng = np.random.default_rng(8984)
groups = ["箱体", "迷宫"]
types = ["甲类", "乙类", "丙类"]

def label(x, y, s, size=54, angle=0, **kw):
    fig.text(x/W, 1-y/H, s, ha="center", va="center", rotation=angle, fontsize=size*.3, **kw)

def axes(x,y,w,h,xt,yt,lim=None):
    ax = fig.add_axes([x/W, 1-y/H, w/W, h/H])
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["left","bottom"]].set(color="#373737", linewidth=.93)
    ax.set_xticks(xt, [f"{v:g}" for v in xt])
    ax.set_yticks(yt, [f"{v:g}" for v in yt])
    ax.set_xlim(*(lim or (xt[0], xt[-1])))
    ax.set_ylim(0,yt[-1])
    ax.tick_params(length=2.75, width=.9, pad=3, color="#373737", labelsize=16.2)
    if xt[0]>=100:
        ax.tick_params(axis="x",pad=9)
    return ax

for letter,x,y in zip("ABCDEF",[24,808,24,2385,1664,2385],[31,31,1396,31,1396,1396]):
    label(x,y,letter,60,weight="bold",family="DejaVu Sans")

# A 空心点与横向平均线
percent = [
    [[70,74.5,80,83,69.5,72.5,81.5,90,68,78,85,78.5,74,82,80.5,70],
     [11,28.5,18.4,16.5,14.5,13.4,23.5,29,18,21,25.6,27,23.4,25,17.5,19],
     [3.5,1,0,5.8,2,6.5,4,2.5,0,1,4,6,5,1,0,1]],
    [[80,72,73,88,81,78,66,87,64,76,89,91,63,88,82,77],
     [14.5,13,28.5,18,17,21,28,45,8,11.5,16,17,11,21,18,19],
     [5,0,6,5,0,1,6,0,0,0,5,8.5,0,0,0,0]]]
for row, values in enumerate(percent):
    y = 511+601*row
    ax = axes(230,y,410,371,[1,2,3],[0,30,60,90],(.5,3.5))
    ax.set_ylim(0,95)
    ax.set_xticklabels(types,fontsize=15.2)
    label(436,y-411,groups[row])
    for i, vals in enumerate(values,1):
        dx=np.array([-36,-17,-7,-4,-3,1,2,6,8,9,13,30,35,-1,-6,4])/137
        ax.scatter(i+dx,vals,s=13,facecolors="none",edgecolors=ink,lw=.85,clip_on=False)
        ax.hlines(np.mean(vals),i-.3,i+.3,color=ink,lw=1.8)
label(75,626,"百分比（%）",56,90)

# B、C 各组直方图。记录横轴范围、观测值、首箱偏移、箱宽与估读柱高。
histograms = [
    [(400,1000,835,28,3.45,[9,0,0,36,18,45,128,137,174,193,193,257,165,202,110,45,45,27,18,27]),
     (40,300,265,36,3.15,[10,10,37,47,120,84,250,120,240,185,250,194,65,47,111,28,19,19,10,10]),
     (0,100,79,18,3.2,[9,18,46,111,46,184,184,194,221,194,249,101,74,129,46,18,9,0,9])],
    [(60,180,161,51,4.47,[18,28,74,120,111,175,111,221,212,185,120,212,92,37,111,0,9,9]),
     (0,60,45,56,5.5,[56,37,83,277,157,369,277,139,277,28,56,65,28]),
     (0,20,13,0,14.9,[61,369,231,139,74,5])],
    [(800,1100,834,110,7.17,[4,4,4,30,19,48,78,126,266,221,262,251,196,148,85,67,33,4,0,4]),
     (160,300,265,12,7.8,[4,4,0,8,19,30,104,115,170,211,307,285,233,185,89,37,19,12,16,8]),
     (0,100,79,30,3.47,[27,12,38,41,75,100,369,156,171,160,145,112,263,52,45,27,27,15,12,4])],
    [(140,220,161,140,10.35,[2,5,11,16,61,50,219,193,315,275,315,140,153,59,20,5,3,1]),
     (0,60,45,74,8.25,[4,8,57,89,165,369,303,369,214,111,109,0,13]),
     (0,20,13,0,13.25,[130,368,230,22,8])]]
for r,row in enumerate(histograms):
    left = 1011 if r<2 else 238
    bottom = [493,1071,1874,2453][r]
    line_y = [62,648,1442,2029][r]
    fig.add_artist(Line2D([(left-10)/W,(left+1259)/W],[1-line_y/H]*2,transform=fig.transFigure,color="black",lw=1.5))
    label(left+635,line_y-33,groups[r%2],51)
    label(left-156,bottom-185,"样本占比",55,90)
    if r%2:
        label(left+625,bottom+123,"回放次数",55)
    for col,(lo,hi,ref,start,width,heights) in enumerate(row):
        x=left+460*col
        peak=.4 if r%2 and col==2 else .2
        ax=axes(x,bottom,330,369,[lo,(lo+hi)/2,hi],[0,peak/2,peak])
        edges=lo+(start+np.arange(len(heights)+1)*width)*(hi-lo)/330
        ax.stairs(np.array(heights)*peak/369, edges, fill=True, color=ink,lw=0)
        ax.vlines(ref,0,peak/2,colors=red,lw=1.95)
        label(x+(221 if r==3 and col==1 else 185),bottom-343,types[col],49)
        label(x+np.clip(330*(ref-lo)/(hi-lo),55,275),bottom-201,"$***$",60)

# D 两种工况的配对观测与均值
pairs = [
    [[2.84,2.04,1.48,1.47,1.23,1.17,.81,.76,.73,.51,.49,.46,.34,.30,.29,.47],
     [.32,.27,.44,.55,.28,.12,.58,.19,.11,0,0,.12,.22,0,.07,.58]],
    [[5.2,5.4,5.25,6.25,5.9,5.1,4.5,4.2,4.1,3.8,3.6,3.3,4.4,4.0,4.1,5.35],
     [5.55,4.9,4.5,.7,4.85,4.35,3.1,2.7,3.2,2.6,3.8,3.3,2.8,1.8,4.2,3.4]]]
def categories(ax):
    ax.set_xticklabels(groups,rotation=52,ha="right",rotation_mode="anchor",fontsize=14.2)
    ax.tick_params(axis="x",pad=7)
for r,(a,b) in enumerate(pairs):
    y=501+599*r
    ax=axes(2720,y,190,367,[0,1],range(4) if not r else range(0,9,2),(-.5,1.5))
    categories(ax)
    label(2571,y-182,["发生频率\n（次/分钟）","回放强度\n（标准分）"][r],50,90,linespacing=1.08)
    label(2815,y-391,"$***$",63)
    if r:
        ax.axhline(1.96,color=red,lw=.85,ls=(0,(9,5)))
    xx=np.array([[0],[1]])+rng.uniform(-.1,.1,(2,len(a)))
    ax.plot(xx,[a,b],color="#888888",lw=.21,zorder=1)
    ax.scatter(xx,[a,b],s=16,edgecolors=ink,facecolors="none",lw=.85,clip_on=False)
    ax.plot([0,1],[np.mean(a),np.mean(b)],"o-",color=ink,ms=7.8,lw=2.7)

# E 重叠比例
for r,heights in enumerate([[2,2,1,1,5,6,3,21,12,29,21,37,42,53,45,63,62,279],
                            [12,0,0,0,0,12,12,12,12,48,36,36,36,60,24,84,60,251]]):
    y=1807+529*r
    ax=axes(1892,y,316,345,[0,50,100],[0,.25,.5])
    ax.stairs(np.array(heights)/690,np.linspace(12 if not r else 8,100,len(heights)+1),fill=True,lw=0,color=ink)
    label(2050,y-349,groups[r],53)
label(1709,1893,"样本占比",55,90)
label(2050,2475,"重叠率（%）",54)

# F 按分位数插值生成点云
ax=axes(2676,1822,240,347,[0,1],[0,300,600],(-.5,1.5))
categories(ax)
label(2462,1648,"重叠时长\n（毫秒）",51,90,linespacing=1.06)
for i,(n,quantiles) in enumerate([(220,[27,47,87,151,238,320,397,489,580]),(38,[20,45,73,136,165,291,327,480,480])]):
    vals=np.interp(np.linspace(0,1,n),[0,.05,.25,.5,.75,.9,.95,.97,1],quantiles)
    dx=np.clip(rng.normal(0,.115,n),-.27,.27)
    ax.scatter(i+dx,vals,s=6.9,color=ink,lw=0)
    ax.hlines(np.mean(vals),i-.3,i+.3,color=ink,lw=1.8)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

