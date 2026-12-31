# -*- coding: utf-8 -*-
"""两轮调查中各组的平均复合指数。分布及误差线据图估读。"""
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#9999CC", "#9999FF", "#CC99CC", "#FF9999", "#CC9999"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 5))
    return base


# 样本数、均值、括号内标注、误差半长、核带宽、各离散取值处估读的峰宽权重
WAVES = [
    [(745, .218, "基准", .025, .0496, [44.6,39.5,29.6,9.6,1.25,1.1]),
     (2538,.204,"0.21",.013,.0380, [63.7,47.7,34,13.7,1.7,.24]),
     (5531,.224,"0.6",.009,.0332, [64.6,56.5,40.8,17,2.8,.65]),
     (2505,.213,"0.68",.013,.0385, [57.2,53,34,13.2,1.9,.3]),
     (546,.222,"0.84",.026,.0537, [43.3,28.2,32.4,7.2,1.95,.45])],
    [(289,.225,"基准",.035,.0651, [49.2,40,31.1,13.1,1.7,1.1]),
     (853,.219,"0.79",.022,.0530, [64.7,51.5,42.2,15.5,2.8]),
     (1802,.263,"0.04",.015,.0465, [59.2,57.2,47.2,23.5,8.4,.24]),
     (872,.233,"0.71",.027,.0517, [64.7,43.8,41.5,15.1,6.25,.47]),
     (224,.305,"0.01",.050,.0750, [31.8,33.8,26.2,15.6,9.1,2.2])]
]
GROUPS = ["非常开放", "开放", "中间型", "保守", "非常\n保守"]
W, H = 1732, 672
UNIT = .36


def draw_panel(fig, left, wave, records, colors):
    ax = fig.add_axes([left/W, (H-565)/H, 745/W, 525/H])
    ax.set_xlim(-.6, 4.6)
    ax.set_ylim((486.4-565)/422.8, (486.4-40)/422.8)
    ax.set_xticks(range(5), labels=[""]*5)
    ax.set_yticks(np.arange(6)/5, labels=["0","0.2","0.4","0.6","0.8","1.0"])
    ax.tick_params(length=9.7*UNIT, width=1.2*UNIT, pad=11*UNIT, labelsize=23*UNIT)
    for spine in ax.spines.values():
        spine.set_linewidth(1.2*UNIT)
    ax.set_ylabel("各组样本的平均复合指数", fontsize=25*UNIT, labelpad=13*UNIT)
    ax.set_title(f"第 {wave} 轮调查的复合指数", loc="left", fontsize=26*UNIT, pad=18*UNIT)

    for i, (count, mean, label, error, bandwidth, weights) in enumerate(records):
        levels = np.arange(len(weights)) / 5
        y = np.linspace(0, levels[-1], 501)
        kernels = np.exp(-.5*((y[:, None]-levels)/bandwidth)**2)
        width = (kernels @ weights) / (745 / 5.2)
        ax.fill_betweenx(y, i-width, i+width, facecolor=colors[i],
                         edgecolor="#323232", linewidth=.55*UNIT)
        for level in (0, .2, .4):
            ax.hlines(level, i-.201, i+.201, color="white", lw=1.3*UNIT, zorder=2)
        ax.errorbar(i, mean, yerr=error, fmt="o", ms=11.3*UNIT, mew=0,
                    color="black", elinewidth=2.2*UNIT, zorder=3)

        def label_at(row, text, size, **kwargs):
            ax.text(i, (486.4-row)/422.8, text, ha="center", va="center",
                    clip_on=False, fontsize=size*UNIT, **kwargs)

        label_at(507, f"{mean:.3f}", 26)
        label_at(541, f"({label})", 25)
        label_at(615 if i==4 else 602, GROUPS[i], 22, linespacing=1.08)
        label_at(659 if i==4 else 634, f"(共 {count:,} 项)", 21)


def main():
    fig = plt.figure(figsize=(W*UNIT*1.033/72, H*UNIT/72), dpi=120)
    colors = _resolve_colors()
    for j, items in enumerate(WAVES):
        draw_panel(fig, 97.5+889.3*j, j+4, items, colors)
    fig.patch.set_in_layout(True)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", bbox_extra_artists=[fig.patch, *fig.axes],
                pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

