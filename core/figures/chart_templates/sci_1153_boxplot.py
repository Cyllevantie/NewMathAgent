# -*- coding: utf-8 -*-
"""多工况响应比较。五数概括和显著性数值来自图面估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D
from matplotlib.font_manager import FontProperties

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

# 下须、下四分位数、中位数、上四分位数、上须
GROUPS = [
    ("基准工况", 4.06, 4.98, 5.34, 5.69, 6.45),
    ("低载运行组", 4.69, 5.43, 5.83, 6.03, 6.17),
    ("低载稳态运行组", 5.11, 5.30, 5.47, 6.50, 6.76),
    ("脉冲激励组", 6.30, 6.40, 6.78, 6.94, 7.01),
    ("连续激励组", 4.46, 4.72, 5.31, 6.11, 6.35),
    ("高载组", 6.54, 6.57, 6.62, 8.66, 8.98),
    ("周期调节组", 4.23, 4.96, 5.57, 6.03, 6.20),
    ("间歇调节组", 5.33, 5.37, 5.74, 6.52, 6.77),
    ("多级反馈调节组", 4.15, 4.21, 4.62, 4.99, 5.16),
    ("正向反馈组", 6.23, 6.44, 6.75, 6.97, 7.07),
    ("反向反馈组", 4.85, 4.89, 5.54, 6.16, 6.39),
    ("恒定输入组", 4.77, 4.81, 4.99, 5.34, 5.49),
    ("阶跃输入组", 6.37, 6.44, 6.66, 6.79, 6.91),
    ("缓变输入组", 5.26, 5.32, 5.46, 6.14, 6.24),
    ("多频交替输入组", 5.50, 5.64, 5.91, 6.09, 6.20),
    ("定频输出组", 5.13, 5.38, 5.76, 6.91, 7.01),
    ("变频输出组", 4.62, 4.78, 5.01, 5.75, 5.78),
    ("低增益组", 4.96, 5.03, 5.54, 5.75, 5.87),
    ("高增益组", 5.35, 5.48, 6.15, 6.23, 6.26),
    ("动态补偿组", 3.06, 4.64, 4.92, 5.45, 5.68),
    ("静态补偿组", 5.39, 5.47, 5.57, 6.01, 6.23),
    ("自适应补偿组", 4.65, 4.86, 5.05, 6.64, 6.93)
]
COMPARISONS = [(3, 9.28, "0.004"), (5, 9.89, "0.004"),
               (9, 10.50, "0.004"), (12, 11.10, "0.007")]


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.25, 0.82])
    return "#000000", "#ff302a"


def draw():
    neutral, highlight = _resolve_colors()
    fig = plt.figure(figsize=(1276/160, 706/160))
    ax = fig.add_axes([136.3/1276, 215/706, 1086/1276, 351/706])
    ax.set(xlim=(-0.665, 21.70), ylim=(3, 10))
    ax.spines[["right", "top"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set(color="#241f22", linewidth=.57)
    ax.set_xticks(np.arange(len(GROUPS)), [""] * len(GROUPS))
    # 按字形轮廓绘制斜排组名，保留组间空隙与矢量输出。
    font = FontProperties(family="sans-serif".split())
    for i, (label, *_) in enumerate(GROUPS):
        size = 24 if i not in (8, 14) else 27
        glyphs = TextPath((0, 0), label, size=size, prop=font)
        bounds = glyphs.get_extents()
        placement = (Affine2D().translate(-bounds.x1, -bounds.y0 - bounds.height/2)
                     .rotate_deg(43).translate(173 + i * 48.55, 706 - 517)
                     .scale(1/1276, 1/706))
        fig.add_artist(PathPatch(glyphs, transform=placement + fig.transFigure,
                                 facecolor="black", edgecolor="none"))
    ax.set_yticks(np.arange(3, 11))
    ax.tick_params(length=4.2, width=.56, color="#241f22", pad=4.9, labelsize=10.3)
    ax.set_ylabel("系统 Δ 的单位质量信号计数（对数刻度）", fontsize=10.0, labelpad=6)
    fig.text(52/1276, 1-60/706, "e", va="center", family="DejaVu Sans",
             weight="bold", fontsize=14.5, color="#242024")
    selected = {i for i, _, _ in COMPARISONS}
    for i, (_, low, q1, med, q3, high) in enumerate(GROUPS):
        color = highlight if i in selected else neutral
        stroke = dict(color=color, linewidth=1.0)
        ax.bxp([dict(whislo=low, q1=q1, med=med, q3=q3, whishi=high)],
               positions=[i], widths=.61, capwidths=.33, showfliers=False,
               manage_ticks=False, patch_artist=True,
               boxprops=dict(edgecolor=color, facecolor=color if i == 0 else "white", linewidth=1),
               capprops=stroke, whiskerprops=stroke, medianprops=stroke)
    for i, level, p in COMPARISONS:
        ax.plot([0, 0, i, i], [level-.46 if i != 3 else 6.59, level, level, GROUPS[i][-1]+.15],
                color="black", linewidth=.83, clip_on=False, solid_joinstyle="miter")
        ax.text(i*.5 + .70, level+.045, f"$P$ = {p}", va="bottom", ha="center",
                fontsize=10.3, fontfamily="Arial", math_fontfamily="dejavusans")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.getenv("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(.013, .014, " ", fontsize=1)
    fig.text(.987, .983, " ", fontsize=1)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.1, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
