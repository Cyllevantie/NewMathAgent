# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
from matplotlib.colors import to_rgb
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
    base = ["#858688", "#59269f", "#6253a6", "#ed6b1c", "#ff1515"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap:
        return [plt.get_cmap(cmap)(v) for v in (.42, .12, .28, .8, .62)]
    return base


def light(color, frac):
    return np.array(to_rgb(color)) * (1 - frac) + frac


gray, violet, blue, orange, red = _resolve_colors()
ink = "#231f20"
fig = plt.figure(figsize=(6.21, 5.34))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 621), ylim=(534, 0))
ax.axis("off")


def label(x, y, s, size=17, color=ink, **kw):
    ax.text(x, y, s, fontsize=size * .72, color=color, ha="center",
            va=kw.pop("va", "center"), zorder=8, **kw)


def line(x, y, x2, y2, w=1.25, c=ink, **kw):
    ax.plot([x, x2], [y, y2], lw=w * .72, color=c, solid_capstyle="butt", **kw)


def bead(x, y, n):
    color = orange if n in (4, 7) else blue
    for t in np.linspace(0, .96, 25):
        ax.add_patch(Circle((x - t, y - 4*t), 12.4*(1-t),
                            fc=light(color, .16+.48*np.sqrt(t)), ec="none"))
    ax.add_patch(Circle((x, y), 12.3, fc="none", ec=color, lw=.78))
    label(x, y, str(n), 15, family="DejaVu Sans")


label(51, 56, "h", 38, weight="bold", family="DejaVu Sans")
label(353, 57, "含双标记的模块组合（八个单元）", 21, red)
for shift, name in [(0, "开放状态"), (290, "连接状态")]:
    for n, (x, y) in enumerate(zip([99, 124, 148, 173, 198, 223, 248, 273],
                                    [105, 100, 95, 91, 90, 91, 95, 100]), 1):
        bead(x + shift, y, n)
    line(174 + shift, 103, 174 + shift, 113, 2)
    line(248 + shift, 107, 248 + shift, 116, 2)
    label(176 + shift, 120, "甲", 12)
    label(245 + shift, 123, "乙", 12)
    label(203 + shift, 165, name, 21)
line(474, 120, 528, 121, 2)
line(297, 126.5, 352, 126.5, 2)
ax.add_patch(Polygon([(348, 121.5), (360, 126.5), (348, 131.5), (351, 126.5)], fc=ink))
label(325, 107, "+ 添加剂", 16)


def marker(x, y, g):
    c = [gray, violet][g]
    ax.add_patch(Circle((x, y), 7.2, fc=light(c, [.62, .85][g]),
                        ec=c, lw=1.55, zorder=3))


for g, name in enumerate(["开放状态 + 添加剂", "连接状态 + 添加剂"]):
    marker(376, 196 + g*30, g)
    label(477, 196 + g*30, name, 17)
line(194, 207, 194, 430)
line(193, 429.3, 497.5, 429.3)
for value in [0, 5, 10, 15]:
    y = 387 - 11.95*value
    line(184.5, y, 194, y)
    label(172 if value < 10 else 168, y, str(value), 17, family="DejaVu Sans")
label(132, 319, "相对产出率 (%)", 20, rotation=90)
line(196, 387.4, 496, 387.4, 2.3, "#a9aaad", ls=(0, (5, 2.6)))
# 示意散点根据图中可辨位置估计，横线与误差端点按原版布局给出。
groups = [
    (216, [381, 385, 394], 386, 381, 391),
    (250, [362, 372, 386], 373, 366, 380),
    (284, [307, 312, 318], 312.5, 309, 316),
    (318, [222.5, 260, 262], 248.5, 235.5, 261.5),
    (374, [384.5, 388, 396], 389.5, 386, 393),
    (408, [390.5, 398, 406], 398, 393, 403),
    (441.5, [397, 403, 408], 402.5, 399, 406),
    (475.5, [379, 389, 405], 391.5, 384, 399)]
for i, (x, ys, mean, lo, hi) in enumerate(groups):
    line(x-1, 429, x-1, 439)
    label(x, 446, ["0", "3.41", "34.1", "340.8"][i % 4], 17,
          rotation=90, va="top")
    for y in ys:
        marker(x+.5, y, i//4)
    line(x, lo, x, hi, 2, gray, zorder=4)
    for y in (lo, hi):
        line(x-7, y, x+7, y, 2.2, gray, zorder=4)
    line(x-14, mean, x+14, mean, 2.2 if i else 1, zorder=5)

for x1, x2, y, cx, value in [
    (215, 317, 208.5, 287, r"4.28\times10^{-6}"),
    (216, 284, 237.8, 257, "0.0004"),
    (216, 250.5, 269.8, 243, "0.5343"),
    (373, 475, 310.5, 434, "0.9950"),
    (374, 442, 337, 413, "0.2311"),
    (374, 409, 365.4, 398, "0.5132")]:
    line(x1, y, x2, y)
    label(cx, y - (15 if y == 208.5 else 11), "$P = " + value + "$", 16.5,
          math_fontfamily="dejavusans")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)

