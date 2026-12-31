# -*- coding: utf-8 -*-
"""按原图估读的九项特征富集结果。"""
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        colors = list(get_palette("auto"))
        return [colors[i % len(colors)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(x) for x in (.26, .78, .45)]
    return ["#D95254", "#FF7C4B", "#112B53"]


# 从上到下依次列出通用化名称、校正后的负对数值和估算计数。
rows = [
    ("二级模块协同传导信号", 1.681, 12),
    ("系统输出过程", 1.681, 8),
    ("多级联动模块协同传导信号", 1.623, 8),
    ("第三类扰动响应", 1.447, 11),
    ("外部输入排斥反应", 1.447, 11),
    ("第一类扰动响应", .854, 6),
    ("六级模块级联传导信号", .618, 5),
    ("补偿机制", .514, 8),
    ("结构调整尚未完成时的响应", .384, 5),
]


def main():
    red, orange, navy = resolve_colors()
    width, height, pt = 830, 564, 0.72
    fig = plt.figure(figsize=(width/100, height/100), facecolor="white")
    canvas = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
    canvas.set_axis_off()

    def label(x, y, s, size=25, align="center", **kwargs):
        canvas.text(x, y, s, ha=align, va="center", fontsize=size*pt, **kwargs)

    label(470, 53, "过度富集分析的特征交集", 25.5)
    label(470, 87, "调节组上调特征", 25.5)
    left, right, top, bottom = 397, 691.4, 123, 442.1
    ax = fig.add_axes([left/width, 1-bottom/height, (right-left)/width,
                       (bottom-top)/height], facecolor="none")
    ax.set_xlim(-.084, 1.766)
    ax.set_ylim(8.6, -.6)
    ax.set_xticks(np.arange(0, 1.76, .5))
    ax.set_xticks(np.arange(.25, 1.76, .5), minor=True)
    ax.set_yticks(range(len(rows)))
    ax.tick_params(which="major", length=10*pt, width=1.2*pt,
                   labelbottom=False, labelleft=False)
    ax.tick_params(which="minor", length=0)
    ax.set_axisbelow(True)
    ax.grid(which="major", color="#EAEAEA", linewidth=1.65*pt)
    ax.grid(which="minor", color="#EAEAEA", linewidth=1.05*pt)
    for spine in ax.spines.values():
        spine.set_linewidth(1.23*pt)

    def diameter(n):
        return 3.8 + 9.5*np.sqrt((n-5)/7)

    for i, (name, value, count) in enumerate(rows):
        color = red if i < 7 else orange
        ax.hlines(i, 0, value, color=color, linewidth=3.15*pt)
        ax.plot(value, i, "o", color=color, ms=diameter(count)*pt, mew=0)
        label(381, 144.5+i*34.67, name, 24.6, "right")

    for tick, number in zip(ax.get_xticks(), ("0", "0.5", "1.0", "1.5")):
        label(410.35+159.14*tick, 471, number, 23.8, fontfamily="Arial")
    label(546, 506, "−log$_{10}$(校正后的 $P$ 值)", 26)
    label(713, 234, "计数", 25.6, "left")
    for i, count in enumerate([6, 8, 10, 12]):
        y = 267.5 + 20.6*i
        canvas.plot(720.8, y, "o", ms=(diameter(count)-1.3)*pt, mfc="white",
                    mec="black", mew=1.3*pt)
        label(736, y, str(count), 23.5, "left", fontfamily="Arial")

    for x, y, w, h in [(47, 113.6, 655, 45.4), (49.9, 190, 652.2, 41.5)]:
        fig.add_artist(Rectangle((x, y), w, h, transform=canvas.transData,
                                 facecolor="none", edgecolor=navy, lw=2.25*pt, zorder=8))
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.getenv("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

