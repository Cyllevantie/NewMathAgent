# -*- coding: utf-8 -*-
"""双组累计时长。中心曲线及上下界由参考图估读，仅用于图形示例。"""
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
    lines = ["#FF0000", "#000000"]
    fills = ["#FEA0A0", "#A1A1A4"]
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        lines = [palette[i % len(palette)] for i in range(2)]
    elif cmap:
        lines = plt.get_cmap(cmap)([0.8, 0.18])
    if cmap or os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        fills = [0.53 * np.array(matplotlib.colors.to_rgb(c)) + 0.47 for c in lines]
    return lines, fills


# 每五分钟一个估读点，单位为分钟。三列序列依次为中心、下界、上界。
groups = [
    [
        [0,0,0,1,2,3,5,7,10,13,16,19,21,24,27,30,33,36,39,41,43,46,49,52,55,57,60,63,66,69,73,77,81,84,86,89,91.5],
        [0,0,0,0,1,2,3.5,5,8,10,13,16,18,20,22,25,28,30,33,35,37,39,42,44,46.5,49,51,54,56,58,61,65,69,72,73,75,77],
        [0,0,0,1.5,2.5,4.5,6.5,9,12,15,18,22,25,28,31,34,38,41.5,44,46,49,53,56.5,59.5,62,65,69,72,75,78,82,87,91,94,97,100,103.5],
    ],
    [
        [0,0,0,0,1,2.5,3,4.5,5,5.5,7,8,8.5,9.5,10,11,12.5,14,16,17,18,19,19.8,19.8,20.5,22,23.5,24.5,25.5,26,27,27.5,28.5,29,29.5,30.5,32],
        [0,0,0,0,0,1,1.5,3,3.5,4,5,5.8,6.2,6.7,7.2,8,9,10,11,11.8,13,13.6,14.2,14.2,15,16,17,17.5,18.5,19,20,20.5,21,21.2,21.5,22,23],
        [0,0,0,0,2,3.5,5,6,7,8,10,11,11.5,12.5,13.3,14.8,16.2,18,20,21.3,22.5,24,25,25,26,28,30,31,32,33,34,35,36,37,37.5,39,40.5],
    ],
]


def main():
    fig = plt.figure(figsize=(477/72, 489/72), dpi=144)
    fig.add_artist(plt.Rectangle((0, 0), 1, 1, transform=fig.transFigure,
                                 facecolor="white", edgecolor="none", zorder=-10))
    ax = fig.add_axes([132/477, 118/489, 278/477, 278/489], facecolor="#D4D4D4")
    lines, fills = _resolve_colors()
    t = np.arange(37) / 12
    for (mean, low, high), color, shade in zip(groups, lines, fills):
        ax.fill_between(t, low, high, facecolor=shade, linewidth=0)
        ax.plot(t, mean, color=color, lw=1.25)
    ax.set(xlim=(0, 3), ylim=(0, 120), xticks=range(4), yticks=range(0, 121, 30))
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_linewidth(1.25)
    ax.tick_params(length=12, width=1.25, pad=8, labelsize=22)
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    ax.set_xlabel("处理后时间（小时）", fontsize=21, labelpad=9)
    ax.set_ylabel("目标状态累计时长（分钟）", fontsize=20, labelpad=4)
    ax.plot([3.125, 3.125], [32, 90.5], color="black", lw=1.1, clip_on=False)
    ax.text(3.255, 61.2, "****", fontsize=27, family="Arial", rotation=-90,
            ha="center", va="center")
    fig.text(43/477, 1-52/489, "I", family="Arial", weight="bold", fontsize=34,
             ha="center", va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
