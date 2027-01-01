# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.colors import LinearSegmentedColormap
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

def density_colors():
    colors = ["#0000ff","#001dff","#00acff","#00fafa","#00ff44","#bcff00","#ffff00","#ff8500","#ff1700"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        colors = list(get_palette("auto"))
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    return plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("signal", colors)

def samples(k, rng):
    # Coordinates measured from each panel's upper left corner.
    groups = []
    def cloud(n, x, y, sx, sy, r=0):
        a, b = rng.standard_normal((2, n))
        groups.append((x+sx*a, y+sy*(r*a+np.sqrt(1-r*r)*b)))
    if k == 0:
        cloud(520,62,54,10,5,-.46)
        cloud(90,55,65,9,9)
        cloud(870,56,117,14,1.2,-.24)
        cloud(390,76,116,7,2)
        cloud(980,74,123,8,10,.22)
        cloud(470,52,125,10,9)
        cloud(120,68,105,9,11)
    elif k == 1:
        cloud(4300,65,56,8,7,-.48)
        cloud(1900,56,62,8,10,.14)
        cloud(1100,75,51,4,4,-.2)
        cloud(510,61,70,8,7,-.34)
        cloud(1380,59,117,9,1.7,-.16)
        cloud(420,73,116,5,2.3)
        cloud(1560,64,119,9,10,-.1)
        cloud(300,58,101,10,10)
    else:
        if k == 2:
            cloud(12,58,63,3,5,-.4)
            cloud(2,49,57,9,9)
        else:
            cloud(1130,63,61,9,6,-.41)
            cloud(520,56,67,5,6)
            cloud(190,76,54,5,4,-.3)
        cloud(1550,59,116,10,.72)
        cloud(2300,59,126,8,8,.16)
        cloud(730,57,112,8,8,-.25)
        cloud(240,60,130,10,8)
        cloud(70,58,101,8,13)
    return np.concatenate(groups, axis=1)

def panel(ax, k, x, y, gate, label, rng, cmap):
    pts = samples(k, rng)
    bins = np.arange(168)
    hist = np.histogram2d(*pts, bins=(bins,bins))[0]
    smooth = gaussian_filter(hist, .88 if k < 2 else .72)
    i,j = np.where(hist > 0)
    value = (smooth[i,j] / smooth.max())**.83
    value *= (.69,.88,.95,.95)[k] * rng.uniform(.83,1.10,len(i))
    ax.scatter(x+i+.5, y+j+.5, marker="s", s=.36, c=cmap(value), linewidths=0)
    ax.add_patch(Rectangle((x,y),166.5,166.5,fill=False,lw=.76))
    ax.add_patch(Rectangle(gate[:2],*gate[2:],fill=False,lw=.76))
    text(gate[0]+gate[2]/2,gate[1]-15,label,21)
    for a in np.arange(0,165,7.9):
        length = 4.4 if round(a/7.9)%4==0 else 2.5
        ax.plot([x+a]*2,[y+166.5,y+166.5+length],lw=.65,color="k")
    # Small intervals around the common signal baseline.
    for d in (0,1,2,3,4,5,7,10,14,20,27,33,40,48,55,62,67,71,74,77,81,86,91,97,104,110,114,116):
        for sign in (-1,1):
            t = y+116+sign*d
            if y < t < y+166:
                ax.plot([x-4.5 if d in (0,5,40,81,116) else x-2.5,x],[t,t],lw=.6,color="k")
def text(x,y,label,size,**kwargs):
    ax.text(x,y,label,fontsize=size*.6,ha="center",va="center",**kwargs)

fig = plt.figure(figsize=(494/120,551/120))
ax = fig.add_axes([0,0,1,1],xlim=(0,494),ylim=(551,0))
ax.axis("off")
rng = np.random.default_rng(9036)
cmap = density_colors()
for k,args in enumerate([
    (81,123.3,(89.5,154.6,97.6,50.8),"6.14%"),
    (255.2,123.3,(264.4,154.6,97,50.5),"64.3%"),
    (79.9,302.5,(88.3,343.4,102,36.5),"0.051%"),
    (257,302.5,(265.7,343.4,102,36.5),"5.26%")]):
    panel(ax,k,*args,rng,cmap)
text(61,52,"乙",29,weight="bold")
for x,top,bottom in [(164,"基准组","模式一"),(339,"对照组","模式二")]:
    text(x,77,top,19)
    text(x,105,bottom,19)
text(440,206,"工况一",19,rotation=90)
text(441,386,"工况二",19,rotation=90)
text(49,447,"信号",19,rotation=90)
text(112,503,"幅度",19)
for x,y,dx,dy in [(49.9,402,0,-273),(168,503.5,259,0)]:
    ax.arrow(x,y,dx,dy,width=2.2,head_width=12.6,head_length=15,overhang=.24,length_includes_head=True,fc="k",lw=0)
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

