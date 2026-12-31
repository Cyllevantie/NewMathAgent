# -*- coding: utf-8 -*-
"""五次试验的状态占比与变化分布。散点为估读值和模拟值。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                  "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#000000", "#ff0000", "#d3d3d3", "#c83b17", "#6887cb"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[3:] = [cmap(.8), cmap(.22)]
    return colors


def panels(fig):
    def make(x, y, w, h):
        ax = fig.add_axes([x/1068, 1-(y+h)/595, w/1068, h/595])
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(length=6, width=.9, pad=5, labelsize=17)
        return ax

    canvas = make(0, 0, 1068, 595)
    canvas.set(xlim=(0, 1068), ylim=(595, 0))
    canvas.set_axis_off()
    canvas.set_zorder(10)
    for x, letter in [(50, "i"), (543, "j")]:
        canvas.text(x, 60, letter, ha="center", va="center", weight="black",
                    family="DejaVu Sans", fontsize=23)
    return canvas, make(144.5, 149.5, 325, 324), make(611, 139, 363, 320.5)


def trials(canvas, ax, colors):
    black, red, grey = colors[:3]
    means = [31, 47, 46.7, 61.2, 47.4, 60.8, 51.1, 63.5, 51.1, 60.5]
    errors = [6.8, 5.6, 7.4, 7.4, 6.4, 9, 6.7, 7.8, 10.6, 9.4]
    # 每组按低到高排列，横向错位用于展示相近的观察值。
    observations = [
        [6, 11.5, 15.5, 17.7, 26, 45.6, 49.2, 50.1, 59.4],
        [19, 32.2, 36.6, 45.8, 45.8, 53.4, 56.5, 58.7, 74.4],
        [20.6, 28.1, 32.9, 33.3, 34.3, 59.7, 60.4, 69.2, 84.4],
        [31.6, 37.1, 52.1, 55.5, 58.3, 58.9, 80, 86.7, 93.8],
        [21.8, 25.5, 33.8, 36.4, 45.6, 63.1, 63.8, 69, 69.7],
        [16.8, 32.9, 44.2, 50.9, 68, 70.3, 81, 90.5, 95.4],
        [18.9, 31.6, 38.8, 41.5, 52.8, 56.2, 59.8, 80, 81.8],
        [15.1, 41.2, 50.4, 69.5, 71.3, 71.6, 78.4, 83.2, 93.8],
        [8.8, 13.3, 25.4, 44, 44.8, 63.8, 81, 88.8, 92.7],
        [6.5, 21, 56.5, 60.5, 71, 77.6, 80.5, 82.1, 90.5]]
    offsets = [[0,0,-5,5,0,0,-5,5,0], [0,0,0,-5,5,0,-5,5,0],
               [0,0,5,-5,0,-3,3,0,0], [0,0,0,0,-5,5,0,0,0],
               [0,0,-5,5,0,5,-5,-5,5], [0,0,0,0,-5,5,0,0,0],
               [0,0,-5,5,0,0,0,-5,5], [0,0,0,0,5,-5,0,0,0],
               [0,0,0,5,-5,0,0,0,0], [0,0,0,0,0,0,-5,5,0]]
    centers = np.repeat(np.arange(5)*65.8+30.3, 2) + np.tile([-12, 12], 5)
    ax.bar(centers, means, width=16.7, color=grey, edgecolor=black, linewidth=1.4,
           yerr=errors, error_kw=dict(ecolor=black, capsize=3.5, capthick=1.35, lw=1.4))
    for i, values in enumerate(observations):
        ax.scatter(centers[i]+np.array(offsets[i]), values, s=46, c=[colors[i%2]],
                   linewidths=0, zorder=4)
    ax.set(xlim=(0,325), ylim=(0,100), yticks=np.arange(0,101,20))
    ax.set_xticks(centers[::2]+12, ["第%d次" % k for k in range(1,6)], fontsize=13)
    ax.set_xlabel("试次", fontsize=16, labelpad=8)
    ax.set_ylabel("静止时长占比（%）", fontsize=16, labelpad=10)
    for y, label, c in [(97, "基准组", black), (124, "试验组", red)]:
        canvas.scatter(151, y, s=115, color=c, lw=0)
        canvas.text(168, y, label, va="center", fontsize=16)
    canvas.plot([302,320,320,302], [97,97,126,126], lw=1.6, color="k")
    canvas.text(329,112,"$P$ = 0.0099", fontsize=17, va="center")


def volcano(canvas, ax, colors):
    black, _, _, up, down = colors
    rng = np.random.default_rng(8819)
    ax.set(xlim=(-10,10), ylim=(0,5), xticks=np.arange(-10,11,5), yticks=np.arange(6))
    ax.tick_params(length=7.5)
    ax.set_xlabel(r"$\log_2$（变化倍数）", fontsize=16, labelpad=6)
    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=19, labelpad=9)
    ax.axhline(1.32, ls=(0,(4.5,2.6)), lw=1.6, color="k")
    for x in [-1,1]:
        ax.scatter(np.full(28,x), np.linspace(1.36,4.9,28), color=black, s=9, lw=0)
    # 双侧分布在阈值外分色，正向长尾较多。
    for sign, n, color in [(-1, 1850, down), (1, 2800, up)]:
        y = rng.gamma(1.45, .42, n)
        y = y[y < (2.38 if sign < 0 else 3.25)]
        x = sign * y**.79 * rng.lognormal(-.09, .39, len(y))
        keep = (np.abs(x)<(2.65 if sign<0 else 3.85)) & (np.abs(x)<1.55*y+.92)
        x, y = x[keep], y[keep]
        significant = (np.abs(x)>1) & (y>1.30)
        for mask, col in [(~significant,black),(significant,color)]:
            ax.scatter(x[mask],y[mask],s=7.6,color=col,lw=0,clip_on=False)
    left = [(-4.35,2.3),(-3.9,1.65),(-2.6,3.02),(-2.16,2.95),(-1.74,2.32)]
    right = [(1.6,4.39),(4.15,4.53),(7.5,4.43),(7.78,4.07),(7.56,4),
             (4.8,4.06),(2.35,4.12),(3.22,4.01),(3.86,3.78),(4.32,3.56)]
    right += list(zip(rng.uniform(2.7,8.1,19),rng.uniform(2.1,3.55,19)))
    right += list(zip(rng.uniform(1.05,2.1,17),rng.uniform(2.55,4.1,17)))
    for pairs, c in [(left,down),(right,up)]:
        ax.scatter(*zip(*pairs),s=7.6,color=c,lw=0)
    for x, label, c in [(626,"试验组",up), (743,"基准组",down)]:
        canvas.scatter(x,117,s=74,color=c,lw=0)
        canvas.text(x+18,117,label,fontsize=16,va="center")
    for i,(x,y,end,h) in enumerate([(822,193,940,164),(826,340,944,256),
                                     (825,354,945,290),(834,351,942,318),
                                     (830,365,940,352)],1):
        canvas.scatter(x-6,y+1,s=7.6,color=up,lw=0)
        ax.plot([(x-792.5)/18.15,(end-792.5)/18.15],[(459.5-y)/64.1,(459.5-h)/64.1],
                lw=1.4,color="#231f20",zorder=5)
        canvas.text(947,h-2,f"指标{i}",va="center",fontsize=15.5)


if __name__ == "__main__":
    fig = plt.figure(figsize=(10.68,5.95))
    canvas, bars, points = panels(fig)
    colors = _resolve_colors()
    trials(canvas,bars,colors)
    volcano(canvas,points,colors)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

