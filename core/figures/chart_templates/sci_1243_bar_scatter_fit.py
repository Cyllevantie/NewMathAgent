# -*- coding: utf-8 -*-
"""五项指标的分组比较。读图估计柱高、误差与观测值，星号沿用原图。"""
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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [(pal[i % len(pal)],) * 2 for i in range(2)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [(cmap(v),) * 2 for v in (0.2, 0.7)]
    return [("#F2BCA4", "#F4CFBE"), ("#A6CD94", "#82B66A")]


# 每行依次为柱高、误差半宽和三个散点的读数
samples = [
    [(6.47, 1.02, 5.91, 7.79, 6.21), (8.25, .92, 9.07, 7.51, 8.56),
     (23.27, 1.26, 24.66, 23.48, 22.11), (15.35, 1.18, 16.81, 15.30, 14.40),
     (27.36, .79, 28.28, 26.68, 27.51)],
    [(3.77, .42, 3.51, 4.27, 3.78), (3.03, .48, 2.68, 3.60, 2.91),
     (14.48, .66, 15.10, 13.80, 14.66), (10.87, .71, 11.56, 10.16, 10.89),
     (6.57, .58, 7.06, 5.92, 6.71)]
]
W, H, unit = 886, 740, .4
fig = plt.figure(figsize=(W*unit/72, H*unit/72), dpi=240)
ax = fig.add_axes([166/W, 103/H, 672/W, 581/H])
ax.set(xlim=(0, 672), ylim=(0, 30))
centers = 72.5 + np.arange(5)*131.3
palette = colors()
for group, series in enumerate(samples):
    edge, dot = palette[group]
    fill = ["#E9E8E8", "#F4F5F5"][group]
    if edge == dot:
        fill = np.array(matplotlib.colors.to_rgb(edge))*.32 + .68
    for i, (mean, err, *points) in enumerate(series):
        x = centers[i] + (group-.5)*54.4
        ax.bar(x, mean, width=39.6, color=fill, edgecolor=edge, lw=5.4*unit)
        ax.errorbar(x, mean, yerr=err, color=dot, elinewidth=3*unit,
                    capsize=10.5*unit, capthick=3*unit, fmt="none", zorder=3)
        offsets = (0, 0, 0) if group == 0 and i in (2, 3) else (
            (-13.5, -13.5, 13.5) if (group and i >= 2) or i == 4 else (-13.5, 0, 13.5))
        ax.scatter(x+np.array(offsets), points, s=(18*unit)**2,
                   facecolors="none", edgecolors=dot, lw=5.2*unit, zorder=4)
    y = 123.6 + group*33.5
    fig.add_artist(Rectangle((183/W, 1-(y+22)/H), 41/W, 22/H,
                   transform=fig.transFigure, facecolor=fill,
                   edgecolor=dot if group else edge, lw=3.3*unit))
    fig.text(239/W, 1-(y+11)/H, ["工况一对照组", "工况一处理组"][group],
             va="center", fontsize=27*unit)

for center, top, stars in zip(centers, [451, 429.5, 118.5, 275, 60.5], [2,3,3,3,3]):
    left = center - 27
    right = center + 38
    level = (637-top)*30/581
    ax.plot([left,left,right,right], [level-.64,level,level,level-.64],
            lw=3.8*unit, color="#2B2422", solid_capstyle="butt", clip_on=False)
    ax.text((left+right)/2, level+.22, "*"*stars, ha="center", va="center",
            fontsize=32*unit, color="#2B2422", fontfamily="DejaVu Sans", clip_on=False)
ax.set_xticks(centers, ["指标甲", "指标乙", "指标丙", "指标丁", "指标戊"])
ax.set_yticks(range(0,31,5))
ax.set_ylabel("各项指标相对于基准值的水平", fontsize=40*unit, labelpad=8)
ax.spines[["top","right"]].set_visible(False)
for side in ("bottom", "left"):
    ax.spines[side].set_linewidth(5.5*unit)
ax.tick_params(width=5.5*unit, length=10.5*unit, pad=2.2, labelsize=37*unit)
for tick in ax.get_yticklabels():
    tick.set_fontfamily("Arial")
    tick.set_fontsize(43*unit)
for x, y in [(0,0),(1,1)]:
    fig.text(x,y," ",ha="right" if x else "left",va="top" if y else "bottom",fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)
