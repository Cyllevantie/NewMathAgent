# -*- coding: utf-8 -*-
"""双工况门控图。轮廓控制点、离散点与百分比按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from scipy.interpolate import CubicSpline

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

def resolve_colors():
    colors = ["#d1ead2", "#a6cf97", "#138a11", "#54ae50", "#080808"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(5)]
    if os.environ.get("NMA_FIG_CMAP"):
        colors[4] = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(.28)
    return colors

colors = resolve_colors()
fig = plt.figure(figsize=(12.13, 8.23))
ax = fig.add_axes([0,0,1,1], xlim=(0,1213), ylim=(823,0))
ax.axis("off")
rng = np.random.default_rng(9102)

def label(x,y,s,size,align="center",bold=False,rotation=0):
    ax.text(x,y,s,fontsize=.72*size,ha=align,va="center",rotation=rotation,
            weight="bold" if bold else "normal", color="#151315",zorder=7)

def line(x,y,w=1.1,c="black",z=4):
    ax.plot(x,y,lw=w*.72,color=c,zorder=z,solid_capstyle="butt")

def box(x,y,w,h,c,edge="none",lw=0):
    patch=Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=lw*.72)
    ax.add_patch(patch)
    return patch

def rings(paths,counts,frame):
    # 在相邻等密度线之间逐级插值，叠加微小的采样起伏。
    for a,b,count in zip(paths,paths[1:],counts):
        for t in np.arange(count)/count:
            ring(np.asarray(a)*(1-t)+np.asarray(b)*t,frame)
    ring(np.asarray(paths[-1]),frame)

def ring(p,frame):
    n=len(p)
    spline=CubicSpline(np.arange(n+1),np.vstack([p,p[0]]),bc_type="periodic")
    vertices=spline(np.linspace(0,n,420))
    error=rng.normal(0,.32,(140,2)).repeat(3,axis=0)
    q=np.round(vertices+error)
    q[-1]=q[0]
    curve,=ax.plot(*q.T,lw=.70,c=colors[4],zorder=2)
    curve.set_clip_path(frame)

def oval(x,y,rx,ry,tilt=0,n=16):
    a=np.linspace(0,2*np.pi,n,endpoint=False)
    return np.column_stack([x+rx*np.cos(a)+tilt*np.sin(a),y+ry*np.sin(a)])

def left(frame):
    outer=[(459,294),(488,306),(507,336),(511,369),(501,401),(481,433),
           (454,451),(408,451),(365,454),(330,434),(317,422),(324,391),
           (331,363),(357,347),(380,334),(408,331),(427,320)]
    mid=[(462,328),(479,332),(494,347),(500,370),(491,398),(476,424),
         (450,439),(419,435),(387,434),(366,426),(358,414),(368,396),
         (385,378),(399,364),(414,352),(431,345),(447,334)]
    near=[(460,351),(471,353),(479,358),(481,370),(475,389),(462,409),
          (448,421),(431,420),(418,416),(410,410),(410,399),(417,388),
          (424,379),(431,372),(437,364),(445,357),(453,353)]
    core=[(455,376),(458,377),(460,379),(460,384),(458,389),(455,393),
          (451,396),(447,397),(444,396),(443,394),(443,390),(444,387),
          (445,385),(446,383),(448,380),(450,378),(453,377)]
    rings([outer,mid,near,core],[4,6,8],frame)
    ring(oval(294,442,16,19,-6),frame)
    ring(oval(313,481,9,10,5),frame)
    ring([(190,476),(204,480),(210,502),(199,529),(211,549),(219,577),
          (151,579),(151,469)],frame)
    for r in (30,24,17,10):
        ring(oval(187,577,r,r*1.37,4),frame)
    return [(465,268),(426,301),(362,321),(279,351),(298,359),(247,431),
            (287,420),(298,422),(252,470),(266,458),(284,481),(202,476),
            (330,489),(338,491),(343,524),(361,511),(418,510),(424,497),
            (465,471),(436,538),(447,559)]

def right(frame):
    outer=[(918,207),(945,218),(970,243),(958,286),(977,316),(1008,361),
           (1016,396),(1007,431),(983,459),(952,471),(913,468),(881,457),
           (849,444),(827,410),(832,380),(850,338),(852,296),(868,252),(894,224)]
    mid=[(910,258),(923,266),(930,287),(942,306),(962,328),(996,367),
         (1006,398),(998,431),(977,451),(950,462),(919,459),(893,449),
         (877,438),(870,418),(876,395),(872,357),(870,307),(880,280),(895,265)]
    near=[(905,306),(915,312),(928,326),(941,337),(958,350),(986,375),
          (994,405),(987,431),(967,445),(946,451),(927,449),(913,442),
          (904,434),(902,418),(907,395),(899,362),(894,337),(893,319),(898,309)]
    neck=[(917,326),(925,328),(933,337),(940,345),(955,361),(976,381),
          (988,404),(982,428),(966,441),(947,445),(932,443),(923,436),
          (920,428),(920,414),(924,394),(917,365),(907,347),(907,335),(911,328)]
    rings([outer,mid,near,neck],[5,5,3],frame)
    rings([[(942,367),(957,373),(982,392),(986,412),(979,430),(963,440),
            (946,442),(932,436),(928,422),(933,399),(935,379)],
           [(960,403),(968,403),(975,408),(975,417),(969,427),(960,432),
            (951,431),(946,427),(946,420),(950,413),(954,407)]],[3],frame)
    for r in [9,4]:
        ring(oval(920,342,r,1.12*r,3),frame)
    return [(885,195),(902,205),(918,205),(921,169),(925,169),(973,169),
            (840,230),(854,240),(866,248),(835,261),(838,309),(829,346),
            (824,379),(822,413),(806,448),(832,448),(856,456),(984,258),
            (986,320),(995,310),(997,323),(1016,336),(1051,365),(1056,392),(1024,416)]

def ticks(x,y,xpos,ypos):
    values=["-10³","0","10³","10⁴","10⁵"]
    for axis,pts in enumerate([xpos,ypos]):
        for i,p in enumerate(pts):
            if axis:
                line([x-11,x],[p,p],3)
                label(x-16 if i!=1 else x-26,p,values[i],27,"right")
            else:
                line([p,p],[y,y+12],3)
                label(p+3,y+29,values[i],27)
            if i==0:
                minor=p+(pts[1]-p)*np.arange(1,9)/12
            elif i==1:
                minor=np.r_[p+np.arange(-8,9,2), p+(pts[2]-p)*np.arange(4,12)/12]
            else:
                span=pts[i+1]-p if i<4 else pts[4]-pts[3]
                minor=p+np.log10(np.arange(2,10))*span
            for j,m in enumerate(minor):
                h=9 if j==3 else 5
                if axis and m>y-409:
                    line([x-h,x],[m,m],1.8)
                elif not axis and m<x+409:
                    line([m,m],[y,y+h],1.8)

for i,(x,y,gate,split,title,pct) in enumerate([
    (190,165,434.5,350,"初始状态（第0天）",["1.61","4.84","35.7","57.8"]),
    (705.5,168,934.5,357,"处理后第5天",["28.4","10.3","26.4","34.9"])]):
    frame=box(x,y,409,409,"none","black",1)
    label(x+205,121,title,39)
    for k,(xx,yy,w,h) in enumerate([(x+1,y+1,126-i*3,49-i),
                                    (x+285-i, y+1,123+i*2,48),
                                    (x+1,y+361+i*4,134-i*10,47-i*3),
                                    (x+290-i,y+361+i*2,118+i*2,47-i)]):
        box(xx,yy,w,h,colors[k])
        label(xx+w/2,yy+h/2-1,pct[k]+"%",36)
    points=(left,right)[i](frame)
    dots=ax.scatter(*np.array(points).T,marker="s",s=21,color=colors[4],lw=0,zorder=3)
    dots.set_clip_path(frame)
    line([gate,gate],[y,y+410],2.5)
    line([x,x+410],[split+1-i,split-2*(1-i)],2.5)
    if not i:
        line([x+409,x+410],[y,y+410],2.4)
        line([x,x+409],[y+409]*2,2.4)
    ticks(x,y+409,([216,284,351,462,560],[731,798,866,977,1075])[i],
          ([552,451,352,272,197],[551,483,416,304,206])[i])
    for xx,yy,num,desc in [(x+6,242+i*2,5,"信号甲+"),(x+255+i*4,242+i*2,4,"信号乙+"),
                            (x+6,501+i*7,1,"上限区"),(x+284+i*3,501+i*7,2,"下限区")]:
        label(xx,yy,str(num),32,"left",True)
        label(xx+28,yy,desc,31,"left")

label(73,73,"G",60,bold=True)
label(88,374,"纵向信号 488",35,rotation=90)
label(257,666,"横向信号 711",35,"left")
for dx,dy in [(159,0),(0,-158)]:
    ax.arrow(88.5,668,dx,dy,width=3.7,head_length=22,head_width=19,
             overhang=.36,length_includes_head=True,lw=0,color="black")
for x,k,num,desc in [(189,0,5,"信号甲+ 群组"),(512,1,4,"信号乙+ 群组"),(887,3,2,"下限群组")]:
    box(x,729,39,38,colors[k],"black",3.3)
    label(x+54,746,str(num),36,"left",True)
    label(x+85,746,desc,35,"left")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

