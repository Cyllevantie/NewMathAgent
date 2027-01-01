# -*- coding: utf-8 -*-
"""双面板分布对比。样本值和抖动位置由图估读，显著性沿用原标注。"""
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

W, H = 858, 674
PT = 0.6
INK = "#231F20"
# 各组样本从高到低排列，第二列为相对组中心的水平偏移。
SAMPLES = [
    [
        ([21150,20550,20100,19500,19200,18050,17900,17600,17600,16600,14750,13900],
         [6,-7,6,-19,-7,-19,-7,6,19,0,0,0]),
        ([33150,29000,25900,25450,24800,24500,23700,22300,22100,20000,19200,18900,18300,17700,16500],
         [0,0,-13,0,-13,0,0,-7,7,0,0,-13,13,0,0]),
        ([23400,22400,21100,21000,19500,19400,18000,17100,16800,16600,16400,15600,14400,13800,13000],
         [0,0,-7,7,-7,7,-7,-7,19,7,-19,0,-7,7,0]),
    ],
    [
        ([4460,4360,4030,3890,3870,3570,3330],[13,0,0,-13,13,0,0]),
        ([6290,5350,5260,5050,4990,4610,3900],[0,7,-7,7,-7,0,0]),
        ([5170,4680,4350,4330,4300,3830,3210],[0,0,0,-13,13,0,0]),
    ]
]
# 三条水平分位线的位置由原图估读。
LEVELS = [
    [(18000,18000,18000),(18900,22300,25500),(15600,17100,21000)],
    [(3890,3890,3890),(4600,5050,5450),(4350,4350,4690)]
]


def group_colors():
    # 边线、内部填色和点标记
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
    elif os.getenv("NMA_FIG_CMAP"):
        pal = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.2,.9,3))
    else:
        return [("#9FA3A6","#FFFFFF","#CDCDCC"),("#3D2B84","#E1D7E3","#B6A1BD"),
                ("#252F8E","#E8EBF4","#929BCC")]
    result = []
    for k in range(3):
        c = np.array(matplotlib.colors.to_rgb(pal[k % len(pal)]))
        result.append((.79*c, .28*c+.72, c))
    return result


def distribution(ax, center, panel, group, colors):
    samples, jitter = SAMPLES[panel][group]
    edge, fill, dot = colors[group]
    if panel and not any(os.getenv(k) for k in ("NMA_FIG_PALETTE","NMA_FIG_CUSTOM_COLORS","NMA_FIG_CMAP")):
        edge, fill, dot = [("#999FA1","#FFFFFF","#D2D3D4"),("#3C3084","#DCD1DC","#ACA0BD"),
                           ("#1D3472","#DFE8EC","#869AC9")][group]
    # 高斯核密度，按每组峰值归一化。
    sigma = [[740, 1210, 963], [123, 194, 185]][panel][group]
    y = np.linspace(min(samples)-3.35*sigma, max(samples)+3.35*sigma, 500)
    density = np.exp(-.5*((y[:,None]-samples)/sigma)**2).sum(axis=1)
    width = 20.8*density/density.max()
    ax.fill_betweenx(y, center-width, center+width, facecolor=fill, edgecolor=edge, linewidth=2.25*PT)
    for level in sorted(set(LEVELS[panel][group])):
        r = np.interp(level, y, width)
        ax.plot([center-r,center+r], [level]*2, color=INK, lw=1.5*PT, solid_capstyle="butt")
    ax.scatter(center+np.array(jitter), samples, s=(9*PT)**2, color=dot, edgecolors="none", zorder=4)


def main():
    fig = plt.figure(figsize=(W*PT/72,H*PT/72))
    fig.text(.018,.977," ",fontsize=1)
    fig.text(.982,.023," ",fontsize=1)
    colors = group_colors()
    for p, left in enumerate([183.8,590.1]):
        scale = [40000,8000][p]
        ax = fig.add_axes([left/W,170.1/H,227.6/W,338.8/H])
        ax.set_xlim(0,227.6)
        ax.set_ylim(0,scale)
        ax.spines[["right","top"]].set_visible(False)
        for sp in ax.spines.values():
            sp.set_color(INK)
            sp.set_linewidth(1.25*PT)
        ax.tick_params(length=10.3*PT, width=1.15*PT, colors=INK, pad=10.5*PT, labelsize=21.6*PT)
        ticks = np.arange(5)*scale//4
        ax.set_yticks(ticks, [f"{v:,}" for v in ticks], fontfamily="DejaVu Sans")
        centers = [45.3,113,180.5]
        ax.set_xticks(centers, [""]*3)
        # 沿同一条斜基线排列组别、加号和处理名。
        angle = np.deg2rad(42)
        for center, stage, treatment in zip(centers, ["初期","后期","后期"], ["对照","对照","干预"]):
            for word, distance in [(treatment,24), ("+",67), (stage,110)]:
                fig.text((left+center+4-distance*np.cos(angle))/W, 1-(531+distance*np.sin(angle))/H,
                             word, rotation=42, fontsize=20.5*PT, color=INK, ha="center", va="center")
        for g, center in enumerate(centers):
            distribution(ax, center, p, g, colors)
        fig.text([53,474][p]/W,1-334/H,["指标甲曲线下面积","指标乙曲线下面积"][p],
                 ha="center", va="center", rotation=90, fontsize=23*PT, color=INK)
        fig.text([45.7,469][p]/W,1-60/H,["i","j"][p],fontfamily="DejaVu Sans",weight="bold",
                 ha="center", va="center", fontsize=39*PT, color=INK)
        for x,y,label in [[(255,169.4,"0.0030"),(332.6,134.5,"0.0010")],
                          [(662,182.3,"0.0044"),(740.5,136.9,"0.0423")]][p]:
            fig.add_artist(plt.Line2D([(x-36.4)/W,(x+36.4)/W], [1-y/H]*2, transform=fig.transFigure,
                                      color=INK,lw=1.1*PT, solid_capstyle="butt"))
            fig.text(x/W, 1-(y-15.5)/H, "$P$ = "+label, ha="center", va="center", color=INK, fontsize=21.5*PT, fontfamily="DejaVu Sans")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()


