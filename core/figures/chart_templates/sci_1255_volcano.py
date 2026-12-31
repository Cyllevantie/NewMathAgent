# -*- coding: utf-8 -*-
"""三色火山图。散点分布和重点坐标按参考图估读，编号为匿名占位符。"""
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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.48, .85, .12])
    return ["#bfbfbf", "#ef1919", "#357fbe"]


def cloud():
    rng = np.random.default_rng(8790)
    # 中部近零值密集，外缘随横向距离逐渐发散。
    x = rng.normal(0, .73, 1160)
    y = np.maximum(0, abs(x) * rng.normal(1.02, .39, len(x)) - .23)
    keep = (y < 1.30103) | ((abs(x) < 1) & (y < 2.35))
    x, y = x[keep], y[keep]
    for sign, count in [(-1, 16), (1, 35)]:
        x = np.r_[x, sign * (1 + rng.gamma(1.7, .50, count)).clip(1, 3.25)]
        y = np.r_[y, rng.uniform(.25, 1.3, count)]
    yield np.r_[x, .96, 4.98, 3.42], np.r_[y, 3.69, 1.28, 1.28]
    # 两侧按显著性分层估计点数与水平分散度。
    for sign, counts in [(1, [79, 50, 35, 29, 19, 9]), (-1, [55, 49, 31, 17, 12, 4])]:
        x, y = [], []
        for lo, hi, n in zip([1.302,1.85,2.5,3.1,3.7,4.2], [1.85,2.5,3.1,3.7,4.2,4.75], counts):
            v = rng.uniform(lo, hi, n)
            centre = .83*v + .35 if sign > 0 else .71*v + .16
            u = centre + rng.normal(0, .56, n)
            u = np.where(u < 1, 2-u, u)
            x.extend(sign*u)
            y.extend(v)
        if sign > 0:
            x += [6.42,6.82,6.36,7.54,5.92,5.92,5.92,5.04,5.04,4.53,4.55,3.75]
            y += [1.56,4.73,4.63,4.73,3.78,4.02,4.14,2.81,2.94,2.51,2.93,1.84]
        else:
            x += [-3.71,-3.73,-3.87,-3.49,-3.11,-3.37,-2.89,-1.62]
            y += [1.52,3.33,2.66,3.91,4.73,4.64,4.73,3.57]
        yield x, y


def draw():
    fig = plt.figure(figsize=(8.89, 8.04), dpi=100)
    ax = fig.add_axes([109/889, 152/804, 740/889, 526/804])
    ax.set(xlim=(-6.1,8.2), ylim=(-.32,6.82))
    ax.set_xticks([-4,0,4,8])
    ax.set_yticks([0,2,4,6])
    ax.set_xticks([-6,-2,2,6], minor=True)
    ax.set_yticks([1,3,5], minor=True)
    ax.set_axisbelow(True)
    ax.grid(which="major", color="#ebebeb", lw=1.85)
    ax.grid(which="minor", color="#ebebeb", lw=.98)
    ax.tick_params(which="both", length=0, pad=7, labelsize=16)
    ax.spines[:].set_visible(False)
    ax.set_xlabel(r"$\log_{2}$ 变化倍数", fontsize=19, labelpad=9)
    ax.set_ylabel(r"$-\log_{10}$（校正后 $P$ 值）", fontsize=19, labelpad=9)
    fig.text(.043,.93,"b",fontfamily="DejaVu Sans",weight="bold",fontsize=27,va="center")
    fig.text(.087,.91,"火山图：工况甲与工况乙对比",fontsize=18.7,va="center")
    pal = colors()
    for (x,y), c, name in zip(cloud(), pal, ["差异不显著","工况甲上调","工况乙上调"]):
        ax.scatter(x,y,s=35,c=[c],alpha=.78,lw=0,label=name)
    for t in [-1,1]:
        ax.axvline(t, color="black", ls=(0,(3.6,3.45)),lw=1.72)
    ax.axhline(-np.log10(.05),color="black",ls=(0,(3.6,3.45)),lw=1.72)
    # 每条记录给出重点坐标、编号位置和引线起点。
    marks = [
        (-5.45,6.48,-4.48,6.64,None), (-4.71,5.13,-5.03,4.92,None),
        (-3.48,5.45,-3.08,5.65,None), (5.23,6.50,3.97,6.65,(4.42,6.64)),
        (5.63,6.50,5.92,6.65,None), (7.42,6.50,7.02,6.65,None),
        (4.88,6.12,5.14,6.28,None), (6.17,6.5,7.55,6.27,None),
        (5.96,6.34,6.20,5.91,(6.19,6.05)), (3.37,5.54,2.91,5.72,None),
        (4.61,5.82,4.31,5.61,None), (4.,5.09,2.95,5.26,(3.64,5.24)),
        (4.31,4.84,3.24,4.90,(3.83,4.91)), (4.79,4.73,5.16,4.98,None),
        (4.83,4.38,4.05,4.53,None), (4.65,4.19,5.13,4.08,None)]
    for i,(x,y,tx,ty,lead) in enumerate(marks,1):
        if i == 15:
            ax.scatter(x,y,s=232,facecolor="#ffff00",edgecolor="black",lw=2.3,zorder=5)
        else:
            ax.scatter(x,y,s=35,color=pal[2 if i<=3 else 1],alpha=.78,lw=0)
        if lead:
            ax.plot([x,lead[0]],[y,lead[1]],c="black",lw=.95)
        ax.text(tx,ty,f"项{i:02d}",ha="center",va="center",fontsize=15.7)
    ax.legend(loc="center",bbox_to_anchor=(.5,-.188),ncol=3,frameon=False,
              fontsize=15.7,handlelength=.58,handletextpad=.32,columnspacing=1.12)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(.0115,.012," ",fontsize=1)
    fig.text(.988,.986," ",fontsize=1)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
