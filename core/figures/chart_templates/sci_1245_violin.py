# -*- coding: utf-8 -*-
"""六组信号强度分布。密度轮廓与横线位置由参考图估读，不代表原始观测。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#377EB8", "#FFCCCC", "#FF8888", "#CC3333", "#D3D3D3", "#AAAAAA"]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    cmap = plt.get_cmap(name or "coolwarm")
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(6)]
    return cmap(np.linspace(.12, .88, 6)) if name else base


# 每组为横线强度、轮廓强度节点和对应的相对半宽（峰宽约 49）。
profiles = [
    (600, [150,180,225,300,360,385,420,495,530,565,600,635,695,750,835,900,990,1110,1250,1613],
     [0,1,3.5,2.1,3.3,5,11,31,41.8,48.5,47.5,43,31,20,9,4.7,1.6,.65,.12,0]),
    (442, [151,178,201,228,265,302,325,356,390,413,442,470,510,568,625,715,810,950,1364],
     [0,1,3,2,3,6,12,25,41,48.5,47,40,30,15,6,1.6,.55,.1,0]),
    (435, [155,180,208,230,258,285,311,337,369,389,409,435,462,500,558,605,650,735,800,980,1218],
     [0,1,2.3,1.6,1.7,4,10,23,38,45,48.5,46,40,28,13,7,3.6,1,.6,.1,0]),
    (411, [155,178,207,245,280,306,330,370,396,411,439,462,505,566,630,710,777,957],
     [0,.7,2.2,2,4,9,23,45,48.5,46,38,29,16,6.5,2.2,.8,.3,0]),
    (232, [148,165,188,205,217,232,254,285,323,355,389,437,555],
     [0,5,34,46,48.5,44,32,14,5,2,.7,.3,0]),
    (160, [148,154,158,160,162,165,171,178,199],
     [0,3,37,48.5,46,21,5,.4,0]),
]


def main():
    fig = plt.figure(figsize=(928/120, 787/120))
    ax = fig.add_axes([217/928,185/787,668/928,560/787])
    ax.set(xlim=(-.59,5.59), ylim=(80,1670), xticks=range(6), yticks=[400,800,1200,1600])
    ink = "#333333"
    for spine in ax.spines.values():
        spine.set(color=ink, linewidth=1.2)
    ax.tick_params(colors=ink, labelcolor="#4D4D4D", length=5.7, width=2.4, pad=3.2, labelsize=24.5)
    ax.tick_params(axis="x", length=7.5)
    ax.set_xticklabels(["对照","1","2","4","处理","空白"])
    for i, label in enumerate(ax.get_xticklabels()):
        label.set_fontfamily("Arial" if i in (1,2,3) else "sans-serif")
        if i in (0,4,5):
            label.set(rotation=46, fontsize=21, ha="center")
            label.set_x(i)
    for t in ax.get_yticklabels():
        t.set_fontfamily("Arial")
    ax.set_ylabel("信号强度（任意单位）", fontsize=24, labelpad=10)

    for i, ((mark, levels, widths), color) in enumerate(zip(profiles, _resolve_colors())):
        density = PchipInterpolator(levels, np.array(widths)/108.1)
        values = np.linspace(levels[0], levels[-1], 800)
        half = density(values)
        ax.fill_betweenx(values, i-half, i+half, facecolor=color, edgecolor=ink,
                         linewidth=2.4, joinstyle="round")
        ax.hlines(mark, i-density(mark), i+density(mark), color=ink, linewidth=2.4)

    ax.plot([.93,3.04],[-.149,-.147], transform=ax.get_xaxis_transform(),
            lw=3.8, color="#231F20", clip_on=False, solid_capstyle="butt")
    ax.text(2,-.21,"处理时长（小时）", transform=ax.get_xaxis_transform(),
            ha="center", va="center", fontsize=21, color="#4D4D4D")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(.011, .014, " ", fontsize=1)
    fig.text(.989, .986, " ", fontsize=1)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

