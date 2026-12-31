# -*- coding: utf-8 -*-
"""双联配对时间图。每行是同一对象在两种工况下的估读秒数。"""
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
plt.rcParams["savefig.pad_inches"] = 0

PAIRS = (
    np.array([[812, 836], [762, 714], [613, 626], [560, 602], [497, 522],
              [451, 436], [315, 338], [245, 325], [402, 318]]),
    np.array([[785, 615], [712, 515], [623, 505], [550, 467],
              [542, 186], [412, 435], [427, 232], [347, 342]])
)


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(2)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(.25), cmap(.85)]
    return ["#d3d3d3", "#ff0000"]


W, H = 1784, 1037
PT = 72 / 180


def label(fig, x, y, text, size, **kwargs):
    fig.text(x / W, 1 - y / H, text, fontsize=size * PT, ha="center",
             va="center", **kwargs)


def draw_panel(fig, idx, pairs, color):
    origin = (268, 1158)[idx]
    ax = fig.add_axes([origin / W, (H - 806) / H, 392 / W, 588 / H])
    ax.set(xlim=(-2/3, 5/3), ylim=(0, 1000))
    ax.spines[["right", "top"]].set_visible(False)
    for spine in ax.spines.values():
        spine.set_linewidth(5.9 * PT)
    ax.set_xticks([0, 1], ["", ""])
    ax.set_yticks(np.arange(0, 1001, 200))
    ax.tick_params(length=25 * PT, width=5.9 * PT, pad=11 * PT, labelsize=48 * PT)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("Arial")
        tick.set_verticalalignment("center")
    ax.plot([0, 1], pairs.T, color="black", lw=2.9 * PT, zorder=1)
    for pair in pairs:
        ax.plot([0, 1], pair, "o", mfc=color, mec="black", mew=2.9 * PT,
                ms=23.7 * PT, zorder=2)
    ax.plot([0, 1], [926 if idx else 920] * 2, color="black",
            solid_capstyle="butt", lw=3 * PT)
    if idx:
        label(fig, origin + 196, 243, "*", 74, family="Arial", weight="bold")
    else:
        label(fig, origin + 196, 226, "不显著", 39)
    label(fig, origin - 168, 513, "系统信号传输时间（秒）", 43, rotation=90)
    label(fig, origin + 18, 873, "基准状态", 43, rotation=13)
    label(fig, origin + 277, 891, "施加红光信号后", 43, rotation=14)


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(W / 180, H / 180))
    fig.add_axes([0, 0, 1, 1]).set_axis_off()
    for idx, pairs in enumerate(PAIRS):
        draw_panel(fig, idx, pairs, colors[idx])
    for x, letter in [(82, "I"), (811, "J")]:
        label(fig, x, 99, letter, 63, weight="bold", family="Arial")
    label(fig, 477, 104, "对照", 43)
    label(fig, 1286, 105, "信号通道与光响应模块联合配置实验组", 46, color=colors[1])
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

