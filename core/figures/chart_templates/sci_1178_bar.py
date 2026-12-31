# -*- coding: utf-8 -*-
"""七项共同指标的秩相关系数。均值、误差及观测位置根据原图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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


def resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.25), cmap(.8)
    return "#0202F8", "#E40516"


def draw():
    neg, pos = resolve_colors()
    fig = plt.figure(figsize=(7, 5.06), facecolor="white")
    def label(x, y, text, size=14, **kwargs):
        fig.text(x / 350, 1 - y / 253, text, fontsize=size,
                 ha="center", va="center", **kwargs)

    label(43, 45.5, "E", 17, weight="bold")
    label(174, 52.5, "7 项共同指标", 15.5)
    for x, color, title in [(114.5, neg, "下降"), (182, pos, "上升")]:
        fig.add_artist(Rectangle((x / 350, 1 - 78 / 253), 9 / 350, 5.5 / 253,
                                 transform=fig.transFigure, fc=color, ec="none"))
        label(x + 19.5, 75.3, title, 13.4)

    ax = fig.add_axes([60 / 350, 72 / 253, 238.5 / 350, 92 / 253])
    ax.set(xlim=(-.8, 1), ylim=(6.74, -.76), yticks=[])
    for side in ("left", "right", "top"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_linewidth(1.9)
    ticks = np.arange(-3, 5) / 4
    ax.set_xticks(ticks, [f"{x:.2f}".replace("-", "−") if x else "0" for x in ticks])
    ax.tick_params(axis="x", width=1.7, length=5.6, labelsize=14.5, pad=1.3)
    ax.set_xlabel("斯皮尔曼秩相关系数", fontsize=14.6, labelpad=2.2)

    values = np.array([-.445, -.390, .388, .552, .545, .580, .570])
    errors = [.062, .032, .033, .104, .037, .012, .023]
    observations = [
        [-.574, -.398, -.317], [-.435, -.405, -.320],
        [.355, .396, .439], [.425, .434, .767],
        [.481, .510, .619], [.568, .582, .590], [.495, .579, .591]
    ]
    rows = np.arange(len(values))
    ax.barh(rows, values, height=.82, color=[neg, neg] + [pos] * 5,
            edgecolor="none", xerr=errors,
            error_kw=dict(ecolor="#222222", elinewidth=1.1, capsize=3, capthick=1.1))
    ax.axvline(0, color="black", lw=2.1)
    for i, pts in enumerate(observations):
        ax.scatter(pts, [i]*len(pts), s=23, c="black", linewidths=0, zorder=4)
        ax.text(.018 if i < 2 else -.04, i, f"指标 {i + 1:02d}",
                color=neg if i == 1 else "black", fontsize=13.6,
                va="center", ha="left" if i < 2 else "right")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 保留原有页边距，防止紧边界导出时裁去留白。
    fig.text(.01, .014, " ", fontsize=1, va="bottom", ha="left")
    fig.text(.99, .986, " ", fontsize=1, va="top", ha="right")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

