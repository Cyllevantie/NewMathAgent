# -*- coding: utf-8 -*-
"""双温度下三个区域的计数比较。散点按参考图的整数层密度估读。"""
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

def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(2)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(.18), cmap(.82)]
    return ["#D65820", "#00A4D6"]

# 面板名、均值、显著性、括号位置、各计数层频数、箱线五数概括。
panels = [
    ("合计", ("5.81", "6.36"), (5.6, -2), 268,
     ([2,5,11,16,33,30,15,7,9,9,2], [0,2,12,18,23,31,27,22,14,12]),
     ((2,5,6,7,10), (2,5,6,8,10))),
    ("外围区", ("4.25", "5.03"), (1.9, -3), 267,
     ([9,14,27,32,30,10,8,5,2,1,1], [1,12,18,35,39,24,15,9,6,1,1]),
     ((1,3,4,5,8), (1,4,5,6,9))),
    ("中心邻域", ("1.56", "1.33"), (9.5, -2), 429,
     ([47,47,39,5,1], [76,55,22,8]),
     ((1,1,2,3,5), (1,1,1,2,3))),
]

def main():
    rng = np.random.default_rng(9048)
    colors = _resolve_colors()
    fig = plt.figure(figsize=(8.18, 7.01), dpi=100)
    def label(x, y, txt, size, **kw):
        fig.text(x/818, 1-y/701, txt, fontsize=size*.72, ha="center", va="center", **kw)
    label(51,54,"b",38,weight="black",family="DejaVu Sans")
    label(458,72,"系统甲-420 × 系统乙-1",25)
    label(57,372,"交叉事件次数",26,rotation=90)
    for j,(name,means,p,bracket,counts,boxes) in enumerate(panels):
        left = [138,355.7,573.5][j]
        ax = fig.add_axes([left/818, 89/701, 203.3/818, 478.5/701])
        ax.set_xlim(-.6, 1.6)
        ax.set_ylim(-16.8/26.84, 461.7/26.84)
        ax.set_xticks([0,1], ["21 °C","12 °C"])
        ax.set_yticks([0,5,10,15])
        ax.tick_params(axis="y",left=j==0,labelleft=j==0,length=8.5,width=.9,pad=8,labelsize=16)
        ax.tick_params(axis="x",length=10,width=.9,pad=6,labelsize=16)
        for spine in ax.spines.values():
            spine.set_linewidth(.9)
        label(left+101.65,109,name,25)
        for k,(freq,box,color) in enumerate(zip(counts,boxes,colors)):
            level = np.repeat(np.arange(1,len(freq)+1),freq)
            x = k+rng.uniform(-.30,.30,len(level))
            y = level+rng.uniform(-.15,.15,len(level))
            ax.scatter(x,y,s=23,c=[color],alpha=.43,linewidths=0)
            lo,q1,med,q3,hi = box
            ax.bxp([dict(whislo=lo,q1=q1,med=med,q3=q3,whishi=hi)],
                   positions=[k], widths=.40, showfliers=False, showcaps=False,
                   manage_ticks=False, boxprops=dict(color="#363636",lw=2.1),
                   whiskerprops=dict(color="#464646",lw=2.0),
                   medianprops=dict(color="#303030",lw=4.3))
            center = left+55.45+92.4*k
            label(center+7,151,means[k],22,color=color)
            if j==0:
                label(center+7,183,f"({len(level)})",22,color=color)
        h = (595.2-bracket)/26.84
        ax.plot([0,0,1,1],[h-.38,h,h,h-.38],lw=.9,color="black")
        label(left+101.65,bracket-22,rf"${p[0]}\times 10^{{{p[1]}}}$",21,math_fontfamily="dejavusans")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(0,0," ",va="bottom",ha="left",fontsize=1)
    fig.text(1,1," ",va="top",ha="right",fontsize=1)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

