# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1, .5, .9])
    return ["#424242", "#991550", "#00F8FA"]


# 每对数字为横向错位和纵轴读数。密集点有遮挡，均值和误差按柱与端帽独立估读。
LEFT = [
    [(0,2170),(1,2115),(-1,2080),(-1,1975),(1,1965),(0,1880),
     (-1,1805),(2,1800),(0,1640),(-3,1625),(1,1625),(3,1625),(-2,1570),
     (0,1495),(2,1495),(-3,1460),(-1,1440),(1,1410),(3,1380),(-2,1370),
     (0,1335),(1,1325),(-2,1275),(-1,1280),(2,1250),(0,1220),(-1,1145),
     (0,1060),(-2,930),(0,945),(1,925),(2,900),(0,855),(0,685)],
    [(0,2295),(0,2055),(-3,1470),(3,1415),(0,1330),(-3,1280),(0,1220),
     (-3,1110),(3,1055),(-3,975),(0,950),(3,925),(-3,870),(0,840),
     (3,800),(-3,760)],
    [(0,2440),(0,1985),(-3,1920),(3,1890),(0,1525),(0,1420),(-3,1405),
     (3,1385),(0,1315),(3,1200),(0,1160),(-3,1145),(3,1055),(0,1040),
     (-3,985),(3,945),(0,640),(0,535)]
]
RIGHT = [
    [(0,85.5),(0,81),(0,77.0),(.4,76.5),(0,75),(0,72.5),(1.2,70.8),
     (-1,69.8),(0,70.5),(0,66.5),(.7,65.0),(-.6,64.0),(-1.6,62.5),
     (1.5,62.3),(-3,62),(3,62),(-1.5,60.5),(0,61),(2,60.5),(.6,59),
     (-.5,58),(0,55.5),(1,56),(-.7,54.5),(-.6,52.5),(1,51.5),
     (-1.5,49),(.2,49),(1.5,48.3),(0,48),(0,43.5),(0,38.5)],
    [(0,89.2),(1,83.2),(-1,81.8),(1,76.2),(-1,74.2),(0,69.2),
     (3,48.5),(-3,48),(-1,47.2),(1,46),(-1,41.8),(-3,40.1),(1,40.1),
     (3,40.1),(1,30.9),(-1,29.5)],
    [(0,100),(0,94.5),(-3,84.5),(3,82.8),(0,82),(-3,80),(0,77.3),
     (0,70.5),(-1.5,65),(1.5,65),(-1.5,60),(1.5,60),(0,56.5),
     (0,52.2),(-3,52),(3,51),(0,44),(0,40)]
]


def draw():
    fig = plt.figure(figsize=(727/96, 542/96), dpi=96)
    palette = colors()
    for i, (x, top, groups, means, errors, ticks) in enumerate([
        (110.5, 99.5, LEFT, [1440,1210,1335], [79,114,115], [0,1000,2000,3000]),
        (484.8, 98.3, RIGHT, [62,55.2,67.6], [2,5,4], [0,25,50,75,100])
    ]):
        ax = fig.add_axes([x/727,115/542,201.8/727,(427-top)/542])
        ax.set(xlim=(-2/3,8/3), ylim=(0,ticks[-1]))
        ax.spines[["right","top"]].set_visible(False)
        ax.spines[["bottom","left"]].set_linewidth(1.1)
        ax.set_yticks(ticks, [f"{v:,}" for v in ticks], fontfamily="DejaVu Sans", fontsize=15)
        ax.set_xticks(range(3), ["对照组","工况甲","工况乙"], rotation=45,
                      ha="right", rotation_mode="anchor", fontsize=14.5)
        ax.tick_params(length=5.3, width=1, pad=8)
        ax.bar(range(3), means, width=2/3, color="#D5D5D5", yerr=errors,
               error_kw=dict(ecolor="#424242", elinewidth=2, capsize=4.5, capthick=2))
        for j, group in enumerate(groups):
            offset, value = np.array(group).T
            ax.scatter(j+offset/12, value, color=palette[j], s=61,
                       linewidths=0, clip_on=False, zorder=3)
        if i == 0:
            ax.text(1,2975,"无显著差异",ha="center",va="bottom",fontsize=13.5)
        else:
            ax.set_ylabel("交替率（5 分钟内正确率，%）", fontsize=14.5, labelpad=9)
            ax.axhline(50, color="black", lw=1.6, ls=(0,(3.8,4.1)), zorder=4)
            for j, stars in enumerate(["****","***"]):
                ax.plot([2*j-.5,2*j+.5],[104.7]*2,color="black",lw=1,clip_on=False)
                ax.text(2*j,106.8,stars,ha="center",va="center",fontsize=16,
                        fontfamily="DejaVu Sans")
    fig.text(403/727,1-47/542,"甲",ha="center",va="center",weight="bold",fontsize=20)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 为紧边界导出保留原图四周留白，预扣默认外边距。
    for x, y in [(10,10), (717,532)]:
        fig.text(x/727,y/542," ",ha="center",va="center",fontsize=1)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

