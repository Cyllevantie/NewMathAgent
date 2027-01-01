# -*- coding: utf-8 -*-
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
    base = ["#5B8FB2", "#CB6464", "#E89B56", "#EFB9A0"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12, .88, 4))
    return base


# 原图柱顶读数。每行依次为三种模型在零样本、单样本下的计数。
PANELS = [
    ("(A) 实体识别数据集", "实体数量（共 960 个）", 1200, 200,
     [[394, 587, 566, 377], [468, 515, 492, 309], [488, 227, 472, 328],
      [512, 238, 448, 337], [148, 231, 812, 74], [449, 947, 511, 424]]),
    ("(B) 关系抽取数据集", "样本数量（共 16,943 个）", 2376 * 1.05, 500,
     [[0, 0, 231], [0, 0, 291], [0, 0, 0], [0, 0, 0], [576, 139, 2376], [0, 0, 0]]),
    ("(C) 分类数据集", "样本数量（共 315 个）", 102 * 1.05, 20,
     [[0, 0, 12], [0, 0, 2], [0, 0, 0], [0, 0, 0], [102, 0, 69], [0, 0, 23]]),
    ("(D) 问答数据集", "样本数量（共 1,273 个）", 402 * 1.05, 100,
     [[0, 6, 0], [0, 4, 0], [0, 14, 0], [0, 4, 0], [10, 42, 402], [0, 0, 0]])
]


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(2051 / 240, 2458 / 240), dpi=240)
    centers = np.arange(6)
    for i, (title, ylabel, limit, step, rows) in enumerate(PANELS):
        ax = fig.add_axes([132 / 2051, (2458 - 523 - 620*i) / 2458, 1918 / 2051, 480 / 2458])
        keys = (["正确识别的实体", "错误识别的实体", "遗漏的实体", "实体边界错误"]
                if i == 0 else ["模型幻觉", "信息遗漏", "结果不一致"])
        width = .8 / len(keys)
        for j, (series, key, color) in enumerate(zip(np.array(rows).T, keys, colors[-len(keys):])):
            x = centers + (j - (len(keys)-1)/2) * width
            bars = ax.bar(x, series, width, color=color, edgecolor="#333333", linewidth=.92, label=key)
            ax.bar_label(bars, padding=.45, fontsize=8.65, fontfamily="DejaVu Sans")
        ax.set_xlim(-.5, 5.5)
        ax.set_ylim(0, limit)
        ax.set_yticks(np.arange(0, limit + .01, step))
        ax.tick_params(length=3.1, width=.75, pad=2.9, labelsize=8.65)
        for tick in ax.get_yticklabels():
            tick.set_fontfamily("DejaVu Sans")
        names = ["模型甲 3.5", "模型甲 4", "模型乙 130亿" if not i else "模型乙"]
        labels = [name + "\n" + ("130亿 " if k == 2 and i else "") + setting
                  for k, name in enumerate(names) for setting in ("零样本", "单样本")]
        ax.set_xticks(centers, labels, fontsize=8.15, linespacing=1.0)
        ax.set_title(title, fontsize=9.7, pad=5)
        ax.set_ylabel(ylabel, fontsize=8.25, labelpad=3.5)
        ax.spines[["right", "top"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_linewidth(.75)
        ax.legend(loc="upper left", ncol=len(keys), mode="expand", fontsize=8.6,
                  bbox_to_anchor=(0, 0, .748 if not i else .511, 1),
                  borderpad=.32, framealpha=.8, edgecolor="#cccccc")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.02, facecolor="#FFFFFF")
    plt.close(fig)
