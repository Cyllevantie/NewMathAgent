# -*- coding: utf-8 -*-
"""两组信号的变化与显著性。点位按参考图估读，密集区按分层范围模拟。"""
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
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1, .9, .45])
    return ["#3B62A9", "#DE1D34", "#C6C9C9"]


# 各点按原图标尺读数，统一转换到横轴对数变化倍数与纵轴负对数显著性。
def xy(u, v):
    return (np.asarray(u) - 321.6) / 36.4, (430 - np.asarray(v)) / 64


def background():
    rng = np.random.default_rng(9064)
    points = [(298,360),(322,368),(322,385),(302,376),(295,377),(285,373),
              (298,391),(347,354),(355,353),(346,372),(233,396),(223,379),
              (267,425),(410,414),(384,412),(372,410),(367,411),(360,413),
              (401,390),(405,389),(411,370),(403,370),(393,373),(306,399)]
    # 两翼在低显著性区域逐渐汇合，保留离散水平带。
    for v, left, right in [
        (350,(196,252,20),(369,439,30)),(357,(244,275,7),(360,391,10)),
        (365,(248,274,8),(350,380,9)),(371,(229,277,9),(362,393,13)),
        (378,(250,291,10),(350,382,12)),(385,(227,289,17),(347,387,17)),
        (392,(252,300,20),(345,387,23)),(398,(261,294,18),(338,362,17)),
        (404,(264,309,21),(327,355,18)),(410,(277,310,24),(328,352,18)),
        (416,(275,322,22),(320,359,24)),(423,(283,323,26),(319,357,20)),
        (428,(286,319,22),(319,342,17))]:
        for low, high, count in (left,right):
            for u in np.linspace(low,high,count):
                points.append((u+rng.normal(0,1.6), min(430,v+rng.normal(0,1.8))))
    return points


blue = [(213,269),(233,293),(200,301),(206,301),(255,311),(225,317),
        (288,317),(197,334),(202,334),(211,335),(214,334),(217,335),
        (232,334),(235,339),(239,338),(261,334),(259,344),(263,346),
        (274,345),(278,345),(286,342)]
red = [(452,172),(480,181),(458,226),(474,226),(448,243),(477,249),
       (453,262),(433,264),(451,270),(470,270),(395,280),(411,280),
       (417,283),(364,281),(460,285),(466,284),(455,291),(459,291),
       (464,291),(468,291),(437,286),(362,289),(398,290),(424,290),
       (379,292),(427,289),(407,294),(410,296),(421,295),(370,304),
       (374,307),(396,305),(438,307),(443,306),(447,310),(450,312),
       (454,312),(412,312),(416,313),(420,309),(424,312),(427,311),
       (432,312),(407,318),(401,320),(382,315),(380,318),(357,320),
       (383,329),(392,329),(395,333),(401,330),(411,333),(416,332),
       (426,331),(428,333),(431,328),(433,332),(436,336),(438,332),
       (442,333),(446,333),(464,333),(375,338),(360,341),(365,342),
       (386,342),(389,344),(393,344),(397,341),(392,336)]


def draw():
    dark = "#231F20"
    fig = plt.figure(figsize=(622/120,565/120), facecolor="white")
    ax = fig.add_axes([119.3/622,120.4/565,435.4/622,316.8/565])
    ax.set_xlim(xy(119.3,0)[0],xy(554.7,0)[0])
    ax.set_ylim(xy(0,444.6)[1],xy(0,127.8)[1])
    ax.spines[["right","top"]].set_visible(False)
    for spine in ax.spines.values():
        spine.set_color(dark)
        spine.set_linewidth(.75)
    ax.set_xticks([-3,0,3,6],["−3","0","3","6"])
    ax.set_yticks(range(5))
    ax.tick_params(length=4.2,width=.75,pad=4,colors=dark,labelsize=14.1)
    for pts, color in zip([blue,red,background()],_resolve_colors()):
        ax.scatter(*xy(*np.asarray(pts).T),s=12.4,c=[color],linewidths=0)
    for x in [-.5,.5]:
        ax.plot([x,x],[-.22,4.61],lw=.75,color=dark,ls=(0,(5,5)))
    ax.axhline(-np.log10(.05),lw=.75,color=dark,ls=(0,(5,5)))

    def label(u,v,text,size=14,**kw):
        fig.text(u/622,1-v/565,text,ha="center",va="center",fontsize=size,
                 color=dark,**kw)

    label(46,52,"j",21,weight="bold",family="DejaVu Sans")
    label(337,57,"特征信号存在组与特征信号缺失组的指标比较",14.6)
    label(337,85,"两组样本均与同一目标系统中的单元相连",14.6)
    label(215,120,"下调指标",14.5)
    label(444,120,"上调指标",14.5)
    label(337,508,r"$\log_{2}$（变化倍数）",15)
    label(53,287,r"$-\log_{10}$（显著性）",15,rotation=90)

    # 编号、标签中心、引线起点、目标点。
    notes = [
        (1,242,255,226,264,213,269),(2,172,283,209,291,214,334),
        (3,155,319,190,328,201,334),(4,268,325,244,328,232,334),
        (5,181,368,189,357,201,334),(6,197,401,218,390,217,335),
        (7,235,421,244,409,260,344),(8,503,168,484,177,480,181),
        (9,458,208,459,219,458,226),(10,416,228,442,235,448,243),
        (11,511,232,481,232,474,226),(12,408,247,405,257,409,296),
        (13,511,261,479,261,470,270),(14,360,270,360,279,364,281),
        (15,438,276,433,282,421,295),(16,523,282,484,285,466,291),
        (17,492,302,454,304,447,311),(18,336,329,371,328,389,344),
        (19,508,321,467,322,412,331),(20,504,339,463,340,394,341),
        (21,447,369,420,362,390,342),(22,445,392,412,387,375,338)]
    for i,u,v,a,b,c,d in notes:
        ax.plot(*xy([a,c],[b,d]),lw=.68,color=dark)
        label(u,v,f"指标{i:02d}",10.2)
    fig.add_artist(plt.Rectangle((12/622,12/565),598/622,541/565,transform=fig.transFigure,edgecolor="none",facecolor="none"))
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)

