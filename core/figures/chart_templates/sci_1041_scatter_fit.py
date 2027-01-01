# -*- coding: utf-8 -*-
"""多类别散点图。散点为示意数据，标注点据原图坐标估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgb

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
    fills = ["#A9A9A9", "#25AFEA", "#FFC600", "#AC85DB", "#FF4141"]
    borders = ["#A9A9A9", "#073484", "#BC9700", "#644D7F", "#A40000"]
    labels = ["#000000", "#002F86", "#BD9700", "#783397", "#CA0000"]
    cmap = os.getenv("NMA_FIG_CMAP", "")
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") or cmap:
        pal = (list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or
               os.getenv("NMA_FIG_CUSTOM_COLORS") else plt.get_cmap(cmap)(np.linspace(.1, .9, 5)))
        fills = [pal[i % len(pal)] for i in range(5)]
        borders = [np.array(to_rgb(c)) * .65 for c in fills]
        labels = borders
    return fills, borders, labels


def background():
    rng = np.random.default_rng(8566)
    # 主点云在低重要度一侧有更长的尾部。
    u, v = rng.normal(size=(2, 5200))
    x = -.32 + np.where(u > 0, .67, .98) * u
    y = v * (1.02 + .055 * np.abs(u)) - .05 * u
    keep = (x > -3.7) & (x < 1.65) & (np.abs(y) < 3.35)
    tails = np.array([
        (-5.02,-1.78),(-3.97,3.09),(-3.76,4.51),(-3.58,3.92),(-2.83,3.58),
        (-2.42,3.45),(-2.18,4.6),(-1.49,3.7),(-1.29,4.15),(-.81,4.24),
        (-.71,4.23),(-.72,3.78),(-.18,5.93),(.27,5.32),(-1.53,-3.94),
        (-1.1,-4.53),(-1.07,-4.14),(-.82,-3.8),(-.53,-3.72),(-.44,-4.96),
        (-.29,-4.91),(-.25,-5.25),(-.42,-6.21),(-.01,-5.89),(-.11,-3.5),
        (2.02,.23),(2.04,-.33),(2.2,.02),(-3.75,-.84),(-3.57,-1.79)
    ])
    return np.vstack([np.column_stack([x[keep], y[keep]]), tails])


def main():
    fill, edge, ink = _resolve_colors()
    fig = plt.figure(figsize=(600/72, 466/72))
    ax = fig.add_axes([199/1200, 173/932, 631/1200, 630/932])
    ax.set_xlim(-434/82, 197/82)
    ax.set_ylim(-388/37.75, 242/37.75)
    ax.set_xticks([-4, -2, 0, 2])
    ax.set_yticks([-10, -5, 0, 5])
    ax.tick_params(direction="in", top=True, right=True, width=2.6, length=4.3,
                   color="#262626", labelsize=23, pad=6)
    for spine in ax.spines.values():
        spine.set(color="#262626", linewidth=2.5)
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    ax.axvline(0, color="#4C4C4C", lw=2.7, ls=(0,(4.1,4.1)), zorder=0)
    ax.axhline(0, color="#4C4C4C", lw=2.7, ls=(0,(4.1,4.1)), zorder=0)
    ax.scatter(*background().T, s=125, c=[fill[0]], alpha=.49, linewidths=0)
    controls = np.array([
        (-1.18,.18),(-1.1,.82),(-.87,-.93),(-.77,-.92),(-.79,-.58),
        (-.61,.63),(-.62,.06),(-.65,-.42),(-.49,-.84),(-.44,-.31),
        (-.32,.59),(-.29,.17),(-.25,-.34),(-.17,-.94),(-.02,-.34),
        (.08,-.74),(.13,-.15),(.1,.27),(.12,.89),(.19,.83),(.13,.62),
        (.17,.02),(.43,-.67),(.52,-.68),(.66,.16),(1.07,-.39),
        (1.15,-.35),(1.12,.44),(1.09,-.31)
    ])
    ax.scatter(*controls.T, s=172, facecolors="none", edgecolors="black", linewidths=2.7)

    def text(x, y, label, size, color="black", **kw):
        fig.text(x/1200, 1-y/932, label, fontsize=size/2, ha="center", va="center",
                 color=color, **kw)

    text(71, 78, "B", 64, fontfamily="Arial", weight="bold")
    text(526, 91, "干预条件下的多指标响应图谱", 47)
    text(526, 850, "系统指标的相对重要程度", 46)
    text(87, 447, "相对失效率", 47, rotation=90)

    # 类别、数值坐标、标签中心（相对于整张版面）。
    points = [
        (1,-1.20,-3.42,432,518), (1,-.98,-5.19,431,564),
        (1,-.56,-5.91,463,611), (1,-.98,-7.84,458,657),
        (1,.21,-2.79,755,512), (1,.87,-5.53,763,624),
        (1,-.20,-7.78,728,669), (2,-1.04,1.86,738,244),
        (2,-1.25,2.00,520,184), (3,-.73,-2.76,480,444),
        (4,-1.41,-8.80,385,706), (4,-.57,-8.86,723,720)
    ]
    for n,(group,x,y,tx,ty) in enumerate(points, 1):
        ax.scatter(x, y, marker="s" if group == 4 else "o", s=[0,174,222,219,315][group],
                   facecolors=[fill[group]], edgecolors=[edge[group]], linewidths=2.65, zorder=4)
        text(tx, ty, f"指标{n:02}", 39, ink[group], weight="bold" if group == 4 else "normal")

    legend = fig.add_axes([890/1200, 266/932, 255/1200, 469/932])
    legend.set(xlim=(0,255), ylim=(469,0))
    legend.set_axis_off()
    legend.add_patch(Rectangle((0,0),255,469, fill=False, lw=2.6, clip_on=False, joinstyle="round"))
    for i,(cy,label) in enumerate(zip([234,309,381,457,527,602],
                 ["全部指标","非目标组","促进组","抑制组","指标10","最强恢复\n效应组"])):
        fc = ["#BFBFBF" if fill[0]=="#A9A9A9" else fill[0],"none",*fill[1:]][i]
        ec = ["none","black",*edge[1:]][i]
        legend.scatter(33, cy-197, marker="s" if i==5 else "o", s=400 if i!=5 else 316,
                       facecolors=[fc], edgecolors=[ec], linewidths=2.65)
        legend.text(71, cy-197 if i<5 else 417, label, va="center", fontsize=19.5, linespacing=1.2)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(0,0," ", fontsize=1, va="bottom")
    fig.text(1,1," ", fontsize=1, ha="right", va="top")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
