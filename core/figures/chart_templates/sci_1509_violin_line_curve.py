# -*- coding: utf-8 -*-
"""迭代过程中指标分布的变化。轮廓半宽和可见点位均按参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline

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
    colors = ["#E6808E", "#559F40", "#509FD4", "#FF0000", "#0000FF"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.27, .76, .53, .9, .1])
    return colors


# 各轮的 (百分数, 半宽)，横向每 100 单位为一个迭代间隔。
profiles = [
    [(5,39),(6,40),(7,36),(9,21),(11,10),(14,6),(20,4.5),(26,1),(32,3.6),(37,1.8),(41,2.6),(47,1.6),(57,.8)],
    [(4,32),(5,39),(6,40),(7,36),(9,21),(11,11),(14,4),(18,1.6),(24,1.4),(30,2.8),(38,.8),(44,2.8),(48,2),(54,.6),(59,.4)],
    [(5,34),(6,38),(8,40),(10,35),(14,16),(17,7),(20,4),(29,7),(35,10),(39,19),(44,34),(47,39),(49,39),(52,34),(57,19),(61,10),(65,3)],
    [(6,38),(8,39),(11,30),(15,14),(19,8),(25,4.5),(30,1.8),(35,3.5),(40,12),(47,26),(52,38),(55,40),(58,37),(62,24),(65,13),(68,5)],
    [(6,38),(8,40),(11,32),(15,15),(19,7),(29,4.5),(35,5.5),(42,9),(47,15),(54,30),(58,34),(61,32),(65,23),(70,10)],
    [(6,37),(8,40),(11,33),(15,16),(19,6),(25,8),(33,8.5),(40,9),(45,12),(49,20),(55,34),(59,36),(63,28),(69,12)],
    [(6,36),(9,40),(12,35),(16,20),(20,9),(25,4),(33,3),(41,6),(48,11),(55,21),(61,33),(65,33),(70,22),(73,17)],
    [(6,38),(8,40),(11,36),(16,19),(20,9),(25,4),(33,3.5),(40,5),(50,8),(56,10),(63,19),(67,20),(72,14)]
]
levels = [
    [*range(5,18),20,21,22,31,32,33,34,40,41,42,46,48,51,52,56,57],
    [4,5,6,7,11,12,13,19,22,24,28,29,30,32,39,44,47,52,54,59],
    [*range(5,14),22,25,28,29,31,34,*range(37,61),65],
    [6,7,8,9,10,13,18,19,20,24,35,41,42,43,44,46,47,*range(49,63),64,68],
    [6,7,8,9,10,14,19,20,24,28,36,39,41,42,44,48,49,50,51,*range(54,66),68,70],
    [6,7,8,9,10,12,14,15,24,28,29,30,32,35,37,38,40,41,45,46,47,48,49,51,52,*range(53,67),69],
    [6,7,8,9,10,11,12,13,16,22,27,29,37,43,45,47,50,51,52,53,55,56,57,58,*range(60,72),73],
    [6,7,8,9,10,12,14,15,16,18,28,30,36,39,42,46,47,48,52,53,57,59,61,*range(63,71),72]
]


def main():
    pink, green, blue, lower, upper = _resolve_colors()
    fig = plt.figure(figsize=(10.22, 8.61))
    ax = fig.add_axes([166.5/1022, 140/861, 805/1022, 600/861])
    ax.set(xlim=(-.5,7.5), ylim=(0,80))
    ax.set_xticks(range(8), [""] + list("1234567"))
    ax.set_yticks(np.arange(0,81,10))
    ax.tick_params(width=1, length=4.6, labelsize=30, pad=6.5)
    for spine in ax.spines.values():
        spine.set_linewidth(1.05)
    ax.set_xlabel("迭代轮次", fontsize=29, labelpad=3)
    ax.set_ylabel("指标 / %", fontsize=29, labelpad=6)
    fig.text(.515, .932, "第 1 轮试验", ha="right", va="center", fontsize=27.5, weight="bold")
    fig.text(.515, .932, "　参数 50", ha="left", va="center", fontsize=27.5)
    ax.axvline(.5, color="#404040", lw=1.45)
    for i, (profile, values) in enumerate(zip(profiles, levels)):
        y, radius = np.array(profile).T
        grid = np.linspace(y.min(), y.max(), 600)
        width = CubicSpline(y, radius, bc_type="natural")(grid).clip(min=.35)/100
        ax.fill_betweenx(grid, i-width, i+width, facecolor=[pink,green,blue][min(i,2)],
                         edgecolor="black", linewidth=1.9)
        sizes = [32 if v < 11 or (i>1 and 54<=v<=65) else 25 for v in values]
        ax.scatter(np.full(len(values), i), values, color="black", s=sizes, linewidths=0, zorder=4)
    for y, c in [(57, lower),(73, upper)]:
        ax.axhline(y, color=c, lw=2.6, linestyle=(0,(3.7,1.6)), zorder=3)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(0, 0, " ", fontsize=1, ha="left", va="bottom")
    fig.text(1, 1, " ", fontsize=1, ha="right", va="top")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0,
                facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

