# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["savefig.pad_inches"] = 0


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.28, .82, .54, .18, .95])
    return ["#1f77b4", "#ff7f0e", "#aaaaaa", "#666666", "#ff0000"]


blue, orange, grey, edge, red = colors()
rng = np.random.default_rng(9021)
W, H = 2166, 1141
pt = .45
fig = plt.figure(figsize=(W*pt/72, H*pt/72))
canvas = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
canvas.set_axis_off()


def label(x, y, s, size=24, ha="center", **kw):
    canvas.text(x, y, s, fontsize=size*pt, ha=ha, va="center", color="#231f20", **kw)


def line(x, y, c="black", width=1.3, **kw):
    canvas.plot(x, y, color=c, linewidth=width*pt, solid_capstyle="round", **kw)


def rect(x, y, w, h, color=grey, stroke="none", lw=0):
    canvas.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor=stroke, linewidth=lw*pt))


def dots(x, y, d, c, **kw):
    canvas.scatter(x, y, s=(d*pt)**2, color=c, linewidths=0, **kw)


def axes(left, top, right, bottom, xt, yt):
    line([left, left, right], [top, bottom, bottom])
    for x, t in xt:
        line([x, x], [bottom, bottom+7])
        if t:
            label(x, bottom+28, t)
    for y, t in yt:
        line([left-7, left], [y, y])
        label(left-16, y, t, ha="right")


for char, x, y in zip("abcdef", [1, 737, 1395, 1, 737, 1692], [15]*3+[628]*3):
    label(x, y, char, 32, "left", fontfamily="DejaVu Sans", fontweight="bold")

# a. 五数概括及尾部散点，位置由原图估读。
axes(135.5, 42, 611, 514.5, [(215, "1"), (373, "2"), (537, "3")],
     zip([135, 228, 322, 415, 508], ["2", "0", "−2", "−4", "−6"]))
label(104, 20, "$n$ =")
label(56, 278, r"$\mathrm{log}_{10}$[比值指标]", rotation=90)
label(373, 581, "序列中不匹配的位点数")
boxes = [
    (215, "28,112", (139, 265, 302.5, 349, 472), [75,81,87,91,95,102,105,108,110,113], [480,485,493]),
    (373, "13,712", (144, 263, 303.5, 342.5, 455.5), [64,78,83,89,95,97,100,103,105,108], [465]),
    (531.5, "2,804", (241.5, 315.5, 341.5, 365, 435.5), [140,147,150,171,173,179,182,189,197,200,205,208,211], [442,446,453,455,465,470])]
for x, n, (hi, q3, med, q1, lo), above, below in boxes:
    label(x, 20, n)
    line([x, x], [hi, lo], edge, 3.8, zorder=.6)
    for y in (hi, lo):
        line([x-31.5, x+31.5], [y, y], edge, 3.8)
    rect(x-63.5, q3, 127, q1-q3, grey, edge, 3.8)
    line([x-63, x+63], [med, med], edge, 3.8)
    ys = np.r_[above, rng.uniform(above[-1], hi, 55), below]
    dots(np.full(len(ys), x), ys, 5.6, edge)

# b. 频率与指标中位数。
axes(853, 38, 1305, 487.5, zip(np.linspace(853,1285,6), ["0","0.2","0.4","0.6","0.8","1.0"]),
     zip([97,178,259,339,421], ["−1.0","−1.5","−2.0","−2.5","−3.0"]))
label(1079, 554, "编码单元的相对频率")
label(749, 262, r"$\mathrm{log}_{10}$[比值指标]中位数", rotation=90)
points = np.array([
    (875,236),(883,199),(886,129),(893,82),(896,311),(902,225),(902,287),
    (910,171),(910,212),(916,121),(917,286),(918,149),(930,307),(931,259),
    (932,221),(939,208),(946,247),(949,314),(951,278),(952,179),(955,312),
    (959,272),(961,59),(961,313),(973,271),(974,361),(975,126),(983,298),
    (991,238),(1000,301),(1007,245),(1014,255),(1024,341),(1029,295),
    (1034,209),(1037,411),(1047,301),(1056,177),(1056,285),(1059,231),
    (1059,315),(1061,298),(1076,297),(1081,322),(1081,228),(1088,309),
    (1091,279),(1101,467),(1103,206),(1176,156),(1285,340),(1285,376)])
dots(*points.T, 21.8, grey)
line([875,1285], [213,357], red, 3.8)

# c. 两通道时间序列与拟合斜率。
axes(1494, 52, 1925, 480, zip([1513,1645,1775,1905], ["0","25","50","75"]),
     zip([480,348,237,127], ["0","0.2","0.4","0.6"]))
label(1710, 27, "序列片段（甲→乙）")
label(1710, 547, "时间点（小时）")
label(1408, 266, r"$\mathrm{ln}[1+h/l]$", rotation=90)
for col, ys, end, name, value, y in [
        (blue, [459,457,456,442,417], 417, "通道甲", "0.02", 158),
        (orange, [459,393,351,251,106], 72, "通道乙", "0.22", 236)]:
    dots([1514,1561,1576,1655,1905], ys, 23, col, alpha=.8)
    line([1514,1905], [460,end], col, 9.8)
    dots(1970, y, 23, col, alpha=.8)
    label(1996, y, name+"（$\\alpha$ = "+value+"\n每天）", 22, "left")
label(2044, 293, "比值 = 19.94")
label(1999, 354, r"$\frac{\alpha_{2}}{\alpha_{1}}$", 37)
label(2049, 351, "= 9.33", 24, "left")

# d. 用有界混合分布近似重叠点云，较稀疏的端点单列。
axes(106, 660, 455, 1006.5, zip([199.5,317,434], ["−2.5","0","2.5"]),
     zip([733.5,854,971], ["10","0","−10"]))
label(280, 1077, r"$\mathrm{log}_{10}$[比值指标]")
label(16, 834, r"$-\mathrm{log}_{2}[\alpha_{1}/\alpha_{2}]$", rotation=90)
x = rng.normal(265, 64, 1950)
y = 837+.09*(x-265)+rng.normal(size=x.size)*np.interp(x,[120,220,275,355,440],[14,37,43,24,13])
mask = (x>121)&(x<442)&(y>733)&(y<952)
x, y = x[mask], y[mask]
dots(x, y, 7.2, "#efefef")
idx = rng.choice(len(x), 530, replace=False)
dots(x[idx[:335]], y[idx[:335]], 7.6, grey, alpha=.87)
dots(x[idx[335:]], y[idx[335:]], 7.6, "#303030")
outer = np.array([(122,739),(143,681),(156,676),(159,685),(183,710),(204,694),(207,694),
 (212,725),(223,715),(234,728),(240,723),(265,722),(302,734),(381,754),(408,750),
 (378,778),(418,785),(143,910),(215,967),(274,984),(264,966),(278,966),(322,972),
 (400,991),(427,961),(416,945),(413,937),(407,924),(416,890),(390,884),(429,877)])
dots(*outer.T, 9, "#bbbbbb")
dots([165,204,222,330,393,405,411], [729,721,719,742,898,924,896], 9, "#303030")
line([123,436], [838,865], red, 7, linestyle=(0,(2,.4)), alpha=.92)
for y, c, name in [(675,"black","综合样本与对照组"),(713,"#777777","仅含指定子集")]:
    dots(472, y, 10.5, c)
    label(490, y, name, 23, "left")

# e. 区间横条。
axes(869, 660, 1587, 1016.5, [(869+i*101.2,str(i*100) if i else "") for i in range(8)],
     zip([711,779,848,917,985], ["0.25","0.20","0.15","0.10","0.05"]))
label(1228, 1087, "序列中的单元位置")
label(771, 838, "衰减速率（每天）", rotation=90)
for x, y, w in [(886,970,30),(903,990,20),(911,904,25),(929,780,22),(961,922,26),
 (975,913,30),(1026,899,21),(1047,946,40),(1061,901,26),(1110,902,20),(1117,935,21),
 (1178,927,20),(1225,933,27),(1240,929,29),(1313,1000,24),(1317,937,20),(1361,994,25),
 (1373,975,24),(1408,904,20),(1483,941,21),(1513,929,21),(1558,969,27)]:
    rect(x, y-6.75, w, 13.5)
for col, y, ly, name in [(blue,962,694,"通道甲"),(orange,676,731,"通道乙")]:
    rect(1211.5, y-6.75, 26, 13.5, col)
    rect(1366.5, ly-6.75, 39, 13.5, col)
    label(1413, ly, name, 23, "left")
label(1413, 768, "比值 = 3.38", ha="left")

# f. 两组水平对称直方图，红虚线标记组内中心。
histograms = [
    (655,828, [685,742,799], "通道甲", "1.5", 4,
     [(657,18.2,[21,20,50,92,155.5,95,24,7,2],728),
      (663,18.15,[20,10,49,155.5,107,78,49,39],748)]),
    (879,1051.5, [908,965,1023], "通道乙", "9.8", 3,
     [(887,12.1,[12,6,5,26,40,74,155.5,37,16,11,4,0,3],958.5),
      (890,12.1,[10,20,10,29,97,155.5,78,10,20,49,20],949)])]
for top, bottom, ticks, title, value, power, groups in histograms:
    axes(1785,top,2127,bottom,zip([1870.5,2041.5], ["",""] if top==655 else ["[−∞, −2]","[1, ∞]"]),
         zip(ticks, ["1","0","−1"]))
    label(1955, top-26, title)
    j = 1 if top==655 else 2
    label(1707,(top+bottom)/2, rf"$\mathrm{{log}}_{{10}}[\alpha_{{{j}}}/\alpha_{{0}}]$", rotation=90)
    for x, (start,h,widths,center) in zip([1870.5,2041.5], groups):
        line([x,x],[top,bottom],"#bbbbbb",.6)
        for i,w in enumerate(widths):
            rect(x-w/2, start+i*h, w, h+.1)
        line([x-85,x+85],[center,center],red,3.3,linestyle=(0,(3.5,1.5)))
    label(1952,bottom-20,rf"$P$ = {value} × 10$^{{-{power}}}$")
label(1955,1121,r"$\mathrm{log}_{10}$[比值]区间")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
plt.close(fig)

