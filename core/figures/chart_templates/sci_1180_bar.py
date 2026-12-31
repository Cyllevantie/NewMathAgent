# -*- coding: utf-8 -*-
"""双面板反应时。左图按图估读，右图密集区域按分布模拟，非原始数据。"""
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
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.25, .65, .5, .85])
    return ["#FEC458", "#5247FE", "#FFECAE", "#95A3FF"]


# 左侧两组样本的横向错位和反应时（秒）
samples = [
    [(-6,3.46),(-2,3.12),(4,2.93),(4,2.82),(-5,2.79),(7,2.40),
     (2,2.32),(-8,2.27),(-3,2.24),(1,2.20),(1,2.13),(-5,2.12),
     (-6,2.03),(-2,1.97),(2,1.94),(0,1.91),(6,1.83),(-7,1.78),
     (-2,1.73),(4,1.70),(2,1.63),(-3,1.56),(6,1.55),(-2,1.51),
     (-7,1.45),(6,1.47),(0,1.40),(5,1.36),(-7,1.27),(-3,1.22),
     (2,1.18),(7,1.20),(6,1.12),(-6,1.09),(3,1.04),(-3,.99),(-3,.91),(-5,.78)],
    [(5,4.18),(-2,3.55),(-7,3.10),(-1,3.04),(-7,2.93),(-7,2.87),
     (-3,2.78),(0,2.64),(6,2.45),(3,2.33),(-2,2.25),(3,2.23),
     (7,2.17),(0,2.15),(-6,2.12),(0,2.06),(7,1.99),(-7,1.96),
     (2,1.90),(-7,1.80),(2,1.82),(6,1.70),(0,1.59),(4,1.57),
     (-4,1.50),(5,1.47),(-7,1.42),(-6,1.36),(0,1.35),(4,1.33),
     (-6,1.29),(-2,1.25),(-6,1.22),(2,1.18),(7,1.16),(-4,1.06),(-5,1.00)]
]


def dense_points(rng, group):
    # 保留可辨识的尾部观测，重建遮挡严重的主体。
    tails = [[(.09,8),(.22,-7),(.21,6),(3.02,4),(3.08,-2),(3.29,-3),
              (3.51,-4),(3.73,-1),(3.95,-2),(4.32,2)],
             [(.08,7),(.17,-6),(.30,8),(3.35,0),(3.36,-7),(3.46,4),
              (3.52,5),(3.58,4),(3.69,6),(3.99,1)]][group]
    y = rng.gamma(5.4, [.254,.266][group], 820)
    y = y[(y > .26) & (y < [2.9,3.28][group])]
    x = rng.uniform(-7.8,7.8,len(y))
    ty, tx = np.array(tails).T
    return np.r_[x,tx], np.r_[y,ty]


def draw():
    fig = plt.figure(figsize=(6.67,5.34), dpi=100)
    fig.text(39/667,1-53/534,"d",weight="black",family="DejaVu Sans",
             fontsize=22,va="center")
    rng = np.random.default_rng(8712)
    palette = colors()
    for i, left in enumerate([120,428.4]):
        ax = fig.add_axes([left/667,74/534,198.5/667,370/534])
        ax.set(xlim=(0,198.5),ylim=(0,370/84),yticks=range(5))
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_linewidth(.93)
        ax.spines["bottom"].set_zorder(0)
        ax.tick_params(axis="y",direction="in",length=6.2,width=.93,pad=9.5,labelsize=18)
        for label in ax.get_yticklabels():
            label.set_fontfamily("Arial")
        ax.set_ylabel("反应时间（秒）",fontsize=16.5)
        ax.yaxis.set_label_coords(-.295,.5)
        ax.set_title(["信号测量","行为测量"][i],fontsize=16.5,pad=11)
        centers = np.array([59.7,138.4])
        ax.set_xticks(centers,["甲","乙"])
        ax.tick_params(axis="x",length=0,pad=7,labelsize=16)
        means = [[1.725,1.912],[1.37,1.44]][i]
        errors = [[.076,.09],[.026,.024]][i]
        ax.bar(centers,means,width=59.2,color=palette[:2],linewidth=0)
        for j, center in enumerate(centers):
            dx, y = dense_points(rng,j) if i else np.array(samples[j]).T
            ax.scatter(center+dx,y,s=49,color=palette[2+j],linewidths=0,zorder=3)
        ax.errorbar(centers,means,yerr=errors,fmt="none",ecolor="black",
                    elinewidth=2,capsize=5.4,capthick=2,zorder=4)
        ax.plot(np.array([55.5,55.5,132.8,132.8]) - 7*i,[3.16,3.365,3.365,3.16],lw=1,color="black")
        ax.text(92-6*i,3.43,"***",family="DejaVu Sans",fontsize=16.5,
                ha="center",va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(10/667,10/534," ",fontsize=1,va="bottom")
    fig.text(657/667,524/534," ",fontsize=1,ha="right",va="top")
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

