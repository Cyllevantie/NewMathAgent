# -*- coding: utf-8 -*-
"""两种模式下的窗口尺度与信号变化。气泡等级按图例估读。"""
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


def _resolve_colors():
    colors = ["#BC3D2A", "#808080"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(2)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(0.45), cmap(0.85)]
    return colors


# 行对应窗口，列对应两组观测。0 为不显著，1 和 2 为两档显著性。
WINDOWS = [0.5, 1, 2, 5]
LEVELS = np.array([
    [[2, 2], [2, 2], [2, 2], [2, 2]],
    [[2, 2], [2, 2], [2, 2], [0, 1]],
])
DIAMETERS = np.array([6.8, 26.2, 36.0])


def main():
    red, grey = _resolve_colors()
    unit = 72 / 120
    fig = plt.figure(figsize=(722 / 120, 379 / 120))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 722), ylim=(379, 0))
    ax.axis("off")

    def label(x, y, string, size=22, ha="left", **kw):
        ax.text(x, y, string, va="center", ha=ha, fontsize=size * unit, **kw)

    def dot(x, y, d, color):
        ax.scatter(x, y, s=(d * unit)**2, c=color, edgecolors="none")

    label(39, 47, "e", 33, fontweight="bold", fontfamily="DejaVu Sans")
    label(52, 212, "中心点 ± 窗口（千单位）", 21, "center", rotation=90)
    rows = np.linspace(128, 296.7, 4)
    for y, w in zip(rows, WINDOWS):
        label(120, y, str(w), 25, "right", fontfamily="DejaVu Sans")
        ax.plot([129.6, 137.1], [y, y], color="black", lw=1.3 * unit, solid_capstyle="butt")

    for index, (left, heading) in enumerate([(137.1, "模式甲"), (298.7, "模式乙")]):
        ax.add_patch(plt.Rectangle((left, 94.4), 152.5, 236, fill=False, lw=1.3 * unit))
        label(left + 76.25, 74, heading, 22, "center")
        for j, x in enumerate([left + 41.65, left + 110.9]):
            ax.plot([x, x], [330.4, 339], color="black", lw=1.3 * unit, solid_capstyle="butt")
            levels = LEVELS[index, :, j]
            dot(np.full(4, x), rows, DIAMETERS[levels], [red if k else grey for k in levels])

    label(469, 74, "有干预与无干预")
    label(469, 104, "对比")
    label(469, 140, "变化方向")
    dot(481.3, 173, 8.5, red)
    label(511.5, 172, "升高")
    label(469, 207, "$P$ 值", 24)
    for y, d, txt in zip([237.8, 272, 309.3], DIAMETERS,
                         ["不显著", r"$0.01 < P < 0.05$", r"$\leq 0.01$"]):
        dot(481.3, y, d, "black")
        label(511.5, y, txt, 22 if y < 240 else 26)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
