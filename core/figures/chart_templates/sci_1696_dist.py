# -*- coding: utf-8 -*-
"""分组支持比例、相对得分与频数分布。表内为图示计数，区间与趋势据图估读。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#fa734b", "#67acd0", "#9571af", "#111111", "#ffa526", "#19c9cf", "#9c9f9f"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[4:] = [cmap(.76), cmap(.46), cmap(.26)]
    return colors


W, H, dpi = 2121, 930, 200
unit = 72 / dpi
fig = plt.figure(figsize=(W / dpi, H / dpi), dpi=dpi)
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
ax.axis("off")
colors = _resolve_colors()
ink, gold, teal, gray = colors[3:]


def label(x, y, s, align="center", size=28, angle=0, bold=False):
    ax.text(x, y, s, ha=align, va="center", rotation=angle, fontsize=size * unit,
            color="#231f20" if bold else "black", weight="bold" if bold else "normal",
            fontfamily="DejaVu Sans" if bold else "sans-serif", linespacing=1.08)


def line(x, y, xx, yy, c="black", width=2.25, dashed=False):
    ax.plot([x, xx], [y, yy], color=c, lw=width * unit, solid_capstyle="butt",
            linestyle=(0, (3.6, 3.6)) if dashed else "-")


def interval(y, estimates, transform, c, diameter=14):
    lo, mid, hi = map(transform, estimates)
    ax.plot([lo, hi], [y, y], color=c, lw=3.2 * unit, solid_capstyle="round")
    ax.plot(mid, y, marker="o", ms=diameter * unit, mec="none", color=c)


def baseline(left, right, y, ticks, transform, height=12):
    line(left, y, right, y, width=2.6)
    for t in ticks:
        x = transform(t)
        line(x, y, x, y + height)
        label(x, y + 31, f"{t:,}")


for letter, x, y in [('a', 20, 16), ('b', 20, 495), ('c', 721, 16), ('d', 1432, 16), ('e', 707, 516)]:
    label(x, y, letter, size=33, bold=True)

# a. 阶段内的支持比例，依次为历史、当前和合并样本。
for i, name in enumerate(["历史样本", "当前样本", "合并样本"]):
    y = 24 + i * 29.7
    interval(y, (258, 273, 288), float, colors[i])
    label(302, y, name, "left", 26)
label(497, 62, "支持数/\n总数", "left", 26)
phases = [
    ("预备阶段", "347/7,764", [(4.03, 4.45, 4.96), (4.44, 5.18, 6.03), (4.28, 4.47, 5.1)]),
    ("阶段一", "93/2,569", [(2.96, 3.63, 4.43), (3.58, 4.42, 5.49), (3.43, 3.95, 4.59)]),
    ("阶段二", "153/4,153", [(3.15, 3.68, 4.32), (3.73, 4.40, 5.18), (3.58, 4.02, 4.5)]),
    ("阶段三", "30/665", [(3.17, 4.51, 6.39), (5.29, 6.78, 8.62), (4.74, 5.81, 7.1)]),
    ("已发布", "189/1,519", [None, None, (10.87, 12.44, 14.21)])
]
def percent(t):
    return 214 + t * 275.5 / 15

for j, (name, counts, ranges) in enumerate(phases):
    y = 131.4 + 50.42 * j
    line(214, y-25.2, 489.5, y-25.2)
    label(205, y, name, "right", 26)
    label(498, y, counts, "left")
    for i, values in enumerate(ranges):
        if values:
            interval(y + (i-1)*12.6*(j != 4), values, percent, colors[i])
baseline(214, 489.5, 358.5, [0, 5, 10, 15], percent)
label(356, 425, "各阶段的支持比例 (%)", size=26)

# b. 不同来源的相对得分。
sources = [
    ("全部来源", "189/667", 2.31, 2.64, 3.00),
    ("来源01", "79/192", 3.07, 3.67, 4.37),
    ("来源02汇总", "134/526", 1.97, 2.30, 2.69),
    ("来源03汇总", "127/484", 2.02, 2.37, 2.77),
    ("来源02目录", "124/455", 2.10, 2.46, 2.88),
    ("来源04", "40/110", 2.47, 3.18, 4.09),
    ("来源05", "26/79", 2.08, 2.85, 3.93),
    ("来源06", "33/125", 1.70, 2.29, 3.09),
    ("来源07", "14/46", 1.69, 2.63, 4.08)
]
def source_scale(t):
    return 214 + 55.1*t

label(500, 488, "通过数/\n支持数", "left", 25)
line(214, 528.7, 214, 797)
line(source_scale(1), 797, source_scale(1), 528.7, dashed=True)
for j, (name, counts, *stats) in enumerate(sources):
    y = 543.9 + j * 29.74
    label(197, y, name, "right", 25)
    label(498, y, counts, "left")
    interval(y, stats, source_scale, ink)
baseline(214, 489.5, 796.9, range(6), source_scale, 14)
label(350, 864, "相对得分", size=26)

# c. 按配对数降序排列，置信带由上下界分别插值。
def pair_scale(t):
    return 1260.2 - 0.467*t

def score(t):
    return 318.4 - (t-.8)*68.9

line(793.2, 98, 793.2, 318.4, width=2.6)
for tick in [1, 2, 3, 4]:
    line(782, score(tick), 793.2, score(tick))
    label(777, score(tick), tick, "right")
baseline(793.2, 1260.2, 318.4, [1000, 800, 600, 400, 200, 0], pair_scale)
label(719, 213, "相对得分", angle=90, size=26)
label(1026, 399, "获得支持的指标配对数（对）", size=26)
for val, dashed, c in [(3.66, False, teal), (3.07, True, teal), (1, True, ink)]:
    line(793.2, score(val), 1260.2, score(val), c, 2.1, dashed)
label(1268, 121, "来源01", "left", 25)
label(1268, 160, "95%区间", "left", 24)
label(1230, 220, "来源03", "left", 25)
pairs = np.array([700, 650, 625, 607, 578, 554, 533, 501, 484, 450, 409, 382, 337, 298, 236, 166, 94])
center = np.array([2.05, 2.11, 2.15, 2.19, 2.24, 2.30, 2.31, 2.37, 2.36, 2.46, 2.44, 2.45, 2.48, 2.60, 2.55, 2.36, 2.23])
high = [2.37, 2.44, 2.47, 2.52, 2.59, 2.65, 2.69, 2.76, 2.78, 2.89, 2.88, 2.91, 2.96, 3.12, 3.12, 3.04, 3.15]
low = [1.77, 1.81, 1.86, 1.88, 1.94, 1.98, 1.99, 2.03, 2.03, 2.08, 2.07, 2.07, 2.08, 2.15, 2.09, 1.86, 1.59]
x = pair_scale(pairs)
ax.fill_between(x, score(np.array(low)), score(np.array(high)), facecolor=matplotlib.colors.to_rgba(gold, .39),
                edgecolor=gold, lw=.95*unit, linestyle=(0, (1, 4)))
ax.plot(x, score(center), "-o", color=gold, lw=3.2*unit, ms=8.2*unit, mec="none")
for i, s in [(3, "0.25"), (8, "0.50"), (13, "0.75")]:
    ax.plot(x[i], score(center[i]), "ko", ms=4.6*unit, mec="none")
    label(x[i]-1, score(center[i])+23, s)

# d. 五个分组，区间在图示边界 4 处截断。
groups = [
    ("年份", [
        ("全部","103/412",1.87,2.22,2.65), ("2007–2010","19/63",1.78,2.60,3.80),
        ("2011–2014","17/72",1.34,2.04,3.09), ("2015–2018","30/128",1.48,2.03,2.79),
        ("2019–2022","37/149",1.62,2.16,2.87)]),
    ("指标数", [
        ("全部","124/455",2.10,2.46,2.88), ("1","1/6",.23,1.43,4),
        ("2–9","4/27",.51,1.27,3.15), ("10–99","30/104",1.84,2.50,3.40),
        ("100–999","72/270",1.91,2.35,2.88), ("1,000+","29/79",2.37,3.19,4)]),
    ("系数", [
        ("全部","88/275",2.38,2.85,3.41), ("0–0.015","31/77",2.66,3.50,4),
        ("0.015–0.024","27/69",2.52,3.39,4), ("0.024–0.049","37/100",2.48,3.22,4),
        ("0.049+","60/172",2.49,3.07,3.79)]),
    ("比值", [
        ("全部","60/232",1.81,2.27,2.83), ("1–1.053","28/79",2.27,3.08,4),
        ("1.053–1.100","26/82",1.99,2.75,3.79), ("1.100–1.204","21/94",1.32,1.93,2.82),
        ("1.204+","22/86",1.53,2.21,3.18)]),
    ("频率", [
        ("全部","97/341",2.13,2.54,3.03), ("1–3%","11/28",2.13,3.38,4),
        ("3–10%","8/41",.90,1.67,3.13), ("10–30%","41/121",2.29,2.96,3.81),
        ("30–50%","48/171",1.91,2.45,3.13)])
]
def group_scale(t):
    return 1663.1 + 77.8*t

label(1983, 51, "通过数/\n支持数", "left", 25)
line(1663.1, 91, 1663.1, 851.5, width=1.25)
line(group_scale(1), 851.5, group_scale(1), 91, dashed=True)
y, step = 105.8, 29.24
for j, (name, rows) in enumerate(groups):
    if j:
        line(1663.1, y-step/2, 1975, y-step/2, width=1.25)
    length = step*(len(rows)-1)
    line(1457.8, y-7.5, 1457.8, y+length+7.5)
    label(1434, y+length/2, name, size=26, angle=90)
    for desc, counts, *stats in rows:
        label(1653, y, desc, "right", 25.3)
        label(1982, y, counts, "left", 26)
        interval(y, stats, group_scale, ink, 13.4)
        y += step
baseline(1663.1, 1974.3, 851.5, range(5), group_scale)
label(1818, 913, "相对得分", size=25)

# e. 分箱频数。
line(797.6, 579, 797.6, 699, width=2.6)
for v in range(0, 401, 100):
    yy = 699 - v*.265
    line(790.5, yy, 797.6, yy)
    label(786, yy-1, v, "right", 22)
for j, (category, n) in enumerate(zip(["0","1","2–10","11–100","101–999","1,000+"], [185,58,230,335,187,23])):
    xx = 842.5 + 89.65*j
    ax.add_patch(Rectangle((xx-36, 699-n*.265), 72, n*.265, facecolor=gray))
    ax.text(xx+9, 714, category, ha="right", va="center", rotation=45, rotation_mode="anchor", fontsize=27*unit)
line(797.6, 699, 1336.5, 699)
label(706, 636, "项目数量（个）", size=25, angle=90)
label(1064, 818, "与相似特征相关的指标数（个）", size=26)

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)
