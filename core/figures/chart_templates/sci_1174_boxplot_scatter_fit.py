# -*- coding: utf-8 -*-
"""三个工况与各自对照组的时长分布。箱线统计量和散点均按图估读。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[k % len(palette)] for k in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .9, 4))
    return ["#71BDD3", "#FFA600", "#E5E41B", "#62BA55"]


# 下须、下四分位数、中位数、上四分位数、上须，单位为秒。
SUMMARY = [
    (25.8, 81.1, 110.6, 132.4, 205.5),
    (57.2, 122.8, 162.1, 197.7, 247.3),
    (61.8, 97.5, 118.0, 152.7, 231.4),
    (38.8, 96.6, 117.0, 153.2, 232.5),
    (4.2, 89.1, 118.8, 170.9, 248.0),
    (6.6, 58.6, 97.8, 123.0, 208.5)
]
# (相对组中心的横向抖动, 时长秒数)，保留须线外的样本。
OBS = [
    [(-10,205.5),(20,194.4),(19,191.2),(-8,173.3),(7,164),(-9,140.2),
     (-12,129.6),(-16,125.1),(19,115.3),(-8,114),(2,111.2),(16,110.8),
     (-17,109.9),(-34,110.3),(-8,104.2),(1,90.8),(0,85),(-27,81.4),
     (18,80.2),(-6,77.8),(13,74.2),(-19,68.1),(-3,65.1),(-2,25.8)],
    [(-16,247.3),(-20,240.8),(-13,227),(14,225.3),(0,219.9),(-10,210.6),
     (8,197.7),(23,182.2),(4,179.2),(-17,178.3),(1,173.4),(7,165.1),
     (-14,162.1),(-7,159.1),(-20,148.8),(-1,129.2),(-23,128.4),(20,128.4),
     (-9,122.8),(10,121.9),(-8,113.4),(15,92.4),(-10,85.6),(13,57.9),(17,57.2)],
    [(-11,271.6),(-16,231.4),(-11,224.2),(17,205),(5,201.2),(23,198),
     (-5,194.4),(-20,190.9),(-15,155.2),(3,149.5),(18,150),(-2,142.5),
     (-2,128),(-4,124.2),(9,119.2),(29,119.1),(-22,118),(25,108.1),
     (-2,106.8),(13,106.6),(-32,103.3),(2,100.9),(28,99.9),(18,98.4),
     (-12,98.2),(3,97.2),(-30,95.3),(23,79.2),(-18,77),(6,75),(-11,70),
     (18,61.8),(-14,12)],
    [(19,260.9),(18,232.5),(0,194),(12,192.7),(-3,183.6),(-17,173.5),
     (-7,169.7),(-12,162.4),(-4,155.4),(15,152.3),(-1,140.1),(-19,132.3),
     (-14,129.5),(3,129.6),(16,126.9),(9,123),(-20,118.2),(21,117.2),
     (-2,117),(-5,115.2),(-20,114.2),(20,109.5),(10,108.2),(-23,103),
     (1,101.5),(-8,98.8),(17,97),(-21,95.6),(-7,95.1),(4,93.2),(9,85.5),
     (-9,81.6),(-10,64.4),(13,60.9),(-2,58.6),(9,38.8)],
    [(17,324.4),(-2,248),(14,241.3),(-6,221.5),(-9,195.4),(-8,171.8),
     (17,170.6),(-5,167),(-20,162.4),(-6,148.7),(19,136.4),(-13,119.3),
     (19,118.2),(5,115.8),(-3,108.5),(11,106.5),(-16,105.4),(-18,89.5),
     (5,87.6),(-2,75.1),(-20,64.4),(7,54.9),(-18,37.5),(14,4.2)],
    [(-5,208.5),(4,184.3),(14,154.5),(-14,152.1),(0,146),(6,123.6),
     (8,122.6),(2,108.4),(9,105.3),(27,105.2),(-29,103.1),(-13,102.8),
     (3,92.8),(-18,87.8),(2,85.6),(17,74.4),(-6,68.6),(30,58.8),
     (-9,58.5),(18,57.9),(8,56),(-29,55.2),(15,40.6),(6,6.6)]
]


def main():
    width, height = 1767, 1186
    scale = 72 / 180
    fig = plt.figure(figsize=(width/180, height/180))
    ax = fig.add_axes([0, 0, 1, 1])
    dy = 784.8 / 300
    ax.set(xlim=(0, width), ylim=((1000.5-height)/dy, 1000.5/dy))
    ax.set_axis_off()
    palette = colors()
    centers = [441, 649, 899.5, 1107.3, 1357, 1564.5]

    def line(x1, y1, x2, y2, lw=5.4):
        ax.plot([x1,x2], [y1,y2], color="black", lw=lw*scale,
                solid_capstyle="butt", clip_on=False)

    def label(x, y, value, size, **kwargs):
        ax.text(x, y, value, fontsize=size*scale, va="center", ha="center", **kwargs)

    for x in [316, 775, 1232]:
        line(x, 0, x, 328.2)
    line(298, 0, 1689.5, 0)
    for y in range(0, 301, 100):
        line(298, y, 316, y)
        ax.text(292, y, str(y), va="center", ha="right", family="Arial", fontsize=63*scale)
    label(123, 158, "状态持续时间（秒）", 68, rotation=90, color="#231F20")
    label(94, 335, "E", 64, family="Arial", weight="bold")
    for k, (x, title) in enumerate(zip(centers, ["对照","工况甲","对照","工况乙","对照","工况丙"])):
        line(x, 0, x, -9.9)
        label(x, -29, title, 57)
        stats = dict(zip(("whislo","q1","med","q3","whishi"), SUMMARY[k]))
        stroke = dict(color="black", linewidth=5.3*scale)
        ax.bxp([stats], positions=[x], widths=156, showfliers=False,
               showcaps=False, manage_ticks=False, patch_artist=True,
               boxprops=dict(facecolor=palette[0 if k%2 == 0 else (k+1)//2],
                             edgecolor="black", linewidth=5.3*scale),
               medianprops=stroke, whiskerprops=stroke)
        jitter, values = np.array(OBS[k]).T
        ax.scatter(x+jitter, values, s=(16.4*scale)**2, facecolor="#231F20",
                   edgecolor="#100E0F", linewidth=1.3*scale, zorder=4)
    for a,b,mark in [(452,635,"**"), (909,1096,"不显著"), (1367,1554,"*")]:
        line(a, 332.3, b, 332.3, 6.2)
        if mark.startswith("*"):
            label((a+b)/2, 337.5, mark, 109, family="Arial", weight="bold")
        else:
            label((a+b)/2, 346.5, mark, 42)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
