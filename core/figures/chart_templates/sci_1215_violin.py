# -*- coding: utf-8 -*-
"""十三项指标在十二个簇中的分布。轮廓参数为据图估读值。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 每行对应一个指标，列为从左至右的簇。高度使用原图的相对显示单位。
HEIGHTS = [
    [21,20,17,14,18,17,20,23,14,16,20,15],
    [18,17,16,11,15,14,23,22,14,14,13,12],
    [17,19,19,14,19,15,20,23,19,16,16,13],
    [18,19,15,14,16,16,18,23,14,16,14,12],
    [20,20,19,15,18,17,21,23,18,19,15,12],
    [21,14,14,13,14,18,23,19,12,12,13,13],
    [14,15,11,10,12,22,23,20,11,13,9,15],
    [18,18,18,13,18,21,22,19,18,23,14,15],
    [18,16,16,12,18,18,21,17,15,22,11,13],
    [22,21,21,15,19,18,19,19,17,21,17,18],
    [19,23,19,14,17,17,17,20,15,17,19,15],
    [23,22,19,19,20,19,19,22,19,18,19,15],
    [17,22,21,13,18,21,17,16,18,15,22,18],
]
# (行, 列) 从 1 开始编号。参数为峰高位置、标准差、半宽。
PEAKS = {
    (1,8):(13.6,3.0,3.0), (3,8):(13.2,2.7,1.38),
    (4,8):(13.1,2.8,1.23), (5,8):(15.4,2.95,1.95),
    (6,6):(9.0,2.4,5.9), (6,7):(7.5,2.65,1.12),
    (7,7):(10.0,3.0,2.05), (8,10):(12.6,3.45,7.1),
    (9,7):(10.8,2.95,0.72), (9,10):(13.35,3.52,11.65),
    (10,3):(11.4,3.1,4.42), (11,2):(12.5,3.13,5.09),
    (12,1):(11.6,3.45,1.52), (12,4):(10.05,2.85,5.22),
    (13,6):(12.55,3.1,10.41),
}


def _resolve_colors():
    base = ["#ed6c65", "#f9a032", "#c2a52a", "#82b138", "#2eb662", "#1bbc91",
            "#20b6b4", "#22b5e8", "#799bda", "#ae82c1", "#dc72c2", "#ee639c"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06, .94, len(base)))
    return base


def profile(z, peak):
    # 零附近的窄峰与各簇独立的主峰叠加。
    width = 11.85 * np.exp(-.5 * (z / (.99 if peak else .22)) ** 2)
    if peak:
        mu, sigma, amp = peak
        width += amp * np.exp(-.5 * ((z - mu) / sigma) ** 2)
    return width


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(455/72, 639/72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0,455), ylim=(639,0))
    ax.set_axis_off()
    ax.text(40,47,"C",family="DejaVu Sans",weight="bold",size=18,va="center")
    for i, heights in enumerate(HEIGHTS, 1):
        y = 89.42 + (i-1)*42.265
        ax.plot([99.4,99.4,414.25],[y-23.7,y+.64,y+.64],color="black",lw=1)
        ax.text(69.3,y-11.4,f"指标{i:02d}",size=8.3,rotation=90,
                va="center",ha="center")
        step = {6:4,7:4,13:3}.get(i,2.5)
        gap = [10.7,12.0,10.95,10.76,11.35,12.9,12.22,12.17,10.58,10.49,10.66,13,13][i-1]
        for j in range(3 if i in (1,3,4,5,9,10,11) else 2):
            yt = y-.6-j*gap
            ax.plot([95.7,99.4],[yt,yt],color="black",lw=.88)
            label = f"{j*step:.1f}" if step == 2.5 else str(j*step)
            ax.text(92.7,yt,label,size=8.9,ha="right",va="center",family="DejaVu Sans")
        for k, h in enumerate(heights, 1):
            x = 114.68+(k-1)*25.826
            z = np.linspace(0,h,170)
            w = profile(z,PEAKS.get((i,k)))
            ax.fill_betweenx(y-z,x-w,x+w,facecolor=colors[k-1],
                             edgecolor="#292929",lw=1.05,joinstyle="round")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
