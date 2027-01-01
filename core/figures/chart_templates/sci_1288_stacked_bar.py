# -*- coding: utf-8 -*-
"""多工况组成和指标对比。各段边界按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                  "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def colors():
    base = ["#91d0ff","#eeffb8","#ad0cf2","#f1c286","#aa5935","#dc1e27",
            "#9ee2a4","#f5821f","#0479cb","#00a03a","#bdb4f8","#f09db4",
            "#c8dcfa","#d6edff","#e55c5d","#fbb14b","#8776c3","#f8e65b",
            "#60b5a3","#400450","#f3b87e","#00c000","#3030ff"]
    cm = os.getenv("NMA_FIG_CMAP")
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in range(len(base))]
    elif cm:
        base = plt.get_cmap(cm)(np.linspace(.1,.94,len(base))).tolist()
    return base, plt.get_cmap(cm) if cm else matplotlib.colors.LinearSegmentedColormap.from_list(
        "signal", ["white",base[-1]])

C, cmap = colors()
W,H = 2161,1076
fig = plt.figure(figsize=(W/144,H/144))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")

def box(x,y,w,h,c="none",edge="none",lw=1.3):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=lw/2))

def line(x,y,u,v,c="black",lw=1.25):
    ax.plot([x,u],[y,v],color=c,lw=lw/2,solid_capstyle="butt",zorder=0.5 if c==C[13] else 1.5)

def label(x,y,s,size=26,ha="center",**kw):
    ax.text(x,y,s,fontsize=size/2,ha=ha,va="center",**kw)

for x,y,t in [(0,15,"a"),(928,15,"b"),(1333,347,"c"),(0,604,"d"),(1329,663,"e")]:
    label(x,y,t,39,"left",weight="bold",family="DejaVu Sans")

# 每行记录从上到下的 12 个堆叠段起点，重合的边界表示该段为零。
full = [
[198,289,332,333,349,366,380,388,401,419,426,471],
[176,208,213,214,233,284,300,302,303,407,419,426],
[176,216,218,220,232,290,307,312,313,420,436,441],
[176,216,218,231,237,300,313,316,318,429,438,443],
[176,194,200,206,220,274,274,274,274,278,307,481],
[176,193,200,201,214,271,271,271,271,275,297,481],
[176,196,203,204,216,269,269,269,269,275,291,480]]
first = [
[748,748,806,814,831,869,890,902,929,929,941,1014],
[723,724,725,726,740,786,799,811,825,825,829,997],
[723,724,724,733,745,805,815,831,845,845,850,999],
[723,725,725,733,747,769,780,800,816,816,821,984],
[723,723,737,738,762,800,800,811,814,814,848,1026],
[723,723,741,744,771,813,813,827,830,830,844,1025],
[723,723,739,739,758,783,783,787,790,790,821,1026]]
second = [
[745,810,869,885,905,920,939,958,981,997,1008,1008],
[725,788,788,813,820,900,900,904,905,994,1019,1019],
[724,785,785,812,816,906,906,909,910,1007,1022,1022],
[722,779,779,817,826,901,901,904,905,998,1015,1015],
[723,739,754,801,814,874,874,877,878,1002,1022,1022],
[723,737,752,802,811,872,872,876,877,998,1013,1013],
[723,741,765,822,831,866,866,871,872,1007,1019,1019]]
third = [[722]+[876]*8+[912,912,1031]] + [
    [723]+[a]*8+[b,b,1029] for a,b in
    [(1026,1026),(1022,1023),(1027,1028),(1025,1027),(1025,1028),(1022,1026)]]

def composition(bounds, title, data, top=False, ticks=True):
    y,hy,start,stop,zero,span = (68,111,161,496,483,305.5) if top else (615,659,707,1044,1029,306.5)
    x,r = bounds[0],bounds[-1]
    box(x,y,r-x,start-y,C[12])
    label((x+r)/2,(y+hy)/2,title)
    for i in range(9):
        yy=zero-i*span/8
        line(x,yy,r,yy,C[13],1.6 if i%2 else 3)
        if ticks and i%2==0:
            line(x-10,yy,x,yy)
            label(x-21,yy,str(i*100//8),23,"right")
    if ticks:
        label(14,(start+stop)/2,"相对占比 (%)",26,rotation=90)
    k=0
    for j,(l,h,name) in enumerate(zip(bounds,bounds[1:],["初始","基准","附加工况"])):
        label((l+h)/2,(hy+start)/2,name,25)
        count=1 if not j else 3
        pitch=(h-l)/(count+.2 if j else 3.2)
        centers=(l+h)/2+(np.arange(count)-(count-1)/2)*pitch
        for center in (centers if j else [centers[0]-pitch,centers[0],centers[0]+pitch]):
            line(center,start,center,stop,C[13],3)
        for center in centers:
            width=.9*pitch if j else (h-l)*.51
            edges=data[k]+[482 if top else (1030 if data is first else (1032 if k==0 else (1028 if data is second else 1029)))]
            for idx,(a,b) in enumerate(zip(edges,edges[1:])):
                if b>a:
                    box(center-width/2,a,width,b-a,C[idx])
            k+=1
    box(x,y,r-x,stop-y,edge="black")
    line(x,hy,r,hy)
    line(x,start,r,start,lw=1.6)
    for u in bounds[1:-1]:
        line(u,hy,u,stop,lw=1.6)

composition([108,204,357.5,509],"完整系统",full,True)
composition([111,205,345,485],"移除甲类",first)
composition([516,610,750,889],"移除组分 11",second,ticks=False)
composition([916,1009,1150,1289],"无其他组分",third,ticks=False)
label(528,63,"组分类别",25,"left")
for i in range(12):
    y=95+33.5*i
    box(533,y-11,22,22,C[i])
    label(569,y,f"系统组分编号 {i+1:02}",22,"left")

# 模块顺序、分段信号和色标
for i,s in enumerate(["系统 01","工况 02","模块 14"]):
    label(1069,41+32*i,s,25,"right")
pts=[1082,1221,1336,1481,1587,1732,1845,1994,2119]
for i,(l,r,col) in enumerate(zip(pts,pts[1:],[14,15,16,17,16,17,18,18])):
    y=53-i*.26
    label((l+r)/2,29,f"{i+1:05}",26)
    if i<7:
        line(r-5,y+19,r+2,y+19,lw=4)
    box(l,y,r-l-3,36,C[col],"black",2.7)
    ax.add_patch(Polygon([(l,y),(l+21,y+19),(l,y+36)],color="black"))
    label((l+r)/2+7,y+17,f"单元{i+1:02}",22)
    x=1211.5+i*76.8
    box(x,110.5,77,54,cmap([0,0,1,.86,.73,.77,.16,.36][i]))
    line(x+38.4,164,x+38.4,175)
    label(x+9,223,f"序列-{i+1:02}",21,rotation=45)
box(1211.5,110.5,614.4,54,edge="black")
for i in range(110):
    box(1843,109+201*i/110,30,201/110,cmap(1-i/109))
box(1843,109,30,201,edge="black")
for i in range(5):
    y=310-50.25*i
    line(1843,y,1848,y)
    line(1868,y,1873,y)
    label(1893,y,str(i),22)
label(1950,209,"倍数对数（底数 2）\n（附加工况 / 基准）",24,rotation=-90)

def bottom_axis(x,r,y,ticks):
    line(x,y,r,y)
    for u,n in zip(np.linspace(x,r,len(ticks)),ticks):
        line(u,y,u,y+11)
        label(u,y+33,str(n),22)

bottom_axis(1704,2063,515,range(0,26,5))
line(1704,345,1704,526)
for y,t,w in [(395,"系统 01 基准型",171),(467,"系统 01 缺失单元 03",9)]:
    line(1692,y,1704,y)
    label(1678,y,t,25,"right")
    box(1704,y-24,w,48,C[19])
line(1875,395,1973,395,"gray")
line(1973,383,1973,407,"gray")
ax.scatter([1802,1836,1987,1713,1715,1712],[395,395,395,449,467,486],s=27,c="gray",zorder=3)
label(1883,605,"系统组分相对占比的变化倍数\n（附加工况 / 基准）",25)

for j,t in enumerate(["基准","附加工况"]):
    box(1566,661+j*30,24,24,C[20+j])
    label(1604,673+j*30,t,22,"left")
label(1734,748,"甲类系统\n占优",22)
label(2006,748,"乙类系统\n占优",22)
bottom_axis(1596,2143,980,range(-12,13,4))
line(1596,777,1596,980)
line(1870,737,1870,990)
for i,(t,vals) in enumerate(zip(["完整系统","移除甲类","移除组分 11","无其他组分"],
                                 [(-4.8,3.02),(10.1,9.98),(-10.47,-8.65),(-6.52,-6.82)])):
    y=803+i*51.15
    label(1572,y,t,25,"right")
    line(1586,y,1596,y)
    for j,v in enumerate(vals):
        box(1870,y-16+j*18,22.8*v,15,C[20+j])
label(1870,1060,"系统竞争指数（组分 11 / 甲类系统）",25)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


