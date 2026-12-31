# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

def colors():
    ink, blue = "#080808", "#2774c7"
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        ink, blue = pal[1 % len(pal)], pal[0]
    if os.getenv("NMA_FIG_CMAP"):
        ink = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(.34)
    return ink, blue

def draw():
    rng = np.random.default_rng(8626)
    ink, blue = colors()
    fig = plt.figure(figsize=(5.05,4.93))
    page = fig.add_axes([0,0,1,1],xlim=(0,505),ylim=(493,0))
    page.set_axis_off()
    ax = fig.add_axes([130.6/505,119.5/493,333/505,333/493],xlim=(130.6,463.6),ylim=(373.5,40.5))
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color(ink)
        s.set_linewidth(.75)

    # Logarithmic ticks with compression near the lower detection limit.
    xs = [131,176,230,296.5,363.5,430,463]
    ys = [373,308,241,173,106.5,40.5]
    for axis, ticks in enumerate([xs,ys]):
        for i,(start,end) in enumerate(zip(ticks,ticks[1:])):
            for k in range(1,10):
                value = start + (end-start)*np.log10(k)
                length = 4.2 if k==1 else 2.4
                if axis:
                    page.plot([130.6-length,130.6],[value,value],lw=.65,c=ink)
                else:
                    page.plot([value,value],[373.5,373.5+length],lw=.65,c=ink)
    for i,(x,y) in enumerate(zip([152,206,272,339,406,445],ys)):
        label = '$10^{%d}$' % (i+2)
        page.text(x,391,label,fontsize=17,ha="center",va="center",color=ink)
        page.text(105,y+(-13 if not i else 15),label,fontsize=17,ha="center",va="center",color=ink)

    # Estimate the upper cluster in rotated coordinates and perturb the level sets.
    def radius(x,y):
        u = .79*(x-343)-.613*(y-121)
        v = .613*(x-343)+.79*(y-121)
        return np.hypot(u/40,v/17)
    y,x = np.mgrid[74:172:.45,286:400:.45]
    field = radius(x,y) + .22*gaussian_filter(rng.normal(size=x.shape),2.7)
    ax.contour(x,y,field,levels=[.19,.29,.4,.52,.64,.76,.89,1.03],colors=[ink],linewidths=.46)
    clouds = [
        (590,341,122,19,16,-.64),(295,308,150,10,11,.1),
        (145,336,160,12,20,-.5),(60,279,180,9,31,-.2),
        (172,241,287,13,27,-.08),(134,309,292,13,35,.05),
        (57,210,305,15,32,0),(37,310,232,20,27,.1)]
    for n,cx,cy,sx,sy,r in clouds:
        a,b = rng.normal(size=(2,n))
        px,py = cx+sx*a,cy+sy*(a*r+b*np.sqrt(1-r*r))
        outside = radius(px,py)>1.03
        ax.scatter(px[outside],py[outside],s=rng.uniform(.28,1.1,outside.sum()),color=ink,lw=0,marker='s')
    ax.axvline(276.8,lw=1.45,c=ink)
    ax.axhline(240.7,lw=1.45,c=ink)
    ax.text(456,65,"94.4%",color=blue,ha="right",va="center",fontsize=24.5,weight="bold",family="DejaVu Sans")
    for start,end in [((58.4,149),(58.4,53)),((419,434),(448,434))]:
        page.annotate("",xy=end,xytext=start,arrowprops=dict(arrowstyle="->",mutation_scale=11.5,lw=1.95,color=ink,shrinkA=0,shrinkB=0))
    page.plot([58.4,58.4],[275,368],c=ink,lw=1.95)
    page.plot([133,160],[434,434],c=ink,lw=1.95)
    for x,y,label,angle in [(58,211,"指标甲",90),(290,433,"指标乙信号强度",0)]:
        page.text(x,y,label,ha="center",va="center",color=blue,weight="bold",rotation=angle,fontsize=24.5)
    return fig

if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)
