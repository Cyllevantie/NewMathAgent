# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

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


def colors():
    base = ["#000000", "#6D6E70", "#E57221", "#1574BC"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 4))
    return base


# 由图估读的三次观测及纵向避让偏移。显著性符号按原图保留。
groups = [
    (0, [.894, .952, 1.098], [4, -3, 0]),
    (1, [.271, .312, .363], [4, -3, 0]),
    (1, [.169, .214, .253], [4, -3, 0]),
    (2, [.251, .262, .333], [4, -4, 0]),
    (2, [.318, .403, .543], [4, -3, 0]),
    (2, [.315, .370, .429], [4, -4, 4]),
    (2, [.388, .413, .484], [4, -4, 0]),
    (2, [.216, .328, .350], [0, -4, 4]),
    (2, [.335, .397, .424], [4, -4, 0]),
    (2, [.166, .206, .340], [4, -4, 0]),
    (3, [1.045, 1.085, 1.197], [4, -3, 0]),
    (3, [1.722, 2.118, 2.398], [0, 0, 0]),
    (3, [.804, .870, .950], [4, -3, 4]),
    (0, [1.373, 1.448, 1.571], [4, -3, 0]),
]


def draw():
    fig = plt.figure(figsize=(520/72, 682/72))
    page = fig.add_axes([0, 0, 1, 1], xlim=(0, 520), ylim=(682, 0))
    page.axis("off")

    def label(x, y, word, size=22, align="center", **kw):
        page.text(x, y, word, ha=align, va="center", fontsize=size, **kw)

    def line(x, y, w=1.25, **kw):
        page.plot(
            x, y, lw=w, solid_capstyle="butt", color=kw.pop("ink", "black"), **kw)

    label(49, 46, "c", 31, fontfamily="Arial", weight="bold")
    label(204, 63, "敏感效应")
    label(359, 63, "保护效应")
    for tip, end, sign in [(165.5, 244, 1), (397, 318, -1)]:
        gray = "#808184"
        line([end, tip+10*sign], [86.5]*2, 2.3, ink=gray, ls=(0, (2.4, 2.3)))
        page.add_patch(Polygon([(tip, 86.5), (tip+15*sign, 80.5),
                                (tip+12*sign, 86.5), (tip+15*sign, 92.5)],
                               color=gray, lw=0))
    label(101, 101, "分组")
    line([80, 148], [118]*2)
    left, right, bottom = 163.7, 440, 530.9

    def x(value):
        return left + (right-left)*np.asarray(value)/2.5

    line([left, left, right], [116, bottom, bottom])
    for t in np.arange(0, 2.51, .5):
        line([x(t)]*2, [bottom, bottom+10])
        label(x(t), 562, f"{t:.1f}" if t else "0", 25, fontfamily="Arial")
    line([x(1)]*2, [bottom, 111.5], 2.2, ls=(0, (4, 4)))
    pal = colors()
    for i, (k, values, dy) in enumerate(groups):
        y = 137.6 + i*28.8
        label(140, y-1, "对照组" if not i else f"指标{i:02d}", 21.5, "right")
        line([left-10, left], [y]*2)
        line([x(np.mean(values))]*2, [y-12, y+12], 4.1)
        page.scatter(x(values), y+np.asarray(dy), s=146, color=pal[k], lw=0, zorder=4)

    line([233.6]*2, [159.5, 405.6])
    for xx, yy, s in [(236, 282, "***"), (438, 463, "***"), (349, 521, "**")]:
        label(xx, yy, s, 31, "left", fontfamily="Arial")
    label(305, 424, "不显著", 18, "left")
    label(283, 483, "不显著", 18, "left")
    label(298, 599, "各指标相对于对照组的竞争指数", 22)
    label(301, 629, "（工况甲 / 工况乙）", 22)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)
