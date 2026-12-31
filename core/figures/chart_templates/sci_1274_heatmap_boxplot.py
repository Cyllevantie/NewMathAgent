# -*- coding: utf-8 -*-
"""多组指标轨迹。散点、簇结构和箱线分位数按图估读，仅用于版式展示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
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
rng = np.random.default_rng(8809)
W,H=2592,3870
fig=plt.figure(figsize=(W/180,H/180))
p=.4
ink='#2b2727'
base=['#386bb2','#df002c','#4682b4','#ee7948','#b7dcea','#f9b6ba',
      '#e86599','#a38ab0','#09b5b0','#09acd4','#9eb01b','#2fb252',
      '#c3a40d','#cf9807','#80a0d5','#5aa6db','#22ace2','#ee756d',
      '#129b79','#ba78a1','#86aa19','#63ae3c','#f07f27','#e56887']
cname=os.getenv('NMA_FIG_CMAP')
cmap=plt.get_cmap(cname) if cname else LinearSegmentedColormap.from_list("corr",['#2557a5','#edf3fa','#bc2326'])
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif cname:
    base=cmap(np.linspace(0,1,len(base)))
blue,red,steel,orange,ice,pink=base[:6]

def txt(x,y,s,size=22,b=False,align="center",rot=0):
    fig.text(x/W,1-y/H,s,ha=align,va='center',rotation=rot,fontsize=size*p,
             weight='bold' if b else 'normal',linespacing=1.18,color='#090909')

def area(x,y,r,b,frame='half',lw=1.8):
    a=fig.add_axes([x/W,1-b/H,(r-x)/W,(b-y)/H])
    a.set(xlim=(x,r),ylim=(b,y),xticks=[],yticks=[])
    for key,sp in a.spines.items():
        sp.set_visible(frame=='full' or (frame=='half' and key in ('left','bottom')))
        sp.set_linewidth(lw*p)
        sp.set_color(ink)
    return a

def dots(a,x,y,color,d,**kw):
    a.scatter(x,y,s=(d*p)**2,c=color,linewidths=0,zorder=4,**kw)

def legend(x,y,size=20,title=False):
    if title:
        txt(x,y,'状态',size*1.22)
        y+=size*2
    for i,(s,c) in enumerate(zip(['基准','偏移'],[blue,red])):
        fig.text((x-size)/W,1-(y+i*1.75*size)/H,'●',ha='center',va='center',color=c,fontsize=size*1.15*p)
        txt(x+size*.3,y+i*1.75*size,s,size,align='left')

for x,y,s in [(6,23,'A'),(1246,23,'B'),(5,755,'C'),(1326,755,'F'),(3,1696,'D'),
              (3,2366,'E'),(980,2366,'H'),(5,3148,'G'),(979,3148,'I')]:
    txt(x,y,s,55,True,'left')

# A
txt(646,29,'组间对照检验检出的差异指标数量',38,True)
a=area(95,60,1237,534,'none')
a.set_ylim(0,240)
for j in range(25,240,50):
    a.axhline(j,color='#f5f5f5',lw=.5,zorder=0)
for j in range(0,201,50):
    txt(85,533-j*1.97,str(j),16,align='right')
names=['第四层甲组','第五层甲组','辅助模块甲','信号组甲','信号组乙','联络模块','信号组丙','第六层乙组','调节模块甲','辅助模块乙','信号组丁','二三层甲','第六层甲组','五六层丙','前置组']
for i,vals in enumerate([[229,210,187,169,133,128,100,96,93,82,50,47,21,9,9],
                         [44,17,27,34,8,36,28,30,41,18,7,8,5,2,0]]):
    a.bar(np.arange(15)*75.2+126.5+26*i,vals,26,color=[steel,orange][i])
    a.add_patch(Rectangle((965,184-i*16.6),30,15,color=[steel,orange][i],lw=0))
    txt(1007,155+i*33,['显著指标（数据集甲）','复现指标（数据集乙）'][i],16,align='left')
for i,name in enumerate(names):
    fig.text((145+i*75.2)/W,1-562/H,name,rotation=45,ha='right',va='top',fontsize=15*p,color='#494949')
txt(40,306,'差异指标数量',21,rot=90)
txt(665,674,'模块类别',21)

# B 与 D 共用簇边界，按邻域中心给各个子簇赋色
txt(1620,30,'分组状态（数据集乙）',34,True)
txt(2247,30,'类别标注（数据集乙）',34,True)
maps=[]
for x in (1297,1948):
    maps.append(area(x,61,x+600,618))
    txt(x+300,635,'联合嵌入维度 1')
    txt(x-22,340,'联合嵌入维度 2',rot=90)
legend(1836,100,18)
# 每行依次为点数、轮廓顶点、子簇中心、相关梯度
groups=[
(2500, '1467,126 1476,119 1499,122 1519,116 1574,120 1596,112 1624,86 1639,89 1646,104 1638,128 1602,123 1586,121 1560,133 1557,152 1523,148 1499,164 1478,168 1466,157',[(1492,140,6),(1538,145,19),(1550,118,8),(1625,102,9)],(.45,-1)),
(2950,'1736,128 1774,121 1798,140 1800,167 1793,181 1757,193 1734,181 1728,164',[(1763,153,20)],(-.55,-1)),
(620,'1625,206 1654,203 1660,218 1653,233 1637,239 1619,226 1619,215',[(1630,221,8),(1655,214,11)],(-1,0)),
(75,'1747,220 1756,208 1763,207 1753,225',[(1753,216,10)],(-1,-1)),
(2250,'1446,270 1460,258 1468,240 1485,231 1507,257 1528,270 1577,270 1590,281 1587,298 1570,307 1554,301 1530,284 1516,281 1450,288',[(1452,275,22),(1480,257,7),(1563,288,19)],(-.35,-1)),
(2200,'1791,234 1810,237 1838,249 1857,249 1871,263 1865,286 1843,306 1825,313 1810,297 1793,293 1777,305 1766,292 1790,282 1808,277 1791,265',[(1805,250,20),(1840,287,12)],(.6,-1)),
(5100,'1750,283 1758,275 1789,289 1764,319 1766,379 1776,408 1791,446 1771,462 1751,464 1733,453 1718,426 1677,426 1673,415 1688,389 1717,396 1725,331 1748,304',[(1748,399,13),(1698,409,11),(1762,290,12)],(1,.03)),
(240,'1326,342 1336,341 1354,354 1337,363 1326,356',[(1334,352,14)],(1,0)),
(850,'1434,415 1444,402 1473,405 1479,417 1473,431 1461,438 1441,433',[(1455,418,15)],(-1,-.4)),
(260,'1564,396 1567,383 1584,382 1598,397 1576,400',[(1575,391,21)],(.9,0)),
(410,'1559,475 1567,460 1584,461 1589,480 1579,487 1577,506 1571,489',[(1574,476,16)],(.3,1)),
(590,'1460,540 1471,530 1488,530 1497,540 1490,569 1472,565 1460,552',[(1477,548,17)],(1,.1)),
(320,'1650,562 1668,541 1675,574 1656,573',[(1665,560,18)],(1,-.4)),
(68,'1568,557 1579,560 1584,579 1591,593 1581,585 1576,565',[(1577,559,22),(1585,586,23)],(1,1))]
def pairs(s):
    return np.array([tuple(map(int,v.split(','))) for v in s.split()])
cloud=[]
for n,outline,centers,grad in groups:
    poly=pairs(outline)
    pts=rng.uniform(poly.min(0),poly.max(0),(n*8,2))
    pts=pts[matplotlib.path.Path(poly).contains_points(pts)][:n]
    pts+=rng.normal(0,1.45,pts.shape)
    ctr=np.array(centers)
    idx=np.argmin(((pts[:,None,:]+rng.normal(0,4,(n,1,2))-ctr[:,:2])**2).sum(2),axis=1)
    local=pts-ctr[idx,:2]
    score=np.tanh(local@grad/10+rng.normal(0,.3,n))
    cloud.append(np.column_stack((pts,ctr[idx,2],score)))
X,Y,K,Z=np.vstack(cloud).T
order=rng.permutation(len(X))
dots(maps[0],X[order],Y[order],np.where(rng.random(len(X))<.47+.24*Z[order],red,blue),2.9)
dots(maps[1],X+651,Y,[base[int(i)] for i in K],2.9)
for x,y,t in [(2296,85,'信号组丙 1'),(2168,114,'信号甲 2'),(2124,154,'信号甲'),(2215,157,'信号甲 3'),(2255,129,'信号丙'),(2410,168,'五层甲'),(2319,202,'六层乙'),(2272,235,'六层丙'),(2389,231,'五层乙'),(2479,290,'四层甲'),(2144,248,'信号乙'),(2092,293,'联络模块'),(2235,274,'信号丁'),(2193,308,'信号丁 2'),(1973,364,'前置组'),(2244,378,'五六层丙'),(2420,409,'二三层甲'),(2326,426,'六层甲'),(2092,434,'辅助模块乙'),(2210,484,'调节模块甲'),(2113,534,'辅助模块甲'),(2214,549,'界面模块'),(2329,551,'六层甲 2'),(2221,599,'边缘模块')]:
    txt(x,y,t,17)

# C 轨迹与重点样本
txt(674,752,'样本层面的嵌入结果（数据集乙）',37,True)
a=area(187,790,1208,1604,lw=2.6)
txt(697,1630,'扩散维度 1',30)
txt(153,1198,'扩散维度 2',30,rot=90)
legend(1111,848,24)
for c,s in [(red,'233,1417 237,1405 251,1378 257,1364 260,1340 266,1338 272,1306 279,1312 279,1326 289,1330 323,1251 342,1151 347,1252 349,1123 356,1128 366,1114 368,1205 368,1349 378,1083 408,1148 418,1293 425,972 439,892 440,1157 460,1040 471,845 497,841 501,828 506,877 518,848 546,837 546,1073 553,981 558,833 608,1164 612,919 721,1104 723,1070 743,1207 774,1104 797,1071 835,1083 835,1109 848,1071 876,1107 889,1131 902,1096 912,1147 916,1141 918,1236 927,1208 954,1179 973,1168 1001,1296 1012,1201 1040,1237 1050,1245 1054,1228 1067,1246 1071,1252 1082,1293 1083,1257 1095,1272 1104,1275 1096,1318 1099,1300 1106,1294 1111,1316 1112,1327 1154,1335 1159,1325 1161,1340'),
            (blue,'244,1563 259,1433 258,1566 266,1552 309,1493 319,1264 331,1175 391,1204 392,1387 405,1140 433,1116 459,1009 533,1053 942,1234')]:
    u,v=pairs(s).T
    a.scatter(u,v,s=(21*p)**2,facecolor=matplotlib.colors.to_rgba(c,.65),edgecolor=c,lw=.56)
u,v=pairs('243,1565 281,1411 328,1268 389,1132 465,1008 509,971 550,954 604,973 710,1021 772,1051 953,1182 1162,1340').T
xx=np.linspace(243,1162,350)
a.plot(xx,PchipInterpolator(u,v)(xx),color='k',lw=.9,ls=(0,(4,4)))
for i,x,y,u,v,tx,ty in [(12,242,1408,321,1422,400,1418),(34,267,1437,361,1485,442,1480),(24,940,1242,904,1286,850,1306),(82,1146,1342,1109,1386,1085,1404)]:
    a.plot([x,u],[y,v],lw=2.3,color='k',solid_capstyle='round')
    txt(tx,ty,f'样本_{i}',28,True)

# D 相关背景与各样本点云
for j,(num,state,rank) in enumerate([(34,'基准',5),(12,'偏移',7),(24,'基准',68),(82,'偏移',87)]):
    left=57+j*606
    a=area(left,1738,left+548,2230,'full',1.5)
    txt(left+274,1708,f'数据集乙  样本_{num}  {state}（排名 {rank}）',26,True)
    txt(left+274,2250,'嵌入维度 1',22)
    txt(left-25,1984,'嵌入维度 2',22,rot=90)
    u=left+(X-1297)*.914
    v=1738+(Y-60)*.883
    ids=order[::6]
    a.scatter(u[ids],v[ids],c=Z[ids],s=(18*p)**2,cmap=cmap,vmin=-1.2,vmax=1.2,lw=0,alpha=.66)
    mask=rng.random(len(X))<np.clip([.43,.28,.5,.19][j]+(j-1.4)*.2*Z,.018,.93)
    dots(a,u[mask],v[mask],'#070707',3,alpha=.58)
txt(2514,1845,'与偏移轨迹\n的相关性',23,True)
a=area(2457,1891,2494,2074,'none')
a.pcolormesh([2457,2494],np.linspace(1891,2074,161),np.linspace(1,-1,160)[:,None],cmap=cmap,shading='flat')
for i,v in enumerate(['+1','0','-1']):
    txt(2502,1892+92*i,v,22,align='left')

# 各图的五数概括以图面纵坐标记录，依次为上须、上四分位、中位、下四分位、下须。
states=['基准','偏移']
bins=[f'分段 {i}' for i in range(1,6)]
levels=['参照','无','低','中','高']
def boxes(rect,centers,width,summary,ticks,labels,xlab,ylab,colors=None,large=False):
    l,t,r,b=rect
    a=area(*rect,'full',1.15)
    size=22 if large else 18
    for (y,num) in ticks:
        a.axhline(y,c='#eeeeee',lw=.78,zorder=0)
        a.plot([l-6,l],[y,y],color=ink,lw=.7,clip_on=False)
        txt(l-13,y,num,size,align='right')
    for y in np.arange(ticks[0][0]-(ticks[1][0]-ticks[0][0])/2,b,ticks[1][0]-ticks[0][0]):
        a.axhline(y,c='#f7f7f7',lw=.55,zorder=0)
    for j,(x,(v,q,m,h,w)) in enumerate(zip(centers,summary)):
        a.axvline(x,c='#eeeeee',lw=.78,zorder=0)
        a.plot([x,x],[b,b+6],color=ink,lw=.7,clip_on=False)
        txt(x,b+20,labels[j],size)
        c=ink if colors is None else colors[j]
        a.plot([x,x],[v,w],color=c,lw=.96 if large else .79,zorder=1)
        a.add_patch(Rectangle((x-width/2,q),width,h-q,facecolor='white',ec=c,lw=.96 if large else .79,zorder=2))
        a.plot([x-width/2,x+width/2],[m,m],color=c,lw=2.2 if large else 1.68,zorder=3,solid_capstyle='butt')
    txt((l+r)/2,b+(52 if large else 42),xlab,28 if large else 22)
    if ylab:
        txt(l-(87 if large else 60 if l<500 else 39),(t+b)/2,ylab,27 if large else 21,rot=90)
    return a

def points(a,x,ys,c,spread=55,d=12,shape='o'):
    dots(a,rng.uniform(x-spread,x+spread,len(ys)),ys,c,d,marker=shape)

txt(1880,752,'推断轨迹与连续进度评分（数据集乙）',36,True)
a=boxes((1440,791,2355,1564),[1544,1721,1897,2074,2250],132,
        [(896,1205,1311,1501,1529),(879,1014,1136,1324,1400),(839,914,1006,1196,1390),
         (846,935,974,1123,1349),(825,841,879,925,1013)],
        [(961,'0.75'),(1150,'0.50'),(1340,'0.25'),(1529,'0.00')],bins,'推断轨迹','连续进度评分（综合指标）',large=True)
for c,s in [(blue,'1514,1528 1519,1529 1525,1529 1532,1259 1542,1528 1546,1529 1706,1374 1710,1400 1719,1330 1743,1304 1752,1348 1862,1372 1877,1298 2047,1300'),
            (red,'1512,1193 1525,1248 1525,1355 1529,1014 1546,1415 1556,896 1556,1337 1557,909 1558,1283 1562,957 1569,1240 1689,979 1693,1134 1698,1054 1699,1392 1700,1033 1706,932 1707,1082 1712,1008 1715,1136 1731,1243 1732,886 1743,879 1750,1247 1865,841 1874,839 1877,1064 1884,960 1884,1061 1889,1005 1890,1390 1896,976 1902,939 1904,884 1914,893 1914,1196 1920,914 1921,1274 1932,1160 2039,948 2045,1092 2055,1349 2058,870 2059,967 2059,1132 2065,957 2065,994 2079,1136 2080,964 2083,1301 2087,846 2088,862 2091,980 2102,854 2104,930 2108,1040 2221,929 2231,961 2233,1013 2234,952 2237,911 2239,825 2241,850 2245,829 2246,869 2256,888 2261,828 2265,976 2266,888 2277,865 2278,838 2282,906')]:
    dots(a,*pairs(s).T,c,14.5)
txt(2318,1476,'皮尔逊相关系数 = 0.67',27,align='right')
txt(2332,1518,'显著性概率 = 5.07e-13',27,align='right')
legend(2441,1127,24,True)

txt(445,2396,'推断轨迹与分组状态\n（数据集乙）',32,True)
a=boxes((140,2440,749,3039),[306,583],208,[(2540,2799,2854,2970,3012),(2466,2521,2625,2806,2944)],
        [(2499,'0.6'),(2670,'0.4'),(2841,'0.2'),(3012,'0.0')],states,'分组状态','推断轨迹值')
points(a,306,[2950,3004,2870,2923,2976,3010,2808,2746,2540,2838,3011,2758,2829,2796],blue)
points(a,583,[2507,2523,2804,2864,2499,2759,2613,2469,2818,2637,2908,2597,2944,2894,2906,2513,2524,2624,2811,2604,2559,2766,2478,2491,2878,2541,2710,2840,2543,2491,2502,2558,2624,2919,2892,2513,2785,2712,2495,2799,2712,2484,2701,2509,2471,2481,2615,2863,2552,2519,2708,2735,2901,2925,2938,2466,2578,2518,2814,2711,2902,2597,2906,2615,2466,2577,2705,2583,2708,2806],red)

txt(445,3166,'推断轨迹与强度等级\n（数据集乙）',32,True)
cols=[blue,ice,pink,orange,red]
a=boxes((140,3209,756,3809),[211,330,448,567,686],89,
        [(3746,3746,3775,3781,3781),(3310,3484,3572,3636,3720),(3381,3479,3619,3674,3713),
         (3235,3323,3424,3571,3696),(3235,3267,3292,3457,3709)],
        [(3269,'0.6'),(3440,'0.4'),(3611,'0.2'),(3782,'0.0')],levels,'强度等级','推断轨迹值',cols)
for j,(circles,tris) in enumerate([([3693,3746,3775,3781,3781],[]),
  ([3310,3517,3529,3566,3579,3599,3609,3639,3720],[3366,3366,3478,3484,3634,3670,3676]),
  ([],[3381,3405,3470,3479,3583,3587,3647,3661,3670,3676,3677,3713]),
  ([],[3235,3240,3281,3284,3291,3310,3318,3326,3328,3346,3356,3372,3473,3478,3480,3481,3534,3554,3574,3576,3610,3632,3663,3688,3694]),
  ([],[3235,3238,3249,3254,3260,3263,3266,3268,3270,3275,3281,3286,3292,3309,3342,3370,3384,3384,3393,3393,3445,3448,3472,3497,3537,3541,3548,3708])]):
    points(a,211+j*118.7,circles,cols[j],24,10)
    points(a,211+j*118.7,tris,cols[j],24,14,'^')
txt(791,3339,'分组状态',22,align='left')
g=area(784,3359,829,3715,'none')
for j,s in enumerate(states):
    dots(g,[809],[3379+35*j],'black',11+3*j,marker=['o','^'][j])
    txt(838,3379+35*j,s,18,align='left')
txt(791,3488,'强度等级',22,align='left')
for j,c in enumerate(cols):
    y=3529+36*j
    g.plot([809,809],[y-14,y+14],lw=.75,color=c)
    g.add_patch(Rectangle((795,y-9),27,18,ec=c,fc='white',lw=.8,zorder=3))
    g.plot([795,822],[y,y],lw=1,color=c,zorder=4)
    dots(g,[809],[y],c,11)
    txt(838,y,levels[j],18,align='left')

# H、I 按状态和轨迹分段展示同组数据
for row,(module,t,summary,bdata,rdata) in enumerate([
('信号组丁',2436,[(2462,2515,2559,2614,2703),(2514,2600,2650,2691,2768),
 (2462,2521,2552,2572,2602),(2539,2592,2623,2647,2705),(2567,2622,2649,2683,2762),
 (2532,2636,2672,2734,2757),(2547,2660,2681,2708,2768)],
 [[2498,2462,2462,2546,2506,2541],[2557,2587,2622,2703,2561],[2683,2648],[2577],[]],
 [[2514,2597,2677,2573,2538,2602,2546,2568,2556,2567,2571],
  [2577,2620,2623,2631,2635,2663,2650,2705,2609,2761,2605,2539,2633,2630],
  [2567,2762,2604,2672,2642,2662,2594,2625,2648,2731,2704,2621,2690,2618,2662],
  [2669,2757,2658,2753,2574,2740,2738,2664,2532,2673,2629,2723,2633,2717,2636,2747],
  [2766,2667,2690,2708,2607,2657,2668,2675,2685,2593,2704,3016,2737,2673,2688,2768,2547]]),
('调节模块甲',3203,[(3332,3354,3358,3424,3478),(3230,3316,3342,3365,3437),
 (3293,3358,3372,3425,3478),(3279,3340,3355,3373,3413),(3313,3339,3353,3366,3406),
 (3249,3307,3320,3353,3376),(3230,3271,3323,3348,3406)],
 [[3430,3368,3478,3405,3784,3750],[3358,3355,3357,3354,3356],[3353,3332],[3347],[]],
 [[3356,3391,3375,3361,3362,3410,3339,3436,3338,3293,3347,3367],
  [3391,3377,3410,3380,3340,3413,3350,3314,3279,3337,3340,3341],
  [3395,3339,3313,3371,3352,3341,3365,3347,3328,3334,3363,3370,3406,3344,3362],
  [3373,3306,3316,3354,3376,3285,3337,3316,3306,3321,3348,3249,3317,3293,3277,3361],
  [3406,3297,3269,3229,3245,3342,3348,3353,3298,3324,3274,3357,3233,3355,3323,3324,3354,3349]])]):
    ticks=([(2479+i*137.4,str(7-i)) for i in range(5)] if not row else
           [(3315+i*156.4,str(6-2*i)) for i in range(4)])
    for j,x in enumerate((1057,1756)):
        centers=[1236,1534] if not j else [1831,1957,2083,2209,2335]
        txt(x+325,t-57,module+'\n'+['（按分组状态）','（按推断轨迹）'][j],32,True)
        a=boxes((x,t,x+655,t+608),centers,[224,95][j],summary[:2] if not j else summary[2:],ticks,
                [states,bins][j],['分组状态','推断轨迹'][j],['模块占比（对数归一化）',''][j])
        if j:
            for cx,bs,rs in zip(centers,bdata,rdata):
                points(a,cx,bs,blue,25)
                points(a,cx,rs,red,25)
        else:
            points(a,1236,sum(bdata,[]),blue,59)
            points(a,1534,sum(rdata,[]),red,59)
        slope,prob=[('-0.32','0.8'),('-1.66','1.1e-05'),('0.66','1'),('2.12','0.00013')][row*2+j]
        txt(x+(152 if not row else 505),t+546,'拟合斜率 = '+slope,22)
        txt(x+(152 if not row else 505),t+586,'校正概率 = '+prob,22)
    legend(2480,t+261,19,True)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.04,facecolor='#FFFFFF')
plt.close(fig)

