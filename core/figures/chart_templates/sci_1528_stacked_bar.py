# -*- coding: utf-8 -*-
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


def _resolve_colors():
    colors = ["#00bf00", "#f61580", "#ffe050", "#579ffb", "#ff8000", "#ad06df"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(len(colors))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05, .95, len(colors)))
    return colors


def draw():
    # 各样本从下到上五个分界处的累计占比。左组第四类占比为零。
    bounds = np.array([
        [8.8, 19.6, 31.6, 31.6, 83.1],
        [7.4, 15.6, 27.1, 27.1, 73.1],
        [9.0, 18.7, 31.8, 31.8, 82.9],
        [8.7, 18.5, 31.4, 31.4, 80.6],
        [9.6, 18.7, 31.9, 31.9, 83.3],
        [13.7, 22.3, 34.0, 34.0, 83.4],
        [13.0, 22.4, 31.5, 36.4, 79.5],
        [10.4, 19.1, 27.9, 33.4, 83.2],
        [10.4, 17.8, 28.5, 33.1, 82.7],
        [8.9, 21.1, 23.0, 28.5, 76.2],
        [9.1, 18.3, 26.6, 31.2, 82.7],
        [12.5, 20.4, 24.1, 29.6, 76.4],
        [12.3, 23.7, 23.7, 28.8, 81.4],
    ])
    parts = np.diff(bounds, axis=1, prepend=0, append=100)
    fig = plt.figure(figsize=(820 / 120, 804 / 120), dpi=120)
    canvas = fig.add_axes([0, 0, 1, 1])
    canvas.set(xlim=(0, 820), ylim=(804, 0))
    canvas.set_axis_off()
    ax = fig.add_axes([228.5 / 820, 118.2 / 804, 550.7 / 820, 547.8 / 804])
    ax.set(xlim=(228.5, 779.2), ylim=(0, 100))
    ax.set_axis_off()
    x = 288.5 + 35.71 * np.r_[0:6, 7:14]
    bottom = np.zeros(len(x))
    for values, color in zip(parts.T, _resolve_colors()):
        mask = values > 0
        ax.bar(x[mask], values[mask], bottom=bottom[mask], width=23.25,
               color=color, linewidth=.78, edgecolor="black")
        bottom += values

    line = dict(color="black", lw=3.35, solid_capstyle="butt", clip_on=False)
    ax.plot([228.5, 228.5], [0, 100], **line)
    ax.plot([205, 779.2], [0, 0], **line)
    for tick in range(0, 101, 20):
        ax.plot([205, 231.3], [tick, tick], **line)
        ax.text(199.8, tick - .62, str(tick), fontsize=28, ha="right", va="center",
                fontfamily="Arial" if "Arial" in matplotlib.font_manager.get_font_names() else "DejaVu Sans")
    center = dict(ha="center", va="center")
    canvas.text(58, 63, "戊", fontsize=29, weight="bold", **center)
    canvas.text(496, 60, "组分类别", fontsize=27, **center)
    canvas.text(60, 409, "各组分的相对占比 (%)", rotation=90, fontsize=27, **center)
    for pos, sign in [(334, "−"), (645, "+")]:
        canvas.text(pos, 736, sign + "因子甲", fontsize=23, fontstyle="italic", **center)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

