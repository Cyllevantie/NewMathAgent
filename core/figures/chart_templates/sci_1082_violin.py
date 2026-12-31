# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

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
    colors = ["#dedfdf", "#ffffff", "#9e9fa0", "#373a3b", "#df0929"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        colors = [palette[i % len(palette)] for i in range(5)]
    elif os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors = [cmap(i) for i in (.75,.92,.54,.08,.33)]
    return colors

# 手工估读各分布在不同高度处的半宽、五数概括和散点数量。高度按图中纵轴换算。
profiles = [
    ([334,350,368,386,399,412,429,446,468,488], [0,2,8,18,23,30,18,11,2,0], [360,393,411,424,463],80),
    ([206,240,285,318,344,375,409,445,467,480], [0,1,3,6,7,15,16,4,0.6,0], [257,356,378,411,428],50),
    ([285,306,337,363,390,415,446,464,489], [0,1,5,12,20,22,6,1,0], [324,377,398,418,451],39),
    ([330,351,372,384,402,421,445,468,485], [0,2,7,13,19,26,21,3,0], [358,406,420,440,457],81),
    ([307,320,345,360,383,409,431,457,481,498], [0,1,3,3,8,18,28.5,9,1,0], [342,401,420,439,462],44),
    ([262,291,329,362,397,418,440,465,498], [0,1,7,9,17,18.5,13,3,0], [310,370,396,424,449],38),
]
fig = plt.figure(figsize=(6.42,6.67))
ax = fig.add_axes([0,0,1,1], xlim=(0,642), ylim=(667,0))
ax.set_axis_off()
ink = "#231f20"
colors = _resolve_colors()
rng = np.random.default_rng(8610)

def line(x1,y1,x2,y2,w=1.25):
    ax.plot([x1,x2],[y1,y2],color=ink,lw=w*.72,solid_capstyle="butt")

def label(x,y,value,size=20,angle=0,align="center",bold=False):
    ax.text(x,y,value,ha=align,va="center",rotation=angle,color=ink,
            fontsize=size*.72,weight="bold" if bold else "normal",
            fontfamily="Arial" if value.isascii() else "sans-serif")

line(141.3,117.5,141.3,509)
line(141,508.6,554.2,508.6)
for tick in range(-2,15,2):
    y = 462.65 - 22.99*tick
    line(131.6,y,141.3,y)
    label(120.6,y, f"{tick/10:.1f}" if tick else "0",21,align="right")
ax.plot([347,347],[119,509],color=ink,lw=1.4,ls=(0,(2,1.9)))
for i,(h,w,q,n) in enumerate(profiles):
    x = 181.1+66.5*i
    j = i%3
    line(x,509,x,519)
    label(x-19,556,["初始通道","主通道","次通道"][j],18.7,45)
    y = np.linspace(h[0],h[-1],350)
    radius = PchipInterpolator(h,w)(y)
    ax.fill_betweenx(y,x-radius,x+radius,facecolor=colors[j],edgecolor=colors[4 if j==1 else 3],lw=1.45)
    lo,a,med,b,hi = q
    line(x,lo,x,hi,1.55)
    ax.add_patch(plt.Rectangle((x-6.9,a),13.8,b-a,fc="white",ec=ink,lw=1.23,zorder=2))
    line(x-6.9,med,x+6.9,med,1.8)
    p = np.linspace(0,1,n)
    points = PchipInterpolator([0,.04,.25,.5,.75,.96,1],
               [lo,lo+.43*(a-lo),a,med,b,hi-.23*(hi-b),hi])(p)
    ax.scatter(x+rng.uniform(-6.1,6.1,n),points,s=7.4,c=ink,linewidths=0,zorder=3)

for start,end,y,s in [
    (180.3,315.1,149.8,"0.00128"),(173.3,238.8,196.8,"1.5 × 10$^{-5}$"),
    (259.9,314.5,230.3,"0.032"),(379.8,514.6,198.5,"6.9 × 10$^{-5}$"),
    (449,514.4,243,"0.0039"),(379.3,444.8,292.5,"0.527")]:
    line(start,y,end,y,2.0)
    label(end+1 if end-start>100 else start-7 if s=="0.032" else start-22,y-14.3,r"$\mathit{P}$ = "+s,20.6,
          align="right" if end-start>100 else "left")
for x,title in [(252,"延伸"),(451,"回缩")]:
    label(x,93,title,20)
    line(x-50.5,594,x+50.5,594,2)
    label(x,619,"定向状态",19)
label(50,86,"k",33,bold=True)
label(585,86,"l",33,bold=True)
label(267,49,"时间 (h)",20)
label(53,325,"速度 (μm min$^{-1}$)",20,90)
label(593,313,"相关性",20,90)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
