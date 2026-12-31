# -*- coding: utf-8 -*-
"""多工况时序、配对变化与显著性分布。坐标依据参考图估读，背景点为模拟数据。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, PathPatch
from matplotlib.path import Path as Curve
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core/figures/plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
base=['#ef6268','#de9773','#7795ce','#84afa3','#006c40','#f2a014','#eac39e','#aaa8a9','#e8a1c4','#789280']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif os.getenv("NMA_FIG_CMAP"):
    base=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.07,.92,10))
red,orange,blue,teal,green,gold,peach,gray,pink,sage=base
ink='#231f20'
line='#747273'
W,H=3333,3039
fig=plt.figure(figsize=(W/240,H/240))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis('off')
def txt(x,y,s,size=38,c=ink,b=False,h='center',r=0):
    a.text(x,y,s,fontsize=size*.3,ha=h,va='center',color=c,weight='bold' if b else 'normal',rotation=r,linespacing=1.14,zorder=9)
def seg(x,y,u,v,c='k',w=6,style='-',alpha=1):
    a.plot([x,u],[y,v],color=c,lw=w*.3,ls=style,solid_capstyle='butt',alpha=alpha)
def box(x,y,w,h,c,edge='none',rad=0):
    kw=dict(facecolor=c,edgecolor=edge,lw=.5)
    a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={rad}',**kw) if rad else Rectangle((x,y),w,h,**kw))
def arrow(x,y,u,v,c,w=5,d=13):
    a.arrow(x,y,u-x,v-y,color=c,width=w,head_width=d,head_length=d*.85,length_includes_head=True,lw=0,zorder=4)
def dots(x,y,c,d=20,e=line,w=3.5,alpha=1):
    a.scatter(x,y,s=(d*.3)**2,c=c,edgecolors=e,linewidths=.3*w,alpha=alpha,zorder=5)
def track(x,y,c,d=20,w=4,e=line,l=line,alpha=1,ls='-'):
    a.plot(x,y,color=l,lw=w*.3,alpha=alpha,ls=ls)
    dots(x,y,c,d,e,w*.86,alpha)
def ticks(x,y,vals,loc,vert=False,c='#4e4e4e',fs=38,right=False,w=6,dy=39):
    for s,t in zip(vals,loc):
        if vert:
            k=1 if right else -1
            seg(x,t,x+14*k,t,c if right else 'k',w)
            txt(x+k*22,t,str(s),fs,c,h='left' if right else 'right')
        else:
            seg(t,y,t,y+14,'k',w)
            txt(t,y+dy,str(s).replace('-','−'),fs,c)
def dose(x,y,second,small=False):
    f=26 if small else 30
    txt(x,y,'输入量',f,ink,True,'left')
    if second:
        txt(x+f*3.5,y,'对照组',f,gray,True,'left')
        txt(x+f*9,y,'60 单位',f,orange,True,'left')
    else:
        txt(x+f*3.5,y,'35 单位',f,red,True,'left')
for ch,x,y in zip("ABCDEFGH",[0,1398,2755,0,1517,0,1135,2252],[34]*3+[1298]*2+[2268]*3):
    txt(x,y,ch,61,'#171717',True,'left')
t3=np.array([0,14,43,57,85,113,141,170,196,210,224,255,281,309,339,365,392,420])
t6=np.array([0,13,27,55,83,111,140,168,196,210,224,252,280,309,337,365,392,448,476,504,532,560,582])
levels=[[0,1.25,.85,1.52,1.4,.62,.82,.78,.93,1.25,.51,.47,.6,.64,.55,.64,.42,.34],
        [0]*9+[1.68,5.3,3.17,3.3,2.07,3.25,3.06,3.6,3.4,4.36,4.42,5.3,4.68,5.55]]
for row,t in enumerate([t3,t6]):
    dy=row*605
    top=74+dy
    bot=496+dy
    col=[red,orange][row]
    colors=[gray if (i<8 if row else i==9) else col for i in range(len(t))]
    for x in [215,1553,2852]:
        txt(x,42+dy,['实例 3','实例 6'][row],48,h='left')
    for j,(x,u,z,scale) in enumerate([(215,1187,324,.705),(1553,2672,1679,.811)]):
        seg(x,top,u,top)
        seg(x,top-2,x,bot+2)
        seg(x,bot,u,bot)
        seg(u,top-3,u,bot+3,'k' if j else blue)
        v=np.arange(-150,1201,150)
        ticks(x,bot,v,z+scale*v)
        txt((x+u)/2,bot+88,'时间（天）',41,'k')
        xx=z+t*scale
        for p,c in zip(xx,colors):
            arrow(p,top+3 if j else bot-3,p,top+42 if j else bot-42,c)
        end=z+scale*[512,1036][row]
        arrow(end,bot-99,end,bot,gold,5,17)
        txt(end+15,bot-125,'终点检测',26,ink,True)
        dose(x+14,top+60 if j else bot-50 if row else bot-66,row)
        if not j:
            yy=np.array([[100,110,81.5,69.5,93.5,90.5,89,97,92,91.5,83.5,73,75.5,87.5,95,81,77,69],
                         [100,110.5,107.5,97,99,86,90.5,96.5,92,102.5,54,51,38,35.5,33,28.5,21,23.5,22,21,20,19.5,21]][row])
            v=np.arange(0,126,25)
            ticks(x,bot,v,bot-4-v*3.28,True,line)
            v=np.arange(0,41,10)
            ticks(u,bot,v,bot-4-v*9.85,True,blue,right=True)
            txt(86,top+210,'指标甲相对基线（%）',40,col,r=90)
            txt(1284,top+210,'综合评分',40,blue,r=-90)
            seg(x,bot-332,u,bot-332,'#171717',5.7,(0,(1,3.1)))
            bx,by=[([243,305,324,360,369,389,408,428,448,472,482,504,522,541,563,581,600,620,646],[42,41,41,41,40,39,38,37,35,33,31,28,26,25,19,18,13,10,7]),
                   ([274,324,347,367,388,408,423,448,462,501,520,541,561,580,600,659,718,758,907],[40,40,40,39,39,39,39,39,38,34,33,33,31,29,31,25,24,22,16])][row]
            track(bx,bot-4-9.85*np.array(by),blue,11,4,blue,blue)
            track(xx,bot-4-yy*3.28,colors)
        else:
            v=np.arange(0,7,2)
            ticks(x,bot,v,bot-15-v*58.25,True)
            txt(1460,top+210,'指标乙（单位）',41,'k',r=90)
            track(xx,bot-15-58.25*np.array(levels[row]),colors)
    x=2955
    y=486+dy
    seg(x,y-394,x,y)
    seg(x,y,3290,y)
    ticks(x,y,[0,2,4,6],np.arange(2966,3285,106))
    ticks(x,y,[0,400,800,1200,1600],y-np.arange(5)*96.5,True)
    txt(2806,y-197,'指标甲水平',41,'k',r=90)
    txt(3123,y+95,'指标乙（单位）',40,'k')
    txt(3163,y-355,['$R^2=0.025$\n$p=0.53$','$R^2=0.51$\n$p=0.0029$'][row],34,'k',h='left')
    seg(2966,y-[100,131][row],[3047,3259][row],y-[110,22][row],line)
    sy=[[366,374,387,353,376,370,373,382,388,376,395,395,393,390,393,402,396,403],
        [341,429,401,414,423,441,441,448,452,450,452,453,455,454,452]][row]
    dots(2966+53*np.array(levels[row][8*row:]),np.array(sy)+dy,colors[8*row:])
# 采集、检测和移动平均示意
txt(172,1407,'纵向采集\n序列样本',39,b=True)
for i in range(8):
    x=113+(i-3)**2*1.65
    y=1481+26*i
    box(x,y,91,24,'#f1ddbd','#d9c9a9',6)
    box(x+4,y+21,39,7,'#c7e5ed','#bfd4da',3)
    box(x+46,y,10,27,'#c38a44','#955422',4)
seg(173,1600,273,1621,'#aaaeb0',2)
seg(258,1618,279,1623,'#747b7f',7)
for i in range(6):
    x,y=78+i*31,1686+i*18
    for off,c,dy in [(0,'#e9f1f4',0),(3,'#bce8f7',39)]:
        a.add_patch(Polygon([(x+off,y+dy),(x+37-off,y+dy),(x+36-off,y+64),(x+18,y+123-off),(x+off,y+64)],fc=c,ec='#93a9b3',lw=.43))
    box(x-10,y-5,54,7,'#d5dfe3','#94a0a6',3)
    box(x-2,y+3,41,7,'#c1cbd0','#93a0a4',3)
    for v in [41,56,72]:seg(x+28,y+v,x+35,y+v,'#96a6ac',1.4)
txt(184,1955,'6 个工况实例',38,b=True)
txt(184,2033,'共采集 79 份样本\n（6 个实例 × 采集次数）',32)
for j,y in enumerate([1368,1838]):
    arrow(337,[1558,1862][j],531,[1495,1926][j],'black',10,42)
    box(562,y,220,193,'#bbb','#999',25)
    box(564,y+27,216,161,'#fcfcfc','#838383',19)
    box(587,y+51,67,80,'#263147','#222',2)
    for k in range(6):
        box(592,y+56+k*11,55-k%3*9,5,'#46557c')
        box(593,y+57+k*11,7,3,'#6da5ce')
    box(571,y+144,91,36,'white','#c2c2c2',4)
    box(682,y+78,91,102,'white','#ccc',4)
    for k in (112,146):seg(682,y+k,773,y+k,'#ccc',1.5)
    seg(580,y+192,765,y+192,'#555',4)
    txt(671,[1315,2096][j],['124 项指标\n系统甲检测面板','250 项指标\n系统乙检测面板'][j],35,b=True)
arrow(671,1657,671,1574,line,7,28)
arrow(671,1743,671,1825,line,7,28)
txt(671,1697,'两个面板共有\n52 项指标',27)
pts=[(862,1371),(877,1371),(877,1387),(877,1641),(877,1705),(891,1705),(877,1705),(877,1774),(877,2023),(877,2040),(862,2040)]
a.add_patch(PathPatch(Curve(pts,[1,3,3,2,3,3,3,3,2,3,3]),fill=False,lw=2))
for j,y in enumerate([1552,2036]):
    box(1032,y-247,176,247,'#eaebec')
    seg(1032,y-247,1032,y+3,'k',7)
    seg(1032,y,1379,y,'k',7)
    txt(974,y-124,'指标\n水平',32,b=True,r=90)
    txt(1205,y+34,'天数',30,b=True)
    txt(1120,y-[170,91][j],'对照组',28,b=True)
    txt(1336,y-258,'工况甲',26,green,True)
    xx=[1062,1092,1130,1169,1208,1223,1266,1297,1331,1369]
    yy=y-np.array([[32,75,47,70,39,89,158,221,169,229],[32,39,47,39,39,89,206,221,206,210]][j])
    track(xx,yy,['#eaebec']*5+['white']*5,15,7,['#404040']*4+[green]*6,line,.28 if j else 1)
    if j:
        dots([1208,1369],[1997,1826],'white',15,green,6)
        seg(1231,1997,1369,1997,line,7)
        txt(1214,2019,'输入前',18,b=True)
        txt(1419,1807,'末次输入',19,b=True)
        txt(1370,1911,'变化量 = $\\log_2$倍数',19,b=True)
        for p,q in [(1894,1846),(1927,1985)]:arrow(1369,p,1369,q,'#404040',6,31)
seg(1201,1618,1201,1656,'k',5)
txt(1201,1689,'三点\n移动平均',23,b=True)
arrow(1201,1721,1201,1775,'k',5,20)
txt(1205,2132,'输入后指标水平的\n持续变化',25,b=True)
# 火山图，标注点与背景点分开维护
rng=np.random.default_rng(8983)
for j,z in enumerate([2033,2927]):
    x=z-363
    box(x,1276,727,83,'#e6e7e8')
    txt(z,1316,['系统甲检测面板（124 项指标）','系统乙检测面板（250 项指标）'][j],39,b=True)
    seg(x,1367,x,2041,'k',9)
    seg(x,2041,x+727,2041,'k',9)
    seg(z,1373,z,2037,'#999',7,(0,(1,2.8)))
    ticks(x,2041,['-3.0','-1.5','0.0','1.5','3.0'],z+np.arange(-2,3)*178,fs=39,w=9,dy=45)
    ticks(x,2041,[0,2,4],[2041,1711,1381],True,fs=40,w=9)
    for y in [1546,1876]:seg(x-16,y,x,y,'#333',9)
    txt(x-93,1707,'$-\\log_{10}(p)$',52,'k',r=90)
    txt(z,2137,'$\\log_2$变化倍数',45,'k')
    txt(x+22,1380,'变化 < 0，$p < 0.05$',24,gold,h='left')
    txt(x+714,1380,'变化 > 0，$p < 0.05$',24,teal,h='right')
    if j==0:
        pts=[(2286,1587,1,2324,1556),(2249,1698,2,2302,1671),(2065,1614,3,2102,1582),
             (2066,1735,4,1996,1671),(2088,1756,5,2113,1659),(2118,1769,6,2180,1697),
             (2139,1760,7,2204,1740),(2069,1782,8,2012,1764),(2182,1793,9,2248,1801),
             (2083,1832,10,2215,1861),(2063,1875,11,2194,1901)]
        extra=[(2118,1791),(2066,1824),(2068,1819),(2090,1820),(2105,1824)]
        far=[(1958,1890),(2019,1890),(2142,1937),(2127,1916),(2101,1918)]
    else:
        pts=[(2993,1459,12,3069,1430),(3246,1598,1,3232,1571),(3001,1691,13,3088,1617),
             (2983,1726,14,2920,1617),(3097,1734,15,3160,1697),(3118,1756,2,3180,1748),
             (3053,1765,16,3137,1656),(3026,1774,17,3043,1701),(2980,1793,18,2930,1730),
             (2956,1813,3,2895,1763),(2922,1816,19,2831,1800),(3006,1821,20,3124,1788),(2974,1847,10,3105,1889)]
        extra=[(2983,1789),(2989,1815),(2989,1825),(3000,1826),(3029,1821),(3042,1816),(3066,1808),(3112,1820),(3187,1801)]
        far=[(2702,1889),(2828,1925),(2819,1977),(2836,1949),(2823,2002),(2846,2003),(2862,1879),(3173,1857),(3167,1903),(3162,1942),(3087,1964)]
    n=[124,250][j]-len(pts)-len(extra)-len(far)
    v=rng.random(n)**1.22
    u=rng.normal(12+45*v,(7+18*v)*(1+j*.7))
    u[rng.random(n)<.12]*=-1
    dots(np.r_[z+u,[p[0] for p in far]],np.r_[2028-195*v,[p[1] for p in far]],'#d9d9d8',18,'none')
    dots(*zip(*extra),teal,18,'none')
    for px,py,i,lx,ly in pts:
        dots(px,py,gold if i==19 else '#d9d9d8' if i in [10,11] else teal,18,'none')
        if i in ([4,5,6,7,10,11] if not j else [3,10,13,14,15,16,17,18,19,20]):
            f=max(abs(px-lx)/49,abs(py-ly)/18)
            seg(px,py,lx+(px-lx)/f,ly+(py-ly)/f,ink,3.4)
        txt(lx,ly,f'指标{i:02}',27,b=True)
# 配对分析
for j,x in enumerate([146,731]):
    box(x,2267,321,63,'#e6e7e8')
    txt(x+161,2297,f'指标0{j+1}',41,b=True)
    seg(x,2338,x,2890,'k',9)
    seg(x,2890,x+321,2890,'k',9)
    ticks(x,2890,[[7,9,11,13],[6,9,12,15]][j],np.linspace(2879,2349,4),True,fs=46,w=9)
    txt(x-112,2612,'信号强度（标准化）',46,'k',r=90)
    for of,s in [(88,'输入前'),(234,'末次输入')]:
        seg(x+of,2890,x+of,2906,'k',9)
        txt(x+of,2954,s,33,'k')
    last,labels,offsets=[([2396,2440,2464,2473,2559,2778],
         [3.71,2.88,3.12,2.66,1.22,.16],[2381,2431,2473,2515,2575,2784]),
         ([2424,2515,2546,2554,2651,2686],
         [2.62,2.43,.95,3.86,0,-.47],[2421,2494,2537,2579,2648,2693])][j]
    for q,c,delta,y in zip(last,[[pink,red,pink,orange,red,sage],[orange,pink,red,pink,red,sage]][j],labels,offsets):
        track([x+88,x+234],[q+delta*(58.9 if j else 88.33),q],['white',c],28,4.6)
        txt(x+319,y,f'({delta:+.2f})',34,'#00aa4f' if delta>=0 else '#f31b26')
# 两种测量方法共用同一输入序列
for j,x in enumerate([1320,2428]):
    u=x+796
    y=2893
    z=x+134
    txt(x-78,2284,['实例 6（检测方法甲）','实例 6（检测方法乙）'][j],48,h='left')
    seg(x,2334,u,2334,'k',9)
    seg(x,2330,x,y,'k',9)
    seg(x-4,y,u,y,'k',9)
    seg(u,2330,u,y+4,peach,9)
    ticks(x,y,range(-150,751,150),z+np.arange(-150,751,150)*.865,fs=43,w=9)
    ticks(x,y,[[8,10,12,14],[0,6,12,18]][j],np.linspace(2857,[2427,2418][j],4),True,fs=44,w=9)
    ticks(u,y,[0,2,4,6],np.linspace(2857,[2427,2418][j],4),True,peach,42,True,9)
    txt(x-118,2613,['指标01 信号强度','指标01 水平（单位）'][j],47,'k',r=90)
    txt(u+78,2613,'指标乙（单位）',43,peach,r=-90)
    txt(x+398,3000,'时间（天）',47,'k')
    dose(x+40,2417,True,True)
    xx=z+.865*t6
    for i,p in enumerate(xx):
        arrow(p,2338,p,2390,gray if i<8 else orange,7,18)
    track(xx,2857-np.array(levels[1])*(73.3 if j else 71.5),peach,13,6,peach,peach,.45,(0,(4,4)))
    ys=[[2769,2764,2790,2778,2823,2783,2829,2760,2791,2813,2779,2762,2708,2640,2602,2667,2501,2524,2575,2560,2598,2545,2600],
        [2828,2810,2817,2848,2821,2832,2816,2794,2825,2826,2812,2841,2794,2744,2642,2703,2522,2468,2615,2624,2666,2621,2646]][j]
    track(xx,ys,[gray]*8+[orange]*15,26,5.7)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)

