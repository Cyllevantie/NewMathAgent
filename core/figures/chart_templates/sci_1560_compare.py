# -*- coding: utf-8 -*-
"""各区域五项空气质量指标的变化率及 95% 置信区间。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FormatStrFormatter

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

# 按各分面纵轴读出的近似百分数。每组三元组为下限、估计值、上限。
PANELS = [
    ("总体", (-0.0948, 2.0697), (0, 2, 0.5),
     [(1.5616, 1.7682, 1.9749), (1.0758, 1.2463, 1.4188), (0.9203, 1.0716, 1.2228), (0.6562, 0.7818, 0.9097), (0.2748, 0.3579, 0.4389)]),
    ("美国", (-0.0599, 1.3072), (0, 1.2, 0.4),
     [(0.6136, 0.9298, 1.2473), (0.3337, 0.6230, 0.9136), (0.4131, 0.6768, 0.9432), (0.2745, 0.5880, 0.9029), (0.1090, 0.3633, 0.6176)]),
    ("中国大陆", (-0.1423, 3.1058), (0, 3, 1),
     [(2.3178, 2.6407, 2.9636), (1.7967, 2.0716, 2.3497), (1.7679, 2.0748, 2.3849), (0.8792, 1.0742, 1.2724), (1.7391, 2.0301, 2.3242)]),
    ("加拿大", (-0.0795, 1.7374), (0, 1.5, 0.5),
     [(0.6688, 1.1624, 1.6577), (0.2504, 0.6563, 1.0640), (0.1681, 0.4614, 0.7582), (0.0554, 0.4363, 0.8190), (0.0322, 0.1288, 0.2271)]),
    ("墨西哥", (-1.0559, 2.9253), (-1, 2, 1),
     [(-0.4585, 1.0188, 2.5196), (-0.4624, 0.7210, 1.9201), (-0.8817, 0.9169, 2.7508), (0.3213, 0.7719, 1.2226), (-0.5016, 0.9248, 2.3746)]),
    ("德国", (-0.1823, 3.0411), (0, 3, 1),
     [(0.3966, 1.6402, 2.8997), (0.5679, 1.1992, 1.8369), (-0.0412, 1.1072, 2.2684), (0.0412, 1.2310, 2.4365), (0.0000, 0.2411, 0.4854)]),
    ("瑞士", (-4.5598, 7.1859), (-2.5, 5, 2.5),
     [(-4.0462, 1.1676, 6.6705), (-1.1908, 1.6416, 4.5665), (-0.7168, 1.6763, 4.1387), (-1.2254, 1.4451, 4.1850), (-0.5202, 0.2312, 0.9942)]),
    ("西班牙", (-2.3923, 2.4320), (-2, 2, 1),
     [(-0.2821, 0.9620, 2.2203), (-2.1814, -0.4198, 1.3799), (0.1548, 1.1377, 2.1301), (-1.0988, 0.0313, 1.1757), (-0.9943, -0.1966, 0.6106)]),
    ("日本", (-0.0772, 1.6891), (0, 1.5, 0.5),
     [(0.7580, 1.1839, 1.6116), (0.6224, 1.0188, 1.4169), (0.5094, 0.8536, 1.2013), (0.3390, 0.6293, 0.9197), (0.1321, 0.2643, 0.3981)]),
    ("中国台湾", (-1.2504, 2.2458), (-1, 2, 1),
     [(-0.2409, 0.9188, 2.0922), (-0.5231, 0.4508, 1.4350), (-0.8156, 0.2650, 1.3593), (-0.7983, 0.1273, 1.0668), (-1.0977, 0.1376, 1.3868)]),
    ("澳大利亚", (-1.7902, 3.6722), (-1, 3, 1),
     [(0.9484, 2.0828, 3.2280), (0.6742, 1.5344, 2.4000), (0.3301, 1.0398, 1.7495), (0.4215, 1.1634, 1.9054), (-1.5516, 0.9108, 3.4323)]),
    ("爱沙尼亚", (-19.9576, 15.3447), (-20, 10, 10),
     [(-18.4156, -3.6484, 13.7943), (-2.3975, 1.4593, 5.4552), (-4.3085, 0.4170, 5.3857), (-12.8562, -2.7450, 8.5476), (-3.8916, 2.8839, 10.1807)]),
    ("葡萄牙", (-1.9574, 3.0426), (-1, 3, 1),
     [(0.9035, 1.8583, 2.8228), (-0.0118, 0.8051, 1.6270), (-1.7392, 0.0768, 1.9321), (-0.8091, -0.0561, 0.7018), (-0.5482, 0.3474, 1.2530)]),
]
LABELS = ["多污染物空气健康指数", "单污染物空气健康指数",
          "美国空气质量指数", "中国空气质量指数", "欧盟空气质量指数"]


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 5))
    return ["#fb8500", "#ffb703", "#023047", "#219ebc", "#8ecae6"]


def main():
    w, h = 2917, 3075
    fig = plt.figure(figsize=(w/240, h/240), dpi=240)
    palette = colors()
    for i, (name, limits, ticks, intervals) in enumerate(PANELS):
        row, col = divmod(i, 3)
        left = [198.3, 1134.1, 2085.2][col]
        top = 96.75 + 613.48 * row
        ax = fig.add_axes([left/w, 1-(top+508)/h, 822.2/w, 508/h])
        ax.set_xlim(-.6, 4.6)
        start, end, step = ticks
        ax.set_yticks(np.arange(start, end+.01, step))
        ax.yaxis.set_major_formatter(FormatStrFormatter("%.1f" if step % 1 else "%.0f"))
        ax.set_ylim(*limits)
        ax.set_xticks(range(5) if i >= 10 else [])
        ax.tick_params(labelbottom=False, width=1.24, length=3.5, pad=2.6,
                       labelsize=15.1, labelcolor="#4d4d4d")
        for tick in ax.get_yticklabels():
            tick.set_family(["Arial", "DejaVu Sans"])
        for spine in ax.spines.values():
            spine.set_linewidth(.63)
        ax.add_patch(Rectangle((0, 1), 1, 83/508, transform=ax.transAxes,
                               clip_on=False, color="#d9d9d9", lw=0))
        ax.text(.5, 1+41.5/508, name, transform=ax.transAxes,
                ha="center", va="center", fontsize=14, weight="bold")
        for x, ((lo, mid, hi), color) in enumerate(zip(intervals, palette)):
            ax.errorbar(x, mid, yerr=[[mid-lo], [hi-mid]], color=color, fmt="o",
                        ms=11.7, mew=0, lw=1.25)
            ax.hlines([lo, hi], x-.101, x+.101, color=color, lw=1.25)
        ax.axhline(0, color="black", lw=1.25, ls=(0, (4, 4)), zorder=4)
    fig.text(36/w, 1-1578/h, "变化率（%，95% 置信区间）", rotation=90,
             ha="center", va="center", fontsize=15, weight="bold")
    for j, (label, color) in enumerate(zip(LABELS, palette)):
        y = 1-(2641+71.8*j)/h
        fig.add_artist(Line2D([1363/w, 1392/w, 1421/w], [y]*3, transform=fig.transFigure,
                              color=color, lw=1.25, marker="o", markevery=[1], ms=12.4, mew=0))
        fig.text(1451/w, y, label, ha="left", va="center", fontsize=14)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
