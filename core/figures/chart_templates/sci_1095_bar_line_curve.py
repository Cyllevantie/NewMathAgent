# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb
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
    tops = ["#9498a1", "#9bafb4", "#16435e", "#8a3d35"]
    mids = ["#c3c5cb", "#cdd5d8", "#7e91a5", "#c09287"]
    borders = ["#95adb5", "#95adb5", "#114867", "#98362e"]
    markers = ["#79869e", "#577d91", "#174c70", "#98362e"]
    line = "#251411"
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        borders = markers = tops = [p[i % len(p)] for i in range(4)]
        mids = [0.4 + 0.6*np.array(to_rgb(c)) for c in tops]
        line = p[4 % len(p)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        tops = cmap(np.linspace(0.08, 0.91, 4))
        mids = [0.4 + 0.6*np.array(to_rgb(c)) for c in tops]
    return tops, mids, borders, markers, line


def gradient_bar(ax, x, height, top, middle, border):
    # 逐层绘制矢量色带，柱底留白，中央设过渡色。
    l, r = x - .202, x + .202
    t = np.linspace(0, 1, 193)
    y = t * height
    shapes = [[(l,a), (r,a), (r,b), (l,b)] for a,b in zip(y[:-1], y[1:])]
    rgb = np.array([[1.,1.,1.], to_rgb(middle), to_rgb(top)])
    fills = np.column_stack([np.interp(t[1:], [0,.5,1], channel) for channel in rgb.T])
    ax.add_collection(PolyCollection(shapes, facecolors=fills, edgecolors="face",
                                     linewidths=.18, antialiaseds=False))
    ax.plot([l,l,r,r], [0,height,height,0], color=border, lw=1.06, zorder=2)


def main():
    fig = plt.figure(figsize=(614/120,514/120))
    fig.add_artist(plt.Rectangle((12/614, 12/514), 590/614, 490/514, transform=fig.transFigure, fill=False, edgecolor="none"))
    ax = fig.add_axes([130/614,71/514,443/614,360/514])
    ax.set(xlim=(-.826,3.785), ylim=(0,17.03))
    ax.spines[["right","top"]].set_visible(False)
    ax.spines[["bottom","left"]].set_linewidth(.84)
    ax.set_axisbelow(False)
    ax.set_xticks(range(4), ["工况甲","工况乙","工况丙","工况丁"])
    ax.set_yticks(np.arange(0,17,4))
    ax.set_yticks(np.arange(2,17,4),minor=True)
    ax.tick_params(axis="both",which="both", direction="in", width=.8, length=2.7, pad=6)
    ax.tick_params(axis="y", which="major",length=5, labelsize=15)
    ax.tick_params(axis="x", labelsize=12.4, labelcolor="#231f20")
    for label in ax.get_yticklabels():
        label.set_fontfamily("Arial")
    ax.set_ylabel("状态甲与状态乙面积比 (%)", fontsize=13.5, labelpad=7)
    fig.text(50/614,1-48/514,"g",family="DejaVu Sans",weight="heavy",fontsize=18,
             ha="center",va="center")
    # 各柱高度及折线标记的位置均由图中刻度估读。
    values = [8.15,10.12,11.16,13.52]
    tops,mids,borders,markers,line = colors()
    for i,h in enumerate(values):
        gradient_bar(ax,i,h,tops[i],mids[i],borders[i])
    ax.plot(range(4), values,color=line,lw=1.18,zorder=3)
    ax.scatter([-.021,1,2.006,3], values, s=8.9**2, facecolors="white",
               edgecolors=markers,linewidths=1.35,zorder=4)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0.1,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

