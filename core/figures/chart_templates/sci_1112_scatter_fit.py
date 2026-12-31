# -*- coding: utf-8 -*-
"""双组散点与回归带。点位、回归端点和带宽均根据原图估读，统计标注沿用图示值。"""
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
        return [cmap(.72), cmap(.2)]
    return ["#1b9e77", "#7570b3"]


# 每个年限内各样本的指标水平
control = {
    38:[1.03],41:[-.44],42:[.37],43:[.87],44:[1.76],47:[1.84,1.71],48:[-1.84],
    50:[1.46],51:[-.8,.35],52:[.41],53:[1.37,.55,.76],54:[1.5,.66,.0],
    55:[.45],56:[.39,-.09],58:[1.65,-1.14,.8],60:[.78,.65],61:[.28,.49,-1.36],
    63:[2.12,.55,.32,.07],64:[2.01,.44,-.92],65:[.73,.93],66:[1.33,1.08,.91,.26],
    67:[1.27,.29],68:[2.54,1.42,-1.31,-1.45],69:[.25],71:[-.15,-.29,-.89],
    72:[-.61,-1.25],73:[.83,.48,.22,-1.07],74:[.51],75:[.17],76:[1.25,.7,-.3,-1.65],
    77:[-.4,-1.47],78:[.1],79:[.04],80:[-.12,-.3],81:[1.14],82:[.91,-.83,-1.2],
    83:[1.31],84:[1.1],85:[-.03,.06],86:[1.06,-.35],88:[.56],90:[.24],
    93:[-.69,-1.39]
}
comparison = {
    22:[.08],29:[.13],32:[.16],33:[-.63],42:[1.16,-.77],46:[.45,.08,-.05],
    47:[.33],48:[-.45],49:[-.59,-.29],50:[-.76,-.39],51:[-.27],52:[1.21,-.53],
    53:[1.22,.14],54:[2.29,1.05],56:[1.91,.94,-.07,-.99],57:[1.0,-1.61],
    58:[.87,-.29,-.48,-1.76],59:[.8,-.68],60:[-.09,-.25,-2.14],61:[1.23,-.34],
    62:[-.16,-.96,-2.29],63:[1.54,-.24],64:[-.55],65:[1.6,-.5],
    66:[.32,-.13,-.4,-.73,-2.01],67:[.16,-.48],68:[.75,-.3,-1.48],69:[-1.93],
    70:[-.68,-1.69],71:[-.74],73:[-1.06],74:[.44,-.92],75:[.99],76:[-.4,-1.05],
    77:[-.92],78:[-.35,-1.17],80:[.31],81:[-1.14],83:[-.91,-1.55],85:[-.73],
    87:[-1.11,-1.3],88:[-1.23],89:[-2.54],93:[-.1,-.37],97:[-.66]
}


def draw():
    w, h = 541, 555
    fig = plt.figure(figsize=(w/72, h/72))
    fig.add_artist(Rectangle((0,0), 1,1, transform=fig.transFigure, color="white", zorder=-2))
    ax = fig.add_axes([107.4/w,103.2/h,380.8/w,380.8/h])
    ax.set_xlim(18.25,100.8)
    ax.set_ylim(-2.89,4.93)
    ax.spines[["top","right"]].set_visible(False)
    for edge in ["bottom","left"]:
        ax.spines[edge].set_linewidth(2.2)
        ax.spines[edge].set_capstyle("butt")
    ax.set_xticks(np.arange(20,101,20))
    ax.set_yticks([-2,0,2,4],["−2","0","2","4"])
    ax.tick_params(length=6.5, width=2.2, labelsize=20, pad=6)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    fig.text(300/w,52/h,"样本年限（年）",ha="center",va="center",fontsize=19)
    fig.text(50/w,294/h,"指标四的水平",rotation=90,ha="center",va="center",fontsize=19)
    fig.text(43.5/w,502/h,"i",ha="center",va="center",fontfamily="DejaVu Sans",fontweight="bold",fontsize=32)
    palette = colors()
    for data, color, endpoints, center, minimum, rate in [
        (control,palette[0],(.82,-.28),66,.272,.013),
        (comparison,palette[1],(.50,-.95),64,.24,.0127)
    ]:
        x = np.linspace(min(data),max(data),200)
        trend = np.linspace(*endpoints,len(x))
        width = np.hypot(minimum,(x-center)*rate)
        ax.fill_between(x,trend-width,trend+width,color=color,alpha=.2,lw=0)
        ax.plot(x,trend,lw=3.5,color=color,alpha=.52,solid_capstyle="butt")
        points = [(age,value) for age,values in data.items() for value in values]
        ax.scatter(*zip(*points),s=14.8**2,color=color,alpha=.50,linewidths=0,zorder=3)
    for i, (group, rho, p, power) in enumerate([
        ("总体","0.26","5.3",4),("对照组","0.27","8.2",3),("比较组","0.33","1.8",3)
    ]):
        y = 97.5+i*25.8
        if i:
            ax.scatter([174.5/w],[1-y/h],s=15**2,linewidths=0,color=palette[i-1],alpha=.5,
                       transform=fig.transFigure,clip_on=False)
        label = group + rf" $\rho=-{rho},\ P={p}\times10^{{-{power}}}$"
        fig.text(189/w,1-y/h,label,fontsize=20,va="center",math_fontfamily="dejavusans")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

