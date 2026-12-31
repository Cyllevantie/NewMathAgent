# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D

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


def bar_color():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        return list(get_palette("auto"))[0]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.55)
    return "#A8A6A9"


def draw():
    # 纵轴已经是以 2 为底的对数。柱端、误差限和各观测点均按原图估读。
    values = [0.63, -4.02, -3.37, -3.61, -1.63, -2.16, 2.39, 3.27]
    limits = [(0.63, -1.0), (-1.78, -6.24), (-1.35, -5.41),
              (-1.96, -5.24), (-0.78, -2.39), (-0.77, -3.59),
              (5.24, -0.44), (3.66, 2.89)]
    # 组内水平错位和对应的对数值
    points = [
        [],
        [(-.12,-2.31),(.12,-2.39),(0,-3.36),(0,-4.20),(0,-7.79)],
        [(0,-.10),(-.12,-3.63),(.12,-3.53),(.12,-4.10),(0,-5.56)],
        [(0,-1.86),(-.12,-3.12),(.12,-2.76),(0,-4.08),(0,-6.20)],
        [(0,-.47),(-.27,-1.35),(0,-1.72),(.27,-1.72),(0,-2.71)],
        [(0,-.48),(.12,-1.48),(-.12,-1.83),(0,-2.85),(0,-4.16)],
        [(0,6.61),(0,3.79),(0,1.68),(0,.32),(0,-.44)],
        [(-.27,3.30),(-.09,3.61),(-.09,2.71),(.09,3.13),(.27,3.49)]
    ]
    labels = ["未施加任何干预的对照组","测试指标一","指标二","测量项三",
              "指标四","指标五","测量项六","测量项七"]
    w, h = 1073, 945
    pt = 72 / 120
    fig = plt.figure(figsize=(w/120, h/120))
    ax = fig.add_axes([373/w, (h-528)/h, 651/w, 279/h])
    ink = "#141414"
    xx = np.arange(8)
    ax.set(xlim=(-.665, 7.67), ylim=(-8, 8))
    ax.bar(xx, values, width=.666, color=bar_color(), linewidth=0)
    for i, ((top, bottom), obs) in enumerate(zip(limits, points)):
        lw = (4.6 if i == 0 else 2.4)*pt
        ax.vlines(i, bottom, top, color=ink, lw=lw)
        ax.hlines([bottom, top], i-.162, i+.162, color=ink, lw=lw)
        if obs:
            offset, y = np.array(obs).T
            ax.scatter(i+offset, y, color=ink, s=(10.4*pt)**2, lw=0,
                       zorder=4, clip_on=False)
    ax.axhline(0, color="#0c0c0c", lw=5.5*pt, zorder=3)
    ax.spines[["top", "right"]].set_visible(False)
    for side in ["bottom","left"]:
        ax.spines[side].set(color=ink, linewidth=4.8*pt)
    ax.set_xticks(xx, [])
    # 使用实际字形轮廓对齐旋转标签末端。行距为 78 / √2，字高为 44。
    for i, label in enumerate(labels):
        glyph = TextPath((0, 0), label, size=44)
        bounds = glyph.get_extents()
        transform = (Affine2D().translate(-bounds.x1, -(bounds.y0 + bounds.y1)/2)
                     .rotate_deg(45).translate(425 + 78.1*i, h-592)
                     .scale(1/w, 1/h) + fig.transFigure)
        fig.add_artist(PathPatch(glyph, fc=ink, lw=0, transform=transform))
    ax.set_yticks(np.arange(-8, 9, 4))
    ax.tick_params(width=4.8*pt, length=26*pt, color=ink, labelcolor=ink)
    ax.tick_params(axis="x", pad=37*pt, labelsize=44*pt)
    ax.tick_params(axis="y", pad=10*pt, labelsize=47*pt)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    fig.text(46/w, 1-76/h, "F", fontsize=64*pt, fontfamily="Arial",
             weight="bold", va="center")
    for x, label in [(164, r"信号相对变化倍数的 $\log_{2}$ 值"), (225, "（处理组/对照组）")]:
        fig.text(x/w, 1-(397 if x == 164 else 382)/h, label, ha="center", va="center",
                 rotation=90, color=ink, fontsize=44*pt)
    for end, level, center in [(6.91,16.59,3.46),(.87,12.00,.47),
                               (2.03,7.66,.92),(2.97,3.1,1.49)]:
        ax.hlines(level, 0, end, color="black", lw=3.3*pt, clip_on=False)
        ax.text(center, level+2.11, "p = 0.02", ha="center", va="center",
                fontsize=46*pt, family="Arial", color=ink)
    # 固定画幅，保留统计标注上方和斜排标签周围的原始空白。
    fig.text(.011, .013, " ", fontsize=1, va="bottom")
    fig.text(.989, .987, " ", fontsize=1, ha="right", va="top")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

