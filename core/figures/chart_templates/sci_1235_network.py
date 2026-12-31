# -*- coding: utf-8 -*-
"""通用网络与扰动统计示意图。分箱值据图估读，节点连线为固定种子模拟。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle, FancyArrow, PathPatch
from matplotlib.path import Path as MPath
from matplotlib.collections import LineCollection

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
    base = ['#bbbdbf','#f9a51b','#296ba6','#595b5c','#2e359a','#f51c25',
            '#34a154','#0baee9','#cc4b22','#507399','#6d6e71','#818285',
            '#bcb8dd','#b3b5b7','#f36020','#ad2429','#a87c4b']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        p = list(get_palette('auto'))
        return [p[i%len(p)] for i in range(len(base))]
    if os.getenv('NMA_FIG_CMAP'):
        return plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.1,.93,len(base)))
    return base

gray,gold,blue,dark,navy,red,green,cyan,rust,steel,arrowgray,slate,pale,mist,orange,wine,brown = colors()
ink='#231f20'
W,H=2168,928
fig=plt.figure(figsize=(W/120,H/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')

def label(x,y,s,size=20,c=ink,angle=0,bold=False,align='center'):
    ax.text(x,y,s,ha=align,va='center',fontsize=size*.6,color=c,rotation=angle,
            fontweight='bold' if bold else 'normal',zorder=9)

def line(x,y,X,Y,c=ink,width=1.4,dash=None):
    ax.plot([x,X],[y,Y],color=c,lw=width*.6,ls=(0,dash) if dash else '-',solid_capstyle='butt',zorder=2)

def rect(x,y,w,h,fc='none',ec='black',lw=2,z=3,angle=0):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw*.6,
                           angle=angle,rotation_point='center',zorder=z))

def dot(x,y,r=12,fc='white',ec=navy,lw=3.4,z=5):
    ax.add_patch(Circle((x,y),r,fc=fc,ec=ec,lw=lw*.6,zorder=z))

def arrow(x,y,X,Y,c=arrowgray,w=3,trim=0):
    dx,dy=X-x,Y-y
    length=np.hypot(dx,dy)
    a=trim/length
    ax.add_patch(FancyArrow(x+a*dx,y+a*dy,(1-2*a)*dx,(1-2*a)*dy,
                 width=w,head_width=4+w*2.15,head_length=min(10+w*2,(length-2*trim)*.56),
                 length_includes_head=True,overhang=.25,fc=c,ec='none',zorder=3))

def link(a,b,fc=slate,c=arrowgray,w=3,trim=15,box=True,ec='black'):
    x,y=a
    X,Y=b
    arrow(x,y,X,Y,c,w,trim)
    if box:
        rect((x+X)/2-10.3,(y+Y)/2-6.5,20.6,13,fc,ec,1.8,4,np.degrees(np.arctan2(Y-y,X-x)))

def curve(points,c,w):
    ax.add_patch(PathPatch(MPath(points,[1]+[4]*(len(points)-1)),fc='none',ec=c,lw=w*.6,zorder=4))

for x,y,l in [(0,11,'a'),(665,11,'b'),(1167,11,'c'),(1648,11,'d'),(665,495,'e'),(1167,495,'f'),(1648,490,'g')]:
    label(x+11,y,l,32,bold=True)

# a  主网络及三个局部扰动示意。
label(310,49,'网络扰动引起的路径重组',21)
for x,y,w,h in [(1,75,341,815),(425,75,201,348),(425,431,201,271),(425,709,201,182)]:
    rect(x,y,w,h,lw=2.2)
label(117,119,'系统甲\n总产出',20)
arrow(178,91,178,154,w=16)
for x in [153,201]:
    dot(x,169,10,brown,'black',2.7,3)
rect(153,159,48,20,brown,'none',z=4)
for y in [159,179]:
    line(153,y,201,y,'black',2.7)
curve([(211,169),(229,180),(223,163),(241,168)],'black',2.7)
arrow(174,188,121,238,w=6)
arrow(190,188,190,238,w=10)
rows=[257,344,430,519,608,693]
columns=[24,107,190,264,318]
nodes={(i,j):(x,y) for i,x in enumerate(columns) for j,y in enumerate(rows)
       if not (i==3 and j==0 or i==4 and j==5)}
nodes[0,4.5]=(69,576)
faint='#d6d7d8'
def edge(i,j,k,l,*args,**kw):
    link(nodes[i,j],nodes[k,l],*args,**kw)
for i,j,k,l in [(1,0,0,0),(0,0,1,1),(0,1,0,2),(0,2,0,3),(0,3,0,4),
               (0,4,0,5),(0,4.5,0,5),(1,1,1,2),(1,2,0,3),(2,0,2,1),(2,1,2,2),
               (2,2,2,3),(2,2,1,2),(2,4,2,5),(2,5,1,5),(3,3,3,4),(3,4,3,5),(3,4,2,5),(3,5,2,5)]:

    edge(i,j,k,l,w=6 if (i,j) in [(0,3),(1,2),(2,1),(2,5)] else 3)
for ij in [(0,1,1,1),(1,1,2,1),(1,2,0,2),(3,3,2,3),(4,3,3,4),(4,4,3,5),(4,3,4,4)]:
    edge(*ij,'#dedcdc',faint,2,ec='#a8a8a8')
for a,b in [((2,1),(1,0)),((1,0),(2,1)),((3,4),(4,4)),((4,4),(3,4))]:
    edge(*a,*b,c=faint,w=1.6,box=False)
link((107,257),(190,344),'#dedcdc',faint,1.4,ec='#a8a8a8')
for ij,fc,c,w in [((3,1,3,2),green,'#ff9010',5),((3,2,3,3),'#dfa934','#ff9010',5),
                  ((2,3,1,3),green,cyan,3),((1,3,1,4),wine,cyan,3),((1,4,2,4),'#dfae36',cyan,3),
                  ((2,4,2,3),blue,cyan,1.7),((4,1,4,2),'#f1cdbd',faint,2),((4,2,4,3),'#cee7f5',faint,2)]:
    edge(*ij,fc,c,w,ec='#aaa' if ij[0]==4 else 'black')
edge(0,0,0,1,box=False)
edge(1,3,0,4.5,c=cyan,box=False)
nodes[3,0]=(291,257)
edge(2,0,3,0)
edge(3,0,3,1,wine,'#ff9010',5)
edge(3,0,4,1,'#cad3e4',faint,2,ec='#aaa')
for (i,j),(x,y) in nodes.items():
    dot(x,y,ec=pale if i==4 else navy)
label(250,291,'01',23)
label(161,563,'02',23)
arrow(33,710,62,751,w=8)
arrow(97,708,67,751,w=5)
arrow(190,709,190,743,w=2)
label(190,755,'附加输出')
wave=[(14,781),(49,719),(63,815),(110,753),(105,786),(80,792),(56,768),(38,750),(29,777),(14,781)]
curve(wave,ink,3)

ax.add_patch(PathPatch(MPath(wave,[1]+[4]*9),fc='#594941',ec='none'))
arrow(60,790,60,853,w=14)
label(171,845,'系统乙总产出',21)
for y,txt in [(263,'扰动\n01'),(582,'扰动\n02'),(825,'逐个\n扰动')]:
    arrow(342,y,422,y,ink,2.3)
    label(382,y-35,txt,20)
label(525,103,'路径改道')
label(526,403,'旁路输出')
label(525,459,'补偿')
label(525,683,'循环路径')
for col,x in enumerate([478,555]):
    coords=[(515,133),(x,206),(x,287),(x,371)]
    for j,fc in enumerate([['#e9cabe','#cdddc8','#f9e5c4'],[blue,'#ea6935','#4bb8d9']][col]):
        link(coords[j],coords[j+1],fc,ink if col else '#ffdfbd',3 if col else 2,ec='black' if col else '#aaa')
    for u,v in coords:
        dot(u,v,ec=navy if col or u==515 else pale)
label(468,156,'01',21)
for x,y in [(472,156),(589,564)]:
    line(x-8,y-11,x+8,y+11,red,2.5)
    line(x-8,y+11,x+8,y-11,red,2.5)
for x,y,c in [(582,157,blue),(600,239,orange),(600,321,cyan),(545,496,green),(525,570,wine),(539,643,gold)]:
    label(x-19,y,'03',16,c)
    arrow(x,y+20,x,y-21,red,5.8)
for a,b,fc,c in [((566,526),(484,526),green,cyan),((484,526),(484,614),wine,cyan),
                 ((484,614),(566,614),'#ddaa32',cyan),((566,614),(566,526),'#c7cfdd','#cde5f7')]:
    link(a,b,fc,c,4,ec='#aaa' if c!=cyan else 'black')
for x in [484,566]:
    for y in [526,614]: dot(x,y)
dot(444,582)
arrow(479,578,458,582,cyan,3)
label(590,564,'02',20)
for y,n in [(759,'04'),(866,'05')]:
    link((450,y),(532,y))
    dot(450,y)
    dot(532,y)
    label(483,y-21,n,19)
for y in (782,794,806): rect(487,y-2,4,4,ink,'none')
label(580,806,'?',118,red)

# b  覆盖率
def yaxis(x,top,bottom,values,step,title,tx):
    line(x,top,x,bottom)
    for i,value in enumerate(values):
        y=bottom-i*step
        line(x-10,y,x,y)
        label(x-21,y,str(value),20,align='right')
    label(tx,(top+bottom)/2,title,20,angle=90)

yaxis(753,29,345,[0,25,50,75,100],75,'覆盖率（%）',676)
line(753,345,1025,345)
line(753,60,1015,60,red,2,(6,6))
for i,(x,y,txt,name) in enumerate([(791,140,'891/1,308','全部'),(857,100,'434/532','非冗余'),
                                  (923,62,'1,030/1,094','全部'),(989,66,'593/638','可扰动')]):
    rect(x-20,y,40,345-y,gray if i%2==0 else gold,lw=2.5)
    label(x+[-1,0,-16,11][i],y-20,txt,17)
    label(x,365,name,19)
for x,t in [(790,'节点'),(930,'路径')]:
    line(x,402,x,412)
    line(x,412,x+66,412)
    line(x+66,412,x+66,402)
    label(x+33,428,t)
rect(1019,102,111,192,lw=2)
for y,t,n,c in [(186,'非冗余','01',gold),(276,'冗余','02 | 03',blue)]:
    label(1074,y-49,t,20,c)
    label(1074,y-22,n,19,c)
    link((1039,y),(1114,y),trim=10)
    for x in [1039,1114]: dot(x,y,8,lw=2.2)

# c、f、g  估读分箱频数。
def hist(x,base,dx,dy,counts):
    for i,h in enumerate(counts):
        rect(x+i*dx,base-dy*h,dx,h*dy,gray,lw=1.65)
def ticks(x,dx,y,names):
    for i,name in enumerate(names):
        xx=x+i*dx
        line(xx,y,xx,y+10)
        label(xx,y+30,name)
yaxis(1261,25,345,[0,100,200,300],87,'频数',1178)
line(1261,345,1601,345)
hist(1271,345,19.4,.87,[352,0,0,0,130,70,49,45,52,50,51,41,34,45,14,7,1])
ticks(1343,97,345,['0','5','10'])
label(1260,375,'无响应')
line(1337,392,1557,392)
label(1430,410,'$\\log_2$[响应数]')
line(1389,27,1389,345,red,2,(4,4))
label(1484,124,'385/946（40.7%）\n有效扰动\n（响应数 ≥ 5）',19)

# d  对齐的双方向条形图及条件表。
for top,bottom,values,dy,tx in [(19,187,[0,100,200,300],50.8,'响应数'),(281,397,[],40,'$\\log_2$[倍数]')]:
    yaxis(1758,top,bottom,values,dy,tx,1680)
for i,t in enumerate(['0','−1','−2']):
    line(1749,282+40*i,1758,282+40*i)
    label(1738,282+40*i,t,20,align='right')
xs=[1775,1810.5,1846,1882,1909,1937,1973,2008,2044,2071]
for i,(x,h,d) in enumerate(zip(xs,[7,0,3,0,99,0,7,0,0,335],[105,60,56,57,67,51,102,110,101,91])):
    c=blue if i<6 else dark
    rect(x-12.5,187-h*.508,25,h*.508,c,'none')
    rect(x-12.5,282,25,d,c,'none')

    label(x,460,f'节点{[1,2,3,1,2,3,4,5,4,5][i]:02}',18,c,90)
    line(x,397,x,407)
for a,b,x in [(1758,1792,1775),(1794,1827,1810),(1829,1863,1846),(1865,1954,1909),
              (1956,1989,1972),(1991,2025,2008),(2027,2088,2057)]:
    for y,delta in [(194,10),(279,-10),(397,0)]:
        line(a,y,b,y)
        if delta: line(x,y,x,y+delta)
label(1768,28,'路径 2.7.1.1  节点01、02、03',18,blue,align='left')
label(1768,57,'路径 5.4.2.2  节点04、05',18,dark,align='left')
label(1680,237,'扰动',19,angle=90)
for r,s in enumerate(['+−−+','−+−+','−−++']):
    y=213+23*r
    label(1733,y,f'节点0{r+1}',17,blue)
    for x,k in zip([1775,1810,1846,1909],s): label(x,y,k,19,blue)
    if r<2:
        for x,k in zip([1972,2008,2057],['+−+','−++'][r]): label(x,y,k,19,dark)
        label(2114,y,f'节点0{r+4}',18,dark)

# e  仅以通用编号模拟二部网络。边的方向以两种颜色表示。
label(981,525,'385 次有效扰动\n（381 个子系统）',20)
rng=np.random.default_rng(8769)
n=110930
phi=np.linspace(0,2*np.pi,9414,endpoint=False)
theta=np.linspace(0,2*np.pi,385,endpoint=False)
def radial(angles,r):
    return np.column_stack((930+r*np.cos(angles),718+r*np.sin(angles)))
outer=radial(phi,153)
inner=radial(theta,74)
j=rng.integers(0,385,n)
u=1.58-3.95*rng.random(n)**3.7
mix=rng.random(n)
u[mix<.045]=rng.uniform(-np.pi,np.pi,(mix<.045).sum())
i=np.rint(u/(2*np.pi)*9414).astype(int)%9414
edgecolors=np.where((rng.random(n)<.55)[:,None],matplotlib.colors.to_rgba(rust),matplotlib.colors.to_rgba(steel))
ax.add_collection(LineCollection(np.stack((outer[i],inner[j]),axis=1),colors=edgecolors,
                                linewidths=.055,alpha=.105,zorder=1))
dot(930,718,153,'none',mist,4)
dot(930,718,74,'none','black',2.2)
for a,b,u,v in [(958,575,993,549),(816,868,863,805),(1041,856,977,782)]:
    line(a,b,u,v,ink,1.5,(3,3))
label(825,891,'110,930 条连接')
label(1048,875,'9,414 个节点')
rect(715,530,133,134,'white',ink,1.5)
def oval(x,y,name,r=28,sz=19):
    ax.add_patch(matplotlib.patches.Ellipse((x,y),2*r,35,fc=mist,ec='none',zorder=6))
    label(x,y,name,sz)
def fan(x,y,scale):
    oval(x,y,'扰动')
    for k,d in enumerate([-1,-.35,.35,1]):
        X=x+d*scale
        Y=y+(42 if abs(d)==1 else 56)*scale/35
        arrow(x+d*16,y+14,X-d*6,Y-9,steel if d<0 else rust,2.3)
        dot(X,Y,scale*.22,ink,'none')
fan(782,556,35)
label(745,638,'下降\n节点',19,steel)
label(820,638,'上升\n节点',19,rust)

# f
yaxis(1260,534,847,[0,10,20,30,40,50],62.5,'扰动次数',1182)
line(1260,847,1589,847)
hist(1273,847,15.8,6.25,[3,1,2,9,7,6,15,19,9,17,8,31,21,40,43,54,36,33,13,18])
ticks(1273,63.2,847,['0','0.2','0.4','0.6','0.8','1.0'])
label(1425,913,'响应节点中上升节点的比例')
fan(1334,521,38)
label(1315,611,'上升占比 =',16)
line(1367,610,1465,610)
label(1416,596,'红色节点数',16,rust)
label(1416,631,'红蓝节点总数',16)

# g
yaxis(1759,533,848,['0','500','1,000','1,500'],105,'节点数',1659)
line(1759,848,2082,848)
hist(1759,848,323/14,.21,[1352,995,1583,1108,1345,798,756,537,494,268,158,36,4,1])
ticks(1759,323/7,848,[str(i) for i in range(1,9)])
label(1920,912,'$\\log_2$[入度 + 1]')
dot(2006,644,14.5,ink,'none')
for k,(x,y) in enumerate([(1925,603),(1971,572),(2033,570),(2077,601)]):
    oval(x,y,'扰动'+str(k+1),27,15)
    arrow(x+(2006-x)*.28,y+(644-y)*.28,2006+(x-2006)*.22,644+(y-644)*.22,steel if k<2 else rust,2.3)
label(2007,693,'节点\n入度 = 红色与蓝色\n输入连接数之和',16)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)


