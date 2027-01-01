# -*- coding: utf-8 -*-
"""八面板构成分析。比例为图示估值，降维坐标由参数化分布合成。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, Polygon, FancyBboxPatch
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
rng=np.random.default_rng(8671)
base=['#424242','#e69f00','#0072b2','#56b4e9','#009e73','#d55e00','#cc79a7','#000000',
      '#1c354d','#2e918f','#95c46d','#c6d7b9','#c6bfe6','#c29af7','#ff707d','#2185c1','#00a655','#bdd2d0','#6c9493']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif os.getenv('NMA_FIG_CMAP'):
    base=plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.05,.95,len(base)))
G,O,B,L,T,R,P,K,N,J,V,S,*ages=base
W,H=2169,2081
fig=plt.figure(figsize=(W/144,H/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
def label(x,y,s,size=26,align='center',rot=0,bold=False):
    ax.text(x,y,s,fontsize=size/2,ha=align,va='center',rotation=rot,
            fontweight='bold' if bold else 'normal',linespacing=1.12,zorder=6)
def line(x,y,c='k',w=1.35):
    ax.plot(x,y,color=c,lw=w/2,solid_capstyle='butt',zorder=4)
def box(x,y,w,h,c,edge='none',lw=.6,r=0):
    shape=FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',facecolor=c,edgecolor=edge,lw=lw/2) if r else Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=lw/2)
    ax.add_patch(shape)
def dot(x,y,r,c,edge='none',lw=1):
    ax.add_patch(Circle((x,y),r,facecolor=c,edgecolor=edge,lw=lw/2))
def poly(coords,c,edge='#303334'):
    ax.add_patch(Polygon(coords,facecolor=c,edgecolor=edge,lw=.32))
def key(x,y,cols,names,gap=34,round_key=False):
    for i,(c,n) in enumerate(zip(cols,names)):
        yy=y+gap*i
        if round_key: dot(x,yy,9,c)
        else: box(x-12,yy-12,24,24,c)
        label(x+23,yy,n,26,'left')
for a,x,y in zip('abcdefgh',[1,1714,1,1497,1,10,857,1539],[15,15,472,472,1055,1589,1589,1589]):
    label(x,y,a,39,'left',bold=True)
# 流程图，全部使用几何图元绘制
for x,txt in zip([123,455,798,1112,1472],['已归档的\n系统样本','核心单元\n分离','多通道\n信号采集','数据\n处理','结果分析\n与解释']):
    label(x,339,txt,26)
for x in [267,575,903,1241]:
    line([x,x+91],[340]*2,'k',4)
    poly([(x+86,333),(x+103,340),(x+86,347),(x+90,340)],'k','none')
# 分段管道和储存筒
pts=np.array([(51,185),(49,172),(25,157),(18,145),(23,92),(20,63),(65,82),(90,81),(135,55),(132,89),(142,143),(130,171),(111,180),(86,178),(85,216)])
for j,(p,q) in enumerate(zip(pts,pts[1:])):
    for u in np.arange(0,1,7/np.linalg.norm(p-q)):
        x,y=p+u*(q-p)
        rad=(3+9*u if j==1 else 3 if j==0 else 13-9*u if j==13 else rng.uniform(10,13))
        dot(x,y,rad,'#ce898c','#ac5559',.65)
        dot(x-3,y-4,rad*.55,'#da9999')
t=np.linspace(0,1,80)
line(166+40*np.sin(1.8*t),73+25*t+48*t*t,'k',4)
poly([(198,138),(201,157),(212,142),(203,145)],'k')
for x,y in [(162,164),(210,166),(181,172)]:
    box(x,y+15,25,84,'#f7efec','#b3b3b3',.7,10)
    box(x+1,y+39,23,56,'#d86f73',r=9)
    box(x+1,y+39,21,51,'#efa3a1',r=8)
    box(x+2,y+38,7,43,'#f8d9c9')
    box(x,y,26,20,'#e96930',r=3)
    for i in range(2,26,3): line([x+i]*2,[y+2,y+18],'#ffb07e',.7)
    for i in range(21,40,4): box(x+2,y+i,22,3,'#ec804d')
for x,y in [(399,126),(510,198)]:
    dot(x,y,52,'#e0e4f3','#899ed3',3)
    for k in range(33):
        a=rng.uniform(0,6.28)
        b=np.linspace(0,6.28,32)
        line(x+39*np.cos(a)+rng.uniform(3,11)*np.cos(b),y+39*np.sin(a)+rng.uniform(3,11)*np.sin(b),'#a6b8df',.7)
    dot(x-13,y-7 if x<450 else y+7,16,'#95a8d5')
for x,y in [(440,138),(400,175),(436,181),(476,171),(389,218),(456,233)]: dot(x,y,16,'#7d91be')
poly([(686,82),(842,66),(906,109),(906,207),(842,232),(686,218)],'#c7cccd')
poly([(686,186),(842,193),(906,185),(906,207),(842,232),(686,218)],'#999fa1')
poly([(842,193),(906,185),(906,207),(842,232)],'#797e80')
poly([(691,77),(822,63),(822,197),(691,191)],'#424445')
poly([(692,82),(818,70),(692,190)],'#505454','none')
box(708,95,91,63,'#222627','#888')
poly([(709,95),(799,89),(799,111),(709,115)],'#516c88')
for rad in [17,14,11]: dot(751,124,rad,'#232727','#8a9194',.6)
poly([(744,127),(752,115),(758,127)],'#c4c6c6')
poly([(823,68),(842,66),(842,192),(823,191)],'#e5e8e9')
box(1099,212,20,32,G)
poly([(1073,253),(1089,241),(1130,241),(1142,253)],'#666')
line([1073,1142],[254,254],G,4)
box(1006,83,213,131,G,'#111',1,6)
box(1014,93,197,112,'white',r=3)
line([1026,1026,1110],[107,192,192],'k',1)
for x,y,c in [(1040,125,T),(1041,150,L),(1065,143,B),(1053,180,O),(1095,130,P),(1089,166,R)]:
    ax.scatter(rng.normal(x,6,130),rng.normal(y,9 if c==B else 5,130),s=.25,c=[c],lw=0,zorder=3)
box(1137,117,62,20,'#cbd2df',G)
for i in range(5):
    for j in range(3): dot(1165+i*4,121+j*5,1.5,[B,T,P,R,O][(i+j)%5])
box(1133,161,69,31,'white',G)
for i in range(10):
    line(1134+6.5*i+t*9,191-rng.uniform(17,24)*np.sin(np.pi*t)**3,[B,T,R,N][i%4],1.3)
line([1290,1290,1498],[90,250,250],'#222',3)
for x in [1382,1452]:
    line([x,x],[90,250],'#888',1.1)
    dy=np.r_[rng.exponential(32,37).clip(2,112),118,92]
    ax.scatter(x+rng.normal(0,14,len(dy)),250-dy,s=10,c='#cf5457',lw=0)
label(1522,69,'颜色\n标尺',14)
cm=plt.get_cmap(os.getenv('NMA_FIG_CMAP') or 'YlOrRd')
for i in range(35): box(1505+i,88,1.1,11,cm(.7*i/35))
for i in range(6):
    for j in range(6):
        box(1537+i*16.5,122+j*17.2,16.6,17.3,cm(rng.uniform(.52,.75) if abs(5-i-j)<1.6 else rng.uniform(.02,.32)))
    label(1640,131+i*17,'标签'+str(i+1),14,'left')
    label(1545+i*16.5,254,'标签'+str(i+1),14,rot=90)
for xx,yy,dd in [(1545,122,16.5),(1578,122,16.5),(1611,122,16.5),(1553,114,33),(1570,106,49)]:
    line([xx,xx,xx+dd,xx+dd],[yy,yy-8,yy-8,yy],G,.65)
    line([1537+yy-122,1537+yy-130,1537+yy-130,1537+yy-122],[xx-1414,xx-1414,xx+dd-1414,xx+dd-1414],G,.65)
# 区间计数
bins=[f'{i}–{i+9}' for i in range(20,90,10)]+['90+']
counts=[1,20,33,30,31,31,37,6]
line([1844,1844,2152],[19,293,293])
for i in (0,20,40):
    yy=293-i*6.67
    line([1832,1844],[yy]*2)
    label(1822,yy,str(i),23,'right')
for i,(v,c) in enumerate(zip(counts,[O]+ages)):
    x=1874+i*35.3
    box(x-15.5,293-v*6.67,31,v*6.67,c)
    line([x,x],[293,305])
    label(x,349,bins[i],22,rot=90)
label(1744,153,'各区间\n样本数量',27,rot=90)
label(1998,415,'时间区间（年）')
# 横向堆叠条，按计数归一化
data=[
[[5,1],[24,13],[18,13],[17,14],[11,19],[12,21],[12,8],[0,1]],
[[1,1,4],[6,2,29],[4,3,24],[9,4,18],[11,8,11],[17,6,10],[10,4,6],[1,0,0]],
[[3,3,0],[13,21,3],[8,19,4],[8,20,3],[2,26,2],[3,30,0],[6,14,0],[0,1,0]],
[[5,1],[36,1],[29,2],[26,5],[26,4],[25,8],[16,4],[1,0]],
[[0,3,1,2,0],[3,22,10,2,0],[2,11,10,8,0],[2,11,13,4,1],[5,9,10,6,0],[5,6,11,11,0],[4,5,4,7,0],[0,0,1,0,0]]]
for j,(x,cols,names,title) in enumerate(zip([148,394.5,641,887.5,1133],[[G,O],[G,O,L],[G,O,B],[G,O],[K,O,L,T,B]],[['甲类','乙类'],['左侧区域','中央区域','右侧区域'],['状态一','状态二','未知'],['否','是'],['一级','二级','三级','四级','未知或缺失']],['类别','主要区域\n位置','信号\n状态','是否接受\n预处理','综合等级'])):
    if j==4:
        key(x+18,487,[G,O,B],[names[0],names[1],names[4]],36)
        key(x+113,487,[L,T],names[2:4],36)
    else:
        order=[2,0,1] if j==1 else range(len(cols))
        key(x+20,559-36*(len(cols)-1),[cols[k] for k in order],[names[k] for k in order],36)
    line([x-6,x-6,x+215],[582,903,903])
    for i,row in enumerate(data[j]):
        y=595+41.1*i
        left=x
        for f,c in zip(row,cols):
            width=215*f/sum(row)
            box(left,y-12.5,width,25,c)
            left+=width
        line([x-17,x-6],[y,y])
        if not j: label(122,y,bins[7-i],23,'right')
        if j==4: label(1364,y,'$n$ = '+str(counts[7-i]),26,'left')
    for f in (0,.5,1):
        xx=x+215*f
        line([xx,xx],[903,916])
        label(xx,934,str(f),23)
    label(x+107,992 if '\n' in title else 978,title)
label(14,742,'时间（年）',26,rot=90)
# 纵向堆叠条，依据累计分界高度估读
groups=['簇群'+str(i+1) for i in range(7)]
types=['模式'+str(i+1) for i in range(4)]
cc=[K,O,B,R,T,L,P]
sets=[
(122,348,[178,296],63,['早期组','晚期组'],'时期分组',[[1411,1253,1182],[1348,1264,1163]]),
(415,710,[470,560,651],57,['状态一','状态二','未知'],'信号状态',[[1203,1193,1133],[1421,1289,1187],[1274,1178,1083]]),
(777,1069,[830,922,1012],57,['右侧\n区域','左侧\n区域','中央区域'],'主要区域位置',[[1330,1275,1162],[1399,1253,1179],[1419,1223,1158]]),
(1423,1812,[1477,1571,1665,1759],64,types,'簇群构成',[[1430,1423,1126,1126,1111,1100],[1429,1423,1099,1099,1095,1086],[1428,1425,1095,1095,1091,1087],[1423,1397,1179,1177,1152,1090]])]
for j,(x,end,centers,width,names,title,rows) in enumerate(sets):
    line([x,x,end],[1065,1432,1432])
    for i in range(5):
        y=1432-88*i
        line([x-12,x],[y,y])
        if j in (0,3): label(x-19,y,f'{i/4:.2f}' if i else '0',23,'right')
    if j in (0,3): label(x-99,1247,'样本比例',27,rot=90)
    for xx,name,row in zip(centers,names,rows):
        prev=1432
        for y,c in zip(row+[1081],cc if j==3 else [N,J,V,S]):
            box(xx-width/2,y,width,prev-y,c)
            prev=y
        line([xx,xx],[1432,1444])
        label(xx,1478 if '\n' in name else 1465,name,22)
    label((x+end)/2,1502 if j==3 else 1528,title)
key(1111,1162,[N,J,V,S],types,44)
key(1851,1135,[N,O,B,R,T,L,P],groups,33)

# 使用弯曲椭圆及向中心收窄的分支模拟二维嵌入
def cloud(x,y,a,b,angle,bend=0,taper=0):
    n=int(a*b*3.6)
    t=rng.uniform(0,2*np.pi,n)
    r=rng.random(n)**.56
    u=r*np.cos(t)
    v=r*np.sin(t)*(1-taper*u)+bend*(u*u-.26)
    w=np.deg2rad(angle)
    return np.column_stack([x+a*u*np.cos(w)-b*v*np.sin(w),y+a*u*np.sin(w)+b*v*np.cos(w)])+rng.normal(0,.95,(n,2))
def branches(core,ends,center):
    result=[cloud(*params) for params in core]
    for x,y,a,b in ends:
        theta=np.arctan2(center[1]-y,center[0]-x)
        result.append(cloud(x,y,a,b,np.degrees(theta),rng.uniform(-.8,.8),.65))
    return np.vstack(result)
def embed(x,y,title):
    line([x,x,x+118],[y-126,y,y],'k',2.6)
    label(x+59,y+31,'降维轴 1',25)
    label(x-25,y-62,'降维轴 2',25,rot=90)
    label(x+207 if x<1500 or y>1000 else x+62,y-442 if y>1000 else 509,title)
def scatter(xy,indices,colors,offset=0):
    order=rng.permutation(len(xy))
    ax.scatter(xy[order,0]+offset,xy[order,1],c=np.asarray(colors)[indices[order]],s=.68,linewidths=0,alpha=1,zorder=2)
embed(1537,939,'全部单元')
key(1966,620,cc,groups,33,True)
main=branches([(1715,701,94,59,-14,.3),(1714,659,68,47,-27),(1683,744,68,41,-53),(1756,721,85,26,18,-.4),(1755,819,56,36,54,.6),(1742,789,42,16,64)],
[(1559,687,15,10),(1591,725,18,8),(1609,634,26,11),(1605,788,28,16),(1610,737,26,5),(1629,681,22,12),(1644,660,19,7),(1666,604,20,12),(1705,598,21,6),(1718,604,20,6),(1740,602,25,10),(1760,596,23,10),(1789,621,28,5),(1812,600,24,10),(1808,560,21,8),(1834,630,28,9),(1817,647,17,9),(1775,759,13,6),(1802,771,28,7),(1819,814,15,8),(1803,804,11,6),(1788,897,20,9),(1819,915,14,6),(1746,908,17,13),(1734,863,10,5),(1709,878,20,11),(1682,904,22,9),(1652,863,14,10),(1692,836,17,8),(1665,830,13,9),(1639,832,16,6),(1658,807,25,5)],(1713,700))
clusters=[[(1827,838,27,5,-57,-.82),(1835,703,17,4,72,.75)],[(1856,860,31,23,-24,.3),(1882,850,21,11,-35),(1876,891,17,5,-58,-.5)],[],[(1931,695,16,1,-49,.8)],[(1884,715,47,18,27,.6),(1869,722,26,19,-27)],[(1864,784,42,32,60,.25),(1887,762,28,13,-9),(1914,794,22,10,43,.88)],[(1881,669,39,18,13,.81)]]
for i,params in enumerate(clusters):
    points=main if i==2 else np.vstack([cloud(*p) for p in params])
    scatter(points,np.full(len(points),i),cc)
# 共用坐标，将三个分组变量分开编码
xy=branches([(256,1787,81,55,-12,.45),(289,1774,85,49,5),(306,1839,74,57,32,.48),(175,1872,53,37,-42,.55),(168,1826,47,15,-17),(234,1850,62,16,-78,1),(245,1885,47,14,-31),(359,1820,48,22,79,.38),(310,1878,40,16,-4),(234,1743,42,18,36)],
[(79,1891,18,10),(97,1860,23,8),(108,1906,10,5),(100,1815,23,13),(132,1805,17,8),(115,1757,25,17),(154,1793,22,9),(178,1772,18,8),(180,1748,22,9),(166,1712,18,12),(205,1679,21,10),(236,1659,20,8),(207,1719,18,10),(237,1720,17,9),(257,1710,21,10),(280,1662,18,10),(288,1687,8,7),(292,1704,13,7),(305,1711,23,9),(324,1716,24,9),(357,1711,23,13),(347,1745,23,15),(381,1776,20,9),(401,1809,24,14),(415,1842,17,10),(400,1869,23,7),(451,1855,18,10),(374,1897,18,7),(362,1919,25,8),(385,1931,17,7),(336,1933,21,14),(337,1958,13,7),(313,1968,16,11),(287,1944,13,7),(289,1902,21,8),(280,1985,16,6),(266,1971,14,9),(253,2017,24,8),(316,2005,19,9),(215,1984,14,8),(188,1987,18,9),(232,1945,19,11),(252,1920,26,13),(195,1940,15,8),(149,1947,21,12),(149,1977,25,9),(103,1950,17,13)],(263,1813))
x,y=xy.T
def field(centers,noise):
    s=np.zeros_like(x)
    for a,b,w,h in centers:
        s+=np.exp(-((x-a)/w)**2-((y-b)/h)**2)
    return s+noise*rng.standard_normal(len(x))+.1*np.sin(x/7)*np.cos(y/6)
f=np.ones(len(x),int)
f[field([(245,1864,41,50),(204,1784,15,47),(313,1870,23,36),(307,1712,11,19),(334,1924,17,14)],.18)>.44]=2
f[field([(127,1826,77,17),(215,1782,21,50),(94,1755,19,26)],.14)>.49]=3
f[field([(145,1891,45,36),(324,1797,40,27),(339,1859,17,32),(149,1932,32,11),(366,1931,10,9),(311,1966,9,17),(79,1891,7,15),(122,1771,15,12),(208,1689,13,8),(283,1676,14,7),(407,1838,11,16)],.18)>.54]=0
f[field([(99,1865,19,6),(223,1844,10,37),(319,1892,16,16),(201,1682,11,8)],.12)>.52]=4
f[field([(211,1923,12,13),(318,1935,23,12),(161,1969,21,6)],.1)>.47]=5
f[(y>1995)&(x>325)]=6
f[(x<162)&(x>114)&(y>1862)&(y<1930)]=0
f[(y>1994)&(x<157)]=6
g=(field([(169,1746,42,49),(209,1679,26,17),(147,1791,27,15),(123,1803,18,8),(104,1950,22,21),(82,1858,40,19),(232,1940,22,21),(283,1662,25,18),(323,1716,33,41),(252,1770,27,33),(383,1774,24,15),(187,1898,18,34)],.16)<.48).astype(int)
g[(y<1697)&(x<229)]=0
g[(y<1755)&(x>304)&(x<344)]=0
g[(y>1788)&(y<1890)&(np.abs(x-220+.42*(y-1830))<5)]=0
h=np.ones(len(x),int)
h[field([(288,1851,49,31),(320,1808,25,22),(209,1808,17,28),(267,1968,6,17)],.13)>.48]=2
h[field([(86,1889,42,44),(150,1944,25,14),(189,1988,15,18),(214,1678,27,15),(283,1666,24,28),(318,1894,34,48),(330,1937,28,26),(305,1976,25,21),(361,1774,32,10),(419,1813,21,22),(314,1738,12,15)],.11)>.48]=0
h[(x>289)&(x<341)&(y>1854)&(y<1936)]=0
h[(x>389)&(x<429)&(y>1794)&(y<1824)]=0
for off,idx,colors,names,lx,ly,step in [(0,f,cc,["子群"+str(i+1) for i in range(7)],500,1714,36),(839,g,[R,B],['早期组','晚期组'],1338,1812,42),(1520,h,[G,O,L],['状态一','状态二','未知'],2015,1790,40)]:
    embed(59+off,2047,'目标单元分布')
    scatter(xy,idx,colors,off)
    key(lx,ly,colors,names,step,True)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.015,facecolor='#FFFFFF')
plt.close(fig)

