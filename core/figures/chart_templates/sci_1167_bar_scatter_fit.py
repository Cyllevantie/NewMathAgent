# -*- coding: utf-8 -*-
"""按参考图估读三组均值与重复测量，用固定种子模拟两个信号分布。"""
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


def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in (0, 1, 2, 3, 4, 5)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .88, 6))
    return ["#d4d4d4", "#8cadd3", "#808080", "#000080", "#85c3ff", "#2355ac"]


grey, blue, low, high, sky, ink = colors()
unit = 0.5
fig = plt.figure(figsize=(1363/144, 587/144))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1363), ylim=(587, 0))
ax.set_axis_off()


def label(x, y, s, size=24, **kw):
    ax.text(x, y, s, fontsize=size*unit, va="center", ha=kw.pop("ha", "center"), **kw)


def line(x, y, width=1.3, color="black"):
    ax.plot(x, y, lw=width*unit, c=color, solid_capstyle="butt", zorder=3)


groups = ["对照组", "处理组"]
for x, letter in [(67, "d"), (800, "e")]:
    label(x, 70, letter, 32, fontfamily="DejaVu Sans", weight="bold")

# 轴起止位置、刻度、指标、柱宽、均值、误差及测量值。
panels = [
    (154, 278, 160, 20, 5, 74, 38, [
        (193, 12.1, .38, [12.43, 11.44, 12.38]),
        (241.5, 17.42, .87, [18.46, 15.9, 18.0])]),
    (373, 510, 195, 6, 2, 305, 40, [
        (414.3, 1.63, .49, [1.08, 2.58, 1.29]),
        (466.8, 5.19, .35, [4.58, 5.74, 5.28])]),
    (622, 750, 150, 25, 5, 537, 38, [
        (661.4, 2.16, .81, [3.38, .79, 2.49]),
        (708.9, 18.3, 1.96, [19.19, 14.68, 21.08])])
]
for j, (left, right, top, maximum, step, title_x, w, bars) in enumerate(panels):
    scale = (444-top)/maximum
    label([216, 440, 685][j], 86, "样本组" + "一二三"[j])
    label(title_x, 299, "指标甲平均测量强度 (× %d)" % (10 if j == 2 else 100), 23, rotation=90)
    line([left, left, right], [152 if j == 1 else top, 444, 444])
    for v in range(0, maximum+1, step):
        y = 444 - scale*v
        line([left-12, left], [y, y])
        label(left-25, y, str(v), ha="right")
    for i, (x, mean, err, data) in enumerate(bars):
        y = 444 - scale*mean
        ax.bar(x, 444-y, bottom=y, width=w, color=[grey, blue][i], ec="black", lw=.65)
        h = y - scale*err
        line([x, x], [y, h])
        line([x-10, x+10], [h, h])
        offsets = [-w*.36, 0, w*.36] if not i or not j else [0, 0, 0]
        ax.scatter(x+np.array(offsets), 444-scale*np.array(data), s=35, c=[(low,high)[i]],
                   edgecolor="black", linewidths=.65, zorder=4)
        label(x+2, 459, groups[i][:2], 23, rotation=45, ha="right", rotation_mode="anchor")
    mid = [217.5, 443.5, 674][j]
    line([mid-25, mid+25], [158.7, 158.7])
    label(mid, 151, "**", 25, fontfamily="DejaVu Sans")

rng = np.random.default_rng(8699)
label(1096, 106, "样本组二")
label(802, 295, "指标甲测量信号强度", 21, rotation=90)
label(917, 483, "指标乙")
for x, y, dx, dy in [(803, 202, 0, -30), (962, 483.5, 343, 0)]:
    ax.arrow(x, y, dx, dy, length_includes_head=True, width=2.1, head_width=12,
             head_length=14, shape="full", overhang=.23, linewidth=0, color="black")

for i, left in enumerate([885.5, 1105.5]):
    label(left+100, 154, groups[i])
    line([left, left, left+201], [172, 372.5, 372.5], 1.4, "#777777")
    for k, tick in enumerate(["0", "100,000", "200,000"]):
        x = left + k*77.1
        line([x, x], [372.5, 377.5], 1.8)
        label(x+4, 393, tick, 23.6, rotation=45, ha="right", rotation_mode="anchor")
    for y, tick in [(326, "0"), (238, r"$10^{4}$"), (190, r"$10^{5}$")]:
        line([left-5.5, left], [y, y], 1.7)
        if not i:
            label(left-17, y, tick, 26, ha="right")
    for y in np.r_[326+np.arange(-9, 10)*.55, 293-55*np.log10(np.arange(1, 10)),
                   238-48*np.log10(np.arange(2, 10)), 190-48*np.log10(np.arange(2, 3)),
                   359-14*np.log10(np.arange(1, 10))]:
        line([left-3, left], [y, y], .85)
    # 以分段折线分区，云团的上下界随横坐标平移。
    xx = np.array([6, 20, 37, 65, 122, 199])
    yy = np.array([307, 295, 282, 275, 268, 259])
    n = (9500, 13500)[i]
    x = 7 + rng.beta(2.3, (5.6, 3.95)[i], n)*158
    threshold = np.interp(x, xx, yy)
    base = np.interp(x, [7, 20, 41, 68, 90, 130, 165], [321, 326, 322, 314, 302, 282, 272])
    delta = np.abs(rng.normal(0, 18, n))
    y = base - delta - rng.normal(0, 2, n)
    tail = rng.random(n) < (.43, .49)[i]
    y[tail] -= rng.gamma(3, (5.8, 8.6)[i], tail.sum()) - 0.24*np.maximum(x[tail]-54, 0)
    y = np.maximum(y, threshold - (65 if i else 38) - rng.exponential(5, n))
    keep = y > 184
    for mask, c in [(y >= threshold, low), (y < threshold, sky)]:
        m = mask & keep
        ax.scatter(left+x[m], y[m], s=2.5, color=c, marker="s", linewidths=0, alpha=.92)
    line(left+np.r_[xx, 199, 6, 6], np.r_[yy, 178, 178, 307], 1.2, "#242424")
    label(left+10, 196, r"指标甲$^{+}$", 22, ha="left", color=ink, zorder=5)

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)


