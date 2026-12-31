# -*- coding: utf-8 -*-
"""六组距离分布。五数概括按参考图的刻度估读，仅用于复现版式。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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
    colors = ["#0072B2", "#E28827", "#218650", "#7876AE", "#719BAC", "#FFDE93"]
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(6)]
    if cmap:
        return plt.get_cmap(cmap)(np.linspace(.08, .92, 6))
    return colors


# 轴范围、主刻度、其他组和目标组的下须/下四分位/中位/上四分位/上须、比较标记
PANELS = [
    ((7.02,14.84), [9,11,13], (7.36,9.03,10.29,11.58,14.50), (7.43,8.21,9.49,10.23,11.34), "p=0.05"),
    ((6.10,17.70), [9,12,15], (6.60,9.32,10.86,12.79,17.20), (6.94,7.81,9.06,10.25,11.90), "***"),
    ((4.96,18.44), [5,10,15], (6.25,8.99,10.14,12.25,16.83), (5.53,7.73,8.45,9.35,10.90), "***"),
    ((5.34,20.78), [10,15,20], (6.81,10.35,12.10,13.76,18.49), (6.00,9.18,9.79,11.52,13.47), "***"),
    ((7.04,15.98), [8,10,12,14], (7.70,9.27,10.70,12.40,15.59), (7.43,7.78,8.80,9.37,10.58), "***"),
    ((6.12,16.74), [8,10,12,14,16], (6.58,8.74,10.18,12.31,16.28), (7.35,8.26,8.52,9.81,11.40), "*"),
]


def draw():
    w, h = 1629, 816
    fig = plt.figure(figsize=(w/150, h/150), facecolor="white")
    ink = "#292929"
    fig.text(67/w, 1-96/h, "L", fontsize=30, weight="bold", va="center", family="DejaVu Sans")
    fig.text(84/w, 1-421/h, "距离", rotation=90, fontsize=15, va="center", ha="center")
    for i, (color, (limits, ticks, other, target, mark)) in enumerate(zip(_resolve_colors(), PANELS)):
        left = 173 + 245.4*i
        ax = fig.add_axes([left/w, 156/h, 157/w, 489/h])
        ax.set_ylim(limits)
        ax.set_xlim(-.58, 1.58)
        ax.set_yticks(ticks)
        ax.set_xticks([0,1], ["其他", f"组{i+2}*"], rotation=45, ha="right", rotation_mode="anchor")
        ax.tick_params(length=7.7, width=2.7, color=ink, labelsize=14.6, pad=3.5)
        ax.tick_params(axis="x", pad=4)
        for spine in ax.spines.values():
            spine.set(color=ink, linewidth=1.5)
        stats = [dict(zip(("whislo","q1","med","q3","whishi"), vals)) for vals in (other, target)]
        boxes = ax.bxp(stats, positions=[0,1], widths=.75, showfliers=False, showcaps=False,
                       manage_ticks=False, patch_artist=True,
                       boxprops=dict(edgecolor=ink, linewidth=2.7),
                       whiskerprops=dict(color=ink, linewidth=2.7, solid_capstyle="butt"),
                       medianprops=dict(color=ink, linewidth=5.5, solid_capstyle="butt"))
        for box, fill in zip(boxes["boxes"], ["#BEBEBE", "#E69946" if i==1 and isinstance(color,str) and color=="#E28827" else color]):
            box.set_facecolor(fill)
        ax.add_patch(Rectangle((0,1.003), 1,70/489, transform=ax.transAxes, clip_on=False,
                               linewidth=1.6, facecolor=color, edgecolor=ink))
        ax.text(.52,1.078, f"组{i+2}", transform=ax.transAxes, color="white", fontsize=14.8,
                ha="center", va="center")
        ax.text(.318 if i==0 else .38, [.875,.851,.851,.861,.861,.873][i], mark,
                transform=ax.transAxes, va="center", fontsize=14.3, family="Arial")
    # 保留原版四周留白，避免自动裁切随中文字体变化。
    fig.text(0, 0, " ", fontsize=1, va="bottom")
    fig.text(1, 1, " ", fontsize=1, ha="right", va="top")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

