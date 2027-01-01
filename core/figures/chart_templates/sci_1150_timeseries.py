# -*- coding: utf-8 -*-
"""多组分离与重聚时序示意。数值和区间按原图近似读出。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Rectangle, Polygon, FancyArrowPatch, Arc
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
colors = "#efbd55 #d15858 #b35279 #904b7f #6c3f70 #413350 #453987 #2c6993 #1e928f #30b978 #91d83c #bcbec0 #c2d2ec #5c82bf #394e7c #000000 #0073be #1944b6".split()
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
if os.getenv("NMA_FIG_CMAP"):
    cm=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    colors[:6]=list(cm(np.linspace(.85,.08,6)))
    colors[11:15]=list(cm(np.linspace(.96,.13,4)))
K,B,U=colors[-3:]
W,H=1939,2430
s=.45
fig=plt.figure(figsize=(W*s/72,H*s/72))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
def txt(x,y,t,size=21,align="center",color="black",rot=0,bold=False):
    ax.text(x,y,t,fontsize=size*s,ha=align,va="center",color=color,rotation=rot,weight="bold" if bold else "normal",zorder=10)
def line(x,y,c="black",w=1.3,**kwargs):
    ax.plot(x,y,color=c,lw=w*s,solid_capstyle="butt",**kwargs)
def box(x,y,w,h,f="white",e="black",lw=1.4):
    ax.add_patch(Rectangle((x,y),w,h,fc=f,ec=e,lw=s*lw))
def oval(x,y,w,h,f,e="none",lw=1,angle=0):
    ax.add_patch(Ellipse((x,y),w,h,fc=f,ec=e,lw=s*lw,angle=angle))
def poly(p,f="white",e="black",w=1):
    ax.add_patch(Polygon(p,fc=f,ec=e,lw=w*s))
def dot(x,y,c,r=8.5):
    ax.scatter(x,y,s=(2*s*r)**2,c=[c],lw=0,zorder=4)
def keys(x,y,labels,cs,dy=31,col=False,r=7):
    for i,(t,c) in enumerate(zip(labels,cs)):
        dot(x,y+i*dy,c,r)
        txt(x+20,y+i*dy,t,21,"left",c if col else "black")
for ch,x,y in zip('abcdefghijklmnop',[0,898,0,0,0,0,962,1460,0,492,962,1469,0,407,789,1215],[12,12,288,536,808,1122,1122,1122,1595,1595,1595,1595,2034,2034,2034,2034]):
    txt(x,y,ch,31,"left",bold=True)
# 简化活动单元与装置，一律使用矢量图元
def unit(x,y,k=1,blue=False,angle=0,muted=False):
    a=np.deg2rad(angle)
    def pt(i,j):
        return (x+k*(i*np.cos(a)-j*np.sin(a)),y+k*(i*np.sin(a)+j*np.cos(a)))
    e=U if blue else "#c39e92" if muted else "#161616"
    f="#d0dbef" if blue else "#eae6e4" if muted else "white"
    shade="#a6b7d4" if blue else "#dfc6be" if muted else "#bababa"
    ax.add_patch(FancyArrowPatch(pt(11,9),pt(32,-26),connectionstyle="arc3,rad=-.72",arrowstyle="-",lw=3*s*k,color=e))
    ax.add_patch(FancyArrowPatch(pt(11,9),pt(32,-26),connectionstyle="arc3,rad=-.72",arrowstyle="-",lw=1.1*s*k,color=f))
    def disc(i,j,w,h,fill,edge=e):
        oval(*pt(i,j),w*k,h*k,fill,edge,k,angle)
    disc(0,2,40,37,f)
    disc(-11,-4,27,24,f,"none")
    disc(-4,-11,15,16,shade)
    disc(-7,-12,13,13,f,"none")
    disc(-14,9,15,16,shade)
    disc(-16,7,13,14,f,"none")
    disc(-16,-7,3,3,e)
    disc(-24,-3,3,4,e)
    for i in range(3):
        for j in (-1,1):
            line(*zip(pt(-21,-4),pt(-30+i*4,-4+j*(4+i*3))),e,.8*k)
for x in [83.5,372,656]: box(x,49.8,143.5,188.8,e="#231f20",lw=2)
for a in [(125,97),(188,125),(122,162),(184,202,1,True,24),(441,125,1,True,25),(716,106,1,False,-108),(741,174,1,True,24)]: unit(*a)
for x,x2,label in [(238,358,"分离"),(528,648,"重聚"),(1310,1431,"分析")]:
    yy=168 if x>1000 else 150
    ax.arrow(x,yy,x2-x,0,width=.7,head_length=13,head_width=9,length_includes_head=True,color="black")
    txt((x+x2)/2,yy-32,label)
txt(431,27,"第 1、3、5 天")
txt(1068,68,"顶部\n相机")
txt(960,133,"侧面\n相机")
txt(1241,37,"高频信号\n传感器")
def camera(x,y,vertical=False):
    def rect(i,j,w,h,c):
        if vertical: box(x-j-h,y+i,h,w,c,"none")
        else: box(x+i,y+j,w,h,c,"none")
    rect(0,-15,55,31,"#c4c2c1")
    rect(5,-11,22,7,"#afabaa")
    rect(49,-14,13,29,"#aaa8a7")
    rect(61,-10,27,21,"#bbb9b8")
    for i in [61,64,67,70,78,81,87]:
        oval(x if vertical else x+i,y+i if vertical else y,21 if vertical else 7,7 if vertical else 21,"none","#878482")
camera(919,190)
camera(1131,33,True)
line([1191,1236],[108,65],"#303030",10)
line([1191,1223],[108,77],"#b6aa9d",16)
line([1191,1223],[105,76],"#ede5db",7)
oval(1192,107,33,22,"#f3f2f2","#bcbaba",1,44)
for i in range(-2,3):
    for j in range(-2,3):
        if i*i+j*j<7: oval(1192+4*i-2*j,107+3*i+3*j,2.6,2.6,"#debb72")
p=[(1029,138),(1036,229),(1043,237),(1267,237),(1274,229),(1280,138)]
poly(p,"#fafafa","none")
line(*zip(*p),"#656565")
line([1046,1263],[231,231],"#f1e3b3",12,solid_joinstyle="round")
unit(1126,208,.76,angle=155,muted=True)
unit(1187,204,.84,angle=-14,muted=True)
poly([(1455,72),(1528,72),(1569,94),(1569,218),(1528,237),(1455,237)])
box(1455,72,73,165,"#d2d3d4",lw=1)
box(1462,82,58,121,lw=1)
for y in [98,110,122]: line([1462,1520],[y,y],w=.9)
oval(1487,222,9,9,"none","black")
poly([(1614,180),(1628,180),(1628,218),(1640,218),(1649,227),(1594,227),(1605,218),(1614,218)],"#d2d3d4")
box(1546,101,150,86,"#d2d3d4",lw=1)
box(1552,106,138,76,lw=1)
keys(1731,107,["人工观察","轨迹追踪","信号识别"],["black"]*3,26,r=4)
# 每段事件采用相对起点及右侧边界
events=[
["19-21","41-43","5-7 95-97 117 123","18 38-40 161-163"],
["133 137-139","42-44 74 77 99-106 144-146 147-150","7-13 16-18 19-29 31-33 37-39 49 90-92 138-141 185-188","1-3 7-17 32-34 35-38 73-76 87 122-125 208 220-221 222-225"],
["169","13-16 23-25 30-33 71-73 103 221-224 228-230","0-2 6-9 48 54 61 208 223-226 230-234","7 13 16-18 20-22 23-27 28-31 39 58-61 63-69 74 122-125 130 137-141 143-145 148-150 155-157 172-174 177-179 183-186 187-191 211 216-220 235-239"],
["93-97 207-210","0 9 46-48 59-62 135-138","4-6 15 18 43-46 104-106 114-117 127-135 150 160 189-197 204-209 211-214","0 30-33 45-48 49-53 70-76 78-86 94-101 112-114 115-118 119 125 132 134 137-161 162-168 169 175-185 203-205 219-222 224"],
["","14-16 17-20 27 29-31 38 47-50 60-67 71 84-97 112-118 157-164 203-213 217-225","5-9 13 16 19 30-32 37-39 40-42 43-47 48-52 54-58 67-72 83-85 86 89-92 95-100 101-103 106 117 150-157 159-164 207-210","23-26 30 36 39 53-61 68-72 73-76 77-93 94-97 104-111 117-120 124-126 128-133 135-141 151-156 168-170 175-183 184-190 191-193 199-210 211-217 218 220 224-230"],
["146","2-4 8-15 16-22 23-33 34-40 42-47 49-56 74-80 104-116 117-120 125-137 181-187 190-192 193-195 196-203 204-210","0-5 6-8 11-37 38-49 50-57 58-66 67-70 73-79 83 87-96 100-106 108-116 123-126 128-133 135-139 142-146 154-159 168-178 191-196 200-203 204-207 235","0-10 11-31 32-52 57-65 66-78 80-99 102-112 113-119 120-126 127-129 130-132 133-136 137-143 147-165 166-171 172-175 181-190 194-209 211-215 219-221 222-226 235-241"]]
days=[0,1,3,5]
def axes(x,top,right,bottom,ys,yl,xs,xl,ytitle="",xtitle="",offset=80,gap=27):
    line([x,x,right],[top,bottom,bottom])
    for y,t in zip(ys,yl):
        line([x,x+10],[y,y])
        if t!="": txt(x-11,y,t,21,"right")
    for p,t in zip(xs,xl):
        line([p,p],[bottom,bottom-10])
        txt(p,bottom+gap,t,20)
    if ytitle: txt(x-offset,(bottom+top)/2,ytitle,20,rot=90)
    if xtitle: txt((x+right)/2,bottom+60,xtitle)
def curve(xs,ys,c,err=0,lw=4.6,r=8.5,alpha=.3):
    yy=np.array(ys)
    if np.any(err): ax.fill_between(xs,yy-err,yy+err,color=c,alpha=alpha,lw=0)
    line(xs,yy,c,lw)
    dot(xs,yy,c,r)
levels=[[8,13,15,49],[21,41,75,64],[6,62,73,99],[19,106,160,190],[39,137,170,169],[16,181,254,343]]
dist=[[8.65,8.6,8.31,8.29],[9.06,8.6,7.65,7.6],[8.31,7.30,7.32,6.82],[8.21,6.66,5.91,6.02],[8.52,6.61,6.04,5.01],[8.37,5.49,4.27,3.83]]
for i,x in enumerate([118.4,412,730.8,1049.3,1367.8,1690.4]):
    c=colors[i]
    txt(x+5,300,f"组别 {i+1:02}",21,"left")
    line([x,x],[321,499])
    for j,y in enumerate([343.7,388,432,476.5]):
        box(x+8,y-18,241,36,"#efefef","none")
        line([x,x+8],[y,y])
        if not i: txt(x-12,y,days[j],21,"right")
        for segment in events[i][j].split():
            u,*v=map(int,segment.split("-"))
            box(x+8+u,y-13.5,v[0]-u if v else 1.25,27,c,"none")
    xs=x+np.arange(4)*60.7+30.35
    for row,(top,bottom,yt,label,values) in enumerate([(548,743.7,[400,200,0],"交互时间（秒）",levels),(821.7,1017,[10,5,0],"单元间距（厘米）",dist)]):
        axes(x,top,x+243.4,bottom,np.linspace(top,bottom,3),yt if not i else [""]*3,xs,days,label if not i else "","分离时间（天）" if not i and row else "",84,22 if row else 25)
        yy=bottom-np.array(values[i])*(bottom-top)/yt[0]
        err=([[1,1,2,7],[2,5,9,8],[1,8,10,15],[2,12,19,13],[12,16,13,16],[3,16,16,11]],[[7,7,8,9],[10,12,8,14],[3,8,7,9],[4,12,11,13],[6,10,11,10],[4,10,10,6]])[row][i]
        curve(xs,yy,c,err)
        stars=([ [0,0,1],[0,1,1],[2,2,2],[2,2,3],[2,2,2],[3,3,3] ],[[0]*3,[0]*3,[1]*3,[1,2,2],[2,2,3],[2,3,3]])[row][i]
        for j,n in enumerate(stars,1):
            if n: txt(xs[j],yy[j]+(34 if row else -26),"*"*n,25)
    txt(x+24,559,f"$n$ = {[9,8,9,8,8,9][i]}",21,"left")
txt(62,410,"分离时间（天）",20,rot=90)
line([65,65,365],[1149,1137,1137])
line([573,877,877],[1137,1137,1149])
txt(469,1136,"活动模式分类")
for i,x in enumerate([101.6,528.6]):
    txt(x+165,1177,["分离单元与群组单元","群组单元与分离单元"][i])
    xs=np.arange(4)*82.5+x+41.2
    axes(x,1198,x+330,1490,[1245.6,1324.5,1403.3,1482],[150,100,50,0],xs,days,"持续时间（秒）" if not i else "","分离时间（天）",76)
    for j,y in enumerate(([[1479,1337,1289,1232],[1478,1382,1319,1255],[1481,1436,1413,1391],[1473,1463,1454,1447],[1482,1481,1481,1481]],[[1478,1459,1443,1445],[1481,1479,1476,1476],[1481,1479,1479,1482],[1474,1472,1464,1458],[1482,1478,1476,1469]])[i]):
        curve(xs,y,colors[j+6],[[3,21,28,25],[2,23,25,19],[1,9,13,9],[1,3,4,5],[1]*4][j] if not i else ([1,6,18,11] if not j else [1,2,3,3]),alpha=.1)
keys(577,1232,["探测","下穿","接近","正面接触","协同整理"],colors[6:11],31,True)
txt(1193,1145,"高频信号发射")
axes(1051,1193,1344,1488,[1229,1353,1476],[400,200,0],np.arange(1093,1344,50),[0,2,4,6,8,10],"高频信号次数","重聚后时间（分钟）",78,21)
for j,y in enumerate([[1476]*12,[1476,1476,1353,1376,1372,1413,1454,1471,1465,1469,1363,1464],[1476,1476,1286,1286,1285,1312,1328,1326,1353,1338,1343,1370],[1465,1416,1244,1266,1298,1325,1300,1298,1316,1301,1317,1343]]):
    curve(np.arange(1068,1344,25),y,colors[11+j],lw=3,r=7.7)
txt(1255,1217,"分离时间\n（天）",20)
keys(1320,1183,days,colors[11:15],26,r=7.7)
axes(1571,1193,1882,1485,[1193,1290,1386,1485],["3,000","2,000","1,000",0],np.linspace(1571,1882,4),[0,200,400,600],"高频信号次数","交互时间（秒）",100,24)
for j,pts in enumerate([[(1583,1476),(1596,1447),(1617,1482),(1621,1429)],[(1699,1304),(1718,1408),(1724,1291),(1781,1291)],[(1749,1279),(1773,1248),(1785,1270),(1812,1248)],[(1717,1272),(1776,1237),(1819,1231),(1853,1225)]]):
    dot(*zip(*pts),colors[11+j],9)
txt(1860,1337,"分离时间\n（天）",20)
keys(1848,1380,days,colors[11:15],26,r=6.5)
txt(248,1612,"交互反弹的出现")
xs=np.linspace(122.6,366,5)
axes(92.3,1647,397,1918,[1679,1759,1838,1918],[150,100,50,0],xs,[0,1,3,6,12],"交互时间（秒）","分离时间（小时）",77,21)
curve(xs,[1909,1823,1817,1746,1702],K,[5,22,18,35,45],4,8.8,.15)
txt(720,1612,"交互反弹的饱和")
xs=np.linspace(611.5,847,5)
axes(582,1655,877,1917,[1680,1798,1917],[100,50,0],xs,[2,4,6,8,10],"交互时间（秒）","重聚后时间（分钟）",79,20)
for j,(yy,ee) in enumerate([([1827,1826,1832,1868,1896],[31,21,27,21,10]),([1724,1772,1826,1882,1867],[19,20,21,15,15]),([1681,1722,1797,1793,1801],[14,20,19,24,24])]):
    curve(xs,yy,colors[12+j],ee,3,7.6)
txt(784,1684,"分离时间\n（天）",20)
keys(844,1662,days[1:],colors[12:15],26,r=6.5)
def sample(x,y,err,c,pts,width=80,r=8):
    line([x-width/2,x+width/2],[y,y],w=2.3)
    line([x,x],[y-err,y+err],w=2.3)
    for v in [y-err,y+err]: line([x-6,x+6],[v,v],w=2.3)
    dot(*zip(*pts),c,r)
def sig(x,x2,y,t):
    line([x,x2],[y,y])
    txt((x+x2)/2,y-17,t,19 if t=="无显著差异" else 25)
axes(1061,1619,1382,1921,[1670,1796,1921],[500,250,0],[1141,1302],["状态一","状态二"],"交互时间（秒）","",84,22)
sig(1133,1332,1619,"无显著差异")
line([1110,1357],[1965,1965])
txt(1234,1985,"分离（3 天）")
sample(1141,1680,6,colors[1],[(1143,1646),(1154,1649),(1128,1669),(1114,1680),(1126,1687),(1114,1701),(1123,1703),(1149,1688),(1156,1683),(1161,1678),(1165,1700)],r=8.4)
sample(1302,1707,11,K,[(1268,1704),(1274,1714),(1280,1689),(1297,1700),(1304,1681),(1335,1667),(1328,1751),(1341,1750)],r=8.4)
axes(1592,1634,1905,1920,[1634,1729,1825,1920],[150,100,50,0],[1670,1826],["群组\n共处","分离\n（3 天）"],"与静态对象的\n交互时间（秒）","",92,36)
sig(1658,1857,1619,"无显著差异")
sample(1670,1708,17,K,[(1637,1740),(1653,1684),(1660,1656),(1674,1675),(1675,1751),(1690,1666),(1690,1789),(1702,1704)])
sample(1826,1737,20,B,[(1788,1843),(1791,1679),(1797,1744),(1824,1739),(1829,1735),(1832,1763),(1848,1651),(1860,1741)])
for j,x in enumerate([94,492.6]):
    txt(x+125,2048,["高架十字通道测试","开放区域测试"][j])
    xs=np.linspace(x+29.7,x+208,4)
    axes(x,2077,x+240,2363,[2077,2172,2268,2363] if not j else [2077,2221,2363],[150,100,50,0] if not j else [200,100,0],xs,days,["开放通道时间（秒）","中心区域时间（秒）"][j],"分离时间（天）",79,21)
    curve(xs,[[2212,2217,2246,2231],[2149,2187,2220,2226]][j],B,[[21,30,27,22],[10,10,11,10]][j],4,8.3)
    curve(xs,[[2216,2249,2243,2222],[2171,2181,2208,2201]][j],K,[[15,27,28,30],[15,17,17,22]][j],4,8.3,.15)
    keys([127,521][j],[2113,2300][j],["群组共处","分离"],[K,B],32,True,6.6)
    t=[2207,2195][j]
    line([x+219,x+229,x+229,x+219],[t,t,t+37,t+37],w=1.9)
    txt(x+257,t+52,"不显著",18)
axes(875,2071,1156,2363,[2118,2235,2351],[100,50,0],[922,1015,1109],["群组\n共处","分离\n（1 小时）","受限\n（1 小时）"],"交互时间（秒）","",74,36)
sig(910,1007,2088,"**")
sig(1016,1113,2065,"*")
sample(922,2338,6,K,[(899,2339),(904,2352),(919,2349),(935,2342),(943,2310)],47,8.3)
sample(1015,2212,32,B,[(1030,2085),(1030,2166),(1004,2213),(1011,2241),(996,2257),(1033,2312)],47,8.3)
sample(1109,2298,19,colors[8],[(1126,2225),(1092,2238),(1092,2275),(1094,2338),(1098,2334),(1106,2339),(1128,2334)],47,8.3)
# 三通道装置
for j,(x,y,a) in enumerate([(1393,2251,120),(1295,2251,-118),(1344,2162,0)]):
    def tr(u,v):
        ang=np.radians(a)
        return x+u*np.cos(ang)-v*np.sin(ang),y+u*np.sin(ang)+v*np.cos(ang)
    line(*zip(*(tr(u,v) for u,v in [(-11,39),(-34,39),(-34,-36),(34,-36),(34,39),(11,39)])),w=1.7)
    ax.add_patch(Ellipse((x,y),40,40,fill=False,ls="--",lw=1.2*s))
for x,y,t in [(1344,2105,"区 3"),(1234,2283,"区 1"),(1457,2276,"区 0")]: txt(x,y,t)
line([1352,1394],[2166,2166],w=1)
line([1283,1253],[2247,2201],w=1)
for x,y,a in [(1410,2142,19),(1411,2184,55),(1452,2171,19),(1241,2191,164)]: unit(x,y,.74,angle=a)
axes(1614,2067,1755,2362,[2126,2244,2362],[60,30,0],[1655,1695,1735],["","",""],"区域停留时间（%）","",65)
line([1777,1918],[2362,2362])
keys(1656,2074,["区 0","区 1","区 3"],[K,colors[8],B],32,r=7.8)
for j,(x,y,e,pts) in enumerate([(1655,2262,10,[(1645,2224),(1646,2241),(1648,2277),(1654,2285),(1657,2264),(1665,2281)]),(1695,2267,6,[(1685,2252),(1689,2253),(1686,2259),(1686,2273),(1693,2275),(1686,2290)]),(1735,2247,11,[(1725,2235),(1733,2221),(1733,2275),(1749,2285),(1749,2219),(1751,2249)]),(1796,2301,11,[(1788,2259),(1783,2292),(1789,2293),(1793,2321),(1799,2308),(1799,2335)]),(1836,2292,8,[(1824,2314),(1827,2292),(1829,2286),(1830,2276),(1834,2269),(1843,2318)]),(1877,2141,15,[(1863,2194),(1861,2153),(1869,2097),(1886,2103),(1877,2132),(1890,2166)])]):
    if j>=3: line([x,x],[2352,2362])
    sample(x,y,e,[K,colors[8],B][j%3],pts,32,7.7)
txt(1878,2075,"**",25)
txt(1695,2396,"群组\n共处")
txt(1836,2396,"分离\n（3 天）")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.02,facecolor="#FFFFFF")
plt.close(fig)
