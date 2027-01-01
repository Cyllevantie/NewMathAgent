# -*- coding: utf-8 -*-
"""各图的点位、配对值和阶梯时点按参考图估读，供版式展示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon, Ellipse
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
W,H=2917,2919
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
colors=["#0072b5","#bd3e28","#f5ebec","#d7b0ae","#e4e4ef","#acacc2","#4194c5","#cb6c5e","#066b8e","#902827","#f9b615","#d96622","#bf3834"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    p=list(get_palette("auto"))
    colors=[p[i%len(p)] for i in (0,1,2,3,4,5,0,1,0,1,2,3,4)]
if os.getenv("NMA_FIG_CMAP"):
    colors[2:6]=plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.8,.52,.62,.3])
blue,red=colors[:2]
def label(x,y,s,size=44,align="center",color="black",bold=False,rot=0):
    ax.text(x,y,s,fontsize=size*.3,ha=align,va="center",rotation=rot,color=color,
            weight="bold" if bold else "normal",zorder=10)
def line(xs,ys,c="k",w=4.5,alpha=1,dash=False,cap="butt"):
    ax.plot(xs,ys,lw=w*.3,color=c,solid_capstyle=cap,alpha=alpha,
            ls=(0,(4,4)) if dash else "-",zorder=2)
def box(x,y,w,h,c,edge="none",lw=0,r=0):
    opts=dict(fc=c,ec=edge,lw=lw*.3,zorder=2)
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",**opts)
                 if r else Rectangle((x,y),w,h,**opts))
def dot(x,y,r,c,a=1):
    ax.add_patch(Circle((x,y),r,fc=c,ec="none",alpha=a,zorder=2))
def person(x,y,i,skirt=False,k=1):
    c=colors[i]
    dot(x,y,17*k,c)
    box(x-23*k,y+22*k,46*k,68*k,c,r=11*k)
    if skirt:
        ax.add_patch(Polygon([(x-18*k,y+37*k),(x-32*k,y+105*k),(x+32*k,y+105*k),(x+18*k,y+37*k)],fc=c,zorder=2))
    for sign in (-1,1):
        a=sign*k
        line([x+10*a]*2,[y+77*k,y+157*k],c,(14 if skirt else 17)*k,cap="round")
        line([x+14*a,x+25*a,x+30*a,x+(33 if skirt else 30)*a],
             [y+28*k,y+31*k,y+40*k,y+(72 if skirt else 82)*k],c,12*k,cap="round")

for letter,x,y in zip("ABCDEFG",[3,3,988,1950,3,988,1950],[30,629,629,629,1804,1804,1804]):
    label(x,y,letter,60,"left",bold=True)
box(26,135,394,394,"white","#bcbcbc",8,40)
for x,y,i,s in [(179,164,10,0),(261,164,11,1),(140,204,11,1),(221,204,12,1),(302,204,8,0),(181,226,8,0),(260,227,10,1)]:
    person(x,y,i,s)
label(223,436,"总体样本")
label(223,482,"(N = 190)")
box(541,134,1315,95,"#7c7c7c")
label(1198,178,"第一阶段系统处理",55,color="white")
for i in range(6):
    x=541+232*i
    box(x,258,150,58,"#e5e5e5")
    label(x+75,284,f"周期 {i+1}",34)
for x,n in [(509,96),(742,174)]:
    box(x-12,303,24,130,"#ededed","#777",1.3,12)
    box(x-10.5,333,21,98,"#a23b38",r=10)
    ax.add_patch(Ellipse((x,336),21,6,fc="#bb514c",zorder=2))
    box(x-10,339,11,70,"#f4f1ea",r=2)
    box(x-15,287,30,35,"#6299ae",r=4)
    for j in range(-13,15,3):
        line([x+j]*2,[291,317],"#407d92",1)
    ax.add_patch(Ellipse((x,289),28,5,fc="#42819b",zorder=2))
    label(x,455,f"(n = {n})",42)
label(1927,372,"期末\n检测",42)
label(2203,281,"两年持续\n跟踪观察",43)
for x in range(2011,2390,26):
    box(x,353,13,17,"#222")
box(2402,335,17,52,"#222")
person(2487,183,8,False,.865)
person(2491,365,9,True,.865)
for y,name,desc,c in [(223,"稳定组","两年内状态未改变","#2c81c4"),(387,"变化组","两年内发生状态变化","#bd3e30")]:
    label(2736,y,name,46,color=c,bold=True)
    label(2736,y+52,desc,33)

# 在统一画布中按纵轴比例映射，保留各分组的水平散布。
def frame(x,top,bottom,zero,unit,ticks,title,axis,cut=True):
    line([x,x,x+746],[top,bottom,bottom])
    label(x,top-50,title,43,"left")
    label(x-113,(bottom+top)/2,axis,43,rot=90)
    for t in ticks:
        y=zero-unit*t
        line([x-12,x],[y,y])
        label(x-20,y,str(t),43,"right")
    if cut:
        line([x,x+746],[zero-3*unit]*2,dash=True)
def tick(x,b,t,n=None):
    line([x,x],[b,b+12])
    label(x,b+36,t,42)
    if n:
        label(x,b+91,f"(n = {n})",41)
# 非零散点的原始图面坐标，各组余下观测为零值。
points=[
[(321,1089),(376,1136),(339,1205),(298,1258),(305,1282),(330,1314),(328,1400)],
[(664,782),(673,797),(730,805),(754,802),(662,901),(749,901),(684,938),(746,937),(705,960),(771,985),(733,990),(745,996),(752,1015),(637,1016),(708,1033),(755,1058),(670,1075),(652,1087),(663,1092),(752,1117),(680,1137),(646,1152),(621,1180),(672,1179),(695,1176),(744,1194),(767,1195),(641,1203),(660,1211),(668,1216),(664,1219),(721,1225),(676,1247),(683,1244),(708,1271),(698,1276),(707,1282),(639,1286),(679,1298),(775,1299),(664,1311),(715,1321),(773,1322),(775,1330),(766,1373),(654,1422),(769,1450),(737,1477)],
[(1341,802),(1281,1092),(1358,1089),(1340,1136),(1314,1179),(1381,1180),(1430,1195),(1377,1205),(1392,1247),(1322,1258),(1359,1282),(1280,1299),(1419,1298),(1385,1314),(1354,1322),(1285,1373),(1435,1400),(1351,1422),(1428,1450),(1412,1477)],
[(1634,782),(1746,797),(1760,805),(1647,901),(1756,901),(1621,938),(1766,937),(1663,960),(1615,985),(1759,990),(1650,996),(1746,1016),(1763,1015),(1771,1033),(1639,1058),(1776,1075),(1753,1087),(1608,1117),(1750,1137),(1608,1152),(1661,1176),(1646,1194),(1767,1203),(1746,1211),(1684,1216),(1749,1219),(1750,1225),(1692,1244),(1623,1271),(1660,1276),(1712,1282),(1696,1286),(1757,1311),(1662,1321),(1745,1330)],
[(2270,777),(2302,797),(2366,792),(2423,890),(2280,924),(2367,925),(2304,945),(2316,974),(2290,999),(2350,997),(2322,1038),(2357,1070),(2366,1066),(2416,1094),(2329,1111),(2384,1127),(2361,1149),(2384,1153),(2314,1168),(2362,1176),(2409,1175),(2362,1189),(2296,1195),(2262,1216),(2322,1227),(2410,1244),(2280,1249),(2358,1250),(2314,1253),(2328,1264),(2266,1265),(2387,1277),(2404,1285),(2310,1294),(2299,1335),(2375,1361),(2335,1382),(2424,1408)],
[(2695,799),(2607,890),(2635,969),(2634,980),(2673,1014),(2731,1054),(2614,1067),(2753,1112),(2669,1152),(2687,1166),(2605,1183),(2674,1187),(2621,1213),(2706,1239),(2629,1279),(2596,1287),(2629,1434)]]
rng=np.random.default_rng(8679)
for i,(x,title,groups,caption,sign) in enumerate([
    (165,"各阶段的初始信号占比",["1–2","3–5"],"阶段","*"),
    (1151,"各评分组的初始信号占比",["0–2","3–5"],"评分组","***"),
    (2137,"各状态组的初始信号占比",["稳定组","变化组"],"","差异不显著")]):
    b,z,u=(1535,1497,10.01) if i==2 else (1585,1545,10.625)
    frame(x,701,b,z,u,[0,20,40,60],title,"信号占比 (%)",False)
    line([x+203,x+203,x+541,x+541],[767,743,743,767],w=3.8)
    label(x+372,717,sign,33 if i==2 else 45)
    for j in range(2):
        idx=2*i+j
        cx=x+203+338*j
        hi,q,m=[(1089,1298,1545),(782,1117,1297),(1089,1298,1545),(782,1021,1217),(777,1150,1290),(799,1122,1283)][idx]
        line([cx,cx],[hi,q],"#333")
        box(cx-84.5,q,169,z-q,colors[2+idx],"#333",4.4)
        line([cx-84,cx+84],[m,m],"#333",9)
        n=[19,77,46,50,66,30][idx]
        r=9 if i==2 else 7.5
        for px,py in points[idx]:
            dot(px,py,r,"k",.5)
        for px in rng.uniform(cx-84,cx+84,n-len(points[idx])):
            dot(px,z,r,"k",.5)
        tick(cx,b,groups[j],f"{len(points[idx])}/{n}")
    line([x,x+746],[z-3*u]*2,dash=True)
    if caption:
        label(x+372,1734,caption)

frame(165,1885,2718,2681,11.63,range(0,61,10),"连续采样中的信号占比变化","信号占比 (%)",False)
for i,(c,name) in enumerate([(blue,"稳定组"),(red,"变化组")]):
    x=607+i*149
    line([x-16,x+16],[1947]*2,c,5,.3)
    dot(x,1947,9,c,.75)
    label(x+25,1947,name,33,"left")
    box(1358+180*i,1886,35,35,c)
    label(1404+180*i,1903,name,33,"left")
    vals=([71.8,70.5,60.6,57.1,55.1,49.8,45.9,43.1,40.3,38.4,37,30.8,25.3,24.8,23.4,23.1,22,21.2,16.2,13.6,11.6,8.9]
          if i==0 else [71,60.6,38.4,34.5,33,31.4,21.2,21])
    ends=[0]*22 if i==0 else [0,19.5,0,0,22.4,0,0,53]
    for a,d in list(zip(vals,ends))+[(0,0)]*(17 if i==0 else 9):
        f=(a-68.3)/(a-d) if a>68.3 and d<68.3 else 0
        line([368+338*f,706],[2681-11.63*(a+(d-a)*f),2681-11.63*d],c,5,.3)
        if f==0:
            dot(368,2681-11.63*a,9,c,.74)
        dot(706,2681-11.63*d,9,c,.74)
line([165,911],[2646]*2,dash=True)
tick(368,2718,"初始","30/56")
tick(706,2718,"复测","3/56")
frame(1151,1885,2718,2718,10.55,[0,25,50,75],"连续采样中信号达标的样本比例","信号占比 ≥ 3% 的样本比例 (%)",False)
box(1514,2714,18,9,"white")
for i,(x,v) in enumerate([(1249,56.4),(1413,0),(1632,47.1),(1796,17.6)]):
    y=2718-v*10.55
    box(x-49,y,98,2716-y if v else 0,[blue,red][i//2])
    label(x,y-33,str(v),48)
    tick(x,2718,["初始","复测"][i%2])
label(1331,2806,"(n = 39 个样本)",41)
label(1714,2806,"(n = 17 个样本)",41)

label(2518,1806,"按复测信号占比分组的状态保持时间 (n = 56)",37)
line([2126,2126,2911],[1850,2570,2570],w=3.4)
label(1998,2211,"状态保持概率 (%)",42,rot=90)
for t in range(0,101,20):
    y=2537-6.53*t
    line([2117,2126],[y,y],w=3.4)
    label(2110,y,str(t),42,"right")
for j,t in enumerate(range(0,37,6)):
    x=2161+t*19.8
    line([x,x],[2570,2579],w=3.4)
    label(x,2600,str(t),42)
    label(x,2825,str([53,48,43,39,39,33,26][j]),38)
    label(x,2883,"0" if j else "3",38)
label(2518,2652,"自开始处理以来的时间（月）",43)
label(2126,2750,"在险样本数",39,"left")
line([2126,2126],[2791,2918],w=3.4)
for i,c in enumerate([blue,red]):
    box(2006,2816+i*56,100,21,c)
    y=2502+35*i
    line([2702,2782],[y,y],c)
    label(2795,y,["占比 < 3%","占比 ≥ 3%"][i],25,"left")
for c,events,n,end in [(blue,[1.84,2.37,4.39,4.64,5.82,6.12,6.55,6.76,10.07,11.34,13.4,15.22,16.38,17.92,24.7,28.57],53,37.8),(red,[3.07,3.45,4.58],3,4.58)]:
    times=np.array([0]+events+[end])
    probs=1-np.minimum(np.arange(len(times)),len(events))/n
    ax.step(2161+times*19.8,2537-653*probs,where="post",color=c,lw=1.32)
for x in [2640,2736,2744,2747,2755,2765,2777,2785,2807,2822,2889,2893,2901,2742]:
    y=2057 if x==2640 else 2502 if x==2742 else 2082
    line([x,x],[y-9,y+9],blue,2.3)
label(2269,2470,"风险比 26.3 (95% 置信区间 5.1–136.2)",32,"left")
label(2269,2514,"对数秩检验 $P=8.2×10^{-9}$",35,"left")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
