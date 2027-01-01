# -*- coding: utf-8 -*-
"""双工况评分散点图。点位为视觉估读，灰色总体以固定随机种子模拟。"""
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in (0, 3, 1)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.9, .15, .55])
    return "#ff0000", "#0000ff", "#a2a2a2"


# 按原始版芯坐标记录高亮点，便于微调注释位置。
HIGH = [
    (810,88),(807,152),(803,180),(788,198),(806,197),(847,193),
    (859,205),(854,216),(891,162),(900,162),(890,178),(903,178),
    (906,180),(920,181),(895,204),(953,204),(1063,184),(1033,218),
    (749,186),(714,197),(672,237),(687,244),(712,255),(687,266),
    (665,255),(659,266),(639,276),(630,282),(666,305),(609,252),
    (602,268),(583,268),(570,279),(586,283),(599,291),(607,286)
]
LOW = [
    (174,449),(307,409),(331,409),(333,416),(339,403),(349,381),
    (359,394),(356,408),(392,394),(410,376),(414,391),(421,379),(480,363)
]
OUTLIERS = [
    (265,395),(274,438),(300,426),(311,366),(326,387),(349,422),
    (357,431),(369,425),(387,290),(403,325),(465,298),(506,265),
    (569,228),(551,386),(581,380),(617,358),(645,355),(648,343),
    (675,319),(726,302),(738,301),(757,283),(778,286),(794,277),
    (780,155),(782,163),(821,167),(851,153),(902,147),(972,152),
    (839,294),(865,259),(828,228),(868,205),(837,215),(810,209)
]


def background():
    rng = np.random.default_rng(8740)
    x = rng.normal(540, 85, 4300)
    y = 351 - .43 * (x - 487) + rng.normal(size=x.size) * np.clip(21 + .061*(x-490), 14, 35)
    keep = ((x > 302) & (x < 855) & (y < 425) & (y > 174)
            & (y > 304 - .48*(x-487)) & (y < 389 - .31*(x-487)))
    return np.vstack([np.column_stack((x[keep], y[keep])), OUTLIERS])


def draw():
    red, blue, grey = _resolve_colors()
    fig = plt.figure(figsize=(1157/144, 607/144), dpi=144)
    ax = fig.add_axes([129.5/1157, 140.5/607, 977.5/1157, 396/607])
    ax.set(xlim=(129.5,1107), ylim=(466.5,70.5))
    ax.set_xticks([142,318.5,487.5,670.5,846.5,1023], ["−2","−1","0","1","2","3"])
    ax.set_yticks([417.5,353.5,289.5,225.5,161.5,97.5], ["−1","0","1","2","3","4"])
    for spine in ax.spines.values():
        spine.set_linewidth(1.2)
    ax.tick_params(length=5.7, width=1.15, pad=4, labelsize=11)
    ax.tick_params(axis="y", direction="in", pad=6)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontfamily("Arial")
    ax.axhline(353.5, color="black", lw=1.1, zorder=0)
    ax.axvline(487.5, color="black", lw=1.1, zorder=0)
    for points, color, diameter in [(background(),grey,12.2),(HIGH,red,15),(LOW,blue,15)]:
        ax.scatter(*np.asarray(points).T, s=(diameter/2)**2, color=color, edgecolors="none")

    def annotate(coords, start, color):
        for number, (x,y,size) in enumerate(coords, start):
            ax.text(x,y,f"指标{number:02d}", fontsize=size/2, color=color,
                    va="center", ha="center", style="italic")

    annotate([(874,88,26),(812,131,20),(886,134,19),(949,147,19),
              (1065,160,26),(850,172,18),(970,179,23),(718,169,20),
              (680,191,20),(994,206,18),(930,224,22),(1066,239,23),
              (861,242,19),(731,228,25),(621,220,20),(546,243,25),
              (757,267,20),(716,319,20)], 1, red)
    annotate([(330,351,22),(298,377,23),(265,406,19),(185,426,25),
              (330,438,18),(401,435,23),(420,356,19),(507,340,19),
              (464,385,18),(451,410,19)], 19, blue)
    ax.plot([629,670],[233,238], lw=.85, color=red)
    ax.plot([439,415],[402,398], lw=.75, color=blue)
    fig.text(57/1157, 1-55/607, "e", fontfamily="DejaVu Sans",
             fontsize=15.5, weight="bold", va="center", ha="center")
    ax.set_xlabel(r"工况（强度$_{50}$）/基准（$\beta$ 评分）", fontsize=13, labelpad=8)
    ax.set_ylabel(r"工况（强度$_{80}$）/基准（$\beta$ 评分）", fontsize=13, labelpad=5)
    fig.text(0, 0, " ", fontsize=1, ha="left", va="bottom")
    fig.text(1, 1, " ", fontsize=1, ha="right", va="top")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

