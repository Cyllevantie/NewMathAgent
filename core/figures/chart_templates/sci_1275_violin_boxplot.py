# -*- coding: utf-8 -*-
"""双组分布。散点与密度曲线依据图示估读，不代表实测记录。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Rectangle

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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.24, .85])
    return "#f96e48", "#ffe891"


# 各节点给出指标值和相对半宽，独立保留密度长尾及肩部。
profiles = [
    ([-1.05,-.66,-.43,-.18,.15,.38,.63,1.04,1.75,2.4,2.9,3.58,4.4,4.9,5.9,6.6,7,7.55,8.3,9.2,9.8,10.36],
     [0,.018,.09,.25,.51,.6,.62,.59,.35,.218,.13,.05,.012,.009,.008,.024,.017,.003,.003,.025,.008,0]),
    ([-1.25,-.83,-.54,-.22,.03,.36,.85,1.24,1.54,1.79,2.28,2.7,3.24,3.74,4.53],
     [0,.03,.12,.32,.56,.75,.51,.45,.45,.4,.17,.066,.078,.039,0])
]
# 箱体下缘、中线、上缘和上须
boxes = [(.5,1.14,1.94,3.98),(.26,.66,1.57,3.21)]
rng = np.random.default_rng(8810)
samples = [
    np.r_[rng.uniform(.04,.5,33), rng.uniform(.5,1.14,32), rng.uniform(1.14,1.94,30),
          rng.uniform(1.94,2.52,13),rng.uniform(2.62,3.39,9),
          3.48,3.62,3.94,3.96,4.48,5.52,6.54,6.65,9.14,9.27],
    [.06,.1,.14,.21,.24,.28,.45,.56,.65,.78,.83,1.17,1.54,1.57,1.6,1.73,1.79,1.85,3.2]
]
ink = "#231f20"
fig = plt.figure(figsize=(5.73,5.76), dpi=100)
ax = fig.add_axes([181.6/573,122/576,350.6/573,340.2/576])
ax.set(xlim=(-.6,1.6),ylim=(-1.8,10.92))
for side in ("left","bottom"):
    ax.spines[side].set(color=ink,linewidth=.94)
ax.spines[["top","right"]].set_visible(False)
ax.tick_params(colors=ink,length=5.2,width=.9,pad=6,labelsize=17.4)
ax.set_yticks([0,2.5,5,7.5,10],["0","2.5","5.0","7.5","10.0"])
ax.set_xticks([0,1],["甲型$^{+}$","乙型$^{+}$"])
ax.set_xlabel("样本亚型",fontsize=17.5,color=ink,labelpad=6)
ax.set_ylabel("单元平均信号覆盖面积\n（平方微米）",fontsize=16.8,color=ink,labelpad=8,linespacing=1.14)

for i, color in enumerate(colors()):
    knots, widths = profiles[i]
    y = np.linspace(knots[0],knots[-1],600)
    half = PchipInterpolator(knots,widths)(y)/2
    ax.fill_betweenx(y,i-half,i+half,facecolor=matplotlib.colors.to_rgba(color,.43 if i==0 else .33),
                     edgecolor=ink,linewidth=.94)
    lo, med, hi, whisker = boxes[i]
    ax.vlines(i,min(samples[i]),whisker,color=ink,lw=.93)
    ax.add_patch(Rectangle((i-.112,lo),.224,hi-lo,facecolor=color,edgecolor=ink,lw=.92,zorder=2))
    ax.hlines(med,i-.112,i+.112,color=ink,lw=1.65,zorder=3)
    ax.scatter(i+rng.uniform(-.077,.077,len(samples[i])),samples[i],s=6.7,color=ink,linewidths=0,zorder=4)

ax.plot([0,1.055],[10.66,10.66],color=ink,lw=.94)
ax.text(.528,10.83,"$P$ = 0.0264",ha="center",va="bottom",fontsize=17.4,color=ink)
fig.text(.064,.887,"i",family="DejaVu Sans",fontsize=22.7,fontweight="bold",color=ink)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.text(10/573,10/576," ",fontsize=1,va="bottom")
fig.text(1-10/573,1-10/576," ",fontsize=1,va="top",ha="right")
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

