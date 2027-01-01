# -*- coding: utf-8 -*-
"""多组指标的对照图。数据为按参考图估读的示例，热图与密度分布为模拟值。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, Polygon, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap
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
base=['#50b6de','#ee8a40','#2db47d','#f04141','#6896cc','#625da3','#838386','#ff801b','#ad529a','#06aaca','#303796','#09cefa']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    base=[pal[i%len(pal)] for i in range(len(base))]
C,O,G,R,B,P,M,T,V,A,D,L=base
cmap=plt.get_cmap(os.environ['NMA_FIG_CMAP']) if os.getenv('NMA_FIG_CMAP') else LinearSegmentedColormap.from_list('scale',[P,'#fff',R])
rng=np.random.default_rng(8667)
W,H=2162,2238
fig=plt.figure(figsize=(W/144,H/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
K='#211f20'
def tx(x,y,s,n=20,c='black',ha='center',rot=0,bold=False):
    if isinstance(s,str) and set(s)=={'*'}:
        step=n*.49
        center=x-(len(s)*step/2 if ha=='right' else 0)
        for j in range(len(s)):
            cx=center+(j-(len(s)-1)/2)*step
            for theta in np.arange(3)*np.pi/3:
                dx,dy=n*.193*np.array([np.cos(theta),np.sin(theta)])
                ln([cx-dx,cx+dx],[y-3-dy,y-3+dy],c,1.48,z=19)
        return
    ax.text(x,y,s,fontsize=n/2,color=c,ha=ha,va='center',rotation=rot,fontweight='bold' if bold else 'normal',zorder=20,linespacing=1.13)
def ln(x,y,c=K,w=2.3,ls='-',z=2):
    ax.plot(x,y,color=c,lw=w/2,ls=ls,zorder=z,solid_capstyle='round')
def dot(x,y,c,m='o',r=16,z=7):
    ax.plot(x,y,ls='none',marker=m,ms=r/2,mec='black',mew=1.15,mfc=c,zorder=z)
def err(x,y,e):
    if e:
        ln([x,x],[y-e,y+e])
        for h in (y-e,y+e): ln([x-7,x+7],[h,h])
def series(x,y,c,e=None,m='o',r=16,z=7,join=True):
    if join: ln(x,y)
    if e is not None:
        for u,v,t in zip(x,y,e):err(u,v,t)
    dot(x,y,c,m,r,z)
def key(x,y,c,s,m='o',span=42,r=16):
    ln([x,x+span],[y,y])
    dot(x+span/2,y,c,m,r)
    tx(x+span+10,y,s,20,ha='left')
def axis(x,t,b,right,xt,yt,title='',xlabel='',gap=83):
    ln([x,x],[t,b],w=1.35)
    ln([x,right],[b,b],w=1.35)
    for a,s in xt:
        ln([a,a],[b,b+11],w=1.35)
        if s!='': tx(a,b+31,str(s))
    for a,s in yt:
        ln([x-10,x],[a,a],w=1.35)
        if s!='': tx(x-17,a,f'{s:,}' if isinstance(s,int) else s,ha='right')
    if title: tx(x-gap,(b+t)/2,title,20,rot=90)
    if xlabel:tx((right+x)/2,b+68,xlabel)
def ticks(a,b,labels):return list(zip(np.linspace(a,b,len(labels)),labels))
def box(x,y,w,h,c,ec=K,lw=1.3):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw/2,zorder=3))
def arrow(x,y,X,Y,c='black'):
    ax.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle='simple,head_width=6,head_length=7,tail_width=1.1',color=c,lw=0,shrinkA=0,shrinkB=0,zorder=6))
def stars(x,y,s,c=K):tx(x,y,s,21,c)
for i,(x,y) in enumerate([(0,42),(1425,42),(0,417),(922,417),(1580,423),(922,804),(0,1270),(728,1270),(0,1689),(1142,1826)]):
    tx(x,y,'abcdefghij'[i],32,ha='left',bold=True)
# a,b
for x,name in zip([142,659,1031],['系统一','系统二','系统三']):tx(x,66,name,ha='left')
axis(139,97,298,459,ticks(139,459,[7,11,15,19,23]),ticks(298,97,[0,500,1000,1500,2000]),'累计响应量（单位）','经过时间（天）',96)
axis(647,83,298,968,ticks(647,967,[6,9,12,15,18,21]),ticks(298,84,[0,'',500,'',1000,'']),'累计响应量（单位）',gap=106)
ln([998]*2,[84,298],w=1.4,ls=(0,(5,5)))
axis(1021,298,298,1343,ticks(1021,1342,[6,9,12,15,18,21]),[])
tx(994,366,'经过时间（天）')
axis(1532,83,298,1854,ticks(1532,1852,[6,9,12,15,18,21]),ticks(298,84,[0,'',400,'',800]),'累计响应量（单位）','经过时间（天）',88)
for x,y in [(152,110),(661,116)]:
    key(x,y,C,'状态甲（+）')
    key(x,y+47,O,'状态甲（−）')
for i,(c,s) in enumerate([(G,'状态甲（+）'),(R,'状态甲（−） 对照组'),(B,'状态甲（−） 组合组')]):key(1881,110+38*i,c,s)
for x,y1,y2,e1,e2 in [
([138,219,279,338,379,419],[298,285,259,231,174,131],[300,292,282,273,245,224],[0,0,0,13,20,21],[0,0,0,8,17,19]),
([668,754,817,882,925,967],[298,286,268,249,222,205],[298,298,297,295,294,292],[0,7,11,17,27,35],[0]*6),
([1042,1128,1192,1256,1299,1342],[290,274,248,219,174,144],[292,284,268,257,233,215],[0,0,9,16,31,36],[0,0,0,0,8,7])]:
    series(x,y2,O,e2,r=16.5)
    series(x,y1,C,e1,r=16.5,z=8)
dot(138,300,O,z=9)
for x,y,n in [(339,212,1),(376,148,4),(419,103,4),(882,226,1),(925,190,3),(967,165,4),(1299,138,2),(1342,101,3)]:stars(x,y,'*'*n)
x=[1553,1638,1745,1788,1831]
series(x,[287,274,221,185,91],G,[0,6,17,28,60])
series(x,[287,272,223,178,134],B,[0,6,14,20,25],z=8)
series(x,[291,277,249,225,203],R,[0,0,9,13,18],z=9)
stars(1831,23,'***',G)
stars(1831,8,'*',B)
# c
for i,x in enumerate([114,575]):
    xx=np.linspace(x+45,x+260,5)
    axis(x,452,692,x+307,zip(xx,[0,0.5,1,5,10]),ticks(692,452,list(range(0,81+20*i,20))),f'第{"二" if i else "一"}类单元增长率（%）',gap=73 if not i else 82)
    ln([xx[0],xx[-1]],[742,742])
    tx(x+152,767,'输入强度（单位）')
    for j,(c,yy,ee) in enumerate([(G,[505,502,493,497,494],[9,7,6,6,8]),(B,[505,506,534,579,607],[8,10,5,9,9]),(R,[505,530,567,593,653],[9,5,9,9,7])]):
        if i:
            yy=[[494,495,487,487,488],[494,520,554,581,601],[494,535,559,594,626]][j]
            ee=[[0,0,7,0,4],[0,6,6,7,7],[0,10,10,6,6]][j]
        series(xx,yy,c,ee,r=12,z=7+j)
    for p,h in zip(xx[1:],([468,462,464,464],[464,458,459,461])[i]):
        for j,c in enumerate([R,B]):stars(p,h+j*13,'***' if p==xx[1] and not i else '****',c)
    xx=np.linspace(x+34,x+261,6)
    axis(x-3,830-3*i,1068,x+300,zip(xx,[0,0,1.25,2.5,5,10]),ticks(1068,830-i*3,([0,10,20,30],[0,500,1000,1500])[i]),'总体单元的指标'+('乙' if i else '甲')+'输出量\n（单位）',gap=85 if not i else 114)
    for j,c in enumerate([G,B,R]):
        yy=([[1068,954,917,939,939,942],[1068,962,947,956,974,1012],[1068,942,996,1014,1029,1035]],[[1068,955,944,943,931,918],[1068,949,970,1013,1032,1034],[1068,949,1017,1040,1039,1042]])[i][j]
        ee=([[0,14,38,40,41,22],[0,25,12,12,9,4],[0,6,4,4,4,4]],[[0,9,9,7,8,9],[0,12,7,13,6,27],[0,12,14,6,6,11]])[i][j]
        series(xx,yy,c,ee,r=12,z=7+j)
    for p,h,s in zip(xx[2:],([852,873,878,901],[917,918,905,889])[i],(['无差异','无差异','*','****'],['**','****','****','****'])[i]):
        tx(p,h,s,16 if s=='无差异' else 21,B)
        tx(p,h+(22 if s=='无差异' else 13),'****',15 if i else 21,R)
    ln([xx[0]-7,xx[0]+7],[1119]*2)
    ln([xx[1],xx[-1]],[1119]*2)
    tx(xx[0],1142,'无输入')
    tx(x+170,1154,'输入强度\n（单位）')
for x,c,s in [(181,R,'组合甲'),(390,B,'组合甲（修订版）'),(663,G,'对照组')]:key(x,1210,c,s)
# d,e
for i,x in enumerate([1009,1177,1341]):
    a,b=x+40,x+102
    tx(x+71,436,['指标甲','指标乙','指标丙'][i])
    axis(x,476 if not i else 692,692,x+145,[(a,'−'),(b,'+')],ticks(692,476,[0,20,40,60,80]) if not i else [],'正响应单元（%）' if not i else '',gap=70)
    if i:ln([x-11]*2,[476,692],ls=(0,(4,3)))
    for y,v in [[(566,631),(584,626),(580,662),(582,635),(580,631)],[(523,587),(543,565),(541,584),(627,652)],[(489,583),(492,602),(497,570),(561,650)]][i]:
        ln([a,b],[y,v],'black')
        dot(a,y,'#ff9e36' if not os.getenv('NMA_FIG_PALETTE') else O,r=13)
        dot(b,v,'#539ff1' if not os.getenv('NMA_FIG_PALETTE') else B,r=13)
    y=[546,504,473][i]
    ln([a,b],[y,y]);stars(x+71,y-3,['**','*','***'][i])
tx(972,718,'参数甲')
x=[1673,1711,1823,1936]
axis(1673,436,700,1937,zip(x,[0,1,'4–5',7]),ticks(700,436,[0,20,40,60,80,100]),'正响应单元（%）',gap=73)
tx(1632,728,'天数')
for c,m,y,e,s,h in [(P,'^',[700,469,446,439],[0,9,0,0],'属性一',441),(G,'s',[694,473,513,588],[15,8,24,22],'属性二',590),(V,'v',[652,592,539,558],[8,0,17,13],'属性三',558),(T,'o',[662,524,649,647],[17,19,14,13],'表面\n参数甲',650)]:
    series(x,y,c,e,m)
    tx(1954,h,s,ha='left')
ln([1609,1987,1987],[766,737,679],T,2)
ln([2027,2027,2070],[679,737,766],T,2)
for i,x in enumerate([1608,1726,1843,1961]):
    axis(x,771,881,x+110,[],[])
    tx(x+56,771,['第 0 天','第 1 天','第 4–5 天','第 7 天'][i])
    u=np.linspace(0,110,160)
    for j in [0,1]:
        p=[[0,22,26,29,35,60,83,110],[0,23,26,38,52,70,84,100,110],[0,22,30,36,44,50,61,73,90,110],[0,21,26,32,45,58,76,85,110]][i]
        v=[[0,0,100,42,23,18,0,0],[0,0,33,20,24,53,88,44,0],[0,0,36,86,76,93,67,16,0,0],[0,0,29,91,55,46,11,0,0]][i]
        if j: p=[0,22,25,29,34,49,72,90,110];v=[0,0,86,96,41,10,1,0,0] if i>1 else [0,0,98,0,0,0,0,0,0]
        y=881-PchipInterpolator(p,v)(u)*rng.normal(1,.038,len(u))
        if not j: ax.fill_between(x+u,y,881,color=O,alpha=.43)
        ln(x+u,y,T if j else O,2,'--' if j else '-')
arrow(1595,823,1595,771);tx(1594,853,'密度',rot=90)
tx(1649,902,'信号甲');arrow(1694,902,2071,902)
for x,s,ls in [(1715,'仅参照项','--'),(1895,'组合信号','-')]:
    ln([x,x+35],[929,929],T,ls=ls);tx(x+45,929,s,ha='left')
# f
tx(966,866,'第八类\n单元')
for y in [876,864]:
    ax.add_patch(Ellipse((1066,y),120,27,fc=(*matplotlib.colors.to_rgb(R),.36),ec=K,lw=1.4))
for x in (1006,1126):ln([x,x],[864,876])
tx(1168,798,'参数甲');arrow(1168,812,1168,839,T)
ln([1168,1271],[855]*2)
dot(1168,855,O,r=23);box(1265,844,12,24,M,lw=2)
tx(1168,886,'0');tx(1271,886,'24 时');tx(1288,855,'信号分析',ha='left')
a=np.array([.55,.75,1.1,1,-1.15,-.88,-.49,-.65])
data=np.outer(np.r_[np.ones(106),-np.ones(78)],a)+rng.normal(0,.39,(184,8))
data+=np.sin(np.arange(184)[:,None]/5)*.16
ax.pcolormesh(np.linspace(1032,1278,9),np.linspace(916,1191,185),data,cmap=cmap,vmin=-2,vmax=2)
box(1032,916,246,275,'none');ln([1155]*2,[916,1191],w=1)
ax.pcolormesh([975,999],np.linspace(1001,1097,101),np.linspace(2,-2,100)[:,None],cmap=cmap)
box(975,1001,24,96,'none');tx(987,984,'2');tx(987,1115,'−2')
tx(942,1049,'信号值\n（标准化）',rot=90)
tx(982,1204,'参数甲')
for i in range(8):tx(1047+i*30.75,1204,'−' if i<4 else '+')
ln([1290]*2,[923,1071])
tx(1300,998,'222 个指标\n代表项\n指标 01\n指标 02\n指标 03\n指标 04',ha='left')
arrow(1410,1036,1497,1036)
axis(1520,990,1144,1859,ticks(1520,1804,[0,20,40,60,80]),[],xlabel=r'$-\log_{10}(P)$')
for i,(w,s) in enumerate(zip([323,291,254,162],['系统周期','单元切换周期','信号转换过程','周期检查点'])):
    box(1520,1001+i*35,w,28,'#babbbc');tx(1524,1015+i*35,f'项目 00{i+1}  {s}',ha='left')
# g
axis(57,1275,1575,642,[(183,0),(243,'$10^3$'),(418,'$10^4$'),(577,'$10^5$')],[])
for x in [125,183,244,418,577]:
    for d in range(1,10):ln([x+np.log10(d)*53]*2,[1575,1580],w=1.2)
arrow(33,1516,33,1274);tx(32,1548,'密度',rot=90)
tx(57,1640,'跟踪信号强度',ha='left');arrow(227,1641,642,1641)
u=np.arange(57,643,2)
for y,c,cc,peaks,peak,s in [(1424,R,T,[(274,4,27),(394,17,12),(441,49,15),(487,46,14),(513,17,9),(541,140,13)],552,'+ 参数甲'),(1575,L,D,[(227,12,19),(349,29,15),(393,141,13),(440,108,15),(497,65,16),(546,84,11)],554,'对照组')]:
    v=sum(h*np.exp(-.5*((u-x)/d)**2) for x,h,d in peaks)+5*np.exp(-.5*((u-406)/92)**2)
    v*=1+np.interp(u,u[::3],rng.normal(0,.025,len(u[::3])))
    ax.fill_between(u,y-v,y,color=c,alpha=.42)
    ln(u,y-v,c,2)
    ln(u,y-142*np.exp(-.5*((u-peak)/12)**2)-2*np.exp(-.5*((u-360)/45)**2),R if y==1424 else D,2,'--')
    tx(121,y-125,s)
    for i in range(2):
        ln([95,131],[y-94+i*30]*2,(R if y==1424 else D) if not i else (T if y==1424 else L),2,'-' if i else '--')
        tx(140,y-94+i*30,['24 时','72 时'][i],ha='left')
# h
def bracket(x,X,y,h=10):
    ln([x,x,X,X],[y+h,y,y,y+h])
def bars(x,b,w,heights,errors,points,labels):
    for i,(a,y,e,p,label) in enumerate(zip(x,heights,errors,points,labels)):
        box(a-w/2,y,w,b-y,['white','white','#626263','#cecece'][i] if i<4 and len(x)>5 else (['white','#626263','#cecece'][i] if i<3 else O),ec='black',lw=2.3)
        if e:
            ln([a,a],[y-e,y+e if len(x)==5 else y])
            ln([a-5,a+5],[y-e]*2)
            if len(x)==5:ln([a-5,a+5],[y+e]*2)
        dot(a+np.linspace(-.37*w,.37*w,len(p)) if i==0 and len(x)>5 or i==1 and len(x)==5 or i==7 else [a]*len(p),p,'white',r=6.5)
        if label: tx(a,b+70+len(label)*9,label,19,rot=90)
    for j in range(2):
        start=x[j+1]-w/2;end=x[-1]+w/2
        box(start,b+12+27*j,end-start,22,['#404042',M][j],ec='none')
        tx((start+end)/2,b+23+27*j,['组合条件甲 + 组合条件乙','+ 附加条件'][j],16,'white')
x=np.linspace(867,1146,9)
axis(843,1348,1567,1172,zip(x,['']*9),ticks(1567,1348,[0,250,500,750,1000,1250]),'指标甲（单位）',gap=98)
bars(x,1567,20,[1566,1450,1506,1513,1372,1407,1423,1465,1465],[0,18,20,18,23,21,22,0,14],[[1566,1564],[1459],[1491,1518],[1500,1523],[1355,1386],[1392,1419],[1407,1435],[1465,1464],[1456,1475]],['','','','对照组','44.甲1','44.甲2','48.乙1','47.乙2','48.乙3'])
tx(864,1630,'未处理',rot=90)
bracket(902,955,1398,24);ln([955,955],[1422,1466]);bracket(937,972,1466);stars(928,1392,'**')
for i in range(5):
    ln([972,1146-35*i],[1299+i*11]*2)
    tx(966,1301+i*10,'*'*[1,1,3,4,4][i],15,ha='right')
axis(1330,1328,1546,1659,ticks(1378,1654,['0.01','0.1',1,10]),ticks(1546,1328,[100,200,300,400,500]),'指标甲（单位）','输入量（单位）',85)
for a in [1286,1378,1470,1562]:
    for d in range(2,10):
        q=a+92*np.log10(d)
        if q>1330:ln([q,q],[1546,1551],w=1.2)
x=np.linspace(1378,1654,11)
series(x,[1470,1473,1478,1466,1457,1429,1405,1350,1378,1360,1378],O,[12,10,8,6,25,0,14,0,0,0,11],r=13,join=False)
series(x,[1488,1463,1439,1461,1463,1468,1478,1428,1454,1464,1469],C,[19,18,8,11,20,10,0,0,22,7,0],r=13,join=False)
u=np.arange(1378,1655)
ln(u,1481-125/(1+np.exp(-(u-1520)/36)))
ln(u,1457+25*np.exp(-(u-1378)/47))
ln([1671]*2,[1358,1457]);tx(1690,1413,'****',15)
key(1316,1653,C,'组合甲 + 对照组')
key(1316,1692,O,'组合甲 + 47.乙2')
x=np.linspace(1891,2057,5)
axis(1862,1321,1546,2085,zip(x,['']*5),ticks(1546,1321,[0,200,400,600]),'指标乙（单位）',gap=85)
bars(x,1546,23,[1408,1493,1504,1405,1422],[9,6,5,32,13],[[1391,1409,1420],[1485,1504,1486],[1495,1504,1510],[1342,1423,1445],[1401,1419,1440]],['','','对照组','44.甲1','47.乙2'])
for a,b,y,s in [(1891,1932,1379,'*'),(1891,1974,1357,'**'),(1974,2057,1327,'*'),(1974,2016,1306,'**')]:
    ln([a,b],[y]*2);stars((a+b)/2,y-5,s)
# i,j: abstract system symbols
def system(x,y,k,c,s=''):
    ax.add_patch(Ellipse((x,y),120*k,66*k,fc='#aaaaad',ec=c,lw=1.3))
    for j in range(3):
        ax.add_patch(Ellipse((x+(60+j*16)*k,y),12*k,12*k,fc='#aaaaad',ec=c,lw=.95))
    if s:tx(x,y,s,18)
system(85,1823,1,K,'标准系统');system(215,1881,1,R,'系统甲')
system(666,1818,.45,K);system(1656,1818,.45,R)
tx(158,1850,'或')
ax.add_patch(Ellipse((91,1900),73,73,fc='#efefef',ec=K,lw=1))
for a,b in [(78,1907),(94,1912),(104,1890),(81,1892),(107,1906)]:
    dot(a,b,'#ee8383',r=18);dot(a,b,'#9d4040',r=5,z=8)
tx(155,1705,'初始\n输入');tx(293,1705,'附加条件\n输入')
ln([180,426],[1781]*2,w=1.2)
for j,(a,n) in enumerate(zip([180,229,274,319,363],[0,8,12,16,20])):
    arrow(a,1737,a,1772,D if j else K);dot(a,1781,'white',r=8);tx(a,1802,n)
tx(432,1802,'时间（天）',17)
for a,b in [(274,1088),(1251,2065)]:ln([a,b],[1849]*2)
for i,(a,t,b,xx,xt,yt,s) in enumerate([
(273,1932,617,[294,380,445,530,595],ticks(273,595,[10,15,20,25]),ticks(2162,1945,[0,500,1000,1500,2000]),'系统四'),
(735,1935,1088,[735,861,910,961,1061],ticks(735,1036,[8,12,16,20]),ticks(2162,1962,[0,500,1000,1500]),'系统一'),
(1252,1915,1624,[1252,1273,1335,1396,1479,1520],ticks(1252,1582,[0,4,8,12,16]),ticks(2162,1915,[0,500,1000,1500]),'系统三'),
(1723,1932,2067,[1744,1830,1895,1980,2044],ticks(1723,2066,[8,12,16,20,24]),ticks(2162,1979,[0,1000,2000]),'系统二')]):
    axis(a,t,2162,b,xt,yt,'累计响应量（单位）' if i in (0,2) else '','经过时间（天）',98)
    tx(a+7,t-12,s,ha='left')
    data=[
    [(M,'o',[2154,2131,2102,2059,1980],[6,4,13,25,41],'参照组'),(G,'^',[2154,2149,2134,2107,2067],[4,6,10,12,29],'48.乙1'),(A,'v',[2154,2146,2123,2092,2053],[4,6,13,22,28],'47.乙2'),(P,'D',[2154,2152,2143,2130,2097],[4,5,6,12,25],'48.乙3')],
    [(M,'o',[2157,2120,2083,2058,1972],[6,9,16,26,41],'参照组'),(A,'v',[2159,2142,2124,2114,2052],[4,5,11,8,15],'47.乙2')],
    [(M,'o',[2153,2149,2130,2078,2007,1949],[5,5,6,17,18,26],'参照组'),('#1012bd' if not os.getenv('NMA_FIG_PALETTE') else D,'^',[2156,2151,2136,2114,2055,1998],[3,4,8,9,20,31],'44.甲1  强度 1'),(P,'^',[2157,2151,2138,2116,2079,2042],[3,4,8,9,9,14],'44.甲1  强度 3'),(B,'^',[2157,2151,2139,2117,2082,2061],[3,4,8,8,10,17],'44.甲1  强度 5')],
    [(M,'o',[2150,2123,2096,2014,1975],[6,8,12,26,20],'参照组'),(B,'^',[2150,2129,2117,2089,2059],[6,16,12,20,24],'44.甲1')]][i]
    for j,(c,m,y,e,name) in enumerate(data):
        series(xx,y,c,e,m,14 if m!='D' else 10,10-j if i in (1,2) else 7+j)
        key(a+[16,14,7,15][i],[1980,1985,1939,2007][i]+30*j,c,name,m,25,14)
for x,y,s in [(904,2051,'0.06'),(958,2017,'0.07'),(1060,1915,'0.07')]:
    tx(x,y,'$P$ = '+s)
for x,y,c,s in [(530,2027,A,'**'),(595,1907,G,'***'),(595,1920,A,'****'),(595,1932,P,'**'),(1479,1969,D,'**'),(1479,1981,B,'***'),(1520,1893,D,'*'),(1520,1905,P,'****'),(1520,1917,B,'****'),(1980,1979,B,'**'),(2044,1947,B,'***')]:
    tx(x,y,s,18,c)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.025,facecolor="#FFFFFF")
plt.close(fig)

