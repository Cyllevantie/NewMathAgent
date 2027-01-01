# -*- coding: utf-8 -*-
"""三联指标统计图。分布轮廓和散点均按图估读，供版式演示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Rectangle
from scipy.interpolate import CubicSpline

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
                                  "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def _resolve_colors():
    colors = ["#CCCCE3", "#EECACD", "#E39CA5", "#D5D6E5", "#F2E6E7",
              "#E5E5E5", "#CB9A9F", "#878787", "#414141"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in [0,1,2,0,1,3,2,4,5]]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[3:7] = cmap([.22,.55,.83,.7])
    return colors

W, H = 2566, 917
c = _resolve_colors()
fig = plt.figure(figsize=((W-48)/240, (H-48)/240), dpi=240)
a = fig.add_axes([0,0,1,1], xlim=(24,W-24), ylim=(H-24,24))
a.axis("off")

def label(x, y, text, size=36, align="center", bold=False, rot=0):
    style = dict(fontfamily="Arial") if text.isascii() else {}
    a.text(x, y, text, ha=align, va="center", fontsize=size*.3,
           weight="bold" if bold else "normal", rotation=rot, **style)

def line(x, y, width=3.4, color="black"):
    a.plot(x, y, lw=width*.3, color=color, solid_capstyle="butt")

for x, letter in zip([94,932,1715], "EFG"):
    label(x,103,letter,62,bold=True)

# E  两级计数和分项构成
for i,(x,y,count) in enumerate([(348,209,3038),(702,206,3106),(347,421,41594),(701,418,29165)]):
    a.add_patch(Ellipse((x,y),299,126,fc=c[int(i>0)],ec="none"))
    label(x,y-100,f"指标 {i+1:02d}",43)
    label(x,y-4,str(count),45)
line([564,245,245,827,827],[443,555,747,747,450])
for i,pct in enumerate([9.6,28.5,61.9]):
    y = 589+60.8*i
    w = 29165*pct/100*.0294
    a.add_patch(Rectangle((271.5,y-27.5),w,55,fc=c[2],ec="none"))
    label(230,y,f"类别 {i+1:02d}",31,"right")
    label(271.5+w/2,y,f"{pct}%",33,bold=True)
for j in range(4):
    label(273+147*j,773,str(j*5000),39)
label(552,815,"指标 04 数量",41)

# F  用平滑样条重绘密度曲线，节点为估读的横纵坐标。
def profile(nodes):
    u,v = np.array(nodes).T
    x = np.linspace(1062,1629,1100)
    f = CubicSpline((u-1062)/5.67,(701-v)/7450)
    return x,701-7450*np.maximum(0,f((x-1062)/5.67))

profiles = [profile(points) for points in [
    [(1062,685),(1066,664),(1070,630),(1080,445),(1090,225),(1100,134),(1110,194),
     (1120,290),(1131,364),(1143,450),(1157,545),(1171,582),(1188,603),
     (1209,641),(1223,665),(1240,671),(1255,672),(1276,666),(1294,674),
     (1308,678),(1331,695),(1353,692),(1368,696),(1394,693),(1424,697),
     (1453,698),(1476,696),(1499,700),(1528,699),(1551,697),(1583,700),(1629,701)],
    [(1062,701),(1075,701),(1085,700),(1097,688),(1110,603),(1120,493),(1130,369),
     (1140,299),(1148,288),(1159,296),(1175,342),(1189,393),(1202,458),
     (1216,565),(1229,613),(1245,635),(1263,663),(1280,661),(1294,664),
     (1308,666),(1324,675),(1351,682),(1375,682),(1396,685),(1415,696),
     (1432,694),(1448,694),(1477,691),(1502,695),(1528,691),(1564,696),(1629,700)],
    [(1062,701),(1088,700),(1100,698),(1120,680),(1140,620),(1156,553),(1180,495),
     (1205,482),(1231,476),(1247,486),(1267,524),(1290,562),(1311,582),
     (1332,602),(1355,613),(1380,641),(1410,664),(1440,671),(1476,680),
     (1500,687),(1532,688),(1564,691),(1596,696),(1629,699)],
    [(1062,701),(1088,701),(1100,699),(1125,676),(1145,626),(1167,553),(1192,486),
     (1217,460),(1239,472),(1260,513),(1280,554),(1304,578),(1323,599),
     (1347,624),(1367,639),(1387,651),(1419,676),(1446,680),(1474,683),
     (1499,688),(1537,691),(1578,692),(1605,694),(1629,698)]
]]
for k,alpha in [(0,.28),(1,1),(2,.70),(3,.36)]:
    x,y = profiles[k]
    a.fill_between(x,y,701,color=c[[5,3,4,6][k]],alpha=alpha,lw=0)
for x,y in profiles:
    line(x,y,3.2)
for i in range(7):
    y = 701-74.5*i
    line([1045,1051],[y,y],7)
    label(1043,y-4,f"{i/100:.2f}",40,"right")
for i in range(5):
    x = 1062+141.75*i
    line([x-3.5,x+3.5],[732,732],6)
    label(x,760,str(i*25),40)
label(922,440,"概率密度",40,rot=90)
label(1373,803,"样本间变异程度（%）",42)
for i,title in enumerate(["指标 01","指标 02","流程变异"]):
    y=254+50*i
    a.add_patch(Rectangle((1314,y-17),34,34,fc=c[3+i],ec="none"))
    label(1362,y,title,33,"left")
for x,y,s,x1,y1,x2,y2 in [
    (1155,171,"变异系数中位数 = 8%",1105,257,1173,189),
    (1238,435,"变异系数中位数 = 19%",1189,392,1250,418),
    (1310,507,"变异系数中位数 = 35%",1294,569,1339,524),
    (1361,542,"工况 01",1312,603,1357,558),
    (1362,576,"基准",1353,621,1380,594)]:
    line([x1,x2],[y1,y2],1.65)
    label(x,y,s,29,"left")

# G  散点中心分行录入，转换为图中两种测量尺度。
centers = [
(2457,162),(2357,302),(2376,301),(2385,296),(2397,297),(2328,318),(2422,327),
(2424,325),(2448,332),(2370,338),(2397,347),(2420,345),(2237,346),(2388,355),
(2289,359),(2456,360),(2437,374),(2320,369),(2335,376),(2337,388),(2341,383),
(2351,382),(2375,377),(2383,388),(2374,386),(2415,390),(2432,390),(2235,392),
(2270,395),(2370,405),(2387,416),(2322,417),(2323,420),(2353,417),(2369,420),
(2422,423),(2161,416),(2253,431),(2257,438),(2299,435),(2355,434),(2359,442),
(2378,439),(2399,439),(2389,447),(2168,440),(2190,446),(2173,456),(2190,455),
(2320,460),(2340,453),(2367,465),(2395,462),(2420,458),(2204,466),(2224,469),
(2259,470),(2269,465),(2281,475),(2290,475),(2301,469),(2295,484),(2287,481),
(2330,466),(2342,468),(2379,478),(2390,478),(2403,480),(2343,493),(2348,488),
(2376,489),(2388,499),(2277,506),(2264,491),(2242,491),(2233,481),(2219,485),
(2212,477),(2204,485),(2210,492),(2220,493),(2231,501),(2201,506),(2215,510),
(2225,518),(2252,521),(2264,512),(2261,534),(2249,541),(2177,489),(2165,497),
(2155,510),(2128,510),(2113,517),(2105,507),(2118,534),(2138,530),(2127,545),
(2143,540),(2166,549),(2177,525),(2187,526),(2199,532),(2207,538),(2216,526),
(2227,531),(2208,555),(2218,567),(2258,618),(2173,568),(2176,571),(2160,589),
(2144,598),(2131,604),(2139,575),(2160,567),(2121,575),(2106,575),(2101,572),
(2125,559),(2131,556),(2089,563),(2078,595),(2074,542),(2055,537),(2051,575),
(2050,591),(2020,557),(2009,581),(2015,624),(1955,585),(1928,605),(1932,613),(1917,639)]
X,Y = np.array(centers).T
g = fig.add_axes([(1892-24)/(W-48),(H-724)/(H-48),590/(W-48),562/(H-48)])
g.set_xlim((1892-1930)/228+11,(2482-1930)/228+11)
g.set_ylim((690-700)/653,(690-138)/653)
u = np.linspace(1917,2457,150)
v = 651-(u-1917)*.532
half = np.sqrt(10**2+(.068*(u-2240))**2)
g.fill_between(11+(u-1930)/228,(690-v-half)/653,(690-v+half)/653,color=c[7],alpha=.16,lw=0)
g.scatter(11+(X-1930)/228,(690-Y)/653,s=31,linewidths=1.45,
          facecolors=matplotlib.colors.to_rgba(c[7],.15),
          edgecolors=matplotlib.colors.to_rgba(c[7],.48))
g.plot(11+(u-1930)/228,(690-v)/653,lw=1.9,color=c[8],alpha=.93,solid_capstyle="butt")
g.set_xticks(np.arange(11,13.1,.5))
g.set_yticks(np.arange(0,.81,.2))
g.tick_params(length=2.1,width=2.1,labelsize=11.6,pad=1.65)
for t in g.get_xticklabels()+g.get_yticklabels():
    t.set_fontfamily("Arial")
for spine in g.spines.values():
    spine.set_color("#292929")
    spine.set_linewidth(1.08)
g.text(11.06,.54,"$P$ < 2.2e−16",fontsize=10,fontfamily="Arial")
g.text(11.06,.474,"$\\tau$ = 0.63",fontsize=10,fontfamily="Arial")
label(2205,105,"指标 05   测点 183",39)
label(1741,431,"定向测量结果",35,rot=90)
label(1787,431,"（低值与高值之比）",35,rot=90)
label(2180,772,"全范围测量结果（以 2 为底的对数）",35)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

