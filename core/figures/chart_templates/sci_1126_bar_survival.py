# -*- coding: utf-8 -*-
"""多指标趋势、组间分布与阶梯曲线示例。数值及统计标注仅作排版演示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
plt.rcParams.update({"font.size":14, "axes.linewidth":.8, "lines.solid_capstyle":"round"})

def colors():
    base = ["#072fff","#aaaaaa","#ff3500","#ff9900","#00ee00","#939393","#00ffff","#dfce00","#90164e","#d681ff","#9536ff","#008948","#918700"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.02,.95,len(base)))
    return base

C = colors()
blue, gray = C[:2]
W,H = 1818,1418
fig = plt.figure(figsize=(W/120,H/120))
def label(x,y,s,**kwargs):
    fig.text(x/W,1-y/H,s,ha=kwargs.pop("ha","center"),va="center",**kwargs)

def axes(x,y,w,xlim,ylim,xt,yt,title,offset):
    ax = fig.add_axes([x/W,1-y/H,w/W,256/H])
    ax.spines[["top","right"]].set_visible(False)
    ax.set(xlim=xlim,ylim=ylim,xticks=xt,yticks=yt)
    ax.tick_params(length=6,width=.8,pad=6)
    label(x-offset,y-128,title,rotation=90,linespacing=1.12)
    return ax

def bracket(ax,a,b,top,stat):
    t=ax.get_xaxis_transform()
    ax.plot([a,a,b,b],[top-.06,top,top,top-.06],color="black",lw=.9,transform=t,clip_on=False)
    ax.text((a+b)/2,top+.035,"$P$ "+stat,transform=t,ha="center",va="bottom")

def key(x,y,c,s,dot=False):
    for xx,yy in [([x-14,x+14],[y,y]),([x],[y])][:2 if dot else 1]:
        fig.add_artist(plt.Line2D(np.array(xx)/W,1-np.array(yy)/H,transform=fig.transFigure,
                                 color=c,lw=.85 if dot else 2.4,marker="o" if len(xx)==1 else None,ms=8))
    label(x+25,y,s,ha="left")

for tag,x,y in zip("abcdefgh",[10,577,1140,11,488,950,11,946],[14]*3+[430]*3+[951]*2):
    label(x,y,tag,fontfamily="DejaVu Sans",weight="bold",fontsize=19)

for x,upper,values,err,title in [
    (110,7,[1.09,2.6,5.03,5.15,5.48,5.55,5.65,4.87],[.12,.76,.39,.5,.45,.83,.76,.46],"单位窗口信号计数\n（对数值）"),
    (674,5,[2.67,2.76,2.81,3.35,3.94,4.41,4.35,4.35],[.14,.03,.19,.5,.56,.31,.29,.36],"甲类信号响应强度\n（对数值）")]:
    ax=axes(x,309,386,(0,150),(1,upper),range(0,151,30),range(1,upper+1),title,80)
    ax.errorbar([0,3,7,14,28,50,90,150],values,yerr=err,fmt="o-",zorder=4,color=blue,ms=8.5,lw=.85,capsize=5,capthick=.85,clip_on=False)
    label(x+193,382,"经过时间（自初始时刻起，天）")
    key(x+(235 if upper==7 else 254),252,blue,"$n$ = 16",True)

ax=axes(1252,309,385,(0,50),(0,25),range(0,51,10),range(0,26,5),"综合响应强度\n（变化倍数）",94)
label(1445,382,"甲类信号水平（变化倍数）")
ax.plot([2.7,38.5],[3.25,11.6],lw=1.65,c="black")
for i,(u,v,e,k) in enumerate([(45.8,13.6,3.3,0),(4.6,6.7,4.9,2),(11.1,2.4,.1,3),(7.4,4.8,2.9,4),(23,5.9,1.7,5),(9.1,4,1.8,6),(38.5,13.5,6.5,7),(3.2,5.1,.2,8),(3.25,2.6,1,9),(2.6,3.15,.5,10)]):
    ax.errorbar(u,v,yerr=e,fmt="o",ms=10.6,mec="black" if k else blue,mew=.6,color=C[k],ecolor="black" if k else blue,capsize=5.8,lw=.85,zorder=3+i)
    ax.scatter(60.8,26.4-i*3.05,s=80,c=[C[k]],edgecolor="black",lw=.65,clip_on=False)
    label(1740,39+i*31.25,"组别"+str(i+1),ha="left",fontsize=13)
label(1287,60,"$R^2$ = 0.675",ha="left")
label(1287,94,"$P$ = 0.007",ha="left")

def points(ax,j,v,c,hollow=False):
    v=np.asarray(v)
    jitter=np.linspace(-.23,.23,len(v))
    if np.ptp(v)>0:
        jitter=np.roll(jitter,len(v)//2)
    mu,sd=v.mean(),v.std(ddof=1)
    ax.errorbar(j,mu,yerr=sd,color=c,capsize=8,lw=1.55,capthick=1.55)
    ax.hlines(mu,j-.34,j+.34,color=c,lw=1.6)
    ax.scatter(j+jitter,v,s=87 if hollow else 74,facecolors="none" if hollow else c,edgecolors=c,lw=1.65 if hollow else .9,zorder=4)

panels=[
    (127,0,"甲类信号响应强度\n（对数值）",[[2.08,1.85,2.24,1.99,1.89,1.93,2.08,2.15,1.98],[2.96,2.88,2.68,2.94,2.59,3,2.60,2.91,2.75],[1.58,2.1,2.04,1.89,2,1.94,2.03,2.1,1.95]],.87,"< 0.0001","= 0.7487"),
    (591,0,"参照信号响应强度\n（对数值）",[[.8]*10,[.8]*10,[1.68]+[.8]*8],.535,"> 0.9999","= 0.4492"),
    (1054,1,"乙类信号响应强度\n（对数值）",[[3.2,2.55,2.51,2.73,2.48,2.50,2.87,2.55],[4.29,3.89,4.31,4,4.14,4.07,4.18,4.26,3.5],[2.15,2.8,2.53,2.65,2.92,2.54,2.71,2.54,2.79]],.945,"< 0.0001","= 0.9436"),
    (1463,1,"差分信号响应强度\n（对数值）",[[2.28,2.61,2.36,2.59,2.5,2.27,2.61,2.49],[3.19,3.27,2.93,3.12,3.14,2.8,3.27,3.04],[2.08,2.47,2.92,2.64,2.66,2.89,2.56,2.85]],.69,"< 0.0001","= 0.1955")]
for x,lo,title,data,level,p1,p2 in panels:
    ax=axes(x,765,256,(-2/3,8/3),(lo,lo+4),range(3),range(lo,lo+5),title,85)
    ax.set_xticklabels(["对照组","标准组","差分组\n观测值"],rotation=45,ha="right",va="top",rotation_mode="anchor",fontsize=12.4)
    if lo==0:
        ax.axhline(.81,color="black",ls=(0,(4,4)),lw=1.25)
        if x==591: label(881,714,"下限")
    for j,v in enumerate(data): points(ax,j,v,gray if j==0 else blue,j==2)
    bracket(ax,0,1,level,p1)
    bracket(ax,0,2,level+.235 if x!=1463 else .975,p2)

for i,(x,x2,group,stat,n) in enumerate([(151,701,"甲","< 0.0001",15),(1037,1579,"乙","= 0.043",19)]):
    ax=axes(x,1292,321,(0,15),(0,100),range(0,16,3),range(0,101,25),"保持率（%）",91)
    levels=([100,73,68,68,68],[100,68,37,37,37]) if i else ([100,100,93.3,93.3,93.3],[100,47,26,16,16])
    for j in [1,0]:
        col=[blue,gray][j]
        ax.step([0,1,2,3,15],levels[j],where="post",lw=2.4,color=col,clip_on=False)
        key(x+(88 if i else 73),955+33*i+j*(41-4*i),col,["标准信号组","对照组"][j]+f" ($n$ = {19 if j else n})")
    label(x+160,1377,f"时间（自{group}组记录开始\n经过的天数）")
    for end,mid in zip([levels[0][-1]-1,levels[1][-1]+1],[51,51] if i else [63,50]):
        ax.plot([15.85,16.75,16.75],[end,end,mid+(8 if end>mid else -4)],lw=.9,color="black",clip_on=False)
    label(x+340,1156 if i else 1147,"$P$ "+stat,bbox=dict(facecolor="white",edgecolor="none",pad=1))
    ax=axes(x2,1292,170,(-2/3,5/3),(1,7),range(2),range(1,8),group+"组单位窗口计数\n（对数值）",84)
    ax.set_xticklabels(["对照组","标准组\n观测值"],rotation=45,ha="right",va="top",rotation_mode="anchor",fontsize=12.8)
    vals=([4.6,5.24,4.9,5.4,5.33,5.64,5.2],[4.11,4.42,4.2,4.29,4.23,4.44,4.35]) if i else ([6.67,4.78,5.38,5.55,5.48,4.75,5.83,5.29],[2.44,3.16,3.74,3.3,3.59,3.89,3.54,3.55])
    for j,v in enumerate(vals): points(ax,j,v,[gray,blue][j])
    bracket(ax,0,1,.89 if i else 1.065,"= 0.0002")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,facecolor="#FFFFFF",bbox_inches="tight",pad_inches=.015)
plt.close(fig)

