# -*- coding: utf-8 -*-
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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#ff9899", "#f07a23", "#b07999", "#163174", "#62205e", "#7c8abb",
            "#99610a", "#e1bb50", "#251714", "#6f948c", "#af4545", "#772b35",
            "#90ee90", "#254422", "#5e9432"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05, .95, len(base)))
    return base


# 按图例从上至下排列。各行是四个等级的分项估读值，单位为千分之一。
shares = np.array([
    [83, 70, 75, 70], [138, 118, 104, 77], [106, 129, 96, 65],
    [31, 29, 38, 35], [50, 66, 52, 17], [33, 42, 48, 36],
    [70, 91, 153, 213], [41, 46, 55, 24],
    [179, 102, 90, 145], [101, 93, 78, 88], [56, 64, 33, 17],
    [10, 12, 61, 99], [17, 34, 39, 62], [52, 60, 47, 29], [36, 47, 34, 26]
]) / 1000
labels = ["初始状态", "活跃状态", "未分类状态", "过渡状态", "能量转换", "扩展与转换",
          "常规模式", "非常规模式", "传导单元", "辅助单元", "边界调节", "通道扩展",
          "信号清除", "扰动响应", "基础响应"]
stars = {(1, 0): 3, (4, 0): 2, (2, 1): 2, (4, 1): 1, (6, 3): 3,
         (10, 0): 2, (10, 1): 2, (13, 1): 2, (14, 1): 2, (11, 3): 3, (12, 3): 3}


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(619/100, 787/100))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 619), ylim=(787, 0))
    ax.axis("off")

    def label(x, y, s, size, **kw):
        ax.text(x, y, s, fontsize=size*.72, va="center", ha=kw.pop("ha", "center"), **kw)

    def line(x, y, u, v, width, color="black"):
        ax.plot([x, u], [y, v], color=color, lw=.72*width, solid_capstyle="butt", zorder=2)

    centers = np.arange(4)*54.1 + 126.3
    gray = "#4d4d4d"
    ax.add_patch(Rectangle((94, 41), 227, 74.5, fc="#e6e6e6"))
    label(207.5, 60, "类别", 30)
    label(207.5, 94, "分级", 30)
    for group in (range(7, -1, -1), range(8, 15)):
        baseline = np.full(4, 410.)
        for i in group:
            delta = shares[i] * (-470 if i < 8 else 470)
            ax.bar(centers, delta, width=48.7, bottom=baseline, color=colors[i], lw=0)
            for j, x in enumerate(centers):
                if (i, j) in stars:
                    label(x, baseline[j]+delta[j]/2+6, "*"*stars[i, j], 27,
                          family="DejaVu Sans", weight="bold")
            baseline += delta
    for val in [.6, .3, 0., -.3]:
        y = 410 - val*470
        line(87.7, y, 94, y, 6.5, "#333333")
        label(79, y+1, f"{abs(val):.1f}", 29, ha="right", color=gray, family="Arial")
    for x, s in zip(centers, ("低级", "中级", "高级", "特级")):
        line(x, 672, x, 678, 6.5, "#333333")
        label(x+4, 692, s, 25, rotation=45, rotation_mode="anchor", ha="right", color=gray)
    ax.add_patch(Rectangle((94, 41.3), 226.8, 631, fc="none", ec="black", lw=1.85, zorder=2))
    line(94, 410, 321, 410, 5)
    label(368, 92, "综合模式", 31, ha="left", weight="bold")
    for i, s in enumerate(labels):
        y = 135 + 34.8*i if i < 8 else 453.6 + 34.8*(i-8)
        ax.add_patch(Rectangle((369.5, y-16), 32, 32, fc=colors[i]))
        label(407.5, y, s, 26, ha="left")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

