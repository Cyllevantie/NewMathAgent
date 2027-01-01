# -*- coding: utf-8 -*-
"""分组散点图。样本位置与参考线由图估读，重叠样本的数量仅作示意。"""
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


def colors():
    base = ["#345ca9", "#91c8c2", "#3887c8", "#008c4e", "#000000"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 5))
    return base


# 每个元组为（单位产出量，初始变化速率 × 1000）
samples = [
    [(0, .01), (.07,.03), (.13,.01), (.19,.02), (.23,.02), (.26,.02),
     (.27,1.03), (.64,2), (.93,0), (1.12,.01), (1.48,.64), (1.54,.33),
     (1.63,.04), (2.41,1.60), (2.87,.02), (2.91,.36)],
    [(.42,.02), (.56,2.7), (.61,.02), (.68,.10), (.91,.06), (1.14,0),
     (1.13,1.73), (1.63,2.75), (2.26,1.08), (2.59,.02), (5.28,.15)],
    [(.615,2.93), (.73,5.69), (.87,1.23), (.91,4.35), (1.28,2.51),
     (1.37,2.66), (1.41,4.05), (1.45,2.61), (1.66,1.43), (1.73,6.70),
     (2.15,4.63), (2.32,3.50), (2.41,3.82), (2.83,2.88)],
    [(.63,6.10), (.63,2.59), (.72,.14), (.71,.02), (1.24,10.22),
     (1.255,3.35), (1.48,2.58), (1.98,4.48), (2.21,2.58), (2.395,4.11),
     (2.51,.91), (2.575,2.81), (3.085,2.40), (3.395,4.89), (4.34,4.22),
     (4.86,2.72), (5.50,3.16), (5.875,4.61)],
    [(1.34,1.59)]
]


def main():
    w, h, scale = 894, 653, .6
    fig = plt.figure(figsize=(w/120, h/120))
    ax = fig.add_axes([180.3/w, (h-526.8)/h, 667.2/w, 445/h])
    ax.set(xlim=(0,7), ylim=(-.0001,.012))
    ax.spines[["right", "top"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(.8)
    ax.set_xticks(range(8))
    ticks = np.arange(0,13,2)/1000
    ax.set_yticks(ticks, ["0"] + [f"{v:.3f}" for v in ticks[1:]])
    ax.tick_params(length=5.2, width=.8, labelsize=14.8, pad=5)
    ax.tick_params(axis="y", pad=7)
    for label in ax.get_xticklabels()+ax.get_yticklabels():
        label.set_fontfamily("Arial")
    fig.text(39/w, 1-48/h, "c", fontfamily="Arial", fontsize=19, weight="bold",
             color="#242124", va="center")
    fig.text(514/w, 1-598/h, "单位产出量（毫克/升）", fontsize=14.3, ha="center", va="center")
    fig.text(63/w, 1-304/h, "初始速率（μM/s）", rotation=90, fontsize=13.5,
             ha="center", va="center")
    ref = dict(lw=1.35, color="#797d7f", linestyle=(0,(3.8,3.6)))
    ax.axvline(1.34, **ref)
    ax.axhline(.00159, **ref)
    palette = colors()
    point = dict(s=(17.3*scale)**2, linewidths=0, clip_on=False, zorder=4)
    for i in [3,2,1,0,4]:
        x,y = np.asarray(samples[i]).T
        ax.scatter(x, y/1000, color=palette[i], **point)
    labels = ["14 档，30%", "14 档，60%", "18 档，30%", "18 档，60%", "基准"]
    for y, name, color in zip([62.5,102.5,145.5,187,226.5], labels, palette):
        ax.scatter([712/w], [1-y/h], transform=fig.transFigure, color=color, **point)
        fig.text(733/w, 1-y/h, name, fontsize=13.4, va="center")
    for i,(x,y) in enumerate([(357,266),(311,137),(751,342),(693,509)],1):
        fig.add_artist(plt.Line2D([x/w, (x+17)/w], [1-y/h, 1-(y-14.5)/h],
                       transform=fig.transFigure, color="#272325", lw=.9))
        fig.text((x+19)/w, 1-(y-26)/h, f"D{i}", fontsize=14, va="center",
                 color="#272325", fontfamily="Arial")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(12/w, 12/h, " ", fontsize=1, va="bottom")
    fig.text(1-12/w, 1-12/h, " ", fontsize=1, ha="right", va="top")
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()

