# -*- coding: utf-8 -*-
"""两种模式的分组分布。箱线与分位点自参照图估读，散点仅用于模拟。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, PathPatch, Polygon
from matplotlib.path import Path as Curve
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.16), cmap(.83)
    return "#0000ff", "#ff0000"

blue, red = _resolve_colors()
fig = plt.figure(figsize=(519/120, 558/120))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 519), ylim=(558, 0))
ax.axis("off")
rng = np.random.default_rng(8550)

def label(x, y, s, size=26, **kwargs):
    ax.text(x, y, s, fontsize=size*.6, va="center", ha=kwargs.pop("ha", "center"),
            fontfamily="Arial" if s.isascii() else "sans-serif", **kwargs)

def line(x, y, width=1.3):
    ax.plot(x, y, color="black", lw=width*.6, solid_capstyle="butt")

def level(value):
    return 451.5 - np.asarray(value)*6.515

line([89.5, 89.5, 478.5], [40.6, 471.1, 471.1])
for t in range(0, 61, 20):
    line([79.7, 89.5], [level(t)]*2)
    label(68.5, level(t), str(t), 24, ha="right")
for x, limit in [(195.7, 200), (372.3, 400)]:
    line([x, x], [471, 481])
    label(x-7, 504, f"质荷比 < {limit}", 25.6)
for y, name, color in [(53, "默认模式", blue), (92, "选择模式", red)]:
    ax.add_patch(Rectangle((107.5, y-11.9), 23.8, 23.8, fc=color, ec="none"))
    label(146, y-1, name, 25.5, ha="left")

def draw_group(x, color, quantiles, tx, ty):
    # 分位序列涵盖须端、四分位数和极端观测值
    low, q1, median, q3, high = level(np.asarray(quantiles)[[1,3,4,5,7]])
    for end, edge in ((low, q1), (high, q3)):
        line([x, x], [edge, end], 2.6)
        line([x-8.8, x+8.8], [end]*2, 2.6)
    ax.add_patch(Rectangle((x-21.9, q3), 43.8, q1-q3, fc=color, ec="black", lw=1.56))
    line([x-21.9, x+21.9], [median]*2, 2.1)
    n = 540
    p = (np.arange(n)+rng.random(n))/(n-1)
    values = np.interp(p, [0, .01, .1, .25, .5, .75, .93, .993, 1], quantiles)
    ax.scatter(x+rng.uniform(-17.8, 17.8, n), level(values), s=1.75**2,
               c="black", alpha=.5, linewidths=0, zorder=4)
    label(tx, ty, f"{quantiles[4]:.1f}%", 28)

draw_group(169.3, blue, [0, 0, .14, .45, .9, 1.55, 2.62, 3.36, 4], 154, 407)
draw_group(222.4, red, [2.2, 2.3, 4.65, 7.6, 11.8, 16.5, 22.5, 29.4, 31.1], 223, 224)
draw_group(345.9, blue, [.5, .55, 1.7, 2.7, 4.8, 8, 11.3, 15.7, 17.7], 334, 317)
draw_group(399.0, red, [4.8, 4.9, 9.3, 13.4, 20.6, 28.4, 37.9, 49.5, 52.3], 406, 87)

def arrow(points, head, x, y, factor):
    path = Curve(points, [Curve.MOVETO] + [Curve.CURVE4]*3)
    ax.add_patch(PathPatch(path, fc="none", ec=red, lw=1.32))
    ax.add_patch(Polygon(head, closed=True, fc=red, ec="none"))
    label(x, y, factor, 25, color=red)

arrow([(160,384), (157,342), (161,293), (184,274)],
      [(178,270.5), (192.5,270.5), (182.5,281), (184,274)], 152, 267, "12×")
arrow([(341,291.5), (335,229), (340,159), (361,139)],
      [(355,137), (369.5,135), (360,146.5), (361,139)], 330, 145, "4×")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)
