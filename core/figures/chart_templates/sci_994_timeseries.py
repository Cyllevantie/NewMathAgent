# -*- coding: utf-8 -*-
"""两项归一化响应的时间序列，取值据示意图估读。"""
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
        return cmap(.25), cmap(.86)
    return "#000000", "#ff480c"


# 每组数据依次为主序列均值、半带宽、对比序列均值、半带宽。
PANELS = [
    ([0,4.90,4.38,6.18,5.34,6.57,3.77,2.09,2.09,1.31,2.05,.70,1.22],
     [0,.96,1.42,1.96,1.21,1.94,.89,.86,.18,.24,.41,.17,.25],
     [0,3.65,4.60,1.62,1.30,1.29,.99,.66,.82,.81,.39,.30,.24],
     [0,1.11,1.38,.37,.07,.06,.07,.12,.15,.10,.03,.03,.02]),
    ([0,10.66,13.32,10.36,12.06,15.93,6.68,8.39,7.87,8.22,5.49,3.16,2.30],
     [0,1.15,4.70,2.20,1.98,1.14,2.11,.77,.82,.45,2.07,1.32,.82],
     [0,7.34,6.91,2.19,.86,1,.79,.65,.59,.54,.35,.30,.26],
     [0,.95,.98,.33,.25,.29,.17,.11,.07,.04,.04,.02,.02]),
    ([0,.065,.25,.47,1.26,1.46,2.25,1.56,1.93,2.52,2.04,.89,.68],
     [0,.008,.018,.03,.095,.075,.125,.065,.30,.52,.09,.045,.07],
     [0,.006,.05,.115,.164,.14,.245,.214,.232,.212,.15,.062,.012],
     [0,.002,.005,.009,.01,.013,.017,.01,.011,.012,.008,.006,.002]),
    ([0,.19,.54,1.65,3.19,3.51,3.94,4.22,2.26,3.08,3.24,1.93,1.10],
     [0,.008,.028,.075,.88,.41,.41,.18,.17,0,.96,.25,.17],
     [0,.036,.42,1.08,.34,.25,.133,.085,.068,.051,.037,.037,.017],
     [0,.005,.04,.12,.125,.055,.015,.008,.006,.005,.004,.004,.003])
]


def main():
    width, height = 1009, 523
    pt = .6
    fig = plt.figure(figsize=(width/120, height/120), dpi=120)
    fig.add_artist(plt.Rectangle((0,0), 1,1, transform=fig.transFigure,
                                 facecolor="none", edgecolor="none"))
    colors = _resolve_colors()
    for i, (offset, data) in enumerate(zip([141.7,337.8,605.4,800.8], PANELS)):
        top = 20 if i < 2 else 5
        ax = fig.add_axes([offset/width, (height-395.2)/height, 152.9/width, 305.7/height])
        ax.set(xlim=(0,12), ylim=(0,top), xticks=[0,4,8,12])
        ax.set_yticks(np.linspace(0,top,4 if i==3 else (5 if i<2 else 6)))
        ax.spines[["right","top"]].set_visible(False)
        ax.spines[["left","bottom"]].set_linewidth(1.35*pt)
        ax.tick_params(length=10.8*pt, width=1.05*pt, pad=7.8*pt, labelsize=25*pt,
                       labelleft=i%2==0)
        for label in ax.get_xticklabels()+ax.get_yticklabels():
            label.set_fontfamily("Arial")
        ax.set_xlabel("时间（小时）", fontsize=22*pt, labelpad=10*pt)
        if i%2 == 0:
            exp = 1 if i == 0 else 2
            ax.set_ylabel("相对基准的变化倍数 " + rf"($\times 10^{{{exp}}}$)",
                          fontsize=22*pt, labelpad=8*pt)
        ax.text(.5,.999,("工况甲","工况乙")[i%2], ha="center", va="center",
                transform=ax.transAxes, fontsize=22*pt)
        x = np.arange(13)
        for n in [1,0]:
            avg, err = np.array(data[n*2:n*2+2])
            ax.fill_between(x, avg-err, avg+err, color=colors[n], alpha=.2 if not n else .18, lw=0)
            ax.plot(x, avg, color=colors[n], lw=1.85*pt, solid_capstyle="butt",
                    solid_joinstyle="round", zorder=3-n)
    for center, title in [(319.5,"指标一响应"),(782.5,"指标二初始响应")]:
        fig.text(center/width,1-52/height,title, ha="center",va="center",fontsize=22*pt)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
