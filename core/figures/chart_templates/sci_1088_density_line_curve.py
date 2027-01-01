# -*- coding: utf-8 -*-
"""双组密度分布。曲线由参考图估读，非原始观测数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as Curve
from matplotlib.patches import PathPatch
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


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.75), cmap(.15)
    return "#FA9328", "#241F21"


def density(ax, knots, color, fill, alpha):
    # 三次贝塞尔控制点采用原图坐标，映射至横轴的 0 至 5。
    points = np.array(knots, dtype=float)
    points[:, 0] = (points[:, 0] - 82) / 56.1
    points[:, 1] = 335 - points[:, 1]
    path = Curve(points, [Curve.MOVETO] + [Curve.CURVE4] * (len(points) - 1))
    ax.add_patch(PathPatch(path, facecolor=fill, alpha=alpha, edgecolor="none"))
    ax.add_patch(PathPatch(path, facecolor="none", edgecolor=color, lw=4.2,
                           joinstyle="round", capstyle="round"))


def main():
    fig = plt.figure(figsize=(408/72, 413/72))
    ax = fig.add_axes([82/408, 78/413, 280.5/408, 219/413])
    ink = "#241F21"
    test, control = _resolve_colors()
    ax.set(xlim=(0, 5), ylim=(0, 219), xticks=range(6), yticks=[])
    ax.tick_params(axis="x", colors=ink, length=9.5, width=1.3, pad=5,
                   labelsize=22.5)
    for spine in ax.spines.values():
        spine.set(color=ink, linewidth=1.35)
    ax.set_ylabel("初 始 阶 段", fontsize=25, color=ink, labelpad=7)
    fig.text(40/408, 1-60/413, "g", size=36, weight="heavy",
             fontfamily="DejaVu Sans", color=ink)
    density(ax, [
        (96,335), (112,335),(116,334),(120,323),
        (131,300),(129,250),(139,207),
        (143,185),(145,159),(151,160),
        (158,161),(161,191),(173,202),
        (181,209),(190,211),(197,224),
        (206,240),(209,255),(222,274),
        (234,291),(241,309),(253,315),
        (268,321),(282,328),(292,331),
        (306,334),(311,331),(327,334),
        (338,335),(351,335),(363,335)
    ], test, test, .30)
    density(ax, [
        (92,335), (100,335),(101,330),(104,315),
        (111,273),(112,163),(119,160),
        (123,159),(125,190),(133,203),
        (136,208),(140,210),(143,219),
        (148,234),(152,256),(158,271),
        (166,291),(169,311),(178,317),
        (184,322),(192,327),(197,331),
        (201,334),(206,331),(215,334),
        (228,336),(234,334),(248,335),
        (270,336),(290,334),(308,335)
    ], control, "#B4ABA3" if control == ink else control, .35)
    for x, color in [(132.7, control), (174.3, test)]:
        ax.axvline((x-82)/56.1, color=color, lw=2.25, ls=(0, (3.8, 3.6)))
    for y, color, label, style in [
        (129.6, test, "实验数据", "-"),
        (158.4, control, "基准组数据", "-"),
        (186.0, ink, "中位数", (0, (.45, .49)))
    ]:
        ax.plot([(201-82)/56.1, (225-82)/56.1], [335-y]*2, lw=4.2,
                color=color, ls=style, solid_capstyle="butt", dash_capstyle="butt")
        ax.text((235-82)/56.1, 334-y, label, fontsize=20.5, va="center", color=ink)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(.005, .005, " ", fontsize=1)
    fig.text(.995, .995, " ", fontsize=1)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0,
                facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

