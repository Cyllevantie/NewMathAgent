# -*- coding: utf-8 -*-
"""三面板信号比较。柱高、误差与曲线均为读图近似值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle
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
    colors = ["#53ab88", "#9387c3", "#fbcc8e", "#d8d6d7", "#e45424", "#ffdf9e"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[2:] = [cmap(t) for t in (.76, .37, .23, .88)]
    return colors

green, purple, warm, grey, red, gold = _resolve_colors()
ink = "#171717"
fig = plt.figure(figsize=(2411/240, 702/240))
ax = fig.add_axes([0,0,1,1], xlim=(24,2435), ylim=(726,24))
ax.axis("off")
rng = np.random.default_rng(8779)

def label(x,y,s,size=40,c=ink,angle=0,bold=False,align="center"):
    ax.text(x,y,s,ha=align,va="center",fontsize=size*.3,color=c,
            rotation=angle,weight="bold" if bold else "normal",
            fontfamily=None if any(ord(ch)>255 for ch in s) else "Arial")

def line(x,y,u,v,width=3,c=ink):
    ax.plot([x,u],[y,v],color=c,lw=width*.3,solid_capstyle="butt")

for x,y,s in [(94,116,"L"),(788,102,"M"),(1466,110,"N")]:
    label(x,y,s,64,bold=True)
for y,s in zip([180,244,307],["双通道信号","指标一与指标二","系统编号 一"]):
    label(420,y,s,50)
# 分层圆盘表示通用系统，中心细线为装饰性轨迹
ax.add_patch(Rectangle((332,382),175,44,fc=grey,alpha=.42))
for y,h,c in [(382,47,grey),(404,49,red),(421,57,gold)]:
    disk = Ellipse((419.5,y),175,h,fc=c,ec="none",alpha=.4 if y==382 else .88)
    ax.add_patch(disk)
for _ in range(42):
    x,y = rng.uniform(300,487),rng.uniform(397,466)
    ax.plot([x,x+rng.uniform(30,140)],[y,y-rng.uniform(4,21)],lw=rng.uniform(.1,.65),
            color=rng.choice(["white",red,warm]) if isinstance(red,str) else red,
            alpha=.55,clip_path=disk,zorder=1.5)
for y in [382,426]:
    ax.add_patch(Ellipse((419.5,y),175,47,fc="none",ec="#666666",lw=.3,zorder=3))
for x in [332,507]:
    line(x,382,x,426,1,"#666666")
label(237,538,"基准状态信号",51)
label(608,542,"对比状态信号",51)
label(148,606,"（甲）",52,green)
label(300,606,"信号",51)
label(607,606,"乙组信号",49,purple)

label(1113,148,"双通道信号占比分析",49,bold=True)
for x,t,w,c in [(1027,"目标区域",174,warm),(1255,"参照区域",178,grey)]:
    label(x,198,t,36)
    label(x,244,"测点",36)
    ax.add_patch(Rectangle((x-w/2,268),w,258,fc=c,ec="none"))
label(805,403,"输入占比（%）",48,angle=90)
line(933,280,933,526)
line(933,526,1354,526)
for y,s in [(280,"0.10"),(403,"0.05"),(526,"0.00")]:
    line(924,y,933,y,2)
    label(920,y-4,s,39,align="right")
for i,(x,h,e,dots) in enumerate([
    (959,151,59,[95,151,209]),(998,.5,0,[0]),(1055,176,25,[154,181,198]),
    (1094,19,22,[0,19,41]),(1186,15,18,[0,15,33]),(1225,12,25,[0,11,41]),
    (1282,30,38,[4,19,72]),(1321,4,13,[0,5,18])]):
    y=526-h
    ax.add_patch(Rectangle((x-10,y),20,h,fc=[green,purple][i%2],ec=ink,lw=1.1,alpha=.94))
    line(x,y,x,y-e,3.6)
    line(x-6.5,y-e,x+6.5,y-e,3.6)
    for dot in dots:
        ax.add_patch(Ellipse((x,526-dot),9,5,fc=ink,alpha=.5,zorder=3))
    line(x,526,x,537)
    label(x,583,["甲","乙"][i%2],25,ink if i<4 else "#88888a",45)
for i,x in enumerate([971,1073,1204,1302]):
    line(x-45,638,x+45,638,5,ink if i<2 else "#737174")
    label(x,665,["指标一","指标二"][i%2],30,ink if i<2 else "#9b9b9b")

label(1490,413,"相对变化（以 2 为底）",42,angle=90)
label(1555,410,"与基准组相比",46,angle=90)
# 两条曲线使用独立控制点，左右侧的波动幅度分别建模。
peaks = [
    ([560,556,565,559,540,550,547,521,518,496,448,394,322,286,273,265,280,319,402,458,500,525,523,541,547,560,570,551,557],
     [567,564,571,562,566,560,566,543,547,527,509,471,450,444,436,432,445,488,520,528,549,552,565,552,564,562,557,568,561]),
    ([563,557,558,555,546,557,541,526,511,499,448,359,285,268,272,309,373,448,474,493,517,530,544,548,557,552,571,556],
     [561,570,564,569,555,557,553,537,532,513,459,414,389,382,380,395,420,471,492,507,520,539,547,556,554,558,568,558])]
for j,start in enumerate([1655,2057]):
    label(start+156,193,["指标一","指标二"][j],50)
    for k,s in enumerate(["甲组","乙组"]):
        label(start+120,271+48*k,s,39,[green,purple][k],align="right")
    line(start-12,264,start-12,574)
    for k in range(6):
        y=574-k*62
        line(start-18,y,start-12,y)
        if k%2==0:
            label(start-28,y,str(k//2),43,align="right")
    line(start,589,start+312,589)
    for x in np.linspace(start,start+312,6):
        line(x,589,x,597)
    for dx,s in [(31,"−2500"),(156,"峰值"),(280,"2500")]:
        label(start+dx,628,s,38)
    for ctrl,c in zip(peaks[j],[green,purple]):
        t=np.linspace(0,312,102)
        y=np.interp(t,np.linspace(0,312,len(ctrl)),ctrl)
        y+=rng.normal(size=len(t))*np.where(y>490,3.8,1.45)
        ax.fill_between(start+t,y-5,y+5,color=c,alpha=.17,lw=0)
        ax.plot(start+t,y,color=c,lw=1.35,solid_capstyle="round")
    for dx in [125,187]:
        line(start+dx,252,start+dx,589,1,"#bcbaba")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

