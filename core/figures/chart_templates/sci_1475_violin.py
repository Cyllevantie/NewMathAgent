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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12, .88, 4))
    return ["#ff0000", "#92259f", "#20bcdf", "#92d717"]


# 按参考图标尺估读的分布轮廓控制点（纵向位置、半宽）与箱线五数位置。
# 每组独立插值，轮廓与箱线均为矢量图元。
profiles = [
    ([165,177,190,201,210,218,227,235,243,251,261,267,278,291,316],
     [0,1,3,6,9,16,23,26,25,26,21,17,6,2,0], [187,227,242,256,291]),
    ([137,158,179,191,207,222,232,242,253,265,278,294,330],
     [0,.2,1.6,4,10,20,27,31,22,12,5,1,0], [182,224,239,252,287]),
    ([176,193,203,221,230,240,247,258,270,282,293,307],
     [0,1,5,13,24,34,38,21,9,5,1,0], [202,233,245,255,288]),
    ([118,153,178,193,206,222,235,243,252,260,271,285,314],
     [0,.2,1,4,9,20,34,41,27,9,3,1,0], [190,223,237,247,269]),
    ([145,164,181,197,212,224,238,256,263,277,291,304,313],
     [0,.4,2.5,4,6,11,18,27,25,11,5,1,0], [187,233,251,264,294]),
    ([137,194,222,235,245,259,263,267,274,284,295,306,330],
     [0,.2,1,4,14,39,39,41,35,16,5,1,0], [230,256,266,275,305]),
    ([129,153,169,188,205,217,230,241,252,263,276,290,315],
     [0,1,3,5,10,13,18,19,22,18,8,3,0], [160,218,239,255,296]),
    ([117,153,170,185,199,207,219,230,241,254,263,275,289,316],
     [0,.3,1,4,6,5,8,13,21,36,21,9,3,0], [184,228,247,257,284]),
]


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(9.2, 5.13), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 920), ylim=(513, 0))
    ax.set_axis_off()

    def line(x, y, c="black", w=1.55):
        ax.plot(x, y, color=c, lw=w, solid_capstyle="butt", solid_joinstyle="round")

    def label(x, y, s, size, align="center", **kw):
        ax.text(x, y, s, fontsize=size, ha=align, va="center", **kw)

    for j, (title, origin, scale, ticks) in enumerate([
        ("系统信号传递水平", 244.5, 229, [.5, .25, 0, -.25]),
        ("异常信号清除能力", 250, 142.5, [1, .5, 0, -.5]),
    ]):
        left = 117 + j * 417.5
        label(left + 172.5, 51, title, 21)
        line([left, left, left+345], [79,342,342], w=1.8)
        for tick in ticks:
            pos = origin - tick * scale
            line([left-9, left], [pos,pos])
            label(left-14, pos, f"{tick:.{2-j}f}".replace("-", "−"), 18, "right", family="Arial")
        for k, color in enumerate(colors):
            x = left + 49.2 + 82.1 * k
            ys, widths, (hi, q3, med, q1, lo) = profiles[4*j+k]
            y = np.linspace(ys[0], ys[-1], 400)
            r = PchipInterpolator(ys, widths)(y)
            line(np.r_[x-r, x+r[::-1]], np.r_[y, y[::-1]], color, 1.45)
            line([x,x], [hi,q3], color, 1.4)
            line([x,x], [q1,lo], color, 1.4)
            ax.add_patch(Rectangle((x-4,q3),8,q1-q3,fill=False,ec=color,lw=1.48))
            for level, width in [(hi,1.8), (med,4), (lo,1.8)]:
                line([x-width,x+width], [level,level], color, 1.4)
        for k, y in enumerate([130,106]):
            a = left + 49.2 + k*164.2
            line([a,a,a+82.1,a+82.1], [y+7,y,y,y+7],w=1.7)
            label(a+41, y-4, "***" if j == k == 0 else "****", 22, family="Arial")

    label(94,409,"区域",21)
    for i, (name, color) in enumerate(zip(
            ["小规模工况核心区域","大规模工况核心区域","小规模工况外围区域","大规模工况外围区域"], colors)):
        x, y = 192 + 346*(i//2), 393 + 54*(i%2)
        line([x,x],[y-21,y+21],color)
        ax.add_patch(Rectangle((x-19.5,y-13),39,26,ec=color,fc="white",lw=1.55,zorder=3))
        ax.plot([x-19.5,x+19.5],[y,y],color=color,lw=1.5,zorder=4)
        ax.plot(x,y,"o",ms=9.5,color=color,zorder=5)
        label(x+44,y+1,name,18,"left")
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
