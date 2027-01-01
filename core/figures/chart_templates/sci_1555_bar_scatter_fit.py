# -*- coding: utf-8 -*-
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    edges = ["#606060", "#4454a8", "#ec9036"]
    fills = ["#d3d2d1", "#828ec0", "#fac88d"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        edges = [pal[i % len(pal)] for i in range(3)]
    elif os.getenv("NMA_FIG_CMAP"):
        edges = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.15, 0.5, 0.8])
    else:
        return edges, fills
    return edges, [0.54 * np.array(matplotlib.colors.to_rgb(c)) + 0.46 for c in edges]


edges, fills = _resolve_colors()
fig = plt.figure(figsize=(843/120, 494/120))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 843), ylim=(494, 0))
ax.set_axis_off()


def line(x, y, u, v, color="black", width=0.8):
    ax.plot([x, u], [y, v], color=color, lw=width, solid_capstyle="butt")


def label(x, y, s, size=12, **kwargs):
    ax.text(x, y, s, ha="center", va="center", fontsize=size, **kwargs)


def bar(x, top, cap, group, points, baseline=393.6, width=21.2):
    # 原图读数采用画布坐标，断轴上下两段的比例不同。
    color = edges[group]
    ax.bar(x, top - baseline, bottom=baseline, width=width,
           color=fills[group], edgecolor=color, linewidth=1.35)
    line(x, top, x, cap, color)
    line(x-6.5, cap, x+6.5, cap, color)
    dx, y = np.array(points).T
    ax.scatter(x+dx, y, s=24, marker="o" if group == 0 else "s",
               color=color, linewidths=0, zorder=2.5)


def significance(x1, x2, y, n, vertical=False):
    line(x1, y, x2, y)
    label((x1+x2)/2, y-(9+6.5*n if vertical else 9), "*"*n, 17,
          fontfamily=["Arial", "DejaVu Sans"], weight="bold", rotation=90 if vertical else 0, zorder=5)


# 左图每个工况依次为对照、方案一、方案二。保留重合样本的横向错位。
groups = [
    [(169,152.5,[(0,103),(0,137),(0,156),(-8,183),(8,180)]),
     (373.5,365.5,[(0,354),(0,376),(-7,381),(8,381)]),
     (339.5,338,[(0,316),(-7,337),(3,335),(7,342),(-7,346),(4,348)])],
    [(169,155.5,[(-8,132),(8,127),(0,146),(-8,183),(8,185),(0,195)]),
     (362,354.5,[(0,342),(-7,365),(0,366),(7,367),(-7,372)]),
     (342,335.5,[(4,323),(0,324),(-6,342),(5,344),(-7,348),(7,348)])],
    [(142.5,140,[(-3,134),(3,134),(-8,146),(8,144),(0,151),(-4,157)]),
     (362,357.5,[(0,351),(0,362),(7,363),(-8,365),(-7,368)]),
     (288,277.5,[(0,251),(-8,277),(8,278),(-7,294),(7,297),(0,321)])],
    [(135,123,[(0,96),(0,139),(-8,149),(8,150),(0,152),(0,161)]),
     (350,344.5,[(8,341),(0,348),(8,351),(-8,355)]),
     (271.5,260.5,[(0,230),(0,261),(2,272),(-4,281),(7,285),(-8,289)])],
]
for i, group in enumerate(groups):
    center = 207.2 + 90.3*i
    for j, (top, cap, points) in enumerate(group):
        bar(center + (j-1)*26.2, top, cap, j, points)
    line(center, 393.6, center, 403)
    label(center-8, 431, "工况"+"一二三四"[i], 11.3, rotation=45)
    significance(center-5, center+28.5, [298,298,221.5,212][i], [2,1,3,3][i], True)

for x in [157.3, 181, 271.3, 361.6, 451.9]:
    half = 1.5 if x == 157.3 else 13
    ax.axhspan(197.3, 214.6, xmin=(x-half)/843, xmax=(x+half)/843,
               color="white", lw=0, zorder=3)
line(157.3, 94.4, 157.3, 393.6)
line(157.3, 393.6, 528.3, 393.6)
for y, value in [(94.4,"0.06"),(145.8,"0.04"),(197.3,"0.02"),
                 (214.6,"0.010"),(304.1,"0.005"),(393.6,"0")]:
    line(147.8, y, 157.3, y)
    ax.text(135.5, y+{197.3:-5,214.6:3}.get(y,0), value,
            ha="right", va="center", fontsize=11.6, fontfamily=["Arial", "DejaVu Sans"], zorder=4)
label(55, 243, "指标一的归一化信号强度", 13.2, rotation=90)

# 右图负值从零线向下延伸。
bar(715.5,197.5,179.5,0,[(0,134.5),(-3,173.5),(3,173.5),(-9,193.5),
                           (-3,199.5),(3,200),(9,198.5),(0,286)],195,24)
line(715.5,197.5,715.5,210,edges[0])
line(709,210,722,210,edges[0])
bar(745.3,339.5,326.5,1,[(0,298),(-9.5,356.5),(0,355),(9.5,355)],195,24)
bar(774.9,258.2,241.5,2,[(0,171.5),(0,215),(-9.5,274),(9.5,275.5),
                          (-9.5,284),(9.5,291.5),(0,308.5)],195,24)
for x, y, stop, color in [(745.3,339.5,352.5,edges[1]),(774.9,258.2,278.5,edges[2])]:
    line(x,y,x,stop,color)
    line(x-6.5,stop,x+6.5,stop,color)
line(689,95.1,689,394.2)
line(689,394.2,801.8,394.2)
line(689,195,801.8,195,width=1.15)
for y, value in zip(np.linspace(95.1,394.2,4), ["50","0","−50","−100"]):
    line(680.7,y,689,y)
    ax.text(674,y,value,ha="right",va="center",fontsize=11.6,fontfamily=["Arial", "DejaVu Sans"])
label(595,244,"指标二总量变化率（%）\n（相对于对照组）",13,rotation=90,linespacing=0.92)
significance(713.3,744.8,121,3)
significance(713.3,775.2,93.5,1)
significance(743,774.5,66.5,1)
for x, letter in [(52,"p"),(581,"q")]:
    label(x,48,letter,22,fontfamily="DejaVu Sans",weight="bold")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)

