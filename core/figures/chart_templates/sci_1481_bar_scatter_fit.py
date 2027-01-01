# -*- coding: utf-8 -*-
"""四种工况下的信号强度。柱高、误差与观测值均据图估读。"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.8, .22, .6])
    return ["#8D8C8C", "#323232", "#ED4746"]


def draw():
    colors = _resolve_colors()
    w, h, unit = 915, 925, .5
    fig = plt.figure(figsize=(w/144, h/144), dpi=144)
    canvas = fig.add_axes([0, 0, 1, 1])
    canvas.set(xlim=(0, w), ylim=(h, 0))
    canvas.set_axis_off()
    ax = fig.add_axes([189/w, (h-731.5)/h, 685/w, 611/h])
    ax.set(xlim=(189, 874), ylim=(0, 50), yticks=np.arange(0, 51, 10))
    centers = np.array([268, 443, 618, 793])
    ax.set_xticks(centers, labels=["空白组", "工况甲", "工况乙", "工况丙"])
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("bottom", "left"):
        ax.spines[side].set_linewidth(8*unit)
        ax.spines[side].set_capstyle("butt")
        ax.spines[side].set_zorder(6)
    ax.tick_params(length=12*unit, width=8*unit, pad=6*unit, labelsize=24)
    ax.tick_params(axis="x", labelsize=20, pad=4*unit)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("Arial" if sys.platform == "win32" else "DejaVu Sans")
    canvas.text(64, 67, "I", ha="center", va="center", fontsize=31,
                weight="bold", family="DejaVu Sans")
    canvas.text(63, 473, "信号量 [单位/毫升]", ha="center", va="center",
                rotation=90, fontsize=19)

    # 每行依次为低值组、激活组、双条件组，散点按横向错开位置记录。
    heights = [[.8, 12.2, 12.9], [1.65, 36.65, 12.4],
               [.52, 21.42, 7.42], [.6, 18.95, 1.1]]
    errors = [[0, 3.45, .75], [0, 5.8, 1.35], [0, .23, .2], [0, 4.95, .2]]
    observations = [
        [[.81, .84, .78], [16.1, 10.82, 9.7], [12.36, 13.69, 12.6]],
        [[1.55, 1.75, 1.65], [40.73, 32.53], [11.58, 13.99, 11.65]],
        [[.49, .55, .5], [21.22, 21.61], [6.9, 7.52, 7.4]],
        [[.61, .55, .62], [22.46, 15.44], [.85, 1.26, 1.18]],
    ]
    for i, center in enumerate(centers):
        for j, x in enumerate(center + np.array([-47.5, 0, 47.5])):
            value, err = heights[i][j], errors[i][j]
            ax.bar(x, value, width=32, color=colors[j], linewidth=0)
            if err:
                ax.plot([x, x], [value, value+err], color=colors[1], lw=1.9)
                ax.plot([x-8, x+8], [value+err]*2, color=colors[1], lw=1.9,
                        solid_capstyle="butt")
            points = observations[i][j]
            offsets = np.linspace(-10.5, 10.5, len(points)) if j != 1 or i == 2 else 0
            ax.scatter(np.broadcast_to(x+offsets, len(points)), points,
                       s=(11.3*unit)**2, color="black", lw=0, zorder=4)
        if i:
            ax.plot([center, center+48], [44.95]*2, lw=3.6, color="black",
                    solid_capstyle="butt")
            count = 3 if i == 2 else 2
            xs = center+24 + (np.arange(count)-(count-1)/2)*19.5
            ax.plot(xs, [48.35]*count, ls="none", marker=(5, 2, 0),
                    color="black", ms=8.2, mew=1.65)

    for row, y in enumerate([829.5, 869.5]):
        canvas.text(145, y, ["甲", "乙"][row], ha="center", va="center", fontsize=17)
        for x0 in (232, 402, 574, 744):
            for k in range(3):
                fill = ("black" if row == 0 and k else
                        colors[2] if row == 1 and k == 2 else "white")
                edge = "#231F20" if fill == "white" else fill
                canvas.add_patch(plt.Rectangle((x0+47*k-10.25, y-10.25),
                                               20.5, 20.5, facecolor=fill,
                                               edgecolor=edge, linewidth=1.75))
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
