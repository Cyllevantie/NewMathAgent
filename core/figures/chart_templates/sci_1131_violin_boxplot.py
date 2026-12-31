# -*- coding: utf-8 -*-
"""双面板分布比较。密度轮廓、箱线统计和观测点均据参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        return list(get_palette("auto"))[0]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.48)
    return "#9EBFCD"


# 画布中的纵向位置与半宽，依次为上须、上四分位、均值、中位、下四分位、下须和散点。
profiles = [
    (267.5, 269.5,
     [206,259,283,306,341,364,381,413,427,466,499,513,531,552,576,595,622,650,696,722,740,769],
     [0,0,2,6,15,18,19,18,19,26,25,26,32,42,47,45,37,28,9,3,0,0],
     [338,464,529,553,586,665],
     [380,408,474,482,537,549,577,585,614,617,647,652,665]),
    (409,409,[553,568,576,598,618,633,650,662,679,691,702,716,737],
     [0,0,2,16,5,15,30,34,47,34,12,1,0],
     [593,644,655,668,680,697],
     [595,597,605,632,641,645,651,655,658,665,672,675,676,677,684,689,692,696]),
    (569.8,569.8,[627,636,648,654,663,671,679,684,691,697,703,710,717,725],
     [0,1,8,7,10,29,51,52,56,52,34,7,0,0],
     [660,677,684,688,697,705],
     [648,667,672,675,679,681,682,686,688,690,692,694,696,699,701,702,703]),
    (901.7,902,[222,254,276,294,323,336,363,374,391,414,433,471,484,512,524,539,573,591,631,654,690],
     [0,0,1,5,11,12,9,10,16,31,38,31,32,45,47,43,20,12,2,0,0],
     [321,431,472,481,521,591],
     [321,341,394,418,426,430,432,435,458,470,506,510,517,522,537,539,544,559,591]),
    (1046.8,1046.8,[573,589,597,607,623,631,657,665,678,684,692,702,711,721,738],
     [0,0,3,13,29,31,23,28,50,53,41,16,5,0,0],
     [614,638,660,671,685,697],
     [613,617,622,628,634,638,641,644,650,654,657,663,667,671,674,676,679,682,684,689,694,696]),
    (1206,1206,[548,566,576,589,603,615,639,646,668,674,683,695,703,713,728],
     [0,0,2,9,20,24,18,22,53,56,42,12,3,0,0],
     [590,627,650,663,677,684],
     [590,603,608,610,618,621,625,633,635,643,650,652,655,659,661,664,668,669,671,675,678,680,682,684])
]


def main():
    W, H, scale = 1702, 902, 72 / 160
    fig = plt.figure(figsize=(W / 160, H / 160))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0,W), ylim=(H,0))
    ax.set_axis_off()
    color = _resolve_colors()
    rng = np.random.default_rng(8662)

    def line(x1,y1,x2,y2,width):
        ax.plot([x1,x2],[y1,y2],color="black",lw=width*scale,solid_capstyle="butt")

    def label(x,y,s,size,align="center",**opts):
        ax.text(x,y,s,ha=align,va="center",fontsize=size*scale,weight="bold",**opts)

    for left,right,step,letter,title,groups in [
        (205.5,637.5,61.9,"B","信号标记",profiles[:3]),
        (840,1273.8,95.6,"C","指标二的响应",profiles[3:])
    ]:
        ax.add_patch(Rectangle((left,196),right-left,576,fill=False,lw=3.4*scale))
        label(98 if letter=="B" else 750,96,letter,62,fontfamily="Arial")
        label((left+right)/2,154,title,47)
        label(left-95,484,"归一化信号\n强度（相对值）",34,rotation=90,linespacing=1.13)
        for value in range(0,9 if letter=="B" else 5,2):
            y = 747-value*step
            line(left-6,y,left,y,2)
            label(left-10,y,str(value),37,"right",fontfamily="Arial")
        for i,(x,c,ys,widths,stats,points) in enumerate(groups):
            line(x,772,x,778,2)
            label(x,814 if letter=="B" else 810,["对照组","工况甲","工况乙"][i],34)
            if i:
                label(x,346 if letter=="B" else 348,"****",50,fontfamily="Arial")
            y = np.linspace(ys[0],ys[-1],550)
            radius = PchipInterpolator(ys,widths)(y)
            ax.fill_betweenx(y,x-radius,x+radius,color=color,ec="black",lw=1.85*scale)
            high,q3,mean,median,q1,low = stats
            line(c,high,c,q3,2.4)
            line(c,q1,c,low,2.4)
            ax.add_patch(Rectangle((c-14.5,q3),29,q1-q3,fc="#FAFCFD",ec="black",lw=2.6*scale))
            offsets = rng.uniform(-16,16,len(points))
            if i==0 and letter=="B":
                offsets = np.array([-23,18,-6,10,-10,-12,-17,-16,-14,4,-15,10,-5])
            if i==0 and letter=="C":
                offsets = np.array([12,-8,-5,16,6,-12,-4,2,-16,-10,-14,5,-4,-13,8,15,-9,2,-10])
            ax.scatter(c+offsets,points,marker="D",s=(4*scale)**2,fc="#55555545",
                       ec="#00000085",linewidths=scale)
            line(c-14,median,c+14,median,5.2)
            ax.scatter(c,mean,marker="s",s=(14*scale)**2,c="black",lw=0,zorder=3)

    ax.add_patch(Rectangle((1326.5,312.5),301.5,184,fill=False,lw=1.7*scale))
    ax.add_patch(Rectangle((1335,330),51,24,fc="#cecece",ec="black",lw=2*scale))
    line(1360,363,1360,387,2.6)
    for y in (363,387):
        line(1352,y,1369,y,2.6)
    line(1344,403.5,1377,403.5,4)
    ax.add_patch(Rectangle((1349,423),25,25,fc="#231f20",ec="black",lw=1.3*scale))
    ax.scatter(1360.5,474,marker="D",s=(20*scale)**2,fc="#dcdcdc",ec="#888888",linewidths=scale)
    for y,s in zip((340,373,402,434,469),("四分位距（IQR）","1.5 倍 IQR 以内","距离中位数","平均距离","观测点")):
        label(1394,y,s,26,"left")

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
