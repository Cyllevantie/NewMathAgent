# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "dejavusans"


def _resolve_colors():
    base = ["#E1E1E1", "#FCD727", "#71B5E6", "#BEBBD8"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .86, 4))
    return base


# 由图中柱端和误差帽估读，每行对应一个时点，每列对应一个系列。
VALUES = np.array([
    [[1.605, 1.662, 2.270, 2.674], [1.620, 1.656, 2.083, 2.414],
     [1.980, 1.720, 2.262, 2.735], [1.577, 1.779, 2.234, 2.695],
     [1.700, 1.980, 1.946, 2.729]],
    [[1.498, 1.714, 1.770, 1.968], [1.368, 1.821, 1.859, 2.143],
     [1.570, 1.590, 1.706, 2.346], [1.335, 1.535, 1.790, 2.217],
     [1.394, 1.710, 2.160, 2.112]]
])
ERR = np.array([
    [[.171,.059,.178,.328], [.087,.075,.015,.177], [.130,.100,.171,.112],
     [.165,.022,.084,.139], [.116,.064,.137,.190]],
    [[.166,.170,.112,.101], [.092,.026,.132,.105], [.134,.078,.071,.116],
     [.058,.052,.085,.130], [.158,.187,.186,.042]]
])
GROUPS = [
    ["b b ab a", "b b a a", "b b ab a", "c bc ab a", "b b b a"],
    ["a a a a", "b a a a", "b b b a", "c bc b a", "b ab a a"]
]

W, H = 805, 975
plt.rcParams["savefig.pad_inches"] = 0.0
fig = plt.figure(figsize=(W / 144, H / 144))
canvas = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
canvas.set_axis_off()
colors = _resolve_colors()


def label(x, y, s, size, **kwargs):
    canvas.text(x, y, s, fontsize=size / 2, ha="center", va="center", **kwargs)


def emblem():
    canvas.add_patch(Circle((336.5,80),35.3,fill=False,lw=.75))
    # 分支图标，用逐级变细的折线描出主干和侧枝。
    branches = [
        [(335,52),(329,55),(327,59),(321,61),(316,62)],
        [(335,52),(332,58),(327,65),(322,69),(318,73),(310,76),(307,80)],
        [(335,52),(335,60),(333,68),(337,77),(334,84),(335,89),(332,95),(334,101),(332,109)],
        [(335,52),(340,60),(344,68),(342,74),(344,82),(342,91),(342,100)],
        [(335,52),(343,59),(351,62),(357,64),(365,65),(368,68)],
        [(327,65),(324,65),(316,65)],[(318,73),(317,78),(319,82)],
        [(333,68),(328,73),(320,75)],[(337,77),(331,80),(327,80),(324,84)],
        [(334,84),(330,87),(330,91),(325,96)],[(335,89),(337,96),(337,102)],
        [(344,68),(349,70),(352,75)],[(342,74),(347,76),(351,82)],
        [(344,82),(349,86),(350,90)],[(351,62),(351,66),(356,71)],
        [(343,59),(348,59),(353,56)],[(342,91),(339,96),(340,100)]
    ]
    for branch in branches:
        start = 1.15 if branch[0] == (335,52) else .48
        for i, (p, q) in enumerate(zip(branch, branch[1:])):
            canvas.plot(*zip(p, q), color="#80501F", lw=start*(1-(i+.45)/len(branch)),
                        solid_capstyle="round")


def panel(index, baseline, edge):
    direction = 2*index - 1
    scale = 113.9
    canvas.add_patch(Rectangle((146.5, min(edge,baseline)),614.5,abs(edge-baseline),
                               fill=False,lw=.8,zorder=5))
    for tick in np.arange(0,3.1,.5):
        y = baseline + direction*tick*scale
        canvas.plot([140.5,146.5],[y,y],lw=.8,color="black")
        canvas.text(137,y,str(tick) if tick else "0",fontsize=13, family="Arial",
                    ha="right",va="center")
    for x in 146.5 + np.arange(6)*122.65:
        canvas.plot([x,x],[baseline,baseline-direction*5.5],color="black",lw=.74)
    for t, row in enumerate(VALUES[index]):
        centers = 171.1 + t*122.65 + np.arange(4)*24.53
        ends = baseline + direction*row*scale
        canvas.bar(centers, ends-baseline, bottom=baseline, width=24.53,
                   color=colors,edgecolor="#999999",linewidth=.69)
        canvas.errorbar(centers,ends,yerr=ERR[index,t]*scale,fmt="none",
                        ecolor="#555555",elinewidth=.51,capsize=2.45,capthick=.51)
        for x,y,letter,err in zip(centers,ends,GROUPS[index][t].split(),ERR[index,t]):
            offset = 17 if index == 0 else 20
            pos = y + direction * (err*scale + offset)
            dx = -5 if len(letter) == 2 else -1
            if index == 0 and letter == "bc":
                pos, dx = pos-14, -3
            if index == 0 and pos < 144:
                pos, dx = 143, -15 if t == 0 else -1
            label(x+dx,pos,letter,26,family="Arial")
    canvas.plot([146.5,761],[baseline]*2,color="black",lw=.9,zorder=6)


emblem()
label(470,61,"指标甲",42)
label(474,102,"比值 163.12",35)
label(699,109,"联合工况",31)
label(699,859,"对照组",32)
label(62,513,"相对信号强度（$×10^{6}$）",43,rotation=90)
panel(0,489.7,131.5)
panel(1,532.4,886.8)
for x, tick in zip([209,333,457,580,702],["1","5","11","17","21"]):
    label(x,511,tick,26,family="Arial")
label(741,510,"(时)",23)
for i, (x, name) in enumerate(zip([150.5,262.5,470.5,620],["基准","方案甲组","乙组","丙组"])):
    canvas.add_patch(Rectangle((x,903.5),26,26,facecolor=colors[i],edgecolor="#999999",lw=.75))
    canvas.text(x+38,916,name,fontsize=15.5,va="center")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)



