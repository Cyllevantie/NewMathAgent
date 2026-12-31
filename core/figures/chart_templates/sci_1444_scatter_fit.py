# -*- coding: utf-8 -*-
"""双联对数散点图。点值与误差线端点分别由原图对数轴估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import NullLocator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return palette[0], palette[1 % len(palette)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.15), cmap(.8)
    return "black", "#FC9017"


# 每组依次为相对横向偏移、点值、下限/均值/上限。
panels = [
    ("样本 125", "0.0295", 0, [
        ([0, 0, 0, -15, -5, 5, 15, -5],
         [181, 88, 42, 19.5, 20.5, 16.8, 20.2, 13.4], (30, 50, 71)),
        ([0, 15, -15, 0, 0], [37.2, 12.1, 9.9, 6.3, 2.67], (7.5, 13.7, 20))]),
    ("样本 146", "0.0205", -1, [
        ([15, -15, 0, 0, 0, 15, 0, 0],
         [62, 45, 46.5, 44.5, 13.8, 9.9, 8, 4], (18, 27, 36)),
        ([15, -15, 0, 0, 0, -15, 15, 0],
         [15.1, 12.1, 4.95, 3.1, .89, .45, .44, .24], (2.6, 4.6, 6.55))])
]


def draw():
    fig = plt.figure(figsize=(620/100, 454/100))
    ink, accent = colors()
    for i, (title, probability, low, groups) in enumerate(panels):
        left = 151.3 + i*281.3
        ax = fig.add_axes([left/620, 125.5/454, 144/620, 194/454])
        ax.set_yscale("log")
        ax.set_xlim(0, 144)
        ax.set_ylim(10.**low, 10.**(low+3))
        powers = np.arange(low, low+4)
        ax.set_yticks(10.**powers, [f"$10^{{{n}}}$" for n in powers])
        ax.yaxis.set_minor_locator(NullLocator())
        centers = [40.8, 102.5]
        ax.set_xticks(centers, ["对照组", "处理组"])
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_linewidth(.92)
        ax.tick_params(length=7.2, width=.92, pad=6.5, labelsize=14)
        ax.tick_params(axis="y", labelsize=16)
        ax.text(-.59, .5, "归一化平均辐射亮度\n" + r"(p s$^{-1}$ cm$^{-2}$ sr$^{-1}$)",
                rotation=90, fontsize=14, ha="center", va="center", linespacing=1.1, transform=ax.transAxes)
        ax.text(.456, 1.245, title, fontsize=14.5, ha="center", va="center", transform=ax.transAxes)
        ax.text(.495, 1.08, "$P$ = "+probability, fontsize=14.5, fontname="Arial",
                ha="center", va="center", transform=ax.transAxes)
        ax.plot([.28, .715], [.987, .987], transform=ax.transAxes, color="black", lw=1.65)
        for j, (offsets, values, bounds) in enumerate(groups):
            x = centers[j]
            c = (ink, accent)[j]
            bottom, mean, top = bounds
            ax.scatter(x+np.asarray(offsets), values, s=58, linewidths=1.3,
                       facecolors=c if j else "white", edgecolors=c)
            ax.vlines(x, bottom, top, color=c, lw=1.55, zorder=3)
            ax.hlines([bottom, mean, top], x-np.array([11, 20.6, 11]),
                      x+np.array([11, 20.6, 11]), color=c, lw=1.65, zorder=3)
    fig.text(39/620, 1-53/454, "b", fontsize=22, weight="bold", va="center")
    fig.add_artist(plt.Line2D([155/620, 579/620], [71/454]*2, lw=1.65, color="black"))
    fig.text(363/620, 48/454, "常规系统类型", fontsize=14.5, ha="center", va="center")
    fig.patch.set_in_layout(True)
    fig.text(0, 0, " ", fontsize=.1, va="bottom")
    fig.text(1, 1, " ", fontsize=.1, va="top", ha="right")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
