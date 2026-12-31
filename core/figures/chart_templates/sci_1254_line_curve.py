import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Circle, Ellipse, Rectangle, FancyBboxPatch, FancyArrowPatch
from matplotlib.colors import to_rgb, to_hex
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
rng=np.random.default_rng(879)
s=.3
fig=plt.figure(figsize=(13.2,13.2))
ax=fig.add_axes([0,0,1,1],xlim=(0,3168),ylim=(3168,0))
ax.axis('off')
palette=['#ffba44','#bed283','#6ec8bf','#17633e','#e80c11','#294590','#ff9b07','#c33262','#1daedb','#8a3989','#7b9523','#b73520','#398a87','#383076','#c99327']
theme=os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS')
if theme:
    p=get_palette('auto')
    palette=[p[i%len(p)] for i in range(len(palette))]
gold,lime,cyan,green,red,blue,orange,pink,sky,purple,olive,rust,teal,navy,ochre=palette
def tint(c,k):
    return to_hex(1-(1-np.array(to_rgb(c)))*k)
ice,cream,mint,rose=['#dff1f5','#fef3e3','#f6f8ed','#fce7e7'] if not theme else [tint(c,.25) for c in (blue,gold,lime,red)]
def T(x,y,t,n=44,c='k',r=0,h='center',bold=False):
    ax.text(x,y,t,fontsize=n*s,color=c,rotation=r,ha=h,va='center',weight='bold' if bold else 'normal',zorder=12)
def L(x,y,X,Y,c='k',w=3,d='-',clip=None):
    line,=ax.plot([x,X],[y,Y],c=c,lw=w*s,ls=d,zorder=3,solid_capstyle='round')
    if clip is not None: line.set_clip_path(clip)
def shape(obj,clip=None):
    ax.add_patch(obj)
    if clip is not None: obj.set_clip_path(clip)
    return obj
def rect(x,y,w,h,c,edge='none',lw=3,r=0,d='-',clip=None,z=1):
    return shape(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',fc=c,ec=edge,lw=lw*s,ls=d,zorder=z),clip)
def dot(x,y,r,c,edge='none',lw=2,clip=None,z=4):
    return shape(Circle((x,y),r,fc=c,ec=edge,lw=lw*s,zorder=z),clip)
def bead(x,y,r=18,c=gold,clip=None):
    dot(x,y,r,c,to_hex(np.array(to_rgb(c))*[1,.89,.72]),2,clip)
    dot(x-r*.17,y-r*.47,r*.32,tint(c,.76),clip=clip)
    dot(x-r*.44,y-r*.09,r*.15,tint(c,.75),clip=clip)
def black(x,y,r=14,clip=None):
    dot(x,y,r,'black',clip=clip,z=6)
    dot(x,y,r*.48,'#48494c',clip=clip,z=7)
def solvent(x,y,a=30,w=80):
    shape(Ellipse((x,y),w,w*.51,angle=a,fc=cyan,ec=tint(teal,.8),lw=1.3,zorder=4))
def arrow(x,y,X,Y,bend=0,w=3,c='k',size=20,d='-',clip=None):
    shape(FancyArrowPatch((x,y),(X,Y),connectionstyle=f'arc3,rad={bend}',arrowstyle=f'Simple,tail_width={w*s},head_width={size*s*.8},head_length={size*s}',mutation_scale=1,fc=c,ec='none',zorder=9,shrinkA=0,shrinkB=0),clip)
def curve(x,y,c,w=3,noise=0,clip=None):
    u=np.linspace(x[0],x[-1],max(100,int(x[-1]-x[0])))
    v=PchipInterpolator(x,y)(u)
    if noise: v+=np.interp(u,u[::4],rng.normal(0,noise,len(u[::4])))
    line,=ax.plot(u,v,c=c,lw=w*s,zorder=5)
    if clip is not None: line.set_clip_path(clip)

# 储钙机理
for x,t,c,rad in zip([110,1167,2220],['嵌入机理','转化机理','配位机理'],[cream,mint,rose],[80,90,126]):
    rect(x,6,927,86,'#f1f1f1','#555',3,d=(0,(2,5)))
    T(x+464,46,t,60)
    rect(x,119,938,1145,c,r=rad)
for x,y,X,Y in [(568,312,320,483),(568,312,822,525),(1776,319,1538,424),(1776,319,1831,460),(2877,314,2525,455),(2877,314,2945,505)]:
    L(x,y,X,Y,w=9,d=(0,(.9,.65)))
a,b,f=[dot(x,y,r,ice,'#201c20',7,z=3) for x,y,r in [(544,831,413),(1636,825,414),(2696,837,418)]]
for i,x in enumerate([270,567,863,1425,1793,2527,2905]):
    mask=dot(x,277,104,ice,'black',3,z=2)
    if i in [0,1,3,5]: arrow(x+105,273,[465,762,0,1686,0,2796][i],273,w=14,size=61)
    if i<3:
        for j in range(4):
            for k in range(-4,5):
                bead(x+k*29+11*(j%2),199+j*52,14,gold,mask)
                if j<3 and (i==2 or (i==1 and abs(k)>=2)):
                    bead(x+k*30,225+j*52,10,lime,mask)
        if i==1:
            for X,Y in [(543,224),(570,277)]:
                L(X,Y,X+58,Y,w=3,d=(0,(2,2)))
                arrow(X+15,Y,X,Y,size=15)
    elif i==3:
        for k in range(-3,4):
            for j in range(-4,5):
                bead(x+k*26,270+j*(29 if k%2 else 48)+(14 if k%2 else -12),14,teal if k%2 else green,mask)
    elif i==4:
        for j in range(-4,5):
            for k in range(-4,5):
                if abs(j)<=1 or abs(k)<=1:
                    bead(x+k*23,275+j*23,10,green if (k+j)%2 else lime,mask)
        for u,v in [(0,0),(22,-22),(-22,-22),(22,22),(-22,22),(52,59),(-52,59),(52,-59),(-52,-59)]:
            bead(x+u,276+v,14,teal,mask)
    else:
        for X,Y,U,V in [(-120,-35,30,114),(-57,-116,120,-41),(80,-102,-45,34),(-45,34,-94,100)]:
            shape(FancyArrowPatch((x+X,277+Y),(x+U,277+V),connectionstyle='arc3,rad=-.44',arrowstyle='-',lw=2,ec=tint(gold,.76),zorder=3),mask)
        for dx,dy in [(-76,-34),(-48,-62),(-26,-50),(8,-68),(-12,-91),(51,-49),(85,-12),(36,-4),(-84,6),(-57,56),(9,86),(32,56),(-13,38),(-7,-35),(13,-25),(-48,-25),(14,2)]:
            L(x+dx,277+dy,x+dx-9,294+dy,tint(gold,.8),5,clip=mask)
            bead(x+dx,277+dy,8,gold if i==5 else rust,mask)
            if i==6: bead(x+dx+9,281+dy,7,lime,mask)
for x,y in [(568,313),(1776,319),(2877,307)]:
    for r,c in [(30,'#222125'),(16,'white'),(14,red),(12,'white'),(10,rust)]: dot(x,y,r,c,z=8)
for x,y,t in [(255,422,'$M_x Z$'),(898,420,'$A_y M_r Z$'),(1407,424,'MX'),(1920,402,'$A_y X+M$'),(2463,402,'M'),(3031,400,'$M^{x+} A^{x-}$')]: T(x,y,t)
rect(218,600,18,469,'#bcbec2',r=7)
for y in [630,828,1031]:
    for i in range(11): bead(254+i*27.8,y+i%2*24,18.5)
for x,y in [(354,736),(753,752),(399,973)]: bead(x,y,32,lime)
for x,y,ang in [(444,729,58),(723,674,58),(811,678,-30),(663,773,-30),(840,749,-30),(1963,723,32),(1830,773,-60),(1885,879,60),(1988,852,7)]: solvent(x,y,ang)
for x,y,X,Y in [(581,638,516,713),(842,886,811,821),(571,1070,521,991),(1524,605,1540,676),(1882,696,1903,766),(1760,1002,1764,1074),(2821,601,2808,694),(2990,822,3006,913),(2538,1006,2531,1073)]:
    arrow(x,y,X,Y,-.58 if x not in [2990,2538] else .55)
for x,y,X,Y in [(367,934,332,892),(405,932,423,882),(360,980,310,999),(441,961,492,1009)]:
    arrow(x,y,X,Y,.32 if X<x else -.32,2.7,red,16)
T(561,558,'溶剂共嵌入')
T(748,951,'去溶剂化\n能量高')
T(566,1146,'强静电\n相互作用')
rect(1305,614,18,470,'#bcbec2',r=8,clip=b)
for j in range(8):
    for i in range(4): bead(1342+i*32,636+j*58+(-1)**i*rng.uniform(-18,15),18,gold,b)
for j in range(20):
    for i in range(5):
        if rng.random()<.83: black(1336+i*28+rng.uniform(-10,10),627+j*23+rng.uniform(-8,8),14,b)
for x,y in [(1890,805),(1924,821),(1943,791),(1979,795),(1614,1013),(1699,1035),(1498,1067),(1530,1094),(1613,1106),(1651,1094),(1580,1199),(1615,1199),(1652,1197),(1690,1197),(1766,1167),(1792,1146),(1818,1123),(1844,1099)]: bead(x,y)
for x,y in [(1660,1012),(1571,1115),(1729,1187)]: bead(x,y,26,lime)
arrow(1597,777,1502,770,.87,9,red,29)
arrow(1502,777,1597,784,.87,9,red,29)
T(1573,539,'可逆性\n有限')
T(1740,700,'电解液与硫\n用量比')
T(1710,917,'形成\n多硫化物')
T(2654,551,'材料利用率低')
T(2988,787,'溶解')
T(2551,979,'失去接触')
rect(2300,1071,780,151,tint(gold,.28),clip=f)
rect(2300,1216,780,50,'#bcbec2',clip=f)
for i,(x,y) in enumerate([(2397,1100),(2458,1113),(2557,1100),(2655,1127),(2727,1110),(2793,1115),(2859,1135),(2960,1118),(2531,1185),(2609,1178),(2694,1191),(2784,1193),(2874,1197),(2887,1057),(2941,939),(3051,905),(3028,732),(3015,588)]):
    col=red if i==2 else orange
    k=[.65,.37,.27,.08][i-14] if i>=14 else 1
    dot(x,y,26,tint(col,k),clip=f)
    dot(x,y,19,tint(col,k*.65),clip=f)
    dot(x+6,y+1,7,tint(col,k*.13),clip=f)
    if i<13 and i!=2:
        for a0 in np.arange(10)*np.pi/5: black(x+40*np.cos(a0),y+39*np.sin(a0),14,f)
arrow(2420,888,2844,888,w=5,size=16)
arrow(2420,888,2420,638,w=5,size=16)
curve([2422,2485,2590,2702,2780,2806,2812],[685,732,728,736,766,811,881],orange,6)
curve([2422,2485,2510,2574,2601,2610],[696,741,740,755,793,882],red,6)
T(2390,756,'电压 (V)',30,r=90)
T(2622,910,'比容量 (mAh g$^{-1}$)',30)
T(2572,669,'实测容量',35,red)
T(2758,676,'理论容量',35,orange)
arrow(2596,705,2571,748,.6)
arrow(2737,690,2700,727,.6)
rect(129,1301,3023,75,'#f1f1f1','#555',3,d=(0,(2,5)))
bead(212,1339,24)
solvent(858,1336,34,68)
black(1495,1335,21)
bead(2079,1340,27,lime)
rect(2511,1336,109,15,'#bcbec2',r=7)
for x,t in zip([260,919,1554,2130,2667],['活性材料','溶剂分子','导电炭黑','钙离子','集流体']): T(x,1338,t,h='left')
for x,y,t in zip([48,33,33,1185,1185,2276,2276],[35,1490,2445,1490,2426,1490,2426],'ABCDEFG'): T(x,y,t,56,bold=True)

# 下部各轴与读图估计的曲线。坐标使用同一版面单位。
def frame(x,y,X,Y,c):
    return rect(x,y,X-x,Y-y,tint(c,.28),'black',3)
def ticks(x,y,X,Y,labels,side=1,n=39,c='k',minor=True,inward=False):
    horizontal=y==Y
    for i in range(len(labels)*2-1):
        t=i/(2*len(labels)-2)
        a=x+t*(X-x)
        b=y+t*(Y-y)
        l=(12 if i%2==0 else 6)*side*(-1 if inward else 1)
        if minor or i%2==0: L(a,b,a if horizontal else a+l,b+l if horizontal else b,c,3)
        if not i%2 and labels[i//2]!='':
            T(a if horizontal else a+side*15,b+side*(n*.77+7) if horizontal else b,labels[i//2],n,c,h='center' if horizontal else ('left' if side>0 else 'right'))
def series(x,y,col,w=3,noise=0):
    curve(x,y,col,w,noise,mask)
cap='比容量 (mAh g$^{-1}$)'
volt='电压 (V，相对 Ca/Ca$^{2+}$)'
cycles='循环次数'
mask=frame(149,1601,976,2187,cream)
ticks(149,2187,901,2187,range(0,101,20))
ticks(149,1601,927,1601,['0.0','0.1','0.2','0.3','0.4'],-1,inward=True)
ticks(149,2138,149,1652,['-1.0','-0.5','0.0','0.5','1.0','1.5'],-1)
ticks(976,2187,976,1601,np.arange(1.5,4.6,.5))
T(570,1517,'嵌钙量 $x$  (Ca$_x$Na$_{0.5}$VPO$_{4.8}$F$_{0.7}$)')
T(542,2280,cap)
T(24,1888,'电压 (V，相对活性炭)',42,r=90)
T(1098,1892,volt,42,r=-90)
T(286,2120,'$j$ = 25 mA g$^{-1}$',34)
T(740,1640,'第十圈',28)
T(914,1640,'首圈',28)
arrow(872,1640,786,1640,w=1,size=12)
arrow(642,1742,857,1665,w=2,c=sky,size=16)
arrow(626,1928,793,2066,w=2,c=pink,size=16)
T(762,1746,'脱钙',31,sky,21)
T(742,1980,'嵌钙',31,pink,-40)
series([149,165,271,379,628,692,733],[1700,1712,1773,1862,1998,2054,2138],rust,2)
cm=plt.get_cmap(os.environ['NMA_FIG_CMAP']) if os.getenv('NMA_FIG_CMAP') else None
for i in range(10):
    t=i/9
    c=cm(.1+.8*t) if cm else np.array(to_rgb(rust))*(1-t)+np.array(to_rgb(sky))*t
    series([149,214,346,420,540,660,853-20*t],np.array([2017,1931,1871,1835,1768,1713,1652])-t*np.array([9,6,4,3,5,4,0]),c,2)
    series([149,163,302,427,689-4*t,751-9*t,794-15*t],[1660,1673,1744,1850,1997,2057,2138],c,1.6)
L(149,2002,149,2111,sky,2)
mask=frame(1342,1604,2079,2197,mint)
for y in [1604,2197]: ticks(1342,y,2079,y,range(0,1001,200) if y==2197 else ['']*6,1 if y==2197 else -1,inward=True)
for x in [1342,2079]: ticks(x,2143,x,1604,np.arange(1,3.6,.5) if x==1342 else ['']*6,-1 if x==1342 else 1,inward=True)
T(1206,1904,volt,r=90)
T(1689,2290,cap)
for i,c in enumerate([red,blue,green]):
    y=1891+54*i
    L(1797,y,1882,y,c)
    T(1894,y,'第%d圈'%(i+1),40,h='left')
    series([1342,1346,1368,1382,1404,1440,1480,1518,1557,1562,1578,1642,1792,1966,1995,2017,2039] if not i else [1342,1347,1365,1380,1403,1450,1510,1542,1584,1632,1647,1673] if i==1 else [1342,1346,1363,1377,1404,1452,1505,1540,1588,1617],
           [[2160,2022,1826,1810,1814,1814,1813,1810,1802,1807,1792,1808,1785,1768,1758,1710,1671],[2140,2025,1824,1802,1803,1790,1763,1754,1747,1749,1742,1674],[2130,2012,1815,1800,1799,1786,1758,1747,1742,1670]][i],c,3,1.1)
    series([[1342,1352,1430,1551,1596,1629,1666,1749,1842,1897],[1342,1354,1410,1437,1530,1597,1630],[1342,1350,1393,1418,1490,1555,1582]][i],
           [[1865,1880,1900,1912,1924,1971,2002,2091,2124,2143],[1863,1893,1897,1914,1946,2100,2140],[1686,1894,1900,1922,1949,2106,2140]][i],c,3,.65)
mask=frame(2437,1564,3122,2221,rose)
for y in [1564,2221]: ticks(2450,y,3095,y,range(0,251,50) if y==2221 else ['']*6,1 if y==2221 else -1,inward=True)
for x in [2437,3122]: ticks(x,2221,x,1564,np.arange(-.5,3.6,.5) if x==2437 else ['']*9,-1 if x==2437 else 1,inward=True)
T(2326,1868,volt,r=90)
T(2786,2321,cap)
for y,t in [(1665,'正极电位'),(1945,'负极电位')]: T(2924,y,t,30,h='left')
for i,c in enumerate([navy,rust,olive,ochre,purple,teal]):
    for y in [1713+i*39,1991+i*39]:
        L(2925,y,2995,y,c,4)
        T(3004,y,'第%d圈'%(i+1),29,h='left')
    end=[2936,2866,2846,2836,2825,2809][i]
    top=[2860,2882,2856,2850,2858,2857][i]
    series([2450,2454,2464,2510,2620,2770,top-60,top],[1924,1859,1835+i,1798,1763,1746,1732,1596],c,3,.25)
    series([2450,2456,2470,2550,2660,2761,end-30,end],([1680,1738,1760,1798,1843,1884,1911,1926] if i==0 else [1600 if i==5 else 1684,1734,1756+i*3,1770+i*6,1793+i*7,1830+i*7,1870+i*2,1926]),c,3,.28)
    peak=[2,3,4,5,12,18][i]
    series([2450,2450+peak*.42,2450+peak,2450+peak*2,2585,2720,end],[2188,2054,2027 if i==5 else 2037,2127,2129+i,2131,2132],c,3,.55)
    series([2450,2463,2493,2664,top],[2135,2187,2191+i*.4,2190+i*.6,2196-i],c,3,.32)
# 长循环、库仑效率及放大窗
mask=frame(141,2462,974,3049,cream)
ticks(141,3049,974,3049,range(0,501,100))
ticks(141,3049,141,2546,range(0,151,50),-1,34)
T(21,2748,cap,40,r=90)
T(545,3137,cycles)
T(252,2975,'$j$ = 50 mA g$^{-1}$',31)
T(774,2888,'容量保持率为 90%',31)
arrow(912,2872,962,2835,w=1,size=14)
def scatter(x,y,c,r=7,fill=True,square=False):
    artist=ax.scatter(x,y,s=(r*s*2)**2,marker='s' if square else 'o',facecolor=c if fill else 'none',edgecolor=c,lw=.5,zorder=6)
    artist.set_clip_path(mask)
xx=np.arange(501)
yy=2800+6*(1-np.exp(-xx/10))+xx*.025+np.maximum(0,xx-340)*.04+4*(xx>445)+rng.normal(0,.45,501)
idx=rng.integers(201,439,32)
yy[idx]-=rng.uniform(1,8,len(idx))
scatter(142+xx*1.664,yy+3,tint(blue,.64),8,False)
scatter(143,2833,tint(blue,.64),8,False)
scatter(142+xx*1.664,yy,pink,8)
for j,c in enumerate([tint(blue,.64),pink]):
    scatter(368,2851+39*j,c,8,bool(j))
    T(412,2851+j*39,['充电','放电'][j],30,h='left')
mask=rect(345,2485,605,159,'none','#666',2)
ticks(345,2644,950,2644,range(0,501,100),n=28)
ticks(345,2604,345,2524,[90,100],-1,n=28)
T(266,2565,'效率 (%)',26,r=90)
T(653,2700,cycles,26)
eff=2531+np.sin(xx*.035)+rng.normal(0,.75,501)
eff[idx]+=rng.normal(0,7,len(idx))
eff[0]=2625
scatter(345+xx*1.21,eff,tint(sky,.78),2.6)
mask=frame(1340,2456,2077,3048,mint)
ticks(1340,3048,2077,3048,range(0,16,3),inward=True,minor=False)
ticks(1340,2994,1340,2456,range(0,1001,200),-1,34,inward=True)
L(2077,2456,2077,3048,blue)
ticks(2077,3048,2077,2456,range(0,101,20),1,39,blue,inward=True)
T(1202,2751,cap,40,r=90)
T(1716,3136,cycles)
T(2169,2752,'库仑效率 (%)',r=-90)
x=np.linspace(1340,2077,16)
scatter(x,[2485,2753,2794,2817,2829,2841,2848,2860,2873,2880,2892,2900,2903,2909,2915,2922],red,7,False)
scatter(x,[2590,2785,2821,2839,2854,2867,2870,2884,2893,2899,2907,2914,2919,2921,2927,2934],red,6)
scatter(x,[2577,2533,2533,2528,2544,2559,2545,2564,2552,2556,2540,2541,2562,2540,2532,2539],blue,6,True,True)
for i in range(2):
    scatter(1399,2931+55*i,red,7,bool(i))
    T(1450,2931+55*i,['充电','放电'][i],40,h='left')

# 配位结构及三个状态的光谱
for j,y in enumerate([2538,2903]):
    for sign in [-1,1]:
        shape(Ellipse((2438,y+sign*70),72,96,fc=tint(red if j else orange,.22),ec='none'))
        T(2438,y+sign*86,('O' if not j else ('−O' if sign<0 else 'O−')),37)
        for offset in ([0] if j else [-4,4]):
            L(2438+offset,y+sign*43,2438+offset,y+sign*65,'#29272b',4)
    for m,x in enumerate([2363,2438,2513]):
        def bond(k,scale):
            ends=np.deg2rad([k*60+30,k*60+90])
            u=x+43*scale*np.cos(ends)
            v=y+43*scale*np.sin(ends)
            L(u[0],v[0],u[1],v[1],'#29272b',4)
        for k in range(6): bond(k,1)
        for k in ([0,2,4] if m==0 else ([0,4] if j else []) if m==1 else ([0,2,4] if not j else [0,4])): bond(k,.79)
    L(2363,y+43,2363,y+63,w=4)
    T(2363,y+85,'S',37)
    L(2363,y+106,2363,y+128,w=4)
    L(2513,y-43,2513,y-82,w=4)
    for x,Y,side in [(2363,y+110,1),(2513,y-70,-1)]:
        u=np.arange(-22,23)
        ax.plot(x+u,Y-side*.011*u*u,color='#29272b',lw=1.3,zorder=4)
T(2387,2710,'+2e$^{-}$',34)
T(2480,2710,'-2e$^{-}$',34)
arrow(2431,2678,2431,2746,w=5,size=12)
arrow(2440,2746,2440,2678,w=5,size=12)
for j,(y,Y,t,c) in enumerate([(2436,2643,'初始态',teal),(2643,2845,'放电态',red),(2845,3046,'充电态',orange)]):
    mask=rect(2579,y,563,Y-y,'none','black',4,z=8)
    rect(2632,y,79,Y-y,tint(orange,.29))
    rect(3049,y,60,Y-y,tint(red,.20))
    T(2590,y+38,t,40,h='left')
    ticks(2624,y,3016,y,['']*4,side=-1,inward=True)
    ticks(2624,Y,3016,Y,['','1600','','1400'] if j==2 else ['']*4,side=1,inward=True)
    X=np.arange(2579,3144)
    V=Y-54+4*np.sin(X*.043)+rng.normal(0,1,len(X))
    for loc,height,width in [[(2652,68,7),(2668,27,8),(2686,44,7),(2791,62,6),(2803,31,13),(2960,8,5),(2997,20,9),(3074,-13,13),(3101,24,11),(3129,26,10),(3141,49,6)],[(2948,19,21),(2986,15,26),(3031,25,14),(3076,76,13),(3091,30,9),(3120,28,23)],[(2658,49,9),(2684,32,11),(2796,51,6),(2809,19,11),(2960,6,6),(2998,25,9),(3048,19,11),(3106,16,11),(3140,34,8)]][j]:
        V-=height*np.exp(-.5*((X-loc)/width)**2)
    series(X,V,c,9,[1,3,1.6][j])
T(2860,3136,'波数 (cm$^{-1}$)')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
fig.savefig(out_png,dpi=240,bbox_inches='tight',facecolor='#FFFFFF')
plt.close(fig)



