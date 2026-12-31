# -*- coding: utf-8 -*-
"""分组计数与类别转换。数据按原图柱顶标注录入，分类名称已匿名化。"""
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
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .88, 4))
    return ["#B59FCC", "#82D0D8", "#34C6F1", "#F9B392"]


colors = resolve_colors()
W, H = 1800, 1434
fig = plt.figure(figsize=(W / 144, H / 144), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
ax.set_axis_off()


def label(x, y, value, size=18, angle=0, align="center", va="center", bold=False):
    ax.text(x, y, str(value), rotation=angle, ha=align, va=va, fontsize=size / 2,
            fontweight="bold" if bold else "normal",
            fontfamily="Arial" if str(value).isascii() else "sans-serif")


def line(x, y):
    ax.plot(x, y, color="black", lw=1.75, solid_capstyle="butt", solid_joinstyle="miter")


def key(x, y, index, name):
    ax.add_patch(Rectangle((x, y - 7), 26, 14, fc=colors[index], ec="none"))
    label(x + 40, y, name, 20, align="left")


def significance(x, y, width, stars, direction=0):
    left, right = x - width / 2, x + width / 2
    line([left, left, right, right], [y + 14, y, y, y + 14])
    label(x, y - 12, "*" * stars, 37, bold=True)
    if direction:
        start, end = (y + 20, y + 57) if direction > 0 else (y + 51, y + 19)
        ax.arrow(x, start, 0, end - start, width=3.5, head_width=15, head_length=18,
                 length_includes_head=True, color="black", lw=0)


def grouped(bounds, scales, centers, spacing, width, rows, series, names, panel):
    # 每个系列指定独立的颜色和刻度轴，右轴不必在顶部恰好落到整数刻度。
    left, top, right, bottom = bounds
    line([left, left, right, right], [top, bottom, bottom, top])
    for side, (maximum, step) in enumerate(scales):
        pos = right if side else left
        sign = 1 if side else -1
        for tick in range(0, maximum + 1, step):
            y = bottom - tick / maximum * (bottom - top)
            line([pos, pos + sign * (17 if side else 12)], [y, y])
            label(pos + sign * (21 if side else 16), y, tick, 18,
                  align="left" if side else "right", bold=True)
        label(pos + sign * (85 if side else 65), (top + bottom) / 2,
              "对照组记录总数" if side else "筛选组特征变化记录总数",
              20, -90 if side else 90, bold=True)
    for center, row, name in zip(centers, rows, names):
        line([center, center], [bottom, bottom + 13])
        label(center, bottom + (33 if panel == "A" else 17), name,
              18 if panel in "BD" else 19, va="top", bold=panel == "B")
        for i, ((index, side), number) in enumerate(zip(series, row)):
            x = center + spacing * (i - (len(series) - 1) / 2)
            height = number / scales[side][0] * (bottom - top)
            ax.add_patch(Rectangle((x - width / 2, bottom - height), width, height,
                                   fc=colors[index], ec="none", zorder=1))
            label(x, bottom - height - 4, f"{number:,}", 15.7 if panel == "C" else 18,
                  0 if panel == "D" else 90, va="bottom")


for x, y, letter in [(15, 23, "A"), (885, 23, "B"), (15, 557, "C"), (479, 996, "D")]:
    label(x, y, letter, 39, bold=True)

pair = [(0, 0), (2, 1)]
key(245, 11, 0, "筛选组各类别的变化计数")
key(613, 11, 2, "对照组变化计数")
grouped((76, 115, 793, 382.5), [(800, 200), (9700, 2000)],
        np.linspace(129, 740, 6), 46, 31,
        [(315, 5227), (670, 5969), (120, 2016), (140, 486), (93, 2344), (108, 1571)],
        pair, ["区域外变化", "类别替换", "结构中断型\n等长\n调整", "位移型\n或\n终止型", "等效替换", "等长\n调整"], "A")
for x, n in [(123, 1), (252, 2), (493, 3), (622, 2)]:
    significance(x, 93, 55, n)

key(1060, 11, 0, "筛选组各状态间的转换次数")
key(1492, 11, 2, "对照组状态转换次数")
grouped((1008, 126, 1706, 388), [(200, 50), (2770, 500)],
        np.linspace(1034, 1680, 12), 22, 15,
        [(67, 788), (75, 2224), (154, 1917), (90, 898), (27, 518), (169, 1775),
         (165, 2192), (26, 524), (114, 776), (131, 1821), (72, 1660), (52, 700)],
        pair, [f"{a}>{b}" for a in range(1, 5) for b in range(1, 5) if a != b], "B")
label(1360, 442, "状态转换方向（类别编号）", 20, bold=True)
for x in (1093, 1504, 1621):
    significance(x, 101, 53, 4)

centers = np.linspace(178.5, 1594, 20)
grouped((144, 579, 1628, 857), [(100, 20), (1000, 200)], centers, 16, 11,
        [(228, 246, 38, 11), (274, 253, 30, 28), (749, 831, 51, 73), (540, 519, 64, 28),
         (115, 82, 12, 16), (191, 184, 19, 28), (458, 429, 34, 28), (234, 289, 39, 14),
         (250, 253, 21, 23), (475, 525, 38, 76), (287, 310, 63, 39), (608, 588, 39, 47),
         (203, 160, 15, 11), (193, 177, 27, 59), (176, 145, 28, 16), (509, 474, 66, 47),
         (349, 319, 26, 26), (9, 15, 7, 0), (245, 271, 16, 58), (307, 330, 26, 30)],
        [(0, 1), (1, 1), (2, 0), (3, 0)], [f"类{i:02d}" for i in range(1, 21)], "C")
for i, stars, direction in [(0, 3, 1), (3, 3, 1), (7, 3, 1), (9, 2, -1), (13, 3, -1), (18, 4, -1)]:
    significance(centers[i], 562, 28, stars, direction)
for index, (x, name) in enumerate([(239, "对照组原始类别"), (526, "对照组新类别"),
                                   (790, "筛选组原始类别"), (1199, "筛选组新类别")]):
    key(x, 928, index, name)

grouped((567, 1058, 1267, 1319.5), [(800, 200), (7000, 2000)],
        np.linspace(650, 1182, 4), 38, 25.5,
        [(344, 685, 555, 5969), (62, 66, 2147, 3931), (26, 93, 309, 2344), (59, 61, 935, 1519)],
        [(0, 0), (1, 0), (2, 1), (3, 1)], ["核心区替换", "非核心区替换", "核心区等效替换", "非核心区等效替换"], "D")
for x, n in [(625, 4), (814, 1), (1163, 1)]:
    significance(x, 1036, 79, n)
key(489, 1393, 0, "筛选组指定区域内的变化次数")
key(930, 1393, 1, "筛选组参与评估的位置总数")
key(489, 1421, 2, "对照组指定区域内的变化次数")
key(930, 1421, 3, "对照组参与评估的位置总数")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.015, facecolor="#FFFFFF")
plt.close(fig)
