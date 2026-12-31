# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def _resolve_colors():
    base = ["#d6d6d6", "#919191", "#ffc890", "#fb9400"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.18, .88, 4))
    return base


# 各组均值、误差及重复观测均按图中坐标估读，点的横向偏移仅用于展示。
PANELS = [
    ("区域一", "通用单元", [100, 55, 100, 81], [9, 4, 4, 8],
     [[(-11,89), (-11,107), (0,112), (0,106), (0,95), (11,92)],
      [(-11,55), (-4,57), (-4,49), (4,62), (4,54), (11,56)],
      [(-11,94), (-11,102), (-4,102), (4,98), (11,105), (11,99)],
      [(-11,90), (-6,81), (0,87), (0,66), (6,78), (11,88)]],
     [(4,120,70), (3,111,96)]),
    ("区域二", "采集单元", [100, 47, 100, 28], [31, 8, 24, 5],
     [[(-11,64), (0,142), (0,123), (0,112), (0,92), (11,68)],
      [(-11,56), (0,51), (0,42), (0,33), (11,53), (11,47)],
      [(-11,91), (-11,80), (0,146), (0,103), (11,95), (11,85)],
      [(-11,29), (-4,31), (-4,22), (4,29), (4,23), (11,31)]],
     [(3,147,60), (4,147,44)]),
    ("区域一", "执行单元", [100, 45, 100, 73], [12, 4, 7, 8],
     [[(-11,103), (-11,95), (-11,87), (0,120), (11,105), (11,90)],
      [(-11,45), (-6,48), (0,45), (6,53), (6,46), (11,45)],
      [(-11,103), (0,106), (0,94), (0,88), (11,109), (11,100)],
      [(-4,73), (0,84), (0,58), (4,78), (4,72), (11,76)]],
     [(4,129,63), (4,120,81)]),
    ("区域二", "边界单元", [100, 64, 100, 46], [16, 15, 28, 12],
     [[(-11,100), (0,121), (0,112), (0,85), (0,79), (11,103)],
      [(-11,78), (0,76), (0,61), (0,53), (0,43), (11,78)],
      [(-11,86), (-11,78), (0,147), (0,120), (11,91), (11,79)],
      [(-11,54), (-11,32), (0,64), (0,41), (11,51), (11,34)]],
     [(2,129,89), (3,148,77)])
]

W, H = 785, 748
PT = 72 / 120


def draw_panel(fig, index, panel, colors):
    region, unit, means, errors, samples, brackets = panel
    left = [175, 539][index % 2]
    top = [191, 496][index // 2]
    height = 202.5
    ax = fig.add_axes([left/W, 1-(top+height)/H, 202/W, height/H])
    ax.set(xlim=(0,202), ylim=(0,150), xticks=[], yticks=[0,50,100])
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["bottom","left"]].set_linewidth(1.35*PT)
    ax.tick_params(axis="y", width=1.3*PT, length=8*PT, pad=12*PT, labelsize=23*PT)
    ax.set_ylabel("相对信号\n输出水平 (%)", size=25*PT, linespacing=1.12)
    ax.yaxis.set_label_coords(-.51,.5)
    for y, label in [(top-69,region),(top-39,unit)]:
        fig.text((left+101)/W,1-y/H,label,ha="center",va="center",
                 fontsize=(24 if index < 2 else 26)*PT)
    centers = np.array([31,70,132,171])
    ax.bar(centers, means, width=30, color=colors, edgecolor="black", linewidth=1.35*PT)
    ax.errorbar(centers, means, yerr=errors, fmt="none", color="black",
                capsize=4.5*PT, elinewidth=1.35*PT, capthick=1.35*PT)
    for x, points in zip(centers, samples):
        dx, values = np.array(points).T
        ax.scatter(x+dx, values, s=(8.1*PT)**2, facecolors="white",
                   edgecolors="black", linewidths=1.3*PT, zorder=4)
    for (a,b), (count,lo,hi) in zip(centers.reshape(2,2), brackets):
        ax.plot([a,a,b,b],[lo,150,150,hi],color="black",lw=1.4*PT,clip_on=False)
        ax.text((a+b)/2,151,"*"*count,ha="center",va="bottom",
                fontfamily="DejaVu Sans",weight="bold",fontsize=25*PT,clip_on=False)


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(W/120,H/120),facecolor="white")
    fig.text(276/W,1-51/H,"系统内目标信号抑制",ha="center",va="center",size=26*PT)
    for x, i, label in [(54,1,"方案一抑制组"), (291,2,"方案二对照组"), (495,3,"方案二抑制组")]:
        fig.add_artist(Rectangle((x/W,1-103/H),24/W,23.5/H,transform=fig.transFigure,
                                 linewidth=1.35*PT,edgecolor="black",facecolor=colors[i]))
        fig.text((x+39)/W,1-91/H,label,ha="left",va="center",size=26*PT)
    for i, panel in enumerate(PANELS):
        draw_panel(fig,i,panel,colors)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
