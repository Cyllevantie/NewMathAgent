# -*- coding: utf-8 -*-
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                   "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[0], pal[1 % len(pal)]]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(.15), cmap(.85)]
    return ["#FF2900", "#0095FF"]


# 从图中估读的柱高、上下误差与三次观测值。横向错开接近的点。
HEIGHT = [[.521, .667, .733, .837, .808, .870, .920],
          [.274, .266, .279, .255, .207, .207, .167]]
ERROR = [[.085, .034, .067, .127, .065, .040, .105],
         [.126, .115, .149, .171, .015, .102, .062]]
SAMPLES = [
    [(.605, .528, .433), (.690, .690, .622), (.801, .727, .668),
     (.965, .833, .709), (.881, .794, .745), (.924, .842, .844), (.988, .975, .798)],
    [(.404, .263, .150), (.386, .224, .185), (.449, .211, .177),
     (.448, .210, .104), (.220, .220, .184), (.298, .236, .095), (.221, .206, .096)]
]
OFFSETS = {(0, 1): (-5, 5, 0), (0, 5): (0, -5, 5), (0, 6): (-5, 5, 0),
           (1, 2): (0, 5, -5), (1, 4): (0, 5, -5), (1, 6): (-5, -5, 0)}


def draw():
    w, h = 673, 561
    fig = plt.figure(figsize=(w / 120, h / 120), dpi=240)
    ax = fig.add_axes([184/w, 174/h, 448/w, 299.5/h])
    ax.set(xlim=(184, 632), ylim=(0, 1.25))
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(1.35)
        ax.spines[side].set_zorder(6)
    ax.set_yticks(np.arange(6)/4, ["0", "0.25", "0.50", "0.75", "1.00", "1.25"])
    centers = np.array([203.5, 432.9])[:, None] + np.arange(7)*29.95
    labels = ["基准组", "指标甲-1", "指标甲-2", "指标乙-1", "指标乙-2", "指标丙-1", "指标丙-2"]
    ax.set_xticks(centers.ravel(), labels * 2, rotation=90)
    ax.tick_params(length=7.4, width=1.35, pad=6.3, labelsize=13.2)
    ax.tick_params(axis="x", labelsize=15)
    colors = _resolve_colors()
    for i, xs in enumerate(centers):
        ax.bar(xs, HEIGHT[i], width=20.25, color=colors[i])
        ax.errorbar(xs, HEIGHT[i], yerr=ERROR[i], fmt="none", ecolor="black",
                    elinewidth=1.35, capsize=2, capthick=1.35, zorder=3)
        for j, x in enumerate(xs):
            ax.scatter(x + np.array(OFFSETS.get((i, j), (0, 0, 0))),
                       SAMPLES[i][j], color="black", s=5.55**2, linewidths=0, zorder=4)

    def label(x, y, s, size, **kwargs):
        fig.text(x/w, 1-y/h, s, fontsize=size, va="center", **kwargs)

    label(40, 48, "庚", 17, weight="bold")
    label(69, 237, "有效单元比率\n（处理值/对照值）", 14.7, ha="center",
          rotation=90, linespacing=.81)
    for i, name in enumerate(["基准组", "测试组"]):
        y = 65.8 + i*28.5
        fig.add_artist(plt.Rectangle((510.8/w, 1-(y+5.8)/h), 11.6/w, 11.6/h,
                                    transform=fig.transFigure, color=colors[i], lw=0))
        label(536, y-1, name, 13.3)

    comparisons = [
        (202, [432, 382, 351, 321, 291, 271, 232],
         [62.6, 82.8, 102.8, 123, 143, 163, 183.3],
         [None, "0.0058", "0.0423", "0.0396", "0.0036", "0.0425", "0.0417"]),
        (431, [611, 581.5, 552, 522.5, 493, 464],
         [167.9, 186.6, 205.6, 224.6, 243.6, 262.6], [None]*6)]
    for left, ends, rows, values in comparisons:
        for right, y, value in zip(ends, rows, values):
            fig.add_artist(plt.Line2D([left/w, right/w], [1-y/h]*2,
                                      transform=fig.transFigure, lw=1.35, color="k"))
            if value is None:
                label((left+right)/2, y-9.7, "不显著", 10.4, ha="center")
            else:
                label(max(238, (left+right)/2), y-9.6, f"$P$ = {value}", 11.65, ha="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.add_artist(plt.Rectangle((12/w, 12/h), 1-24/w, 1-24/h, transform=fig.transFigure, fill=False, lw=0))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

