# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Polygon
from matplotlib.transforms import Affine2D
from matplotlib.colors import to_rgb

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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in (0, 3, 1, 2)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.78, .14, .52, .35])
    return ["#c81815", "#002ecf", "#00e6e6", "#008000"]


def mix(a, b, t):
    return (1-t)*np.array(to_rgb(a)) + t*np.array(to_rgb(b))


def draw():
    red, blue, cyan, green = colors()
    themed = any(os.getenv(k) for k in ("NMA_FIG_CMAP","NMA_FIG_PALETTE","NMA_FIG_CUSTOM_COLORS"))
    fig = plt.figure(figsize=(7.45, 6.9))
    ax = fig.add_axes([124.5/745, 103.5/690, 564/745, 534.5/690])
    # 从对数坐标的主刻度间距换算读图位置。
    def time(x):
        return 10**((427.3-x)/130.55)
    def space(y):
        return 10**((y-228)/175.8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(time(124.5), time(688.5))
    ax.set_ylim(space(586.5), space(52))
    ax.set_xticks(10.**np.arange(-2,3))
    ax.set_yticks(10.**np.arange(-1,3))
    ax.tick_params(which="both", direction="in", width=.9, length=2.4)
    ax.tick_params(which="major", length=4.6, labelsize=14, pad=6)
    for spine in ax.spines.values():
        spine.set_linewidth(.93)
    ax.grid(which="major", color="#888888", alpha=.3, lw=.9)
    ax.set_axisbelow("line")
    ax.set_xlabel("时间尺度（皮秒）", fontsize=16, labelpad=5)
    ax.set_ylabel("空间尺度（纳米）", fontsize=16, labelpad=8)
    tr = Affine2D().scale(1/745, -1/690).translate(0,1) + fig.transFigure

    def label(x,y,s,size=12,color="black",**kw):
        ax.text(x,y,s,fontsize=size,color=color,transform=tr,va="center",zorder=8,**kw)

    def poly(points, color, z=1, **kw):
        ax.add_patch(Polygon(points,transform=tr,fc=color,ec="none",zorder=z,**kw))

    def disc(x,y,w,h,c,z):
        ax.add_patch(Ellipse((x,y),w,h,transform=tr,fc=c,ec="none",zorder=z))

    def symbol(x,y,c,hollow=False,star=False):
        ax.plot(time(x), space(y), marker="*" if star else "o", ls="",
                ms=17 if star else (10.6 if c is cyan else 10),
                mfc="white" if hollow else c,
                mec=mix(c,"black",.48) if star else c,
                mew=1.5 if hollow or star else .7, zorder=7, clip_on=False)

    def trail(x,y,end,width=5):
        tip=np.array(end)
        origin=np.array([x,y])
        dx,dy=tip-origin
        normal=np.array([-dy,dx])*width/np.hypot(dx,dy)
        for t in np.linspace(0,.94,45):
            p=origin+t*(tip-origin)
            poly([origin+normal,p+normal*(1-t),p-normal*(1-t),origin-normal],red,4,alpha=.011)
        for r in np.linspace(1,.7,11):
            ax.add_patch(
                Ellipse((x,y),16.5*r,16.5*r,transform=tr,fc=red,ec="none",alpha=.18,zorder=5))
        disc(x,y,11,11,red,5)

    pale = mix(green,"white",.95) if themed else "#f3f8f4"
    zone = mix(blue,"white",.74) if themed else "#c3c8f6"
    poly([(126,211),(610,211),(610,453),(205,453),(205,290),(126,287)],pale,.5)
    poly([(126,287),(205.5,289),(204,512),(610,508),(610,586),(126,586)],zone,.6)
    for t in np.linspace(0,1,65):
        edge = mix(red,"white",.89) if themed else "#f2e7e2"
        center = mix(red,"white",.55) if themed else "#e29b96"
        disc(406.5,398.5,361-72*t,193-68*t,mix(edge,center,np.sin(t*np.pi/2)),1)
    for y,alpha in [(211,1),(452.5,.32),(585,1)]:
        ax.plot([126,610],[y,y],transform=tr,color=green,alpha=alpha,lw=1.9 if alpha==1 else 1.6,
                ls=(0,(2,1.9)) if alpha==1 else (0,(2,1.4)),zorder=3)
    for x in (126,610):
        ax.plot([x,x],[211,585],transform=tr,color=green,lw=1.9,ls=(0,(2,1.9)),zorder=3)
    for t in np.linspace(0,1,48):
        q=np.array([539,281])+t*np.array([43,-43])
        poly([q+3.5,[585.5,241.5],[578.5,234.5],q-3.5],green,2,alpha=.0023)
    poly([(563,235),(598,221),(583,256),(579,240)],mix(pale,green,.15),2)
    symbol(610,212,green,True,True)
    symbol(610,452,green,False,True)
    label(40,47,"a",27,weight="bold")
    trail(312,74,(349,73))
    for y,c in [(98,blue),(122,cyan),(148,green)]:
        symbol(313 if y!=148 else 314,y,c,False,y==148)
        symbol(338 if y!=148 else 340,y,c,True,y==148)
    for y,s in [(72,"已有报道的界面动态"),(97,"X 射线成像（分辨率／精度）"),
                (123,"超快透射成像"),(148,"本研究（分辨率／精度）")]:
        label(355,y,s,13.2)
    label(132,245,"静态成像",13.2,"#494c4b")
    ax.plot([133,172.5],[347,257],transform=tr,color="#494c4b",lw=1,zorder=4)
    label(309,340,"由 X 射线散射推断的\n界面动态",13.1,mix(red,"black",.12),linespacing=1.25)
    label(268,552,"时间分辨成像",13.2,blue)
    # 各项参考资料的坐标、编号及文字锚点。
    for x,y,c,opened,n,tx,ty in [
        (205.5,290,blue,True,"27",195,309),(383,281.5,cyan,True,"34",394,290),
        (127,355.5,"black",False,"30,31",138,355),(127,403.5,"black",False,"31",130,388),
        (186.7,403.5,blue,False,"23,24",198,401),(166.5,473.5,blue,False,"28",142,491),
        (205.5,473.5,blue,False,"26",217,473),(205.5,509.5,blue,False,"27",218,510),
        (186.5,526.5,blue,False,"25",198,537),(317.5,577,cyan,False,"33",330,572),
        (558,552,blue,False,"36",544,568),(608.5,508.5,blue,False,"41",623,515)]:
        symbol(x,y,c,opened)
        label(tx,ty,"文献"+n,11.4)
    for x,y,end,n,tx,ty in [
        (296.5,376,(329,375),15,296,394),(257,429,(319,409),14,267,442),
        (427.5,411.5,(522,392),21,362,411),(402,441,(455,426),13,333,447),
        (427.5,464,(502,458),22,362,475),(466,458,(521,400),12,431,482),
        (496.5,456.5,(555,378),17,493,475)]:
        trail(x,y,end)
        label(tx,ty,f"文献{n}",11.4)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches=matplotlib.transforms.Bbox.from_bounds(0,0,7.45,6.9),facecolor="#FFFFFF")
    plt.close(fig)

