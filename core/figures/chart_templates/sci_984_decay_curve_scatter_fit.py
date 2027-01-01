# -*- coding: utf-8 -*-
"""双通道衰减振荡。示例采样点与拟合参数均由图中估读。"""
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.25), cmap(.8)
    return "#ff363a", "#808080"


# 时间间隔 0.2 微秒，两个通道归一化占比
red = [.976,.908,.765,.638,.370,.207,.114,.129,.208,.418,
       .579,.737,.863,.935,.895,.761,.561,.407,.239,.160,
       .164,.234,.383,.547,.765,.840,.908,.861,.732,.615,
       .480,.291,.197,.225,.243,.389,.507,.697,.841,.842,.844]
gray = [.068,.127,.281,.373,.690,.846,.909,.894,.812,.625,
        .465,.271,.131,.066,.130,.244,.483,.617,.799,.882,
        .896,.787,.650,.466,.242,.196,.135,.184,.285,.408,
        .561,.715,.810,.811,.782,.622,.481,.296,.182,.157,.161]


def draw():
    accent, neutral = _resolve_colors()
    fig = plt.figure(figsize=(5.5, 620 / 120))
    fig.text(.005, .005, ' ', fontsize=1)
    fig.text(.995, .995, ' ', fontsize=1)
    ax = fig.add_axes([118/660, 103/620, 494/660, 407.5/620])
    ax.set_xlim(0, 8)
    ax.set_ylim(-.008, 1.032)
    for spine in ax.spines.values():
        spine.set_linewidth(.8)
    ax.set_xticks([0, 4, 8], ["0", "", "8"])
    ax.set_xticks(np.arange(1, 8), minor=True)
    ax.set_yticks([0, 1])
    ax.set_yticks(np.arange(.2, 1, .2), minor=True)
    ax.tick_params(which="both", top=True, direction="in", width=.75,
                   length=6.5, labelsize=17, pad=5)
    ax.tick_params(which="minor", length=3.6)
    for text in ax.get_xticklabels() + ax.get_yticklabels():
        text.set_fontfamily("Arial")
    for x, label in [(0, "0"), (1, "6")]:
        ax.text(x, 1.057, label, transform=ax.transAxes, ha="center",
                va="center", fontsize=17, fontfamily="Arial")
    ax.text(.5, 1.14, r"时间 $T$ ($2π/|2t|$)", transform=ax.transAxes,
            va="center", ha="center", fontsize=17)
    ax.text(.5, -.114, r"时间 $T$ (微秒)", transform=ax.transAxes,
            va="center", ha="center", fontsize=16.5)
    ax.text(-.125, .5, r"$|↓⟩$ 状态占比", transform=ax.transAxes,
            va="center", ha="center", rotation=90, fontsize=17)
    ax.text(.973, .934, r"$θ$ = 90°", transform=ax.transAxes,
            va="center", ha="right", fontsize=17, fontfamily="Arial")

    t = np.linspace(0, 8, 1201)
    sampled = np.linspace(0, 8, len(red))
    # 两条拟合曲线的起始相位、周期与衰减速度略有差异。
    fit_gray = .492 - (.46 - .007*t - .0012*t**2) * np.cos(2*np.pi*(t-.004)/2.629)
    fit_red = .517 - .00035*t**2 + (.465 - .011*t - .00045*t**2) * np.cos(2*np.pi*(t+.014)/2.634)
    for values, fit, line, fill in [(gray, fit_gray, neutral, "white"),
                                    (red, fit_red, accent, accent)]:
        ax.plot(t, fit, color=line, lw=3.1, zorder=1)
        ax.plot(sampled, values, ls="none", marker="o", ms=11,
                mfc=fill, mec="black", mew=2, zorder=2)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", bbox_extra_artists=[fig.patch],
                pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

