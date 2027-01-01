# -*- coding: utf-8 -*-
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .85, 4))
    return ["#000000", "#3459A1", "#ED2535", "#C2C4C4"]


# Heights, upper error lengths and (horizontal offset, reading) estimated from the two panels.
panels = [
    (154.6, 412, 300, 100, "运行频率（次/分）",
     [(508, 12, [(0,562),(0,531),(-7,504),(-5,498),(-7,484),(0,492),(7,498),(4,490)]),
      (482, 12, [(7,496),(-3,506),(3,507),(-7,496),(7,472),(-7,475),(2,471),(-3,482),(-7,457)]),
      (471, 13, [(-4,519),(4,514),(-7,484),(-7,464),(0,472),(7,455),(0,446),(0,421)])],
     [(0,2,600,"*")]),
    (443.9, 413.1, 40, 10, "输出占比（%）",
     [(55, .6, [(-7,56),(0,55),(-7,53.4),(7,55),(6,53.7),(0,51.3),(1,54.3)]),
      (57.2, .8, [(0,60.4),(-6,56.5),(-3,54.6),(4,55.2),(-3,57.1),(7,57.4),(-7,58)]),
      (59, .9, [(0,52.7),(0,57),(7,60.1),(-7,60.3),(0,58.8),(0,60.5),(4,61.5),(-4,61.7)])],
     [(0,1,64.7,"*"),(0,2,69,"***")])
]


def draw():
    colors = _resolve_colors()
    scale = .6
    fig = plt.figure(figsize=(629*scale/72,462*scale/72))
    for j,(left,bottom,lo,step,title,groups,comparisons) in enumerate(panels):
        ax = fig.add_axes([left/629,(462-bottom)/462,127.5/629,287.2/462])
        ax.set(xlim=(0,127.5), ylim=(lo,lo+4*step), xticks=[], yticks=np.arange(lo,lo+5*step,step))
        ax.spines[["top","right"]].set_visible(False)
        for spine in ax.spines.values():
            spine.set_linewidth(.8)
        ax.tick_params(axis="y", width=.8,length=6.3,pad=8,labelsize=14.3)
        for tick in ax.get_yticklabels():
            tick.set_fontfamily("Arial")
        ax.set_ylabel(title, fontsize=13.5,labelpad=10)
        for i,(h,err,samples) in enumerate(groups):
            x=28.1+35.55*i
            ax.bar(x,h-lo,bottom=lo,width=25.6,color=colors[3],edgecolor="black",linewidth=.8)
            ax.plot([x,x],[h,h+err],color="black",lw=.8)
            ax.plot([x-7,x+7],[h+err]*2,color="black",lw=.8)
            dx,y=np.asarray(samples).T
            ax.scatter(x+dx,y,s=7.8**2,c=[colors[i]],edgecolors="black",linewidths=.8,zorder=4)
        for a,b,y,stars in comparisons:
            x0,x1=26.7+35.55*a,35.55*b+35.2
            if j:
                x0=24.5
                x1=66 if b==1 else 97.6
            ax.plot([x0,x1],[y,y],color="black",lw=.8)
            ax.vlines([x0,x1],y-.068*step,y+.068*step,color="black",lw=.8)
            ax.text((x0+x1)/2,y+.095*step,stars,ha="center",va="center",fontsize=17,fontfamily="Arial")
        fig.text((39+308*j)/629,1-47/462,("甲","乙")[j],fontsize=16,weight="heavy",va="center",color="#262829")
    # The rightmost key is visible without its caption in the supplied crop.
    for i,x in enumerate([236.8,387.2,581.2]):
        fig.add_artist(plt.Line2D([x/629],[1-82.3/462],marker="o",markersize=7.8,
                       markerfacecolor=colors[i],markeredgewidth=.8,markeredgecolor="black",transform=fig.transFigure))
        if i<2:
            fig.text((x+20)/629,1-82.3/462,["对照组","联合工况组"][i],fontsize=13.9,va="center")
    out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(.005,.005," ",fontsize=1)
    fig.text(.995,.995," ",fontsize=1,ha="right",va="top")
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

