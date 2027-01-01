# -*- coding: utf-8 -*-
"""两种工况的三指标响应。均值和误差限按原图纵轴估读。"""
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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1, .5, .9])
    return ["#F58231", "#00AEEF", "#808184"]


# 每行依次为基准点及六个时间点，左、右各一组。
means = np.array([
    [4.53, 4.20, 3.98, 4.14, 3.79, 4.38, 4.32, 3.60, 3.60, 5.06, 4.99, 4.67, 4.36, 3.76],
    [4.76, 5.32, 4.99, 5.05, 5.07, 4.60, 4.98, 10.39, 5.33, 12.44, 13.68, 12.60, 12.60, 5.40],
    [4.40, 3.94, 4.39, 4.11, 4.43, 4.72, 4.53, 4.02, 4.67, 7.06, 6.15, 6.98, 6.73, 4.96]
])
errors = np.array([
    [.44, .30, .66, .69, .56, 1.22, .36, .34, .58, .75, .70, .86, .86, .21],
    [.49, .82, .14, .09, .59, .70, .74, 1.02, .42, .36, 2.34, .56, 2.16, .42],
    [.75, 1.52, .34, .98, .86, .19, .60, .71, .41, .90, .88, .81, .41, .46]
])


def draw():
    w, h = 1063, 669
    pt = 72 / 120
    fig = plt.figure(figsize=(w / 120, h / 120))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()

    def line(x, y, width, z=3):
        ax.plot(x, y, color="black", lw=width * pt, solid_capstyle="butt", zorder=z)

    def label(x, y, s, size=29, align="center", **kw):
        ax.text(x, y, s, fontsize=size * pt, ha=align, va="center", weight="bold", **kw)

    label(47, 68, "K", 62, "left", fontfamily="Arial")
    label(81, 313, "指标计数增加的\n单元占比（%）", 28, rotation=90, linespacing=1.12)
    label(1000, 155, "系统甲", 26, "right")
    for v in range(0, 21, 5):
        y = 493.5 - 18.03 * v
        label(159, y, str(v), 30, "right", fontfamily="Arial")
        line([176, 186], [y, y], 5.5)
        if 0 < v < 20:
            line([185, 1014], [y, y], 1.55, 0)
    ax.add_patch(Rectangle((185, 133), 828.5, 360.5, fill=False, lw=5.6 * pt, zorder=2))

    x = np.linspace(215, 985, 14)
    for i, c in enumerate(colors()):
        mid = 155 + i * 45
        ax.add_patch(Rectangle((196, mid - 14), 28, 28, fc=c, ec="k", lw=1.6 * pt))
        label(229, mid, "指标" + "甲乙丙"[i], 26, "left")
        loc = x + (i - 1) * 15.55
        top = 493.5 - means[i] * 18.03
        ax.bar(loc, 493.5 - top, bottom=top, color=c, edgecolor="k",
               width=9.6, linewidth=1.8 * pt, zorder=3)
        ax.errorbar(loc, top, yerr=errors[i] * 18.03, fmt="none", ecolor="k",
                    elinewidth=1.55 * pt, capsize=4.9 * pt, capthick=1.6 * pt, zorder=4)

    # 两行开关组合与时间刻度。
    for row, y in enumerate((530, 562)):
        label(180, y, ["工况甲", "工况乙"][row], 27, "right")
        for j, cx in enumerate(x):
            if (j < 7) != bool(row):
                line([cx - 12, cx + 12], [y, y], 5.7)
                line([cx, cx], [y - 12, y + 12], 5.7)
            else:
                line([cx - 6.6, cx + 6.6], [y + 3, y + 3], 5.6)
    for j in (1, 8):
        line([x[j] - 17, x[j + 5] + 16], [584, 584], 2.9)
        for k in range(6):
            label(x[j + k], 609, str(2 * k), 34, fontfamily="Arial")

    line([629, 629, 985, 985], [244, 173.5, 173.5, 329], 4.2)
    for cx, cy in [(629, 260), (746, 244), (808, 186), (809, 153), (866, 241), (925, 204)]:
        for theta in np.arange(5) * 2 * np.pi / 5:
            line([cx, cx + 11 * np.sin(theta)], [cy, cy - 11 * np.cos(theta)], 4.6)
    for cx, cy in [(691, 367), (981, 357)]:
        label(cx, cy - 1, "不显著", 17)
        line([cx - 25, cx + 25], [cy + 14, cy + 14], 4)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

