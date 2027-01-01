# -*- coding: utf-8 -*-
"""配对工况的间隔分布。箱线统计量与各层点数按参考图估读。"""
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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return p[0], p[1 % len(p)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.82), cmap(.2)
    return "#ed4046", "#086fb1"


# 分层频数和五数概括均可单独替换
groups = [
    ({2:2, 3:3, 4:6, 5:1, 6:1}, (2, 3, 4, 4, 6)),
    ({-1:4, 0:6, 1:5, 2:4}, (-1, 0, 0, 1, 2)),
    ({2:3, 3:5, 4:2, 6:1}, (2, 2.15, 3, 3.9, 6)),
    ({-4:1, -3:1, -2:3, -1:4, 0:1, 1:1}, (-4, -2, -1, -1, 1)),
    ({1:1, 2:2, 3:5, 4:3, 5:2}, (1, 2.6, 3, 4, 5)),
    ({-4:1, -2:3, -1:3, 0:5, 1:1}, (-4, -2, -1, 0, 1)),
    ({2:1, 3:6, 4:5, 5:1, 7:3}, (2, 3, 4, 4.65, 7)),
    ({-1:5, 0:3, 1:1}, (-1, -1, -1, 0, 1)),
]


def draw():
    fig = plt.figure(figsize=(455/60, 476/60), facecolor="white")
    ax = fig.add_axes([123/455, 147/476, 291/455, 193/476])
    ax.set(xlim=(123, 414), ylim=(-6, 10))
    x = np.array([146, 181, 214.5, 249.5, 283.5, 319.8, 354.5, 389.4])
    ax.set_xticks(x, [f"{k}-{i}" for i in (1, 2, 4, 5) for k in "甲乙"],
                  rotation=45, ha="right", rotation_mode="anchor")
    ax.set_yticks(np.arange(-6, 11, 2))
    ax.tick_params(length=8, width=2.8, pad=5, labelsize=23)
    ax.tick_params(axis="x", labelsize=18.5, pad=11)
    ax.spines[["top", "right"]].set_visible(False)
    for edge in ["bottom", "left"]:
        ax.spines[edge].set_linewidth(2.9)
    ax.set_ylabel("双信号触发时间间隔", fontsize=24, labelpad=10)
    for letter, y in [("G", 52), ("K", 426)]:
        fig.text(41/455, 1-y/476, letter, fontsize=32, weight="bold",
                 family="Arial", va="center")
    fig.text(258/455, 1-85/476, "第 5 轮首批样本（乙）", ha="center", va="center", fontsize=21)
    baseline = np.arange(138, 405, 14.7)
    ax.scatter(baseline, np.zeros_like(baseline), s=32, c="black", lw=0, zorder=1)
    pal = colors()
    for j, (cx, (freq, stats)) in enumerate(zip(x, groups)):
        lo, q1, mid, q3, hi = stats
        ax.bxp([dict(whislo=lo, q1=q1, med=mid, q3=q3, whishi=hi)],
               positions=[cx], widths=20.5, capwidths=11.5,
               manage_ticks=False, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#727070" if j%2==0 else "white", lw=3),
               whiskerprops=dict(lw=2.8), capprops=dict(lw=2.8),
               medianprops=dict(color="black", lw=3.3))
        for level, n in freq.items():
            spread = min(4.5*(n-1), 20)
            xs = cx + np.linspace(-spread/2, spread/2, n)
            if n == 1 and level not in [hi, lo]:
                xs -= 3
            ax.scatter(xs, np.full(n, level), s=39, facecolors="none",
                       edgecolors=[pal[j % 2]], lw=2.55, zorder=4)
        ax.text(cx, -5.36, str(sum(freq.values())), ha="center", va="center",
                fontsize=23, family="Arial")
    for a, b, left, right in zip(x[::2], x[1::2], [7.35,7.15,6.6,7.7], [4.2,2.7,2.8,2.7]):
        ax.plot([a,a,b,b], [left,8.8,8.8,right], color="black", lw=2.8, solid_capstyle="butt")
        ax.text((a+b)/2, 8.83, "****", fontsize=23, ha="center", va="center", family="Arial")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.text(.005, .005, " ", fontsize=1)
    fig.text(.995, .995, " ", fontsize=1)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.03, facecolor="#FFFFFF")
    plt.close(fig)

