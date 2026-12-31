# -*- coding: utf-8 -*-
"""多组响应比较。散点、分布轮廓与误差均为原图估读，供排版示例使用。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, PathPatch, FancyArrowPatch
from matplotlib.path import Path as MPath

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False, "svg.fonttype":"none","mathtext.fontset":"stix","axes.linewidth":.62})
base=["#1d78b2","#d3d3d3","#cbdbe9","#79a9c5","#316fa0","#0085d1","#16c77a","#808080","#854498","#f36aaa","#f9af3d","#639c63","#f9d2da","#25a9dc","#111111","#a7a7a7","#bcd7f2","#66b0e6","#0976cf","#ee3435","#09beca","#ed8217"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif os.getenv("NMA_FIG_CMAP"):
    base=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.92,len(base)))
C=base
rng=np.random.default_rng(8862)
W,H=2164,1117
fig=plt.figure(figsize=(W/150,H/150))
def label(x,y,s,size=25,align="center",**kw):
    fig.text(x/W,1-y/H,s,fontsize=size*.48,ha=align,va="center",**kw)
def axes(x,y,w,h,xlim,ylim,xt,yt,xlabels=None,ylabels=None):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.set_zorder(-1)
    a.spines[["top","right"]].set_visible(False)
    a.set_xticks(xt,labels=xlabels)
    a.set_yticks(yt,labels=ylabels)
    a.set(xlim=xlim,ylim=ylim)
    a.tick_params(length=5.2,width=.62,pad=5,labelsize=10.6)
    return a
art=fig.add_axes([0,0,1,1])
art.set(xlim=(0,W),ylim=(H,0))
art.axis("off")
def rect(x,y,w,h,c,edge="none",lw=.65):
    art.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=lw))
def arrow(x,y,u,v,color='k',bend=0):
    art.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle='Simple,head_width=4,head_length=5,tail_width=0.85',connectionstyle=f"arc3,rad={bend}",color=color,shrinkA=0,shrinkB=0))
for ch,x,y in zip("abcdefghij",[0,214,667,1013,1358,1886,0,446,446,1359],[15]*6+[586,586,887,586]):
    label(x,y,ch,38,"left",weight="black",fontfamily="DejaVu Sans")
# 两端的堆积柱及色标
art.plot([50,50],[50,313],color='k',lw=.65)
art.plot([40,105],[313,313],color='k',lw=.65)
rect(52,63,51,113,C[1]); rect(52,176,51,137,C[0])
label(77,83,"95",22);label(77,195,"115",22)
label(25,182,"已测试单元数量",26,rotation=90)
for i,s in enumerate(["与模块 1 结合","未结合"]):
    rect(4,327+i*33,24,24,C[i],"k")
    label(38,339+33*i,s,22,"left")
a=axes(2000,55,35,395,(0,1),(0,25.25),[],range(0,26,5))
start=0
for n,c,s in zip([3,5,2,5,2,7],[13,12,11,10,14,7],["仅模块 2","仅模块 3","仅模块 4","仅模块 5","仅模块 1","多个模块"]):
    a.bar(.5,n,bottom=start,width=.91,color=C[c])
    label(2048,450-(start+n/2)*15.64,s,21,"left",color=C[c])
    start+=n
label(1914,252,"对工况 2 敏感的\n单元数量",25,rotation=90)

def boxes(x,y,w,h,stats,n,txt,colors):
    a=axes(x,y,w,h,(-.5,len(n)-.5),(0,1),range(len(n)),np.arange(5)/4,txt,["0","0.25","0.50","0.75","1.00"])
    for i,(b,count,c) in enumerate(zip(stats,n,colors)):
        lo,q1,med,q3,hi=b
        a.add_patch(Rectangle((i-.4,q1),.8,q3-q1,fc=C[c],ec="#444",lw=.6))
        a.hlines(med,i-.4,i+.4,color="#444",lw=.6)
        a.vlines([i,i],[lo,q3],[q1,hi],color="#444",lw=.6)
        a.hlines([lo,hi],i-.21,i+.21,color="#444",lw=.6)
        ys=np.interp(np.linspace(0,1,count),[0,.25,.5,.75,1],b)
        if count>15: ys[1:-1]=np.clip(ys[1:-1]+rng.normal(0,.009,count-2),lo,hi)
        a.scatter(i+rng.uniform(-.105,.105,count),ys,s=32 if x>300 else 46,color='k',alpha=.38,edgecolors="none")
    return a
b=boxes(360,74,254,315,[[.047,.192,.32,.544,.932],[.055,.249,.552,.756,.955],[.45,.682,.83,.898,.957]],[89,92,16],[">10 μM","1–10 μM","<1 μM"],[2,3,4])
plt.setp(b.get_xticklabels(),rotation=45,ha="right",rotation_mode="anchor")
label(238,222,"开启单元占比\n（由筛选结果估算）",25,rotation=90)
label(487,507,"模块 1 的结合常数",25)
label(477,54,"结合增强",23,style="italic");arrow(578,60,608,60)
boxes(187,608,153,379,[[.483,.515,.578,.642,.694],[.594,.715,.81,.905,.96]],[5,19],[">5 μM","<5 μM"],[3,0])
label(63,799,"开启单元占比\n（由筛选结果估算）",25,rotation=90)
label(263,1062,"模块 1 的结合常数",25)
label(264,597,"$P$ = 0.0004",22)

# 模块连接示意。使用三次贝塞尔曲线、椭圆与矩形。
def curve(points,fc="none",ec="k",lw=1.25,dash=False):
    art.add_patch(PathPatch(MPath(points,[1]+[4]*(len(points)-1)),fc=fc,ec=ec,lw=lw,linestyle=(0,(2,2)) if dash else "-"))
def complex_icon(x,y,ghost=False):
    e="#777" if ghost else "k"
    curve([(x-19,y+10),(x-13,y-18),(x+10,y-15),(x+13,y+3),(x+12,y+16),(x-1,y-6),(x-9,y+10),(x-14,y+18),(x-20,y+14),(x-19,y+10)],C[1 if ghost else 15],e,.7 if ghost else 1.25,ghost)
    curve([(x,y-10),(x+13,y-34),(x+19,y+12),(x+19,y-23)],ec=e,lw=.85,dash=ghost)
    curve([(x+21,y-26),(x+24,y-67),(x+57,y-66),(x+47,y-27)],ec=e,lw=.85,dash=ghost)
    for u,v,w,h,t in [(21,-33,18,34,10),(34,-57,10,10,0),(41,-38,16,28,30),(46,-28,10,10,0),(56,-33,12,12,0)]:
        art.add_patch(Ellipse((x+u,y+v),w,h,angle=t,fc=C[1 if ghost else 15],ec=e,lw=.7,ls="--" if ghost else "-"))
def platform(x,y,w):
    art.plot([x,x+w],[y,y],lw=1.25,color='k',zorder=.8)
    rect(x+5,y-8,w*.28,17,"#555","k",1.25)
    art.plot([x+w*.52,x+w*.52,x+w*.65],[y,y-14,y-14],color='k',lw=1.1)
    arrow(x+w*.63,y-14,x+w*.79,y-14)
for x,c,s in [(764,"k","− 辅助 1"),(905,C[5],"+ 辅助 1"),(1163,C[6],"+ 辅助 1")]:
    label(x,52 if x<1000 else 41,s,22,color=c)
complex_icon(755,151);complex_icon(881,151,True)
platform(731,183,88);platform(857,183,88);platform(1070,185,102)
label(870,248,"模块 1 核心",22)
label(1049,98,"模块 1",20,rotation=90)
for i,(x,y,c) in enumerate([(1076,100,13),(1116,86,12),(1158,91,15),(1176,87,7),(1211,97,11),(1259,92,10)]):
    if i: art.plot([last,x],[lasty,y-8],ls=(0,(2,3)),color="#555",lw=.85,zorder=.2)
    art.add_patch(Ellipse((x,y),30 if i!=2 else 16,23 if i!=2 else 34,angle=-38 if i!=2 else 8,fc=C[c],alpha=.62,ec="k",ls=(0,(2,2)),lw=.8))
    last,lasty=x,y
curve([(1076,158),(1083,126),(1110,136),(1113,156),(1112,170),(1099,144),(1088,158),(1082,167),(1076,167),(1076,158)],C[15])
curve([(1096,138),(1108,117),(1123,154),(1119,124),(1130,119),(1148,127),(1158,119),(1168,113),(1178,131),(1165,133),(1151,134),(1150,154),(1168,147)])
for k in range(4):
    art.add_patch(Ellipse((1120+k*9,124-k*.8),6,11,angle=25*(-1)**k,fc=C[6],ec='k',lw=.85))
label(1196,220,"编号 25",22);label(1196,248,"与模块 1 接口结合",22)

def density(a,x,parts,c,fill,alpha,lw=1):
    y=sum(amp*np.exp(-.5*((x-mu)/sd)**2) for mu,sd,amp in parts)
    y*=1+.012*np.sin(x*14)+.009*np.cos(x*25)
    a.fill_between(x,0,y,color=fill,alpha=alpha)
    a.plot(x,y,color=c,lw=lw)
def decades(arr):
    return [f"$10^{{{p}}}$" for p in arr]
for k,(x0,col,vals) in enumerate([(773,5,(44,10)),(1084,6,(93,22))]):
    a=axes(x0,268,179 if not k else 209,145,(5.32,8.42 if not k else 8.9),(0,2.25),[6,7,8],[0,1,2],decades([6,7,8]),["0","10","100"] if not k else [])
    x=np.linspace(*a.get_xlim(),350)
    density(a,x,[(6.16,.2,.73),(6.56,.5,.42),(7.26,.49,.21)] if not k else [(6.22,.21,.12),(6.9,.27,.12),(7.73,.34,.98)],"k",C[7],.48,1.17)
    density(a,x,[(6.2,.18,2),(6.56,.33,.29)] if not k else [(6.08,.19,1.41),(6.45,.43,.22),(7.44,.36,.09)],C[4 if k==0 else col],C[4 if k==0 else col],.22)
    a.axvline(6.56,color='k',lw=1.18)
    for j,val in enumerate(vals):
        label(x0+77,289+28*j,("（−）" if not j else "（+）")+f"{val}% 开启",20,"left",color=C[col] if j else 'k')
    label(x0+97,487,"信号强度",25)
label(681,340,"单元数",25,rotation=90)
# 两工况的响应比和双向误差
a=axes(1448,55,394,390,(-2,5),(-2,5),range(-2,6),range(-2,6))
a.plot([-2,5],[-2,5],ls=(0,(4,4)),color=C[7],lw=1.1)
a.axhline(-.52,color='k',lw=1.1,ls=(0,(3,4)))
a.axvline(-.8,color='k',lw=1.1,ls=(0,(3,4)))
def samples(pts,c):
    x,y=np.array(pts).T
    e=rng.exponential(.161,(2,len(x)))+.03
    a.errorbar(x,y,xerr=np.minimum(e[0],.55),yerr=np.minimum(e[1],.55),fmt="o",ms=7.1,elinewidth=1.1,color=C[c])
samples([(-1,-1),(-1.6,-1.75),(-1.57,-1.35),(-1.05,-.34),(-1.2,-.43),(-.48,-.21),(-.15,-.21),(-.37,1.2),(-.14,1.05),(.25,.6),(.45,.38),(.58,1.11),(.75,1.82),(1.06,1.97),(1.19,1.6),(1.44,2.08),(1.54,2.31),(1.57,1.24),(1.69,3.12),(2.03,2.94),(2.21,3.04),(2.34,2.02),(2.7,3.4),(2.83,2.92),(2.83,1.55),(3.1,4.04),(3.2,3.98),(3.25,4.35),(3.32,3.88),(3.5,3.4),(3.19,3.48),(1.6,.4),(1.37,.76),(1.16,0)],7)
for mean,sd,n in [((-1.06,-.95),(.22,.2),46),((.24,-.34),(.3,.25),26),((.83,.32),(.21,.26),8)]:
    samples(rng.normal(mean,sd,(n,2)),7)
samples([(-.25,-.81),(.14,-.73),(.34,-.53),(.42,-.49),(.48,-1.02),(.54,-1.13),(.48,-.31),(.61,-.58),(.78,-.94),(.9,-.83),(.96,-.51),(1.08,-.96),(1.08,.14),(1.15,.56),(1.49,.67),(1.49,.07),(1.76,.24),(1.8,-.33),(1.93,.29),(2.04,1.52),(2.79,-.72),(2.84,-.48),(3.69,.58)],8)
samples([(3.1,-.16)],9)
for i,(s,c) in enumerate(zip(["无显著差异","显著降低","编号 25"],[7,8,9])):
    art.scatter(1474,84+30*i,s=22,c=[C[c]])
    label(1491,84+30*i,s,22,"left",bbox=dict(fc="white",ec="none",alpha=.9,pad=.6))
label(1644,35,"与模块 1 结合的单元",25)
label(1643,514,r"工况 1 $\log_2$(开/关)",25)
label(1370,249,r"工况 2 $\log_2$(开/关)",25,rotation=90)
# 三组饱和曲线和对应信号分布
for i,(xx,xx2,title,kd,err,pct) in enumerate(zip([549,805,1056],[549,796,1042],["变体 01","变体 02","基准型"],[36,2.7,1.2],[2,.2,.1],[4,16,92])):
    label(xx+96,596,title,25);label(xx+96,889,title,25)
    label(xx+96,636,f"$K_{{\\mathrm{{d}}}}$ = {kd} ± {err} μM",21)
    a=axes(xx,619,199,154,(0,10.12),(0,.915),[0,10],[0,.5],None,["0","0.5"] if not i else [])
    x=np.linspace(0,10.1,201)
    for j,c in enumerate([19,18,8,10,7 if i==0 else 17, [20,11,7][i]]):
        points=np.array([.12,.31,.66,2.8,5.4,9.86])+rng.normal(0,.115,6)
        points=np.maximum(points,.04)
        f=lambda t: (.59+.004*j)*t/(kd*(1.09-.03*j)+t)
        a.plot(x,f(x),color=C[c],lw=1.55)
        a.scatter(points,f(points)+rng.normal(0,.015,6),s=70,c=[C[c]],edgecolors='none')
    a=axes(xx2,909,206,130,(4.5,9.5),(0,2.6),[5,7,9],[0,1,2],decades([5,7,9]),["0","10","100"] if not i else [])
    x=np.linspace(4.5,9.5,400)
    density(a,x,[[(5.96,.15,2.31),(6.2,.42,.15)],[(6.05,.19,1.22),(6.41,.28,.64)],[(6.35,.38,.15),(7.17,.28,1.12),(6.83,.3,.11)]][i],C[16+i],C[16+i],.22,.95)
    density(a,x,[(5.96,.15,[2.18,2.26,2.04][i]),(6.17,.41,.16)],C[7],C[1],.12,1.35)
    a.axvline(6.58,color='k',lw=1.12)
    label(xx2+96,942,f"{pct}% 开启",22,"left",color=C[16+i])
label(462,696,"比值",25,rotation=90)
label(462,974,"单元数",25,rotation=90)
label(904,841,"模块 1 接口（μM）",25)
label(898,1103,"信号强度",24)
# 响应强度与结合常数
a=axes(1518,635,346,344,(2.7,5),(-.05,1.05),[3,4,5],[0,.25,.5,.75,1],decades([3,4,5]),["0","0.25","0.50","0.75","1.00"])
a.set_xticks(np.log10([n*10**k for k in [2,3,4] for n in range(2,10) if n*10**k>520]),minor=True)
a.tick_params(which="minor",length=2.6,width=.65)
x=np.linspace(2.7,5,301)
for n,c,lw in [(3.48,'k',.65),(1,C[7],1.17)]:
    a.plot(x,1/(1+10**((x-3.3)*n)),color=c,lw=lw,ls=(0,(9,4)) if n>1 else (0,(3.5,3.5)))
for x,y,err in [(3.084,.926,.021),(3.086,.89,.015),(3.11,.602,.011),(3.434,.164,.008),(3.657,.055,.011),(4.022,.044,.003),(4.222,.039,.004),(4.337,.05,.008),(4.558,.039,.003)]:
    a.errorbar(x,y,xerr=.075 if x>4.2 and x<4.4 else .052 if x<4 else .02,yerr=err,color=C[0],fmt="o",ms=4.5,ecolor=C[19],elinewidth=2)
label(1698,610,"模块 6 变体",25)
label(1403,806,"激活强度\n开启单元占比",25,rotation=90)
label(1697,1052,"独立测试结合强度",25)
label(1697,1084,"模块 1 接口 $K_\\mathrm{d}$（nM）",24)
label(1760,652,"结合增强",23,style="italic");arrow(1668,653,1636,653,"#222")
arrow(1644,755,1605,755,"k",.31);arrow(1710,878,1684,878,"#999")
label(1694,754,r"$\frac{k_{a,max}\times x^n}{K_{\mathrm{d}}^n+x^n}$",35)
label(1757,879,r"$\frac{k_{a,max}\times x}{K_{\mathrm{d}}+x}$",35)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


