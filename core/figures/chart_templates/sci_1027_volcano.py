# -*- coding: utf-8 -*-
"""差异散点示意图。坐标均由原图估读，编号仅供区分标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch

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
        p = list(get_palette("auto"))
        return p[1 % len(p)], p[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.72), cmap(.15)
    return "#bebebe", "#00decb"

# 以参考版面为定位单位，转回横坐标为对数变化量、纵坐标为显著性的数据空间。
def xy(x, y):
    return (np.asarray(x)-122.8)/112.55, (395.3-np.asarray(y))/3.668

background = np.array([
    (213,76),(159,166),(244,168),(150,181),(190,179),(199,193),(209,199),
    (221,202),(240,201),(131,209),(167,219),(187,213),(220,217),(138,223),
    (211,227),(172,237),(142,249),(208,248),(171,253),(206,256),(196,264),
    (227,262),(228,266),(165,268),(195,274),(149,275),(131,284),(159,283),
    (168,285),(178,287),(207,285),(220,285),(228,280),(238,281),(242,283),
    (283,286),(157,293),(192,294),(197,295),(206,300),(215,295),(220,296),
    (226,292),(233,299),(241,291),(244,294),(279,297),(300,303),(358,301),
    (370,301),(355,309),(366,311),(333,328),(279,305),(275,308),(283,307),
    (279,312),(276,315),(269,314),(263,314),(258,306),(254,304),(254,314),
    (246,317),(247,308),(225,311),(218,300),(211,307),(188,309),(166,306),
    (149,314),(164,311),(161,316),(170,316),(180,313),(178,320),(186,315),
    (190,314),(194,321),(196,323),(207,321),(214,317),(220,319),(239,326),
    (247,322),(257,326),(266,326),(271,328),(279,325),(286,320),(287,331),
    (271,342),(263,342),(265,334),(257,336),(250,327),(238,331),(243,339),
    (247,340),(234,338),(233,341),(228,350),(228,355),(219,351),(222,347),
    (219,341),(218,335),(220,331),(210,329),(212,334),(209,340),(207,345),
    (211,346),(212,371),(198,334),(194,333),(193,350),(197,357),(192,358),
    (188,353),(188,361),(188,381),(183,364),(180,363),(181,345),(180,336),
    (183,330),(183,322),(178,329),(173,331),(168,337),(174,345),(177,349),
    (174,360),(170,362),(169,369),(164,363),(163,356),(168,355),(159,343),
    (152,346),(152,351),(158,357),(152,367),(145,369),(137,361),(148,327),
    (152,332),(156,321),(159,326),(159,330),(245,366),(245,373)
])
# 高亮点、引线终点和文字中心，空值表示无需标注。
features = [
    (262,110,266,106,279,96),(274,157,277,161,298,164),
    (268,193,265,189,270,180),(274,211,278,207,286,198),
    (300,200,None,None,None,None),(260,218,256,222,269,230),
    (299,240,304,232,320,221),(272,244,269,248,268,256),
    (310,247,301,256,288,272),(325,254,329,250,349,243),
    (322,267,318,271,343,276),(388,258,384,262,401,270),
    (415,284,411,287,411,296)
]

def draw():
    gray, accent = colors()
    scale = .8
    fig = plt.figure(figsize=(518*scale/72,514*scale/72))
    fig.add_artist(plt.Rectangle((0,0),1,1,transform=fig.transFigure,facecolor="none",edgecolor="none"))
    ax = fig.add_axes([106/518,102/514,372/518,372/514])
    ax.set_xlim(xy(106,0)[0],xy(478,0)[0])
    ax.set_ylim(xy(0,412)[1],xy(0,40)[1])
    ax.set_xticks(range(4))
    ax.set_yticks([0,25,50,75])
    ax.tick_params(length=4.5*scale,width=1.2*scale,pad=5*scale,labelsize=20*scale)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontname("Arial")
    ax.spines[["right","top"]].set_visible(False)
    for side in ["bottom","left"]:
        ax.spines[side].set_linewidth(1.25*scale)
    ax.set_xlabel(r"平均 $\log_{2}$[变化倍数]",fontsize=19*scale,labelpad=9*scale)
    ax.set_ylabel(r"$-\log_{10}$(校正 $P$ 值)",fontsize=19*scale,labelpad=7*scale)
    ax.scatter(*xy(*background.T),s=(6.35*scale)**2,c=[gray],linewidths=0)
    for a,b in [((249,412),(249,40)),((106,285.5),(478,285.5))]:
        ax.plot(*xy(*np.array([a,b]).T),color="black",lw=2.25*scale,ls=(0,(3.7,3.7)))
    ax.plot(*xy([257,469,469],[52,52,278]),color="black",lw=2.25*scale,ls=(0,(4,3.7)))
    for a,b in [((267,52),(251,52)),((469,268),(469,284))]:
        ax.add_patch(FancyArrowPatch(xy(*a),xy(*b),arrowstyle="simple,head_length=1,head_width=.85,tail_width=.03",
                                   mutation_scale=14*scale,shrinkA=0,shrinkB=0,color="black",lw=0))
    ax.text(*xy(459,69),"前 25%",ha="right",va="center",fontsize=20*scale)
    n = 0
    for x,y,x1,y1,tx,ty in features:
        ax.scatter(*xy(x,y),s=(6.3*scale)**2,c=[accent],linewidths=0)
        if tx is None:
            continue
        n += 1
        ax.plot(*xy([x,x1],[y,y1]),color="black",lw=2.25*scale,solid_capstyle="butt")
        ax.text(*xy(tx,ty),f"项{n:02d}",va="center",ha="center",fontsize=14.6*scale)
    return fig

if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

