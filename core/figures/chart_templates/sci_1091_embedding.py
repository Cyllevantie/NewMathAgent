# -*- coding: utf-8 -*-
"""二维嵌入示例，轮廓、局部密度和数量由参考图估读，样本均为模拟值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as Shape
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

BASE = ["#F8766D","#E78200","#D89000","#B79F00","#93AA00","#58B300",
        "#00BA38","#00BF6F","#00C19F","#00BFC4","#00B9E3","#00AEF9",
        "#619CFF","#A58AFF","#DB72FB","#FA62DB","#FF61B4","#FF6991"]
LABELS = [
    "外层区域","中心区域（系统 01，初始状态，内部）","周期阶段 01（内部）",
    "基础区域","核心区域","表层区域","周期阶段 02（内部）",
    "侧向固定区域（表层）","周期阶段 01（表层）","中心区域（系统 02，初始状态，内部）",
    "周期阶段 02（内部）","周期阶段 01（内部）","初始状态表层",
    "近轴外围区域","侧向固定区域（内部）","周期阶段 02（表层）",
    "周期阶段 02（内部）","连接通道"]
# 参考坐标采用左上为原点。每行定义编号中心、样本数与分布边界。
GROUPS = [
 ((754,370),1020,[(709,348),(742,295),(762,317),(785,268),(820,236),(831,249),(808,301),(814,351),(835,370),(817,386),(819,416),(875,440),(831,454),(810,468),(778,437),(747,421)]),
 ((878,286),890,[(816,264),(846,217),(904,225),(966,267),(958,315),(899,376),(861,368),(862,340),(830,340)]),
 ((1090,599),1410,[(1024,533),(1055,481),(1095,498),(1096,535),(1164,580),(1150,631),(1105,669),(1076,616),(1052,549)]),
 ((978,484),1070,[(822,400),(862,376),(923,378),(987,337),(977,375),(1001,403),(1012,453),(1000,496),(948,514),(888,490),(917,450),(851,436)]),
 ((726,242),820,[(698,302),(709,248),(740,221),(792,191),(839,191),(798,243),(766,270),(715,340)]),
 ((1167,275),555,[(1092,269),(1124,234),(1183,242),(1226,282),(1240,309),(1292,288),(1245,342),(1210,307),(1155,302)]),
 ((1031,697),608,[(969,709),(994,652),(1051,659),(1109,646),(1087,690),(1029,727)]),
 ((1208,202),544,[(1124,232),(1188,184),(1242,176),(1271,207),(1281,270),(1260,238),(1228,280),(1193,226)]),
 ((1206,464),480,[(1160,459),(1189,402),(1205,422),(1238,381),(1231,429),(1254,448),(1222,490),(1204,479),(1187,506)]),
 ((898,202),336,[(832,195),(922,190),(995,222),(1002,251),(1068,275),(977,261),(934,230),(857,222)]),
 ((887,701),358,[(863,651),(903,632),(947,644),(915,668),(940,702),(979,718),(924,725),(884,704)]),
 ((1121,516),440,[(1027,450),(1100,463),(1144,503),(1169,580),(1144,560),(1095,519),(1123,495),(1085,470)]),
 ((1193,343),261,[(1117,365),(1165,338),(1212,310),(1225,261),(1236,296),(1207,384),(1172,357),(1122,399)]),
 ((863,522),406,[(809,473),(861,480),(898,462),(898,493),(946,522),(900,539),(869,548),(840,510)]),
 ((916,422),235,[(862,429),(925,397),(966,338),(949,412),(1028,462),(977,445),(944,482),(922,437)]),
 ((1296,401),355,[(1231,405),(1274,380),(1273,338),(1309,359),(1336,386),(1306,431),(1268,436)]),
 ((859,609),190,[(843,596),(866,581),(910,613),(896,642),(861,648)]),
 ((958,567),145,[(928,532),(991,561),(1048,553),(1023,585),(986,597)])]

def boundary(points):
    p = np.array(points + [points[0]])
    t = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1).cumsum()]
    return CubicSpline(t,p,bc_type='periodic')(np.linspace(0,t[-1],256))

def samples(rng, n, polygon):
    edge = boundary(polygon)
    shape = Shape(edge)
    chunks = []
    while n > 0:
        trial = rng.uniform(edge.min(0), edge.max(0), (5*n+32,2))
        accepted = trial[shape.contains_points(trial)][:n]
        chunks.append(accepted)
        n -= len(accepted)
    xy = np.vstack(chunks)
    scatter = rng.choice([1.7,6,22], (len(xy),1), p=[.77,.18,.05])
    return xy + rng.normal(size=xy.shape)*scatter

# 局部高密度条带
RIDGES = [
    (0,216,[(794,280),(780,342),(788,378),(809,451)]),
    (2,160,[(1067,548),(1109,570),(1099,623)]),
    (3,106,[(978,407),(996,435),(1009,449)]),
    (6,102,[(995,657),(1017,707),(1045,695)]),
    (7,92,[(1183,202),(1226,176),(1255,183)]),
    (8,65,[(1178,414),(1198,445),(1235,466)]),
    (10,69,[(884,673),(910,707),(949,719)]),
    (11,95,[(1080,457),(1120,480),(1136,508)]),
    (13,80,[(851,511),(879,537),(907,530)]),
    (15,73,[(1282,436),(1308,425),(1333,378)])]

def draw():
    rng = np.random.default_rng(8620)
    colors = BASE
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i%len(pal)] for i in range(18)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,18))
    fig = plt.figure(figsize=(1400/150,811/150))
    ax = fig.add_axes([0,0,1,1],xlim=(0,1400),ylim=(811,0))
    ax.set_axis_off()
    for i, (_, count, contour) in enumerate(GROUPS):
        pts = samples(rng, count, contour)
        for index, size, nodes in RIDGES:
            if index == i:
                ridge = CubicSpline(np.arange(len(nodes)),nodes)(rng.uniform(0,len(nodes)-1,size))
                pts = np.vstack((pts,ridge+rng.normal(0,4,ridge.shape)))
        ax.scatter(*pts.T, s=2.65, c=[colors[i]], linewidths=0)
    outline = boundary([(832,180),(912,179),(979,199),(1047,252),(1067,273),
                        (989,315),(934,351),(884,379),(830,354),(820,321),(823,247)])
    ax.plot(*outline.T,color="red",ls=(0,(3.2,1.2)),lw=1.6)
    def label(x,y,s,size,align="center",color="black"):
        ax.text(x,y,s,ha=align,va="center",fontsize=size*.48,fontweight="bold",
                color=color,fontfamily="Arial" if s.isascii() else "sans-serif")
    label(82,82,"A",62)
    label(1058,125,"基准工况",40)
    for i, ((x,y),_,_) in enumerate(GROUPS):
        label(x,y,str(i),32)
        row = 116+36.43*i
        ax.scatter(139.5,row,s=175,linewidths=.38,edgecolors=[colors[min(i,14)]],
                   color=[colors[min(i,14)]])
        label(187,row+1,str(i),31)
        label(213,row+1,LABELS[i],29,"left","red" if i in (1,9) else "black")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()
