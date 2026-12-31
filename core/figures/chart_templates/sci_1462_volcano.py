# -*- coding: utf-8 -*-
"""镜像双火山图。散点为按参考分布模拟的示例值。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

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
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in (0, 1, 2, 3)]
    if os.getenv("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cm(v) for v in (.8, .4, .15, .95)]
    return ["#ff0000", "#1000ff", "#000000", "#ff3100"]


def cloud(rng, right):
    n = 3400
    z = rng.normal(.3 if right else 0, 2.35 if right else 1.18, n)
    if right:
        z = z[(z > -8) & (z < 8)]
        floor = .42 * np.maximum(z - 2.5, 0)**2 + .26 * np.maximum(-z - 4, 0)**2
    else:
        z = z[abs(z) < 4]
        floor = 0
    y = rng.exponential(4.6, z.size) + floor
    # 稀疏尾部和高分离群值
    m = 290
    x = rng.normal(.65 if right else 0, 3.45 if right else 1.7, m)
    h = 9 + rng.exponential(14.5, m)
    keep = (abs(x) < (9 if right else 4.4)) & (h < 72)
    peaks = ([(9.45,68),(9.1,63),(7.7,82),(7.2,71),(6.2,64),(4.6,69),
              (4,80),(3.3,80),(3.7,84),(-.3,93),(-2.4,81),(-1.9,56),
              (-8.4,24),(-7.8,52),(9.25,31)]
             if right else
             [(.9,164.5),(-4.4,31),(-2.95,58),(-1.9,64),(-.67,67),(-.24,86),(.14,80),
              (.39,98),(.69,70),(1.06,74),(1.59,85),(2.88,69),(5.1,19),(5.54,21)])
    xp, yp = np.array(peaks).T
    return np.r_[z,x[keep],xp], np.r_[y,h[keep],yp]


def main():
    red, blue, ink, highlight = colors()
    rng = np.random.default_rng(9010)
    w, h = 898, 440
    fig = plt.figure(figsize=(w/100, h/100))
    canvas = fig.add_axes([10/w,10/h,1-20/w,1-20/h], zorder=3)
    canvas.set(xlim=(10,w-10), ylim=(h-10,10))
    canvas.set_axis_off()

    def label(x,y,s,size=13.6,**kwargs):
        canvas.text(x,y,s,fontsize=size,ha="center",va="center",**kwargs)

    label(49,47,"e",23.5,fontweight="black",fontfamily="DejaVu Sans")
    for right, left, width, title in [
        (False,147.6,296.5,"与系统甲交互的系统乙"),
        (True,508.6,297.5,"与系统乙交互的系统甲")]:
        ax = fig.add_axes([left/w,107/h,width/w,253.4/h])
        ax.set_ylim(0,200)
        ax.set_yticks(np.arange(0,201,50))
        ax.set_xlim((10,-10) if right else (-6,6))
        ax.set_xticks([10,5,0,-5,-10] if right else [-5,0,5])
        if not right:
            ax.set_xticks([-6,-4,-3,-2,-1,1,2,3,4,6],minor=True)
        ax.spines[["top","left" if right else "right"]].set_visible(False)
        for spine in ax.spines.values():
            spine.set_linewidth(.92)
        if right:
            ax.yaxis.tick_right()
        ax.tick_params(length=7.3,width=.9,pad=5,labelsize=14.4)
        ax.tick_params(which="minor",length=3.9,width=.85)
        for tick in ax.get_xticklabels()+ax.get_yticklabels():
            tick.set_fontfamily("Arial")
        ax.scatter(*cloud(rng,right), s=4.05, c=[ink], linewidths=0, clip_on=False)
        mid = left + width/2
        label(mid,77,title,14.1)
        label(mid,102,"上游因素分析",14)
        label(mid,392,"标准分数",13.7)
    label(65,207,r"$-\log_{10}(P)$ 值",15.5,rotation=90)
    for start, end, text, color in [(265,166,"下降",blue),(341,439,"上升",red),
                                     (613,515,"上升",red),(696,794,"下降",blue)]:
        d = np.sign(end-start)
        y = 174.3
        canvas.add_patch(Polygon([(start,y-1.2),(end-13*d,y-1.2),(end-15*d,y-6.4),
                                   (end,y),(end-15*d,y+6.4),(end-13*d,y+1.2),
                                   (start,y+1.2)],color=color,lw=0))
        label((start+end)/2,158,text,13.8)
    for x,y,tx,ty in [(319,297,374,224),(300,315,390,270),(567,275,556,232),(616,257,531,269)]:
        canvas.plot([x,tx],[y,ty],lw=.94,color="black")
        canvas.scatter(x,y,s=14,c=[highlight],linewidths=0,zorder=4)
    for x1,x2,y in [(431,487,221.5),(455,474,268)]:
        canvas.plot([x1,x2],[y,y],color="black",lw=.9,ls=(0,(7,3)))
    for x,y,s in [(399,220,"指标甲"),(421,251,"指标乙"),(421,276,"（组）"),
                  (539,220,"指标丙"),(505,268,"指标丁"),(533,294,"（组合）")]:
        label(x,y,s,13.1,color=highlight)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

