# -*- coding: utf-8 -*-
"""基于参考图估读的示意数据，各曲线、晶格和球棍均为矢量图元。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator, FuncFormatter
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyArrowPatch, Ellipse
import numpy as np
from scipy.interpolate import PchipInterpolator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix",
                     "axes.linewidth":.72,"font.size":13,"lines.linewidth":1.05,
                     "xtick.major.pad":4,"ytick.major.pad":4,"axes.labelsize":17.6})
colors=['#434343','#fc2424','#0069e7','#0aa358','#bf6051','#1214ed','#f5eb00','#599ed6','#ff0000','#f99555']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv('NMA_FIG_CMAP'):
    colors=plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.1,.9,10))
gray,red,blue,green,rust,navy,gold,sky,scarlet,orange=colors
rng=np.random.default_rng(8755)
W,H=2901,2456
fig=plt.figure(figsize=(W/240,H/240),dpi=120)
def label(x,y,s,fs=13,**kw):
    fig.text(x/W,1-y/H,s,fontsize=fs,va='center',**kw)
for p,x,y in zip('ABCDEFGH',[4,980,1968,2,1928,2,956,1975],[27,27,27,806,806,1679,1679,1679]):
    label(x,y,p,18,weight='bold',fontfamily='Arial')
def panel(x,y,w,h,xlim,ylim,xlabel,ylabel):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.set(xlim=xlim,ylim=ylim,xlabel=xlabel,ylabel=ylabel)
    a.xaxis.set_minor_locator(AutoMinorLocator(2))
    a.yaxis.set_minor_locator(AutoMinorLocator(2))
    a.tick_params(width=.7,length=3)
    a.tick_params(which='minor',width=.7,length=1.55)
    a.xaxis.set_label_coords(.5,-.154 if y<100 else -.238)
    a.yaxis.set_label_coords(-.257 if y<100 else -.25,.54 if y<100 else .5)
    return a
def key(a,x,y,names,cs,dy=.106,markers=False):
    for i,(name,c) in enumerate(zip(names,cs)):
        yy=y-dy*i
        a.plot([x,x+.077,x+.154],[yy]*3,color=c,transform=a.transAxes,
               marker='s' if markers and i<2 else None,markevery=[1],ms=2.4)
        a.text(x+.174,yy,name,va='center',transform=a.transAxes)
a=panel(242,71,690,556,(.01,50),(0,5000),'时间差（微秒）','计数')
a.set_xscale('log')
a.set_xticks([.01,.1,1,10],['0.01','0.1','1','10'])
a.set_yticks(range(0,5001,1000))
x=np.unique(np.r_[.02,.06,.1,.14,.18,.22,.26,.3,.335,.375,.415,.45,.49,.53,.58,.62,.66,np.arange(.7,1.5,.034),np.geomspace(1.5,50,125)])
def peak(center,sigma,height):
    return height*np.exp(-.5*(np.log(x/center)/sigma)**2)
p1=peak(.26,.225,1540)
p2=peak(.44,.56,3500)
m1=p1+110*np.exp(-x/1.1)*(x>.44)+rng.normal(0,22,len(x))
m2=np.interp(np.log(x),np.log([.02,.06,.1,.14,.18,.22,.26,.3,.335,.375,.415,.45,.49,.53,.58,.62,.66,.7,.74,.78,.82,.9,1,1.3,1.6,2,3,5,10,25,50]),
             [0,0,500,1580,2590,3330,3310,3640,3740,3920,4040,3970,3930,3810,3260,2930,2580,2330,2410,1720,1470,1220,880,540,315,235,145,80,25,0,0])
m2+=rng.normal(0,28,len(x))
for c,v,z in [(gray,m1,600),(red,m2,3100)]:
    a.plot(np.r_[x,50,50],np.r_[np.maximum(v,0),z,5000 if z>600 else z],'-s',color=c,ms=2.5)
a.plot(x,p1,color=blue)
a.plot(x,p2,color=green)
key(a,.597,.94,['原始态','处理乙','峰Ⅰ','峰Ⅱ'],[gray,red,blue,green],markers=True)
b=panel(1241,68,682,548,(0,4),(0,7000),'幅值（伏）','计数')
b.set_xticks(range(5))
b.set_yticks(range(0,7000,2000))
for c,start,values in [
(gray,.94,[0]*23+[15,20,30,40,90,170,250,360,600,850,1150,1550,2050,2400,2900,3550,4350,4650,5150,5450,6050,6300,6500,6050,5950,5800,5000,4530,4100,3450,2920,2420,1700,1350,1010,630,270,280,165,90,40,20,10,0]),
(red,.94,[26,37,36,47,28,38,20,25,23,15,12,11,16,18,13,9,17,12,7,15,14,19,26,52,72,97,168,260,430,580,840,1050,1480,1930,2350,2880,3450,4050,4420,4650,4880,5510,5860,5730,5360,5470,5410,4990,4490,3920,3540,3300,2700,2230,1620,1290,990,650,410,394,265,152,98,66,42,14,0]),
(blue,.7,[0,1260,2020,2170,2260,2170,2000,1830,1480,1260,1230,1090,985,915,903,841,780,720,755,697,748,790,765,955,1190,1310,1660,2040,2520,2990,3620,4390,4680,5380,5480,5800,6320,6310,6160,6090,5860,5560,4930,4410,3710,3260,2700,2220,1630,1320,1050,710,528,345,244,170,120,71,43,24,13,5,0])]:
    xx=start+.04*np.arange(len(values))-(.045 if c is gray else 0)
    b.plot(np.r_[xx,4],np.r_[values,0],color=c)
key(b,.025,.93,['原始态','处理甲','处理乙'],[gray,red,blue])
c=panel(2176,69,678,547,(100,350),(100,1e6),'温度（开尔文）','计数')
c.set_yscale('log')
t=np.linspace(124,321,900)
v=PchipInterpolator([124,130,135,142,150,157,164,175,185,202,227,243,251,258,267,273,282,294,305,320,321],
                    [2600,1150,410,75,140,65,200,840,1250,1600,1450,1300,790,490,90,280,930,1080,1180,1630,1540])(t)
noise=rng.normal(size=t.size)
v+=noise*np.where(t<175,190,145)
v[(v<100)|((t>138)&(t<164)&(np.sin(t*.84)<.45))]=np.nan
c.plot(t,v,color=gray,lw=.96)
t=np.linspace(133,321,345)
v=PchipInterpolator([133,139,142,153,166,171,176,181,186,193,200,206,217,233,245,260,268,282,291,302,311,321],
                    [2800,2600,2800,3500,3740,4290,6800,16400,42600,99000,141000,155000,161000,146000,129000,108000,91000,73000,64000,49500,51000,47100])(t)
c.plot(np.r_[133,t],np.r_[1200,v+rng.normal(size=len(t))*(165+.005*v)],color=red)
key(c,.578,.948,['原始态','处理乙'],[gray,red])

# D：错列晶格，按投影方向连接邻接节点
d=fig.add_axes([0,1-1600/H,1900/W,800/H])
d.set(xlim=(0,1900),ylim=(1600,800))
d.axis('off')
def draw_model(edges,atoms):
    segs=[]; cols=[]
    for p,q,color in edges:
        mid=(np.array(p)+q)*.5
        segs.extend([[p,mid],[mid,q]])
        cols.extend([to_rgb(color),to_rgb(color if color is gold else '#55575d')])
    rgb=np.array(cols)
    for width,factor,shine in [(2.05,.18,0),(1.5,.84,0),(.69,1,.22)]:
        d.add_collection(LineCollection(segs,linewidths=width,colors=np.clip(rgb*factor+shine,0,1),zorder=1))
    xy=np.array([p for p,color in atoms])
    rgb=np.array([to_rgb(color) for p,color in atoms])
    for radius,offset,factor,shine in [(3.35,0,.12,0),(3.02,0,.56,0),(2.72,1,.79,0),(2.32,1.9,.94,0),(1.9,2.6,.95,.04),(1.23,3,.91,.12),(.55,3,.5,.48)]:
        d.scatter(xy[:,0]+offset,xy[:,1]-offset,s=(2*radius)**2,c=np.clip(rgb*factor+shine,0,1),lw=0,zorder=2)
white='#ffffff'
carbon='#787779'
edges=[];atoms=[]
def molecule(center,angle,complexity):
    co,si=np.cos(angle),np.sin(angle)
    def at(x,y):
        return tuple(center+np.array([co*x-si*y,si*x+co*y]))
    atoms.append((at(0,0),white if not complexity else carbon))
    for sx in [-1,1]:
        for sy in [-1,1]:
            p,q=at(sx*30,sy*30),at(sx*49,sy*50)
            edges.extend([(p,at(0,0),navy),(p,q,navy)])
            atoms.extend([(p,navy),(q,white)])
            if complexity and sx==sy:
                for off in [-1,1]:
                    r=at(sx*30+off*16,sy*30-off*16)
                    edges.append((p,r,navy))
                    atoms.append((r,white))
    if complexity:
        p=at(13,13)
        edges.extend([(p,at(0,0),carbon),(p,at(-30,30),carbon)])
        atoms.append((p,carbon))
for dx,dy in [(0,0),(870,5)]:
    for row in range(5):
        for col in range(3-row%2):
            x=342+dx+306*col+153*(row%2)
            y=880+dy+157.5*row
            atoms.append(((x,y),rust if not dx or row!=2 else gray))
            for sx in [-1,1]:
                for sy in [-1,1]:
                    for u,vv in ((.4,.61),(.53,.47)):
                        if 0<=row+sy<5:
                            p=(x+sx*153*u,y+sy*157*vv)
                            q=(x+sx*153,y+sy*157.5)
                            if 340+dx<=q[0]<=956+dx:
                                if sy>0:
                                    atoms.append((p,rust))
                                    edges.extend([(p,(x,y),rust),(p,q,rust)])
                                continue
                        edges.append(((x+sx*81*u,y+sy*84*vv),(x,y),gray))
        for col in range(2+row%2):
            if dx and row==0 and col==0: continue
            molecule(np.array([495+dx+306*col-153*(row%2),884+dy+156*row]),rng.choice([0,.03,.48,-.41]),(col+row)%3!=0)
chain=[(181,982),(148,1030),(171,1077),(138,1125),(170,1168),(138,1216),(164,1263),(130,1311)]
for i,p in enumerate(chain):
    color=navy if i in (0,2,5,7) else carbon
    atoms.append((p,color))
    if i: edges.append((p,chain[i-1],color))
    for u,vv in [((1 if i%2==0 else -1)*41,0)]+({0:[(-16,-33)],3:[(-20,16)],4:[(18,-14)],7:[(18,34)]}.get(i,[])):
        q=(p[0]+u,p[1]+vv)
        atoms.append((q,white))
        edges.append((p,q,color))
draw_model(edges,atoms)
edges=[];atoms=[]
chain=[(1323,1273),(1323,1237),(1363,1217),(1372,1172),(1417,1154),(1437,1129),(1482,1111),(1488,1071),(1526,1055),(1529,1026)]
for i,p in enumerate(chain):
    atoms.append((p,gold))
    if i: edges.append((p,chain[i-1],gold))
    if 0<i<9:
        q=(p[0]+(-1)**i*29,p[1]+(-1)**i*21)
        atoms.append((q,gold))
        edges.append((p,q,gold))
draw_model(edges,atoms)
d.add_patch(Ellipse((564,1120),472,192,angle=-47,fill=False,edgecolor=scarlet,lw=2.9,ls=(0,(4,3)),zorder=4))
for start,end,col,style in [((1015,1194),(1110,1194),sky,'arc3'),((1278,1028),(1166,890),scarlet,'arc3'),((1450,1210),(1574,1336),scarlet,'arc3')]:
    d.add_patch(FancyArrowPatch(start,end,connectionstyle=style,arrowstyle='Simple,tail_width=7,head_width=14,head_length=7',mutation_scale=1,color=col,lw=0,zorder=5,shrinkA=0,shrinkB=0))
ang=np.linspace(np.pi,.255,90)
d.fill(np.r_[360+165*np.cos(ang),360+135*np.cos(ang[::-1])],
       np.r_[934-117*np.sin(ang),934-117*np.sin(ang[::-1])],color=scarlet,lw=0,zorder=5)
d.fill([479,536,513],[904,904,935],color=scarlet,lw=0,zorder=5)
label(48,1417,'结构乙',16)
# E–G：各组角度下的散点与估读拟合线，纵轴按千分之一存储
groups=[
('原始态',2177,864,687,552,.14,[[7.45,6.30,7.38,6.46,7.13],[6.16,5.59,5.88,5.61,5.70,5.33],[5.94,6.04,5.53,5.65,5.52,5.84,5.38]],[(7.18,6.76),(6.01,5.45),(5.92,5.55)]),
('处理甲',258,1756,680,546,.20,[[8.26,7.72,7.38,8.05,7.19],[6.07,5.92,5.75,5.65,5.82,5.68,5.47],[5.99,5.95,5.77,5.68,5.65,5.8,5.44]],[(7.91,7.49),(6.01,5.56),(5.96,5.54)]),
('处理乙',1239,1756,680,546,.093,[[5.82,5.95,6.08,6.07,6.68,6.76],[6.02,6.38,6.34,5.88,5.89,6.06,5.84,6.10],[6,5.97,5.68,5.74,5.66,5.72,5.59,5.69]],[(5.71,6.67),(6.18,5.95),(5.94,5.58)])]
for j,(name,x0,y0,w,h,k,sets,fits) in enumerate(groups):
    ax=panel(x0,y0,w,h,(.4,1.6),(.004,.012),r'$4\sin\theta$',r'$\beta\cos\theta$')
    ax.set_xticks(np.linspace(.4,1.6,7))
    ax.set_yticks(np.linspace(.004,.012,5))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y,_:f'{y:.3f}'))
    ax.yaxis.set_label_coords(-.25,.5)
    ax.xaxis.label.set_fontsize(20.5)
    ax.yaxis.label.set_fontsize(20.5)
    ax.xaxis.set_label_coords(.5,-.166)
    ax.text(k-.08,.935,name,transform=ax.transAxes,va='center')
    xx=[.485,.745,.845,.975,1.09,1.38,1.46,1.54] if j==0 else [.485,.69,.845,.972,1.09,1.195,1.38,1.46]
    indices=[[[0,2,3,5,6],[0,1,3,4,5,6],[0,2,3,4,5,6,7]],[[0,1,2,5,7],[0,1,2,3,4,6,7],[0,1,2,3,4,6,7]],[[0,1,3,4,6,7],range(8),range(8)]][j]
    for i,(yc,fit,col,m,angle,sz) in enumerate(zip(sets,fits,[gray,red,blue],'so^',['0.2','0.4','1'],[3.5,3.9,4.6])):
        xs=np.array(xx)[indices[i]]
        if j==1 and i==0: xs[1]=.55;xs[2]=.775;xs[3]=1.295
        ax.plot(xs,np.array(yc)*.001,m,color=col,ms=sz,mew=.3)
        ax.plot(xs[[0,-1]],np.array(fit)*.001,color=col)
        yk=.824-.114*i
        ax.plot([k],[yk],m,ms=sz,mew=.3,color=col,transform=ax.transAxes)
        ax.text(k+.095,yk,r'$\alpha = '+angle+r'^\circ$',transform=ax.transAxes,va='center',fontsize=14.6)

# H：负能区和正能区的离散谱与能级示意
ax=panel(2195,1763,660,531,(-4,4),(0,20),'能量（电子伏）','态密度（态/电子伏）')
ax.set_xticks(range(-4,5))
ax.set_yticks(range(0,21,5))
ax.yaxis.set_label_coords(-.19,.51)
ax.xaxis.set_label_coords(.5,-.17)
for col,v in [
(gray,[0,.1,.2,.8,3.3,9,8.7,9,3.6,5.1,8.6,6.6,3.8,8.8,7.5,8,5.1,9.3,11.4,10,8.3,8.3,16.5,14.8,10.8,6.2,16.1,16.5,14.7,8,4.9,1.3,1.3,.9,.1,0,0,0,0,0,0,0,0,0,0,.12,.04,0,.35,.5,2,.8,2.4,4,3.6,4,3.1,3.3,3,4,6.5,4.5,3.2,3.8,4.1,2.7,3.9,6.1,2.1,3.8,4.1,2.4,1.5,7.5,4.3,1.8,4.2,7.1]),
(red,[0,.1,2.5,8.5,10,8.5,4.8,4.7,6.1,7.8,6.2,7.1,10.1,7.1,6.7,7,4.9,9,10.5,9.3,12,15.6,14.3,11.6,8,10.5,14.7,15,13,11.2,10.3,5.5,1.6,1.3,.3,.2,.1,0,0,0,0,0,0,0,.1,.3,0,0,.6,1.1,3.2,.6,2.4,5,4.5,3,1.6,3.8,5,2.7,3.7,5.5,3.2,4.1,4.8,3.8,2.5,4,6.7,5.6,2.7,4,4.4,3,3.4,5.9,5.5,3.4,3.6,6.3,5.7])]:
    ax.plot(np.linspace(-4,4,len(v)),v,color=col,lw=.85)
for x,col,txt in [(-3.9,gray,'体相'),(-1.38,red,'表面')]:
    ax.plot([x,x+1.22],[18.8]*2,color=col,lw=.9)
    ax.text(x+1.36,18.8,txt,va='center',fontsize=12)
for y,txt in [(16.7,'导带底'),(10.1,'价带顶')]:
    ax.plot([.52,2.1,2.1],[y,y,y-.65],color='black',lw=1.4)
    ax.plot([2.1,2.56],[y-.65]*2,color=red,lw=1.4)
    ax.text(2.62,y-.53,txt,va='center',fontsize=10.2)
for y,x,end,col,txt,off in [(16.35,.52,2.07,orange,'陷阱Ⅰ',.04),(15.4,.52,2.56,blue,'陷阱Ⅱ',-.28),(13.05,2.1,2.56,gray,'陷阱Ⅲ',-.1)]:
    ax.plot([x,end],[y]*2,color=col,ls='--',lw=.8)
    ax.text(-.72,y+off,txt,va='center',fontsize=9)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.02,facecolor='#FFFFFF')
plt.close(fig)


