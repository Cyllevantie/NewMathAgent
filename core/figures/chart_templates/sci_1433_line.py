# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Ellipse
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

colors = ["#f8b852","#8db7da","#c380b2","#bbd153","#ffec5a","#f8f8f8","#dedbcf","#e0ddef","#f6e2c9","#e5eacb","#ddeac9","#f5796a"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = get_palette("auto")
    colors = [pal[i%len(pal)] for i in range(len(colors))]
if os.getenv("NMA_FIG_CMAP"):
    cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    for i in range(7,11):
        colors[i] = np.array(cm((i-7)/4)[:3])*.4+.6
rng = np.random.default_rng(8979)
fig = plt.figure(figsize=(13.35,18.875))
ax = fig.add_axes([0,0,1,1],xlim=(0,2670),ylim=(3775,0))
ax.axis("off")
def box(x,y,w,h,c,edge="none",lw=2,r=0,alpha=1):
    kw=dict(facecolor=c,edgecolor=edge,lw=.36*lw,alpha=alpha,zorder=1)
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",**kw) if r else Rectangle((x,y),w,h,**kw))
def t(x,y,s,size=34,ha="center",c="black",bold=False,rot=0):
    ax.text(x,y,str(s),fontsize=size*.36,ha=ha,va="center",color=c,weight="bold" if bold else "normal",rotation=rot)
def line(points,w=3,c="black",ls="-"):
    ax.plot(*zip(*points),lw=.36*w,color=c,ls=ls,solid_capstyle="round")
def seg(x,y,u,v,*args):
    line([(x,y),(u,v)],*args)
def arrow(x,y,u,v,w=5,c="black"):
    ax.arrow(x,y,u-x,v-y,width=w,head_width=w*3,head_length=w*3,length_includes_head=True,color=c,lw=0,zorder=2)

box(1,2,2668,2702,"#ecf6f5","#c9cdcc",4)
box(0,1055,1906,1648,"#f4f3f9","#cfcfcf",4)
box(0,2703,2670,1071,"#fef6fa","#bcaeae",4)
for letter,x,y in zip("ABCDEFGHI",[27,797,66,28,26,1099,1976,27,1455],[35,35,415,1100,1685,1117,446,2780,2780]):
    t(x,y,letter,55,bold=True)

# A: two abstract modules
for x in [260,544]:
    line([(x-48,118),(x-12,96)],3)
    line([(x+14,96),(x+49,118),(x+30,165),(x-30,165),(x-48,118)],3)
    t(x,95,"◇",27)
    for dx in [-30,30]:
        seg(x+dx,165,x+dx,195)
        t(x+dx,210,"○",24)
    if x==260:
        line([(125,87),(211,87),(212,118)])
        line([(308,118),(308,85)])
        ax.add_patch(Ellipse((308,63),68,45,fill=False,lw=1))
        t(308,63,"单元",21)
        line([(142,120),(185,108),(211,75),(211,40)],2,"black",":")
        line([(252,62),(281,90),(324,102),(355,90)],2,"black",":")
        line([(230,222),(230,264),(325,264),(325,293)])
        seg(230,264,230,304)
        seg(182,264,230,264)
        line([(351,190),(306,182),(270,209),(277,244),(315,272)],2,"black",":")
        for u,v in [(184,264),(230,264),(282,264),(230,318)]:
            box(u-12,v-12,24,24,"#ecf6f5")
            t(u,v,"□",23)
    else:
        seg(574,155,584,126)
        for u in [485,492]: seg(u,95,u+10,117)
        for u in [514,574]:
            seg(u,222,544,248)
            seg(u,272,544,248)
            t(u,276,"◇",24)
        box(533,236,22,24,"#ecf6f5")
        t(544,248,"＋",22)
arrow(343,165,453,165,4)
t(594,320,"（指标 01，组 1）",36)

# B: broad signal and selected narrow peaks
t(974,45,"主峰分布",39)
t(974,96,"综合信号曲线",38)
for y,s in zip([177,225,273],["通道 01","特征信号分布","（指标 01，组 1）"]):
    t(943,y,s,34)
for y in [124,260]:
    line([(1112,y-105),(1112,y),(2626,y)],4.6)
xx=np.linspace(1113,2625,3200)
signal=np.zeros_like(xx)
for x,h,width in [(1212,31,9),(1246,22,9),(1430,90,11),(1441,55,8),(1503,66,10),(1515,35,9),(1593,48,7),(1642,74,8),(1656,62,11),(1696,53,10),(1716,51,7),(1803,32,12),(1832,40,10),(1863,36,12),(1914,43,14),(1947,39,9),(1989,51,8),(2027,27,9),(2057,23,8)]:
    signal+=h*np.exp(-((xx-x)/width)**4)
for x in rng.uniform(1130,2520,130):
    signal+=rng.uniform(1,9)*np.exp(-((xx-x)/rng.uniform(3,10))**2)*(1.7 if 1750<x<2220 else .35)
signal+=17*np.exp(-((xx-1197)/17)**2)
ax.plot(xx,124-np.minimum(107,signal*rng.normal(1,.085,len(xx))),color="k",lw=1.5)
for i in range(91):
    x=1112+i*16.82
    seg(x,264,x,269 if i%5==0 else 266,4)
    if i%5==0:t(x,292,i,37)
t(1958,349,"时间（分钟）",39)
for k,(x,h,tx,ty) in enumerate([(1586,26,1583,199),(1732,16,1734,222),(1833,90,1833,149),(1888,95,1883,143),(1928,43,1920,162),(1938,49,1966,160),(2028,48,2012,158),(2033,53,2040,154),(2058,106,2078,142),(2110,33,2100,199),(2132,72,2135,159),(2220,80,2228,161)]):
    for j in range(-4,5):
        seg(x+j*2.4,260,x+j*2.4,260-h*np.exp(-abs(j/2.5)**1.5)*rng.uniform(.85,1.03),4)
    t(tx,ty,k+1 if k<11 else "7′",35)
    if k in (4,5,6,7):arrow(tx,ty+21,x,258-h,1.8)

# C: alignment statistics, with invented category identifiers
box(30,379,1873,660,"none","#a3afad",4)
for x,s,a,b in [(1096,"基础模式匹配统计",909,1282),(1595,"增强模式匹配统计",1393,1797)]:
    t(x,405,s,33)
    seg(a,435,b,435,4)
for x,s in zip([91,330,714,925,1066,1233,1406,1660],["峰号","观测模式","推定模式","次数","位置","10–11","次数","匹配区间"]):
    t(x,509,s,32)
for x,s in zip([925,1066,1233,1406],["总计","独立","包含","总计"]):t(x,462,s,32)
seg(32,534,1900,534,2)
for i,idx in enumerate([0,1,2,1,3,2,3,3,5,4,5,3]):
    y=556+42*i
    muted=idx==5
    ink="#737373" if muted else "black"
    box(575,y-21,292,42,colors[idx])
    if not muted:box(1140,y-21,204,42,colors[10])
    seg(41,y+21,1900,y+21,1.6,"#e1e1e1")
    values=[str(i+1) if muted else ("7′*" if i==11 else f"{i+1}*"),f"信号_{i+1:02d}（模式 {idx+1}）",f"[{idx+1:02d}] 类别 {idx+1}",[134,76,58,72,8,""][idx],[29,17,6,13,2,""][idx],"" if muted else "是",["—","—",20,12,13,"—",13,10,"",3,"",13][i],["—","—","组一 10–11","组一 10–11, 27–28, 35–36","组一 10–11, 43–44","—","组一 10–11, 43–44","组一 10–11","组二 737–738","组一 10–11","组三 641–642","组一 10–11, 43–44"][i]]
    for j,(x,s) in enumerate(zip([88,167,586,926,1068,1233,1406,1488],values)):
        t(x,y-2,s,29 if j==7 else 32,"left" if j in (1,2,7) else "center",ink)

# G: grouped matrix with sparse bands
for x,n in zip([2119,2174,2247,2320,2378,2452,2518,2577,2633],[1,10,20,30,40,50,60,70,80]):t(x,458,n,34)
for i,idx in enumerate([1,3,3,4,2,3,1,1,2,None,3,2,3,4,2,2,0,1,3,2,3,2,0,2,2,2,4,3,3,None,None,2,None,None,2,2,None,None,2,0,2,2,2,2,2,2,None,3,None]):
    y=498.5+37.3*(i+int(i>=8)+int(i>=25)+int(i>=45))
    t(1975,y+17,f"组-{i+1:03}",32,"left")
    box(2119,y,546,37.3,colors[7])
    if idx!=None:box(2170 if idx==0 else 2165,y,17 if idx==0 else 23,37.3,colors[idx])
    for rows,x,col in [([3,15,26],2392,3),([6,8,11,14,31,43],2295,1),([35,40],2142,3),([35],2341,1),([39],2295,3)]:
        if i in rows:box(x,y,23,37.3,colors[col])
    seg(2119,y+37.3,2665,y+37.3,1,"#919191")
for y,s,xs in [(2438,"预测类别一",[2173,2179,2292,2304,2350,2366,2384,2406]),(2495,"预测类别二",[2173,2503,2509])]:
    t(1958,y+28,s,31,"left")
    for x in xs:box(x-3,y,6,57,"black")
# D: four aligned traces
t(95,1375,"相对信号强度",37,rot=90)
t(922,1395,"（通道 04，指标 02）",32,rot=270)
for i,(base,s) in enumerate(zip([1226,1329,1463,1581],["系统一总体信号分布","总体信号特征峰","模拟信号峰","混合信号"])):
    line([(208,base-103),(208,base),(898,base)],3.5)
    for j in range(11):
        seg(208,base-10.3*j,198 if j%5==0 else 202,base-10.3*j,3)
    t(194,base-9,0,28,"right")
    if i!=1:t(185,base-98,100,29,"right")
    t(238 if i==0 else 253,[1098,1285,1399,1528][i],s,36,"left")
    if i==0:
        for x,h in zip([343,361,385,395,420,428,452,468,478,487,495,504,517,530,545,555,573,586,604,615,635,647,662,678,788],[98,87,74,61,46,32,30,71,78,31,50,85,59,63,43,46,57,43,49,24,41,33,18,13,12]):
            for _ in range(45):
                u=x+rng.normal(0,3)
                seg(u,base,u+rng.uniform(-3,1),base-h*np.exp(-.02*(u-x)**2)*rng.uniform(.48,1),.38,"#444444")
    else:
        if i<3:box(655,base-96,55,96,colors[7+i],r=25)
        for x,h in [(683+i-1,52 if i<3 else 102),(705,17 if i>1 else 0),(616,2)]:
            ax.fill([x-4,x,x+4],[base,base-h,base],color="black",zorder=2)
        t(666 if i==3 else 684,[0,1254,1390,1477][i]," abc"[i],39)
        if i==2:t(726,1425,"b′",38)
for i in range(46):
    x=208+i*15.3
    seg(x,1581,x,1594 if i%5==0 else 1588,3)
    if i%10==0:t(x,1610,10+2*i,31)
t(546,1649,"时间（分钟）",35)

# F: conceptual signal split
for p in [[(1233,1333),(1296,1291)],[(1371,1267),(1421,1267)],[(1495,1267),(1566,1267)],[(1640,1241),(1680,1213)],[(1448,1178),(1448,1227)],[(1469,1178),(1469,1227)],[(1457,1306),(1457,1355)]]:
    line(p,6)
for x,y,s,c in [(1456,1143,"△","#d8a400"),(1456,1266,"◇","#ec8600"),(1330,1265,"○","red"),(1603,1265,"○","red"),(1470,1393,"○＋","red"),(1155,1359,"输入 1","k"),(1714,1179,"输出","k")]:
    t(x,y,s,39,c=c)
line([(1205,1239),(1209,1287),(1258,1287),(1261,1336),(1311,1336),(1315,1385)],9,"k",(0,(.8,.9)))
line([(1533,1145),(1506,1194),(1550,1231),(1520,1278),(1566,1318),(1537,1364)],9,"k",(0,(.8,.9)))
for x,y,j in [(1293,1514,1),(1650,1485,2)]:
    t(x,y-74,f"分离路径 {j}",38)
    seg(x,y-43,x,y,5)
    arrow(x,y,x-90,y,6)
    t(x,y+36,["分量 1","分量 1 + 偏移量"][j-1],38)

# E: annotated bars and abstract index strip
t(104,2195,"相对信号强度",37,rot=90)
for i in range(17):
    x=965+i*52.6
    t(x,1710,"01234567890123456"[i],40)
    if i<9:
        seg(x+26,1768,x+26,1660,3,colors[1])
        arrow(x+26,1660,x-8,1660,3,colors[1])
    if i>=8:
        seg(x+28,1707 if i==8 else 1660,x+28,1770,3,colors[11])
        arrow(x+28,1770,x+60,1770,3,colors[11])
t(905,1710,"起_",38)
t(1851,1710,"_止",38)
box(1048,1685,95,57,"none",colors[2],9)
for row,base in enumerate([2134,2623]):
    box(154,[1775,2207][row],[1662,1649][row],[415,474][row],colors[8+row],r=78)
    y=[1797,2269][row]
    t(258,y,["峰 a（原始信号）","峰 b（模拟信号）"][row],36,"left")
    seg(258,y+19,560,y+19,2)
    for x,h in [(1001+row*15,272-row*120),(1142-row*7,364-row*105)]:
        box(x-39,base-h,78,h+12,colors[4],r=35,alpha=.36)
    line([(246,base-303),(246,base),(1767,base)],2.5)
    for j in range(21):
        y=base-15.15*j
        seg(246,y,226 if j%4==0 else 234,y,2)
        if j%4==0:t(218,y,j*5,32,"right")
    for j in range(121):
        x=246+j*12.675
        seg(x,base,x,base+(12 if j%5==0 else 6),2)
        if j%20==10:t(x,base+34,300+j*10,32)
    t(1730,base+32,"索引",29)
    for x in rng.uniform(250,1760,240):
        seg(x,base,x,base-rng.exponential(4.3),2)
    vals=[328,362,442,522,595,657,691,771,802,806,867,906,915,924,955,959,996,1002,1076,1111,1120,1276,1284,1301,1308,1381,1429]
    heights=[35,90,63,19,40,94,128,100,21,12,91,26,23,303,21,33,61,118,65,28,24,16,13,34,23,34,17]
    positions=[281,325,425,526,619,698,741,841,880,919,963,995,1025,1057,1090,1120,1149,1178,1230,1271,1309,1416,1460,1510,1548,1617,1676]
    for i,(val,h,tx) in enumerate(zip(vals,heights,positions)):
        x=246+(val-300)*1.2675
        seg(x,base,x,base-h,2.4)
        seg(x+1.8,base,x+1.8,base-h*.36,2)
        col=[1,11,None,None,None,1,11,None,11,1,None,2,None,None,11,1,11,1,None,1,11,1,11,11,1,None,1][i]
        if i==13 and not row:tx=1062
        if row and i==12:continue
        if row and i==13:tx=1030
        bottom=base-h-7 if row or i!=13 else base-h+52
        if col!=None:
            bottom=min(bottom,base-[45,98,0,0,0,105,135,0,170,68,0,80,0,0,61,95,140,167,0,80,72,65,91,150,76,0,62][i])
            line([(x,base-h-4),(x,base-h-23),(tx,base-h-23),(tx,bottom)],3.8,"#cdc8c7")
        label=f"{val}.{(i*7+5+row)%100:02d}"
        if col!=None and not row:label=f"{i%8+1}–{label}"
        t(tx,bottom-len(label)*8.0,label,28, c="black" if col==None else np.array(matplotlib.colors.to_rgb(colors[col]))*.74,rot=90)
# H / I: abstract node networks with coded callouts
for side in range(2):
    dx=1380*side
    dy=17*side
    def node(x,y,red=False):
        ax.add_patch(Circle((x+dx,y+dy),19,facecolor="#fef6fa",edgecolor="red" if red else "black",lw=.85))
        t(x+dx,y+dy-1,rng.integers(0,10),30)
    def pair(x,y,u,v):
        seg(x+dx,y+dy,u+dx,v+dy,2)
    def call(x,y,u,v,s):
        delta=np.array([u-x,v-y])
        d=delta/np.linalg.norm(delta)
        start=min(50/max(.01,abs(d[0])),25/max(.01,abs(d[1])))
        arrow(x+dx+d[0]*start,y+dy+d[1]*start,u+dx-d[0]*23,v+dy-d[1]*23,6.5)
        t(x+dx,y+dy,s,33)
    for j in range(4):
        node(555,2772+42*j)
    t(555+dx,2733+dy,"末",30)
    t(474+dx,2898+dy,"始",30)
    for j in range(7):
        y=2940+42*j
        pair(498,y,532,y)
        node(474,y)
        node(555,y)
    for j in range(5):
        x=589+j*42
        pair(x,3246,x,3283)
        node(x,3224)
        node(x,3305)
    for x,y in [(797,3208),(839,3206),(875,3228),(897,3266),(872,3302),(836,3324),(793,3325)]:
        node(x,y)
    off=-25 if side else 0
    for j in range(3):
        x=287+j*42+off
        pair(x,3311,x,3345)
        node(x,3368)
        if j==0 or side:node(x,3284)
    if not side:
        box(310,3265,78,37,colors[0],colors[11],2,5)
        t(349,3282,"8  3",30)
    for x,y in [(436,3219),(404,3252),(246,3284),(211,3257),(175,3240),(135,3256),(99,3288),(92,3329),(103,3370),(125,3406),(165,3418),(204,3400),(245,3377),(412,3395)]:
        node(x+(off if x<300 else 0),y)
    for j in range(5):
        y=3436+42*j
        pair(462,y,498,y)
        node(437,y)
        node(521,y)
    for j,(x,y) in enumerate([(411,3640),(409,3682),(434,3720),(479,3734),(524,3724),(548,3684),(546,3642)]):
        node(x,y,2<=j<=4)
    branch=[(585,3344),(626,3351),(610,3387),(638,3413),(679,3424),(708,3453),(736,3486),(746,3526),(706,3537),(676,3506),(656,3471),(619,3459),(585,3436),(558,3410),(518,3394)] if not side else [(585,3344),(619,3371),(587,3404),(547,3396)]
    for p in branch:node(*p)
    for j,s in enumerate(["混合样本"]+[f"组别 {k+side*3:03d}" for k in [1,2,3]]):
        t([893,2110][side],2807+dy+j*48,s,36,"left")
    for j,p in enumerate([(340,3110,474,3150),(185+off,3150,175+off,3240),(246+off,3195,246+off,3284),(486,3240,589,3305),(478,3290,585,3344),(956,3172,875,3228),(994,3334,897,3266),(962,3387,872,3302),(901,3420,836,3324),(794,3450,793,3325),(315,3723,434,3720),(670,3721,548,3684)]):
        call(*p,f"点{j+1:02d}")
    extra=[(722,2898,555,2898),(688,2944,555,2940),(323,3024,474,3024),(339,3163,436,3219),(92,3181,99,3288),(700,3148,631,3224),(255,3443,371,3368),(306,3481,412,3395),(339,3522,437,3436),(428,3350,518,3394),(596,3540,521,3478),(666,3591,656,3471)] if not side else [(655,3110,555,3150),(710,3140,715,3224),(107,3500,100,3406),(399,3347,346,3284),(706,3399,631,3305)]
    for j,p in enumerate(extra):call(*p,f"点{13+j:02d}")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


