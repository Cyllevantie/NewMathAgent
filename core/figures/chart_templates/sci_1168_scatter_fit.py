# -*- coding: utf-8 -*-
"""双向响应散点及拟合分界。点云、区间和边界均为读图估计。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from scipy.interpolate import PchipInterpolator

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


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.07, .72, .98])
    return ["#890089", "#008600", "#f7f6d8"]


# 用参考版面位置标定两条坐标轴，后续绘图均使用指标的数值单位。
def X(u):
    return (np.asarray(u) - 183) / 266


def Y(v):
    return (418 - np.asarray(v)) / 149.25


boundary = PchipInterpolator(X([160, 206, 252, 281, 304, 340, 380, 419, 473, 511, 562]),
                            Y([399, 371, 344, 327, 313, 299, 287, 278, 270, 270, 271]))


def cloud():
    rng = np.random.default_rng(8700)
    # 低值密集簇、稀疏过渡带、主簇和右侧衰减区。
    u = np.concatenate([rng.uniform(164, 204, 860),
                        rng.uniform(204, 314, 660),
                        rng.uniform(314, 520, 2660),
                        rng.normal(517, 13, 170)])
    u = u[(u >= 163) & (u <= 556)]
    x = X(u)
    centers = np.interp(u, [160, 210, 290, 350, 420, 500, 550], [379, 340, 308, 286, 272, 268, 267])
    spread = np.interp(u, [160, 202, 260, 340, 410, 490, 550], [48, 50, 49, 42, 39, 38, 33])
    v = rng.normal(centers, spread)
    below = v > centers
    v[below] += np.maximum(0, (v[below] - centers[below]) * np.interp(
        u[below], [165, 225, 350, 460, 550], [.03, .14, .60, .88, .63]))
    # 少量下缘分散样本及孤立极值。
    tail = rng.uniform(178, 521, 210)
    x = np.r_[x, X(tail), X([156, 165, 180, 191, 228, 285, 353, 366, 422, 437, 407, 564])]
    v = np.r_[v, rng.normal(428 - .053 * (tail - 178), 25),
              [379, 526, 497, 568, 551, 522, 521, 494, 517, 128, 145, 332]]
    y = Y(v)
    residual = y - boundary(x)
    keep = (v >= 125) & (residual < 1.19) & ((v < 490) | (x < .05))
    keep[-12:] = True
    order = np.argsort(-np.abs(residual[keep]))
    return x[keep][order], y[keep][order], residual[keep][order]


def draw():
    low, high, marker = _resolve_colors()
    fig = plt.figure(figsize=(6.30, 6.92), dpi=100)
    ax = fig.add_axes([129.7/630, (692-567.2)/692, 453/630, 447.6/692])
    ax.set(xlim=X([129.7, 582.7]), ylim=Y([567.2, 119.6]))
    ax.set_xticks([0, 1])
    ax.set_yticks([-1, 0, 1, 2], ["−1", "0", "1", "2"])
    ax.tick_params(length=8.2, width=1, labelsize=16, pad=7)
    for spine in ax.spines.values():
        spine.set_linewidth(1)
    ax.set_xlabel("表层信号强度", fontsize=18.5, labelpad=9)
    ax.set_ylabel("指标80 响应水平", fontsize=18.5, labelpad=12)
    ax.set_title("组124$^{3×43}$（增强）", fontsize=18, pad=10)
    fig.text(55/630, 1-49/692, "e", fontsize=26, fontweight="black",
             fontname="DejaVu Sans", ha="center", va="center")
    x, y, delta = cloud()
    colors = np.where((delta > 0)[:, None], to_rgb(high), to_rgb(low))
    weight = np.clip(abs(delta) / np.where(delta > 0, 1.48, 1.59), .025, 1)
    ax.scatter(x, y, s=39, c=1-(1-colors)*weight[:, None], linewidths=0)
    for val in [0, 1]:
        style = dict(lw=2.8, ls=(0, (3.7, 1.5)), color=".50", alpha=.6, zorder=2)
        ax.axvline(val, **style)
        ax.axhline(val, **style)
    grid = np.linspace(X(160), X(562), 350)
    ax.plot(grid, boundary(grid), lw=2.55, color="black", solid_capstyle="butt")

    # 中心位置、横纵半区间、标注位置，依原图逐点估读。
    samples = [
        (190,232,8,8,195,207), (210,254,8,8,220,231),
        (176,268,7,9,154,266), (190,273,6,7,199,291),
        (192,263,7,8,163,241), (238,270,8,6,245,249),
        (280,267,7,19,288,239), (296,273,9,7,290,306),
        (320,259,28,32,336,278), (307,285,6,8,261,287),
        (174,290,8,22,151,317), (192,335,8,20,164,361),
        (245,330,39,18,220,320), (404,257,12,8,411,235),
        (412,279,22,8,395,316), (345,344,12,8,347,380),
        (467,326,10,7,455,361), (182,410,7,7,207,410),
        (180,466,7,19,222,464)]
    for k, (u,v,dx,dy,tx,ty) in enumerate(samples, 1):
        ax.errorbar(X(u), Y(v), xerr=dx/266, yerr=dy/149.25, fmt="o",
                    ms=10.4, mec="black", mew=1.9, mfc=marker, ecolor="black",
                    elinewidth=2.35, capsize=0, zorder=4)
        ax.text(X(tx), Y(ty), f"{k:02}", fontsize=13.3, ha="center", va="center",
                color="black", zorder=6)
    fig.text(.001, .001, " ", fontsize=1)
    fig.text(.999, .999, " ", fontsize=1, ha="right", va="top")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0,
                facecolor="#FFFFFF")
    plt.close(fig)


