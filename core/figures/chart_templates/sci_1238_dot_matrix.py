# -*- coding: utf-8 -*-
"""三组指标气泡图。点径和色调由参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                   "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

LABELS = [
    "子系统内部信号转换效率", "数据片段异常识别与修复率", "相邻模块间连接结构稳定性",
    "双通道信号传输效率", "控制器状态切换周期", "中转模块的批量数据传输速率",
    "基础资源消耗速率", "标记附加率", "复合资源的分解与再利用效率",
    "片段拼接率", "外部输入信号的交叉映射\n（内部缓冲区）", "缓存区数据传输路径",
    "备用控制通道的非标准信号响应率", "二级接口的输入信号展示率", "聚合模块数"
]
# 列别、行号（自 1 起）、气泡直径、相对色阶
POINTS = [
    (1,1,16.9,1), (1,2,16.9,1), (1,3,15.1,.91), (1,4,15.9,.69), (1,5,14,.56),
    (2,6,19.2,1), (2,7,19.1,1), (2,8,20.2,1), (2,9,12.7,0),
    (3,1,18.5,.67), (3,2,19.7,1), (3,4,19.7,1), (3,5,16.9,.86),
    (3,7,18.2,.5), (3,10,27,1), (3,11,21,1), (3,12,22,1), (3,13,21.3,1),
    (3,14,19.5,.84), (3,15,12.6,.51)
]


def _resolve_colors():
    colors = ["#41b6ff", "#16bd38", "#ff931a", "#41b6ff", "#00a776", "#f38a00"]
    stops = ["#2455aa", "#ec176d", "#f3322b"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(3)] * 2
        stops = colors[:3]
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap = plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("score", stops)
    return colors, cmap


def main():
    colors, cmap = _resolve_colors()
    unit = 0.48
    fig = plt.figure(figsize=(679 * unit / 72, 664 * unit / 72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 679), ylim=(664, 0))
    ax.axis("off")
    ax.text(38, 55, "h", weight="black", fontfamily="DejaVu Sans",
            fontsize=38 * unit, va="center")
    ax.add_patch(plt.Rectangle((388.7, 76.6), 249.7, 509.6, fill=False, lw=1.25 * unit))
    rows = np.linspace(96.6, 565.9, len(LABELS))
    cols = np.array([435.5, 513.5, 591.5])
    ax.hlines(rows, 376.5, 388.7, color="black", linewidth=1.25 * unit)
    ax.vlines(cols, 586.2, 598.4, color="black", linewidth=1.4 * unit)
    for i, (y, label) in enumerate(zip(rows, LABELS)):
        ax.text(368.5, y - 1, label, va="center", ha="right", fontsize=18.4 * unit,
                linespacing=1.0, color=colors[0 if i < 5 else 1 if i < 9 else 2])
    for j, x in enumerate(cols):
        ax.text(x, 615, ["甲组", "乙组", "丙组"][j], va="center", ha="center",
                fontsize=21 * unit, color=colors[j+3])
    col, row, diameter, level = np.array(POINTS).T
    ax.scatter(cols[col.astype(int)-1], rows[row.astype(int)-1], s=(diameter * unit)**2,
               color=cmap(level), linewidths=0)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
