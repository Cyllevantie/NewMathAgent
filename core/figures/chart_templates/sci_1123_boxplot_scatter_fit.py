"""三组工况的交换率。散点、箱体和中位数按原图估读，供示意使用。"""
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

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"],
    "axes.unicode_minus": False, "svg.fonttype": "none", "mathtext.fontset": "stix",
    "savefig.pad_inches": 0.32,
})
colors = ["#D00000", "#0909CB"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = get_palette("auto")
    colors = [palette[i % len(palette)] for i in range(2)]
elif os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    colors = [cmap(.2), cmap(.8)]

fig = plt.figure(figsize=(645/120, 634/120))
ax = fig.add_axes([140/645, 127/634, 464/645, 416.5/634])
ax.set(xlim=(140,604), ylim=(8.6,36.37))
for side in ax.spines.values():
    side.set_linewidth(.75)
ax.set_yticks(np.arange(10,36,5))
ax.set_xticks([218,372,525], ["甲组", "甲×乙\n阶段一", "乙组\n阶段三"])
ax.tick_params(length=7, width=.75, pad=5, labelsize=13.5)
ax.tick_params(axis="x", labelsize=15)
ax.set_ylabel("交换率（单位）", fontsize=15, labelpad=5)
for x in [295,448]:
    ax.axvline(x, color="black", lw=1.3, ls=(0,(3.8,3.8)))

# 每组的中心、下四分位数、中位数、上四分位数及 (横向偏移, 测量值)
groups = [
    (179,18.4,19.25,20.47,[(0,22.3),(0,21.6),(5,21),(0,20.5),(0,19.65),(-20,19.4),(-9,19.2),(0,19),(10,18.95),(6,18.35),(-2,18.1),(-13,18),(0,17.3)]),
    (256,21.83,22.65,23.6,[(0,24.3),(-11,23.7),(0,23.6),(11,23.6),(-13,22.8),(-3,22.6),(8,22.4),(0,22),(9,21.65),(-8,21.55),(-17,21.3)]),
    (333,14.6,15.37,16.3,[(-20,16.55),(-11,16.25),(0,16.15),(11,16.2),(22,16.35),(0,15.55),(9,15.25),(-11,14.75),(0,14.8),(9,14.45),(0,13.9),(0,13.1)]),
    (410.5,14.6,15.47,16.85,[(0,18.1),(-11,16.8),(0,16.85),(15,16.85),(10,16.3),(0,16.05),(0,15.45),(9,15.1),(-8,14.95),(1,14.6),(-9,14.4),(10,14.25),(0,11.5)]),
    (487.5,15.9,16.2,18.47,[(10,20.75),(0,20.5),(0,19.4),(11,19.2),(9,17.75),(0,17.4),(-8,16.65),(-22,16),(-12,16.1),(0,16.2),(11,16.1),(21,15.95),(33,15.85),(0,14.75),(0,13.85)]),
    (564.5,23.6,25.8,27.7,[(0,31),(7,30.1),(0,29.6),(0,28.65),(10,27.75),(0,27.4),(9,27.1),(0,26.7),(0,25.9),(10,25.75),(-11,25.65),(-22,25.6),(0,24.9),(-11,23.05),(0,23.2),(11,23.1),(0,21.4),(0,20.4)]),
]
for i,(x,q1,med,q3,points) in enumerate(groups):
    color = colors[i%2]
    ax.add_patch(Rectangle((x-23.3,q1),46.6,q3-q1,fc=color,ec="none",alpha=.19))
    ax.plot([x-23.3,x+23.3],[med,med],lw=4.2,c="black",solid_capstyle="butt")
    dx,values = np.array(points).T
    ax.scatter(x+dx,values,s=30,c=[color],edgecolors="none",alpha=.94,zorder=3)
    ax.text(x,9.7,f"({len(points)})",fontsize=13.5,ha="center",va="center")

for x,level,value in [(218,26.9,r"3.3 × 10$^{-6}$"),(372,20.75,"0.69"),(525.5,33.57,r"3.1 × 10$^{-11}$")]:
    ax.plot([x-38,x-38,x+38,x+38],[level-.9,level,level,level-.9],lw=.78,c="black")
    ax.text(x,level+.62,value,ha="center",va="bottom",fontsize=13.3)
ax.text(45,38.5,"f",weight="black",fontsize=23,fontfamily="DejaVu Sans",va="center")
ax.text(143,37.73,"420",fontsize=16,style="italic",fontfamily="DejaVu Sans",va="center")
for x,temp,color in zip([397.5,526],[21,12],colors):
    ax.scatter(x,37.67,s=105,c=[color],edgecolors="none",clip_on=False)
    ax.text(x+20,37.67,f"{temp} °C",fontsize=13,color=color,va="center")
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")


