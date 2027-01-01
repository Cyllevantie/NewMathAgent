# -*- coding: utf-8 -*-
"""两种工况下的模型对比。数值取自柱内标签，误差半宽按原图刻度估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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
plt.rcParams["savefig.pad_inches"] = 0.0
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.2, .9, 4))
    return ["#ADDEAF", "#DDAF72", "#8DABD1", "#DF777E"]


def draw():
    w, h = 3069, 1159
    fig = plt.figure(figsize=(w/240, h/240), dpi=240)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()
    pal = colors()
    ink = "#262626"

    def label(x, y, text, size=11.4, color=ink, **kwargs):
        ax.text(x, y, text, fontsize=size, ha="center", va="center",
                color=color, zorder=5, **kwargs)

    def block(x, y, width, height, model, legend=False):
        striped = model == 4
        box = Rectangle((x-width/2, y), width, height, facecolor=pal[min(model, 3)],
                        edgecolor="none" if legend and not striped else "black",
                        linewidth=1.28)
        ax.add_patch(box)
        if striped:
            for start in np.arange(17, height + width, 32.7):
                line, = ax.plot([x-width/2, x+width/2], [y+start, y+start-width],
                                color="black", lw=1.6)
                line.set_clip_path(box)

    baseline = 984.5
    scale = 2393
    groups = [
        (295.8, [.710, .751, .701, .761], [.0576, .0253, .0279, .0321]),
        (884.3, [.649, .649, .595, .668, .743], [.0710, .0700, .0736, .0725, .0622]),
        (1734.4, [.743, .700, .731, .751], [.0199, .0552, .0364, .0369]),
        (2322.8, [.614, .569, .590, .662, .759], [.0766, .0752, .0712, .0687, .0602]),
    ]
    for first, means, errors in groups:
        for i, (auc, err) in enumerate(zip(means, errors)):
            x = first + [0, 130.8, 261.5, 392.3, 588.5][i]
            height = (auc-.5)*scale
            top = baseline-height
            block(x, top, 98, height, i)
            low, high = top-err*scale, top+err*scale
            ax.plot([x, x], [low, min(high, baseline)], lw=1.68, color="black")
            for end in (low, high):
                if end < baseline:
                    ax.plot([x-16.4, x+16.4], [end, end], lw=1.68,
                            solid_capstyle="butt", color="black")
            label(x-3, 900, f"{auc:.3f}", color="white", family="DejaVu Sans",
                  rotation=90, weight="bold")

    ax.plot([214, 214, 2993], [171, baseline, baseline], color="#CCCCCC",
            lw=1.65, solid_capstyle="butt", zorder=4)
    for tick in (.5, .6, .7, .8):
        label(165, baseline-(tick-.5)*scale, f"{tick:.1f}", family="DejaVu Sans")
    label(91, 578, "曲线下面积", rotation=90)
    label(105, 170, "C", 19, "black", family="Arial", weight="bold")
    label(677, 221, "系统评估（工况一）", 12, "black")
    label(2593, 224, "系统评估（工况二）", 12, "black")

    for i, (x, tx, title) in enumerate([
        (1036, 1188, "基准模型甲"), (1418, 1527, "模型乙"),
        (1644, 1752, "模型丙"), (1852, 1955, "模型丁"),
        (2058, 2240, "模型丁 + 指标八")
    ]):
        block(x, 191, 45.6, 26.6, i, legend=True)
        label(tx, 203, title)
    for i, (x, n) in enumerate([(492, 116), (1173, 64), (1930, 81), (2611, 62)]):
        label(x, 1018, "数据集乙" if i%2 else "数据集甲")
        kind = "外部" if i%2 else "内部"
        label(x, 1061, f"（{kind}验证，样本量 {n}）")
    for x, blue, red in zip([249, 639, 1027, 1409, 1770, 2161, 2548, 2930],
                            [-37, 23, 12, 5, -19, 10, 1, 0],
                            [-35, 12, 5, 3, -17, 1, 1, 0]):
        label(x, 98, str(blue), 12, "blue", family="Arial")
        label(x, 132, str(red), 12, "red", family="Arial")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

