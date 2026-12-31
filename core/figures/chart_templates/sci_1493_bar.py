# -*- coding: utf-8 -*-
"""两种工况下的响应对比。重复测量值按参考图散点近似读取。"""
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
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(2)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.24, 0.79])
    return ["#979797", "#008FCC"]


# 每行依次为初始时刻三次观测、14 小时后三次观测。
values = np.array([
    [[0, 5.735, 0], [12.04, 12.01, 11.86]],
    [[0, 0, 0], [9.33, 8.99, 8.92]],
    [[0, 0, 0], [6.76, 5.72, 6.55]],
    [[0, 0, 0], [5.38, 3.95, 5.14]],
    [[0, 0, 0], [4.11, 4.70, 4.84]],
    [[0, 0, 0], [5.42, 4.80, 4.18]],
    [[2.29, 0, 2.33], [3.53, 5.04, 5.14]],
    [[4.67, 5.19, 4.22], [5.83, 6.72, 6.52]],
    [[5.84, 6.43, 5.89], [7.15, 8.07, 7.82]],
    [[11.61, 11.31, 11.36], [8.09, 8.74, 8.27]],
    [[10.05, 9.48, 9.71], [7.06, 7.11, 7.49]],
    [[8.16, 8.00, 8.09], [6.75, 6.66, 6.74]],
    [[9.01, 7.47, 8.88], [5.57, 5.72, 5.34]],
    [[7.76, 5.61, 8.05], [0, 2.03, 0]],
    [[3.96, 5.41, 4.01], [1.23, 0, 1.09]],
])
# 各组内的水平偏移仅用于将相邻观测点分开。
offsets = np.array([
    [[-7,0,7], [-14,0,14]], [[-14,0,14], [-7,0,14]],
    [[-14,0,14], [-7,7,7]], [[-14,0,14], [-14,0,14]],
    [[-14,0,14], [-14,0,14]], [[-14,0,14], [-14,7,7]],
    [[-7,-7,7], [-7,0,14]], [[-7,7,14], [-14,-14,14]],
    [[-14,-14,7], [-7,-7,14]], [[-14,-7,7], [-7,-7,14]],
    [[-14,-7,14], [-7,0,14]], [[-14,0,14], [-7,0,14]],
    [[-7,0,7], [-7,0,14]], [[-7,0,14], [0,7,14]],
    [[-7,0,14], [-7,0,7]],
])
names = ["指标一","指标二","指标三","指标四","指标五","指标六","指标七","指标八","指标九",
         "指标十","指标十一","指标十二","指标十三","指标十四","指标十五"]
W, H = 1920, 1286
pt = 72 / 240


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(W / 240, H / 240), dpi=240)
    canvas = fig.add_axes([24/W, 24/H, 1-48/W, 1-48/H])
    canvas.set_axis_off()

    def label(x, y, title, size, **kwargs):
        fig.text(x / W, 1 - y / H, title, fontsize=size * pt,
                 ha=kwargs.pop("ha", "center"), va="center", **kwargs)

    label(95, 101, "丁", 58, weight="bold")
    label(1037, 96, "外部激励施加前后，阵列系统输出信号中检测到的差异响应指标", 51)
    label(1037, 163, "按响应变化方向分组比较初始时刻与十四小时后的观测值", 51)
    label(126, 624, r"$\log_2$（强度 + 1）", 46, rotation=90)
    for start, end, left, right, first, title in [
        (0, 9, 227.5, 1170.2, 273.2, "响应升高的指标"),
        (9, 15, 1207.4, 1842, 1248.4, "响应降低的指标"),
    ]:
        label((left + right)/2, 267, title, 47)
        ax = fig.add_axes([left/W, (H-985.8)/H, (right-left)/W, 672.3/H])
        ax.set_xlim(left, right)
        ax.set_ylim((891.5-985.8)/45.39, (891.5-313.5)/45.39)
        for spine in ax.spines.values():
            spine.set_linewidth(3.6 * pt)
        ax.set_yticks([0, 4, 8, 12])
        ax.tick_params(length=11*pt, width=3.5*pt, pad=8*pt,
                       labelsize=41*pt, labelleft=(start == 0))
        xs = first + 103.06 * np.arange(end-start)
        ax.set_xticks(xs+16, labels=[])
        for j, x in enumerate(xs, start):
            label(x+38, 1011, names[j], 35 if len(names[j]) == 4 else 41, rotation=60, rotation_mode="anchor", ha="right")
            for k, color in enumerate(colors):
                center = x + k*39.4
                sample = values[j,k]
                height = sample.mean()
                ax.bar(center, height, width=35.2, color=color, linewidth=0)
                ax.errorbar(center, height, yerr=sample.std(ddof=1), fmt="none",
                            ecolor="black", elinewidth=4*pt, capsize=5.2*pt, capthick=4*pt)
                ax.scatter(center + offsets[j,k], sample, s=(16.4*pt)**2,
                           color="black", linewidth=0, zorder=4)
    for i, hour in enumerate([0, 14]):
        top = 340.3 + 53*i
        fig.add_artist(Rectangle((1601/W, 1-(top+48.7)/H), 48.7/W, 48.7/H,
                                 color=colors[i], linewidth=0, transform=fig.transFigure))
        label(1670, top+22, f"{hour} 小时", 45, ha="left")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

