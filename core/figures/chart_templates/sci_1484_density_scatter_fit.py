# -*- coding: utf-8 -*-
"""关联强度与显著性。点列由图中可辨认的样点及分段控制点估算。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[1 % len(pal)], pal[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.25), cmap(.85)
    return "black", "#ff1724"


def distribution():
    # 在参考版面的坐标中记录散点中心和直径，再转换为数值坐标。
    knots = np.array([
        [307.5,228.8,9.7], [315.5,238,10.2], [324.4,248,9.5],
        [332.9,256.6,7.6], [342.6,266.7,8.1], [350.5,273.5,7.6],
        [356,279,7.7], [366.4,287.9,7], [380,298.5,6.9],
        [390,305.8,6.6], [400,312.8,6.6], [425,328.3,6.1],
        [445,339.6,5.6], [460,347.8,5.2], [475,355.3,4.9],
        [500,366.9,4.4], [525,377.1,4], [550,386.4,3.7],
        [575,395,3.4], [600,403,3.1], [625,410.2,2.9],
        [650,417.2,2.7], [675,423.3,2.5], [700,429,2.35],
        [725,434.5,2.2], [750,439.2,2.05], [775,443.6,1.96],
        [800,448,1.87], [816,450.3,1.8]])
    rng = np.random.default_rng(9034)
    x = list(knots[:6, 0])
    for start, end, spacing in [(353,366,2), (373,460,1.35), (470,534,1.12),
                                (536,577,1), (580,619,1.14), (622,653,1.37),
                                (656,699,1.54), (702,816,1.29)]:
        group = np.linspace(start, end, round((end-start)/spacing)+1)
        group[1:-1] += rng.uniform(-.4,.4,len(group)-2)
        x.extend(group)
    x = np.array(x)
    y, diameter = PchipInterpolator(knots[:,0], knots[:,1:])(x).T
    y += rng.normal(0, .085, len(y))
    return x, y, diameter


def main():
    ink, accent = colors()
    w, h = 866, 587
    fig = plt.figure(figsize=(w/120, h/120), dpi=120)
    ax = fig.add_axes([111.4/w, (h-486.2)/h, 713.8/w, 438.8/h])
    def X(x):
        return (x-820)/647.3
    def Y(y):
        return (448.7-y)/99.35
    ax.set(xlim=(X(111.4), X(825.2)), ylim=(Y(486.2), Y(47.4)),
           xticks=[-1, -.5, 0], yticks=[0,2,4])
    ax.set_xticklabels(["−1.0","−0.5","0"])
    ax.spines[["right","top"]].set_visible(False)
    for spine in ax.spines.values():
        spine.set_linewidth(1.33)
    ax.tick_params(labelsize=12, width=1.3, length=5.3, pad=1.1)
    ax.tick_params(axis="y", pad=3.7)
    ax.axhline(-np.log10(.052), color=ink, lw=2.4, ls=(0,(1.85,1.85)))
    x,y,d = distribution()
    ax.scatter(X(x),Y(y),s=(d*.6)**2,color=ink, linewidths=0,zorder=3)
    # 各引导线的样点、线尾、文字中心及脱敏名称。
    labels = [
        (307.5,229,295,100,312,84,"内部输入对系统响应强度的调节作用"),
        (307.5,229,250,197,201,169,"低频信号组分的\n转换过程"),
        (315.5,238,350,153,394,124,"输入信号的\n接收单元"),
        (333,256,361,217,385,188,"组分分解\n过程"),
        (350.5,273.5,271,255,203,246,"复合信号组分的\n转换过程"),
        (343,271,263,285,209,300,"基础组分的转化"),
        (357,280,267,347,250,363,"负电荷载体的定向输送"),
        (357,280,594.5,205,652,201,"芳香组分的\n转换过程"),
        (373,291,545.5,360.5,621,360,"调节信号接收器"),
        (382,299,424.7,405,439,420,"系统转换过程异常"),
        (350.5,273.5,580,147.5,680,137,"长链组分的生成过程"),
        (366.4,287.9,501,263,597,259,"中间信号的接收单元"),
        (390,305.8,445,297,593,296,"复合输入信号的识别与接收单元")]
    for i,(px,py,ex,ey,tx,ty,name) in enumerate(labels):
        high = i>=10
        c = accent if high else ink
        ax.plot([X(px),X(ex)],[Y(py),Y(ey)], lw=1.35 if high else .83,
                color=c, zorder=4 if high else 2, solid_capstyle="butt")
        if high:
            ax.scatter(X(px),Y(py),s=16.6,color=c,linewidths=0,zorder=5)
        ax.text(X(tx),Y(ty),name,ha="center",va="center",fontsize=11.7,linespacing=1.03)
    fig.text(50/w,1-48/h,"c",ha="center",va="center",fontsize=19,
             fontfamily="DejaVu Sans",fontweight="bold")
    fig.text(51/w,1-275/h,r"$-\log_{10}(P$ 值$)$",rotation=90,fontsize=12.6,
             ha="center",va="center")
    fig.text(464/w,1-535/h,"目标系统中各指标与通道二信号特征评分的皮尔逊相关系数",
             ha="center",va="center",fontsize=11.6)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    # 固定版面留白，避免紧裁切改变图幅。
    fig.add_artist(plt.Rectangle((0,0),1,1,transform=fig.transFigure,facecolor="none",edgecolor="none"))
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

