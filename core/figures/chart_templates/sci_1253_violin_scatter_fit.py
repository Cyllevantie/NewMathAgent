# -*- coding: utf-8 -*-
"""三组配对分布。散点与轮廓由示意图估读，标注沿用图示值。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 每组记录为（百分比与半宽的锚点，散点的横向偏移及百分比）。
GROUPS = [
    ([(0,0),(10,2),(23,3),(32,3),(40,3),(53,7),(66,9),(78,12),(89,17),(94,14),(102,5),(110,1)],
     [(0,10.5),(0,14),(-2,19.5),(2,20),(-2,29),(3,29.5),(-2,44),(0,48),(3,46.5),(-2,54.5),(2,55),(-5,62.5),(0,65.5),(5,63),(0,63), (0,71),(-2,75),(2,77),(-7,81),(-2,81),(3,81),(0,86),(-7,87),(3,86),(5,89),(-12,90),(-7,90),(0,90),(6,90),(12,92),(0,95)]),
    ([(68,0),(72,5),(77,5),(82,13),(86,17),(90,14),(94,6),(100,0)],
     [(0,12),(0,43.5),(0,72.5),(-1,75),(1,76),(-3,80),(2,80),(-12,82.5),(-6,83),(0,83),(5,82.5),(12,82),(-6,86),(0,86),(7,86),(-12,89),(-7,88),(0,90),(6,89),(12,88),(-6,93),(0,92),(5,91),(0,96)]),
    ([(0,4),(6,7),(16,6),(26,10),(34,10),(48,6),(54,6),(68,12),(74,17),(82,16),(91,10),(100,3),(108,0)],
     [(-8,2.5),(0,3),(8,2.5),(0,14),(-4,19.5),(4,19.5),(-4,26),(4,26.5),(-12,29.5),(-4,30.5),(-4,35),(4,37.5),(-4,39.5),(0,48.5),(0,52.5),(0,57),(0,60),(0,65),(-12,70),(-4,70.5),(4,71),(12,69.5),(-12,74),(-4,74.5),(12,73.5),(4,79),(-4,81),(-12,83),(4,83),(12,86),(-12,88.5),(4,86.5),(0,93)]),
    ([(0,0),(6,3),(17,4),(27,2),(34,1),(45,6),(53,10),(61,14),(72,14),(81,15),(91,17),(96,13),(103,4),(109,0)],
     [(0,4.5),(0,14),(4,16),(0,25),(-4,47),(4,46),(4,50),(-4,56),(-8,59),(-4,58),(3,58),(8,59),(0,63),(4,64),(-4,66),(-8,70),(0,70),(-4,72),(4,73),(8,72.5),(-8,75),(-4,76),(-4,83),(0,83),(5,82),(0,87),(-6,89),(0,90),(6,90),(-12,92),(0,93),(6,93),(12,93)]),
    ([(5,0),(21,2),(34,3),(47,5),(54,7),(62,5),(72,4),(80,10),(90,17),(96,12),(104,3),(112,0)],
     [(-2,17.5),(2,20),(0,27),(0,31),(0,34),(2,35.5),(0,39.5),(-6,51.5),(0,52),(6,52.5),(0,55),(0,58),(0,62),(-2,68),(2,68),(0,71.5),(0,82.5),(0,86),(-4,88),(4,88),(-12,90),(-6,90),(0,91),(6,90),(12,91),(-8,94),(0,93),(6,93),(0,95),(6,96)]),
    ([(80,0),(84,3),(88,10),(92,16),(96,10),(100,3),(104,0)],
     [(-1,13.5),(1,15.5),(-1,50),(1,52.5),(0,55),(0,63.5),(-2,72),(2,73),(0,74),(0,77),(0,80),(-10,91),(-6,90.5),(0,91),(7,90),(-11,93),(0,93),(6,94),(12,93),(-12,96),(8,95)])
]


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(2)], [pal[i % len(pal)] for i in (2,3)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap([.2,.8]), cmap([.35,.65])
    return ["#ff5fae","#ff006b"], ["#efb2e2","#ff8ca2"]


def main():
    dots, fills = colors()
    fig = plt.figure(figsize=(7.24,5.11))
    fig.text(52/724,1-48/511,"o",ha="center",va="center",fontsize=23,weight="black",fontfamily="DejaVu Sans")
    for i, (left, bottom, name, p) in enumerate([
        (132.6,388.3,"指标甲","0.0103"), (351.1,388.3,"指标乙","0.0358"), (568.3,387.6,"指标丙","0.0337")]):
        ax = fig.add_axes([left/724,1-bottom/511,115.4/724,287.5/511])
        ax.set(xlim=(0,115.4),ylim=(0,120))
        ax.spines[["right","top"]].set_visible(False)
        ax.tick_params(length=8.5,width=.9,pad=4.5,labelsize=14.5)
        ax.set_yticks(np.arange(0,101,25))
        ax.set_xticks([32.5,81.7],["对照组","处理组"],fontsize=12.2,rotation=50,ha="right",rotation_mode="anchor")
        ax.set_ylabel(name+"变化率 (%)",fontsize=14.5,labelpad=9)
        for j,x in enumerate([32.5,81.7]):
            profile, samples = GROUPS[2*i+j]
            y,w = np.array(profile).T
            yy = np.linspace(y[0],y[-1],420)
            ww = PchipInterpolator(y,w)(yy)
            ax.fill_betweenx(yy,x-ww,x+ww,color=fills[j],lw=0)
            dx,v = np.array(samples).T
            ax.scatter(x+dx,v,s=58,color=dots[j],edgecolors="none")
        if i == 0:
            for y in [12,43.5]:
                ax.vlines(81.7,y-3.5,y+3.5,color=fills[1],lw=.65,zorder=0)
            ax.hlines([66,77],23,42,colors="#353535",lw=.75,linestyles=(0,(4,2)))
        if i == 1:
            ax.hlines(61,24,41,colors="#353535",lw=.75,linestyles=(0,(4,2)))
        if i == 2:
            ax.vlines(81.7,7.5,22,color=fills[1],lw=.65,zorder=0)
            ax.vlines(81.7,48,80,color=fills[1],lw=.65,zorder=0)
        ax.plot([32.5,81.7],[113.7,113.7],color="black",lw=.95)
        ax.text(57.1,114.8,p,fontsize=14.5,ha="center",va="bottom")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(0.015,0.023," ",fontsize=1)
    fig.text(0.985,0.977," ",fontsize=1)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

