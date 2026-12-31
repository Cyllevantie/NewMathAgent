# -*- coding: utf-8 -*-
"""两簇平均信号比较。密集区域按原图估计分布，稀疏区与标注点手工估读。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.7, .15])
    return "#ff5024", "#050000"

# 标注编号、标签中心、引线末端、观测点、分组（0 为强调色）。
labels = [
    (1,410,104,409,117,409,127,1), (2,264,172,251,183,244,191,0),
    (3,360,181,367,191,376,202,1), (4,204,236,214,249,195,285,0),
    (5,156,258,174,271,197,294,0), (6,284,252,253,254,240,258,0),
    (7,383,256,347,261,334,267,1), (8,234,283,241,295,243,296,0),
    (9,341,285,306,289,293,294,1), (10,148,304,166,314,183,319,0),
    (11,180,330,158,338,145,345,0), (12,231,321,234,310,234,305,0),
    (13,284,329,267,339,250,353,1), (14,155,360,173,371,180,383,0),
    (15,148,387,150,398,162,413,0), (16,334,387,294,389,280,396,0),
    (17,332,407,305,406,290,403,0), (18,255,433,247,445,246,449,0),
    (19,348,433,321,430,307,419,0), (20,210,457,182,454,173,449,0),
    (21,304,460,290,448,292,431,0)
]
dark_tail = [(473,112),(391,139),(473,168),(476,166),(463,188),(442,193),
    (426,191),(375,215),(389,224),(382,230),(325,223),(306,238),(347,248),
    (358,265),(326,271),(287,275),(279,278),(273,284),(289,292),(310,296),
    (312,305),(261,303),(263,306),(254,295),(250,314),(263,317),(268,319),
    (284,313),(289,309),(294,310),(328,305),(349,296),(354,292),(375,293),
    (384,281),(389,278),(392,284),(398,279),(393,291),(394,296),(402,291),
    (392,303),(382,301),(374,303),(373,309),(435,322)]
warm_tail = [(332,185),(312,212),(286,214),(257,265),(253,276),(212,278),
    (200,298),(220,304),(229,293),(239,311),(149,333),(269,412),(278,408),
    (283,413),(270,420),(263,419),(261,425),(254,426),(252,452),(235,422),
    (244,424),(257,408),(249,411),(348,389)]

def draw():
    rng = np.random.default_rng(9033)
    fig = plt.figure(figsize=(5.39,5.81),dpi=100)
    ax = fig.add_axes([115/539,109/581,379/539,379/581])
    ax.set(xlim=(0,5),ylim=(0,5),xticks=[0,5],yticks=[0,5])
    ink = "#241f20"
    ax.spines[["right","top"]].set_visible(False)
    for edge in ("left","bottom"):
        ax.spines[edge].set(color=ink,linewidth=1)
    ax.tick_params(length=6.2,width=1,colors=ink,pad=7,labelsize=16)
    ax.set_xlabel("平均信号强度分布\n簇群 5",fontsize=18,color=ink,linespacing=1.02)
    ax.set_ylabel("平均信号强度分布\n簇群 4",fontsize=18,color=ink,linespacing=1.02)
    ax.xaxis.set_label_coords(.52,-.045)
    ax.yaxis.set_label_coords(-.045,.5)
    fig.text(38/539,1-57/581,"乙",weight="bold",fontsize=22,color=ink,va="center")
    palette = colors()
    def dots(x,y,k,alpha=.68):
        ax.scatter(x/75.8,y/75.8,s=15,c=[palette[k]],alpha=alpha,
                   linewidths=0,clip_on=False,zorder=1+k)
    # 低值处两侧的差异信号。分别生成上、下扇形。
    for top in (False, True):
        extent = rng.gamma(1.36,22,1750)
        ratio = rng.beta(1.6,1.55,len(extent))
        if top:
            extent = extent[extent<160]
            dots(extent*(.025+.86*ratio[:len(extent)]),extent,0)
        else:
            extent = extent[extent<134]
            dots(extent,extent*(.015+.435*ratio[:len(extent)]),0)
    core = rng.gamma(1.75, 10, 2700)
    ax.scatter(core/75.8,core*rng.uniform(.05,1.72,len(core))/75.8,
               c=["#e51b20" if str(palette[0]) == "#ff5024" else palette[0]],s=13,alpha=.41,zorder=1)
    # 随强度上升，主体分布向对角线收窄。
    x = rng.gamma(1.55,26,6000)
    x = x[x<199]
    low = .44 + .0021*np.maximum(x-80,0)
    high = 1.12 - .0024*np.maximum(x-115,0)
    y = x*(low+(high-low)*rng.beta(1.1,1.45,len(x)))
    dots(x,y,1,.61)
    dots(rng.normal(124,17,88),rng.normal(98,11,88),1,.62)
    x = rng.uniform(155,260,121)
    y = 127 + .21*(x-155)+rng.normal(0,14,len(x))
    dots(x,y,1)
    x = rng.normal(237,9,39)
    dots(x,rng.normal(149,8,len(x)),1)
    for k,tail in enumerate((warm_tail,dark_tail)):
        pts = np.array(tail + [(x,y) for *_,x,y,g in labels if g==k])
        dots(pts[:,0]-115,472-pts[:,1],k)
    for i,tx,ty,sx,sy,x,y,k in labels:
        ax.plot((np.array([sx,x])-115)/75.8,(472-np.array([sy,y]))/75.8,
                color=ink,lw=1,zorder=.7,clip_on=False)
        fig.text(tx/539,1-ty/581,f"项{i:02}",fontsize=15.2,color=ink,
                 ha="center",va="center",style="italic" if i!=9 else "normal")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.add_artist(plt.Rectangle((0,0),1,1,transform=fig.transFigure,fill=False,ec="none"))
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

