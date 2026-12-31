# -*- coding: utf-8 -*-
"""按参考图估读的变化轨迹、分布与分组统计，数据仅用于图形演示。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap:
        return plt.get_cmap(cmap)([.14, .77])
    return "#343434", "#ED1C24"


def main():
    dark, red = _resolve_colors()
    fig = plt.figure(figsize=(6.05, 7.21))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 605), ylim=(721, 0))
    ax.set_axis_off()

    def line(xs, ys, w=2.4, color="black"):
        ax.plot(xs, ys, color=color, lw=w*.72, solid_capstyle="butt", solid_joinstyle="miter")

    def label(x, y, s, size=26, rot=0, bold=False, align="center"):
        ax.text(x, y, s, fontsize=size*.72, va="center", ha=align, rotation=rot,
                fontweight="bold" if bold else "normal",
                fontfamily="Arial" if s.isascii() else "sans-serif")

    def scale(x, y, height, width, step, w):
        line([x, x, x+width], [y-height, y, y], w)
        for i in range(int(8000/step if step == 2000 else 5)+1):
            h = y - height*i/(4 if step == 2000 else 5)
            line([x-10, x], [h, h], w)
            label(x-13, h, str(i*step), 26 if x == 98 else 28, align="right")

    label(188, 75, "系统", 30)
    label(246, 68, "乙组", 21)
    scale(98, 291, 186, 233, 100, 2.1)
    for i in range(7):
        x = 98 + i*233/6
        line([x,x], [291, 301 if i%2 == 0 else 296], 2.2)
        if i%2 == 0:
            label(x, 319, str(i*7//2))
    label(217, 342, "时间（天）", 25)
    # 每行是一条独立轨迹，各列对应共同的观测时间。
    days = np.array([0, 3.5, 5, 7, 8.5, 10, 12, 14, 17, 19, 21])
    values = [
        [0,26,35,41,47,55,66,81,107,163,222],
        [0,20,27,32,38,42,56,86,119,124,127],
        [0,24,31,40,46,50,66,64,64,94,145],
        [0,21,24,34,42,42,46,53,58,81,114],
        [0,24,31,45,46,55,64,84,106,99,116],
        [0,17,20,25,31,40,43,42,57,64,91],
        [0,23,35,51,51,49,54,61,67,77,78],
        [0,16,23,24,26,28,31,36,40,53,65],
        [0,29,35,42,51,60,67,81,103,99,137],
        [0,25,33,37,47,52,58,49,77,99,105],
        [0,21,24,34,34,39,44,40,60,64,61],
        [0,16,26,37,45,48,54,53,68,89,99],
        [0,18,27,29,36,41,46,48,67,67,83],
        [0,21,33,42,48,53,56,58,72,74,67],
        [0,27,35,38,43,49,61,61,66,88,128],
        [0,21,27,33,39,43,44,52,83,98,104]]
    for row in values:
        line(98+days*233/21, 291-np.array(row)*.372, 2, red)

    label(494, 52, "第 21 天", 28)
    label(371, 189, "总体积（立方毫米）", 24, 90)
    label(340, 536, "指标一（平均强度）", 25, 90)
    for top in (True, False):
        x0, y, ht, step, centers, width, means, errors, bracket = (
            (442,290,192.5,100,[477,529],32,[294,101],[31,20],91) if top else
            (435,640,203,2000,[472,527],34,[5800,3850],[580,640],428))
        scale(x0, y, ht, 564-x0, step, 2.5 if top else 2.9)
        unit = ht/(500 if top else 8000)
        for j, center in enumerate(centers):
            h, e = means[j]*unit, errors[j]*unit
            ax.add_patch(Rectangle((center-width/2,y-h),width,h,
                                   fc=[dark,red][j], ec="black", lw=1.9))
            line([center]*2, [y-h-e,y-h+e], 2.8)
            for edge in [y-h-e, y-h+e]:
                line([center-9, center+9], [edge]*2, 2.8)
            line([center]*2, [y,y+11], 2.6)
            label(center, y+28, ["甲组","乙组"][j], 22)
        a, b = centers
        line([a,a,b,b], [bracket+10,bracket,bracket,bracket+10], 2.3)
        label((a+b)/2, bracket-2, "***" if top else "*", 33, bold=True)

    for marker, size, xs, ys in [
        ("o",7.6,[477,464,473,482,491,477,477,477],[107,163,165,168,166,200,212,225]),
        ("s",7.6,[529,522,529,535,517,523,529,534,541,518,529,541],
         [204,234,240,246,254,242,256,259,254,265,262,267]),
        ("o",10.8,[459,485,459,485,472,472,472],[445,447,482,488,502,518,552]),
        ("s",10.8,[527]*7,[478,493,517,532,550,565,600]),
        ("s",10.8,[527],[589])]:
        ax.scatter(xs,ys,s=(size*.72)**2,c="black",marker=marker,lw=0,zorder=4)

    label(44,403,"I",34,bold=True)
    for left, col, name in [(89,dark,"甲组"),(194,red,"乙组")]:
        ax.add_patch(Rectangle((left+1.8,420),38,19,fc=dark if left==89 else "white",ec=col,lw=2.8))
        label(left+72,430,name,24)
    # 两条频数分布共用一个横向标尺，低频区保留细小起伏。
    traces = [
        [(94,640),(150,639),(162,636),(170,632),(177,628),(185,619),(190,620),
         (195,625),(199,622),(202,623),(207,619),(211,620),(215,614),(219,585),
         (224,565),(228,529),(234,494),(238,510),(243,565),(248,622),(251,634),(257,640),(284,640)],
        [(94,458),(97,633),(99,640),(120,640),(142,638),(160,632),(166,622),
         (174,614),(180,592),(185,573),(188,579),(191,575),(195,581),(199,578),
         (203,598),(208,596),(212,600),(216,593),(220,592),(225,575),(229,570),
         (233,531),(237,480),(243,507),(247,566),(253,614),(257,635),(261,640),(284,640)]]
    for j, points in enumerate(traces):
        xx, yy = np.transpose(points)
        grid = np.arange(94,285)
        profile = np.interp(grid,xx,yy)
        profile += np.random.default_rng(731+j).normal(0,.85,len(grid))*np.clip((640-profile)/22,0,1)
        if j:
            line(grid,profile,2.9,red)
        else:
            ax.fill_between(grid,profile,641,color=dark,lw=0)
    ax.add_patch(Rectangle((94,451),190,190,fill=False,ec="black",lw=2.3,zorder=5))
    label(69,577,"样本计数",26,90)
    label(131,662,"指标一",24)
    for start,end in [((70,506),(70,450)),((171,661),(283,661))]:
        ax.annotate("",xy=end,xytext=start,
                    arrowprops=dict(arrowstyle="->,head_length=12,head_width=6",lw=2.8,
                                    color="black",shrinkA=0,shrinkB=0),fontsize=1)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
