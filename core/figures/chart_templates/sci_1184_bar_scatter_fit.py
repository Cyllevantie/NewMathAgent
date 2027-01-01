# -*- coding: utf-8 -*-
"""两组工况下的平均辐射效率。散点、均值和误差按参考图估读。"""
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
    base = ["#3268dc", "#4e9fe9", "#66cde7", "#8dd67e", "#748c59", "#a5a5a5"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08, .92, 6))
    return base

# 效率以十亿为单位，横向轻微错位，保留重合点的分布。
values = [
    [[.003,.004,.002,.006,.001,.003], [.012,.015,.023,.020,.019,.018],
     [.028,.032,.019,.034,.020,.031], [.006,.003,.009,.006,.008,.003],
     [.044,.055,.046,.057,.052,.065], [.043,.134,.095,.132,.021,.057]],
    [[.045,.045,.018,.043,.026,.036], [.175,.231,.193,.158,.180,.143],
     [.164,.276,.383,.214,.268,.128], [.098,.082,.071,.080,.071,.062],
     [.437,.671,.717,.400,.548,.425], [1.89,1.60,2.42,1.24,.97,.61,1.74,1.56]]
]
comparisons = [
    ([4.09,3.21,2.35,1.48,.61], ["0.0987","0.1488","0.6917","0.1098","0.7909"]),
    ([5.63,4.96,4.26,3.47,2.70], ["0.0005","0.0012","0.0010","0.0007","0.0021"])
]
labels = ["模块一","模块二","模块三","模块四","模块五","目标区域"]

def draw_panel(fig, panel, left, colors):
    ax = fig.add_axes([left/644,136/473,172/644,172/473])
    ax.set(xlim=(-.67,5.67), ylim=(0,4))
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["left","bottom"]].set_linewidth(.67)
    ax.set_yticks(range(5), ["0"]+[rf"${i}\times10^9$" for i in range(1,5)])
    ax.set_xticks(range(6), labels, rotation=90)
    ax.tick_params(width=.67,length=3.6,pad=3,labelsize=10.4)
    ax.tick_params(axis="y",labelsize=10.3)
    ax.text(2.5,6.61,["方案甲（24 小时）","方案乙（24 小时）"][panel],
            ha="center", va="center",fontsize=11.1)
    for i, samples in enumerate(values[panel]):
        color = colors[i]
        fill = matplotlib.colors.to_rgb(color)
        if i == 4:
            fill = np.array(fill)*.55 + .45
        avg, err = np.mean(samples), np.std(samples,ddof=1)/np.sqrt(len(samples))
        ax.bar(i, avg, width=.61, color=fill, edgecolor="black", linewidth=.62,
               yerr=err,error_kw=dict(ecolor="black",elinewidth=.62,capsize=3,capthick=.82))
        dx = [-.21,-.12,-.04,.04,.12,.21] if len(samples)==6 else [-.21,-.19,0,0,0,0,.21,.21]
        ax.scatter(i+np.array(dx), samples, s=12.0, marker=["o","s","^","v","D","o"][i],
                   color=color,edgecolors="black" if i==5 else "none",linewidths=.66,
                   clip_on=False,zorder=4)
    heights, probs = comparisons[panel]
    for i,(y,p) in enumerate(zip(heights,probs)):
        drop = [[.63,.23,.23,.23,.23],[.4,.4,.23,.23,.14]][panel][i]
        ax.plot([i,i,5,5], [max(values[panel][i])+.14,y,y,y-drop],
                color="black", lw=.73,clip_on=False)
        ax.text((i+5)/2 + ([.03,.04,0,0,-.11] if not panel else [.04,.04,.04,.04,.17])[i],y+.095,
                rf"$P = {p}$",fontsize=7.8,ha="center",va="bottom")

def main():
    fig = plt.figure(figsize=(644/144,473/144),dpi=240)
    colors = _resolve_colors()
    for idx, left in enumerate([177,426]):
        draw_panel(fig,idx,left,colors)
    fig.text(39/644,1-50/473,"g",fontsize=18.2,weight="bold",family="DejaVu Sans",va="center")
    fig.text(68/644,1-246/473,"平均辐射效率\n"+r"$((\mathrm{p}\;\mathrm{s}^{-1}\;\mathrm{cm}^{-2}\;\mathrm{sr}^{-1})\;(\mu\mathrm{W}\;\mathrm{cm}^{-2})^{-1})$",
             ha="center",va="center",rotation=90,fontsize=11.2,linespacing=1.02)
    fig.text(.022,.0305," ",fontsize=1,va="bottom")
    fig.text(.978,.9695," ",fontsize=1,va="top",ha="right")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()


