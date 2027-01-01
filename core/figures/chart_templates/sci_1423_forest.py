# -*- coding: utf-8 -*-
"""双方案响应率和优势比森林图。表中百分数照录，优势比及区间按原图线性刻度读数。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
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

# 分组、优势比、区间下限、区间上限、两方案响应率（%）
ROWS = [
    ("指标一高值组",   .24, .05, .90, 54, 21),
    ("指标二高值组",   .24, .06, .85, 63, 28),
    ("指标三高值组",   .27, .07, .97, 56, 25),
    ("指标四高值组",   .28, .08, 1.00, 61, 30),
    ("指标五高值组",   .37, .10, 1.31, 52, 28),
    ("指标六高值组",   .43, .12, 1.49, 55, 33),
    ("指标七高值组",   .45, .13, 1.53, 52, 32),
    ("指标八高值组",   .46, .12, 1.64, 48, 30),
    ("指标九高值组",   .62, .15, 2.35, 38, 27),
    ("指标十高值组",   .63, .16, 2.26, 41, 30),
    ("指标十一高值组", .74, .21, 2.50, 54, 46),
    ("指标十二高值组", 1.00, .29, 3.46, 42, 42),
]


def _resolve_colors():
    colors = ["#a5cde1", "#1f78b3", "#b3d789", "#349f48", "#f59898",
              "#e11f26", "#fcbe6e", "#f47e20", "#c9b2d5", "#6b3e97",
              "#c51b1d", "#114f7d", "#de9300", "#000000", "#231f20"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[:10] = list(cmap(np.linspace(.12, .91, 10)))
        colors[13] = cmap(.16)
    return colors


def draw():
    width, height = 588, 655
    unit = 72 / 120
    fig = plt.figure(figsize=(width / 120, height / 120))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
    ax.set_axis_off()
    colors = _resolve_colors()
    reference, left, right, ink, dark = colors[10:]

    def label(x, y, s, size=19, align="center", color="black", bold=False):
        ax.text(x, y, str(s), ha=align, va="center", fontsize=size * unit,
                color=color, weight="bold" if bold else "normal")

    def line(x1, y1, x2, y2, lw=2, color=ink, z=1):
        ax.plot([x1, x2], [y1, y2], lw=lw * unit, color=color,
                solid_capstyle="butt", zorder=z)

    def scale(value):
        return 231.1 + 51.55 * value

    label(73.5, 51, "b", 32, bold=True)
    label(292.5, 65, "目标响应", 19.5)
    for tip, sign, center, name, color in [
        (220.5, 1, 250.5, "方案甲", left), (358, -1, 332, "方案乙", right)
    ]:
        line(tip + sign * 10, 87, tip + sign * 58, 87, 2.5, dark)
        ax.add_patch(Polygon([(tip, 87), (tip + sign * 15, 80.7),
                              (tip + sign * 11.6, 87), (tip + sign * 15, 93.3)],
                             fc=dark, ec="none"))
        label(center, 109, "倾向于", 15.5, color=dark)
        label(center, 129, name, 15.5, color=color)

    label(486, 103, "响应率 (%)", 19)
    for x, name in [(450, "方案甲"), (522, "方案乙")]:
        label(x, 134, name, 18.5)
    for y in np.arange(150.5, 537.5, 16.55):
        x = 482.7 - (y - 150.5) / 78
        line(x, y, x - .1, min(y + 8.3, 537.5), 2.5, dark)
    line(218.7, 81.5, 218.7, 538.2, 2.4)
    line(218.7, 537, 419, 537, 2.4)
    for tick in range(4):
        x = scale(tick)
        line(x, 537, x, 541, 2.2)
        label(x + 1, 555, tick, 20)
    label(317.5, 582.5, "目标响应", 19)
    label(317.5, 607, "优势比", 19)

    for i, (name, estimate, low, high, a, b) in enumerate(ROWS):
        y = 176 + i * 31.12
        label(208, y - 1, name, 18.5, "right")
        label(450, y - 1, a, 20)
        label(522, y - 1, b, 20)
        line(214.5, y, 218.7, y, 1.9)
        line(scale(low), y, scale(high), y, 1.9)
        for bound in [low, high]:
            line(scale(bound), y - 4, scale(bound), y + 4, 1.9)
        ax.plot(scale(estimate), y, "o", ms=9.6 * unit, mec="black",
                mew=1.6 * unit, mfc=colors[i % 10], zorder=3)
    for y in np.arange(81, 537, 16.58):
        line(scale(1), y, scale(1), min(y + 8.3, 537), 2.5, reference, 4)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
