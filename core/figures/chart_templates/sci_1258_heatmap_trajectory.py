# -*- coding: utf-8 -*-
"""多指标预测与纵向分析。矩阵、气泡与分布按图估读，轨迹由固定种子模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.collections import LineCollection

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

W,H = 2167,1256
fig = plt.figure(figsize=(W/144,H/144))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
rng = np.random.default_rng(8793)
colors = ["#92599b","#b28dba","#d3bdd6","#6db66a","#98b996","#d1e0d0","#de9738","#e7cea5","#f63141","#257bc0","#6cba37","#dcecdc"]
theme = os.getenv("NMA_FIG_CMAP")
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    colors = [palette[i%len(palette)] for i in range(len(colors))]
    colors[-1] = .78 + .22*np.array(matplotlib.colors.to_rgb(colors[-1]))
elif theme:
    colors = list(plt.get_cmap(theme)(np.linspace(.05,.93,12)))
red,blue,green,banner = colors[8:]
gray = "#888888"
def txt(x,y,label,s=20,ha="center",color="black",rot=0,weight="normal"):
    ax.text(x,y,label,fontsize=s/2,ha=ha,va="center",rotation=rot,color=color,weight=weight,zorder=8)
def line(x,y,c,w=2,**kw):
    ax.plot(x,y,color=c,lw=w/2,solid_capstyle="round",zorder=3,**kw)
def dot(x,y,r,c,edge="none",w=0):
    ax.add_patch(Circle((x,y),r,fc=c,ec=edge,lw=w/2,zorder=5))
def box(x,y,w,h):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=19",fc="#f7f7f7",ec="none"))
def arrow(x,y,end,c):
    line([x,end-8],[y,y],c,2.2)
    ax.add_patch(Polygon([(end,y),(end-14,y-5.5),(end-10,y),(end-14,y+5.5)],fc=c,zorder=4))
for a,x,y in zip("abcde",[12,910,1529,13,1159],[17,17,17,635,635]):
    txt(x,y,a,37,weight="bold")
for x,y,t in [(454,38,"各项任务对系统状态指标的预测表现"),(1174,38,"观测状态指标"),(1794,38,"模型预测状态指标"),(461,646,"基于状态指标预测表现的分层网络因子识别"),(1492,646,"分层网络因子的纵向分析")]:
    txt(x,y,t,26)
def name(i):
    return "指标"+"一二三四五六七八"[i]
radii = [[15.5,15.6,14,16.1,16.9,16.7,11.2,13.5],
         [12.7,12.7,0,12.3,14.9,14.6,12,12.1],
         [12.5,12.5,0,13.7,14.6,14,0,0],
         [11.6,11.2,0,11.5,13.6,12.8,0,0],
         [13.2,14.5,0,0,0,10.6,13.1,14.8],
         [15.6,15,0,13.7,14,13.5,0,13.2],
         [13.7,11.6,0,11.5,12.8,12.6,0,10.8],
         [0,0,0,0,12.7,0,0,0]]
for y,i,row in zip([105,158,209,259,310,364,414,462],[1,0,3,2,6,7,4,5],radii):
    txt(151,y,name(i),25,"right")
    line([173,735],[y,y],"#eaeaea",2.5)
    for x,r,c in zip([209,279,347,415,487,559,627,694],row,colors):
        if r: dot(x,y,r,c)
txt(133,495,"$r$ 值",26)
for i in range(4):
    x=46+59*i
    dot(x,531,8.8*np.sqrt(i+1),"#dedede")
    txt(x,562,f"{.05*(i+1):.2f}",22)
for i,t in enumerate(["停止成功","停止失败","操作错误","负向反馈","正向反馈","奖励预期","中性信号","负向信号"]):
    x,y=[272,485,693][i%3],500+32*(i//3)
    line([x-10,x+10],[y,y],"#efefef",5)
    dot(x,y,6,colors[i])
    txt(x+21,y,t,22,"left")

# 方块边长按相关系数绝对值的平方根缩放。
def matrix(x,y,cb,values,diverging):
    n=47.7
    low=-.9 if diverging else 0
    stops=[(0,"#3e26a4"),(.071,"#456aff"),(.21,"#8ca3ff"),(.474,"white"),(.66,"#ffe8d0"),(.85,"#ffce98"),(1,"#ff8b0c")] if diverging else [(0,"white"),(.32,"#ffe9d1"),(.62,"#ffd4a4"),(1,"#f98c0c")]
    cmap=plt.get_cmap(theme) if theme else LinearSegmentedColormap.from_list("correlation",stops)
    def col(v): return cmap((v-low)/(1.-low))
    for i,row in enumerate(values):
        txt(x-13,y+n*(i+.5),name(i),25,"right")
        txt(x+n*(i+.5),y+430,name(i),24,rot=90)
        for j,v in enumerate(row):
            side=n*np.sqrt(abs(v))
            ax.add_patch(Rectangle((x+(j+.5)*n-side/2,y+(i+.5)*n-side/2),side,side,fc=col(v),ec="none"))
    for i in range(9):
        c,w=("black",2.5) if i%4==0 else ("#b5b5b5",.8)
        line([x+i*n]*2,[y,y+8*n],c,w)
        line([x,x+8*n],[y+i*n]*2,c,w)
    for i in range(64):
        ax.add_patch(Rectangle((cb,y+385*i/64),14,6.15,fc=col(1-(i+.5)*(1-low)/64),ec="none"))
    ax.add_patch(Rectangle((cb,y),14,385,fc="none",ec="black",lw=.7))
    txt(cb+28,y+2,"1.0" if diverging else "1",22,"left")
    txt(cb+28,y+(365 if diverging else 381),"-0.8" if diverging else "0",22,"left")
    txt(cb+(94 if diverging else 73),y+196,"皮尔逊相关系数",25,rot=270)
def symmetric(rows):
    a=np.eye(8)
    for i,row in enumerate(rows):
        a[i,i+1:]=row
        a[i+1:,i]=row
    return a
matrix(986,90,1381,symmetric([[.18,.12,.24,0,0,.05,0],[.61,.53,0,.10,.09,.08],[.64,.06,.12,.09,.06],[0,.08,0,0],[.32,.34,.48],[.23,.26],[.30]]),False)
matrix(1606.5,86.5,2006,symmetric([[.87,.70,.54,-.81,-.50,.31,-.76],[.98,.87,-.89,-.60,-.41,-.85],[.88,-.92,-.55,-.45,-.91],[ -.91,-.56,.42,-.91],[.76,.63,.91],[.71,.69],[.70]]),True)

for x,end,t in [(22,559,"可靠性分析  ·  逐项检验各任务条件"),(539,1114,"可靠性分析  ·  按预测效应分组"),(1151,1666,"纵向分析  ·  网络与状态的关联"),(1649,2167,"纵向分析  ·  网络变化趋势")]:
    ax.add_patch(Polygon([(x,690),(end-32,690),(end,711),(end-32,733),(x,733),(x+40,711)],fc=banner))
    dot(x+70,711,10,"white")
    txt(x+88,710,t,20,"left")

points=np.array([[0,13],[23,0],[49,10],[75,3],[-3,42],[24,29],[51,42],[84,34]])
edges=[(0,2),(0,5),(1,2),(2,3),(2,5),(2,6),(2,7),(3,7),(4,5),(5,6),(6,7)]
def network(x,y,scale,which,c):
    coords=points*scale+[x,y]
    for k,(i,j) in enumerate(edges):
        line(*coords[[i,j]].T,c if k in which else "#dddddd",4.6)
    for u,v in coords: dot(u,v,6.4*scale,gray,"#ffffff",2.7)
for j in range(2):
    dy=258*j
    c=[red,blue][j]
    box(17,757+dy,143,230)
    for k in range(2):
        network(47,775+dy+128*k,1,[[3,5,6,8],[2,5,6],[4,6,7],[1,7,9,10]][2*j+k],c)
        txt(89,842+dy+k*126,name([1,2,6,5][2*j+k]))
    txt(90,877+dy,"…")
    arrow(159,884+dy,197,green)
    arrow(493,884+dy,541,green)
box(202,820,288,371)
txt(318,858,"置换检验",21)
def histogram(x,y,width,height,center,mark,active):
    u=np.linspace(0,1,41)
    counts=height*np.exp(-.5*((u-center)/.107)**2)*rng.uniform(.92,1.05,len(u))
    ax.bar(x+width*u, -counts, bottom=y,width=width/40,color="#bde9c0" if active else "#e5e5e5",edgecolor="#999999" if active else "#e5e5e5",linewidth=.32,zorder=2)
    line([x,x+width],[y,y],"#aaa" if active else "#ccc",1.6)
    line([mark]*2,[y-1,y-height*.59],"#ed0015",2.4)
histogram(239,988,170,105,.51,383,True)
txt(430,929,"连接\n数量",20)
txt(354,1028,"通过检验的任务条件",21)
for i,(k,t) in enumerate([(0,"停止成功"),(1,"停止失败"),(4,"正向反馈"),(5,"奖励预期")]):
    y=1071+i*30
    line([241,261],[y,y],"#ececec",5)
    dot(252,y,6.7,colors[k])
    txt(275,y,t,20,"left")

for j,(c,factor) in enumerate([(red,"外向因子"),(blue,"内向因子")]):
    y=757+260*j
    box(544,y,405,230+j*9)
    ys=np.array([801,853,912,963])+260*j
    for k in sorted(range(4),key=lambda k:k==j):
        v=ys[k]
        ink=green if k==j else "#cfcfcf"
        line([547,572,572,614,614],[y+127,y+127,ys[2*(k//2)]+25,ys[2*(k//2)]+25,v],ink,2)
        arrow(614,v,640,ink)
        txt(648,v,["正向–正向","负向–负向","正向–负向","负向–正向"][k],20,"left","black" if k==j else "#777777")
        if k<2:
            histogram(830,v+6,62,40,.5,887 if k==j else 870,k==j)
        else: txt(830,v,"0 条连接",20,"left")
    dot(602,ys[j],7,c)
    arrow(906,ys[j]-5,949,green)
    network(973,778+295*j,1.55,[[2,3,5,7],[4,6,7,10]][j],c)
    txt(1043,888+300*j,factor,21)
    box(1145+4*j,y,1011,230+9*j)
    network(1175,820+276*j,1.12,[[2,3,5,7],[4,6,7,10]][j],c)
    txt(1220,902+280*j,factor,20)
    ages=[14,19,23]
    vals=[["0.29","0.095","0.117","0.096","0.055","0.078"],["-0.21","-0.080","-0.088",None,None,None]][j]
    for k,age in enumerate(ages):
        txt(1444+109*k,y+36,f"{age}期·"+factor[:2],19)
        yy=y+76+(44+6*j)*k
        txt(1346,yy,f"{age}期·网络",19)
        for m in range(k,3):
            value=vals.pop(0)
            txt(1444+109*m,yy,"$r$ = "+value if value else "不显著",19,color=c if value else "black")
    txt(1735,y+121,"网络强度",20,rot=90)
    xs=np.array([1801,1936,2072])-5*j
    means=np.array([[78,66,58],[25,21.4,20]])[j]
    n=900
    samples=rng.normal(size=(n,3))*(22 if not j else 4.75)+means
    samples+=rng.exponential(10 if not j else 2.3,(n,3))-(10 if not j else 2.3)
    samples=np.clip(samples,9 if not j else 7,171 if not j else 45)
    samples[0]=[163,157,174] if not j else [42,39,45]
    def ycoord(z): return (967-1.17*z) if not j else (1257-5.06*z)
    xy=np.stack([np.tile(xs,(n,1)),ycoord(samples)],axis=-1)
    ink=("#e83e4b","#467dbb")[j] if not (theme or os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")) else c
    ax.add_collection(LineCollection(xy,colors=ink,linewidths=1,alpha=.049,zorder=2))
    ax.scatter(*xy.reshape(-1,2).T,s=5,color=ink,alpha=.31,lw=0,zorder=3)
    for v in ([50,100,150] if not j else [10,20,30,40]):
        txt(1774,ycoord(v),str(v),16)
    line(xs,ycoord(means),"#cacaca",5,ls=(0,(2,1.7)))
    for u,v,age in zip(xs,ycoord(means),ages):
        dot(u,v,10.4,"#a0a0a0")
        txt(u,969+267*j,f"第{age}期",20)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


