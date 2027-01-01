# -*- coding: utf-8 -*-
"""七组指标在五个时间点的响应分布。数值由可见点位估读。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "dejavusans"
plt.rcParams["savefig.pad_inches"] = 0

# 每一行按基准、15、30、45、200日排列。重合点按单个可见标记计。
DATA = [
    [[0], [1.39, 0], [0], [0], [0]],
    [[0], [0], [0], [0], [0]],
    [[3.36, 2.36, 2.20], [3.70, 3.31, 2.90, 2.82, 2.70, 2.12],
     [2.49, 2.38, 2.44, 1.87, 1.90], [1.40, 1.72, 1.90, 1.87],
     [4.16, 3.89, 4.00, 3.73, 3.60]],
    [[0], [2.50, 1.87, 1.39, .90, 1., .49], [3.13, 2.39, 1.90, 1.79, 1.39, 1.28],
     [3.51, 3.71, 3.21, 2.90, 2.40, 2.65], [2.92, 2.72, 2.41, 1.77, 1.48]],
    [[0, 1.33, 1.39], [3.78, 3.13, 2.71, 2.34, 2.60, 2.00],
     [3.41, 3.65, 3.10, 2.01], [3.45, 3.58, 3.76, 3.79, 2.86, 2.81],
     [3.45, 2.97, 3.01, 2.01, 2.10, 2.18]],
    [[0], [0, 1.27, 1.45, 1.50], [0, 2.23, 1.93, 1.77],
     [2.03, 2.17, 2.40, 2.76, 2.49], [1.39, 1.68, 1.84, 2.01]],
    [[0], [0, 1.39, 1.87, 2.35], [0, 2.35, 2.80], [0], [0, 1.49, 1.43]],
]
# 组号、时间序号、下限、中心、上限
INTERVALS = [
    (0, 1, 0, .23, .46),
    (2, 0, 2.20, 2.52, 2.80), (2, 1, 2.72, 3.04, 3.22),
    (2, 2, 2.13, 2.23, 2.38),
    (3, 1, .88, 1.39, 1.65), (3, 2, 1.44, 1.94, 2.39),
    (3, 3, 2.68, 3.05, 3.52), (3, 4, 2.11, 2.40, 2.70),
    (4, 0, .28, .68, 1.07), (4, 1, 2.34, 2.64, 3.12),
    (4, 2, 2.89, 3.13, 3.51), (4, 3, 3.19, 3.42, 3.65),
    (4, 4, 2.38, 2.62, 2.92),
    (5, 1, .64, .93, 1.27), (5, 2, 1.15, 1.55, 1.94),
    (5, 4, 1.71, 2.01, 2.35),
    (6, 1, .50, .94, 1.39), (6, 2, .30, .86, 1.39), (6, 4, .17, .49, .79),
]


def _resolve_colors():
    base = ["#bfbfbf", "#009191", "#ff8079", "#901400", "#00188f"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 5))
    return base


def main():
    colors = _resolve_colors()
    w, h = 1147, 455
    unit = 72 / 110
    fig = plt.figure(figsize=(w / 110, h / 110))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()

    def line(xs, ys, width=1.5, **kw):
        ax.plot(xs, ys, color="black", lw=width * unit, solid_capstyle="butt", **kw)

    def label(x, y, s, size=24, **kw):
        ax.text(x, y, s, ha="center", va="center", fontsize=size * unit, **kw)

    def dot(x, y, c):
        ax.scatter(np.broadcast_to(x, np.shape(y)), y, s=(15.8 * unit)**2,
                   c=[c], edgecolors="black", linewidths=1.55 * unit, zorder=4)

    centers = 192 + 140 * np.arange(7)
    for i, top in [(1, 79), (3, 77), (5, 79)]:
        ax.add_patch(Rectangle((centers[i]-66.5, top), 125.5, 360-top,
                               facecolor="#ebebeb", edgecolor="none"))
    line([126.5, 126.5, 1098], [96, 360, 360], 1.25)
    for i in range(6):
        y = 360 - 52.8 * i
        line([116, 126.5], [y, y], 1.25)
        label(99, y, str(i), 25, fontfamily="DejaVu Sans")
    label(61, 228, r'$\log_{10}$[响应值]', 24, rotation=90)
    for i, x in enumerate(centers):
        line([x, x], [360, 370.5], 1.25)
        label(x, 391, ["指标甲", "指标乙", "指标丙", "指标丁1", "指标丁2乙",
                       "指标丁2丙", "指标丁3"][i], 22)
    xx = np.arange(127, 1098, 5.32)
    ax.scatter(xx, np.full_like(xx, 286.7), s=(2.85*unit)**2, c="black", lw=0)
    offsets = np.arange(-2, 3) * 24.75
    for i, j, lo, mid, hi in INTERVALS:
        x = centers[i] + offsets[j]
        line([x, x], [360 - 52.8*lo, 360 - 52.8*hi])
        for v, radius in [(lo, 4.7), (mid, 8.3), (hi, 4.7)]:
            line([x-radius, x+radius], [360 - 52.8*v]*2)
    for x, groups in zip(centers, DATA):
        for dx, c, vals in zip(offsets, colors, groups):
            dot(x+dx, 360 - np.array(vals)*52.8, c)

    for y, c, name in zip([59, 85.5, 112, 141, 171], colors,
                          ["基准组", "第15天", "第30天", "第45天", "第200天"]):
        dot(146, y, c)
        ax.text(166, y, name, va="center", fontsize=22*unit)
    line([256.5, 271, 271, 256.5], [73, 73, 185, 185])
    label(298, 127, "组甲", 22)

    def significance(x, y, value, bg=None):
        box = dict(facecolor=bg, edgecolor="none", pad=0) if bg else None
        label(x, y, r"$\mathit{P}$" + " " + value.replace(" ", " "), 24, fontfamily="DejaVu Sans", bbox=box)

    significance(190, 248, "≥ 0.9")
    significance(329, 283, "> 0.9999", "#ebebeb")
    for x, y, values in [
        (452, 59, ["= 0.0019", "= 0.2080", "= 0.9320", "= 0.7957"]),
        (606, 88, ["< 0.0001", None, "= 0.0016"]),
        (751, 110, ["< 0.0001"]),
        (885, 91, ["< 0.0001"]),
        (885, 138, ["= 0.0004"]),
        (872, 169, ["= 0.0661"]),
        (1015, 84, ["= 0.6413", "> 0.9999", "= 0.1116", "= 0.0661"])
    ]:
        for j, value in enumerate(values):
            if value:
                significance(x, y+j*(31.6 if x==1015 else 25.7), value)
    for a, b, y in [
        (136, 235, 268), (405, 519, 71), (402, 508, 97), (405, 485, 124),
        (407, 449, 149), (544, 664, 104), (544, 627, 111), (544, 617, 117),
        (541, 586, 156), (691, 811, 125), (691, 774, 131), (690, 763, 137.5),
        (689, 734, 143), (825, 945, 110), (825, 908, 115), (825, 898, 154),
        (822, 866, 183), (957, 1079, 98.5), (954, 1064, 134.5),
        (957, 1041, 165.5), (956, 1009, 197)
    ]:
        line([a, b], [y, y], 1.8)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.getenv("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

