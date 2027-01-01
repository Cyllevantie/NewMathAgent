# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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
    base = ["#7e1416", "#aed8e6", "#b2abd5", "#2a2d7c"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12, .85, 4))
    return base


# 由参考图的对数刻度估读，密集交叉处的配对为近似值。
PAIRS = [
    [(246,69),(134,65),(103,76),(100,34),(37,69),(36,82),(29,44),(29,8),
     (25,20),(23,77),(16,27),(15,69),(15,44),(15,29),(14,66),(14,44),
     (12,82),(11,69),(11,12),(11,8),(10,75),(9,39),(8,14),(7,75),(7,35),
     (6,71),(5,81),(5,61),(5,30),(5,8),(4,28),(1,8),(1,70)],
    [(329,85),(237,116),(80,99),(72,178),(68,178),(64,149),(59,129),
     (51,146),(38,93),(34,152),(34,117),(32,121),(25,88),(23,198),
     (22,184),(22,132),(21,174),(21,159),(20,149),(20,88),(18,98),
     (16,97),(16,121),(9,122),(9,110),(5,176),(4,141),(3,86)],
    [(397,315),(340,210),(279,596),(239,443),(156,419),(146,1376),
     (99,295),(78,776),(75,231),(73,242),(63,333),(63,2692),(48,352),
     (44,438),(43,384),(40,424),(28,217),(26,212),(25,279),(19,301),
     (18,210),(17,279),(16,301),(14,237),(9,1792),(8,380),(7,386),
     (6,1104),(3,238)]
]
# 下须、下四分位数、中位数、上四分位数、上须及离群点，独立估读。
BOXES = [
    [(4,7,12,25,134,[1,246]), (8,27,44,70,82,[])],
    [(3,16,22,51,237,[329]), (85,97,120,147,199,[])],
    [(3,14,33,75,397,[]), (207,267,300,435,776,[1104,1376,1792,2692])]
]


def draw():
    fig = plt.figure(figsize=(9.8, 11.1))
    colors = _resolve_colors()
    ink = "#333333"
    for i, title in enumerate(["低", "中", "高"]):
        x = 176.3 + i * 256.6
        ax = fig.add_axes([x/980, 148.3/1110, 242.7/980, 790.2/1110])
        ax.set_xlim(-.6,1.6)
        ax.set_yscale("log")
        ax.set_ylim(10**(-35.8/209.3),10**(754.4/209.3))
        ax.set_xticks([0,1],["基准组","测试组"])
        ax.set_yticks([10,100,1000],[r"$10^{1}$",r"$10^{2}$",r"$10^{3}$"])
        ax.minorticks_off()
        ax.tick_params(length=5, width=2, pad=2, colors="#4d4d4d",labelsize=23)
        ax.tick_params(axis="y", left=i==0, labelleft=i==0,labelsize=26)
        for tick in ax.get_yticklabels():
            tick.set_math_fontfamily("dejavusans")
        ax.spines[["top","right"]].set_visible(False)
        ax.spines["left"].set_visible(i==0)
        ax.spines[["left","bottom"]].set_linewidth(2.1)
        ax.add_patch(Rectangle((.003,1.0005),.994,.0685,transform=ax.transAxes,
                               fill=False,linewidth=1.1,clip_on=False))
        ax.text(.5,1.035,title,transform=ax.transAxes,ha="center",va="center",
                color="#191919",fontsize=24)
        ax.text([.48,.445,.46][i],.911,"****",transform=ax.transAxes,
                fontsize=28,ha="center",va="center",fontfamily="DejaVu Sans")
        for j,(low,q1,med,q3,high,dots) in enumerate(BOXES[i]):
            ax.plot([j,j],[low,high],lw=2.1,color=ink,zorder=1,solid_capstyle="butt")
            ax.add_patch(Rectangle((j-.375,q1),.75,q3-q1,edgecolor=ink,
                                   facecolor=colors[i+1 if j else 0],lw=2.1,zorder=2))
            ax.plot([j-.375,j+.375],[med,med],color=ink,lw=2.1,zorder=3,
                    solid_capstyle="butt")
            ax.scatter([j]*len(dots),dots,s=88,color=ink,linewidths=0,zorder=3)
        ax.plot([0,1],np.array(PAIRS[i]).T,color="#d2d2d2",
                lw=2.05,solid_capstyle="butt",zorder=4)
    fig.text(.045,.938,"己",fontsize=38,weight="bold",va="center")
    fig.text(.073,.5,"目标信号最大计数（全量采集）",rotation=90,
             ha="center",va="center",fontsize=32)
    fig.text(.56,.066,"配对采集样本类型",ha="center",va="center",fontsize=30)
    fig.text(0,0," ",fontsize=1,ha="left",va="bottom")
    fig.text(1,1," ",fontsize=1,ha="right",va="top")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

