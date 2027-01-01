# -*- coding: utf-8 -*-
"""双组模式分析，柱高由图中坐标刻度估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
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


def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return palette[0], palette[1 % len(palette)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.85), cmap(.18)
    return "#f92603", "#0432f9"


up = [233, 225, 215, 213, 211, 209, 209, 195, 186, 171, 101, 53, 44, 27, 22, 20, 18, 17, 16, 11]
down = [66, 66, 62, 54, 53, 42, 41, 36, 35, 34, 34, 33, 32, 31, 29, 29, 29, 28, 28, 27]
up_names = "主信号组 主信号组2 频带3 峰值组1 主信号平均幅度 相位差 主信号组1 波幅1 波幅组乙 波幅2 频率差2 联合峰值组1 偏移量 通道组2 阈值组1 次级峰值组甲 偏移量4 次级峰值分量组乙 偏移量 斜率值".split()
down_names = "分区指标13 时域值4甲 频段3 时域值1 阶次值1 主分区13 子分区13 频段7 时域值1乙 增益值 速率值2 跨度值4 偏差值2 主分区11 未知信号分量 幅度值2 幅度值1 频率差2 子分区11 幅度值6".split()

# All dimensions are in the reference figure's coordinate system.
fig = plt.figure(figsize=(1399 / 120, 1238 / 120))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1399), ylim=(0, 1238))
ax.set_axis_off()
ink = colors()
titles = ("#e90011", "#222689") if ink == ("#f92603", "#0432f9") else ink


def label(x, y, s, size, **kwargs):
    return ax.text(x, 1238-y, s, ha="center", va="center", fontsize=size*.6,
                   weight="bold", **kwargs)


def category(x, y, name):
    # Rotate outlines around their right-hand midpoint to keep the tick gap constant.
    path = TextPath((0, 0), name, size=30, prop=FontProperties(weight="bold"))
    box = path.get_extents()
    transform = (Affine2D().translate(-box.x1, -(box.y0+box.y1)/2)
                 .rotate_deg(45).translate(x-1, 1238-y))
    ax.add_patch(PathPatch(path, transform=transform + ax.transData, color="black", lw=.1))


label(82, 80, "甲", 54)
label(1320, 80, "乙", 54)
label(686, 87, "特征模式分析", 45)
for i, (values, names, highest, step, left, base, direction, start) in enumerate([
        (up, up_names, 250, 50, 227.5, 456, "上升", 642),
        (down, down_names, 80, 20, 225.8, 999.7, "下降", 583)]):
    y0 = 1238 - base
    xs = left + 33.8 + np.arange(len(values)) * 50.9
    ax.bar(xs, np.asarray(values) * 259 / highest, bottom=y0, width=26.4,
           color=ink[i], edgecolor="black", linewidth=1.68)
    ax.plot([left, left, left+1035], [y0+259, y0, y0], color="black", lw=1.6,
            solid_capstyle="butt")
    ax.vlines(xs, y0-24.5, y0, lw=1.6, color="black")
    for v in range(0, highest+1, step):
        y = base - 259*v/highest
        ax.hlines(1238-y, left-24.5, left, color="black", lw=1.6)
        ax.text(left-33, 1238-y, str(v), ha="right", va="center",
                fontsize=24, weight="bold", family="DejaVu Sans")
    for x, name in zip(xs, names):
        category(x, base+52, name)
    label(84+20*i, base-130, r"$\mathbf{-log_{10}}$ 显著性值", 39, rotation=90)
    heading = label((start+1255)/2, base-274, f"第三级工况相对初始状态的{direction}特征",
                    (1255-start)/16.1, color=titles[i])
    ax.hlines(y0+251, start, 1255, color=titles[i], lw=1.2)

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)

