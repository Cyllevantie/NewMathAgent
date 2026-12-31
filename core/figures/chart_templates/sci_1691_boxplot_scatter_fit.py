# -*- coding: utf-8 -*-
"""按图中读数重绘，密集样本和轨迹为模拟数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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

def colors():
    base = ["#ed100d","#9a1009","#ec630c","#f4b674","#008339","#797979","#000000","#2384af","#87272d","#c0b578","#20285e","#183989","#999699","#782580","#669cd7","#f48185"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i%len(palette)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06,.94,len(base)))
    return base

c = colors()
rng = np.random.default_rng(8744)
W,H = 2764,3648
s = .6
fig = plt.figure(figsize=(W/120,H/120))
a = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis("off")
ink = "#151515"

def t(x,y,txt,size=26,ha="center",angle=0,col=ink,bold=False,italic=False):
    a.text(x,y,txt,fontsize=size*s,ha=ha,va="center",rotation=angle,color=col,
           fontweight="bold" if bold else "normal",style="italic" if italic else "normal",
           fontfamily="DejaVu Sans" if txt.isascii() else "sans-serif",linespacing=1.14)

def line(x,y,X,Y,w=1.6,col=ink,style="-"):
    a.plot([x,X],[y,Y],lw=w*s,color=col,ls=style,solid_capstyle="butt")

def dots(x,y,color,d=15,edge=ink):
    a.scatter(x,y,s=(d*s)**2,c=[color],edgecolors=edge,linewidths=1.65*s,zorder=2.5)

def axes(x,b,r,h,vals,fmt="{}" ,tick=15):
    line(x,b,r,b)
    line(x,b,x,b-h)
    for y,v in zip(np.linspace(b,b-h,len(vals)),vals):
        line(x-tick,y,x,y)
        t(x-tick-5,y,fmt.format(v),25,"right")

def bar(x,y,e,width):
    line(x,y-e,x,y+e)
    for yy in (y-e,y+e):
        line(x-width/4,yy,x+width/4,yy)
    line(x-width/2,y,x+width/2,y,2.6)

def sig(x,X,y,p):
    line(x,y,X,y)
    t((x+X)/2,y-16,p,20,italic=True)

def groups(xs,ys,cols,d=15,w=40,spread=11):
    for x,Y,k in zip(xs,ys,cols):
        Y=np.asarray(Y)
        bar(x,Y.mean(),Y.std(ddof=1)/np.sqrt(len(Y)),w)
        offsets=np.zeros(len(Y))
        for i,y in enumerate(Y):
            for off in (0,-1,1,-.55,.55,-1.35,1.35,-.25,.25):
                offsets[i]=off*spread
                if np.all(np.hypot(offsets[:i]-offsets[i],Y[:i]-y)>d*.8):
                    break
        dots(x+offsets,Y,"white" if k<0 else c[k],d)

for name,x,y in zip("ABCDEFGHIJKLMNOPQRS",
    [2,2,2,518,518,1112,1715,518,1045,1492,1915,2,1490,2230,2,528,1587,2,1366],
    [28,613,1177,28,613,613,613,1177,1177,1177,1177,1739,1739,1739,2353,2353,2353,3055,3055]):
    t(x,y,name,54,"left",bold=True)

# 上部七幅分组散点和显著性比较
data=[
[[375,364,385,396,401,397,407,448,378],[359,383,391,390,408,401,406,386],[385,388,399,400,392],[195,203,366,377,405],[178,192,270,290,407,405]],
[[840,951,949,973,977,983,990,995,981],[901,905,923,965,966,968,979,980],[761,818,892,916,938],[937,941,939,967,988],[969,975,988,992,1001,1001]],
[[1449,1489,1546,1547,1547,1553,1564,1559,1559],[1482,1492,1536,1531,1540,1560,1566,1579],[1351,1399,1466,1495,1490],[1540,1541,1566,1559,1563],[1554,1557,1561,1568,1584,1594]],
[[334,387,390,399,406,404,406,438,451],[169,233,293,306,361,370,361,393,393],[301,373,386,406,418,461,452],[242,307,341,339,369,388,409,407]],
[[756,797,808,814,825,827,838,840,862,875],[784,782,814,825,833,834,839,848,869,872],[726,747,743,765,760],[765,803,845,864,972],[724,812,843,843,856]],
[[763,849,883,882,900,911,912,924,976,973],[914,931,941,946,955,961,970,972,1004,1018],[820,826,829,874,928],[912,950,945,972,1027],[917,952,959,958,989]],
[[712,788,814,829,842,845,842,868,947,945],[805,825,829,870,877,898,898,906,945,995],[710,730,742,772,764],[777,861,891,893,1010],[840,857,869,897,913]]]
for i,(x,b,r,h,x0,dx,lo,hi,n,lab,ps) in enumerate([
 (120,499,423,391,158,56.3,-2,4,7,"指标六",["885","964","136","144"]),
 (121,1052,424,391,159,56.3,-2,6,5,"指标二",["214","004","341","191"]),
 (127,1635,429,391,164,56.3,-2,6,5,"指标四",["986","030","451","046"]),
 (651,499,972,399,700,74,-2,4,7,"复合指标",["025","025","152","364"]),
 (650,1049,1033,383,698,71.5,0,50,6,"四型单元中信号甲占比（%）",["663","012","012","035"]),
 (1239,1047,1636,395,1289,74,0,15,4,"三型单元中信号乙占比（%）",["014","006","013","013"]),
 (1867,1045,2250,382,1914,71.5,0,30,4,"四型单元中信号乙占比（%）",["190","003","007","007"])]):
    axes(x,b,r,h,np.linspace(lo,hi,n).astype(int))
    xs=x0+dx*np.arange(len(data[i]))
    t(x-81,b-h/2,lab+("\n（面积标准分）" if i<4 else ""),25,angle=90)
    t([126,126,126,644,644,1234,1861][i],[51,616,1173,51,616,616,616][i],"目标区",26,"left")
    groups(xs,data[i],[0,1,2,3,4] if i<3 else [5,0,4,1] if i==3 else [-1,6,0,1,4],13 if i==3 else 15,39 if i<3 else 50,11 if i<3 else 17)
    for j,xx in enumerate(xs):
        line(xx,b,xx,b+15)
        t(xx,b+27,"-" if i>=4 and j<2 else "+",23,bold=True)
        t(xx,b+57,"-" if i>=3 and j==0 else "+",23,bold=True)
    t(x0-21,b+27,"条件甲" if i<4 else "预处理＋条件甲",24,"right")
    t(x0-21,b+57,"条件乙",24,"right")
    if i<3:
        for end,y,p in zip([51,134,198,240],[[207,170,142,107],[739,708,680,645],[1324,1293,1265,1230]][i],ps):
            sig(x0-17,x0-17+end+(17 if end==51 else 0),y,"0."+p)
    else:
        for (j,k),y,p in zip([(0,1),(1,2),(2,3),(1,3) if i==3 else (2,4)],[140,105,140,72] if i==3 else [691,654,691,654],ps):
            sig(xs[j],xs[k],y,"0."+p)

# 示意图与配色说明
from matplotlib.patches import Ellipse,Polygon
a.add_patch(Ellipse((1229,220),60,57,color=ink))
a.add_patch(Polygon([(1175,211),(1196,189),(1226,203),(1222,230),(1180,216)],color=ink))
for xx,yy in [(1213,186),(1191,186)]:
    a.add_patch(Ellipse((xx,yy),17,21,facecolor=ink,edgecolor="white",lw=1))
dots(1192,201,"white",4,"none")
a.plot([1205,1279,1292,1299,1300,1296],[247,247,245,239,230,220],color=ink,lw=2)
t(1230,312,"分组输入\n方案示意",26)
for x,y,k,label in [(1387,259,6,"基础溶液－载体"),(1387,307,0,"载体"),(1554,307,8,"方案二"),(1693,307,3,"方案五"),(1387,349,7,"方案三"),(1554,349,2,"方案四"),(1693,349,4,"方案六")]:
    dots(x,y,c[k],24,"none")
    t(x+19,y,label,28,"left",col=c[k] if k else ink)
line(1844,295,1844,365,2)
for y in (295,365): line(1829,y,1844,y,2)
t(1855,331,"条件甲（A、B、C、D、P、Q）\n预处理＋条件甲（E 至 K、R、S）\n预处理（N）",26,"left",col=c[0])
# 小提琴图：零值主峰和上部连续样本
for i,(x,b,r,h,dy,vs,ps) in enumerate([
 (651,1632,944,379,56,[0,2,4],["246","045","789"]),
 (1108,1631,1395,366,36.6,[0,2,4,6,8],["736","001","195"]),
 (1535,1632,1814,366,40.8,[0,2.5,5],["174","001","716"]),
 (1960,1632,2243,366,41.5,[0,2,4,6],["620","025","620"])]):
    zero=[1581,1573,1572,1586][i]
    line(x,b,r,b)
    line(x,b,x,b-h)
    for v in vs:
        y=zero-v*dy
        line(x-4,y,x,y)
        t(x-8,y,f"{v:.1f}" if i==2 else str(v),25,"right")
    t(x-76,1451,"八型单元中\n归一化信号水平",25,angle=90)
    t(x+5,1202,"目标区\n第11天－预处理＋条件甲＋条件乙\n信号"+"甲乙丙丁"[i],24,"left")
    for j,p in enumerate(ps):
        sig(x+30,x+30+(j+1)*(r-x-65)/3,[1377,1353,1324][j],"0."+p)
    for j,xx in enumerate(np.linspace(x+43,r-24,4)):
        line(xx,b,xx,b+4)
        t(xx,b+23,["载体","二组","六组","三组"][j],24)
        k=[0,8,4,7][j]
        width=[[23,13,27,20],[15,13,20,15],[22,20,31,15],[16,15,19,15]][i][j]
        peak=[[2,2,1,2],[18,17,12,14],[10,9,5,10],[4,3,2,5]][i][j]
        mu=[54,70,48,48][i]
        yy=np.linspace(-42,155,240)
        shape=width*np.exp(-.5*(yy/[8,11,9,9][i])**2)+peak*np.exp(-.5*((yy-mu)/[23,27,23,24][i])**2)
        a.fill_betweenx(zero-yy,xx-shape,xx+shape,color=c[k],lw=0)
        top=[[0,45,0,0],[82,82,71,81],[47,45,32,50],[27,35,0,44]][i][j]
        if top:
            a.add_patch(plt.Rectangle((xx-4,zero-top),8,top,facecolor="white",edgecolor=ink,lw=.9,zorder=2))
        line(xx-12,zero,xx+12,zero,3)
        count=[[110,42,10,80],[280,80,42,160],[210,55,38,155],[145,44,18,70]][i][j]
        vals=np.clip(rng.normal(mu,19,count)+rng.exponential(9,count)-7,12,142)
        a.scatter(xx+rng.uniform(-10,10,count),zero-vals,s=2.3,color="black",alpha=.55,lw=0,zorder=3)

# 多工况信号比较
axes(125,2178,1498,328,[0,20,40,60,80],tick=5)
t(123,1819,"系统甲")
t(66,2012,"信号强度",angle=90)
line(125,2123,1496,2123,1.8,style=(0,(5,4)))
means=[1,13,16,6,13,22,15,17,23,21,4,27,15,36,14,18,18,16,16,17,17,13,13,14,16,15,15,15,16,52]
stars=[4,0,0,4,0,4,0,1,4,4,4,4,0,4,0,2,3,2,1,2,2,0,0,0,0,1,0,0,0,4]
for i,(xx,m,n) in enumerate(zip(np.linspace(154,1467,30),means,stars)):
    k=[6,5,10,10,10,10,14,11,11,11,1,2,11,11,12,12,4,12,12,12,12,3,12,12,12,12,12,12,12,13][i]
    sigmas=[.5,4,6,2,5,6,4,6,6,6,1,5,5,5,5,6,6,5,4,4,3,4,3,3,5,5,4,4,5,9]
    vals=np.clip(rng.normal(m,sigmas[i],23),0 if i in [0,10,3] else 6,68)
    vals[-1]=[2,21,30,9,22,41,25,27,38,30,6,40,27,62,26,33,35,35,23,24,22,24,19,20,29,27,23,20,28,70][i]
    if i==13: vals[-2]=58
    dots(xx+rng.uniform(-9,9,len(vals)),2178-4.1*vals,c[k],13)
    bar(xx,2178-4.1*m,7,30)
    line(xx,2178,xx,2183)
    t(xx-14,2220,["对照-","对照+"][i] if i<2 else f"组{i-1:02d}",21,angle=64)
    if n: t(xx,2178-4.1*vals.max()-33,"*"*n,23,angle=90,bold=True)

axes(1581,2175,2198,298,[-2,-1,0,1,2],tick=5)
t(1604,1819,"系统甲")
t(1531,2013,"信号强度（标准分）",25,angle=90)
line(1581,2026,2195,2026,4,style=":")
for j,xx in enumerate([1624,1822,2020]):
    line(xx-2,2216,xx+156,2216)
    t(xx+76,2240,"模式"+"甲乙丙"[j])
    sig(xx-14,xx+52,1897,"<0.0001")
    sig(xx+58,xx+127,1845 if j==0 else 1857,"0.488" if not j else "<0.0001")
    for k in range(3):
        u=xx+k*66
        yy=2026-74.5*rng.normal([[-1.4,.63,.65],[-1.42,.5,.78],[-1.35,.49,.88]][j][k],[[.08,.24,.27],[.08,.19,.21],[.035,.12,.15]][j][k],44)
        dots(u+rng.uniform(-16,16,len(yy)),yy,["none",c[6],c[4]][k],12)
        line(u-20,yy.mean(),u+20,yy.mean(),2)
        t(u,2196,["对照-","对照+","六组"][k],21)

axes(2304,2175,2764,321,[-2,0,2,4,6])
t(2317,1819,"系统乙")
t(2245,1999,"信号强度（标准分）",25,angle=90)
sig(2395,2726,1857,"0.001")
sig(2395,2672,1897,"0.003")
t(2322,2202,"预置",22,"right")
xs=np.arange(8)*55+2341
groups(xs,[[2075,2094,2095,2107,2109,2110,2116,2126,2128,2134],[2085,2102,2112,2112,2112,2124,2129,2132,2149],[2093,2105,2105,2106,2112,2117,2116,2128],[2090,2100,2100,2106,2119,2123,2125],[1908,2085,2092,2095,2098,2110,2111,2118,2135],[1990,2091,2090,2090,2113,2113,2124,2131],[2016,2058,2064,2074,2082,2082,2086,2113,2120],[1968,1988,2038,2038,2049,2049,2054,2092,2111,2116]],[6,0,1,14,15,12,3,4],12,32,11)
for i,xx in enumerate(xs):
    line(xx,2175,xx,2187)
    t(xx,2201,"+" if i else "-")
    if i>1:t(xx-11,2256,"方案"+"二三七八五六"[i-2],21,angle=62)
# 时间轴与末端读数
def arrow(x,y,X,Y,col):
    a.arrow(x,y,X-x,Y-y,width=4,head_width=18,head_length=19,length_includes_head=True,color=col,lw=0)
arrow(284,2379,284,2838,ink)
for j,(y,v) in enumerate(zip([2391,2452,2500,2557,2601,2643,2703,2754,2790],[-2,0,2,4,5,6,8,10,11])):
    line(262,y,308,y,4)
    t(259,y,f"{v}天",23,"right")
    if j in [0,1,2,3,5,6]:
        arrow(364,y,310,y,"#c6372d")
        if j>1:
            for dx,dy,k in [(0,0,8),(19,-9,4),(19,9,0)]:dots(379+dx,y+dy,c[k],19,"none")
    elif j==4:arrow(152,y,210,y,"#15598c")
    else:t(316,y,"示踪信号输入" if j==7 else "终点采样",24,"left")
arrow(152,2454,211,2454,ink)
t(55,2453,"初始信号\n输入",23,"left")
for y,col,txt in [(2862,"#15598c","条件乙处理"),(2894,"#c6372d","条件甲输入")]:
    arrow(222,y,169,y,col)
    t(244,y,txt,25,"left",col=col)
for x,k,txt in [(166,0,"载体"),(298,8,"方案二"),(396,4,"方案六")]:
    dots(x,2934,c[k],19,"none")
    t(x+13,2934,txt,24,"left",col=ink if not k else c[k])
for x in (645,1732): t(x,2380,"条件甲＋条件乙",26,"left")
bottom=[
[[2675,2698,2697,2726,2753,2755,2763,2771,2774,2827],[2556,2612,2626,2640,2697,2710,2703,2722,2752,2790,2804],[2710,2731,2808,2806,2807,2807,2814]],
[[2606,2645,2694,2686,2722,2738,2752,2752,2758,2825],[2514,2561,2584,2598,2679,2714,2740,2750,2777],[2688,2726,2793,2803,2816,2807]],
[[2740,2755,2769,2785,2789,2803,2822,2828,2830,2836],[2708,2743,2749,2798,2795,2808,2818,2822,2823,2833,2834],[2752,2794,2832,2833,2834,2834,2835]],
[[2566,2589,2660,2671,2702,2725,2773,2799,2818,2835],[2548,2667,2688,2715,2734,2744,2770,2774,2827],[2639,2703,2814,2815,2819,2816,2822]]]
for i,x in enumerate([645,1196,1750,2304]):
    axes(x,2839,x+371,370,np.linspace(0,.1,6) if i%2 else [0,.5,1,1.5],"{:.2f}" if i%2 else "{:.1f}")
    t(x-84,2653,["三型单元中双阳性信号比例（%）","四型单元中调节信号比例（%）","三型单元中混合信号比例（%）","四型单元中反向信号比例（%）"][i],24,angle=90)
    for j,p in enumerate([["122","008","122"],["179","015","161"],["956","171","171"],["950","283","283"]][i]):
        sig(x+[73,192,73][j],x+[178,296,296][j],2491 if j<2 else 2458,"0."+p)
    xs=x+np.array([74,185,296])
    groups(xs,bottom[i],[0,1,4],15,76,29)
    for u,label in zip(xs,["载体","方案二","方案六"]):
        line(u,2839,u,2854)
        t(u,2872,label)
    t(x+185,2917,"采样区")

# 两组时序比较，按读图估值构造分组均值及个体轨迹
for i,x in enumerate([163,811,1487,2190]):
    b=3528
    r=x+[373,364,370,364][i]
    axes(x,b,r,340,np.arange(0,301,100) if i%2 else np.arange(0,251,50))
    t(x-88,3355,"目标面积（平方毫米）",25,angle=90)
    t((x+r)/2,3628,"天数")
    t(x+18,3080,"预处理＋条件甲＋"+("方案六＋" if i>1 else "")+"条件乙",25,"left")
    for j,k in enumerate([0,5] if i<2 else [4,9]):
        y=3115+37*j
        line(x+20,y,x+60,y,1.5,c[k] if k!=5 else ink)
        dots(x+40,y,c[k],14)
        t(x+71,y,["标准模式","信号缺失模式"][j],25,"left")
        if i%2==0:
            days=[0,5,8,11,13,15,18] if i==0 else [0,5,8,11,13,15,18,20]
            vals=[[0,28,48,62,74,93,96],[0,36,60,89,109,110,155],[0,33,45,54,61,51,66,79],[0,35,62,86,99,103,130,186]][i+j]
            err=[[0,2,4,7,12,21,18],[0,3,5,13,16,31,30],[0,2,4,5,8,11,18,27],[0,3,6,8,9,20,18,22]][i+j]
            X=x+np.array(days)*[18.65,0,14.5][i]
            Y=b-np.array(vals)*1.36
            a.errorbar(X,Y,yerr=np.array(err)*1.36,color=ink if k==5 else c[k],ecolor=ink,lw=1.05,capsize=4.5,elinewidth=1)
            dots(X[1:],Y[1:],c[k])
        else:
            for n,end in enumerate([18,20,20,23,26,26,29,32,32]):
                days=np.array([0,5,8,11,13,18,20,23,26,29,32])
                days=days[days<=end]
                peak=[[162,300,210,183,252,165,205,79,0],[295,248,186,175,263,190,229,170,166],[73,213,46,0,230,119,149,105,0],[200,290,181,255,199,246,58,197,189]][i-1+j][n]
                Y=peak*(days/end)**1.56 + rng.normal(0,9,len(days))
                Y[0]=0
                Y[-1]=peak
                if peak==0:Y[1:6]=rng.uniform(8,27,5)
                X=x+days*9.1
                Y=b-np.maximum(0,Y)*1.135
                a.plot(X,Y,lw=.9,color=c[k])
                dots(X[1:],Y[1:],c[k],12,"none")
    if i%2==0:
        u=[513,0,1802][i]
        y=[3345,0,3349][i]
        line(u,3312 if i==0 else 3297,u,3378 if i==0 else 3401)
        t(u+19,y,"0.214" if not i else "0.027",19,angle=90,italic=True)
    else:
        for j,(u,y) in enumerate([(39,3425),(77,3330),(97,3301),(117,3270),(143,3218)]):
            t(x+u-6,y,["0.082","不显著","不显著","不显著","不显著"][j] if i==1 else ["0.105","0.024","0.070","0.104","0.027"][j],19,italic=True)
    for v in np.arange(0,[21,41,26,41][i],10 if i%2 else 5):
        u=x+v*[18.65,9.1,14.8,9.1][i]
        line(u,b,u,b+15)
        t(u,b+35,str(v))

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)



