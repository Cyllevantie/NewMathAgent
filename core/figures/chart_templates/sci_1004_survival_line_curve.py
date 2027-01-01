# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrow
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
                        "WenQuanYi Micro Hei", "DejaVu Sans"],
    "axes.unicode_minus": False, "svg.fonttype": "none", "mathtext.fontset": "stix",
    "axes.linewidth": 1.5, "lines.solid_capstyle": "butt", "lines.solid_joinstyle": "miter"
})


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)], pal[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.3), cmap(.8), cmap(.3)
    return "#d5d6d6", "#1b5e2e", "#818284"


W, H = 1903, 1575
fig = plt.figure(figsize=(W / 144, H / 144))
grey, green, outline = colors()
latin = ["Arial", "DejaVu Sans"]


def label(x, y, value, size=41, **kwargs):
    fig.text(x/W, 1-y/H, value, fontsize=size/2, va="center",
             ha=kwargs.pop("ha", "center"), **kwargs)


def line(x1, y1, x2, y2, width=3, color="black", **kwargs):
    fig.add_artist(Line2D([x1/W, x2/W], [1-y1/H, 1-y2/H],
                          lw=width/2, color=color, transform=fig.transFigure, **kwargs))


def arrow(x, y, length):
    fig.add_artist(FancyArrow(x/W, 1-y/H, 0, -length/H, width=4.3/W, head_width=16/W,
                              head_length=20/H, length_includes_head=True,
                              lw=0, fc="black", transform=fig.transFigure))


def significance(x, y, height, count):
    line(x, y, x, y+height)
    for cy in y + height/2 + (np.arange(count)-(count-1)/2)*24:
        for angle in np.arange(3)*np.pi/3:
            dx, dy = 9.6*np.cos(angle), 9.6*np.sin(angle)
            line(x+28-dx, cy-dy, x+28+dx, cy+dy, 4.2)


def axes(left, top, right, bottom, ymax, interval, step=False):
    ax = fig.add_axes([left/W, 1-bottom/H, (right-left)/W, (bottom-top)/H])
    xmax = 25 if step else 20
    ax.set(xlim=(0,xmax), ylim=(0,ymax), xticks=np.arange(0,xmax+1,5),
           yticks=np.arange(0,ymax+1,interval))
    ax.spines[["right","top"]].set_visible(False)
    ax.tick_params(length=3.5, width=1.5, labelsize=22, pad=3)
    ax.tick_params(axis="y", pad=2)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_family(latin)
    label((left+right)/2, bottom+93, "启动后时间（天）")
    label(left-(125 if step else 150), (top+bottom)/2,
          "状态维持率（%）" if step else "系统体积（立方毫米）", 40, rotation=90)
    return ax


def key(x, y, gap, step=False, width=3.5):
    for i, text in enumerate(("对照工况", "试验工况")):
        cy = y+i*gap
        if step:
            line(x-21, cy, x+21, cy, width, (outline,green)[i])
        else:
            line(x-21, cy, x+21, cy, width)
            line(x, cy, x, cy, 0, marker="o", markersize=10, markeredgewidth=1.5,
                 markerfacecolor=(grey, green)[i], markeredgecolor="black")
        label(x+45, cy, text, 39, ha="left")
    if not step:
        arrow(x, y+2*gap-19, 38)
        label(x+42, y+2*gap, "开始每日调节", 40, ha="left")


def trend(ax, days, control, trial, err_control, err_trial, stroke):
    for values, errors, fill in ((trial,err_trial,green), (control,err_control,grey)):
        ax.errorbar(days, values, yerr=errors, color="black", marker="o", ms=10,
                    mfc=fill, mec="black", mew=1.5, linewidth=.8,
                    capsize=5, elinewidth=stroke, capthick=stroke, clip_on=False,
                    zorder=4 if fill is grey else 3)


# 按图估读各时点均值、误差半宽及各阶梯转折位置。
for title, y, rule in [("系统 01（工况一）", 99, 137), ("系统 02（工况二）", 866, 907)]:
    label(950, y, title, 40)
    line(78, rule, 1820, rule)
for letter,x,y in [("A",102,180), ("B",1020,180), ("D",102,955), ("E",1034,955)]:
    label(x, y, letter, 62, weight="bold", family=latin)

a = axes(329,216,919,609,2500,500)
trend(a,[0,2,4,5,6,7,8,10,11,12,14,16],
      [0,4,55,123,186,190,271,533,630,867,1060,1844],
      [0,4,48,99,123,102,150,244,308,421,650,1023],
      [0,0,5,10,16,20,32,46,73,92,131,197],
      [0,0,3,8,14,16,15,25,30,48,110,174],.85)
key(371,225,56,width=1.7)
arrow(448,548,34)
significance(829,323,122,4)

b = axes(1214,216,1804,609,100,50,True)
b.step([0,16,18,19,20,21,22], [100,90,80,60,40,10,0], where="post", lw=1.75,
       color=green, clip_on=False)
b.step([0,16,17,18,20], [100,62.5,37.5,12.5,0], where="post", lw=2.25,
       color=outline, clip_on=False)
key(1255,278,47,True)
significance(1496,263,73,2)

d = axes(325,992,908,1381,1500,500)
trend(d,[0,1,2,3,4,5,7,9,11,13,15,17],
      [0,0,2,10,40,75,142,265,350,489,742,1186],
      [0,0,2,8,27,42,96,154,228,322,407,728],
      [0,0,0,2,7,10,13,24,27,63,81,146],
      [0,0,0,1,6,7,9,15,22,46,31,76],1.5)
key(381,1006,59,width=3)
arrow(443,1311,42)
significance(847,1070,120,4)

e = axes(1216,989,1799,1377,100,50,True)
e.step([0,17,21,23,24], [100,87.5,50,37.5,0], where="post", lw=2.25,
       color=green, clip_on=False)
e.step([0,18,19,20,21,22], [100,75,62.5,25,12.5,0], where="post", lw=2.25,
       color=outline, clip_on=False)
key(1270,1032,52,True,5)
significance(1501,1020,68,1)

fig.text(.005,.005," ",fontsize=1)
fig.text(.995,.995," ",fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
plt.close(fig)
