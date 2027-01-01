# -*- coding: utf-8 -*-
"""双组输运曲线及测量电路。曲线节点由参考图估读，非原始实验数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[1 % len(pal)], pal[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.25), cmap(.8)
    return "#231f20", "#ff1b22"


ink, red = resolve_colors()
fig = plt.figure(figsize=(831/120, 664/120))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0,831), ylim=(664,0))
ax.axis("off")


def line(x, y, color=ink, width=2.25, **kw):
    ax.plot(x, y, color=color, lw=width*.6, solid_capstyle="butt", **kw)


def label(x, y, txt, size=28, angle=0, **kw):
    ax.text(x, y, txt, fontsize=size*.6, rotation=angle, color=ink,
            va="center", ha="center", **kw)


def trace(x, y, color, jitter=0):
    xx = np.linspace(x[0], x[-1], 500)
    yy = PchipInterpolator(x, y)(xx)
    rng = np.random.default_rng(8641)
    yy += rng.normal(size=len(xx))*jitter*np.exp(-((xx-np.mean(xx))/67)**2)
    line(xx, yy, color, 3.35)


def circuit(x):
    # 两条导线、电源、安培表及四个接点
    line([x,x,x+37],[452,426.4,426.4])
    line([x+40.5,x+81,x+81],[426.4,426.4,452])
    line([x+37]*2,[417.4,435])
    line([x+40.5]*2,[422,431])
    line([x,x,x+81,x+81],[485,510.5,510.5,485])
    for y, direction in [(452,1),(485,-1)]:
        line([x,x+81],[y,y],"#939598",3.4)
        for offset in [0,81]:
            ax.add_patch(Circle((x+offset,y),2.7,color=ink,lw=0,zorder=4))
        tip = x+41.5+16*direction
        line([tip-28*direction,tip-7*direction],[y,y],red,2.35)
        ax.add_patch(Polygon([(tip,y),(tip-direction*16,y-6.3),
                              (tip-direction*12,y),(tip-direction*16,y+6.3)],
                             color=red,lw=0,zorder=4))
    ax.add_patch(Circle((x+40,510.4),11.5,ec=ink,fc="white",lw=1.45,zorder=3))
    label(x+40,510,"A",20,zorder=5)
    for i in range(4):
        label(x+(-11 if i%2==0 else 93),452+33*(i//2),str(i+1),20)


label(48,46,"c",28,weight="black")
for right, x in enumerate((144,535.4)):
    end = x+254
    for top, bottom in [(66,338.6),(350.7,542.8)]:
        line([x,x,end],[top,bottom,bottom])
    vals = [0,10,20,30] if right else [0,4,8,12,16]
    for v in vals:
        y = 338.6 - v*(7.76 if right else 16.97)
        if v:
            line([x,x+(4 if y<69 else 8.6)],[y,y])
        label(x-(26 if v>=10 else 22),y if v else 331,str(v),28)
    for v in [0,.5,1]:
        y = 542.8-v*173.4
        if v:
            line([x,x+10],[y,y])
        label(x-34 if v else x-(26 if v>=10 else 22),y if v else 534,"0" if not v else f"{v:.1f}")
    line([x,end],[369.35]*2,width=2.2,ls=(0,(3,3.8)),zorder=3)
    line([x+126.7]*2,[534,543])
    for loc,s in zip([x+5,x+126.7,x+245 if not right else x+249],
                     ["0","2","4"] if right else ["0","0.5","1.0"]):
        label(loc,566,s)
    label(x-86,447,r"$I_{拖曳}/I_{驱动}$",30,90,math_fontfamily="custom")
    label(x+119,95,"总填充比 = −1",24)
    label(x+77 if right else x+115,151,"驱动电流",24)
    label(x+208 if right else x+218,239 if right else 213,"拖曳电流",22)
    circuit(571 if right else 174)

label(63,203,"电流 (nA)",27,90)
label(444,203,"微分电导 (μS)",26,90)
label(310,283,"温度 = 20 mK",26)
label(302,314,"磁场 = 0.6 T",26)
label(624,283,"磁场 = 0.6 T",26)
label(271,603,"直流电压 (mV)",26)
label(662,601,"温度 (K)",26)

trace([145,177,210,247,263,281,300,328,364,398],
      [337.5,307,278,248,234,216,194,159,115,72.5],ink)
trace([145,177,210,247,270,298,336,375,398],
      [337.5,307,278,248,231,211,184,156,139],red)
trace([536,545,563,580,595,610,625,643,666,690,716,742,765,789],
      [230,230,232,233,230,222,211,196,173,148,126,108,97,89.6],ink,.6)
trace([536,545,564,582,595,627,653,676,722,760,789],
      [230,230,232,233.4,232,224,219.7,218,217.7,216.8,215],red,.1)
trace([145,202,220,231,241,249,256,265,272,282,292,302,327,346,367,385,398],
      [369.4,369.4,369.6,371,376,385,396,411,421,434,441,443.3,442,441.4,440,438.4,436.4],red,.18)
trace([536,568,583,594,607,624,642,662,685,707,729,751,771,789],
      [369.4,369.4,370,372,378,388,400,415,431,442,449,453.5,455.7,457],red,.28)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

