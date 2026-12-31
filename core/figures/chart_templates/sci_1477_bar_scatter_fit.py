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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def fill_color():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        return list(get_palette("auto"))[0]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.55)
    return "#FA2500"


# 各列依次为对照及处理后 0、1、3、7、21 天。柱高、误差及点值均由原图估读。
# 每个观测点为 (组内横向偏移, 指标值)。
panels = [
    (97, 231, 6, [3.70, 1.37, 1.20, 2.20, 2.63, 2.68],
     [.40, .36, .35, .45, .33, .32],
     [[(0,5.95),(-3,4.30),(3,4.41),(0,3.84),(-6,2.57),(0,2.75),(6,2.60)],
      [(-3,2.65),(3,2.56),(-6,1.46),(0,1.27),(-6,.56),(0,.70),(6,.65)],
      [(0,2.92),(-3,1.36),(3,1.35),(0,1.00),(-6,.71),(0,.73),(6,.73)],
      [(-6,3.62),(6,3.60),(0,2.75),(0,2.15),(0,1.74),(-6,.84),(6,.91)],
      [(0,3.76),(0,3.24),(-6,2.83),(6,2.95),(0,1.83),(0,1.40)],
      [(-6,3.43),(6,3.31),(0,2.49),(-6,2.13),(6,2.22)]],
     [(144,141,"***"),(172.5,129,"***")]),
    (389.5, 233, 20, [14.15, 6.18, 6.43, 6.82, 8.17, 14.22],
     [1.44, .92, 1.06, 1.19, 1.56, .8],
     [[(-6,18.35),(6,18.10),(0,16.50),(0,15.08),(0,12.53),(0,10.55),(0,8.85)],
      [(-3,9.19),(3,8.86),(0,6.80),(-6,5.34),(0,4.72),(6,5.45),(0,3.97)],
      [(0,10.15),(-3,8.33),(3,8.60),(0,5.78),(-6,3.95),(0,4.64),(6,4.51)],
      [(0,11.64),(0,9.18),(-6,7.10),(0,6.30),(6,6.48),(-6,4.03),(6,4.26)],
      [(0,14.45),(0,9.26),(0,8.32),(-6,7.10),(6,6.70),(0,4.15)],
      [(0,16.55),(0,15.60),(-6,14.50),(6,13.92),(0,11.22)]],
     [(438,139,"**"),(467,125,"**"),(492,117,"**")])
]

W, H = 609, 347
fig = plt.figure(figsize=(W/72, H/72), dpi=240)


def label(x, y, s, size=20, rotation=0, numeric=False):
    fig.text(x/W, 1-y/H, s, ha="center", va="center", rotation=rotation,
             fontsize=size, **({"family": ["Arial","DejaVu Sans"]} if numeric else {}))


for i, (left, bottom, limit, means, errors, samples, marks) in enumerate(panels):
    ax = fig.add_axes([left/W, (H-bottom)/H, 179.5/W, 179.5/H])
    ax.set(xlim=(0,179.5), ylim=(0,limit), xticks=[], yticks=[0,limit/2,limit])
    ax.spines[["top","right"]].set_visible(False)
    for side in ("left","bottom"):
        ax.spines[side].set_linewidth(2.35)
    ax.tick_params(axis="y", length=7.8, width=2.25, pad=5.5, labelsize=20.7)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily(["Arial","DejaVu Sans"])
    xx = 19 + np.arange(6)*28.2
    ax.bar(xx, means, width=16.3, color=["white"]+[fill_color()]*5,
           edgecolor="black", linewidth=2.55, yerr=errors,
           error_kw=dict(elinewidth=1.05, capsize=5.1, capthick=1.0))
    for x, group in zip(xx,samples):
        dx, yy = np.array(group).T
        ax.scatter(x+dx, yy, s=54, color="black", linewidths=0, clip_on=False, zorder=4)
    for x, y, stars in marks:
        label(x, y, stars, 27, numeric=True)
    label(left+16, 265, "对照组", 18, 90)
    for x, day in zip(xx[1:], ("0","1","3","7","21")):
        label(left+x-2.3, 244, day, 20.7, numeric=True)
    fig.add_artist(plt.Line2D([(left+45)/W,(left+159)/W], [1-255.5/H]*2,
                              transform=fig.transFigure, lw=1.6, color="black"))
    label(left+102, 270, "处理后", 18)
    label(left+102, 295, "时间（天）", 18)

label(49, 141, "状态占比 (%)", 19, 90)
label(314, 147, "两种状态间的切换频率", 19, 90)
label(339, 147, r"($\mathrm{h}^{-1}$)", 20.5, 90)
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.text(0, 0, " ", fontsize=1, ha="left", va="bottom")
fig.text(1, 1, " ", fontsize=1, ha="right", va="top")
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)

