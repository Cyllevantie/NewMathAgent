"""能源部署进程。时序、密度及统计量均按图估读，非原始调查数据。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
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
plt.rcParams.update({"font.size":11,"axes.linewidth":.72,"axes.edgecolor":"#353435",
                     "xtick.color":"#4e4e4e","ytick.color":"#4e4e4e",
                     "savefig.pad_inches":.025})
blue,gold,green,orange,line,avg,bars = "#126ba0","#e1a941","#359b8d","#f47e40","#487fba","#a3b2ba","#eef0f3"
fills=["#8ba5c8","#efd09a","#9fc3bc","#fbb994"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette=get_palette("auto")
    blue,gold,green,orange,line,avg,bars=[palette[i%len(palette)] for i in range(7)]
    from matplotlib.colors import to_rgb
    fills=[.62*np.array(to_rgb(c))+.38 for c in (blue,gold,green,orange)]
elif os.getenv("NMA_FIG_CMAP"):
    fills=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.85,4))
W,H=2917,2914
fig=plt.figure(figsize=(W/240,H/240))
def panel(left,top,width,height,title,ylim,yticks,labels,show):
    ax=fig.add_axes([left/W,1-(top+height)/H,width/W,height/H])
    ax.set_ylim(ylim)
    ax.set_yticks(yticks,labels)
    ax.tick_params(width=1.4,length=3.7,pad=2.2)
    ax.tick_params(axis="y",left=show,labelleft=show)
    ax.set_xticks([])
    ax.set_axisbelow(True)
    ax.grid(axis="y",color="#eeeeee",lw=1.3)
    ax.set_title(title,fontsize=11.6,fontweight="bold",pad=5,color="#191919")
    return ax

def label(x,y,s,size=13,**kwargs):
    fig.text(x/W,1-y/H,s,ha="center",va="center",fontsize=size,**kwargs)
for letter,x,y in zip("ABCDE",[23,23,1554,23,1554],[32,1288,1288,2110,2110]):
    label(x,y,letter,18,fontweight="bold",fontfamily="DejaVu Sans")
label(42,600,"占总发电量的比例",rotation=90)
label(1576,1193,"年份")
label(60,1672,"初始加速阶段\n持续时间（年）",12,rotation=90,linespacing=1.05)
label(1524,1672,"首次拐点时的部署水平\n（占总发电量的比例）",11.6,rotation=90,linespacing=1.06)
g=r"$\mathrm{G}_{\mathrm{fip}}$"
label(69,2475,g,14,rotation=90)
label(1564,2475,"与 "+g+" 的比值",13,rotation=90)
# 从 1993 年起，依次为发电量占比、年度新增占比、三年后向移动平均值（百分点）。
series=[
([.17,.27,.31,.38,.56,.84,.99,1.63,1.79,2.68,3.17,4.27,4.55,5.08,6.56,6.73,6.8,6.27,8.16,8.47,8.62,9.7,12.5],
 [.06,.1,.04,.07,.18,.28,.15,.63,.16,.89,.49,1.10,.27,.54,1.47,.17,.08,-.53,1.89,.3,.15,1.07,2.5,-.79,3.4,.66,2.34,1.26,-2.8,2.16,3.8],
 [.06,.08,.09,.08,.1,.18,.21,.36,.32,.56,.51,.83,.62,.64,.77,.73,.59,-.1,.47,.55,.78,.51,1.23,.92,1.7,1.09,2.14,1.43,.15,.09,.94]),
([.10,.10,.09,.10,.09,.08,.12,.14,.18,.26,.28,.34,.42,.63,.79,1.26,1.76,2.17,2.77,3.29,3.91,4.21,4.42,5.27,5.96,6.15,6.77,7.97,8.72,9.68,9.53],
 [.01,0,-.01,.01,-.01,-.01,.04,.02,.04,.08,.02,.06,.08,.21,.16,.47,.50,.41,.60,.52,.62,.30,.21,.85,.69,.2,.62,1.21,.74,.96,-.15],
 [0,0,0,0,0,0,.01,.02,.03,.05,.05,.06,.05,.12,.15,.28,.37,.44,.5,.51,.58,.48,.38,.44,.57,.57,.5,.66,.84,.97,.51]),
([0,0,.005,.012,.02,.031,.04,.045,.05,.05,.055,.06,.07,.1,.18,.34,.67,1.17,1.51,2.06,2.54,2.75,3.17,3.9,4.5,5.04,5.29,5.86,7.05,7.82,8.39],
 [0,0,0,0,.01,.01,.01,.01,.005,0,.005,.005,.01,.03,.08,.16,.33,.50,.34,.55,.48,.21,.42,.73,.6,.54,.25,.57,1.2,.76,.56],
 [0,0,0,0,0,0,0,0,0,0,0,0,0,.01,.04,.09,.19,.33,.39,.46,.45,.41,.37,.46,.58,.62,.47,.45,.67,.84,.84])]
for i,(title,(share,inc,smooth),start,first,rate) in enumerate(zip(
        ["德国","美国","中国"],series,[1998,2006,2008],[2008,2014,2013],[.95,.56,.58])):
    ticks=np.arange(-2.5,10.1,2.5)
    ax=panel(245+895.6*i,95,871,1012,title,(-2.59,10.58),ticks,[f"{v:.1f}%" for v in ticks],i==0)
    ax.set_xlim(1993.6,2024.84)
    ax.set_xticks(range(1995,2024,5))
    ax.bar(np.arange(1993,2024),inc,width=.89,color=bars,zorder=1)
    ax.yaxis.set_zorder(1.1)
    ax.plot(np.arange(len(share))+1993,share,lw=1.34,color=line)
    ax.plot(np.arange(1993,2024),smooth,lw=1.34,color=avg)
    ax.axvline(start,lw=1.3,color="#696667",ls=(0,(1,3)))
    ax.axvline(first,lw=1.3,color="#696667",ls=(0,(4,4)))
    ax.plot([first,2023],[rate,rate],color=green,ls=(0,(4,4)),lw=1.3)
    ax.plot(start,share[start-1993],"*",ms=14,mew=.93,mfc="white",mec="black",zorder=4)
    ax.plot(first,share[first-1993],"o",ms=8.8,mew=0,color=blue,zorder=4)
    ax.plot(first,smooth[first-1993],"D",ms=10,mew=0,color=gold,zorder=4)
label(328,223,"起步阶段",rotation=90)
label(578,258,"首次\n拐点",rotation=90)
label(945,192,"部署水平",color=blue)
label(851,613,"年度新增占比的\n三年后向\n移动平均值",color="#696969")
label(828,1032,"年度新增占比",color="#999999")
label(1902,615,"首次拐点\n时的\n部署水平",color=blue)
label(1664,813,g,15,color=gold)
label(1817,1013,"稳定增长\n速率",color="#23796f")
for x,y,u,v in [(850,699,944,788),(1726,588,1799,586),(1806,942,1836,865)]:
    fig.add_artist(plt.Line2D([x/W,u/W],[1-y/H,1-v/H],transform=fig.transFigure,color="#827e7d",lw=.68))
# 每个分布在等距纵轴网格上的相对密度估值，按面板内共用宽度缩放。
profiles=[
 (2,23,[115,124,116,98,78,67,69,79,91,98,97,88,78,71,70,72,71,64,52,38,26,19,18,19,22,24,25,23,18,12,8,6,7,8,8,7,4,2,1,0,0,0,0,1,3,5,7,8]),
 (2,10,[124,95,71,85,86,52,32,31,28,23,34,40,30,21,24,23,16,16,20,16,6,1,0,0,0,0,0,1,4,5]),
 (0,32.22,[86,106,109,118,124,109,81,59,50,52,56,51,39,30,25,20,13,6,2,2,5,14,25,30,25,16,12,15,18,15,8,2,1,0,0,0,0,0,0,0,1,4,8,9,7,5,7,9]),
 (.04,25.08,[71,115,122,98,78,68,55,43,33,27,29,29,25,22,22,21,18,15,13,10,8,6,4,5,5,4,2,4,5,4,2,1,0,0,1,2,4,5]),
 (.03,6.84,[83,102,112,127,121,96,68,46,36,41,50,42,27,21,17,11,15,18,12,8,9,9,9,10,8,8,9,7,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2,6,9]),
 (0,6.01,[81,114,128,122,107,94,80,61,40,23,14,15,24,33,37,35,28,19,10,6,6,9,10,10,9,9,9,8,8,10,13,13,9,5,1,0,0,0,1,2,4,5]),
 (-.89,2.07,[7,10,15,26,41,55,62,63,60,54,47,39,31,24,20,17,15,11]),
 (.18,5.82,[18,22,25,28,31,33,36,40,44,46,46,43,36,29,22,15,10,6,3,1,0,0,0,0,0,0,0,0,1,3,5,7,8,8]),
 (-.45,4.04,[11,23,45,61,59,43,27,18,13,13,13,13,10,6,2,2,2,2,1,1,1,2,2,2,2,3,2]),
 (.18,7.25,[21,23,24,24,23,22,20,19,18,16,14,12,9,7,5,4,3,3,3,3,4,4,4,4,4,3,3,3,3,3,3,3,3,3,3,4,4,4,4,4,4,3])]
stats=[(3,6,9),(2,3,5),(1.9,3.2,7.9),(1.2,3,6.8),(.4,.7,1.5),(.3,.7,1.9),
       (.04,.41,.91),(.95,1.72,2.09),(.04,.28,.74),(.41,1.12,1.97)]
for i,left in enumerate([245,864,1695,2314,245,884,1656,2294]):
    group=i//2
    width=594 if i<4 else 613
    ticks=[[5,10,15,20],[0,10,20,30],[0,2,4,6],[0,2,4,6]][group]
    bounds=[(1,24),(-1.55,33.78),(-.325,7.17),(-1.29,7.65)][group]
    ax=panel(left,1335 if i<4 else 2139,width,674,["陆上风电","太阳能光伏"][i%2],
             bounds,ticks,[str(t)+("%" if group in (1,2) else "") for t in ticks],i%2==0)
    ax.set_xlim(0,width)
    if group==3:
        ax.set_xticks([167,447],["稳定增长速率","后续增长阶段的\n最大速率"])
        ax.axhline(1,color="#696667",lw=1.3,ls=(0,(4,4)))
    for j,x in enumerate([width/2] if i<6 else [167,447]):
        k=i if i<6 else 6+2*(i-6)+j
        idx=[0,0,1,2][group]+j
        low,high,density=profiles[k]
        y=np.linspace(low,high,500)
        d=np.maximum(.05,CubicSpline(np.linspace(low,high,len(density)),density)(y))
        color=[blue,gold,green,orange][idx]
        ax.fill_betweenx(y,x-d,x+d,color=fills[idx],lw=0)
        a,m,b=stats[k]
        ax.vlines(x,a,b,color=color,lw=1.35,zorder=3)
        ax.plot(x,m,"o",ms=8.8,mew=0,color=color,zorder=4)
    if i==6:
        ax.arrow(33,1,0,4.75,width=5,head_width=33,head_length=.38,length_includes_head=True,color="#716e6f",lw=0)
        ax.text(240,4.77,"实测速率\n高于 "+g,ha="center",va="center",fontsize=13,color="#4e4e4e")
    if i==7:
        ax.text(10,7.55,"稳定增长速率通常\n低于 "+g+"，\n但后续增长阶段\n的速率可能更高。",fontsize=12.7,va="top",linespacing=1.25,style="italic")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")

