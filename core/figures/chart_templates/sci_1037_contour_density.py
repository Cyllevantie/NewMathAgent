# -*- coding: utf-8 -*-
"""五种工况的双指标分布。轮廓根据参考图估读，框上保留原标注值。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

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

margin = 14.4  # 验收导出时自动增加的四周留白
W, H = 1523-2*margin, 607-2*margin
rng = np.random.default_rng(8562)
palette = ["#000000"] * 5
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    colors = list(get_palette("auto"))
    palette = [colors[i % len(colors)] for i in range(5)]
cmap = plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "Greys")
fig = plt.figure(figsize=(W/144, H/144))
page = fig.add_axes([0, 0, 1, 1], xlim=(margin, W+margin), ylim=(H+margin, margin))
page.axis("off")

def label(x, y, text, size=24, **style):
    page.text(x, y, text, ha="center", va="center", fontsize=size/2, **style)

# 各分量依次指定峰值位置、水平和竖直展宽、相关性、相对峰高。
profiles = [
    [(71,140,7,5,-.51,1),(81,132,10,8,-.46,.31),(111,136,17,4,-.18,.046)],
    [(83,135,11,6,-.35,1),(111,130,20,8,.12,.37),(146,133,23,6,-.1,.23)],
    [(75,139,10,4,-.27,1),(90,135,13,6,.1,.36),(109,136,11,4,.15,.065)],
    [(91,136,12,5,-.26,1),(111,131,15,7,.04,.47),(134,134,12,5,.1,.13)],
    [(82,137,10,5,-.39,1),(102,132,15,8,.06,.46),(128,134,20,5,.13,.22)]
]
# 散点尾部的中心、横纵标准差和数量
tails = [
    [(81,136,13,9,2400),(111,136,22,5,860),(114,120,19,10,250)],
    [(99,134,19,8,2400),(153,133,29,6,1000),(155,116,31,10,240)],
    [(84,138,16,5,2400),(92,128,19,8,750),(113,137,19,3,280)],
    [(101,135,17,6,2600),(142,134,28,5,1250),(146,120,28,9,720)],
    [(94,136,18,7,2600),(144,135,29,5,1300),(139,120,29,10,520)]
]
titles = ["未处理组","刺激条件","工况一处理组\n+ 刺激条件","工况二组\n+ 刺激条件","工况三处理组\n+ 刺激条件"]
values = ["7.3", "48.5", "11.3", "43.3", "36.8"]
ticks = np.r_[8,17,28,39, 42+np.arange(11)*1.7, 63,74,84,94,103,110,117,123,129,134,170,190,204,216,225,232,239,245]
yticks = np.r_[8,13,19,22,28,35,43,55,74,79,84,89,94,100,108,119,130,141,146,151,156,162,169,177,189,207,212,216,219,222,225,228,231+np.arange(9)*.9,241,245,248]
Y,X = np.mgrid[0:252,0:252]
for i, left in enumerate([152,416,679.6,943,1207.5]):
    ax = fig.add_axes([(left-margin)/W, (200-margin)/H, 251.6/W, 252/H], xlim=(0,252), ylim=(252,0))
    ax.set_axis_off()
    ink = palette[i]
    ax.add_patch(Rectangle((0,0),252,252,fill=False,lw=.65,clip_on=False))
    ax.vlines(ticks,252,252+np.where(np.isin(ticks,[39,63,134,216]),7,np.where((ticks>39)&(ticks<63),rng.uniform(3,8,len(ticks)),3.5)),colors='black',lw=.62,clip_on=False)
    ax.hlines(yticks,0,-np.where(np.isin(yticks,[8,74,141,207])|((yticks>=231)&(yticks<239)),6.5,3),colors='black',lw=.62,clip_on=False)
    def density(x,y):
        z = 0
        for cx,cy,sx,sy,r,amp in profiles[i]:
            u, v = (x-cx)/sx,(y-cy)/sy
            z += amp*np.exp(-.5*(u*u+(v-r*u)**2/(1-r*r)))
        return z
    z = density(X,Y)*(1+gaussian_filter(rng.normal(size=X.shape),1.7)*.33)
    for cx,cy,sx,sy,n in tails[i]:
        x,y = rng.normal(cx,sx,n),rng.normal(cy,sy,n)
        visible = density(x,y)<.063
        ax.scatter(x[visible],y[visible],s=.30,c=[ink],linewidths=0)
    levels = np.linspace(.045, .83, 11)*z.max()
    shades = [cmap(t) for t in np.linspace(.2,.83,len(levels))] if os.getenv("NMA_FIG_CMAP") else [ink]
    ax.contour(X,Y,z,levels=levels,colors=shades,linewidths=.91)
    ax.add_patch(Rectangle((107.6,86),126.8,82.6,lw=.66,fill=False,edgecolor=ink,zorder=5))
    label(left+182,225,values[i],24.5)
    label(left+126,132 if i<2 else 117,titles[i],23,linespacing=1.15)
    label(left+126,435,"指标一–强度",23)

label(125,281,"指标二",24,rotation=90)
label(79,75,"d",32,fontweight="bold",fontfamily="DejaVu Sans")
label(69,493,"f",32,fontweight="bold",fontfamily="DejaVu Sans")
for x,group in [(394,"一"),(1181,"三")]:
    label(x,512,f"工况{group}处理组 + 刺激条件\n对比单独刺激",23,linespacing=1.15)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

