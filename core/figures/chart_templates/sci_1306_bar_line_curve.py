# -*- coding: utf-8 -*-
"""示例轨道、分组统计与数据处理示意。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Ellipse, FancyBboxPatch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors=['#fbba7d','#eed1ac','#38479c','#df5449','#0073ae','#e77e80','#d1d2d4','#a3cee2','#c2deb8','#d4c0db','#395985','#5c9ccc','#a4cfe6','#d9edf9','#54af48','#fa9abb','#ca5758','#0876bf']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
if os.getenv("NMA_FIG_CMAP"):
    cm=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    colors[10:14]=cm(np.linspace(.08,.88,4))
orange,sand,blue,red,deep,rose=colors[:6]
green,pink,curve,accent=colors[14:]
ink='#212021'
rng=np.random.default_rng(8845)
fig=plt.figure(figsize=(3333/240,1928/240))
ax=fig.add_axes([0,0,1,1],xlim=(0,3333),ylim=(1928,0))
ax.axis('off')
def t(x,y,s,n=46,c='black',ha='center',b=False,r=0):
    ax.text(x,y,s,fontsize=n*.3,color=c,ha=ha,va='center',weight='bold' if b else 'normal',rotation=r,zorder=10)
def l(x,y,c=ink,w=3,ls='-',**kw):
    ax.plot(x,y,color=c,lw=w*.3,ls=ls,solid_capstyle='butt',**kw)
def box(x,y,w,h,c,e='none',lw=3,**kw):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=e,lw=.3*lw,**kw))
def poly(p,c,e=ink,w=4):
    ax.add_patch(Polygon(p,facecolor=c,edgecolor=e,lw=.3*w,joinstyle='round',zorder=4))
def arrow(x,y,u,v,c=rose,w=11,h=44):
    ax.arrow(x,y,u-x,v-y,width=w,head_width=h,head_length=h,length_includes_head=True,color=c,lw=0,zorder=5)
for x,y,a in [(25,32,'A'),(1246,32,'B'),(25,826,'C'),(1198,625,'D'),(2007,32,'E'),(1244,1188,'F')]:
    t(x,y,a,59,b=True)
# A
l([128,1080],[69]*2,w=4)
t(620,37,'索引区 04',41)
for i,x in enumerate([207,487,766,1046]):
    l([x,x],[54,69],w=4)
    t(x,98,f'{1200+i*400:,}.0',43)
box(270,134,316,557,'#f9f9f5','#ededed',4)
box(586,134,352,557,'#f9f6fb','#dddde0',4,ls=(0,(11,10)))
poly([(270,691),(938,691),(938,750),(1034,862),(270,750)],'#e5f3f9','none')
box(270,691,668,59,'none','#d0d0d0',4,ls=(0,(12,12)))
for i,(y,vals,col) in enumerate([(282,[7,7,9,18,33,80,97,108,94,64,53,38,31,28,26,17,12,11,19,21,24,24,23,25,20,19,14,11,9,6,4],orange),(454,[52,63,64,58,35,26,41,67,106,107,102,90,59,56,69,77,79,54,50,68,75,83,81,78,65,50],sand)]):
    x=np.linspace(130,1078,69-i*13)
    ax.fill_between(x,y,y-np.interp(x,np.linspace(130,1078,len(vals)),vals),color=col,step='post',lw=0)
for i,(y,up,dn) in enumerate([(170,210,0),(341,159,0),(512,59,-19)]):
    l([115,122,122,115],[y,y,y+112,y+112])
    t(110,y-8,str(up),42,ha='right')
    t(110,y+94 if i<2 else y+106,str(dn),42,ha='right')
    t(138,y+4,['强度','通道占比','信号偏差'][i],46,['#ff8000','#efa952',blue][i],'left')
x=np.arange(128,1080)
a=rng.choice([0.,-3.,2.,-7.],len(x),p=[.94,.03,.02,.01])
for u in [240,268,343,728,897]:
    a+=rng.normal(-4,6,len(x))*np.exp(-((x-u)/13)**2)
for u,v in [(263,-85),(346,-54),(433,26),(546,36),(847,55),(859,44),(1030,-15)]:
    a[u-128]=v
l(x,569-a,blue,4,alpha=.87)
t(435,651,'区段 1',49);t(765,651,'区段 2',49);t(600,719,'联合区间',49)
# C
t(100,825,'多通道信号',52,ha='left')
for u,c,s in [(393,red,'始'),(1031,'#22abe0','终')]:
    box(u-4,921,8,950,c,alpha=.14)
    t(u,891,s,49,c,b=True)
for u,v in [(637,421),(790,1004)]:
    arrow(u,892,v,892,'#858688',3,23)
t(714,890,'跨度',45,'#727374')
x=np.arange(106,1109)
for i,y in enumerate([967,1171,1375,1579]):
    l([90,98,98,90],[y-34,y-34,y+135,y+135])
    l([90,98],[y,y],w=4)
    t(87,y-28,'6',42,ha='right'); t(87,y+112,'-24',42,ha='right')
    t(113,y-39,['基准组','方案甲','方案乙','方案丙'][i],45,ha='left',b=True)
    a=rng.choice([0,6,-2],len(x),p=[.90,.06,.04] if i in (0,3) else [.985,.006,.009])
    if i in (0,3):
        ix=(x<278)|((x>316)&(x<390))
        a[ix]-=rng.gamma(1.5,5,ix.sum()).astype(int)
        a+=(rng.normal(0,17,len(x))*np.exp(-((x-391)/18)**2)).astype(int)
        a[287]=-121;a[281]=-74
        if i==3: a=np.where(a>0,a,np.round(a*.22))
        else: a[924:933]=rng.integers(0,19,9)
    l([106,1109],[y,y],w=3)
    l(x,y-a,ink,2.7)
t(640,1717,'信号覆盖率',43,'#929397')
l([90,98,98,90],[1749,1749,1783,1783])
t(87,1741,'1.1',40,ha='right');t(87,1781,'-0.1',40,ha='right')
a=rng.choice([0,29,12],len(x),p=[.83,.14,.03])
for k in [175,560,663,775]: a[k:k+30]=rng.choice([0,29],30,p=[.18,.82])
l(x,1751+a,'#a6a9ab',3)
l([114,394],[1838]*2)
for u in range(120,396,17): l([u+2,u,u+2],[1828,1838,1848])
for u in [116,142,150,185,198,207,259,353,391]: l([u,u],[1821,1855],w=2)
t(415,1836,'索引',47,ha='left')
l([390,390],[1867,1912],w=5);arrow(390,1912,293,1912,ink,5,30)
l([829,965],[1861]*2,w=4)
for u in [829,965]: l([u,u],[1847,1875],w=4)
t(897,1833,'20 格',42)
# B, D, F
def bars(x0,y0,step,low,high,centers,values,points,title,sub,ty):
    t(1590,ty,title,47);t(1590,ty+60,sub,44)
    l([x0,x0],[y0-step*(high-low)-14,y0])
    for k in range(low,high+1):
        y=y0-step*(k-low)
        l([x0-17,x0],[y,y],w=3.5)
        t(x0-24,y-5,'$10^{'+str(k)+'}$',50,'#505050','right')
    if low!=-1: l([x0,x0+418],[y0]*2)
    for i,(u,v,pts) in enumerate(zip(centers,values,points)):
        y=y0-step*(np.log10(v)-low)
        if low!=-1:
            box(u-35,y,70,y0-y,colors[6+i],'#383838',2.6)
            l([u,u],[y0,y0+17],w=4)
            t(u-3,y0+51,['基准','甲组','乙组','丙组'][i],39,r=20)
        else: box(u-36,y,73,y0-y,colors[10+i])
        for j,d in enumerate(pts):
            c='#ff005f' if low==-3 and ((i==1 and d>30) or (i==2 and d>9) or (j==1 and i!=2)) else ink
            ax.add_patch(Ellipse((u+rng.uniform(-12,12),y+d),17,17,fc='none',ec=c,lw=.83,zorder=6))
bars(1401,477,66.2,-3,2,[1461,1561,1660,1760],[100,.016,.015,4.8],[[1,-1,2,0],[4,0,-9,-19,-13,5,44,44],[-11,-4,0,13,18],[-31,-32,-3,2,3,5,9,10,12,13,14,16,20,23,38,41,42]],'目标信号的相对强度','（统计方法一）',30)
bars(1385,1029,72.3,-2,2,[1445,1544,1644,1744],[100,.065,.098,8.2],[[5,-5],[5,-4],[-7,10],[9,-7]],'目标区间内的相对计数','（统计方法二）',626)
bars(1429,1682,64,-1,4,[1504,1609,1713,1818],[1,1.05,129,2975],[[0,0],[-1,1],[2,-3],[6,-5]],'目标信号的相对强度','（统计方法一）',1186)
for x2,y,s in [(1612,1583,'1.05×'),(1713,1447,'129×'),(1821,1347,'2975×')]:
    l([1504,x2],[y,y],accent,5);t((1504+x2)/2,y-31,s,41,accent)
t(1233,1758,'输入',44);l([1316,1316],[1714,1810])
for i,y in enumerate([1728,1793,1859]):
    t(1450,y,['特征甲','特征乙','筛选条件'][i],41,ha='right')
    for j,u in enumerate([1504,1609,1713,1818]):t(u,y,'+' if j>i else '-',48,b=True)
t(1358,1903,'是否启用',37)
# E: 数据块与统计分布
def module(u,y,w,c,s):
    poly([(u,y-30),(u+w-30,y-30),(u+w,y),(u+w-30,y+30),(u,y+30)],c)
    t(u+w/2-9,y,s,39,ink)
def tag(u,y,c):
    poly([(u,y-28),(u+39,y),(u,y+28)],c)
def key(u,y):
    cm=plt.get_cmap(os.getenv('NMA_FIG_CMAP') or 'turbo_r')
    for j in range(34):box(u+j*2,y-30,2.4,60,cm(j/34))
    box(u,y-30,68,60,'none',ink,4)
    t(u+34,y,'码',42,'white')
def row(y,end,k):
    l([2013,2307],[y,y],w=4);l([2333,end],[y,y],w=4)
    for u in [2296,2316]:l([u,u+28],[y+25,y-26],w=4)
    poly([(2061,y),(2110,y-54),(2110,y-27),(2260,y-27),(2260,y+27),(2110,y+27),(2110,y+54)],red)
    t(2186,y,'输入',46,'white')
    box(3239,y-36,94,70,'#f9a4a7')
    t(3285,y-3,k,48)
t(2670,57,'原始数据集',52)
row(139,3225,'03');row(474,3204,'01');row(1136,3225,'01')
box(2547,106,179,60,colors[7],ink,4,zorder=3)
for y in [107,165]:l([2547,2726],[y,272-y],'#63676b',5,zorder=4)
t(2636,135,'旧索引',43)
arrow(2623,207,2623,347)
t(2674,235,'建立数据索引',52,red,'left');t(2674,300,'并划分特征区间',52,red,'left')
tag(2355,474,green);tag(3128,474,green)
t(2370,414,'节点 1',40);t(3142,414,'节点 2',40)
l([2476,2476],[474,387],w=13);arrow(2475,387,2594,387,ink,12,30)
t(2470,502,'入口',41)
for u in [2687,2901]:
    ax.add_patch(FancyBboxPatch((u,443),23,63,'round,pad=0,rounding_size=11',fc='#969696',ec=ink,lw=1.3,zorder=4))
module(2549,474,135,'#7ac9f1','缓存');module(2714,474,184,'#f9e8ae','字段甲');module(2926,474,176,pink,'字段乙')
t(2698,416,'01',41);t(2912,416,'02',41)
t(2830,574,'特征数据结构',55)
for u,v in [(2351,2692),(2393,2640),(3129,3109),(3161,3078)]:l([u,v],[528,687],ink,2.7,(0,(6,6)))
t(2048,721,'合并数据',51,red,'left');t(2262,793,'分区编号与字段映射',44);t(2262,853,'（索引表）',44)
t(2521,817,'+',71)
ax.add_patch(FancyBboxPatch((2573,734),601,129,'round,pad=0,rounding_size=20',fc='none',ec=ink,lw=1.25))
for u,y in [(2715,734),(2575,1136)]:
    tag(u-62,y,'#ff7846');tag(u+356,y,'#ffaf94')
    box(u,y-30,242,60,deep,ink,4,zorder=3);t(u+121,y,'数据块',46,'white')
    key(u+261,y)
t(2667,793,'编号 1',42);t(3089,793,'编号 2',42);t(2886,899,'带编号的数据块集合',46)
arrow(2623,962,2623,1069);t(2665,999,'按字段筛选记录',51,red,'left')
for u in [2514,2944]:poly([(u,1110),(u+22,1136),(u,1162)],green)
t(2524,1199,'分区 1',42);t(2946,1199,'分区 2',42)
arrow(2696,1258,2416,1421)
t(1990,1311,'分区信号统计',52,red,'left')
for u,y,n in [(2264,1460,1),(2136,1573,3),(2312,1623,2)]:
    ax.add_patch(Ellipse((u,y),220,185,angle=15,fc='#ffecd9',ec='#d4aa79',lw=1.6,ls=(0,(8,8)),zorder=4))
    for d in np.linspace(-20*(n-1),20*(n-1),n):
        l([u-68,u+54],[y+d-6,y+d+24],ink,7,zorder=5)
        for a in [u-60,u]:
            l([a,a+28,a+45],[y+d-19+(a-u+60)/4,y+d-12+(a-u+60)/4,y+d-18+(a-u+60)/4],'#ff302d',3,zorder=5)
            for j in range(5):
                h=y+d-18+(a-u+60)/4+j*1.4
                l([a+j*6,a+j*6-2],[h,h+8],'#ff302d',1.6,zorder=5)
            for size,alpha in [(30,.19),(19,.29),(10,1)]:
                ax.add_patch(Ellipse((a+45,y+d-18+(a-u+60)/4),size,size,fc='red',alpha=alpha,zorder=6))
arrow(2416,1517,2680,1517);t(2536,1476,'汇总',51,red)
l([2754,2754,3307],[1354,1605,1605],w=4)
for y in range(1384,1591,51):l([2742,2754],[y,y])
for u in range(2772,3290,51):l([u,u],[1597,1605])
x=np.arange(2775,3302)
l(x,1586-128*np.exp(-((x-3029)/114)**2)-9*np.tanh((54-np.abs(x-3029))/8)-9,curve,11)
for u in np.linspace(2873,3182,7):l([u,u],[1373,1605],'#727272',5,(0,(4,4)))
t(2710,1479,'频数',47,r=90);t(3035,1646,'目标信号强度',51)
for u in [2825,2900,2952,3004,3055,3107,3158,3230]:arrow(u,1696,u,1752,rose,11,23)
t(2547,1790,'统计各区间的记录数',50,red,'left');t(2547,1857,'计算分组得分',50,red,'left')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

