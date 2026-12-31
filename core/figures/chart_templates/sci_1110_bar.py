# -*- coding: utf-8 -*-
"""九组结构形成情况。百分比及单侧误差由参考图估读。"""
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


def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06, .92, 4))
    return ["#E07897", "#EEA863", "#A04FBC", "#CBCBCB"]


def draw():
    palette = colors()
    fig = plt.figure(figsize=(533/80, 409/80))
    ax = fig.add_axes([171.4/533, 49/409, 321.4/533, 274.8/409])
    ax.set_xlim(0, 321.4)
    ax.set_ylim(0, 100)
    x = np.array([22.7, 56.7, 91.4, 125.6, 160, 194.1, 228.3, 263, 296])
    values = np.array([
        [23.4, 96.4, 97.8, 0, 12, 10.2, .4, 0, 0],
        [0, 0, 0, 2.1, 78.4, 85.5, 0, 10.5, 13.6],
        [0, 0, 0, 0, 0, 0, 0, 63.4, 74],
    ])
    errors = [
        [7.5, 3.6, 2.2, 0, 2.9, 2.5, 0, 0, 0],
        [0, 0, 0, .35, 2.6, 2.9, 0, 2.4, 1.8],
        [0, 0, 0, 0, 0, 0, 0, 1.8, 4.5],
    ]
    bottom = np.zeros(len(x))
    for row, color in zip([*values, 100-values.sum(axis=0)], palette):
        mask = row > 0
        ax.bar(x[mask], row[mask], width=20.6, bottom=bottom[mask],
               edgecolor="black", linewidth=1.08, color=color, clip_on=False)
        bottom += row
    for level, err in zip(values.cumsum(axis=0), errors):
        for pos, y, dy in zip(x, level, err):
            if dy:
                ax.plot([pos, pos], [y, y+dy], color="black", lw=1.08)
                ax.plot([pos-5, pos+5], [y+dy]*2, color="black", lw=1.08, clip_on=False)
    ax.spines[["right", "top"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_linewidth(1.1)
    ax.set_xticks([22.4, 56.7, 91, 125.4, 159.6, 194, 228.5, 262.7, 297], labels=[""]*9)
    ax.set_yticks(np.arange(0, 101, 20))
    ax.tick_params(length=8.5, width=1.1, pad=8, labelsize=18.5)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    fig.text(86/533, 187/409, "已形成结构的\n百分比（%）", rotation=90,
             ha="center", va="center", fontsize=17, linespacing=1.12)
    fig.text(49.5/533, 356/409, "h", fontsize=29, fontfamily="DejaVu Sans",
             weight="bold", va="center", ha="center")
    ax.plot([264, 297], [102.6]*2, color="black", lw=1.1, clip_on=False)
    ax.text(281.3, 103.4, "*", fontsize=20, ha="center", va="center",
            fontfamily="Arial", color="#8800BE" if isinstance(palette[2], str)
            and palette[2] == "#A04FBC" else palette[2])
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 保留参考图四边留白，抵消紧边界导出的默认边距。
    fig.text(8/533, 8/409, " ", fontsize=1, va="bottom", ha="left")
    fig.text(525/533, 401/409, " ", fontsize=1, va="top", ha="right")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

