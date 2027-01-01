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
plt.rcParams["savefig.pad_inches"] = 0

# 各行是一个样本的六项相对权重，按图例列序排列。数据由参考图估读。
GROUPS = [
    [
        (10,280,2,20,0,3),(12,285,0,15,1,2),(5,298,1,9,0,2),(11,277,1,22,0,4),
        (7,279,4,22,2,1),(11,282,2,15,3,2),(24,247,5,32,2,5),(13,289,2,7,0,4),
        (6,282,0,22,1,4),(9,287,0,17,0,2),(14,301,0,0,0,0),(6,290,0,17,1,1),
        (7,284,2,21,0,1),(11,269,0,33,2,0),(6,295,0,13,0,1),(4,299,1,10,0,1),
        (27,258,2,24,0,4),(8,284,2,19,0,2),(36,250,1,20,1,7),(11,274,1,25,0,4),
        (2,287,4,21,0,1),(9,280,0,24,0,2),(4,303,0,7,1,0),(8,281,5,20,0,1),
        (4,289,2,19,0,1),(3,306,0,6,0,0),(29,248,3,30,1,4),(6,297,1,10,0,1),
        (9,286,0,18,1,1),(8,289,0,15,2,1),(7,296,1,10,0,1),(3,301,0,10,0,1),
        (14,248,1,44,3,5),(29,234,1,30,5,16),(31,216,0,55,7,6),(11,274,0,22,0,8)
    ], [
        (36,175,19,57,20,8),(74,67,31,31,101,11),(36,113,88,24,11,43),(25,7,3,221,48,11),
        (38,22,17,195,32,11),(95,44,70,21,6,79),(39,54,89,101,21,11),(44,81,16,136,22,16),
        (59,22,78,100,46,10),(21,166,62,60,3,3),(141,33,55,41,25,20),(22,85,60,130,10,8),
        (115,42,16,82,47,13),(65,122,14,77,34,3),(71,92,72,63,2,15),(21,116,77,38,62,1),
        (100,75,24,30,75,11),(21,50,5,172,59,8),(105,11,9,36,116,38),(94,2,4,139,74,2),
        (43,17,81,99,34,41),(93,39,98,70,9,6),(32,92,31,115,13,32),(43,13,142,41,71,5),
        (40,19,125,106,24,1),(19,97,127,53,8,11),(64,147,54,26,4,20),(25,218,34,14,13,11),
        (20,209,56,18,9,3),(53,2,68,41,147,4),(66,109,52,78,9,1),(96,80,20,34,20,65),
        (39,190,25,27,7,27),(99,45,27,88,3,53),(1,0,306,7,1,0),(114,6,22,22,126,25)
    ], [
        (20,279,0,4,6,5),(16,284,0,6,2,6),(5,284,0,15,5,5),(19,295,0,0,0,0),
        (13,271,0,9,9,12),(0,286,0,0,0,28),(10,274,0,25,3,2),(18,260,0,18,18,0),
        (9,296,2,7,0,0),(10,291,0,10,1,2)
    ], [
        (37,115,4,103,11,43),(12,26,112,5,11,147),(28,1,0,164,96,24),(25,45,4,30,109,100),
        (48,72,0,97,96,0),(12,9,165,14,3,110),(117,27,9,24,24,112),(16,137,26,3,0,131),
        (8,180,60,7,37,21),(24,92,73,19,83,22)
    ]
]


def resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(6)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05, .95, 6))
    return ["#bf0708", "#f55e43", "#ffc34f", "#c2dadf", "#6da0a7", "#3c7a81"]


def main():
    colors = resolve_colors()
    fig = plt.figure(figsize=(978/120, 676/120))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 978), ylim=(676, 0))
    ax.set_axis_off()

    def label(x, y, value, size, align="center", **kw):
        ax.text(x, y, value, va="center", ha=align, fontsize=size*.6, **kw)

    label(56, 56, "h", 39, weight="bold", fontfamily="DejaVu Sans")
    label(513, 56, "i", 39, weight="bold", fontfamily="DejaVu Sans")
    label(290, 75, "甲组样本队列（文献 20）", 25)
    label(749, 75, "乙组与丙组样本队列（文献 19）", 25)
    label(51, 299, "构成比例", 25, rotation=90)
    for i, (x, width, top, base, box, bw) in enumerate([
            (129,158,185,500,135,128.5), (356.5,158,184,499,362.2,128.5),
            (582.5,147,184,498,596,112.5), (789.8,146.5,186,499,805.8,112.5)]):
        data = np.asarray(GROUPS[i], dtype=float)
        pct = data / data.sum(axis=1, keepdims=True)
        pitch = (width - (1 if i >= 2 else 0)) / len(data)
        centers = x + (1 if i >= 2 else 0) + (np.arange(len(data)) + .5) * pitch
        bottom = np.full(len(data), base, dtype=float)
        for k in [3, 2, 4, 5, 1, 0]:
            heights = -pct[:, k] * (base-top)
            ax.bar(centers, heights, bottom=bottom, width=pitch*(.945 if i >= 2 else .99),
                   color=colors[k], linewidth=0, antialiased=False)
            bottom += heights
        ax.plot([x, x, x+width], [181, 514, 514], color="black", lw=.8, solid_capstyle="butt")
        for tick in range(0, 101, 25):
            yy = 499.5 - 3.14*tick
            ax.plot([x-4, x], [yy, yy], color="black", lw=.8)
            label(x-18, yy, str(tick), 21, "right")
        ax.add_patch(Rectangle((box,119.5), bw,44, fill=False, lw=.85))
        label(box+bw/2, 140, "基准组" if i%2 == 0 else "变化组", 24)
        label(x+width/2, 536, "样本编号", 25)

    label(175, 603, "信号来源", 21)
    for k, name in enumerate(["一区甲类","一区乙类","二区","三区","四区甲类","四区乙类"]):
        x = [268.5,471.5,659.3][k//2]
        y = 575.4 + 35*(k%2)
        ax.add_patch(Rectangle((x,y),24,24,color=colors[k],lw=0))
        label(x+39, y+11, name, 21, "left")

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
