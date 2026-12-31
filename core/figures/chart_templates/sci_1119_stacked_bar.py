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


def resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(0.75), cmap(0.25)
    return "#C5C6C7", "#78797B"


def main():
    # 根据图示样本量及柱高估算单项和联合检测通过数。
    counts = np.array([43, 38, 61, 22, 17, 12, 17, 80, 54, 44, 55, 49, 80])
    passed = np.array([39, 28, 55, 17, 15, 10, 12, 66, 27, 32, 37, 34, 57])
    joint = np.array([30, 23, 45, 8, 11, 5, 12, 49, 19, 30, 29, 29, 26])
    light, dark = resolve_colors()
    ink = "#231F20"
    fig = plt.figure(figsize=(7.59, 7.26))
    page = fig.add_axes([0, 0, 1, 1])
    page.set(xlim=(0, 759), ylim=(726, 0))
    page.set_axis_off()

    def label(x, y, s, size, **kwargs):
        page.text(x, y, s, fontsize=size * .72, color=ink,
                  va="center", ha=kwargs.pop("ha", "center"), **kwargs)

    label(51, 55, "b", 39, weight="black", family="DejaVu Sans")
    for x, color, name in [(106.7, light, "单项检测通过"), (382.5, dark, "联合检测通过")]:
        page.add_patch(Rectangle((x, 93), 22.6, 23, facecolor=color, edgecolor=ink, lw=.95))
        label(x + 36, 103.5, name, 26, ha="left")
    label(398, 166, "筛选样本数", 26)
    label(51, 408, "处理效率（%）", 26, rotation=90)

    ax = fig.add_axes([149.9/759, 153.4/726, 497/759, 329/726])
    x = np.arange(len(counts))
    ax.set(xlim=(-.67, 12.67), ylim=(0, 100))
    ax.spines[["right", "top"]].set_visible(False)
    for side in ("bottom", "left"):
        ax.spines[side].set(color=ink, linewidth=.95)
    ax.set_xticks(x, labels=[f"工况{i+1:02}" for i in x], rotation=90)
    ax.set_yticks(np.arange(0, 101, 20))
    ax.tick_params(colors=ink, length=8.3, width=.95, pad=7.5, labelsize=16.7)
    ax.tick_params(axis="x", labelsize=16.9, pad=9)
    for i, n in enumerate(counts):
        label(178.5 + i*37.25, 212, str(n), 22.5, rotation=90)
    for rate in [75.9, 56.4]:
        ax.axhline(rate, color=ink, lw=1, linestyle=(0, (4.5, 3.1)), zorder=0)
        ax.text(12.82, rate, f"{rate:.1f}%", color=ink, va="center", fontsize=16.5)
    style = dict(width=.63, edgecolor=ink, linewidth=.95)
    ax.bar(x, joint/counts*100, color=dark, **style)
    ax.bar(x, (passed-joint)/counts*100, bottom=joint/counts*100, color=light, **style)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
