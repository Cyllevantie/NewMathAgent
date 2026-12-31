# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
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

def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.73, .29, .88, .14])
    return ["#f8daaf", "#e69a21", "#d19bc9", "#9759a6"]

# 按两组独立纵轴估读的正向和反向计数。
series = [
    (101, 6000/200.4, [-4000,0,6000], [0,100,145,5960,0,130,0,0], [82,280,1650,4670,0,157,0,0]),
    (248.4, 2000/159.3, [-1000,0,2000], [0,0,42,2680,0,0,0,0], [36,0,571,1775,0,0,0,0])
]
pos, neg, a, b = _resolve_colors()
fig = plt.figure(figsize=(4.23,6.6))
ax = fig.add_axes((0,0,1,1), xlim=(0,423), ylim=(660,0))
ax.set_axis_off()
ink = "#201c1d"

def label(x,y,s,size=18,align="center",**kw):
    ax.text(x,y,s,fontsize=size*.72,ha=align,va="center",color=ink,**kw)

def line(x1,x2,y1,y2=None):
    ax.plot([x1,x2],[y1,y1 if y2 is None else y2],color=ink,lw=.65,solid_capstyle="butt")

def rect(x,y,w,h,c):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ink,lw=.68))

label(53,55,"G",37,weight="bold",fontname="Arial")
for y,c,name in [(99,pos,"(+) 正向"),(122.5,neg,"(−) 反向")]:
    rect(195.7,y-7.3,14.5,14.6,c)
    label(215,y-1,name,17.8,"left")
label(166,146,"模板",20)
label(313,146,"重复连接点",20)
label(51,361,"归一化读取计数",20,rotation=90)
for y,name in [(573,"条件甲"),(589,"条件乙"),(613,"组别")]:
    label(96,y,name,14.4,"right")

zero = 391.5
for x0,scale,ticks,up,down in series:
    line(x0,x0,171,551)
    for val in ticks:
        y = zero-val/scale
        line(x0-5,x0,y)
        label(x0-(12 if val==0 else 6),y-1,str(val).replace("-","−"),18.5,"right",fontname="Arial")
    line(x0,x0+125,565.1)
    xs = x0+12.85+np.arange(8)*14.32
    for i,x in enumerate(xs):
        if up[i]:
            rect(x-5.76,zero,11.52,-up[i]/scale,pos)
        if down[i]:
            rect(x-5.76,zero,11.52,down[i]/scale,neg)
        line(x-6.2,x+6.2,zero)
        for y,mask,c in [(572.8,1,a),(588.7,2,b)]:
            ax.add_patch(Circle((x,y),5.35,facecolor=c if i & mask else "white",edgecolor=ink,lw=.66))
    for mid,group in [(x0+32,"基准"),(x0+92.7,"变体组")]:
        line(mid-27.5,mid+27.5,601.6)
        label(mid,613,group,16)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
