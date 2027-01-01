# -*- coding: utf-8 -*-
"""通用指标比较示意图。点位与走势按图估读，名称和编码均为虚构。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch, RegularPolygon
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
base = ["#0808c4","#a80403","#a446d1","#999999","#bdbdbd","#fdd762","#d33939","#58aec3"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    base = [palette[i % len(palette)] for i in range(len(base))]
blue,red,violet,gray,silver,gold,warm,cyan = base
scale = os.getenv("NMA_FIG_CMAP","").strip()
def tint(c,t):
    return 1-(1-np.array(matplotlib.colors.to_rgb(c)))*t
def tone(t):
    return plt.get_cmap(scale)(t) if scale else tint(warm,t)
W,H=1731,1894
fig=plt.figure(figsize=(W/120,H/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
def label(x,y,s,n=23,c="k",ha="center",rot=0,weight="normal",va="center"):
    ax.text(x,y,s,fontsize=n*.6,color=c,ha=ha,va=va,rotation=rot,weight=weight,zorder=9)
def box(x,y,w,h,fc="none",ec="k",lw=1.25,r=0,z=3):
    kw=dict(facecolor=fc,edgecolor=ec,linewidth=lw*.6,zorder=z)
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",**kw) if r else Rectangle((x,y),w,h,**kw))
def line(x,y,c="k",lw=1.3,ls="-",z=4):
    ax.plot(x,y,color=c,lw=lw*.6,ls=ls,zorder=z,solid_capstyle="butt")
def arrow(a,b,y,c="k"):
    ax.arrow(a,y,b-a,0,width=2.2,head_width=13,head_length=15,fc=c,ec="none",length_includes_head=True,zorder=5)
def smooth(x,y,c,lw,ls="-"):
    u=np.linspace(x[0],x[-1],220)
    line(u,PchipInterpolator(x,y)(u),c,lw,ls)
for k,y in zip("abc",[10,380,978]):
    label(0,y,k,32,ha="left",weight="bold")

# 两组数据卡和分类标记
for i in range(25):
    box(7+i*4,27+i*4,430-i*8,269-i*8,tint(gold,1-i*.013),"none",r=42,z=1)
box(7,27,430,269,lw=2.3,r=42)
for y in (81,179):
    for i in range(3):
        x=291+i*10
        v=y-i*10
        box(x,v,100,64,tint(cyan,.21),gray,1.6,5)
        box(x+3,v+3,94,58,"white",cyan,1,3)
        for p in range(7):
            for q in range(12):
                box(x+7+q*7.4,v+6+p*7.7,4.8,4.8,tint(cyan,.4+.5*((q+p)%3==0)),"none",z=3)
for y,s in zip([114,144,174],["综合数据中心","原始记录汇总","共 513 条记录"]):
    label(142,y,s)
for x,c,t in [(553,violet,"模式甲"),(681,"#595959","模式乙")]:
    for sign in [-1,1]:
        for i in range(3):
            line([x,x+sign*(25+6*i),x+sign*(50-8*i*i)],[68,77+9*i,86+20*i],lw=4)
    ax.add_patch(RegularPolygon((x,65),6,radius=28,facecolor=c,edgecolor="k",lw=2.5,zorder=6))
    label(x,149,t)
arrow(463,770,176)
label(617,210,"指标分档")
label(617,240,"（甲、乙、丙、丁）")
for x,title in [(832,"初步筛选"),(1219,"响应差异识别")]:
    label(x+90,47,title,24)
    label(x-25,164,"响应值",23,rot=90)
    label(x+90,280,"时间（单位）")
    box(x,72,div:=180,186,z=7)
    smooth(x+np.array([3,17,32,57,93,130,178]),[254,230,185,123,102,95,92], "#dadada" if x==832 else tone(.18),13)
smooth([834,849,863,896,937,1007],[253,244,234,244,251,254],warm,9)
label(990,115,"基",21,gray)
label(990,234,"甲",21,red)
for j,(peak,height) in enumerate([(1254,207),(1244,226),(1235,245)]):
    col=tone([.48,.74,1][j])
    smooth([1222,peak,peak+14,1300,1342,1398],[256,height,height+7,241+6*j,251+2*j,255],col,9)
for x,y,t,k in [(1369,117,"丁",.36),(1285,189,"丙",.53),(1316,215,"乙",.8),(1370,231,"甲",1)]:
    label(x,y,t,21,tone(k))
line([1277,1293],[244,225],lw=2.2)
line([1273,1353],[255,235],lw=2.2)
for x,b,count in [(1036,1148,54),(1426,1538,22)]:
    arrow(x,b,178)
    label((x+b)/2,131,f"{count} 条")
box(1552,118,178,119,"#e7e6e6","none",r=20)
label(1641,97,"已核验")
label(1641,161,"共 17 条")
label(1641,190,"有效记录")

# 对数散点与示例对照
box(176,399,270,498)
for i in range(8):
    y=399+i*71.1
    line([176,187],[y,y])
    label(163,y,"$10^{"+str(5-i)+"}$",26,ha="right")
label(89,648,"效应比值（乙组 / 甲组）",23,rot=90)
for y in [705,805]:
    line([177,445],[y,y],"#cdcdcd",2.3,(0,(4,4)))
points=[(339,517),(307,525),(317,610),(294,626),(304,647),(321,702),
        (275,733),(299,740),(325,746),(346,747),(367,741),(278,755),(307,758),(340,766),(300,776),(326,793),(314,815)]
names=["样本 041","记录 107","样本 009","分区 341","联合样本 006","样本 043","记录 001","分区 058","分区 063","样本 017","样本 020","样本 028","样本 032","样本 055","联合样本 003","记录 362","样本 015"]
ax.scatter(*zip(*points),s=126,c=[blue]*6+[gray]*10+[red],lw=0,zorder=6)
for i,(x,y) in zip([0,1,2,3,4,5,-1],[(342,490),(316,551),(375,600),(249,602),(320,667),(373,690),(338,844)]):
    label(x,y,names[i],22)
for a,b,t,c in [(400,697,"乙组响应减弱（35%）",blue),(710,801,"无明显变化或保持中性（59%）","k"),(809,895,"乙组响应增强（6%）",red)]:
    line([461,461],[a,b])
    label(475,(a+b)/2,t,23,c,"left")
for x,c,s in [(1197,violet,"模式甲"),(1310,"k","模式乙"),(1423,silver,"基准组")]:
    line([x,x+22],[357,357],c,2.4)
    label(x+30,357,s,22,ha="left")
for j,(x,y) in enumerate([(1038,400),(1042,656)]):
    box(x,y,228,225)
    for i,t in enumerate(["1.00","0.75","0.50","0.25","0"]):
        v=y+19+i*46.8
        label(x-10,v,t,23,ha="right")
        line([x,x+9],[v,v])
    label(945,y+112,"归一化累计值",23,rot=90)
    for u,t in zip([x+47,x+119,x+191],["低档","中档","高档"]):
        line([u,u],[y+217,y+225])
        if j: label(u,905,t,21)
    xs=np.array([11,47,83,119,155,217])+x
    data=([[24,134,194,197,199,199],[19,20,19,29,197,199]],
          [[20,22,195,194,197,191],[18,186,192,194,197,197]])[j]
    for c,v in zip([violet,"k"],data):
        ys=y+np.array(v)
        line(xs,ys,c,2.4)
        ax.scatter(xs,ys,s=80,edgecolors=c,facecolors="none",lw=1.4,zorder=7)
        p=1 if j else 3
        ax.scatter(xs[p],ys[p],s=81,color=c,lw=0,zorder=7)
    arrow(*((1108,1074,768) if j else (1080,1174,513)),"#d1cfd0")
    label(1147 if j else 1118,766 if j else 482,"效应\n大小",22)
    x0=1459
    top=396+j*258
    box(x0,top,230,226,z=6)
    label(1468,top+20,["低档输入","高档输入"][j],22,ha="left")
    label(1368,top+111,"响应值",23,rot=90)
    label(1709,top+112,names[1 if j==0 else -1],22,blue if not j else red,rot=-90)
    for i,t in enumerate(["0.01","0.1","1"]):
        h=top+226-91*i
        label(1447,h,t,23,ha="right")
        for m in range(1,10):
            yy=h-91*np.log10(m)
            if yy>=top: line([1459,1466],[yy,yy],lw=1)
    for i in range(4):
        u=1459+i*76.4
        line([u,u],[top+218,top+226])
        if j: label(u,901,str(i*2),23)
    xx=[1460,1467,1493,1510,1547,1580,1625,1688]
    yy=np.array([191,183,142,119,79,69,64,62] if not j else [178,184,149,124,80,70,65,63])+top
    smooth(xx,yy,"#b5b5b5",3.8)
    smooth(xx,yy+[0,0,0,2,2,1,0,0],violet if j else "k",3.7,(0,(2.8,2.5)))
    line([1460,1467,1478,1491,1500,1506,1518,1555,1567,1584,1613,1645,1670,1687],
         [819,826,818,803,791,781,828,833,833,833,834,835,833,830] if j else [583,580,561,549,576,601,606,606,610,606,609,609,606,598],
         "k" if j else violet,3.7,(0,(2.8,2.5)))
label(1156,942,"输入等级")
label(1573,942,"时间（单位）")

# 三块离散矩阵，每列代表一个虚构指标
for y,t in [(989,"已知相关模块"),(1019,"按模式变化划分"),(1049,"对应的指标组")]:
    label(316,y,t,22)
line([206,429],[1072,1072],lw=2.3)
for x,y,c,t in [(816,1003,silver,"在无明显变化或中性组中出现"),(1329,982,blue,"仅在响应减弱组中出现"),(1329,1024,red,"仅在响应增强组中出现")]:
    box(x,y,30,32,c,"none")
    label(x+41,y+16,t,22,ha="left")
for x,t,c in [(237,"甲类",violet),(357,"乙类 004","k"),(1089,"其他相关模块","k")]:
    label(x,1093,t,23,c)
blocks=[
    [[47,50,51],[35,42,46,48,49,50,51],[33,49,50,51],[32,36,46,48,50,51],[37,38,41,45,48,49,51],[34,45,46,47,48,51]],
    [[20,26,34,39,50,51],[9,11,14,17,21,23,48,51],[13,29,32,40,51],[22,43,44,47,50,51],[19,24,40,44,46,47,49,50,51],[33,42,45,49,50,51],[15,16,30,42,43,44,48,49,50,51],[2+16,25,27,28,31,35,39,47,48,49,50,51],[37,38,41,45,48,49,51],[10,12,36,48,50]],
    [[43,44,47,50,51]]]
special=[[],[0,2,3,5],[7],[1,8],[],[4,6]]
groups=[(211,265,2),(294,420,5),(446,1730,52)]
for j,(top,bottom) in enumerate([(1116,1262),(1294,1535),(1567,1594)]):
    rows=blocks[j]
    dy=(bottom-top)/len(rows)
    for l,r,n in groups:
        dx=(r-l)/n
        box(l,top,r-l,bottom-top,z=7)
        for i,cols in enumerate(rows):
            if n==2:
                y=top+dy*(i+.5)
                label(189,y,names[[0,6,16][j]+i],20,[blue,"k",red][j],ha="right")
                line([200,211],[y,y])
                continue
            if n==5:
                cols=[0] if i in [[0,1,3,4,5],[0,1,6,8,9],[]][j] else ([2] if j==1 and i==7 else [])
            for k in cols:
                box(l+k*dx,top+i*dy,dx+.14,dy+.14,silver,"none")
            if n==52 and j==0:
                for k in special[i]:
                    box(l+3+k*dx,top+i*dy,dx+.12,dy+.1,blue,"none")
        if j==2:
            for k in range(n):
                u=l+dx*(k+.5)
                line([u,u],[1594,1605])
                title=["偏差项","基准项（分区九）"][k] if n==2 else (["综合稳定性评价指标","区域差异系数","周期波动指数","分组差值","基线修正项"][k] if n==5 else ["项","系数","组","分区","指标","变化指数","偏差项","偏差项","偏差项","组件","基准值","特征值","模块","模块","分组","综合信号变化评价指标","分区项","周期差异系数","周期差异系数","全局稳定性评价值","关联指标","分类项","分类项","区域值","分组","综合偏差指数","组别","模型","特征项","特征项","响应系数","基准参考值","综合稳定性评价指标","模块","分组","系数","校正值","项","组","分区值","模式项","指标","模式项","组别","区域值","指标","分类项","模式项","综合变化值","模式项","模式项","指数"][k]+f" {k+1:02}")
                label(u,1616,title,20,rot=90,va="top")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
