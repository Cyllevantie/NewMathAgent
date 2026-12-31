# -*- coding: utf-8 -*-
"""四个工况的配对轨迹及均值柱。各值由原图按断轴刻度估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)], pal[2 % len(pal)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.78, .39, .1])
    return "#E6E6E6", "#000000", "#000000"

# 柱、误差及配对观测值均以千次为单位。
means = np.array([7.63, 5.59, 4.32, 3.73])
error = np.array([.97, .63, .74, .62])
paired = np.array([
    [23.8, 5.1, 2.05, 2.83],
    [14.72, 13.98, 16.07, 6.84],
    [14.15, 12.7, 3.71, 2.39],
    [12.1, 5.43, 1.34, 1.41],
    [9.26, 8.45, 7.72, 7.71],
    [7.96, 3.97, 6.09, 4.66],
    [7.54, 5.56, 5.13, 6.84],
    [7.23, 6.55, 6.0, 3.1],
    [6.7, 7.1, 3.6, 2.4],
    [5.25, 8.24, 7.72, 7.71],
    [5.04, 2.34, 2.05, 2.0],
    [4.82, 5.05, 5.20, 5.42],
    [4.56, 6.2, 5.1, 5.42],
    [4.39, 2.01, 2.07, 1.0],
    [4.31, 1.5, 1.68, 1.0],
    [3.96, 4.14, 2.55, 1.23],
    [3.06, 3.46, 2.16, 3.21],
    [3.02, 4.98, 2.39, 2.7],
])

def draw():
    fill, trace, edge = colors()
    fig = plt.figure(figsize=(558 / 72, 507 / 72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 558), ylim=(507, 0))
    ax.axis("off")
    baseline = 425.6
    scale = 17.2
    x = 214.7 + 85.15 * np.arange(4)

    def line(a, b, **kw):
        ax.plot(a, b, color=edge, lw=2.2, solid_capstyle="butt", **kw)

    def label(a, b, s, size=22, **kw):
        ax.text(a, b, s, fontsize=size, ha="center", va="center", **kw)

    for pos, height, err in zip(x, means, error):
        top = baseline - scale * height
        ax.bar(pos, height * scale, bottom=top, width=53.4, color=fill,
               edgecolor=edge, linewidth=2.1, zorder=1)
        ax.errorbar(pos, top, yerr=err * scale, color=edge, lw=2.1,
                    capsize=10.7, capthick=2.1, zorder=4)

    for series in paired:
        y = baseline - scale * series
        if series[0] > 18:
            y[0] = 79 + (24 - series[0]) * scale
            # 截掉断轴处的线段，保持两侧斜率一致。
            cut = np.interp([92, 110], y[:2], x[:2])
            ax.plot([x[0], cut[0], np.nan, cut[1], *x[1:]],
                    [y[0], 92, np.nan, 110, *y[1:]],
                    lw=1.75, color=trace, alpha=.30)
        else:
            ax.plot(x, y, lw=1.75, color=trace, alpha=.30)

    line([172, 517.5], [baseline] * 2)
    line([172] * 2, [105, 435.6])
    line([172] * 2, [79, 94])
    for v in [0, 6, 12, 18, 24]:
        y = baseline - scale * v if v < 24 else 79
        line([162.2, 172], [y] * 2)
        ax.text(149, y, str(v), ha="right", va="center", fontsize=22)
    for pos, s in zip(x, ["1", "2", "1′", "2′"]):
        line([pos] * 2, [baseline, 435.6])
        label(pos, 458, s)
    for pos in [172, 221.4]:
        for y in [97.6, 106.1]:
            t = np.linspace(0, 1, 60)
            line(pos + 15 * (t - .5), y - 1.55 * np.sin(t * 2 * np.pi))
    for i, s in enumerate(["*", "*", "不显著"]):
        mid = x[i] + 42.57
        line([mid - 37.9, mid + 37.9], [68.5] * 2)
        label(mid, 57 if i != 2 else 49, s, 28 if i != 2 else 21)
    label(53, 255, "达到 75% 表现阈值", 25, rotation=90)
    label(86, 252, "所需次数（×1,000）", 25, rotation=90)
    label(46.5, 60, "f", 32, fontfamily="DejaVu Sans", fontweight="bold")
    return fig

if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
