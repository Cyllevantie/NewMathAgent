# -*- coding: utf-8 -*-
"""三档密度下各组的衰减长度。散点和区间按示意图估读。"""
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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#50c6fa", "#f600f6", "#f39800"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.2, .54, .88])
    return base


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(548 / 144, 544 / 144))
    ax = fig.add_axes([140.5/548, 133/544, 308/548, 307/544])
    ax.set(xlim=(0.5, 4.76), ylim=(0, 14))
    ax.axhspan(3.15, 5.56, xmax=.996, color="#ebebeb", lw=0)
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(.7)
    ax.set_xticks([1, 2, 4], ["低", "中", "高"])
    ax.set_yticks([0, 4, 8, 12])
    ax.set_yticks([2, 6, 10, 14], minor=True)
    ax.tick_params(length=7.3, width=.68, labelsize=11.4, pad=5.5)
    ax.tick_params(which="minor", length=3.8, width=.65)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    ax.set_xlabel("密度", fontsize=13, labelpad=6)
    ax.set_ylabel("衰减长度", fontsize=13, labelpad=7.4)

    # 各组分别给出中心点与独立观测值，允许读者替换为实测数据。
    groups = [
        ("方案甲", [3.81, 5.90, 9.45], [[3.41, 3.61, 4.46], [5.04, 6.15, 6.44], [6.96, 8.39, 12.98]]),
        ("基准组", [1.95, 1.63, 1.91], [[1.62, 1.89, 2.32], [1.21, 1.71, 1.95], [1.34, 1.72, 2.69]]),
        ("方案乙", [2.20, 4.14, 3.24], [[1.98, 2.05, 2.61], [3.95, 4.11, 4.32], [3.08, 3.25, 3.39]])
    ]
    x = np.array([.99, 1.99, 3.99])
    for i in (0, 2, 1):
        label, center, samples = groups[i]
        ax.scatter(np.repeat(x, 3), np.ravel(samples), s=48, color=colors[i],
                   alpha=.51, linewidths=.45)
        ax.scatter(x, center, s=96, color=colors[i], edgecolors="black", linewidths=1)
        y = (544 - 109 - 38*i - 133)/307
        ax.scatter([.103], [y], transform=ax.transAxes, clip_on=False, s=96, color=colors[i],
                   edgecolors="black", linewidths=1)
        ax.text(.184, y, label, va="center", fontsize=10.8, transform=ax.transAxes)

    for start, end, label in [(182, 106.5, "有序"), (327.5, 403, "无序")]:
        def level(v):
            return (411-v)/307
        direction = np.sign(end-start)
        ax.plot([1.084]*2, [level(start), level(end-15*direction)],
                transform=ax.transAxes, clip_on=False, color="black",
                lw=2.2, ls=(0, (2, 1.8)), dash_capstyle="butt")
        ax.annotate("", (1.084, level(end)), (1.084, level(end-18*direction)),
                    xycoords="axes fraction", annotation_clip=False,
                    arrowprops=dict(arrowstyle="simple,head_length=8.5,head_width=7,tail_width=0",
                                    mutation_scale=1, color="black", lw=0, shrinkA=0, shrinkB=0))
        ax.text(1.162, level((start+end)/2), "\n".join(label), fontsize=11.2,
                va="center", ha="center", transform=ax.transAxes)
    fig.text(40/548, 1-51/544, "g", va="center", fontsize=18,
             fontfamily="DejaVu Sans", fontweight="bold")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.getenv("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.264, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

