# -*- coding: utf-8 -*-
"""七种脉冲次数在两种工况下的识别数量对比。柱高按原图刻度估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#f4d3ec", "#e9b6e1", "#db91d2", "#d06cc7", "#b335a6", "#a22f97", "#902986"]
    edge = "#870080"
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(7)]
        edge = "#303030"
    elif os.environ.get("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .95, 7))
        edge = "#303030"
    return colors, edge


# 各行依次对应甲、乙工况下的信号匹配数及独立条目数。
COUNTS = np.array([
    [12750, 15050, 15750, 16100, 16100, 15850, 15500],
    [11350, 13100, 13350, 13350, 13200, 12850, 12400],
    [600, 3500, 5350, 5700, 6150, 6050, 6050],
    [600, 3250, 4700, 5000, 5270, 5200, 5100],
])


def draw():
    colors, edge = _resolve_colors()
    width, height, scale = 667, 497, .6
    fig = plt.figure(figsize=(width/120, height/120))
    ax = fig.add_axes([161/width, 119/height, 459/width, 267.5/height])
    ax.set(xlim=(161, 620), ylim=(0, 18000))
    ax.set_axis_off()

    def label(x, y, s, size, **kw):
        fig.text(x/width, 1-y/height, s, fontsize=size*scale,
                 ha=kw.pop("ha", "center"), va="center", **kw)

    ax.plot([161, 161], [0, 18000], color="black", lw=.76, clip_on=False)
    for value in range(0, 18001, 2000):
        ax.plot([154.5, 161], [value, value], color="black", lw=.75, clip_on=False)
        label(147, 378 - value*267.5/18000, f"{value:,}", 19, ha="right")
    for left, right in [(161, 380), (407, 620)]:
        ax.plot([left, right], [0, 0], color="#dadada", lw=.65, clip_on=False, zorder=0)

    for i, (mid, values) in enumerate(zip([218, 327.3, 462.3, 569], COUNTS)):
        positions = mid + (np.arange(7)-3)*12.85
        ax.bar(positions, values, width=10.1, color=colors, edgecolor=edge,
               linewidth=.92, clip_on=False)
        label(mid, 400, ("匹配数", "独立条目")[i % 2], 20.5)

    label(37.5, 53, "b", 39, weight="black", family="DejaVu Sans", ha="left")
    label(50, 248, "各项指标成功识别的信号总数", 22, rotation=90)
    label(265, 111, "工况甲／双通道", 23)
    label(519, 112, "工况乙／四通道", 23)
    for i, color in enumerate(colors):
        x = 151 + 62.15*i
        fig.add_artist(Rectangle((x/width, 41/height), 22/width, 22/height,
                                 transform=fig.transFigure, facecolor=color,
                                 edgecolor=edge, linewidth=.92))
        label(x+32, 445, str(i+1) + (" 次脉冲" if i == 6 else ""), 18, ha="left")
    # 将四周留白纳入紧凑导出范围，预留默认的 0.1 英寸边距。
    fig.add_artist(Rectangle((12/width, 12/height), 1-24/width, 1-24/height,
                             transform=fig.transFigure, facecolor="none", edgecolor="none"))
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


