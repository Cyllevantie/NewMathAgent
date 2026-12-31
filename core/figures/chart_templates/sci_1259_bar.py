# -*- coding: utf-8 -*-
"""四类条件下的相对响应。柱高与上侧误差由图中刻度估读。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#F1DC60", "#F3AC33", "#DC5E33", "#C83324"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .9, 4))
    return base


def draw():
    colors = _resolve_colors()
    w, h = 839, 543
    pt = 72 / 120
    fig = plt.figure(figsize=(w/120, h/120))
    def label(x, y, text, size, **kw):
        fig.text(x/w, 1-y/h, text, fontsize=size*pt, va="center", **kw)

    label(421, 53, "iii. 系统中段各指标的相对响应（定量测定）", 35, ha="center", weight="bold")
    fig.add_artist(plt.Line2D([43/w, 799/w], [1-78.5/h]*2, lw=3.5*pt, color="black", solid_capstyle="butt"))
    for i, name in enumerate(["工况 02 → 系统甲", "工况 01 → 系统甲", "工况 03 → 系统甲", "工况 04 → 系统甲"]):
        x, y = 140 + 325*(i%2), 116 + 31*(i//2)
        fig.add_artist(Rectangle((x/w, 1-(y+7.5)/h), 15/w, 15/h, fc=colors[i], ec="none"))
        label(x+22, y, name, 28, ha="left")
    label(61, 296, "相对于最高值的响应", 33, rotation=90, ha="center")

    values = np.array([[1, .98, .61, .28], [.842, 1, .117, .029],
                       [1, .67, .095, .012], [.896, 1, .112, .013]])
    errors = np.array([[.042, .029, .007, .02], [.027, .044, .014, .002],
                       [.01, .031, .009, .002], [.142, .029, .003, .003]])
    marks = [["", "不显著", "**", "**"], ["", "*", "**", "**"],
             ["", "**", "**", "**"], ["", "不显著", "**", "**"]]
    y_marks = [[0, 205, 290, 366], [0, 201, 403, 423],
               [0, 277, 408, 427], [0, 201, 404, 427]]
    ax = fig.add_axes([164.5/w, (h-455.5)/h, 633.5/w, 252/h])
    ax.set(xlim=(0, 4), ylim=(0, 252/229))
    ax.spines[["top", "right"]].set_visible(False)
    for side in ["bottom", "left"]:
        ax.spines[side].set_linewidth(2.5*pt)
    ax.set_xticks(range(5), [""]*5)
    ax.set_yticks([0, .5, 1], ["0", "0.5", "1"])
    ax.tick_params(width=2.5*pt, length=9.5*pt, pad=15*pt, labelsize=34*pt)
    for t in ax.get_yticklabels():
        t.set_fontfamily("Arial")
    for k, num in enumerate([5, 7, 9, 10]):
        cx = 164.5 + (k+.5)*158.375
        label(cx, 487, f"指标 {num:02d}", 32, ha="center")
        for j, offset in enumerate([-.344, -.115, .114, .343]):
            x = k + .5 + offset
            v, err = values[k,j], errors[k,j]
            ax.bar(x, v, width=.182, color=colors[j], linewidth=0)
            ink = "#595959" if j == 2 else "black"
            ax.vlines(x, v, v+err, color=ink, lw=2.5*pt)
            ax.hlines(v+err, x-.017, x+.017, color=ink, lw=2.5*pt)
            mark = marks[k][j]
            if mark:
                mx = cx + offset*158.375
                if mark == "不显著":
                    label(mx, y_marks[k][j], mark, 20, ha="center")
                else:
                    label(mx, y_marks[k][j], mark, 32, ha="center", family="Arial", weight="bold")
    fig.text(0, 0, " ", fontsize=1, ha="left", va="bottom")
    fig.text(1, 1, " ", fontsize=1, ha="right", va="top")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

