# -*- coding: utf-8 -*-
"""多类指标的差异分布。点群为按参考分布估读的模拟数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def _resolve_colors():
    colors = ["#0000ff", "#808080", "#ff0000", "#cfe8ff", "#8acfc8", "#ffcc66"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06, .94, 6))
    return colors


def cloud(rng):
    x = rng.normal(0, .66, 22000)
    y = (.19 * np.abs(x) + .34*x*x) * (1 + rng.exponential(1.32, x.size))
    keep = (y < (3.7*x*x + .18)) & (y <= 1.3) | ((np.abs(x) <= 1) & (y < 4.15*x*x+.12))
    yield 1, x[keep], y[keep]
    for side, group in [(-1, 0), (1, 2)]:
        y = 1.3 + rng.gamma(1.11, 2.02, 3650 if side == -1 else 3100)
        hi = np.interp(y, [1.3, 2.5, 5, 7.5, 10], [1.67, 2.22, 2.98, 3.51, 3.96])
        lo = np.maximum(1., np.sqrt(y/4.25))
        x = lo + (hi-lo) * rng.beta(1.85, 2.45 if side < 0 else 2.55, y.size)
        keep = (y < 10)
        yield group, side*x[keep], y[keep]
    x = np.r_[rng.uniform(1.6,3.48,340),rng.uniform(3.48,3.89,23)]
    yield 2, x, x*2.12 - 1 + rng.normal(0,.044,x.size)


# 组别、重点观测点及标注框中心。位置按参考画布估读。
labels = [
 (0,668,117,639,91),(0,670,149,700,177),(0,677,217,801,224),
 (1,664,249,617,225),(1,686,255,733,273),(1,637,368,597,327),
 (1,652,348,682,322),(0,738,353,775,323),(0,630,396,580,376),
 (0,637,400,687,372),(0,696,396,797,377),(0,621,412,479,376),
 (3,618,436,555,425),(0,650,428,658,425),(0,698,419,743,425),
 (1,614,499,465,474),(0,633,447,560,474),(2,630,515,644,474),
 (2,680,445,742,474),(1,592,512,526,523),(1,596,515,531,572),
 (0,604,526,626,546),(2,674,456,742,523),(2,660,522,797,572),
 (2,650,567,681,594),(0,587,552,571,621),(3,667,543,735,643)
]


def main():
    colors = _resolve_colors()
    fills = ["white", *colors[3:]]
    fig = plt.figure(figsize=(11.86,8.17), dpi=100)
    ax = fig.add_axes([153/1186,130/817,701/1186,629/817])
    ax.set(xlim=(-4.4,4.4),ylim=(-.5,10.5), xticks=[-4,-2,0,2,4],
           yticks=[0,2.5,5,7.5,10], yticklabels=["0","2.5","5.0","7.5","10.0"])
    ax.tick_params(length=6, pad=7, labelsize=16, width=.9)
    ax.set_xlabel(r"$\log_2$[变化倍数（实验组/对照组）]",fontsize=16.2,labelpad=5)
    ax.set_ylabel(r"$-\log_{10}$（校正后 $P$ 值）",fontsize=16.2,labelpad=4)
    for group,x,y in cloud(np.random.default_rng(8754)):
        ax.scatter(x,y,s=35,c=[colors[group]],alpha=.8,linewidths=.32)
    style = dict(color='black',linewidth=2,linestyle=(0,(4,3,1,3)),zorder=3)
    ax.axhline(1.3,**style)
    for xx in [-1,1]:
        ax.axvline(xx,**style)
    layer = fig.add_axes([0,0,1,1],frameon=False)
    layer.set(xlim=(0,1186),ylim=(817,0))
    layer.set_axis_off()
    layer.add_patch(Rectangle((0,0),1186,817,facecolor="none",edgecolor="none"))
    layer.text(49,70,"g",fontsize=28,weight="black",fontfamily="DejaVu Sans")

    def box(x,y,value,category):
        layer.text(x,y,value,fontsize=12.9,ha="center",va="center",zorder=5,
                   bbox=dict(boxstyle="round,pad=0.15",lw=1,fc=fills[category],ec="black"))

    for i,(group,x,y,tx,ty) in enumerate(labels,1):
        layer.plot([x,tx],[y,ty],color="black",lw=.95)
        layer.scatter(x,y,s=70,facecolors=[colors[2]],edgecolors="black",lw=1,zorder=4)
        box(tx,ty,f"指标{i:02}",group)
    for j,title in enumerate(["基础信号类指标","预处理阶段相关指标","信号整合类指标","关联调节类长周期指标"]):
        y=285+27.3*j
        box(882,y,"甲",j)
        layer.text(904,y,title,fontsize=13,va="center")
    for j,title in enumerate(["下降","无显著差异","上升"]):
        y=414+28*j
        layer.scatter(877,y,s=42,color=[colors[j]],alpha=.42 if j==1 else .8,linewidths=0)
        layer.text(893,y,title,fontsize=13,va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

