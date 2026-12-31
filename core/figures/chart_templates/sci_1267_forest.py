# -*- coding: utf-8 -*-
"""带交替底纹的六行森林图。点估计和区间按原图对数坐标估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 指标、估计值、下限、上限、显著性
ROWS = [
    ("周期", 1.033, 1.002, 1.064, "0.049"),
    ("指数", 1.72, 1.215, 2.43, "0.002"),
    ("通道 1 信号强度", .929, .69, 1.258, "0.63"),
    ("通道 2 信号强度", 1.395, 1.04, 1.865, "0.027"),
    ("通道 3 信号强度", .783, .615, .997, "0.046"),
    ("通道 4 信号强度", 1.03, .805, 1.32, "0.823"),
]


def colors():
    shade, ink = "#B6B3B3", "#000000"
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        ink, shade = pal[0], pal[1 % len(pal)]
    if cmap:
        shade = plt.get_cmap(cmap)(.62)
    if cmap or ink != "#000000":
        shade = .62 + .38 * np.array(matplotlib.colors.to_rgb(shade))
    return shade, ink


def draw():
    shade, ink = colors()
    unit = .65
    fig = plt.figure(figsize=(542*unit/72, 473*unit/72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 542), ylim=(473, 0))
    ax.set_axis_off()

    def label(x, y, content, align="center", size=19.8, **kwargs):
        ax.text(x, y, content, ha=align, va="center", fontsize=size*unit, **kwargs)

    def line(x1, y1, x2, y2, width=1.1, color="#231f20"):
        ax.plot([x1, x2], [y1, y2], lw=width*unit, c=color, solid_capstyle="butt")

    def position(value):
        return 294.5 + 106.5*np.log(value)

    label(39, 53, "i", "left", 33, family="Arial", weight="black")
    label(271, 96, "系统评估样本组 ($N$ = 155)")
    label(323, 125, "比值 (95% 置信区间)", size=19)
    label(466, 125, "P", size=21, family="Arial", style="italic")
    edges = np.linspace(142, 356.5, len(ROWS)+1)
    for i, (name, estimate, low, high, p) in enumerate(ROWS):
        y = .5*(edges[i]+edges[i+1])
        if i % 2:
            ax.add_patch(Rectangle((40, edges[i]), 462, edges[i+1]-edges[i],
                                   color=shade, lw=0))
        label(209, y-1.5, name, "right", 20)
        label(444, y-1.5, p, "left", 21, family="Arial")
        line(position(1), y-4.5, position(1), y+13.8, 2.1, "black")
        lo, point, hi = position(np.array([low, estimate, high]))
        y += 1
        line(lo, y, hi, y, 3.8, ink)
        for x in (lo, hi):
            line(x, y-3.55, x, y+3.55, 3.75, ink)
        ax.add_patch(Rectangle((point-3.25, y-3.25), 6.5, 6.5, fc=ink, lw=0, zorder=3))
    for x in (216.9, 430.4):
        line(x, 115, x, 356.5, 1.25)
    for y in (142, 356.5):
        line(40, y, 502, y, 1.2)
    for tick in (.6, 1., 1.8, 2.6):
        x = position(tick)
        line(x, 356.5, x, 367.3)
        label(x, 385.5, f"{tick:.1f}", size=21, family="Arial", color="#231f20")
    label(225, 422, "关联状态甲", "right", 20)
    label(369, 422, "关联状态乙", "left", 20)
    line(245, 423.2, 348, 423.2, 2.2, "black")
    for tip, direction in ((235.5, 1), (357.5, -1)):
        vertices = [(tip+direction*x, 423.2+y) for x, y in
                    [(0, 0), (15.5, -6.3), (11.5, 0), (15.5, 6.3)]]
        ax.add_patch(Polygon(vertices, fc="black", lw=0))
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
