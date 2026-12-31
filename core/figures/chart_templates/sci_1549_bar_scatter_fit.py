# -*- coding: utf-8 -*-
"""分组相对占比与观测值。数值和显著性标记按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                   "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.4), cmap(.25), cmap(.8)
    return "#B9272D", "#A51B21", "#FF3025"


def main():
    labels = ["未处理样本组", "基准对照样本组", "方案一", "方案二", "方案三", "方案四", "方案五", "方案六", "方案七", "方案八", "方案九", "方案十"]
    heights = [0.83, 1, 1.64, 1.84, 1.84, 1.61, 1.58, 1.55, 1.51, 1.52, 1.57, 1.60]
    errors = [.18, .21, .29, .43, .40, .30, .29, .25, .21, .23, .25, .21]
    # 组内横向错开重叠的观测点；纵坐标以对照值为单位。
    samples = [
        ([0,0,0,-1,1,-1,1,0], [1.63,1.21,1.03,.74,.72,.62,.57,.29]),
        ([0,0,0,-1,1,-1,1,0], [1.81,1.63,1.40,.85,.82,.74,.71,.13]),
        ([-1,1,0,0,0,0,0,0], [2.69,3.02,1.91,1.66,1.36,1.25,.92,.62]),
        ([0,0,0,0,-1,1,0,0], [4.50,2.72,1.81,1.64,1.35,1.36,.89,.72]),
        ([0,0,0,0,0,0,1,-1], [4.24,2.37,2.28,1.85,1.44,1.23,.84,.79]),
        ([-1,1,0,-1,1,0,1,-1], [2.75,2.84,2.05,1.49,1.48,1.03,.82,.77]),
        ([0,0,0,-1,1,0,0,0], [2.66,2.43,2.10,1.59,1.58,1.07,.95,.68]),
        ([0,-1,1,0,0,0,-1,1], [2.74,2.02,2.01,1.77,1.39,1.26,.73,.74]),
        ([0,0,0,0,0,1,-1,0], [2.28,2.13,2.03,1.77,1.13,1.01,1.02,.86]),
        ([0,-1,1,0,0,0,0,0], [2.45,2.12,2.08,1.42,1.25,1.14,1,.83]),
        ([0,-1,1,0,1,-1,0,0], [2.45,2.19,2.14,2.03,1.20,1.18,.78,.67]),
        ([-1,1,0,0,0,-.55,.55,0], [2.21,2.14,2.10,1.90,1.48,1.09,1.05,.86]),
    ]
    stars = ["", "", "**", "**", "***", "**", "*", "***", "***", "***", "***", "***"]
    top = [0, 0, 3.30, 4.78, 4.49, 3.10, 2.94, 3.30, 2.35, 2.51, 2.87, 2.27]
    fill, edge, ref = _resolve_colors()
    fig = plt.figure(figsize=(518/120, 496/120))
    low = fig.add_axes([128/518, 169/496, 349/518, 209/496])
    high = fig.add_axes([128/518, 385/496, 349/518, 55/496], sharex=low)
    low.set_ylim(0, 2.47)
    high.set_ylim(2.65, 8)
    low.set_yticks([0, 1, 2])
    high.set_yticks([4, 6, 8])
    low.set_xlim(-.60, 11.73)
    high.spines["bottom"].set_visible(False)
    high.tick_params(axis="x", bottom=False, labelbottom=False)
    x = np.arange(len(labels))
    low.set_xticks(x, labels=[])
    # 以文字轮廓沿 45° 排列；相邻平行基线相距 20 像素，字高约 17 像素。
    for i, label in enumerate(labels):
        glyphs = TextPath((0, 0), label, size=10.5)
        bounds = glyphs.get_extents()
        position = 128 + (i + .60)*349/12.33
        transform = (Affine2D().translate(-bounds.x1, -bounds.y0 - bounds.height/2)
                     .rotate_deg(45).scale(1/72).translate(position/120, 154/120))
        fig.add_artist(PathPatch(glyphs, transform=transform + fig.dpi_scale_trans,
                                 lw=0, facecolor="black"))
    low.tick_params(axis="x", pad=1, length=5, width=1.25, labelsize=11)
    for ax, boundary in [(low, 1), (high, 0)]:
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_linewidth(1.3)
        ax.tick_params(axis="y", length=6, width=1.3, pad=1.5, labelsize=12)
        ax.plot([-.017, .017], [boundary]*2, transform=ax.transAxes,
                color="black", lw=1.4, clip_on=False, solid_capstyle="butt")
        for idx, (dx, ys) in enumerate(samples):
            ys = np.array(ys)
            selected = (ys <= 2.47) if ax is low else (ys > 2.47)
            ax.scatter(idx + np.array(dx)[selected]*.196, ys[selected],
                       color="black", s=23, lw=0, clip_on=False, zorder=4)
    low.bar(x, heights, width=.57, color=fill, edgecolor=edge, lw=1.35,
            yerr=errors, error_kw=dict(ecolor=edge, elinewidth=1.3, capsize=3.4, capthick=1.3))
    low.axhline(1.01, xmin=0, xmax=.995, color=ref, lw=1.35, ls=(0,(6,3)), zorder=5)
    for i in range(2, len(labels)):
        ax = high if top[i] > 2.47 else low
        ax.text(i, top[i], stars[i], ha="center", va="center", fontsize=12,
                family="Arial", clip_on=False)
    fig.text(40/518, 455/496, "j", fontsize=19, fontweight="bold", family="Arial", va="top")
    fig.text(63/518, 299/496, "指标阳性样本占比\n（以对照组归一化）",
             ha="center", va="center", rotation=90, fontsize=12, linespacing=.94)
    fig.text(274/518, 52/496, "排名前十的单项干预方案", ha="center", va="center", fontsize=12)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(.021, .024, " ", fontsize=1)
    fig.text(.979, .973, " ", fontsize=1)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()

