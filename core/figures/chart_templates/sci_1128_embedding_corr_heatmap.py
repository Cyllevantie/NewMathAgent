# -*- coding: utf-8 -*-
"""分组相对量和对数倍数变化。散点为图上估读，热图按标注录入。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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
    colors = ["#fc4dcb", "#569fff", "#ff0000", "#606060"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(4)]
    cmap = LinearSegmentedColormap.from_list("change", [(0,"blue"),(2/7,"white"),(1,"red")], N=701)
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    return colors, cmap

(pink, blue, red, grey), cmap = _resolve_colors()
W,H = 2170,2381
s = 72/160
fig = plt.figure(figsize=(W/160,H/160), facecolor="white")

def label(x,y,t,size=23,**kwargs):
    fig.text(x/W,1-y/H,t,fontsize=size*s,ha=kwargs.pop("ha","center"),va=kwargs.pop("va","center"),**kwargs)

def panel(x,y,c):
    label(x,y,c,39,ha="left",weight="black",family="DejaVu Sans")

def axes(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])

def plot_axes(x,y,w,h,top,step):
    ax = axes(x,y,w,h)
    ax.set(xlim=(0,w),ylim=(0,top),yticks=np.arange(0,top+.1,step))
    ax.spines[["right","top"]].set_visible(False)
    for sp in ax.spines.values():
        sp.set_linewidth(1.3*s)
    ax.tick_params(width=1.3*s,length=12*s,pad=11*s,labelsize=22*s)
    return ax

def summary(ax,x,m,e,width,cap):
    ax.errorbar(x,m,yerr=e,fmt="none",ecolor="black",elinewidth=1.25*s,capsize=cap*s,capthick=1.25*s,zorder=4)
    ax.plot([x-width,x+width],[m,m],color="black",lw=2.2*s,zorder=5)

# 各指标顺序对应下方矩阵行号。每行含四组观测值。
data = [
[[.61,.64,.60,.95,1.28,2.04],[1.87,2.2,3,4.9,6.4,11.26],[.62,.66,.77,1.30,1.60],[1.75,2.26,2.55,2.47,2.08,3.16]],
[[.42,.9,.9,.71,1.34,1.52,1.2],[1.25,1.27,1.78,2.94,2.82,3.5,6.7],[.56,.83,.79,1.08,1.18,1.58],[1.56,1.9,2,1.76,2.61,3.18]],
[[.74,.81,.70,1.12,1.32,1.34],[2.49,2.91,3.14,4.05,5.76,6.1,11.62],[.64,.86,.59,1.05,1.02,1.79],[2.25,2.57,2.38,5.36,5.15,6.3]],
[[.64,.72,.63,.77,.71,1.58,1.93],[1.1,1.17,1.35,1.72,1.63,2.67,2.53],[.80,.99,.83,1.05,1.04,1.29],[.94,1.44,1.56,1.53,2.03,2.11]],
[[.66,.73,.75,1.08,.9,1.35,1.53],[1.03,1.4,1.71,2.06,2.45,2.64,4.29],[.88,.69,.76,.42,1.26,1.97],[1.4,1.92,1.78,2.38,2.62,4.46]],
[[.57,.79,.77,.95,1.39,2.11],[1.59,1.6,2.23,3.1,3.97],[.47,.53,.52,.74,.63,3.08],[.77,1.55,1.53,1.94,2.09,2.13]],
[[.80,.95,.86,.99,.98,1.17,1.23],[1.04,1.1,1.07,1.41,1.39,1.45,1.79],[.87,.96,.88,1.05,1.05,1.19],[1.04,1.04,1.03,1.14,1.13,1.29]],
[[.47,1.02,.53,1.33,1.21,1.43,1.74],[.89,1.59,1.58,1.85,2.1,2.53,3.11],[.51,.92,.63,1.11,1.7,1.77],[.45,.62,.47,1.28,1.45,1.44]]]
layouts = [
(120,29,328,397,12,2,1,33,[(160,241,132,"0.0318"),(326,407,131,"0.0003")]),
(638,30,327,397,8,2,2,568,[(672,768,52,"0.0381"),(832,934,52,"0.0036")]),
(1150,33,325,397,12,2,3,1070,[(1186,1275,126,"0.0134"),(1348,1436,125,"0.0159")]),
(1664,33,324,397,4,1,10,1592,[(1697,1787,68,"0.0356"),(1862,1952,68,"0.0161")]),
(119,586,329,955,6,2,6,49,[(160,230,595,"0.0231"),(328,398,596,"0.0229")]),
(641,580,333,955,6,2,8,569,[(687,758,616,"0.0352")]),
(1151,586,329,955,3,1,4,1081,[(1197,1267,668,"0.0219")]),
(1668,581,334,955,4,1,5,1597,[(1715,1786,620,"0.0258")])]
offsets = [
[[-16,0,16,-8,0,0],[-16,-16,16,0,0,0],[-16,5,16,-16,-5],[-16,0,-16,16,16,0]],
[[-16,-16,0,16,-16,16,16],[-16,16,0,-16,16,0,0],[-16,0,16,-16,16,0],[-16,0,-16,16,0,0]],
[[-16,0,16,-8,0,16],[-16,16,-16,0,16,-16,0],[-16,0,16,-8,8,0],[0,-16,16,-16,16,0]],
[[-16,0,16,-8,8,0,0],[-16,16,0,-16,16,-16,16],[-16,0,16,-16,16,0],[0,0,-16,16,0,16]],
[[-16,5,16,-16,-5,-5,5],[0,0,0,0,-16,16,0],[-16,0,16,0,0,0],[0,-16,16,0,0,0]],
[[-16,0,16,-16,0,0],[-16,16,0,0,0],[-16,5,16,-16,-5,0],[0,-8,8,0,-16,16]],
[[-16,0,16,-16,16,-8,8],[-16,0,16,-16,0,16,0],[-16,0,16,-16,16,0],[-16,0,16,-6,6,0]],
[[-16,0,16,-16,16,16,0],[0,-16,16,0,0,0,0],[-16,0,16,0,-16,16],[-16,-16,16,-16,-16,16]]]
for n,(x,y,w,b,top,step,idx,xlabel,brackets) in enumerate(layouts):
    ax = plot_axes(x,y,w,b-y,top,step)
    panel([0,555,1055,1578][n%4],15+550*(n//4),"abcdefgh"[n])
    label(xlabel,(b+y)/2,f"指标{idx:02} 相对基准值",26,rotation=90)
    ticks = np.array([1,2.5,4.5,6])*w/7.08
    ax.set_xticks(ticks,["甲·基准","甲·对照","乙·基准","乙·对照"],rotation=90)
    ax.axvline(w*.495,color="black",ls=(0,(4.2,3)),lw=2.3*s,dash_capstyle="round")
    for g,(t,v) in enumerate(zip(ticks,data[n])):
        ax.scatter(t+np.array(offsets[n][g]),v,s=(15.6*s)**2,marker="o^"[g%2],color=[pink,blue][g//2],lw=0)
        summary(ax,t,np.mean(v),np.std(v,ddof=1)/np.sqrt(len(v)),23,12)
    for a,c,r,p in brackets:
        high = (b-r)*top/(b-y)
        low = high-21*top/(b-y)
        ax.plot([a-x,a-x,c-x,c-x],[low,high,high,low],color="black",lw=1.3*s)
        label((a+c)/2,r-17,p)

# 依次为两种条件下各指标的散点估读值。
series = [
[[1,1.1,.9,.7,2.6,1.2,1],[.5,1,1.4,1.3,.8,1.2,1.5],[.4,.7,.8,1,1.4,1.2,1.3],[.9,2.4,2.6,2.9,2.7,2.5],[0,1.2,1.6,2.1,2.9,3.1,4.3],[.7,.8,1,1.1,1.4,1.5],[1.2,1.4,1.6,2.3,2.8,3.1],[1.8,2.1,4.5,5,5.4,5.8,7],[1,1.2,1.8,2,2.1],[.5,.8,1.4,1.6,2.3],[.6,.9,1.1,1.7,2,2.6,4.2],[.1,.2,.5,.6,.7,.8],[2.2,2.5,2.8,3,3.5,4.7,7.5],[.5,1,1.4,1.9,2,2.2],[.9,1,1.6,2.2,2.9],[.9,1.1,1.2,1.3,1],[1.4,1.5,1.7,2.2],[.7,1,1.2,4.1,4.9,5.7]],
[[1.3,1.6,1.7,1.9,2.3,3],[1.1,1.6,1.8,2.3,2.5],[.7,.9,1.3,1.8,2.1,3.4],[.9,1.3,1.5,1.9,2.7],[.9,1.5,2,2.7,3.5,5.4],[2.5,2.7,3.6,3.9,5.3,7.6],[2.3,2.6,3.2,3.5,8.1,13.6],[3.3,3.7,4.6,7.1,12.9,15,17,20.4,25.1],[.6,.9,1.3,1.8,2],[1.1,1.3,1.5,2,2.4],[3.2,3.7,4,5.6,6.1,8.7,10.8,21,24.7],[1,1.9,2.4,3.6,4.1,6,7.3],[6.2,8.8,10.2,11.2,11.8,13,24.8,30],[1.2,1.4,1.7,2.6,3.5,6.8],[1.5,2,2.8,3.5,4.5,4.8],[1.6,1.9,2.1,2.8,3.6],[3.2,3.8,4.1,5.5,6.4,12.5],[2,2.3,2.9,3.7,4.2,4.9,32,33]],
[[.6,.7,.8,1],[.9,1,1.2,1.9],[.4,.7,1,1.4,2.2],[.8,1,1.2,1.4],[1,1.3,1.5,1.7,6.6],[.8,1,1.1,1.4,1.5],[1.1,1.5,1.7,2.4,2.7],[2,2.5,3.6,4.4,6.7,7],[.5,.7,1.1,1.4,1.6,3.1],[.6,.8,1,1.3,1.6],[.8,1.2,1.3,2.5,2.7],[.3,.5,.8,1.4],[4.3,4.6,5.3,6.8,8.9,10.9],[1.4,1.9,2.5,2.8,3.7],[.9,1.1,1.3,1.6],[1.2,1.3,1.4],[1.2,1.4,1.7],[.8,1.1,1.5,2.9,3.2,3.7,6.1]],
[[1.6,1.7,1.8,2.1],[1,1.4,1.7,2.1,2.7,4.9],[1.9,2.2,2.6,3.2,3.8,6.5],[.6,.9,1.2,1.6,2.6,4.1],[2,2.4,4.2,5.1,5.5,5.9],[2.5,2.7,3.1,3.6,4.1,4.4],[1.4,1.6,2.3,2.6,2.9,3.2],[2.8,3,4,8.1,9.1,9.2],[1.3,2,2.6,3,3.9],[.7,.9,1,1.4],[2.1,4,4.4,7.1,8.6,12.1],[1,1.3,2,4.1,4.4],[8.5,10.9,12.7,14,15.8,19.4,29.4],[1.9,2.2,2.6,3.6,3.8],[1.7,2,2.2,2.5,2.7],[2,2.2,2.5,2.7],[3.4,4,4.5,4.8,5.3,5.5],[2.1,2.4,3.5,3.7,4.3,9.5]]]
order = [4,5,6,7,8,9,11,12,13,14,15,3,1,2,10,16,17,18]
for row,(x,y,w,b,top,c1,c2) in enumerate([(100,1134,1203,1564,35,red,pink),(104,1783,1209,2215,30,grey,blue)]):
    panel(0,y-14,"ij"[row])
    ax = plot_axes(x,y,w,b-y,top,5)
    label(17+row*5,(b+y)/2,"相对于"+"甲乙"[row]+"组初期的指标值",26,rotation=90)
    ticks = np.linspace(29,w-33,18)
    ax.set_xticks(ticks,[""]*18)
    for j,(dx,marker,col) in enumerate([(-12,"o",c1),(13,"D",c2)]):
        for t,v in zip(ticks,series[2*row+j]):
            ax.scatter(np.full(len(v),t+dx)+np.linspace(-1,1,len(v)),v,marker=marker,s=((14 if not j else 10)*s)**2,facecolors="none",edgecolors=col,lw=2.3*s)
            summary(ax,t+dx,np.mean(v),np.std(v,ddof=1)/np.sqrt(len(v)),8,5)
        ax.scatter(142-x,top*(b-y-19-36*j)/(b-y),marker=marker,s=((14 if not j else 10)*s)**2,facecolors="none",edgecolors=col,lw=2.3*s)
        label(164,y+18+36*j,["后期基准","后期对照"][j],23,ha="left")
    for i,(t,idx) in enumerate(zip(ticks,order)):
        label(x+t,b+25,f"指标{idx:02}",22,rotation=90,va="top")
        if i not in ([2,3,4,8,9,17] if not row else [3,9,14]):
            label(x+t,b+114,"*",30,color=c2,weight="bold")
        if i in ([6,7,12,13,16] if not row else [6,7,12,13,16]):
            label(x+t,b+144,"*",30,color=c1,weight="bold")

matrix = np.array([
[2.46,2.91,4.54,3.71,3.21,2.51],[1.24,1.8,2.42,2,1.29,.86],[.31,.12,1.2,1.38,2.02,1.14],
[.05,-.18,.58,.81,.15,-.13],[.06,.28,.81,.9,-.12,-.17],[.84,.09,.55,1.17,2.41,1.14],
[1.36,.21,1.15,1.5,-.55,-.92],[1.43,.3,1.7,1.72,2.32,1.49],[.07,-.16,.92,.74,.73,.01],
[.28,.07,.03,.19,-.92,-1.03],[-.14,-.10,.63,.51,.17,-.10],[.06,-.07,.6,.6,.42,-.04],
[.8,.55,.64,1.33,2.06,.5],[.41,.14,.78,-.05,1.46,-.23],[-.43,-.36,1.42,.6,.58,.21],
[.09,-.07,.63,.71,.57,-.19],[.59,.08,1.18,1.21,.5,-.08],[.23,.13,1.38,1.32,.87,.22]])
panel(1332,1316,"k")
ax = axes(1498,1390,524,687)
mesh = ax.pcolormesh(matrix,cmap=cmap,vmin=-2,vmax=5)
ax.invert_yaxis()
ax.xaxis.tick_top()
ax.set_xticks(np.arange(6)+.5,[g+"组\n"+t for t in ["基准","对照","辅助"] for g in "甲乙"])
ax.set_yticks(np.arange(18)+.5,[f"指标{i:02}" for i in range(1,19)])
ax.tick_params(labelsize=25*s,length=9*s,width=1.3*s,pad=12*s)
for (i,j),v in np.ndenumerate(matrix):
    ax.text(j+.5,i+.5,f"{v:.2f}",ha="center",va="center",fontsize=22*s)
bar = fig.colorbar(mesh,cax=axes(2046,1390,46,687),ticks=range(-2,6))
bar.ax.tick_params(direction="in",left=True,right=True,length=13*s,width=1.25*s,labelsize=22*s,pad=12*s)
label(2152,1734,"后期相对初期的变化倍数（$\\log_2$）",25,rotation=-90)
for a in (ax,bar.ax):
    for sp in a.spines.values():
        sp.set_linewidth(1.25*s)
fig.text(.005,.005," ",fontsize=1)
fig.text(.995,.995," ",fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)
