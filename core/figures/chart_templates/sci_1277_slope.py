# -*- coding: utf-8 -*-
"""两组配对范围。数值及相互遮挡的配对关系均按图估读。"""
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


def resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(2)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.23, 0.8])
    return ["#345384", "#BF4045"]


def main():
    pairs = np.array([
        [6.77, 15.0], [6.45, 12.48], [6.17, 9.55],
        [5.66, 15.5], [5.09, 8.51], [4.93, 18.0],
        [4.75, 11.65], [2.89, 5.90]
    ])
    fig = plt.figure(figsize=(371/120, 423/120), dpi=240)
    ax = fig.add_axes([151/371, 77/423, 178/371, 270/423])
    ax.set(xlim=(-37/109, 141/109), ylim=(0, 20.15))
    ax.set_xticks([4/109, 105/109], ["自身", "共识"])
    ax.set_yticks(np.arange(0, 21, 5))
    ax.spines[["top", "right"]].set_visible(False)
    for edge in ("left", "bottom"):
        ax.spines[edge].set_linewidth(1.35)
    ax.tick_params(axis="y", width=1.35, length=5.8, pad=3.7, labelsize=14.3)
    ax.tick_params(axis="x", length=0, pad=8, labelsize=13.3)
    for label in ax.get_yticklabels():
        label.set_fontfamily("Arial")
    ax.set_ylabel("最大变化范围（厘米）", fontsize=13.5)
    ax.yaxis.set_label_coords(-71/178, 0.51)
    fig.text(40/371, 359/423, "f", fontsize=20, fontfamily="DejaVu Sans", weight="bold")
    ax.plot([0, 1], pairs.T, color="#CCCCCC", lw=3.95, solid_capstyle="round")
    for col, color in enumerate(resolve_colors()):
        values = pairs[:, col]
        if col == 1:
            values = np.sort(values)
        ax.scatter(np.full(len(values), col), values, s=61, color=color,
                   edgecolors="white", linewidths=0.63, zorder=3)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(12/371, 12/423, " ", fontsize=1, va="bottom")
    fig.text(359/371, 411/423, " ", fontsize=1, va="top", ha="right")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.10)
    plt.close(fig)


if __name__ == "__main__":
    main()

