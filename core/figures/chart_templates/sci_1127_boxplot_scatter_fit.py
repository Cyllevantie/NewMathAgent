# -*- coding: utf-8 -*-
"""各面板统计量及样本点均按参考图估读，仅用于演示排版。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Wedge
from matplotlib.colors import to_rgb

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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.18), cmap(.73)
    return "#a06c9c", "#7fb473"

colors = _resolve_colors()
W, H = 2167, 1681
fig = plt.figure(figsize=(W/120,H/120))
ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
ax.axis("off")
def label(x,y,s,size=24,angle=0,align="center",**kw):
    ax.text(x,y,s,fontsize=.6*size,rotation=angle,ha=align,va="center",
            rotation_mode="anchor",linespacing=1.14,zorder=8,**kw)

def line(x,y,width=1.3,c="k",style="-",z=1):
    ax.plot(x,y,lw=.6*width,color=c,ls=style,solid_capstyle="butt",zorder=z)

def box(x,y,w,h,c,edge="k",lw=1.25):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=.6*lw,zorder=2))

def scale_y(x,top,base,zero,step,inc,n,title,tx,fs=23):
    line([x,x],[top,base])
    for i in range(n):
        y = zero-i*step
        line([x-10,x],[y,y])
        label(x-20,y,f"{i*inc:,}",24,0,"right")
    label(tx,(top+base)/2,title,fs,90)

for letter,(x,y) in zip("abcdefghijk",[(0,13),(319,13),(986,13),(1587,13),(0,606),(690,606),(1342,606),(1924,606),(690,1184),(1157,1184),(1582,1184)]):
    label(x,y,letter,33,0,"left",weight="bold",family="DejaVu Sans")

# 以统一画布单位记录估读的上四分位、中位、下四分位、两种标记的点位。
def panel(x,end,top,zero,step,inc,n,tx,title,unit,a,b,w,p,py,diam,pair):
    base = 453 if top<500 else 1022
    label((a+b)/2,45 if top<500 else 633,title)
    scale_y(x,top,base,zero,step,inc,n,unit,tx)
    line([x,end],[base,base])
    line([a,a,b,b],[py+9,py,py,py+9])
    label((a+b)/2,py-17,p)
    for cx,group,col,(q1,med,q3,up,down) in zip([a,b],["未达标组","达标组"],colors,pair):
        line([cx,cx],[base,base+10])
        label(cx+5,base+25,group,23,45,"right")
        line([cx,cx],[min(up+down),max(up+down)])
        box(cx-w/2,q1,w,q3-q1,col)
        line([cx-w/2,cx+w/2],[med,med],2.3,z=3)
        for points,symbol in [(up,"^"),(down,"v")]:
            ax.scatter(np.full(len(points),cx),points,s=(diam*.6)**2,marker=symbol,
                       facecolor="white" if diam>10 else "k",edgecolors="k",
                       linewidth=.65 if diam>10 else .36,zorder=4)

panel(108,246,93,431,89.8,5,4,31,"总负荷\n ","总负荷",146,208,44,"0.14",131,7,[
 (352,406,411,[324,329,374,405,413],[408,427]),
 (323,342,381,[172,288,303,317,327,334,337,341,358,385,418],[366,380,413])])
panel(412,548,100,431,99.8,20,4,333,"单元甲\n样本（方法一）","绝对占比",449,511,43,"0.027",125,7,[
 (375,383,415,[351,372,377,380,410,419],[384,427]),
 (286,352,383,[176,276,282,325,342,361,370,379,395,418],[230,288,349,355,393,408])])
panel(746,918,102,443,69.8,25,5,657,"指标乙\n样本（方法二）","占参照单元的百分比",793,872,46,"0.524",125,19,[
 (231,271,316,[170,240,247,305,329,342],[187,283]),
 (217,251,276,[181,187,194,203,234,238,240,243,247,265,289],[170,213,276,291,335,355])])
panel(1077,1212,99,431,70.7,5,5,998,"组合指标丙$^{+}$\n样本（方法一）","绝对占比",1114,1175,43,"0.076",136,7,[
 (387,402,423,[348,373,402,422],[401,426,428]),
 (305,373,398,[177,217,302,367,375,384,392,394,409,419,422],[303,307,356,366,410,424])])
panel(1370,1548,103,434,100.8,30,4,1294,"组合指标丙$^{+}$\n样本（方法二）","占目标单元的百分比",1425,1506,47,"0.026",135,19,[
 (414,429,431,[365,393,424,426,428],[412,427]),
 (296,368,408,[181,191,241,255,274,308,348,364,394,401,424,428],[334,351,377,383,386,402,426])])
panel(1693,1854,95,435,40.15,50,8,1598,"评分一\n样本（方法三）","综合评分",1743,1817,36,"0.080",146,18,[
 (318,351,369,[221,242,261,309,322,342,350,358,366,374,426],[429]),
 (208,299,351,[198,196,193,221,333,340,346,398],[188,236,276,308,316,348,409,429])])
panel(1986,2166,95,435,55.2,50,6,1892,"评分二\n样本（方法三）","综合评分",2031,2114,36,"0.0536",117,18,[
 (427,435,436,[364,419,420,431,432],[429]),
 (374,422,436,[199,331,365,381,409,414,431],[280,363,407,418,429])])
panel(823,1000,690,1004,69.8,250,5,711,"指标丁\n输出信号","信号浓度（单位/毫升）",874,952,38,"0.0245",724,19,[
 (967,976,986,[966,980,984,988],[958,981]),
 (821,892,967,[765,823,878,889,909,980],[786,792,953,974,981])])
panel(1137,1314,685,1004,102,50,4,1045,"指标戊\n输出信号","信号浓度（单位/毫升）",1191,1268,37,"0.005",717,19,[
 (981,986,994,[953,974,981,996],[991]),
 (888,941,967,[767,813,883,929,935,941,967,973],[853,896,946,954,975,992])])
panel(1432,1568,693,998,75.4,10,4,1352,"单元己\n样本（方法一）","绝对占比",1469,1530,43,"0.039",711,7,[
 (955,980,986,[924,947,962,981,986],[981,997]),
 (866,941,975,[744,835,868,877,879,947,950,963,972,975,981,985],[766,857,935,951,978,986])])
panel(1723,1905,695,1004,43.8,500,7,1610,"指标庚\n样本（方法三）","每10个区域的庚类单元数",1776,1853,39,"0.084",699,23,[
 (1001,1003,1004,[931,961,992,1000,1002],[999]),
 (944,998,1004,[758,789,872,948,981,993,998,1001],[774,866,940,960,994,999])])
panel(2016,2151,693,996,70.7,5,5,1938,"单元辛\n样本（方法一）","绝对占比",2053,2114,43,"0.012",714,7,[
 (987,993,994,[979,990,993],[981,996]),
 (913,978,987,[766,902,911,914,929,978,981,987,992,994],[746,970,983,986])])

# 横向箱线图，横轴为对数刻度。
label(414,623,"样本（方法一）")
line([166,166,662],[636,1534,1534])
for j,v in enumerate(["0.001","0.01","0.1","1","10","100","1,000","10,000"]):
    x=166+70.85*j
    line([x,x],[1534,1546])
    label(x+4,1562,v,23,45,"right")
for start,end,name in [(681,828,"单元己"),(876,1115,"单元甲一类"),(1262,1506,"单元甲二类")]:
    line([52,35,35,52],[start,start,end,end])
    label(12,(start+end)/2,name,22,90)
rows = [
 (685,519,"0.0002",(429,437,440,[380,427,433,433,437,440,440,456]),(434,458,469,[379,421,428,432,440,441,445,455,461,462,468,469,479,486,497])),
 (782,518,"0.026",(403,429,445,[377,402,406,424,432,440,446,446]),(455,470,480,[398,433,447,451,465,465,470,471,472,474,475,478,479,482,483,490,498])),
 (878,573,"0.12",(303,383,431,[302,305,349,399,401,436,439,445]),(438,462,485,[382,389,396,434,446,448,449,457,464,467,469,474,488,495,509,542])),
 (975,519,"0.005",(323,324,324,[323,325,374,377,398]),(372,402,440,[307,336,368,371,374,375,392,399,404,415,419,428,444,450,450,482])),
 (1071,557,"0.005",(458,462,475,[429,458,459,460,465,471,477,485]),(461,480,502,[439,440,455,460,461,464,468,479,480,481,494,497,503,504,510,523,527])),
 (1167,498,"0.0027",(378,419,434,[366,376,380,415,423,435,435,463]),(425,440,460,[388,411,421,425,426,433,435,438,440,441,445,455,462,465,467])),
 (1264,456,"0.0006",(370,374,379,[322,363,365,373,397]),(380,398,416,[321,370,378,381,385,397,398,399,403,405,413,417,418,422,435])),
 (1360,504,"0.0017",(345,355,380,[296,344,349,355,357,379,380,402]),(406,413,439,[345,351,375,405,406,407,408,410,415,417,418,444,478,478,485])),
 (1457,478,"0.0221",(310,356,378,[231,294,334,348,362,362,382,382]),(367,394,420,[308,342,362,366,369,379,384,392,395,400,403,413,422,454,458,460]))]
for i,(y,b,p,*samples) in enumerate(rows):
    label(152,y+29,"指标%02d"%(i+1),23,0,"right",style="italic")
    line([b,b],[y-5,y+48])
    label(b+12,y+21,p,24,0,"left")
    for k,(left,mid,right,pts) in enumerate(samples):
        cy=y+39*k
        edge=np.array(to_rgb(colors[k]))*.55+.22
        line([min(pts),max(pts)],[cy,cy],1.6,edge)
        for x in [min(pts),max(pts)]:
            line([x,x],[cy-10,cy+10],1.6,edge)
        box(left,cy-19,right-left,38,colors[k],edge)
        line([mid,mid],[cy-19,cy+19],1.5,edge,z=3)
        used=[]
        for x in pts:
            dy=next(t for t in [0,-6,6,-12,12,-17,17] if all(abs(x-px)>=6 or abs(t-py)>=5 for px,py in used))
            used.append((x,dy))
        ax.scatter(pts,[cy+t for _,t in used],s=12,color=np.maximum(0,np.array(to_rgb(colors[k]))-.17),edgecolor=edge,lw=.4,zorder=5)
for x,col,t in zip([236,419],colors,["未达标组","达标组"]):
    box(x,1633,16,21,col,"#777777")
    label(x+28,1643,t,24,0,"left")

# 散点和置信带
label(938,1204,"局部结构")
scale_y(830,1227,1589,1589,120.6,1000,4,"每10个区域的丙类单元数",711)
line([830,1046],[1589,1589])
for i in range(4):
    x=830+72*i
    line([x,x],[1589,1602])
    label(x,1623,f"{1000*i:,}",22)
label(938,1666,"每10个区域的庚类单元数",22)
ax.scatter([830,832,830,832,845,861,862,879,879,1016,1029],[1579,1563,1537,1492,1508,1533,1538,1465,1315,1341,1449],s=19,color="k")
u=np.linspace(0,1,150)
center=1521-147*u
spread=56*np.sqrt(1+6.2*(u-.27)**2)
line(830+199*u,center,2)
for sign in [-1,1]:
    line(830+199*u,center+sign*spread,2,style=":")
label(921,1549,"秩相关 $r$ = 0.79\n$P$ = 0.005",23,0,"left")

label(1387,1220,"指标丙\n样本（方法三）")
scale_y(1288,1258,1589,1589,110.3,1000,4,"每10个区域的丙类单元数",1170)
line([1288,1488],[1589,1589])
line([1345,1345,1430,1430],[1305,1296,1296,1305])
label(1387,1279,"0.0098")
for x,h,s,pts in [(1345,26,"无结构",[1475,1492,1541,1558,1571,1578,1587]),(1430,73,"有结构",[1338,1362,1461,1475,1500,1515,1538,1565,1579])]:
    box(x-28,1589-h,56,h,"none","k",1)
    line([x,x],[1589,1601])
    label(x,1622,s)
    ax.scatter([x]*len(pts),pts,color="k",s=15,zorder=5)
ax.scatter([1319,1319,1319,1332,1332,1332,1338,1357,1357,1357,1357,1357,1351,1357,1370,1370,1370,1418,1442],
           [1553,1568,1589,1536,1574,1582,1516,1469,1541,1554,1571,1578,1517,1585,1553,1573,1589,1542,1542],s=15,color="k",zorder=5)

def tint(c,f):
    return np.array(to_rgb(c))*(1-f)+f
theta=-90
for frac,c in zip([32.7,34.7,28.6,4],[tint(colors[1],.46),colors[1],tint(colors[0],.16),colors[0]]):
    ax.add_patch(Wedge((1823,1388),187,theta,theta+frac*3.6,facecolor=c,edgecolor="black",linewidth=.8))
    theta+=frac*3.6
for x,y,t in [(1796,1170,"未达标组\n有结构"),(1803,1233,"4%"),(1901,1328,"32.7%\n达标组\n有结构"),(1823,1488,"34.7%\n达标组\n无结构"),(1720,1345,"28.6%\n未达标组\n无结构")]:
    label(x,y,t,23,color=(0,0,0,.7))
label(1823,1618,"$P$ = 0.012\n($n$ = 49)")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

