# -*- coding: utf-8 -*-
"""d08767，按参考图估读箱体、观测位置和趋势节点，散点为示意数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch, Ellipse, Polygon
from matplotlib.transforms import Affine2D
from scipy.interpolate import PchipInterpolator, CubicSpline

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
colors = ['#acd9e6','#f6b3c1','#f4bfcb','#5b9d9f','#ef6990','#d94885','#6c4a91','#569fd2','#259d93','#f6a25a','#a0cdec','#ef694a','#9d87b7','#86b17b','#e96c4e']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(colors)))
blue,pink,rose,teal = colors[:4]
rng = np.random.default_rng(8767)
W,H = 2848,3524
fig = plt.figure(figsize=(W/150,H/150))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
k = 72/150
dark = '#343434'
def text(x,y,s,size=43,align='center',rotation=0,bold=False):
    ax.text(x,y,s,ha=align,va='center',rotation=rotation,fontsize=size*k,
            weight='bold' if bold else 'normal',linespacing=1.12,zorder=9)
def line(x,y,c=dark,w=4):
    ax.plot(x,y,lw=w*k,color=c,solid_capstyle='butt',zorder=2)
def rect(x,y,w,h,f='none',e='black',lw=3.5,r=0,a=0):
    p = FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}') if r else Rectangle((x,y),w,h)
    p.set(facecolor=f,edgecolor=e,linewidth=lw*k,zorder=2,transform=Affine2D().rotate_deg_around(x+w/2,y+h/2,a)+ax.transData)
    ax.add_patch(p)
def dots(x,y,c='black',size=18,m='o'):
    ax.scatter(np.broadcast_to(x,np.shape(y)),y,color=c,s=(size*k)**2,marker=m,linewidths=0 if m in ('o','^','s') else 2,zorder=4)
def trend(x,y,c,w=10,smooth=False):
    t = np.linspace(x[0],x[-1],200)
    line(t,(CubicSpline if smooth else PchipInterpolator)(x,y)(t),c,w)
def sides(x,y):
    text(x,y,'位置',43,'left')
    for i,(c,s) in enumerate([(blue,'上侧'),(pink,'下侧')]):
        u=x+145+i*288
        line([u,u+84],[y,y],c,11)
        text(u+110,y,s,44,'left')
for x,y,s in [(9,31,'A'),(5,624,'B'),(6,1698,'C'),(1290,1698,'D'),(4,2701,'E'),(1574,2701,'F')]:
    text(x,y,s,57,'left',bold=True)

# A 流程与读数示意
for x,s in zip([228,795,1360,1928],['样本预处理\n与定时采集','双侧传递测试','仪器信号分析','数据分析']):
    text(x,57 if x==228 else 30,s,46,'left')
for x in (701,1223,1838):
    ax.arrow(x,344,107,0,width=9,head_width=39,head_length=42,color='#222222',length_includes_head=True)
for x,y,a in [(229,120,-10),(250,151,-20),(230,173,0),(123,268,90),(145,251,90),(156,283,100)]:
    c='#9ab1de' if x>200 else '#b78cb5'
    rect(x,y,65 if x>200 else 47,20,c,'#8c79a6',2,10,a)
    if x>200:
        rect(x+32,y-3,30,18,'#917cb6','none',0,8,a)
line([153,160,151,153],[299,315,330,340],'#b78cb5',2)
text(337,171,'预处理 8–16 小时',42,'left')
rect(221,220,418,268,'#b4c6ca','#73888d',5,9)
rect(218,216,415,267,'#f4f6f7','#77a2af',5,8)
rect(231,228,390,242,'white','#cbdbe0',8,7)
for j in range(8):
    for i in range(12):
        rect(246+30.2*i,241+27.2*j,27,25,'#a3cddb','none',0,3)
text(986,181,'接触 4 小时',43,'left')
rect(868,227,305,270,'#d4e9e4','#92a19f',2,18)
rect(881,228,280,257,'#f6c4d5','#939ea1',2,9)
rect(882,229,278,71,'#f0f2fb','none',0)
for width,c in [(14,'#909d9d'),(10,'#d4e9e4')]:
    line([861,907,914,920,926,1116,1124,1130,1180],[225,225,235,429,440,440,430,225,225],c,width)
ax.add_patch(Polygon([(919,230),(1124,230),(1117,434),(926,434)],color='#eeedf8',zorder=2))
for i in range(11):
    rect(938+i*15.5,436,9,9,'#dfefec','#8f9c99',1.5)
rect(945,163,32,181,'#e6ecef','#8a9399',2,12)
rect(940,147,42,25,'#417fb3','#305577',2,4)
for i in range(27):
    line([949,961 if i%5==0 else 956],[190+i*5]*2,'#90989d',1)
line([958,1050,1050],[298,298,324],'black',5)
ax.add_patch(Polygon([(1037,318),(1063,318),(1050,343)],color='#212121',zorder=3))
text(1566,138,'18 号分离柱\n信号检测器',41,'left')
rect(1704,204,60,163,'#ececee','#aaa',2)
rect(1603,366,203,122,'#ececee','#bbb',2,8,-4)
rect(1520,366,87,118,'#d7d8da','#aaa',2,5)
rect(1627,369,61,110,'#595d5e','#777',2,3)
for u in [1636,1659]:
    rect(u,439,18,31,'#d4e4f0','#9db8cc',2,5)
for u in [1419,1433,1463,1472]:
    rect(u,173,33,60,'#e2f1f7','#929ca0',2,7)
    rect(u+5,163,23,12,'#6f7274','#777',1)
    rect(u+12,155,6,8,'#494d4f','#999',1)
rect(1386,227,151,270,'#8a8d92','#555',2)
for i,(y,h) in enumerate([(217,28),(253,33),(294,40),(346,83),(440,50)]):
    rect(1374,y+4,55,h,'#b5b7bb','#777',2,2)
    rect(1424,y,127,h,'#e9e6e5','#777',2,3)
    if i in (1,3,4):
        rect(1426,y+6,124,h-10,'#515152','#333',2)
    if i==3:
        for j in range(4):
            rect(1426,y+6+j*19,48,19,'#494949','#343434',1)
            dots(1451,[y+16+j*19],'#888',7)
        for j in range(21):
            line([1375,1399],[y+6+j*3.6]*2,'#858585',1)
for i,x in enumerate([2002,2335]):
    text(x+158,162,f'指标 {i+1:02}',42)
    rect(x,205,317,188,lw=2)
    t=np.linspace(x+13,x+303,7)
    trend(t,[231,245,262,273,273,279,290] if not i else [234,235,226,220,213,215,225],blue,8,True)
    if not i:
        trend(t,[385,357,341,334,331,326,318],pink,8,True)
    for xp,v in zip(t[::3],[0,120,240]):
        text(xp,412,str(v),17)
text(1972,322,'信号强度（相对单位）',40,rotation=90)
text(2318,447,'时间',40)
sides(2014,505)

# B 每项依次为箱顶、中线、箱底和观测点，须线止于最远的非离群观测。
groups = [
[(990,1022,1025,974,980,1022,1061),(971,987,994,942,972,975,999,1049),(933,971,1027,920,927,942,955,960,985,1019,1046,1053,1084),(857,951,1026,729,899,1003,1092)],
[(1007,1040,1057,961,999,1026,1055,1061),(939,995,1003,922,925,982,990,1007,1043),(954,986,1027,910,944,952,965,976,995,1008,1078,1147,1163),(786,817,865,784,787,848,914)],
[(974,1003,1032,919,970,985,1021,1040,1048),(874,997,1025,833,841,973,1020,1037),(940,965,1093,861,907,932,946,972,999,1090,1099,1130,1141),(1374,1380,1386,1371,1379,1390)],
[(906,1007,1030,850,875,999,1017,1035),(941,1029,1110,788,912,1029,1136,1206),(993,1036,1097,972,1002,1018,1054,1084,1093,1116,1132,1145,708,725),(1204,1287,1335,1094,1241,1333,1343)],
[(995,1018,1041,958,989,1019,1026,1046,1063),(908,1002,1019,844,877,1000,1024,1036),(889,934,985,854,873,885,893,907,959,981,989,1003,1068),(1116,1182,1227,1011,1150,1213,1268)],
[(1007,1014,1039,1003,1008,1014,1047,1066),(913,1030,1040,872,878,1019,1024,1044,1049),(963,995,1026,944,951,970,995,1007,1020,1035,1094),(1151,1252,1338,1098,1169,1335,1344)],
[(1041,1048,1051,1025,1048,1052),(1001,1012,1022,991,1033),(1185,1206,1385,1156,1177,1184,1206,1242,1383,1394,1417),(1365,1377,1388,1353,1369,1389)],
[(1017,1048,1064,987,1006,1043,1048,1071),(935,997,1013,891,917,988,997,1019),(926,954,982,893,910,927,934,959,971,1012,1084),(1168,1221,1234,1213,1229,1248,1033)],
[(980,1020,1051,967,970,1011,1033,1058),(956,1003,1015,903,944,994,1010,1016,1043),(946,970,1011,912,918,936,952,958,985,998,1007,1030,1045),(982,1122,1243,911,1006,1238,1256)],
[(933,1020,1040,898,907,1011,1029,1046,1049),(882,947,976,788,869,923,971,976,990),(1003,1061,1187,793,833,985,1010,1034,1087,1102,1185,1198,1211),(1291,1352,1390,1220,1315,1390,1392)],
[(989,1008,1032,979,983,1008,1040,1054),(922,975,981,900,907,968,976,1000),(987,1016,1147,933,935,968,994,1007,1028,1085,1147,1174,1221),(1028,1111,1189,947,1056,1167,1254)]]
def box(x,values,c,width=29,size=18,omit=0,jitter=False):
    top,mid,bot,*ys=values
    whisk=ys[:len(ys)-omit]
    line([x,x],[min(whisk),max(whisk)],dark,7)
    rect(x-width/2,top,width,bot-top,c,dark,6.5)
    line([x-width/2,x+width/2],[mid,mid],dark,13)
    dots(x+rng.uniform(-16,16,len(ys)) if jitter else x,ys,size=size)
def exposure(x,y):
    text(x,y,'系统接触\n样本信号的\n持续时间',35,'left')
    for j,c in enumerate([rose,teal]):
        yy=y+101+j*52
        box(x+25,(yy-13,yy,yy+13,yy-22,yy+22),c,40,0)
        dots(x+25,[yy])
        text(x+70,yy,f'{4*j} 小时',36,'left')
for i,g in enumerate(groups):
    x=234+194.65*i
    rect(x,675,158,776)
    text(x+79,624,'对照' if not i else f'组{i:02}',43)
    for j,b in enumerate(g):
        u=x+22+38.2*j
        box(u,b,rose if j<2 else teal,omit={(3,2):2,(7,3):1,(1,2):2,(0,1):1}.get((i,j),0))
        text(u-5,1507,['16时','24时'][j%2],24,rotation=79)
for j in range(4):
    text(202,1435-201.6*j,str(1000*j),35,'right')
text(66,1017,'系统电阻（欧姆）',43,rotation=90)
text(1182,1570,'样本分组与采集前的预处理时长',43)
exposure(2442,1002)
sides(61,1638)

# C 以估读的平滑趋势为中心，生成可复现的分时观测。
times=np.array([0,30,60,90,120,150,210,240])
def axis_time(x1,x2,y):
    for u,n in zip(np.linspace(x1,x2,3),[0,120,240]):
        text(u,y,str(n),35)
def axis_signal(x,y,step,n=3,power=6):
    for j in range(n):
        text(x,y-j*step,f'{j}e+0{power if j else 0}',35,'right')
cy=[[1797,1828,1856,1877,1877,1891,1918,1915],[1764,1783,1801,1820,1840,1871,1869,1868],
    [2284,2295,2310,2317,2303,2307,2319,2300],[2367,2355,2358,2370,2372,2376,2328,2310]]
py=[[2087,2062,2043,2033,2019,2004,1985,1975],[2088,2059,2038,2021,2007,1998,1985,1968],
    [2497,2497,2497,2497,2496,2496,2495,2494],[2497,2497,2497,2497,2496,2495,2494,2494]]
for i in range(4):
    x=292+(i%2)*427
    y=1736+i//2*406
    rect(x,y,394,370)
    t=x+17+times*1.5
    if i<2:
        text(x+197,1697,f'预处理 {16+8*i} 小时',40)
    else:
        axis_time(t[0],t[-1],2556)
    for c,v,sd in [(blue,cy[i],[26,23,42,55][i]),(pink,py[i],11 if i<2 else 1)]:
        trend(t,v,c,10,True)
        for u,h in zip(t,v):
            pts=np.clip(h+rng.normal(0,sd,6 if not i%2 else 4),y+12,y+358)
            dots(u,pts,c,13 if i<2 else 16,'o' if i<2 else '^')
for y in (2092,2486):
    axis_signal(263,y,125)
text(79,2140,'信号强度（相对单位）',43,rotation=90)
for j in range(2):
    text(1161,1906+j*396,f'指标 {j+1:02}',43,rotation=-90)
text(691,2601,'时间（分钟）',43)

# D 不同组的趋势曲线，每行代表同一组的两个处理时长之一。
curves=[
[[2310,2310,2310,2308,2306,2307,2304,2302,2299],[2310,2310,2310,2309,2308,2307,2304,2302,2300],
 [2311,2304,2299,2291,2288,2285,2280,2276,2251],[2310,2309,2304,2303,2299,2296,2294,2290,2280],
 [2298,2302,2306,2306,2303,2304,2303,2302,2301],[2310,2309,2306,2300,2296,2292,2288,2283,2278],
 [2310,2308,2303,2302,2301,2298,2296,2293,2290],[2310,2310,2309,2308,2306,2308,2306,2304,2302],
 [2311,2307,2301,2293,2287,2283,2275,2269,2267],[2313,2303,2292,2278,2268,2261,2256,2240,2204],
 [2311,2310,2309,2308,2305,2303,2302,2301,2298]],
[[2312,2310,2309,2308,2306,2308,2306,2303,2291],[2312,2310,2310,2309,2308,2308,2308,2309,2294],
 [2311,2245,2185,2163,2137,2029,1974,1914,1829],[2311,2304,2296,2284,2274,2267,2259,2241,2205],
 [2310,2311,2310,2309,2300,2297,2294,2293,2292],[2311,2290,2278,2273,2274,2265,2254,2234,2198],
 [2299,2256,2230,2214,2173,2119,2094,2024,1866],[2311,2310,2308,2307,2306,2304,2302,2299,2290],
 [2310,2308,2306,2300,2295,2289,2275,2263,2258],[2311,2244,2194,2224,2204,2002,1869,1788,1772],
 [2310,2309,2307,2304,2300,2294,2280,2270,2269]]]
for j,vs in enumerate(curves):
    x=1519+412*j
    rect(x,1742,375,598)
    text(x+187,1692,f'预处理 {16+8*j} 小时',40)
    for i,v in enumerate(vs):
        trend(np.linspace(x+16,x+359,9),v,colors[4+i],12,True)
    axis_time(x+16,x+359,2386)
axis_signal(1486,2313,157,4,5)
text(1312,2099,'信号强度（相对单位）',43,rotation=90)
text(2354,2041,'指标 02',43,rotation=-90)
text(1887,2447,'时间（分钟）',43)
for i,c in enumerate(colors[4:]):
    y=1657+87.4*i
    line([2424,2495],[y,y],c,12)
    text(2509,y,'基准对照' if i==10 else f'样本组 {i+1:02}',35,'left')

# E 两时点分布
e_groups=[
[(2876,2884,2890,2862,2880,2883,2906),(3174,3179,3184,3172,3178,3180,3196)],
[(2854,2875,2900,2851,2855,2896,2910),(3270,3273,3277,3270,3272,3274,3275)],
[(2877,2900,2908,2824,2893,2905,2921),(3135,3159,3169,3083,3151,3168,3174)],
[(2896,2903,2909,2887,2899,2905,2917),(3131,3167,3200,3116,3137,3198,3205)],
[(2895,2916,2934,2869,2904,2927,2950),(3216,3228,3235,3186,3226,3236,3240)],
[(2930,2934,2939,2922,2934,2935,2937),(3158,3164,3170,3143,3163,3166,3185)]]
names=['空白对照','停用对照','来源 1','来源 2','来源 3','来源 4']
for i,g in enumerate(e_groups):
    x=198+228.3*i
    rect(x,2803,191,491)
    text(x+96,2726 if i<2 else 2750,names[i][:2]+'\n对照' if i<2 else names[i],42)
    for j,b in enumerate(g):
        box(x+51+88*j,b,[rose,teal][j],67,29,jitter=True)
for i in range(4):
    text(166,3294-152.2*i,str(i*1000),35,'right')
text(24,3039,'系统电阻（欧姆）',41,rotation=90)
text(432,3393,'系统接触\n样本信号的\n持续时间',35,'left')
for j,c in enumerate([rose,teal]):
    y=3356+52*j
    box(938,(y-13,y,y+13,y-22,y+22),c,40,0)
    dots(938,[y])
    text(983,y,f'{4*j} 小时',36,'left')

# F 标记区分样本，颜色区分位置
sides(1897,2683)
text(2313,2742,'指标 02',48)
rect(1787,2803,1052,495)
axis_signal(1755,3278,209)
axis_time(1834,2793,3350)
text(1591,3043,'信号强度（相对单位）',43,rotation=90)
text(2276,3403,'时间（分钟）',43)
fy=[[2959,2929,2916,2922,2938,2929,2915,2919,2939],
    [2948,2906,2895,2912,2931,2924,2909,2913,2928],
    [2958,2932,2921,2923,2933,2925,2916,2921,2941],
    [2924,2974,3008,3030,3054,3064,3072,3085,3101],
    [2984,2948,2935,2939,2951,2942,2926,2932,2951],
    [2970,2941,2929,2930,2945,2934,2917,2919,2940]]
t=np.linspace(1834,2793,9)
for i,m in enumerate(['o','s',r'$\boxtimes$','^','+', (8,2,0)]):
    for c,v in [(blue,fy[i]),(pink,[3268,3245,3226,3211,3192,3175,3162,3142,3116] if i==3 else np.linspace(3279-i,3276-i,9))]:
        trend(t,v,c,12,True)
        for j,(u,h) in enumerate(zip(t,v)):
            sd=([24,20,55,33,14,17,31,41,20][j] if c is blue else 14 if i==3 else 2)
            pts=np.clip(h+rng.normal(0,sd,4),2823,3284)
            dots(u,pts,c,[14,14,20,18,23,22][i],m)
    u=[1603,1804,2031,2265,2466,2694][i]
    dots(u,[3485],'black',[11,11,15,14,18,17][i],m)
    text(u+35,3484,names[[0,2,3,1,4,5][i]],33,'left')
dots(1834,[3045],blue,23,(8,2,0))
dots(1834,[3067],blue,15,'s')
dots(1834,[3132],blue,20,r'$\boxtimes$')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',facecolor='#FFFFFF',pad_inches=.025)
plt.close(fig)
