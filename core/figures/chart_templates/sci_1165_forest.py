# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as MarkerPath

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
    colors = ["#FA764D", "#4479BB", "#50B96A", "#9271B4"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(4)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .85, 4))
    return colors


# 原图水平标尺上的区间左端、估计值、区间右端和星号数，按行自上而下。
series = [
    [(351,384,417,0),(373,405,437,0),(377,434,490,0),(402,435,467,1),
     (399,424,449,1),(407,462,517,1),(399,445,490,1),(410,436,463,1),
     (417,440,464,2),(410,439,467,1),(319,345,371,2),(298,327,356,2),(282,312,342,2)],
    [(371,406,441,0),(374,406,439,0),(373,428,482,0),(400,435,470,1),
     (403,427,452,1),(418,475,532,1),(421,466,512,2),(413,439,464,2),
     (420,443,466,2),(446,476,507,2),(311,336,361,2),(276,305,334,2),(256,288,319,2)],
    [(855,911,967,0),(822,866,909,0),(855,938,1020,0),(894,951,1007,1),
     (883,924,964,1),(854,938,1021,0),(874,934,995,1),(865,900,934,0),
     (894,932,970,2),(858,893,928,0),(868,893,918,0),(819,845,872,0),None],
    [(853,902,950,0),(827,865,904,0),(835,905,974,0),(875,920,965,1),
     (862,892,922,0),(871,948,1026,1),(887,941,995,1),(877,910,943,1),
     (871,897,924,1),(883,919,954,1),(756,793,830,2),None,(787,813,840,2)]
]
labels = ["多通道\n信号波动\n状态", "突发扰动", "周期性\n重复偏移\n状态", "低负荷\n运行状态", "双向波动\n状态",
          "外部冲击后\n持续偏移\n状态", "短时脉冲\n扰动状态", "持续性\n低输出\n状态", "信号分离状态", "响应延迟",
          "综合产出\n水平中的\n非核心\n指标分量", "核心指标\n表现", "综合产出\n水平"]
W, H = 1056, 2048
unit = .3
ink = "#231F20"
tri = MarkerPath([(-.5,-.43),(0,.435),(.5,-.43),(-.5,-.43)],
                 [1,2,2,79])
colors = _resolve_colors()
fig = plt.figure(figsize=(W/240,H/240), dpi=240)
page = fig.add_axes([0,0,1,1])
page.set(xlim=(0,W), ylim=(H,0))
page.set_axis_off()


def label(x,y,s,size=25,align="left",**kwargs):
    page.text(x,y,s,fontsize=size*unit,ha=align,va="center",color=ink,linespacing=1.13,**kwargs)


def draw_point(ax, x,y,k,legend=False):
    triangle = k >= 2
    width = (15.5 if legend else 19.7) if triangle else (15.3 if legend else 18.7)
    ax.plot(x,y-(2.6 if triangle else 0), marker=tri if triangle else "o", ls="none",
            ms=width*unit,mec=colors[k],mfc="none" if triangle else colors[k],
            mew=3.8*unit if triangle else 0)


for col, center in enumerate([398.3,869.4]):
    label(center-187,12,"ab"[col],32,weight="black",family="DejaVu Sans")
    for bottom in (False,True):
        top, end = (1334.7,1755.9) if bottom else (38.4,1302)
        ax = fig.add_axes([(center-185.5)/W,1-end/H,371/W,(end-top)/H])
        rows = np.linspace(1413.7,1677,3) if bottom else np.linspace(112.6,1227.35,10)
        ax.set(xlim=(-1.1,1.1),ylim=(end,top), yticks=rows, yticklabels=[],xticks=[])
        ax.tick_params(length=3.15,width=.67,color=ink)
        for spine in ax.spines.values():
            spine.set(color=ink,linewidth=.67)
        ax.axvline(0,color="#9A9E9F",linewidth=.76,linestyle=(0,(5.4,2.55)),zorder=0)
        if bottom:
            ax.set_xticks(np.arange(-1,1.1,.5),["−1.0","−0.5","0","0.5","1.0"])
            ax.tick_params(axis="x",labelsize=6.8,pad=2.6,labelcolor=ink)
            label(center,1836,"指标相关系数",26,"center")
            ax.text(1,1362,"特征",ha="right",va="center",fontsize=7.9,color=ink)
        else:
            ax.text(-.99,65,"运行状态",ha="left",va="center",fontsize=7.9,color=ink)
        gap = (30.5 if col else 23) if bottom else (28.9 if col else 21.65)
        for j,y in enumerate(rows,start=10 if bottom else 0):
            if not col:
                label(181,y,labels[j],25,"right")
            for k,offset in ([(2,-gap),(3,0),(1,gap)] if col else [(0,-gap),(1,gap)]):
                row = series[k][j]
                if row is None:
                    continue
                left,mid,right,stars = row
                x0,x,x1 = (np.array([left,mid,right])-(869.4 if k>=2 else 398.3))/168.65
                yy = y+offset
                ax.hlines(yy,x0,x1,color=colors[k],lw=1.55)
                draw_point(ax,x,yy,k)
                if stars:
                    star_y = yy - (15 if k >= 2 else 10 if col else 12.5)
                    ax.text(x,star_y,"*"*stars,ha="center",va="center",color=colors[k],
                            fontsize=7.8,family="DejaVu Sans")

for k,y,description,n,m in [(0,1923,"独立数据集的单组分析",6397,9270),(1,2006,"多组数据的汇总分析",10015,22937)]:
    page.hlines(y,132,173,color=colors[k],lw=1.55)
    draw_point(page,152.5,y,k,True)
    label(187,y-14,description,22)
    label(187,y+14,f"目标组 {n:,}，对照组 {m:,}",21)
for k,y,s in [(2,1916,"综合产出水平"),(3,1977,"核心指标表现")]:
    draw_point(page,612.5,y,k,True)
    label(636,y-19,"多组数据的汇总分析",21.5)
    label(636,y+8,"控制"+s+"后的估计结果",21.5)
draw_point(page,613,2034,1,True)
label(630,2034,"多组数据的汇总分析",21.5)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

