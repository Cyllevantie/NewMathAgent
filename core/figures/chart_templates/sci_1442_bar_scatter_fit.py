# -*- coding: utf-8 -*-
"""三期双组对比。各点、均值、误差线与显著性标记均按参考图估读。"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 时间，均值，误差，比较线高度，标注，两组观测值（水平错位、每克计数）
panels = [
    (12, [5520, 2920], [1980, 760], 19800, "不显著",
     [([-18,0,0,0,0,18,18], [1500,16200,8600,4900,2370,3600,2150]),
      ([-18,-6,-6,0,6,6,18,18], [2750,4740,2210,580,5730,2240,3370,2070])]),
    (15, [9270, 2600], [2660, 700], 27700, "**",
     [([-10,-10,0,0,0,10,10], [4300,8060,24100,10000,6390,8100,4520]),
      ([-18,-12,-6,0,6,12,18], [2000,2670,1970,7310,1570,2170,1570])]),
    (18, [6190, 1950], [990, 580], 13700, "**",
     [([-18,-6,0,0,0,6,18], [4100,4930,10200,9000,6500,4300,4740]),
      ([-18,-11,-4,0,0,4,11,18], [1100,2010,1250,5000,3410,1580,960,1250])]),
]

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[0], pal[1 % len(pal)]]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.18, .82])
    return ["#000000", "#ff2000"]

def main():
    ink = colors()
    width, height = 981, 551
    fig = plt.figure(figsize=(width / 120, height / 120), dpi=120)
    fig.add_artist(Rectangle((12/width,12/height),1-24/width,1-24/height,transform=fig.transFigure,fc="white",ec="none",zorder=-10))
    def label(x, y, s, size=17, **kw):
        fig.text(x/width, 1-y/height, s, va="center", ha="center", fontsize=size, **kw)

    label(60,65,"K",37,fontfamily="Arial",weight="bold")
    label(103,284,"计数（个/克）",15.4,rotation=90)
    for left, (day, means, errors, level, sig, samples) in zip([210,492,774],panels):
        ax = fig.add_axes([left/width,146/height,164/width,247/height])
        ax.set(xlim=(0,164), ylim=(0,30000), xticks=[])
        ax.spines[["right","top"]].set_visible(False)
        ax.set_yticks(np.arange(0,30001,10000),labels=["0"]*4)
        ax.set_yticks(np.arange(0,30001,2500),minor=True)
        ax.tick_params(axis="y",which="both",length=6,width=.82,labelleft=False)
        ax.tick_params(axis="y",which="minor",length=3)
        label(left-23,404,"0",15.4,fontfamily="Arial")
        for tick in range(1,4):
            y = 405-247*tick/3
            label(left-52,y+4,f"{tick}×10",14.8,fontfamily="Arial")
            label(left-19,y-3,"4",9,fontfamily="Arial")
        label(left+81,109,f"第 {day} 天",16.6)
        for j, center in enumerate([47,117.5]):
            col = ink[j]
            ax.bar(center,means[j],width=46,facecolor="none",edgecolor=col,lw=.8)
            ax.errorbar(center,means[j],yerr=errors[j],fmt="none",ecolor=col,lw=.8,capsize=7.3,capthick=.8)
            dx, counts = samples[j]
            ax.scatter(center+np.array(dx),counts,s=37,facecolors="white",edgecolors=col,lw=.77,zorder=4)
        ax.plot([47,117.5],[level,level],c="black",lw=.85)
        ax.text(82,level+(1040 if day==12 else 230),sig,ha="center",va="bottom",fontsize=12.2 if day==12 else 13.5,
                fontweight="normal" if day==12 else "bold")
    for i, x in enumerate([304,608]):
        fig.add_artist(Rectangle((x/width,51/height),28/width,28/height,transform=fig.transFigure,
                                facecolor=["white","#fff5e6"][i],edgecolor=ink[i],lw=.8))
        label(x+60,484,"模块",16)
        label(x+96,497,"甲",9.7)
        label(x+148,484,"+7千位",15.3)
        label(x+233,476,["常规/常规","缺失/缺失"][i],9.5)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0.1,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

