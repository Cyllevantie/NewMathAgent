# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter
from matplotlib.patches import Rectangle, Polygon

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
    colors = ["#000000", "#A2A2A1", "#BCBCBC", "#777777"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[1:] = [cmap(v) for v in (.35, .63, .2)]
    return colors

ink, ring, point, center = _resolve_colors()
rng = np.random.default_rng(8664)
fig = plt.figure(figsize=(342/36,239/36))
ax = fig.add_axes([0,0,1,1], xlim=(0,342), ylim=(239,0))
ax.set_axis_off()

def line(x, y, u, v, width=.85):
    ax.plot([x,u], [y,v], lw=2*width, color=ink, solid_capstyle='butt', zorder=4)

def label(x,y,s,size=9,align='center',**kw):
    ax.text(x,y,s,fontsize=2*size,color=ink,ha=align,va='center',zorder=5,**kw)

# 根据参考图估读峰位、展宽与相关性。各分区可独立调整混合密度。
def density(peaks, levels):
    x,y = np.meshgrid(np.arange(-19,19,.18),np.arange(-19,19,.18))
    x += peaks[0][0]
    y += peaks[0][1]
    z = np.zeros_like(x)
    for cx,cy,sx,sy,rho,weight in peaks:
        u, v = (x-cx)/sx, (y-cy)/sy
        z += weight*np.exp(-.5*(u*u+v*v-2*rho*u*v)/(1-rho*rho))
    z *= 1 + gaussian_filter(rng.normal(size=x.shape),3.2)*.38
    ax.contour(x,y,z/z.max(),levels=levels,colors=[ring]*(len(levels)-2)+[center]*2,
               linewidths=.84,zorder=2)

def dots(x,y,sx,sy,n):
    a,b = rng.normal(x,sx,n),rng.normal(y,sy,n)
    ok = (b>76)&(b<166)&(a<296)
    ax.scatter(a[ok],b[ok],s=rng.uniform(.45,3.7,ok.sum()),c=point,alpha=.85,
               linewidths=0,zorder=1)

dots(145,102,4.9,3.2,72)
dots(143,100,7,9,25)
dots(142,145,7,4.3,185)
dots(142,135,6,5,31)
dots(274,95,5.1,6.6,270)
dots(273,113,4.5,5,61)
dots(273,140,5.2,6.5,89)
density([(141,148,5,2.2,-.05,1),(137,147,6,2.7,-.4,.31),
         (146,145,3.9,3.2,.2,.24)], [.042,.12,.23,.38,.55,.72,.86,.96])
density([(275,94,4.3,5.1,.19,1),(276,100,3,4,.1,.37),
         (272,91,5,4.6,-.28,.51)], [.055,.113,.19,.28,.38,.49,.6,.71,.82,.93])
density([(275,143,4.1,4.2,.14,1),(272,136,4.7,5.6,.25,.48),
         (269,145,4.6,4,-.4,.34)], [.10,.22,.36,.52,.69,.84,.95])

for x,top,bottom,name,high,low in [(84.5,73.2,170.4,"低响应组","8.1","91.9"),
                                     (203,72.2,169.7,"高响应组","63.8","36.2")]:
    ax.add_patch(Rectangle((x,top),96.5,bottom-top,fill=False,ec=ink,lw=1.7))
    line(x,123.6,x+96.5,123.6)
    label(x+47,65.1,name,10.2)
    label(x+5,top+8.7,high,9,'left')
    label(x+5,131,low,9,'left')
    for t,s in zip([9,22,36,58,80],["-10³","0","10³","10⁴","10⁵"]):
        line(x+t,bottom,x+t,bottom+2.7,.73)
        label(x+t,181.5,s,8.2)
    for t in [5,13,17,28,32,44,49,54,64,70,75,86,91]:
        line(x+t,bottom,x+t,bottom+1.4,.56)
    for t,s in zip([81,102,131,147,163],["10⁵","10⁴","10³","0","-10³"]):
        line(x-2.4,t,x,t,.68)
        label(x-4,t,s,8.2,'right')
    for t in [76,86,90,95,99,107,111,117,121,126,136,142,152,157,166]:
        line(x-1.3,t,x,t,.53)

label(44.6,44.8,"H",13.4,weight="bold")
label(190.6,47.1,"目标样本信号分布",10)
line(64.5,55.3,297.3,55.3)
label(56.1,129.5,"纵向信号强度",10.5,rotation=90)
line(56.9,86.1,56.9,68.6)
label(125.2,194.1,"横向信号强度",10.5)
line(171.7,195.3,296,195.3)
for tri in [[(54,69.5),(59.8,69.5),(56.9,64.6)],[(295.7,192.5),(295.7,198.1),(301,195.3)]]:
    ax.add_patch(Polygon(tri,fc=ink,ec='none'))

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
