# -*- coding: utf-8 -*-
"""时间轴与分组统计。各观测值、柱高和误差依照参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import PathPatch, Polygon
from matplotlib.path import Path as MPath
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
plt.rcParams["savefig.pad_inches"] = 0

def resolve_colors():
    base = ["#070303", "#659880", "#ff8040", "#4c82c5", "#ef3827", "#665099"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06, .92, 6))
    return base

def timeline(ax, accent):
    # 局部坐标中构造输入装置的杆、刻度筒和尖端。
    transform = Affine2D().rotate_deg(39.4).translate(98, 70) + ax.transData
    def block(x, width, height, color):
        h = height / 2
        ax.add_patch(Polygon([(x,-h),(x+width,-h),(x+width,h),(x,h)],
                             transform=transform, facecolor=color, edgecolor="black", lw=.57))
    block(0, 15, 1.3, "#efd6d2")
    block(0, 1.8, 5, "#e7b6b3")
    block(13, 26, 4, "#fffefe")
    block(13, 1.4, 5.8, "#b5b5b5")
    block(16, 10, 2.9, "#555555")
    block(26, 12, 3.2, "#c6e0be")
    for x in range(17,39,2):
        ax.plot([x,x], [-2,-.5 if x % 4 == 1 else -1], color="black", lw=.56, transform=transform)
    ax.plot([39,57], [0,0], transform=transform, color="black", lw=1.1)
    ax.plot([143,143,452], [108,115,115], color="black", lw=2, solid_joinstyle="miter")
    ax.add_patch(Polygon([[447,109],[462,115],[447,121],[451,115]], color="black", lw=0))
    ax.plot([350,350], [111,115], color="black", lw=1.8)
    drop = MPath([(351,76),(355,86),(360,91),(360,95),
                  (360,107),(342,107),(342,95),(342,91),(347,86),(351,76)],
                 [MPath.MOVETO] + [MPath.CURVE4]*9)
    ax.add_patch(PathPatch(drop, facecolor=accent, lw=0))

def draw():
    colors = resolve_colors()
    fig = plt.figure(figsize=(512/72,526/72))
    ax = fig.add_axes([0,0,1,1], xlim=(0,512), ylim=(526,0))
    ax.set_axis_off()
    def label(x,y,s,size=20,**opts):
        ax.text(x,y,s,fontsize=size,ha="center",va="center",**opts)
    label(50,53,"b",31,weight="black",family="DejaVu Sans",color="#241915")
    label(142,56,"信号源 + 输入项",19)
    timeline(ax, "#eb2425" if matplotlib.colors.to_hex(colors[0]) == "#070303" else colors[4])
    label(165,132,"第0天",18)
    label(350,132,"14")
    baseline = 408
    unit = 28.33
    def y(value):
        return baseline - unit*np.asarray(value)
    # 同一高度的点横向排开。每组分别给出柱高、误差、点形与各层计数。
    groups = [
        ("对照", .60, .09, "o", [(.40,3),(.80,3)]),
        ("工况甲", .93, .22, "s", [(.40,2),(.80,2),(1.60,2)]),
        ("工况乙", .94, .23, "^", [(.40,1),(.80,3),(1.60,2)]),
        ("工况丙", .85, .28, "v", [(.20,1),(.40,1),(.80,3),(1.60,2)]),
        ("工况丁",5.28, .68, "D", [(3.2,2),(6.4,4)]),
        ("工况戊",2.22, .48, "o", [(.80,1),(1.6,2),(3.2,3)]),
    ]
    for i,(name,avg,err,marker,rows) in enumerate(groups):
        x = 159 + i*56.6
        color = colors[i]
        ax.bar(x,-unit*avg, bottom=baseline,width=26, facecolor="none",edgecolor=color,lw=2.2)
        ax.errorbar(x,y(avg),yerr=unit*err,fmt="none",ecolor=color,elinewidth=2.1,
                    capsize=7.5,capthick=2.1)
        for val,n in rows:
            spacing = 6.5 if marker=="D" else 9.9
            if n==2 and ((i==1) or (i==3 and val==1.6)):
                spacing = 19.7
            shift = (-9.8 if val==.2 else 9.8) if i==3 and n==1 else 0
            points = x + shift + spacing*(np.arange(n)-(n-1)/2)
            ax.scatter(points,np.full(n,y(val)),s=60 if marker=="D" else 105,
                       marker=marker,c=[color],linewidths=.6,zorder=4)
        ax.plot([x,x], [408,417], color="black", lw=1.25)
        ax.text(x+6,430,name,ha="right",va="center",rotation=45,rotation_mode="anchor",fontsize=18)
    ax.plot([130.6,130.6,472],[y(8),408,408],color="black",lw=1.23,solid_capstyle="butt")
    for v in range(0,9,2):
        ax.plot([121,130.6],[y(v)]*2,color="black",lw=1.2)
        label(107,y(v),str(v),20)
    label(75,295,"目标信号响应强度（×10³）",18.8,rotation=90)
    for j,(end,top,title) in enumerate([(215.5,340,"不显著"),(272,299,"不显著"),
                                        (328.5,261,"不显著"),(385.4,205,"$P$ = 0.00003"),
                                        (441.8,176,"$P$ = 0.0037")]):
        ax.plot([159.4,159.4,end,end],[top+10.8,top,top,top+10.8],
                lw=2.3,color="black",solid_joinstyle="miter",solid_capstyle="butt")
        label((159.4+end)/2,top-13.5,title,17 if j<3 else 20)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

