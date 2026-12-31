# -*- coding: utf-8 -*-
"""四项指标的分组散点图。数值及汇总线均由参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullFormatter
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(6)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 6))
    return ["#ECEDEE", "#F62B91", "#109492", "#552D88", "#FA9419", "#6DCEDD"]


# 每组为散点纵值、横向错位、误差下限、中心线、误差上限。
PANELS = [
    [
        ([42,26,14,3.5,3.8,3.1,1.18], [0,0,0,4,-4,0,0], 7.5,13.3,19),
        ([15,8.7,7.3,6.7,2,1,9.1], [0,4,2,-4,0,0,-1], 5.4,7.2,9),
        ([712,498,513,324,229,141,900], [4,-4,0,4,0,0,0], 404,478,550),
        ([721,357,425,157,74,86,133,87], [0,-4,4,4,-4,4,-4,0], 190,261,334),
        ([222,89,88,55,55,19.4,27], [0,1,-1,-4,4,-4,4], 48,77,106),
        ([267,161,135,138,111], [0,-2,4,4,-4], 132,158,185),
    ],
    [
        ([56,2.6,3.7,1,1.18,1,7], [0,0,-4,-4,0,4,0], 3,10.4,18),
        ([43,7.9,8.6,5.7,3,1,1], [0,-4,4,0,0,2,-2], 4.6,10.4,16),
        ([3150,2900,2600,2050,1320,662], [-1,4,-4,3,-1,0], 1690,2260,2860),
        ([1630,810,705,495,210,197,1770], [4,3,-4,0,4,-2,-4], 710,905,1110),
        ([180,80,78,94,36,37], [0,4,-4,-3,-2,2], 66,84,102),
        ([1220,1000,1280,1230,1300], [3,4,-4,-1,-2], 1110,1210,1320),
    ],
    [
        ([28,20,3.8,4.2,1.8,2.3,1], [-4,4,4,-4,4,-4,0], 4.5,8.8,12.7),
        ([15,18.5,7.5,3.1,2.65,1,1], [4,-4,0,4,-4,-4,4], 4.4,7,9.8),
        ([502,545,296,198,183,102,128], [2,-2,0,1,-4,-4,4], 205,270,333),
        ([270,189,133,106,82,53,40,84,75,86], [0,0,0,1,-4,1,-1,-4,2,4], 92,114,138),
        ([88,71,39,34,20,11.5], [4,-4,4,-4,0,0], 32,44,55),
        ([343,217,222,155,117], [4,1,-4,4,-4], 177,205,233),
    ],
    [
        ([11900,13800,15100,9030,8920], [4,-2,0,-4,4], 10200,11400,12700),
        ([9600,7200,7550,5200,8800,14500], [-4,3,1,-4,4,0], 7600,8980,10400),
        ([19600,15900,8650,7900,5400], [1,-1,-3,4,-4], 7900,11300,14700),
        ([9700,6230,4550,3440,5150,7470], [0,4,2,-2,-1,-4], 5200,6100,7200),
        ([4180,5070,6590,5730,9730], [-4,0,-2,4,1], 4990,6260,7600),
        ([4200,5640,8440,6980,7160], [-2,2,0,4,-4], 5450,6410,7370),
    ],
]

W, H = 1258, 503
LABELS = ["对照组", "工况甲", "工况乙", "工况丙", "工况丙+甲", "工况丙+乙"]


def draw_panel(fig, i, palette):
    left, top, bottom, decades, start = [
        (131.5,127.5,344.5,3,0), (429,128.5,344.5,4,0),
        (715.5,127,344.5,3,0), (988,127,342,3,3)
    ][i]
    ax = fig.add_axes([left/W, (H-bottom)/H, 216.8/W, (bottom-top)/H])
    ax.set_yscale("log")
    ticks = 10**np.arange(start, start+decades+1)
    ax.set_ylim(ticks[0], ticks[-1])
    ax.set_xlim(0,216.8)
    ax.spines[["right", "top"]].set_visible(False)
    for spine in ax.spines.values():
        spine.set_linewidth(1.13)
    ylabels = (["≤1"] + [str(n) for n in ticks[1:]] if not start else
               [rf"$\mathregular{{10^{{{j}}}}}$" for j in range(3,7)])
    ax.set_yticks(ticks, ylabels, fontsize=12.6, fontname="Arial")
    ax.yaxis.set_minor_locator(FixedLocator(np.outer(ticks[:-1],np.arange(2,10)).ravel()))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(axis="y", width=1.08, length=5, pad=2)
    ax.tick_params(axis="y", which="minor", width=1.06, length=2.7)
    centers = 22.5 + np.arange(6)*34.25
    ax.set_xticks(centers, [])
    # 沿 45 度基线逐字排版，使长短标签都对齐刻度末端。
    for x, label in zip(centers, LABELS):
        for j, char in enumerate(reversed(label)):
            offset = j*17
            fig.text((left+x-8-offset)/W, 1-(bottom+22+offset)/H,
                     char, rotation=45, ha="center", va="center", fontsize=9.6)
    ax.tick_params(axis="x", width=1.08, length=2.8, pad=4.8)
    for tick in ticks[1:]:
        ax.axhline(tick, color="#CACACA" if i<3 else "#D3D3D3", lw=.77,
                   zorder=0, clip_on=False)
    if i == 0:
        ax.set_ylabel("归一化计数值", fontsize=12.8, labelpad=-2)
    fig.text((left+110)/W, 1-94/H, "指标"+"一二三四"[i],
             ha="center", va="center", fontsize=13.8)
    for x, col, (ys, offsets, lo, mid, hi) in zip(centers,palette,PANELS[i]):
        ax.scatter(x+np.array(offsets), ys, s=80 if i<3 else 76, c=[col],
                   ec="black", linewidths=1.15 if i<3 else .94, clip_on=False, zorder=3)
        ax.plot([x,x], [lo,hi], lw=1.1, c="black", zorder=4)
        ax.hlines([lo,hi], x-6.5, x+6.5, color="black", lw=1.1, zorder=4)
        ax.hlines(mid,x-11.4,x+11.4,color="black",lw=3.4 if i<3 else 2.9,zorder=5)


def main():
    fig = plt.figure(figsize=(W/120, H/120))
    fig.text(12/W, 12/H, " ", fontsize=1, va="bottom")
    fig.text(1-12/W, 1-12/H, " ", fontsize=1, ha="right", va="top")
    fig.text(65/W, 1-70/H, "戊", va="center", fontsize=21, weight="bold")
    palette = colors()
    for index in range(4):
        draw_panel(fig, index, palette)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
