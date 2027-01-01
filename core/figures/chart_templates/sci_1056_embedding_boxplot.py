# -*- coding: utf-8 -*-
"""三项指标的双组占比。散点和箱线统计量均为读图估计值。"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[0], pal[1 % len(pal)]]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.28, 0.83])
    return ["#1B78AD", "#F4811F"]


# 箱线依次为下须、下四分位数、中位数、上四分位数、上须。
BOXES = [
    [(0, 1.2, 2.58, 4.22, 8.95), (0, 2.25, 6.1, 9.48, 16.65)],
    [(0.2, .65, 1.51, 3.5, 7), (0, 1.25, 3.76, 6.15, 11.45)],
    [(0, .16, .64, 1.59, 3.55), (0, .47, 1.53, 3.09, 6.57)],
]
# 纵坐标为百分比，横向偏移以组间距的百分之一计。
POINTS = [
    [
        ([9.2,9.65,6.55,6.15,4.5,5.35,4.2,3.35,3,2.8,2.55,1.8,1.65,1.1,.3,.55,0],
         [8,12,6,7,5,7,14,14,-7,-8,8,14,3,-14,6,8,-13]),
        ([30.5,16.2,16.7,14.8,15.5,13,13.3,12.55,12.8,12.1,11.55,11.8,11.25,
          9.5,9.4,9.2,8.65,8.45,7.95,7.8,7.25,8.3,6.65,6.8,6.05,5.95,5.45,4.7,5.5,
          3.7,3.55,3.4,4.4,4.22,3.85,3.35,2.1,1.8,1.75,2.1,2.3,1.15,.62,.06,.2,.12],
         [-3,8,-1,-8,-10,11,-4,-10,-15,5,12,11,-4,
          12,-4,8,-13,-10,-11,-2,4,6,13,-5,-2,-15,-10,13,6,
          -11,-7,0,4,-14,-5,12,12,-14,-11,-2,5,9,7,-14,-15,-8]),
    ],
    [
        ([6.99,6.42,6.38,5.6,4.22,3.63,3.7,2.9,2.22,1.89,1.68,1.93,1.36,.96,.92,.83,.42,.19,.18],
         [13,4,-3,15,5,-9,3,-13,-1,8,3,3,8,13,-6,9,-12,-12,1]),
        ([14.3,13.7,11.45,11.06,10.06,10.33,8.93,9.17,8.52,8.15,7.84,7.1,7.05,6.44,
          6.68,6.17,6.1,5.93,6.05,5.58,5.72,5.02,4.53,4.17,4.57,3.8,3.64,3.83,3.23,4.15,
          3.14,2.96,2.25,2.28,1.91,1.8,1.91,1.29,1.54,.83,.79,.54,.67,.25,.15,.83,.74,0],
         [-1,-2,-8,4,1,4,5,0,4,-8,-4,-8,13,-12,
          -10,13,-9,11,10,14,-4,1,-10,11,4,2,12,-14,-11,-14,
          2,-14,1,-14,7,-12,2,-7,-8,11,6,13,-11,-6,11,9,6,-9]),
    ],
    [
        ([3.93,3.41,2.69,2.38,2.08,2.01,1.67,1.46,1.51,1.08,.72,.71,.48,.45,.43,.16,.03,.17,.14,0],
         [0,-11,14,14,-2,-9,-11,13,4,-10,-9,0,-12,7,4,-13,-12,-7,12,12]),
        ([8.1,6.51,6.36,6.31,6.05,5.66,4.99,5.09,4.72,4.39,4.14,3.99,3.37,3.36,3.35,3.34,
          3.08,2.98,2.69,2.52,2.26,2.42,2.13,2.09,1.86,1.96,1.64,1.63,1.44,1.27,1.28,1.23,
          .98,.96,.93,.98,.69,.66,.55,.42,.32,.26,.13,.09,.15,.19,.13,.22,.15,-.07],
         [2,12,-2,-13,7,-6,6,6,2,3,-5,-4,12,-5,6,-3,
          4,-11,-9,6,6,-6,-12,-11,7,-9,-4,-10,11,-14,0,-8,
          12,-14,-2,12,-4,10,14,-10,4,-12,7,-13,4,-9,-5,0,-4,-11]),
    ],
]


def draw():
    unit = .5
    width, height = 1114, 829
    fig = plt.figure(figsize=(width*unit/72, height*unit/72))
    fig.text(.013, .015, " ", fontsize=1)
    fig.text(.986, .982, " ", fontsize=1)
    colors = _resolve_colors()
    fig.text(46/width, 1-71/height, "b", fontsize=16, family="DejaVu Sans", weight="heavy")
    fig.text(90/width, 1-434/height, "各类型信号占比 (%)", rotation=90,
             ha="center", va="center", fontsize=11.7)
    for k, (left, right, step, p, offset) in enumerate([
        (169,404,10,"0.0018",10), (492,729,5,"0.015",13), (830,1066,2.5,"0.025",-6)
    ]):
        ax = fig.add_axes([left/width, 84/height, (right-left)/width, 623/height])
        stats = [dict(zip(("whislo","q1","med","q3","whishi"), s)) for s in BOXES[k]]
        line = dict(color="black", linewidth=.64)
        ax.bxp(stats, positions=[0,1], widths=.75, showfliers=False, showcaps=False,
               boxprops=line, medianprops=line, whiskerprops=line, manage_ticks=False)
        for i, (values, jitter) in enumerate(POINTS[k]):
            x = i + np.array(jitter)/100
            ax.scatter(x, values, s=83, c=[colors[i]], edgecolors="white", linewidths=.85, zorder=3)
            ax.scatter(x, values, s=80, facecolors=[colors[i]], edgecolors="black", linewidths=.7, zorder=4)
        ax.set_xlim(-.6,1.6)
        ax.set_ylim(*[(-2, 42), (-.9, 18.9), (-.5, 10.5)][k])
        ticks = np.arange(4 if k == 1 else 5)*step
        ax.set_yticks(ticks, [f"{v:.1f}" if k==2 and v else str(int(v)) for v in ticks])
        ax.set_xticks([0,1], ["甲组", "乙组"])
        ax.tick_params(length=3.5, width=.64, labelsize=11.8, pad=5)
        for spine in ax.spines.values():
            spine.set_linewidth(.64)
        ax.set_title(["指标一", "指标二", "复合指标"][k], fontsize=12, pad=8)
        center = .5+offset/(right-left)
        space = (45 if k==0 else 37)/(right-left)
        ax.text(center, .875, p, transform=ax.transAxes, ha="center", va="bottom", fontsize=11.8)
        ax.plot([center-space,center+space],[.868,.868], transform=ax.transAxes, **line)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.305, facecolor="#FFFFFF")
    plt.close(fig)

