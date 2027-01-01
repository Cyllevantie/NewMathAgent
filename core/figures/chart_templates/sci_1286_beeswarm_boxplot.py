# -*- coding: utf-8 -*-
"""转速测试的对数分布对比。分位数和点位均由参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgba
import numpy as np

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
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 5))
    return ["#527ab0", "#8659ba", "#c04bb2", "#76ae48", "#22617b"]


# 下须、下四分位、中位数、上四分位、上须（秒）
boxes = [(1,6,20,63,300), (1,6,16,32,180), (1,8,17,53,220),
         (5,28,46,300,300), (2,10.5,40,300,300)]
# 各组在相同读数处的横向蜂群偏移，按原图组距 78.5 换算
swarms = [
    [(300,[-18,-6,6,18]),(90,[0]),(60,[6]),(50,[-6]),(35,[6]),
     (27,[-18]),(26,[18]),(21,[6]),(20,[-6]),(12,[-18]),(10,[6]),
     (9,[-6]),(7,[-18]),(6,[6]),(5,[-6]),(4,[6]),(2,[0]),(1,[-6,6])],
    [(180,[-9]),(175,[9]),(60,[-18]),(48,[0]),(40,[18]),(36,[-18]),
     (26,[0]),(25,[-18]),(22,[18]),(18,[0]),(16,[-18]),(14,[18]),
     (12,[0]),(10,[-18]),(7,[18]),(5,[-18]),(4,[18]),(3,[0]),(1,[-9,9])],
    [(220,[-4]),(175,[4]),(140,[-4]),(80,[-11]),(56,[11]),(58,[4]),
     (53,[-4]),(30,[10]),(28,[-10]),(23,[-18]),(21,[0]),(19,[10]),
     (15,[-18,-10]),(14,[18]),(12,[4]),(10,[-4]),(7,[10]),(5,[4,-4]),
     (3,[0]),(2,[0]),(1,[0])],
    [(240,[0]),(300,[-18,-13,-8,-3,3,8,13,18]),(120,[0]),(46,[-3,3]),
     (35,[-2]),(29,[-7,10]),(24,[3]),(26,[-7]),(28,[0]),
     (8,[0]),(6,[3]),(5,[-3])],
    [(300,[-18,-13,0,5,10,14]),(275,[-8,18]),(185,[0])]
    + [(75,[0]),(49,[5]),(44,[-5,0]),(40,[1]),(37,[1]),(30,[0]),
       (26,[5,-3]),(23,[-1]),(20,[0]),(18,[-5]),(19,[0]),(15,[5]),
       (9,[-7]),(10,[-2,8]),(9,[2]),(6,[0]),(3,[0]),(2,[-2,2])]
]


def main():
    fig = plt.figure(figsize=(6.7,10.58))
    ax = fig.add_axes([205/670,188.5/1058,418.5/670,418/1058])
    ax.set_xlim(-52/78.5,366.5/78.5)
    ax.set_yscale("log")
    ax.set_ylim(.1,1000)
    ax.minorticks_off()
    ax.spines[["right","top"]].set_visible(False)
    for name in ("bottom","left"):
        ax.spines[name].set_linewidth(3)
    ax.set_yticks([.1,1,10,100,1000], ["0.1","1","10","100","1000"],
                  fontfamily="Arial", weight="bold", fontsize=23)
    ax.set_xticks(range(5), ["基准","甲组","乙组","低速组","变速"],
                  fontsize=21, weight="bold", rotation=45, ha="right", rotation_mode="anchor")
    ax.tick_params(length=13, width=3, pad=5)

    def label(x,y,s,size,bold=True,**kw):
        fig.text(x/670,1-y/1058,s,ha="center",va="center",fontsize=size*.72,
                 weight="bold" if bold else "normal",**kw)
    label(73,72,"C",64,fontfamily="Arial")
    label(414,228,"转速测试",53)
    label(414,299,"绝对值",47,False)
    label(67,661,"失稳前持续时间（秒）",45,rotation=90)
    for i,(box,points,c) in enumerate(zip(boxes,swarms,colors())):
        low,q1,median,q3,high = box
        stroke = to_rgba(c,.62)
        ax.add_patch(Rectangle((i-.294,q1),.588,q3-q1,facecolor=to_rgba(c,.21),
                               edgecolor=stroke,lw=4))
        for a,b in [(low,q1),(q3,high)]:
            ax.plot([i,i],[a,b],color=stroke,lw=4)
        for level,half in [(low,.17),(high,.17),(median,.294)]:
            ax.plot([i-half,i+half],[level]*2,color=stroke,lw=4,solid_capstyle="round")
        xy = [(i+dx/78.5,sec) for sec,offsets in points for dx in offsets]
        ax.scatter(*zip(*xy),s=141,facecolor=to_rgba(c,.54),edgecolor="black",lw=3,zorder=4)
    ax.plot([1,1,3,3],[320,890,890,520],color="black",lw=1.55)
    label(414,442,"*",44,fontfamily="Arial")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(.001,.001," ",fontsize=1,va="bottom")
    fig.text(.999,.999," ",fontsize=1,va="top",ha="right")
    fig.savefig(out_png,dpi=240,bbox_inches="tight",
                pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

