# -*- coding: utf-8 -*-
"""三项指标的分组分布。散点与带宽由参考图估读，仅用于版式示例。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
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

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.15), cmap(.75)
    return "#878787", "#2688a0"

inks = colors()
W, H = 2832, 851
trim = 17
fig = plt.figure(figsize=(W/240, (H-2*trim)/240), dpi=240)
ax = fig.add_axes([0, 0, 1, 1], xlim=(0,W), ylim=(H-trim,trim))
ax.set_axis_off()

def label(x,y,s,size=28,weight="normal",color="black",align="center",angle=0):
    ax.text(x,y,s,fontsize=size*.3,weight=weight,color=color,ha=align,va="center",rotation=angle)

def line(x,y,u,v,c="black",w=2,ls="-"):
    ax.plot([x,u],[y,v],lw=w*.3,color=c,ls=ls,dash_capstyle="round",zorder=1)

def card(x,y,k,c):
    # 用微型柱形图区分各编号的数据节点。
    ax.add_patch(FancyBboxPatch((x-39,y-21),78,42,boxstyle="round,pad=0,rounding_size=6",
                               fc="#dedede",ec="#969696",lw=.3))
    for j,h in enumerate(((8,18,13,26),(14,23,9,20),(25,15,21,12),(12,18,25,30))[k]):
        ax.add_patch(Rectangle((x-28+15*j,y+14-h),10,h,fc=c,ec="none",alpha=.76))

def arrow(x,u,y,c):
    line(x,y,u-6,y,c,3.7,(0,(.7,1.7)))
    for dy in (-9,9):
        line(u-10,y+dy,u,y,c,3.6)

label(1424,88,"分组数据与指标分布",33)
line(95,111,2753,111,"#222222",2.8)
label(92,147,"F",59,"bold")
label(1003,147,"G",59,"bold")
label(527,149,"数据分组示意",34,"bold")
label(1810,149,"指标分布",34,"bold")
ax.add_patch(Rectangle((730,214),222,560,fc="#ededed",ec="none"))
label(841,197,"汇总数据",28,color="#555555")
for i,y in enumerate((247,388,530,671)):
    c=inks[i%2]
    for x,k in [(188,0),(840,3)]:
        card(x,y,k,c)
        ax.add_patch(FancyBboxPatch((x-88,y+32),176,30,boxstyle="round,pad=0,rounding_size=15",fc=c,ec="none"))
        label(x,y+47,("数据集甲","数据集乙")[i//2],22,color="white")
        label(x,y+84,"序列 02" if i%2 else "序列 01",26)
    if i%2:
        for x,u in ((229,348),(442,580),(677,787)):
            arrow(x,u,y,c)
        for j,x in enumerate((401,634)):
            card(x,y,j+1,c)
            label(x,y+84,f"节点 0{j+1}",26)
            label(x-63,y-46,f"编号 {j+1}",24,color="#555555",angle=45)
    else:
        arrow(229,787,y,c)

# 各列依次为观测值、点的横向偏移、核宽度、最大半宽。
samples=[
 [([23,22.6,22.6,21.6,20.8,19.8],[-2,-2,9,-10,-8,7],.77,23.5),
  ([30.5,29.1,29.1,28.5,27.5,25.6],[-5,-6,20,-4,-8,3],.67,24),
  ([23,22.5,22.3,21.9,21.8,19.5],[8,-18,8,30,-6,-12],.34,46.5),
  ([30,28,27.8,27.1,26.1,26], [7,-16,-15,-13,-15,-12],.75,18)],
 [([39.5,36.8,33.5,32,32,30.5],[12,14,-3,-30,-27,-23],2.0,31),
  ([43,42,41,37,36,34],[0,19,17,-11,-9,5],2.25,21),
  ([38,33,32,30.5,30,30],[-10,-1,8,43,-17,25],1.25,47),
  ([46,40,37,36,36,33],[-9,3,-16,-8,14,-11],1.65,33)],
 [([2.08,1.48,1.46,1.45,1.44,1.4],[-18,5,-7,-7,-35,9],.024,46),
  ([4.2,3.5,3.3,3.03,3,2.8],[0,0,-2,-4,0,3],.22,5),
  ([1.8,1.7,1.6,1.31,1.3,1.2],[1,-3,6,-3,2,-3],.15,8),
  ([3.6,3.1,2.9,2.72,2.7,1.9],[-1,4,-2,1,3,2],.22,5)]
]

def violin(x,values,offset,bw,radius,ink,scale):
    t=np.linspace(min(values)-3*bw,max(values)+3*bw,350)
    density=np.exp(-.5*((t[:,None]-values)/bw)**2).sum(axis=1)
    r=radius*density/density.max()
    ax.fill_betweenx(scale(t),x-r,x+r,color=ink,alpha=.5,lw=0,zorder=2)
    ax.scatter(x+np.array(offset),scale(np.array(values)),s=7,c=[ink],edgecolors="none",zorder=3)
    mean=scale(np.mean(values))
    ax.plot([x-10.5,x+10.5],[mean,mean],color="white",lw=1.5,solid_capstyle="butt",zorder=4)

for i,(center,base,step,unit,ticks) in enumerate([
        (1310,20,19,533,[20,25,30]),(1822,25,10.98,578,[25,30,35,40,45,50]),
        (2325,1,68.75,561,[1,2,3,4,5])]):
    def scale(a):
        return unit-(a-base)*step
    label(center,249,["总量分布","跨度分布","分量分布"][i],28)
    label(center-282,438,["总量（单位）","跨度（单位）","分量（单位）"][i],27,angle=90)
    for a in np.arange(base-(ticks[1]-base)/2,ticks[-1]+(ticks[1]-base), (ticks[1]-base)/2):
        y=scale(a)
        if 282<=y<=594:
            line(center-226,y,center+226,y,"#eaeaea",2.2 if a in ticks else 1.2)
            if a in ticks:
                label(center-230,y-3,str(int(a)),26,color="#4e4e4e",align="right")
    for j,x in enumerate((center-103,center+103)):
        line(x,284,x,593,"#eaeaea")
        label(x,611,["数据集甲","数据集乙"][j],28,color="#4e4e4e")
    for j,s in enumerate(samples[i]):
        violin(center+(j-1.5)*102.6,*s,inks[j%2],scale)
    for j,value in enumerate([["5.76e-10 ***","0.00185 **","2.67e-08 ***"][i],["0.503","0.38348","0.165"][i]]):
        label(center-174,682+j*34,["序列差异","组间差异"][j],27,align="left")
        label(center-32,682+j*34,"$p$ = "+value,27,align="left")
for j,c in enumerate(inks):
    y=348+j*34
    ax.add_patch(Rectangle((2555,y-16),32,32,fc=to_rgb(c),alpha=.5,ec="none"))
    ax.scatter(2571,y,s=2.5,c=[c],edgecolors="none")
    label(2597,y,f"序列 0{j+1}",27,align="left")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
