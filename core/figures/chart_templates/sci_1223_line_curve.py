# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle
from matplotlib.lines import Line2D

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
                                  "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.38), cmap(.76)
    return "#ff3000", "#4389bc"


# 逐时估读的中心和误差半长，原纵轴 147 至 329.5 对应 100 至 0。
# 每行依次为对照中心、对照误差、干预中心、干预误差。
series = [
    ([212,186,206,206,216,215,203,227,222,214,236,284,273,266,297,281,290,293,285,291,290,289,259],
     [12,10,11,9,6,9,8,9,7,9,10,4,8,6,5,9,7,5,6,7,4,6,15],
     [172,166,171,166,173,176,189,182,182,184,192,190,187,191,199,189,199,208,199,211,210,221,215],
     [4,5,10,4,4,8,11,9,9,8,12,10,10,13,11,8,6,11,15,9,8,9,7]),
    ([205,199,193,221,209,201,198,205,215,216,202,233,281,283,273,292,291,293,307,284,289,295,285,265],
     [7,7,7,8,9,6,5,12,12,10,10,6,5,10,8,7,6,7,5,6,6,7,6,20],
     [177,185,180,171,171,184,175,175,179,189,189,184,193,195,190,193,193,204,204,210,210,211,212,207],
     [8,8,9,5,6,11,6,6,9,7,9,12,12,7,10,7,6,7,7,8,8,10,9,10]),
    ([203,199,190,211,184,207,199,190,218,209,212,247,282,278,287,293,295,297,294,282,289,286,285,298],
     [8,7,10,9,6,10,6,11,8,8,9,12,4,8,7,5,5,5,6,8,5,4,7,7],
     [194,184,191,191,185,191,182,182,183,196,193,189,208,224,208,209,208,192,199,217,214,217,224,207],
     [7,10,9,9,7,7,8,4,4,8,10,14,9,10,8,5,9,9,7,6,9,7,6,9]),
    ([205,207,187,208,176,202,198,197,199,211,216,209,231,275,281,278,295,294,294,300,297,292,290,290,278],
     [6,6,6,12,5,10,5,6,10,15,11,13,9,7,9,11,5,5,7,6,10,6,5,8,12],
     [192,181,195,176,196,198,196,191,188,188,196,191,231,230,246,228,241,230,250,245,231,237,270,230,229],
     [6,9,8,5,9,5,9,8,6,13,12,8,9,9,11,15,8,12,8,14,7,10,8,10,14]),
    ([197,204,184,217,195,206,192,220,211,221,205,232,282,268,264,290,286,299,299,286,287,294,278,242],
     [6,11,5,16,8,8,6,7,11,10,14,11,6,16,9,6,9,7,7,8,9,6,10,18],
     [221,193,197,197,198,217,205,193,204,208,222,244,262,268,284,286,279,294,299,277,279,277,285,281],
     [12,12,8,6,10,13,6,11,8,8,12,10,13,13,5,10,16,12,7,16,10,9,6,12])
]
W, H = 1863, 478
fig = plt.figure(figsize=(W/120, H/120), dpi=120)
red, blue = _resolve_colors()
fig.add_artist(Rectangle((12/W, 12/H), 1-24/W, 1-24/H, transform=fig.transFigure, fc='none', ec='none'))


def label(x, y, text, size=12.2, **kwargs):
    fig.text(x/W, 1-y/H, text, va='center', fontsize=size, **kwargs)


label(75, 88, "b", 19.5, weight="black", family="DejaVu Sans")
for left, color, name in [(196, "white", "对照组"), (293, red, "干预组")]:
    fig.add_artist(Rectangle((left/W, 1-106/H), 23.5/W, 23.5/H, transform=fig.transFigure,
                             facecolor=color, edgecolor="black", linewidth=.8))
    label(left+29, 94, name, 11.7)

# 用通用开关符号替代领域图标。
icon = fig.add_axes([157/W, 1-161/H, 32/W, 72/H])
icon.set(xlim=(0, 32), ylim=(72, 0))
icon.axis("off")
for x in (9, 16, 23):
    icon.plot([x, x], [4, 39], color=blue, lw=1.8)
icon.add_patch(Circle((16, 22), 13, facecolor=red, edgecolor="#874533", lw=.7, zorder=3))
icon.add_patch(Polygon([(17,11),(9,24),(15,24),(13,33),(24,19),(17,19),(20,11)],
                       fc="#ffdf95", ec="none", zorder=4))
icon.add_patch(Polygon([(14,46),(14,59),(8,56),(15,71),(22,56),(16,59),(16,46)], fc="black"))

label(90, 238, "低活动状态占比（%）", 11.5, rotation=90, ha="center")
stats = [("< 0.0001", "69.92"), ("< 0.0001", "81.96"), ("< 0.0001", "171.3"),
         ("< 0.0001", "107.3"), ("= 0.6325", "0.2499")]
for i, (left, day, values) in enumerate(zip([157.5,491.5,827.5,1169.5,1503.5], [0,1,3,7,21], series)):
    ax = fig.add_axes([left/W, 1-329.5/H, 274/W, 182.5/H])
    ax.set(xlim=(0,24), ylim=(0,100), xticks=[0,12,24], yticks=[0,50,100])
    ax.spines[["right","top"]].set_visible(False)
    for edge in ("bottom", "left"):
        ax.spines[edge].set_linewidth(1.45)
    ax.tick_params(length=4.8, width=1.3, pad=4, labelsize=12)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    for start, fill in [(0,"white"),(12,"black")]:
        ax.add_patch(Rectangle((start,-4.7),12,4.7, fc=fill, ec="black", lw=.8, clip_on=False))
    for j, color in ([(0,"white"),(2,red)] if i == 4 else [(2,red),(0,"white")]):
        y = (329.5-np.array(values[j])) / 1.825
        err = np.array(values[j+1])/1.825
        x = np.arange(25-len(y),25)
        ax.errorbar(x, y, yerr=err, fmt="-", color="black", lw=.72, elinewidth=.56,
                    capsize=2.4, capthick=.55, clip_on=False, zorder=2)
        ax.plot(x, y, "o", ms=4.55, mec="black", mew=1.35, mfc=color, clip_on=False, zorder=4)
    label(left+138, [127,126,133,133,136][i], f"第 {day} 天", ha="center")
    baseline = [266,266,261,260,263][i]
    label(left+17, baseline, "$P$ "+stats[i][0], family="Arial")
    label(left+17, baseline+25, "$F$ = "+stats[i][1], family="Arial")

fig.add_artist(Line2D([165/W,1772/W],[1-371/H]*2, transform=fig.transFigure, lw=1.3, color="black"))
label(968, 390, "授时周期", ha="center")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)

