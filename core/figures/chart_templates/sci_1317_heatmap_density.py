# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.colors import to_rgba, LinearSegmentedColormap
from scipy.interpolate import PchipInterpolator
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

W, H = 2889, 1487
fig = plt.figure(figsize=(W/120, H/120))
colors = ["#3279ad", "#687e91", "#e98c68", "#325266"]
custom = os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
if custom:
    palette = list(get_palette("auto"))
    colors = [palette[i % len(palette)] for i in range(4)]
name = os.getenv("NMA_FIG_CMAP", "").strip()
if name:
    cmap = plt.get_cmap(name)
    if not custom:
        colors = [cmap(i) for i in (.3, .65, .94, .42)]
elif custom:
    cmap = LinearSegmentedColormap.from_list("scale", ["white", colors[0]])
else:
    cmap = plt.get_cmap("Blues")

def axes(x, y, w, h, stroke=1.5, font=21):
    ax = fig.add_axes([x/W, 1-(y+h)/H, w/W, h/H])
    for spine in ax.spines.values():
        spine.set_linewidth(stroke)
    ax.tick_params(length=12, width=2.5, labelsize=font, pad=6)
    return ax

for letter, x, y in zip("ABCDEF", (3, 0, 926, 925, 1942, 1942), (31,630,31,780,31,780)):
    fig.text(x/W, 1-y/H, letter, va="center", fontsize=36, weight="bold", family="DejaVu Sans")

groups = ["条件03", "条件01", "条件02"]
a = axes(236,45,267,406,2.8)
a.spines[["top", "right"]].set_visible(False)
a.bar([0,1], [4.42,8.59], width=.72, color=colors[3])
a.set(xlim=(-.54,1.54), ylim=(0,10))
a.set_xticks([0,1], ["条件02-甲","条件03"], rotation=45, ha="right", rotation_mode="anchor")
a.set_ylabel("增益倍数（以 2 为底的对数）", fontsize=20, labelpad=8)
handles = [Patch(facecolor=to_rgba(c,.42), edgecolor=c, linewidth=2.3) for c in colors[:3]]
a.legend(handles,groups,title="输入条件", title_fontsize=22, fontsize=21.5,
         loc="center",bbox_to_anchor=(727/W,1-315/H),bbox_transform=fig.transFigure,
         framealpha=1, edgecolor="#cccccc", handlelength=2, borderpad=.52)

# 依据色标读出的占比，空白表示该组合没有观测。
matrix = np.array([[14,4,2],[13,13.5,5],[10.5,10,2],[6.5,4,0],[5.5,0,1],
                   [5.2,9,8],[3.5,4.5,37.6],[3.5,22,23],[3.5,9,2.5],[2,0,9.5]])
b = axes(305,691,399,676,1.3,20)
b.tick_params(length=10, width=2, pad=7)
mesh = b.pcolormesh(np.ma.masked_equal(matrix,0), cmap=cmap, vmin=1, vmax=37.6)
b.invert_yaxis()
b.set_xticks(np.arange(3)+.5, [groups[1],groups[2],groups[0]])
b.set_yticks(np.arange(10)+.5, [f"指标组 {i:02d}" for i in range(1,11)])
b.set_xlabel("输入条件",fontsize=21)
b.set_ylabel("指标编号",fontsize=21,labelpad=14)
bar = fig.colorbar(mesh, cax=axes(729,691,34,676), ticks=np.arange(5,36,5))
bar.ax.tick_params(length=10,width=2,labelsize=20)
bar.outline.set_linewidth(1.3)
bar.set_label("生成样本占比（%）", fontsize=21)

# 各条件密度曲线的估读节点，横纵坐标为原版面中的位置。
# 先换算为坐标轴上的数值，再分段三次插值保留局部峰谷。
def density(box, xlim, xticks, yunit, step, count, label, curves, decimals, alpha=.37):
    left, top, width, height = box
    ax = axes(*box, font=20.5)
    ax.set_xlim(*xlim)
    ax.set_ylim(0,height/yunit)
    ax.set_xticks(xticks, [f"{x:.{decimals}f}" for x in xticks])
    ticks = np.arange(count)*step
    ax.set_yticks(ticks, [f"{y:.3f}" if step==.005 else f"{y:.2f}" for y in ticks])
    ax.set_xlabel(label, fontsize=22.5, labelpad=5)
    ax.set_ylabel("密度", fontsize=22.5, labelpad=6)
    for i, points in zip([2,1,0], curves):
        px, py = np.asarray(points).T
        x = xlim[0]+(px-left)/width*(xlim[1]-xlim[0])
        y = (top+height-py)/yunit
        grid = np.linspace(*xlim, 600)
        z = np.maximum(PchipInterpolator(x,y)(grid),0)
        ax.fill_between(grid,z, color=colors[i], alpha=alpha, linewidth=0)
        ax.plot(grid,z,color=colors[i],lw=1.9)
    
density((1121,47,752,527),(0,40),range(0,41,10),15167,.005,7,"指标 1 与训练集的最小距离",[
[(1121,565),(1165,561),(1200,551),(1234,524),(1260,481),(1281,416),(1310,307),(1335,241),(1365,190),(1397,154),(1414,168),(1446,244),(1485,299),(1534,414),(1595,510),(1643,538),(1685,565),(1740,572),(1873,574)],
[(1121,562),(1143,548),(1165,503),(1193,425),(1230,356),(1248,296),(1268,200),(1290,103),(1313,72),(1332,96),(1360,200),(1381,260),(1431,358),(1478,500),(1518,536),(1570,562),(1620,571),(1730,574),(1873,574)],
[(1121,553),(1144,529),(1171,465),(1210,376),(1231,355),(1263,338),(1285,319),(1330,260),(1355,248),(1384,265),(1425,313),(1476,370),(1540,488),(1580,529),(1622,552),(1670,566),(1730,569),(1810,574),(1873,574)]],0,.45)

density((1116,826,759,526),(0,15),np.arange(0,16,2.5),4200,.02,7,"指标 2 与训练集的最小距离",[
[(1116,1210),(1142,1149),(1168,1112),(1187,1105),(1212,1113),(1261,1152),(1307,1187),(1360,1220),(1420,1258),(1510,1306),(1574,1325),(1640,1336),(1720,1347),(1875,1352)],
[(1116,877),(1120,877),(1141,947),(1166,851),(1180,922),(1204,1064),(1213,1063),(1224,1085),(1253,1202),(1268,1208),(1304,1285),(1321,1291),(1350,1320),(1370,1323),(1399,1336),(1422,1338),(1452,1345),(1528,1345),(1600,1350),(1875,1352)],
[(1116,1187),(1151,1086),(1180,1054),(1200,1062),(1257,1128),(1319,1214),(1377,1255),(1455,1303),(1528,1331),(1575,1338),(1640,1342),(1710,1349),(1775,1349),(1875,1352)]],1)

density((2085,47,753,528),(70,100),range(70,101,5),9470,.01,6,"指标 1 与基准的一致率（%）",[
[(2085,575),(2140,574),(2200,575),(2320,565),(2368,554),(2411,546),(2434,531),(2497,450),(2543,407),(2587,371),(2620,338),(2665,315),(2705,300),(2726,310),(2754,347),(2790,404),(2838,504)],
[(2085,575),(2410,575),(2440,573),(2470,567),(2525,563),(2576,530),(2600,511),(2640,448),(2672,419),(2706,357),(2733,265),(2766,158),(2795,86),(2815,72),(2826,83),(2838,151)],
[(2085,575),(2190,575),(2245,572),(2310,565),(2370,558),(2410,549),(2445,528),(2516,464),(2571,422),(2637,331),(2672,304),(2724,261),(2746,282),(2769,331),(2807,429),(2838,504)]],0)

density((2086,831,749,528),(85,100),np.arange(85,101,2.5),2780,.05,4,"指标 2 与基准的一致率（%）",[
[(2086,1359),(2210,1356),(2300,1351),(2370,1341),(2420,1334),(2480,1325),(2520,1326),(2544,1322),(2635,1257),(2688,1234),(2745,1205),(2783,1194),(2810,1202),(2835,1231)],
[(2086,1359),(2370,1359),(2450,1355),(2486,1350),(2532,1355),(2550,1355),(2584,1346),(2600,1345),(2632,1328),(2652,1325),(2686,1288),(2704,1291),(2737,1240),(2750,1234),(2760,1206),(2789,1077),(2800,1082),(2809,1056),(2821,947),(2835,856)],
[(2086,1359),(2210,1355),(2300,1348),(2350,1345),(2390,1337),(2477,1305),(2520,1311),(2540,1306),(2600,1261),(2630,1255),(2662,1252),(2687,1245),(2759,1215),(2788,1219),(2810,1231),(2835,1258)]],1)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
plt.close(fig)
