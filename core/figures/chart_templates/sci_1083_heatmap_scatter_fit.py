# -*- coding: utf-8 -*-
"""分组指标与两两比较。矩阵及散点为据图估读的示意数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    colors = ["#6783ff", "#ffbd61", "#5fdb62", "#c578c1", "#b78954", "#db745f"]
    cmap = LinearSegmentedColormap.from_list("blue_scale",
        ["#ffffff", "#e0e1ff", "#b6b9ff", "#7f85fd", "#4352ff", "#002cff"])
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(6)]
        cmap = LinearSegmentedColormap.from_list("accent", ["white", colors[0]])
    if name := os.getenv("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(name)
    return colors, cmap


def draw():
    colors, cmap = resolve_colors()
    w, h, unit = 961, 668, .6
    fig = plt.figure(figsize=(w/120, h/120), facecolor="white")
    canvas = fig.add_axes([0, 0, 1, 1], xlim=(0,w), ylim=(h,0))
    canvas.axis("off")

    def label(x, y, s, size=21, ha="center", **kw):
        fig.text(x/w, 1-y/h, s, size=size*unit, ha=ha, va="center", **kw)

    def line(x1, y1, x2, y2, width=1.25, **kw):
        canvas.plot([x1,x2], [y1,y2], lw=width*unit, color=kw.pop("color","black"),
                    solid_capstyle="butt", **kw)

    for x, letter in [(52,"b"), (506,"c")]:
        label(x, 60, letter, 38, weight="bold", family="DejaVu Sans")

    groups = ["基准","甲组","乙组","丙组","丁组","混合"]
    modes = ["方式一","方式二","方式三"]
    # 热图与图例的方式顺序分别为 2、3、1 和 1、2、3。
    intensities = np.array([[3.2,6.1,0], [14.8,11.8,14.5], [12.5,14.2,9.1],
                       [6.8,5.4,2.1], [5.7,4.1,1.9], [13.4,11.5,13.6]])
    # 依据色标 5 和 10 的位置把相对色深换算为指标值。
    lower, upper = 5 - (492 - 418.5)*5/129.2, 10 + (289.3 - 180)*5/129.2
    values = lower + (upper-lower)*intensities/15
    xs, ys = 195.5+52*np.arange(4), 179.2+52*np.arange(7)
    canvas.pcolormesh(xs, ys, values, cmap=cmap, vmin=lower, vmax=upper,
                      edgecolors="black", linewidth=.85)
    for y, name in zip(ys[:-1]+26, groups[1:]+groups[:1]):
        label(172, y, name, 21, "right")
        line(184, y, xs[0], y)
    line(xs[0],493.5,xs[-1],493.5)
    for x, name in zip(xs[:-1]+26, [modes[1],modes[2],modes[0]]):
        label(x,529,name,15)
        line(x,493.5,x,505.5)

    scale = np.linspace(0,1,256)
    canvas.pcolormesh([369,392.5], np.linspace(492,180,257), scale[:,None],
                      cmap=cmap, edgecolors="face", linewidth=.15)
    canvas.add_patch(plt.Rectangle((369,180),23.5,312,fill=False,lw=.8))
    for n, y in [(5,418.5),(10,289.3)]:
        line(392.5,y,403.5,y)
        label(413,y,str(n),22,"left")
    label(465,336,"有效类别数",25,rotation=270)

    label(774,156,"两两置换方差分析",25)
    label(523,350,"校正后概率的负对数 $-\\log_{10} P$\n（与对照组的差异）",23,rotation=90)
    left, bottom = 633.3, 490.6
    line(left,209,left,bottom)
    line(left,bottom,914.8,bottom)
    def ordinate(value):
        return bottom - value*112.56
    for tick in np.arange(0,2.6,.5):
        y = ordinate(tick)
        line(622.4,y,left,y)
        label(610,y,"0" if not tick else f"{tick:.1f}",22,"right")
    line(left,ordinate(1.3),910,ordinate(1.3),2.3,color="#474747",
         linestyle=(0,(5.5,2.6)),dash_capstyle="round")
    # 每一行对应一个组，列依次对应圆、三角和方形。
    points = [[.332,.59,.755],[1.716,1.102,1.99],[.98,.936,.535],
              [1.716,.096,1.46],[1.99,1.99,1.99],[1.49,1.716,1.806]]
    jitters = [(0,-5,5),(0,0,0),(5,-5,0),(0,0,0),(0,5,-5),(0,-5,5)]
    for i, (group, row, offsets) in enumerate(zip(groups,points,jitters)):
        x = 662.6 + 44.1*i
        line(x,bottom,x,501.6)
        label(x-9,533,group,21,rotation=45)
        for z, marker, value, offset in zip([4,3,2],"o^s",row,offsets):
            canvas.scatter(x+offset,ordinate(value),s=(19*unit)**2,marker=marker,
                           facecolor=matplotlib.colors.to_rgba(colors[i],.81),
                           edgecolor="black",linewidth=.9,zorder=z)
    for x, y, marker, name in zip([646.4,758.5,858.4],[605.2,606,609],"o^s",modes):
        canvas.scatter(x,y,marker=marker,s=(31.4*unit)**2,facecolor="white",
                       edgecolor="black",linewidth=1.55)
        label(x+23,y,name,17,"left")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

