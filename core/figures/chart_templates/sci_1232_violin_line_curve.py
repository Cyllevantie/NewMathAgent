# -*- coding: utf-8 -*-
"""七轮迭代的分布变化。密度和可见观测值均为图上估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import CubicSpline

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
    base = ["#57A140", "#529FD5", "#ff0000", "#0000ff"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.25, .7, .05, .9])
    return base


# 各轮的相对密度控制点，横向按每轮的密度峰值归一化。
profiles = [
    [(12,15),(15,18.5),(18,16),(22,9),(26,5),(32,3),(39,2),(46,3),(50,6),(54,16),(58,33),(62,46),(64,46),(68,39),(72,27),(74.5,17)],
    [(13.3,6),(16,7),(20,5),(26,1),(31,.2),(39,3),(45,2),(50,3),(54,8),(58,17),(61,20),(65,20),(68,27),(72,43),(74,46),(76,42),(79.9,18)],
    [(13.7,4),(16,5),(20,4),(26,2),(31,.1),(42,.1),(50,.4),(56,5),(62,10),(66,13),(70,20),(74,41),(76,46),(78,43),(80,31)],
    [(13.2,5),(16,6),(20,5),(26,2),(31,.3),(36,.9),(45,.2),(50,.8),(56,4),(62,7),(68,10),(74,18),(78,35),(82,46),(86,33),(90.6,8)],
    [(13.2,3),(18,5),(22,4),(28,.4),(35,.1),(43,.3),(48,1),(54,.9),(60,4),(66,10),(70,13),(74,12),(76,14),(80,29),(84,46),(86,44),(89.4,26)],
    [(15,4),(18,4.5),(25,2),(30,.4),(34,1.2),(39,.1),(44,1.1),(49,.2),(55,.6),(60,4),(66,10),(70,15),(74,21),(78,34),(82,46),(86,34),(89,16)],
    [(14.3,5),(17,5.6),(22,3.5),(28,.1),(39,.1),(51,.1),(58,1.9),(64,3),(70,8),(74,14),(78,29),(82,45),(84,45),(87,30)]
]
# 中心散点，重叠密集段以短序列近似。
observations = [
    np.r_[12,12.6,13.6:16.7:.45,17.5,18.4,20.7,23.3,26.8,27.3,30.6,39,43.8,48,52.6,53.1,56.4:65.6:.45,66.6,67,69:72.7:.6,73.7,74.5],
    np.r_[13.3,13.8,17.2,17.8,19,22.6,37.3,38.7,41.2,47.7,51.6,56.3,57.5,58.3:61.8:.48,63,64.2,65.9,66.6,68:77.4:.35,78,80],
    np.r_[13.7,14.4,15.2,16.7,17.9,22.8,25,25.7,57.1,58.1,58.9,60.6,62.9,63.8,64.6,66.5,67.5,68.3,69.1,70.5:79.8:.48,80],
    np.r_[13.2,14,14.7,16.9,17.3,22.6,23.8,35.3,55.1,59.2,60,61.1,61.7,65.2,68.7,69.4,70.5,71.3,72.3,73.6,75.8,77:85.3:.35,86.6,90.6],
    np.r_[13.2,14.6,16.9,18.2,20.2,21.2,22.4,24.5,47.6,58.6,60.7,63.7,66.8,68:71:.52,72.3,72.8,76.9,78.2,79,80.3,81.1,82:88.3:.3,89.4],
    np.r_[15,16.3,17.6,20.5,24.9,34.1,44.5,58.1,60.1,63.7,64.7,66.5,68.4,69.5,70.8,72.7,73.6,75,75.7,77:86.6:.33,87.4,88,89],
    np.r_[14.3,15.2,15.9,16.9,19,22.1,23.3,56.4,60,62.7,66.8,69.5,70.5,71.7,72.8,75.1,77:79.4:.55,80.8:87.1:.28]
]


def main():
    green, blue, red, navy = _resolve_colors()
    fig = plt.figure(figsize=(12.96,10.39), dpi=100)
    ax = fig.add_axes([304/1296,291.5/1039,814/1296,577/1039])
    ax.set(xlim=(.5,7.5), ylim=(0,100), xticks=range(1,8), yticks=range(0,101,20))
    ax.tick_params(labelsize=36, width=1.1, length=5.5, pad=6)
    for label in ax.get_xticklabels()+ax.get_yticklabels():
        label.set_fontfamily("DejaVu Sans")
    for spine in ax.spines.values():
        spine.set_linewidth(1.1)
    for i,(profile,values) in enumerate(zip(profiles, observations),1):
        levels, density = np.array(profile).T
        y = np.linspace(levels[0], levels[-1], 280)
        widths = np.clip(CubicSpline(levels,density)(y),0,None)
        widths *= .4 / widths.max()
        ax.fill_betweenx(y,i-widths,i+widths,facecolor=green if i==1 else blue,
                         edgecolor="black",linewidth=1.55)
        ax.scatter(np.full_like(values,i),values,s=20,c="black",linewidths=0,zorder=4)
    for y,color in [(75.3,red),(90.6,navy)]:
        ax.axhline(y,color=color,linewidth=2.9,linestyle=(0,(3.8,1.7)),zorder=3)
    fig.text(.041,.922,"G",fontsize=45,weight="bold",family="Arial",va="center")
    fig.text(.12,.558,"指标值 / %",rotation=90,ha="center",va="center",fontsize=33)
    fig.text(.548,.193,"迭代次数",ha="center",va="center",fontsize=33)
    for x,y,w,h,color,label in [(109,949,87,30,green,"随机生成初始方案"),(726,945,81,29,blue,"贝叶斯与遗传联合优化")]:
        fig.add_artist(Rectangle((x/1296,1-(y+h)/1039),w/1296,h/1039,
                                 transform=fig.transFigure,facecolor=color,edgecolor="black",lw=1.35))
        fig.text((x+w+34)/1296,1-(y+h/2)/1039,label,fontsize=29,va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.add_artist(Rectangle((0,0),1,1,transform=fig.transFigure,facecolor="white",edgecolor="none",zorder=-10))
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

