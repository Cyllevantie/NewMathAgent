# -*- coding: utf-8 -*-
"""七组速率分布。点位为按原图估读的演示数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as Curve
from matplotlib.patches import PathPatch
import numpy as np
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

def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.2,.5,.8,.05])
    return ["#aaaaaa","#61beef","#ff9361","#0000ee"]

# 各层的中心速率及点数
levels = {
    0: [(12,1), (100,3), (120,3), (143,5), (164,5), (186,7), (210,9), (232,7), (253,11), (272,11), (291,11), (309,11), (329,11), (349,11), (373,9), (397,7), (417,7), (438,5), (464,5), (489,3), (510,3), (550,1), (574,1)],
    3: [(91,3), (115,3), (152,5), (174,5), (192,7), (215,7), (235,9), (253,9), (268,11), (289,11), (311,11), (334,11), (351,11), (369,9), (391,7), (413,7), (430,5), (453,3), (472,3), (560,1), (612,1), (626,1)],
    4: [(126,3), (169,3), (205,5), (225,5), (246,5), (263,7), (284,7), (307,9), (335,11), (356,11), (371,11), (389,11), (417,11), (442,7), (461,7), (501,7), (548,3), (580,5), (622,5), (655,2), (670,1), (688,1)],
    6: [(98,1), (136,3), (155,3), (180,5), (205,5), (232,5), (256,6), (296,9), (316,9), (339,9), (361,9), (388,5), (416,5), (465,1), (565,1), (627,1), (685,1)],
}
profiles = [
 [(0,0),(50,4),(120,13),(190,25),(240,33),(280,33),(350,29),(450,15),(525,6),(600,1),(700,0)],
 [(0,31),(15,33),(30,29),(45,19),(60,9),(75,3),(98,1),(175,0)],
 [(0,33),(16,31),(30,23),(50,12),(65,6),(93,2),(155,0)],
 [(0,0),(55,3),(115,12),(180,25),(250,32),(290,33),(345,29),(405,19),(480,8),(535,3),(700,0)],
 [(0,0),(73,3),(140,10),(220,21),(280,28),(355,33),(405,32),(465,22),(525,14),(600,9),(700,3)],
 [(0,32),(14,33),(25,22),(39,13),(54,7),(75,2),(110,0.6),(184,0)],
 [(0,0),(65,4),(140,16),(200,21),(237,24),(316,33),(356,30),(405,20),(465,5),(518,1),(700,0)]]
counts = [147,93,140,140,137,155,78]
centers = np.linspace(203.4,704,7)
rng = np.random.default_rng(8682)

def swarm(i):
    points = []
    if i in levels:
        for h,n in levels[i]:
            dx = np.linspace(-1,1,n) if n>1 else np.zeros(1)
            width = min((n-1)*4.2,30)
            if i==0 and h in (489,510):
                width=14
            if i==4 and 540<h<655:
                width=18
            if i==6 and 140<h<235:
                width=20
            dy = -15*np.abs(dx)**1.55
            if i==4 and h>520:
                dy = dx*8
            points.extend(zip(dx*width+rng.normal(0,.55,n),h+dy+rng.normal(0,2,n)))
    else:
        high = {1:[147,98,94,75,71],2:[127,96,94,84,78,75,73],5:[162,107,90,87,81,78,71,68]}[i]
        points.extend(zip([0,-8,9,-10,8,-15,13,-20],high))
        n = counts[i]-len(high)
        v = np.sort(rng.beta(1.55,[0,2.1,3.5,0,0,2.8][i],n)*71)
        for j,y in enumerate(v):
            width = min(32,49-.48*y)
            points.append((width*(2*((j*.618034)%1)-1),max(5,y)))
    assert len(points)==counts[i]
    return np.array(points).T

fig=plt.figure(figsize=(799/100,676/100),dpi=100)
ax=fig.add_axes([0,0,1,1],xlim=(0,799),ylim=(676,0))
ax.set_axis_off()
def line(x,y,w=1.2,c='black',z=6):
    ax.plot(x,y,color=c,lw=w*.72,solid_capstyle="butt",zorder=z)
def label(x,y,s,size=21,**kw):
    ax.text(x,y,s,va="center",ha=kw.pop("ha","center"),fontsize=size*.72,zorder=7,**kw)
def Y(h):
    return 506.8-h*(373/700)
gray,blue,peach,bar=colors()
marker=Curve.unit_circle().transformed(matplotlib.transforms.Affine2D().scale(.77,1))
for i,x in enumerate(centers):
    dx,h=swarm(i)
    ax.scatter(x+dx,Y(h),s=(8.3*.72)**2,marker=marker,color='black',linewidths=0,zorder=2)
    knots,w=np.array(profiles[i]).T
    v=np.linspace(0,knots[-1],400)
    half=PchipInterpolator(knots,w)(v)
    col=[gray,gray,blue,blue,peach,peach,peach][i]
    ax.fill_betweenx(Y(v),x-half,x+half,fc=matplotlib.colors.to_rgba(col,.17),ec="black",lw=.7,zorder=3)
    line([x-33.4,x+33.4],[Y([281,30,16,289,366,23,310][i])]*2,6,bar)
    label(x+[-0,3,2,3,3,2,2][i],111.5,rf"$n\,=\,{counts[i]}$",20,math_fontfamily="dejavusans")
    label(x,536,["添加剂甲\n对照","添加剂乙\n对照","重启前\n状态","重启后\n状态","停滞前\n状态","停滞中\n状态","重启后\n状态"][i],18,linespacing=1.15)

line([146.7,753.2,753.2,146.7,146.7],[133.8,133.8,506.8,506.8,133.8],1.35)
for tick in range(0,701,100):
    line([136.7,146.7],[Y(tick)]*2,1.35)
    label(131.5,Y(tick),str(tick),21,ha='right')
label(62,320,"运行速率（单位数/分钟）",20,rotation=90)
label(49,52,"h",32,fontweight="black",fontfamily="DejaVu Sans")
for l,r,y,m,s,gap in [(203,457,72.5,327,"不显著",29),(203,286,87.3,244,"****",21),(373,455,87.3,414,"****",21),(535,709,72.5,622,"*",5),(535,617,87.3,576,"****",20),(628,709,87.3,669,"****",20)]:
    line([l,m-gap],[y]*2,1,"#666666")
    line([m+gap,r],[y]*2,1,"#666666")
    label(m,y+(4 if s[0]=="*" else -2),s,17 if s=="不显著" else 24,fontfamily="sans-serif" if s=="不显著" else "Arial")
for l,r,s in [(158,321.5,"模拟\n削减处理"),(331,494,"模块甲削减\n＋标准组件"),(503.5,742,"系统损伤\n＋标准组件")]:
    m=(l+r)/2
    vertices=[(l,571),(l+1,576),(l+5,578),(l+11,578),(m-10,578),(m-4,578),(m-1,580),(m,584),(m+1,580),(m+4,578),(m+10,578),(r-11,578),(r-5,578),(r-1,576),(r,571)]
    ax.add_patch(PathPatch(Curve(vertices,[1,4,4,4,2,4,4,4,4,4,4,2,4,4,4]),fill=False,lw=1.4))
    label(m,611,s,20,linespacing=1.16)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

