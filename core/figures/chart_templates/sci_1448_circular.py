# -*- coding: utf-8 -*-
"""各组所含单元数量的分布。中心为独立单元，外环以多单元组的合计为分母。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Wedge, Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#dddddd", "#ff7f0e", "#1f77b4", "#ffffa2", "#f9a602",
            "#6a3d9a", "#b2df8a", "#b15928", "#e58bb9", "#edb184"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    return plt.get_cmap(cmap)(np.linspace(.05, .95, len(base))) if cmap else base


def draw():
    counts = np.array([211, 274, 366, 344, 370, 384, 399, 240, 207, 1247])
    colors = _resolve_colors()
    fig = plt.figure(figsize=(573/100, 899/100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(10, 583), ylim=(10, 909))
    ax.set_axis_off()

    def label(x, y, s, size=24, **kw):
        ax.text(x, 919-y, s, fontsize=size*.72, va="center",
                ha=kw.pop("ha", "center"), fontfamily=kw.pop("fontfamily", "Arial"), **kw)

    label(51, 56, "h", 40, fontweight="black", fontfamily="DejaVu Sans")
    label(324, 122, f"单元数 = {counts.sum():,}", 26, fontfamily="sans-serif")

    center = np.array([320.8, 919-380.1])
    ax.add_patch(Circle(center, 93.3, color=colors[0], lw=0))
    label(320.5, 377, f"({counts[0]})")
    positions = [(285, 199, 226), (206.5, 242, 268), (156, 326, 352),
                 (158.5, 423, 449), (223, 508, 534), (328.5, 541, 567),
                 (417, 516, 543), (463, 473, 496), (467.5, 274, 300)]
    fractions = counts[1:] / counts[1:].sum()
    angles = 90 + 360 * np.r_[0, fractions.cumsum()]
    for i, (x, y, y2) in enumerate(positions, 1):
        start, end = angles[i-1:i+1]
        mid = np.deg2rad((start+end)/2)
        origin = center + 6.1*np.array([np.cos(mid), np.sin(mid)])
        ax.add_patch(Wedge(origin, 211.5, start, end, width=90.4,
                           facecolor=colors[i], edgecolor="black", linewidth=.77))
        label(x, y, f"{fractions[i-1]:.1%}", 27 if i == 1 else 24)
        label(x, y2, f"({counts[i]:,})")

    label(359, 670, "每个分组中包含的单元数量", 26, fontfamily="sans-serif")
    for i, color in enumerate(colors):
        col, row = divmod(i, 5)
        x, y = 213.8 + col*158.1, 707.2 + row*38.35
        ax.add_patch(Rectangle((x-11.85, 919-y-11.85), 23.7, 23.7,
                               facecolor=color, edgecolor="black", linewidth=1.0))
        label(x+26, y-.5, str(i+1) if i<9 else "≥10", ha="left")

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.1, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

