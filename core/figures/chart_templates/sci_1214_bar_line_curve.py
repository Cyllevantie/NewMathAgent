# -*- coding: utf-8 -*-
"""两类系统在两组条件下的信号。波形和样本由图形估读，仅供示意。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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
plt.rcParams["savefig.pad_inches"] = 0


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        ink = [pal[i % len(pal)] for i in range(2)]
    elif os.getenv("NMA_FIG_CMAP"):
        ink = list(plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.23, .76]))
    else:
        return ["#D3D3D3", "#C8DDF9"], ["#A0A0A5", "#8CBDFA"], ["#858585", "#409AFF"]
    fill = [np.array(matplotlib.colors.to_rgb(c))*.43+.57 for c in ink]
    return fill, ink, ink


def main():
    scale = 72/120
    fig = plt.figure(figsize=(964/120, 843/120))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0,964), ylim=(843,0))
    ax.set_axis_off()
    fill, dot, err = colors()
    rng = np.random.default_rng(8747)

    def label(x,y,s,size=43,**kw):
        ax.text(x,y,s,fontsize=size*scale,ha="center",va="center",**kw)

    def line(x,y,width=4.3,c="black",**kw):
        ax.plot(x,y,lw=width*scale,color=c,solid_capstyle="projecting",**kw)

    def trace(left, right, baseline, events, marks, depth):
        x = np.arange(left,right,.2)
        u = np.arange(left,right+1,1.7)
        y = np.interp(x,u,rng.normal(0,depth,len(u))) + np.interp(
            x, np.arange(left,right+8,8),rng.normal(0,1.45,len(np.arange(left,right+8,8))))
        y += 1.45*np.sin((x-left)/14) + baseline
        for pos,amp in events:
            y += amp*np.interp(x-pos,[-2,-.65,0,.6,1.4,3.2,5.6],[0,.13,1,.4,.15,.04,0])
        line(x,y,3.2)
        for pos in marks:
            ax.fill([pos-5,pos+5,pos],[baseline-28,baseline-28,baseline-13],c="#161416")

    label(242,55,"类型1 条件01")
    label(610,55,"类型1 条件02")
    trace(64,403,133,[(87,4),(149,3),(188.5,40),(218,13),(276,6),
                      (359,5),(381,5)],[189,219],1.15)
    trace(443,783,134.5,[(449,9),(467.8,58),(480,9),(548,14),(580,5),
          (616,13),(630,7),(648,15),(654,6),(687.6,30),(754,7),(774,12)],
          [469,548,616,649,685,775],1.55)
    line([743,824,824],[170,170,146],5.6)
    label(883,155,"10单位",32)
    label(797,196,"500毫秒",34)
    for i in range(2):
        ax.scatter(475,279+52*i,s=(17*scale)**2,c=[dot[i]],edgecolors="none")
        label(575,279+52*i,"条件0"+str(i+1),43)

    # 中心、均值、误差半宽、横向错位与样本读数
    groups = [
        (212, .71,.19,[(-36,.22),(-18,.44),(-18,1.38),(0,.24),(0,.93),
                        (18,1.5),(18,1.19),(18,.28),(36,.11)]),
        (341,2.81,.83,[(-26,2.47),(0,7.86),(0,4.56),(0,2.19),(26,2.24),
                        (0,1.45),(0,1.01),(0,.68)]),
        (556,2.12,.23,[(-26,2.26),(0,3.01),(0,2.26),(0,1.81),(0,1.28),(26,2.01)]),
        (685,2.66,.26,[(-13,3.11),(-13,2.51),(-13,1.97),(0,3.91),(0,3.52),
                        (0,1.55),(13,2.96),(13,2.39),(13,1.97)])]
    def ordinate(v):
        return 694.5-38.85*v

    for j,(x,mean,half,samples) in enumerate(groups):
        i = j%2
        ax.add_patch(Rectangle((x-43.2,ordinate(mean)),86.4,38.85*mean,
                               facecolor=fill[i],edgecolor="none"))
        offsets,values = np.array(samples).T
        ax.scatter(x+offsets,ordinate(values),s=(16.4*scale)**2,edgecolor="none",
                   c=[dot[i]],alpha=.96,zorder=3)
        y1,y2=ordinate(mean+half),ordinate(mean-half)
        line([x,x],[y1,y2],3.8,err[i],zorder=4)
        for y in (y1,y2):
            line([x-20,x+20],[y,y],3.8,err[i],zorder=4)
    line([126.5,126.5,772],[305,694.5,694.5])
    for v in (0,5,10):
        line([100.5,126.5],[ordinate(v)]*2)
        label(61 if v==10 else 76,ordinate(v)+1,str(v),42)
    for j,x in enumerate([276,620]):
        line([x,x],[694.5,720.5])
        label(x,746,"类"+str(j+1),39)
    label(451,779,"系统类型",41)
    line([214,339],[311]*2)
    label(276,282,"**",56,fontweight="bold",fontfamily="DejaVu Sans")
    line([558,683],[502.5]*2)
    label(619,454,"不显著",35)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

