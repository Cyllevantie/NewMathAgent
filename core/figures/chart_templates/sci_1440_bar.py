# -*- coding: utf-8 -*-
"""四组模型一致性指数与误差范围，数值按参考图估读。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    base = ["#b1b1b1", "#626262", "#d9e3ed", "#93a9bd", "#f3cca0", "#cc7841", "#dfadac", "#a4454e"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(8)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 8))
    return base


def draw():
    fig = plt.figure(figsize=(7.90, 6.72))
    ax = fig.add_axes([158/790, 161/672, 591/790, 405/672])
    values = np.array([.622, .726, .753, .780, .7715, .791, .7965, .8105])
    lower = np.array([.570, .675, .710, .741, .728, .756, .758, .776])
    upper = np.array([.6695, .7735, .798, .824, .817, .835, .840, .853])
    x = np.array([223, 277, 358.5, 412.7, 494, 548.2, 629.5, 683.7])
    ax.set(xlim=(158,749), ylim=(.56,.86))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e6e6e6", lw=.75)
    ax.bar(x, values-.56, bottom=.56, width=43, color=colors())
    ax.errorbar(x, values, yerr=[values-lower, upper-values], fmt="none",
                ecolor="#484848", elinewidth=1.5, capsize=2.6, capthick=1.5)
    for split, top, bottom in [(318.5,76,506), (456.5,68,498), (588,68,498)]:
        dots = np.linspace(top,bottom,round((bottom-top)/6.8)+1)
        ax.scatter(np.full_like(dots,split), .56+(511-dots)/1350,
                   s=3, color="black", linewidths=0, clip_on=False)
    for edge, spine in ax.spines.items():
        spine.set_visible(edge in ("left", "bottom"))
        spine.set_color("#666666")
        spine.set_linewidth(.8)
    ax.set_yticks(np.linspace(.56,.86,6), ["0.56","0.62","0.68","0.74","0.8","0.86"],
                  fontsize=17, fontfamily="Arial")
    ax.set_xticks(x, ["模型-B0","模型-B1","模型-N0","模型-N1","模型-1","模型-2","模型-3","模型-4"],
                  rotation=69, ha="center", fontsize=16.6)
    ax.tick_params(direction="in", length=4.4, width=.7, color="#444444", pad=5)
    ax.tick_params(axis="x", pad=10)
    fig.text(73/790, 1-314/672, "一致性指数", ha="center", va="center", rotation=90,
             fontsize=19, weight="bold")
    for center, label in zip([251,386,521,656], ["单独\n指标","基础\n模型","全局\n指标","区域\n指标"]):
        fig.text(center/790, 1-79/672, label, ha="center", va="center",
                 fontsize=16.5, weight="bold", linespacing=1.12)
    fig.text(39/790, 1-53/672, "B", va="center", fontsize=24, fontfamily="Arial", weight="bold")
    fig.text(.013, .015, " ", fontsize=1)
    fig.text(.987, .984, " ", fontsize=1)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

