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
plt.rcParams["savefig.pad_inches"] = 0
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 各列按原图自上而下估读。三元组为系数、95% 区间半宽（均以万分之一为单位）、高亮标志。
DATA = np.array([
[
(291,510,0), (-1044,492,1), (-860,486,1), (1038,474,1), (955,474,1), (196,486,0),
(931,474,1), (338,474,0), (-196,522,0), (291,498,0), (350,510,0), (-658,522,0),
(219,486,0), (-1074,474,1), (267,486,0), (-302,486,0), (-326,486,0), (1222,480,1),
(386,498,0), (391,480,0), (219,486,0), (208,474,0), (-1133,486,1), (-907,486,1),
(-872,486,1), (-308,504,0), (196,498,0), (-255,498,0), (-979,474,1), (-979,474,1),
(836,474,1), (-937,480,1), (291,486,0), (273,480,0), (-279,522,0), (-255,498,0)],
[
(-501,233,1), (4,230,0), (-25,221,0), (365,216,0), (300,216,0), (435,222,1),
(386,216,0), (-460,219,1), (495,238,1), (449,230,1), (505,233,1), (-65,241,0),
(-428,219,1), (-111,222,0), (457,222,1), (-442,222,1), (-425,222,1), (102,225,0),
(-501,227,1), (-496,222,1), (408,222,1), (430,216,1), (-231,222,0), (-190,225,0),
(-160,227,0), (-420,227,1), (-447,227,1), (-431,227,1), (-285,216,0), (-290,222,0),
(348,216,0), (-63,222,0), (-555,222,1), (-412,219,1), (-452,233,1), (-506,227,1)],
[
(-559,542,0), (279,538,0), (270,500,0), (761,491,0), (669,500,0), (673,514,0),
(511,510,0), (-661,505,0), (539,575,0), (530,575,0), (539,565,0), (-119,556,0),
(-666,510,0), (8,511,0), (103,538,0), (-587,514,0), (-457,514,0), (456,519,0),
(-810,514,0), (-796,510,0), (678,528,0), (159,500,0), (-360,519,0), (-147,528,0),
(-68,524,0), (-221,528,0), (-249,528,0), (-731,528,0), (-295,519,0), (-694,519,0),
(428,510,0), (30,509,0), (-638,519,0), (-434,519,0), (-805,538,0), (-620,538,0)],
[
(290,634,0), (671,618,0), (-129,602,0), (140,591,0), (145,596,0), (258,602,0),
(-107,591,0), (-50,593,0), (35,644,0), (91,628,0), (-129,634,0), (1224,644,1),
(-43,597,0), (977,602,0), (-31,607,0), (451,602,0), (387,602,0), (-537,602,0),
(-31,610,0), (-295,596,0), (269,602,0), (263,596,0), (478,607,0), (612,602,0),
(806,602,0), (553,618,0), (140,623,0), (473,612,0), (757,596,0), (924,591,0),
(-183,591,0), (559,602,0), (-172,612,0), (-86,602,0), (591,634,0), (247,623,0)]
])
LABELS = [f"指标 {i:02d}" for i in range(1, 7)] + [
"信号 07","基准信号 08","组合信号 09（通道 01／通道 02）","组合信号 10（通道 01／通道 03）",
"组合信号 11（通道 04／05、通道 01／06）","复合指标 12（标准化分量 01）","辅助信号 13",
"调节信号 14","复合指标 15（标准化分量 02）","关联指标 16（通道 07，分量 02）",
"关联指标 17（通道 07，分量 01）","独立信号 18","组合信号 19","信号 20","指标 21",
"分组指标 22（组 01）","分组指标 23（组 02）","分组指标 24（组 03）","分组指标 25（组 04）",
"调节指标 26（组 05）","调节指标 27（子通道 01）","调节指标 28（子通道 02）",
"组合指标 29（通道 08，调节分量 01）","分组指标 30（组 06）","辅助指标 31",
"分组指标 32（组 07）","多通道信号 33","双通道信号 34","独立指标 35","调节指标 36（子通道 03）"]

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[1 % len(pal)], pal[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.2), cmap(.8)
    return "#000000", "#ff0000"

def draw():
    ink, accent = colors()
    w, h, unit = 1817, 1417, .45
    fig = plt.figure(figsize=(w/160, h/160))
    titles = ["综合表现评分", "系统整体\n规模", "局部区域\n规模", "特征区\n规模"]
    for j, (left, zero, scale, step, last) in enumerate([
        (517,667,843,.1,1),(843.3,1000.1,1848,.04,2),
        (1172.2,1330.35,1079,.05,2),(1496.2,1615.5,931,.1,2)
    ]):
        top = 74.1+j*1.02
        width, height = 306.8, 1217.3
        ax = fig.add_axes([left/w,1-(top+height)/h,width/w,height/h])
        ax.set_xlim((left-zero)/scale,(left+width-zero)/scale)
        ax.set_ylim(35.6,-.6)
        y = np.arange(36)
        ax.set_yticks(y, LABELS if j==0 else [])
        xt = step*np.arange(-min(last, 1 if j==3 else 2),last+1)
        ax.set_xticks(xt,[f"{v:.2f}" if j==2 and v else f"{v:g}" for v in xt],
                      rotation=45,ha="right",rotation_mode="anchor",fontname="Arial")
        ax.set_xticks(xt[:-1]+step/2,minor=True)
        if j==0:
            ax.set_xticks(np.arange(-3,4,2)*.05,minor=True)
        ax.tick_params(length=10.5*unit,width=unit,labelsize=(21 if j==2 else 24)*unit,pad=10*unit)
        ax.tick_params(axis="y",labelsize=25.5*unit,pad=11*unit)
        ax.tick_params(which="minor",length=0)
        for sp in ax.spines.values():
            sp.set_linewidth(unit)
        ax.set_axisbelow(True)
        ax.grid(which="both",color="#dedede",linewidth=unit)
        x, dx, marked = DATA[j].T
        ax.scatter(x/10000,y,s=(16.2*unit)**2,c=[accent if m else ink for m in marked],
                   edgecolor="none",zorder=2)
        ax.errorbar(x/10000,y,xerr=dx/10000,fmt="none",ecolor=ink,
                    elinewidth=unit,capsize=2.5*unit,capthick=unit,zorder=3)
        ax.axvline(0,color=accent,linewidth=2.3*unit,linestyle=(0,(4.2,4.2)),zorder=4)
        fig.text(left/w,1-18/h,"abcd"[j],fontname="DejaVu Sans",weight="bold",
                 fontsize=38*unit,va="center")
        fig.text((left+width/2)/w,1-6/h,titles[j],fontsize=26*unit,
                 va="top",ha="center",linespacing=1.04)
        fig.text((left+width/2)/w,17/h,r"$\beta$（95% 置信区间）",ha="center",
                 va="center",fontsize=25*unit)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

