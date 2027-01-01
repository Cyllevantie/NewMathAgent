# -*- coding: utf-8 -*-
"""双联主成分图。样本坐标和椭圆范围据图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle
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

def colors():
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        pal = get_palette("auto")
        return [pal[i % len(pal)] for i in range(2)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.18,.76])
    return ['#f47e99', '#97d9a2']

W,H = 1123,651
unit = .5
fig = plt.figure(figsize=(W*unit/72,H*unit/72))
ink = '#231f20'
pal = colors()
legend = pal if any(os.getenv(k) for k in ("NMA_FIG_PALETTE","NMA_FIG_CUSTOM_COLORS","NMA_FIG_CMAP")) else ['#f8c5c7','#cfe6c3']
def label(x,y,s,size,**kwargs):
    fig.text(x/W,1-y/H,s,ha='center',va='center',fontsize=size*unit,color=ink,**kwargs)

label(70,71,"丁",57,weight="bold")
for x,i,name in [(199,0,'甲组'),(383,1,'乙组'),(730.5,0,'甲组'),(913.5,1,'丙组')]:
    fig.add_artist(Rectangle((x/W,1-111/H),53/W,53/H,transform=fig.transFigure,
                             facecolor=legend[i],edgecolor="black",lw=4*unit))
    label(x+109,84,name,41)

# 各面板的原点、每单位横纵长度和主刻度独立设置。
def panel(left,top,side,origin,scale,major,minor,groups,regions):
    ax=fig.add_axes([left/W,1-(top+side)/H,side/W,side/H])
    ox,oy=origin
    sx,sy=scale
    ax.set_xlim((left-ox)/sx,(left+side-ox)/sx)
    ax.set_ylim((oy-top-side)/sy,(oy-top)/sy)
    ax.set_xticks(major)
    ax.set_yticks(major)
    ax.set_xticks(minor,minor=True)
    ax.set_yticks(minor,minor=True)
    ax.tick_params(which="both",length=6*unit,width=4*unit,labelsize=52*unit,
                   pad=2*unit,labelcolor=ink)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily('Arial')
    for spine in ax.spines.values():
        spine.set_linewidth(4*unit)
        spine.set_joinstyle("round")
    for color,(cx,cy,d1,d2,theta) in zip(pal,regions):
        ax.add_patch(Ellipse(((cx-left)/side,1-(cy-top)/side),d1/side,d2/side,
                             angle=theta,transform=ax.transAxes,fc=color,ec="none",alpha=.36))
    for color,group in zip(pal,groups):
        x,y=np.array(group).T
        ax.scatter(x,y,s=(9*unit)**2,c=[color],edgecolors='black',lw=1.35*unit,zorder=3)

panel(199,142.25,343.5,(358.5,326.5),(20.68,21),[-5,0,5],[],
      [[(-3.82,.81),(-4.23,-1.06),(-3.53,-1.66),(-2.30,-.57),(-1.45,-1.51),(-1.03,.20)],
       [(.16,3.70),(1.86,2.58),(1.78,.78),(3.44,1.00),(4.08,-.41),(4.99,-3.82)]],
      [(302,340,134,100,2),(414.6,313.1,319,72,-57.4)])
panel(718.2,143.5,346.8,(906.3,333.4),(15.65,14.1),[-10,0,10],[-5,5],
      [[(-6.36,-2.57),(-6.04,-2.02),(-4.33,.86),(-2.44,1.04),(-2.21,1.14),(.29,8.59)],
       [(.28,-3.27),(.67,.40),(2.55,.63),(3.32,1.38),(3.76,-3.16),(5.24,.20),(5.20,-3.27)]],
      [(851.1,316.9,332,63,55.5),(953.5,347.6,152,145,-18)])
label(363,571,"主成分1(31.6%)",43)
label(896,571,"主成分1(17.2%)",43)
label(117,314,"主成分2(12.2%)",42,rotation=90)
label(625,317,"主成分2(10.8%)",42,rotation=90)
fig.text(0,0," ",fontsize=1)
fig.text(1,1," ",fontsize=1,ha="right",va="top")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
