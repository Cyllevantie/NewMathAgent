# -*- coding: utf-8 -*-
"""按参考图估读的十五组指标占比、计数与校正概率。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Rectangle
import numpy as np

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


def _resolve_colors():
    stops = ["#eb5153", "#d66273", "#b37391", "#7d7ca8", "#007fbb"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        stops = list(get_palette("auto"))
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    return plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("adjusted", stops)


# 由上至下，第四列以 10 的负八次方为单位。
groups = [
    ("复杂系统中局部异常信号响应的调节过程", .798, 8, 1.97),
    ("对外部干扰的响应", .563, 51, .18),
    ("执行单元的定向移动", .513, 22, 5.89),
    ("执行单元的迁移", .511, 24, .10),
    ("异常信号响应机制", .504, 60, .08),
    ("对其他关联子系统的响应", .467, 65, .15),
    ("对外部环境中动态扰动信号的响应", .465, 65, .41),
    ("对动态扰动信号的响应", .464, 67, .14),
    ("协作单元的迁移", .453, 24, 9.0),
    ("不同类型系统之间相互作用的协调过程", .451, 68, 1.86),
    ("自主调节响应", .443, 75, .18),
    ("防护机制响应", .440, 77, .12),
    ("自主调节系统的运行过程", .409, 87, .30),
    ("系统对外部输入信号的响应", .401, 91, .19),
    ("基础单元对外部参数变化的响应", .3865, 95, 6.44),
]


def radius(count):
    return 2.5 + 1.22 * np.sqrt(count)


def draw():
    width, height = 1427, 1107
    fig = plt.figure(figsize=(width / 120, height / 120), dpi=120)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
    ax.set_axis_off()
    cmap = _resolve_colors()
    ink = "#0c0b07"

    def label(x, y, s, size=38, align="center", **kwargs):
        ax.text(x, y, s, fontsize=size * .6, ha=align, va="center", color=ink, **kwargs)

    def line(x1, y1, x2, y2, color="#393533"):
        ax.plot([x1, x2], [y1, y2], color=color, lw=1, solid_capstyle="butt")

    label(106, 81, "F", 63, weight="bold", fontfamily="DejaVu Sans")
    label(1020, 86, "上调指标", 41)
    ax.add_patch(Rectangle((841, 127.5), 359, 811, fill=False, ec="#393533", lw=1))

    def xpos(ratio):
        return 868 + (ratio - .4) * 792

    for i, (name, ratio, count, prob) in enumerate(groups):
        y = 152.8 + i * 54.19
        label(828, y, name, 38, "right")
        line(836.5, y, 841, y)
        ax.add_patch(Circle((xpos(ratio), y), radius(count), fc=cmap(prob / 9), ec="black", lw=1))
    for t in (.4, .5, .6, .7, .8):
        x = xpos(t)
        line(x, 938.5, x, 942)
        label(x, 970, f"{t:.1f}", 34, rotation=90, fontfamily="Arial")
    label(1030, 1021, "指标占比", 39)

    label(1216, 145, "校正概率", 32, "left")
    edges = np.linspace(171, 325, 181)
    for i, (top, bottom) in enumerate(zip(edges, edges[1:])):
        ax.add_patch(Rectangle((1216, top), 31, bottom - top + .2,
                               fc=cmap(i / 179), ec="none", antialiased=False))
    for value in (2.5, 5., 7.5):
        y = 168.5 + 17.3 * value
        line(1216, y, 1222, y, "white")
        line(1241, y, 1247, y, "white")
        label(1252, y - 5, f"{value:.1f}e-08", 35, "left", fontfamily="Arial")
    label(1216, 388, "计数", 33, "left")
    for y, count in [(428, 50), (465, 100)]:
        ax.add_patch(Circle((1234, y), radius(count), fc=ink, ec="none"))
        label(1257, y, str(count), 35, "left", fontfamily="Arial")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
