# -*- coding: utf-8 -*-
"""五档规模的置换与观测结果。数值及点位根据参考图估读。"""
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
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[0], pal[1 % len(pal)]]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(.2), cmap(.8)]
    return ["#3548D5", "#DF36D5"]


# 每行表示一档规模，每列依次为置换组和观测组。
MEANS = np.array([[19.7, 32.7], [30.2, 59.8], [36.8, 86.1],
                  [42.3, 86.9], [47.1, 100.]])
ERROR = np.array([[3.9, 8.8], [3.7, 10.7], [3.9, 8.1],
                  [4.1, 11.8], [5.0, 0.]])
# 横向错开同一读数的点，保留图中的堆叠方式。
POINTS = [
    [(0, 11.3), (0, 15.8), (0, 19.8), (0, 23.2), (0, 31.1)],
    [(0, 7), (-3.4, 25), (3.4, 23.5), (0, 36.2), (0, 41.6), (0, 66.6)],
    [(0, 22.2), (0, 25.1), (-3.4, 33.7), (3.4, 35.3), (0, 39.5)],
    [(0, 33.2), (-6.8, 50), (0, 50), (6.8, 50), (0, 80), (0, 100)],
    [(0, 28.1), (0, 33.4), (0, 39.6), (0, 42.6), (0, 46.3)],
    [(-3.4, 66.6), (3.4, 66.6), (-6.8, 100), (0, 100), (6.8, 100)],
    [(0, 31.8), (0, 37.5), (0, 44.6), (0, 48.6), (0, 53.7)],
    [(0, 50), (-6.8, 100), (0, 100), (6.8, 100)],
    [(0, 32.6), (0, 43.5), (0, 46.7), (0, 55.4), (0, 59.2)],
    [(-10, 100), (-5, 100), (0, 100), (5, 100), (10, 100)],
]


def draw():
    colors = _resolve_colors()
    w, h, pt = 739, 377, .75
    fig = plt.figure(figsize=(w / 96, h / 96))
    fig.add_artist(Rectangle((9.6 / w, 9.6 / h), 1 - 19.2 / w, 1 - 19.2 / h, transform=fig.transFigure,
                             facecolor="none", edgecolor="none"))
    ax = fig.add_axes([111.5 / w, 95.5 / h, 450.5 / w, 183.4 / h])
    centers = 152.1 + np.arange(5) * 92.4
    ax.set(xlim=(111.5, 562), ylim=(0, 100))
    ax.set_xticks(centers, ["1–3", "4–6", "7–9", "10–12", ">12"])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_linewidth(2.3 * pt)
    ax.tick_params(length=8.5 * pt, width=2.4 * pt, pad=3.5 * pt, labelsize=20 * pt)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontfamily("Arial")
    for j, color in enumerate(colors):
        x = centers + (j - .5) * 34.5
        ax.bar(x, MEANS[:, j], width=20.8, color=color, edgecolor="black",
               linewidth=2.3 * pt, clip_on=False)
        for i, cx in enumerate(x):
            if ERROR[i, j]:
                ax.errorbar(cx, MEANS[i, j], yerr=ERROR[i, j], fmt="none", ecolor="black",
                            capsize=6.8 * pt, capthick=2.2 * pt, elinewidth=2.2 * pt,
                            clip_on=False, zorder=3)
            dx, values = np.array(POINTS[2 * i + j]).T
            ax.scatter(cx + dx, values, s=(3.5 * pt)**2, facecolor="#404040",
                       edgecolor="black", linewidth=2 * pt, clip_on=False, zorder=4)
    for cx, low, high, stars in zip(centers[1:], [43.6, 50.4, 59.1, 60.8],
                                    [103.2, 104, 105, 104], ["***", "***", "**", "***"]):
        ax.plot(cx + np.array([-17.25, -17.25, 17.25, 17.25]),
                [low, 108.3, 108.3, high], color="black", lw=2.4 * pt, clip_on=False)
        ax.text(cx, 104.8, stars, ha="center", va="bottom", family="Arial",
                weight="bold", fontsize=22 * pt, clip_on=False)
    def label(x, y, text, size=20, **kwargs):
        fig.text(x / w, 1 - y / h, text, va="center", fontsize=size * pt, **kwargs)

    label(326, 48.5, "边界区域内信号的空间自相关性", 21, ha="center")
    label(48, 180, "边界区域重叠比例（%）", 20, rotation=90, ha="center")
    label(316, 325, "簇群规模", 20, ha="center")
    for j, name in enumerate(["置换结果", "观测结果"]):
        y = 163.5 + 29.8 * j
        fig.add_artist(Rectangle((556.5 / w, 1 - (y + 8.4) / h), 24.8 / w, 16.8 / h,
                                 transform=fig.transFigure, facecolor=colors[j]))
        label(586, y, name)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.1, facecolor="#FFFFFF")
    plt.close(fig)

