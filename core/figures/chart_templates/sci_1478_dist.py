# -*- coding: utf-8 -*-
"""四联构成比。各类别计数由图示百分比和样本量反推。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle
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
    base = ["#FAE694", "#918DC7", "#F7AECA", "#F8A37F",
            "#91BEF8", "#A0F1A3", "#9B7D9B", "#ECEEE1"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05, .95, len(base)))
    return base


# 从正上方顺时针排列。每个标注含中心坐标和可选折线起止位置。
PANELS = [
    ((208.7, 184.5), [18, 1, 18, 10, 177, 5, 1, 306],
     [(192,84), (181,49,235,65,220,48), (286,55,248,68,256,55),
      (352,71,267,76,323,72), (274,185), (297,302), (215,284), (154,237)]),
    ((523.5, 184), [11, 3, 18, 27, 176, 26, 19, 256],
     [(499,89), (481,49,540,62,522,49), (597,51,557,65,564,53),
      (663,74,586,79,630,75), (585,194), (578,313), (496,318), (458,174)]),
    ((208.5, 518.8), [10, 1, 15, 4, 44, 3, 0, 198],
     [(188,424), (177,384,236,400,217,383), (301,380,261,408,268,382),
      (341,414,281,420,311,416), (271,504), (349,543), None, (181,586)]),
    ((524.2, 520), [9, 3, 14, 19, 62, 17, 19, 132],
     [(512,421), (497,386,553,402,526,386), (621,389,576,410,589,392),
      (657,426,612,436,625,428), (588,525), (606,639), (527,654), (453,519)]),
]


def main():
    fig = plt.figure(figsize=(735/96, 703/96))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 735), ylim=(703, 0))
    ax.set_axis_off()
    colors = _resolve_colors()

    def label(x, y, text, size=17, angle=0):
        ax.text(x, y, text, fontsize=size, ha="center", va="center",
                rotation=angle, fontfamily="sans-serif" if not text.isascii() else "Arial")

    for center, counts, labels in PANELS:
        total = sum(counts)
        angles = -90 + np.cumsum([0, *counts]) * 360 / total
        for i, (count, pos) in enumerate(zip(counts, labels)):
            if not count:
                continue
            ax.add_patch(Wedge(center, 118.1, angles[i], angles[i+1],
                               facecolor=colors[i], edgecolor="none"))
            pct = 100 * count / total
            # 沿用原图的精度和舍入方式。
            original = {(536, 26): "4.8%", (275, 4): "1.4%", (275, 10): "3.64%"}
            digits = 2 if pct < 1 or (total == 536 and i == 6) else 1
            label(*pos[:2], original.get((total, count), f"{pct:.{digits}f}%"))
            if len(pos) > 2:
                x, y, end, level = pos[2:]
                ax.plot([x,x,end], [y,level,level], color="black", lw=.92, solid_capstyle="butt")
        ax.add_patch(Circle(center, 118.1, facecolor="none", edgecolor="black", lw=1.14))

    for y, name, n, ny in [(184, "状态（全体）", 536, 286), (519, "状态甲组", 275, 610)]:
        label(51, y, name, 18, 90)
        label(657, ny, rf"$n$ = {n}")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

