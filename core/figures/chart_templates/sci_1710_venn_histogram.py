# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle, Polygon, PathPatch
from matplotlib.path import Path as MPath
from matplotlib.transforms import Affine2D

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
    base = ["#e64326","#7956a2","#a5a7aa","#d2d3d3","#cfedf6","#fbd48f",
            "#fcf9bc","#c3cbe3","#ffe4bd","#f2ddea","#e6cfc0","#bdcee4","#d0c3cf","#e1c3df"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = get_palette("auto")
        return [matplotlib.colors.to_rgb(p[i%len(p)]) if i<3 else
                .52+.48*np.array(matplotlib.colors.to_rgb(p[i%len(p)])) for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.94,len(base)))
    return base


W,H = 1817,2100
fig = plt.figure(figsize=(W/144,H/144))
ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
ax.axis("off")
c = colors()
ink = "#17151a"
navy = "#121344"


def label(x,y,s,size=22,rot=0,col=ink,ha="center",bold=False):
    ax.text(x,y,s,fontsize=size/2,ha=ha,va="center",rotation=rot,color=col,
            weight="bold" if bold else "normal",family="DejaVu Sans" if s.isascii() else "sans-serif")


def line(x,y,u,v,color=ink,w=1.7):
    ax.plot([x,u],[y,v],color=color,lw=w/2,solid_capstyle="butt",zorder=1)


def box(x,y,w,h,fc="none",ec=ink,lw=1.7):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw/2))


def detector(x,y):
    ax.add_patch(Polygon([(x+dx,y+dy) for dx,dy in
        [(-6,11),(-16,18),(-8,16),(-10,22),(-4,16),(-2,23),(0,16),(4,22),(5,15),(14,20),(5,11)]],
        fc="#1da7db",ec="black",lw=.8))
    for offset,w,h,fill in [(-25,16,5,"#e4dacc"),(-21,18,29,"#bec1c5"),(8,14,4,"#cccaca")]:
        box(x-w/2,y+offset,w,h,fill,"#88888a",.8)
    for j in [-22,-19,-16,-14,-7,-4,2,7]:
        line(x-9,y+j,x+9,y+j,"#6f9ba6" if j==-4 else "#858687",1.4 if j==-4 else .6)
    line(x-5,y-24,x-5,y+8,"#ededed",2)


def symbol(x,y,kind,scale=1,fill="white"):
    tr = Affine2D().scale(scale).rotate_deg(42).translate(x,y)+ax.transData
    def shape(vertices,fc="none",ec=navy,width=1.5,closed=True):
        ax.add_patch(Polygon(vertices,closed=closed,transform=tr,fc=fc,ec=ec,lw=width/2))
    if kind<2:
        color = [c[4],"#e7d69a"][kind]
        shape([(-6,23),(-6,33),(-3,35),(4,35),(6,33),(6,23)],color)
        shape([(-12,-26),(-8,-30),(8,-30),(12,-26),(12,18),(9,25),(-8,25),(-12,20)],color)
        for k in [0,7,14]:
            shape([(-7,k),(5,k)],closed=False)
    else:
        shape([(0,-36),(0,-25),(-8,-25),(-8,14),(-2,21),(-1,42),(1,42),(2,21),(8,14),(8,-25),(0,-25)],"white")
        shape([(-7,-36),(7,-36)],closed=False)
        shape([(-7,-4),(7,-4),(7,14),(1,21),(0,40),(-1,21),(-7,14)],fill,"none")
        for j in range(-10,1,3):
            shape([(-6,j),(4,j)],ec=ink,closed=False)


def unit(x,y):
    tr = Affine2D().translate(x,y)+ax.transData
    vertices=[(0,0),(90,2),(101,1),(86,-14),(101,-36),(84,-37),(83,-25),
              (88,-50),(68,-50),(74,-29),(60,-51),(31,-39),(26,-2)]
    ax.add_patch(PathPatch(MPath(vertices,[1,2,3,3]+[4]*9),transform=tr,fill=False,lw=1.7))
    for j in [35,41,68,74]:
        line(x+j,y+3,x+j+2,y+10,ink,3)


def timeline():
    label(124,15,"a",31,bold=True)
    for left,right,title in [(223,546,"初始组"),(1025,1323,"停止输入"),(1372,1790,"符号说明")]:
        label((left+right)/2,15,title,27)
        if left<1372:
            line(left,36,right,36)
    line(564,36,998,36)
    for i,x in enumerate([610,705,794,883,969]):
        label(x,15,f"第{i+1}天",24)
    for x in [296,429,518,610,705,794,883,969,1051,1169,1300,1427]:
        detector(x,84)
    for i,group in enumerate(["甲","乙"]):
        y = 126+196*i
        unit(75,y+30)
        label(20,y+77,"输入"+group,30,90,c[i])
        for k,t in enumerate(["通道 1","通道 2","信号模块","核心区域"]):
            label(72,y+70+k*28,t,21,ha="left")
        box(211,y+1,1123,79,c[4],"none")
        box(211,y+80,1123,81,c[5],"none")
        for x,yy,kind in [(335,y+1,0),(1212,y+1,0),(211,y+80,1),(1089,y+80,1)]:
            box(x,yy,123,81,"white","none")
        box(210,y,1125,162)
        for x in [420,1297]:
            symbol(x,y+39,0)
        for x in [293,1170]:
            symbol(x,y+119,1)
        for x in [505,597,965,1036]:
            symbol(x,y+86,2,fill=c[i] if x in (597,965) else "white")
        label(779,y+66,"每日施加输入"+group,26)
        ax.arrow(641,y+92,274,0,width=1.5,head_width=15,head_length=14,
                 length_includes_head=True,fc=navy,ec="none")
    for k,desc in enumerate(["单元级分辨率下的\n双通道信号采集","暂停供给后记录\n资源一的消耗量","暂停供给后记录\n资源二的消耗量",
                             "采集信号\n−5 分钟，输入基准，+60 分钟","采集信号\n−5 分钟，施加甲，+60 分钟",
                             "采集信号\n−5 分钟，施加乙，+60 分钟"]):
        y = [86,155,232,303,374,446][k]
        label(1488,y,desc,20,ha="left")
        if k in [1,2]:
            box(1372,y-29,88,58)
            symbol(1434,y,k-1,.72)
        elif k>2:
            symbol(1412,y,2,fill=["white",c[0],c[1]][k-3])


# Circles, followed by count positions for the seven disjoint regions.
sets = [
    ([(273,697,123),(314,697,123),(297,745,110)],[(181,654,8),(289,615,21),(403,648,7),(294,709,44),(208,784,8),(382,778,9),(302,834,5)]),
    ([(248,1060,80),(276,1059,83),(324,1106,82)],[(181,1056,3),(236,1044,10),(311,995,0),(287,1079,5),(329,1098,5),(366,1141,9)]),
    ([(269,1463,124),(291,1462,132),(306,1520,106)],[(151,1451,1),(248,1416,29),(371,1377,5),(283,1482,33),(219,1574,2),(389,1532,7),(330,1606,5)]),
    ([(252,1825,97),(309,1825,99),(279,1890,121)],[(194,1769,8),(280,1757,12),(367,1769,10),(280,1841,38),(202,1872,18),(363,1874,19),(277,1964,41)])]


def venn(i,y,name):
    label(65,[695,1080,1465,1849][i],str(i%2+1)+"组",28)
    label(170,y-6,"资源二")
    label(406,y-6,"资源一")
    label(300,[875,1215,1647,2033][i],name)
    circles,counts = sets[i]
    for j,((x,cy,r),idx) in enumerate(zip(circles,[6,7,8+i//2])):
        ax.add_patch(Circle((x,cy),r,fc=c[idx],ec="none"))
    # Use analytically defined intersection lenses so SVG remains editable.
    def lens(a,b):
        x1,y1,r1=circles[a]
        x2,y2,r2=circles[b]
        d=np.hypot(x1-x2,y1-y2)
        points=[]
        for x,y0,r,s,angle in [(x1,y1,r1,r2,np.arctan2(y2-y1,x2-x1)),(x2,y2,r2,r1,np.arctan2(y1-y2,x1-x2))]:
            delta=np.arccos((d*d+r*r-s*s)/(2*d*r))
            t=np.linspace(angle-delta,angle+delta,150)
            points.extend(zip(x+r*np.cos(t),y0+r*np.sin(t)))
        return points
    for a,b,idx,edge in [(0,1,10,"#cab298"),(0,2,13,"#c8a6c2"),(1,2,11,"#87acd2")]:
        ax.add_patch(Polygon(lens(a,b),fc=c[idx],ec=edge,lw=.65))
    triple = Polygon(lens(0,1),fc=c[12],ec="none")
    ax.add_patch(triple)
    x,cy,r=circles[2]
    triple.set_clip_path(Circle((x,cy),r,transform=ax.transData))
    for x,cy,n in counts:
        label(x,cy,str(n))


# Reconstructed peak-response bins and preference bins from the plotted heights.
peaks = [
    ([(4,2),(5,8),(6,11),(7,7),(12,3),(16,2),(29,1)],[(8,2),(9,8),(10,17),(11,4),(12,1),(13,3),(14,7),(21,1),(23,1)],44),
    ([(7,1),(14,1),(16,1),(34,1),(37,1)],[(8,2),(9,1),(13,1),(37,1)],5),
    ([(2,1),(5,4),(6,3),(7,5),(8,5),(9,4),(10,3),(14,2),(15,1),(16,1),(17,1),(18,1),(22,1),(26,1)],
     [(8,3),(9,3),(10,10),(11,6),(12,2),(14,1),(15,1),(18,1),(19,3),(22,1),(23,1),(26,1)],33),
    ([(4,4),(5,10),(6,5),(7,1),(8,5),(9,3),(15,2),(19,1),(27,1),(29,1),(35,1),(37,1)],
     [(8,7),(9,3),(10,7),(11,7),(12,3),(13,2),(14,4),(16,1),(20,1),(23,1),(28,1),(32,1)],38)]
prefs = [[(-5,1),(-2,1),(-1,4),(0,5),(1,4),(2,10),(3,6),(4,10),(5,3)],
         [(-3,1),(-2,1),(0,2),(1,1)],
         [(-3,3),(-1,1),(0,3),(1,8),(2,7),(3,5),(4,3),(5,1),(6,1),(7,1)],
         [(-6,1),(-5,1),(-4,1),(-3,2),(-2,1),(-1,2),(0,2),(1,2),(2,7),(3,11),(4,4),(5,2),(6,2)]]


def axes(x,y,w,maximum,summary=False):
    line(x,y,x,y+239)
    line(x,y+239,x+w,y+239)
    for k in range(3):
        yy=y+239-k*119.5
        line(x-13,yy,x,yy)
        text=str(int(maximum*k/2)) if summary else f"{maximum*k/2:.2f}"
        label(x-17,yy,text,21,ha="right")
    label(x-(70 if summary else 88),y+119,"平均峰值响应 (σ)" if summary else "响应占比",21,90)


def distributions(i,y,name,color):
    x=583
    maximum=30 if i%2==0 else 40
    axes(x,y,363,.5)
    gray,signal,n=peaks[i]
    for values,fc in [(gray,c[2]),(signal,color)]:
        for pos,count in values:
            h=478*count/n
            box(x+pos*358/maximum-6,y+238-h,12,h,fc,"none")
    for j in range(3):
        xx=x+179*j
        line(xx,y+239,xx,y+252)
        label(xx,y+271,str(j*maximum//2))
    for j,(txt,fc) in enumerate([(name,color),("资源二/资源一",c[2])]):
        yy=y+36+j*30
        line(772,yy,814,yy,fc,3)
        label(824,yy,txt,20,ha="left")
    label(762,y+301,"平均峰值响应 (σ)")
    x=1082 if i==0 else 1086
    y+=14 if i==3 else 1
    high=.3 if i%2==0 else .5
    axes(x,y,363,high)
    label(x+179,y+10,"偏好强度")
    for pos,count in prefs[i]:
        h=239*count/n/high
        box(x+179+pos*17.9-6,y+238-h,12,h,color,"none")
    for j in range(3):
        xx=x+j*179
        line(xx,y+239,xx,y+252)
        label(xx,y+272,str(j-1))
    label(x,y+301,"资源二/资源一")
    label(x+358,y+301,name)


def summary(i,y,name,color):
    maximum=[20,30,20,20][i]
    axes(1585,y,160,maximum,True)
    for j,(mean,err) in enumerate([[(11.1,.55),(7.8,.75)],[(14.8,5.8),(16.7,4.6)],
                                  [(12.6,.95),(8.8,.75)],[(12.1,1),(10.2,1.4)]][i]):
        xx=1631+j*68
        top=y+239-mean*239/maximum
        cap=top-err*239/maximum
        box(xx-21.5,top,43,y+239-top,[color,c[3]][j])
        line(xx,cap,xx,top)
        line(xx-11,cap,xx+11,cap)
        line(xx,y+239,xx,y+252)
        label(xx-22+(-7 if j==0 else 7),y+298,[name,"资源二/资源一"][j],16,45)
    yy=y+[43,12,21,26][i]
    line(1631,yy,1699,yy)
    line(1631,yy,1631,yy+[28,34,28,28][i])
    line(1699,yy,1699,yy+[65,28,75,45][i])
    label(1665,yy-16,["****","无显著差异","***","*"][i],19)


timeline()
for i,(y,letters) in enumerate(zip([574,959,1345,1729],["bcde","fghi","jklm","nopq"])):
    name=["输入甲","输入乙"][i//2]
    color=c[i//2]
    if i%2==0:
        line(94,y-46,94,y+694)
        label(17,y+383,"基础资源与",28,90)
        label(17,y+268,name,28,90,color)
    for x,letter in zip([126,482,986,1489],letters):
        label(x,y-28,letter,31,bold=True)
    venn(i,y,name)
    distributions(i,y,name,color)
    summary(i,y+[0,1,1,14][i],name,color)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
