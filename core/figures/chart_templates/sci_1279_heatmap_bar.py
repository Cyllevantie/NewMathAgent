# -*- coding: utf-8 -*-
"""双工况响应比例与时序矩阵。柱高为读图近似值，矩阵为按分段分布模拟的示例数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle, Ellipse
from matplotlib.path import Path as Curve
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.special import expit

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    colors = ["#d1d2d4", "#65be5d", "#ad89c5", "#e4b582"]
    custom = os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
    if custom:
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    if name:
        cmap = plt.get_cmap(name)
    elif custom:
        cmap = LinearSegmentedColormap.from_list("signal", [colors[1], "#f7f7f7", colors[2]])
    else:
        cmap = plt.get_cmap("RdBu_r", 64)
    return colors, cmap


def signals():
    rng = np.random.default_rng(8815)
    row = np.arange(450)
    def profile(values):
        return np.interp(row, np.arange(15, 450, 30), values)[:, None]

    def noise(n, std, width):
        a = gaussian_filter1d(rng.normal(size=(450, n)), width, axis=1)
        return a * (std / a.std())

    # 短脉冲响应，按启动延迟和峰值时间排列
    t = np.linspace(-2, 15, 200)
    start = profile([-.32,-.24,-.18,-.15,-.13,-.09,-.09,.04,.25,.44,.86,1.26,1.79,2.22,3.2])
    start += rng.normal(size=(450,1))*np.interp(row,[0,300,425,450],[.09,.19,.36,1.3])[:,None]
    dt = t - start
    decay = profile([.7,2.8,3.4,3.3,4.2,3.7,4,3.9,3.6,3.8,3.7,3.5,3.7,4.1,4.4])
    decay *= rng.lognormal(0,.42,(450,1))
    base = profile([-.25,-.14,-.12,-.14,-.12,-.07,-.07,-.02,0,.02,.01,.02,.02,.03,.04])
    amp = profile([1.47,1.22,1.19,1.27,1.47,1.28,1.51,1.27,1.09,1.14,1.11,.97,.91,.81,.71])
    amp *= rng.lognormal(-.08,.45,(450,1))
    first = base + noise(t.size,.11,1.8) + noise(t.size,.08,8)
    first += rng.normal(0,.14,(450,1))*expit(t-1)
    first -= profile([0]*11+[.07,.12,.29,.4])*np.exp(-((t-.6)/1.6)**2)
    first += amp*expit(dt/.15)*np.exp(-np.maximum(dt-1.2,0)/decay)
    first += expit(t-1)*rng.exponential(.45,(450,1))*(rng.random((450,1))<.085)

    # 梯形输入的持续响应，两簇的强响应行密度不同
    t = np.linspace(-5, 27.2, 220)
    strength = profile([.10,.10,.14,.17,.05,.12,.11,.14,.19,.10,.15,.30,.21,.21,.21])
    strength *= rng.lognormal(-.4,.86,(450,1))
    rows = [8,21,39,65,77,95,100,117,134,135,176,179,193,214,215,225,227,228,230,
            247,257,266,269,275,286,297,301,312,323,331,337,338,339,343,346,355,357,
            358,359,361,368,379,380,381,393,404,407,412,418,420,428,439,445]
    strength[rows,0] = rng.uniform(.74,1.55,len(rows))
    onset = rng.normal(2.8,.44,(450,1))
    end = rng.normal(19.7,1.75,(450,1))
    second = noise(t.size,.17,1.08) + noise(t.size,.065,4.5) - .025
    second += expit((t-onset)/.44)*expit((end-t)/.75)*(
        strength*(.93+.53*np.exp(-((t-4)/3)**2))+rng.normal(0,.09,(450,1)))
    second += rng.normal(0,.115,(450,1))*expit(t/1.5)
    return first, second


def draw():
    (bar, green, violet, amber), cmap = resolve_colors()
    w, h = 1781, 852
    fig = plt.figure(figsize=(w/144,h/144))
    ink = "#353535"

    def panel(x,y,width,height):
        return fig.add_axes([x/w,1-(y+height)/h,width/w,height/h])

    def label(x,y,s,size=37,color=ink,**kw):
        fig.text(x/w,1-y/h,s,fontsize=size/2,ha="center",va="center",color=color,**kw)

    for x, letter in [(94,"L"), (608,"M")]:
        label(x,99,letter,62,"black",weight="bold",family="Arial")
    ax = panel(228,171,329,497)
    ax.set(xlim=(0,329),ylim=(0,60),xticks=[109.5,190.5],yticks=np.arange(0,61,10))
    ax.bar([109.5,190.5],[52,15.25],width=65,color=bar,edgecolor="black",linewidth=.7,
           yerr=[2.06,1.18],error_kw=dict(lw=1.3,capsize=2.1,capthick=1.3))
    ax.spines[["right","top"]].set_visible(False)
    for spine in ax.spines.values():
        spine.set(color=ink,linewidth=1.35)
    ax.tick_params(length=4,width=1.3,labelsize=18.9,pad=2,color=ink,labelbottom=False)
    label(115,423,"每次扩张时响应的\n单元占比（%）",34,"black",rotation=90,linespacing=1.35)
    label(320,726,"受控\n驱动",34,"black",linespacing=1.35)
    label(440,726,"自主\n驱动",34,"black",linespacing=1.35)
    ax.plot([109.5,190.5],[60.6,60.6],color="black",lw=1.25,clip_on=False)
    label(378,156,"***",39,"black",family="Arial")

    first, second = signals()
    left = panel(733,191.5,385,492)
    right = panel(1169,191.5,407.5,492)
    for axis,matrix,limits,ticks,events in [
            (left,first,(-2,15),[0,5,10,15],[0]),
            (right,second,(-5,27.2),[0,10,20],[0,3,17,20])]:
        axis.pcolormesh(np.linspace(*limits,matrix.shape[1]+1),np.arange(451),matrix,
                        cmap=cmap,vmin=-1.5,vmax=1.5,shading="flat",edgecolors="face",linewidth=.03)
        axis.set(xlim=limits,ylim=(450,0),xticks=ticks,yticks=np.arange(50,451,50))
        axis.tick_params(colors=ink,width=1.2,length=3.8,labelsize=18.4,pad=2.5)
        for spine in axis.spines.values():
            spine.set(color=ink,linewidth=1.05)
        for x in events:
            axis.axvline(x,color="black",lw=1.3,ls=(0,(7.5,3.8)))
        axis.axhline(300,color="black",lw=1.3,ls=(0,(7.5,3.8)))
    right.tick_params(axis="y",direction="in",labelleft=False)
    for y,c in [(0,green),(300,violet)]:
        left.add_patch(Rectangle((-2.7,y),.66,min(300,450-y),color=c,lw=0,clip_on=False))
    left.tick_params(axis="y",pad=3,length=11)
    label(605,438,"单元编号",36,rotation=90)
    for x in [946,1393]:
        label(x,752,"时间（秒）",34)
    label(925,164,"输入信号",35,"black")
    droplet = panel(765,140,27,43)
    droplet.set_axis_off()
    path = Curve([(0.5,.96),(.43,.56),(.1,.54),(.1,.29),(.1,-.02),(.9,-.02),(.9,.29),
                  (.9,.54),(.57,.56),(.5,.96)], [1]+[4]*9)
    droplet.add_patch(PathPatch(path,fc=amber,ec="#997450",lw=1))
    droplet.add_patch(Ellipse((.69,.42),.12,.22,angle=22,fc="white",alpha=.55))
    right.plot([-5,0,3,17,20,27.2],[-12,-12,-37,-37,-12,-12],color="black",lw=1.25,clip_on=False)
    right.plot([-5.6,-6.1,-6.1,-5.6],[-12,-12,-37,-37],color=ink,lw=1.1,clip_on=False)
    label(1120,103,"输入体积\n（毫升）",25)
    label(1119,149,"0.45",26)
    label(1135,177,"0",26)
    cb = panel(1593,191.5,38,492)
    cb.pcolormesh([0,1],np.linspace(-1.5,1.5,65),np.linspace(-1.5,1.5,64)[:,None],
                  cmap=cmap,edgecolors="face",linewidth=.1)
    cb.set(xticks=[],yticks=np.arange(-1.5,1.51,.5))
    cb.yaxis.set_major_formatter("{x:g}")
    cb.yaxis.tick_right()
    cb.tick_params(direction="in",colors=ink,width=1.2,length=3.5,pad=4,labelsize=18.3)
    for spine in cb.spines.values():
        spine.set(color=ink,linewidth=.85)
    label(1628,139,"标准分",36,"black")
    # 保留参考图边距，补偿紧边界导出时的默认留白。
    for x,y in [(14,14),(w-14,h-14)]:
        fig.text(x/w,y/h," ",ha="center",va="center",fontsize=1)
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,facecolor="#FFFFFF")
    plt.close(fig)

