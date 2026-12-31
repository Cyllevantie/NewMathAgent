# -*- coding: utf-8 -*-
"""光伏器件的光谱、能级与电学响应。曲线由图上估读节点插值，仅用于复现版式。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import AutoMinorLocator, LogLocator, FormatStrFormatter
from matplotlib.colors import to_rgb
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
    colors = ["#ff0000","#21609c","#969696","#ffcb98","#9ed99d","#c6b2d5","#ff5d5d","#056bf2",
              "#ff3535","#92c7fa","#f3e7fb","#b6b6b6","#b13c33","#ff4343","#287be5","#bad9f8"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[9:] = list(cmap(np.linspace(.16,.95,7)))
    return colors

red,blue,grey,orange,green,purple,pink,sky,scarlet,light,lilac,silver,rust,coral,deep,ice = _resolve_colors()
colors=[red,blue,grey]
names=["单分子层","氧化石墨烯","双层结构"]
W,H=2897,2392
fig=plt.figure(figsize=(W/200,H/200))
rng=np.random.default_rng(8589)
plt.rcParams.update({"axes.linewidth":.85,"font.size":14.6,"lines.linewidth":1.7,
                     "xtick.direction":"in","ytick.direction":"in","lines.solid_capstyle":"round"})
def txt(x,y,s,size=40,**kw):
    fig.text(x/W,1-y/H,s,ha=kw.pop("ha","center"),va="center",fontsize=size*.36,**kw)
def panel(x,y,w=764,h=612,log=False):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    if log:
        a.set_xscale("log")
        a.xaxis.set_minor_locator(LogLocator(subs=np.arange(2,10),numticks=100))
    else:
        a.xaxis.set_minor_locator(AutoMinorLocator(2))
    a.yaxis.set_minor_locator(AutoMinorLocator(2))
    a.tick_params(length=3.6,width=.85,pad=3.9)
    a.tick_params(which="minor",length=1.9,width=.85)
    return a
def legend(a,x,y,cols,symbol=False):
    for i,(c,n) in enumerate(zip(cols,names[::-1])):
        yy=y-i*.087
        a.plot([x,x+.064,x+.128],[yy]*3,transform=a.transAxes,c=c,marker="o" if symbol else None,
               markevery=[1],mfc="white",mew=.8,ms=6.6)
        a.text(x+.145,yy,n,transform=a.transAxes,va="center",fontsize=13.8)
for letter,x,y in zip("ABCDEFGH",[30,982,1938,27,25,960,986,1901],[31,31,31,827,1625,827,1646,1625]):
    txt(x,y,letter,60,weight="bold",family="DejaVu Sans")

# A  三组外量子效率、非反射比例和内部损耗
a=panel(173,42,766)
a.set(xlim=(300,1100),ylim=(0,100),xticks=np.arange(300,1101,200))
txt(555,751,"波长（纳米）")
txt(57,347,"外量子效率、1-R、内部损耗（%）",36,rotation=90)
x=np.arange(300,1101,2)
wl=[300,310,320,330,350,360,370,380,390,410,430,450,490,550,600,650,700,750,800,850,900,930,950,960,970,980,990,1000,1010,1020,1030,1040,1060,1100]
eqe=[
[27,44,58,65,74,76,79,80,85,90,93,94,91,88,85.5,86,87,86.6,86.2,84,80,76,70,65,59,52,43,32,21,13,7,4,1.5,1],
[25,40,55,62,71,73,76,77,83,88,91,92.5,90,85.5,83,83.4,84,83,82.5,80,76,72,67,62,56,50,40,30,20,12,7,3,1,.6],
[20,34,44,49,56,58,61,62,67,71,74,74.5,72,68,65.5,65.5,66,64.6,64.3,61.5,57,53,47,43,38,32,25,17,11,6,3,1.5,.5,.3]]
loss=[
[69,51,38,29,16,13,9,9,5.4,3.7,4,4,4.3,3.5,5.4,7,8,10,9.6,12,13,14,17,20,23,30,44,56,68,78,87,91,94,95],
[70,54,39,30,16,13,9,9,5,2.2,2.4,3,4.4,4.1,6,7.8,9.7,12,12.6,15,18,19,22,25,28,34,46,58,70,80,89,93,96,96.5],
[77,65,56,49,36,33,30,30,25,22.5,22.5,23,25,25,27,28.5,29,32,32,35,38,39.5,42,44,48,52,60,68,78,85,90,93,96,96.5]]
for i in [2,1,0]:
    c=colors[i]
    for j,series in enumerate([eqe,loss]):
        vals=PchipInterpolator(wl,series[i])(x)+(.32*np.sin(x*.09)+.16*np.cos(x*.131)+rng.normal(0,.075,len(x)))*np.minimum(1,(1100-x)/60)
        a.plot(x,vals,c=c,ls=(0,(2.35,3.1)) if j else "-",lw=2 if j else 1.65)
    upper=PchipInterpolator([300,320,365,450,590,760,850,920,950,970,1000,1060,1100],
          [[93,95,85,96,87.5,93.5,93,88,82,75,62,50,40],[87,90,83,94.5,87,93,93,89,84,76,62,53,46],
           [93,95,84,95,88,93,94,90,85,76,64,55,47]][i])(x[::5])+rng.normal(0,.32,len(x[::5]))
    a.plot(x[::5],upper,c=c,marker="^os"[i],ms=5.6,alpha=.15,mew=0,lw=1.5)
legend(a,.112,.562,colors)

# B
b=panel(1130,42)
b.set(xlim=(-.5,2.5),ylim=(.72,.92),xticks=range(3),xticklabels=names,yticks=np.arange(.72,.921,.04))
for j,(v,col,label) in enumerate(zip([[.859,.833,.875],[.8655,.837,.88],[.779,.778,.871]],[orange,green,purple],
                               ["空穴传输层/钙钛矿","空穴传输层/钙钛矿/电子传输层","开路电压"])):
    b.bar(np.arange(3)+(j-1)*.2,v,width=.2,color=col,edgecolor="k",lw=.85)
    b.text((j-1)*.2,.727,label,rotation=90,va="bottom",ha="center",fontsize=10.6)
b.axhline(.896,c=pink,lw=1.3,ls=(0,(2.8,2)))
b.text(2.43,.898,"纯钙钛矿薄膜",c=pink,ha="right",va="bottom")
txt(1004,350,"准费米能级分裂（电子伏）",36,rotation=90)

# C  对数时间上的瞬态响应
c=panel(2073,42,762,611,True)
c.set(xlim=(1e-8,.5),ylim=(-100,10),yticks=np.arange(-100,1,20))
c.set_xticks(10.**np.arange(-8,0))
t=np.linspace(-8,np.log10(.5),2300)
knots=[-8,-7.16,-7.14,-7.12,-7,-6.7,-6.3,-5.7,-5,-4.85,-4.2,-3.5,-2.8,-2,-1.4,-.8,-.3]
for i,vs in enumerate([[0,0,-10,-27,-33,-50,-67,-79,-83.4,-83.45,-81,-71,-56,-36,-20,-7,-1],
                       [0,0,-7,-25,-31,-40,-47,-51,-52.2,-52.3,-51.6,-48,-40,-26,-16,-6,-1.6],
                       [0,0,-4,-15,-16,-18,-22,-30,-34.5,-35,-36.4,-37.3,-34,-27,-17,-7,-2]]):
    y=PchipInterpolator(knots,vs)(t)+rng.normal(0,.29,len(t))*np.where(t<-7.7,0,np.exp(-np.abs(t+6.8)*.37))
    c.plot(10**t,y,c=colors[i],lw=2.05,zorder=4-i)
legend(c,.285,.946,colors)
txt(2454,750,"时间（秒）")
txt(1944,347,"表面光电压（毫伏）",38,rotation=90)

# D  伪电流密度-电压曲线
d=panel(148,851,764,611)
d.set(xlim=(0,.9),ylim=(-34,0),xticks=np.arange(0,.9,.2),yticks=np.arange(-30,1,5))
for v0,mag,k,start,col in [(.79,26.8,.033,.356,"#888888" if grey=="#969696" else grey),(.8,31.4,.031,.228,sky),(.883,32.6,.032,.375,scarlet)]:
    v=np.r_[0,np.arange(start,v0,.0028),v0]
    d.plot(v,mag*np.expm1((v-v0)/k),c=col,marker="o",ms=6.6,mew=.75,mfc="white")
d.text(.048,.63,r"多光强法伪 $J$-$V$ 曲线",transform=d.transAxes,fontsize=13.3)
legend(d,.049,.563,[scarlet,sky,grey],True)
txt(530,1558,"电压（伏）")
txt(41,1158,r"电流密度（mA cm$^{-2}$）",37,rotation=90)

# F  以矢量细条构建能带的渐变
f=fig.add_axes([0,0,1,1])
f.set(xlim=(0,W),ylim=(H,0))
f.axis("off")
def line(x1,x2,y,col="black",ls="-"):
    f.plot([x1,x2],[y,y],lw=2.3,c=col,ls=ls,solid_capstyle="butt")
f.arrow(1189,1490,0,-650,width=6.2,head_width=34,head_length=34,length_includes_head=True,lw=0,color="k")
for i,y in enumerate([875,941,1023,1105,1186,1268,1350,1427]):
    line(1155,1190,y)
    txt(1151,y,"真空能级 = 0" if i==0 else str(-i),34 if i==0 else 44,ha="right")
txt(1057,1201,"能量（电子伏）",42,rotation=90)
def band(x,y,depth,col,value):
    t=np.linspace(0,1,130)
    shades=1-(1-np.asarray(to_rgb(col)))*(1-t[:,None])**1.75
    f.bar(np.full(len(t),x),np.full(len(t),depth/len(t)),width=252,bottom=y+depth*t,color=shades,edgecolor=shades,linewidth=.3)
    line(x-129,x+129,y)
    txt(x,y+np.sign(depth)*(23 if depth==-46 else 29),value,44)
for x,n,y1,y2,y3,e1,e2,e3,col in [
    (1374,"氧化铟锡",1193,1202,1447,"-4.11","-4.19","-7.51",ice),
    (1667,names[0],1004,1226,1296,"-1.79","-4.47","-5.37","#a9a9a9" if grey=="#969696" else grey),
    (1980,names[1],975,1264,1260,"-1.41","-4.96","-4.91",deep),
    (2301,names[2],1013,1241,1299,"-1.84","-4.62","-5.39",coral),
    (2658,"钙钛矿",1197,1261,1299,"-4.13","-4.93","-5.38",rust)]:
    txt(x,866,n,42)
    if x==1374:
        line(x-129,x+129,y1)
        txt(x,y1-29,e1,44)
    else:
        band(x,y1,{1667:-74,1980:-46,2301:-84,2658:-240}[x],col,e1)
    band(x-4 if x==1374 else x,y3,50 if x==1374 else 190,col,e3)
    line(x-129,x+129,y2,"#a3a3a3",(0,(2.6,1)))
    txt(x,y2+(29 if x==1374 else -31),e2,43,color="#777777")
for y,s in zip([1177,1254,1317],"CFV"):
    txt(2826,y,"$E_{"+s+"}$",49,color="#777777" if s=="F" else "k")

# E
e=panel(173,1650,763)
e.set(xlim=(-.5,2.5),ylim=(55,90),xticks=range(3),xticklabels=names)
top,mid,low=[88.3]*3,[83.6,82.55,84.4],[57.55,77.95,77.25]
e.fill_between(range(3),mid,top,color=light)
e.fill_between(range(3),low,mid,color=lilac)
for vals in [top,mid,low]:
    e.plot(range(3),vals,c="#363636",lw=2.55)
    for i,m in enumerate("so^"):
        e.plot(i,vals[i],m,ms=[8.7,10,12][i],mew=2.2,mfc="white",mec=colors[2-i])
e.text(.14,85.4,"非辐射损耗",fontsize=15.3,va="center")
e.text(.14,79.8,"传输损耗",fontsize=15.3,va="center")
txt(60,1956,"填充因子（%）",39,rotation=90)

# G
g=panel(1105,1651,746,612,True)
g.set(xlim=(.01,2000),ylim=(0,1.1))
g.set_xticks([.01,.1,1,10,100,1000],["0.01","0.1","1","10","100","1000"])
g.yaxis.set_major_formatter(FormatStrFormatter("%.1f"))
rates=[.033,.083,.167,.333,.83,1.17,1.67,8.33,16.67,83.3,166.7,833,1667]
for i,reverse,forward in [
 (2,[.573,.64,.697,.788,.875,.90,.918,.986,.988,.996,.998,.997,1],[.391,.437,.46,.515,.598,.632,.676,.862,.92,.982,.98,1,.981]),
 (1,[.918,.986,.985,1,1.012,1.009,1.006,1.01,1,.999,.993,1.003,1.005],[.916,.919,.882,.858,.854,.861,.881,.98,.995,1,1,.984,.973]),
 (0,[.941,.936,.96,.986,1.012,1.013,1.007,1.013,1.01,1.001,1,1.018,1.028],[.97,.916,.886,.862,.865,.875,.893,.981,.998,1.004,.999,.977,.964])]:
    for j,series in enumerate([reverse,forward]):
        opts=dict(marker="so"[j],ms=5.3,mfc="white" if j else colors[i],mew=.78,c=colors[i])
        g.plot(rates,series,**opts)
        p=.337+.153*j
        g.plot([p,p+.066,p+.132],[.298-.087*i]*3,markevery=[1],transform=g.transAxes,**opts)
    g.text(.636,.298-.087*i,names[2-i],transform=g.transAxes,va="center",fontsize=13.7)
for p,s in zip([.4,.55],["反扫","正扫"]):
    g.text(p,.37,s,transform=g.transAxes,ha="center",fontsize=13.5)
txt(1479,2361,r"扫描速率（V s$^{-1}$）",38)
txt(1000,1956,"归一化光电转换效率（任意单位）",35,rotation=90)

# H
h=panel(2016,1651,758,612)
h.set(xlim=(-.5,2.5),ylim=(0,70),xticks=range(3),xticklabels=names)
h.bar(range(3),[52,9.1,4.4],width=.30,color=silver,ec="k",lw=.85)
h.errorbar(range(3),[52,8.35,4.4],yerr=[9,.22,1.5],fmt="none",ecolor="black",elinewidth=1.4,capsize=7,capthick=1.75)
r=h.twinx()
r.set(ylim=(0,13),yticks=range(0,13,2))
r.tick_params(axis="y",colors=scarlet,length=3.5,width=.8,pad=4.1)
r.yaxis.set_minor_locator(AutoMinorLocator(2))
r.tick_params(which="minor",colors=scarlet,length=1.7)
r.spines["right"].set_color(scarlet)
for side in ["left","bottom","top"]:
    r.spines[side].set_visible(False)
r.plot(range(3),[12.08,3.27,2.18],"^",mfc="none",mec=scarlet,ms=18,mew=3)
for ax,xx,yy,col in [(h,(-.02,-.46),26.7,"black"),(r,(0,2.38),12.08,scarlet)]:
    ax.plot(xx,[yy,yy],ls=(0,(2.7,1)),c=col,lw=2.25)
    ax.plot(xx[1],yy,">" if ax is r else "<",c=col,ms=11.5)
txt(1906,1956,"离子损耗（%）",38,rotation=90)
txt(2866,1956,r"离子密度（$\times10^{16}$ cm$^{-3}$）",37,color=scarlet,rotation=90)
for axis in (a,b,c,d,e,g,h,r):
    for tick in axis.get_yticklabels():
        tick.set_va("center")
    axis.tick_params(axis="x",which="major",pad=7.2)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


