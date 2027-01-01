# -*- coding: utf-8 -*-
"""轨迹、状态更新与分布比较。路径与统计量均按示意图估读模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Polygon, Rectangle
from matplotlib.transforms import Affine2D
import numpy as np
from scipy.interpolate import CubicSpline
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
                     "axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
rng = np.random.default_rng(8619)
base = ['#c8c9cb','#b6b7b9','#837f7f','#d79b80','#ffc58e','#8fb7df','#3258af','#737fc5','#999c9e','#70d3f8','#ff3923','#f28b70','#858285','#020203','#422a73','#903392','#ce508c','#f97570','#ffbb88']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[k%len(pal)] for k in [6,7,4,0,5,1,3,2,4,1,0,5,7,3,4,2,0,5,6]]
elif os.getenv("NMA_FIG_CMAP"):
    base = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08,.95,len(base)))
fog,band,ash,rust,peach,sky,blue,lilac,grey,cyan,red,salmon,stone,*seq=base
ink='#272324'
W,H=1302,2183
fig=plt.figure(figsize=(W/120,H/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
def line(p,c=ink,w=1.3,a=1,**kw):
    ax.plot(*np.asarray(p).T,color=c,lw=.6*w,alpha=a,solid_capstyle="butt",**kw)
def text(x,y,s,size=20,ha="center",**kw):
    ax.text(x,y,s,ha=ha,va="center",fontsize=size*.6,color=ink,**kw)
def poly(p,c):
    ax.add_patch(Polygon(p,color=c,lw=0))
def circle(x,y,r,c=ink,w=2):
    ax.add_patch(Ellipse((x,y),2*r,2*r,fc='none',ec=c,lw=.6*w,zorder=4))
def smooth(p):
    t=np.arange(len(p))
    return CubicSpline(t,p,axis=0)(np.linspace(0,t[-1],len(p)*10))
def walk(p,s=1.2,n=25):
    pieces=[]
    for u,v in zip(p,p[1:]):
        q=rng.normal(0,s,(n,2)).cumsum(0)
        pieces.append(u+q+np.linspace(1/n,1,n)[:,None]*(np.subtract(v,u)-q[-1]))
    return np.vstack([p[0],*pieces])
for ch,(x,y) in zip("abcdefgh",[(0,11),(0,528),(0,880),(615,880),(0,1369),(748,1372),(0,1817),(796,1817)]):
    text(x,y,ch,31,'left',weight='bold',family='DejaVu Sans')
# 状态示意图，局部坐标绘制移动单元
def unit(x,y,angle=27):
    tr=Affine2D().rotate_deg(-angle).translate(x,y)+ax.transData
    def oval(u,v,w,h,c,rot=0):
        ax.add_patch(Ellipse((u,v),w,h,angle=rot,fc=c,ec=ink,lw=.55,transform=tr,zorder=6))
    for side in (-1,1):
        for pts in [[(-10,0),(-14,14),(-21,20)],[(-6,0),(3,14),(0,25)],[(4,0),(21,12),(40,16)]]:
            line([(u,v*side) for u,v in pts],'#513a29',1.6,transform=tr,zorder=5)
    oval(10,0,37,19,'#997754')
    for i in (14,19,23):
        oval(i,0,3,16,'#201b18')
    oval(-6,0,19,17,'#cdac88')
    oval(-17,0,10,14,'#ac825a')
    for side in (-1,1):
        oval(-19,side*5,4,5,red)
        oval(13,side*4,39,14,'#c2c2c24d',side*6)
        line([(0,0),(21,side*6),(31,side*5)],ink,.75,transform=tr,zorder=7)
for x in (92,706):
    ax.add_patch(Rectangle((x,33),124,460,fc=fog,lw=0))
for p,c in [
 ([(269,3),(254,21),(247,35),(230,56),(214,68)],ash),
 ([(215,65),(195,92),(181,102),(166,111),(160,139),(167,175),(184,194),(198,188)],rust),
 ([(194,188),(239,157),(267,129),(284,133),(303,137),(315,154),(330,166),(348,150),(368,146),(389,158),(392,173),(381,186),(379,207),(378,221),(371,208),(358,228),(342,253),(325,275),(304,275),(282,290),(256,303),(232,319),(214,327)],ash),
 ([(216,327),(198,338),(194,361),(201,394),(214,414)],rust),
 ([(214,413),(223,427),(236,432),(244,431),(229,441),(224,443),(233,452),(246,452)],ash),
 ([(880,3),(867,17),(855,38),(828,64)],peach),
 ([(828,63),(802,94),(780,108),(771,136),(773,161)],'#e4b17f'),
 ([(773,160),(786,190),(798,195),(814,190),(823,176),(832,175),(868,141),(888,127),(900,133),(919,137),(931,154),(944,163),(967,150),(989,146),(1005,159),(1005,173),(994,186),(993,206),(991,220),(986,207),(970,230),(947,261)],sky),
 ([(948,259),(936,276),(921,274),(909,278),(893,292),(867,302),(820,329)],peach),
 ([(821,328),(806,344),(805,362),(811,376),(816,399)],'#e7b78a'),
 ([(816,398),(829,412),(838,428),(854,432),(858,430),(845,439),(838,441),(847,451),(860,450)],sky)]:
    line(smooth(p),c,7.6)
for x,y,dx,dy,c in [(196,193,-46,35,red),(211,350,57,-29,'black'),(944,163,-51,27,'#048ed0'),(862,309,62,-25,'#ff8c29')]:
    ax.arrow(x,y,dx,dy,width=3.7,head_width=11,head_length=15,fc=c,lw=0,length_includes_head=True,zorder=4)
for x,y in [(209,180),(197,356),(960,154),(847,316),(568,1439)]:
    unit(x,y)
for x,y,s in [(277,58,'进入记忆\n每次进入时更新'),(253,181,'进入\n角度'),(150,299,'离开\n角度'),(277,354,'离开记忆\n每次离开时更新'),(892,75,'返回状态'),(1015,201,'返回\n目标'),(834,250,'离开\n目标'),(892,327,'离开状态')]:
    text(x,y,s,20,'left')
for y,state in [(103,'i'),(403,'o')]:
    text(273,y,rf'$\mathbf{{m}}_{{{state}}}\leftarrow a_{{{state}}}\cdot\mathbf{{m}}_{{{state}}}+b_{{{state}}}\cdot\hat{{\mathbf{{v}}}}_{{{state}}}$',23,'left')
for y,state,m in [(106,'r','i'),(358,'l','o')]:
    text(892,y,rf'$\mathbf{{v}}_t=c_{{{state}}}\cdot\mathbf{{v}}_{{t-1}}+(1-c_{{{state}}})\cdot\mathbf{{m}}_{{{m}}}+\xi_{{{state}}}$',22,'left')
# 三个方向的轨迹
for x,s in [(186,'垂直信号带'),(594,'45° 信号带'),(1047,'90° 信号带')]:
    text(x,530,s)
for x in (151,199,242):
    poly([(x,553),(x+18,553),(x+18,840),(x,840)],band)
for x in (407,466,523):
    poly([(x,841),(x+25,841),(x+313,553),(x+288,553)],band)
for y in (709,760,822):
    poly([(863,y),(1185,y),(1185,y+18),(863,y+18)],band)
for k in range(3):
    for j in range(23):
        origin=[(160,839),(424,839),(898,724)][k]
        direction=np.array([(0,-1),(1,-1),(1,0)][k])
        normal=np.array([(-1,0),(-.7,-.7),(0,-1)][k])
        t=np.linspace(0,rng.uniform(129,285) if k==2 else 284,19)
        dev=np.r_[0,10+rng.normal(0,3,18)]
        if j<9:
            dev[2:8]+=rng.uniform(20,98)*np.sin(np.linspace(0,np.pi,6))**.55*rng.uniform(.45,1.25,6)
        path=origin+t[:,None]*direction+dev[:,None]*normal
        line(walk(path,2.1 if j<9 else 1.25,34),lilac,2,.43)
    for j in range(2):
        origin=[(208+43*j,839),(481+56*j,839),(899,777+62*j)][k]
        dev=np.r_[0,8+rng.normal(0,3,18)]
        if k==2:
            dev[1:]+=13
            if j: dev[9:12]+=17
        path=origin+np.linspace(0,284,19)[:,None]*direction+dev[:,None]*normal
        line(walk(path,1.58,30),blue,2.1)
# 带边际分布的等密度线
def axes(x,y,w,h,xt,yt):
    line([(x,y-h),(x,y),(x+w,y)])
    for u,label in xt:
        line([(x+u,y),(x+u,y+10)])
        text(x+u,y+27,label)
    for v,label in yt:
        line([(x,y-v),(x-10,y-v)])
        text(x-17,y-v,label,20,'right')
axes(178,1240,258,264,[(0,'0'),(129,'50'),(257,'100')],[(0,'0'),(131,'0.5'),(263,'1.0')])
text(306,1299,'正交距离（毫米）')
text(102,1110,'路径总长（米）',rotation=90)
for color,outer in [(grey,[(0,23),(50,70),(102,95),(142,125),(132,105),(181,114),(160,74),(190,75),(162,43),(59,0)]),(lilac,[(0,7),(43,51),(74,87),(101,109),(103,100),(132,120),(128,105),(140,107),(138,97),(145,94),(136,77),(139,63),(120,35),(49,0)])]:
    for scale in [.15,.21,.28,.35,.45,.53,1]:
        p=outer if scale==1 else [(0,10),(62,79),(130,115),(198 if color==grey else 175,91),(172 if color==grey else 145,49),(78,0)]
        q=smooth(np.array(p)*[scale,-scale]+[178,1240])
        line(q[(q[:,0]>=178)&(q[:,1]<=1240)],color,6,.66)
    for i in (0,1):
        t=np.arange(0,264 if i else 258,3)
        u=(t-(5 if color==grey else 10)).clip(0)
        v=(72 if color==grey else 41)*np.exp(-u/(26 if color==grey else 43))*np.minimum(t/6,1)*rng.normal(1,.065,len(t))
        line(np.c_[457+v,1243-t] if i else np.c_[178+t,955-v],color,6,.85)
line([(178,955),(435,955)])
line([(457,1240),(457,976)])
for x in [178,306,435]:line([(x,955),(x,967)])
for y in np.linspace(976,1240,6):line([(447,y),(457,y)])
# 对数横轴上的阶梯分布
for row,y in enumerate([1040,1244]):
    text(719,y-143,['信号带外时段','信号带内时段'][row],21,'left')
    text(638,y-61,'归一化\n密度',20,rotation=90)
    for col,x in enumerate([720,917,1114]):
        i=row*3+col
        ticks=[(49,1,120,3),(47,1,108,3),(29,0,96,2),(17,0,72,1),(29,0,97,2),(31,0,81,1)][i]
        h,label=[(68,'0.5'),(114,'1'),(120,'1'),(64,'1'),(114,'1'),(89,'1')][i]
        axes(x,y,123,124,[(ticks[0],f'$10^{ticks[1]}$'),(ticks[2],f'$10^{ticks[3]}$')],[(0,'0'),(h,label)])
        for n,c in enumerate([lilac,grey]):
            mu,sd=[(43,18),(54,12),(66,14),(21,17),(53,14),(57,16)][i]
            z=np.linspace(4,120,27)
            a=np.exp(-.5*((z-mu-(3-6*n))/sd)**2)
            if i in (0,3): a+=.26*np.exp(-z/20)
            a*=rng.normal(1,.085,len(z))
            ax.step(x+z,y-117*a/a.max()*(.86 if i==0 and not n else 1),where="mid",color=c,lw=3.5,alpha=.9)
for x,s in [(781,'持续时间（秒）'),(977,'沿带距离\n（毫米）'),(1174,'正交距离\n（毫米）')]:
    text(x,1318,s,19)
# 折角信号带，按每一段的状态着色
for dx,dy,stretch in [(0,0,0),(695,-39,20),(247,-70,0),(1004,-46,10)]:
    poly(np.array([(53,1464),(107,1464),(247+stretch,1604+stretch),(193+stretch,1604+stretch)])+[dx,dy],band)
for x,y,w,h in [(60,1757,154,153),(331,1757,156,165),(765,1750,151,166),(1053,1750,154,154)]:
    poly([(x,y),(x+55,y),(x+w+55,y-h),(x+w,y-h)],band)
for x,y in [(89,1767),(359,1767),(788,1765),(1082,1765)]:
    line([(x-19,y),(x+19,y)],'black',5)
for x,y,s in [(82,1560,'未训练'),(432,1573,'已训练'),(801,1582,'未训练'),(1158,1581,'已训练'),(477,1467,'信号')]:
    text(x,y,s)
for pts,inside in [
 ([(89,1755),(76,1742),(93,1717),(121,1700),(139,1684),(161,1659),(174,1645),(208,1630),(221,1611),(219,1581),(221,1569),(248,1577),(274,1614),(310,1630),(345,1638),(372,1660)],{0,3,6,7,8}),
 ([(360,1755),(372,1718),(386,1701),(408,1683),(421,1664),(391,1656),(434,1647),(463,1619),(486,1594),(495,1574),(516,1570),(496,1568),(477,1535),(458,1531),(460,1506),(443,1490),(415,1461),(392,1435),(368,1412),(357,1386),(341,1380)],{0,2,3,12,13}),
 ([(794,1749),(796,1721),(817,1694),(835,1676),(854,1656),(864,1621),(882,1640),(885,1610),(878,1590),(907,1596),(919,1575),(915,1549),(934,1558),(960,1580),(991,1555),(1018,1570),(1040,1580),(1064,1616),(1076,1655)],{0,5,9,10}),
 ([(1082,1749),(1085,1721),(1103,1702),(1114,1670),(1140,1667),(1161,1645),(1182,1612),(1205,1600),(1238,1590),(1236,1564),(1221,1549),(1210,1519),(1230,1531),(1219,1513),(1205,1509),(1180,1479),(1160,1466),(1146,1450),(1127,1432),(1156,1430),(1178,1468)],{0,1,4,9,10,11})]:
    for j,(a,b) in enumerate(zip(pts,pts[1:])):
        line(walk([a,b],.78 if j in inside else 1.95,22),red if j in inside else cyan,2.9)
circle(496,1567,19)
circle(564,1443,57)
poly([(508,1444),(564,1444),(524,1483),(514,1469)],'#f89575')
for p in [[(508,1443),(621,1443)],[(564,1386),(564,1500)],[(490,1549),(508,1482)],[(515,1572),(598,1497)]]:
    line(p,ink,2,ls=(0,(4,3)))
line([(1226,1578),(1250,1578),(1250,1602),(1226,1602),(1226,1578)],ink,2)
# 参数估计与重复观测
for i,x in enumerate([129,529]):
    y=2077
    zero,scale=[(1960,38),(1974,94)][i]
    vals,errs=[([1.46,-.12,-.78,-1.03,-.96,-.73],[1.76,1.71,1.28,1.83,1.24,1.5]),([1.05,.53,.17,-.14,-.41,-.6],[.23,.33,.32,.28,.33,.31])][i]
    axes(x,y,249,247,[],[(y-zero+v*scale,str(v)) for v in ([-2,0,2] if not i else [-1,0,1])])
    text(x-91,1951,'进入角记忆\n横向分量\n（毫米/秒）',19,rotation=90)
    text(x+124,2140,'接触次数')
    for j,(v,e,c) in enumerate(zip(vals,errs,seq)):
        u=x+19+38*j
        line([(u,y),(u,y+13)])
        text(u-8 if not j else u,2122 if not j else 2108,str(j) if j else '之前',19,rotation=45 if not j else 0)
        ax.errorbar(u,zero-v*scale,yerr=e*scale,fmt='o',ms=8.5,color=c,elinewidth=3.4)
text(819,1989,'每米再次\n接触次数',20,rotation=90)
for i,x in enumerate([905,1134]):
    axes(x,2090,167,203,[],[(10+v*8,str(v)) for v in [0,10,20]])
    line([(x+38,1865),(x+121,1865)])
    text(x+79,1856,'**' if not i else '***')
    for j,c in enumerate([stone,salmon]):
        u=x+42+j*83
        line([(u,2090),(u,2104)])
        text(u,2140,['未训练','已训练'][j],20,rotation=45)
        vals=[[0]*12+[2,3,14.4,16.2],[0,.7,1.4,1.9,2,2.4,3.7,4,7.2,8.3,10,10.9,11.4,16.5,21.3],[0]*12+[1,2,2,5,5.3,6.2,7.4,8,8.6,9.2,11.2,11.7],[0,.8,1.5,2,2.6,3.5,4.9,5.3,5.4,6.3,7,7.6,8,8.5,9.3,9.6,9.9,10,10.5,11.5,12.9,13.4,13.9,14]][2*i+j]
        ax.scatter(u+rng.uniform(-16,16,len(vals)),2080-8*np.array(vals),s=43,fc=c,ec='none',alpha=.72 if not i else .37)
        m,e=[(2059,11),(2026,13),(2059,5),(2019,5)][2*i+j]
        line([(u,m-e),(u,m+e)],ink,2)
        for v in (m-e,m,m+e):
            line([(u-18,v),(u+18,v)],ink,2)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

