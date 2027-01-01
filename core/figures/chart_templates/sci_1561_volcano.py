# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in (1, 0, 2)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(p) for p in (0.1, 0.94, 0.5)]
    return ["#3870B8", "#D32613", "#B4B6B7"]


# Marker centres in the plotting layout. Dense central observations are simulated.
left = [
    (250,194),(289,220),(210,252),(261,265),(308,265),(318,274),(323,280),
    (260,298),(296,288),(295,300),(295,313),(299,314),(249,324),(329,307),
    (333,311),(331,316),(328,317),(325,324),(329,328),(334,332),(340,338),
    (344,338),(346,342),(276,330),(282,334),(294,335),(299,337),(296,341),
    (303,344),(310,344),(314,330),(321,339),(330,337),(337,341),(342,344),
    (348,349),(351,352),(346,357),(342,355),(336,347),(331,342),(326,346),
    (317,348),(312,343),(301,345),(302,351),(310,350),(287,341),(283,346),
    (266,353),(282,349),(290,357),(306,357),(326,349),(334,353),(341,357),(335,357)
]
right = [
    (663,79),(608,137),(615,171),(544,191),(542,221),(555,254),(585,255),
    (536,259),(535,266),(528,275),(516,274),(516,291),(608,282),(583,296),
    (580,308),(550,310),(554,314),(541,330),(561,331),(556,335),(553,348),
    (563,351),(567,358),(541,350),(528,351),(526,340),(519,334),(512,318),
    (502,314),(494,312),(485,317),(486,285),(478,294),(477,297),(469,307),
    (477,311),(460,317),(463,321),(475,328),(467,337),(459,345),(456,350),
    (460,355),(464,358),(473,351),(479,358),(490,355),(505,351),(517,358)
]
outer = [
    (221,428),(248,397),(275,442),(281,436),(280,395),(282,409),(270,359),
    (276,364),(291,386),(296,397),(301,401),(295,454),(301,462),(308,465),
    (312,469),(330,479),(339,486),(357,494),(450,500),(468,489),(497,480),
    (518,472),(515,453),(499,460),(530,435),(535,435),(544,435),(563,447),
    (578,404),(562,410),(550,408),(539,410),(547,389),(573,383),(562,383),
    (556,371),(548,360),(587,371),(592,377),(522,421),(489,469)
]


def draw():
    blue, red, grey = _resolve_colors()
    ink = "#231F20"
    scale = 0.6
    fig = plt.figure(figsize=(735*scale/72, 654*scale/72), dpi=240)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0,735), ylim=(654,0))
    ax.set_axis_off()
    rng = np.random.default_rng(9116)

    def dots(points, fill, alpha, edge):
        x, y = np.asarray(points).T
        ax.scatter(x, y, s=(12*scale)**2, facecolors=[to_rgba(fill,alpha)],
                   edgecolors=[edge], linewidths=2.1*scale)

    def line(x, y, c=ink, w=1.3, ls="-"):
        ax.plot(x, y, lw=w*scale, c=c, linestyle=ls, solid_capstyle="butt")

    def label(x, y, s, size=20, **kw):
        ax.text(x,y,s,fontsize=size*scale,color=ink,ha="center",va="center",**kw)

    for sign in (-1,1):
        height = rng.uniform(0, 151, 2350)
        offset = height*0.32 + np.abs(rng.normal(size=len(height))) * (
            7 + 27*np.sqrt(height/150))
        offset = np.minimum(offset, height*0.32+19+9*np.sqrt(height))
        dots(np.column_stack((402+sign*offset,511-height)), "#999999", .065, grey)
    dots(outer, "#999999", .41, grey)
    for sign, samples, tint, count in [(-1,left,23,0),(1,right,27,38)]:
        if count:
            h = rng.uniform(0,40,count)
            x = 402+sign*(56+.37*h+np.abs(rng.normal(0,tint,count)))
            dots(np.column_stack((x,358-h)),red,.84,"black")
        dots(samples,blue if sign<0 else red,.72,"black")

    line([113.6,113.6,690,690],[52,533,533,544])
    for x in [359.8,444.2]:
        line([x,x],[533,73],"black",2.3,(0,(3.65,3.65)))
    line([113.6,689],[358.3,358.3],"black",2.3,(0,(3.65,3.65)))
    for i in range(-4,5,2):
        x = 402+72*i
        line([x,x],[533,544])
        label(x,564,str(i).replace("-","−"),21,fontfamily="Arial")
    for j in range(0,7,2):
        y = 511.3-j*76.45
        line([102,114],[y,y])
        label(84,y,str(j),21,fontfamily="Arial")
    label(49,48,"c",32,fontfamily="DejaVu Sans",fontweight="bold")
    label(380,51,"第 3 组  系统多指标分析",20)
    label(52,291,"−log$_{10}$（$P$ 值）",20,rotation=90)
    label(402,600,"log$_{2}$（变化倍数，工况四与基准工况之比）",19.5)
    for x,y,name in [(239,175,"指标甲"),(302,204,"指标乙"),(261,239,"指标丙"),
                     (329,244,"指标丁"),(177,251,"指标戊"),(210,286,"指标己"),
                     (404,335,"指标庚")]:
        label(x,y,name,18.5)
    for x,y,u,v in [(289,248,301,260),(331,252,321,268),(245,276,254,269),
                    (354,352,369,344)]:
        line([x,u],[y,v],"black",1.4)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
