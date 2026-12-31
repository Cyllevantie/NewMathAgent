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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.2), cmap(.75)
    return "#919293", "#2268B2"


# 横坐标按原刻度估读，第二列为垂直错位。重叠部分仅重建可见分布。
upper = [(55,18),(71,14),(72,10),(59,7),(55,4),(55,0),(54,-5),
         (60,-18),(101,-14),(97,-9),(99,-4),(123,1),(144,3),
         (170,-6),(179,-10),(180,10),(182,5),(192,2),(216,-4),
         (224,3),(240,-3),(261,3),(273,-2),(300,0),(349,-4),
         (359,4),(377,0),(407,0),(438,-3),(444,3),(478,-2),
         (513,1),(563,0),(640,0),(785,0)]
lower = [(165,-11),(137,3),(184,1),(282,-3),(310,-2),(199,0),(1196,0),(816,0),(780,0),(744,0),(700,0),(666,0),(639,0),
         (599,1),(589,-1),(550,0),(535,1),(516,0),(483,0),(469,-2),
         (464,2),(437,2),(424,-3),(410,0),(396,3),(385,-4),(360,0),
         (348,7),(348,-5),(329,4),(309,-8),(301,3),(296,10),(292,-13),
         (275,6),(269,-4),(259,11),(241,-13),(224,14),(214,-11),
         (191,10),(181,-14),(169,17),(166,-18),(151,12),(133,18),
         (133,-18),(126,13),(119,-12),(105,-8),(101,3),(99,-2),
         (92,8),(69,9),(120,1),(142,-6),(156,9),(161,0),(181,5),
         (196,-8),(209,5),(223,-2),(238,6),(249,-8),(269,0),(292,4),(304,-7)]

fig = plt.figure(figsize=(405/120,304/120), dpi=120)
fig.add_axes([12/405,12/304,381/405,280/304]).set_axis_off()
ax = fig.add_axes([140/405,102.5/304,197/405,154/304])
ax.set(xlim=(0,1500), ylim=(-44,110))
ax.set_xticks([0,500,1000,1500], ["0","500","1,000","1,500"])
ax.set_yticks([66,0], ["方法甲","方法乙"])
ax.spines[["right","top"]].set_visible(False)
for spine in ax.spines.values():
    spine.set_linewidth(1.05)
ax.tick_params(length=4.8, width=1.05, pad=2.5, labelsize=12)
for label in ax.get_xticklabels():
    label.set_fontfamily("Arial")
ax.axvline(250, color="black", lw=1.25, ls=(0,(1,1.8)), zorder=0)
for points, y, color, center, lo, hi in zip(
        [upper,lower], [66,0], colors(), [196,221], [107,204], [336,238]):
    x, offset = np.asarray(points).T
    edge = np.asarray(matplotlib.colors.to_rgb(color)) * (.9 if y else .73)
    ax.scatter(x,y+offset,s=21.5,color=color,edgecolors=edge,linewidths=.35)
    ax.vlines(center,y-21.7,y+21.7,color="black",lw=1.05,zorder=4)
    ax.errorbar(center,y,xerr=[[center-lo],[hi-center]],fmt="none",
                ecolor="black",elinewidth=1.05,capsize=6.4,capthick=1,zorder=5)
ax.vlines(1320,0,66,color="black",lw=1.15)
ax.text(1320,85,"$P$ = 0.9724",ha="center",va="center",family="Arial",fontsize=12.6)
fig.text(49/405,1-53/304,"i",fontsize=19,weight="black",family="DejaVu Sans",va="center")
fig.text(246/405,1-252/304,"投影直径（纳米）",ha="center",va="center",fontsize=12)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
plt.close(fig)

