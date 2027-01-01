# -*- coding: utf-8 -*-
"""三区、双组单位计数。各点及误差线按图中刻度估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgb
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
    edges = ["#090909", "#e51c06"]
    fills = ["white", "#fbeae8"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        edges = [palette[i % len(palette)] for i in range(2)]
    elif os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        edges = [cmap(.15), cmap(.78)]
    else:
        return edges, fills
    return edges, [0.73 + 0.27 * np.array(to_rgb(c)) for c in edges]


# Each row contains the estimated mean, error and horizontal offsets per count.
groups = [
    (16.5, .94, {10:[0], 12:[0], 13:[9], 14:[-18,-9,0,18],
                16:[-5,5],18:[-18,-9],19:[0,9],20:[-18],22:[0],27:[0]}),
    (17.2, 1.42, {12:[-18,6],13:[-6,18],15:[-18,-6,6,18],
                17:[-18,18],18:[-6,6],20:[-6],21:[6],24:[0],32:[0]}),
    (12.5, .6, {7:[0],10:[4],11:[-11,-3,11],12:[-18,-3,4,18],
                13:[-3,11],14:[-11,4],15:[11],16:[-11,-4],17:[4]}),
    (11.55, .56, {8:[-3,3],10:[-7,3,8,13],11:[-18,-12,0,18],
                12:[-7,13],13:[8],14:[-3,3],15:[-8]}),
    (11.1, .47, {8:[-11,4],9:[-4,11],10:[-11,4],11:[-4,11],
                12:[-18,-11,4,18],13:[-4,11,18],14:[-18,-11]}),
    (10.9, .58, {8:[-18,-4,11,18],9:[-11,4],11:[-11,4],
                12:[-18,-4,11],13:[-11,4,18],15:[-4,4]})
]


def draw():
    edges, fills = _resolve_colors()
    fig = plt.figure(figsize=(556/120, 485/120), dpi=240)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(12,568), ylim=(497,12))
    ax.set_axis_off()

    def label(x, y, s, size=29, **kw):
        ax.text(x, y, s, ha="center", va="center", fontsize=size*.6, **kw)

    def line(x1, y1, x2, y2, color="black", width=.85, **kw):
        ax.plot([x1,x2], [y1,y2], color=color, lw=width, solid_capstyle="butt", **kw)

    def ordinate(n):
        return 342.3 - 6.14*n

    label(304, 51, "第18天")
    label(51, 218, "每单位的信号计数", rotation=90)
    for x, group in zip((186,302,428), "DJI"):
        label(x, 367, group, 30, fontfamily="Arial")
    for x, color in [(246.5,"black"),(363.7,"#666666")]:
        line(x,342,x,94,color,.76,ls=(0,(5.2,2.8)))
    for tick in np.arange(0,40.1,2.5):
        y = ordinate(tick)
        major = tick % 10 == 0
        line(118 if major else 122.7,y,128,y)
        if major:
            label(105 if tick == 0 else 98, y-1, str(int(tick)), 25, fontfamily="Arial")

    for k, (x, (mean,error,rows)) in enumerate(zip((159.5,214.6,277.3,332.3,395.3,450.2),groups)):
        edge, fill = edges[k%2], fills[k%2]
        ax.bar(x, mean*6.14, width=45.4, bottom=ordinate(mean), color=fill,
               edgecolor=edge, lw=.79)
        ax.errorbar(x, ordinate(mean), yerr=6.14*error, color=edge, lw=.76,
                    fmt="none", capsize=8.2, capthick=.76)
        points = [(x+dx,ordinate(count)) for count,offsets in rows.items() for dx in offsets]
        ax.scatter(*zip(*points), s=6.12**2, facecolors="white", edgecolors=edge,
                   linewidths=.76, zorder=4)
    line(128,96.5,128,342.3)
    line(128,342.3,481.8,342.3)
    for j, x in enumerate((75,338.3)):
        ax.add_patch(Rectangle((x,432.5),28.3,28.2,fc=("#fff4e2" if j and isinstance(fills[j], str) else fills[j]),
                               ec=edges[j],lw=.85))
        suffix = ("甲/甲", "乙/乙")[j]
        label(x+100, 445, r"系统$_{\mathrm{E}}$+7级", 28.7)
        label(x+195, 438, suffix, 17.5)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


