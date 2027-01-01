# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, PathPatch
from matplotlib.path import Path as Curve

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
    base = ["#6e7071", "#eddbeb", "#bd202e", "#653090", "#19afe6"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = get_palette("auto")
        return [p[i % len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.9,5))
    return base

# 配对观测由图中各列端点估读，遮挡部分按可见斜率延伸。柱高和误差线单独读取。
series = [
    [[206,458,297],[207,495,441],[236,516,361],[236,535,395],
     [335,535,425],[418,535,458],[424,529,467],[424,529,462]],
    [[510,209,344],[498,247,381],[496,273,297],[491,279,448],
     [503,278,428],[509,339,483],[497,373,451],[515,381,437]]
]
bars = [[302,519,415.5],[507,298.5,411]]
errors = [[32,9.5,20.8],[3.2,21.6,22.6]]
ink = "#231f20"
colors = _resolve_colors()
fig = plt.figure(figsize=(7.18,6.83))
ax = fig.add_axes([0,0,1,1], xlim=(0,718), ylim=(683,0))
ax.set_axis_off()

def line(xs,ys,w=1.35,c=ink,**kw):
    ax.plot(xs,ys,lw=w*.72,color=c,solid_capstyle="butt",solid_joinstyle="miter",**kw)

def label(x,y,s,size=25,**kw):
    kw.setdefault("ha","center")
    ax.text(x,y,s,fontsize=size*.72,va="center",**kw)

for j,x0 in enumerate((134,453)):
    xs = x0 + np.array([44,110,175.8])
    label(x0-96 if j==0 else x0-56,53,"甲乙"[j],31,weight="bold",color=ink)
    label(x0+119 if j==0 else x0+110,70,"持续性\n异常状态",24,linespacing=1.03,color=ink)
    line([x0,x0,x0+224.5],[190.8,536.2,536.2])
    ticks = ["0","0.5","1.0","1.5"] if j==0 else ["0","2","4","6","8"]
    for y,t in zip(np.linspace(536.2,190.8,len(ticks)),ticks):
        line([x0,x0+11.5],[y,y],c="black")
        label(x0-12,y,t,26,ha="right",fontname="Arial")
    label(x0-(82 if j==0 else 59),363,["响应阈值（克）","回撤持续时间（秒）"][j],24,rotation=90)
    for k,x in enumerate(xs):
        top=bars[j][k]
        ax.add_patch(Rectangle((x-22,top),44,536.2-top,fc=colors[k],ec=ink,lw=[1,1.65,1][k]))
        caption = ["基准状态","异常＋对照","异常＋干预"][k]
        for i, char in enumerate(reversed(caption)):
            d = (i + 0.5) * 27 / np.sqrt(2)
            label(x+7-d,554+d,char,19,rotation=45)
    for trace in series[j]:
        line(xs,trace,2.45,"#bdbec0",zorder=3)
    for x,y,e in zip(xs,bars[j],errors[j]):
        ax.errorbar(x,y,yerr=e,fmt="none",ecolor="black",elinewidth=.94,capsize=8.25,capthick=.94,zorder=4)
    for l,r,y,s in [(46,174,163.3,("*","**")[j]),(47,101,189.4,"***"),(122,174,189.4,("***","**")[j])]:
        line([x0+l,x0+r],[y,y],1.25)
        label(x0+(l+r)/2+3,y-3,s,28,color=ink,fontname="Arial")
    label(x0+211,513,"###",25,rotation=90,fontname="Arial")

# 两套测量装置的矢量示意
ax.plot([125,164.5],[141.9]*2,lw=4.1,color="#808285",solid_capstyle="round")
ax.plot([81,126],[141.9]*2,lw=6.1,color=colors[3],solid_capstyle="round")
ax.add_patch(PathPatch(Curve([(74,103),(82,115),(80,127),(77,136),(73.5,136),(73.5,162),(79,165),(84,162),(84,144),(79,143),(79,136),(76,136)],
    [1,4,4,4,2,2,3,3,2,2,2,2]),facecolor="white",ec=ink,lw=.95,zorder=4))
ax.add_patch(Polygon([(421,123),(464,140),(460,147)],fc=colors[4],ec="none"))
for x,y in [(486.5,149.8),(480.5,161)]:
    line([421,x],[123,y],2.45)
ax.add_patch(Polygon([(415,120),(418,117.5),(422,123),(416,123)],color=colors[4],zorder=4))

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


