# -*- coding: utf-8 -*-
"""面板 H。箱线统计和散点均由参考图目测估读，显著性沿用图中标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgba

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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.14, .9, 4))
    return ["#929292", "#72b9e1", "#ff7c77", "#008e00"]


# 横向位置、色号、点形、五数概括、(相对横移，观测值)
groups = [
    (333, 0, "s", (11, 17.5, 28.5, 32, 56),
     [(0,56),(0,49),(15,35),(0,33),(-15,34),(-14,30),(14,28),(25,26),
      (-25,25),(0,24),(15,21),(-15,21),(0,21),(20,11),(5,13),(-19,12),
      (-10,14),(10,13)]),
    (434, 1, "^", (0, 5.5, 12, 22.7, 47),
     [(0,46),(-8,47),(-8,28),(-17,24),(17,21),(-8,19),(9,19),(0,23),
      (-24,12),(8,11),(-17,7),(0,7),(17,6),(-24,3),(-8,3),(25,3),(8,2)]),
    (535, 2, "^", (17, 32.5, 39, 47, 75),
     [(0,73),(-12,75),(0,62),(13,49),(25,43),(13,42),(-12,40),(0,41),
      (-24,38),(13,35),(25,35),(-12,32),(0,33),(13,27),(0,25),(0,17)]),
    (637, 3, "^", (0, 5.5, 8, 18.5, 38),
     [(0,38),(0,28),(8,25),(0,16),(-8,16),(8,13),(-8,19),(0,8),(-16,5),
      (-25,4),(-8,6),(8,7),(17,4),(0,5),(25,2),(8,0)]),
    (738, 1, "o", (0, 0.5, 5, 14, 52),
     [(0,52),(0,26),(-8,18),(-3,14),(8,15),(2,15),(0,7),(-19,5),
      (-25,1),(-13,2),(-8,5),(-3,0),(18,0),(12,1),(8,1),(25,1.5)]),
    (839, 2, "o", (8, 22.8, 32, 62, 109),
     [(0,109),(13,91),(0,86),(0,78),(0,63),(-13,45),(0,46),(13,43),(-13,33),
      (0,36),(25,32),(-25,30),(0,27),(13,30),(13,22),(0,19),(-13,19),(13,14),(-13,8)]),
    (941, 3, "o", (0, 0, 1, 3, 10),
     [(0,10),(-22,6),(24,0),(-10,0),(12,1),(-4,0),(6,3),(-25,1),(-16,3),
      (-16,4),(21,5),(3,1)]),
]


def main():
    palette = colors()
    fig = plt.figure(figsize=(1029.2 / 144, 651.2 / 144))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(14.4, 1043.6)
    ax.set_ylim((542-665.6)/2.82, 527.6/2.82)
    ax.set_axis_off()

    def line(xs, ys, **kw):
        ax.plot(xs, ys, lw=2.75, color="black", solid_joinstyle="miter",
                solid_capstyle="round", **kw)

    def label(x, y, s, size=26, **kw):
        ax.text(x, y, s, ha="center", va="center", fontsize=size, fontfamily="Arial" if s.isascii() else "sans-serif", **kw)

    for x in (387.5, 685.5):
        ax.plot([x,x],[0,153], color="#a7a9ac", lw=2.7, ls=(0,(1.15,1.3)))
    line([244,266,266,1009,1009], [150,150,0,0,-8.4], zorder=3)
    for val in (0,50,100,150):
        line([244,266],[val,val])
        ax.text(234, val-1, str(val), fontsize=26, fontfamily="Arial", ha="right", va="center")
    for x in (266,387.5,685.5):
        line([x,x],[0,-8.4])
    for x, title in [(282,"基准组"),(534,"工况一"),(836,"工况二")]:
        label(x,-21,title,27)
    label(120,76,"每个区域的单元数",27,rotation=90)
    label(63,168,"H",32,weight="bold")

    for x, idx, marker, stats, points in groups:
        low,q1,med,q3,high = stats
        color = palette[idx]
        line([x,x],[low,q1])
        line([x,x],[q3,high])
        for y in (low,high):
            line([x-17,x+17],[y,y])
        ax.add_patch(Rectangle((x-31.5,q1),63,q3-q1,fc=to_rgba(color,.23),
                               ec="black", lw=2.8,zorder=3))
        line([x-31,x+31],[med,med],zorder=3)
        dx, values = np.asarray(points).T
        ax.scatter(x+dx,values,marker=marker,s=81,facecolor=color,edgecolor="black",
                   linewidth=.88,zorder=4)

    # 括号两端分别按所比较的组别上界确定高度
    for x1,x2,y1,y2,top,tx,ty,p in [
        (333,838.5,154,119,110,597,77,"0.0107"),
        (330.5,532,342,193,180,443,154,"0.0011"),
        (434,535.5,388,260,251.5,481,221,"<0.0001"),
        (535.5,636,321,408,312,571,287,"<0.0001"),
        (737.5,837.5,353,170,162,777,137,"<0.0001"),
        (838,939,221,449,210.5,867,188,"<0.0001")]:
        line([x1,x1,x2,x2],(542-np.array([y1,top,top,y2]))/2.82,zorder=5)
        label(tx,(542-ty)/2.82,p,zorder=6)

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

