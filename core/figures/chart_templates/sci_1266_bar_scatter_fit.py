# -*- coding: utf-8 -*-
"""双指标与分组对比。点位、误差和统计注记均按参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["savefig.pad_inches"] = 0


def _resolve_colors():
    base = ["#17cfd2", "#5895ff", "#ff176a", "#929292", "#ff0062", "#999999", "#f3f3f4"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .93, len(base)))
    return base


colors = _resolve_colors()
fig = plt.figure(figsize=(9.44, 5.74))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 944), ylim=(574, 0))
ax.set_axis_off()


def label(x, y, msg, size=18, color="black", **options):
    ax.text(x, y, msg, ha="center", va="center", fontsize=size*.72, color=color, **options)


def line(xs, ys):
    ax.plot(xs, ys, color="black", linewidth=.87, solid_capstyle="butt", zorder=2)


def dots(x, y, color, diameter=10, alpha=.85):
    ax.scatter(x, y, s=(.72*diameter)**2, facecolors=colors[color], edgecolors="black",
               linewidths=.66, alpha=alpha, zorder=2)


def axes(left, right, top, bottom, high, step, title):
    line([left, left, right], [top, bottom, bottom])
    for value in range(0, high+1, step):
        y = bottom - (bottom-top)*value/high
        line([left-8.5, left], [y, y])
        label(left-21, y, str(value), 18.5)
    label(left-59, (top+bottom)/2, title, 20, rotation=90)


# 每列的横坐标为运行周数，纵坐标为指标的读数。
upper = [
    {4:[1.9, 2, 2.6, 2.9, 2.4, 2.7, 2.4]},
    {8:[3.2,3.3,4.1,3.9,4.6,4.2,3.5,3.8,2.8,4.15,2.5],
     9:[3.0,4.85,4.9,4.22,3.8,4.25,3.0,2.85,4.75,2.9],
     10:[3.55,4.0,4.28,3.9,4.71,4.32,4.78]},
    {27:[2.7,2.58,2.65],30:[3.1,2.92,2.3,1.7,3,2.85,2.2,2.33],
     31:[3.59,2.28],32:[4.02,2.8],34:[3.95,1.8],35:[2.9,2.6,1.7,3.7],
     44:[3.5,3.1,2.78,2.37,2.8,2.56,1.8,2.32]},
    {80:[1.8,1.96,1.7,1.42,1.37,1.2,1.09,.94,.82,1.1,1.46],
     82:[1.73,2,1.7,1.85,1.5],84:[2.32,2.2,1.44,2.02,2.4,2.5,1.92,2.02],
     85:[1.62,1.37,1.18,1.43,1.1,.8],104:[1.2,1.7,2.1,1.9]}
]
lower = [
    {4:[2.35,2.7,3,3.22,3.75,3.52,3.24,3.9]},
    {8:[6.05,4.5,4.2,3.6,5.6,5.0,4.8,5.3,5.05,5.79,7.13,6.98,5.16],
     9:[4.15,5.09,7.48,4.97,5.6,4.23,4.95,4.33,6.71,7.32,5.77,6.48,5.27,4.75,4.5],
     10:[4.75,5.7,7.24,7.93,3.75,5.28,4.08,4.89]},
    {31:[2.05,3.05],34:[.7,1.03,1.21,3.76,3.4],35:[2.16,2.4,3.17,2.85,3.21],
     36:[2.15,3.43,2.94],38:[2.92,2.12],44:[1.5,1.9,2.53,2.69,2.73,3.4,3.88],
     48:[1.64,2.21,3.28,4.85,4.13,2.1,1.33],56:[1.58,2.04,3.18,2.78,3.56,4.16]},
    {80:[1.53,1.83,2.12,1.85,2.03,.86,.63,.4],82:[1.34,1.83,1.27,1.09,1.8,1.65],
     84:[.59,1.96,2.43,1.83,2.0,.95,1.37],85:[.76,1.08,1.96,1.2,1.44],
     104:[1.31,.85,.5]}
]
label(52, 54, "b", 38, weight="bold", family="DejaVu Sans")
for groups, bottom, high, title, stat in [
    (upper, 276.7, 5, "质量 (mg)", "0.786"),
    (lower, 462, 8, "计数 (×10$^6$)", "0.824")
]:
    axes(121.8, 440.5, bottom-159.5, bottom, high, 1 if high==5 else 2, title)
    for t in range(0,101,20):
        x = 121.8 + t*2.896
        line([x,x], [bottom,bottom+8])
        if high==8:
            label(x, 485, str(t), 19)
    for i, group in enumerate(groups):
        for t, values in group.items():
            dots(np.full(len(values), 121.8+t*2.896), bottom-159.5*np.array(values)/high, i)
    label(357, bottom-(130 if high==5 else 143), f"$r$ = −{stat} ($P$ < 000.1)", 18.4)
for i, (x,y,name) in enumerate([(176,264,"初始阶段"),(216,122,"早期阶段"),(233,240,"中期阶段"),(351,266,"后期")]):
    label(x,y,name,17.5,colors[i])
label(281,517,"运行时间（周）",21)

label(509,54,"c",38,weight="bold",family="DejaVu Sans")
axes(566,904,117,463,5,1,"局部质量 (mg)")
for x, i, name in [(601,4,"甲类样本"),(767.5,5,"乙类样本")]:
    dots(x,57.4,i,10.5,1)
    label(x+71,56,name,18.5)

# 柱高、均值误差及各散点的水平偏移与读数
bars = [
    (593.6,2.29,.17,[-8,0,8,-8],[2.7,2.3,2.6,1.9]),
    (628,2.52,.13,[-8,0,8,0,0],[2.3,2.4,2.4,2.7,2.9]),
    (675.8,3.58,.2,[-8,-3,0,3,0,0,0,0,0,0,-8,-3,2,8],
     [2.8,3.7,4.9,3.8,4.6,4.1,4.3,3.9,2.8,2.9,3,2.9,3.1,2.8]),
    (710.2,3.47,.21,[-8,-3,0,0,0,0,0,0,-3,8,0,-3],
     [3.4,3.3,4.8,4.2,4,3.8,3.4,3.5,3.4,3.3,2.6,2.5]),
    (758,3.12,.15,[-8,-3,3,-3,3,-3,3,3,-3,8,0,-8,-3,3,-3],
     [3.1,3.5,3.5,3.9,4,3.7,3.7,3.1,2.9,2.8,2.3,2.8,2.7,2.7,2.9]),
    (792.7,2.03,.11,[-8,-3,0,3,8,0,0,8,-8,-3,3,8,-3,0],
     [2.3,2.3,2.6,2.3,2.3,2.4,2.2,1.6,1.7,1.8,1.7,1.8,1.7,1.9]),
    (847.8,1.78,.09,[-8,0,0,3,0,0,0,-3,3,8,-3,3,0],
     [1.7,2.4,2.2,2.1,2,1.5,1.2,1.9,1.6,1.7,1.7,1.7,1.5]),
    (882.1,1.6,.12,[-8,-3,0,8,0,0,-3,8,8,0,0,-8],
     [2,1.9,2.5,2,1.9,1,1.3,1.2,1.4,1.5,1.9,1.5])
]
for j,(x,height,error,dx,values) in enumerate(bars):
    y=463-height*69.2
    ax.bar(x, y-463, bottom=463,width=26,facecolor=colors[6],edgecolor="black",linewidth=.87)
    dots(x+np.array(dx),463-69.2*np.array(values),4+j%2,10.5,1)
    line([x,x], [y-error*69.2,y+error*69.2])
    for edge in (y-error*69.2,y+error*69.2):
        line([x-7,x+7],[edge,edge])
for x,name in zip([610.7,693.1,775.4,865],["初始","早期","中期","后期"]):
    line([x-30,x+30],[473,473])
    label(x,504,name+"\n阶段",20.5,linespacing=1.02)
for x,end,y,tail,txt in [
    (593.6,628,238.3,243,"无"), (844,886.5,275,280,"无"),
    (669.5,755.1,110.4,150,"无"),(697.7,805.9,97,110.5,"0.0001"),
    (744.5,805.6,172.3,214.4,"0.0001"),(765,860.6,149.2,241.5,"0.0001"),
    (795,895,123.9,253.7,"0.0127")]:
    if end-x < 50:
        line([x,x,end,end],[tail,y,y,tail])
    else:
        line([x,end,end],[y,y,tail])
    label((x+end)/2 if txt!="无" or end-x<50 else x+4,y-10.6,
          "不显著" if txt=="无" else txt,14 if txt=="无" else 18.5)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)


