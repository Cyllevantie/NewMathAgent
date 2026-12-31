# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12, .88, 4))
    return ["#929cd1", "#b5d8cb", "#e3eb81", "#e59871"]


# 依照参考图估计各高度处的半宽及箱线位置，坐标以图面左上角为原点。
profiles = [
    [(233,0),(248,1),(257,4),(272,4),(279,8),(286,16),(293,27),
     (298,31),(302,39),(305,27),(309,17),(315,10),(324,6),(336,8),
     (345,5),(354,1),(368,0)],
    [(239,0),(255,1),(273,4),(280,3),(289,8),(296,16),(299,29),
     (302,40),(305,29),(313,22),(322,15),(332,8),(339,8),(351,3),(359,1),(372,0)],
    [(242,0),(259,1),(277,3),(290,6),(296,12),(302,29),(307,22),
     (315,17),(325,14),(336,13),(347,9),(359,2),(367,1),(385,0)],
    [(245,0),(262,1),(277,5),(292,5),(297,9),(302,22),(307,19),
     (316,22),(324,21),(334,17),(344,10),(358,4),(369,1),(383,0)]
]
boxes = [(263,291,302,311,341), (274,302,309,320,345),
         (281,303,317,333,358), (274,303,317,331,355)]


def draw():
    fig = plt.figure(figsize=(5.71, 4.96), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 571), ylim=(496, 0))
    ax.set_axis_off()

    def label(x, y, value, size=13, angle=0, **kwargs):
        ax.text(x, y, value, fontsize=size, fontweight="bold", color="#111111",
                rotation=angle, ha=kwargs.pop("ha","center"), va="center", **kwargs)

    def line(x1, y1, x2, y2, width=1.55, color="#181818", **kwargs):
        ax.plot([x1, x2], [y1, y2], lw=width, color=color,
                solid_capstyle="butt", **kwargs)

    label(51, 54, "E", 23)
    label(150, 76, "-50单位", 12)
    label(252, 58, "起点")
    label(508, 58, "终点")
    line(154, 95, 255, 95, 2.1)
    line(419, 91, 456, 91, 2.1)
    for x in (425, 431):
        line(x, 86 if x == 425 else 80, x+18, 103 if x == 425 else 98, 2.1)
    for x, w, h in ((254, 166, 36), (456, 49, 39)):
        ax.add_patch(Rectangle((x,71), w,h, fc="#e0e0e0", ec="none"))
    label(346, 88, "主区段", 13.5)
    for x, end in ((154,133), (250,504)):
        line(x, 96, end, 221, 2.1, linestyle=(0, (3.4, 3.3)))
    label(308, 195, "-50单位至起点", 13)

    for x in (186, 274.5, 362.5, 451):
        line(x, 221, x, 392, 1.1, "#e9e9e9")
    for y in np.arange(236.5, 390, 22):
        line(134, y, 504, y, 1.2, "#e2e2e2")
    ax.add_patch(Rectangle((134,221), 369.5,171, fc="none", ec="#595959", lw=1.1))
    line(134,302.5,504,302.5,1.9, linestyle=(0,(7,6)), zorder=3.5)
    for y, t in zip((257,302,343,386), ("5","0","-5","-10")):
        label(129,y,t,13,ha="right")
    label(66,294,"指标16-5占用率",13,90)
    label(90,294,"相对基准的对数比值",12.4,90)
    label(115,415,"工况",13.5)
    label(489,446,"n=3751",13.5)
    groups = [(186,"10分","***"), (274.5,"30分","****"),
              (362.5,"2时","****"), (451,"6时","****")]
    for i, ((x, time, stars), profile, stats, color) in enumerate(
            zip(groups, profiles, boxes, _resolve_colors())):
        heights, widths = np.array(profile).T
        y = np.linspace(heights[0], heights[-1], 401)
        w = PchipInterpolator(heights,widths)(y)
        ax.fill_betweenx(y,x-w,x+w,facecolor=color,edgecolor="#242424",lw=1.7,zorder=3)
        upper, q3, mid, q1, lower = stats
        for a, b in ((upper,q3),(q1,lower)):
            line(x,a,x,b,1.45,zorder=4)
        ax.add_patch(Rectangle((x-5.2,q3),10.4,q1-q3,fc="none",ec="#171717",
                               lw=1.6,zorder=4))
        line(x-5.2,mid,x+5.2,mid,1.6,zorder=4)
        ax.plot(x,mid,"o",ms=4.7,mew=1.9,mec="black",mfc=color,zorder=5)
        label(x,231-i,stars,8.0)
        label(x+4 if i else x,415,time,13)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

