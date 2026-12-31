# -*- coding: utf-8 -*-
"""三种工况下的信号分布。轮廓和统计值据图估读，非原始观测数据。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.3, 0.9, 0.04])
    return ["#3453ad", "#d6c509", "#ef3994"]


# 每个结点表示相对面板左边界的位置及距基线高度。面板宽316，高596。
TOTAL = [
    [(0,0),(57,0),(72,6),(79,20),(85,69),(89,164),(94,323),(100,504),(104,561),(108,524),(113,364),(119,166),(126,105),(134,85),(150,71),(175,66),(211,66),(226,84),(234,97),(243,94),(250,96),(258,75),(268,44),(283,12),(299,2),(316,0)],
    [(0,0),(38,2),(49,9),(54,37),(58,112),(62,270),(66,451),(70,568),(73,538),(77,415),(81,224),(86,134),(92,99),(102,80),(120,69),(145,65),(160,77),(175,88),(183,82),(193,56),(206,23),(216,9),(231,0),(316,0)],
    [(0,0),(16,0),(27,10),(35,15),(43,34),(47,83),(51,212),(55,390),(60,565),(63,540),(66,427),(71,244),(76,110),(84,59),(94,40),(111,33),(135,35),(146,64),(154,96),(160,122),(166,129),(171,128),(178,100),(190,48),(203,14),(218,4),(235,0),(316,0)]
]
MID = [
    [(0,0),(93,0),(99,7),(106,30),(114,83),(126,81),(150,71),(167,63),(190,66),(211,55),(225,49),(243,21),(263,3),(270,0),(316,0)],
    [(0,0),(62,0),(68,12),(76,78),(80,102),(91,94),(101,78),(125,67),(144,63),(161,55),(171,41),(188,11),(202,0),(316,0)],
    [(0,0),(54,0),(61,9),(70,70),(74,68),(84,45),(101,33),(125,28),(149,31),(162,23),(181,2),(188,0),(316,0)]
]
PEAKS = [(103,9.2,525,249,22.5,73),(70,7.1,522,183,17,57),(60.5,7.4,558,168,19,108)]
VALUES = [("45.1 ± 3.1","39.2 ± 2.3","15.5 ± 0.9"), ("43.8 ± 3.5","41.1 ± 0.8","13.8 ± 1.5"), ("51.7 ± 1.5","20.9 ± 0.6","26.6 ± 2.1")]


def render():
    w, h = 1535, 1073
    fig = plt.figure(figsize=(w/144, h/144), facecolor="white")
    fig.text(.011, .016, " ", fontsize=1)
    fig.text(.989, .983, " ", fontsize=1)
    pal = colors()
    default = isinstance(pal,list) and pal[0] == "#3453ad"
    edges = ["#0074ba","#d6c509","#ff2887"] if default else pal
    fills = ["#c1cbe2","#e7e6c2","#f3c7db"] if default else pal
    rng = np.random.default_rng(8634)

    def label(x,y,s,size,**kwargs):
        fig.text(x/w,1-y/h,s,fontsize=size/2,va="center",ha=kwargs.pop("ha","center"),**kwargs)

    label(82,86,"B",62,fontfamily="Arial",weight="bold",color="#231f20")
    label(826,81,"信号 1 + 信号 3",43)
    fig.add_artist(plt.Line2D([288/w,1422/w],[1-126/h]*2, transform=fig.transFigure, lw=2,color="#231f20",solid_capstyle="butt"))
    label(111,495,"计数",40,rotation=90)
    for i,(left,title,dy) in enumerate(zip([246.5,697,1151],["0 小时","48 小时 对照","48 小时 处理"],[129,105,99.5])):
        label(left+156,170,title,40)
        ax = fig.add_axes([left/w,(h-799)/h,316/w,595.5/h])
        ax.set(xlim=(10,80),ylim=(0,595.5/dy*500))
        ax.set_xticks([10,30,50,70],labels=["10K","30K","50K","70K"])
        ax.set_xticks(np.arange(10,81,5),minor=True)
        ax.set_yticks(np.arange(0,595.5/dy*500,500))
        ax.set_yticks(np.arange(0,595.5/dy*500,100),minor=True)
        ax.tick_params(axis="x",width=1.9,length=8.5,pad=2,labelsize=19)
        ax.tick_params(axis="y",width=1.9,length=4.5,labelleft=False)
        ax.tick_params(axis="x",which="minor",width=1.9,length=3.6)
        ax.tick_params(axis="y",which="minor",width=1.9,length=1.8)
        for tick in ax.get_xticklabels():
            tick.set_fontfamily("Arial")
        for k in range(int(595.5/dy)+1):
            label(left-18,783 if k==0 else 794-dy*k, f"{k/2:.1f}K" if k else "0",38,ha="right",fontfamily="Arial")
        for spine in ax.spines.values():
            spine.set_linewidth(1.95)
        x = np.arange(0,316.01,0.8)
        def draw(z):
            return 10+70*z/316
        def profile(nodes,noise):
            y = PchipInterpolator(*np.array(nodes).T)(x)
            return np.maximum(0, y+rng.normal(0,noise,len(x))*np.minimum(y/80,1)**.5)
        a,b,c,d,e,f = PEAKS[i]
        first = c*np.exp(-.5*((x-a)/b)**2)
        last = f*np.exp(-.5*((x-d)/e)**2)
        parts = [first,profile(MID[i],4.1),last]
        for j in (0,2,1):
            y = np.round(parts[j]/2)*2*500/dy
            ax.fill_between(draw(x),y,0,color=fills[j],lw=0,alpha=(1 if j!=1 else .75) if default else .40)
            ax.plot(draw(x),y,color=edges[j],lw=.79 if j!=1 else .63,zorder=2.45,alpha=.95 if j!=1 else .85)
        ax.plot(draw(x[::2]),profile(TOTAL[i],2.2)[::2]*500/dy,color="black",lw=1.95,zorder=2.4)
        if not i:
            label(147,839,"信号",32)
        for j, value in enumerate(VALUES[i]):
            base = [248,704,1164][i]
            label(base,903+44.5*j,f"组{j+1}占比",29,ha="left",color=pal[j])
            label(base+121-(12 if i else 0),905+44.5*j,value,38,ha="left",fontfamily="Arial",color=pal[j])
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
    plt.close(fig)


if __name__=="__main__":
    render()

