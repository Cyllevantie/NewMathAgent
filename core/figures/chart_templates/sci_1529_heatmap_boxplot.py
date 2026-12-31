# -*- coding: utf-8 -*-
"""多指标配对比较。各组统计量和配对位置从图中估读，用于版式复现。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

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

def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(8)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,8))
    return ["#4e9dc6","#d9797b","#127cba","#df694c","#a16c99","#80b571","#82286b","#439639"]

blue, red, cold, warm, purple, green, plum, leaf = colors()
W,H=2158,2132
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")

def line(x,y,u,v,c="black",w=1.3,z=1):
    ax.plot([x,u],[y,v],color=c,lw=.3*w,solid_capstyle="butt",zorder=z)

def label(x,y,s,size=24,**kw):
    ax.text(x,y,s,ha=kw.pop("ha","center"),va="center",fontsize=size*.3,**kw)

def box(x,a,b,width,fill,edge="black",stroke=1.5):
    ax.add_patch(Rectangle((x-width/2,a),width,b-a,facecolor=fill,edgecolor=edge,lw=.3*stroke,zorder=2))

# 各组以图面纵坐标记录箱体上缘、中位数、下缘及同序配对的样本位置。
panels=[
(101,[155,244,360,450],"指标1","局部系统","子群乙中阳性单元占比（%）",25,120.5,
 [(131,"0.00336"),(282,"0.834")],
 [(347,486,550),(517,554,557),(493,521,555),(535,545,557)],
 [([202,217,288,308,335,384,442,462,516,507,555,552,550],[543,545,487,493,501,509,462,557,550,557,506,557,546],4),
 ([424,449,500,493,521,555,557,536],[328,511,557,545,557,545,557,431],1)]),
(638,[692,782,897,987],"派生指标1","输出端","信号浓度（单位/毫升）",200,124.8,
 [(131,r"$1.53\,\times\,10^{-5}$"),(340,"0.0156")],
 [(537,549,554),(457,490,516),(541,554,555),(416,438,466)],
 [([552,550,547,542,537,534,532,523,520,513,552,538,531,550,545],
   [202,359,378,415,449,463,465,477,485,490,506,523,516,550,546],0),
 ([485,542,552,553,553,554,554,555],[433,376,400,437,541,470,438,462],1)]),
(1204,[1253,1335,1440,1521],"派生指标1","汇集端","信号浓度（单位/毫升）",10000,117.7,
 [(173,r"$7.63\,\times\,10^{-6}$"),(202,"0.00781")],
 [(552,554,555),(381,449,496),(552,553,554),(373,453,476)],
 [([554,553,554,555,554,553,555,555,555,554,553,552,549,547,543],
   [320,315,353,380,386,445,468,490,492,273,384,450,508,515,518],6),
 ([548,549,551,553,554,554,555,555],[313,310,393,436,473,506,469,483],2)]),
(1740,[1789,1870,1974,2055],"派生指标2","汇集端","信号浓度（单位/毫升）",2500,121.9,
 [(233,r"$9.31\,\times\,10^{-10}$"),(131,"0.000122")],
 [(491,507,521),(461,483,495),(477,495,508),(342,389,427)],
 [([557,546,528,524,520,516,514,511,509,506,503,501,498,495,494,491,488,486,481,475,438,465,492,499,503,515,522,530],
   [341,436,413,396,482,507,482,488,497,473,493,468,475,502,498,477,449,480,474,469,382,457,461,465,470,486,513,520],8),
 ([532,518,509,503,492,489,485,483,474,461,438,441,474,500],[317,430,404,316,364,385,351,392,416,202,354,339,435,492],3)]),
(102,[158,252,372,465],"指标3","输入端","子群甲中阳性单元占比（%）",20,129.8,
 [(899,r"$2.5\,\times\,10^{-7}$"),(845,"0.000763")],
 [(1148,1176,1190),(1067,1134,1164),(1166,1204,1222),(1010,1073,1141)],
 [([1258,1239,1219,1207,1196,1191,1189,1185,1182,1180,1179,1176,1173,1171,1167,1164,1155,1149,1133,1099,1078,1033,1118,1141,1167,1174,1188,1196,1209,1244],
   [1233,1151,1170,1163,1083,1131,1098,1098,1169,1177,1127,1162,1181,1167,1051,1160,1135,1103,1098,1077,1000,961,1020,1042,1067,1127,1177,1204,1210,1233],9),
 ([1050,1146,1158,1162,1172,1187,1191,1202,1206,1228,1254,1270,1181,1229],[1011,1079,1073,1001,1125,1010,1263,1140,1216,916,942,1154,1063,1097],0)]),
(636,[692,786,904,997],"指标2","输入端","子群乙中阳性单元占比（%）",10,104.6,
 [(845,"0.638"),(1078,"0.0202")],
 [(1216,1244,1257),(1217,1240,1247),(1240,1249,1256),(1217,1230,1251)],
 [([916,1175,1180,1209,1210,1213,1215,1218,1221,1224,1229,1232,1235,1241,1244,1245,1247,1251,1254,1257,1260,1261,1265,1165,1180,1221,1241,1252,1261],
   [1082,1216,1212,1220,1240,1235,1251,1246,1233,1259,1247,1234,1241,1254,1180,1196,1227,1216,1236,1240,1246,1256,1234,1161,1176,1206,1261,1252,1120],6),
 ([1222,1224,1238,1240,1243,1244,1248,1250,1251,1255,1256,1262,1260,1254],[1229,1217,1110,1219,1258,1160,1231,1252,1140,1226,1189,1259,1251,1221],0)]),
(1206,[1262,1355,1474,1567],"指标4","输入端","子群甲中阳性单元占比（%）",10,118.2,
 [(979,"0.19"),(845,"0.0103")],
 [(1214,1231,1247),(1206,1229,1245),(1225,1239,1245),(1152,1213,1226)],
 [([1207,1209,1211,1212,1214,1216,1218,1221,1223,1225,1228,1231,1233,1234,1237,1240,1244,1248,1250,1254,1256,1095,1120,1138,1213,1235,1249,1263],
   [1152,1182,1161,1115,1234,1246,1225,1240,1222,1213,1232,1247,1231,1192,1217,1244,1219,1235,1242,1253,1248,1167,1240,1221,1144,1048,1254,1246],7),
 ([916,1135,1223,1225,1227,1237,1239,1240,1243,1249,1251,1265,1186,1243],[1220,1225,1239,1220,1202,1223,1108,1212,1233,1159,956,1232,1131,1069],2)]),
(1740,[1796,1889,2006,2100],"指标5","输入端","子群甲中阳性单元占比（%）",10,115.2,
 [(847,"0.262"),(854,"0.00836")],
 [(1167,1184,1206),(1131,1167,1192),(1140,1173,1191),(1089,1133,1194)],
 [([1025,1120,1123,1128,1146,1152,1164,1167,1170,1177,1181,1183,1185,1187,1191,1194,1198,1205,1223,1235,1014,1094,1128,1147,1194,1201,1211,1240],
   [1099,1091,1121,1145,1129,1138,1147,1192,1223,1197,1180,1226,1158,1220,1167,1193,1197,1242,919,1158,1023,1118,1105,1134,1176,1144,1207,1227],8),
 ([1085,1128,1139,1151,1163,1171,1175,1191,1218,1234,1239,1252,1070,1158],[923,1092,1100,1075,1194,1149,1101,1209,1165,1227,1194,1111,1073,1116],0)])
]

for i,(left,xs,title,where,ylabel,step,gap,tests,stats,pairs) in enumerate(panels):
    row=i//4
    top,base,zero=(779,1295,1271.5) if row else (65,581,557.3)
    mid=np.mean(xs)
    label(mid,734 if row else 18,title)
    label(mid,773 if row else 61,where)
    label([16,539,1069,1619,16,555,1127,1658][i],(top+base)/2,ylabel,23,rotation=90)
    line(left,top,left,base)
    for k in range([5,4,4,5,4,5,4,4][i]):
        y=zero-k*gap
        line(left-10,y,left,y)
        label(left-21,y,f"{k*step:,}",ha="right")
    for g,(a,b,squares) in enumerate(pairs):
        x,u=xs[2*g:2*g+2]
        center=(x+u)/2
        line(x-.6*(u-x),base,u+.6*(u-x),base)
        line(center-63,base+46,center+63,base+46)
        label(center,base+71,["甲组","乙组"][g])
        h,p=tests[g]
        line(x,h,x,h+13)
        line(u,h,u,h+13)
        line(x,h,u,h)
        label(center,h-19,p,26 if "$" in p else 24)
        for j,(xx,values) in enumerate([(x,a),(u,b)]):
            line(xx,base,xx,base+9)
            label(xx,base+30,["基线","三周"][j],22)
            q,med,r=stats[2*g+j]
            width=(u-x)*.5
            line(xx,min(values),xx,max(values))
            box(xx,q,r,width,[blue,red][g])
            line(xx-width/2,med,xx+width/2,med,w=2.8,z=3)
            for idx,y in enumerate(values):
                ax.scatter(xx,y,s=19.5,facecolors="white",edgecolors="black",linewidths=.46,
                           marker="s" if idx>=len(values)-squares else "o",zorder=5)
        for y,v in zip(a,b):
            line(x,y,u,v,"#bebebe",1.65,4)

for x,y,s in [(0,12,"a"),(526,12,"b"),(1611,12,"c"),(0,728,"d"),(539,728,"e"),(0,1423,"f"),(1195,1423,"g")]:
    label(x,y,s,32,ha="left",family="DejaVu Sans",weight="bold")

# 对数区图面五数概括，散点按相邻分位数之间的距离分层生成。
lower=[
[(1579,1703,1715,1731,1798),(1638,1662,1691,1716,1897)],
[(1625,1684,1698,1708,1720),(1606,1652,1667,1684,1716)],
[(1626,1686,1698,1709,1724),(1637,1661,1676,1686,1722)],
[(1669,1703,1714,1722,1737),(1586,1676,1695,1708,1774)],
[(1625,1687,1702,1716,1738),(1633,1655,1668,1680,1704)],
[(1585,1696,1710,1740,1805),(1650,1678,1687,1706,1764)],
[(1687,1707,1714,1721,1730),(1623,1676,1689,1693,1745)],
[(1594,1731,1761,1781,1905),(1554,1709,1730,1756,1858)],
[(1656,1736,1753,1770,1824),(1650,1704,1747,1763,1776)],
[(1708,1767,1781,1806,1915),(1662,1743,1763,1769,1797)],
[(1733,1751,1762,1767,1774),(1684,1727,1743,1757,1773)],
[(1714,1769,1786,1865,2002),(1712,1743,1767,1774,1982)],
[(1690,1750,1768,1784,1911),(1657,1727,1752,1765,1777)],
[(1741,1744,1758,1781,1808),(1736,1780,1791,1812,1832)],
[(1742,1752,1761,1767,1781),(1722,1768,1780,1798,1832)]]
rng=np.random.default_rng(9080)

def swarm(x,ys,width,group,right):
    fill=[purple,green][group] if right else ["#549ec5","#e49e9c"][group]
    edge=["#906887","#739471"][group] if right else [cold,warm][group]
    dot=[plum,leaf][group] if right else [cold,"#c03731"][group]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS") or os.environ.get("NMA_FIG_CMAP"):
        fill=matplotlib.colors.to_rgba([purple,green,blue,red][group+(0 if right else 2)],.8)
        if not right:
            dot=edge
    a,q,m,r,b=ys
    line(x,a,x,min(1982,b),edge,1.5)
    for y in (a,b):
        if y>1982: continue
        line(x-width/4,y,x+width/4,y,edge,1.45)
    box(x,q,r,width,fill,edge,1.45)
    line(x-width/2,m,x+width/2,m,edge,1.45,3)
    n=(16,29)[group] if right else (32,14)[group]
    if width<45 and not right:
        n//=2
    quant=np.linspace(0,1,n)
    y=np.interp(quant,[0,.08,.25,.5,.75,.93,1],[a,(a+2*q)/3,q,m,r,(2*r+b)/3,b])
    y=np.clip(y+rng.normal(0,1.4,n),a,b)
    y[0],y[-1]=a,b
    offsets=[]
    for j,v in enumerate(y):
        spread=0 if j in (0,n-1) else (.45 if q<=v<=r else .18)
        target=rng.uniform(-spread,spread)*width
        for dx in sorted(range(-24,25,2), key=lambda t: abs(t-target)):
            if abs(dx)>width/2: continue
            chosen=dx
            if all((dx-u)**2+(v-z)**2>=24 for u,z in offsets):
                break
        offsets.append((chosen,v))
    xx,yy=np.array(offsets).T
    mask=yy<=1982
    ax.scatter(x+xx[mask],yy[mask],s=2.35,c=[dot],edgecolors=edge if right else "black",linewidths=.2,zorder=4)

for right in (False,True):
    left,end,top=(1306,2141,1463) if right else (108,1067,1459)
    line(left,top,left,1982)
    line(left,1982,end,1982)
    label(left-77,1720,"三周相对基线的变化倍数",24,rotation=90)
    for k,t in enumerate(["0.01","0.1","1","10","100","1,000"][:5+right]):
        y=1982-(1982-top)*k/(4+right)
        line(left-10,y,left,y)
        label(left-21,y,t,ha="right")
    if right:
        marks=[(1379,1507,"0.007"),(1476,1605,"0.024"),(1575,1603,"0.0002"),(1674,1652,"0.002"),(1772,1679,"0.027"),(1870,1605,"0.014"),(1968,1686,"0.019"),(2067,1687,"0.033")]
        names=["指标6","指标7","指标8","指标2","指标9","指标10","指标11甲","指标11乙"]
        legends=[(1557,purple,"未达标"),(1739,green,"达标")]
    else:
        marks=[(188,1554,"0.024"),(320,1581,"0.0023"),(453,1599,"0.024"),(586,1553,"0.016"),(718,1551,"0.0002"),(851,1551,"0.007"),(984,1586,"0.008")]
        names=["指标8","指标2","指标12/13","指标14","指标15甲","指标16","指标17"]
        legends=[(470,blue,"甲组"),(561,red,"乙组")]
    for x,c,s in legends:
        box(x,1417,1432,15,c,stroke=.6)
        label(x+22,1424,s,23,ha="left")
    for j,(x,h,p) in enumerate(marks):
        half=24 if right else 15
        line(x-half,h,x+half,h)
        label(x,h-31,p)
        ax.text(x+15,2001,names[j],rotation=45,ha="right",va="top",fontsize=6.6)
        for g,ys in enumerate(lower[j+7*right]):
            xx=x+(g-.5)*(40 if right else 53)
            if not right:
                line(xx,1982,xx,1992)
            swarm(xx,ys,40 if right else (42 if j==6 else 52),g,right)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

