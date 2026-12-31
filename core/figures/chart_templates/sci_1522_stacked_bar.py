# -*- coding: utf-8 -*-
"""两个样本组在三个时期的目标信号检出比例。"""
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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in (0, 1, 1, 0)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.85, .25, .15, .95])
    return "#B9251F", "#1C72BB", "#184986", "#C00"


def draw():
    red, blue, left, right = colors()
    fig = plt.figure(figsize=(1019/120, 766/120))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1019), ylim=(766, 0))
    ax.axis("off")

    def label(x, y, content, size=22, align="center", **kwargs):
        ax.text(x, y, content, fontsize=.6*size, ha=align, va="center", **kwargs)

    def line(x, y, width=2.25, color="black", **kwargs):
        ax.plot(x, y, color=color, lw=.6*width, solid_capstyle="butt",
                solid_joinstyle="miter", **kwargs)

    label(40, 62, "b", 45, "left", fontfamily="DejaVu Sans", weight="bold")
    for y, fill, text in [(76, red, "检测到系统目标信号"), (121, blue, "未检测到系统目标信号")]:
        ax.add_patch(Rectangle((86, y-12), 24, 24, fc=fill, ec="black", lw=1.45))
        label(122, y, text, 23, "left")

    baseline = 531
    line([174.5, 174.5, 976], [194.5, baseline, baseline])
    for tick in range(0, 101, 20):
        y = baseline-3.365*tick
        line([165, 175], [y, y])
        label(154, y, str(tick), 23, "right")
    label(81, 362, "样本占比（%）", 25, rotation=90)

    # 各阶段比例根据图中堆叠边界估读。
    x = 259 + np.arange(6)*126.55
    rate = np.array([100, 58, 0, 100, 100, 92])
    for height, bottom, fill in [(rate, np.zeros(6), red), (100-rate, rate, blue)]:
        use = height > 0
        ax.bar(x[use], -height[use]*3.347, width=81.3,
               bottom=baseline-bottom[use]*3.347, color=fill, ec="black", lw=1.38)
    for i, center in enumerate(x):
        line([center, center], [531, 540])
        label(center, 576, ["初次\n处理前", "二次\n处理前", "二次\n处理后"][i % 3], 21)
    line([578.3, 578.3], [531, 176], 2.5, linestyle=(0, (3.5, 3.2)))

    for start, end, top, stars in [(394.5, 753.5, 158, "*"), (510, 883.5, 111, "****")]:
        line([start, start, end, end], [top+18, top, top, top+18], 2.7)
        label((start+end)/2, top-14, stars, 29, fontfamily="Arial")

    for a, b, color, name, count in [
        (196, 569, left, "未出现高等级\n异常复现的样本", 23),
        (599, 970, right, "出现高等级\n异常复现的样本", 13)
    ]:
        line([a, b], [619, 619], 4, color)
        label((a+b)/2, 659, name, 25)
        label((a+b)/2, 709, rf"$n={count}$", 27, math_fontfamily="dejavusans")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
