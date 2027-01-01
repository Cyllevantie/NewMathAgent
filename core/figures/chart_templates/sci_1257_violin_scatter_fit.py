# -*- coding: utf-8 -*-
"""五项分布与四组回归。点位、拟合带按图估读，统计注记沿用原图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

ink = "#241f20"
colors = ["#1f5097", "#79b4e4", "#797c7e", "#f31e33"]
lines = ["#0962ae", "#73b7ec", "#797c7d", "#ef1c32"]
bands = ["#9ab4d5", "#c1dbee", "#c8caca", "#ee8789"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = lines = [pal[i % len(pal)] for i in range(4)]
    bands = [matplotlib.colors.to_rgba(c, .45) for c in colors]
elif os.getenv("NMA_FIG_CMAP"):
    colors = lines = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.9,4))
    bands = [matplotlib.colors.to_rgba(c, .45) for c in colors]

fig = plt.figure(figsize=(14.2,6.57))
ax = fig.add_axes([0,0,1,1], xlim=(0,1420), ylim=(657,0))
ax.set_axis_off()

def label(x,y,s,size=22,align="center",**kw):
    ax.text(x,y,s,fontsize=.72*size,ha=align,va="center",color=ink,**kw)

def rule(x,y,u,v,c=ink,w=1.3):
    ax.plot([x,u],[y,v],color=c,lw=w*.72,solid_capstyle="butt")

def points(x,y,c,d):
    ax.scatter(x,y,s=(d*.72)**2,color=c,edgecolors="none",zorder=2.5)

# 每项依次为横向中心、带宽、分位线和样本相对位置，纵向以图中刻度为基准。
groups = [
[(125,2.1,[245,250,255],[(-9,241),(0,241),(9,241),(-5,245),(5,245),(-10,250),(0,249),(10,249),(-7,255),(2,254),(8,258),(0,262)]),
 (157,2.1,[239,243,246],[(0,216),(0,227),(-3,232),(3,232),(0,237),(-9,242),(0,242),(9,242),(-5,246),(5,246),(0,249)]),
 (188,4,[216],[(0,157),(0,179),(3,197),(-3,205),(0,210),(-9,218),(-3,219),(3,220),(10,219),(0,227),(0,242)]),
 (220,6,[162],[(-5,130),(4,128),(-9,141),(0,145),(9,144),(0,158),(0,165),(-8,168),(8,169),(0,173),(0,182),(0,210)])],
[(351,5,[243,253,263],[(0,205),(0,238),(-8,242),(5,244),(-2,247),(9,252),(-7,254),(-11,261),(-2,264),(5,262),(0,271)]),
 (383,4,[248,262,267],[(0,210),(-9,247),(8,248),(0,254),(-4,259),(4,259),(-10,265),(0,265),(10,265),(-4,270)]),
 (414,3.6,[250],[(0,220),(4,233),(-5,237),(0,242),(8,244),(-10,252),(-4,254),(2,253),(9,253),(-3,258)]),
 (446,5,[166,179,195],[(-6,162),(1,163),(9,164),(-9,168),(0,168),(6,172),(0,182),(-4,190),(4,189),(0,197),(0,224)])],
[(579,5.2,[191],[(4,165),(-6,169),(6,171),(-4,175),(4,183),(-5,187),(0,193),(-7,201),(7,199),(2,205),(0,222)]),
 (610,3.7,[187,191,214],[(5,179),(-6,185),(0,186),(10,189),(-8,195),(1,199),(7,197),(0,209),(-4,215),(4,215)]),
 (642,4.4,[203],[(0,163),(-10,189),(-3,190),(4,189),(10,189),(0,195),(-5,204),(5,205),(-3,210),(6,211),(0,221)]),
 (674,3.9,[166,172,187],[(0,126),(-10,166),(-4,168),(3,168),(10,166),(0,176),(-4,184),(4,186),(-4,199),(4,197)])],
[(926,2.3,[247,252,258],[(-10,244),(-4,245),(4,245),(10,245),(0,249),(-10,254),(-4,255),(4,254),(10,254),(-4,260),(0,266)]),
 (958,3.3,[245,259,265],[(-9,243),(0,245),(8,245),(-3,252),(0,256),(10,256),(-9,263),(2,265),(-2,270),(0,276)]),
 (989,5,[225],[(1,203),(-4,210),(6,219),(-10,218),(-3,220),(0,228),(-3,234),(4,239),(-4,246),(0,253)]),
 (1021,6,[191,204,232],[(0,165),(-1,177),(0,188),(-9,196),(0,196),(9,196),(-5,213),(5,211),(0,226),(6,239),(-6,242)])],
[(1164,4.8,[229,240,269],[(0,229),(-9,231),(9,231),(-4,235),(4,235),(0,243),(-6,249),(6,249),(0,265),(-4,275),(5,273)]),
 (1196,5,[224,245,260],[(-9,220),(9,221),(-5,229),(4,229),(0,242),(-7,247),(7,247),(-8,259),(0,261),(8,259),(0,270)]),
 (1227,7,[235],[(0,198),(-6,206),(6,206),(0,211),(-8,219),(5,221),(0,226),(0,245),(11,260),(-10,265),(-3,265),(4,265),(0,283)]),
 (1259,5.5,[194,211,220],[(0,166),(0,171),(-4,194),(5,194),(0,206),(-10,209),(10,209),(-4,215),(4,215),(0,221),(-5,228),(5,226)])]]

def violin(cx,h,marks,sample,j):
    dx, obs = np.array(sample).T
    y = np.linspace(obs.min(),obs.max(),201)
    density = np.exp(-.5*((y[:,None]-obs)/h)**2).sum(axis=1)
    r = 1+12*density/density.max()
    ax.fill_betweenx(y,cx-r,cx+r,facecolor="#d0d0d0" if j<3 else "#e3c1c3",
                     edgecolor=ink,lw=.95)
    points(cx+dx,obs,colors[j],5.4)
    for i,m in enumerate(marks):
        a = np.interp(m,y,r)
        ax.plot([cx-a,cx+a],[m,m],color=ink,lw=.95,zorder=3,
                ls="-" if i==len(marks)//2 else (0,(2,1.5)))

for i,(x,top,title,p) in enumerate(zip([99,325,553,900,1138],[12,6,4,30,.25],
        ["指标一","指标二","指标三","指标四","指标五"],["< 0.0001","< 0.0001","= 0.0048","< 0.0001","< 0.0001"])):
    rule(x,122,x,293)
    rule(x,292,x+148,292)
    ticks = ["0","0.13","0.25"] if i==4 else np.linspace(0,top,5 if i==2 else 4).astype(int)
    for y,t in zip(np.linspace(292,124,len(ticks)),ticks):
        rule(x-12,y,x,y)
        label(x-24,y,str(t),22,"right")
    label(x+73,314,title,24)
    label(x+107,73,"$P$ "+p,22)
    rule(x+90,90,x+121,90)
    label(x+74,110,["$P$ = 0.0007","不显著","不显著","$P$ < 0.0001","不显著"][i],21)
    rule(x+57,127,x+88,127)
    for j,g in enumerate(groups[i]):
        violin(*g,j)
label(782,67,"e",38,weight="black",fontfamily="DejaVu Sans")
label(783,210,"归一化",25,rotation=90)
label(816,210,"信噪比计数",25,rotation=90)
label(143,386,"g",38,weight="black",fontfamily="DejaVu Sans")
label(144,480,"响应值",25,rotation=90)

# 置信区间上下界分别插值，保留区间不对称性。
fits = [
([329,340,352,367,382],[512,511,509,502,494],[529,523,519,516,516],520,505,
 [(329,509),(336,521),(338,526),(342,521),(348,520),(355,518),(357,498),(358,508),(363,505),(367,507),(383,511)]),
([510,521,532,546,552,563],[502,501,496,486,479,479],[539,526,519,514,513,513],521,489,
 [(510,531),(516,491),(517,495),(519,526),(521,515),(527,515),(534,509),(548,516),(551,523),(560,481)]),
([674,690,704,724,748],[478,478,478,478,478],[497,493,491,493,498],484,482,
 [(674,488),(676,493),(690,490),(695,484),(698,486),(704,492),(717,498),(727,488),(748,481)]),
([843,860,877,892,910,931],[471,471,469,465,457,442],[511,502,494,486,481,480],491,461,
 [(843,489),(862,490),(868,484),(883,481),(888,486),(900,486),(903,478),(908,428),(909,454),(925,477),(931,469)])]
for j,(left,step,n,rs,ps,name) in enumerate(zip([218,400,583.5,767.5],[56.5,61.5,28.8,21.5],
        [1,1,2,2],["0.58","0.42","0.18","0.82"],["0.0521","0.1766","0.5730","0.0020"],
        ["基准系统","基准系统／模块甲","基准系统／模块甲变体＋模块乙","基准系统／模块甲＋模块乙"])):
    ax.add_patch(plt.Rectangle((left,397.3),172.6,165.2,fill=False,ec=ink,lw=.9))
    for k in range(4):
        y=554.5-48.8*k
        rule(left-5.5,y,left,y)
        if j==0:
            label(left-18,y,str(5*k),22,"right")
    for k in range(4 if j==3 else 3):
        x=left+8+step*k*n
        rule(x,563,x,567)
        label(x,587,str(k*n))
    xs,a,b,start,end,xy=fits[j]
    xx=np.linspace(xs[0],xs[-1],120)
    ax.fill_between(xx,PchipInterpolator(xs,a)(xx),PchipInterpolator(xs,b)(xx),color=bands[j],lw=0)
    rule(xs[0],start,xs[-1],end,lines[j],1.15)
    points(*np.array(xy).T,lines[j],2.8)
    y=512 if j==3 else 420
    label(left+14,y,"$R$ = "+rs,22,"left")
    label(left+14,y+32,"$P$ = "+ps,22,"left")
    rule(967,406+34.7*j,992,406+34.7*j,lines[j],4.5)
    label(1006,406+34.7*j,name,24,"left")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
