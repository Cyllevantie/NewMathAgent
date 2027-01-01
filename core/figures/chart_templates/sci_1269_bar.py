# -*- coding: utf-8 -*-
"""三个样本集的七级评分分布。比例按原图标注录入，绘制时逐行归一化。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
from matplotlib.colors import to_rgb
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
    base = ["#f0f1e9", "#b5d1db", "#77abb8", "#e0d5c5", "#498491", "#bbad98", "#105560"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(7)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.95, .05, 7))
    return base

panels = [
    ("A", "加权样本集", 369, (2507,2577),
     [[17.6,20.4,11.4,15.5,11.1,7.1,17.0], [13.5,20.1,11.3,19.5,9.6,7.7,18.3]]),
    ("B", "全分析样本集", 1153, (1564,960),
     [[17.6,20.1,11.4,15.7,10.1,7.3,17.8], [13.8,19.5,11.7,18.6,10.4,8.1,17.9]]),
    ("C", "匹配样本集", 1946, (792,792),
     [[17.9,21.2,11.4,14.9,10.9,7.1,16.7], [14.0,19.6,11.2,18.2,10.6,8.2,18.2]])
]
W,H = 2244,2602
fig = plt.figure(figsize=(W/240,H/240),dpi=240)
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
colors = _resolve_colors()

def label(x,y,s,size=42,ha="center",bold=False,color="black"):
    numeric = str(s).isascii()
    ax.text(x,y,s,ha=ha,va="center",fontsize=size*.3,color=color,
            fontfamily="Arial" if numeric and any(f.name=="Arial" for f in matplotlib.font_manager.fontManager.ttflist) else "sans-serif",
            weight="bold" if bold else "normal")

def box(x,y,w,h,fc="none",lw=1.35):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor="black",lw=lw))

box(695,18,1117,191,lw=.7)
label(1253,63,"第 90 天综合状态评分",50)
for i,fc in enumerate(colors):
    x = 721+i*156.3
    box(x,134.5,48,48,fc)
    label(x+86,158,i,52)
label(698,304,"状态正常",46,"right")
label(1810,304,"失效",46,"left")
ax.plot([760,1746],[306,306],color="black",lw=.7)
for tip,base in [(728,763),(1779,1744)]:
    ax.add_patch(Polygon([(tip,306),(base,296.5),(base,315.5)],fc="black"))

left,span = 299,1909
for j,(letter,title,top,counts,values) in enumerate(panels):
    ty = [32,1052,1876][j]
    label(31,ty,letter,62,bold=True)
    label([122,95,85][j],ty+3,title,48,"left",True)
    bottom = top+493.5
    for tick in range(0,101,10):
        x = left+span*tick/100
        ax.plot([x,x],[top,bottom],lw=1.35,color="#dddddf",zorder=0)
        ax.plot([x,x],[bottom,bottom+23],lw=.7,color="black")
        label(x,bottom+49,tick,41)
    ax.plot([left,left,left+span],[top,bottom,bottom],color="black",lw=.7)
    label(left+span/2,bottom+126,"样本占比（%）",47)
    data = np.asarray(values)
    edges = left+span*np.cumsum(np.c_[np.zeros(2),data],axis=1)/data.sum(axis=1)[:,None]
    for start,end in edges[:,1:].T:
        ax.plot([start-1,end-1],[top+139,top+279],color="#404040",lw=1.35,
                linestyle=(0,(.01,1.97)),dash_capstyle="round",zorder=.5)
    for r,row in enumerate(data):
        y = top+r*279
        center = y+(100 if j==0 else 69)
        label(146,center-30,f"方案 0{r+1}",47)
        label(146,center+30,f"（数量 {counts[r]}）",40)
        for k,p in enumerate(row):
            x0,x1 = edges[r,k:k+2]
            box(x0,y,x1-x0,139.5,colors[k])
            dark = np.dot(to_rgb(colors[k]),[.299,.587,.114]) < .51
            label((x0+x1)/2,y+70,f"{p:.1f}",color="white" if dark else "black")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
