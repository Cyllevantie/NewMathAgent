# -*- coding: utf-8 -*-
"""四个时间点的同步触发率。均值、误差及各观测值均为图上估读。"""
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return palette[0], palette[1 % len(palette)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.3), cmap(.82)
    return "#00518F", "#ABC1F6"


def main():
    bar_color, marker_color = _resolve_colors()
    days = [40, 60, 70, 80]
    means = [2.80, 7.65, 9.70, 9.70]
    errors = [0.61, 0.52, 0.90, 1.28]
    # 各组点的相对横向偏移量和触发率，保留原图中紧邻的点。
    samples = [
        ([0, 0, -.10, .10, 0, -.20, .20, 0, .10, -.10],
         [6.81, 4.79, 3.92, 3.82, 2.80, 2.01, 1.87, 1.46, .76, .31]),
        ([0, -.06, .07, .06, -.20, -.08, .05, .20, .06, -.06],
         [10.83, 9.35, 8.75, 7.88, 6.81, 7.01, 6.94, 6.87, 6.39, 6.01]),
        ([0, -.20, -.07, .07, .20, 0, -.20, -.20, .07, .20],
         [14.27, 11.63, 12.12, 11.53, 11.63, 9.41, 7.08, 6.25, 6.60, 6.81]),
        ([-.20, .20, 0, -.20, .20, -.20, .20, 0, 0, 0],
         [13.72, 14.10, 11.84, 11.22, 10.76, 10.00, 9.93, 8.16, 6.39, 5.14]),
    ]
    fig = plt.figure(figsize=(312/72, 351/72))
    ax = fig.add_axes([129.3/312, 83/351, 142/312, 216/351])
    x = np.arange(len(days))
    ax.bar(x, means, width=.64, color=bar_color, edgecolor="black", linewidth=1)
    for i, (offsets, values) in enumerate(samples):
        ax.scatter(i + np.asarray(offsets), values, s=40, facecolor=marker_color,
                   linewidths=1, edgecolors="black", zorder=3)
    ax.errorbar(x, means, yerr=errors, fmt="none", ecolor="black", elinewidth=2,
                capsize=6.2, capthick=2, zorder=4)
    ax.set(xlim=(-.665, 3.655), ylim=(0, 15), yticks=[0, 5, 10, 15])
    ax.set_xticks(x, [f"{day}天" for day in days], rotation=45,
                  ha="right", va="center", rotation_mode="anchor")
    ax.tick_params(length=6.5, width=1.9, labelsize=19, pad=7)
    ax.tick_params(axis="x", pad=7, labelsize=14.5)
    for lab in ax.get_yticklabels():
        lab.set_fontfamily("Arial")
        lab.set_va("center")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_linewidth(1.9)
    ax.set_ylabel("同步信号触发率\n（次/分钟）", fontsize=18, labelpad=7, linespacing=1.0)
    ax.plot([.07, 1.10], [14.25, 14.25], color="black", lw=1, solid_capstyle="butt")
    ax.text(.69, 14.46, "<0.0001", ha="center", va="bottom", fontsize=20, fontfamily="Arial")
    fig.text(0, 0, " ", fontsize=1, va="bottom")
    fig.text(1, 1, " ", fontsize=1, va="top", ha="right")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

