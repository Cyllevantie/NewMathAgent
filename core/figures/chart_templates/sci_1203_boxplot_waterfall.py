# -*- coding: utf-8 -*-
"""多组信号比较。坐标依据参考版式，模拟分布仅用于示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, PathPatch
from matplotlib.path import Path as MPath
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.transforms import Affine2D
from matplotlib.colors import LinearSegmentedColormap, to_rgba

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
base = ['#ef301b','#3655a3','#ff82ad','#f39777','#f9ccd2','#e7e8ea','#066eb5','#bd131a','#732691','#fb478a','#33216c','#f9edf5','#919191','#101010']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif os.getenv('NMA_FIG_CMAP'):
    base=plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.1,.94,len(base)))
red,blue,pink,orange,rose,gray,sky,wine,violet,hot,ink,blush,muted,dark=base
cm = plt.get_cmap(os.environ['NMA_FIG_CMAP']) if os.getenv('NMA_FIG_CMAP') else LinearSegmentedColormap.from_list('intensity',[blue,'#11aed9','#74c45c','#fff100',red])
rng=np.random.default_rng(8735)
W,H=2816,3608
u=.345
fig=plt.figure(figsize=(W*u/72,H*u/72))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis('off')

def txt(x,y,s,size=36,c='k',align='center',rot=0,bold=False):
    a.text(x,y,s,fontsize=size*u,color=c,ha=align,va='center',rotation=rot,
           weight='bold' if bold else 'normal',zorder=12)
def line(x,y,X,Y,c='k',w=2):
    a.plot([x,X],[y,Y],color=c,lw=w*u,solid_capstyle='butt',zorder=4)
def rect(x,y,w,h,c='k',fill='none',lw=2):
    a.add_patch(Rectangle((x,y),w,h,edgecolor=c,facecolor=fill,lw=lw*u,zorder=5))
def dots(x,y,d,c,alpha=1,z=6):
    a.scatter(x,y,s=(d*u)**2,c=[c],lw=0,alpha=alpha,zorder=z)
for letter,x,y in zip('ABCDEFGHIJ',[10,6,1193,6,1190,2170,8,1191,6,696],[29,1065,1065,1863,1863,1863,2410,2410,3204,3204]):
    txt(x,y,letter,51,'k','left',bold=True)

# 双尺度分组散点及断轴
for y in [72,693]: line(188,y,2677,y)
for y,Y in [(72,196),(229,693)]: line(188,y,188,Y)
line(2677,72,2677,693)
for y,v in zip([72,118,164,196,229,383,538,693],[60,40,20,None,6,4,2,0]):
    line(168 if y>500 else 174,y,203 if y in (196,229) else 188,y)
    if v is not None: txt(147,y,str(v),42,red)
for i in range(5):
    y=693-155.25*i
    line(2677,y,2712,y)
    txt(2739,y,str(2*i),39,blue)
txt(54,410,'双通道响应占比\n变化倍数（%）',39,red,rot=90)
txt(2790,378,'单位信号数量变化倍数',39,blue,rot=-90)
dots(np.arange(188,2681,9.5),np.full(len(np.arange(188,2681,9.5)),615),5,'k')
for i in [5,6,7,10,14,16,17,19,26,27,28]:
    x=215+i*40.57
    yy=np.arange(74,694,9.7)
    dots(np.full_like(yy,x),yy,4.4,muted,.65,2)
    for y,c in [(19,red),(49,blue)]:
        if (y==19 and i in [5,6,17,19]) or (y==49 and i not in [17,19]):
            for deg in [0,72,144,216,288]:
                t=np.deg2rad(deg-90)
                line(x,y,x+11*np.cos(t),y+11*np.sin(t),c,5)
extra_b=[[318,337,389,421,434,451,483,494,522,554],[355,385],[],[],[],[435],[],[338,356],[],[],[373,446,533],[],[439],[],[461],[],[477],[548],[],[],[521],[528],[531],[547],[],[552],[551],[569],[555]]
extra_r=[[82,126,*range(156,186,3),334],[172,187,194,233,342,350,414],[],[],[],[354,359],[514,539],[518,522],[284],[304,395],[578],[406],[],[436],[566],[462],[],[476,509,556],[491,494],[510],[],[578],[560],[],[540],[541],[],[544],[548],[555],[558],[558],[],[560],[563],[568]]
extra_r.extend([[572],[573],[575],[578,590],[585],[580],[583],[594],[582],[581],[595],[583],[601],[587],[589],[589],[594],[596],[599],[600],[599],[606],[605]])
extra_b.extend([[591],[588],[596],[565],[578],[609],[594],[588],[577],[577],[579],[608],[590],[601],[610],[585],[621,672],[625,667],[586],[624],[611],[588],[617],[589],[620,662],[622],[610],[634,663],[614],[598],[645],[665],[622]])
font=FontProperties(family='sans-serif'.split(','))
for i in range(61):
    x=215+i*40.57
    line(x,693,x,715)
    if i in (2,4): continue
    label={0:'基准组一',1:'基准组二',3:'对照样本04'}.get(i,f'信号{i-4:02d}组{(i*3)%7+1}')
    # 斜排的轴标签采用独立矢量字形，保留相邻刻度间距
    glyph=TextPath((0,0),label,size=29,prop=font)
    tr=Affine2D().translate(-glyph.get_extents().xmax,-11).scale(1,-1).rotate_deg(-45).translate(x,750)
    a.add_patch(PathPatch(glyph,transform=tr+a.transData,fc='k',ec='none'))
    for j,(c,arr) in enumerate([(blue,extra_b),(red,extra_r)]):
        pts=rng.normal(608+0.2*i,17 if j==0 else 12,14)
        pts=np.clip(pts,576,674 if not j else 645)
        if i in [1,5,6,7]: pts[:6]=rng.uniform(521,590,6)
        if i<2 and j==1: pts=[582] if i==0 else [514,523,538,550,609]
        if i==0 and j==0: pts=[585]
        yy=np.r_[pts,arr[i] if i<len(arr) else []]
        a.scatter(np.full(len(yy),x),yy,s=(16*u)**2,facecolors=[to_rgba(c,.43)],edgecolors=[c],linewidths=5*u,zorder=7+j)
line(281,908,2681,908)
txt(1394,954,'系统变体各组实验信号的响应比较',40)

# 箱线统计量依次为上须、上四分位、中位数、下四分位、下须和离群点
boxes=[
 [(1563,1577,1584,1613,1628,[1477,1491]),(1412,1489,1516,1541,1613,[1320,1363,1391,1398]),(1298,1364,1406,1454,1549,[1212,1592])],
 [(1512,1537,1550,1600,1626,[1361,1386]),(1374,1460,1499,1523,1613,range(1311,1363,13)),(1210,1323,1361,1443,1550,[])],
 [(1578,1591,1597,1622,1634,[1504,1516]),(1398,1478,1510,1534,1617,[1367,1380,1386,1622,1634]),(1281,1349,1367,1398,1473,[1219,1250])],
 [(2966,2989,3005,3012,3023,[2932]),(2738,2863,2920,2955,3023,[2636,2692,2704]),(2601,2749,2806,2898,2989,[])],
 [(2964,2986,3007,3007,3018,[2932]),(2769,2878,2921,2953,3007,[2672,*range(2715,2760,11)]),(2683,2761,2813,2864,2954,[2597])],
 [(2943,2970,2983,2997,3011,[2902]),(2752,2875,2916,2957,3011,[2589,2698,2711]),(2712,2753,2834,2888,2970,[])]]
stats=[('2.2e-16','1.2e-7','2.9e-5'),('1.4e-13','4.9e-6','0.0005'),('1e-10','2.2e-6','1.6e-6'),('2e-07','3.3e-07','3.7e-07'),('1.3e-11','9.8e-08','7.3e-08'),('3.7e-05','7e-06','1.6e-05')]
edges=[dark,pink,red]
fills=[gray,rose,orange]
for i,data in enumerate(boxes):
    x=[153,479,812,173,505,840][i]
    top=[1191,1189,1198,2580,2575,2568][i]
    bottom=[1648,1646,1655,3044,3039,3032][i]
    zero=[1627,1625,1634,3034,3029,3024][i]
    step=[143,125.6,124,113.7,108,136][i]
    txt(x+137,1080 if i<3 else 2423,'数据集'+('甲乙丙'[i%3]),35)
    line(x,top,x,bottom,w=2.4)
    line(x,bottom,x+245,bottom)
    for k in range(5 if i==4 else 4):
        y=zero-step*k
        line(x-9,y,x,y)
        txt(x-13,y,f'{k*(.2 if i in (0,2) else .1):.1f}',35,'k','right')
    for j,(hi,q3,m,q1,lo,outs) in enumerate(data):
        X=x+45+77*j
        c=edges[j]
        line(X,bottom,X,bottom+8)
        line(X,hi,X,lo,c)
        rect(X-28.5,q3,57,q1-q3,c,fills[j])
        a.plot([X-28,X+28],[m,m],color=c,lw=2*u,zorder=8)
        dots(np.full(len(outs),X),outs,14,[muted,pink,red][j],[.53,.8,1][j])
    for k,y in enumerate([[1143,1192,1276],[1149,1193,1269],[1156,1203,1278],[2508,2559,2611],[2527,2571,2624],[2487,2530,2573]][i]):
        left=x+(109 if k==0 else 34)
        right=left+(163 if k==1 else 85)
        line(left,y,right,y,w=3)
        txt((left+right)/2,y-23,stats[i][k],33)
for i,y in enumerate([1738,3098]):
    txt(46+i*11,1416+i*1395,['指标一的信号保留比例','指标二的信号纳入比例'][i],36,rot=90)
    for j,x in enumerate([136,456,802]):
        x+=i*13
        c=edges[j]
        line(x,y-23,x,y+23,c)
        rect(x-21,y-14,42,28,c,fills[j])
        a.plot([x-21,x+21],[y,y],lw=2*u,color=c,zorder=7)
        txt(x+32,y,['常规参照组','系统标准状态组','系统变化状态组'][j],35,c,'left')

# 两组频谱，主峰坐标、次峰及噪声独立绘制
def spectrum(row,x,y,width,major,peaks):
    line(x,y-445,x,y,w=3)
    line(x,y,x+width,y,w=3)
    for i in range(12):
        yy=y-40.45*i
        line(x-11,yy,x,yy,w=3)
        if i%2==0: txt(x-25,yy,str(i*10) if i else '0.0',42,'k','right')
    for p in ([0,116,258,401,544,687,829,972,1114,1257,1285] if not row else [0,125,284,443,602,761,920,1079,1238,1286]):
        line(x+p,y,x+p,y+27,w=3)
    for i,xx in enumerate(([1385,1602,1853,2101,2345] if not row else [1528,1770,2028,2290])):
        txt(xx,y+68,f'{(i+1)*200:,}',42)
    txt(x-140,y-215,'相对强度（%）',42,rot=90)
    txt(x+590,y+126,'信号位置（单位）',40)
    X=x+30+np.sort(rng.beta(.95,2 if not row else 1.55,285 if not row else 135))*1200
    heights=rng.exponential(13 if not row else 9,len(X))*(1-.65*(X-x)/1200)
    a.vlines(X,y-heights,y,colors=muted,lw=u*1.6,alpha=.8)
    for xx,yy in major: line(xx,yy,xx,y,muted,1.5)
    for xx,yy,s,tx,ty,c in peaks:
        line(xx,yy,xx,y,c,4)
        txt(tx,ty,s,40)
    for i in range(9):
        X=(1668 if row else 1580)+92*i
        Y=2382 if row else 1133
        txt(X,Y,f'{i+1:02d}',47,bold=True)
        for idx,c,dy in [((range(8) if row else [2,3]),sky,-20),((range(1,8) if row else []),violet,-12),(([5,6] if row else [1,2,6]),wine,20)]:
            if i in idx:
                xx=X+46
                a.plot([xx,xx,xx+(18 if dy>0 else -13)], [Y+20,Y+44,Y+60] if dy>0 else [Y+20,Y+dy+16,Y+dy],color=c,lw=5*u)
spectrum(0,1385,1616,1285,[(1423,1542),(1457,1463),(1480,1532),(1497,1361),(1526,1269),(1548,1303),(1588,1390),(1658,1211),(1708,1509),(1713,1471),(1728,1459),(1757,1363),(1783,1544),(1799,1526),(1848,1392),(1868,1456),(1874,1513),(1894,1572),(1919,1317),(1944,1570),(1967,1462),(1992,1557),(2013,1552),(2030,1521),(2060,1563),(2114,1560),(2128,1292),(2276,1570),(2290,1529)],[(1588,1568,'乙2',1603,1538,wine),(1687,1396,'甲3',1687,1357,sky),(1825,1586,'甲4',1826,1550,sky),(2154,1372,'乙6',2162,1334,wine),(2315,1583,'乙7',2323,1552,wine)])
spectrum(1,1431,2945,1286,[(1466,2807),(1511,2903),(1625,2874),(2054,2905),(2259,2851),(2330,2896),(2439,2864),(2488,2898),(2551,2914)],[(1487,2932,'甲1',1486,2894,sky),(1558,2747,'[乙2-Δ]',1586,2708,wine),(1587,2924,'乙2',1584,2860,wine),(1628,2940,'丙2',1635,2912,violet),(1667,2940,'甲2',1667,2830,sky),(1738,2937,'乙3',1732,2900,wine),(1766,2939,'[乙3-Δ]',1808,2822,wine),(1790,2940,'丙3',1805,2894,violet),(1842,2942,'甲3',1877,2910,sky),(1903,2941,'丙4',1948,2911,violet),(1960,2932,'甲4',1980,2855,sky),(2029,2928,'丙5',2030,2909,violet),(2073,2794,'甲5',2076,2755,sky),(2186,2811,'丙6',2187,2774,violet),(2231,2534,'甲6',2239,2498,sky),(2366,2795,'丙7',2358,2756,violet),(2410,2721,'甲7',2410,2683,sky),(2571,2933,'丙8',2553,2889,violet),(2615,2923,'甲8',2632,2899,sky)])

# 局部信号分布与分区边界
def inset(x,y,i,percent,mode=False):
    w=234
    rect(x,y,w,w)
    for k in range(5):
        for n in range(1,10):
            offset=47*(k+np.log10(n))
            size=7 if n==1 else 3
            line(x+offset,y+w,x+offset,y+w+size,w=1.25)
            line(x-size,y+w-offset,x,y+w-offset,w=1.25)
    col=hot if i<4 else dark
    if mode:
        center=[(50,175),(50,179),(69,171)][i]
        xx,yy=rng.normal(size=(2,5100))
        ext=rng.exponential(14,len(xx))
        X=center[0]+12*xx+ext-10
        Y=center[1]+12*yy-.8*ext+8
        density=np.exp(-.43*(xx**2+yy**2)-ext/30)
        keep=(X>2)&(X<232)&(Y>2)&(Y<232)
        order=np.argsort(density[keep])
        a.scatter(x+X[keep][order],y+Y[keep][order],c=density[keep][order],cmap=cm,s=(3.6*u)**2,lw=0,zorder=6)
        if i==2:
            t=rng.normal(0,5,95)
            a.scatter(x+203+t,y+37-.77*t+rng.normal(0,1.1,len(t)),s=(3*u)**2,c=np.exp(-t*t/28),cmap=cm,lw=0)
        points=[[(166,0),(63,113),(102,152),(234,5)],[(181,0),(68,114),(112,157),(234,40)],[(204,0),(96,101),(137,145),(234,58)]][i]
        col=hot if i!=2 else dark
    else:
        cx,cy=[(60,179),(58,178),(61,175),(65,174),(48,149),(47,149)][i]
        t=np.linspace(0,2*np.pi,101)
        for j in range(20):
            r=1-j/22
            X=np.cos(t)*r*(36 if i<2 else 30)
            Y=np.sin(t)*r*(27 if i<4 else 31)-.33*X
            if i>=4: Y-=.016*X**2
            a.plot(x+cx+X+rng.normal(0,.5,len(t)),y+cy+Y,color=dark,alpha=.9 if i<4 else .45,lw=1.15*u)
        m=[1500,1100,1700,1150,250,270][i]
        q,p=rng.normal(size=(2,m))
        X=cx+12*q
        Y=cy+9*p-4*q
        r=rng.uniform(0,1,[32,95,49,123,45,98][i])
        X=np.r_[X,cx+154*r+rng.normal(0,13,len(r)),rng.normal(cx,11,160 if i>=4 else 45)]
        Y=np.r_[Y,cy-156*r+rng.normal(0,23,len(r)),rng.normal(85 if i>=4 else 134,15,160 if i>=4 else 45)]
        if i>=4:
            X=np.r_[X,rng.normal(34,16,65)]
            Y=np.r_[Y,rng.normal(199,18,65)]
        keep=(X>2)&(X<232)&(Y>2)&(Y<232)
        dots(x+X[keep],y+Y[keep],3.8,dark,.85 if i<4 else .55)
        gate=145 if i<4 else 90
        split=[109,109,96,96,88,88][i]
        points=[(232,231),(split,231),(split,gate),(6,gate),(6,2),(232,2),(232,231)]
    a.plot(*np.array([(x+dx,y+dy) for dx,dy in points]).T,color=col,lw=1.45*u,zorder=9)
    txt(x+(185 if i==4 else 65),y+27,percent,34,hot if i>=4 or mode else '#b84785')
def arrows(x,y,length,s,t):
    for dx,dy in [(length,0),(0,-length)]:
        a.arrow(x,y,dx,dy,length_includes_head=True,width=2.4,head_width=14,head_length=15,color='k',lw=0)
    txt(x+length*.66,y+22,s,33)
    txt(x-26,y-length*.57,t,33,rot=90)
txt(371,1876,'选取通道一、通道二均有效的样本',34)
for i,(x,y,p) in enumerate([(90,1999,'0.9%'),(350,1999,'2.4%'),(633,1995,'0.5%'),(889,1998,'1.8%'),(130,3276,'0.4%'),(399,3280,'1.5%')]):
    inset(x,y,i,p)
    if i%2: txt(x+117,y-48,'＋ 信号一\n增强条件' if i<4 else '＋ 信号二\n增强条件',34,red)
    else: txt(x+117,y-30,'未加信号',35,muted)
txt(358,2273,'样本 04')
txt(880,2273,'样本 11')
arrows(48,2275,150,'通道一','通道二')
arrows(92,3563,150,'通道一','通道二')
for i,(x,y,p) in enumerate([(2279,1945,'0.21%'),(2543,1946,'0.1%'),(762,3276,'1.5%')]):
    inset(x,y,i,p,True)
txt(2538,1864,'信号一的双通道分布',35)
line(2370,1889,2707,1889,w=4)
txt(2397,1917,'样本 11')
txt(2665,1917,'样本 14')
txt(896,3233,'信号二\n双通道分布',34)
arrows(2239,2235,149,'通道三强度','通道四强度')
arrows(740,3529,112,'通道三强度','通道四强度')
# 模拟独立重复的信号点阵
for j in range(2):
    y=1992+134*j
    for i in range(6):
        x=1226+123*i
        a.add_patch(Circle((x+61.5,y+62),60.9,fc=blush,ec=ink if not j else violet,alpha=.85 if not j else .65,lw=1.8*u))
        for n,d,alpha in [(950 if not j else 170,3,.055),([55,34,39,78,74,72,7,3,4,12,8,15][i+j*6],2.8,.72)]:
            t=rng.uniform(0,2*np.pi,n)
            r=np.sqrt(rng.random(n))*59
            X=x+61.5+r*np.cos(t)
            Y=y+62+r*np.sin(t)
            dots(X,Y,d*2.5,ink,alpha*.14)
            dots(X,Y,d,ink,alpha)
        if i in [3,5] and j:
            for size,opacity in [(16,.1),(10,.2),(7,.9)]: dots(x+75,y+(62 if i==3 else 100),size,ink,opacity)
    rect(1226,y,738,124,lw=2.4)
    line(1594,y,1594,y+124,w=2.4)
    txt(1975,y+62,['样本 04','样本 14'][j],36,'k','left')
for i in range(6):
    c=muted if i<3 else red
    txt(1287+i*123,1968,str(i%3+1),34,c)
    if i%3==1:
        xx=1287+i*123
        txt(xx,1916,'未加信号' if i==1 else '＋ 信号一增强',35,c)
        line(xx-168,1947,xx+168,1947,c,4)
txt(2036,1966,'重复编号',34)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

