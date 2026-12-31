# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Rectangle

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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        return get_palette("auto")[0]
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    return plt.get_cmap(name)(0.45) if name else "#CADAEE"


# 从参考图估读的概率节点、半宽和五数概括，并非原始观测数据。
profiles = [
    ([.102,.13,.16,.19,.22,.248,.278,.30,.325,.36,.40,.43,.47,.51,.565],
     [5,12,20,29,40,52,58,55,46,29,12,5,2.5,1.2,.35],
     (.102,.225,.273,.318,.565)),
    ([.005,.015,.03,.05,.065,.08,.10,.125,.15,.18,.21,.24,.27,.33],
     [21,35,51,58,54,46,35,20,10,5.6,3.2,1.6,.9,.25],
     (.005,.038,.061,.097,.33))
]
points = [
    [(-3,.102),(4,.103),(-11,.143),(-6,.14),(-4,.134),(-3,.144),
     (0,.138),(2,.133),(3,.143),(9,.14),(-9,.398),(-6,.409),
     (-3,.391),(0,.387),(2,.409),(6,.398),(3,.455),(-5,.47),
     (1,.484),(-1,.565)],
    [(-10,.013),(-6,.008),(-4,.017),(-3,.011),(0,.006),(1,.015),
     (3,.01),(6,.007),(8,.012),(11,.009),(-9,.177),(-5,.18),(-2,.162),
     (2,.19),(5,.17),(-4,.215),(2,.207),(6,.205),(0,.268),(-1,.33)]
]


def draw_group(ax, x, profile, sample, color, weight):
    levels, widths, (lo, q1, med, q3, hi) = profile
    y = np.linspace(lo, hi, 450)
    radius = PchipInterpolator(levels, widths)(y)
    ink = "#353536"
    ax.fill_betweenx(y, x-radius, x+radius, facecolor=color, edgecolor=ink,
                     lw=weight, joinstyle="round")
    ax.plot([x,x], [lo,hi], color=ink, lw=weight)
    ax.add_patch(Rectangle((x-12.8,q1),25.6,q3-q1,facecolor="white",
                           edgecolor=ink,lw=weight,zorder=3))
    ax.plot([x-12.8,x+12.8], [med,med], color=ink, lw=weight,zorder=4)
    dx, values = np.array(sample).T
    ax.scatter(x+dx, values, s=6.2, color="black", alpha=.54,
               linewidths=0, zorder=5)


def main():
    fig = plt.figure(figsize=(414/144,465/144),dpi=144)
    canvas = fig.add_axes([14.4/414,14.4/465,385.2/414,436.2/465])
    canvas.set_axis_off()
    ax = fig.add_axes([115/414,101.5/465,258/414,298.5/465])
    ax.set_xlim(115,373)
    ax.set_ylim(-13.5/407,285/407)
    ax.spines[["right","top"]].set_visible(False)
    ax.spines[["bottom","left"]].set_linewidth(.67)
    ax.set_xticks([179.3,308.1], ["单标记\n富集程度","双标记\n富集程度"])
    ax.set_yticks([0,.2,.4,.6], ["0","0.2","0.4","0.6"])
    ax.tick_params(axis="x", length=4,width=.65,pad=4.2,labelsize=9.1)
    ax.tick_params(axis="y", length=3.5,width=.65,pad=3.1,labelsize=9.6)
    ax.set_ylabel("概率", fontsize=10.2, labelpad=3.5)
    color = _resolve_colors()
    for i, x in enumerate([179.3,308.1]):
        draw_group(ax,x,profiles[i],points[i],color,[1,1.32][i])
    ax.plot([180.3,180.3,308.1,308.1],[.618,.649,.649,.357],
            lw=.7,color="black",solid_capstyle="butt")
    ax.text(244.2,.65,r"$\mathit{P}=2.8\times10^{-32}$",
            fontsize=9.9,ha="center",va="bottom",math_fontfamily="stix")
    fig.text(52/414,1-56/465,"j",fontfamily="DejaVu Sans",weight="bold",
             fontsize=18.6,ha="center",va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

