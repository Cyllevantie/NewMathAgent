# -*- coding: utf-8 -*-
"""临界点附近的调制实验示意。曲线及网格数值由图估读，仅供绘图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon, Ellipse
from matplotlib.collections import LineCollection
from scipy.interpolate import CubicSpline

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
scale = .5
fig = plt.figure(figsize=(2167*scale/72,900*scale/72))
ax = fig.add_axes([0,0,1,1],xlim=(0,2167),ylim=(900,0))
ax.axis("off")
pal = ["#326898","#80b5d9","#824aa4","#ef7900","#d20d50","#5577c5","#344f8f","#306b1b","#65a12c","#9bce5c","#f00","#b575b7","#445a65","#adbdc3"]
cm = plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "Blues")
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    p = list(get_palette("auto"))
    pal = [p[i%len(p)] for i in range(len(pal))]
blue,sky,violet,orange,pink,indigo,navy,g1,g2,g3,red,laser,slate,gray = pal
def text(x,y,s,size=24,**kw):
    ax.text(x,y,s,fontsize=size*scale,ha="center",va="center",zorder=12,**kw)
def line(x,y,c="black",w=1.35,**kw):
    return ax.plot(x,y,color=c,lw=w*scale,solid_capstyle="round",dash_capstyle="round",**kw)[0]
def rect(x,y,w,h,c="none",edge="black",lw=1.35,**kw):
    return ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*scale,**kw))
def dot(x,y,r=9,c=sky,e=blue,w=3.4,**kw):
    clip = kw.pop("clip_path", None)
    marker = ax.add_patch(Circle((x,y),r,fc=c,ec=e,lw=w*scale,zorder=7,**kw))
    if clip is not None: marker.set_clip_path(clip)
    return marker
def row(x,y,dx,r,empty=()):
    for i in range(7):
        dot(x+dx*i,y,r,"white" if i in empty else sky,violet if i in empty else blue)
def step(x,y,n):
    dot(x,y,14.8,"white","black",2.3)
    text(x,y,str(n),24)
def arrow(x,y,u,v,c,w):
    ax.arrow(x,y,u-x,v-y,fc=c,ec="none",width=w,head_width=12,head_length=15,length_includes_head=True,overhang=.3,zorder=4)
for x,y,l in [(11,13,'a'),(546,13,'b'),(10,462,'c'),(1103,13,'d'),(1585,13,'e'),(1953,13,'f')]:
    text(x,y,l,32,fontweight='bold',fontfamily='DejaVu Sans')

# a 相图
line([82,82,483],[22,358,358])
for i in range(7):
    x = 82+i*401/6
    line([x,x],[358,345])
    text(x,379,str(i-3).replace("-","−"))
for i in range(5):
    y=22+84*i
    line([82,95],[y,y])
    text(57, y+3,str(1-i).replace("-","−"))
text(282,418,r"$\Delta/|\Omega|$",27)
text(14,189,r"$V_2/|\Omega|$",27,rotation=90)
x=np.linspace(181,479,160)
line(x,CubicSpline([181,247,325,395,479],[246,175,108,64,22])(x),blue,4.6)
line([87,181],[356,246],pink,4.5,ls=(0,(2.4,2.4)))
for y,u in [(61,398),(150,269),(246,171)]: arrow(81,y,u,y,orange,2.1)
dot(181,246,11.8,orange,orange,0)
text(185,84,"无序相")
text(413,108,"伊辛共形场论",22)
text(276,246,"三临界共形场论",22)
text(304,176,r"$\Delta_{\mathrm{c}}\ (V_2)$",26)
text(389,284,r"$Z_2$ 有序相")
row(123.5,112,20.8,6.9)
row(327,318.5,20.8,6.9,(0,2,4,6))

# b 序列及能级示意
for x in [844,887,932,980,1023]: line([x,x],[63,427],"black",4.6)
line([808,1047],[185,185],"black",4.5,ls=(0,(1.8,1.9)))
for x,y,h,lab in [(826,110,51,"$U$"),(828,209,62,None),(831,323,51,"$U'$")]:
    ax.add_patch(FancyBboxPatch((x,y),216,h,boxstyle="round,pad=0,rounding_size=16",fc="white",ec="black",lw=2.3,zorder=4))
    if lab: text(x+105,y+h/2,lab,28)
x=np.linspace(846,1024,240)
line(x,241-20.4*np.sin((x-846)*6*np.pi/178),navy,2.4,zorder=5)
row(841.8,41.5,30.4,8.8)
row(841.8,447.5,30.4,8.8,(0,2,4,6))
for i,(y,ty,s) in enumerate(zip([65,153,253,359,449],[49,120,245,351,446],["初始化","绝热制备","调制","参数扫描","读出"])):
    step(797,y,i+1)
    text(690,ty,s)
text(741,183,r"$|\psi_{\mathrm{c}}\rangle$",27)
rect(572.5,473.5,483,344.5)
text(547,645,"能量",rotation=90)
text(814,843,"0")
text(814,880,r"$\Delta-\Delta_{\mathrm{c}}$",26)
x=np.linspace(572.5,1055.5,600)
for col,amp,sig in [(g3,296,70),(g2,263,72),(g1,230,74)]:
    line(x,482+amp/np.cosh((x-814)/sig)**2,col,4.6)
line([573,1055],[811.5]*2,blue,3.2)
arrow(573,806,814,806,orange,2.2)
arrow(814,712,1053,487,indigo,4.5)
t=np.linspace(0,1,240)
line(813-24*np.sin(6*np.pi*t),711+96*t,navy,2.3)
line([813.5]*2,[710,818],"#aaa",4.5,ls=(0,(4,3)),zorder=5)
for x in [585,937.5]: row(x,539,16.7,6.8,(3,) if x==585 else (0,3,6))
for i,(x,y) in enumerate([(600,784),(706,784),(863,778),(937,631),(1035,569)]): step(x,y,i+1)
text(661,717,"无序相")
text(966,718,r"$Z_2$ 有序相")

# c 光路，逐条绘制光束的强度分布
for x,s in [(109,"局部"),(316,"全局")]:
    y=463 if x==109 else 462
    ax.add_patch(FancyBboxPatch((x,y),173,134,boxstyle="round,pad=0,rounding_size=28",fc="white",ec="black",lw=2.2))
    for j,label in enumerate([s,"失谐量","调制"]): text(x+86,y+36+j*30,label)
line([231,231,254,254],[598,656,656,690],"black",4.6)
line([403]*2,[597,751],"black",4.6)
def poly(xy,c,a=1,z=2):
    ax.add_patch(Polygon(xy,closed=True,fc=c,ec="none",alpha=a,zorder=z))
for t in np.linspace(.01,1,110):
    poly([(196-38*t,653),(196+38*t,647),(196+38*t,694),(196-38*t,700)],red,.011*(1-t)**.5,3)
    poly([(168,708),(245,706),(307,729),(108,729)],red,.006)
for x in np.linspace(108,302,11):
    for t in np.linspace(.02,1,48):
        for y in [743,839]:
            poly([(x-3*t,789),(x+3*t,789),(x+32*t,y),(x-32*t,y)],red,.011*(1-t))
    dot(x,789,4.6,"none",violet,3)
ax.add_patch(Ellipse((208,736.5),287,16.5,fc="white",ec="black",lw=2.2,zorder=4))
poly([(155,689),(234,680),(243,686),(164,696)],"#716766")
poly([(155,689),(164,696),(164,719),(155,712)],"#888")
poly([(164,696),(243,686),(243,709),(164,719)],"#929292")
poly([(165,692),(234,682),(238,684),(168,695)],"#4e3837")
poly([(376,752),(409,748),(433,759),(399,764)],"#7d7d7d")
poly([(376,752),(399,764),(399,850),(376,838)],"#777")
poly([(399,764),(433,759),(433,845),(399,850)],"#999")
poly([(384,762),(391,765),(391,837),(384,834)],"#303030")
for y in np.arange(-13,14,.5): rect(72,789+y,428,.55,laser,"none",0,alpha=.59*np.exp(-(y/6)**2),zorder=5 if y<0 else 6)
text(82,674,"调制器＋偏转器",21)
text(405,877,"偏转器＋偏转器",21)

# d 离散响应热图。各列宽度对应实际扫描区间。
values=np.array([
[31,39,31,38,35,49],[28,28,37,28,30,44],[37,28,32,31,35,57],
[58,43,45,49,56,71],[61,52,57,61,68,73],[43,65,64,51,49,50],
[32,40,47,38,30,31],[31,38,26,29,27,39],[44,28,31,34,32,46],
[48,33,36,33,38,50],[38,48,62,50,62,73],[34,63,66,68,65,60],
[42,42,40,44,36,43],[42,43,42,32,27,32],[31,30,30,24,26,25],
[34,27,28,28,29,51],[32,26,26,33,43,53],[36,34,42,53,61,66],
[46,64,71,49,50,39],[29,61,49,46,32,45],[20,33,28,26,26,44],
[21,24,32,27,26,30],[20,22,29,31,26,32],[25,28,34,24,25,40],
[25,25,16,29,29,28]])/100
edges=[1161,1233,1308,1363.5,1390,1409,1429.5]
ys=np.r_[68.5,np.linspace(84,806,24),822]
for j,rowdata in enumerate(values):
    for i,v in enumerate(rowdata): rect(edges[i],ys[j],edges[i+1]-edges[i]+.3,ys[j+1]-ys[j]+.3,cm((v-.15)/.58),"none",0)
rect(1161,68.5,268.5,753.5)
for y in np.linspace(68.5,821,550): rect(1453,y,37,1.55,cm((822-y)/753.5),"none",0)
rect(1453,68.5,37,753.5)
for i in range(6):
    y=753-129.2*i
    line([1481,1490],[y,y])
    text(1519,y,str(round(.2+.1*i,1)))
text(1472,44,r"$\delta n$",28)
text(1398,47,r"$\Delta_{\mathrm{c}}$",26)
line([1398]*2,[822,69],"black",2.2,ls=(0,(5.7,7.6)))
for x in [1196,1271,1345,1398,1420]: line([x,x],[822,809])
text(1198,843,"−2.71")
text(1397,843,"0")
text(1295,880,r"$\Delta-\Delta_{\mathrm{c}}$ [2π × 兆赫]")
for mid,base,left,right in [(1296,652,599,578),(1237,465,456,376),(1330,413,310,376),(1184,293,293,197),(1301,209,162,170),(1302,218,174,183),(1110,178,175,61),(1243,99,90,26)]:
    x=np.linspace(1162,1429,68)
    y=base+(x-mid)**2*np.where(x<mid,(left-base)/(1162-mid)**2,(right-base)/(1429-mid)**2)
    xy=np.column_stack([x,y])
    opacity=np.interp(y,(ys[:-1]+ys[1:])/2,values[:,0])
    for i,u in enumerate(x): opacity[i]=np.interp(y[i],(ys[:-1]+ys[1:])/2,values[:,np.searchsorted(edges,u)-1])
    opacity=np.clip((opacity-.26)*1.95,.04,1)
    if base in [218,178,99]: opacity*=.21
    if base==465: opacity=np.linspace(.55,.03,len(x))
    if base==293: opacity=np.linspace(.33,.01,len(x))
    curves = ax.add_collection(LineCollection(np.stack([xy[:-1],xy[1:]],axis=1),colors=[matplotlib.colors.to_rgba(red,a) for a in opacity[:-1]],linewidth=3.1,linestyle=(0,(.6,.15)),zorder=3,clip_path=Rectangle((1161,69),268,753,transform=ax.transData)))
    curves.set_clip_path(Rectangle((1161,69),268,753,transform=ax.transData))
for x,yt,yb in [(1161,69,822),(1642,69,821)]:
    for i,y in enumerate(np.linspace(yb,yt,7)):
        text(x-19,y,str(i))
        line([x,x+13],[y,y])
    text(x-55,445,"调制频率 $f$（兆赫）",rotation=90)

# e 跃迁强度与误差线，f 离散能谱
E=rect(1642,69,267,752)
F=rect(2015,69,151,752)
text(1775,17,r"$\delta n$",28)
for x,label in [(1642,"0"),(1908,"0.6"),(1664,"0.2"),(1886,"0.7")]:
    text(x,843 if x in (1642,1908) else 48,label)
    if x in (1664,1886): line([x,x],[69,82])
text(1775,880,"跃迁强度")
text(1854,798,"$L=19$")
text(1960,445,"伊辛共形场论能量（任意单位）",rotation=90)
text(2090,844,"伊辛共形场论",22)
text(2090,874,"能谱")
for i in range(5):
    y=821-157.7*i
    text(1996,y,str(i*2))
    line([2024,2160],[y,y],"black",1)
    if i:
        c=["#cdd8dd","#90a6b2","#506c78","#273238"][i-1]
        line([2024,2160],[y,y],c,4.5,ls=(0,(1.8,1.9)))
        line([1642,1908],[y,y],c,4.5,ls=(0,(3.7,3.7)))
    for x in [[2090],[2090],[2065,2116],[2040,2090,2141],[2034,2062,2090,2118,2147]][i]:
        dot(x,y,9,gray,slate,2.4,clip_path=F)
for y,xs in [(663,[1786]),(505,[1650,1778]),(348,[1643,1655,1758]),(196,[1642,1646,1653,1652,1737])]:
    col={663:"#ff9d9d",505:"#df8585",348:"#ac5353",196:"#793638"}[y] if not os.getenv("NMA_FIG_PALETTE") else pink
    line([1642,xs[-1]],[y,y],col,4.3,alpha=.5)
    for x,v in zip(xs,{663:[663],505:[508,505],348:[368,355,348],196:[263,235,210,181,196]}[y]):
        dot(x,v,8.8,"none",col,4.6,clip_path=E)
Y=[132,164,194,226,257,288,320,351,382,414,445,476,508,539,570,601,633,664,695,727,758,789,821]
X=[1750,1822,1864,1797,1744,1713,1829,1859,1784,1706,1723,1805,1871,1803,1717,1734,1817,1860,1734,1730,1726,1679,1673]
cy=[132,164,194,226,257,280,320,345,382,414,445,476,508,539,570,601,633,658,695,727,758,789,821]
cx=[1750,1822,1862,1797,1744,1721,1829,1871,1784,1706,1723,1805,1871,1803,1717,1734,1817,1864,1734,1695,1692,1692,1692]
t=np.linspace(132,821,500)
line(CubicSpline(cy,cx)(t),t,indigo,4.5,clip_path=E)
for i,(x,y) in enumerate(zip([1804,1748]+X,[69,100]+Y)):
    r=[18,16,18,18,20,17,18,17,19,16,18,16,15,17,18,17,17,18,17,19,15,17,19,13,13][i]
    line([x-r,x+r],[y,y],blue,2.3,clip_path=E)
    dot(x,y,9,sky,blue,2.3,clip_path=E)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

