# -*- coding: utf-8 -*-
"""五组变化分布。密度轮廓、四分位数和范围按参考图估读，散点为模拟值。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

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
        return [pal[i % len(pal)] for i in range(5)]
    if name := os.environ.get("NMA_FIG_CMAP", "").strip():
        return plt.get_cmap(name)(np.linspace(.12, .88, 5))
    return ["#999999"] * 5


# 每行给出组名、下四分位数/中位数/上四分位数、指标取值和相应的相对密度。
groups = [
    ("干预条件甲", (52.2, 64, 71.4),
     [36.5,39,43,48,56,60,66,71,77,82,87,92,104],
     [0,4,11,18,18,22,25.5,22,13,7,3,1,1]),
    ("对照", (43.4, 45.9, 48.6),
     [38.5,40,43.8,46,49,52,54,57.6],
     [1,10,24,25,19,7,2,0]),
    ("跨日变化量", (42.4,45.2,49),
     [34,37,40,43.5,46,50,55,60,63],
     [0,5,17,25.5,23,15,6,2,1]),
    ("同一时段内", (34,37.4,40),
     [28.3,30,34,38,41,45,49,51,56],
     [0,11,23,25.5,21,6,1,.25,.1]),
    ("不同个体间", (61.2,64.1,67.1),
     [52.5,56,60,63,65,69,73,79.5],
     [0,6,20,25,25,14,3,0]),
]


def draw_violin(ax, x, spec, color, rng):
    _, (q1, median, q3), levels, widths = spec
    density = PchipInterpolator(levels, widths)
    y = np.linspace(levels[0], levels[-1], 300)
    w = density(y)
    # 用固定随机种子模拟沿分布展开的点云，保留端部稀疏点。
    samples = rng.choice(y, 460, p=(w + .55) / (w + .55).sum())
    if spec[0] == "同一时段内":
        samples = np.r_[samples[samples < 47.5], 51, 52.6, 54]
    samples = np.r_[levels[0], samples, levels[-1]]
    offsets = density(samples) * rng.uniform(-1, 1, len(samples))
    ax.scatter(x + offsets, samples, s=7.3**2, c=[color], linewidths=0, clip_on=False)
    ax.fill_betweenx(y, x-w, x+w, fc=color, ec="#777777", lw=.42, zorder=2)
    ax.vlines(x, levels[0], levels[-1], color="#767676", lw=.47, zorder=3)
    ax.vlines(x, q1, q3, color="#818181", lw=1.4, zorder=3)
    ax.scatter(x, median, s=7.4**2, facecolor="white", edgecolor="#777777", lw=.8, zorder=4)


def main():
    fig = plt.figure(figsize=(693/120, 626/120))
    fig.text(.018, .018, " ", fontsize=1)
    fig.text(.982, .982, " ", fontsize=1)
    ax = fig.add_axes([175.8/693, 194.5/626, 476/693, 267.5/626])
    ax.set_xlim(175.8,651.8)
    ax.set_ylim(28.5,103.7)
    centers = np.linspace(260.8,600,5)
    rng = np.random.default_rng(8828)
    for x, spec, color in zip(centers, groups, _resolve_colors()):
        draw_violin(ax, x, spec, color, rng)

    ax.spines[["top","right"]].set_visible(False)
    for side in ("bottom","left"):
        ax.spines[side].set_linewidth(1.32)
        ax.spines[side].set_zorder(6)
    ax.set_yticks([40,60,80,100])
    ax.set_xticks(centers, [g[0] for g in groups], rotation=45, ha="right",
                  rotation_mode="anchor")
    ax.tick_params(direction="in", length=4.9, width=1.32, labelsize=14.2, pad=6, zorder=7)
    ax.tick_params(axis="x", pad=10, labelsize=12.1)
    ax.set_ylabel("关联变化量\n（欧氏距离）", fontsize=13.2, linespacing=.9, labelpad=9)
    fig.text(49/693, 1-47/626, "e", fontsize=18.5, weight="black", ha="center", va="center")
    fig.text(401/693, 1-49/626, "全局关联指标变化", fontsize=14.3, ha="center", va="center")
    bracket = dict(color="black", lw=1.35, transform=fig.transFigure, solid_capstyle="butt")
    for x in [263.5,433.9]:
        fig.add_artist(plt.Line2D([x/693]*2, [1-118/626,1-130/626], **bracket))
    fig.add_artist(plt.Line2D([263.5/693,433.9/693], [1-124/626]*2, **bracket))
    fig.text(348.7/693, 1-126/626, "**", fontsize=14.8, ha="center", va="baseline")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

