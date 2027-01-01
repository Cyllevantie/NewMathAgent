# -*- coding: utf-8 -*-
"""结构切换分布和三阶段模块演化。示意坐标由图形估读，模块为抽象色块。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle, PathPatch
from matplotlib.path import Path as Curve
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

W,H = 2910,2324
fig = plt.figure(figsize=(W/150,H/150))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
ink = "#333333"
colors = ["#ebc64a","#39cdb9","#c16be9","#0000ff","#ff0000","#008100",
          "#ac3030","#2c549b","#faa655","#20897e","#800000","#39d235","#ffdf68"]
bands = ["#ffeff9","#eaf6d6","#ebe9f4","#ffffe8","#e8f7f4"]
flow, rev = "#d9e0df","#d4d74e"
theme = os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
if theme:
    pal = list(get_palette("auto"))
    colors = [pal[i%len(pal)] for i in range(len(colors))]
    bands = [1-.19*(1-np.array(to_rgb(c))) for c in colors[:5]]
    flow, rev = colors[1], colors[2]
if os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    flow,rev = cmap(.72),cmap(.15)
    bands = [1-.22*(1-np.array(cmap(i/5)[:3])) for i in range(5)]

def label(x,y,s,size=41,align="center",bold=False,col=ink):
    ax.text(x,y,s,ha=align,va="center",fontsize=size*.48,weight="bold" if bold else "normal",color=col)
def box(x,y,w,h,c,edge="none",lw=2,alpha=1):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*.48,alpha=alpha))
def line(points,lw=4,c=ink,ls="-"):
    ax.plot(*zip(*points),lw=lw*.48,color=c,ls=ls,solid_capstyle="butt",zorder=1)
def disk(x,y,r,c,edge=ink):
    ax.add_patch(Circle((x,y),r,fc=c,ec=edge,lw=.89))
def poly(coords,c,alpha=1):
    ax.add_patch(Polygon(coords,fc=c,ec="none",alpha=alpha))
def diamond(x,y,r):
    poly([(x-r,y),(x,y-r*1.5),(x+r,y),(x,y+r*1.5)],colors[5],.86)
def tri(x,y,r):
    poly([(x-r,y+r),(x+r,y+r),(x,y-r)],colors[4],.87 if r>12 else 1)
def item(x,y,k,num,size):
    disk(x,y,17 if size>36 else 20,colors[k])
    label(x+268 if size>36 else x+189 if x>1900 else x+228,y-2,"单元 "+num,size,"right",col="black" if size>36 else ink)

label(23,30,"A",60,bold=True)
for i,(a,b,n) in enumerate([(116,168,1),(201,283,2),(300,428,1),(440,568,3),(581,857,4),(873,1043,5)]):
    box(378,a,2290,b-a,bands[[0,1,0,2,3,4][i]])
    label(2742,(a+b)/2+3,f"组{n:02}",42)
for x1,xc,x2,s in [(368,1198,1795,"左区段"),(1835,2200,2667,"右区段")]:
    for x,d in [(x1,1),(x2,-1)]:
        line([(x+14*d,79),(xc-76*d,79)],3.5)
        poly([(x,79),(x+18*d,69),(x+18*d,89)],ink)
    label(xc,73,s,41)
label(1817,35,"中点",42)
label(880,139,"跨区段结构切换",39)
# 编号、阶段、区段两端、切换位置、邻近标记、反转点
rows = [
 ("004-1",2,1230,2330,1412,1407),("001-1",2,618,2327,2042,2045),
 ("016-1",1,468,2387,2093,2117),("005-2",2,1344,2330,1917,1925),
 ("007-1",2,1716,2330,2093,2103),("019-2",1,883,2330,2162,2147),
 ("007-2",2,1165,2496,2362,2353,2076,2208),("016-1",1,741,2328,2191,2114,1886,2020),
 ("017-2",1,501,2225,1990,2009,1839,1974),("002-2",2,823,2595,2353,2237),
 ("014-1",1,593,2407,2167,2098),("007-2",2,869,2595,2390,2348),
 ("005-2",2,600,2407,2114,2098),("007-1",2,869,2408,2163,2161),
 ("011-1",1,659,2407,2305,2309),("001-2",2,1223,2331,2031,2072),
 ("005-1",2,980,2330,2156,2163),("004-1",2,1302,2333,2165,2164),
 ("007-2",2,1565,2332,2223,2206)]
for j,(num,k,l,r,t,m,*flips) in enumerate(rows):
    y = 140 if j==0 else 221+(j-1)*47.78
    item(72,y-1,k,num,39)
    line([(352,y),(362,y)],2,"black")
    for x in (l,r):
        disk(x,y,10,colors[3],"none")
    for x in flips:
        diamond(x,y,9)
    tri(t,y,10)
    line([(m,y-10),(m,y+10)],4.3,"black")
    line([(l,y),(r,y)],4.5,"#4c4c4c")
box(1808,68,19,1008,colors[6],alpha=.8)
for x in (1953,2241):
    line([(x,195),(x,1070)],5,"#797979",(0,(2,1.1)))
line([(361,1074),(2703,1074)],2.3,"black")
for x,n in zip([796,1307,1819,2330],["−10","−5","0","5"]):
    line([(x,1074),(x,1084)],2.3,"black")
    label(x,1105,n,43,col="black")
label(1532,1154,"距中点的相对距离（单位）",39,col="black")
label(998,1206,"结构切换稀疏区",47)
line([(1955,1081),(2106,1157),(2238,1081)])
label(2122,1193,"结构切换热点区",47)
line([(2816,515),(2872,515),(2872,1270),(1419,1270),(1419,1346)],5)
line([(80,1346),(2891,1346)],5)
label(23,1309,"B",60,bold=True)
# 以两条三次曲线连结模块，反向映射时交叉。
def ribbon(y,a,b,c,d,reverse=False):
    h=264
    vertices=[(a,y),(a,y+135),(c,y+129),(c,y+h),(d,y+h),(d,y+129),(b,y+135),(b,y),(a,y)]
    ax.add_patch(PathPatch(Curve(vertices,[1,4,4,4,2,4,4,4,79]),fc=rev if reverse else flow,ec="none",alpha=.69 if reverse else 1))
for y,links in [
 (1412,[(425,980,322,876)]),(1676,[(649,703,510,577),(776,876,729,828),(752,795,729,686,1)]),
 (1413,[(1722,1788,1482,1572),(1850,1949,1701,1801),(1825,1868,1701,1659,1)]),
 (1677,[(1293,1801,1289,1797)]),
 (1416,[(2447,2675,2296,2524),(2706,2796,2525,2611),(2798,2847,2622,2678),
         (2322,2381,2292,2231,1),(2623,2665,2582,2538,1)]),
 (1680,[(2334,2410,2571,2636),(2470,2506,2725,2758),(2547,2611,2778,2843),
         (2622,2678,2844,2895),(2480,2520,2718,2678,1),(2538,2582,2767,2725,1)])]:
    for link in links:
        ribbon(y,*link)

rng = np.random.default_rng(8665)
def track(x,y,num,k,start,end,orange,red,blue,mid):
    item(x,y+1,k,num,33)
    line([(start,y),(end,y)],4,"black")
    for a,b in blue:
        box(a,y-9,b-a,18,colors[7])
    for a,b in orange:
        box(a,y-9,b-a,18,colors[8])
        for u in rng.uniform(a,b,4):
            box(u,y-9,1.3,18,rng.choice(["#fff2da","#a96019",ink]))
    a,b=red
    box(a,y-9,b-a,18,colors[10])
    if mid:
        a,b=mid
        p=a
        while p<b:
            w=min(rng.uniform(1,8),b-p)
            box(p,y-9,w,18,colors[rng.choice([7,7,7,9,8,11,10])])
            p+=w
    for i in [end-2,end-41,end-76]:
        box(i,y-9,1.5,18,colors[7])

track(78,1412,"018-1",0,320,980,[(468,700)],(815,850),[(717,727),(750,761),(765,779),(810,907),(916,932),(951,968)],(425,468))
track(76,1676,"017-2",1,320,876,[(365,596)],(710,746),[(613,623),(646,657),(660,676),(706,803),(812,827),(847,873)],(321,365))
track(76,1939,"018-2",0,320,828,[(391,491)],(595,665),[(505,535),(664,755),(764,779),(799,816)],(321,371))
track(1043,1413,"018-1",0,1289,1949,[(1436,1669)],(1784,1819),[(1685,1695),(1718,1730),(1734,1748),(1780,1876),(1884,1901),(1920,1938)],(1289,1436))
for y,num,k,q in [(1677,"016-1",1,0),(1942,"018-2",0,-4)]:
    track(1049,y,num,k,1289,1801+q,[(1363+q,1463+q)],(1567+q,1637+q),[(1478+q,1508+q),(1637+q,1728+q),(1737+q,1752+q),(1772+q,1790+q)],(1289,1343+q))
track(2014,1416,"010-1",1,2231,2847,[(2356,2467)],(2561,2602),[(2292,2338),(2485,2513),(2602,2715),(2722,2771),(2779,2796),(2817,2835)],(2321,2344))
track(2014,1680,"007-2",2,2231,2678,[(2231,2316)],(2410,2451),[(2334,2362),(2451,2534),(2539,2589),(2599,2627),(2648,2666)],(2271,2293))
track(2022,1945,"010-2",1,2231,2895,[(2290,2515)],(2636,2673),[(2529,2545),(2567,2598),(2673,2775),(2778,2819),(2828,2844),(2865,2883)],(2231,2290))
for x,y in [(783,1676),(1704,1677),(2631,1680)]:
    poly([(x-11,y-55),(x+11,y-55),(x,y-14)],colors[4],.8)
for a,b,y in [(320,980,1966),(1289,1949,1969),(2231,2895,1972)]:
    line([(a,y),(b,y)],4.5,"black")
    for x in np.linspace(a,b,5)[:4 if a==2231 else 5]:
        line([(x,y),(x,y+11)],4)

for a,b,title in [(8,329,"演化阶段"),(382,1457,"结构切换标记"),(1514,2495,"模块类型与状态"),(2533,2910,"映射方向")]:
    label((a+b)/2,2075,title,43)
    line([(a,2113),(b,2113)],4.5)
for i,(x,y) in enumerate([(130,2161),(49,2244),(218,2244)]):
    disk(x,y,20,colors[i])
    label(x+43,y,f"第{i+2}期",33,"left")
line([(390,2136),(390,2197)],7,colors[6],(0,(2,1)))
line([(954,2140),(954,2198)],7)
for x,y,s in [(435,2165,"基准模块最右侧位置"),(1005,2168,"最近的模式匹配点"),(443,2262,"方向反转\n位置"),(735,2267,"结构切换\n位置"),(1124,2267,"区段起点或终点")]:
    label(x,y,s,38,"left")
diamond(395,2262,19)
tri(686,2268,21)
disk(1074,2268,19,colors[3],"none")
for x,y,c,s in [(1517,2163,"#4d85bb","甲类"),(1736,2168,colors[11],"乙类"),(2026,2169,"#515151","拼接异常"),
                (1512,2263,colors[6],"丙类"),(1739,2265,"#4bac9f","丁类"),(2034,2265,colors[12],"戊类"),(2253,2264,"#fac582","己类"),
                (2574,2169,flow,"正向"),(2571,2261,rev,"反向")]:
    if s in ("正向","反向"):
        c=1-(1-np.array(to_rgb(c)))*(.8 if s=="正向" else .57)
    box(x,y-20,78,40,c,ink,2.5)
    label(x+108,y,s,38,"left")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

