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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                  "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["savefig.pad_inches"] = 0

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)], pal[2 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.12, .86, .52])
    return "blue", "red", "black"

# 每组轮廓以（指标值，半宽）记录，散点以（横向偏移量，指标值）记录。
groups = [
    (191.5, "o", [(154,0),(170,1),(187,8),(207,12),(236,13),(265,10),(288,1),(308,0)],
     [(-12,188),(-12,216),(-12,252),(-6,267),(-4,230),(2,275),
      (3,191),(6,224),(8,207),(12,241),(12,208)]),
    (240.3, "s", [(115,0),(126,3),(146,10),(163,11),(180,14),(193,6),(202,0)],
     [(-12,162),(-7,178),(-7,136),(-2,172),(1,145),(4,182),(7,148),(11,181)]),
    (288.8, "o", [(0,0),(2,10),(3.8,15),(5.2,13),(8,6),(10,4),(13,0),(20,0)],
     [(-12,1.8),(-12,4.5),(-7,6.6),(-5,4.7),(0,9.6),(2,4.7),(4,6.9),(5,3.2),(12,3.4)]),
    (337.3, "o", [(-.35,0),(0,8),(.6,14),(1,10),(1.5,0)],
     [(-12,.5),(-9,1.2),(-5,.7),(-2,1.1),(0,.25),(3,.85),(7,.3),(12,.7)])
]

def main():
    blue, red, ink = colors()
    unit = .6
    fig = plt.figure(figsize=(411/120,442/120),dpi=120)
    ax = fig.add_axes([0,0,1,1], xlim=(0,411), ylim=(442,0))
    ax.set_axis_off()

    def line(xs, ys, width=1.25, **kw):
        ax.plot(xs, ys, lw=width*unit, color="black", solid_capstyle="butt", **kw)

    def label(x,y,s,size=19,ha="center",**kw):
        ax.text(x,y,s,fontsize=size*unit,va="center",ha=ha,**kw)

    def height(v):
        return 322.7 - 5.04*v if v <= 20 else 202.7 - (v-100)*.337

    label(54,54,"h",37,weight="heavy",fontfamily="DejaVu Sans")
    label(63,220,"每 10,000 个单元中\n保留的单元数",21.5,rotation=90,linespacing=1.15)
    line([159.6,159.6],[101,205])
    line([159.6,159.6,371],[219,322.7,322.7])
    for top in (199,213.6):
        line([154,165.2],[top,top+11.2],1.45)
    for v in [0,5,10,15,20,100,200,300,400]:
        y = height(v)
        if v not in (100,20):
            line([150,159.6],[y,y])
        label(141,y,str(v),18.5,ha="right")

    for i,(x,marker,profile,points) in enumerate(groups):
        line([x,x],[323,332.3])
        label(x,351.5,["低龄","高龄"][i%2],16.8)
        v,w = np.array(profile).T
        values = np.linspace(v.min(),v.max(),250)
        widths = PchipInterpolator(v,w)(values)
        yy = [height(t) for t in values]
        ax.plot(np.r_[x-widths,x+widths[::-1]],np.r_[yy,yy[::-1]],
                lw=3.1*unit,color=[blue,red,blue,ink][i],solid_capstyle="round")
        dx,vals = np.array(points).T
        if i == 2:
            ax.fill_betweenx(yy,x-widths,x+widths,facecolor="none",edgecolor=ink,
                             hatch=chr(92)*7,lw=0,zorder=1)
        if i in (0,2):
            for q in np.percentile(vals,[25,50,75]):
                radius = PchipInterpolator(v,w)(q)
                line([x-radius,x+radius],[height(q)]*2,1.6,ls=(0,(1.1,.85)))
        ax.scatter(x+dx,[height(t) for t in vals],s=(10.25*unit)**2,marker=marker,
                   color=ink,edgecolors="none",zorder=4)

    for x,y,stars in [(197,112,"****"),(289.9,190.7,"**")]:
        line([x,x,x+49.7,x+49.7],[y+11.4,y,y,y+11.4])
        label(x+24,y-4,stars,26,fontfamily="DejaVu Sans")
    for x,txt in [(218,"未处理组"),(317.8,"处理组")]:
        line([x-27.6,x+27.6],[377.4,377.4])
        label(x,393,txt,20)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

