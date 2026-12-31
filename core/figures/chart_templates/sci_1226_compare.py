# -*- coding: utf-8 -*-
"""六地区双刻度对比。数据按图估读，仅用于演示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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

# 地区、类别顺序、标准值、年变化率（下限、点估计、上限）
REGIONS = [
    ("北美洲", "甲乙丙丁戊", [60,15.9,14.55,10.75,10.35],
     [(.21,.39,.58),(2.23,3.09,3.98),(2.16,2.47,2.78),(.73,1.08,1.44),(1.42,1.98,2.55)]),
    ("欧洲", "甲己丁乙庚", [60,15.9,12.65,9.7,8.65],
     [(.85,1.03,1.22),(.29,.71,1.13),(1.17,1.35,1.53),(4.35,4.65,4.97),(2.14,2.46,2.78)]),
    ("大洋洲", "甲庚己丙乙", [60,17.45,15.4,12.85,11.65],
     [(.58,.84,1.1),(-1.76,-1.32,-.87),(.52,1.06,1.61),(2.77,3.08,3.39),(3.19,3.54,3.9)]),
    ("亚洲", "甲乙己辛壬", [33,14.55,13.95,5.15,4.95],
     [(2.91,3.17,3.43),(7.28,11.56,15.96),(-1.96,-1.56,-1.14),(1.03,1.46,1.91),(-1.33,-.94,-.53)]),
    ("拉丁美洲和加勒比地区", "甲己乙丁丙", [45,17.15,9.95,6.3,5.35],
     [(.3,.83,1.39),(-1.37,-.42,.54),(8.04,8.93,9.86),(2.63,3.43,4.25),(1.22,1.69,2.17)]),
    ("非洲", "甲己癸丙辛", [38.65,21.2,4.4,4,4], None),
]

def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.32), cmap(.85)
    return "#79B9DA", "#B71E29"

def main():
    blue, red = colors()
    width, height = 3333, 1968
    fig = plt.figure(figsize=(width/240, height/240), dpi=120)
    paper = fig.add_axes([0,0,1,1])
    paper.set(xlim=(0,width), ylim=(height,0))
    paper.set_axis_off()
    paper.add_patch(Rectangle((3.4,3.4), width-6.8,height-6.8, facecolor="#FAF9F4", edgecolor="black", lw=2))
    paper.axhline(165.7, color="black", lw=1)
    paper.add_patch(Rectangle((270,65.5),61,61, color=blue, lw=0))
    paper.text(359,95,"标准值（按统一基准调整后的指标值）",va="center",fontsize=16.2)
    paper.errorbar(1752,96,xerr=45,fmt="o",color=red,ms=3.4,lw=1.5,capsize=5,capthick=1.5)
    paper.text(1838,95,"年变化率（估计值及其区间，单位为百分比）",va="center",fontsize=16.2)
    y = np.arange(5)
    for i,(name,keys,vals,limits) in enumerate(REGIONS):
        left = (269.5,1365.9,2465.3)[i%3]
        top = 390.7 + 905.3*(i//3)
        ax = fig.add_axes([left/width,1-(top+506.5)/height,794.2/width,506.5/height],facecolor="#FDFCFA")
        ax.set(xlim=(-7.5,60),ylim=(4.57,-.593))
        ax.set_xticks([0,20,40,60])
        ax.set_yticks(y,["复合\n指标丙" if k=="丙" else "指标"+k for k in keys])
        ax.tick_params(axis="y",length=0,pad=5.5,labelsize=10.3)
        ax.tick_params(axis="x",length=3.3,width=2,pad=2.5,labelsize=12)
        ax.spines[["left","right","top"]].set_visible(False)
        ax.spines["bottom"].set_linewidth(2)
        ax.set_axisbelow(True)
        ax.grid(axis="x",color="#8B898D",linewidth=1,linestyle=(0,(4,4)),clip_on=False)
        ax.barh(y,vals,height=.38,color=blue)
        upper = ax.twiny()
        upper.set_xlim(-2,16)
        upper.set_xticks(np.arange(-2,17,2))
        upper.spines[["left","right","bottom"]].set_visible(False)
        upper.spines["top"].set_linewidth(2)
        upper.tick_params(axis="x",length=3.3,width=2,pad=2,labelsize=12)
        for label in [*ax.get_xticklabels(),*upper.get_xticklabels()]:
            label.set_fontfamily("Arial" if sys.platform=="win32" else "DejaVu Sans")
        for dy,txt,size in [(-168,name,16),(-98,"年变化率",12.5),(589,"标准值",12.5)]:
            paper.text(left+397.1,top+dy,txt,ha="center",va="center",fontsize=size,
                       weight="bold" if txt==name else "normal",color="#231F20" if txt==name else "black")
        if limits is None:
            upper.text(15.3,4,"暂无年变化率数据",color=red,fontsize=12,va="center",ha="right")
        else:
            lo,mid,hi = np.array(limits).T
            upper.errorbar(mid,y,xerr=[mid-lo,hi-mid],fmt="o",ms=2.5,mew=0.6,color=red,
                           capsize=3.3,lw=1,capthick=1,clip_on=False)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()
