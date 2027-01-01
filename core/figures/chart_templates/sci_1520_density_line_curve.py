# -*- coding: utf-8 -*-
"""分时双信号分布与响应曲线。散点为固定种子生成的示意数据。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                  "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#f3eedb", "#ffb681", "#ff4422", "#222222", "#fa31de", "#68bfff", "#ff3308"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        colors = [palette[i % len(palette)] for i in range(len(colors))]
    if os.environ.get("NMA_FIG_CMAP"):
        colors[:4] = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.83, .62, .36, .12])
    return colors


def samples(rng, stage):
    # 纵向位置按对数信号换算。低值基底、过渡段与高值峰分别采样。
    centers = [(202,292), (377,472), (549,642), (725,818), (892,981)]
    x0, x1 = centers[stage]
    floor = [411, 388, 372, 375, 390][stage]
    upper = [317, 279, 248, 245, 278][stage]
    n = 3500
    t = rng.beta(1.36, 1.25, n)
    x = x0 + (x1-x0)*t + rng.normal(0, 5.5, n)
    y = floor - (floor-upper)*t**.55 + rng.normal(0, 17+10*t, n)
    parts = [(x, y)]
    def blob(count, xc, yc, sx, sy, slope=0):
        dx = rng.normal(0, sx, count)
        parts.append((xc + dx, yc + dx*slope + rng.normal(0, sy, count)))
    blob(1150, x0, 421, 7, 9, -.42)
    blob(960, x0+8, (floor+408)/2-8, 6, 24, -2.25)
    blob(1200, x1, [268,272,255,249,253][stage], 10, 34, -.5)
    if stage == 0:
        blob(430, x1+1, 248, 8, 14)
    blob(270, x1-9, 420, 11, 9, -.35)
    blob(150, x1+8, [388,358,326,313,321][stage], 13, 23, -.7)
    blob(95, x1-3, 192, 10, 64)
    blob([40,10,18,20,55][stage], x1-5, 125, 10, 17, .75)
    blob(110, x0+8, 341, 11, 48)
    blob(180, x0-17, 426, 9, 6)
    parts.append((rng.uniform(x0-27, x1+32, 155), rng.uniform(230, 435, 155)))
    x, y = np.concatenate(parts, axis=1)
    good = (x > 169+stage*174) & (x < 330+stage*174) & (y > 100) & (y < 448)
    x, y = x[good], y[good]
    idx = rng.choice(4, len(x), p=[.28,.32,.23,.17])
    idx[(y > 390) & (rng.random(len(x)) < .85)] = 0
    return x, y, idx


def draw():
    colors = _resolve_colors()
    rng = np.random.default_rng(9071)
    w,h = 1465,547
    fig = plt.figure(figsize=((w-28.8)/144, (h-28.8)/144))
    ax = fig.add_axes([0,0,1,1], xlim=(14.4,w-14.4), ylim=(h-14.4,14.4))
    ax.set_axis_off()
    def label(x,y,s,size=20,**kwargs):
        ax.text(x,y,s,ha="center",va="center",fontsize=size/2, **kwargs)
    def line(x,y,color="black",width=1.3,**kwargs):
        ax.plot(x,y,color=color,lw=width/2,solid_capstyle="butt",**kwargs)

    for i, name in enumerate(["对照组","干预 10 分钟","干预 20 分钟","干预 40 分钟","干预 90 分钟"]):
        label([246,421,594,768,942][i],71,name)
        if i:
            edge = 163+174*i
            line([edge,edge],[100,460],"#e1e1e1",.7)
        x,y,k = samples(rng,i)
        for j in (1,3,2,0):
            mask = k == j
            ax.scatter(x[mask],y[mask],s=1.62,c=[colors[j]],alpha=.8,
                       edgecolors="#bcbcbc" if j==0 else "none",linewidths=.14)
        a,b = [(242,361),(407,333),(580,302),(761,287),(922,318)][i]
        line([a,a+30],[b,b-31],colors[4],4)
        for xx,txt in zip([(202,292),(377,472),(549,642),(725,818),(892,981)][i],["2倍","4倍"]):
            label(xx,477,txt,19)
    line([163,163,1033],[100,460,460])
    for tick in [10,20,40,60,100,200,400,600,1000,2000,4000]:
        yp = 456-55.79*np.log(tick/10)
        line([157,163],[yp,yp])
        ax.text(150,yp,f"{tick:,}",ha="right",va="center",fontsize=10)
    label(72,280,"信号甲（任意单位）",19,rotation=90)

    line([1163,1163,1402],[135,378,378])
    for tick in range(4):
        yp = 378-81*tick
        line([1157,1163],[yp,yp])
        label(1143,yp,str(tick))
    label(1108,259,"倍数变化（阶段乙）",19,rotation=90)
    times = np.array([0,10,20,40,90])
    xx = np.array([1163,1187,1211,1235,1378])
    for xp,t in zip(xx,times):
        label(xp,397,str(t),15,rotation=45)
    label(1283,434,"干预时长（分钟）",20)
    for values,c in [([1,1.50,2.60,2.54,2.75],colors[5]),([1,1.03,1.04,1.08,1.045],colors[6])]:
        yy = 378-81*np.array(values)
        line(xx,yy,c,3.6,ls=(0,(2.8,1.8)),dash_capstyle="round")
        ax.plot(xx,yy,linestyle="none",marker="o",ms=5.2,mew=1,mec="black",
                fillstyle="left",mfc="black",mfcalt="white",zorder=4)
    label(1298,138,"指标一响应强度")
    label(1280,325,"指标二信号\n聚集点数")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

