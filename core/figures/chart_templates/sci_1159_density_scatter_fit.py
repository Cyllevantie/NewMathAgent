# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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

def colors():
    base = ["#63b2ff", "#18b561", "#8a74cf", "#006abb", "#00b64f"]
    cmap = LinearSegmentedColormap.from_list("density", ["#0000ff","#004aff","#04eaff","#00ff12","#ffff00","#ff0000"])
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in (0,1,2,0,1)]
        cmap = LinearSegmentedColormap.from_list("palette", pal)
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    return base, cmap

def clouds():
    # 按双对数显示坐标估读各簇的中心、离散程度与长尾。
    rng = np.random.default_rng(8690)
    groups = []
    for n,x,y,sx,sy in [
        (2050,294,414,7.7,30),(1010,296,413,13.3,34),
        (515,298,480,13,43),(410,323,422,9,34),
        (505,297,526,2.4,60),(230,298,627,2.1,24),
        (75,291,618,13,44),(21,282,716,14,20),
        (84,366,420,19,39),(60,447,423,38,36),(28,539,417,41,35)
    ]:
        groups.append((rng.normal(x,sx,n),rng.normal(y,sy,n)))
    x,y = np.hstack(groups)
    x = np.r_[x,277,285,295,739,647,649,652,603,588,249,272,287]
    y = np.r_[y,246,238,279,456,548,405,422,458,492,617,746,747]
    keep = (y < 749) & ((x < 340) | (x > 350))
    x,y = x[keep],y[keep]
    i,j = x.astype(int),y.astype(int)
    hist = np.zeros((857,902))
    np.add.at(hist,(i,j),1.)
    density = gaussian_filter(hist,2.1)[i,j]
    score = np.clip((density-.047)/np.where(y>480, .82, 1.86) + rng.normal(0,.18,len(x))*np.minimum(density*3,1),0,1)
    return x,y,score

def draw():
    fig = plt.figure(figsize=(8.57,9.02))
    ax = fig.add_axes([0,0,1,1],xlim=(0,857),ylim=(902,0))
    ax.axis("off")
    c,cmap = colors()
    def label(x,y,s,size=39,color="black",**opts):
        ax.text(x,y,s,ha="center",va="center",fontsize=.72*size,color=color,**opts)
    label(58,68,"B",62,weight="bold",family="DejaVu Sans")
    label(489,57,"独立样本，指标 01$^{+}$  指标 02$^{+}$",39)
    label(299,185,"未响应状态\n样本群体",39,c[3],linespacing=1.23)
    label(581,185,"响应状态\n样本群体",39,c[4],linespacing=1.23)
    label(509,643,"初始状态样本群",39,c[2])
    label(511,847,"通道 01 信号",39)
    label(59,431,"通道 02 的信号强度",39,rotation=90)
    x,y,z = clouds()
    ax.scatter(x,y,c=z,cmap=cmap,vmin=0,vmax=1,s=5.4,linewidths=0)
    for k,box in enumerate([(192.5,252.8,147.5,283.3),(349,252.8,443.8,283.3),(192.5,542.4,147.5,198)]):
        a,b,w,h=box
        ax.add_patch(Rectangle((a,b),w,h,fill=False,edgecolor=c[k],lw=6.3))
    ax.add_patch(Rectangle((162,110.7),653,654,fill=False,edgecolor="black",lw=1.7))
    def ticks(vertical, positions, length, width):
        p=np.asarray(positions)
        if vertical:
            ax.hlines(p,162-length,162,color="black",lw=width)
        else:
            ax.vlines(p,765,765+length,color="black",lw=width)
    ticks(False,[164,276,294,311,424,597,750],17,3.5)
    ticks(False,[172,182,193,204,215,231,244,262,281,284,287,290,297,300,303,307,328,343,358,374,386,397,407,415,481,514,534,550,562,572,582,590,647,672,690,706,717,728,737,744,795],9,1.95)
    ticks(False,[215,374,550,706],12,1.9)
    ticks(True,[171,320,474,629,683,694,747],18,3.5)
    ticks(True,[129,178,187,196,206,218,231,248,277,327,335,343,354,366,379,399,425,481,490,499,510,522,540,560,589,634,642,647,652,658,665,669,675,686,689,692,698,705,713,718,723,729,735,741],9,1.95)
    ticks(True,[218,366,522,658,718],13,2.4)
    def power(x,y,exponent,sign=""):
        label(x,y,sign+"10",23)
        label(x+18+(4 if sign else 0),y-16,str(exponent),23)
    for y,e in [(177,5),(326,4),(479,3),(635,2),(753,2)]:
        power(106 if y<750 else 97,y,e,"-" if y>750 else "")
    label(112,686,"0",23)
    for x,e in [(190,3),(443,3),(617,4),(769,5)]:
        power(x,811,e,"-" if x<200 else "")
    label(306,811,"0",23)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

