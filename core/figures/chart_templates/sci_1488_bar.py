# -*- coding: utf-8 -*-
"""两组单元占比与三种工况的构成。柱高、误差和观测值由图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Wedge

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams['savefig.pad_inches'] = 0
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    base = ["#000000", "#0720AD", "#3269D5", "#4B9DE3", "#75D1E6",
            "#91D17C", "#508C00", "#748D5B", "#384324", "#AAAAAA",
            "#99B5E7", "#A7CEF0", "#3268DE", "#4A9EF0"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in [0,1,2,3,4,5,6,7,8,9,0,1,2,3]]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base


def main():
    c = colors()
    fig = plt.figure(figsize=(7.89, 7.16))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0,789), ylim=(716,0))
    ax.set_axis_off()

    def text(x, y, s, size=18, **kw):
        ax.text(x, y, s, fontsize=size*.72, va="center", **kw)

    def line(x, y, width=1.35):
        ax.plot(x, y, color="black", lw=width*.72, solid_capstyle="butt")

    def yval(v):
        return 571 - np.asarray(v)*4.16

    text(38, 52, "k", 39, fontfamily="DejaVu Sans", weight="bold")
    line([124.5,124.5,748.3], [155,571,571])
    for t in range(0,101,20):
        line([117.4,124.5], [yval(t)]*2)
        text(110.5, yval(t), str(t), 19 if t else 23, ha="right")
    text(55,363,"各类阳性单元占全部阳性单元的比例 (%)",21,
         ha="center",rotation=90)
    labels = ["基础组","甲类","乙子群","丙类","丁类","戊单元","己单元",
              "庚单元","辛单元","壬单元"]
    centers = 152 + np.arange(10)*63.05
    for x, label in zip(centers, labels):
        line([x,x], [571,578])
        text(x+4,592,label,19,ha="right",rotation=45,rotation_mode="anchor")

    means = [[33.7,45.3,.85,3.55,.84,.86,.04,.03,.03,.06],
             [21.2,62,.35,1.70,.28,3.05,.04,.03,.04,.04]]
    errors = [[5.85,5,.38,1.65,.5,.37,.04,.04,.03,.06],
              [3.35,2.95,.4,.77,.18,1.28,.04,.03,.04,.04]]
    observations = [
        [[64.3,48.4,34.6,34.9,28.1,27.3,17.5,16.2],
         [71.4,59.6,42.1,41.9,41.5,39.4,28.2],
         [1.56,1.4,1.18,.82,.64,.45,.24],
         [5.71,4.94,3.65,2.89,1.85,1.44,1.51],
         [1.78,1.31,.92,.62,.42,.25,.26],
         [1.22,1.12,.95,.72,.63,.57,.5]],
        [[31,29,26.5,25.5,20.9,9.4,7.8],
         [76.5,66.5,60.7,60.3,58.4,57.4,56.5],
         [1.05,.85,.48,.31,.19,.09,.04],
         [3.25,2.9,2.37,1.59,1.26,.95,.64],
         [.61,.44,.25,.21,.18,.11,.04],
         [4.71,4.05,3.78,3.29,2.17,1.39,1.12]]]
    for j, marker in enumerate(["s","^"]):
        xs = centers + (j*2-1)*11.9
        ax.bar(xs, -4.16*np.array(means[j]), width=14, bottom=571,
               color=c[10+j],edgecolor="black",linewidth=.93)
        ax.errorbar(xs,yval(means[j]),yerr=4.16*np.array(errors[j]),
                    fmt="none",ecolor="black",elinewidth=.94,capsize=3.15,capthick=.94)
        for i, x in enumerate(xs):
            values = observations[j][i] if i<6 else [.15,.09,.05,.03,.02,0,0]
            dx = ([0,0,-4,4,4,-4,4,-4] if i==0 else
                  [0,0,-4,4,0,4,-4] if i==1 else [-4,0,4,-5,5,-1,2])
            ax.scatter(x+np.array(dx[:len(values)]),yval(values),s=29,marker=marker,
                       color=c[12+j],linewidths=0,zorder=4)

    for left, top, end, p in [(140,232,294,"= 0.0003"), (203.2,208,265.3,"< 0.0001")]:
        line([left,left,left+24,left+24],[end,top,top,432 if left==140 else 213],
             1.75 if left==140 else 1.2)
        text(left-15 if left==140 else left-18,top-11,"$P$ "+p,14.5)

    # 从顶部顺时针排列，角度以各色分界线的方向估读。
    for y, cuts in [(142.2,[90,-137,-234,-240,-270]),
                    (280.6,[90,-141,-223,-230,-270]),
                    (418.9,[90,-109,-174,-241,-270])]:
        for a,b,index in zip(cuts,cuts[1:],[0,2,4,6]):
            ax.add_patch(Wedge((492,y),42.5,-a,-b,fc=c[index],ec=c[index],lw=.23))
        ax.add_patch(plt.Circle((492,y),42.5,fill=False,ec="black",lw=1.02))
    for x,y,m,col in [(458,85,"o",0),(439.5,223.3,"s",12),(427,361.7,"^",13)]:
        ax.scatter(x,y,marker=m,color=c[col],s=29,linewidths=0)
    text(471,84,"对照组",17)
    text(452,222,"单信号组",18)
    text(493,342,"单信号组 +",17,ha="center")
    text(440,365,"双信号处理",18)
    for i, name in enumerate(labels):
        y = 92.5+i*39.2
        ax.add_patch(Rectangle((582.3,y-11.7),23.4,23.4,fc=c[i],ec="black",lw=.95))
        text(614,y,name,18)

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

