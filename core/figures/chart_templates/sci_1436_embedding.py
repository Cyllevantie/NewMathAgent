# -*- coding: utf-8 -*-
"""双面板嵌入图。标题记录原图样本量，绘制点为估读轮廓内的模拟抽样。"""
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


def _resolve_colors():
    base = ["#dfe123", "#79642e", "#e3625c", "#eba34a", "#8acb7c", "#464ca0", "#d992bc"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05, .95, 7))
    return base


def simulate():
    rng = np.random.default_rng(8982)
    groups = []

    # 在中心与不规则边界之间分片采样，调整径向密度和边缘散度。
    def fan(k, n, center, boundary, blur=1.4, power=.56):
        n = round(n * (1.85 if center[0] > 420 else 1.35))
        edge = np.array(boundary).reshape(-1, 2)
        a = edge - center
        b = np.roll(a, -1, axis=0)
        area = abs(a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0])
        i = rng.choice(len(area), n, p=area/area.sum())
        t = rng.random((n, 1))
        r = rng.random((n, 1)) ** power
        xy = center + r*((1-t)*a[i] + t*b[i]) + rng.normal(0, blur, (n, 2))
        groups.append((k, xy))

    def cloud(k, n, x, y, sx, sy, angle=0):
        c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
        groups.append((k, (x, y) + (rng.standard_normal((n, 2))*(sx, sy)) @ [[c,s],[-s,c]]))

    # 左侧下方主簇和相邻的三个分支
    fan(2, 41200, (323,466), [207,493,241,470,227,401,268,396,369,382,399,406,413,438,403,473,376,504,321,535,273,546,211,546], 1.7,.49)
    cloud(2,4100,339,420,31,14,-22)
    cloud(2,2400,258,494,26,13,-15)
    fan(2,5000,(170,437),[136,455,160,413,194,421,210,446,169,467],1.8,.72)
    fan(2,3800,(215,449),[145,469,225,439,263,431,241,454],2,.68)
    fan(2,6600,(150,518),[90,535,122,496,171,506,211,546,125,541],1.8,.66)
    cloud(2,540,139,485,19,2.3,-42)
    cloud(4,400,117,509,9,2.4,-47)
    cloud(5,80,116,501,5,1,-30)
    cloud(2,35,102,419,12,.5,12)
    cloud(2,2200,365,369,21,9,-63)

    # 主簇上方的橙绿交错区
    fan(4,21200,(326,310),[208,259,245,212,295,251,339,259,375,289,389,305,385,330,343,355,291,371,226,399,258,341,300,296],2)
    cloud(4,2200,283,209,15,7,35)
    cloud(4,4800,260,247,25,11,31)
    cloud(2,2800,338,349,26,8,-17)
    fan(3,17600,(216,304),[161,339,184,269,219,274,294,284,269,330,226,386],2,.52)
    cloud(3,2600,237,321,30,12,-40)
    cloud(2,3900,250,310,27,12,-25)
    cloud(3,1900,182,271,22,8,5)
    fan(1,2300,(141,270),[103,249,134,256,179,266,149,279,139,305,129,276],.8,.75)
    cloud(1,550,164,259,21,2,-8)
    fan(4,2600,(352,250),[307,267,353,238,398,208,371,249,361,285],1.8)
    cloud(2,1300,368,245,14,4,-47)
    fan(0,760,(394,213),[370,235,397,209,413,188,390,222],.4)
    fan(4,3400,(286,199),[249,204,267,153,299,195,313,232,273,199],1.4)
    fan(6,780,(276,170),[265,145,301,198,272,170],.8)
    cloud(5,350,259,183,12,1.6,-68)
    fan(5,4200,(226,229),[205,217,224,214,245,194,239,221,245,249,208,259,217,237],1.7,.65)
    cloud(6,480,222,231,8,2,39)
    cloud(5,500,246,201,10,2,-25)

    # 右侧主簇，三个伸出部分和底部斜向分支
    fan(2,63100,(548,400),[460,378,475,347,499,326,531,315,560,323,602,349,601,391,652,408,667,427,656,456,631,494,611,507,563,491,488,442,467,418],1.4,.48)
    fan(2,12600,(640,366),[550,338,617,339,675,354,663,382,636,397,591,383],1.8,.66)
    fan(2,4400,(612,323),[550,337,629,306,628,324,597,350],1.6,.7)
    fan(2,13900,(497,495),[459,484,480,451,512,455,577,501,611,508,497,548,474,518],1.9,.8)
    cloud(2,3400,487,490,10,13,31)
    cloud(2,190,662,323,5,.7,-8)
    cloud(3,150,625,314,4,2)
    # 右上两组异色分支
    fan(2,8700,(519,279),[461,277,454,266,484,260,524,227,549,280,533,319,495,284],2,.76)
    cloud(2,2200,528,294,11,13,14)
    fan(4,4900,(513,256),[426,220,463,234,509,234,534,221,548,281,517,262,494,271],1.7,.65)
    cloud(5,420,530,239,8,2,72)
    fan(0,2500,(469,260),[424,219,481,253,487,274,456,266,452,245],.9,.68)
    cloud(3,760,471,269,6,3,22)
    fan(3,12400,(620,209),[560,222,596,189,622,163,638,160,659,218,604,236,589,234],1.4,.72)
    fan(1,5200,(580,196),[556,151,578,167,609,166,634,159,604,177,597,196,572,222,565,177],1,.68)
    cloud(1,1350,593,186,21,2.5,-40)
    cloud(4,1650,562,212,14,7,18)
    cloud(5,55,542,225,7,1,-17)
    cloud(3,15,648,277,.5,1)
    cloud(2,12,465,307,.6,.2)
    return groups


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(9.02,5.96))
    ax = fig.add_axes([0,0,1,1], xlim=(0,902), ylim=(596,0))
    ax.set_axis_off()
    bright = [np.clip(.5 + 1.24*(np.array(matplotlib.colors.to_rgb(c)) - .5), 0, 1) for c in colors]
    for k, xy in simulate():
        ax.scatter(*xy.T, s=.31, lw=0, color=bright[k], alpha=.64)

    def label(x, y, text, size, **kwargs):
        ax.text(x,y,text,fontsize=size*.72,va="center",**kwargs)

    label(39,55,"d",39,fontfamily="DejaVu Sans",fontweight="bold")
    for x, title, count in [(243,"初始状态","610,182"),(550,"复现状态","1,005,051")]:
        label(x,96,title,26,ha="center")
        label(x,130,"$n$ = "+count+" 个样本",18,ha="center")
    for dx,dy in [(60,0),(0,58)]:
        ax.arrow(116,174,dx,dy,width=2.2,head_width=10,head_length=12,overhang=.3,
                 length_includes_head=True,color="#222222",lw=0)
    label(146,152,"嵌入轴1",17,ha="center")
    label(93,203,"嵌入轴2",17,ha="center",rotation=90)
    for i, name in enumerate(["基础簇群","信号甲⁺ 簇群","主导簇群","信号乙⁺ 簇群","甲⁺乙⁻ 联合簇群","甲⁺乙⁺ 联合簇群","辅助簇群"]):
        y = 262.5 + 43.65*i
        ax.add_patch(Rectangle((692,y-12),24,24,fc=colors[i],ec="none"))
        label(726,y,name.replace("⁺","$^{+}$").replace("⁻","$^{-}$"),18.4)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

