# -*- coding: utf-8 -*-
"""两项相对指标与单元数量的关系。点、拟合线及区间按原图估读。"""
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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in (0, 1, 3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.82, .35, .65])
    return ["#efb69e", "#99cae6", "#f8dea0"]


# 每组以相对数量的离散档位为键，保存同档位观测值，保留点间遮挡。
OBS = [
    [
        {0:[1.05],1:[1.16,1.06],2:[1.13,1.09],3:[1.12],5:[1.17,1.10],
         6:[1.14,1.16],8:[1.24],9:[1.19],11:[1.22,1.26,1.31,1.30]},
        {0:[.97,.99],1:[.98],2:[1.00,.98],3:[1.01],4:[1.02],5:[1.00],
         6:[1.02],7:[1.04],8:[1.06,1.03],9:[1.07,1.05],10:[1.05,1.08],
         11:[1.09],12:[1.07,1.08],13:[1.12,1.10],14:[1.09,1.10,1.12,1.15,1.18]},
        {0:[1.00,.94],1:[.93],2:[.92,.94,.90],3:[.92,.89],4:[.96],5:[.95],
         6:[1.00],8:[1.00],9:[1.03,.97],10:[1.04,1.01,1.00]}
    ],
    [
        {0:[.92,1.06,1.00],1:[.71,.99],2:[1.10,1.05],5:[1.27,1.23],
         6:[1.51,1.28],8:[1.45],9:[1.57],11:[1.80,1.78,1.73,1.66,1.61,1.56]},
        {0:[1.02,.96],1:[.99],2:[.95],3:[.89,.94],4:[.97],5:[1.01],
         6:[.91],7:[.88,.96],8:[.97],9:[1.02,1.06],10:[1.08,1.12],
         11:[1.09,1.16],12:[1.12,1.15,1.17],13:[1.25],14:[1.22,1.27,1.31,1.34]},
        {0:[1.00,.95,.99],2:[.85],3:[.89],4:[.92],5:[.92,.87],6:[.94],
         7:[.93],8:[.90],9:[.99,1.03,1.05],10:[1.00,1.03,1.08,1.14]}
    ]
]


def panel(fig, i, palette):
    ax = fig.add_axes([(153.5 + 264.25*i)/736,105/504,264.25/736,264.25/504])
    ax.set(xlim=(.5,1.9), ylim=(.5,1.9))
    ticks = [.5,.7,1.,1.3,1.6,1.9]
    labels = ["0","0.7","1.0","1.3","1.6","1.9"]
    ax.set_xticks(ticks if i else ticks[:-1],labels if i else labels[:-1])
    ax.set_yticks(ticks, labels if not i else [])
    ax.tick_params(direction="in", length=3.6, width=.64, pad=5, labelsize=11.6)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    for side in ax.spines.values():
        side.set_linewidth(.66)
    for shift in (.095,.106):
        for x,y in [(.5,.5+shift),(.5+shift,.5)]:
            ax.plot([x-.027,x+.027],[y-.027,y+.027], color="black",
                    lw=.78, clip_on=False, zorder=6)
    for group,color in zip(OBS[i],palette):
        xy = [(1+k/35.5,v) for k,vals in group.items() for v in vals]
        ax.scatter(*zip(*xy), s=28, facecolor=color, edgecolor="black", linewidth=.34)
    x = np.linspace(1,1.395,180)
    y = (0.977,0.907)[i] + (0.401,1.073)[i]*(x-1)
    width = np.hypot((.021,.039)[i], (x-1.155)*(.147,.274)[i])
    ax.fill_between(x,y-width,y+width, color="#cccccc", linewidth=0, zorder=2)
    ax.plot(x,y, color="black", lw=1.75, solid_capstyle="butt", zorder=3)
    ax.text(.615,1.868,("中期区域\n宽度","中期区域\n密度")[i],
            va="top",fontsize=11.4,linespacing=1.03)
    r, p, power = [("0.33","3.2","-10"),("0.37","1.3","-11")][i]
    for h,expr in zip((.775,.615),(f"$R^2 = {r}$",f"$P = {p} × 10^{{{power}}}$")):
        ax.text((1.12,1.18)[i],h-i*.026, expr, va="center", fontsize=11.6,
                math_fontfamily="dejavusans")


def main():
    fig = plt.figure(figsize=(736/120,504/120), dpi=240)
    palette = colors()
    for i in range(2):
        panel(fig,i,palette)
    for top,label in [(53,"系统一，实时观测"),(94,"解除通道限制后")]:
        strip = fig.add_axes([153.5/736,(504-top-36)/504,528/736,36/504],
                            facecolor="#e6e6e6", xticks=[], yticks=[])
        for side in strip.spines.values():
            side.set_linewidth(.66)
        strip.text(.5,.5,label,ha="center",va="center",fontsize=13.2)
    fig.text(79/736,1-50/504,"g",fontfamily="DejaVu Sans",fontweight="bold",fontsize=21,
             va="center",ha="center")
    fig.text(68/736,237/504,"区域相对宽度\n或相对密度", rotation=90,
             ha="center",va="center",fontsize=13.5)
    fig.text(417/736,51/504,"单元相对数量",ha="center",va="center",fontsize=13.5)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches=fig.bbox_inches, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
