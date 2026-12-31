# -*- coding: utf-8 -*-
"""多指标响应图。点阵与散点均为按视觉分布估读的示例数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Wedge, FancyBboxPatch
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors = ["#b3e4b7","#99be73","#609c77","#5887a9","#7d6b9f","#74b8b6",
          "#193d78","#711707","#2965a3","#a42314","#458bbd","#c54329",
          "#db7050","#ee9458","#68b2cd","#f7c18d","#b6b6b6"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.92,len(colors)))
cmap = LinearSegmentedColormap.from_list("response",["#395986","#64abd1","#d1e7f0","#fafafa","#fed4bc","#f09d82","#c74453","#812c49"])
if os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
rng = np.random.default_rng(8843)
fig = plt.figure(figsize=(2111/144,1373/144))
ax = fig.add_axes([0,0,1,1],xlim=(0,2111),ylim=(1373,0))
ax.axis("off")
def t(x,y,s,size=20,align="center",**kw):
    ax.text(x,y,s,fontsize=size/2,ha=align,va="center",**kw)
def line(x,y,X,Y,c="black",w=1.8,**kw):
    ax.plot([x,X],[y,Y],color=c,lw=w/2,solid_capstyle="butt",**kw)
def box(x,y,w,h,fc="none",ec="black",lw=1.7):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw/2))
def dot(x,y,r,c,ec="none"):
    ax.add_patch(Circle((x,y),r,fc=c,ec=ec,lw=.6))
def arrow(x,y,X,Y,c="black",width=2):
    ax.annotate("",(X,Y),(x,y),arrowprops=dict(mutation_scale=1.5 if width>2 else 1,arrowstyle="simple,head_width=5,head_length=7,tail_width="+str(width/2),color=c,lw=0))
for x,y,s in [(1,16,"a"),(1,447,"b"),(1,846,"c"),(551,16,"d"),(551,604,"e")]:
    t(x,y,s,31,"left",weight="bold")
# 数据处理示意：信号通道、数据块、索引与分组。
t(280,33,"多源信号的分段编码\n与组合特征构建",21)
for x,n in [(65,1),(310,3)]:
    for j in range(3):
        xx=np.linspace(x,x+85,60)
        yy=96+21*j+3*np.cos((xx-x)/10+j)
        ax.plot(xx,yy,color="black",lw=2,zorder=.6)
        ids=([8,25],[8,15],[8,16,25,40])[j] if n==1 else ([45],[10,28,35],[7,17,26,36,44,53])[j]
        for i in ids:
            dot(xx[i],yy[i],9.4,colors[(i+j)%4 if i in (45,40,10,7) else 3],"black")
    t(x+42,167,f"信号 {n:02}")
    t(x+115,117,"+",25)
    ax.add_patch(Wedge((x+179 if n==1 else x+145,133),33,180 if n==1 else 270,270 if n==1 else 360,fc=colors[2 if n==1 else 3],ec="black",lw=1.2))
    t(x+161,167,f"模块 {n+1:02}")
for x,sign in [(240,-1),(325,1)]:
    line(x,220,x+sign*64,206,w=4,zorder=.6)
    for i in range(5):
        dot(x+sign*(18+12*i),215-i*1.6,9.5,colors[2 if i==0 else 3],"black")
for i,(x,y,a,c) in enumerate([(272,231,180,2),(294,231,270,3),(272,243,90,12),(294,246,0,13)]):
    if i==3:
        ax.add_patch(Wedge((x+10,y+9),33,0,90,fc=colors[4],ec="k",lw=1.7))
    ax.add_patch(Wedge((x,y),33,a,a+90,fc=colors[c],ec="k",lw=1.25))
for x,y,s in [(133,212,"通道 1"),(437,212,"通道 2"),(197,261,"簇群 1"),(403,261,"簇群 2 / 3"),(220,299,"索引"),(278,301,"+"),(278,329,"或")]:
    t(x,y,s)
for x in (76,317):
    xx=np.linspace(x,x+157,151)
    yy=336+7*np.sin((xx-x)*.098+3)
    for j in range(5):
        k=slice(30*j,30*j+31)
        ax.plot(xx[k],yy[k],color=["black","#b4535b"][j%2],lw=4.1)
    ax.scatter(x+166,328,s=47,c="#b4535b",marker="p")
    if x==317:
        for i in range(4,150,15):
            dot(xx[i],yy[i],5.5,colors[5])
    else:
        t(119,317,"01"); t(180,317,"02")
ax.add_patch(FancyBboxPatch((393,291),51,25,boxstyle="round,pad=0,rounding_size=9",fc=colors[5],lw=1))
t(418,303,"03",18,color="white")
t(280,368,"双通道数据序列（原始 / 已编码）")
arrow(282,388,282,423)
t(280,449,"按特征匹配数据块并提取响应值",21)
def block(x,y,a,c):
    tr=matplotlib.transforms.Affine2D().rotate_deg_around(x,y,a)+ax.transData
    ax.add_patch(FancyBboxPatch((x-29,y-21),58,42,boxstyle="round,pad=1,rounding_size=10",fc=c,ec="black",lw=1.1,transform=tr))
    for i in range(3):
        ax.add_patch(Rectangle((x-18,y-11+i*9),[35,25,31][i],4,fc="white",ec="none",transform=tr))
for x,y,a,c,X,Y in [(166,509,-20,16,196,554),(241,511,4,2,217,554),(320,519,21,2,240,553),(389,516,15,3,340,556),(341,500,-6,5,0,0),(175,746,40,3,210,707),(288,739,-29,4,260,704),(309,752,-40,5,0,0),(413,745,16,16,410,702)]:
    if X: arrow(x,y,X,Y)
    block(x,y,a,colors[c])
for x,y,c,s in [(204,573,2,"03"),(263,574,3,"01"),(324,574,3,"01"),(220,652,3,"01"),(260,652,3,"01"),(310,652,3,"01"),(361,652,3,"01"),(412,652,1,"02")]:
    w=50 if c!=3 else 34
    ax.add_patch(FancyBboxPatch((x-w/2,y-15),w,30,boxstyle="round,pad=0,rounding_size=8",fc=colors[c],lw=1.2))
    t(x,y,s,19,color="white");line(x,y+19,x,y+27)
for y,x,n in [(615,115,18),(693,117,15)]:
    t(75,y,"序列"+str(1 if y==615 else 2),18)
    for i in range(n):
        t(x+i*20.7,y,f"{(i*7+y)%31:02}",16,color="#c74951" if i%3==1 else "black")
for i,c in enumerate([12,2,3,13]):
    ax.add_patch(Wedge((484,675),30,90*i,90*i+90,fc=colors[c],ec="black",lw=1.1))
arrow(282,787,282,823)
# 双向响应散点与带引线的重点指标
t(283,861,"基于双向响应比值的\n组合特征定量分析",21)
line(95,1090,475,1090,"#cccccc",2);line(285,900,285,1280,"#cccccc",2)
line(95,899,95,1280,w=2.3);line(95,1280,476,1280,w=2.3)
for i in range(-8,9,4):
    x=285+i*21.6;y=1090-i*21.6
    line(x,1280,x,1288);t(x,1300,str(i))
    line(87,y,95,y);t(82,y,str(i),20,"right")
t(282,1341,"正向响应比值的对数变换\n$\\log_2$（组合状态 / 基准状态）")
t(24,1092,"反向响应比值的对数变换\n$\\log_2$（基准状态 / 组合状态）",rotation=90)
xx=np.r_[rng.normal(.8,.72,168),rng.normal(3,1,153),rng.normal(5.5,1,36),rng.normal(-1.7,1.2,16)]
yy=-xx*.84+rng.normal(0,.46,len(xx))
xx=np.r_[xx,-4,5.3,-.1];yy=np.r_[yy,4.3,5,-7]
sc=LinearSegmentedColormap.from_list("sc",[colors[3],"#aaa6a6","#ed243f" if not os.getenv("NMA_FIG_PALETTE") else colors[1]])
ax.scatter(285+21.6*xx,1090-21.6*yy,s=7,c=sc(np.clip(.5+.07*(xx-yy),0,1)),lw=.22,edgecolors="white")
arrow(324,1054,204,932,"#338fc1",7);arrow(234,1136,340,1245,"#ca0020",7)
t(315,951,"组合后\n响应降低");t(205,1200,"组合后\n响应升高")
for i,(x,y,X,Y) in enumerate([(223,1034,196,1034),(273,1075,248,1060),(275,1081,248,1080),(285,1090,238,1100),(294,1098,254,1124),(317,1123,306,1147),(285,1090,330,1058),(294,1098,342,1079),(336,1140,340,1105),(422,1158,422,1125),(433,1164,447,1148),(380,1197,366,1215),(392,1186,410,1206),(432,1243,442,1226),(420,1248,402,1251),(425,1266,404,1270)]):
    line(x,y,X,Y,w=1.25)
    dot(x,y,5.8,"black");dot(x,y,3.3,sc(np.clip(.5+(x-285)/160,0,1)))
    t(X,Y,f"指标{i+1:02}",15,"right" if X<x else "left",bbox=dict(fc="white",ec="none",pad=.15))
# 分段条与类别矩阵，列号从零开始。
t(680,21,"抑制型特征组合",21,"left");t(1812,41,"增强型特征组合",21,"right")
bars=[(47,6,[(681,1104)]),(65,7,[(1038,1815)]),(90,8,[(786,952)]),(90,9,[(1037,1142),(1163,1226),(1604,1648),(1732,1773)]),(110,10,[(868,1102)]),(110,11,[(1247,1372),(1438,1479),(1521,1605),(1649,1733),(1773,1815)]),(130,12,[(1605,1815)]),(151,13,[(1417,1604),(1691,1816)]),(172,14,[(682,724)]+[(744+41.6*i,765+41.6*i) for i in range(7)]),(171,15,[(1732,1834)]),(189,16,[(702,786),(911,951)]+[(1500+42*i,1520+42*i) for i in [0,1,2,5,6,7]])]
for y,c,ranges in bars:
    if len(ranges)>1: line(ranges[0][0],y,ranges[-1][1],y,"#999999",4,ls=(0,(1,1.2)),zorder=.2)
    for l,r in ranges: box(l,y-4.8,r-l,9.6,colors[c])
for i,y in enumerate([88,110,151]):t(679,y,["特征 09","特征 27","编码层"][i],20,"left")
for i,y in enumerate([88,110,130,151,172,193]):t(1855,y,["特征 04","特征 05","特征组 3","特征组 4","变体 01","特征 20"][i],18,"left")
box(680,213,1153,352,"#f8fbef","#c1c1c1")
for x in np.linspace(700,1813,54):line(x,214,x,564,"#f0f2ef",1)
for y in np.linspace(240,539,12):line(681,y,1832,y,"#f0f2ef",1)
rows=["变体 01","特征 04","特征 09","特征 14","特征 18","特征 23","特征 27","特征 05","特征 08","特征 12","特征 16","特征 20","编码层"]
def indices(spec):
    for item in spec.split():
        a,*b=map(int,item.split("-"))
        yield from range(a,(b or [a])[0]+1)
masks=[{4:"50-54"},{0:"17-21 23-25 44-45 50-51",2:"27-32 36-37 40-43 46-49 52-53"},{1:"5-6",2:"7-12",3:"19 24-30 36 42-53"},{3:"19 24-28 37 42-53"},{3:"18 29 44-53"},{3:"18 44-53"},{2:"9-12 15-19",1:"13-14",3:"21-22 44-53"},{3:"34-43 48-53"},{3:"35-43 48-53"},{3:"34-43 48-53"},{3:"23 25 28 32-33 38-43 45 47-53"},{1:"1-2 39 41 43 49 51 53",2:"3-4 11-12"},{5:"0 1 3 5 7 9 11 13 15"}]
xs=np.linspace(689.5,1823.5,55)
for i,row in enumerate(masks):
    y=226+i*27.38;t(670,y,rows[i],19,"right")
    for c,spec in row.items():
        for j in indices(spec):dot(xs[j],y,9,colors[c])
for x in (1027,1362,1507):t(x,587,"*",23)
# 两个半圆分别表示正反向响应，半径表示信号强度。
data=[
[(-2.8,"0-8 10 13 15")],[ (2,"0 1 3 5 7 9 11 13 15")],
[(4,"1-4 7 9 11-13 15 19 39 41 43 49 51 53"),(1.8,"0 5 6 8 10 14 16-18 27-29 34-37 42 48")],
[(-3.7,"1-4 11 12 39 41 43 49 51 53")],
[(1.6,"0 1 3 13 25 26 44 45 50"),(4.2,"5-12"),(-1.8,"31 32")],[(4.2,"5-12")],
[(1.8,"9-12 15-17 35-39 40-43 48-51 53"),(3,"18 19")],
[(3.6,"9-12 15-19"),(1.8,"13 14 44-53"),(-.8,"0 1 3")],
[(-1.6,"0 1 3 5 7"),(1.35,"9-12 15-19 49-51 53")],
[(-1.5,"0 1 3 5 7 13 20-23 27-32 36 37 40-53"),(1.2,"8-12 14 16-19")],
[(3.1,"18 34-41"),(4.5,"19 24-28 42-53")],[(3,"18 35 37-40"),(4.5,"19 24-28 36 42-53")],
[(3,"27-32 40-43 46-53"),(4.5,"29 36 37 40 43 49 53")],[(3.1,"27-32 38 39 44-53"),(4.4,"29 36 37 40-43 46-49 52-53")],
[(1.5,"18 24-29 34-37"),(4.4,"35-53")],[(1.5,"18 24-28 31 34"),(4.3,"35-53")],
[(1.25,"24 26 33 35-45 47-49 54"),(2.8,"38-43 46 50-53"),(4.4,"50 51 53")],
[(-.9,"0-7 9 11 13 15"),(1,"18-22 25-30 34-43 46-51"),(-2.4,"54")]]
patches=[];fills=[]
for i,groups in enumerate(data):
    top=[597,681,762,845,929,1009,1092,1173,1256][i//2]
    y=top+17+36*(i%2)
    if i%2==0:box(680,top,1153,69,"#fcfcfc","#bcbcbc")
    t(670,y,("†" if i in (9,12,14) else "")+f"指标 {i+1:02}",19,"right")
    values=rng.normal(0,.12,55)
    for v,s in groups:
        for j in indices(s):values[j]=v+rng.normal(0,.38)
    for j,x in enumerate(xs):
        for side in range(2):
            r=rng.uniform(6.8,8.1) if i not in [4,5,10,11,13,14,15,16] or abs(values[j])>2 else rng.uniform(2,7)
            v=values[j]+rng.normal(0,.16)
            if side and i in (5,11,13,15,16) and rng.random()<.17:v*=.25
            patches.append(Wedge((x+.2-side*.4,y),r,-90+180*side,90+180*side))
            fills.append(cmap(np.clip(.43+v*.125,0,1)))
ax.add_collection(PatchCollection(patches,facecolor=fills,edgecolor="none"))
for y,s in [(226,"组合特征构成"),(251,"状态类型"),(375,"模块变体"),(443,"编码特征"),(635,"指标响应"),(659,"$\\log_2$（高 / 低）"),(869,"$\\log_{10}$（信号强度）")]:
    t(1855,y,s,20,"left")
for x,y,c,s in [(1863,281,0,"一级"),(2009,281,1,"二级"),(1863,308,2,"三级"),(1863,336,3,"偏移"),(1863,403,4,"变体 01"),(1863,469,5,"编码层")]:
    dot(x,y,8.5,colors[c],"black");t(x+17,y,s,20,"left")
box(1856,684,61,61)
for i,v in enumerate([1.,.82]):ax.add_patch(Wedge((1886,714),20,-90+180*i,90+180*i,fc=cmap(v),ec="white",lw=.25))
line(1896,704,1921,694,w=1.2);line(1879,713,1921,713,w=1.2)
for i,s in enumerate(["正向响应","反向响应","（倒数）"]):t(1924,689+23*i,s,19,"left")
for x,v in zip(np.linspace(1865,2068,7),[-4,-2,-1,0,1,2,4]):
    t(x,770,str(v));dot(x,795,9,cmap(float((v+4)/8)))
t(1855,822,"降低",20,"left");t(2071,822,"升高",20,"right")
for i,r in enumerate([3,5,6.5,9]):dot(1905+30*i,895,r,"black")
t(1868,896,"≤4");t(2033,896,"≥10")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
plt.close(fig)

