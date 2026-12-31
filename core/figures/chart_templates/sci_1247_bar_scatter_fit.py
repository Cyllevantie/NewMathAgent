# -*- coding: utf-8 -*-
"""分组观测值与误差。点位、均值、误差及显著性均为原图估读。"""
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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.18), cmap(.72)
    return "#000000", "#69D2EE"


def draw():
    control, active = _resolve_colors()
    fig = plt.figure(figsize=(450/72, 481/72))
    ax = fig.add_axes([128/450, 136/481, 259/450, 172/481])
    ax.set(xlim=(128,387), ylim=(0,20))
    ax.spines[["top", "right"]].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_linewidth(1.3)
    groups = 147.5 + 43.9*np.arange(6)
    ax.set_xticks(groups, ["区域一","区域二","区域三","区域四","区域五","区域六"], rotation=90)
    ax.set_yticks(np.arange(0,21,5))
    ax.tick_params(length=7, width=1.1, pad=6, labelsize=20)
    for t in ax.get_yticklabels():
        t.set_fontfamily("Arial")
        t.set_verticalalignment("center")
    ax.set_ylabel("每克样本的\n占比（%）", fontsize=19, linespacing=1.15, labelpad=4)

    samples = [
        [1.17,1.27,1.61,1.52,1.26],
        [2.69,2.76,6.98,3.89,2.82],
        [.63,.72,1.23,.86,.66],
        [.57,2.79,.57,2.15,1.37],
        [7.06,4.22,7.35,6.24,7.29],
        [8.06,10.91,16.25,12.72,8.24],
    ]
    controls = [[.04,.08,.01,.06,.04],[.05,.02,.04,.02,.01],
                [.13,.16,.08,.11,.09],[.09,.32,.2,.12,.07],
                [.08,.12,.07,.11,.08],[.06,.05,.09,.07,.04]]
    offsets = np.array([-2,-1,0,1,2])
    for shift, values, color, marker, means, errors in [
        (-8.4, controls, control, "o", np.mean(controls,axis=1), [.03]*6),
        (8.4, samples, active, "s", [1.4,3.93,.83,1.68,6.55,11.26],
         [.08,.81,.09,.39,.57,1.5])
    ]:
        centers = groups + shift
        ax.bar(centers,means,width=9.3,facecolor=matplotlib.colors.to_rgba(color,.46),
               edgecolor="black", linewidth=1.2, zorder=2)
        for x, points in zip(centers, values):
            ax.scatter(x+offsets,points,s=49,c=[color],marker=marker,linewidths=0,
                       zorder=3,clip_on=False)
        ax.errorbar(centers,means,yerr=errors,fmt="none",ecolor="black",
                    capsize=2.7,capthick=1.2,elinewidth=1.2,zorder=4)

    def label(x,y,s,size=20,**kwargs):
        fig.text(x/450,1-y/481,s,va="center",fontsize=size,**kwargs)

    label(39,55,"h",39,fontfamily="Arial",fontweight="black")
    label(258,60,"系统六（24 小时）",20,ha="center")
    for y, name, color, marker in [(113.5,"对照组",control,"o"),(140,"处理组",active,"s")]:
        ax.scatter([146/450],[1-y/481],transform=fig.transFigure,

                   s=49,c=[color],marker=marker,linewidths=0,clip_on=False)
        label(163,y,name,20)
    for x,y in [([134,352.5],[252.5,252.5]),([242.6,242.6,375.2,375.2],[252.5,163,163,176.5])]:
        ax.plot(x,(345-np.array(y))/8.6,lw=1.45,color="black",clip_on=False)
    for x,y,val in [(280,151,"< 0.0001"),(338,189,"< 0.0001"),
                    (164,268,"= 0.0002"),(295,266,"< 0.0001")]:
        label(x,y,"$P$ "+val,15,fontfamily="Arial")
    # 保留原始面板留白，抵消紧裁模式默认的 0.1 英寸边距。
    for x,y in [(7.2,7.2),(442.8,473.8)]:
        label(x,y," ",1)
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)

