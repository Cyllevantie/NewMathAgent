# -*- coding: utf-8 -*-
"""三种工况的双指标分布。分布形态按图模拟，分区百分数按参考图标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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

def density_map():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        colors = list(get_palette("auto"))
    else:
        colors = ["#172887", "#2044a6", "#009fcd", "#53bd47", "#b0d800", "#fff000", "#ff9100", "#ed0000"]
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    return plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("density", colors)

def distribution(panel, rng):
    # 局部坐标以方框左下角为原点。
    groups = []
    def cluster(n, x, y, sx, sy, slope=0):
        u, v = rng.normal(size=(2,n))
        groups.append((x + sx*u, y + sy*v + slope*sx*u))
    cluster(15000, 56, 49, 11 if panel == 0 else 15, 13, .06 if panel < 2 else .31)
    cluster(8000, 52, 50, 19, 19, .23)
    cluster(3800, 64, 47, 10, 21)
    if panel == 0:
        cluster(180, 96, 144, 26, 12, 1.05)
    elif panel == 1:
        t = rng.beta(2.3, 1.65, 20800)
        groups.append((62+121*t+rng.normal(0,6,t.size), 49+3*t+rng.normal(size=t.size)*(8+14*t)))
        cluster(4300, 145, 49, 19, 21)
        cluster(260, 127, 160, 24, 17, .75)
        cluster(140, 158, 125, 9, 17)
    else:
        t = rng.beta(2.5, 2.0, 19200)
        groups.append((55+143*t+rng.normal(0,6,t.size), 51+42*t+56*t**3+rng.normal(size=t.size)*(15-7*t)))
        cluster(6800, 126, 55, 20, 17, .27)
        cluster(3100, 101, 69, 28, 24, .38)
        cluster(240, 126, 170, 20, 13, .95)
    x,y = np.hstack(groups)
    keep = (x > 0) & (x < 253) & (y > 0) & (y < 253)
    x,y = x[keep], y[keep]
    h, _, _ = np.histogram2d(x,y,bins=253,range=((0,253),(0,253)))
    z = gaussian_filter(h,2.1)[x.astype(int),y.astype(int)]
    z = np.clip((z / z.max())**.78 + rng.normal(0,.048,len(x)),0,1)
    return x,y,z

def main():
    fig = plt.figure(figsize=(9.6,4.22),dpi=100)
    ink = "#261a17"
    cmap = density_map()
    rng = np.random.default_rng(8558)
    def label(x,y,s,size=15,**kwargs):
        fig.text(x/960,1-y/422,s,fontsize=size,va="center",**kwargs)
    label(41,47,"a",22,weight="black",fontfamily="DejaVu Sans")
    label(59,336,"指标乙",13.7,ha="center",rotation=90)
    for x,y in [(201,374),(80,252)]:
        fig.add_artist(matplotlib.patches.FancyArrow(80/960,48/422,(x-80)/960,(374-y)/422,
            transform=fig.transFigure, width=2/(422 if y==374 else 960),
            head_width=12/(422 if y==374 else 960),head_length=15/(960 if y==374 else 422),
            overhang=.37,length_includes_head=True,facecolor=ink,linewidth=0))
    values = [("3.44","0.16","96.3","0.058"),("1.65","3.35","59.7","35.3"),("3.88","30.3","55.7","10.1")]
    for i,left in enumerate([138,401,664]):
        label(left+126,63,["基准工况","未增强工况","增强工况"][i],14.2,ha="center")
        ax = fig.add_axes([left/960,89/422,253/960,253/422],xlim=(0,253),ylim=(0,253))
        x,y,z = distribution(i,rng)
        ax.scatter(x,y,c=z,cmap=cmap,vmin=0,vmax=1,s=.46,marker="s",linewidths=0)
        for spine in ax.spines.values():
            spine.set_color(ink)
            spine.set_linewidth(1.35)
        ax.plot([0,92,253],[95,71,80],color=ink,lw=1.5)
        ax.plot([82,92,92],[0,71,253],color=ink,lw=1.5)
        for axis,major in [(ax.xaxis,[27,111,171,229]),(ax.yaxis,[36,110,172,230])]:
            ticks = [1,4,7,9,11,13,15,17,19,21,23,25,29,32,35,38,41,45,49,53,58,63,69,75,82,91,100]
            for start in major[1:]:
                ticks.extend(start+59*np.log10(np.arange(2,10)))
            axis.set_ticks(major)
            axis.set_ticks([p for p in ticks if p<253],minor=True)
        ax.tick_params(length=5,width=1,color=ink,labelbottom=False,labelleft=False)
        ax.tick_params(which="minor",length=2.4,width=.85,color=ink)
        if i == 0:
            for pos,txt in zip([27,111,171,229],["0","$10^{3}$","$10^{4}$","$10^{5}$"]):
                label(left+pos,359,txt,15,ha="center")
            for pos,txt in zip([36,110,172,230],["0","$10^{3}$","$10^{4}$","$10^{5}$"]):
                label(119,333-pos,txt,15,ha="right")
        for j,(code,num) in enumerate(zip([5,6,8,7],values[i])):
            label(left+(240 if j%2 else 4),110 if j<2 else 299,
                  f"区{code}\n{num}",14.6,ha="right" if j%2 else "left",linespacing=1.02,
                  bbox=dict(facecolor="white",alpha=.72,edgecolor="none",pad=1))
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(0,0," ",fontsize=1,va="bottom")
    fig.text(1,1," ",fontsize=1,ha="right",va="top")
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()
