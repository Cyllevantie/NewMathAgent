# -*- coding: utf-8 -*-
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[1 % len(pal)], pal[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.4), cmap(.8)
    return "#F67D8E", "#FF0000"


def draw():
    # 依据原图坐标估读，圆点大小独立于变化倍数。
    values = np.array([.155, .28, .265, .515, .7, .92, .7])
    diameters = np.array([6, 9, 12, 21, 22, 24, 30])
    names = ["基础指标 01", "稳态指标 02", "综合响应指标 03", "局部响应指标 04",
             "指标 05", "累积响应指标 06", "波动指标 07"]
    main, highlight = colors()
    width, height, scale = 806, 777, .72
    fig = plt.figure(figsize=(width/100, height/100))
    ax = fig.add_axes([383/width, 159/height, 360/width, 577/height])
    y = np.arange(len(values))
    ax.set_xlim(-1.515, 1.515)
    ax.set_ylim(6.295, -.295)
    ax.hlines(y, 0, values, color=main, linewidth=9.4*scale)
    ax.scatter(values, y, s=(diameters*scale)**2, linewidths=0, color=main)
    ax.axvline(0, lw=2*scale, color="#B6B6B6")
    for spine in ax.spines.values():
        spine.set(color="#393939", linewidth=1.4*scale)
    ticks = np.arange(-1.5, 1.51, .5)
    ax.set_xticks(ticks, labels=[])
    ax.set_yticks(y, labels=[])
    ax.tick_params(length=7*scale, width=2*scale, color="#232323")
    for i, name in enumerate(names):
        ax.text(-.04, i+.025, name, transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=38*scale,
                color=highlight if i == 4 else "black")
    for x in ticks:
        ax.text(x-.04 if x < 0 else x+.008, -.062, f"{x:.1f}",
                ha="center", va="center", rotation=30, family="Arial",
                fontsize=33*scale, transform=ax.get_xaxis_transform())
    fig.text(38/width, 1-81/height, "ip", va="center", family="Arial", fontsize=46*scale)
    fig.text(569/width, 1-709/height, "Log2（变化倍数）",
             ha="center", va="center", fontsize=44*scale)
    # 保留参考画布的页边留白。
    fig.text(0, 0, " ", fontsize=1, ha="left", va="bottom")
    fig.text(1, 1, " ", fontsize=1, ha="right", va="top")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

