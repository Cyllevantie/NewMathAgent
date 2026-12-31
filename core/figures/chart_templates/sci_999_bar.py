# -*- coding: utf-8 -*-
"""两种模型在两类任务上的准确率，数据按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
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
        return [pal[i % len(pal)] for i in (0, 1)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.25, .75])
    return ["#42B89D", "#407FBB"]


# 标题、四种组合的准确率、主刻度间隔
panels = [
    ("组成表达式", [.015, .102, .084, .298], .2),
    ("最长连接链", [.093, .138, .175, .237], .1),
    ("特征环数量", [.558, .780, .596, .720], .5),
    ("环形结构", [.339, .508, .360, .460], .2),
    ("功能单元", [.209, .365, .140, .304], .2),
    ("方向性", [.522, .469, .460, .500], .2),
]
labels = ["模型甲\n-任务一", "模型乙\n-任务一", "模型甲\n-任务二", "模型乙\n-任务二"]


def grid_fill(ax, rect, diagonal):
    # 在面板局部坐标中绘制等距格纹，保持不同数值量程下的夹角一致。
    w, h = 168.5, 67.
    lines = []
    if diagonal:
        for x in np.arange(-70, w + h, 14.):
            for slope in [-1, 1]:
                lines.append([(x, 0), (x + slope*h, h)])
    else:
        lines.extend([[(x, 0), (x, h)] for x in np.arange(1, w, 7.)])
        lines.extend([[(0, y), (w, y)] for y in np.arange(4, h, 7.)])
    mesh = LineCollection(np.asarray(lines) / [w, h], transform=ax.transAxes,
                          colors="white", linewidths=.58, alpha=.88)
    ax.add_collection(mesh, autolim=False)
    mesh.set_clip_path(rect)


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(8, 401/60))
    for i, (title, values, step) in enumerate(panels):
        row, col = divmod(i, 2)
        left = 74 + col * 193
        bottom = 401 - (125.4 + row * 106.8)
        ax = fig.add_axes([left/480, bottom/401, 168.5/480, 67/401])
        bars = ax.bar(range(4), values, color=colors*2, width=.8)
        for j, rect in enumerate(bars):
            grid_fill(ax, rect, j >= 2)
        ymax = max(values) * 1.05
        ax.set_xlim(-.59, 3.59)
        ax.set_ylim(0, ymax)
        ticks = np.arange(0, ymax, step)
        ax.set_yticks(ticks, [f"{x:.1f}" for x in ticks], fontsize=10.5)
        ax.set_xticks(range(4), labels, fontsize=9.7, linespacing=1.03)
        ax.tick_params(length=2.1, width=.55, pad=1.25, color="#555555")
        for spine in ax.spines.values():
            spine.set(linewidth=.62, color="#555555")
        ax.set_title(title, fontsize=13.5, pad=3.7)
    fig.text(48/480, .505, "准确率", rotation=90, ha="center", va="center", fontsize=11.2)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(.005, .005, " ", fontsize=1)
    fig.text(.995, .995, " ", fontsize=1)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.03, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
