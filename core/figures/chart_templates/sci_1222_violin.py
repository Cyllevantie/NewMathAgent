# -*- coding: utf-8 -*-
"""三组筛选前后信号比分布。轮廓和中位数由图形估读，显著性沿用图中标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.33, .72])
    return "#29A95A", "#AFB1B3"


# 参考版面中的纵向位置、半宽。三条曲线各自保留稀疏长尾。
PROFILES = [
    [(180,1.4),(190,1.4),(201,0),(239,0),(246,2),(255,4.7),(270,3.9),
     (277,4.6),(297,11.5),(317,26.1),(331,32.4),(334,32),(345,22.6),
     (355.5,28.1),(371,10.2),(386,5.8),(401,9.7),(416,4.7),(439,1.3),
     (464,1.2),(476,0),(508,0),(517,1),(520,1)],
    [(226,0),(238,.45),(244,0),(253,0),(272,2.1),(288,4.1),(309,10.5),
     (326,18.4),(352,27.2),(368,28.5),(383,32.5),(402,29.3),(411,29.1),
     (432,19.5),(451,15.7),(476,8.7),(509,5.6),(527,3),(556,1.3),
     (565,.3),(586,.9),(597,.35),(620,0),(656.7,0)],
    [(299,0),(327,0),(343,.55),(355,1.6),(369,4.4),(375,6.2),(390,15),
     (394,19),(402,25),(412,30.9),(417.5,32.3),(421,31.4),(431,22),
     (446,13.4),(459,7.3),(483,2.3),(501,.35),(520,.22),(525,.85),
     (530,.16),(536,.5),(542,0),(637,0)]
]


def draw():
    green, grey = _resolve_colors()
    ink = "#231F20"
    fig = plt.figure(figsize=(518/120, 823/120), dpi=120)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0,518), ylim=(823,0))
    ax.set_axis_off()

    def line(xs, ys, width=1.3, color=ink, **kw):
        ax.plot(xs, ys, lw=width*.6, color=color, solid_capstyle="projecting", **kw)

    def label(x, y, s, size, ha="center", color=ink, **kw):
        ax.text(x, y, s, fontsize=size*.6, va="center", ha=ha, color=color, **kw)

    zero, step = 410.5, 82.05
    xs = [211.3, 310.5, 409.8]
    line([145,145,475.5], [164.35,656.65,656.65])
    for val in range(-3,4):
        y = zero-step*val
        line([130.5,145], [y,y])
        label(119.8,y,str(val).replace("-", "−"),23,"right")
    for y in (zero-step/2,zero+step/2):
        line([147.5,475],[y,y],2.25,"#979A9D",ls=(0,(3.8,3.6)))
    line([145,476], [zero,zero], 3)
    for i,(x, knots, median, name) in enumerate(zip(
            xs, PROFILES, [.91,.24,-.09], ["甲类信号","乙类信号","丙类子信号"])):
        y, radius = np.array(knots).T
        profile = PchipInterpolator(y, radius)
        grid = np.linspace(y.min(), y.max(), 1600)
        w = profile(grid)
        ax.fill_betweenx(grid, x-w, x+w, facecolor=green if i==0 else grey,
                         edgecolor=ink, linewidth=.82,zorder=3)
        m = zero - median*step
        r = profile(m)
        line([x-r+1,x+r-1],[m,m],2.25,ls=(0,(3,1.6)),dash_capstyle="round",zorder=4)
        line([x,x], [657,671])
        label(x+9,690,name,25,"right",rotation=45,rotation_mode="anchor")

    label(38,54,"b",38,"left",fontfamily="DejaVu Sans",weight="bold")
    for right, y, cy in [(413,90,70),(312.6,144.15,129)]:
        line([215,215,right,right],[y+24,y,y,y+(28 if right>400 else 24)])
        label(310 if right>400 else 306,cy,"****"+r"$\mathit{P}$ < 0.0001",26.5)
    label(52,519,r"$\log_{2}($",30,rotation=90)
    label(52,446,"筛选后",26,color=green,rotation=90)
    label(52,355,"/未筛选)",26,rotation=90)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

