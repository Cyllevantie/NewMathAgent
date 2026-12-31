# -*- coding: utf-8 -*-
"""四种工况的分箱计数及高斯拟合，数值按参考图近似还原。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#ff0000", "#ea6100", "#1000ff", "#8100ff", "#595959", "#ff0000"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(len(colors))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12, .9, len(colors)))
    return colors


# 比例、纵轴范围、拟合中心、峰高、标准差、首个箱中心、各箱计数
PANELS = [
    (39, 30, 32.0, 26.7, 3.65, 13, [1, 1, 1, 3, 3, 15, 27, 21, 14, 1, 0, 0, 1, 1]),
    (50, 25, 35.1, 21.1, 3.18, 12, [1, 2, 2, 1, 1, 4, 5, 18, 20, 11, 2]),
    (61, 40, 43.8, 27.9, 3.78, 15, [1, 0, 1, 0, 0, 2, 5, 3, 15, 22, 29, 15, 3]),
    (83, 25, 54.6, 21.9, 3.28, 32, [1, 0, 1, 4, 5, 15, 21, 5]),
]


def main():
    colors = _resolve_colors()
    width, height = 805, 715
    fig = plt.figure(figsize=(width / 100, height / 100), dpi=100)
    digits = "Arial" if any(f.name == "Arial" for f in matplotlib.font_manager.fontManager.ttflist) else "DejaVu Sans"
    fig.text(54 / width, 1 - 58 / height, "C", fontsize=31, weight="bold",
             fontfamily=digits, ha="center", va="center")
    fig.text(210 / width, 1 - 61 / height, "占比", fontsize=27, ha="center", va="center")
    fig.text(66 / width, .5, "系统解耦事件计数", rotation=90, fontsize=30,
             ha="center", va="center")

    for i, (pct, top, mu, amp, sigma, first, counts) in enumerate(PANELS):
        left, bottom = (169, 526)[i % 2], (319, 619.5)[i // 2]
        ax = fig.add_axes([left / width, 1 - bottom / height, 236 / width, 200 / height])
        ax.set(xlim=(5, 80), ylim=(0, top))
        centers = first + (4 if i == 3 else 3) * np.arange(len(counts))
        ax.bar(centers, counts, width=1.45, color=colors[4], edgecolor="#292929", linewidth=.4)
        x = np.arange(10, 79, .1)
        ax.plot(x, amp * np.exp(-.5 * ((x - mu) / sigma) ** 2), color=colors[5],
                lw=2.05, zorder=4, clip_on=False)
        ax.spines[["right", "top"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_linewidth(2.2)
        ax.set_xticks([10, 30, 50, 70])
        ax.set_xticks([15, 20, 25, 35, 40, 45, 55, 60, 65, 75, 80], minor=True)
        ax.set_yticks(np.arange(0, top + 1, 5 if top == 25 else 10))
        ax.tick_params(which="major", length=6, width=2.15, labelsize=29, pad=5)
        ax.tick_params(axis="x", which="major", pad=8)
        ax.tick_params(axis="x", which="minor", length=3.6, width=2)
        for tick in ax.get_xticklabels() + ax.get_yticklabels():
            tick.set_fontfamily(digits)
        ax.text(.035, 1.03, f"{pct}%", transform=ax.transAxes, color=colors[i],
                va="center", fontsize=31, fontfamily=digits)
        ax.text(.51, .955 if i == 3 else .92, f"{mu:.1f}", transform=ax.transAxes,
                va="center", fontsize=29, fontfamily=digits)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(0, 0, " ", fontsize=1, va="bottom")
    fig.text(1, 1, " ", fontsize=1, va="top", ha="right")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

