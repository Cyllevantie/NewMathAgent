# -*- coding: utf-8 -*-
"""数据汇总及分布示意。表格为图中读数，点云、密度与矩阵为估读重建。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Polygon
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb, LinearSegmentedColormap
import numpy as np
from scipy.stats import gaussian_kde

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
rng = np.random.default_rng(8715)
colors = ['#fa7770','#244334','#c0041d','#e9ef00','#7acde3','#04037d','#397800']
pal = os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
if pal:
    p = list(get_palette("auto"))
    colors = [p[i % len(p)] for i in range(len(colors))]
salmon, green, red, yellow, sky, navy, leaf = colors
def scale(name, stops):
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    if pal:
        stops = ['#eeeeee',salmon,green]
    return LinearSegmentedColormap.from_list(name,stops)
purple = scale('purple',['#dddddd','#9664e1','#2300f6'])
heat = scale('heat',['#d4d4d4','#fc9e79','#f91800'])
div = scale('div',['#4a76ca','#bcc0e0','#fffdfb','#f7a482','#c00009'])
W,H = 1743,768
u = .6
fig = plt.figure(figsize=(W*u/72,H*u/72))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
def txt(x,y,s,n=20,ha='center',c='black',b=False,r=0):
    ax.text(x,y,s,fontsize=u*n,ha=ha,va='center',color=c,weight='bold' if b else 'normal',rotation=r,zorder=10)
def line(x,y,X,Y,w=1.6,c='black'):
    ax.plot([x,X],[y,Y],lw=w*u,color=c,solid_capstyle='butt',zorder=6)
def rect(x,y,w,h,c='none',ec='none',lw=1,**kw):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=ec,lw=lw*u,**kw))
def dots(x,y,d,c,alpha=1,z=4):
    ax.scatter(x,y,s=(np.asarray(d)*u)**2,color=c,lw=0,alpha=alpha,zorder=z)
def gradient(x,y,w,h,cm=None,color=None):
    t=np.linspace(0,1,65)
    polys=[]
    for a,b in zip(t,t[1:]):
        X,Y=(x,y+a*h) if cm else (x+a*w,y)
        dx,dy=(w,(b-a)*h) if cm else ((b-a)*w,h)
        polys.append([(X,Y),(X+dx,Y),(X+dx,Y+dy),(X,Y+dy)])
    fc=cm(1-t[:-1]) if cm else [(*to_rgb(color),.31*(1-a)**1.55) for a in t[:-1]]
    ax.add_collection(PolyCollection(polys,facecolors=fc,edgecolors='none',antialiased=False,zorder=.3))
def bar(x,y,w,h,cm,values,n):
    gradient(x,y,w,h,cm)
    for v,Y in zip(values,np.linspace(y+2,y+h-2,len(values))):
        txt(x+w+2,Y,v,n,'left')
        line(x,Y,x+1.6,Y,.7,'white')
        line(x+w-1.6,Y,x+w,Y,.7,'white')
for x,y,w,h,name in [(72,72,1598,153,'A'),(72,237,454,456,'B'),(535,237,1135,457,'C')]:
    rect(x,y,w,h,ec='#a0a0a0')
    txt(x+23,y+21,name,34,b=True)
for y in [98,134,205]:
    line(158,y,1569,y)
for y,s in zip([115,151,187],['系统甲数据集','样本总量','指标六高值数']):
    txt(169,y,s,20,'left',leaf if y==187 else 'black',True)
for i,(x,a,b) in enumerate(zip([398,537,672,803,935,1067,1200,1350,1494],
                               [942,6910,2885,269,1922,1841,10797,1172,694],
                               [20,126,43,44,42,140,51,12,31]),1):
    txt(x,115,f'数据集 {i:02}',19)
    txt(x,151,a)
    txt(x,187,b)
txt(1609,152,'指标六高值',18,r=90)
txt(1634,152,'均值+2标准差',18,r=90)
txt(130,255,'系统甲局部区域（分组样本）',21,'left')
dots(123,283,11,'#ef0000' if not pal else red)
txt(134,284,'高值组共41个，来自5批',18,'left',red)
dots(384,285,11,'#d1d1d1')
txt(399,284,'低值或零值',17,'left')
for y,s in [(357,'数据集 10'),(480,'数据集 11'),(621,'数据集 12')]:
    txt(125,y,s,20,r=90)
txt(199,429,'10 个样本',18,c=red)
txt(318,425,'指标六',20)
txt(446,425,'指标四',20)
txt(145,552,'目标组共20个，来自3批',18,'left',red)
txt(418,677,'高值阈值为均值+2标准差',17)
for j,(s,c) in enumerate(zip(['目标组','分组乙','分组丙','其他'],[yellow,sky,navy,'#bdbdbd'])):
    dots(296,579+24*j,15,c)
    txt(315,579+24*j,s,18,'left')

# 以若干有方向的椭圆和带状路径建立各降维空间。
def cloud(parts):
    data=[]
    for x,y,a,b,angle,count in parts:
        t=rng.uniform(0,2*np.pi,count)
        r=np.sqrt(rng.random(count))
        dx,dy=a*r*np.cos(t),b*r*np.sin(t)
        q=np.radians(angle)
        data.append(np.column_stack((x+dx*np.cos(q)-dy*np.sin(q),y+dy*np.cos(q)+dx*np.sin(q)))+rng.normal(0,.85,(count,2)))
    return np.concatenate(data)
p1=cloud([(39,58,24,18,10,370),(37,33,22,8,13,148),(51,46,17,7,78,90),
          (13,25,14,6,57,83),(9,13,10,4,97,50),(68,36,16,3,-22,46),
          (81,27,5,2,-60,14),(63,10,9,2,-57,14)])
p2=cloud([(14,26,12,4,0,25),(9,29,7,3,36,13),(24,38,10,3,69,21),
          (34,18,12,3,-65,22),(51,7,15,3,-9,33),(72,10,10,3,19,18),
          (83,33,10,3,89,21),(76,46,9,3,-50,13),(43,53,12,3,50,23),
          (57,60,12,4,-32,24),(60,73,13,4,44,22),(73,79,10,4,52,20),(72,69,6,3,-35,9)])
for j,x in enumerate([155,271,399]):
    xx,yy=p1.T
    vv=purple(np.where(rng.random(len(xx))<.022,rng.random(len(xx))*.65,0))
    if j==1:
        vv[((yy<5) & (xx>50))|(xx>82)]=purple(.58)
    dots(x+xx,323+yy,4.7,'#bcbcbc' if j==0 else vv, .83)
    xx,yy=p2.T
    vv=purple(np.where(rng.random(len(xx))<.05,rng.random(len(xx))*.55,0))
    if j:
        vv[np.argmin(abs(xx-40)+abs(yy-52))]=purple(1.)
        dots(x+xx*.98,444+yy*.95,4.1,vv,.88)
    else:
        dots(x+xx,444+yy,3.8,'#bdbdbd')
        sel=rng.choice(len(xx),10,replace=False)
        dots(x+xx[sel],444+yy[sel],3.2,red)
        dots([220,223,236,238],[333,320,343,345],3.4,red)
for x,y,values in [(365,331,[2,1,0]),(494,345,['2.0','1.5','1.0','0.5','0.0']),
                   (365,450,['2.0','1.5','1.0','0.5','0.0']),(495,471,[2,1,0])]:
    bar(x,y,8,43,purple,values,10)
p3=cloud([(208,594,21,12,104,103),(203,642,34,19,-10,260),(202,663,21,7,39,68),
          (224,671,12,6,-26,44),(185,628,17,14,25,91),(223,632,21,9,32,70),(189,586,7,1,30,9)])
dots(*p3.T,4,'#bcbcbc',.88)
for args,c in [((166,617,15,7,-60,85),navy),((222,606,8,3,18,16),sky),((271,596,4,1,0,11),yellow)]:
    dots(*cloud([args]).T,3.6,c)
dots([212,224,269],[653,679,596],3,navy)
txt(590,258,'系统乙早期结构样本',21,'left')
txt(590,285,'数据集 13',21,'left')
txt(1658,263,'数据分析团队，2025 年',21,'right')

# 每列含两组，保留零值堆积，在非零样本上计算平滑密度。
names=['指标一','指标二','指标三','指标四','指标五','指标六','指标七']
cols=[595,725,848,959,1072,1188,1315]
steps=[44,95,70,40,40,47,71]
ticksets=[[0,1,2,3],[0,.5,1],[0,.5,1,1.5,2],[0,1,2,3],[0,1,2,3],[0,1,2,3],[0,.5,1,1.5,2]]
for j,(x,dy,ticks) in enumerate(zip(cols,steps,ticksets)):
    txt(x+35,320,names[j],21)
    line(x,345,x,498,2.2)
    line(x-1,498,x+72,498,2.2)
    for tick in ticks:
        Y=491-tick*dy
        line(x-6,Y,x,Y,2.2)
        txt(x-9,Y,f'{tick:.1f}' if .5 in ticks else str(tick),20,'right')
    for k,col in enumerate([salmon,green]):
        center=x+20+35*k
        gradient(center-18,345,35,151,color=col)
        N=100 if not k else [1420,43,750,188,143,152,112][j]
        if j==1:
            N=5 if not k else N
        loc,sd=([(1.07,.43),(.17,.22),(1.11,.43),(2,.95),(2.18,1),(1.94,.32),(.96,.4)] if not k else
                [(1.65,.44),(.49,.46),(.49,.41),(.83,.81),(1.15,.82),(.59,.53),(.69,.46)])[j]
        data=rng.normal(loc,sd,N)
        if k and j in [2,3,5]:
            data=np.abs(data)**1.4
        data=np.clip(data,0,138/dy)
        if k or j in [1,2,3,4,6]:
            data=np.r_[data,np.zeros(([110,650,330,430,480,460,470][j] if k else (240 if j==1 else 8)))]
        if k and j!=5:
            data=np.r_[data,136/dy]
        grid=np.linspace(min(data),max(data),150)
        density=gaussian_kde(data,bw_method=(.09 if k or j==1 else .35))(grid)
        widths=15*density/density.max()
        ax.fill_betweenx(491-grid*dy,center-widths,center+widths,color=col,alpha=.84,edgecolor='black',lw=1.4,zorder=2)
        dots(center+rng.uniform(-14,14,len(data)),491-data*dy,2.85,'black',.93)
rect(1189,344,34,84,ec=red,lw=2,ls=(0,(3,3)),zorder=8)

# 同一低维投影上的六个信号通道
proj=cloud([(17,65,19,5,-39,146),(25,67,15,5,-44,95),(23,56,16,3,-24,79),(53,10,8,1,-145,41)])
for j,x in enumerate([576,709,851,994,1137,1279]):
    txt(x+36,531,names[j],21)
    xx,yy=proj.T
    val=np.where(rng.random(len(xx))<[.84,.02,.18,.01,.005,.005][j],rng.beta(2,2,len(xx)),0)
    val[yy<24]=rng.uniform(0,[.6,.04,.99,.96,.94,.84][j],sum(yy<24))
    order=np.argsort(val)
    dots(x+xx[order],551+yy[order],2.95,heat(val[order]),.8)
    levels=[[3,2,1,0],['1.0','0.5','0.0'],['1.5','1.0','0.5','0.0'],[3,2,1,0],[3,2,1,0],[2,1,0]][j]
    bar([659,788,933,1076,1223,1368][j],567,11,56,heat,levels,16)
ax.add_patch(Ellipse((1332,562),32,18,angle=42,fc='none',ec=red,lw=1.3,zorder=5))
for X,Y in [(630,663),(566,597)]:
    ax.arrow(566,663,X-566,Y-663,width=2,head_width=12,head_length=14,length_includes_head=True,color='black',lw=0)
txt(551,634,'降维轴2',15,r=90)
txt(594,681,'降维轴1',15)
for x,c,s in [(683,salmon,'高值组'),(861,green,'低值或零值')]:
    gradient(x,653,51,32,color=c)
    rect(x+11,662,36,14,c)
    txt(x+58,668,s,19,'left')
txt(1131,669,'阈值为均值+2标准差',19)
txt(1315,668,'目标组占8.72%',20,c=red)

# 气泡面积对应占比，色调表示平均值。
txt(1530,304,'样本',21)
line(1459,307,1459,643,2.3)
line(1458,643,1602,643,2.3)
avg=np.array([[.98,-.41,-.36,-.32,-.46],[1,-.48,-.27,-.38,-.44],[.98,-.41,-.22,-.38,-.31],
              [1,-.42,-.21,-.41,-.26],[.76,-.36,-.59,.16,-1],[1,-.49,-.34,-.44,-.49],
              [1,-.51,-.34,-.4,-.48],[1,-.37,-.52,-.46,-.45],[-1,.035,-.93,.12,.57]])
sizes=[[8,2.5,3,2.8,2.5],[18,2.5,4,2.5,3],[19,2.5,5.6,2.7,2.5],[18,3,2.5,3.5,2.5],
       [18,13,6,16,6],[19,4,4,4,3],[16,4,4,8,4],[18,12,8,13,14],[19,19,15,20,19]]
xs=np.arange(5)*27.25+1475
for j,x in enumerate(xs):
    line(x,643,x,648,2)
    txt(x,659,['目标','簇1','簇2','簇3','簇4'][j],13)
for j,name in enumerate(['指标八','指标七','指标五','指标九','指标十','指标六','指标四','指标三','指标一']):
    y=330+36.35*j
    line(1454,y,1459,y,2)
    txt(1449,y,name,14,'right')
    dots(xs,np.full(5,y),sizes[j],div((avg[j]+1)/2))
txt(1634,359,'平均值',16)
gradient(1617,377,14,73,div)
for i,s in enumerate(['1','0','−1']):
    txt(1643,397+i*25,s,11)
    line(1617,397+i*25,1620,397+i*25,.8,'white')
txt(1631,485,'占比 (%)',15)
for i,d in enumerate([6,10,13]):
    dots(1620,513+i*17,d,'black')
    txt(1643,513+i*17,25*(i+1),13)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

