# -*- coding: utf-8 -*-
"""分级距离对照。数值根据图面刻度估读，单位为纳米。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#82D0FF", "#F99B9B", "#D9ADFF", "#EFC561"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .85, 4))
    return colors


def draw():
    blue, pink, purple, gold = _resolve_colors()
    fig = plt.figure(figsize=(589/100, 453/100))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 589), ylim=(453, 0))
    ax.set_axis_off()
    left, right, top, bottom = 145.7, 542.6, 61.9, 380.9
    centers = left + (np.arange(5) + .5) * (right-left)/5
    width = .30 * (right-left)/5
    # 断轴上下两段等比例，省略 0.31 到 0.50 之间的区间。
    def y(value):
        value = np.asarray(value)
        return np.where(value >= .50, top + (.58-value)*2090,
                        bottom - (value-.24)*2090)

    def label(x, h, s, size=16, **kwargs):
        ax.text(x, h, s, ha="center", va="center", fontsize=size, **kwargs)

    def segment(xs, ys):
        ax.plot(xs, ys, color="black", lw=.94, solid_capstyle="butt")

    for shift, data, fill, stroke, mark, size in [
        (-.5, [.51, .55, .56, .56, .55], blue, purple, "s", 7.7),
        (.5, [.30, .28, .28, .26, .26], pink, gold, "o", 8.9),
    ]:
        x = centers + shift * width
        heights = y(data)
        ax.bar(x, heights-bottom, width, bottom=bottom, facecolor=fill,
               edgecolor="black", linewidth=.94)
        ax.plot(x, heights, lw=1.55, color=stroke, marker=mark,
                markersize=size, markeredgewidth=0)

    for h in (top, bottom):
        segment([left-.46, right+.46], [h, h])
    for x in (left, right):
        segment([x, x], [top, 228.8])
        segment([x, x], [234, bottom])
        for h in (228.8, 234):
            segment([x-5.8, x+5.8], [h+2.9, h-2.9])
    for v in (.56, .52, .28, .24):
        segment([left, left+6], [y(v)]*2)
        label(109, y(v), f"{v:.2f}", family="DejaVu Sans")
    for x, name in zip(centers, "一二三四五"):
        label(x, 403, "第"+name+"级", 14.3)
    label(52, 221, "距离（纳米）", 18.6, rotation=90)
    label(51, 55, "b", 27.4, family="DejaVu Sans", weight="bold")
    for h, fill, name in [(79.4, blue, "长度"), (115.6, pink, "间距")]:
        ax.add_patch(Rectangle((157.2, h-11.8), 23.5, 23.6,
                               facecolor=fill, edgecolor="black", lw=.94))
        label(215, h, name, 15.2)
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
