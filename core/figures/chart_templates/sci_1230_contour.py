# -*- coding: utf-8 -*-
"""四种工况的分区统计图。轮廓为参照各组分布重绘的样条曲线。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from matplotlib.patches import FancyArrow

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

W, H = 1240, 1235
rng = np.random.default_rng(8764)


def resolve_colors():
    colors = ["#373737", "#0b0b0b", "#ea1013", "#1867c8"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        colors = [palette[i % len(palette)] for i in range(4)]
    cmap = os.getenv("NMA_FIG_CMAP", "").strip()
    if cmap:
        colors = plt.get_cmap(cmap)([.05, .28, .60, .84])
    return colors


def ring(ax, points, color, noise=.52):
    vertices = np.array([*points, points[0]], float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(vertices, axis=0), axis=1))]
    curve = CubicSpline(s, vertices, bc_type="periodic")(np.linspace(0, s[-1], int(s[-1]/1.65)))
    curve += rng.normal(0, noise, curve.shape)
    curve[-1] = curve[0]
    ax.plot(*curve.T, color=color, lw=.76, solid_joinstyle="round")


def distribution(ax, i, color):
    # 各轮廓坐标以面板左上角为原点，单位与原图一致。
    outer = [
        [(59,315),(65,294),(76,266),(91,253),(110,258),(132,273),(154,281),(181,283),(198,292),(186,298),(155,297),(113,305),(101,321),(86,335),(68,326)],
        [(57,316),(63,297),(72,267),(85,250),(104,245),(111,261),(130,277),(147,280),(155,288),(146,293),(132,294),(110,303),(101,322),(87,338),(69,329)],
        [(64,314),(70,282),(85,259),(96,252),(102,264),(108,280),(115,290),(104,302),(97,320),(86,332),(70,325)],
        [(58,316),(67,290),(78,264),(94,250),(105,259),(110,270),(129,281),(147,283),(152,289),(144,294),(126,296),(108,305),(99,324),(86,336),(68,328)]
    ]
    ring(ax, outer[i], color)
    center = np.array([84,299])
    shell = np.array([(65,313),(69,292),(76,273),(86,264),(97,272),
                      (103,290),(99,309),(93,325),(84,331),(71,323)])
    if i == 0:
        ring(ax, [(63,314),(70,289),(81,265),(92,260),(110,276),(121,289),
                  (106,301),(95,322),(86,332),(69,325)],color)
    for scale in np.linspace([1,1.2,.93,1.03][i], .16, [10,12,10,10][i]):
        pts = center + (shell-center)*[scale**1.17, scale]
        ring(ax, list(pts), color, .48)
    if i != 2:
        top = [111,103,0,105][i]
        for w, h, low in [(12,24,[49,41,0,35][i]), (9,18,24), (5.5,11,12)]:
            ring(ax, [(85+dx*w,top+dy*(low if dy>0 else h)) for dx,dy in
                      [(0,-1),(.81,-.65),(1,0),(.68,.72),(0,1),(-.65,.7),(-1,0),(-.76,-.69)]],
                 color,.39)


def axes_style(ax, ink):
    major = [23,90,144,244,331]
    minor = [29,34,40,45,50,56,62,68,73,76,78,80,82,84,86,88,
             92,94,96,100,103,108,113,119,125,132,138,175,193,206,216,224,
             230,236,240,270,288,300,310,318,323,327,356]
    labels = [r'$\mathdefault{-10^{3}}$', '0', r'$\mathdefault{10^{3}}$',
              r'$\mathdefault{10^{4}}$', r'$\mathdefault{10^{5}}$']
    ax.set_xticks(major, labels)
    ax.set_yticks([367-p for p in major],labels)
    ax.set_xticks(minor,minor=True)
    ax.set_yticks([367-p for p in minor],minor=True)
    ax.set(xlim=(0,368), ylim=(368,0))
    ax.tick_params(length=7,width=1.7,labelsize=10,pad=2,colors=ink)
    ax.tick_params(which='minor',length=3.8,width=1,colors=ink)
    for spine in ax.spines.values():
        spine.set_linewidth(1.25)
        spine.set_color(ink)
    ax.axvline(107.5, lw=2, color=ink)
    ax.axhline(223.5, lw=2, color=ink)


def main():
    fig = plt.figure(figsize=(W/100,H/100))
    # 保留原图四周留白，抵消导出器自动裁边。 
    fig.text(.008,.008," ",fontsize=1)
    fig.text(.992,.992," ",fontsize=1)
    colors = resolve_colors()
    ink = colors[1] if any(os.getenv(k) for k in
                          ("NMA_FIG_PALETTE","NMA_FIG_CUSTOM_COLORS","NMA_FIG_CMAP")) else 'black'
    fig.text(49/W,1-77/H,"E",fontsize=44,weight="bold",va='center',family="Arial")
    stats = [('5.83','0.25','84.5','9.45'),('7.09','0.39','85.0','7.55'),
             ('0.085','0.12','93.1','6.65'),('7.04','0.30','85.5','7.17')]
    for i,(x,y) in enumerate([(333,121),(814,121),(333,697),(814,697)]):
        ax = fig.add_axes([x/W,1-(y+368)/H,368/W,368/H])
        distribution(ax,i,colors[i])
        axes_style(ax,ink)
        for (tx,ty),value in zip([(7,32),(285,32),(7,334),(285,334)],stats[i]):
            ax.text(tx,ty,value,va='center',family='Arial',weight='bold',style='italic',fontsize=18.6)
        left,top = (326 if i%2 == 0 else 791), (71 if i<2 else 641)
        fig.text(left/W,1-top/H,["基准样本","基准样本 + 对照组","基准样本 +","基准样本 +"][i],
                 fontsize=16.4,va='center',weight='bold')
        if i >= 2:
            fig.text((left+119)/W,1-top/H,["第一处理工况","第二处理工况"][i-2],
                     fontsize=16.4,va='center',weight='bold',color=colors[i])
    for dx,dy in [(273,0),(0,274)]:
        fig.add_artist(FancyArrow(267/W,107/H,dx/W,dy/H,width=5/W,head_width=29/W,
                                  head_length=29/W,length_includes_head=True,transform=fig.transFigure,
                                  color=ink,lw=0))
    fig.text(374/W,69/H,"指标一强度",ha="center",va="center",fontsize=25)
    fig.text(230/W,212/H,"指标二强度",ha="center",va="center",rotation=90,fontsize=25)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0.09,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

