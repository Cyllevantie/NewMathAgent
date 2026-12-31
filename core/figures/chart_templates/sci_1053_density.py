# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline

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

def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.1, .85, .4, .65])
    return ["#000000", "#FFA500", "#808080", "#990000"]

# 估读各条密度曲线的特征点，横轴为距离，纵轴为千分密度。
profiles = [
    ([-5,0,4,9,14,20,26,30,35,40,48,55,62,73,83,92,104,118,132,145,162,184,224],
     [0,.3,2.1,5.1,8.4,11.2,12.55,13,13.2,13,12.4,11.4,10.6,9,7.0,5.45,4,2.4,1.05,.42,.1,0,0]),
    ([-4,0,2,4,6,8,9.5,11,12.6,14,16,18,21,24,27,30,33,36,38,40,42,44,46,49,52,55,58,61,64,69,77,94,115,160,218],
     [0,.45,2.2,7,17,32,47,61,67.6,65,56,44,30,19,12,7.5,6,3.9,4.2,5,5.1,3.8,2.35,1.95,1.15,1.5,.5,.7,.25,0,0,.12,0,0,0]),
    ([0,6,12,18,25,31,36,42,48,53,59,66,73,80,89,99,107,119,134,148,161,174,188,203,219,231],
     [0,.1,.85,2.1,4.3,6.4,8.45,9.7,11.15,11.65,11.55,10.9,10.2,9,7.7,6.35,5.25,4,2.85,2.2,1.65,1.35,.9,.35,.13,0]),
    ([-4,0,2,4,6,8,10,12,13.5,15,16.5,18,20,22,25,28,31,34,36,38,40,42,45,47,50,53,57,61,65,70,75,80,83,86,89,92,100,106,112,122,128,133,146,151,155,164,169,173,178,182,186,200,213,218,222,225],
     [0,.4,2,5.7,13,23,35,48,57,61,59,52,40,29,18,10.8,7,5.8,5.2,5,3.9,4.3,5.4,5.1,3.2,3.3,2.55,1.7,.7,.85,.15,.3,1.35,1.9,.5,.07,.06,.8,.16,.06,.5,.05,.05,.5,.1,.1,1,.7,.55,.95,.12,.04,.1,.6,.15,.05])
]

def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(5.8,5.35))
    ax = fig.add_axes([133.3/580,106/535,405.3/580,363/535])
    ax.set(xlim=(-9,233.7), ylim=(-.0028,.0726), xticks=[0,50,100,150,200],
           yticks=[0,.02,.04,.06], yticklabels=["0","0.02","0.04","0.06"])
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(labelsize=14.5, length=5.5, width=.95, pad=4.5)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    ax.set_xlabel("节点间距离 (Å)", fontsize=14, labelpad=6)
    ax.set_ylabel("概率密度", fontsize=13.5, labelpad=12)
    for i in (0,2,1,3):
        x,y = profiles[i]
        d = np.linspace(x[0],x[-1],1600)
        density = np.maximum(0,CubicSpline(x,y,bc_type="clamped")(d))/1000
        ax.plot(d,density,color=colors[i],lw=2.55,solid_capstyle="round")
    ax.axvline(35,ymax=.985,color=colors[2],lw=1.65,ls=(0,(2.2,3.2)),dash_capstyle="round")
    def label(x,y,s,**kw):
        fig.text(x/580,1-y/535,s,va="center",**kw)
    label(39,48,"g",fontsize=22,weight="black",family="DejaVu Sans")
    for j,title in enumerate(["系统内节点对","系统间节点对"]):
        label(260,79+82*j,title,fontsize=14.3)
    for i,(y,n) in enumerate(zip([102.5,124.5,183.5,208.5],["132,467","711","1,464,192","319"])):
        fig.add_artist(plt.Line2D([(261+i//2)/580,(279+i//2*3)/580],[1-y/535]*2,
                                  color=colors[i],lw=2.35,solid_capstyle="round"))
        label(291,y,("全部" if i%2==0 else "已连接")+" ($n$ = "+n+")",fontsize=13.6)
    for j,s in enumerate(["94% 的系统内连接","及 84% 的系统间连接","位于指定距离范围内"]):
        label(298,272+25*j,s,fontsize=14)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(.017,.019," ",fontsize=1)
    fig.text(.982,.979," ",fontsize=1)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

