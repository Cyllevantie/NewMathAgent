# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects
import numpy as np
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle, FancyBboxPatch, Wedge
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb, LinearSegmentedColormap
from scipy.interpolate import PchipInterpolator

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
W,H = 1790,1853
fig=plt.figure(figsize=(W/144,H/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
rng=np.random.default_rng(8867)
base=['#237bc2','#afd5ee','#495791','#8b8b8b','#17396b','#52acac','#a05f86','#95cf55','#ffac8a','#d999df','#3689ca','#81a5d5','#cf192d','#1780c6']
name=os.getenv('NMA_FIG_CMAP')
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif name:
    base=plt.get_cmap(name)(np.linspace(.06,.9,len(base)))
blue,sky,ind,grey,navy,teal,mauve,lime,peach,pink,cap,ice,red,azure=base
def mix(a,b,t):
    return np.array(to_rgb(a))*(1-t)+np.array(to_rgb(b))*t
def label(x,y,s,size=24,c='black',ha='center',**kw):
    ax.text(x,y,s,fontsize=size/2,ha=ha,va='center',color=c,zorder=8,**kw)
def line(x,y,c='black',w=1.35,**kw):
    ax.plot(x,y,color=c,lw=w/2,zorder=2,solid_capstyle='butt',**kw)
def ring(x,y,r,c,w=1.5,**kw):
    ax.add_patch(Circle((x,y),r,ec=c,fc='none',lw=w/2,zorder=2 if r>50 else 3,**kw))
def gradient(shape,colors,angle=0,n=60,alpha=1):
    # A strip mesh clipped by the analytic path keeps SVG gradients vector-based.
    shape.set_facecolor('none')
    shape.set_edgecolor('none')
    ax.add_patch(shape)
    bounds=shape.get_path().transformed(shape.get_patch_transform()).get_extents()
    a=np.deg2rad(angle)
    v=np.array([np.cos(a),np.sin(a)])
    u=np.array([-v[1],v[0]])
    corners=bounds.corners()
    lo,hi=(corners@v).min(),(corners@v).max()
    p,q=(corners@u).min()-1,(corners@u).max()+1
    z=np.linspace(lo,hi,n+1)
    left=z[:-1,None]*v
    right=(z[1:,None]+.15)*v
    verts=np.stack([left+p*u,left+q*u,right+q*u,right+p*u],axis=1)
    cmap=LinearSegmentedColormap.from_list('strip',colors,N=n)
    pc=PolyCollection(verts,facecolors=cmap(np.linspace(0,1,n)),edgecolors='none',alpha=alpha,antialiased=False,zorder=2)
    pc.set_clip_path(shape)
    ax.add_collection(pc)
def rect(x,y,w,h,cols,a=0,**kw):
    gradient(Rectangle((x,y),w,h),cols,a,**kw)
def poly(points,cols,a=0,**kw):
    gradient(Polygon(points),cols,a,**kw)
def arrow(x,y,X,Y,c,w=4,head=15):
    v=np.array([X-x,Y-y],float)
    v/=np.linalg.norm(v)
    u=np.array([-v[1],v[0]])
    p=np.array([X,Y])
    line([x,X-head*.7*v[0]],[y,Y-head*.7*v[1]],c,w)
    ax.add_patch(Polygon([p,p-head*v+head*.44*u,p-.74*head*v,p-head*v-head*.44*u],fc=c,ec='none',zorder=2))
def bead(x,y,r,c,dx=-.35,dy=-.35,n=22):
    t=np.linspace(0,1,n)
    f=np.linspace(0,np.pi*2,44)
    unit=np.c_[np.cos(f),np.sin(f)]
    verts=np.array([np.array([x,y])+r*(k*np.array([dx,dy])+(1-k)*unit) for k in t])
    cols=[mix(c,'white',k**(.73 if r>=20 else 1.55)) for k in t]
    ax.add_collection(PolyCollection(verts,facecolors=cols,edgecolors='none',zorder=2))
def dot(x,y):
    gradient(Circle((x,y),11.4),[pink,'#f6f4f7'], -25,28)
def drop(x,y,deg,k=0):
    a=np.deg2rad(deg)
    v=np.array([np.cos(a),np.sin(a)])
    u=np.array([-v[1],v[0]])
    t=np.linspace(0,1,65)
    width=[13,15,13][k]*(4*t*(1-t))**[.76,.83,.59][k]*(1.48-.93*t if k<2 else 1.)
    mid=np.array([x,y])+(t[:,None]-.4)*[50,45,42][k]*v
    poly(np.vstack((mid+width[:,None]*u,(mid-width[:,None]*u)[::-1])),[[teal,'#fff4f1'],[mauve,'#eaf5df'],[lime,'#e0f3ff']][k],deg,n=35)
def crescent(x,y,a):
    t=np.linspace(-1.98,1.98,70)
    pts=np.c_[23*np.cos(t),23*np.sin(t)]
    t=np.linspace(1.18,-1.18,60)
    pts=np.vstack((pts,np.c_[23*np.cos(t)-18,23*np.sin(t)]))
    s=np.deg2rad(a)
    poly(pts@np.array([[np.cos(s),np.sin(s)],[-np.sin(s),np.cos(s)]])+[x,y],[peach,'#ffd1d6'],a+210,n=30)
def unit(x,y,d):
    a=np.deg2rad(d)
    v=np.array([np.cos(a),np.sin(a)])
    p=[x,y]+32*v
    line([x,p[0]],[y,p[1]],ice,11)
    gradient(Circle((x,y),21.2),['#e6eaf0','#c7d3e3',mix(ice,cap,.25)],d,42)
    gradient(Wedge(p,11.5,d+42,d+318,width=6),[ice,cap],d,24)

# a. Two interfaces and a magnified coordination region.
rect(60,70,52,482,['#fafafa','#bdbdbd','#bdbdbd','#fafafa'],90)
rect(112,70,654,482,['#fff3cd','#fff8e4','#f0f5f8','#e0ecf7','#e0ecf7','#e1edf7','#e0ecf7','#e0ecf7','#eaf2fa','#eff6ec','#e3efdb'])
gradient(FancyBboxPatch((765,68),68,481,boxstyle='round,pad=0,rounding_size=11'),['#f1f6ff','#c3d6f4','#a8c1ed','#729ae5'])
t=np.linspace(0,1,60)
poly(np.vstack([np.c_[775+257*t,191-72*t**1.6],np.c_[775+257*t,249+73*t**1.6][::-1]]),['#d3ddf3','#e8eef9'],alpha=.72)
poly([(416,220),(656,114),(656,327)],['#f8dfe2','#efedf0'],alpha=.78)
for x,y,r in [(422,216,103),(434,430,102)]:
    ring(x,y,r,'#8295ab',4,linestyle=(0,(4,3)))
    ring(x,y,57,'#b0c6eb',4,linestyle=(0,(4,3)))
for x,y in [(133,118),(234,171),(175,235),(138,364),(151,477),(244,445),(418,220),(435,427),(718,204),(695,292),(733,387),(86,599)]:
    dot(x,y)
for args in [(173,145,12),(148,195,222),(206,285,40),(133,406,113),(220,405,10),(240,517,10),(151,522,39),(381,172,211),(481,199,-36),(402,380,245),(435,485,90),(171,599,-90),(166,88,-19,1),(155,273,122,1),(170,426,124,1),(370,249,145,1),(470,381,-39,1),(316,605,-90,1),(147,321,14,2),(194,478,11,2),(430,148,-55,2),(428,609,-90,2)]:
    drop(*args)
for args in [(205,223,-24),(176,363,-13),(449,258,57),(391,451,135),(482,451,38),(552,605,177)]:
    crescent(*args)
for args in [(207,109,31),(260,248,-35),(240,342,0),(272,471,0),(356,110,50),(512,118,137),(541,259,201),(354,315,-44),(475,315,129),(538,406,-34),(351,524,-44),(628,138,31),(631,237,-22),(645,360,18),(558,498,-14),(656,612,-55)]:
    unit(*args)
for x,y,X,Y,c in [(459,171,485,147,navy),(479,236,512,249,navy),(495,416,518,412,navy),(380,500,410,476,navy),(665,161,698,194,'black'),(660,225,700,214,'black'),(686,373,716,383,'black'),(709,433,724,409,'black')]:
    line([x,X],[y,Y],c,3,ls=(0,(3,1)))
for a in [(542,123,597,130),(567,255,606,245),(576,382,622,360),(603,484,653,464)]:
    arrow(*a,peach,4,16)
for x,y,l in [(735,207,41),(715,294,51),(748,389,41)]:
    arrow(x+l-7,y,x,y,'#baa4cc',6,14)
    for sign in [-1,1]:
        t=np.linspace(0,np.pi/2,24)
        line(x+l-15+15*np.sin(t),y+sign*16*(1-np.cos(t)),'#ab9db7',5)
unit(676,453,-43)
gradient(Circle((714,488),68),['#ac88ca','#e6def2'],80,alpha=.40)
for i in range(4):
    ring(714,488,53+4*i,'#bc9be3',5,alpha=.20)

ax.plot([758,822],[532,596],color='#c6c9f2',lw=12,solid_capstyle='round',alpha=.45,zorder=2)
label(60,30,'组分与溶剂富集的\n负极界面',24,ha='left')
label(830,30,'组分六富集的\n正极界面',24,ha='right')
label(91,324,'负极',24,rotation=90)
label(804,332,'正极材料',24,rotation=90)
label(716,111,'缓冲区')
label(858,214,'主体区域\n溶剂化\n结构',24,navy,'left')
for x,s in zip([107,193,341,451,567,696],['离子','组分二','组分三','组分四','组分五','组分六']):
    label(x,602,s,21,ha='left')

# The spectra use estimated peak envelopes with weak reproducible baseline fluctuations.
def trace(x0,x1,y,knots,c,noise=1.2,w=4):
    x=np.linspace(0,100,500)
    xx,yy=np.array(knots).T
    yfit=PchipInterpolator(xx,yy)(x)
    sx=np.linspace(0,100,round((x1-x0)/6))
    fluct=PchipInterpolator(sx,rng.normal(0,noise,len(sx)))(x)
    line(x0+(x1-x0)*x/100,y-yfit+fluct,c,w)
def axes(x,y,X,Y,start,step,minor=True):
    line([x,x,X],[y,Y,Y])
    for i in range(6):
        p=start+step*i
        line([p,p],[Y,Y+12])
        label(p,Y+34,f'{2200+20*i:,}',24)
        if i<5 and minor:
            line([p+step/2]*2,[Y,Y+6])
    label((x+X)/2,Y+77,'拉曼位移 ($\\mathrm{cm}^{-1}$)',24)
axes(1032,29,1730,505,1032,139.6,False)
gradient(Ellipse((1494,152),118,35,angle=7),['#e5ffff','#e2ffff'])
for X,Y in [(1328,39),(1512,119)]:
    line([X,X],[484 if X==1328 else 492,Y],'#808080',2,ls=(0,(5,5)))
trace(1036,1734,161,[(0,0),(15,1),(26,4),(31,9),(34,20),(36,39),(40,90),(42,101),(43,98),(47,55),(50,29),(54,16),(58,12),(64,13),(70,10),(76,3),(84,0),(100,-1)],blue,.46)
trace(1032,1734,263,[(0,0),(24,3),(31,6),(35,15),(37,27),(40,64),(42,94),(43,100),(45,89),(48,52),(51,24),(55,10),(60,5),(100,0)],sky,.75)
trace(1030,1734,379,[(0,0),(24,5),(31,7),(35,18),(38,49),(42,93),(44,91),(48,55),(51,35),(54,29),(57,34),(61,52),(65,84),(68,100),(70,98),(73,79),(77,43),(80,25),(86,10),(100,4)],ind,1.25)
trace(1031,1734,484,[(0,0),(26,3),(32,10),(35,22),(37,37),(40,78),(42.4,101),(44,92),(48,43),(51,22),(55,9),(60,3),(72,0),(100,0)],grey,.25)
for x,y,s,c in [(1328,22,'游离组分六','black'),(1508,94,'配位组分六','black'),(1225,127,'体系乙',blue),(1154,207,'组分六与盐二\n＋盐三（浑浊）',sky),(1170,345,'组分六与盐一',ind),(1171,455,'纯组分六',grey),(1661,209,'少量\n配位',ind)]:
    label(x,y,s,24,c)
line([1580,1566,1548,1531],[211,206,195,178],grey,2.5)
arrow(1531,178,1521,163,grey,2.5)

# c. Optical geometry and the packed surface.
gradient(Ellipse((351,987),495,450),['white','#edf1f7','#edf1f7'],90)
gradient(Ellipse((351,987),495,450),['white','white','#edf1f7','#edf1f7'],0,alpha=.44)
poly([(190,891),(215,874),(321,1056)],['#3195b8','#d3f5c9'],55)
poly([(370,1024),(395,1041),(503,860)],['#3195b8','#d3f5c9'],-57)
for i in range(8):
    ang=i*np.pi/4+.18
    rr=np.array([21,32]) if i%2==0 else np.array([20,38])
    ax.plot(334+rr*np.cos(ang),1069+rr*np.sin(ang),lw=4 if i%2==0 else 2.5,color=['#ffbc67','#ffe96d'][i%2],solid_capstyle='round')
ax.add_patch(Circle((334,1069),4,color='#ffbc67'))
for a in [(188,1048,65),(440,1027,66),(518,1025,126)]: unit(*a)
dot(213,1109)
for j in range(2):
    for i in range(12):
        bead(114+i*45+rng.uniform(-4,4),1149+j*42+rng.uniform(-7,7),25+rng.uniform(-1,2),['#273451','#566f9d','#192032'][i%3],.34*(-1)**(i//2),.36*(-1)**i)
rect(92,1212,540,30,['#e6e6e6','#d8d8d8','#f9f9f9','#d8d8d8','#e6e6e6'])
arrow(490,1103,467,1068,'#c6addc',5)
line([515,498,481,462,446],[1126,1111,1118,1120,1107],'#bfaed2',5)
arrow(446,1107,436,1093,'#bfaed2')
label(183,858,'拉曼\n激光',24,ha='right')
label(483,845,'信号')
label(519,1090,'离子',21)
label(340,1166,'正极',25,path_effects=[matplotlib.patheffects.withStroke(linewidth=1.4,foreground='white')])
for y,Y in [(981,805),(990,1165)]:
    line([605,829],[y,Y],'#416ee6',2.3,ls=(0,(4,3)))

# d. Potential-dependent spectral series.
axes(829,715,1338,1193,852,92.6)
label(794,954,'强度（任意单位）',24,rotation=90)
label(843,683,'动态界面\n溶剂化',24,navy,'left')
label(982,728,'游离')
label(1248,728,'配位')
rect(1028,723,44,440,['#ffe7e7','#ffe2e2','#ffeaea'])
rect(1124,730,45,435,['#f0f6f6','#dfecec','#eff6f6'])
def series(x0,x1,y,peaks,c,noise):
    x=np.linspace(0,100,450)
    z=sum(h*np.exp(-.5*((x-p)/s)**2) for p,h,s in peaks)
    t=np.linspace(0,100,47 if x0==851 else 32)
    z+=PchipInterpolator(t,rng.normal(0,noise,len(t)))(x)
    line(x0+x*(x1-x0)/100,y-z,c,4)
blues=plt.get_cmap(name or 'Blues')
for i,(y,h,k,s) in enumerate([(772,39,32,5.1),(813,34,31,4.6),(854,32,30,5.4),(897,28,23,4.3),(939,27,32,5),(983,31,28,4.5),(1024,34,30,5.5),(1066,37,32,4.2),(1164,91,29,4.5)]):
    c=blues([.19,.13,.24,.38,.51,.61,.74,.86,.99][i])
    if not name and i==0: c='#d5dbff'
    series(851,1319,y,[(42-i*.08,h,s),(64,k,8),(49,10,13)],c,2.55 if i<8 else 2)
    label(849,y-22,f'{4.4-.1*i:.1f} V',24,ha='left')

# e. Charging path.
line([1474,1727,1727,1474],[716,716,1192,1192])
for i in range(6):
    x=1495+42.15*i
    line([x,x],[1192,1198+6*(i%2)])
    if i%2: label(x,1226,f'{3.4+.2*i:.1f}')
label(1600,1264,'电压 (V)')
label(1756,955,'时间',24,rotation=90)
label(1406,775,'4.4 V')
label(1406,1144,'单次\n充电')
poly([(1399,1107),(1413,1107),(1413,838),(1425,845),(1406,800),(1387,845),(1399,838)],['#92bfea','#e1edfb','#edf3fb'],-90)
xy=np.array([(1542,1173),(1558,1060),(1579,978),(1601,924),(1622,882),(1642,838),(1663,796),(1685,749),(1706,737)])
yy=np.linspace(737,1173,200)
line(np.r_[PchipInterpolator(xy[::-1,1],xy[::-1,0])(yy),1491],np.r_[yy,1173],'#bfbfbf',4.5)
for i,(x,y) in enumerate(xy):
    bead(x,y,11.2,blues(1-i*.108) if i<8 or name else '#d6dcfd')
t=np.linspace(0,1,45)
line(1498+94*t**1.6,843-96*t**.8,'#876667',2.3)
arrow(1590,748,1606,742,'#876667',2.3)
label(1572,809,'充电')

# f. Depth probes.
rect(56,1355,335,421,['#e3f7fc']*2)
for j in range(4):
    for i in range(27):
        bead(63+12.3*i,1766+4*j+7*((i-13)/13)**2,8.2,'#52686f',-.2,.35,n=10)
for x,y,Y in [(155,1525,1759),(197,1485,1719),(240,1442,1677),(282,1393,1628)]:
    poly([(x-8.5,y),(x+8.5,y),(x,Y)],['#53b6bd','#b5dfe3','#d4ebed'],90)
    ring(x,Y,8.4,'#3e9aa3',4.2)
label(224,1335,'电解质')
label(224,1819,'正极')

# g. Spectral profiles along the depth axis.
axes(627,1336,1158,1725,627,106.3)
label(596,1552,'强度（任意单位）',24,rotation=90)
label(485,1446,'主体')
label(485,1683,'表面')
poly([(479,1659),(492,1659),(492,1514),(504,1521),(485,1476),(466,1521),(479,1514)],['#bac4d2','#e7eef1'],-90)
for i,(y,h,k,ratio,s,c) in enumerate([(1431,66,9,.11,'约 600 nm','#adceda'),(1514,65,9,.12,'约 400 nm','#82a2b7'),(1602,74,29,.41,'约 200 nm','#7a889f'),(1699,80,68,.82,'表面','#596b87')]):
    series(629,1161,y,[(42+i*.36,h,5.3-i*.24),(61+i*1.4,k,6-i*.36),(39,6,11)],plt.get_cmap(name)(.8-.2*i) if name else c,1.05+i*.30)
    label(641,y-30,'配位／游离 = '+str(ratio),21,ha='left')
    label(1130,y-[62,27,26,34][i],s,24,ha='right')

# h. Two independently scaled responses.
line([1307,1307,1695,1695],[1336,1725,1725,1336])
for j in range(9):
    for x,d,y in [(1307,-1,1707-j*43),(1695,1,1725-j*51.8)]:
        if y>1725 or y<1336: continue
        line([x,x+d*(6 if j%2==0 else 12)],[y,y])
        if j%2: label(x+29*d,y,str((j+1)//2 if d<0 else (j-1)*2))
label(1238,1532,'响应量一（Ω）',23,red,rotation=90)
label(1773,1532,'响应量二（Ω）',23,azure,rotation=90)
label(1399,1506,'充电')
label(1607,1506,'放电')
for x,s in [(1330,'3.7'),(1489,'4.4'),(1672,'3.6')]:
    line([x,x],[1725,1737])
    label(x,1758,s)
label(1501,1792,'电压 (V)')
def curve(x,y,c,filled):
    line(x,y,c if name or c==red else '#0000dc',2.1)
    for X,Y in zip(x,y):
        r=6.7 if np.array_equal(c,red) else 5.9
        ax.add_patch(Circle((X,Y),r+1.3,fc='white',ec='none',zorder=2))
        if filled: bead(X,Y,r,c,n=13)
        else: ring(X,Y,r-1.5,c,3)
xs=np.linspace(1330,1672,16)
curve(xs,[1385,1443,1462,1468,1479,1424,1441,1397,1409,1396,1362,1369,1391,1367,1348,1392],red,False)
curve(xs,[1479,1644,1639,1622,1613,1583,1552,1432,1488,1546,1640,1650,1670,1658,1666,1546],azure,False)
curve(xs,[1658,1661,1661,1664,1665,1651,1608,1537,1568,1626,1663,1665,1664,1663,1666,1666],azure,True)
curve(xs,[1674,1688,1692,1696,1701,1701,1704,1700,1700,1692,1693,1693,1693,1692,1687,1686],red,True)
for i,x in enumerate([1315,1562]):
    for j,c in enumerate([red,azure]):
        X=x+j*70
        line([X-32,X+32],[1842]*2,c,2)
        curve([X],[1842],c,i)
    label(x+136,1840,['体系甲','体系乙'][i],21)
for s,x,y in zip('abcdefgh',[0,978,0,782,1436,0,449,1224],[14,14,666,666,666,1333,1333,1333]):
    label(x,y,s,33,ha='left',family='DejaVu Sans',weight='bold')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.015,facecolor='#FFFFFF')
plt.close(fig)


