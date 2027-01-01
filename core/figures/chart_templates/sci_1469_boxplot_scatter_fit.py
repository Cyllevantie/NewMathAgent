# -*- coding: utf-8 -*-
"""三个系统在四种输入水平下的响应分布。箱体和点位均为图上估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D
from matplotlib.font_manager import FontProperties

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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12, .78, 4))
    return ["#000000"] * 4


# 各组依次记录中心位置、上须/上四分位/中位/下四分位/下须和可见散点。
# 用原图版面坐标保留各点的横向抖动，绘制时转换为响应倍数。
GROUPS = [
    (174, (299,319,334,360.5,374), [(170,299),(175,317),(167,325),(178,343),(182,366),(173,374)]),
    (221, (270,297,312,339.5,383), [(223.5,270),(214,296),(212,300),(221,325),(218.5,344.5),(227,383)]),
    (268, (244,264,299,307.5,315), [(267,244),(271.5,253),(272,298),(268,301),(269,310),(275.5,315)]),
    (317.5, (128,197.5,259,274.5,288), [(324,128),(300.5,178),(326.5,256),(308.5,264),(326.5,278),(317.5,288)]),
    (395.5, (340,363.5,375,383.5,388), [(395,340),(404,363.5),(389,375),(391,383),(390.5,387.5)]),
    (442.5, (341,354,372,374.5,390.5), [(443.5,341),(435,354),(434,372),(444,374),(435.5,390.5)]),
    (489.5, (269.5,318.5,320,352.5,374), [(492.5,269.5),(493,318.5),(497,320.5),(491,352),(487,374)]),
    (530.5, (229.5,251.5,264,286,324.5), [(533,229.5),(536.5,251.5),(534.5,264),(533.5,286),(534,324.5)]),
    (609.5, (232,242.5,244,246.5,262), [(613,232),(610,242),(616,243.5),(614.5,246),(608.5,262)]),
    (656.5, (225,231,245,246,246), [(655,225),(654,231),(662,245),(658,246),(666,246)]),
    (703.5, (170.5,192.5,196,201.5,256.5), [(696.5,170.5),(707,192.5),(699,196),(709,201.5),(711,256.5)]),
    (750.5, (168,175.5,184,200,225.5), [(744,168),(746,175.5),(746.5,184),(749,200),(756,225.5)]),
]
PANELS = [
    (145.5,342.5,257,173.5, ["0.0081","0.015","0.4"]),
    (365,562,478,397.5, ["0.0015","0.073","0.78"]),
    (581.5,778.5,690,609, ["0.0033","0.039","0.33"]),
]


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(819/100,622/100), dpi=100)
    ax = fig.add_axes([0,0,1,1])
    ax.set_axis_off()
    ax.set_xlim(0,819)
    ax.set_ylim(622,0)
    unit = .72

    def line(x1,y1,x2,y2,width=1.4,color="#181818"):
        ax.plot([x1,x2],[y1,y2],lw=unit*width,color=color,solid_capstyle="butt")

    def label(x,y,value,size=26,**kwargs):
        ax.text(x,y,value,fontsize=size*unit,va="center",ha=kwargs.pop("ha","center"),
                color="#191919",**kwargs)

    label(51,54,"C",35,weight="bold",family="Arial")
    label(65,285,"系统响应变化倍数（0 级 / 8 级）",26,rotation=90)
    line(145.5,124,145.5,407.5)
    for value in np.arange(1,2.6,.5):
        y = 406 - (value-1)*148.25
        line(138,y,145.5,y,1.1)
        label(137.5,y,f"{value:.1f}",27,ha="right",family="Arial")

    for idx,(left,right,title_x,start,values) in enumerate(PANELS):
        line(left,407.3,right,407.3)
        label(title_x,68,f"系统 {idx+1:02d}",28)
        for j,(p,span) in enumerate(zip(values,[142,95,48.5])):
            y = 113+j*31.5
            line(start,y,start+span,y,1.8,"black")
            label(start+span/2+(9,10,9)[j],y-13.5,"$p$ = "+p,26.5,family="Arial")
        for j,name in enumerate(["对照组","0.01 单位输入","0.1 单位输入","1 单位输入"]):
            x = left+28+j*46.85
            line(x,407.3,x,415.2,1.05)
            # 倾斜刻度以字形轮廓绘制，保留紧排时的斜向间距。
            glyphs = TextPath((0,0), name, size=24.5, prop=FontProperties(family=["sans-serif"]))
            bounds = glyphs.get_extents()
            tf = (Affine2D().translate(-bounds.xmax,-(bounds.ymin+bounds.ymax)/2)
                  .rotate_deg(45).scale(1,-1).translate(x+7,426))
            ax.add_patch(PathPatch(glyphs,transform=tf+ax.transData,fc="#191919",lw=0))

    def ratio(y):
        return 1+(406-np.asarray(y))/148.25

    dist = fig.add_axes([0,0,1,1],frameon=False)
    dist.set_axis_off()
    dist.set_xlim(0,819)
    dist.set_ylim(ratio(622),ratio(0))
    for i,(center,levels,points) in enumerate(GROUPS):
        hi,q3,mid,q1,lo = ratio(levels)
        stats = dict(whishi=hi,q3=q3,med=mid,q1=q1,whislo=lo)
        ink = "#303030" if isinstance(colors[i%4],str) and colors[i%4]=="#000000" else colors[i%4]
        dist.bxp([stats],positions=[center],widths=35,showcaps=False,showfliers=False,
                 manage_ticks=False,boxprops=dict(color=ink,lw=1.45*unit),
                 medianprops=dict(color=ink,lw=2.9*unit,solid_capstyle="butt"),
                 whiskerprops=dict(color=ink,lw=1.45*unit))
        px,py = np.array(points).T
        dist.scatter(px,ratio(py),s=(10*unit)**2,color=colors[i%4],linewidths=0,zorder=4)

    line(146,549,768,549,2.8,"black")
    label(471,567,"8 级外部激励",25.5)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

