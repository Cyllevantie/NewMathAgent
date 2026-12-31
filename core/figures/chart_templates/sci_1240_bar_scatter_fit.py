# -*- coding: utf-8 -*-
"""前向与回溯关联。图中数值按参考图估读，仅供版式复刻。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Ellipse, FancyArrowPatch
import numpy as np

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
    base = ["#0023FA", "#FF510B", "#4B7237", "#425169", "#835F36"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.12,.82,.49,.25,.65])
    return base

blue, orange, green, arrow, brown = colors()
W, H = 1655, 2209
unit = .45
fig = plt.figure(figsize=(W/160, H/160))
ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
ax.set_axis_off()

def txt(x,y,s,size=23,rot=0,ha="center",bold=False):
    ax.text(x,y,s,ha=ha,va="center",fontsize=size*unit,rotation=rot,
            weight="bold" if bold else "normal",linespacing=1.08,zorder=10)

def line(xs,ys,c="black",w=2.2,alpha=1):
    ax.plot(xs,ys,color=c,lw=w*unit,alpha=alpha,solid_capstyle="butt",zorder=5)

def box(x,y,w,h,c="none",ec="none",lw=0):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw*unit))

def poly(points,c,ec="none",w=0):
    ax.add_patch(Polygon(points,facecolor=c,edgecolor=ec,lw=w*unit,joinstyle="round"))

def flow(x,y,x2,y2,curve=0):
    ax.add_patch(FancyArrowPatch((x,y),(x2,y2),arrowstyle="<|-|>" if curve else "-|>",
        connectionstyle=f"arc3,rad={curve}",lw=4*unit,mutation_scale=10*unit,
        color=arrow,shrinkA=0,shrinkB=0,joinstyle="miter"))

def icon(x,y,k,label,level=0):
    # 四种数据模块共用相同的锚点与占位尺寸
    if k==0:
        poly([(x-65,y),(x-57,y-98),(x+57,y-98),(x+65,y-28),(x+49,y),(x-65,y)],"white",blue,4)
        poly([(x-65,y),(x-49,y-28),(x+65,y-28),(x+49,y)],blue)
        for i in [-57,57]:
            line([x+i,x+i-8],[y-98,y],blue,3.5)
        line([x-57,x-49],[y-98,y-28],blue,3)
        for r in range(4):
            for j in range(6):
                box(x-45+j*17-r*3,y-25+r*7,3,1.8,"white")
    elif k==1:
        light = .44*np.array(matplotlib.colors.to_rgb(orange))+.56
        for dx in (-65,49):
            poly([(x+dx,y),(x+dx+16,y-24),(x+dx+16,y-99),(x+dx,y-75)],light,orange,4)
        box(x-49,y-99,114,75,"none",orange,4)
        box(x-65,y-75,114,75,"none",orange,4)
        for j in range(1,16):
            line([x-65+j*7.125,x-49+j*7.125],[y,y-24],orange,1)
        for i in range(1,6):
            line([x-65+i*2.67,x+49+i*2.67],[y-i*4]*2,orange,1)
        for j in range(level):
            cx=x+(j-(level-1)/2)*16
            poly([(cx-6,y-28),(cx+4,y-71),(cx+2,y-51),(cx+8,y-53),(cx-4,y-27),(cx-1,y-46)],"#FFEC21","black",2)
    elif k==2:
        for dx in (-65,65):
            line([x+dx]*2,[y-80,y-19],green,4)
        for dy in (-80,-19):
            ax.add_patch(Ellipse((x,y+dy),130,37,facecolor=green if dy==-80 else "white",edgecolor=green,lw=4*unit))
        for i in range(-1,2):
            for j in range(-3+abs(i),4-abs(i)):
                ax.add_patch(Ellipse((x+j*18,y-19+i*10),15,6,angle=-30,facecolor=green))
    else:
        poly([(x-75,y-75),(x-60,y-99),(x+75,y-99),(x+62,y-24),(x+46,y),(x-62,y)],"white","black",4)
        poly([(x-75,y-75),(x-60,y-99),(x-46,y-24),(x-62,y)],"#AAAAAA","black",4)
        poly([(x-62,y),(x-46,y-24),(x+62,y-24),(x+46,y)],brown,"black",4)
        line([x-75,x+60,x+75],[y-75,y-75,y-99],"black",4)
        line([x+60,x+46],[y-75,y],"black",4)
        for j,h in enumerate([16,28,39]):
            box(x-24+j*20,y-31-h,14,h,"#648CC1","black",2.8)
    txt(x,y+(35 if "\n" in label else 21),label,22)

def days(x,y,w,positions,ds):
    box(x,y,w,60,"none","black",4.5)
    for p,d in zip(positions,ds):
        txt(p,y+30,f"第 {d} 天")

for y,s in [(13,"前向关联与回溯关联对比"),(894,"低强度与高强度输入下的回溯关联对比")]:
    txt(836,y,s,23)
    line([25,1648],[37 if y==13 else 922]*2)
for i,(x,y) in enumerate([(0,63),(865,63),(1228,63),(0,948),(1336,948),(0,1621),(749,1621)]):
    txt(x,y,"abcdefg"[i],32,ha="left",bold=True)
for x,y,s in [(215,77,"数据编码"),(604,77,"数据检索"),(346,960,"数据编码"),(984,960,"数据检索")]:
    txt(x,y,s)
for i,off in enumerate([0,375]):
    txt(17,290+off,["回溯关联","前向关联"][i],23,90)
    days(51,106+off,329,[119,302],[1,3])
    days(429,106+off,331,[500,695],[4,5])
    y=340+off
    icon([119,302][i],y,0,"基准组")
    icon([302,119][i],y,1,"扰动组\n（有输入）",3)
    icon(505,y,1,"扰动组\n（无输入）")
    icon(695,y-63+i*10,0,"基准组")
    icon(695,y+87+i*10,2,"新设组")
    for x in [187,382]:
        flow(x,y-48,x+42,y-48)
    flow(576,y-77,620,y-117+i*10)
    flow(576,y-46,620,y-6+i*10)
for i,off in enumerate([0,311]):
    days(35,986+off,638,[178,523],[1,3])
    days(736,986+off,509,[809,987,1178],[4,5,6])
    y=1163+off
    txt(12,y-48,["低强度输入","高强度输入"][i],21,90)
    icon(105,y,0,"基准组")
    icon(249,y,3,"离线 1")
    icon(452,y,1,["扰动组\n（低强度）","扰动组\n（高强度）"][i],1+i*2)
    icon(600,y,3,"离线 2")
    icon(804,y,1,"扰动组\n（无输入）")
    icon(989,y,0,"基准组")
    icon(1180,y-3,2,"新设组")
    for x in [326,685,875,1062]:
        flow(x,y-46,x+42,y-46)
    flow(1008,y+49,1174,y+49,.29)
    txt(1090,y+104,"顺序交替")

def axes(x,end,t,b,labels=True,scatter=False):
    line([x,x],[t,b])
    line([x-11,end],[b,b])
    for v in (range(-15,31,5) if scatter else range(0,101,20)):
        y=b-(b-t)*((v+15)/45 if scatter else v/100)
        line([x-11,x],[y,y])
        if labels:
            txt(x-22,y,str(v),20,ha="right")
    return lambda v:b-(b-t)*np.asarray(v)/100

def bar(x,w,c,mean,err,pts,scale):
    box(x-w/2,scale(mean),w,scale(0)-scale(mean),c)
    line([x,x],[scale(mean),scale(mean+err)],c,3.5)
    line([x-w*.21,x+w*.21],[scale(mean+err)]*2,c,3.5)
    if pts:
        ax.scatter([x]*len(pts),scale(pts),s=(15.3*unit)**2,edgecolors="black",facecolors="none",linewidths=3.8*unit,alpha=.39,zorder=6)

def bracket(x1,x2,y,y1,y2,stars):
    line([x1,x1,x2,x2],[y1,y,y,y2])
    txt((x1+x2)/2,y-10,stars,22)

for x,y in [(874,400),(1237,400),(1345,1247),(21,1896)]:
    txt(x,y,"响应率（%）",22,90)
for x,s in [(1004,"回溯"),(1097,"前向"),(1394,"回溯"),(1575,"前向")]:
    txt(x,78,s)
S=axes(953,1146,117,682)
bar(1004,68,orange,50,3.5,[79.7,68,64.4,62.8,61,60,59.5,58,56.7,49.2,48,46.8,43.5,41,36.4,31.7,27,22.6,21.4],S)
bar(1097,69,orange,48,3.7,[83.4,67.8,59.8,58.3,50.5,49.4,48.1,47.3,46.8,46.4,42.9,37.4,27.1,23.4],S)
txt(1050,711,"扰动组\n（无输入）",20)
txt(1050,758,"检索情境")
for i,x in enumerate([1316,1497]):
    S=axes(x,x+154,117,682,i==0)
    if i==0:
        bar(1355,63,blue,41.7,6.3,[64.3,54.7,54.6,49.4,38.2,31.9,31.8,8.3],S)
        bar(1433,63,green,24.2,4,[41.8,37.1,27,24.5,22.7,16.7,16.5,6.8],S)
    else:
        bar(1536,63,blue,21.1,4.2,[46,36.8,31.9,31.5,24.5,20.6,20.1,14.8,13,10.3,6.8,2.4],S)
        bar(1614,63,green,24.4,4,[48.2,30,25.2,23.8,20.5,19,14.7,13.3],S)
    for j in range(2):
        txt(x+24+78*j,722,["基准组","新设组"][j],20,45)
bracket(1355,1433,280,280,412,"*")
txt(1484,774,"检索情境")
S=axes(1425,1622,1033,1466)
for i,x in enumerate([1485,1570]):
    txt(x,980,["低强度","高强度"][i])
bar(1485,72,orange,32.8,2.8,[50.4,38.3,36.4,35.4,34.7,33,31,30,21.2,20.4],S)
bar(1570,72,orange,60.8,3.9,[85.8,78.7,70.5,69.3,64.1,62.3,58.3,53.3,51.5,47.5,47.1,41.3],S)
bracket(1486,1570,1054,1200,1054,"****")
txt(1523,1485,"扰动组（无输入）",20)
txt(1523,1520,"检索情境")

for i,x in enumerate([101,374]):
    S=axes(x,x+237,1657,2135,i==0)
    txt(x+113,1635,["低强度输入","高强度输入"][i])
    txt(x+113,2187,"检索情境")
    for j,c in enumerate([blue,green]):
        bar(x+60+106*j,85,c,[[26.8,23.5],[46.4,34.5]][i][j],2 if j==0 else 1.6,[],S)
        txt(x+60+106*j,2154,["基准组","新设组"][j],20)
    pairs=([(38,25.7),(37.7,20),(30,25),(29.5,20),(27.6,33.5),(24,24.3),(20.6,20),(18.2,28),(18,16.5)]
           if not i else [(68.5,42),(64.2,40.4),(62.4,42.5),(52,38.3),(51.7,34.4),(46.4,29.4),(43.5,35.6),(41,36),(37.5,31.7),(31,24.5),(29.6,28.8),(27.8,30.8)])
    for pair in pairs:
        line([x+60,x+166],S(pair),"black",3.7,.49)
bracket(436,542,1785,1785,1914,"***")
txt(770,1897,"基准组与新设组的\n响应率差值（%）",22,90)
txt(1259,2195,"扰动组检索响应率（%）")
for i,x in enumerate([865,1271]):
    axes(x,x+382,1661,2134,i==0,True)
    txt(x+191,1635,["低强度输入","高强度输入"][i])
    X=lambda v:x+(np.asarray(v)-15)*382/73
    Y=lambda v:2134-(np.asarray(v)+15)*473/45
    for v in [20,40,60,80]:
        line([X(v)]*2,[2134,2145])
        txt(X(v),2163,str(v),20)
    px,py=([20,29.5,37.1,49.1,20.3,32,33.1,35.6,29.7,34.4],[17.9,10,6,12.3,0,1.5,.5,.4,-6.2,-9.5]) if not i else ([41.4,47.5,47,51.4,53.1,58,61.8,63.8,68.6,69.8,78,85],[4.8,.7,-3.5,7.1,17.2,23.5,5.3,6.2,16.4,20,13.4,25.7])
    ax.scatter(X(px),Y(py),s=(22*unit)**2,c=[orange],edgecolors="none",zorder=6)
    line(X([min(px),max(px)]),Y([3.55,2.96] if not i else [2.1,23]),orange,3.7)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

