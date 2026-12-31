# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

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

# 参考图标注的胜率、奖励分；条宽由两侧各自的刻度换算。
scores = [
    ("模型甲 3.5 视觉版", 84.9, 49.0),
    ("模型乙 4.0", 82.5, 46.0),
    ("模型丙 1.5 快速版", 77.0, 39.1),
    ("模型丁 2 视觉版 72B", 61.5, 21.6),
    ("模型丁 2 视觉版 7B", 44.4, -5.8),
    ("模型戊 2 偏好版 8B", 40.1, -10.9),
    ("模型戊 2 标准版 8B", 31.3, -21.8),
    ("模型己 单视觉版 7B", 23.8, -46.2),
]


def _resolve_colors():
    pairs = [("#4472C4", "#548235"), ("#00B0F0", "#92D050"),
             ("#8FAADC", "#A9D18E"), ("#0070C0", "#385723"),
             ("#BF9000", "#C55A11"), ("#FFE699", "#F4B183"),
             ("#FFD966", "#ED7D31"), ("#FFF2CC", "#F8CBAD")]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [(pal[(2*i) % len(pal)], pal[(2*i+1) % len(pal)]) for i in range(8)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [(cmap(x), cmap(x+0.52)) for x in np.linspace(0, 0.46, 8)]
    return pairs


def draw():
    unit = 72 / 60
    fig = plt.figure(figsize=(309/60, 438/60))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 309), ylim=(438, 0))
    ax.axis("off")
    ax.add_patch(Rectangle((42.8, 41.5), 218.8, 351.4, fill=False,
                           lw=1.25*unit, linestyle=(0, (4.3, 3.2))))

    def label(x, y, text, size, align="center", **kw):
        ax.text(x, y, text, ha=align, va="center", fontsize=size*unit, **kw)

    label(108, 60, "胜率", 15.8, style="italic")
    label(199, 60, "奖励分", 15.8, style="italic")
    label(166, 77.3, "100–0 / -100–+100", 10.5, style="italic", family="DejaVu Sans")
    centers = [154, 154, 155, 155, 156, 156, 156.5, 156]
    rows = [90, 117.5, 144.6, 175.8, 206.1, 235.6, 265.3, 294.9]
    heights = [11.6, 11.8, 12.8, 14.2, 11.8, 11.7, 11.8, 11.6]
    captions = [103.6, 131.2, 159.8, 191.5, 220.7, 250.8, 280.8, 309.5]
    for i, ((name, win, reward), colors) in enumerate(zip(scores, _resolve_colors())):
        x, y, h = centers[i], rows[i], heights[i]
        left = x - win * 0.974
        right = x + (100 + reward)*0.488
        for a, b, c in [(left, x, colors[0]), (x, right, colors[1])]:
            ax.add_patch(Rectangle((a, y-h/2), b-a, h, color=c, lw=0))
        label(left-3.4, y, f"{win:.1f}", 10.6, "right", family="Arial")
        label(right+3.4, y, f"{reward:+.1f}", 10.6, "left", family="Arial")
        label(x, captions[i], name, 8.7)

    label(153, 332, "多模态对齐基准", 17.8, weight="bold")
    label(153, 356, "让多模态大语言模型", 14.2)
    label(153, 374, "更符合人类偏好", 14.2)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()
