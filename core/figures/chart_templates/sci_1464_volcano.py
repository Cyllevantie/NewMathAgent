# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrow
from matplotlib.lines import Line2D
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

def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return palette[1 % len(palette)], palette[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.32), cmap(.85)
    return "#A3A3A3", "#F3826B"

# 估读的突出指标，相对折线原点的偏移量，每横向 48.6 单位为一倍频程。
highlight = [
    [(0,1),(-3,4),(1,6),(-8,8),(3,9),(2,13),(9,15),(-8,18),(4,19),(-9,28),
     (4,27),(8,30),(5,35),(13,36),(14,42),(10,46),(14,50),(20,53),(10,57),
     (17,61),(33,63),(7,64),(25,66),(9,70),(22,72),(11,74),(19,74),(15,77),
     (25,78),(9,79),(24,98),(32,100),(22,115),(70,125),(20,129),(18,136),
     (12,150),(42,153),(40,203),(38,198)],
    [(-3,2),(4,5),(5,16),(-7,22),(9,26),(7,31),(-24,36),(-16,42),(8,44),
     (24,49),(12,52),(21,53),(27,54),(16,56),(8,60),(13,63),(13,69),(18,73),
     (29,82),(67,82),(12,84),(20,86),(24,90),(19,94),(25,95),(16,99),(26,102),
     (17,104),(29,106),(13,109),(17,111),(40,115),(24,116),(25,125),(19,127),
     (30,127),(56,128),(22,134),(60,134),(13,136),(16,141),(125,157),(46,158),
     (22,166),(84,168),(27,176),(46,184),(20,195),(24,223),(21,238)]
]

def background(index):
    # 模拟两侧分布，按显著性分层，稀疏尾部单独定位。
    rng = np.random.default_rng(9012 + index)
    rows = []
    counts = ([390,570,480,380,310,235,150,112,94,48,41,26,8,6,6,4],
              [510,730,620,530,450,325,232,168,126,95,60,42,32,15,8,6])[index]
    for band, count in enumerate(counts):
        count = round(count * (1.32 if 4 <= band <= 11 else 1.0))
        y = 15 * (band + rng.random(count))
        side = np.where(rng.random(count) < (.53 if band < 10 else .27), -1, 1)
        inner = .052*y + 1.1
        scale = (16+4*index) * np.minimum(1, np.sqrt(y/55))
        a = np.abs(rng.normal((19+3*index)*np.minimum(1,y/37), scale))
        a += (rng.random(count) < .08) * rng.exponential(23+5*index,count)*np.minimum(1,y/65)
        x = side*(inner+a)
        valid = (abs(x)<150) & (x>-103-32*index) & (abs(x)<1.6*y+27)
        rows.extend(zip(x[valid], y[valid]))
    rows += ([(-101,36),(-99,150),(-49,189),(-15,246),(-19,262),(-50,283),
              (37,245),(41,266),(23,278),(116,46),(124,75),(127,108),(117,191),(105,218)],
             [(-148,201),(-129,74),(-126,168),(-117,34),(-124,151),(-22,230),
              (12,247),(25,246),(28,263),(32,265),(31,292),(134,147),(139,177),(105,193)])[index]
    return np.asarray(rows).T

W,H = 883,579
fig = plt.figure(figsize=(W/120,H/120),facecolor="white")
fig.text(.005,.005," ",fontsize=1)
fig.text(.995,.995," ",fontsize=1)
grey,salmon = _resolve_colors()

def label(x,y,s,size=20,**kwargs):
    fig.text(x/W,1-y/H,s,fontsize=.6*size,ha="center",va="center",**kwargs)

label(50,50,"C",26,weight="bold",fontfamily="Arial")
label(483,85,"依赖信号的第二类系统特征",23)
fig.add_artist(Line2D([136/W,822/W],[1-104/H]*2,transform=fig.transFigure,lw=.94,color="#222222"))
label(56,323,"p 值",20,rotation=90)
for i,(cx,top) in enumerate([(279,147),(679,148)]):
    ax = fig.add_axes([(cx-154.5)/W,1-(top+332)/H,309/W,332/H])
    ax.set_xlim(-154.5,154.5)
    ax.set_ylim(313,-19)
    for spine in ax.spines.values():
        spine.set_color("#adadad")
        spine.set_linewidth(.7)
    ax.set_xticks(np.arange(-3,4)*48.6,["-8","-4","-2","1","+2","+4","+8"])
    ax.set_yticks([0,62.6,125.2,187.8,250.4,313],["0"]+[f"10$^{{-{j}}}$" for j in range(1,6)])
    ax.set_yticks([(j-np.log10(k))*62.6 for j in range(1,6) for k in range(2,10)],minor=True)
    ax.tick_params(labelsize=12,color="#acacac",width=.65,length=3.7,pad=2.4)
    ax.tick_params(which="minor",color="#b6b6b6",width=.48,length=2.4)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    for x in (-145.8,-97.2,-48.6,48.6,97.2,145.8):
        ax.axvline(x,color="#bfbfbf",ls=(0,(3,1.4)),lw=.65,zorder=0)
    ax.scatter(*background(i),s=6.4,facecolors=grey,edgecolors=grey,linewidths=.26)
    ax.scatter(*np.asarray(highlight[i]).T,s=22,facecolors=salmon,edgecolors="black",linewidths=.86,zorder=3)
    ax.axhline(0,color="#383436",lw=.94,zorder=4)
    ax.axvline(0,color="#383436",lw=.94,zorder=4)
    label(cx,524,"变化倍数",20)
    label(cx+(99 if i==0 else 90),464+4*i,["p=7.77E-10","p=6.19E-10"][i],21,fontfamily="Arial")
    label(cx-77,133,"工况甲$^{-/-}$",18)
    label(cx+(108 if i else 78),133,["工况甲$^{+/+}$","工况甲$^{-/-}$ + 信号"][i],18)
    for sign in [-1,1]:
        ax.add_patch(FancyArrow(sign*4,-33,sign*28,0,width=2.8,head_width=14,head_length=12,
                                length_includes_head=True,color="black",linewidth=0,clip_on=False))
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.025,facecolor="#FFFFFF")
plt.close(fig)

