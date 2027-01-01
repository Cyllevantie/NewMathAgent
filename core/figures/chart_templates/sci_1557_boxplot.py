# -*- coding: utf-8 -*-
"""四组验证结果，箱线统计量根据参考图估读。"""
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

NAMES = ["路径空间映射", "局部网络", "多阶估计", "分区法", "空间流", "三重融合", "时空网络",
         "时空协同", "增强图网", "联合嵌入", "深层空间", "分布空间", "等变图网", "深层预测",
         "时空成像", "图像映射", "图谱转换"]
BASE = ["#7e79ab", "#dadada", "#f8f6bd", "#f6d4e5", "#bc631e", "#99daa7", "#efe181",
        "#93722f", "#eab375", "#b0d07b", "#f1aca8", "#2c8e73", "#95cdc2", "#676767",
        "#ea9085", "#90b6d0", "#63962d"]

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(BASE))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08,.92,len(BASE)))
    return BASE

# 依次为模型编号、上须、上四分位、中位、下四分位、下须。数值单位为千分之一。
CROSS = [
 (0,640,521,475,426,281), (1,605,505,465,419,290), (2,618,509,461,413,269),
 (3,618,507,456,402,246), (4,588,493,450,407,284), (5,572,488,448,406,286),
 (6,572,478,430,384,243), (7,577,470,426,377,238), (8,545,457,420,374,256),
 (9,590,472,420,365,206), (10,533,447,410,364,243), (11,536,447,406,367,248),
 (12,503,424,387,355,257), (13,480,394,355,315,197), (14,438,362,332,301,211),
 (15,401,338,316,292,223), (16,48,12,0,-13,-48)]
EXTERNAL = [
 (0,640,460,402,325,122), (2,611,435,382,310,121), (8,604,397,334,260,56),
 (15,477,369,334,298,190), (14,588,364,310,210,-17), (6,603,381,295,181,-112),
 (3,609,385,294,210,-46), (1,561,351,288,209,-4), (9,546,353,288,211,0),
 (12,431,326,287,254,146), (4,636,379,286,110,-139), (11,536,319,251,174,-39),
 (10,535,316,249,169,-49), (7,547,362,247,141,-186), (5,550,378,239,156,-151),
 (13,477,306,185,118,-60), (16,178,30,-27,-70,-218)]
ALL_CROSS = [(0,580,302,206,118,-32), (2,562,294,200,112,-28),
             (4,520,268,183,101,-100), (9,554,280,182,96,-26), (8,460,240,162,93,-39)]
ALL_EXTERNAL = [(0,567,298,212,118,-147), (8,523,266,185,96,-160),
                (9,515,260,179,91,-156), (4,505,252,174,85,-161), (2,408,211,147,82,-113)]

W, H = 2244, 2190
def panel(fig, left, top, width, height, title, data, palette):
    ax = fig.add_axes([left/W, 1-(top+height)/H, width/W, height/H])
    ink = "#333333"
    style = dict(color=ink, linewidth=1.32)
    stats = [dict(whishi=hi/1000, q3=q3/1000, med=m/1000, q1=q1/1000, whislo=lo/1000)
             for _,hi,q3,m,q1,lo in data]
    artists = ax.bxp(stats, widths=.8 if len(data)==17 else .47, patch_artist=True,
                     boxprops=dict(edgecolor=ink, linewidth=1.32), whiskerprops=style,
                     medianprops=style, capprops=style, showfliers=False, manage_ticks=False)
    for i, (box, row) in enumerate(zip(artists["boxes"],data)):
        box.set_facecolor("#393939" if data is CROSS and i==16 and palette is BASE else palette[row[0]])
        if i:
            ax.text(i+1, row[1]/1000+.04, "***", fontsize=8.25, fontweight="bold",
                    ha="center", va="center", fontfamily="DejaVu Sans")
    ax.set_xlim(.5,len(data)+.5)
    ax.set_ylim(-.385,.746)
    ax.set_yticks([-.2,0,.2,.4,.6], ["−0.2","0.0","0.2","0.4","0.6"])
    ax.set_xticks(np.arange(1,len(data)+1), [NAMES[r[0]] for r in data],
                  rotation=45, ha="right", fontsize=9.6)
    ax.tick_params(length=4.8, width=1.1)
    ax.tick_params(axis="y", labelsize=8.5, pad=4.6)
    ax.tick_params(axis="x", pad=4.2)
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["bottom","left"]].set_linewidth(1.1)
    ax.set_ylabel("相关系数", fontsize=9.1, labelpad=4.7)
    ax.set_title(title, fontsize=12.3, fontweight="bold", pad=7.5)

def main():
    fig = plt.figure(figsize=(W/240, H/240), dpi=240)
    pal = colors()
    for y, label in [(29,"A"), (1459,"B")]:
        fig.text(26/W,1-y/H,label,ha="center",va="center",fontsize=18.3,
                 fontfamily="DejaVu Sans",fontweight="bold")
    for y, label in [(30,"高变指标"), (1475,"全部指标")]:
        fig.text(.5,1-y/H,label,ha="center",va="center",fontsize=14.7,fontweight="bold")
    panel(fig,160,157,2079,361,"交叉验证",CROSS,pal)
    panel(fig,160,810,2079,361,"外部验证",EXTERNAL,pal)
    panel(fig,160,1594,954,393,"交叉验证",ALL_CROSS,pal)
    panel(fig,1288,1594,952,393,"外部验证",ALL_EXTERNAL,pal)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

