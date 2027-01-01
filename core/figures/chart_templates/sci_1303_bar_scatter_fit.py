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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.18, .84, 4))
    return ["#B1B1B1", "#91C6B2", "#EBA079", "#0875C2"]


# 按原图坐标估读。各组分别记录柱高、误差半长、样本读数和横向避让位置。
panels = [
    ("指标一（均值）", 181, 527.4, 215, 150, "***", [
        (145, 84, [301,242,235,195,192,166,162,160,109,71,67,64,57,48],
         [0,2,0,1,-1,2,-2,0,0,-2,0,2,2,-2]),
        (272, 86, [422,373,371,349,295,288,288,274,232,200,183,148,145],
         [0,1,-1,0,0,-2,2,0,0,0,0,1,-1]),
        (143, 81, [312,294,251,169,159,146,122,111,108,105,99,89,88,78,77,75],
         [0,0,0,.7,-.7,0,0,-2,-.7,.7,-2,2,-.7,1,-.7,-2])
    ]),
    ("指标二（均值）", 481.6, 527.4, 215, 100, "*", [
        (117, 56, [245,189,177,175,117,110,106,98,96,87,83,69,60,53],
         [0,0,2,-2,2,-2,2,-2,2,-2,2,0,0,0]),
        (178, 72, [280,258,256,229,225,224,185,161,142,128,82,81,80],
         [0,1,-1,2,-2,0,0,0,0,0,0,2,-2]),
        (126, 45, [210,203,161,154,151,147,131,126,123,107,100,98,92,59,54],
         [2,0,0,2,-2,2,-2,0,-2,2,0,-2,2,1,-1])
    ]),
    ("指标三（均值）", 808, 525.5, 209.7, 400, "*", [
        (581, 145, [790,782,750,686,681,616,607,549,537,536,472,421,419,418],
         [-2,0,0,1,-1,-1,1,0,-2,2,0,-2,0,2]),
        (701, 126, [876,859,758,750,739,708,706,695,671,656,557,385],
         [-.6,.7,2,1,-2,-2,1,2,0,0,0,0]),
        (619, 149, [943,876,842,658,638,634,599,577,562,528,524,520,501,445],
         [0,0,0,-1,0,1,1,-1,0,-2,0,2,0,0])
    ])
]

W, H = 1054, 738
ink = "#0C0B08"
fig = plt.figure(figsize=(W/100, H/100), facecolor="white")
colors = _resolve_colors()


def label(x, y, content, size=22, **kwargs):
    fig.text(x/W, 1-y/H, content, ha="center", va="center", fontsize=size, **kwargs)


label(62, 68, "E", 45, weight="bold", fontname="Arial", color="#181818")
label(576, 86, "系统正响应，工况甲", 21)
label(941, 86, "初期组", 21, color=colors[3])
fig.add_artist(plt.Line2D([141.5/W, 1008/W], [1-111.3/H]*2,
                          color="#171717", lw=2.1, solid_capstyle="butt"))

for title, left, baseline, top, step, stars, groups in panels:
    ax = fig.add_axes([left/W, 1-baseline/H, 156/W, (baseline-top)/H])
    ax.set(xlim=(-.65, 2.65), ylim=(0, step*3), xticks=[0,1,2],
           yticks=np.arange(4)*step)
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("bottom", "left"):
        ax.spines[side].set(linewidth=2.1, color=ink)
    ax.tick_params(axis="both", direction="out", length=22.4, width=2.1,
                   pad=7, colors=ink, labelsize=24)
    for tick in ax.get_yticklabels():
        tick.set_fontname("Arial")
    ax.tick_params(axis="x", labelbottom=False)
    # 沿 45 度基线逐字排版，保持窄列下相邻组名的净空。
    for index, name in enumerate(["对照组", "一级干预组", "二级干预组"]):
        for j, char in enumerate(reversed(name)):
            shift = j * 21
            label(left + (index+.65)*156/3.3 - 9 - shift, baseline+52+shift,
                  char, 15.4, rotation=45, color=ink)
    for i, (height, error, readings, offsets) in enumerate(groups):
        ax.bar(i, height, width=.565, color=colors[i], edgecolor=ink, linewidth=2)
        ax.errorbar(i, height, yerr=error, color=ink, fmt="none", capsize=5.5,
                    capthick=2.1, elinewidth=2.1)
        ax.scatter(i + np.array(offsets)*.12, readings, s=34, facecolors="none",
                   edgecolors=ink, linewidths=2.05, zorder=4)
    label(left+78, 148, title, 20.5)
    center = left + (53 if stars == "*" else 47)
    label(center, 200, stars, 19, weight="bold", fontname="Arial", color=ink)
    fig.add_artist(plt.Line2D([(center-20)/W, (center+20)/W], [1-200.9/H]*2,
                              color=ink, lw=2.1, solid_capstyle="round"))

fig.text(.0095, .01355, " ", fontsize=1)
fig.text(.9905, .98645, " ", fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight")
plt.close(fig)

