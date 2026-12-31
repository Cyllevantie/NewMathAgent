# -*- coding: utf-8 -*-
"""三类指标分组散点。数值和横向偏移按图估读，显著性值沿用图示。"""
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
        return [pal[i % len(pal)] for i in range(2)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.28, .83])
    return ["#D7D7D7", "#01178D"]


# 每一条记录包含组中心、观测值及各点相对组中心的位移。
groups = [
    (175.7, [35, 20, 16, 12, 6, 3, 0, 0], [-4, 0, 6, 3, -3, 5, -6, 4]),
    (217.5, [625, 600, 570, 450, 380, 250, 150, 170], [6, -6, 6, 0, 0, 0, -6, 6]),
    (286.5, [30, 25, 24, 19, 12, 6, 0, 0], [-4, 3, 0, -2, 3, -3, -6, 6]),
    (328, [445, 400, 350, 175, 150, 100, 35, 45], [6, -6, 0, -6, 6, 0, -6, 6]),
    (397.5, [6, 5, 4, 3, 2, 1, 0, 0], [-4, 1, 4, -6, 0, 6, -3, 1]),
    (439, [260, 250, 280, 140, 140, 150, 70, 60], [6, 0, -6, -6, 6, 0, 3, -3]),
]


def draw():
    w, h = 593, 474
    scale = .6
    colors = _resolve_colors()
    fig = plt.figure(figsize=(w*scale/72, h*scale/72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()

    def line(x, y, width=1.35):
        ax.plot(x, y, color="black", lw=width*scale, solid_capstyle="butt", zorder=1)

    def label(x, y, s, size=25, align="center", **kwargs):
        ax.text(x, y, s, ha=align, va="center", fontsize=size*scale, **kwargs)

    def dots(x, y, color):
        ax.scatter(x, y, s=(15.3*scale)**2, color=color, edgecolors="black",
                   linewidths=1.55*scale, zorder=3)

    baseline = 359.7
    line([148.4, 148.4, 466.7], [103.7, baseline, baseline])
    for value in range(0, 801, 200):
        y = baseline - .32*value
        line([138.2, 148.4], [y, y])
        label(129, y, str(value), 25.3, "right", family=["Arial", "DejaVu Sans"])
    for center, name in zip([196.6, 307.4, 417.9], ["综合\n指标", "指标甲", "指标乙"]):
        line([center, center], [baseline, baseline+10])
        label(center, 404 if "\n" in name else 389, name, 23, linespacing=1.08)
    label(51, 231.7, "每单位信号数", 24, rotation=90)
    label(49.2, 47.6, "c", 33, family="DejaVu Sans", weight="black")

    for i, (center, values, offsets) in enumerate(groups):
        samples = np.asarray(values)
        mean_y = baseline - .32*samples.mean()
        err = .32*samples.std(ddof=1)/np.sqrt(samples.size)
        line([center, center], [mean_y-err, mean_y+err], 1.5)
        for y in (mean_y-err, mean_y+err):
            line([center-7.5, center+7.5], [y, y], 1.5)
        line([center-13.8, center+13.8], [mean_y, mean_y], 1.55)
        dots(center+np.array(offsets), baseline-.32*samples, colors[i % 2])

    for x, y, p in [(198.5, 136, "< 0.0001"), (308.8, 199.2, "= 0.0020"),
                    (417.2, 247, "= 0.0115")]:
        line([x-22.5, x+22.5], [y, y], 1.8)
        label(x-26.5, y-13.8, "P", 25.3, "left", style="italic", family=["Arial", "DejaVu Sans"])
        label(x-1.5, y-13.8, p, 25.3, "left", family=["Arial", "DejaVu Sans"])
    for y, color, text in zip([110.2, 144.4], colors, ["对照", "第200天"]):
        dots(439, y, color)
        label(462, y, text, 23.5, "left")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
