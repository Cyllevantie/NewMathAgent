# -*- coding: utf-8 -*-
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def _resolve_colors():
    base = ["#112f44", "#225980", "#3b94c8", "#6ac1e9",
            "#fa3740", "#ff7e79", "#d5d5d5"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .94, 7))
    return base

# 由图中分界线估读的累计百分比，顺序从底部灰色至顶部深蓝色。
bounds = np.array([
    [.3, 5.6, 20.2, 28.4, 79.0, 99.6, 100],
    [.3, 3.9, 12.5, 21.5, 84.0, 99.6, 100],
    [.5, 5.9, 36.4, 48.5, 80.4, 99.4, 100],
    [1.1, 4.1, 9.3, 23.1, 79.4, 99.7, 100],
    [.2, .6, 3.3, 9.1, 40.2, 99.4, 100],
    [.1, .3, 6.6, 12.2, 52.3, 85.0, 100],
])
# 单侧误差，单位为百分点。
errors = np.array([
    [.2, 1.1, 1.5, 3, 2.2, .1, 4.6],
    [.2, 1.1, 1.3, 2.1, 3.1, .1, 2.5],
    [.3, 1.6, 1.4, 1.1, 4.1, .2, 2],
    [.3, .7, .9, 2.1, 1.6, .1, 2],
    [.1, .5, .8, 1.3, 1.3, .2, 1.8],
    [.1, .3, 1.1, 1.4, 2.2, 2, 3.7],
])

def draw():
    colors = _resolve_colors()
    w, h = 703, 573
    fig = plt.figure(figsize=(w/144, h/144))
    canvas = fig.add_axes([0, 0, 1, 1], xlim=(0, w), ylim=(h, 0))
    canvas.set_axis_off()
    def label(x, y, s, size=13, align="center", **kwargs):
        canvas.text(x, y, s, size=size, ha=align, va="center", **kwargs)
    label(51, 55, "d", 19, weight="bold", family="DejaVu Sans")
    label(297, 59, "模型系统样本", 13.4)
    label(76, 274, "双指标均为正的样本占比（%）", 13, rotation=90)
    for panel, left in enumerate([170.4, 317.4]):
        label(left+56, 102, ["第5天", "第12天"][panel], 13)
        ax = fig.add_axes([left/w, (h-422)/h, 111/w, 296/h])
        ax.set_xlim(0, 111)
        ax.set_ylim(0, 110)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_linewidth(.65)
        x = np.array([22.2, 55.5, 88.8])
        ax.set_xticks(x, [""] * 3)
        # 逐字等距排列，使两组斜排标签保留相同的基线和字距。
        for xi, name in zip(x, ["工况甲组", "工况乙", "工况丙变型"]):
            for j, char in enumerate(reversed(name)):
                label(left + xi + 3 - 16.5*j, 456 + 16.5*j, char, 7.9, rotation=45)
        ax.set_yticks([0, 50, 100])
        ax.tick_params(length=5.8, width=.65, pad=6)
        ax.tick_params(axis="y", labelleft=panel==0, labelsize=11.4)
        sl = slice(panel*3, panel*3+3)
        bottom = np.zeros(3)
        for top, c in zip(bounds[sl].T, reversed(colors)):
            ax.bar(x, top-bottom, bottom=bottom, width=21, color=c,
                   edgecolor="black", linewidth=.62)
            bottom = top
        for top, err in zip(bounds[sl].T, errors[sl].T):
            ax.vlines(x, top, top+err, colors="black", linewidth=.62)
            ax.hlines(top+err, x-6, x+6, colors="black", linewidth=.62)
    for y, title in [(149.5, "甲类"), (360.3, "乙类")]:
        label(502, y-21, title, 12.8, "left")
        canvas.hlines(y, 502, 648, color="black", linewidth=.65)
    entries = [
        "指标一$^{-}$ 参照$^{+}$", "指标一$^{+}$ 低信号", "指标一$^{+}$ 中信号", "指标一低 信号高",
        "指标二$^{-}$ 乙二型", "指标二$^{+}$ 乙二型", "乙一型"
    ]
    for y, c, name in zip([172, 209, 246, 283, 382, 419, 456], colors, entries):
        canvas.add_patch(Rectangle((467, y-12), 23.7, 24, fc=c, ec="black", lw=.65))
        label(505, y, name, 10.7, "left")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

