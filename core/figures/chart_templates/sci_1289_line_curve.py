# -*- coding: utf-8 -*-
"""两组时间序列与六组强度响应。点值由参考图估读，仅供绘图。"""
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

W, H = 1777, 1222
ink = "#241F20"


def resolve_colors():
    colors = [ink, "#989BA0", "#325BB3", "#AE1324", "#FF7F27", "#F32134"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .88, 6))
    return colors


colors = resolve_colors()
fig = plt.figure(figsize=(W/144, H/144))


def label(x, y, text, anchor="center", size=10.6, **opts):
    fig.text(x/W, 1-y/H, text, color=ink, fontsize=size, ha=anchor, va="center", **opts)


def panel(left, bottom, ylim, ticks):
    ax = fig.add_axes([left/W, 1-bottom/H, 355.5/W, 237/H])
    ax.set_ylim(0, ylim)
    ax.set_yticks(ticks)
    ax.spines[["top", "right"]].set_visible(False)
    for spine in ax.spines.values():
        spine.set_color(ink)
        spine.set_linewidth(.65)
    ax.tick_params(colors=ink, length=6.7, width=.65, pad=4.2, labelsize=10.5)
    return ax


def key(x, y, name, j, lower=False, sample=True):
    if sample:
        line = plt.Line2D([(x-38)/W, (x-25)/W, (x-12)/W], [1-y/H]*3,
                          transform=fig.transFigure, color=colors[j], lw=2 if lower else 1.3,
                          marker="s" if j == 5 else "o", markevery=[1],
                          ms=5 if lower else 3.8, mew=0, solid_capstyle="butt")
        if j == 4:
            line.set_dashes([2.4, 1.2, .8, 1.2])
        fig.add_artist(line)
    label(x, y, name, "left")


names = ["对照组", "单项方案甲", "单项方案乙", "联合方案", "叠加预期"]
series = [
    ([3.5, 3.5, 3.1], [1.1, 1.2, 1.2]),
    ([4.1, 7.9, 9.6], [1.0, 2.6, 2.1]),
    ([6.9, 14.0, 25.0], [1.1, 3.5, 3.8]),
    ([4.1, 16.5, 48.5], [1.1, 2.9, 4.9]),
    ([10.8, 22.0, 34.6], None),
    ([.65, .65, .65], None),
    ([5.5, 7.0, 11.0], [1.2, 2.2, 1.8]),
    ([10.3, 13.9, 15.5], [1.6, 2.3, 1.6]),
    ([26.1, 44.0, 68.3], [1.8, 4, 4.1]),
    ([15.7, 20.9, 26.8], None),
]
for k, (left, bottom, ymax, step, legend) in enumerate([(355,322,60,20,779),(1079.4,319,100,25,1538)]):
    ax = panel(left, bottom, ymax, range(0, ymax+1, step))
    ax.set_xlim(3, 5)
    ax.set_xticks([3,4,5])
    label(left-72, bottom-118, ["指标甲达标率 (%)","指标乙达标率 (%)"][k], rotation=90)
    label(left+177.75, bottom+62, "时间（天）")
    for j in [4,3,2,1,0]:
        values, err = series[5*k+j]
        if err:
            ax.errorbar([3,4,5], values, yerr=[np.zeros(3),err], fmt="none",
                        ecolor=colors[j], elinewidth=1.3, capsize=1.9, capthick=1.3, clip_on=False)
        ax.plot([3,4,5], values, lw=1.3, color=colors[j], marker="o", ms=3.8, mew=0,
                linestyle=(0,(2.7,1.7,.8,1.9)) if j==4 else "-", clip_on=False, zorder=4)
        key(legend,102+j*31.5,names[j],j)
        if k == 0:
            key(74,102+j*31.5,names[j],j,sample=False)
label(627,95,"$P$ = 0.0002","left")
label(1380,132,"$P$ < 0.0001","left")
label(135,423,"c","left",size=15.6,weight="black",family="DejaVu Sans")

# 每项依次为面板原点、两条曲线的半响应强度和陡度、标注位置、两组观测值。
responses = [
    (224,685,1.04,2.18,.1,1.1,492,320,
     [100,97.2,94,90,70.5,60.6,38.8,18.5,13.2,5.5,1.3,.5,0],
     [100,85.4,71,46.5,23.2,2.7,2.2,.2,0,0,0,0,0]),
    (719.4,686.3,.67,2.44,.08,1.05,969,800,
     [100,96,91.3,83.2,70.8,22,11.5,6.3,5.9,1.5,.7,.1,0],
     [100,86.7,62.3,45.4,12,7.7,6.3,3.5,1.6,.4,.1,0,0]),
    (1205.4,688.2,.88,1.7,.05,1.01,1468,1274,
     [100,95.5,90.3,84.5,66.3,55.4,31.2,19.4,15.2,8,5,1.1,0],
     [100,73,59.6,28.2,8.5,3.5,.6,.2,.1,0,0,0,0]),
    (223.1,1063.8,.194,.96,.04,.99,448,288,
     [100,94.5,81,57.8,35.4,31.3,6.4,3.4,2.6,2,1,.2,0],
     [100,78.4,43.5,25.2,12.6,4.2,2.9,.6,.1,0,0,0,0]),
    (718.3,1062.6,.62,.99,.03,1.03,968,781,
     [100,93.5,87.1,78.2,57.6,48.3,29.4,25.4,20.8,10.6,9.3,5.5,.6],
     [100,80.2,33.7,27.4,10.7,6.5,1.9,1,.4,.1,0,0,0]),
    (1204,1062.2,1.5,3.42,.06,2.61,1472,1279,
     [100,93.3,96.5,94.8,94,80.7,45.6,21.9,26,3.5,.8,.4,0],
     [100,89.1,66.9,21.2,10.1,3.1,1.5,.8,.1,0,0,0,0]),
]
strengths = np.array([2e-5,.01,.05,.1,.5,1,1.5,2,2.5,3,4,5,10])
grid = np.geomspace(2e-5,10,500)
for i, (left,bottom,b,sb,r,sr,xb,xr,yb,yr) in enumerate(responses):
    ax = panel(left,bottom,100,range(0,101,20))
    ax.set_xscale("log")
    ax.set_xlim(1e-5,100)
    ax.set_xticks(10.**np.arange(-5,3), [f"10$^{{{p}}}$" for p in range(-5,3)])
    ax.minorticks_off()
    ax.axhline(50, color=ink, lw=1.5, linestyle=(0,(.05,2.34)), dash_capstyle="round")
    for half, slope, ys, j, mark in [(r,sr,yr,5,"s"), (b,sb,yb,0,"o")]:
        ax.plot(grid, 100/(1+(grid/half)**slope), color=colors[j], lw=1.95, clip_on=False,zorder=3)
        ax.plot(strengths, ys, marker=mark, ls="none", ms=5.05, mew=0,
                color=colors[j], clip_on=False, zorder=4)
    label(xb,bottom-139,f"半效值={b:g}","left",size=9.8)
    label(left + (5 + np.log10(r))*355.5/7 - 11,bottom-99,f"半效值={r:g}","right",size=9.8)
    label(left-78,bottom-118,"系统"+"甲乙丙丁戊己"[i]+"的响应保留率 (%)",rotation=90)
    label(left+177.75,bottom+72,"方案乙输入强度（单位）",size=10)
    if i%3==2:
        key(left+392,bottom-241,names[2],0,True)
        key(left+392,bottom-213,names[3],5,True)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.text(.008, .013, " ", fontsize=1)
fig.text(.992, .987, " ", fontsize=1)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

