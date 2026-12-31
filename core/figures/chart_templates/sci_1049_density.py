# -*- coding: utf-8 -*-
"""不均衡分布和混合专家示意图。柱高及密度轮廓按示意图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch, Rectangle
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
    base = ["#51ac5d", "#dab34e", "#cb703f", "#bb2933", "#be0000", "#686efa",
            "#92a95b", "#040ef6", "#e99099", "#fff154"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

green,gold,copper,red,scarlet,indigo,olive,blue,pink,yellow = _resolve_colors()
fig = plt.figure(figsize=(610/72,469/72))
ax = fig.add_axes([0,0,1,1], xlim=(0,610), ylim=(469,0))
ax.set_axis_off()

def label(x,y,s,size=10,color="black",bold=False,**kw):
    ax.text(x,y,s,fontsize=size,ha="center",va="center",color=color,
            fontweight="bold" if bold else "normal",zorder=8,**kw)

def box(x,y,w,h,r,fill,stroke="none",lw=1,alpha=1):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",
                               facecolor=fill,edgecolor=stroke,lw=lw,alpha=alpha))

def trace(points,c="black",lw=2,**kw):
    ax.plot(*zip(*points),color=c,lw=lw,solid_capstyle="butt",solid_joinstyle="miter",**kw)

def arrow(points,c="black",lw=2):
    a,b = np.array(points[-2:])
    v = (b-a)/np.linalg.norm(b-a)
    n = np.array([-v[1],v[0]])
    root = b-7*v
    trace([*points[:-1],root+.5*v],c,lw)
    ax.add_patch(Polygon([b,root+3.5*n,root-3.5*n],fc=c,ec="none",zorder=3))

box(19,12,573,210,35,"white","black",1.55)
label(302,28,"训练样本的不均衡分布",14,bold=True)
panels = [
    (37,205,"数据集 01\n目标区域定位","阶段",181,20, [76,106,136.5,167],24,
     [5,85,46,9],[green,gold,copper,red],["T1","T2","T3","T4"]),
    (235,393,"数据集 02\n信号模式识别","类别",178.5,24.4,[278.5,314,349],27.5,
     [9,14,73.5],[green,gold,copper],["甲类","乙类","丙类"]),
    (421,582,"数据集 03\n局部异常检测","时长",178.5,24.4,[448,469,491,512,534],17,
     [4.5,32,90,57.5,14],[green,gold,copper,scarlet,indigo],["","20","40","60","80"])]
for left,right,title,attr,bottom,step,xs,w,heights,colors,ticks in panels:
    center=(left+right)/2
    label(center,62,title,10.4,linespacing=1.08)
    label(left-6,130,"训练数据集",8.7,"#505050",rotation=90)
    for gy in np.arange(bottom,80,-step):
        trace([(left,gy),(right,gy)],"#dfdfdf",.85,zorder=1.2)
    for x,h,c,tick in zip(xs,heights,colors,ticks):
        ax.add_patch(Rectangle((x-w/2,bottom-h),w,h,fc=c,zorder=2))
        if tick:
            label(x if attr!="时长" else x-8,193,tick,10.2)
    label(center,207,attr,10.4)
label(76,159,"少数\n样本组",9.4,green,linespacing=1.1)
label(167,156,"少数\n样本组",9.4,red,linespacing=1.1)
for start,end,rad,c in [((67,198),(60,272),.16,green),((178,198),(187,278),-.17,red)]:
    ax.add_patch(FancyArrowPatch(start,end,connectionstyle=f"arc3,rad={rad}",arrowstyle="-|>",
                                 mutation_scale=9,color=c,lw=.95,shrinkA=0,shrinkB=0,zorder=4))

# 每列给定纵向位置和密度半宽，用保形分段三次插值构造小提琴图。
profiles = [
    ([254,270,290,308,320,334,348,356],[.2,3.4,9,12.5,13.3,10.2,3.6,.4]),
    ([250,261,273,282,296,309,324,340,357],[.2,4,10.4,11.5,11.1,12.8,10.4,3.1,.2]),
    ([255,265,277,282,295,308,321,337,358],[.2,5.5,13.7,13,6,4.3,4.4,1.5,.2]),
    ([252,262,274,282,303,319,333,343],[.2,5.3,12.6,13,8.4,6.6,2.4,.2]),
    ([252,260,271,279,290,299,311,317],[.5,5.7,11.1,10.2,11.1,9.8,3.2,.2]),
    ([250,264,278,293,311,326,342,357],[.2,6.2,13.2,11.4,9.1,6.6,1.8,.2]),
    ([252,262,273,278,294,305,319,332,357],[.2,5.2,13.1,12.5,4.1,3.5,3.7,2.1,.1]),
    ([261,268,276,280,287,302,310],[.2,5.4,13.5,9.4,2,1.2,.1])]
for side,dx in enumerate([0,398]):
    label(dx+119,239,"公平性较低" if not side else "公平性提升",9.7,blue)
    label(dx+29,307,"性能（得分）",9,"#555555",rotation=90)
    for i in range(5):
        label(dx+45,254+i*22.6,f"{1-i*.2:.1f}",6.5,"#404040")
        trace([(dx+52,254+i*22.6),(dx+181,254+i*22.6)],"#eeeeee",.3,alpha=.7)
    for k,(xc,c) in enumerate(zip([68,102,135,168],[olive,gold,copper,red])):
        x=xc+dx
        ys,ws=profiles[4*side+k]
        y=np.linspace(ys[0],ys[-1],240)
        half=PchipInterpolator(ys,ws)(y)
        ax.fill_betweenx(y,x-half,x+half,color=c,edgecolor="#866a51",linewidth=.45,alpha=.96,zorder=2)
        for frac,lw in [(.82,.55),(.47,2.2)]:
            lo,hi=np.quantile(np.repeat(y,(half*12).astype(int)),[(1-frac)/2,(1+frac)/2])
            trace([(x,lo),(x,hi)],"#424242",lw,alpha=.56,zorder=3)
        trace([(x,ys[0]+5),(x,ys[-1]-5)],"#333333",.65,ls=(0,(1,2)),alpha=.8,zorder=3)
        label(x,368,"T"+str(k+1),10.2)
    knots=[(64,323),(77,318),(94,313),(111,298),(126,281),(141,274),(167,278)] if not side else [(465,274),(485,279),(504,281),(535,275),(569,274)]
    xx,yy=zip(*knots)
    q=np.linspace(xx[0],xx[-1],150)
    ax.plot(q,PchipInterpolator(xx,yy)(q),color=blue,lw=6.3,alpha=.51,solid_capstyle="butt",zorder=5)
    label(dx+119,386,"阶段",10.5)

# 专家路由、属性切换与反馈通路。
def shadow(x,y,w,h,r):
    for d in range(1,6):
        box(x-d*.36,y+3-d*.36,w+d*.72,h+d*.72,r,"black",alpha=.055)
shadow(205,239.5,203,142,23)
box(205,239.5,203,142,23,"#e7e7e7")
trace([(200,255),(224,255)])
arrow([(251,255),(288,255)])
trace([(293,255),(379,255)],lw=2.6,ls=(0,(1,1)))
arrow([(379,255),(398.5,255),(398.5,263.5),(354,263.5),(354,276)])
arrow([(354,263.5),(269,263.5),(269,285),(288,285)])
arrow([(315,285),(327,285)])
arrow([(381,285),(400,285),(400,317.5),(269,317.5),(269,347.5),(288,347.5)])
arrow([(354,317.5),(354,338.5)])
arrow([(315,347.5),(327,347.5)])
arrow([(381,347.5),(422,347.5)])
trace([(235.5,270),(235.5,285)],blue,2.7,ls=(0,(1,1)))
arrow([(236,304.5),(236,310.5),(354,310.5),(354,294)],blue)
arrow([(236,305),(236,376),(354,376),(354,356)],blue)
for x,y,w,h,fill,s in [(224,244.5,27,21,"white","$h_0$"),(288,274.5,27.5,21.5,"white","$h_{i-1}$"),
                       (288,337,27.5,21.5,"white","$h_i$"),(327.5,276.5,53,17.5,pink,"混合专家"),
                       (327.5,338.5,53,18,pink,"混合专家"),(209.5,287.5,53,17,blue,"属性")]:
    shadow(x,y,w,h,3)
    box(x,y,w,h,3,fill,"black",1.2)
    label(x+w/2,y+h/2,s,13 if s.startswith("$") else 9.8,"white" if s=="属性" else "black")
label(325,327,"反馈",10.3)
label(312,367,"模式切换",10.3,blue)
label(310,398,"分布感知",13.5,blue,True)
label(310,413,"混合专家模型",13.5,"black",True)
ax.add_patch(Polygon([(82.5,456.7),(82.5,429.5),(109.8,429.5),(109.8,404.8),(130.5,404.8),
                      (130.5,429.5),(510.7,429.5),(510.7,410),(503,410),(518,397),(533,410),
                      (525.5,410),(525.5,429.5),(555.5,429.5),(555.5,456.7)],fc=blue,ec="none"))
label(319,443,"提升图像分割模型在不同样本组之间的性能公平性",14.2,yellow,True)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

