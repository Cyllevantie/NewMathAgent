# -*- coding: utf-8 -*-
"""四组样本在各分类下的皮尔逊残差。数值由参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap, Normalize
from matplotlib.patches import FancyBboxPatch
from matplotlib.transforms import Affine2D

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

W, H = 1828, 1941
def _resolve_colors():
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if not name:
            return ListedColormap(pal)
    return plt.get_cmap(name or "Blues")

# 依次为标题、类别、旋转标记、左边界、上边界、宽度、零线、单位高度、
# 纵轴刻度、残差、组占比、检验标注（中心位置、宽度、显著性、卡方值）。
tags = [f"{i:02}" for i in range(1, 15)]
groups = ["甲类组","乙类组","丙类组"]
modes = ["模式甲","模式乙"]
kind = "所属组别（自报）"
rows = [
    [
        ("状态标签",tags,0,107,42,658,289.3,8.59,[0,10,20],
         [.74,-1.91,4.19,.99,1.28,-6.15,-1.83,1.58,-5.55,27.03,-3.61,5.25,.21,2.33],
         [10,10,16,60,4,30,20,10,30.5,10,44,2.5,1,58],None),
        (kind,groups,90,862,39,141,236,35.38,[-2,0,2,4],
         [5.14,-2.9,3.03],[7.5,78,14.5],(951,288,131,"***","44.2")),
        ("运行模式",modes,90,1182,41,94,185.1,105,[-1,0,1],
         [-1.49,1.23],[41,59],(1253,287,122,"不显著","3.7")),
        ("采集方案",["甲","乙"],0,1433,41,94,255.3,48.3,[-2,0,2,4],
         [-1.77,4.13],[84,16],(1503,288,129,"***","20.2"))
    ],[
        ("状态标签",tags,0,106,539.5,658,794.8,2.081,[0,50,100],
         [-21.4,5.1,-3.8,5.5,19.4,-4.8,6.3,5.8,-5.4,115.5,-11.2,9.2,.4,9.8],
         [40,6,19,22,3,15,5,14,22,3.5,23,1,23],None),
        (kind,groups,90,862,538,141,687.7,79.9,[-2,-1,0,1],
         [-1.88,.6,1.69],[20.5,76.5,3],(1012,618,123,"不显著","6.7")),
        ("运行模式",modes,90,1182,540,94,694.1,20.9,[-5,0,5],
         [-6.96,6.66],[48,52],(1269,620,142,"***","101.5")),
        ("采集方案",list("甲乙丙丁"),0,1433,540,188,697.8,19.48,[-5,0,5],
         [-7.3,7.33,-2,5.84],[41,27,23.5,9],(1605,620,143,"***","139.3"))
    ],[
        ("综合评分",list("0123456"),0,107,1031,329,1201.1,14.07,[-10,-5,0,5,10],
         [-9.21,.03,11.04,-.42,10.94,-.31,-.64],[15,1,9,0,0,0,0],(367.5,1133,143,"***","335.4")),
        ("信号密度",list("甲乙丙丁"),0,576.4,1032,188,1277.7,2.274,[0,50,100],
         [18.2,-23.7,-21.8,101.5],[11,43,41,5],(681,1133,170,"***","11,734.4")),
        (kind,groups,90,862.4,1032,141,1170.8,40.84,[-4,-2,0,2],
         [3.04,-1.68,-3.93],[48,46,6],(940,1133,131,"***","40.0")),
        ("信号类型",["二维","合成型"],90,1182,1030.5,94,1219.5,382,[-.2,0,.2,.4],
         [-.29,.456],[70.5,29.5],(1252,1134,122,"不显著","0.3")),
        ("采集方案",["横向","纵向"],90,1433,1029,94,1182.8,37.03,[-4,-2,0,2,4],
         [3.75,-3.94],[53,47],(1510,1134,131,"***","31.4"))
    ],[
        ("异常状态",["是","否"],90,107,1512,94,1752.5,142.2,[-.5,0,.5,1,1.5],
         [-.42,1.585],[94,6],(176,1613,119,"不显著","2.7")),
        ("超载状态",["是","否"],90,310.4,1513,94,1745.4,22.07,[0,5,10],
         [-3.08,9.84],[91,9],(393,1614,140,"***","106.2")),
        ("停机记录",["是","否"],90,576.4,1514,94,1675.3,32.16,[-4,-2,0,2,4],
         [-4.32,4.54],[53,47],(654,1616,131,"***","39.2")),
        (kind,groups,90,862.5,1514,141,1712.6,23.63,[0,5],
         [7.79,-3.62,-4.27],[26.5,68.5,5],(938,1616,129,"***","92.0")),
        ("运行模式",modes,90,1182,1514,94,1677.1,68.1,[-2,-1,0,1,2],
         [-2,2.18],[54,46],(1244,1616,100,"*","8.8")),
        ("保障方案",["基础方案","补充方案"],90,1433,1515,94,1722.6,13.79,[-5,0,5,10,15],
         [-6.66,13.99],[81,19],(1514,1615,143,"***","240.0"))
    ]
]

def draw():
    fig = plt.figure(figsize=(W/144,H/144))
    cmap = _resolve_colors()
    norm = Normalize(0,50,clip=True)

    def label(x,y,s,size=10,**kw):
        fig.text(x/W,1-y/H,s,ha="center",va="center",fontsize=size,**kw)

    def annotate(cx,cy,w,stars,value):
        box = FancyBboxPatch(((cx-w/2)/144,(H-cy-21.75)/144),w/144,43.5/144,
                             boxstyle="round,pad=0,rounding_size=0.04",
                             transform=Affine2D().scale(144/W,144/H)+fig.transFigure,edgecolor="black",
                             facecolor="#fafafa",linewidth=.67,zorder=3)
        fig.add_artist(box)
        label(cx,cy-1,stars+rf", $\chi^2$ = {value}",7.7 if stars=="不显著" else 9.2,zorder=4)

    for i,row in enumerate(rows):
        ty = (11,511,1004,1486)[i]
        label(13,ty,"甲乙丙丁"[i],12.3,weight="bold")
        for j,(title,categories,rot,x,y,width,zero,scale,ticks,values,percent,stat) in enumerate(row):
            height=314
            ax=fig.add_axes([x/W,1-(y+height)/H,width/W,height/H])
            ax.set_ylim((zero-y-height)/scale,(zero-y)/scale)
            n=len(values)
            ax.set_xlim(-.825,n-.175)
            ax.axhline(0,color="#dfdfdf",lw=1.7,zorder=0)
            ax.bar(np.arange(n),values,width=.6,color=cmap(norm(percent)),
                   edgecolor="black",linewidth=.7)
            ax.spines[["top","right"]].set_visible(False)
            for side in ("bottom","left"):
                ax.spines[side].set_linewidth(.67)
            ax.set_xticks(np.arange(n),categories,rotation=rot)
            ticks_text=[f"{t:.1f}" if i==3 and j==0 and t else str(t) for t in ticks]
            ax.set_yticks(ticks,ticks_text)
            ax.tick_params(length=7.7,width=.65,pad=6,labelsize=10)
            label(x+width/2,ty,title)
            if j==0:
                label(11,y+157,"皮尔逊残差",rotation=90)
            if stat:
                annotate(*stat)
        top=(41,541,1032,1517)[i]
        cax=fig.add_axes([1709.4/W,1-(top+311)/H,15.6/W,311/H])
        cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax)
        cb.set_ticks(np.arange(0,51,10),labels=["0","10","20","30","40","50+"])
        cb.ax.tick_params(length=7.6,pad=6,width=.65,labelsize=10)
        cb.outline.set_linewidth(.65)
        label(1816,top+155.5,"组别占比（%）",rotation=90)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
    plt.close(fig)

if __name__=="__main__":
    draw()

