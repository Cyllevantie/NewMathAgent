# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Ellipse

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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.2), cmap(.8)
    return "#F8766D", "#008890"


# 各组轮廓为按纵轴读数估计的半宽。散点分位数与零值附近的轮廓分别拟合。
profiles = [
    ([0,.002,.005,.009,.2,.9,1.65], [34,14,1,.14,.13,.14,.05]),
    ([0,.03,.065,.10,.17,.23,.29,.36,.48,.68,.84,1,1.14,1.33,1.5,1.72,1.91,2.22],
     [34,33,30,25,14,8,5,4,4.7,6.4,6.7,5.4,4.7,3.2,2,1,.28,.08]),
    ([0,.038,.08,.14,.19,.26,.35,.55,.76,.95,1.18,1.43,1.68,1.92,2.2,2.55,3.27],
     [36.7,35,30,18,10,5,4.3,5,5.1,5.1,4.5,3.1,2.2,1.25,.55,.23,.08]),
    ([0,.045,.09,.16,.23,.32,.38,.45,.57,.73,.91,1.08,1.29,1.49,1.7,1.93,2.14,2.35,2.57,2.89,3.16],
     [36.5,35,31,22,14,8,7,8,11,14,16.2,16.4,15,13.2,11.7,9.5,6.1,3.7,2.4,.7,.08])
]
quantiles = [
    [.11,.23,.28,.32,.35,.38,.42,.48,.51,.55,.67,.81,.84,.89,.97,1.11,1.22,1.37,1.50,1.59,1.65],
    [.29,.36,.43,.5,.57,.62,.68,.74,.8,.84,.89,.95,1,1.08,1.16,1.26,1.35,1.46,1.61,1.81,2.23],
    [.2,.29,.36,.43,.5,.56,.62,.69,.76,.82,.9,.98,1.05,1.14,1.22,1.34,1.46,1.57,1.75,1.95,2.1,2.34,2.7,3.27],
    [.21,.43,.55,.62,.7,.77,.83,.9,.96,1.02,1.09,1.16,1.24,1.31,1.39,1.49,1.59,1.71,1.89,2.11,2.38,2.59,2.91,3.16],
]
counts = [65,222,327,747]
rng = np.random.default_rng(8746)
colors = _resolve_colors()
scale = .75
fig = plt.figure(figsize=(756*scale/72,562*scale/72),dpi=240)
page = fig.add_axes([0,0,1,1], xlim=(0,756), ylim=(562,0))
page.axis("off")


def label(x,y,s,size,**kwargs):
    page.text(x,y,s,fontsize=size*scale,va='center',ha=kwargs.pop("ha","center"),
              weight='bold', **kwargs)


label(60,61,'C',62,fontfamily='Arial')
label(376,65,'指标七',40,style='italic')
page.plot([109,688],[103.5,103.5],lw=4.5*scale,c='k',solid_capstyle='butt')
label(92,317,'指标七的相对信号强度水平',31,rotation=90)
label(155,499,'N=',31)
for x,n in zip([210,293,462,540],counts):
    label(x,499,str(n),30)
for i,(x,y,s) in enumerate([(594,296,'基准\n状态'),(595,385,'组合三\n指标七')]):
    page.add_patch(Ellipse((x,y),34,65,fc=colors[i],ec=colors[i],lw=.45))
    label(x+20,y-2,s,27,ha='left',linespacing=1.06,style='italic' if i else 'normal')

for j,(left,top,right,bottom,zero,unit,centers,ticks) in enumerate([
        (158.5,123,339,475.5,459.8,143.3,[214.8,282.4],np.arange(0,2.1,.5)),
        (395,119,590,475,459,98.8,[455.7,528.7],np.arange(4))]):
    ax = fig.add_axes([left/756,(562-bottom)/562,(right-left)/756,(bottom-top)/562])
    ax.patch.set_visible(False)
    ax.set(xlim=(left,right),ylim=((zero-bottom)/unit,(zero-top)/unit))
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['bottom','left']].set_linewidth(1.95*scale)
    ax.set_xticks([np.mean(centers)],[''])
    ax.set_yticks(ticks,[str(t) for t in ticks])
    ax.tick_params(length=4.8*scale,width=1.8*scale,pad=3.6*scale,labelsize=15*scale)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily('Arial')
    for k,c in enumerate(centers):
        i = 2*j + k
        levels,widths = profiles[i]
        y = np.linspace(0,levels[-1],1500)
        w = PchipInterpolator(levels,widths)(y)
        ax.fill_betweenx(y,c-w,c+w,facecolor=colors[k],edgecolor='black',lw=1.1*scale)
        n = counts[i]
        p = (np.arange(n)+rng.random(n))/n
        p[[0,-1]] = [0,1]
        q = quantiles[i]
        anchors = np.linspace(0,1,21)
        if j:
            anchors = np.r_[anchors[:-1],.98,.993,.998,1]
        values = np.interp(p,anchors,q)
        spread = 15 if not j else 16.3
        x = c + rng.uniform(-spread,spread,n)
        ax.scatter(x,values,s=(3.1*scale)**2,c='black',linewidths=0,zorder=3)
        ax.plot([c-spread,c+spread],[0,0],lw=3.5*scale,c='k',solid_capstyle='round')

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

