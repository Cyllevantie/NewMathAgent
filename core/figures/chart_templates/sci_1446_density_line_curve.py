# -*- coding: utf-8 -*-
"""分区评分及对称误差。各序列按原图估读，序号对应原始横轴顺序。"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    lines = ["#0000FF", "#FF0000"]
    shades = ["#90BFF8", "#FFA0A0"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        lines = [pal[i % len(pal)] for i in range(2)]
        shades = [0.52 + 0.48 * np.asarray(matplotlib.colors.to_rgb(c)) for c in lines]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    if name:
        cm = plt.get_cmap(name)
        shades = [0.52 + 0.48 * np.asarray(cm(t)[:3]) for t in (.15, .85)]
    return lines, shades


# 每行按蓝均值、蓝误差、红均值、红误差排列。
SERIES = [
    ([0,0,0,.38,1.14,.38,.31,0,0,0,0,0,0,0,0,0],
     [0,0,0,.21,.295,.18,.13,0,0,0,0,0,0,0,0,0],
     [0,0,0,0,0,0,.12,.06,0,.88,1.17,.06,0,0,0,0],
     [0,0,0,0,0,0,.06,.055,0,.17,.175,.055,0,0,0,0]),
    ([0,.5,0,1,1.667,1.667,.5,0,.333,0,0,0,0,0,0,0],
     [0,.34,0,.44,.61,.21,.23,0,.21,0,0,0,0,0,0,0],
     [0,0,0,.071,.214,.071,.214,.286,.5,1.357,1.643,.214,.214,.071,0,0],
     [0,0,0,.07,.11,.07,.155,.125,.17,.166,.195,.11,.11,.07,0,0]),
    ([0,1,.5,.5,3,2.5,1,.5,0,.5,1,0,0,0,0,0],
     [0,1,.5,.5,0,.5,1,.5,0,.5,1,0,0,0,0,0],
     [0,0,0,0,0,.5,.5,.5,1,2,2,.5,.5,0,0,0],
     [0,0,0,0,0,.5,.5,.5,0,1,1,.5,.5,0,0,0]),
    ([.333,.833,.333,1.167,2.167,1.167,1.333,.667,.5,.667,.667,0,0,0,0,0],
     [.21,.40,.21,.307,.40,.166,.21,.21,.22,.21,.333,0,0,0,0,0],
     [0,.286,.143,.429,.571,.714,1,1.143,1.143,2.714,2.286,1,.714,.429,0,0],
     [0,.28,.14,.30,.295,.185,.215,.26,.26,.185,.285,.375,.285,.2,0,0]),
    ([.25,1,1.25,1.25,2.75,2.25,2.5,1,1,1,2,.25,0,0,0,0],
     [.25,.575,.25,.48,.25,.48,.288,0,0,.408,0,.25,0,0,0,0],
     [.25,0,0,0,1,1.25,1.5,1.75,1.5,2.5,2.5,1.25,1,.25,.25,0],
     [.25,0,0,0,.408,.25,.289,.25,.289,.289,.289,.25,.408,.25,.25,0]),
    ([.2,1.2,1.6,.8,2.6,2.8,2.4,1.6,1.6,1.6,2.2,1,1.4,.2,0,0],
     [.2,.37,.245,.2,.24,.2,.24,.245,.245,.245,.2,.32,.40,.2,0,0],
     [.1,0,0,.4,.7,1.5,1.5,1.8,2,2.7,1.8,1.7,1.8,1.2,.9,.9],
     [.1,0,.16,.05,.21,.165,.165,.25,.26,.21,.25,.30,.245,.33,.23,.23]),
    ([.2,.9,1.3,.9,3,2.8,2.9,2.2,2.6,2.7,1.9,2.2,2.2,1.6,1.1,.8],
     [.14,.277,.1,.26,0,.135,.1,.205,.22,.215,.18,.205,.205,.22,.275,.33],
     [.111,.333,1.222,.778,2.111,1.444,2.556,2.444,2.778,2.889,2.667,2.333,2.444,1.889,1.667,1.333],
     [.11,.236,.14,.32,.26,.235,.173,.175,.14,.11,.166,.29,.24,.255,.23,.236]),
    ([.5,2.375,2.125,1,3,2.875,2.625,2.625,2.875,2.875,1.875,2.75,2.625,2,1.75,1.75],
     [.185,.263,0,.13,0,.125,.185,.26,.125,.125,.125,.16,.185,.26,.165,.165],
     [.5,1.667,1.5,1,2.333,2.167,2.333,2.333,2.833,3,2.667,2.5,2.333,2,2,1.667],
     [.223,.425,0,.428,.21,.307,.21,.21,.167,0,.21,.22,.333,.255,.255,.333])
]


def main():
    w, h = 2155, 899
    pt = .60
    fig = plt.figure(figsize=(w * pt / 72, h * pt / 72), dpi=120)
    lines, shades = _resolve_colors()
    x = np.arange(16)
    for i, data in enumerate(SERIES):
        row, col = divmod(i, 4)
        left = [112,659,1185,1711][col]
        width = 468 if i == 0 else 443
        top = 488 if row else (30 if i == 0 else 45)
        bottom = 784 if row else 342
        ax = fig.add_axes([left/w, 1-bottom/h, width/w, (bottom-top)/h])
        ax.set(xlim=(-.5,15.55), ylim=(0,3.015))
        for shade, center in zip(shades, (4.55,9.48)):
            ax.axvspan(center-.94, center+.94, ymax=.989, color=shade, lw=0)
        for j, color in enumerate(lines):
            ax.errorbar(x, data[2*j], yerr=data[2*j+1], fmt="o-", color=color,
                        lw=2.25*pt, ms=9*pt, capsize=4.6*pt,
                        elinewidth=1.25*pt, capthick=1.25*pt, clip_on=False,
                        zorder=3+2*j)
        ax.spines[["right","top"]].set_visible(False)
        for side in ("left","bottom"):
            ax.spines[side].set_linewidth(1.23*pt)
        ax.set_yticks([0,1,2,3])
        ax.set_xticks(x, [f"{k:02}" for k in range(1,17)], rotation=45,
                      rotation_mode="anchor", ha="right", va="center")
        ax.tick_params(length=12.5*pt, width=1.23*pt, labelsize=22*pt, pad=12*pt)
        ax.tick_params(axis="x", pad=18*pt, labelsize=17*pt)
        fig.text((left+6)/w, 1-(461 if row else 11)/h, f"{2*i+1}–{2*i+2} 个区域",
                 ha="left", va="center", fontsize=25*pt)
        if not col:
            fig.text(28/w, 1-((top+bottom)/2)/h, "系统\n严重度评分",
                     ha="center", va="center", rotation=90, fontsize=25*pt, linespacing=1.15)
        if row:
            fig.text((left+width/2)/w, 1-883/h, "区域编号", ha="center", va="center",
                     fontsize=25*pt)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight",
                bbox_extra_artists=[fig.patch], pad_inches=0)
    plt.close(fig)


if __name__ == "__main__":
    main()

