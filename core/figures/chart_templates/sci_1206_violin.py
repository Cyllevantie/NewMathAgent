# -*- coding: utf-8 -*-
"""五类目标的奖励分布与样例。轮廓按图估读，统计量照录，节点图仅为抽象示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, RegularPolygon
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


def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1,.5,.85])
    return ["#42516b", "#9b704e", "#465235"]


# 每隔 0.025 奖励值读取半宽；统计元组为中位数、四分位距、样本数、上下箱边及须端。
profiles = [
    [0,0,3,7,13,23,37,54,75,90,85,70,49,25,12,3,1,0,0,0,0],
    [0,0,3,12,24,38,55,69,82,89,90,84,72,62,45,33,20,5,0,0,0],
    [0,0,0,0,1,1,2,3,5,7,10,13,16,24,37,48,67,77,37,2,0],
    [0,1,7,19,38,63,91,108,108,100,61,21,3,1,0,0,0,0,0,0,0],
    [0,3,17,41,70,92,99,103,107,108,86,56,23,8,1,0,0,0,0,0,0],
    [0,0,0,1,1,2,3,5,9,14,25,48,98,87,5,0,0,0,0,0,0],
    [0,1,3,10,23,42,60,73,79,81,72,59,37,16,7,1,0,0,0,0,0],
    [7,3,8,21,38,53,68,81,83,84,81,73,62,49,31,13,4,0,0,0,0],
    [0,0,1,1,2,3,4,6,8,13,24,32,22,18,28,53,71,43,3,0,0],
    [0,1,4,10,19,33,51,69,84,90,86,70,49,23,10,4,1,0,0,0,0],
    [0,3,11,25,41,54,68,78,80,78,79,76,71,56,41,19,5,0,0,0,0],
    [0,0,0,0,1,1,2,3,4,6,9,12,16,21,36,67,91,45,4,0,0],
    [0,1,5,13,22,39,61,81,93,95,74,46,21,6,2,0,0,0,0,0,0],
    [0,2,11,24,42,57,72,79,85,84,88,80,68,55,39,15,5,1,0,0,0],
    [0,0,0,0,1,1,2,4,5,8,12,20,34,65,82,76,24,7,1,0,0],
]
stats = [
    (23,8,29641,191,273,20,449),(25,11,30247,192,307,28,452),(39,7,30009,348,419,0,500),
    (19,7,29636,159,224,20,359),(19,9,30264,142,236,0,368),(30,4,30010,279,322,0,396),
    (22,9,29644,179,268,10,430),(23,12,30191,167,288,0,470),(37,11,30014,296,402,0,500),
    (23,8,29634,190,273,20,446),(24,13,30300,173,298,0,439),(38,6,30009,351,406,0,500),
    (22,8,29640,184,261,20,394),(23,12,30268,171,290,0,446),(36,5,30018,325,379,0,462),
]
# 每行依次对应五类目标，四个数值为奖励及三个辅助指标。
examples = [
[(.448,-10.8,.933,1.994),(.357,-8.8,.915,2.008),(.430,-10.7,.937,2.291),(.445,-10.6,.924,1.827),(.393,-9.8,.937,2.291)],
[(.430,-10.7,.899,1.967),(.345,-8.7,.906,2.125),(.417,-10.7,.884,2.057),(.428,-9.9,.939,1.706),(.390,-9.4,.933,1.994)],
[(.451,-11.3,.946,2.406),(.367,-9.4,.922,2.386),(.465,-11.5,.923,2.112),(.438,-11.7,.917,2.648),(.445,-11.3,.926,2.343)],
[(.445,-11.9,.924,2.719),(.365,-9.3,.918,2.300),(.461,-13.8,.880,3.164),(.435,-11.9,.899,2.683),(.426,-12,.900,2.905)],
[(.514,-13.5,.912,2.476),(.395,-10.2,.918,2.399),(.496,-15.1,.841,2.974),(.497,-12.9,.872,2.048),(.461,-11.6,.938,2.372)],
[(.485,-12.7,.907,2.425),(.379,-9.8,.892,2.189),(.492,-14.9,.803,2.599),(.486,-11.9,.913,1.947),(.459,-11.5,.916,2.161)]
]
W,H = 2154,2309
fig = plt.figure(figsize=(W/120,H/120))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
pal = colors()
rng = np.random.default_rng(8738)


def label(x,y,s,size=24,ha="center",**kw):
    ax.text(x,y,s,fontsize=size*.60,ha=ha,va="center",zorder=9,**kw)


def line(x,y,X,Y,w=2,c="black",z=4,ls="-"):
    ax.plot([x,X],[y,Y],color=c,lw=w*.60,zorder=z,ls=ls,solid_capstyle="butt")


def box(x,y,w,h,fc="none",ec="black",lw=2,z=5,alpha=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw*.6,zorder=z,alpha=alpha))


def Y(v):
    return 658.5-1.125*v


label(1128,15,"奖励分布对比：基准数据集、方法甲与方法乙（框架）",26)
box(103,41,2050,659,lw=1.3)
label(14,370,"奖励值",26,rotation=90)
for k in range(6):
    yy=Y(k*100)
    line(103,yy,2153,yy,1.6,"#bcbcbc",3,(0,(6,6)))
    line(90,yy,103,yy,1)
    label(79,yy,f"{k/10:g}",24,"right")
for g in range(5):
    xc=308+410*g
    if g:
        line(xc-205,41,xc-205,700,2,ls=(0,(8,4)))
    line(xc,700,xc,713,1)
    label(xc,735,f"目标{g+1}",22)
    for j in range(3):
        i=g*3+j
        x=xc+[-55,-55,164][j]
        side=[-1,1,-1][j]
        v=np.linspace(0,500,501)
        width=PchipInterpolator(np.arange(21)*25,profiles[i])(v)
        width+=np.interp(v,np.arange(0,501,5),rng.normal(0,1.25,101))*np.minimum(width/40,1)
        keep=np.flatnonzero(width>0.01)
        lo,hi=max(0,keep[0]-1),min(500,keep[-1]+1)
        if j==2: lo=0
        ax.fill_betweenx(Y(np.arange(lo,hi+1)),x,x+side*width[lo:hi+1],fc=pal[j],ec="black",lw=1.2,zorder=2)
        med,iqr,n,q1,q3,a,b=stats[i]
        bx=x+[-31,38,-37][j]
        line(bx,Y(a),bx,Y(q1))
        line(bx,Y(b),bx,Y(q3))
        box(bx-20.5,Y(q3),41,Y(q1)-Y(q3),alpha=.65)
        middle=Y([233,250,391,192,190,304,224,227,370,233,235,385,225,231,355][i])
        line(bx-20.5,middle,bx+20.5,middle)
        tx=xc+[-133,0,137][j]
        box(tx-55,59,110,74,"#ffffffdd","#343434",1.8,7)
        label(tx,96,f"中位 {med/100:.2f}\n四分位距{iqr/100:.2f}\n样本 {n:,}",16.9,linespacing=1.27)
label(1128,772,"目标类别（汇总十个随机种子的样本）",26)
box(1785,564,354,123,"#ffffffcc","#cccccc",2,7)
for j,s in enumerate(["基准数据集","方法甲","方法乙（框架）"]):
    box(1801,571+38*j,28,28,pal[j],"none",0,8)
    label(1843,585+38*j,s,25,"left")

navy="#19233a"
label(30,849,"特征相似度低于 0.4 的样本中，奖励值最高的两个样本",26,"left")
for y in [877,1009,1453,1865]:
    line(26,y,2148,y,4.2,navy)
for x in [453,875,1294,1715]:
    line(x,1009,x,2298,4,navy,ls=(0,(2.1,2.1)))
for x,y,s in [(39,930,"从含 25 万个样本的预训练数据集中随机抽取"),(39,1415,"方法甲生成的样本"),(24,1829,"方法乙生成的样本")]:
    label(x,y,s,26,"left")
for g,x in enumerate([235,674,1101,1557,1948]):
    label(x,978,f"目标{g+1}",26)


def graph(x,y,index):
    # 不同拓扑的抽象节点图，线段连接带有中心标记的多边形模块。
    routes=[
        [(0,-45),(15,0),(87,-5),(143,19),(179,61)],
        [(0,10),(47,8),(103,-12),(151,0),(202,-16)],
        [(0,-8),(66,-25),(114,12),(161,-7),(203,-17)],
        [(0,-36),(41,0),(99,26),(155,27),(181,65)],
        [(0,3),(53,-15),(98,13),(153,-5),(199,8)],
        [(0,-26),(53,-45),(103,-29),(154,0),(64,43)],
        [(36,30),(80,-6),(101,-54),(122,4),(150,46)],
        [(0,-48),(61,-30),(117,-14),(151,31),(185,77)],
        [(12,34),(69,18),(112,-33),(122,14),(175,37)],
        [(0,-47),(5,-3),(68,-3),(132,13),(174,59)]]
    idx=[0,1,2,3,4,5,6,7,8,9,4,6,2,1,8,5,2,9,4,3,6,7,8,3,6,1,7,7,8,2][index]
    p=np.asarray(routes[idx],float)
    if index>=10 and index%3==0:
        p[:,0]=202-p[:,0]
    if index>=10 and index%2==0:
        p[:,1]*=-1
    p+=rng.uniform(-7,7,p.shape)
    p-=np.mean([p.max(0),p.min(0)],axis=0)
    p+=np.array([x,y])
    edges=[(0,1),(1,2),(2,3),(3,4)]
    if idx==5: edges[-1]=(1,4)
    if idx==6: edges[2]=(1,3)
    if idx==8: edges[1]=(1,3)
    for a,b in edges:
        line(*p[a],*p[b],1.6)
    for j,(u,v) in enumerate(p):
        r=[22,16,19,13,20][(j+index)%5]
        sides=(index+2*j)%5+4
        phi=rng.uniform(0,2*np.pi)
        ax.add_patch(RegularPolygon((u,v),sides,radius=r,orientation=phi,fc="white",ec="black",lw=.9,zorder=5))
        for k in range(0,sides,2):
            angle=phi+k*2*np.pi/sides
            line(u,v,u-r*np.sin(angle),v+r*np.cos(angle),1.1,z=6)
        ax.add_patch(Circle((u,v),r*.25,fc="white" if j%2 else "#222222",ec="black",lw=.8,zorder=7))


for row,yy in enumerate([1115,1298,1547,1713,1967,2164]):
    for col,xx in enumerate([282,729,1154,1578,2018]):
        graph([143,594,1015,1438,1865][col],yy,5*row+col)
        vals=examples[row][col]
        label(xx,yy,"\n".join(f"{name} {value:.3f}" for name,value in zip(("奖励","偏差","质量","成本"),vals)),20.6,"left",linespacing=1.34)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

