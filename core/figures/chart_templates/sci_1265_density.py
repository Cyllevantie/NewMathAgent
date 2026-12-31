# -*- coding: utf-8 -*-
"""双福克态分束与拉比耦合。坐标按 1056 × 712 的设计稿标定。"""
import os
import sys
from pathlib import Path
from math import comb

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Circle, FancyBboxPatch, PathPatch
from matplotlib.path import Path as Curve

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


def colors():
    base = ["#E78662", "#197A99", "#177600", "#9E2053", "#D3D3D3"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        base[:4] = [p[i % len(p)] for i in range(4)]
    elif os.getenv("NMA_FIG_CMAP"):
        base[:4] = list(plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.8, .32, .6, .12]))
    return base


def draw():
    fig = plt.figure(figsize=(1056/144, 712/144))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1056), ylim=(712, 0))
    ax.set_axis_off()
    orange, blue, green, red, gray = colors()

    def label(x, y, s, size=26, **kw):
        ax.text(x, y, s, ha="center", va="center", fontsize=size/2,
                math_fontfamily="dejavusans", **kw)

    def line(x, y, u, v, width=2.2, color="black"):
        ax.plot([x,u], [y,v], color=color, lw=width/2, solid_capstyle="butt", zorder=2)

    def head(end, direction, length, width, color):
        d = np.asarray(direction)/np.linalg.norm(direction)
        n = np.array([-d[1], d[0]])
        tail = end-length*d
        ax.add_patch(Polygon([end, tail+width*n/2, end-.76*length*d, tail-width*n/2],
                             fc=color, ec="none", zorder=3))

    def arrow(x, y, u, v, color="black", width=2.2, length=13, span=11):
        d = np.array([u-x, v-y])
        stop = np.array([u,v])-.73*length*d/np.linalg.norm(d)
        line(x, y, *stop, width, color)
        head(np.array([u,v]), d, length, span, color)

    for x0, cx, ticks, scale in [(73.4,300,[.5,1.],169), (595.4,822,[.1,.2,.3],541)]:
        arrow(x0,245.3,x0,33)
        arrow(x0-1,244.2,x0+458,244.2)
        label(x0-22,36,"$P$",26)
        for t in ticks:
            y = 244.2-t*scale
            line(x0-8,y,x0,y,1.3)
            label(x0-36,y-1,f"{t:.1f}",22)
        for k in range(-3,4):
            x = cx + k*59.5
            line(x,244,x,250.6,1.25)
            label(x,271,str(k).replace("-","−"),22)
        label(cx,311,"$(N_{+}-N_{-})/2$",26)
        if cx == 300:
            ax.bar(cx, -scale, bottom=244.2, width=22.7, color=orange, ec="black", lw=1.1)
        else:
            # 6 个粒子经均衡分束后只在偶数占据通道出现。
            for k in range(4):
                prob = comb(2*k,k)*comb(6-2*k,3-k)/64
                ax.bar(cx+(2*k-3)*59.5, -prob*scale, bottom=244.2, width=22.3,
                       color=blue, ec="black", lw=1.1)
    label(11,10,"a",36,weight="black",family="DejaVu Sans")
    label(186,99,"双福克态")
    label(424,101,"50:50")
    label(421,146,"分束器")
    ax.add_patch(PathPatch(Curve([(338,200),(398,182),(459,180),(510,196)],
                                 [Curve.MOVETO]+[Curve.CURVE4]*3), fill=False,
                           ec=green, lw=2.2))
    head(np.array([521.5,200.4]),[1,.34],17,14,green)

    label(13,408,"b",37,weight="black",family="DejaVu Sans")
    arrow(224,673,224,447)
    arrow(223,672.3,372.8,672.3)
    label(187,420,"能量")
    label(165,478,"$m_F=-1$")
    label(165,625,"$m_F=+1$")
    label(391,660,"$m_F$")
    for x in [265,299,334]:
        line(x,672,x,679,1.3)
    label(299,700,"−1  0  +1",24)
    label(465,414,"50:50 拉比")
    label(465,447,"耦合")
    arrow(414,497,527.6,610.6,green,4.5,18,14)
    arrow(414,610,527.6,496,green,4.5,18,14)

    def particle(x,y,c,r=7):
        ax.add_patch(Circle((x,y), r, fc=c, ec="black", lw=.61, zorder=4))

    def levels(x, start, radius):
        ax.add_patch(FancyBboxPatch((x-56.1,441.2),112.2,210.1,
                     boxstyle=f"round,pad=0,rounding_size={radius}",fc=gray,ec="none"))
        for y in np.arange(start,432,10.55):
            line(x,y,x,min(y+7.3,433),3.8,"#696969")
        for y,dx in [(490.3,-21),(560.1,-1.5),(637.1,21)]:
            line(x+dx-28,y,x+dx+28,y,4.8)
        particle(x-1.5,553.2,red,14.1)

    levels(300.2,376.5,14)
    for dx in [-21,0,21]:
        particle(279.2+dx,476.3,orange)
        particle(321.2+dx,623.2,orange)
    label(348,535,"凝聚态",23)
    arrow(291.7,532,284.6,496,red,2.1,13,10)
    arrow(305.7,574,313,610.6,red,2.1,13,10)

    for i,x in enumerate([643.6,762.6,881.6,1000.5]):
        levels(x,334.5 if i in (0,3) else 376.5,21)
        for n,cx,cy in [(6-2*i,x-19.5,476.3),(2*i,x+22,623.2)]:
            for row in range(1+(n>2)):
                for j in range(min(n,3)):
                    particle(cx+(j-(min(n,3)-1)/2)*21,cy-21*row,blue)
        label(x,677,rf"$|{2*i}\rangle_{{+1}}|{6-2*i}\rangle_{{-1}}$",24)
        if i < 3:
            # 相邻面板之间为加号留出弧形缺口。
            for sign in [-1,1]:
                edge = x+59.5+3.4*sign
                pts = [(edge,527),(edge,539),(edge+14*sign,532),
                       (edge+14*sign,553),(edge+14*sign,574),
                       (edge,567),(edge,580)]
                ax.add_patch(PathPatch(Curve(pts,[Curve.MOVETO]+[Curve.CURVE4]*6),
                                       fc="white",ec="none"))
            label(x+56,554,"+",24)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)
