# -*- coding: utf-8 -*-
"""不同数据集的三种方案对比，数值和各轴显示比例按图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def _resolve_colors():
    colors = ["#5470c6", "#fac858", "#ee5254"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(3)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.18, .55, .88])
    return colors


# 各轴单独缩放，外圈和内圈之间的数值范围由标注及其半径反推。
scores = [
    "62.9 80.82 75.73 79.56 44.15 53.68 60.19 31.3 75.7 89.6 82.9".split(),
    "77.1 88.0 82.82 86.37 47.35 59.02 65.25 35.0 77.2 93.3 93.9".split(),
    "78.1 88.36 82.91 86.54 49.35 61.80 68.05 38.1 78.2 93.6 93.9".split(),
]
# 原图中个别等值或相近数据点的显示距离不线性，保留其独立估读半径。
radii = np.array([
    [11,39,14,19,31,9.5,34,10,31.5,12,30],
    [88,97,93,94,63.5,66.5,72.5,56,46.5,86,99.5],
    [100,100.5,101,101.5,101.4,100,100.5,100,99.5,101,99.5],
])
label_xy = [
    [(178,136),(208.5,118),(207.5,147),(210,161),(212,181.5),(185.5,180),(166,197),(158.5,172.5),(139.5,157),(155.5,148),(155.5,126)],
    [(178,79.5),(222,84),(248.5,127),(255,167),(218.5,193),(192,211),(164,218),(126.5,201),(120.5,165),(112,122),(131.5,82)],
    [(188,55),(246,74),(281.5,123),(288.5,165),(243,217),(202,244),(154,245),(111,217),(92,170),(75.5,121),(112.5,73)],
]
titles = [(178,46),(249,63),(294,112),(306,177),(277,235),(214,265.5),
          (142,265.5),(86,232),(56,176),(66,110),(105,60)]


def draw():
    fig = plt.figure(figsize=(367/100,335/100))
    ax = fig.add_axes([0,0,1,1], xlim=(0,367), ylim=(335,0))
    ax.set_axis_off()
    origin = np.array([177.7,157.25])
    theta = np.arange(11)*2*np.pi/11
    unit = np.column_stack([np.sin(theta),-np.cos(theta)])
    for k in range(5,0,-1):
        vertices = origin + unit*(21.25*k)
        ax.fill(*vertices.T, facecolor="#fff" if k%2 else "#f5f8fd",
                edgecolor="#c7cdd3" if k==5 else "#e9edf2", lw=.49 if k==5 else .36)
    for vertex in vertices:
        ax.plot(*np.stack([origin, origin+(vertex-origin)*5]).T, color="#e4e7ec", lw=.4)
    colors = _resolve_colors()
    for row, color, distance, positions in zip(scores,colors,radii,label_xy):
        xy = origin + distance[:,None]*unit
        ax.plot(*np.vstack([xy,xy[0]]).T, color=color, lw=.56, alpha=.73,
                marker="o", ms=2.75, mew=0, zorder=3)
        for value, (x,y) in zip(row,positions):
            ax.text(x,y,value,ha="center",va="center",fontfamily="Times New Roman",
                    fontsize=6.55,zorder=4)
    for i, (x,y) in enumerate(titles):
        ax.text(x,y,f"数据集{i+1:02d}",ha="center",va="center",fontsize=6.55)
    for x,title,color in zip([54.8,128.2,253.5],["基线","此前最优","本方案"],colors):
        ax.add_patch(Rectangle((x,277.4),22.2,11.5,fc=color,ec="none"))
        ax.text(x+29,283.4,title,ha="left",va="center",fontsize=8)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
