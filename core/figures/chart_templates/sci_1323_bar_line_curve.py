# -*- coding: utf-8 -*-
"""分组响应比例与三种工况下的信号趋势。数值按原图近似重建。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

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

W, H = 1559, 708


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.05, .48, .88])
    return ["black", "#ff2b78", "#008f91"]


def axes(fig, left, top, right, bottom, xticks, yticks):
    ax = fig.add_axes([left/W, 1-bottom/H, (right-left)/W, (bottom-top)/H])
    ax.spines[["top", "right"]].set_visible(False)
    for s in ax.spines.values():
        s.set_linewidth(.65)
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    ax.set_ylim(yticks[0], yticks[-1])
    ax.tick_params(length=7.6, width=.65, pad=5.5, labelsize=14.4)
    return ax


def proportions(fig, colors):
    ax = axes(fig, 184.5, 178.5, 366.5, 481.5, range(3), range(0,41,10))
    ax.set_xlim(-.66, 2.68)
    ax.set_xticklabels(["对照", "增强", "常规"], rotation=63,
                       ha="right", rotation_mode="anchor", fontsize=11.6)
    ax.set_ylabel("响应样本占总样本的比例 (%)", fontsize=13.5, labelpad=10)
    samples = [[.2,.33,.28,.24,.18,.28,.21,.25,.17],
               [19,19.35,20,23.85,25.75,25.9,28.55,29.7,30.1],
               [.20,.31,.36,.29,.23,.25,.22,.19,.21]]
    offsets = [-.22,.22,0,0,-.11,.11,0,-.22,.22]
    for i, (ys, c) in enumerate(zip(samples, colors)):
        x = offsets if i == 1 else np.linspace(-.22,.22,len(ys))
        ax.bar(i, np.mean(ys), width=.67, color=c, alpha=.49, clip_on=False)
        ax.errorbar(i, np.mean(ys), yerr=np.std(ys, ddof=1), fmt="none",
                    color=c, lw=1.15, capsize=5, capthick=1.15)
        ax.scatter(i + np.array(x), ys, s=20, color=c, edgecolors="none",
                   clip_on=False, zorder=4)
    for lo, hi, y, label in [(0,2,39.85,"无显著差异"),(0,.78,33,"****"),(1.22,2,33.1,"****")]:
        ax.plot([lo,hi],[y,y], lw=.65, color="black")
        ax.text((lo+hi)/2, y+.66 if lo==0 and hi==2 else y+.15, label,
                ha="center", va="bottom", fontsize=11 if hi==2 and lo==0 else 14)


def trends(fig, colors):
    # 按对照、增强、常规三组排列，每列对应连续五次观测。
    values = [
        [[2.57,3.30,4.21,4.17,4.05],[2.12,5.24,6.64,8.11,7.89],[2.23,3.24,4.25,4.12,4.17]],
        [[2.59,3.10,3.28,3.10,3.04],[2.28,3.50,5.49,6.27,6.44],[2.45,3.15,3.35,2.91,3.08]],
        [[1.56,2.21,1.76,1.62,1.4],[1.51,1.93,3.74,4.2,4.09],[1.44,2.15,1.70,1.74,1.30]],
    ]
    errors = [
        [[.08]*5,[.24,.12,.06,.04,.05],[.08]*5],
        [[.08]*5,[.29,.09,.08,.05,.05],[.07]*5],
        [[.24,.08,.15,.27,.17],[.16,.16,.07,.21,.08],[.21,.08,.35,.22,.10]],
    ]
    markers = ["o","s","^"]
    for k, (left,right,top,maximum) in enumerate([(521.4,704,175.6,9),(894,1075,177.6,7),(1244.6,1427,175.6,5)]):
        ax = axes(fig,left,top,right,479.1,range(5),range(1,maximum+1))
        ax.set_xlim(0,4)
        for i in (2,1,0):
            ax.errorbar(range(5), values[k][i], yerr=errors[k][i],
                        color=colors[i], marker=markers[i], ms=9.4, mew=0,
                        lw=1.1, clip_on=False, zorder=5-i)
            for j,(v,e) in enumerate(zip(values[k][i], errors[k][i])):
                if e > .13:
                    ax.hlines([v-e,v+e],j-.22,j+.22, colors=colors[i],
                              lw=1.05, clip_on=False, zorder=5-i)
        ax.set_ylabel(r"$\log_{10}$[归一化信号强度 (单位量$^{-1}$)]", fontsize=13.6, labelpad=4)
        ax.set_xlabel(["工况一启动后\n经过的监测时间\n（天）","工况二启动后\n经过的监测时间\n（天）","工况三启动后\n经过的监测时间\n（天）"][k],
                      linespacing=1.04, fontsize=13.5, labelpad=6)
    handles = [Line2D([],[],color=c, marker=m, lw=1.1,ms=9.4,mew=0) for c,m in zip(colors,markers)]
    fig.legend(handles,["基准对照组","信号增强处理组","常规处理组"], ncol=3,
               loc="center", bbox_to_anchor=(946/W,1-90/H), frameon=False,
               fontsize=13.6, handlelength=2.45, columnspacing=1.8, handletextpad=.45)


def main():
    fig = plt.figure(figsize=(W/144,H/144))
    colors = _resolve_colors()
    for x,label in [(64,"e"),(419,"f")]:
        fig.text(x/W,1-89/H,label,fontsize=16,weight="bold",fontfamily="DejaVu Sans")
    proportions(fig, colors)
    trends(fig, colors)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(.015,.035," ",fontsize=1)
    fig.text(.985,.965," ",fontsize=1)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", 
                pad_inches=.1, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()


