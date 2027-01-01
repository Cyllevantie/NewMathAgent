# -*- coding: utf-8 -*-
"""三地距离核密度。曲线由参考图估读的控制点插值得到。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.05, 0.52, 0.86])
    return ["#E64B00", "#009E73", "#0072B2"]


# 距离（千米）及对应的核密度（乘以 10^4）。
PROFILES = [
    ("巴西", [125,155,175,200,230,250,270,285,300,320,345,365,380,400,425,
              448,460,475,495,503,515,535,555,580,610,660,720],
     [3,8,11,15.3,17.4,16,12,10.4,13,22.5,37.5,44.7,45.8,40,24.5,
      16.8,18.5,26,39.8,41.5,38,22,9,2,0,0,0]),
    ("南非", [125,158,188,215,230,250,265,285,300,320,330,350,365,390,415,
              430,455,475,500,530,580,610,635,655,680,700,720],
     [2.6,8.8,17.3,21.3,25.3,31.7,32,30.6,33.2,40.8,42.1,38.7,34.6,30.7,
      29,26,16.1,8.6,3.2,1.9,2,3.3,7,8.6,6.6,4.8,3]),
    ("西高止山脉", [125,137,145,150,160,175,190,210,230,245,265,285,295,315,
                  333,355,380,410,440,455,470,485,505,530,600,720],
     [56,85,94.2,95,84,59,44,36,26,22,20.7,20.2,18,12.8,10.6,8,7.1,6.5,
      7.1,6.3,3.6,1.2,0.1,0,0,0]),
]


def main():
    unit = 0.6
    fig = plt.figure(figsize=(743/120, 610/120))
    fig.add_artist(plt.Rectangle((12/743, 12/610), 719/743, 586/610, transform=fig.transFigure,
                                 facecolor="none", edgecolor="none"))
    ax = fig.add_axes([168.4/743, 115.7/610, 534/743, 414.8/610])
    ax.set_xlim(96, 724)
    ax.set_ylim(-0.000475, 0.00959)
    ax.set_xticks([200, 400, 600])
    ax.set_yticks([0, .0025, .005, .0075], ["0", "0.0025", "0.0050", "0.0075"])
    ax.spines[["top", "right"]].set_visible(False)
    for sp in ax.spines.values():
        sp.set_linewidth(2.2*unit)
    ax.tick_params(length=4*unit, width=2.2*unit, pad=4*unit, labelsize=25*unit)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily(["Arial", "DejaVu Sans"])
    ax.set_xlabel("距离（千米）", fontsize=23*unit)
    ax.set_ylabel("核密度", fontsize=23*unit)
    ax.xaxis.set_label_coords(.47, -.115)
    ax.yaxis.set_label_coords(-.22, .475)
    fig.text(40/743, 560/610, "g", fontsize=32*unit, fontweight="black",
             fontfamily=["DejaVu Sans"], va="center")
    ax.plot([335,335], [-.000475,.0052], color="#A7A9AB", lw=8.3*unit,
            solid_capstyle="butt", zorder=0)
    ax.text(335, .00529, r"$\overline{x},\,\tilde{x}$", ha="center",
            va="bottom", fontsize=27*unit, math_fontfamily="dejavusans")
    x = np.linspace(125, 720, 950)
    for i, ((label, dist, height), color) in enumerate(zip(PROFILES, _resolve_colors())):
        y = np.maximum(CubicSpline(dist, height)(x), 0)*1e-4
        if i == 2:
            y[x >= 530] = 0
        fill = "#F57F75" if isinstance(color, str) and color == "#E64B00" else color
        ax.fill_between(x, y, color=fill, alpha=.25, linewidth=0, zorder=1+i)
        ax.plot(x, y, color=color, lw=2.1*unit, zorder=1.5+i)
        cy = (610-108.2-i*31)/610
        fig.add_artist(plt.Rectangle((454/743, cy-11.7/610), 23.4/743, 23.4/610,
                       transform=fig.transFigure, facecolor=matplotlib.colors.to_rgba(fill,.25),
                       edgecolor=color, linewidth=2.1*unit))
        fig.text(488/743, cy, label, va="center", fontsize=22*unit)

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.1, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

