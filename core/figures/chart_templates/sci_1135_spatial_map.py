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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    base = ["#41ab5d", "#a1dab4", "#41b6c4", "#225ea8", "#092f69", "#969696"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05, .95, len(base)))
    return base


# 依照条形各段边界估读的累计国家数，缺少数据的国家补足至 197。
GROUPS = [
    ("膳食、营养与健康", [
        ("儿童未摄入果蔬的比例", 0, 2, 7, 7, 17),
        ("营养摄入不足人口比例", 1, 21, 45, 53, 118),
        ("无力负担健康膳食的人口比例", 3, 41, 74, 94, 145),
        ("儿童膳食多样性最低标准达标率", 5, 7, 15, 19, 32),
        ("安全饮用水普及率", 16, 30, 57, 100, 144),
        ("面临粮食不安全的人口比例", 0, 13, 30, 59, 151),
        ("超加工食品销售量", 36, 37, 42, 45, 187),
        ("水果供应量", 54, 68, 101, 117, 184),
        ("蔬菜供应量", 76, 87, 118, 129, 184),
    ]),
    ("环境、自然资源\n与生产", [
        ("耕地面积变化", 12, 32, 35, 39, 55),
        ("谷物生产排放强度", 17, 32, 56, 66, 116),
        ("食物系统排放量变化", 0, 4, 49, 74, 192),
        ("农药使用量", 24, 42, 72, 89, 176),
        ("肉类生产排放强度", 26, 42, 79, 102, 181),
        ("乳品生产排放强度", 27, 53, 90, 120, 178),
        ("农业取水量", 19, 24, 45, 131, 173),
        ("氮素利用效率", 78, 91, 116, 132, 187),
    ]),
    ("治理能力", [
        ("政府效能指数", 1, 12, 31, 36, 75),
        ("预算公开指数", 17, 31, 64, 75, 113),
        ("公民社会参与度", 1, 1, 16, 74, 172),
        ("政府问责指数", 3, 7, 22, 44, 123),
        ("食品安全保障能力", 73, 73, 73, 165, 176),
    ]),
    ("生计、贫困\n与公平", [
        ("女性土地持有情况", 4, 4, 6, 6, 10),
        ("社会保障覆盖率", 10, 11, 18, 21, 39),
        ("社会保障充分程度", 15, 18, 23, 25, 38),
        ("农村就业不足率", 27, 48, 64, 66, 85),
        ("农村失业率", 35, 66, 80, 83, 106),
    ]),
    ("系统韧性", [
        ("简化应对策略指数", 1, 20, 34, 35, 59),
        ("食品价格波动性", 1, 37, 89, 99, 177),
        ("社会资本指数", 2, 19, 59, 94, 165),
        ("膳食来源灵活性", 8, 24, 93, 109, 166),
        ("粮食供应变动幅度", 65, 93, 106, 113, 167),
        ("每百人拥有移动电话数量", 152, 164, 175, 178, 193),
    ]),
]
STATUS = ["进度符合预期或已达标", "进展适中", "进展有限", "停滞不前", "出现倒退", "数据不足"]


def main():
    colors = _resolve_colors()
    width, height = 1508, 2472
    fig = plt.figure(figsize=(width / 144, height / 144))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
    ax.set_axis_off()

    def label(x, y, value, size=24, align="center", **kwargs):
        ax.text(x, y, value, ha=align, va="center", fontsize=size / 2, **kwargs)

    origin, scale, step = 445.4, 3.466, 69.57
    ticks = np.arange(0, 201, 50)
    start = 41.2
    for name, rows in GROUPS:
        y = start + step * np.arange(len(rows))
        ax.vlines(origin + scale * ticks, start - 41.7, y[-1] + 41.7,
                  colors="#e5e5e5", linewidth=.65, zorder=0)
        label(30 if "\n" in name else 44, y.mean(), name, 27, rotation=90, linespacing=1.05)
        counts = np.array([ [0, *row[1:], 197] for row in rows ])
        for j, color in enumerate(colors):
            ax.barh(y, np.diff(counts, axis=1)[:, j] * scale,
                    left=origin + counts[:, j] * scale, height=49, color=color, linewidth=0)
        for pos, row in zip(y, rows):
            label(431, pos, row[0], align="right")
        start = y[-1] + 92.65

    for tick in ticks:
        label(origin + scale * tick, 2422, str(tick))
    label(792, 2457, "国家数量", 27)
    for i, name in enumerate(STATUS):
        pos = 1063 + 55.1 * i
        ax.add_patch(Rectangle((1221.7, pos - 12), 24, 24, fc=colors[i], ec="none"))
        label(1258, pos, name, align="left")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
