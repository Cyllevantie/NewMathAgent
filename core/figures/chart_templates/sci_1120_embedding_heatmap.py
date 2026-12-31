# -*- coding: utf-8 -*-
"""图中时序、误差和嵌入坐标根据示意图估读，仅用于展示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as Poly
from matplotlib.colors import LinearSegmentedColormap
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

colors = '#4e79a7 #a0cbe8 #f28e2b #ffbe7d #59a14f #8cd17d #b6992d #f1ce63 #499894 #86bcb6 #e15759 #ff9d9a #79706e #bab0ac #d37295 #fabfd2 #b07aa1 #d4a6c8 #9d7660 #050505 #428bca #39539f #19bbbf #f3756d #7bae40'.split()
name = os.getenv('NMA_FIG_CMAP')
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(len(colors))]
elif name:
    colors = list(plt.get_cmap(name)(np.linspace(.05,.95,len(colors))))
rng = np.random.default_rng(8651)
fig = plt.figure(figsize=(1873/144,1706/144))
a = fig.add_axes([0,0,1,1], xlim=(0,1873), ylim=(1706,0))
a.axis('off')
def txt(x,y,s,size=27,ha='center',rot=0,b=False):
    a.text(x,y,s,ha=ha,va='center',fontsize=size/2,rotation=rot,
           weight='bold' if b else 'normal',zorder=8,
           family='Arial' if s.isascii() else 'sans-serif')
def line(x,y,c='black',w=1.8,**kw):
    a.plot(x,y,color=c,lw=w/2,solid_capstyle='butt',**kw)
def dots(x,y,c,d=20,**kw):
    a.scatter(x,y,s=(d/2)**2,color=c,linewidths=0,**kw)
def key(x,y,s,i,d=20,bar=False):
    if bar: line([x-26,x+26],[y,y],colors[i])
    dots(x,y,colors[i],d,zorder=4)
    txt(x+32,y,s,26,'left')
for k,x,y in zip('ABCDEFGH',[6,464,861,7,668,1282,668,1089],[21]*3+[522]*3+[1114]*2):
    txt(x,y,k,36,'left',b=True)
def axes(x,y,w,h,n,labels,title,step=1,lower=None):
    line([x,x,x+w],[y-h,y,y])
    for i in range(n+1):
        p=x+w*i/n
        line([p,p],[y,y+(13 if i%2==0 else 7)])
        if not i%2: txt(p,y+28,str(i),28)
    for i,t in enumerate(labels):
        p=y-h*i/(len(labels)-1) if lower is None else y-h*(t-lower)/(labels[-1]-lower)
        line([x-(13 if i%step==0 else 7),x],[p,p])
        if not i%step: txt(x-16,p,str(t),28,'right')
    txt(x+w/2,y+59,'处理后天数',27)
    txt(x-74,y-h/2,title,26,rot=90)
def curve(x,y,w,h,n,lo,hi,t,v,e,i,d=11):
    a.errorbar(x+np.array(t)*w/n,y-(np.array(v)-lo)*h/(hi-lo),
               yerr=np.array(e)*h/(hi-lo),color=colors[i],lw=.9,
               capsize=d*.26,capthick=.8,fmt='o-',ms=d/2,mew=.75,mec=colors[i])
for j,x in enumerate([132,573]):
    axes(x,414,270,270,10,([0,20,40,60,80],[0,10,20,30])[j],['信号浓度','相对强度'][j])
    txt(x+143,111,['指标甲','指标甲'][j],30)
key(161,69,'通道一',19,bar=True)
key(304,69,'通道二',2,bar=True)
t=[0,1,3,4,5,7,10]
curve(132,414,270,270,10,0,80,t,[1,1,1.1,1,1,1,1],[0]*7,2,10)
curve(132,414,270,270,10,0,80,t,[1,1,3.4,38,60,25.6,2.1],[0,0,2.5,8.4,7,9.3,1.7],19,10)
curve(573,414,270,270,10,0,30,[0,1,3,5,10],[3.4,3.8,8.7,23.3,2.5],[0,1.2,5.6,6,.85],19,10)
axes(1002,425,350,350,14,[70,80,90,100,110],'初始值占比（%）',lower=66)
line([1002,1352],[394,394],w=3,ls=(0,(.1,3.4)),dash_capstyle='round')
key(1060,74,'工况一',19,18,True)
key(1229,74,'工况二',20,18,True)
curve(1002,425,350,350,14,66,110,range(9),[100,99,96.2,88.2,84.3,79,74.4,71.2,68.6],[0,1.35,0,1.3,1.4,0,0,.9,1.4],20,13)
curve(1002,425,350,350,14,66,110,range(15),[100,98.7,98.9,97.7,97.1,92.6,86.3,79.3,75.8,75.3,75.9,76.8,77,83.8,85.8],[0,.7,1,0,1.25,2.5,3.1,1.9,1.5,2.6,4,5.8,7.6,12.6,12.8],19,13)
txt(1205,294,'****',29,rot=90,b=True)
axes(1481,424,351,351,14,range(0,101,10),'保持率（%）',5)
line([1481,1681,1681,1707,1707],[73,73,336,336,424],colors[20],3.5)
line([1481,1807,1807,1832],[73,73,189,189],colors[19],2.8)
dots(1832,189,colors[19],15,zorder=4)
txt(1563,394,'p = 0.0134',28)
def embed_axis(x,y):
    line([x,x,x+98],[y-98,y,y])
    txt(x+50,y+17,'嵌入维度1',21)
    txt(x-18,y-50,'嵌入维度2',21,rot=90)
for x,y in [(104,1067),(734,1068),(1337,1072),(739,1672),(1152,1672)]:
    embed_axis(x,y)
txt(126,582,'系统一',30,b=True)
txt(749,584,'指标甲',29)
txt(1363,584,'指标乙',29)
# 用带局部宽度的折线路径拟合各簇的中心与分支。
cloud=[]
def branch(k,n,*knots):
    p=np.asarray(knots).reshape(-1,3)
    u=np.cumsum(np.r_[0,np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1)])
    q=rng.uniform(0,u[-1],n)
    x,y,r=[np.interp(q,u,col) for col in p.T]
    theta=rng.uniform(0,2*np.pi,n)
    rad=1.17*r*np.sqrt(rng.random(n))+rng.normal(0,1,n)
    cloud.extend(zip(x+rad*np.cos(theta),y+rad*np.sin(theta),[k]*n))
branch(0,1750,475,827,3,501,839,11,525,846,31,546,839,20,508,879,3)
branch(0,430,511,821,16,487,783,10,476,758,10,458,758,3,487,784,6)
branch(0,260,560,794,1,580,774,11,590,761,10,582,791,1)
branch(1,480,299,812,1,313,845,5,325,855,18,312,880,5,309,907,1)
branch(1,55,293,842,1,344,840,2,321,872,3,332,886,1)
branch(2,760,303,961,3,322,957,17,356,961,18,383,939,1)
branch(2,370,378,985,2,342,972,6,371,1007,5,396,1031,3)
branch(3,440,187,885,1,180,940,6,184,954,12,211,958,4,240,965,1)
branch(3,215,182,942,7,189,956,11,205,957,6)
branch(1,200,315,849,10,332,855,11,319,870,9)
branch(4,680,125,715,1,139,698,15,154,695,10,204,715,1)
branch(5,800,422,630,1,420,648,4,401,655,16,388,674,1,417,651,11,451,668,3)
branch(6,620,116,811,1,127,836,16,158,838,8,185,832,2)
branch(7,300,371,1047,1,402,1043,12,413,1057,4)
branch(8,370,325,737,1,326,752,6,342,768,6,399,763,3,381,767,5,418,794,2,414,806,5,427,803,3,489,814,1)
branch(9,200,320,690,1,330,698,8,334,708,5,321,729,1,335,708,3,360,724,1)
branch(10,330,191,805,1,178,786,4,191,763,7,219,759,1,192,764,4,214,793,7)
branch(10,35,250,829,1,272,841,1)
branch(11,170,425,606,1,456,603,1,476,582,10)
branch(12,130,226,812,1,254,799,5,232,789,1)
branch(13,170,171,834,1,193,824,10,210,818,1)
branch(14,100,414,862,1,409,845,3,423,848,1,462,835,1)
branch(15,50,300,655,1,327,680,1)
branch(16,75,210,761,1,241,733,2,258,741,1)
branch(16,35,375,934,1,388,912,2)
branch(17,75,175,697,1,212,708,1,235,719,1)
branch(18,35,418,602,1,425,609,2,420,621,1)
x,y,k=np.asarray(cloud)[rng.permutation(len(cloud))].T
k=k.astype(int)
dots(x,y,np.array(colors)[k],5.3)
for j,(dx,bar,end,hot,rate) in enumerate([(630,1220,'#f80c74',[3,6,10,2,14,4],[.53,.29,.11,.08,.13,.36]),(1234,1822,'#5947a5',[0,5,8,9,1,3],[.62,.53,.62,.83,.08,.08])]):
    cm=plt.get_cmap(name) if name else LinearSegmentedColormap.from_list('signal',['#d4d4d4',('#f78da1','#b79aca')[j],end])
    prob=np.full(x.shape,.013)
    for idx,p in zip(hot,rate): prob[k==idx]=p
    v=(rng.random(len(x))<prob)*rng.beta(2,2,len(x))
    if j==0: v*=np.where(np.isin(k,[2,0,5,7]),.55,1)
    sel=np.argsort(v)[::2]
    dots(x[sel]*.97+dx-3,y[sel]*.98+19,cm(v[sel]),5.65,alpha=.85)
    a.imshow(np.linspace(1,0,256)[:,None],extent=(bar,bar+26,712,581),cmap=cm,aspect='auto')
    for tick in range(4-j):
        yp=712-tick*(118 if not j else 129)/(4-j)
        line([bar,bar+5],[yp,yp],'white',1)
        line([bar+21,bar+26],[yp,yp],'white',1)
    for val in ([0,2,4],[0,1,2,3])[j]:
        txt(bar+39,710-val*(29.5 if not j else 42.5),str(val),28)
# 两类阵列示意。
for i,(xx,yy) in enumerate([(849,555),(831,567),(813,579),(837,589),(855,577),(875,577),(885,562),(897,596),(867,596),(849,599),(819,612),(843,620),(861,621),(885,615)]):
    dots(xx,yy,colors[2],10,alpha=.94 if i in [4,8,9] else .45,edgecolors='none')
line([1430,1433,1432],[551,593,630],'#703216')
for yy in [553,563,573,582,590,596,603]:
    a.add_patch(matplotlib.patches.Ellipse((1430+(yy-550)/20,yy),6,10,angle=max(0,yy-560)*2,fc=colors[2],ec='#74391e',lw=.6))
# 以装置与两种状态示意替代原图中的专用图标。
for xx,yy in [(77,1150),(112,1160),(81,1184)]:
    th=np.arange(12)*np.pi/6
    dots(xx+9*np.cos(th),yy+9*np.sin(th),colors[22],4)
    dots(xx,yy,colors[1],14)
for xx in (135,166): dots(xx,1224,'#715f5b',16)
a.add_patch(matplotlib.patches.FancyBboxPatch((115,1183),68,37,boxstyle='round,pad=2,rounding_size=12',fc='#626568',ec='#424547'))
for xx in (131,144,157): dots(xx,1196,colors[9],6,zorder=5)
line([183,197,211],[1200,1188,1188],'#ac9188',3)
for xx in (241,293):
    for sign in (-1,1):
        a.add_patch(matplotlib.patches.Ellipse((xx+sign*12,1222),16,38,angle=sign*14,fc='#d1aaac',ec='#b28b92',lw=.6))
        line([xx,xx,xx+sign*7],[1198,1219,1225],colors[0],2)
        if xx>250: dots(xx+sign*13,1215,colors[10],11,alpha=.6,zorder=4)
txt(343,1184,'工况一与工况二',30,'left')
txt(343,1228,'第 0 天与第 2 天',30,'left')
labels=['主通道簇','辅助通道簇','调节簇','快速响应簇','稳态簇','转换簇','延迟响应簇','短时激活簇','支撑簇','平滑调节簇','分支簇','周期响应簇','中间簇','单向传递簇','初始状态簇','边界簇','扩展分支簇','扩展稳态簇','局部连接簇']
for i,s in enumerate(labels):
    key(53+320*(i//10),1303+39*(i%10),s,i)
for x0,x1,s in [(724,1057,'转换簇'),(1145,1846,'转换簇的子群')]:
    line([x0,x1],[1183,1183])
    txt((x0+x1)/2,1152,s,33)
key(733,1268,'工况一',2)
key(733,1304,'工况二',21)
for i,s in enumerate(['与指标甲无关的子群','依赖指标甲的子群','高信号子群']):
    txt(1132,1229+i*38,str(i+1),27)
    key(1159,1229+i*38,s,22+i)
# 共享低维坐标，分别展示工况与子群。
def sample(vertices,n):
    path=Poly(vertices)
    p=rng.uniform(np.min(vertices,0),np.max(vertices,0),(n*6,2))
    return p[path.contains_points(p)][:n]
main=sample([(842,1401),(874,1345),(900,1328),(954,1317),(1009,1343),(1058,1396),(1068,1456),(1047,1570),(1004,1634),(959,1651),(916,1624),(852,1575),(855,1476),(883,1462),(851,1438)],1760)
sat=sample([(730,1527),(748,1491),(810,1471),(816,1512),(791,1557),(751,1559)],145)
bridge=sample([(757,1529),(803,1540),(863,1578),(866,1593),(778,1565)],55)
u,v=(np.vstack((main,sat,bridge))+rng.normal(0,3,(1960,2))).T
group=(rng.random(len(u))<np.clip(.065+.43*((v-1465)/180).clip(0,1)**2+.39*(v>1545)*(u<860)+.15*(abs(u-900)<25),0,.9))
for j in [0,1]:
    m=group==j
    dots(u[m],v[m],colors[[2,21][j]],6.5,zorder=2+j)
cluster=np.where(u<852,2,np.where(v>1525+.36*(u-990)+rng.normal(0,19,len(u)),0,1))
mix=rng.random(len(u))<.035
cluster[mix]=rng.integers(0,3,mix.sum())
dots(u+412,v,np.array(colors)[cluster+22],6.5,alpha=.93)
line([1633,1633],[1286,1645])
txt(1535,1465,'占比',27,rot=90)
for i in range(5):
    yy=1645-359*i/4
    line([1623,1633],[yy,yy])
    txt(1619,yy,f'{i/4:.2f}',28,'right')
for j in range(2):
    xx=1696+j*111
    txt(xx,1257,['工况一','工况二'][j],25)
    line([xx-47,xx+47],[1275,1275])
for i,vs in enumerate([(25,68,7),(30,63,6),(58,31,11),(50,27,23)]):
    xx=1667+57*i
    yy=1645
    for j,val in enumerate(vs):
        h=359*val/sum(vs)
        a.bar(xx,-h,bottom=yy,width=52,color=colors[22+j])
        txt(xx,yy-h/2,str(val),24)
        yy-=h
    txt(xx,1663,['-','2天'][i%2],23)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

