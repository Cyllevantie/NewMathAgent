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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                   "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(2)]
    if os.environ.get("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cm(.17), cm(.84)
    return "#939393", "#405BA2"


# 由原图估读，散点横向偏移以组距为单位。重叠部分按可见密度补齐。
samples = [
    [
        [(.28,.16),(.2,.38),(-.28,.37),(-.27,.84),(-.16,.74),(-.08,.6),
         (.00,1.08),(.15,.85),(.27,1.02),(.3,.63),(-.13,.26),(.04,.41)],
        [(0,7.48),(.05,6.29),(-.06,6.14),(-.16,5.86),(.16,5.46),(-.04,5.28),
         (.02,4.79),(0,4.26),(-.04,3.74),(.05,3.22),(-.1,3.07),(-.18,2.58),
         (.02,2.77),(.13,2.63),(.21,2.17),(-.26,.61),(-.2,1.09),(-.11,.78),
         (-.01,.82),(.08,1.19),(.12,.7),(.24,.47),(.31,.39),(-.31,.23),
         (-.19,.14),(-.07,.34),(.04,.31),(.16,.16),(-.15,.46),(.06,.53),
         (.15,.41),(-.27,.37)]
    ],
    [
        [(-.03,.91),(.01,.56),(-.26,.4),(.24,.36),(.12,.21),(-.32,.15),
         (-.23,.19),(-.1,.2),(.23,.11),(.3,.19),(-.04,.13),(.04,.2)],
        [(-.11,4.59),(.01,4.58),(.13,4.47),(0,3.84),(-.12,3.12),(.01,2.97),
         (-.12,2.43),(.1,2.34),(0,2.17),(-.12,2.06),(.21,1.61),(.03,1.49),
         (-.12,1.36),(-.29,1.36),(-.31,1.08),(-.18,1.15),(.14,1.21),
         (.29,1.37),(.26,1.03),(.03,1.08),(-.09,.98),(-.23,.84),(-.12,.66),
         (.01,.71),(.18,.78),(.08,.53),(-.2,.39),(.22,.37),(.32,.69),
         (-.09,.51),(.01,.47),(-.14,1.26)]
    ]
]


def panel(fig, index, left, top, ymax, heights, ylabel, colors):
    ax = fig.add_axes([left/446, (408-255.5)/408, 94/446, (255.5-top)/408])
    ax.set(xlim=(-.84,1.84), ylim=(0,ymax), xticks=[0,1], yticks=np.linspace(0,ymax,5))
    ax.set_xticklabels(["正常组", "异常组"], rotation=65, rotation_mode="anchor", ha="right")
    ax.tick_params(length=3.6, width=.45, color="#474747", labelsize=9.1, pad=3)
    ax.tick_params(axis="x", labelsize=7.45)
    ax.spines[["top","right"]].set_visible(False)
    for side in ("bottom","left"):
        ax.spines[side].set_linewidth(.46)
        ax.spines[side].set_color("#474747")
    ax.set_ylabel(ylabel, fontsize=8.65, labelpad=3)
    ax.set_title("系统甲", fontsize=9.15, pad=15)
    ax.bar([0,1], heights, width=.81, edgecolor="#494949", color="white", linewidth=.45)
    for group, points in enumerate(samples[index]):
        x,y = np.asarray(points).T
        ax.scatter(group+x, y, color=colors[group], s=13, linewidths=0, clip_on=False, zorder=3)
    level, start, end = [(10,2.4,8.8), (7.37,1.41,5.1)][index]
    ax.plot([0,0,1,1],[start,level,level,end], color="#474747", lw=.45)
    ax.text(.5, level+.022*ymax, "<0.0001", ha="center", va="bottom", fontsize=9.1)


def main():
    fig = plt.figure(figsize=(446/144,408/144))
    fig.add_axes([0,0,1,1]).set_axis_off()
    colors = _resolve_colors()
    panel(fig,0,135,90,20,[.57,2.85],"指标甲（面积占比，%）",colors)
    panel(fig,1,311.5,91.5,8,[.26,1.77],"乙类信号占总数比例（%）",colors)
    fig.text(39/446,1-53/408,"C",fontsize=16.5,weight="bold",va="center",color="#201E1F")
    fig.text(40/446,1-356/408,"模型系统甲",fontsize=9.6,va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
