# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "dejavusans"
plt.rcParams["font.size"] = 19

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[1 % len(pal)], pal[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.2), cmap(.8)
    return "#323392", "#e90009"

# 各组峰形由图中估读的局部横向位置和相对高度控制。
profiles = [
    [[(0,8),(10,0),(40,4),(60,18),(82,65),(101,91),(134,99),(152,128),(174,147),(188,138),(202,88),(230,9),(255,0)],
     [(30,0),(59,11),(83,30),(98,62),(117,72),(129,88),(144,111),(164,135),(182,142),(193,123),(207,78),(224,19),(247,0),(334,0),(344,3)],
     [(28,0),(52,11),(79,50),(100,88),(121,101),(140,134),(157,142),(180,134),(191,114),(205,54),(228,5),(240,0)]],
    [[(83,0),(91,12),(97,111),(102,159),(107,60),(112,7),(120,0)],
     [(250,0),(267,6),(276,34),(284,121),(290,157),(295,114),(302,32),(310,3),(322,0)],
     [(244,0),(256,10),(268,57),(278,126),(287,150),(294,91),(301,19),(310,0)]],
    [[(77,0),(86,4),(92,21),(102,79),(119,109),(132,141),(144,106),(163,18),(181,0)],
     [(192,0),(215,2),(236,17),(249,58),(260,130),(270,157),(276,134),(295,11),(312,0)],
     [(211,0),(235,17),(247,49),(264,128),(272,158),(280,120),(296,7),(310,0)]],
    [[(0,7),(7,4),(43,17),(76,43),(102,78),(122,90),(142,128),(157,137),(169,123),(182,128),(199,82),(226,13),(259,3),(331,0),(344,8)],
     [(124,0),(166,14),(190,56),(218,149),(228,134),(250,9),(272,0)],
     [(135,0),(163,11),(190,54),(207,116),(221,148),(231,127),(257,2),(268,0)]],
    [[(47,0),(67,7),(87,51),(107,123),(122,149),(142,129),(157,108),(173,75),(193,23),(209,4),(237,0)],
     [(187,0),(206,7),(217,34),(231,123),(241,161),(247,128),(264,3),(275,0)],
     [(181,0),(195,5),(207,32),(221,128),(230,156),(235,138),(255,5),(265,0)]],
    [[(83,0),(91,9),(100,130),(105,162),(111,98),(121,6),(136,0)],
     [(158,0),(194,6),(208,28),(222,111),(235,154),(241,141),(261,6),(280,0)],
     [(145,0),(164,8),(180,41),(195,112),(207,154),(219,124),(239,10),(254,0)]]
]
# 各指标上限、刻度步长、两组样本及横向错位、图示显著性。
data = [
    (1000,200,[825,675,585,587],[0,0,-1,1],[680,535,479,390,210,145],[0]*6,None),
    (10000,2000,[8440,8460,7970,8030],[-1,1,-1,1],[8040,7560,7410,7220,7230,7090],[0,-2.7,-.9,.9,2.7,-2.7],"0.0095"),
    (8000,2000,[6170,5890,5290,4950],[0]*4,[6080,5840,5480,5340,5340,4750],[-2,0,-2,0,2,0],None),
    (2500,500,[1930,1940,1850,1480],[-1,1,0,0],[2050,2080,1870,1600,1470,1300],[-1,1,0,0,0,0],None),
    (4000,1000,[3440,3440,3360,3240],[-2,0,2,-2],[3280,2990,2930,2810,2760,2620],[0,-1,1,-1,1,0],"0.019"),
    (3000,1000,[2710,2720,2430,1720],[-1,1,0,0],[2460,1690,1520,1190,1130,950],[0,0,0,-1,1,0],"0.0381")
]

W,H=1589,1539
fig=plt.figure(figsize=(W/180,H/180))
blue,red=colors()
rng=np.random.default_rng(8847)

def label(x,y,s,size,**kw):
    fig.text(x/W,1-y/H,s,ha="center",va="center",fontsize=size*.4,**kw)

def axes(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])

def distribution(i,x,y):
    a=axes(x,y,344,345)
    a.set(xlim=(0,344),ylim=(0,345),yticks=[])
    for s in a.spines.values():
        s.set_linewidth(.7)
        s.set_zorder(6)
    t=np.linspace(0,344,689)
    for j in (2,1,0):
        knots=np.array(profiles[i][j])
        h=np.nan_to_num(PchipInterpolator(*knots.T,extrapolate=False)(t))
        jitter=np.interp(t,np.arange(0,345,3),rng.normal(0,4,115))+rng.normal(0,1.1,len(t))
        h=np.maximum(h+jitter*np.sqrt(h.clip(min=0)/130),0)
        b=[170,84,-2][j]
        c=["#191513",blue,red][j]
        if j:
            a.fill_between(t,b,b+h,color=c,alpha=.48,lw=0)
            if j==2:
                red_top=b+h
            else:
                mixed=.72*np.array(matplotlib.colors.to_rgb(red))+.28*np.array(matplotlib.colors.to_rgb(blue))
                a.fill_between(t,b,np.minimum(red_top,b+h),where=red_top>b,color=mixed,alpha=.55,lw=0)
        a.plot(t,b+h,color=c,lw=.61,clip_on=False)
    a.set_xticks([101,182,304],["0",r"$10^{3}$",r"$10^{4}$"])
    a.set_xticks([26,33,39,46,53,60,67,74,82,90,93,96,99,103,106,109,117,125,133,141,148,155,162,169,174,212,235,251,263,274,282,289,295],minor=True)
    a.tick_params(axis='x',width=1.1,length=3.3,pad=.4,labelsize=12.5)
    a.tick_params(which='minor',width=.48,length=2.2)
    label(x+168,y+413,f"指标{i+1:02d}－通道{i+1:02d}",31)

def bars(i,x,y):
    top,step,u,du,v,dv,p=data[i]
    a=axes(x,y,219,327)
    a.set(xlim=(0,219),ylim=(0,top),xticks=[],yticks=np.arange(0,top+1,step))
    a.spines[['right','top']].set_visible(False)
    for s in a.spines.values():
        s.set_linewidth(.92)
    a.tick_params(length=5.8,width=.93,pad=1,labelsize=13.0)
    for center,group,offsets,c in [(62,u,du,blue),(155,v,dv,red)]:
        mean=np.mean(group)
        err=np.std(group,ddof=1)/np.sqrt(len(group))
        a.bar(center,mean,62,color=c,alpha=.235,lw=0)
        a.errorbar(center,mean,yerr=err,fmt='none',ecolor='k',capsize=6.3,capthick=.96,lw=.93)
        a.scatter(center+9.8*np.array(offsets),group,color=c,s=24,lw=0,zorder=4)
    if p:
        a.text(164,top*.93,"p="+p,ha="center",va="center",fontsize=10)
    label(x+109,y-31,f"指标{i+1:02d}均值",34)

label(82,137,"F",61,fontweight="bold",fontfamily="DejaVu Sans")
for x,y,c,s in [(191,89,None,"空白组"),(371,89,blue,"基准组"),(191,146,red,"对照工况组")]:
    fig.add_artist(Rectangle(((x-16.5)/W,1-(y+16.5)/H),33/W,33/H,transform=fig.transFigure,
                             facecolor=c or "white",edgecolor="none" if c else "#191919",lw=.96,alpha=.5 if c else 1))
    label(x+28+len(s)*19,y,s,38)
label(105,794,"目标簇群筛选条件（单一有效样本，信号01低、信号02正、信号03负）",35,rotation=90)
for i in range(6):
    distribution(i,[160,839][i%2],[178,616,1048][i//2])
    bars(i,[601,1295][i%2],[198,195,632,635,1063,1066][i])
fig.text(.011,.011," ",fontsize=1)
fig.text(.989,.989," ",fontsize=1)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

