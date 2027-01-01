# -*- coding: utf-8 -*-
"""通用系统响应与分布示意。曲线、散点及分布轮廓均由图中位置估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, PathPatch, FancyBboxPatch, Rectangle
from matplotlib.path import Path as Curve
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
W,H=2912,1956
fig=plt.figure(figsize=(W/200,H/200))
canvas=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
canvas.axis("off")
def colors():
    base=["#ad5955","#448797","#d79c91","#9cbcc7","#cc789f","#726192","#b3a193","#3290a2","#b84c48"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal=list(get_palette("auto"))
        return [pal[i%len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.9,len(base)))
    return base
c=colors()
ink="#080809"
def label(x,y,s,size,**kw):
    canvas.text(x,y,s,fontsize=size*.36,ha="center",va="center",color=ink,**kw)
def axis(x,y,w,h,small=False):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    for sp in a.spines.values():
        sp.set(color="#262424",linewidth=1.6 if small else 2.3)
    a.tick_params(length=5 if small else 7,width=1.6 if small else 2.3,
                  labelsize=11 if small else 15.5,colors="#262424",pad=2)
    return a

def diagram(x,y,k,lower):
    def path(points,fill="none",width=2.6):
        canvas.add_patch(PathPatch(Curve(np.array(points)+[x,y],[1]+[4]*(len(points)-1)),
                                   ec=ink,fc=fill,lw=width))
    def line(xs,ys,width=1.8):
        canvas.plot(np.array(xs)+x,np.array(ys)+y,lw=width,color=ink)
    def switch(u,v,on):
        d=53 if on else 46
        path([(u,v+18),(u,v+1),(u+6,v),(u+d,v)],width=1.7 if on else 1.3)
        if on:
            canvas.fill(x+np.array([u+48,u+48,u+60]),y+np.array([v-7,v+7,v]),color=ink)
        else:
            line([u+d]*2,[v-8,v+8],2.1)
    path([(215,55),(252,-23),(328,-7),(351,35),(371,74),(353,116),(296,129),
          (351,245),(265,360),(157,358),(70,358),(0,287),(0,201),
          (0,92),(105,14),(215,55)],"#f2f2f2")
    canvas.add_patch(Circle((x+79,y+160),30,fc="white",ec=ink,lw=2.4))
    switch(78,104,k!=2)
    if k!=2:
        t=np.linspace(-1,1,60)
        canvas.plot(x+79+29*t,y+129+22*t*t,color=c[7],lw=4.6,solid_capstyle="butt")
    for u,v in [(162,91),(188,123),(224,89),(235,128)][:4-2*k]:
        canvas.add_patch(Circle((x+u,y+v),16.6,fc=c[7],ec=ink,lw=1.3))
    if not lower:
        for u,v in [(181,215),(210,243),(229,205)]:
            canvas.add_patch(Circle((x+u,y+v),16.5,fc=c[8],ec=ink,lw=1.3))
    label(x+170,y+158,"信号1",24)
    line([23,233],[285,285])
    canvas.add_patch(FancyBboxPatch((x+56,y+273),136,24,boxstyle="round,pad=0,rounding_size=12",fc=c[8],ec=ink,lw=1.9,zorder=3))
    switch(72,248,not lower)
    label(x+176,y+317,"信号2",24)

for x,y,ch in [(71,30,"A"),(71,1024,"B"),(1056,1012,"C"),(2020,1026,"D")]:
    label(x,y,ch,60,weight="bold")
for j,name in enumerate(["系统01（组1）","系统01（组2）","系统01（参照）"]):
    label(574+j*830,38,name,55)
for row in range(2):
    label(138,292+row*387,["输入 (-)","输入 (+)"][row],54)
    label(138,371+row*387,["（开关开启）","（开关关闭）"][row],44)
# 各组曲线的时间、相对幅度、速率标注及纵轴上界
time=[0,2,4,6,8,10,13,16,18,20,22,24]
values=[
 [.085,.091,.11,.16,.27,.45,.76,1,1.074,1.085,1.083,1.082],
 [.085,.092,.111,.16,.26,.44,.73,.96,1.035,1.045,1.043,1.042],
 [.083,.09,.11,.16,.27,.45,.75,.99,1.078,1.086,1.082,1.082],
 [.08,.087,.104,.15,.25,.43,.74,.99,1.08,1.1,1.097,1.096],
 [.08,.082,.09,.11,.15,.23,.44,.66,.81,.94,1.008,1.018],
 [.076,.076,.075,.076,.075,.076,.075,.076,.075,.076,.076,.075]]
for i,vals in enumerate(values):
    row,k=divmod(i,3)
    diagram([368,1211,2053][k]-7*(i==5),[138,140,145,531,523,535][i],k,row)
    x=[856,1691,2528][k]
    y=169+356*row
    ax=axis(x,y,329,296,True)
    t=np.linspace(0,24,240)
    v=PchipInterpolator(time,vals)(t)
    ax.fill_between(t,0,v,color=c[2+row])
    ax.plot(t,v,color=ink,lw=2.5,solid_capstyle="round")
    ax.set(xlim=(-1.2,25.2),ylim=(-.052,1.25 if row else (1.1 if k==1 else 1.14)),yticks=[0,.5,1],xticks=[0,10,20])
    ax.text(.045,.95,"速率=%.2f"%[.36,.35,.33,.35,.26,0][i],va="top",transform=ax.transAxes,fontsize=13.4)
    ax.tick_params(labelbottom=bool(row))
    label(x-96,y+148,"响应",32,rotation=90)
    if row:
        label(x+164,895,"时间（小时）",32)

b=axis(184,1117,762,756)
b.set(xlim=(-.54,2.54),ylim=(0,.55),xticks=[0,1,2],xticklabels=["系统01-组1","系统01-组2","系统01"],yticks=np.arange(6)/10)
label(46,1495,"变化速率（每小时）",47,rotation=90)
for i,(val,offsets) in enumerate(zip([.355,.3495,.344,.258,.329,0],
    [[4,3,4,0,-1],[1,-2,5,1,0],[2,1,2,3,2],[13,-4,-4,-5,-3],[7,5,-6,-2,4],[0]*5])):
    x=i//2+(-.20 if i%2==0 else .20)
    b.bar(x,val,width=.38,color=c[i%2])
    pos=val+np.array(offsets)*.001
    b.errorbar(x,pos.mean(),yerr=np.std(pos),fmt="none",color="#444",lw=3.5,capsize=4,capthick=3.5)
    b.scatter(x+np.array([-.035,.026,-.014,.038,.008]),pos,s=40,facecolor=(0,0,0,.6),edgecolor=(0,0,0,.45),zorder=5)
b.plot([.25,1.25],[.38]*2,color=ink,lw=1.8)
b.text(.75,.39,"（组1 / 组2 = 1.35）",ha="center",va="bottom",fontsize=14)
b.text(2.2,.026,"无变化",rotation=90,ha="center",va="bottom",fontsize=15)

# 自上而下的半宽控制点，内部依次为须端、四分位数、中位数、四分位数和须端
profiles=[
 ([(1171,0),(1230,5),(1264,21),(1312,98),(1354,28),(1390,5),(1448,0)],(1242,1294,1312,1331,1383)),
 ([(1153,0),(1220,8),(1320,99),(1393,41),(1464,24),(1570,49),(1650,10),(1717,2),(1823,0)],(1208,1316,1372,1528,1785)),
 ([(1315,0),(1428,3),(1489,18),(1522,48),(1574,99),(1627,43),(1685,6),(1797,0)],(1466,1550,1576,1605,1682)),
 ([(1200,0),(1273,4),(1330,21),(1394,99),(1449,28),(1490,6),(1647,0)],(1302,1369,1394,1415,1486)),
 ([(1153,0),(1250,6),(1326,38),(1412,84),(1499,69),(1575,99),(1655,17),(1733,2),(1823,0)],(1186,1408,1489,1568,1792)),
 ([(1338,0),(1459,5),(1505,23),(1538,46),(1588,99),(1646,42),(1680,9),(1756,0)],(1485,1562,1588,1615,1692))]
def dashed(a,x1,x2,y,col):
    a.plot([x1,x2],[y,y],lw=2.7,color=col,ls=(0,(2.5,1)),zorder=6)
for j,left in enumerate([1174,2163]):
    a=axis(left,1119,740,738)
    zero,scale=[(1576,196),(1593,199)][j]
    def score(y):
        return (zero-np.asarray(y))/scale
    a.set(xlim=(-.5,2.5),ylim=score([1857,1119]),xticks=[0,1,2],xticklabels=["类别一","类别二","类别三"],yticks=np.arange(-1,2.1,.5))
    label(left-161,1488,"适配评分（组%d）"%(j+1),46,rotation=90)
    for k in range(3):
        knots,box=profiles[3*j+k]
        yy,ww=np.array(knots).T
        y=np.linspace(yy[0],yy[-1],400)
        w=PchipInterpolator(yy,ww)(y)*3/740
        a.fill_betweenx(score(y),k-w,k+w,fc=c[4+k],ec="#494949",lw=2.3)
        for l,r,lw in [(0,4,3.3),(1,3,10)]:
            a.plot([k,k],score([box[l],box[r]]),lw=lw,color="#484848",solid_capstyle="round")
        a.plot([k-.032,k+.032],[score(box[2])]*2,color="white",lw=1.9,solid_capstyle="butt")
    dashed(a,-.5,2.5,score([1312,1394][j]),"#818181")
    dashed(a,-.5,2.5,score([1576,1588][j]),"black")
def key(a,x,y,names,bars=False):
    a.plot([x,x,x+.23],[y-.075,y+.042,y+.042],color="#eeeeee",lw=2,transform=a.transAxes)
    for i,name in enumerate(names):
        h=y-i*.078
        if bars:
            a.add_patch(Rectangle((x+.021,h-.016),.104,.032,transform=a.transAxes,fc=c[i]))
        else:
            a.plot([x+.021,x+.13],[h,h],transform=a.transAxes,color=["#818181","black"][i],lw=2.7,ls=(0,(2.5,1)))
        a.text(x+.17,h,name,transform=a.transAxes,va="center",fontsize=13.7)
key(b,.65,.93,["输入 (-)","输入 (+)"],True)
key(fig.axes[-2],.027,.156,["参照类型","类别三"])
key(fig.axes[-1],.555,.93,["参照类型","类别三"])
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

