# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
import numpy as np
from scipy.ndimage import gaussian_filter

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
    base = ["#ED3525", "#0335FF", "#ED3943", "#BFBFBF", "black"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        base[0:3] = [cmap(v) for v in (.72, .14, .47)]
    return base


# 各簇按参考图的显示坐标估计，参数为中心、标准差、相关系数和相对峰高。
components = [
    (242, 298, 17, 13, 0, 1.35), (272, 301, 27, 17, -.08, .82),
    (284, 282, 29, 23, .08, .14), (270, 235, 23, 27, -.20, .31),
    (278, 208, 22, 17, -.45, .17), (325, 200, 39, 20, -.21, .17),
    (386, 199, 25, 19, -.53, .105), (350, 228, 33, 17, -.35, .088),
    (417, 188, 20, 17, -.12, .047), (389, 236, 37, 32, -.18, .019),
]


def density(x, y):
    value = 0
    for cx, cy, sx, sy, corr, h in components:
        u, v = (x - cx) / sx, (y - cy) / sy
        value += h * np.exp(-.5 * (u*u + v*v - 2*corr*u*v) / (1 - corr*corr))
    return value


def draw_cloud(ax, ink, tint):
    rng = np.random.default_rng(8974)
    # 只绘制最低等高线外的样本。
    points = []
    for cx, cy, sx, sy, corr, count in [
        (258, 299, 26, 20, 0, 2200), (266, 225, 23, 30, -.25, 850),
        (343, 198, 39, 21, -.2, 430), (412, 193, 31, 20, -.15, 570),
        (385, 252, 41, 31, -.35, 505)]:
        u, v = rng.normal(size=(2, count))
        points.append((cx + sx*u, cy + sy*(corr*u + np.sqrt(1-corr**2)*v)))
    x, y = np.hstack(points)
    keep = (density(x, y) < .052) & (y > 132)
    ax.scatter(x[keep], y[keep], s=3.1**2, marker="s", c=[ink], linewidths=0)
    x = np.arange(136, 488, 2)
    y = np.arange(71, 424, 2)
    z = density(*np.meshgrid(x, y))
    z *= 1 + .065 * gaussian_filter(rng.normal(size=z.shape), 1.25)
    ax.contour(x, y, z, levels=[.05,.066,.086,.108,.137,.17,.215,.27,.335,.4,
                                .49,.59,.72,.87,1.04,1.22,1.41,1.61],
               colors=[ink], linewidths=1.04)
    ax.add_patch(Polygon([(352,71),(486,71),(486,235),(401,251),(329,254),
                          (329,211),(332,168),(342,113)], facecolor=tint,
                         alpha=.35, edgecolor='none', zorder=3))
    ax.plot([136,329,400,486],[254,254,251,235], color='k', lw=1.4, zorder=4)
    ax.plot([329,329,332,342,352],[422,211,168,113,71], color='k', lw=1.4, zorder=4)


def main():
    red, blue, tint, grey, ink = colors()
    plt.rcParams['savefig.pad_inches'] = 0.0
    scale = .6
    fig = plt.figure(figsize=(528*scale/72,688*scale/72))
    page = fig.add_axes([0,0,1,1], xlim=(0,528), ylim=(688,0))
    page.axis('off')

    def label(x,y,s,size=24,**kw):
        kw.setdefault('fontfamily', ['Microsoft YaHei', 'DejaVu Sans'])
        page.text(x,y,s,ha='center',va='center',fontsize=size*scale,**kw)

    def line(x1,y1,x2,y2,width=1.25,color="k"):
        page.plot([x1,x2],[y1,y2],lw=width*scale,color=color,solid_capstyle="butt")

    ax = fig.add_axes([136/528,266/688,350/528,351/688],
                      xlim=(136,486),ylim=(422,71))
    ax.set_xticks([])
    ax.set_yticks([])
    draw_cloud(ax, ink, tint)
    for spine in ax.spines.values():
        spine.set_zorder(6)
        spine.set_linewidth(.83)
    for x,y,s in [(181,92,"22.2%"),(437,92,"14.2%"),(181,405,"58.7%"),(437,405,"4.89%")]:
        ax.text(x,y,s,ha="center",va="center",fontsize=15,fontfamily="Arial",zorder=5)
    label(49,48,"e",34,fontfamily="DejaVu Sans",weight="bold")
    label(311,53,"筛选组⁻ 活跃态⁺ 信号乙⁺",21)
    label(52,246,"指标二－第七检测通道",23,rotation=90)
    label(311,485,"信号甲",22)
    for x,s in zip([218,294,378,454],["0","10³","10⁴","10⁵"]):
        line(x,422,x,432)
        label(x,457,s,25,fontfamily="Arial")
    for x in [136,145,156,170,185,188,191,193,195,197,199,201,203,205,208,211,214,
              233,246,257,267,275,282,288,310,323,334,344,352,359,365,370,374,
              401,415,423,431,437,443,448,466,477]:
        line(x,422,x,427 if x>215 else 430)
    for y,s in zip([126,197,298,399],["10⁴","10³","0","−10³"]):
        line(126,y,136,y)
        label(111 if y==298 else (91 if y==399 else 98),y,s,25,fontfamily="Arial")
    for y in [77,84,92,105,129,133,137,141,146,153,162,174,201,205,209,214,
              221,229,240,273,276,279,282,285,288,291,293,295,297,300,302,305,308,
              311,314,317,320,322,342,357,367,375,382,387,391,395,410,417]:
        line(131 if abs(y-298)>5 else 128,y,136,y)
    label(289,518,"信号甲⁺ 信号乙⁺ 样本 (%)",21)
    line(102,581,475,581)
    line(102,581,102,647)
    for tick in range(0,101,20):
        x = 102 + 3.55*tick
        line(x,566,x,581)
        label(x,551,str(tick),25,fontfamily="Arial")
    for left,right,color,s in [(102,380,red,"2＋"),(380,458,blue,"2－")]:
        page.add_patch(Rectangle((left,593),right-left,41,fc=color,ec="none"))
        label((left+right)/2,614,s,21,color="white")
    for center,c in [(380,blue),(458,red)]:
        line(center-10,613,center+10,613,2,c)
        for x in [center-10,center+10]:
            line(x,602,x,624,2,c)
    page.scatter([370,389,383,449,469,456],[613,598,628,598,613,628],
                 s=(18.5*scale)**2,c=[grey],ec="none",zorder=5)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

