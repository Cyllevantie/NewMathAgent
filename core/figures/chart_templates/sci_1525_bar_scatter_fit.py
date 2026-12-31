# -*- coding: utf-8 -*-
"""三种工况下的相对变化。柱高、误差与单次观测值均由图示估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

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


def resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.2, .55, .88])
    return ["#6086B1", "#F58017", "#C3493D"]


# 每项依次为柱高、误差半宽和三个样本值（0、24、48 小时分列）。
panels = [
    [
        (1, 0, [.94, 1.15, 1.01]), (3.3, .56, [2.61, 4.58, 3.15]), (3.6, 1.68, [2.17, 6.79, 2.62]),
        (1, 0, [.88, 1.03, .97]), (2.47, 1.21, [1.21, 4.71, 1.98]), (2.40, .9, [3.65, 1.16, 2.91]),
        (1, 0, [.85, 1.06, .93]), (9.64, 5.4, [3.44, 5.5, 20.17]), (4.55, .28, [4.13, 4.83, 4.79]),
    ],
    [
        (1, 0, [.62, 1.16, 1.11]), (7.62, 1.63, [4.32, 8.96, 9.77]), (5.77, .21, [5.6, 6.09, 5.65]),
        (1, 0, [.69, 1.15, 1.13]), (8.1, .91, [9.43, 6.2, 8.96]), (7.66, .53, [8.41, 6.76, 7.88]),
        (1, 0, [.54, 1.08, 1.08]), (13.2, 1, [11.84, 15.09, 12.7]), (6.62, .76, [5.22, 6.63, 8.04]),
    ]
]
# 比较的起止柱序号、横线高度（距顶部）、标注内容
comparisons = [
    [(0, 1, 284.6, "0.0161"), (0, 2, 245.5, None), (3, 4, 285.5, None),
     (3, 5, 253.1, None), (6, 7, 156.5, None), (6, 8, 126.6, "0.0001")],
    [(0, 1, 223.2, "0.0169"), (0, 2, 193.2, "0.00002"), (3, 4, 223.2, "0.0021"),
     (3, 5, 192.4, "0.0001"), (6, 7, 167, "0.0002"), (6, 8, 133.5, "0.0023")]
]

W, H = 941, 462
pt = .72
fig = plt.figure(figsize=(W / 100, H / 100))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
ax.set_axis_off()
colors = resolve_colors()
markers = ["o", "s", "^"]
latin = "Arial" if any(f.name == "Arial" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"


def label(x, y, s, size=20.8, *, chinese=False, **kw):
    ax.text(x, y, s, size=size * pt, ha=kw.pop("ha", "center"), va="center",
            fontfamily="sans-serif" if chinese else latin, **kw)


def points(x, y, g):
    ax.scatter(x, y, s=(10.9 * pt)**2, c=[colors[g]], marker=markers[g],
               linewidths=0, zorder=5)


def line(x, y, width=1.25, color="black"):
    ax.plot(x, y, color=color, lw=width * pt, solid_capstyle="butt", solid_joinstyle="miter")


for g, (x, y, name) in enumerate([(68, 49, "工况一（基准输入模式）"),
                                  (368.5, 51, "工况二（持续输入模式）"),
                                  (644.5, 53, "工况三（脉冲输入模式）")]):
    points(x, y, g)
    label(x + 12, y, name, 20.6, chinese=True, ha="left", style="italic")

bottom = 353.25
for k, data in enumerate(panels):
    left = 114.4 + k * 419.2
    scale = (bottom - 137.2) / [25, 20][k]
    xs = left + np.array([20.2, 50.5, 80.8, 131.1, 161.5, 191.8, 242.4, 272.7, 303.1])
    line([left, left, left + 325], [137, bottom, bottom])
    for val in range(0, [26, 21][k], 5):
        y = bottom - val * scale
        line([left - 9.3, left], [y, y])
        label(left - 16.5, y, str(val), ha="right")
    label(left - 65.5, 245, ["指标甲变化倍数", "指标乙变化倍数"][k], chinese=True, rotation=90)
    label(left + 161.5, 411, "启动后时间（小时）", chinese=True)
    for i, (mean, err, samples) in enumerate(data):
        g, t = divmod(i, 3)
        x = xs[i]
        line([x, x], [bottom, bottom + 9.3])
        label(x, 379, str(24 * t))
        top = bottom - scale * mean
        line([x - 9.1, x - 9.1, x + 9.1, x + 9.1], [bottom, top, top, bottom], 2.25)
        if err:
            ends = top + np.array([-1, 1]) * err * scale
            line([x, x], ends, 2.1, colors[g])
            for y in ends:
                line([x - 5.5, x + 5.5], [y, y], 2.1, colors[g])
        offsets = np.array([-5.8, 0., 5.8])
        if (k, i) in [(0, 7), (1, 1), (1, 8)]:
            offsets[:] = 0
        points(x + offsets, bottom - np.array(samples) * scale, g)
    for a, b, y, p in comparisons[k]:
        u, v = xs[a], xs[b]
        line([u, u, v, v], [y + 10.6, y, y, y + 10.6], 2.2)
        if p:
            label((u + v) / 2 + (18 if a == 0 and b == 1 else 6 if a == 0 else 9 if a == 3 else 0), y - 12.3, r"$\mathit{P}$ = " + p, 20.3)
        else:
            label((u + v) / 2 + (14 if a == 6 else 0), y - 12.2, "不显著", 16.5, chinese=True)
label(889, 245, "指标丙变化倍数", chinese=True, rotation=90)

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)


