# -*- coding: utf-8 -*-
"""双联分布图。轮廓和散点按公开图形估读，供版式复刻。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.25, .8])
    return ["#96BCE3", "#F57E82"]


# 每隔七个版面单位记录一个密度半宽，散点按左右错开的列排列。
profiles = [
    (542, 628, [0,0,4,12,17,22,29,29,30,49,67,76,75,65,53,46,39,36,40,39,32,21,9,2,0,0], {
        -4:[627], -3:[614,622,628,668],
        -2:[584,589,605,613,621,626,632,638,648,655,672,683],
        -1:[566,571,584,589,595,604,611,617,623,628,634,640,657,665,671,676,683],
        0:[571,587,602,608,614,620,626,633,639,647,652,658,665,672,680,687,693],
        1:[566,580,591,606,610,616,623,630,635,641,646,652,659,669,684],
        2:[585,603,609,615,622,628,634,640,646,653,675,683],
        3:[613,620,626,646,668], 4:[613,627]}),
    (202, 584, [0,0,0,0,1,1.8,2.5,3.2,3.2,2.6,2,1,0,0,0,0,0,0,0,0,0,1,2,4,
                6,8,10,11,11,11,11,11,12,13,14,14,14,15,16,17,18,20,22,24,28,33,
                37,40,42,42,42,45,52,62,70,75,77,74,69,64,59,55,52,49,46,42,37,
                29,22,14,9,5,2,1,0,0,0], {
        0:[255,375,389,394,405,426,454,481,495,506,514,551,570,584,642,658,685],
        -.5:[432,461,486,531,544,558,564,577,584,591,598,606,613,620,626,633,649,669],
        .5:[437,464,488,531,543,558,564,578,584,591,598,609,630,649,665,673],
        -1:[514,639,658], 1:[514,639,659],
        -1.5:[541,563,578,589,596,605,620,627,649,666],
        1.5:[538,581,586,598,605,627,649,665],
        -2.5:[528,582,587,594,604,623], 2.5:[528,582,585,596,605,624]}),
    (1073, 1339, [0,0,0,0,.3,1.5,3.5,5.5,7.5,8.5,10,11,12,13,13,12.5,12.5,11.5,
                 10.5,11.5,13.5,16.5,19.5,22.5,25.5,28.5,31.5,32.5,33,32.5,32.5,
                 31.5,32.5,35.5,40.5,46.5,54.5,63.5,70.5,75.5,76.5,74.5,68.5,61.5,
                 53.5,44.5,37.5,31.5,25.5,22.5,19.5,16.5,13.5,10.5,8.5,7.5,6.5,
                 5.5,3.5,2.5,1.5,.5,0,0,0,0], {
        0:[1135,1148,1168,1175,1192,1244,1252,1258,1264,1272,1279,1290,1307,
           1313,1339,1347,1356,1366,1376,1382,1411,1423,1439,1468],
        -.5:[1222,1396], .5:[1223,1398],
        -1:[1240,1262,1286,1319,1324,1339,1346,1353,1367,1375,1384],
        1:[1288,1320,1340,1347,1356,1366,1374,1384,1421],
        -2:[1339,1346,1354],2:[1319,1341,1355]}),
    (1234, 1388, [0,0,1,4.5,11.5,17.5,17.5,12.5,8.5,8,8.5,10.5,14.5,20.5,29.5,39.5,
                  49.5,61.5,68.5,68.5,61.5,57.5,60.5,69.5,76.5,75.5,66.5,53.5,42.5,
                  38.5,36.5,33,24.5,14.5,8.5,7,5.5,2.5,.8,0,0], {
        0:[1273,1298,1316,1326,1336,1342,1365,1371,1382,1388,1394,1404,1409,1419,1436,1441,1456,1481],
        -.5:[1350], .5:[1349],
        -1:[1270,1341,1362,1374,1381,1389,1405,1421,1431,1445,1454],
        1:[1274,1341,1363,1370,1382,1392,1405,1422,1444,1454],
        -2:[1361,1404,1416],2:[1357,1364,1405,1415,1420],
        -3:[1361,1403],3:[1360,1399,1405]})
]

W, H = 832, 1756
pt = .53


def draw_panel(fig, index, palette):
    left, bottom, zero, maximum, bar, label = [
        (221,736,711,250,159,804), (221.5,1557,1531.5,40,990,1650)
    ][index]
    ax = fig.add_axes([left/W, 1-bottom/H, (756-left)/W, 548/H])
    y = lambda v: (zero - np.asarray(v)) * maximum / (zero-bottom+548)
    ax.set(xlim=(left,756), ylim=(y(bottom),maximum))
    ax.spines[["right","top"]].set_visible(False)
    ax.spines[["bottom","left"]].set_linewidth(4.7*pt)
    centers = [left+156.5, left+391.5]
    ax.set_xticks(centers, ["",""])
    ax.set_yticks(np.linspace(0, maximum, 6-index))
    ax.tick_params(length=19.5*pt, width=4.7*pt, pad=5*pt, labelsize=35*pt)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("DejaVu Sans")
    for j, center in enumerate(centers):
        start, median, widths, columns = profiles[2*index+j]
        knots = start + 7*np.arange(len(widths))
        density = CubicSpline(knots, widths)
        level = np.linspace(knots[0], knots[-1], 500)
        half = density(level).clip(min=0)
        ax.fill_betweenx(y(level), center-half, center+half, color=palette[j],
                         edgecolor="black", linewidth=2.45*pt)
        ax.hlines(y(median), center-density(median), center+density(median),
                  color="black", linewidth=3.8*pt)
        for offset, points in columns.items():
            ax.scatter(np.full(len(points),center+offset*9.3), y(points),
                       s=(7*pt)**2, color="black", linewidths=0, zorder=3)
        fig.text(center/W, 1-label/H, ["参照","实验组"][j], size=49*pt,
                 ha="center", va="center")
    ax.plot(centers, [y(bar)]*2, color="black", lw=4.8*pt,
            clip_on=False, solid_capstyle="butt")
    fig.text(np.mean(centers)/W, 1-(bar-25)/H, "P < 0.0001", size=36*pt,
             family="DejaVu Sans", ha="center", va="center")
    fig.text(101/W, 1-[440,1268][index]/H, ["单元面积 (μm²)", "一级分支长度 (μm)"][index],
             size=52*pt, rotation=90, ha="center", va="center")
    fig.text(102/W, 1-[97,858][index]/H, ["F","H"][index],
             size=62*pt, weight="bold", family="DejaVu Sans", ha="center", va="center")


if __name__ == "__main__":
    fig = plt.figure(figsize=(W*pt/72, H*pt/72))
    for k in range(2):
        draw_panel(fig, k, colors())
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    for x, y in [(14,14), (W-14,H-14)]:
        fig.text(x/W, y/H, " ", ha="center", va="center", fontsize=1)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight")
    plt.close(fig)

