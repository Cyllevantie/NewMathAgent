# -*- coding: utf-8 -*-
"""分组浓度图。点位、柱高和误差条均由参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D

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


def fill_color():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        return list(get_palette("auto"))[0]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(.63)
    return "#B5E5B7"


# 横向位置、样本、柱高、误差半宽、三个观测量及各点的横向错位
samples = [
    (367, "基准系列样本01", .4, 0, [.4,.4,.4], [-13,14,1]),
    (429, "基准系列样本02", 1.7, 1.4, [3.8,.4,1.6], [-13,-13,14]),
    (490, "样本11", 1, 0, [1.1,1.1,1], [14,0,-13]),
    (552, "参照组", 0, 0, [0,0,0], [14,-13,0]),
    (682, "样本组152", 0, 0, [0,0,0], [0,14,-13]),
    (744, "组别054", 33.5, 6.4, [46,30.4,24.7], [0,0,0]),
    (805, "组别603", 19, 6.8, [32.2,14.1,11.4], [0,14,-13]),
    (867, "组211", 8.2, 2, [11.9,7.3,6.3], [0,14,-13]),
    (928, "组213", 5.3, .5, [5.1,5.5,5.6], [-13,14,0]),
    (990, "组252", 9.1, .9, [9,10.1,8], [14,0,-13]),
    (1120, "组260", .1, 0, [.1,.1,.1], [0,14,-13]),
    (1182, "样本组05", 33.6, 3.9, [40.1,34.6,26.6], [0,0,0]),
    (1243, "样本组063", 19.4, 2.9, [24.8,18,16.1], [0,14,-13]),
    (1305, "样本组071", 40.9, 3.8, [47.6,41.2,34.3], [0,0,0]),
    (1366, "组别516", 9.1, 1.5, [11.8,10.3,5.8], [-13,14,0]),
    (1427, "组157", 9.6, 1.7, [13,8.8,7.5], [0,14,-13]),
    (1489, "组308", 1.1, .4, [1.2,1.2,.9], [0,14,-13]),
]


def draw():
    w, h = 1621, 1215
    fig = plt.figure(figsize=(w/180, h/180))
    ax = fig.add_axes([0,0,1,1], xlim=(0,w), ylim=(h,0))
    ax.axis("off")
    def label(x,y,string,size,**kw):
        ax.text(x,y,string,fontsize=size*.4,ha="center",va="center",**kw)
    def rule(x1,y1,x2,y2):
        ax.plot([x1,x2],[y1,y2],lw=1.35,color="black",solid_capstyle="projecting")
    def level(v):
        return 780 - v * 563 / 60

    label(87,94,"H",61,weight="bold",fontfamily="Arial")
    label(74,1121,"I",61,weight="bold",fontfamily="Arial")
    label(935,90,"系统内指标浓度",54)
    label(937,1117,"指标释放水平",54)
    label(166,499,"系统内指标浓度（μM）",52,rotation=90)
    label(550,710,"未检出",30,rotation=90)
    for left,right,name in [(342,579,"常规状态组"), (667,1017,"状态改变样本组"), (1097,1519,"状态未改变样本组")]:
        label((left+right)/2,180,name,45)
        rule(left,216,right,216)
    rule(299,217,299,780)
    rule(316,816,1550,816)
    for value in range(0,61,20):
        y = level(value)
        rule(288,y,299,y)
        ax.text(279,y,str(value),fontsize=19.2,ha="right",va="center",fontfamily="Arial")

    color = fill_color()
    for x,name,mean,err,points,offsets in samples:
        rule(x,816,x,827)
        # 斜排刻度使用矢量字形，围绕文字右上角统一旋转。
        glyph = TextPath((0,0), name, size=45,prop=FontProperties())
        box = glyph.get_extents()
        trans = (Affine2D().translate(-box.xmax, -box.ymax).scale(1,.80).rotate_deg(45)
                 .scale(1,-1).translate(x-4,842))
        ax.add_patch(PathPatch(glyph, transform=trans+ax.transData,fc="black",lw=0))
        if mean > 0:
            ax.bar(x,778.5-level(mean),bottom=level(mean),width=50,
                   edgecolor="black",color=color,lw=1.4)
        if err:
            ax.errorbar(x,level(mean),yerr=err*563/60,fmt="none",ecolor="black",
                        elinewidth=1.3,capsize=3,capthick=1.3,zorder=3)
        ax.scatter(x+np.array(offsets),level(np.array(points)),s=10.6**2,
                   facecolor="white",edgecolor="black",linewidth=1.32,zorder=4)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

