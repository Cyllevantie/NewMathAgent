# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def _resolve_colors():
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        point, title = pal[0], pal[2 % len(pal)]
        fill = 0.8 + 0.2 * np.array(matplotlib.colors.to_rgb(title))
    else:
        point, title, fill = "#F3413F", "#C52525", "#FEEBD3"
    if cmap:
        cm = plt.get_cmap(cmap)
        fill = 0.76 + 0.24 * np.array(cm(0.63)[:3])
        if not (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")):
            point, title = cm(0.35), cm(0.10)
    return point, title, fill


# 从坐标轴估读的中心值、横向与纵向半误差，及标签的独立位置。
# 第一组纵向误差的上端超出显示范围。
OBSERVATIONS = [
    # x, y, dx, dy, 标签, 标签横坐标, 纵坐标, 字号
    (1.554, .945, .457, .316, "连接段一", 1.585, .978, 26),
    (1.856, .712, .605, .234, "改型组", 1.53, .730, 10.6),
    (1.754, .679, .403, .160, "基准组", 1.52, .645, 26),
    (3.002, .680, .763, .186, "乙型组", 3.04, .715, 26),
    (2.528, .606, .915, .230, "甲型组", 2.58, .630, 10.6),
    (1.697, .450, .520, .152, "标准组", 1.75, .460, 10.6),
    (1.501, .360, .498, .122, "无连接段", 1.11, .340, 10.6),
    (2.662, .344, .763, .101, "丙型组", 2.72, .320, 10.6),
]


def main():
    point, title, fill = _resolve_colors()
    fig = plt.figure(figsize=(9.54, 9.16), facecolor="white")
    fig.add_artist(Rectangle((0, 0), 1, 1, facecolor="none", edgecolor="none",
                             transform=fig.transFigure))
    ax = fig.add_axes([210.5/954, 169.5/916, 692/954, 619/916])
    ax.set(xlim=(0, 4), ylim=(0, 1), xticks=[1, 2, 3, 4], yticks=np.linspace(0, 1, 6))
    ax.yaxis.set_major_formatter("{x:.1f}")
    ax.spines[["top", "right"]].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_linewidth(7.8)
        ax.spines[spine].set_capstyle("butt")
    ax.tick_params(length=8.5, width=7.8, labelsize=35, pad=7.5)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontfamily("DejaVu Sans")
    ax.add_patch(Rectangle((.99, .058), 2.97, .948, facecolor=fill, edgecolor="none",
                           clip_on=False, zorder=0))
    for line in (ax.axvline, ax.axhline):
        line(1 if line == ax.axvline else .056, color="#262322", linewidth=1.4,
             linestyle=(0, (1, 1)), zorder=1)

    x, y, dx, dy = np.array([row[:4] for row in OBSERVATIONS]).T
    ax.errorbar(x, y, xerr=dx, yerr=dy, fmt="o", color=point, markersize=8.1,
                markeredgewidth=1.2, markeredgecolor="none", elinewidth=1.25,
                capsize=2.1, capthick=1.2)
    for _, _, _, _, label, tx, ty, size in OBSERVATIONS:
        ax.text(tx, ty, label, fontsize=size, ha="left", va="center")
    ax.text(3.35, .938, "功能有效\n区域", fontsize=25, color=title,
            ha="center", va="center", linespacing=1.05)
    fig.text(.063, .905, "H", weight="bold", fontsize=44, ha="center", va="center",
             fontfamily="DejaVu Sans")
    fig.text(.571, .925, "信号量", color="#231F20", fontsize=43, weight="bold",
             ha="center", va="center")
    fig.text(.603, .071, "相对激活程度", fontsize=39, ha="center", va="center")
    fig.text(.081, .487, "相对抑制程度", fontsize=39, rotation=90, ha="center", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
