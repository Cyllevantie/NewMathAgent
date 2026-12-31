# -*- coding: utf-8 -*-
"""四组响应时间对照。散点为按图中分布估算的模拟值。"""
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


def _resolve_colors():
    color = "#000083"
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        color = list(get_palette("auto"))[0]
    elif os.environ.get("NMA_FIG_CMAP"):
        color = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.67)
    return color


# 主簇中心、水平离散、回归斜率、残差离散和外围孤立点。
groups = [
    ("工况甲", 22, 24, 5.4, 0.92, 3.8, [(29, 3), (29, 12), (29, 50), (24, 43), (37, 38)]),
    ("工况乙", 17, 21, 4.0, 0.91, 3.0, [(0, 9), (14, 29), (27, 33)]),
    ("工况丙", 13, 16, 4.0, 0.86, 2.6, [(-10, -15), (6, 3), (23, 20)]),
    ("工况丁", 24, 27, 4.5, 1.0, 4.2, [(48, 20), (12, 11), (18, 9), (32, 41)])
]


def draw():
    rng = np.random.default_rng(9049)
    w, h = 689, 790
    fig = plt.figure(figsize=(w / 96, h / 96))
    ink = _resolve_colors()
    fig.text(39/w, 1-49/h, "庚", fontsize=24, weight="bold", va="center")
    for i, (name, mx, my, sx, slope, sy, outer) in enumerate(groups):
        row, col = divmod(i, 2)
        left = 143 + col * 276.3
        bottom = 368 + row * 270.4
        ax = fig.add_axes([left/w, 1-bottom/h, 230/w, 230/h])
        ax.set(xlim=(-21.7, 149), ylim=(-21.7, 149),
               xticks=[0, 50, 100], yticks=np.arange(0, 126, 25))
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_linewidth(0.92)
        ax.tick_params(direction="out", width=0.92, length=8, pad=8,
                       labelsize=16.5, labelleft=col == 0, labelbottom=row == 1)
        ax.text(.51, 1.03, name, transform=ax.transAxes, ha="center", va="top", fontsize=18)
        # 截断双变量正态，保留四组不同的分布斜率和长宽比。
        sample = rng.normal(size=(400, 2))
        u, v = sample[np.sum(sample**2, axis=1) < 6.6][:215].T
        x = np.round(mx + sx*u)
        y = np.round(my + slope*(x-mx) + sy*v)
        ox, oy = np.array(outer).T
        ax.scatter(np.r_[x, ox], np.r_[y, oy], s=58, linewidths=1.53,
                   facecolors="none", edgecolors=ink, alpha=.15)
        ax.plot([-14, 141], [-14, 141], color="black", lw=1.85,
                linestyle=(1.65, (3.3, 3.3)))
    fig.text(54/w, 1-407/h, "施加干预后信号达到峰值的时间（分钟）",
             fontsize=20, rotation=90, ha="center", va="center")
    fig.text(370/w, 1-722/h, "从施加干预到增长开始受到抑制的\n时间间隔（分钟）",
             fontsize=19, ha="center", va="center", linespacing=1.12)
    for corner in (0.012, 0.988):
        fig.text(corner, corner, " ", fontsize=1, va="center", ha="center")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.39, facecolor="#FFFFFF")
    plt.close(fig)

