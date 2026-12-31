# -*- coding: utf-8 -*-
"""两阶段信号分布与配对变化。散点、轮廓及配对均从图中估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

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
        palette = list(get_palette("auto"))
        return palette[0], palette[1 % len(palette)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.16, 0.8])
    return "#0735ff", "#ff3bfa"


# 半宽控制点、分位线高度、分列散点（横向偏移及纵坐标）
profiles = [
    ([(366,28),(381,40),(401,50),(427,45),(444,46),(477,30),
      (498,31),(538,7),(552,8),(583,16),(594,15)],
     [401,444,494],
     [(-47,[366,400,411,451]),(-23.5,[370,397,440,453,489,507]),
      (0,[372,403,414,425,446,458,487,499,514,556,579]),
      (23.5,[370,387,405,444,481,507]),(47,[393,410,438,452]),
      (-12,[594]),(12,[593])]),
    ([(285,8),(302,13),(334,27),(353,28),(385,50),(415,36),(466,32),
      (489,24),(535,4),(575,8),(600,11)],
     [377,405,463],
     [(-47,[383]),(-28.5,[378,425,456,482]),(-9.5,[336,376,405,432,463,489,600]),
      (0,[285,311,353,443,510,558]),(9.5,[326,340,378,389,403,427,464,488,593]),
      (28.5,[330,382,395,416,455]),(47,[378])])
]

# 两列分别为同一样本在前、后阶段的估读高度
pairs = [
    [(264,155),(271,342),(291,241),(300,271),(313,285),(321,217),
     (324,366),(360,366),(370,285),(378,345),(380,384),(386,278),
     (451,352),(460,418),(517,427),(548,521)],
    [(269,230),(270,294),(305,222),(310,382),(317,192),(328,247),
     (343,277),(361,565),(367,285),(379,331),(417,395),(424,426),
     (428,211),(441,287),(451,316),(567,455),(567,575)]
]


def violin(ax, center, profile, color):
    nodes, levels, columns = profile
    heights, widths = np.array(nodes).T
    radius = PchipInterpolator(heights, widths)
    y = np.linspace(heights[0], heights[-1], 350)
    value = lambda h: (665 - np.asarray(h)) * 4000 / 539
    ax.fill_betweenx(value(y), center-radius(y), center+radius(y),
                     facecolor="none", edgecolor=color, linewidth=1.6)
    for level, style in zip(levels, [":","--",":"]):
        r = radius(level)
        ax.plot([center-r,center+r], [value(level)]*2, color=color,
                linestyle=style, linewidth=.75, dash_capstyle="round")
    for offset, samples in columns:
        ax.scatter(np.full(len(samples),center+offset), value(samples),
                   color=color, s=11.5, linewidths=0, zorder=3)


def draw():
    width, height = 1873, 927
    fig = plt.figure(figsize=(width/240,height/240), dpi=240)
    blue, pink = colors()
    for i,(left,right,top,bottom,x1,x2,p,py) in enumerate([
            (267,637,126,665,372.5,531,"0.0048",97),
            (860,1220,124,662,963,1117,"0.0072",105),
            (1452,1795,125,661,1550,1697,"0.0532",95)]):
        ax = fig.add_axes([left/width,1-bottom/height,(right-left)/width,(bottom-top)/height])
        maximum = 3000 if i else 4000
        ax.set(xlim=(left,right),ylim=(0,maximum),xticks=[x1,x2],
               yticks=np.arange(0,maximum+1,1000))
        ax.spines[["top","right"]].set_visible(False)
        for side in ("left","bottom"):
            ax.spines[side].set_linewidth(1.65)
            ax.spines[side].set_capstyle("butt")
        ax.tick_params(width=1.65,length=7,pad=2.8,labelsize=12.5)
        for label in ax.get_yticklabels():
            label.set_fontfamily("Arial")
        if i == 0:
            ax.get_yticklabels()[0].set_fontweight("bold")
        ax.set_xticklabels(["调整之前","调整之后"], rotation=45,
                           ha="right", va="top", fontsize=12.7)
        fig.text((left-168)/width,1-(top+bottom)/(2*height),"平均信号（指标二）",
                 rotation=90,fontsize=13.1,ha="center",va="center")
        fig.text(((x1+x2)/2-10)/width,1-py/height,"$\\mathit{p}$ = "+p,
                 fontsize=13.4,ha="center",va="center",fontfamily="Arial")
        if i == 0:
            violin(ax,x1,profiles[0],blue)
            violin(ax,x2,profiles[1],pink)
        else:
            values = (bottom-np.array(pairs[i-1])) * maximum/(bottom-top)
            ax.plot([x1,x2],values.T, color=blue,linewidth=.75,
                    linestyle=(0,(3.1,2.1)),dash_capstyle="round",
                    marker="o",markersize=4.85,markeredgewidth=0)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(0,0," ",fontsize=1,va="bottom")
    fig.text(1,1," ",fontsize=1,va="top",ha="right")
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
