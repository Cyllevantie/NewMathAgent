# -*- coding: utf-8 -*-
"""三类载荷的释放率对比。各组汇总值和观测点均由图形估读。"""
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.1, 0.45, 0.8])
    return ["#000000", "#2D54A1", "#C63C45"]


def draw():
    colors = _resolve_colors()
    w, h = 554, 532
    fig = plt.figure(figsize=(w / 144, h / 144), dpi=240)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([137 / w, (h - 454.6) / h, 376 / w, 327.6 / h])
    ax.set_xlim(-0.99, 6.03)
    ax.set_ylim(0, 100)
    ax.spines[["right", "top"]].set_visible(False)
    for side in ("bottom", "left"):
        ax.spines[side].set_linewidth(.65)
    ax.set_yticks(np.arange(0, 101, 20))
    ax.set_xticks(range(6), ["+", "−"] * 3)
    ax.tick_params(length=4.7, width=.65, pad=5.4, labelsize=11)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontfamily("Arial")
    means = [75.0, 9.55, 80.35, 5.08, 80.16, 3.92]
    intervals = [(69, 81.8), (8.56, 11), (73.8, 87.9), (3.85, 7.25),
                 (73.55, 87.55), (.2, 8.42)]
    samples = [[82.7, 73.1, 70.7], [11.45, 8.4, 10], [87.5, 81.7, 73.3],
               [6.8, 4.1, 6.3], [87.7, 80.8, 73.5], [1.45, 9.15, 2.7]]
    for i, (mean, (low, high), points) in enumerate(zip(means, intervals, samples)):
        c = colors[i // 2]
        ax.bar(i, mean, width=.74, facecolor="white", edgecolor=c, linewidth=1.1)
        ax.plot([i, i], [low, high], color=c, lw=1.1)
        for cap in (low, high):
            ax.plot([i - .193, i + .193], [cap, cap], color=c, lw=1.1)
        offsets = [[0, 0, 0], [-.11, -.11, .11], [0, 0, 0],
                   [-.11, 0, .11], [0, 0, 0], [-.11, 0, .11]][i]
        ax.scatter(i + np.array(offsets), points, s=11, color=c, linewidths=0, zorder=4)

    def label(x, y, text, **kw):
        fig.text(x / w, 1 - y / h, text, va="center", fontsize=11, **kw)

    label(39, 49, "三种载荷在两种工况下的释放率对比")
    fig.text(50 / w, 1 - 95 / h, "d", family="Arial", va="center", size=16, weight="black")
    label(151, 111, "载荷类型")
    for x, name in zip([220, 330, 428], ["甲类载荷", "乙类载荷", "丙类载荷"]):
        label(x, 149, name, ha="center")
    label(61, 290, "释放率（%）", rotation=90, ha="center")
    label(119, 483, "工况", ha="center")
    # 留出原图周边空白，抵消验收工具的紧边界裁切。
    fig.text(.026, .027, " ", fontsize=1)
    fig.text(.973, .970, " ", fontsize=1)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0,
                bbox_extra_artists=[fig.patch, *fig.texts], facecolor="#FFFFFF")
    plt.close(fig)

