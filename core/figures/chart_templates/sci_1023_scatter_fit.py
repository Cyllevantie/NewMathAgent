# -*- coding: utf-8 -*-
"""带编号与零参考线的双指标散点图，坐标为图示估读值。"""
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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 横坐标、残差、标号相对点心的横纵偏移（向上为正）
DATA = np.array([
    [-3.90, -.069, 26, 16], [-3.50, -.225, -17, 22],
    [-3.50, -.247, 28, -11], [-3.50, -.458, 34, 16],
    [-3.20, -.207, 22, 16], [-1.60, -.268, 22, 23],
    [-.90, -.347, 24, 22], [-.80, .008, 4, 21],
    [-.70, .181, 19, -22], [-.40, -.112, -4, 20],
    [1.80, .001, -15, 26], [1.90, -.167, -17, 28],
    [2.80, -.017, 2, -29], [3.80, .112, -28, 16],
    [4.20, .093, 4, 27], [4.50, .010, -24, 20],
])


def point_colors(y):
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        ends = [palette[0], palette[1 % len(palette)]]
    else:
        ends = ["#ffa500", "#1111ee"]
    cmap = (plt.get_cmap(name) if name else
            matplotlib.colors.LinearSegmentedColormap.from_list(
                "residual", [ends[0], "white", ends[1]], N=1025))
    return cmap(np.clip(.5 + y / .365, 0, 1))


def main():
    width, height = 717, 642
    scale = .5
    fig = plt.figure(figsize=(width / 144, height / 144))
    ax = fig.add_axes([146 / width, 127 / height, 526.5 / width, 421.5 / height])
    ax.set(xlim=(-4.296, 4.917), ylim=(-.492, .213))
    ax.set_xticks([-4, -2, 0, 2, 4])
    ax.set_yticks(np.arange(-4, 3) / 10, [f"{k / 10:g}" for k in range(-4, 3)])
    ax.tick_params(direction="out", width=.7, length=5.4, pad=4.5, labelsize=11.5)
    for spine in ax.spines.values():
        spine.set_linewidth(.65)
    x, y = DATA[:, :2].T
    ax.scatter(x, y, s=48, c=point_colors(y), edgecolors="black", linewidths=.68)
    ref = dict(color="#858585", linewidth=1.15, linestyle=(0, (6.4, 1.8)), zorder=2)
    ax.axhline(0, **ref)
    ax.axvline(0, **ref)
    for i, (xx, yy, dx, dy) in enumerate(DATA, 1):
        ax.annotate(f"{i:02d}", (xx, yy), xytext=(dx * scale, dy * scale),
                    textcoords="offset points", ha="center", va="center", fontsize=11.5)
    ax.text(2.16, -.41, "ρ = 0.67", fontsize=13.5, va="center")
    ax.set_title("指标 308（偏向切换）", fontsize=13, pad=10)
    ax.set_xlabel("各编号样本的属性评分", fontsize=13, labelpad=4)
    ax.set_ylabel("指标 01 相对指标 02 的残差", fontsize=13, labelpad=5)
    fig.text(.065, .913, "j", fontsize=20, weight="bold", va="center", ha="center")
    fig.text(0, 0, " ", fontsize=1, va="bottom")
    fig.text(1, 1, " ", fontsize=1, va="top", ha="right")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

