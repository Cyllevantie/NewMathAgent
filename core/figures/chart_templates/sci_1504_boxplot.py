# -*- coding: utf-8 -*-
"""工况间的信号差异。五数概括、离群点及显著性标记按原图估读。"""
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

# 各列从上至下。下须，第一四分位数，中位数，第三四分位数，上须，离群点，显著性。
DATA = [
    [
        (-1.3,-1.2,.1,1.1,1.35,[],0),
        (-.55,-.5,.02,.43,1.6,[-2.2],0),
        (-.08,-.05,.02,.13,.65,[],0),
        (.43,.45,.54,.61,1.08,[-.8],0),
        (-.75,-.38,0,.16,.3,[],0),
        (-3.7,-3,-1.63,-.55,.91,[],0),
        (-.14,.03,.2,.32,.38,[-1.44],0),
        (-.37,-.35,-.19,-.13,0,[-1.4],0),
    ],
    [
        (.45,2.3,3.15,3.96,4.92,[],2),
        (-.1,.58,1.03,1.6,2.95,[],1),
        (.07,.62,.83,1.02,1.45,[],2),
        (-.73,.04,.56,.92,1.68,[-1.14],0),
        (-1.1,-.76,-.47,-.21,1.15,[-2.51],0),
        (-2.66,-1.91,-.63,.01,2.39,[],0),
        (-2.26,-1.48,-.88,-.04,1.18,[],1),
        (-4.01,-2.89,-2.08,-1.32,-.43,[-3.74],2),
    ],
    [
        (-1.36,-.4,.1,.54,1.09,[],0),
        (-2.17,-1.66,-.1,1,1.44,[],0),
        (-1.63,-.32,.19,.68,.72,[],0),
        (-.41,-.18,0,.21,.55,[],0),
        (-.14,-.06,.21,.56,.93,[-1.55],0),
        (-1.11,-.55,-.16,.42,.68,[],0),
        (-1.84,-1.66,-1.26,-1.02,.38,[-2.69],0),
    ],
    [
        (-.51,2.15,2.71,3.35,4.29,[],2),
        (-1.31,.04,.72,1.17,2.15,[],0),
        (-.48,-.43,-.11,.31,1.27,[-4.18,-2.13],0),
        (-2.88,-1.51,-.88,-.21,.54,[7.91],0),
        (-5.85,-2.61,-1.35,-.02,.45,[7.91],0),
        (-6.54,-3.84,-2.09,-.86,.01,[-5.93],2),
        (-5.12,-3.88,-3.27,-2.64,-.76,[-7.58],2),
    ],
]
LABELS = [
    ["调节组","指标一⁺","指标二⁺","指标三⁺","双重\n指标组","效应组","记忆组","初始组"],
    ["指标四⁺\n指标二⁺","局部驻留\n记忆组","效应组","效应\n记忆组","基础单元\n记忆组","中心\n记忆组","初始组"],
]


def colors():
    base = ["#00539e","#dceaf1","#00345d","#062557","#c6e2e6","#99cee6","#4489b7","#3284bb",
            "#830000","#b60000","#c32d19","#ea5c36","#f49058","#f8b978","#fbd89d"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06,.95,len(base)))
    return base


def main():
    scale = 1.2
    fig = plt.figure(figsize=(525*scale/72,257*scale/72),facecolor="white")
    fig.text(0,.011," ",fontsize=1,va="bottom")
    fig.text(1,.989," ",fontsize=1,va="top",ha="right")
    pal = colors()
    ink = "#242628"

    def label(x,y,s,sz=9.1,**kw):
        fig.text(x/525,1-y/257,s,fontsize=sz*scale,va="center",**kw)

    for j, (left, rows) in enumerate(zip([79,159.7,315.8,396.4],DATA)):
        group = j//2
        top = [59.6,57.2][group]
        height = 136.6
        width = 74.5
        ax = fig.add_axes([left/525,1-(top+height)/257,width/525,height/257])
        r, tick = [(6,3),(8.5,4)][group]
        ax.set_xlim(-r,r)
        ax.set_ylim(len(rows)-.42,-.58)
        ax.axvline(0,color="#777777",lw=.85*scale,ls=(0,(1.25,1.2)),zorder=0)
        for spine in ax.spines.values():
            spine.set_color("#444444")
            spine.set_linewidth(.64*scale)
        ax.set_xticks([-tick,0,tick])
        ax.tick_params(axis="x",labelsize=8.2*scale,length=2*scale,width=.65*scale,pad=0)
        ax.set_yticks([])
        for i,(lo,q1,median,q3,hi,points,stars) in enumerate(rows):
            shade = pal[i+8*group]
            ax.bxp([dict(whislo=lo,q1=q1,med=median,q3=q3,whishi=hi,fliers=points)],
                positions=[i], widths=.74, vert=False, manage_ticks=False,patch_artist=True,
                boxprops=dict(facecolor=shade,edgecolor=ink,linewidth=.78*scale),
                medianprops=dict(color=ink,linewidth=1.03*scale),
                whiskerprops=dict(color=ink,linewidth=.81*scale,linestyle=(0,(1.5,.85))),
                capwidths=.13,capprops=dict(color=ink,linewidth=1.13*scale),
                flierprops=dict(marker="o",markeredgewidth=0,markerfacecolor=ink,markersize=2.1*scale))
            y = top+(i+.58)*height/len(rows)
            if j%2 == 0:
                caption = LABELS[group][i].replace("⁺", "+")
                label(left-3.7,y,caption,7.5 if "\n" in caption else 8.9,ha="right",linespacing=.98)
                ax.plot([-r-.55,-r],[i,i],color=ink,lw=.66*scale,clip_on=False)
            if stars:
                label(left+width-1.65,y,"*"*stars,5.6,rotation=90,ha="center",fontweight="bold")
        label(left+width/2+2.8,top-9,"基准与工况"+("甲" if j%2==0 else "乙"),ha="center")
        label(left+width/2+2,top+height+18,r"$\mathrm{log}_{2}$(倍数)",8.6,ha="center")
        if j%2 == 0:
            label(left-39.2,46.1,["甲","乙"][group],13.2,fontweight="bold")
        else:
            label(left+width+9.6,125.7,["第一类信号","第二类信号"][group],9.1,
                  rotation=-90,fontweight="bold",ha="center")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

