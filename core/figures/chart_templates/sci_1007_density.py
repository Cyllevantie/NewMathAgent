# -*- coding: utf-8 -*-
"""分组频数与核密度示意图。曲线节点及频数按参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import CubicSpline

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
    colors = ["#818181", "#83bad7", "#1482be", "#eebdc8", "#ff6bce", "#ff3232", "#ff8b00", "#188fff"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[:6] = list(cmap(np.linspace(.06, .92, 6)))
    return colors


W, H, dpi = 1807, 2536, 180
fig = plt.figure(figsize=(W/dpi, H/dpi))
colors = _resolve_colors()


def label(x, y, s, size=26, align="center", **kw):
    fig.text(x/W, 1-y/H, s, ha=align, va="center", fontsize=size*72/dpi, **kw)


def key(x, y, names, indices, alpha):
    for i, (name, idx) in enumerate(zip(names, indices)):
        cy = y+40.5*i
        fig.add_artist(Rectangle((x/W, 1-(cy+11.5)/H), 23/W, 23/H,
                                 transform=fig.transFigure, facecolor=matplotlib.colors.to_rgba(colors[idx], alpha),
                                 edgecolor="#606060" if idx >= 6 else "none", linewidth=.34))
        label(x+40, cy, name, 23, "left")


def curve(ax, nodes, idx, ridge=False):
    # 横向位置和相对于零线的高度均使用同一版面单位。
    px, py = np.array(nodes).T
    x = np.linspace(px[0], px[-1], 1050)
    y = np.maximum(0, CubicSpline(px, py, bc_type="clamped")(x))
    ax.fill_between(x, y, color=colors[idx], alpha=.55 if ridge else .5, lw=0, zorder=1)
    ax.plot(x, y, color=colors[idx], alpha=.55 if ridge else 1, lw=.7 if ridge else 1.48, zorder=1)


label(1, 13, "a", 39, "left", weight="bold", family="DejaVu Sans")
label(928, 22, "优化过程中各轮匹配评分的核密度估计")
label(116, 342, "概率密度", rotation=90)
label(928, 723, "根据匹配评分估算的综合指标值（标准单位）")
key(1331, 26, ["初始样本集"]+[f"第 {i} 轮迭代" for i in [1,5,15,30,50]], range(6), .55)
ridges = [
    [(670,0),(785,4),(890,15),(989,33),(1080,63),(1120,65),(1200,46),(1290,23),(1380,7),(1510,0)],
    [(760,0),(874,6),(990,32),(1100,65),(1160,59),(1250,32),(1320,14),(1420,4),(1540,0)],
    [(735,0),(848,4),(934,18),(1000,36),(1088,69),(1158,57),(1240,27),(1330,9),(1480,0)],
    [(700,0),(822,6),(920,31),(995,59),(1047,70),(1117,51),(1160,33),(1230,16),(1300,6),(1410,0)],
    [(552,0),(677,2),(754,16),(810,39),(860,64),(898,86),(937,66),(989,42),(1042,23),(1100,14),(1150,6),(1290,0)],
    [(625,0),(670,1),(690,3),(699,17),(707,84),(715,256),(722,443),(726,482),(730,450),(739,234),(746,102),(751,83),(758,104),(765,118),(774,81),(783,30),(795,14),(813,4),(850,1),(958,0)]
]
second = [
    [(567,0),(740,1),(856,12),(920,28),(1000,56),(1070,59),(1140,44),(1200,25),(1270,10),(1360,2),(1450,0)],
    [(580,0),(720,5),(795,16),(858,44),(934,73),(1005,62),(1100,19),(1180,5),(1280,0)],
    [(438,0),(553,2),(645,14),(718,44),(781,72),(827,71),(884,54),(928,31),(987,13),(1060,3),(1170,0)],
    [(330,0),(464,2),(551,18),(619,50),(697,70),(760,57),(836,26),(915,8),(1010,1),(1100,0)]
]
for row, (zero, name, series) in enumerate([(533,"方案一",ridges),(641,"方案二",second)]):
    height = 100 if row else 490
    ax = fig.add_axes([286/W,1-zero/H,1284/W,height/H])
    ax.set(xlim=(286,1570), ylim=(0,height), yticks=[], xticks=[])
    ax.spines[["top","right","left"]].set_visible(False)
    ax.spines["bottom"].set_linewidth(.8 if row else 1.45)
    ax.plot([277,286],[0,0],color="black",lw=.55,clip_on=False)
    label(262,zero,name,26,"right")
    for j, nodes in enumerate(series):
        curve(ax,nodes,j,True)
    if row:
        ticks = np.arange(-12,-2,2)
        ax.set_xticks(469.8+122.2*(ticks+12),[f"−{-t}" for t in ticks])
        ax.tick_params(length=4,width=.55,labelsize=9.4,pad=4)

label(1,836,"b",39,"left",weight="bold",family="DejaVu Sans")
titles = ["属性一的计数分布","属性二的计数分布","指标三的分布（核密度估计）","指标四的分布（核密度估计）","综合适配评分","匹配评分分布（核密度估计）"]
units = ["属性一的数量","属性二的数量","指标三（标准单位）","指标四","评分","匹配评分（标准单位）"]
bars = [
    [[12,72,236,341,218,92,28,3,1],[50,171,379,314,79,9,1,0,0]],
    [[1,2,5,21,42,125,180,270,275,279,165,71,38,16,7,1,1],[1,1,1,20,65,202,379,356,244,161,66,5,0,0,0,0,0]]
]
# 各面板独立估计峰位、肩峰、尾部和基线起伏。
distributions = [
    [
        [(81,0),(130,2),(167,12),(201,50),(242,107),(273,133),(300,221),(317,262),(339,245),(365,196),(399,130),(425,91),(451,53),(482,28),(523,13),(555,10),(605,2),(662,2),(748,0),(792,2),(848,0)],
        [(84,0),(111,2),(133,11),(149,21),(167,66),(185,149),(201,250),(214,321),(226,343),(242,378),(253,371),(264,337),(278,251),(296,168),(314,88),(326,51),(338,37),(352,25),(366,19),(382,10),(399,6),(413,1),(429,0)]
    ],
    [
        [(1006,0),(1090,1),(1176,5),(1200,12),(1232,27),(1264,65),(1288,104),(1317,181),(1342,232),(1362,271),(1382,293),(1402,270),(1434,206),(1465,114),(1487,75),(1511,44),(1533,22),(1570,8),(1599,3),(1642,2),(1768,0)],
        [(1005,0),(1083,1),(1118,9),(1143,15),(1170,29),(1204,51),(1227,101),(1246,147),(1266,192),(1288,229),(1306,298),(1330,378),(1351,312),(1372,239),(1392,141),(1418,55),(1441,21),(1477,2),(1510,0)]
    ],
    [
        [(84,0),(151,1),(211,2),(259,1),(302,2),(369,0),(428,4),(478,6),(513,4),(555,5),(592,16),(624,58),(647,96),(670,164),(686,209),(700,225),(715,227),(731,191),(755,102),(781,31),(798,7),(827,0)],
        [(165,0),(202,1),(241,1),(353,0),(445,0),(481,2),(504,6),(518,5),(533,6),(552,3),(570,5),(586,2),(608,0),(634,2),(652,5),(667,15),(682,29),(699,65),(710,104),(723,181),(739,266),(750,351),(758,379),(768,353),(778,276),(791,123),(805,43),(823,6),(848,0)]
    ],
    [
        [(1005,0),(1015,4),(1022,39),(1030,146),(1035,203),(1040,186),(1047,108),(1054,17),(1063,2),(1076,0),(1085,0),(1096,0),(1110,0),(1145,0),(1215,0),(1325,0),(1401,1),(1479,0),(1512,10),(1532,32),(1548,63),(1561,88),(1583,183),(1607,287),(1622,371),(1631,365),(1640,345),(1650,306),(1662,270),(1679,148),(1695,94),(1709,52),(1729,13),(1750,2),(1768,0)],
        [(1005,0),(1012,19),(1019,82),(1025,192),(1031,326),(1037,378),(1042,332),(1049,194),(1056,78),(1064,11),(1075,1),(1085,0),(1096,0),(1120,0),(1190,0),(1300,0),(1388,0),(1458,1),(1491,14),(1512,51),(1536,141),(1554,224),(1579,310),(1594,291),(1608,252),(1621,173),(1636,110),(1648,92),(1661,81),(1680,29),(1696,7),(1724,0)]
    ]
]
ticksets = [
    (106.5,89.8,range(9)), (1016.6,46.25,range(17)),
    (81.6,101.4,[f"{v:,}" for v in range(300,1100,100)]),
    (970,112.95,["−2",0,2,4,6,8,10,12]),
    (49,103.33,["0"]+[f"{v/2:.1f}" for v in range(1,9)]),
    (1036.5,116,range(0,14,2))
]
for i,(start,step,ticks) in enumerate(ticksets):
    left = [46,967][i%2]
    bottom = [1278,1861.5,2439][i//2]
    ax = fig.add_axes([left/W,1-bottom/H,839.5/W,397.5/H])
    ax.set(xlim=(left,left+839.5),ylim=(0,397.5),yticks=[])
    for spine in ax.spines.values():
        spine.set_linewidth(.7)
    positions = start + np.arange(len(ticks))*step
    ax.set_xticks(positions, ticks)
    ax.tick_params(length=4.7,width=.56,labelsize=9.4,pad=5)
    label(left+419.75,bottom-428,titles[i])
    label(left+419.75,bottom+86,units[i])
    label(left-33,bottom-198.75,"频数" if i<2 else "概率密度",rotation=90)
    key([576,1515,594,1516,110,1272][i],bottom-359,["样本组 01","样本组 01（筛选后）"],[6,7],.68)
    for j in range(2):
        if i<2:
            ax.bar(positions+(j-.5)*step/4,bars[i][j],width=step/4,
                   color=matplotlib.colors.to_rgba(colors[j+6],.68),edgecolor="#494949",linewidth=.4)
        else:
            curve(ax,distributions[i-2][j],j+6)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

