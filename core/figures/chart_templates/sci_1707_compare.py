# -*- coding: utf-8 -*-
"""分区基准对比。柱高与上下界均由原图刻度估读。"""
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
        return pal[1 % len(pal)], pal[0]
    if os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.36), cmap(.79)
    return "#D7D9DA", "#40AF4B"


def main():
    names = ["方法甲", "方法乙", "融合甲型", "融合乙型", "融合丙型", "分解甲型", "分解乙型"]
    values = np.array([.237, .245, .248, .379, .510, .230, .460])
    low = np.array([.157, .165, .159, .218, .327, .169, .297])
    high = np.array([.317, .333, .335, .554, .634, .297, .561])
    x = np.arange(len(names))
    gray, focus = _resolve_colors()
    ink = "#1B1B1B"
    fig = plt.figure(figsize=(5.28, 5.55))
    frame = fig.add_axes([0, 0, 1, 1])
    frame.set_axis_off()
    ax = fig.add_axes([121/528, 113.5/555, 365/528, 362.8/555])
    ax.set(xlim=(-.5, 6.5), ylim=(0, .665))
    ax.bar(x, values, width=.8, color=[gray]*6+[focus], edgecolor=ink, linewidth=1.18)
    ax.vlines(x, low, high, colors=ink, lw=1.15)
    for boundary in (1.5, 4.5):
        ax.axvline(boundary, lw=1.15, color=ink, linestyle=(0, (7.2, 5.2)))
    for start, title in [(-.5, "基准方法"), (1.5, "批次融合"), (4.5, "特征解耦方法")]:
        ax.text(start+.26, .658, title, rotation=90, va="top", ha="center",
                color=ink, fontsize=11.4)
    ax.set_xticks(x, names, rotation=45, ha="right", rotation_mode="anchor")
    ax.set_yticks([0, .2, .4, .6], ["0.00", "0.20", "0.40", "0.60"])
    ax.tick_params(axis="both", length=4.7, width=1.14, colors=ink, labelsize=11.2)
    ax.tick_params(axis="x", pad=8, labelsize=10.2)
    ax.tick_params(axis="y", pad=3)
    for spine in ax.spines.values():
        spine.set(color=ink, linewidth=1.15)
    ax.set_title("批次整合效果", fontsize=15.2, pad=10.6, color=ink)
    ax.set_ylabel("批次校正得分", fontsize=13.1, labelpad=13, color=ink)
    fig.text(42/528, 1-51/555, "F", fontsize=16.3, weight="bold", color=ink, va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
