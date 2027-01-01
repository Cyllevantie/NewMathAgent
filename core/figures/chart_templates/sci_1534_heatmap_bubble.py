# -*- coding: utf-8 -*-
"""指标上调分布。比例、数量及显著性按参考图近似重建。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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

# 类别、占比、数量、显著性分值
ROWS = [
    ("系统对压力的响应", 29.65, 30, 4.58),
    ("系统对外部输入扰动的响应", 19.48, 21, 3.39),
    ("系统单元退出过程的调节机制", 16.08, 18, 3.22),
    ("系统对外部机械载荷变化的响应", 5.89, 7, 2.84),
    ("载荷感知单元的功能分化过程", 3.35, 4, 2.08),
    ("系统对环境压力变化的响应", 5.89, 7, 2.06),
    ("系统修复过程中冗余数据的重新生成", 2.51, 3, 2.03),
    ("系统对单元间信号刺激的响应调节机制", 3.35, 4, 1.52),
    ("系统响应局部异常状态时受损区域的逐步恢复过程", 1.66, 1, 1.51),
    ("系统防护响应强度的正向调节机制", 6.74, 8, 1.48),
    ("系统防护响应过程中对各类中间信号生成速率的\n动态调节与控制机制", 3.35, 4, 1.08)
]


def color_scale():
    stops = ["#382bff", "#8120ed", "#b214b8", "#db1888", "#e21a79", "#ff3030"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        stops = list(get_palette("auto"))
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    if name:
        return plt.get_cmap(name)
    return LinearSegmentedColormap.from_list("score", stops)


def draw():
    # 以排版图的像素为设计单位，转换为印刷点。
    pt = 0.72
    fig = plt.figure(figsize=(9.04, 6.24))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 904), ylim=(624, 0))
    ax.set_axis_off()

    def label(x, y, value, size=21, align="center", **kwargs):
        ax.text(x, y, value, fontsize=size*pt, ha=align, va="center",
                linespacing=1.14, **kwargs)

    def segment(x, y, u, v, color="#222222"):
        ax.plot([x, u], [y, v], lw=1.1*pt, solid_capstyle="butt", color=color)

    def diameter(count):
        return np.interp(count, [1, 3, 4, 7, 8, 10, 18, 20, 21, 30],
                         [11.3, 12.9, 13.6, 15, 15.5, 17, 18.5, 19.1, 19.3, 21.3])

    label(47, 52, "f", 32, fontweight="black", fontfamily="DejaVu Sans")
    label(657.5, 80.5, "指标上调")
    ax.add_patch(plt.Rectangle((539.5, 96.6), 236.1, 452.1, fill=False,
                               lw=1.1*pt, edgecolor="#222222"))
    for tick in (10, 20, 30):
        x = 537.4 + 7.67*tick
        segment(x, 548.7, x, 557.6)
        label(x, 576, str(tick), fontfamily="Arial")

    cmap = color_scale()
    norm = matplotlib.colors.Normalize(1.08, 4.58)
    for y, (name, ratio, count, score) in zip(np.linspace(120.9, 524.3, len(ROWS)), ROWS):
        label(520.5, y, name, 20.6, "right")
        segment(530.4, y, 539.5, y)
        ax.scatter(537.4 + ratio*7.67, y, s=(diameter(count)*pt)**2,
                   color=cmap(norm(score)), linewidths=0)

    label(822, 171, r"$-\log_{10}[P]$", 23)
    edges = np.linspace(294, 192, 257)
    values = np.linspace(norm.vmin, norm.vmax, 256)
    ax.pcolormesh([794, 816], edges, values[:, None], cmap=cmap, norm=norm,
                  edgecolors="face", linewidth=0.06)
    for value in [2, 3, 4]:
        y = 294 - 102*norm(value)
        segment(795, y, 799, y, "white")
        segment(811, y, 815, y, "white")
        label(824, y, str(value), 21, "left", fontfamily="Arial")
    label(797, 393, "数量", 21, "left")
    for y, count in zip([420, 441.8, 466.2], [10, 20, 30]):
        ax.scatter(807.9, y, s=(diameter(count)*pt)**2, color="black", linewidths=0)
        label(827, y, str(count), 21, "left", fontfamily="Arial")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

