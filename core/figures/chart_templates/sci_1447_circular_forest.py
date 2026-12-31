# -*- coding: utf-8 -*-
"""分组边际效应和因素共现网络。区间及边权按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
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

def _resolve_colors():
    colors = ["#b8c6e9","#9c84a6","#fce391","#de9d7f","#f3c1ba"]
    fills = ["#cfd9f2","#bcadc2","#fdeeb7","#eabdaa","#f8d5d1"]
    cmap = os.environ.get("NMA_FIG_CMAP","").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        colors = [p[i%len(p)] for i in range(5)]
    elif cmap:
        colors = plt.get_cmap(cmap)(np.linspace(.05,.95,5))
    else:
        return colors, fills
    return colors, [.32+.68*np.array(matplotlib.colors.to_rgb(c)) for c in colors]

colors, fills = _resolve_colors()
fig = plt.figure(figsize=(2166/120,1804/120), dpi=120)
ax = fig.add_axes([0,0,1,1],xlim=(0,2166),ylim=(1804,0))
ax.set_axis_off()

def label(x,y,s,size=24,align="center",**kw):
    ax.text(x,y,s,fontsize=.6*size,ha=align,va="center",linespacing=1.1,zorder=8,**kw)

def line(x1,y1,x2,y2,w,color="#404040",**kw):
    ax.plot([x1,x2],[y1,y2],lw=.6*w,color=color,solid_capstyle="butt",**kw)

def disc(x,y,r,c):
    ax.add_patch(Circle((x,y),r,facecolor=c,edgecolor="#d1d1d1",lw=1.15,zorder=5))

# 两层区间端点、中心点、有效样本量。横向读图坐标以各面板零线为基准换算。
intervals = [
[(817,830,844,859,873,30),(406,425,445,466,486,23),(749,768,787,808,827,27),
 (748,763,775,789,802,30),(686,700,715,730,745,23),(617,635,655,674,691,24),
 (654,674,695,715,734,18),(558,580,603,627,651,16),(625,649,671,694,716,28),
 (609,631,651,669,689,31),(675,689,701,714,726,27),(659,670,682,694,705,29),
 (632,646,660,673,688,29)],
[(1357,1371,1387,1403,1420,16),(1063,1084,1105,1128,1148,10),(1377,1398,1420,1442,1465,14),
 (1386,1399,1412,1426,1439,17),(1247,1261,1278,1294,1309,12),(1214,1235,1258,1282,1304,13),
 (1244,1262,1279,1295,1313,11),(1180,1200,1222,1242,1262,7),(1244,1268,1290,1314,1341,15),
 (1194,1212,1232,1251,1269,17),(1294,1304,1315,1326,1335,15),(1263,1276,1289,1303,1316,16),
 (1250,1264,1278,1292,1305,17)],
[(1976,2006,2035,2065,2094,10),(1579,1619,1660,1703,1745,9),(1895,1941,1986,2031,2074,9),
 (1860,1895,1928,1961,1995,9),(1923,1957,1991,2025,2065,7),(1825,1859,1894,1930,1966,9),
 (1870,1922,1972,2020,2065,6),(1743,1789,1837,1883,1928,7),(1763,1818,1872,1924,1975,9),
 (1833,1884,1935,1984,2029,10),(1843,1880,1913,1947,1981,9),(1837,1867,1894,1922,1947,9),
 (1776,1819,1858,1898,1936,8)]]
factors = ["建成区覆盖率","到达服务点耗时（对数）","背景区覆盖率","空间异质性","系统多样性完整度指数","作业区覆盖率","设备密度（对数）","社会脆弱性","温度变化","降水变化","限制区覆盖率","作业区扩张","背景区缩减"]
titles = ["全部观测事件 ($n$ = 31)","跨系统事件（间接传递）($n$ = 17)","跨系统事件（直接传递）($n$ = 10)"]
for k,rows in enumerate(intervals):
    left = 339+606.75*k
    zero = 679+607*k
    label(left,13,"abc"[k],32,"left",weight="black",family="DejaVu Sans")
    label(left+295,26,titles[k])
    for j,(a,b,m,c,d,n) in enumerate(rows):
        y = 105.5+j*48.52
        group = [0,0,1,1,1,1,2,2,3,3,4,4,4][j]
        ax.add_patch(Rectangle((left,y-23.6),590.3,47.2,fc=fills[group],ec="none"))
        if k==0:
            line(330.5,y,339,y,1.2,"black")
            label(321,y,factors[j],24,"right")
        line(a,y,d,y,3.5)
        line(b,y,c,y,8)
        ax.add_patch(Circle((m,y),9.45,fc="#333333",ec="none",zorder=4))
        label(left+562,y-1,f"({n})",23)
    line(zero,743.5,zero,50,3.5,"#4c4c4c",ls=(0,(5,4.9)),zorder=1.8)
    line(left,743.5,left+590.3,743.5,1.25,"black")
    for i,s in enumerate(["−1.0","−0.5","0","0.5"]):
        x=zero+(i-2)*156.6
        line(x,743.5,x,752,1.2,"black")
        label(x,773,s)
label(1241,814,"各观测事件的平均边际效应量（对数优势比）")

# 从正上方开始顺时针编号，稀疏下三角中的每一项是 邻点编号:共现次数。
graphs = [
["","0:1","0:1 1:1","0:6 1:2 2:3","2:1 3:1","0:1 2:1 3:4 4:1",
 "0:1 2:1 3:5 4:1 5:3","0:2 2:1 3:4 5:2 6:2","0:4 1:1 2:1 3:6 4:1 5:3 6:4 7:2",
 "0:4 1:1 2:1 3:5 4:1 5:2 6:3 7:2 8:3","0:2 3:4 5:1 6:1 7:2 8:1 9:1",
 "0:2 1:1 3:5 5:1 6:2 7:1 8:1 9:3 10:1","0:4 2:3 3:11 4:1 5:2 6:6 7:5 8:9 9:4 10:2 11:2",
 "12:1","7:1 8:1 12:1","0:4 2:2 3:12 5:3 6:4 7:3 8:5 9:3 10:3 11:2 12:8"],
["","0:1","0:1","0:3 2:2","0:1 3:1","3:2 4:1","0:1 3:4 4:1 5:2",
 "0:1 2:1 3:2 4:1 5:2 6:2","0:2 2:1 3:5 4:1 5:1 6:3 7:2","0:2 2:1 3:3 4:1 5:1 6:2 8:2",
 "3:1 6:1 7:1 9:1","0:1 3:3 5:1 6:2 8:1 9:2","0:2 2:2 3:8 4:1 5:1 6:4 7:3 8:7 9:3 10:1 11:1",
 "","","0:1 2:1 3:5 5:1 6:1 7:1 8:3 9:2 11:1 12:5"],
["","0:1","","0:2 1:2","","3:1","","3:1","0:1 1:1 3:1 6:1 7:1","0:1 1:1 3:1 8:1",
 "0:1 3:1","0:1 1:1 3:2 10:1","0:1 3:1 7:1 8:1 10:1 11:1","","7:1 8:1 12:1",
 "0:1 1:1 3:3 5:1 6:1 7:1 8:1 10:1 11:1 12:1"]]
names=["系统多样性","作业区\n扩张","作业区","建成区","建成区\n扩张","温度变化","降水变化","背景区\n缩减","背景区","限制区\n覆盖率","社会\n脆弱性","设备密度","空间\n异质性","资源开采","资源采集","服务\n可达性"]
groups=[1,4,1,0,4,3,3,4,1,4,2,2,1,4,4,0]
radii=[[25,15,20,37.5,8,22,26,23,32,23,17,22,34,8,8,33.5],
       [24,8,24,38,17,23.5,24,24,35,26,17,23.5,38,8,8,32],
       [27,27,8,38,8,21,21,27,31,21,21,27,27,21,21,35]]
for k,(cx,cy,rx,ry) in enumerate([(366,1193,303,279.4),(1092,1195,303.7,281),(1818,1197,303.7,283)]):
    label([0,726,1454][k],885,"def"[k],32,"left",weight="black",family="DejaVu Sans")
    t=np.arange(16)*np.pi/8
    xy=np.column_stack([cx+rx*np.sin(t),cy-ry*np.cos(t)])
    for i,row in enumerate(graphs[k]):
        for pair in row.split():
            j,w=map(int,pair.split(":"))
            strength=(w-1)/[11,7,2][k]
            darkness = [[24,32,40,48,58,71,82,95,108,123,138,153],[24,36,51,66,84,105,128,153],[30,79,153]][k][w-1]
            line(*xy[i],*xy[j],2.65+strength*[15.5,15.4,7.5][k],str(1-darkness/255))
    for i,(x,y) in enumerate(xy):
        disc(x,y,radii[k][i],.44+.56*np.array(matplotlib.colors.to_rgb(colors[groups[i]])))
        label(x,y,names[i],20)
label(150,1604,"出现次数",24,"right")
for x,r,n in [(174,8,1),(259,21.6,5),(360,28,10),(490,33.5,15),(632,37.5,20),
              (912,8,0),(991,17,1),(1086,28,5),(1207,36,10),(1643,8,0),(1727,21,1),(1826,27,2),(1943,34.5,4)]:
    disc(x,1604,r,"white")
    label(x+r+12,1604,str(n),24,"left")
label(326,1696,"共现次数",24,"right")
for x,n,w,v in [(342,1,2.7,176),(419,5,8,115),(496,10,15,33),(986,2,5,153),(1063,4,9,102),(1140,6,13.5,51),
                (1712,1,2.7,160),(1789,2,6.3,78),(1866,3,10,0)]:
    line(x,1696,x+32,1696,w,str(v/255))
    label(x+44,1696,str(n),24,"left")
label(418,1776,"因素类型",24,"right")
for x,c,s in zip([435.5,664,1028.5,1329,1635],colors,["观测条件","系统空间结构","社会经济","气候变化","土地利用强度"]):
    ax.add_patch(Rectangle((x,1749.5),54.5,54.5,fc=c,ec="none"))
    label(x+67,1777,s,24,"left")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

