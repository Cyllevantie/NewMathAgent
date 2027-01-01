# -*- coding: utf-8 -*-
"""两种工况的双侧火山图。散点为依据参考分布估读的模拟值。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#b4b4b4", "#afccee", "#ffafa9"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in (2, 1, 0)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap([.5, .13, .85])
    return base


# 通用指标编号、指示点、引线末端和标签中心高度，按原图构图估读
labels = [
    [(1,335,586,395,456,441),(2,323,602,330,499,485),
     (3,328,646,242,579,565),(4,316,640,253,621,617),
     (5,321,660,255,649,651),(6,337,604,393,545,536),
     (7,342,628,388,582,573),(8,350,633,397,606,600),
     (9,347,657,418,627,622),(10,349,659,424,643,641),
     (11,355,673,427,666,663),(12,362,678,416,684,686),
     (13,360,687,417,701,708),(14,352,702,444,727,734),
     (15,357,709,396,732,737),(16,340,730,424,759,764),
     (17,344,779,367,779,781),(18,336,796,425,798,801),
     (19,336,801,391,819,825),(20,326,825,360,840,849),
     (21,330,687,323,684,675),(22,337,705,324,709,718)],
    [(3,817,388,719,328,313),(6,820,417,730,375,362),
     (2,813,436,720,411,400),(21,827,457,735,509,512),
     (1,827,403,827,322,311),(8,841,371,925,327,320),
     (11,858,393,904,369,362),(9,850,413,908,391,384),
     (23,855,427,909,410,406),(12,850,440,913,433,429),
     (7,835,452,872,442,448),(24,853,453,905,467,469),
     (10,842,459,910,484,489),(13,820,484,844,490,492),
     (5,813,504,843,513,514),(22,828,522,881,531,532),
     (14,844,529,912,561,564),(4,801,585,869,586,584),
     (16,833,592,901,608,612),(15,868,619,896,660,664),
     (19,830,619,830,651,664),(17,831,679,917,695,696),
     (18,818,701,902,719,720),(20,803,811,814,810,799)]
]


def simulate(k, colors):
    rng = np.random.default_rng(8678+k)
    x0, y0, sx, sy = [(283,993,33.33,65.25),(772,965,43.62,156.2)][k]
    # 在不同显著性区间分别拟合中央密集带与两侧长尾。
    bands = [
        [0,1,2,3,4,5,6,7,8,9],
        [0,.5,1,1.3,1.7,2,2.4,2.8,3.2,3.6,4,4.5]
    ][k]
    counts = [
        [13100,8850,4400,2100,940,380,150,38,6],
        [11050,7920,3590,3000,1460,1170,670,390,174,68,16]
    ][k]
    left = [[], []]
    for i, n in enumerate(counts):
        y = rng.uniform(bands[i],bands[i+1],n)
        z = y * (1.66 if k else 1)
        sign = np.where(rng.random(n)<.49,-1,1)
        mag = z*(.063+.034*rng.random(n)) + np.abs(rng.normal(size=n))*(.085+.028*z)
        tail = rng.random(n)<(.032+.015*z)
        mag[tail] += rng.exponential(.46,tail.sum())
        left[0].append(sign*mag)
        left[1].append(y)
    x, y = map(np.concatenate,left)
    mask = (np.abs(x)<.585) | (y<1.301)
    x, y = x[mask], y[mask]
    # 两侧显著指标的数量、离散程度与极值独立设置。
    clouds = [(x,y,0)]
    for sign, ns in zip((-1,1), [
        ([0,70,86,84,72,65,44,14,4],[0,370,535,398,235,102,38,12,2]),
        ([0,0,0,51,46,58,61,49,28,20,8],[0,0,0,338,298,295,199,121,55,28,9])
    ][k]):
        ys = np.concatenate([rng.uniform(max(1.301,bands[j]),bands[j+1],n)
                             for j,n in enumerate(ns) if n])
        mag = .585+rng.exponential(.414 if k else .486,len(ys))
        mag += rng.random(len(ys)) * np.maximum(0,ys-(3 if k else 6))*.38
        keep = mag < (2.15 if k else 3.2)
        clouds.append((sign*mag[keep],ys[keep],1 if sign<0 else 2))
    extremes = [
        [(197,159),(240,341),(228,398),(158,439),(145,518),(162,497),
         (165,818),(197,778),(330,461),(476,859),(448,868),(435,746),
         (425,902),(415,884),(394,885),(380,887),(390,901)],
        [(713,158),(694,190),(719,210),(658,221),(655,333),(895,158),
         (819,210),(846,230),(900,230),(923,236),(907,258),(906,315),
         (968,638),(928,756),(872,762)]
    ][k]
    px, py = np.asarray(extremes).T
    for sign in (-1,1):
        take = (px-x0)*sign>0
        clouds.append(((px[take]-x0)/sx,(y0-py[take])/sy,1 if sign<0 else 2))
    return [(x0+xs*sx,y0-ys*sy,colors[c],3.6 if c==0 else 5.1)
            for xs,ys,c in clouds]


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(11.13,11.45))
    ax = fig.add_axes([0,0,1,1], xlim=(0,1113), ylim=(1145,0))
    ax.set_axis_off()
    def line(x,y,X,Y,**kw):
        ax.plot([x,X],[y,Y],solid_capstyle="butt",**kw)
    def txt(x,y,s,size=25,align="center",**kw):
        ax.text(x,y,s,ha=align,va="center",fontsize=size*.72,zorder=6,**kw)
    txt(48,87,"e",32,"left",fontweight="bold",fontfamily="DejaVu Sans",color="#231f20")
    txt(600,60,"系统 1.7 在基准条件下的信号差异分析",23)
    line(136.7,81.4,1064,81.4,color="black",lw=.9)
    for k,(a,b,x0,y0,sx,sy) in enumerate([(136.7,549.3,283,993,33.33,65.25),
                                            (641.9,1064,772,965,43.62,156.2)]):
        txt((a+b)/2,96,f"对照工况 {k+1}",23)
        for x,y,c,d in simulate(k,colors):
            ax.scatter(x,y,s=(d*.72)**2,color=c,linewidths=0,zorder=1)
        for x in (a,x0-.585*sx,x0+.585*sx):
            line(x,118.8,x,1012.4,color="black",lw=.94)
        for y in (1012.4,y0-sy*1.301):
            line(a,y,b,y,color="black",lw=.94)
        for val in range(-2 if k else -4,7,2):
            x = x0+sx*val
            line(x,1012.4,x,1020.3,color="black",lw=.94)
            txt(x,1038,str(val).replace("-","−"),24,fontfamily="Arial")
        for val in (range(6) if k else range(0,13,2)):
            y = y0-sy*val
            line(a-8,y,a,y,color="black",lw=.94)
            txt(a-16,y,str(val),24,"right",fontfamily="Arial")
        txt((a+b)/2,1074,r"$\mathrm{log}_{2}$（变化倍数）",23)
        txt(a-(61 if k else 73),566,r"$-\mathrm{log}_{10}$（误报率）",20 if k else 23,rotation=90)
        for index,x,y,u,v,h in labels[k]:
            align = "right" if u<x-14 else "left" if u>x+14 else "center"
            line(x,y,u,v,color="#808080",lw=1.52,zorder=3)
            ax.scatter(x,y,s=14,edgecolor="#808080",facecolor=colors[2],linewidth=.98,zorder=4)
            txt(u,h,f"项{index:02d}",19,align,fontstyle="italic")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
