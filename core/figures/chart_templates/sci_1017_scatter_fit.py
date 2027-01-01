# -*- coding: utf-8 -*-
"""相关性散点图。数据与拟合区间据图估读，统计量沿用图中标注。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#E31C19", "#2C4A9B", "#1B3C89", "#CCCCCC", "#505050"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in (0, 1, 2, 3, 4)]
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if name:
        cmap = plt.get_cmap(name)
        colors[3:] = [cmap(.76), cmap(.24)]
    return colors


def draw():
    line, point, rim, fill, border = _resolve_colors()
    width, height = 691, 783
    fig = plt.figure(figsize=(width / 100, height / 100))
    ax = fig.add_axes([131.5 / width, 237.5 / height, 516 / width, 344.5 / height])
    ax.set(xlim=(0, 11), ylim=(0, 20))
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_linewidth(1.65)
    ax.set_xticks([0, 5, 10])
    ax.set_xticks(np.arange(1, 12), minor=True)
    ax.set_yticks(np.arange(0, 21, 5))
    ax.tick_params(which="major", length=9.5, width=1.65, labelsize=23, pad=4)
    ax.tick_params(which="minor", length=5, width=1.65)
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set_fontname("Arial")
    ax.set_xlabel("指标甲的相对信号强度", fontsize=19.5, labelpad=2)
    ax.set_ylabel("最大响应值", fontsize=20.5, labelpad=3)

    # 以散点中心在原坐标轴上的相对位置换算数值。
    centers = np.array([
        (178,492),(189,480),(202,476),(206,480),(218,475),(222,480),
        (269.5,468),(272,452),(279,438),(288,309.5),(290.5,383.5),
        (292,340.5),(292,462.5),(293.5,416),(297,400),(299.5,480),
        (309,393.5),(309.5,411),(331.5,273.5),(334.5,428),(350.5,445.5),
        (359,466),(364,386.5),(369.5,354),(369.5,367.5),(370.5,431.5),
        (372,382.5),(383.5,423.5),(406.5,392),(411,335.5),(411.5,435),
        (420.5,299),(439.5,382),(445,445.5),(456.5,390.5),(460.5,290.5),
        (460.5,445.5),(479,349),(493.5,223.5),(499.5,302.5),(501,257.5),
        (501.5,260),(502.5,395.5),(510,307.5),(541,325),(546.5,244),
        (558,418),(597.5,366),(600,366)
    ])
    x = np.linspace(1, 10, 400)
    fit = 3.26 + 1.105 * x
    half = np.hypot(.78, .402 * (x - 5.25))
    ax.fill_between(x, fit - half, fit + half, color=fill, lw=0)
    for edge in (fit - half, fit + half):
        ax.plot(x, edge, color=border, lw=1.8, linestyle=(0, (1, 1)))
    ax.plot(x, fit, color=line, lw=7, solid_capstyle="butt")
    ax.scatter((centers[:, 0] - 131.5) * 11 / 516,
               (545.5 - centers[:, 1]) * 20 / 344.5, s=87,
               facecolor=point, edgecolor=rim, linewidths=1.2, zorder=4)
    fig.add_artist(plt.Rectangle((155.5 / width, 525 / height), 171.5 / width,
                                 110 / height, transform=fig.transFigure,
                                 facecolor="white", edgecolor="#232323", lw=1.3))
    for y, label in [(176, "R=0.4054"), (225, "p<0.001")]:
        fig.text(175 / width, 1 - y / height, label, fontname="Arial",
                 fontsize=21.6, va="center", color=line)
    for x0, y0, letter in [(41, 84.5, "K"), (41, 738.5, "P"), (483, 739, "Q")]:
        fig.text(x0 / width, 1 - y0 / height, letter, fontname="Arial",
                 fontsize=45, fontweight="bold")
    fig.text(0, 0, " ", fontsize=1, va="bottom")
    fig.text(1, 1, " ", fontsize=1, va="top", ha="right")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
