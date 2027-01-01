# -*- coding: utf-8 -*-
"""双工况排序图。数据按参考图刻度估读，短横线为单个观测值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D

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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.18), cmap(.81)
    return "#1671B9", "#C41020"


# 顺序与横轴一致，末三列依次是联合基准、对照一和对照二。
early = [
    .22,-1.9,-.34,.72,.93,-.22,-.5,-1.72,-4.69,.17,
    .28,-1.4,-.72,1.5,-2.08,-2.16,-1.36,.36,-.72,-.95,
    -1.96,0,.36,-3.2,-1.65,.47,-.95,-.2,-.56,-1.22,
    -1.22,-2.05,-2.03,-1.73,-3.38,-.32,-1.96,-.22,-1.33,.43,
    -3.77,-2.23,-4.04,-.27,-2.55,-1.36,1.05,-2.48,-.56,-4.04,
    -2.66,-2.57,-5.44,-8.18,-3.15,-4.55,-5.25,-3.65,-7.22,-4.46,
    0,3.22,2.18]
late = [
    1.42,1.13,.97,.67,.67,.66,.46,.1,-.02,-.13,
    -.14,-.17,-.2,-.2,-.24,-.26,-.29,-.31,-.31,-.35,
    -.39,-.49,-.53,-.55,-.58,-.67,-.81,-.81,-.87,-1.1,
    -1.11,-1.11,-1.12,-1.19,-1.2,-1.23,-1.27,-1.4,-1.41,-1.48,
    -1.55,-1.61,-1.61,-1.65,-1.91,-2.05,-2.2,-2.35,-2.63,-2.71,
    -3,-3.49,-3.58,-3.96,-3.96,-4.75,-4.95,-4.95,-6.35,-6.67,
    0,2.17,3.78]


def draw():
    blue, red = _resolve_colors()
    w, h = 3482, 928
    plt.rcParams["savefig.pad_inches"] = 0
    fig = plt.figure(figsize=(w/120, h/120), dpi=120)
    ink = "#11100E"
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()

    def line(x1, y1, x2, y2, color=ink, lw=1.7, cap="projecting"):
        ax.plot([x1, x2], [y1, y2], color=color, lw=lw, solid_capstyle=cap)

    def label(x, y, s, size=20, color=ink, **kwargs):
        ax.text(x, y, s, va="center", fontsize=size, color=color, **kwargs)

    def mark(x, y, color):
        line(x-14.3, y, x+14.3, y, color, 6.85, "round")

    # 纵轴在 3 附近断开，上段跨度为两个单位。
    def ordinate(v):
        return 224 - (v-3)*49.25 if v >= 3 else 385 - 30.2*v

    ax.add_patch(Rectangle((3218,151.5),185.5,535.5,fc="#D8D8DA",ec="none"))
    line(272,687,3404,687)
    line(272,687,272,295)
    line(272,224,272,125.5)
    for y in [224,295]:
        line(251,y+21,293,y-21,cap="butt")
    for v in (-10,-5,0,3,5):
        y = ordinate(v)
        if v != 3:
            line(241,y,272,y)
        label(229,y-1,str(v),20.5,ha="right",fontfamily="Arial")
    ax.scatter(np.arange(272,3404,16.33),np.full(len(np.arange(272,3404,16.33)),385),
               s=11.5,c=ink,linewidths=0,zorder=1.8)
    labels = [f"指标{i:02d}" for i in range(1,61)] + ["联合基准组","对照一","对照二"]
    for i, (a,b,name) in enumerate(zip(early,late,labels,strict=True)):
        x = 304.8 + i*48.975
        line(x,687,x,718)
        # 斜排字形沿法向间距为 34.6，保持至少 4 个单位的字间留白。
        glyph = TextPath((0,0), name, size=30)
        box = glyph.get_extents()
        assert box.height + 4 < 48.975 / np.sqrt(2)
        trans = (Affine2D().translate(-box.x1, -box.y0-box.height/2)
                 .scale(1,-1).rotate_deg(-45).translate(x,733))
        ax.add_patch(PathPatch(glyph, transform=trans+ax.transData, fc=ink, ec="none"))
        if i == 60:
            mark(x,385,"#171717")
        else:
            mark(x,ordinate(b),red)
            mark(x,ordinate(a),blue)
    label(73,99,"E",38,"#171717",fontweight="bold",fontfamily="Arial")
    label(148,418,r"相对于联合基准组的变化倍数（$\log_2$）",20,ha="center",rotation=90)
    mark(313.6,125.7,blue)
    mark(564,125.7,red)
    label(353,124,"初期，10周",20,blue)
    label(594,124,"后期，68周",20,red)
    label(298,175,"信号持续性（各指标在目标系统内的相对信号强度，按后期组数值降序排列）",20)
    label(3307,131,"对照组",20,"#9F9F9F",ha="center")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

