# -*- coding: utf-8 -*-
"""四组信号分布。轮廓和箱线均依据参考图估读，不代表原始样本。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Rectangle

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


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 4))
    return ["#ffffd4", "#fed976", "#e31a1c", "#be8094"]


# 以版面纵坐标记录密度半宽，箱线以顶边、中线、底边表示。
groups = [
    ("常规组", 203.4, (568.5,613,684),
     [(401,0),(461,1.8),(489,6),(508,11),(539,22.8),(565,29),(595,31.6),
      (609,30.5),(646,21),(688,7),(718,1),(726,3),(733,14),(744,51),(748.5,54.5)]),
    ("轻偏移", 324.2, (528.6,580,654),
     [(385,0),(420,3),(451,12),(503,37),(539,51),(560,54.5),(576,52),(623,35),
      (676,13.5),(707,5.5),(717,9),(726,21),(744,51),(748.5,52.7)]),
    ("高偏移", 444.9, (547.3,613.5,710),
     [(404,0.7),(440,5),(501,23.5),(566,33.6),(598,31.5),(648,24),(684,18),
      (711,13),(721,19),(743,52),(748.5,54.5)]),
    ("高负荷", 565.7, (579.3,644,748.5),
     [(415,0),(472,2),(506,5),(574,17.6),(625,15.7),(661,12),(717,4),
      (726,8),(733,23),(744,51),(748.5,54.5)])
]


def draw():
    # 画布以参考版面单位布置，输出分辨率加倍。
    fig = plt.figure(figsize=(685/120,974/120))
    ax = fig.add_axes([0,0,1,1], xlim=(0,685), ylim=(974,0))
    ax.set_axis_off()
    ink = "#333333"

    def line(xs, ys, width=7.7, color="black", cap="butt"):
        ax.plot(xs, ys, lw=width*.6, color=color, solid_capstyle=cap,
                solid_joinstyle="round", zorder=3)

    def label(x, y, s, size, **kwargs):
        ax.text(x,y,s,ha="center",va="center",fontsize=size*.6,**kwargs)

    label(74,64,"C",64,weight="bold",fontfamily="DejaVu Sans")
    label(385,139,"系统指标：个体观测",55)
    label(385,202,"运行状态下的信号",57)
    label(385,250,"汇总数据（12 个对象，",36)
    label(385,285,"58,717 个观测单元）",35)
    label(61,566,"系统指标的信号强度",50,rotation=90)
    line([131,131,642.3],[362.8,766.4,766.4])
    for i in range(5):
        y = 748.5 - 84*i
        line([123.5,131],[y,y])
        if i in (0,4):
            label(107.5,y+1,str(i),37,fontfamily="DejaVu Sans")

    for (name, x, box, profile), color in zip(groups, _resolve_colors()):
        y0, w0 = np.array(profile).T
        y = np.linspace(y0.min(),y0.max(),550)
        w = PchipInterpolator(y0,w0)(y)
        ax.fill_betweenx(y,x-w,x+w,facecolor=color,edgecolor=ink,
                         linewidth=4.6,joinstyle="round")
        top,mid,bottom = box
        line([x,x],[y[0],top],color=ink)
        line([x,x],[bottom,y[-1]],color=ink)
        ax.add_patch(Rectangle((x-12,top),24,bottom-top,fill=False,
                               edgecolor=ink,linewidth=4.6,zorder=3))
        line([x-12,x+12],[mid,mid],15.5,ink)
        line([x,x],[766,774])
        ax.text(x+20,797,name,fontsize=26.4,rotation=45,ha="right",va="center",
                rotation_mode="anchor")

    for x,y in [(324.2,369),(444.9,348.3),(565.7,325.2)]:
        line([203.4,203.4,x,x],[y+10,y,y,y+10],cap="round")
        label((203.4+x)/2,y-5,"***",29,fontfamily="DejaVu Sans",weight="bold")

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()


