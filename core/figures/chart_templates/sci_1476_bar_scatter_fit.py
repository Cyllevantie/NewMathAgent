# -*- coding: utf-8 -*-
"""双联分区柱图。观测值、柱高与误差端点均按参考图估读。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#D0E8DE", "#C99BB9", "#B290A8", "#94346C", "#A12572", "#006739"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    if name := os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(name)
        colors[0] = 0.65 + 0.35 * np.array(cmap(.7)[:3])
        colors[-1] = cmap(.32)
    return colors


# 各组数据为柱高、误差下限、误差上限、横向错位、观测值。
PERCENT = [
    (11.78, 10.41, 13.15, [0,0,0,-21,-8,7,22,0,14,-14],
     [19.8,18.1,13.4,11.3,10.9,10.1,10.55,8.53,8.23,7.67]),
    (1.16,.72,1.35, [-10,22,11,0,-21,-21,21,0],
     [2.28,2.5,1.94,2.28,2.60,.36,.28,.51]),
    (5.83,4.38,7.48, [-7,7,7,-7,-7,-21,7,21],
     [10.81,11.38,9.07,8.52,2.20,1.30,2.04,2.12]),
    (4.01,2.28,5.94, [-21,-7,7,22,0,0,0],
     [.35,1.18,1.13,1.13,4.36,6.83,13.71]),
]
COUNTS = [
    (8.6e5,7.2e5,1.03e6, [-22,22,-11,0,11,0,-11,11,5,-6],
     [1.59e6,1.59e6,1.21e6,1.13e6,1.2e6,6.05e5,5.23e5,5.06e5,2.62e5,1.85e5]),
    (3.09e4,2.83e4,3.40e4, [-16,-4,3,-10,10,21,3,14,-21],
     [3.25e4,4.58e4,4.93e4,3.03e4,3.20e4,2.56e4,2.22e4,2.24e4,2.45e4]),
    (5.23e5,4.23e5,6.37e5, [-22,21,0,0,-21,21,0,-22,21],
     [7.05e5,7.16e5,8.09e5,1.00e6,3.95e5,4.03e5,3.15e5,2.40e5,2.42e5]),
    (1.19e5,6.84e4,1.79e5, [21,0,-22,0,21,0],
     [1.96e5,1.26e5,4.28e4,3.25e4,3.57e4,1.08e4]),
]




def main():
    shade, mauve, plum, dot, edge, green = _resolve_colors()
    w, h = 1302, 668
    fig = plt.figure(figsize=(w / 144, h / 144))
    def label(x, y, s, size=21, **kw):
        fig.text(x / w, 1-y / h, s, ha="center", va="center", fontsize=size, **kw)

    label(72, 96, "E", 30, weight="bold", family="Arial")
    label(684, 73, "系统一，第5天", 21, weight="bold")
    for k, groups in enumerate([PERCENT, COUNTS]):
        x0, top, bottom = [(183.5,144.5,565.7),(823,148,569.4)][k]
        ax = fig.add_axes([x0/w, 1-bottom/h, 421.5/w, (bottom-top)/h])
        ax.set_xlim(0, 421.5)
        if k:
            ax.set_yscale("log")
            ax.set_ylim(1e3, 1e7)
            ax.set_yticks(10.**np.arange(3,8), ["10³","10⁴","10⁵","10⁶","10⁷"])
            ax.minorticks_off()
        else:
            ax.set_ylim(0,25)
            ax.set_yticks(np.arange(0,26,5))
        ax.set_xticks([])
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["bottom","left"]].set_linewidth(1.38)
        ax.tick_params(axis="y", width=1.35, length=6, pad=1, labelsize=22)
        for t in ax.get_yticklabels():
            t.set_fontfamily("Arial")
        ax.axvspan(206-k*2,408-k*2,color=shade,linewidth=0,zorder=0)
        label([86,701][k],356,["组8中指标14占比（%）","单系统指标14总量"][k],
              18.3, rotation=90)
        for j, (mean, low, high, jitter, data) in enumerate(groups):
            x = 64.4 + 97.1*j
            base = 1e3 if k else 0
            ax.bar(x, mean-base, bottom=base, width=61.9,
                   color=["white",mauve,"white",plum][j],
                   edgecolor="#564950" if j==3 else "black", linewidth=1.35)
            ax.scatter(x+np.asarray(jitter),data,marker="o" if j<2 else "s",
                       s=116,facecolors=["#050608",dot,"white","white"][j],
                       edgecolors=edge if j==3 else "#050608",
                       linewidths=.94 if j==2 else 1.38,zorder=3)
            ax.plot([x,x],[low,high],color="black",lw=1.4,zorder=4)
            for y in (low,high):
                ax.plot([x-16,x+16],[y,y],color="black",lw=1.4,zorder=4)
        for j, center in enumerate([113,307]):
            label(x0+center,599,["长期工况","短期工况"][j],19.5,
                  color=green if j else "#1B1819")
            label(x0+center,120,["<0.0001",["0.4546","0.0983"][k]][j],22,family="Arial")
            ax.plot([center-48.5, center+48.5], [1e7 if k else 24.78]*2,
                    lw=1.45,color="black",clip_on=False)

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(14.4/w,14.4/h," ",fontsize=1,va="bottom")
    fig.text(1-14.4/w,1-14.4/h," ",fontsize=1,va="top",ha="right")
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

