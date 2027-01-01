# -*- coding: utf-8 -*-
"""八项指标的分组三列小提琴图。轮廓、点云和标注据图估读，非原始样本。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.14, .53, .88])
    return ["white", "#0467B3", "#BB332B"]


# 左右边界、上下边界、零线、单位高度、最高刻度、组中心
AXES = [
    (146.5,337,168,298.5,293,33.6,3,[182,242,301.5]),
    (403,593.5,168,298.5,293,36.7,3,[439,498.5,558]),
    (146.5,340.5,403,537.8,531,41.8,3,[183.5,244.5,306]),
    (404,598,403.5,537,530.5,27.7,4,[440,501,561.5]),
    (146.5,338.5,640,771,765,33.65,3,[181.5,242,301.5]),
    (403.5,596,640,771,765,38.1,3,[438.5,498,559]),
    (146.5,343.3,867,1002,996,37.4,3,[182.5,243.8,305.3]),
    (404,599,867.5,1002,996,40.3,3,[440.5,501.5,562.5]),
]
# 各轮廓使用（距离零线的高度、半宽）控制点，保留零值峰与细长尾。
PROFILES = [
    [
        [(0,27),(1,26),(4,16),(8,3),(12,1.6),(29,3.2),(45,2.4),(62,.9),(119,0)],
        [(0,27),(1,26),(4,18),(10,2),(16,1.5),(35,3.3),(51,2.3),(68,1),(92,0)],
        [(0,27),(3,25),(11,10),(18,7),(39,15),(52,12),(72,4),(95,1.4)]],
    [
        [(0,26),(2,26),(7,16),(15,2),(33,4),(49,3),(73,.9),(103,0)],
        [(0,27),(1,26),(4,14),(9,2),(18,1.4),(34,3),(49,2),(72,.7),(102,0)],
        [(0,27),(3,26),(24,10),(43,12),(67,10),(95,4.8),(119,2.6)]],
    [
        [(0,27.5),(3,26),(20,7),(50,10.5),(71,6),(85,5.5),(103,1)],
        [(0,27.5),(2,27),(19,5.8),(43,10.8),(79,4.5),(121,.3)],
        [(0,27.5),(3,26),(22,12),(59,23.5),(79,20),(108,5),(122,2.5)]],
    [
        [(0,27),(2,26),(13,8),(31,17.8),(55,6.5),(74,2.2),(121,0)],
        [(0,27.5),(2,26),(14,7),(35,13),(62,5),(77,1.5)],
        [(0,17),(5,15),(17,11.8),(50,27.5),(67,26.5),(97,6),(100,5)]],
    [
        [(0,14),(4,11),(16,2),(55,27),(71,25),(96,6),(118,.6)],
        [(0,20),(4,16),(17,5),(54,27),(70,25),(97,4),(120,1.5)],
        [(0,18),(5,16),(19,8),(56,27),(86,10),(114,1.8)]],
    [
        [(0,27),(3,25),(21,3.4),(70,6.8),(86,6),(117,.5)],
        [(0,27),(3,26),(23,3.5),(62,6),(88,4.6),(120,1)],
        [(0,27),(1,.35),(101,0)]],
    [
        [(0,27),(3,25),(20,7.5),(49,21),(86,5),(114,.7)],
        [(0,27.5),(3,25),(20,8),(44,15),(89,4.8),(123,0)],
        [(0,27.5),(4,25),(22,7),(52,13),(91,3.3),(108,1)]],
    [
        [(0,27.5),(3,25),(23,2.5),(68,6.1),(93,4),(105,1.5)],
        [(0,27.5),(3,25),(24,2),(65,4.6),(90,2.2),(122,.6)],
        [(0,27),(1,.15),(82,0)]]
]
# 每组散点数量、中心高度、离散程度、零值点数量
CLOUDS = [
    [(116,36,17,65),(102,37,15,65),(64,46,21,55)],
    [(120,39,18,70),(89,40,18,70),(109,51,26,60)],
    [(140,60,21,40),(130,51,19,40),(55,59,24,35)],
    [(140,44,17,85),(117,40,16,85),(66,49,23,70)],
    [(44,58,22,55),(42,57,25,50),(47,52,22,55)],
    [(117,58,24,80),(102,62,21,90),(22,48,21,112)],
    [(111,55,19,52),(119,52,19,60),(95,50,21,56)],
    [(124,63,21,65),(75,55,25,79),(13,52,18,100)]
]
# 总体、左两组、右两组三组比较的文字中心、横线端点和显著性值
TESTS = [
    [(242,182,301,"< 0.001"),(188,171,231,"= 0.94"),(293,249,309,"< 0.001")],
    [(498,438,556,"< 0.001"),(444,424,484,"= 0.23"),(546,500,560,"< 0.001")],
    [(246,183,303,"< 0.001"),(187,168,229,"= 0.82"),(292,250,311,"< 0.001")],
    [(503,439,559,"< 0.001"),(444,422,482,"= 0.63"),(547,500,561,"< 0.001")],
    [(250,181,298,"= 0.0030"),(192,163,223,"= 0.014"),(288,248,308,"= 0.47")],
    [(504,440,559,"< 0.001"),(443,425,486,"= 0.77"),(548,500,560,"< 0.001")],
    [(252,183,302,"= 0.016"),(192,164,224,"= 0.071"),(284,243,303,"= 0.43")],
    [(503,438,557,"< 0.001"),(444,420,480,"= 0.33"),(546,498,558,"< 0.001")]
]


def main():
    width, height = 644, 1049
    fig = plt.figure(figsize=(width/120, height/120), dpi=240)
    rng = np.random.default_rng(8570)
    colors = _resolve_colors()

    def label(x, y, value, size, **kwargs):
        fig.text(x/width, 1-y/height, value, fontsize=size*.6,
                 ha="center", va="center", **kwargs)

    label(56, 51, "g", 36, fontfamily="DejaVu Sans", fontweight="bold")
    for i, (left,right,top,bottom,zero,scale,tick,centers) in enumerate(AXES):
        row = i//2
        title_y, long_y, short_y = [(86,128,160),(328,368.5,398.5),
                                    (565,607.5,636.5),(798,837,865)][row]
        label(centers[1], title_y, f"指标{i+1:02d}", 23.5, fontstyle="italic")
        if i%2 == 0:
            label(71, (top+bottom)/2, "指标信号\n相对水平", 25, rotation=90, linespacing=1.25)
        for j,(x,x0,x1,value) in enumerate(TESTS[i]):
            y = short_y if j else long_y
            label(x, y-15, "$P$ "+value, 21.4, math_fontfamily="dejavusans")
            fig.add_artist(plt.Line2D([x0/width,x1/width],[1-y/height]*2,
                                      transform=fig.transFigure, lw=.78, color="black",
                                      solid_capstyle="butt"))
        ax = fig.add_axes([left/width,1-bottom/height,(right-left)/width,(bottom-top)/height])
        ax.set_xlim(left,right)
        ax.set_ylim((zero-bottom)/scale,(zero-top)/scale)
        ax.set_xticks([])
        ax.set_yticks(range(tick+1))
        ax.tick_params(axis="y", labelsize=13, width=.8, length=2.8, pad=6.5)
        ax.spines[["top","right"]].set_visible(False)
        for side in ("bottom","left"):
            ax.spines[side].set_linewidth(.78)
        for x,profile,color,(n,mu,sigma,n0) in zip(centers,PROFILES[i],colors,CLOUDS[i]):
            h,half = np.transpose(profile)
            density = PchipInterpolator(h,half)
            grid = np.linspace(0,h[-1],320)
            offset = density(grid)
            ax.fill_betweenx(grid/scale, x-offset, x+offset, facecolor=color,
                             edgecolor="black", linewidth=.83, zorder=2)
            # 按轮廓留出间距，使两侧点群贴近分布边缘。
            v = rng.normal(mu,sigma,n*4)
            v = v[(v>mu*.4)&(v<h[-1])][:n]
            v[0] = h[-1]
            edge = density(v)+1.6
            side = rng.choice([-1,1],len(v))
            u = x+side*(edge+rng.random(len(v))**1.5*np.maximum(0,24-edge))
            ax.scatter(np.r_[u,x+rng.uniform(-24,24,n0)], np.r_[v,np.zeros(n0)]/scale,
                       color="black", linewidths=0, s=1.25, zorder=1)

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(12/width,12/height," ",fontsize=1,va="bottom")
    fig.text(1-12/width,1-12/height," ",fontsize=1,va="top",ha="right")
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.1, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

