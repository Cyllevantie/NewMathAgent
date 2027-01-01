# -*- coding: utf-8 -*-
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.28, .64, .96])
    return ["#88ce5e", "#9750ac", "#ffd400"]


# 参考图坐标中的估读值。每组依次记录上须、上四分位、中位、下四分位、下须、均值及散点高度。
# q 为图中标注，非根据估读点重新计算的统计量。
PANELS = [
    ((135.5, 129, 238.5, 272), (164, 211), [(146,"10.0"),(189,"7.5"),(232,"5.0")],
     70, r"=3.278\times10^{-70}",
     (129,158,178,196,236,182,[129,135,136,141,146,147,148,151,153,158,159,160,164,166,167,171,172,173,176,177,178,179,180,183,186,188,190,191,192,195,196,202,205,206,214,218,228,235,236,237,258,261]),
     (154,177.5,204,230,266,204,[154,154,159,160,164,165,169,170,177,186,187,188,192,193,195,197,204,206,210,211,216,218,222,223,224,231,234,235,237,239,244,246,251,260,266])),
    ((351.3,115.5,454.5,272), (379,426.5), [(147,"10"),(206,"5"),(265,"0")],
     70,r"<2.2\times10^{-16}",
     (121,140,148,178,232,165,[121,125,126,131,132,133,135,136,139,140,141,141,142,143,145,146,147,148,148,149,150,151,152,154,164,169,173,176,178,180,182,201,207,209,219,222,226,236,248,249,255]),
     (129,155,204,218,266,194,[129,133,139,139,144,146,147,152,154,155,170,171,172,173,178,182,193,200,201,202,204,205,206,211,212,213,217,222,228,239,242,244,246,250,256,266])),
    ((580,113.5,686,272), (609,657.4), [(145,"7.5"),(185,"5.0"),(224,"2.5"),(265,"0")],
     70,r"=1.592\times10^{-27}",
     (121,160,184,208,265,185,[121,130,133,136,141,142,143,144,146,151,156,157,160,161,163,166,169,170,174,176,179,184,186,190,191,195,197,201,207,207,208,213,217,222,230,243,245,253,257,265]),
     (152,188,207,226,236,206,[152,153,171,171,185,186,187,188,189,195,196,197,201,204,205,207,208,211,212,218,219,220,221,226,230,231,232,234,235,236,236])),
    ((127.2,397.5,240.3,564.3), (157.7,209.2), [(413.5,"10"),(463,"9"),(513,"8"),(563,"7")],
     354,r"=1.559\times10^{-7}",
     (430,469,483,500,534,485,[430,430,432,447,459,461,461,468,469,470,471,473,474,476,477,479,480,482,483,484,485,486,490,491,492,495,499,500,502,510,513,515,516,520,522,523,533,534]),
     (443,482.5,497,516.5,557,498,[405,443,447,461,462,467,472,477,482,483,484,485,486,489,493,495,495,497,498,502,508,510,516,517,518,533,536,539,541,542,550,555,557])),
    ((345,397.5,461.2,564.3), (376.7,430), [(411,"8"),(454,"7"),(498,"6"),(541.5,"5")],
     352,r"=1.375\times10^{-50}",
     (405,470.5,489,518,546,493,[405,447,450,456,460,461,462,468,470,471,473,475,480,481,482,483,484,486,488,490,491,494,496,499,501,506,511,512,513,518,522,524,525,528,530,538,542,543,546]),
     (465,489,510,531,556,510,[465,466,470,471,480,482,484,485,489,490,493,495,496,502,503,504,506,509,510,514,517,518,519,522,527,529,531,532,535,539,548,553,555,556])),
    ((571,397.5,683.8,564.3), (601.4,652.9), [(413,"10"),(461.5,"9"),(510,"8"),(557.5,"7")],
     347,r"=6.614\times10^{-253}",
     (426,459.5,476,493.5,536,475,[409,426,428,429,433,438,442,444,446,452,457,459,463,464,466,468,469,470,471,475,476,479,481,483,484,487,489,490,492,493,495,496,501,507,527,530,531,536,544]),
     (444,476.5,489,509,557,492,[405,444,453,455,461,464,469,470,471,476,480,481,482,483,484,486,490,493,494,495,497,500,505,506,509,516,518,521,528,535,546,555,557]))
]


def draw():
    w, h = 758, 645
    scale = .72
    fig = plt.figure(figsize=(w/100, h/100), dpi=100)
    fig.add_artist(plt.Rectangle((0, 0), 1, 1, transform=fig.transFigure, facecolor="none", edgecolor="none"))
    pal = colors()
    rng = np.random.default_rng(8668)
    def label(x, y, s, size=20, **kw):
        fig.text(x/w, 1-y/h, s, ha="center", va="center", fontsize=size*scale, **kw)

    for i, (bounds, centers, ticks, title_y, q, a, b) in enumerate(PANELS):
        left, top, right, base = bounds
        ax = fig.add_axes([left/w, 1-base/h, (right-left)/w, (base-top)/h])
        ax.set(xlim=(left,right), ylim=(base,top))
        ax.spines[["top","right"]].set_visible(False)
        for edge in ("left","bottom"):
            ax.spines[edge].set_linewidth(.9)
        ax.set_xticks(centers, ["甲组","乙组"])
        ax.set_yticks([v for v,_ in ticks], [s for _,s in ticks], fontname="Arial")
        ax.tick_params(axis="both", length=7.2, width=.9, labelsize=15, pad=5.5)
        ax.tick_params(axis="x", labelsize=13.7)
        mid = np.mean(centers)
        label(mid, title_y, "指标"+"一二三四五六"[i], 19)
        label(mid, title_y+29, "$q"+q+"$", 19.5, math_fontfamily="dejavusans", color="#231f20")
        width = (centers[1]-centers[0])*.75
        for j, (x, group) in enumerate(zip(centers, (a,b))):
            hi, upper, med, lower, lo, mean, points = group
            # 以参考画面向下为正，故上侧数值小于下侧。
            ax.bxp([dict(whislo=hi, q1=upper, med=med, q3=lower, whishi=lo)],
                   positions=[x], widths=width, showfliers=False, showcaps=False,
                   manage_ticks=False, boxprops=dict(color="#353535",lw=2.5),
                   whiskerprops=dict(color="#353535",lw=2.5),
                   medianprops=dict(color="#353535",lw=4.6))
            dx = rng.uniform(-width*.46,width*.46,len(points))
            heights = np.array(points)
            dx *= np.clip(1-np.maximum((upper-heights)/(upper-hi), (heights-lower)/(lo-lower)), .15, 1)
            ax.scatter(x+dx, points, s=12.8, c=[pal[j]], alpha=.68, linewidths=0, zorder=3)
            ax.scatter(x, mean, marker="D", s=12, facecolors="none", edgecolors=[pal[2]], linewidths=1.8, zorder=4)
    for x,y,t in [(49,52,"k"),(43,344,"l")]:
        label(x,y,t,33,fontname="DejaVu Sans",weight="bold")
    for x,y in [(54,200),(59,481)]:
        label(x,y,"归一化信号强度",20,rotation=90)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

