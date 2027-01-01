# -*- coding: utf-8 -*-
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.25, 0.55, 0.85])
    return ["#A1A1A4", "#F8E3E3", "#FC93AD"]


# 依次为对照、6 小时、24 小时的估读峰形，横向位置和相对高度均可调整。
profiles = [
    (171.5, [(71,5),(77,3.5),(88,5),(99,8),(106,9),(114,16),(118,15),
             (122,18),(126,16),(132,29),(137,26),(141,31),(144,34),(151,44),
             (156,34),(162,57),(165,55),(169,59),(174,47),(179,54),(184,46),
             (187,47),(191,43),(195,52),(199,51),(205,60),(208,58),(211,61),
             (216,49),(219,48),(223,31),(226,16),(230,9),(237,5),(248,0)]),
    (223.5, [(71,0),(111,0),(125,1),(137,3),(146,8),(153,18),(160,30),
             (164,26),(169,30),(173,28),(179,36),(184,30),(188,36),(191,37),
             (194,45),(198,36),(203,49),(207,65),(213,46),(217,37),(221,31),
             (226,16),(232,12),(235,8),(247,0)]),
    (274.5, [(71,0),(120,0),(132,1),(140,4),(146,6),(151,9),(155,11),
             (161,19),(168,17),(179,24),(183,22),(188,24),(191,23),(194,37),
             (197,39),(202,59),(206,53),(211,72),(215,64),(221,44),(227,15),
             (232,6),(239,2),(248,0)])
]


def main():
    fig = plt.figure(figsize=(305/72, 372/72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 305), ylim=(372, 0))
    ax.set_axis_off()

    def line(x, y, width=1, **kw):
        ax.plot(x, y, color="black", lw=width, solid_capstyle="butt", **kw)

    for (baseline, knots), color in zip(profiles, _resolve_colors()):
        xp, heights = np.asarray(knots).T
        x = np.linspace(xp[0], xp[-1], 750)
        y = baseline - PchipInterpolator(xp, heights)(x)
        ax.fill_between(x, baseline, y, color=color, linewidth=0)
        line(x, y, 1.05)
        line([248, 254], [baseline]*2, 0.85)

    line([71, 71, 254], [50.5, 274.5, 274.5], 2.25)
    for x in [191, 248]:
        line([x, x-0.6], [84, 274.5], 2.35, ls=(0, (1.8, 1.85)), dash_capstyle="round")
        line([x, x], [80.5, 90.5], 2.15)
    line([191, 248], [85.5, 85.5], 2.15)

    for x in [73, 77, 79, 81, 84, 87, 90, 93, 96, 99, 113, 120, 124, 127, 130, 133, 135, 138, 140]:
        line([x, x], [275, 281 if x == 99 else 278], 0.65)
    ticks = [75, 141.5, 177.5, 211.5, 247]
    for start, end in zip(ticks[1:], ticks[2:]):
        for x in start + (end-start)*np.log10(np.arange(2,10)):
            line([x, x], [275, 278], 0.65)
    for x, center, label in zip(ticks, [75,142,180,214,249], ["0","10⁴","10⁵","10⁶","10⁷"]):
        line([x, x], [275, 281], 0.9)
        ax.text(center, 294, label, family="DejaVu Sans", fontsize=19.2, ha="center", va="center")
    ax.text(37, 52, "l", fontsize=32, weight="bold", family="DejaVu Sans", va="center")
    for x, y, label in [(77,64,"对照组"),(74,184,"6 小时"),(74,236,"24 小时")]:
        ax.text(x, y, label, fontsize=18.7, va="center")
    ax.text(215, 66, "信号", ha="center", va="center", fontsize=18.5)
    line([235, 243], [63, 63], 1.1)
    line([239, 239], [59, 67], 1.1)
    ax.text(166, 320, "检测通道信号强度", ha="center", va="center", fontsize=19.5)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

