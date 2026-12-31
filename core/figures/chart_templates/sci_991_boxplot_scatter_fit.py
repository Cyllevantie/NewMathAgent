# -*- coding: utf-8 -*-
"""两项指标的分组分布。散点与分位数为图上估读，显著性沿用图示。"""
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(2)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(.2), cmap(.8)]
    return ["#7b7b7b", "#ff8b00"]


# 下须、下四分位、中位数、上四分位、上须，以及观测值和横向抖动量
groups = [
    ([14, 21.9, 36.2, 54.7, 67.6],
     [14,17.4,17.7,19.7,20.2,21.3,23.1,23.5,26,32,35.9,36.5,45.6,47.9,49.8,51.3,54.1,54.6,56.3,57.1,63.9,67.2,67.6],
     [5,6,1,3,-4,1,2,-2,-2,-3,4,4,-3,-7,-6,1,2,5,-2,4,2,-2,5]),
    ([1.7, 6.9, 12.9, 18.9, 21.6],
     [1.7,5,7.4,8.5,17.4,18.1,21.6,41.1],
     [4,-5,-2,-1,-3,1,4,5]),
    ([0,0,0.45,2.1,3.45],
     [0,0,.1,.2,.4,.5,.8,1,1.4,1.8,2.2,3.45,7,18,22.1,52.4,56.9],
     [4,7,-2,0,-4,3,-7,6,1,-2,1,-4,3,-1,1,-6,6]),
    ([0,0,10.2,19.3,22.9],
     [0,0,.4,3.1,17.6,18.4,22.9,66.7],
     [6,-3,-1,0,2,-2,-4,-6])
]


def main():
    fig = plt.figure(figsize=(4.11,4.91))
    # 导出裁白时保留原版四边留白，外缘各预留 0.1 英寸。
    fig.add_artist(plt.Rectangle((10/411,10/491),391/411,471/491,
                                 transform=fig.transFigure,fc="white",ec="none",zorder=-1))
    ax = fig.add_axes([128/411,108/491,242/411,330/491])
    ax.set(xlim=(0,242),ylim=(-3.75,115.8))
    ax.spines[["top","right"]].set_visible(False)
    for key in ["left","bottom"]:
        ax.spines[key].set_linewidth(1)
    positions = [32,88,152.5,209]
    ax.set_yticks(np.arange(0,101,20))
    ax.set_xticks(positions, ["对照组","处理组"]*2, rotation=45, ha="right", rotation_mode="anchor")
    ax.tick_params(length=7.5, width=1, labelsize=14, pad=5)
    ax.tick_params(axis="x", pad=1)
    for t in ax.get_yticklabels():
        t.set_fontfamily("Arial")
        t.set_fontsize(15.3)
    ax.set_ylabel("各区域内的目标占比（%）",fontsize=13.6,labelpad=10)
    palette = colors()
    for i,(x,(summary,obs,offset)) in enumerate(zip(positions,groups)):
        color = palette[i%2]
        info = dict(zip(["whislo","q1","med","q3","whishi"],summary))
        line = dict(color=color,lw=1.65,solid_capstyle="butt")
        ax.bxp([info],positions=[x],widths=45,capwidths=25,manage_ticks=False,
               showfliers=False,boxprops=line,whiskerprops=line,capprops=line,medianprops=line)
        ax.scatter(x+np.array(offset),obs,s=43,c=[color],alpha=.78,edgecolors="none",zorder=3)
    for x,title,annotation in [(59.5,"指标甲",r"$P$ = 0.005"), (178.5,"指标乙","不显著")]:
        ax.text(x,117.3,title,ha="center",va="center",fontsize=14.2,clip_on=False)
        ax.plot([x-33,x+33],[75.8]*2,lw=1.7,color="black",solid_capstyle="round")
        ax.text(x,81.6,annotation,ha="center",va="center",fontsize=14.3)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

