# -*- coding: utf-8 -*-
"""双模块得分散点图。点位及区间按图估读，斜率和显著性沿用图中标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse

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
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.18,.74,.48])
    return ["#2BA526", "#AFE286", "#646464"]

# 按原图版面单位定位标注和散点，换算到数据坐标后绘制。
def coords(x, y):
    return (np.asarray(x)-128)/578, (406-np.asarray(y))/322.5

def render():
    dark, light, gray = colors()
    fig = plt.figure(figsize=(593/144,507/144), dpi=144)
    ax = fig.add_axes([128/593,101/507,404.6/593,313/507])
    ax.set(xlim=(0,.7),ylim=(0,313/322.5))
    ax.spines[["right","top"]].set_visible(False)
    for edge in ["left","bottom"]:
        ax.spines[edge].set_linewidth(1.1)
    for setter, count in [(ax.set_xticks,8),(ax.set_yticks,10)]:
        setter(np.arange(count)/10, [f"{i/10:g}" for i in range(count)], fontfamily="Arial")
    ax.tick_params(length=3.45,width=1.1,labelsize=10.5,pad=2.9)
    ax.set_xlabel("负向响应模块得分",fontsize=10.5,labelpad=2)
    ax.set_ylabel("正向响应模块得分",fontsize=10.5,labelpad=5)

    def label(x,y,s,size=10,**opts):
        fig.text(x/593,1-y/507,s,fontsize=size,va="center",**opts)

    label(40,53,"j",15,fontfamily="DejaVu Sans",weight="black")
    label(301,115,"正向响应\n单元",linespacing=1.1)
    label(452,340,"负向响应\n单元",ha="center",linespacing=1.1)

    xs = np.linspace(214,486,150)
    x = coords(xs,406)[0]
    y = .959 - .9947*x
    ax.plot(x,y,color=gray,lw=1.3)
    spread = np.sqrt(7.4**2+(.088*(xs-350))**2)/322.5
    for side in [-1,1]:
        ax.plot(x,y+side*spread,color=gray,lw=.8,ls=(0,(1,2)))
    for cx,cy,w,h,angle,c in [(258,158.5,126,75,42,dark),(448,275,110,56,8,light)]:
        ax.add_patch(Ellipse((cx-128,406-cy),w,h,angle=-angle,ec=c,fc="none",
                     lw=1,transform=matplotlib.transforms.Affine2D().scale(1/578,1/322.5)+ax.transData))

    positive = [(229,120),(237,121),(232,134),(237,136),(249,138),(254,140),(258,144),
                (226,148),(231,147),(237,157),(246,181),(254,163),(263,151),(268,156),
                (264,160),(269,164),(264,174),(278,164),(292,162),(279,174),(287,180),
                (287,186),(282,185),(290,194),(294,197),(311.5,239.5),(334,240.5),
                (291.5,266.5),(213.5,314.5)]
    negative = [(367,256.5),(410,277),(422,261),(429,261),(433,258),(427,279),
                (432,275),(436,279),(438,275),(442,272),(442,283),(447,276),(450,267),
                (453,271),(460,279),(473,276),(480,277),(485,276),(485,286)]
    for points,c in [(positive,dark),(negative,light)]:
        ax.scatter(*coords(*np.array(points).T),s=12,c=[c],edgecolors="none",zorder=4)
    for path in [[(291,223),(298,223),(311.5,239.5)],[(344,199),(334,240.5)],
                 [(383,223),(367,256.5)],[(272,275),(279,275),(291.5,266.5)],
                 [(226,331),(220,331),(213.5,314.5)]]:
        ax.plot(*coords(*np.array(path).T),color="black",lw=.65)
    label(285,235,"正向 指标甲$^{+}$\n指标乙$^{+}$",ha="right",linespacing=1.1)
    label(330,189,"正向 指标丙$^{+}$指标丁$^{+}$")
    label(368,213,"负向 指标戊$^{+}$指标己$^{+}$")
    label(270,286,"正向 指标庚$^{+}$\n指标辛$^{+}$",ha="right",linespacing=1.1)
    label(232,331,"正向 指标壬$^{+}$")
    label(135,365,"斜率 −0.9947")
    label(135,388,r"$P < 0.0001$",11.5)
    fig.patch.set_in_layout(True)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",bbox_extra_artists=[fig.patch],pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    render()
