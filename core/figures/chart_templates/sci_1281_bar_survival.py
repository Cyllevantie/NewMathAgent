# -*- coding: utf-8 -*-
"""多组系统响应。点位和曲线按图估读，P 值沿用图中标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    base = ['#747474','#007fff','#bce5bf','#4e87b1','#99ce72','#2f69d4','#38d100','#3069d5','#b0b0b2','#a4329d','#dc2000']
    if os.environ.get('NMA_FIG_PALETTE') or os.environ.get('NMA_FIG_CUSTOM_COLORS'):
        pal = list(get_palette('auto'))
        return [pal[i%len(pal)] for i in range(len(base))]
    if os.environ.get('NMA_FIG_CMAP'):
        return plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.08,.94,len(base)))
    return base

c = colors()
W,H = 2169,1876
s = .4
fig = plt.figure(figsize=(W*s/72,H*s/72))
ax = fig.add_axes([0,0,1,1], xlim=(0,W),ylim=(H,0))
ax.axis('off')

def label(x,y,t,align='center',size=24,**kw):
    ax.text(x,y,t,ha=align,va='center',fontsize=size*s,**kw)

def line(xs,ys,col='black',lw=1.3,**kw):
    ax.plot(xs,ys,color=col,lw=lw*s,solid_capstyle='butt',solid_joinstyle='miter',**kw)

def dot(x,y,i,d=17.5,m='o'):
    ax.plot(x,y,ls='none',marker=m,ms=d*s,mec='black',mew=2*s,mfc=c[i])

def leg(x,y,i,t,bar=None,m='o',d=17.5):
    if bar is not None:
        line([x-20,x+20],[y,y],bar,3.4)
    dot(x,y,i,d,m)
    label(x+(30 if bar is not None else 20),y,t,'left',23,linespacing=1.25)

def p(x,y,v,w):
    line([x-w/2,x+w/2],[y,y])
    label(x,y-22,'$P$ '+v,size=23)

def vp(x,y1,y2,v):
    line([x,x],[y1,y2])
    label(x+6,(y1+y2)/2,'$P$ '+v,'left',22)

def axis(x,b,w,top,ys,vals,title,offset):
    line([x,x,x+w],[top,b,b])
    for y,v in zip(ys,vals):
        line([x-14,x],[y,y])
        label(x-22,y,str(v),'right')
    label(x-offset,(b+top)/2,title,rotation=90,size=23,linespacing=1.25)

def group(x,i,coords,mean=None,width=36,d=17.5):
    xx,yy=np.asarray(coords).T
    dot(x+xx,yy,i,d)
    if mean is not None:
        line([x-width/2,x+width/2],[mean,mean],lw=2.5)

def conditions(x,centers,negative):
    for row,t in enumerate(['条件一','条件二']):
        label(x,512+31*row,t,'right',22)
        for j,xc in enumerate(centers):
            label(xc,512+31*row,'−' if row and j<negative else '+')

for t,x,y in zip('abcdefghijkl',[35,537,913,1411,1825,35,496,954,1464,35,518,1163],[14]*5+[598]*4+[1195]*3):
    label(x,y,t,'left',32,fontweight='bold',fontfamily='DejaVu Sans')

# 第一排为两种条件下的响应读数。
for j,(x,w,limit,offset,title,lx,centers,neg) in enumerate([
    (203,262,5000,131,'输出信号一\n（单位/毫升）',130,[240,290,378,430],2),
    (661,175,60,95,'输出强度\n（占峰值的百分比）',642,[714,781],0),
    (1073,264,5000,131,'输出信号一\n（单位/毫升）',1055,[1108,1161,1248,1302],2),
    (1574,175,2500,135,'输出信号二\n（单位/毫升）',1540,[1624,1699],2),
    (1949,175,60,94,'输出强度\n（占峰值的百分比）',1936,[1998,2074],0)]):
    vals=np.linspace(0,limit,7 if limit==60 else 6,dtype=int)
    axis(x,482,w,132,482-350*vals/limit,[f'{v:,}' for v in vals],title,offset)
    conditions(x,centers,neg)
    leg(lx,25,0 if j<2 else 2,'基准输入组' if j<2 else '标准系统组')
    leg(lx,67 if j<3 else 73,1 if j<2 else 3,'调节输入组' if j<2 else '停用模块系统组')

for x,y,v,w in [(265,128,'> 0.9999',54),(406,128,'< 0.0001',54),(749,140,'= 0.0039',68),
                (1137,141,'> 0.9999',54),(1276,141,'< 0.0001',54),(1663,140,'= 0.1839',76),(2036,140,'< 0.0001',76)]:
    p(x,y,v,w)
for x,i in [(238,0),(290,1),(1108,2),(1161,3)]:
    group(x,i,[(u,482) for u in (9,-9,3,0,-4)],482)
group(378,0,[(0,169),(8,208),(-3,203),(2,213),(-9,216)],202)
group(430,1,[(0,298),(9,317),(-9,326),(0,352),(0,391)],337)
group(714,0,[(-18,211),(0,201),(18,206),(0,221),(18,225),(-18,233)],216,54)
group(781,1,[(0,221),(-6,239),(7,252),(-17,249),(19,248),(-5,269)],247,54)
group(1249,2,[(9,183),(3,180),(-3,187),(-9,173),(0,254),(6,255),(-6,266)],213)
group(1302,3,[(-9,292),(9,290),(0,305),(9,335),(0,351),(0,369),(0,391)],333)
group(1624,2,[(-16,211),(16,214),(-16,241),(16,244),(0,279),(16,318),(-16,330)],262,50)
group(1699,3,[(-16,268),(0,273),(16,271),(-16,287),(16,291),(8,316),(-8,327)],290,50)
group(1998,2,[(-5,182),(16,182),(-16,188),(6,185)],185,49)
group(2074,3,[(-6,234),(16,235),(-17,245),(5,241)],238,49)

# 对数刻度面板。
def logarithmic(x,b,w,top,n,title,offset,xs):
    vals=np.arange(2,n+1,2)
    axis(x,b,w,top,b-(b-top)*(vals-1)/(n-1),[f'$10^{{{k}}}$' for k in vals],title,offset)
    label(x+8,b+25,'施加外部激励','right',23)
    for pos in xs:
        label(pos,b+25,'+')

for x,lx,v,zone in [(206,187,'0.0005','甲'),(659,641,'0.0006','乙')]:
    logarithmic(x,1072,175,722,14,'区域'+zone+'单位质量计数',96,[x+49,x+124])
    leg(lx,611,4,'标准系统')
    leg(lx,649,5,'停用模块系统')
    p(x+87,731,'= '+v,76)
group(256,4,[(0,806),(0,826),(4,846),(-4,848),(-8,899),(-8,921),(0,914),(8,909),(0,935),(0,1001),(0,1031),(8,1072),(-8,1072),(16,1072),(-16,1072),(0,1072)],926,50)
group(331,5,[(17,758),(-5,769),(17,783),(-5,792),(-16,785),(6,826),(-5,819),(-16,860),(-16,887),(6,876),(-5,876),(17,881),(6,897),(-5,909)],833,50)
group(709,4,[(0,862),(0,881),(-16,887),(0,899),(0,917),(-16,935),(0,951),(-16,955),(16,954),(0,972),(0,1072),(16,1072),(-16,1072)],888,50)
group(784,5,[(5,787),(16,788),(-5,799),(-16,790),(5,820),(5,840),(-5,835),(5,872),(-5,872),(-16,903),(16,919),(5,923),(-16,934)],803,50)

def time_axis(x,b,w,maximum,step,low):
    survival=low==0
    vals=np.arange(low,101 if survival else 1,25 if survival else (10 if low==-40 else 5))
    scale=312/100 if survival else (350/40 if low==-40 else 330/25)
    ys=b-(vals-low)*scale
    axis(x,b,w,ys[-1]-(31 if survival else 0),ys,vals,'保持率（%）' if survival else '系统温度变化\n（相对基线，%）',92 if survival else 113)
    for t in range(0,maximum+1,step):
        xx=x+t*w/maximum
        line([xx,xx],[b,b+14])
        label(xx,b+35,str(t))
    label(x+w/2,b+73,'激励后时间（小时）',size=23)
    return lambda t: x+np.asarray(t)*w/maximum, lambda a: b-(np.asarray(a)-low)*scale

def response(i,ts,vals,errors):
    xs,ys=X(ts),Y(vals)
    line(xs,ys,lw=2.5)
    for x,y,e in zip(xs,ys,errors):
        line([x,x],[y-e,y+e],lw=2.5)
        for yy in (y-e,y+e):
            line([x-10,x+10],[yy,yy],lw=2.5)
    dot(xs,ys,i)

def steps(i,t,v,end,m='o',col=None):
    ax.step(X(t),Y(v),where='post',color=c[i] if col is None else col,lw=3.6*s)
    dot(X(t)[end],Y(v)[end],i,m=m)

for x in [1045,1527]:
    leg(x,611,6,'标准系统','black' if x==1045 else c[6])
    leg(x,651,7,'模块停用组','black' if x==1045 else c[7])
vp(1229,597,653,'< 0.0001')
vp(1714,603,659,'= 0.0003')
X,Y=time_axis(1095,1072,175,24,12,-40)
response(7,[0,12,24],[0,-13.5,-13.9],[0,15,27])
response(6,[0,12,24],[0,-23.3,-30.1],[0,12,25])
X,Y=time_axis(1570,1072,515,96,12,0)
steps(7,[0,24,36,48,96],[100,80,73.3,66.6,66.6],slice(1,None))
steps(6,[0,12,24,36,48],[100,80,66.6,20,0],slice(1,None))

for i,t in enumerate(['无转换功能的输入信号','模块编码型输入信号','模块截短编码型输入信号']):
    leg(163,1240+38*i,i+8,t,d=14)
    leg(557,1240+38*i,i+8,t,'black')
logarithmic(204,1791,210,1442,12,'区域乙单位质量计数',99,[245,309,371])
p(309,1376,'= 0.3616',127)
p(274,1419,'= 0.0059',57)
p(335,1457,'= 0.0390',57)
group(246,8,[(-4,1498),(3,1485),(-8,1486),(-3,1480),(14,1500),(8,1511),(2,1505),(-14,1501),(-8,1512),(-3,1511),(3,1525),(-3,1530)],1503,42,14)
group(309,9,[(0,1524),(0,1515),(-14,1537),(14,1542),(6,1550),(9,1543),(-6,1548),(-3,1543),(3,1567),(-3,1573)],1544,42,14)
group(372,10,[(5,1482),(-5,1482),(-9,1496),(9,1498),(0,1511),(-9,1516),(14,1520),(0,1522),(-14,1521),(9,1517),(5,1549),(0,1541),(-5,1559)],1516,42,14)
vp(881,1220,1277,'< 0.0001')
vp(897,1277,1332,'< 0.0001')
vp(1015,1222,1334,'= 0.6641')
X,Y=time_axis(654,1786,330,8,2,-25)
line([654,984],[1456,1456],lw=2.3,ls=(0,(4,3)))
response(10,[0,3,6],[0,-4.65,-9.1],[0,10,11])
response(9,[0,3,6],[0,-9.85,-17],[0,20,18])
response(8,[0,3,6],[0,-5.95,-9.55],[0,11,11])

for i,t in enumerate(['无转换功能信号','模块编码信号','截短编码信号']):
    leg(1208,1215+70*i,8+i,t+'\n标准系统组','black' if i==0 else c[8+i])
    if i<2:
        leg(1746,1202+73*i,8+i,t+'\n缺失模块系统组','black' if i==0 else c[8+i],'^')
vp(1426,1298,1387,'= 0.0016')
line([1556,1556],[1201,1376])
label(1563,1320,'$P$ = 0.1451','left',22)
vp(1576,1200,1300,'< 0.0001')
vp(2042,1188,1305,'> 0.9999')
X,Y=time_axis(1283,1788,515,84,12,0)
steps(10,[0,24,48,72],[100,88.9,77.8,77.8],-1)
steps(9,[0,12,24,36,48,72],[100,90,30,20,10,10],-1)
steps(8,[0,72],[100,100],-1,'^','black')
steps(9,[0,74],[100,100],-1,'^','black')
steps(8,[0,76],[100,100],-1,col='black')

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.025,facecolor='#FFFFFF')
plt.close(fig)


