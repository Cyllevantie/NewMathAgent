# -*- coding: utf-8 -*-
"""多工况信号对比。各矩阵、柱高和误差为按原图色标及坐标估读的示意数据。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from matplotlib.colors import LinearSegmentedColormap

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
colors = ['#a8a9ad','#8c211e','#ce7028','#1b7da3','#221e20']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(5)]
theme=os.getenv("NMA_FIG_CMAP","").strip()
def scale(lo,hi,stops):
    ramp=plt.get_cmap(theme) if theme else LinearSegmentedColormap.from_list("signal", [((x-lo)/(hi-lo),c) for x,c in stops])
    return lambda x:ramp(np.clip((x-lo)/(hi-lo),0,1))
a=scale(-2.5,7.5,[(-2.5,'#bab8d6'),(0,'white'),(2.5,'#e6afa3'),(5,'#be6551'),(7.5,'#8a0e10')])
b=scale(-1.9,3.6,[(-1.9,'#a4a4d2'),(0,'white'),(1,'#fbc7b8'),(2,'#f79076'),(3,'#db4528'),(3.6,'#c91a26')])
d=scale(-2.8,1.5,[(-2.8,'#405ca9'),(-2,'#8085be'),(-1,'#c0bedf'),(0,'white'),(1,'#fbb7a5'),(1.5,'#f98e76')])
g=scale(0,4.5,[(0,'white'),(2,'#f8a189'),(3,'#f27c62'),(4,'#d43e25'),(4.5,'#cd1926')])
fig=plt.figure(figsize=(2909/200,3456/200))
ax=fig.add_axes([0,0,1,1],xlim=(0,2909),ylim=(3456,0))
ax.axis('off')
def txt(x,y,s,size=45,align='center',rot=0,bold=False):
    ax.text(x,y,s,ha=align,va='center',fontsize=size*.36,rotation=rot,weight='bold' if bold else 'normal')
def line(x,y,u,v,w=3,c='k'):
    ax.plot([x,u],[y,v],lw=w*.36,color=c,solid_capstyle='butt')
def rect(x,y,w,h,c):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec='none'))
def diagonal(x,y,s,size,angle):
    # 以文字末端为锚点，沿倾斜基线排版密集标签。
    p=TextPath((0,0),s,size=size)
    tr=Affine2D().translate(-p.get_extents().xmax,-size*.37).scale(1,-1).rotate_deg(angle).translate(x,y)
    ax.add_patch(PathPatch(p,transform=tr+ax.transData,fc='black',lw=0))
def legend(x,y,w,h,lo,hi,steps,f,size):
    for j in range(220):
        rect(x,y+j*h/220,w,h/220+.5,f(hi-j*(hi-lo)/220))
    for t in steps:
        v=y+h*(hi-t)/(hi-lo)
        line(x,v,x+w*.2,v,1.4,'white')
        line(x+w*.8,v,x+w,v,1.4,'white')
        txt(x+w+17,v,str(t),size,'left')
def rows(x,y,h):
    for i in range(3):
        txt(x,y+(i+.43)*h,'工况'+str(i+1).zfill(2),43,'right')
for x,y,l in [(8,30,'A'),(5,706,'B'),(6,1323,'C'),(5,2090,'D'),(5,2792,'E'),(1083,2792,'F'),(2075,2090,'G'),(2013,2792,'H')]:
    txt(x,y,l,59,'left',bold=True)
# A: 单位为色标的十分之一。
matrix=np.array([
[-13,-12,1,10,6,-22,-9,-3,-4,-15,-15,-3,10,-12,17,18,17,12,24,13,-6,16,10,-22,9,13,-11,-2,1,5,4,10,-13,-8,-18,-10,-1,-15,-24,3,-13,-11,-14,-9,-23,-13,-16,-15,-12,-20,-18,-16,-13,-16,-14,-11,-16,-11,-16,-15,-9,-15,44,-11,17,5,40,52,51,47,-1,21,45,40,30,18,8,2,28,8,-5,35,1,-8,32,38,52,18,35,19,48,31,52,28,64,51,40,7,15,13,17,-15,-5,7,-1,32,37,-2,38,-20,18,12,2,-21,-2,8,-11,-3,-12,5,10,-3,35,40,25,35,-3,44,38,17,5,40,52,51,47,38,-15,26,33,37,-16,7,25,6,6,6,14,10,17,12,-8,-2,30,28,31,28,32,27,29,24,35,33,5,27,33,30,31,30,32,28,22,29,35,32,27,31,29,30,36,25,24,17,-16,-21,-22,-14],
[-9,6,1,7,6,-21,5,-5,-20,-13,-12,-8,1,1,24,27,25,17,26,17,1,24,18,-22,3,13,-6,3,7,10,-8,13,-16,-16,-15,-11,5,-19,-25,0,-16,-10,-14,-11,-25,-8,-18,-17,-14,-19,-20,-19,-12,-18,-15,-11,-17,-11,-16,-14,-10,-16,39,-9,11,1,37,47,48,40,-1,18,44,40,29,19,10,-3,28,7,-9,35,-1,-1,43,47,60,25,42,26,57,39,63,38,74,62,49,8,15,12,18,-13,-9,6,-2,33,38,-3,33,-18,17,12,-5,-21,-3,8,-6,-9,-11,1,6,-10,26,35,18,29,-5,40,35,11,1,37,47,48,40,29,-15,24,30,31,-15,12,26,10,7,8,21,10,19,18,-3,1,31,29,32,31,33,28,30,23,34,31,-1,25,35,31,29,29,31,28,23,30,36,35,29,28,29,31,35,26,24,15,-16,-21,-24,-13],
[1,13,1,-8,0,1,7,4,4,1,4,3,-13,-8,3,6,6,2,8,3,3,5,2,5,-24,2,14,5,3,1,-8,7,5,4,5,13,10,6,-2,15,-3,7,2,7,-4,10,6,6,7,7,2,2,6,0,6,13,5,9,3,6,10,-6,-9,2,4,4,0,7,4,3,0,1,12,8,6,1,-9,-3,1,1,6,15,8,10,0,3,2,1,1,2,-2,4,-4,0,10,9,1,1,1,-3,3,1,1,4,0,1,5,1,6,2,6,13,1,1,-6,-3,-7,-6,-1,10,3,-8,-4,8,-12,8,2,-9,-2,4,3,0,7,4,3,5,2,7,-2,11,3,5,8,6,0,-5,9,3,7,8,-13,6,9,7,8,10,11,7,10,2,10,7,-19,4,14,8,7,8,7,7,2,6,11,12,5,8,5,8,7,9,7,-7,-7,1,1,8]])/10
for i,r in enumerate(matrix):
    for j,c in enumerate(a(r)):
        rect(224+j*2510/186,388+i*76,2510/186+.25,76.2,c)
rows(209,388,76)
legend(2775,350,53,265,-2.5,7.5,[-2.5,0,2.5,5,7.5],a,34)
for j,x in enumerate([312,406,484,554,624,1040,1140,1208,1276,1344,1508,1584,1676,1933,2041,2122,2271,2595,2663,2731]):
    line(x,354,x,387)
    prefix=['观测指标','系统响应指标','组合信号指标','输出指标','波动指标','系统状态指标','综合响应信号指标','局部变化指标','多通道输出信号指标','输入与输出综合指标','信号累积指标','组合波动指标','变化指标','特征响应指标','状态偏移指标','稳态信号指标','信号指标','综合变化指标','输入信号指标','指标'][j]
    diagonal(x-5,337,prefix+f'{j+1+(j>=5):02}',40,44)
diagonal(820,337,'响应指标06',40,44)
# B、D、G：有向序列和对应信号。
def sequence(y,h,edges,dark):
    line(min(edges[0]),y,max(edges[-1]),y,3,colors[-1])
    for i,(x,u) in enumerate(edges):
        v=u-np.sign(u-x)*min(h*.49,.63*abs(u-x))
        ax.add_patch(Polygon([(x,y-h*.27),(v,y-h*.27),(v,y-h/2),(u,y),(v,y+h/2),(v,y+h*.27),(x,y+h*.27)],fc=colors[-1 if i in dark else 0],zorder=3))
def blocks(xs,data,y,w,h,f,start):
    for i,(x,vals) in enumerate(zip(xs,data)):
        txt(x-5,y-80 if y<2000 else y-116,f'指标{i+start:02}',37,rot=90)
        for j,v in enumerate(vals):
            rect(x-w/2,y+h*j,w,h-3,f(v))
txt(107,701,'指标03对应的信号单元簇',47,'left')
sequence(784,91,[(388,33),(408,510),(586,525),(625,674),(679,734),(798,736),(823,900),(1022,936),(1031,1087),(1118,1087),(1126,1193),(1459,1213),(1477,1778),(1860,1784),(1904,1873),(1915,2011),(2063,2017),(2176,2130),(2182,2270),(2360,2283),(2396,2431),(2485,2439),(2558,2494),(2570,2689)],{3,6,8,9,14,18})
rows(209,975,76)
blocks([249,452,557,721,776,986,1160,1362,1633,1823,1961,2037,2148,2332,2415,2466,2545,2621],
[(3.45,3.5,1),(3,3.35,.7),(0,.5,-1.9),(2.55,2.7,.4),(3,2.94,.8),(3.55,3.3,1.5),(3,2.98,.8),(2.9,3,.7),(2.8,2.85,.76),(2.9,2.95,.85),(2.8,2.84,.73),(2.3,2.3,.14),(2.87,2.86,.49),(3.56,3.5,1.12),(3.3,3.16,1.18),(2.85,2.7,.53),(2.83,3,.9),(2.96,2.84,.6)],975,38,76,b,1)
legend(2782,896,59,299,-1.9,3.6,[-1,0,1,2,3],b,35)
txt(96,2088,'指标04与指标05对应的信号单元簇',45,'left')
txt(2160,2088,'指标06对应的信号单元簇',45,'left')
txt(26,2163,'单元簇甲',45,'left')
txt(1094,2153,'单元簇乙',45,'left')
sequence(2243,73,[(28,59),(117,78),(192,229),(310,364),(400,377),(426,476),(515,491),(699,539),(730,762),(815,792),(829,853),(875,908),(985,1008)],{0,1,2,4,6,9,10,11,12})
line(5,2243,28,2243)
line(1008,2243,1038,2243)
sequence(2243,73,[(1214,1086),(1220,1253),(1289,1265),(1324,1304),(1367,1334),(1403,1383),(1442,1408),(1454,1491),(1514,1493),(1560,1527),(1585,1566),(1618,1638),(1644,1670),(1720,1740),(1765,1749),(1774,1793),(1838,1804),(1873,1845),(1884,1908),(1965,2012),(2094,2047)],{0,1,6,7,8,10,13,14,16,19,20})
line(1948,2216,1948,2268,5)
sequence(2251,70,[(2480,2160),(2533,2499),(2660,2543),(2678,2714),(2758,2722)],{1})
rows(288,2489,63)
blocks([325,448,625,741],[(-1.7,-1.5,.6),(-1.4,-1.3,.68),(-1.88,-1.77,.65),(-1.96,-2,.68)],2489,32,63,d,19)
blocks([1270,1319,1361,1418,1549,1614,1670,1775,1850,1903],[(-2,-1.8,.2),(-2,-1.8,.2),(-1.42,-1.42,.63),(-1.25,-1.3,.54),(-1,-.9,1),(-1.9,-1.7,0),(-1.6,-1.4,.6),(-1.1,-1.05,1.3),(-1.75,-1.75,.45),(-1.1,-1.1,.95)],2484,31,63,d,23)
legend(2011,2478,39,198,-2.8,1.5,[-2,-1,0,1],d,20)
rows(2309,2484,71)
blocks([2339,2625,2690,2752],[(.05,.1,.06),(1.9,2.1,0),(4.1,4,.8),(4.5,4.45,1.16)],2484,34,71,g,33)
ax.add_patch(Rectangle((2320,2482),38,215,fc='none',ec='k',lw=.5))
legend(2815,2488,37,190,0,4.5,[0,1,2,3,4],g,19)
# C、E、F、H：柱高、误差、三个重复观测以及组间比较。
def chart(x,y,h,step,top,tick,values,errors,dots,marks,base,tx):
    thick=6 if h>380 else 3
    line(x,y,x,y-h,thick)
    for v in np.arange(0,top+.01,tick):
        yy=y-h*v/top
        line(x-16,yy,x,yy,thick)
        txt(x-27,yy,f'{v:g}',45,'right')
    txt(tx-25,y-h/2,'相对信号水平',44,rot=90)
    txt(tx+28,y-h/2,'（响应强度）',44,rot=90)
    first=x+.66*step
    for i,(v,e,pts) in enumerate(zip(values,errors,dots)):
        u=first+step*i
        height=h*v/top
        rect(u-.333*step,y-height,step*.666,height,colors[i])
        line(u,y,u,y+17,thick)
        diagonal(u+10,y+36,['基准','工况01','工况02','工况03'][i],42,-45)
        line(u,y-height-e*h/top,u,y-height+e*h/top,thick)
        for sign in (-1,1):
            k=y-height+sign*e*h/top
            line(u-step*.18,k,u+step*.18,k,thick)
        offsets=[0,0,0] if max(pts)-min(pts)>top*.095 else [-.23,0,.23]
        ax.scatter(u+np.array(offsets)*step,y-np.array(pts)*h/top,s=27 if h>380 else 22,color='#797a7e',edgecolors='none',zorder=4)
    line(x-1,y,x+step*4.32,y,thick)
    for i,m in enumerate(marks):
        k=base+i*51
        line(first-5,k,first+(i+1)*step,k,6)
        txt(first+(i+.96)*step/2,k-27,m,34 if m=='不显著' else 42,bold=m!='不显著')
for x,y,i in [(170,1320,1),(1115,1320,2),(2118,1320,3),(185,2790,4),(1155,2790,5),(2080,2790,6)]:
    txt(x,y,f'响应指标{i:02}',46,'left')
chart(335,1840,396,91.3,5,1,[1.54,3.51,2.27,1.42],[.12,.39,.38,.08],[[1.42,1.65,1.54],[3.08,3.61,3.88],[1.86,2.33,2.61],[1.33,1.46,1.45]],['****','***','不显著'],1408,179)
chart(1350,1837,395,91.3,4,1,[1.15,3.57,2.15,1.17],[.05,.05,.36,.11],[[1.11,1.2,1.15],[3.66,3.56,3.62],[1.76,2.26,2.46],[1.25,1.06,1.21]],['****','**','不显著'],1354,1190)
chart(2343,1843,396,91.3,600,200,[200,461,352,174],[10,28,36,19],[[191,209,198],[434,501,455],[321,345,392],[162,194,159]],['***','**','不显著'],1393,2126)
chart(420,3285,355,81.7,150,50,[105,16.5,6.5,90.5],[13,3,1,13],[[92,104,117],[14,19,15],[6,8,6],[82,84,106]],['***','***','不显著'],2889,217)
chart(1379,3273,354,81.7,200,50,[143,31,16,143],[7,8,4,7],[[139,150,140],[38,27,35],[17,22,17],[142,154,146]],['****','****','不显著'],2885,1187)
chart(2303,3284,334,77,40,10,[25,17.2,13,32.4],[1.4,.6,.5,2.5],[[24,26.5,25],[16.5,17.8,17.2],[12.6,13.8,13.4],[30.2,32,35]],['***','***','*'],2877,2133)
for x,u in [(798,1068),(1783,2044)]:
    for k in range(x,u-8,24):
        line(k,1625,k+12,1625,6,colors[4])
    for q in (-1,1):
        line(u-25,1625+q*23,u,1625,6,colors[4])
# 抽象节点和连线保留原图各结构示意的位置与轮廓。
def network(x,y,r,n,tail,angle=0):
    t=np.deg2rad(angle)
    def point(dx,dy):
        return x+r*(dx*np.cos(t)-dy*np.sin(t)),y+r*(dx*np.sin(t)+dy*np.cos(t))
    def edge(p,q):
        line(*point(*p),*point(*q),1.8,'#343434')
    for i in range(n):
        u=i*np.sqrt(3)
        ring=[(u+np.sin(j*np.pi/3),np.cos(j*np.pi/3)) for j in range(6)]
        for j in range(6):
            edge(ring[j],ring[(j+1)%6])
            if (j+i)%2==0:
                edge(*[(u+.8*(v-u),.8*w) for v,w in (ring[j],ring[(j+1)%6])])
        for k in [-1,1]:
            if (i+k+n)%3==0 and i>0: continue
            dest=(u+.38*k*(i%2),1.68*k)
            edge((u,k),dest)
            ax.add_patch(plt.Circle(point(*dest),.21*r,facecolor='white',ec='#222',lw=.82,zorder=3))
    p=(u+.866,-.5)
    for i in range(tail):
        q=(p[0]+.8,p[1]+.48*(-1)**i)
        edge(p,q)
        p=q
    edge((-.866,.5),(-1.42,.82))
    ax.add_patch(plt.Circle(point(-1.52,.87),.22*r,fc='white',ec='#222',lw=.82,zorder=3))
network(700,1377,29,3,6)
network(1678,1380,31,5,0)
network(2696,1392,31,3,0,6)
network(660,2848,32,4,2,-12)
network(1630,2850,32,4,2,-12)
network(2549,2840,32,4,5,-8)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',facecolor='#FFFFFF',pad_inches=0)
plt.close(fig)

