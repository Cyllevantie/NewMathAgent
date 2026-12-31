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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#CCFFCC", "#C8DEF9", "#FFFFE1", "#D4D4D4"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 4))
    return colors


def main():
    colors = _resolve_colors()
    # 以原图刻度估读，各行保留原始总长，不作归一化。
    shares = np.array([
        [.45, 7.8, 52.2, 39.05],
        [.45, 7.5, 39.2, 52.35],
        [3.1, 12.55, 53.9, 29.95],
        [3.65, 12.65, 52.35, 29.5],
    ])
    errors = np.array([
        [0, 1.2, 4.3, 4.8],
        [0, 2.1, 2.25, .75],
        [3.1, 3.9, 4.5, 4.7],
        [1.95, .8, 4.55, 1.3],
    ])
    fig = plt.figure(figsize=(6.52, 5.85), dpi=240)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 652), ylim=(585, 0))
    ax.set_axis_off()

    def line(x1, y1, x2, y2):
        ax.plot([x1, x2], [y1, y2], color="black", lw=.92, solid_capstyle="butt")

    def label(x, y, text, size=14, align="center", **kwargs):
        ax.text(x, y, text, fontsize=size, ha=align, va="center", **kwargs)

    label(50, 54, "i", 28, fontfamily="DejaVu Sans", weight="bold")
    for x, y, i, name in [(165, 98.6, 1, "低等级状态"), (165, 132.3, 0, "近常规状态"),
                          (376.6, 100.4, 3, "异常状态"), (376.6, 134, 2, "高等级状态")]:
        ax.add_patch(Rectangle((x, y), 22.8, 21.5, fc=colors[i], ec="black", lw=.92))
        label(x + 34, y + 11, name, 13.3, "left")

    origin, scale = 193.6, 4.028
    rows = [211, 282, 353.4, 424.2]
    names = ["工况甲", "工况甲 +\n附加信号", "对照组", "对照组 +\n附加信号"]
    for y, name, parts, errs in zip(rows, names, shares, errors):
        label(168.5, y - 2, name, 15.2, "right", linespacing=1.05)
        line(182.3, y, origin, y)
        left = origin
        for color, part, err in zip(colors, parts, errs):
            right = left + part * scale
            ax.barh(y, right - left, left=left, height=44.4, color=color, edgecolor="black", lw=.92)
            if err:
                cap = right - err * scale
                line(cap, y - 11.6, cap, y + 11.6)
                line(cap, y, right, y)
            left = right

    for x, y, comparison in [(365.4, 211.4, "= 0.010"), (559.1, 211.4, "= 0.007"),
                             (422.7, 357.5, "= 0.990"), (559.1, 357.5, "> 0.999")]:
        line(x, y, x, y + 65.5)
        label(x - (16 if x == 365.4 else 9), y + (36 if y < 300 else 31),
              "$P$ " + comparison, 13.7, "right")

    line(origin, 170.3, origin, 471)
    line(origin, 471, origin + 100 * scale, 471)
    for tick in [0, 50, 100]:
        x = origin + scale * tick
        line(x, 471, x, 481.2)
        label(x, 498, str(tick))
    label(395, 532, "各状态单元占比（%）", 15.6)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

