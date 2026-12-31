# -*- coding: utf-8 -*-
"""双联梯度响应图。各柱、误差及三次观测均按原图估读，数据以千为单位。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Rectangle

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

W, H = 2150, 839
PT = 72 / 240
INK = "#231F20"

def resolve_colors():
    grey, teal = "#B1B1B1", "#669F9F"
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        grey, teal = pal[1 % len(pal)], pal[0]
    if os.environ.get("NMA_FIG_CMAP"):
        teal = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.38)
    return grey, teal

# 每行依次为柱高、上误差端点、三次观测及对应横向偏移（以柱距为单位）。
GROUPS = [
    ("G", "甲", 5.16, [
        (142,158,[166,148,115],[0,0,0]),
        (155,161,[164,150,154],[-.12,-.12,.12]),
        (162,172,[180,160,148],[0,0,0]),
        (142.5,157,[170,137,124],[0,0,0]),
        (138.5,147,[147,149,123],[.12,-.12,0]),
        (128,137,[144,131,112],[0,0,0]),
        (137,150,[160,136,118],[0,0,0]),
        (88.5,93,[93,96.5,78.5],[.12,-.12,0]),
        (76,85,[93,70,67],[0,.12,-.12]),
        (62,65,[64,60,60],[0,.12,-.12]),
        (46,51,[56.5,46.5,38.5],[-.12,.12,-.12]),
        (45.5,50,[49.5,52,38.5],[.12,-.12,-.12]),
    ]),
    ("H", "乙", 10.49, [
        (123.5,126,[122,129,130],[-.12,.12,0]),
        (123,133,[140,124,108],[0,0,0]),
        (126,135,[142,128,110],[0,0,0]),
        (117,128.5,[137,115,102],[0,0,0]),
        (120,130,[137,119,107],[0,0,0]),
        (117.5,129.5,[137,120,98],[0,0,0]),
        (88,92.5,[95,92,81],[-.12,.12,-.12]),
        (83.5,90,[96,83,75],[0,.12,-.12]),
        (68.5,74.5,[82,61.5,65.5],[0,-.12,.12]),
        (53,58.5,[66.5,50.5,44.5],[0,.12,-.12]),
        (37.5,42,[45.5,40.5,29.5],[-.12,.12,-.12]),
        (24.5,29,[32.5,26.5,17.5],[-.12,.12,-.12]),
    ]),
]

def draw_panel(fig, index, group, colors):
    letter, name, threshold, rows = group
    grey, teal = colors
    left = 351 + 1105 * index
    bottom = 665
    ax = fig.add_axes([left/W, (H-bottom)/H, 617/W, 448/H])
    ax.set_xlim(-.79, 11.87)
    ax.set_ylim(0, 202.5)
    ax.axis("off")
    x = np.arange(len(rows))
    values = np.array([r[0] for r in rows])
    upper = np.array([r[1] for r in rows])
    line = dict(color=INK, linewidth=5*PT, clip_on=False)
    ax.bar(x, values, width=.71, color="white", edgecolor=INK, linewidth=5*PT)
    ax.vlines(x, values, upper, **line)
    ax.hlines(upper, x-.205, x+.205, **line)
    ax.plot([-.79,-.79,11.87],[202.5,0,0],solid_capstyle="butt",**line)
    ticks = np.arange(0,201,50)
    ax.hlines(ticks,-1.17,-.79,**line)
    for k, (_, _, obs, offset) in enumerate(rows):
        ax.scatter(k+np.array(offset),obs,s=(27*PT)**2,facecolors=teal if k else grey,
                   edgecolors=INK,linewidths=5*PT,zorder=4)

    def label(dx,y,txt,size,shade=INK,**kwargs):
        fig.text((left+dx)/W,1-y/H,txt,ha="center",va="center",weight="bold",
                 color=shade,fontsize=size*PT,**kwargs)

    for tick in ticks:
        label(-36 if tick == 0 else -74 if tick < 100 else -85,
              bottom-tick*448/202.5-3,str(tick*1000),39,fontfamily="Arial")
    label(-252,100,letter,61,fontfamily="DejaVu Sans")
    label(319,124,f"系统{name}在梯度条件下的增长",49)
    label(319,185,f"半抑制浓度 {threshold:.2f} 微摩尔/升",40)
    label(-186,446,"样本数量浓度（个/毫升）",49,rotation=90)
    label(28,707,"对照",36,grey,rotation=30)
    wedge = np.array([[67,715],[593,674.5],[593,715]])
    fig.add_artist(Polygon(np.column_stack(((left+wedge[:,0])/W,1-wedge[:,1]/H)),
                           transform=fig.transFigure,facecolor=teal,edgecolor="none"))
    label(336,740,"处理强度逐级递增",39,teal)

def main():
    fig = plt.figure(figsize=(W/240,H/240),dpi=240,facecolor="white")
    fig.add_artist(Rectangle((24/W,24/H),1-48/W,1-48/H,transform=fig.transFigure,facecolor="none",edgecolor="none"))
    colors = resolve_colors()
    for i, group in enumerate(GROUPS):
        draw_panel(fig,i,group,colors)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

