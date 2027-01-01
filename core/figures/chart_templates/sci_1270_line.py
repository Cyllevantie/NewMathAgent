# -*- coding: utf-8 -*-
"""误差分布、端电压分解和容量对照。散点与曲线按印刷图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon, Wedge, Arc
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
plt.rcParams["savefig.pad_inches"] = 0
base = ['#4381a4','#719fb3','#99becc','#cb602f','#c5724c','#ecb020','#677388','#4e4e4e','#9c9c9c','#53616a']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    p = list(get_palette("auto"))
    base = [p[i%len(p)] for i in range(len(base))]
elif os.getenv('NMA_FIG_CMAP'):
    base = plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.15,.9,len(base)))
blue,mid,sky,red,rust,gold,ref,dark,grey,steel = base
ink='#231f20'
W,H=3339,2224
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis('off')
def label(x,y,s,n=45,c=ink,b=False,r=0,align='center'):
    s = str(s)
    font={} if any(ord(k)>255 for k in s) else {'family':'Arial'}
    a.text(x,y,s,ha=align,va='center',color=c,fontsize=n*.3,rotation=r,
           weight='bold' if b else 'normal',zorder=8,**font)
def line(x,y,X,Y,c=ink,w=2.9,**kw):
    a.plot([x,X],[y,Y],color=c,lw=.3*w,solid_capstyle='butt',**kw)
def rect(x,y,w,h,c,ec='none',lw=0):
    a.add_patch(Rectangle((x,y),w,h,fc=c,ec=ec,lw=lw*.3))
def disk(x,y,r,c,edge='none',w=0):
    a.add_patch(Circle((x,y),r,fc=c,ec=edge,lw=w*.3,zorder=3))
def poly(pts,c):
    a.add_patch(Polygon(pts,fc=c,ec='none',zorder=4))
def badge(x,y,w,s,c,t='white'):
    a.add_patch(FancyBboxPatch((x,y),w,94,boxstyle='round,pad=0,rounding_size=22',fc=c,ec='none'))
    label(x+w/2,y+47,s,45,t,True)
def battery(x,y,w,h):
    for t,c in [(.18,rust),(.62,'#8c9092')]:
        rect(x+t*w,y-.23*h,.2*w,.23*h,c)
    rect(x,y,w,h,'#c1bfbf')
    rect(x+.07*w,y+.066*h,.865*w,.864*h,'#aeaeae')
    label(x+.615*w,y+.83*h,'系统',w*.19,ref,True)
rng=np.random.default_rng(8805)
for letter,y,h in [('A',3,728),('B',768,715),('C',1521,700)]:
    rect(3,y,W-6,h,'none','#4e4e4e',5.6)
    label(45,y+45,letter,63,'black',True)
battery(364,296,198,248)
label(372,244,'−',64); label(558,244,'+',64)
for x,y,s,c in [(424,66,'0 °C',dark),(604,69,'25 °C',blue),(604,176,'45 °C',rust)]:
    badge(x,y,172,s,c)
for i,(s,c) in enumerate(zip(['0–100%','15–95%','20–80%','50–100%','0–50%'],[blue,mid,sky,'#d9dada',gold])):
    badge(94 if i<4 else 327,254+110*min(i,3),213,s,c,'white' if i<3 else ink)
label(199,205,'荷电区间',39)
line(103,234,295,234)
for x in [103,295]: line(x,223,x,246)
line(210,182,210,108);line(209,108,271,108);poly([(267,100),(298,108),(267,117)],ink)
line(694,308,694,412);line(694,483,694,641);line(694,640,590,640)
poly([(594,632),(563,640),(594,649)],ink);label(694,442,'循环',43)
a.add_patch(FancyBboxPatch((354,55),24,122,boxstyle='round,pad=0,rounding_size=12',fc='white',ec='#afafaf',lw=1.7))
disk(366,178,26,'white','#afafaf',5.5)
rect(357,148,18,20,'white')
line(366,107,366,179,'#c1bfbf',11,zorder=5);disk(366,178,19,'#c1bfbf')
# Points are editable in the same print coordinates as the panel geometry.
clouds=[
[[(1036,502),(1117,541),(1114,549),(1306,578),(1328,567),(1333,546),(1338,489),(1377,479),(1389,138),(1434,445),(1450,441),(1450,467),(1466,510),(1498,384),(1508,382),(1519,378),(1508,424),(1511,435),(1544,543),(1556,336),(1562,331)],
[(1105,519),(1216,409),(1268,425),(1275,404),(1352,393),(1466,301),(1514,228),(1580,525)],
[(1120,549),(1183,458),(1242,447),(1274,439),(1566,369),(1563,440)],
[(1045,531),(1108,576),(1197,469),(1217,474),(1228,483),(1478,459),(1482,467)],
[(1005,570),(1032,506),(1041,543),(1166,559),(1272,471),(1317,464),(1328,461),(1336,458)],
[(1031,534),(1092,578),(1478,483),(1482,483),(1517,363),(1523,486),(1529,304)]],
[[(1841,470),(1848,455),(1852,460),(1862,449),(1860,455),(1895,420),(1902,425),(1912,397),(1914,388),(2110,155),(2133,158),(2138,148),(2144,200),(2183,212),(2196,113),(2243,221),(2259,253),(2259,271),(2276,254),(2309,275),(2319,282),(2322,296),(2320,337),(2332,349),(2356,411),(2369,371),(2375,366)],
[(1872,531),(1878,559),(1884,554),(1902,534),(2017,282),(2071,234),(2078,256),(2158,213),(2276,155),(2326,162),(2395,187)],
[(1829,562),(1896,511),(1917,438),(1982,284),(2044,235),(2077,157),(2376,369),(2380,330)],
[(1840,432),(1874,399),(1876,395),(1889,396),(1905,394),(1998,313),(2018,292),(2029,285),(2288,316),(2292,303)],
[(1798,486),(1827,544),(1835,486),(1965,301),(2076,234),(2122,272),(2134,279),(2141,277)],
[(1886,479),(1890,476),(1897,450),(2288,370),(2292,383),(2329,336),(2335,430),(2341,279)]],
[[(2698,472),(2703,471),(2746,500),(2758,493),(2945,387),(2966,381),(2972,375),(2976,345),(3014,323),(3026,299),(3070,332),(3086,332),(3086,341),(3102,305),(3133,264),(3142,288),(3145,285),(3143,355),(3154,346),(3178,361),(3190,301),(3195,280)],
[(2856,413),(2907,393),(2913,417),(2990,397),(3102,328),(3149,307),(3214,175)],
[(2761,459),(2823,413),(2881,418),(2913,404),(3199,280)],
[(2690,485),(2751,482),(2838,465),(2857,453),(2868,447),(3115,365)],
[(2649,486),(2675,497),(2684,500),(2807,461),(2911,378),(2956,345),(2967,347),(2974,341)],
[(3114,366),(3117,372),(3151,365),(3158,368),(3163,357)]]]
def frame(x,y,w,h,xt,yt,rt=()):
    yt = tuple(yt)
    rect(x,y,w,h,'none',ink,2.9)
    for u,s in xt:
        for v,d in [(y,8),(y+h,-8)]: line(u,v,u,v+d)
        label(u,y+h+40,s)
    for j,ticks in enumerate([yt,rt or yt]):
        u=x+w*j
        for v,s in ticks:
            line(u,v,u+(8 if not j else -8),v)
            if not j or rt: label(u+(12 if j else -12),v,s,45,ink,False,0,'left' if j else 'right')
for i,(x,w,title,ys,ticks,dy,val,vx,vy) in enumerate([
    (1002,631,'容量误差','容量误差 [%]',[0,.5,1,1.5,2],488,'0.39',1254,519),
    (1795,654,'电压误差','电压均方根误差 [mV]',[2,4,6,8],417,'4.11',2105,388),
    (2646,619,'微分电压误差','微分电压均方根误差 [mV/Ah]',[0,100,200,300],443,'87.1',3024,479)]):
    frame(x,113,w,465,zip(np.linspace(x+23,x+w,4),[2.5,2,1.5,1]),zip(np.linspace(578,113,len(ticks)),ticks))
    label(x+w/2,61,title,55,ink,True)
    label(x-106-(13 if i==2 else 0),328 if i==2 else 340,ys,[47,44,37][i],ink,False,90)
    label(x+w/2+12,668,'容量 [Ah]',49)
    line(x+w,dy,x,dy,'#666666',2.5,ls=(0,(23,13)),zorder=6);label(vx,vy,val,57)
    for j,(pts,c,m) in enumerate(zip(clouds[i],[blue,mid,sky,red,gold,dark],['o','s','^','o','o','o'])):
        xx,yy=np.array(pts).T
        u=rng.uniform(4,[105,79,99][i], [19,10,12,9,0,6][j])
        v=[559+8*np.sin(u/10),514+40*np.sin(u/34),503-u*.16][i]+rng.normal(0,7,len(u))
        a.scatter(np.r_[x+u,xx],np.r_[v,yy],s=[25,14,34,25,25,25][j],marker=m,color=c,lw=0,zorder=4)
    u=np.sort(rng.uniform(0,1,39))
    xx=np.interp(u,[0,.3,.7,1],[[1021,1078,1110,1164],[1837,1884,1930,1962],[2652,2710,2760,2805]][i])
    yy=np.interp(u,[0,.3,.7,1],[[568,550,466,410],[563,506,400,373],[499,488,465,448]][i])
    a.scatter(xx+rng.normal(0,3,len(u)),yy+rng.normal(0,5,len(u)),s=25,color=grey,marker=(7,1,0),lw=0,zorder=5)
# Three-terminal cell
battery(264,954,272,339)
rect(399,1293,16,47,rust)
for x,k,t in [(215,-1,'负极'),(584,1,'正极')]:
    line(x,883,x,999);line(x,883,x-17*k,883);line(x,1177,x,1323);line(x,1323,404+20*k,1323)
    label(x,1080,t,45,ink,False,-90*k)
    label(x-60*k,883,'−' if k<0 else '+',85)
    u=399+60*k
    line(u,828,u,873);line(u,828,u-17*k,828)
label(399,826,'电芯',37);label(407,1367,'参比',44,ink,True)
# Interpolated central traces and signed residual envelopes
traces=[
[(822,1329),(825,1291),(832,1248),(845,1211),(869,1181),(915,1161),(978,1140),(1008,1132),(1091,1100),(1165,1069),(1238,1037),(1305,1000),(1390,955)],
[(1701,885),(1704,982),(1710,1040),(1723,1110),(1743,1159),(1772,1182),(1858,1219),(1884,1225),(1925,1243),(1988,1266),(2033,1271),(2115,1275),(2153,1283),(2206,1290),(2285,1293)],
[(2594,1311),(2664,1279),(2750,1254),(2841,1225),(2880,1206),(2920,1179),(2990,1127),(3046,1083),(3103,1029),(3178,945)]]
residuals=[
[(822,1170),(832,1115),(842,1167),(852,1216),(860,1272),(880,1246),(926,1231),(964,1265),(970,1273),(987,1221),(1010,1243),(1027,1216),(1052,1197),(1087,1133),(1104,1151),(1127,1220),(1150,1246),(1204,1254),(1233,1239),(1259,1180),(1291,1283),(1328,1225),(1390,1158)],
[(1701,1111),(1714,1073),(1730,1127),(1740,1210),(1782,1240),(1818,1244),(1853,1276),(1868,1238),(1893,1258),(1922,1225),(1946,1201),(1979,1148),(2025,1225),(2070,1254),(2118,1270),(2151,1229),(2184,1327),(2219,1301),(2285,1283)],
[(2594,982),(2613,936),(2665,1097),(2728,1131),(2754,1120),(2780,1150),(2820,1122),(2895,1083),(2948,1107),(3019,1164),(3061,1195),(3106,1240),(3178,1320)]]
for i,(x,w,title,left,right,c,z,rmse) in enumerate([
    (822,568,'电芯',[3,3.5,4,4.5],[-10,0,10,20,30],steel,1217,3.6),
    (1701,584,'负极',[0,.2,.4,.6,.8],[0,10,20,30,40],red,1288,8.1),
    (2594,584,'正极',[3.6,3.8,4,4.2,4.4],[-5,0,5,10,15,20],blue,1240,7.2)]):
    u=np.linspace(x,x+w,710)
    v=PchipInterpolator(*np.array(traces[i]).T)(u)
    f=PchipInterpolator(*np.array(residuals[i]).T)(u)
    f+=rng.normal(0,[3,3,6][i],len(u))+np.interp(u,u[::7],rng.normal(0,[3,2,4][i],len(u[::7])))
    a.fill_between(u,z,np.clip(f,873,1331),color=c,alpha=.30,lw=0)
    a.plot(u,v,color=c,lw=.85)
    a.plot(u,np.clip(v+(f-z)*[.024,.062,.029][i],873,1332),color=c,lw=.85,ls=(0,(2,2)))
    frame(x,872,w,461,zip(np.linspace(x,x+w/2.125*2,5),[0,.5,1,1.5,2]),zip(np.linspace(1292 if i==0 else 1333,872,len(left)),left),zip(np.linspace([1333,1288,1333][i],919 if i==1 else 872,len(right)),right))
    label(x+w/2,820,title,54,ink,True)
    name='电压' if not i else '电位'
    label(x-105,1102,name+' [V]',48,ink,False,90)
    label(x+w+108,1080,name+'误差 [mV]',47,ink,False,90)
    label(x+w/2+10,1420,'电量 [Ah]',48)
    label(x+18,913,f'均方根误差 {rmse} mV',48,ink,False,0,'left')
for i,t in enumerate(['模型电压','测量电压']):
    y=1007+53*i
    line(878,y,937,y,steel,3,ls='-' if i else (0,(2,2)))
    label(950,y,t,40,ink,False,0,'left')
# Material processing and capacity comparison
for x,t,c in [(223,'三元','#666666'),(405,'石墨','#808080'),(587,'硅',blue)]:
    a.add_patch(Wedge((x,1589),102,44,136,fc=c))
    label(x,1653,t,42,'white' if x>223 else 'black',True)
line(107,1696,703,1696)
rect(178,1852,206,23,dark);rect(384,1858,245,11,dark);line(147,1863,658,1863,'#afafaf',4)
for y,k in [(1790,1),(1936,-1)]:
    for r in [66,14]: disk(405,y,r,'none',ref,5.5)
    a.add_patch(Arc((407,y),92,92,theta1=55 if k==1 else 160,theta2=200 if k==1 else 305,color=ref,lw=.85))
    for u,v in [(411,38),(418,52)]: line(434,y+35*k,u,y+v*k,ref)
for x,c,t in [(270,'#eacabb','负极'),(552,'#b5b5b5','正极')]:
    rect(x-95,2044,190,146,'#676767',c,13)
    label(x,2117,t,45,'white',True)
label(1420,1583,'估计值',55,red,True);label(1800,1583,'参考值',55,ref,True)
for y,t in [(1677,'石墨'),(1850,'硅'),(2023,'三元')]: label(847,y,t+'容量',44,ink,True,0,'left')
line(1117,1864,2080,1864,ref,6)
for x,y in [(1669,1678),(1117,1864),(2080,1864),(2875,2018)]: disk(x,y,16,ref)
for x,y,v,X,Y in [(1545,1673,'1.47',1391,1675),(1223,1864,'1.12',1242,1795),(2757,2013,'2.70',2613,2016)]:
    a.scatter(x,y,marker='*',s=760,lw=0,color=rust,zorder=7)
    label(X,Y,v+' Ah',57,red,True)
for x,y,t in [(1707,1681,'1.58 Ah (360 mAh/g)'),(1043,1940,'1.1 Ah (1000 mAh/g)'),(2117,1862,'2 Ah (1800 mAh/g)'),(2900,1982,'2.81 Ah'),(2900,2050,'(187 mAh/g)')]:
    label(x,y,t,56,ref,False,0,'left')
line(1100,2113,3060,2113,ref)
for i in range(11):
    x=1100+196*i
    line(x,2114,x,2102,ref);label(x,2155,f'{1+i/5:.1f}' if i else '1',51,ref)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)
