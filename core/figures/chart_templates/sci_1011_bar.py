# -*- coding: utf-8 -*-
"""跨任务迁移对比。均值、误差半宽与随机基线均据原图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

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
    base = ["#344793", "#8FCFEE", "#2BA371"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.15, .52, .83])
    return base


def main():
    w, h = 372, 371
    fig = plt.figure(figsize=(w/72, h/72), facecolor="white")
    fig.add_artist(Rectangle((0, 0), 1, 1, transform=fig.transFigure, facecolor="white", edgecolor="none", zorder=-10))
    colors = _resolve_colors()
    ink = "#222222"
    means = [[20, 16, 87], [1.5, 19.6, 44.5], [9, 36, 45.5]]
    errors = [[7.1, 6.2, 11.7], [1.2, 4.6, 8.7], [6.1, 9.7, 10.0]]
    baselines = [[95.5, 94, 127], [92, 92, 95.5], [94, 95.5, 94]]
    fig.text(40/w, 1-49/h, "E", fontsize=13, weight="bold", va="center")
    fig.text(197/w, 1-45/h, "离线跨任务迁移测试（词表含 50 个词）", fontsize=9,
             ha="center", va="center", color=ink)
    x = np.arange(3)
    for i, (left, title) in enumerate(zip([86, 167.5, 249.5], ["T12", "T15", "T16"])):
        ax = fig.add_axes([left/w, 1-230/h, 68.5/w, 153/h])
        ax.bar(x, means[i], width=.8, color=colors, yerr=errors[i],
               error_kw=dict(ecolor="#353535", elinewidth=1, capsize=3.5, capthick=1))
        ax.hlines(baselines[i], x-.5, x+.5, color="#444444", lw=1, ls=(0, (2.5, 1.7)))
        ax.set_xlim(-.65, 2.65)
        ax.set_ylim(0, 140)
        ax.set_yticks(np.arange(0, 141, 20))
        ax.set_xticks(x, ["甲→甲", "乙→乙", "甲→乙"], rotation=45,
                      ha="right", rotation_mode="anchor")
        ax.tick_params(length=5.6, width=1.4, colors=ink, pad=5, labelsize=7.45)
        ax.tick_params(axis="y", labelleft=(i == 0), labelsize=9)
        if i == 0:
            ax.set_ylabel("词错误率（%）", fontsize=8.6, color=ink, labelpad=4)
        ax.set_title(title, fontsize=9.2, color=ink, pad=7.5)
        ax.spines[["top", "right"]].set_visible(False)
        for side in ("bottom", "left"):
            ax.spines[side].set_linewidth(1.4)
            ax.spines[side].set_color(ink)
    labels = ["使用外显表达任务（甲）的数据训练，在外显表达任务上测试",
              "使用内部表达任务（乙）的数据训练，在内部表达任务上测试",
              "使用外显表达任务（甲）的数据训练，在内部表达任务上测试", "随机基线"]
    for i, label in enumerate(labels):
        y = 1-(288.5+12.9*i)/h
        if i < 3:
            fig.add_artist(Rectangle((55/w, y-3/h), 18/w, 6/h, transform=fig.transFigure,
                                     facecolor=colors[i], edgecolor="none"))
        else:
            fig.add_artist(Line2D([55/w, 73/w], [y, y], color="#444444", lw=1,
                                  ls=(0, (2.5, 1.7)), transform=fig.transFigure))
        fig.text(78/w, y, label, fontsize=8.9, va="center", color=ink)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

