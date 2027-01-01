# -*- coding: utf-8 -*-
"""双工况信号分布。散点依据参考图估读，密集重叠处为近似值。"""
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.12,.53,.89])
    return ["#FF2C8B", "#74D5FF", "#FFD679"]


# 每批按绘制顺序列出信号类别及 (对数倍变, 信号强度)。
left = [
    (1, [(.69,.25),(.87,.06),(.95,.55),(1.15,.04),(1.22,.37),(1.43,.28),
         (1.59,2.66),(1.70,1.16),(2.26,1.25),(2.48,.81),(2.83,1.29),
         (3.40,1.85),(4.68,.68),(6.65,1.44),(1.64,1.18),(1.62,1.02),
         (1.34,.85),(1.32,.07),(1.58,.18),(1.89,.08),(2.54,.03),
         (3.29,.06),(3.44,.03),(3.48,.03),(4.73,.03),(5.73,0),(6.45,.09)]),
    (0, [(.34,.16),(2.40,2.49),(3.75,5.40),(4.06,2.99),(2.20,.12)]),
    (1, [(2.08,.01)]), (0, [(1.94,.04)]),
    (2, [(-.64,0),(-.04,0),(.71,.19),(1.33,.01)])
]
right = [
    (1, [(-.77,0),(1.29,.62),(1.43,.04),(1.69,3.35),(1.85,2.68),(1.74,1.42),
         (1.94,1.38),(2.05,.53),(2.31,1.14),(2.41,.41),(3.69,2.55),(3.45,1.06),
         (3.30,.05),(3.13,0),(4.02,.06),(4.41,5.45),(5.08,1.02),(4.71,0),
         (5.91,.05),(6.46,.03),(7.34,2.12),(7.11,.09)]),
    (0, [(.22,3.78),(2.00,39.32),(3.95,4.18),(2.56,.25),(1.22,.11)]),
    (2, [(.16,.03),(-.18,0),(.82,0),(.46,0),(1.92,0)])
]

# 标注锚点按原版面坐标布置，线段起点与文字单独控制。
labels = [
    [("指标甲$_{2}$",363,120,None),("指标乙$_{2}$",378,242,(355,254,374,248)),
     ("指标丙$_{2}$",268,218,(300,281,297,237)),("14号信号",167,245,(273,272,257,264)),
     ("4号信号",399,312,None),("项丁",227,329,(264,419,245,346))],
    [("指标甲$_{2}$",801,155,None),("丙$_{2}$项",656,341,(723,393,688,364)),
     ("项丁",730,329,(780,418,758,343)),("指标乙$_{2}$",783,351,(847,390,833,368)),
     ("11号信号",861,334,(863,382,885,350)),("4号信号",898,364,(961,404,956,384))]
]


def draw():
    colors = _resolve_colors()
    w,h = 1126,594
    fig = plt.figure(figsize=(w/144,h/144), dpi=144)
    def label(x,y,s,size=11.7,align="center",rotation=0):
        fig.text(x/w,1-y/h,s,fontsize=size,ha=align,va="center",rotation=rotation)
    for i,(x,y,width,height,limit,groups) in enumerate([
        (153.3,87,332.9,332.6,6,left),(647.6,83.8,334,334.2,50,right)
    ]):
        ax = fig.add_axes([x/w,1-(y+height)/h,width/w,height/h])
        ax.set(xlim=(-2,8),ylim=(0,limit),xticks=np.arange(-2,9,2),
               yticks=np.arange(0,limit+1,2 if i==0 else 10))
        ax.spines[["right","top"]].set_visible(False)
        for side in ("bottom","left"):
            ax.spines[side].set_linewidth(.63)
        ax.tick_params(length=4.1,width=.62,pad=3.7,labelsize=12)
        for tick in ax.get_xticklabels()+ax.get_yticklabels():
            tick.set_fontfamily("Arial")
        ax.axvline(0,color="black",lw=1.07,ls=(0,(4,3.8)),zorder=1)
        for group,points in groups:
            ax.scatter(*np.asarray(points).T,s=83,facecolor=colors[group],edgecolor="black",
                       linewidth=.66,clip_on=False,zorder=3)
        label(x+width/2,57,["工况一（系统十二型）","工况二（系统四型）"][i])
        label(x+width/2,484,"试验组相对对照组倍变（log$_{2}$）",11.1)
        for name,tx,ty,segment in labels[i]:
            label(tx,ty,name,11.25,"left")
            if segment:
                a,b,c,d=segment
                fig.add_artist(plt.Line2D([a/w,c/w],[1-b/h,1-d/h],transform=fig.transFigure,
                                          lw=.65,color="black",zorder=5))
    for x,s in [(62,"系统十二型在工况一中的"),(94,"信号强度（单位／毫升）"),
                (533,"系统四型在工况二中的"),(565,"信号强度（单位／毫升）"),
                (1033,"系统三十八型的"),(1065,"信号强度（单位／毫升）")]:
        label(x,253,s,11.25,rotation=90)
    for k,(x,s) in enumerate([(105,"基础型信号组分"),(320,"经增强或转换处理后的信号组分"),(744,"保护型或恢复型信号组分")]):
        fig.add_artist(plt.Line2D([x/w],[1-532.5/h],marker="o",ms=9.08,mew=.66,mec="black",
                                 mfc=colors[k],transform=fig.transFigure))
        label(x+22,532.5,s,12,"left")
    fig.text(0,0," ",fontsize=1,va="bottom")
    fig.text(1,1," ",fontsize=1,ha="right",va="top")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

