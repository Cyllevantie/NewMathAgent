"""三种工况下各类系统采用适当干预措施的比例。"""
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

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
                        "WenQuanYi Micro Hei", "DejaVu Sans"],
    "axes.unicode_minus": False, "svg.fonttype": "none", "mathtext.fontset": "stix",
    "savefig.pad_inches": 0.025,
})

# 行对应系统类别，列依次为三个风险等级。比例是按参考图柱高估算的百分数。
conditions = ["可用空间缩减", "跨区域流通", "外部系统侵入"]
risks = ["中度风险", "高度风险", "极高风险"]
counts = [[13, 1893, 901, 933, 66, 94, 393, 117],
          [0, 75, 100, 104, 9, 75, 104, 21],
          [2, 555, 198, 192, 2, 5, 26, 12]]
percentages = np.array([
    [[0, 0, 0], [5.4, 6.0, 10.0], [16.4, 10.4, 13.4], [17.4, 11.5, 8.1],
     [0, 5.5, 15.3], [0, 0, 0], [0.7, 0.4, 0.9], [5.4, 3.2, 10.0]],
    [[0, 0, 0], [67.9, 56.7, 41.2], [53.3, 76.5, 63.2], [90.7, 89.7, 95.4],
     [100, 100, 100], [100, 96.6, 100], [87.5, 79.2, 78.2], [0, 36.4, 50]],
    [[0, 0, 0], [1.6, 2.2, 1.9], [44.8, 39.1, 53.8], [20, 11.1, 32.3],
     [0, 50, 0], [0, 0, 0], [0, 0, 0], [100, 33.3, 100]],
])


def draw():
    colors = ["#ffb250", "#f94f2e", "#bd0026"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        colors = get_palette("auto")
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.25, .55, .85])

    fig = plt.figure(figsize=(1055 / 120, 1696 / 120), dpi=120)
    x = np.arange(8)
    for i, baseline in enumerate([379, 949, 1506]):
        ax = fig.add_axes([169 / 1055, 1 - baseline / 1696, 885 / 1055, 333 / 1696])
        for j, label in enumerate(risks):
            ax.bar(x + .3 * (j - 1), percentages[i, :, j], width=.301,
                   color=colors[j % len(colors)], label=label, linewidth=0)
        ax.set(xlim=(-.6, 7.6), ylim=(0, 107), yticks=np.arange(0, 101, 20))
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["bottom", "left"]].set_linewidth(1.35)
        ax.tick_params(width=1.35, length=7, pad=4, labelsize=17)
        labels = [f"{num}类系统\n$n$ = {n:,}" for num, n in zip("一二三四五六七八", counts[i])]
        ax.tick_params(axis="x", pad=10)
        ax.set_xticks(x, labels, rotation=45, ha="right", va="top",
                      rotation_mode="anchor", fontsize=14.4, linespacing=1.12)
        ax.set_ylabel("采取适当干预措施的系统\n占全部同类系统的比例（%）", fontsize=17, labelpad=6)
        ax.text(.009, 1.038, conditions[i], fontsize=17, transform=ax.transAxes, va="bottom")
        ax.text(-.184, 1.038, "abc"[i], fontsize=20, weight="bold",
                fontfamily="DejaVu Sans", transform=ax.transAxes, va="bottom")
        if i == 0:
            ax.legend(loc="upper left", bbox_to_anchor=(.642, 1.02), frameon=False,
                      borderaxespad=0, borderpad=0, handlelength=.8, handleheight=.8,
                      handletextpad=.45, labelspacing=.15, fontsize=17)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

