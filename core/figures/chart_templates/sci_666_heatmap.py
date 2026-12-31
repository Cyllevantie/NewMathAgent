# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_recolor:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2]
        if len(pal) >= 2:
            return pal[0], pal[1], pal[0]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.2), cmap(0.8), cmap(0.5)
    # 精准匹配原图主色（蓝色 + 橙褐色）及星标金黄色
    return "#0672B2", "#D15B04", "#FCD116"


def _build_data():
    # 10个采样时间点（0 ~ 90 天）
    t = np.array([0, 10, 20, 30, 40, 50, 60, 70, 80, 90], dtype=float)

    # 4行 x 6列：左3列为2日交替切换（稳定均衡态），右3列为10日交替切换（随机振荡态）
    # 数值表示状态A（蓝线）相对频率，状态B（橙线）= 1 - A
    series = [
        # Row 0 (首行初始比例在各列间略有差异)
        [
            [0.45, 0.90, 0.83, 0.98, 0.99, 0.99, 0.96, 0.99, 0.99, 0.99],
            [0.33, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.12, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.70, 0.97, 0.90, 0.72, 0.17, 0.69, 0.22, 0.67, 0.97, 0.94],
            [0.34, 0.87, 0.87, 0.41, 0.66, 0.70, 0.17, 0.22, 0.62, 0.90],
            [0.34, 0.94, 0.92, 0.56, 0.41, 0.67, 0.41, 0.27, 0.09, 0.80],
        ],
        # Row 1
        [
            [0.50, 0.99, 0.95, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.50, 0.95, 0.99, 0.99, 0.99, 0.99, 0.97, 0.99, 0.99, 0.99],
            [0.50, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.50, 0.83, 0.95, 0.82, 0.45, 0.17, 0.50, 0.34, 0.88, 0.39],
            [0.50, 0.80, 0.96, 0.90, 0.17, 0.66, 0.62, 0.65, 0.80, 0.91],
            [0.50, 0.62, 0.47, 0.83, 0.86, 0.37, 0.28, 0.38, 0.50, 0.90],
        ],
        # Row 2
        [
            [0.50, 0.65, 0.96, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.50, 0.97, 0.93, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.50, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.50, 0.87, 0.85, 0.42, 0.90, 0.34, 0.72, 0.57, 0.50, 0.34],
            [0.50, 0.67, 0.90, 0.78, 0.52, 0.32, 0.17, 0.13, 0.25, 0.88],
            [0.50, 0.50, 0.82, 0.93, 0.80, 0.34, 0.34, 0.39, 0.59, 0.59],
        ],
        # Row 3
        [
            [0.50, 0.99, 0.94, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
            [0.50, 0.95, 0.97, 0.99, 0.99, 0.99, 0.97, 0.99, 0.99, 0.99],
            [0.50, 0.97, 0.99, 0.94, 0.99, 0.98, 0.99, 0.98, 0.99, 0.99],
            [0.50, 0.40, 0.41, 0.84, 0.28, 0.41, 0.08, 0.17, 0.54, 0.75],
            [0.50, 0.53, 0.33, 0.65, 0.44, 0.25, 0.93, 0.09, 0.61, 0.67],
            [0.50, 0.44, 0.87, 0.90, 0.58, 0.17, 0.75, 0.50, 0.82, 0.79],
        ],
    ]
    return t, np.array(series, dtype=float)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_blue, c_orange, c_star = _resolve_colors()
    t, data = _build_data()

    # 原图尺寸 1309x776 (AR = 1.6869)
    fig_w, fig_h = 10.908, 6.467
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # 隐形边框锁死纵横比（防止 bbox_inches="tight" 裁白导致纵横比偏移）
    fig.patches.append(
        mpatches.Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure,
            fill=False, edgecolor="#FFFFFF", linewidth=0.2, zorder=-10,
        )
    )

    nrows, ncols = 4, 6
    x_start = 0.112
    x_end = 0.922
    gx = 0.0155   # 同组内列间距（保证 90 与 0 刻度标签零重叠）
    gg = 0.0220   # 左右两组之间的间距
    col_w = (x_end - x_start - 4 * gx - gg) / ncols

    y_top = 0.838
    y_bot = 0.130
    gy = 0.0235   # 行间距（保证 0.0 与 1.0 刻度标签零重叠）
    row_h = (y_top - y_bot - (nrows - 1) * gy) / nrows

    x_positions = []
    cur_x = x_start
    for c in range(ncols):
        x_positions.append(cur_x)
        cur_x += col_w + (gg if c == 2 else gx)

    for r in range(nrows):
        ay = y_top - (r + 1) * row_h - r * gy
        for c in range(ncols):
            ax = fig.add_axes([x_positions[c], ay, col_w, row_h])
            ax.set_facecolor("#FFFFFF")

            y_a = data[r, c]
            y_b = 1.0 - y_a

            # 先画橙线再画蓝线，保持与原图一致的交叉视觉层次
            ax.plot(
                t, y_b, color=c_orange, linewidth=3.2,
                solid_capstyle="round", solid_joinstyle="round", zorder=2,
            )
            ax.plot(
                t, y_a, color=c_blue, linewidth=3.2,
                solid_capstyle="round", solid_joinstyle="round", zorder=3,
            )

            ax.set_xlim(-3.0, 93.0)
            ax.set_ylim(-0.045, 1.045)

            # 四边黑色边框
            for sp in ax.spines.values():
                sp.set_visible(True)
                sp.set_color("#111111")
                sp.set_linewidth(1.5)

            # 仅最左列显示 Y 轴刻度与标签
            if c == 0:
                ax.set_yticks([0.0, 0.5, 1.0])
                ax.set_yticklabels(["0.0", "0.5", "1.0"], fontsize=9.8, fontweight="bold", color="#333333")
                ax.tick_params(axis="y", which="major", direction="out", length=3.5, width=1.4, color="#111111", pad=3.0)
            else:
                ax.set_yticks([])

            # 仅最底行显示 X 轴刻度与标签
            if r == nrows - 1:
                ax.set_xticks([0, 30, 60, 90])
                ax.set_xticklabels(["0", "30", "60", "90"], fontsize=9.8, fontweight="bold", color="#333333")
                ax.tick_params(axis="x", which="major", direction="out", length=3.5, width=1.4, color="#111111", pad=3.5)
            else:
                ax.set_xticks([])

    # 顶层标签与分组标题
    fig.text(0.041, 0.916, "D", fontsize=16, fontweight="bold", color="#000000", ha="left", va="center")

    left_center = x_positions[0] + (3 * col_w + 2 * gx) / 2.0
    right_center = x_positions[3] + (3 * col_w + 2 * gx) / 2.0
    fig.text(left_center, 0.874, "2日交替切换 → 稳定均衡态", fontsize=12.8, fontweight="bold", color="#1A1A1A", ha="center", va="center")
    fig.text(right_center, 0.874, "10日交替切换 → 随机振荡态", fontsize=12.8, fontweight="bold", color="#1A1A1A", ha="center", va="center")

    # 共享坐标轴标题
    fig.text(0.048, (y_top + y_bot) / 2.0, "相对频率", fontsize=14.0, fontweight="bold", color="#1A1A1A", rotation=90, ha="center", va="center")
    fig.text((x_start + x_end) / 2.0, 0.048, "时间 (天)", fontsize=14.0, fontweight="bold", color="#1A1A1A", ha="center", va="center")

    # 右上角第1行第6列右侧的五角星标记
    star_ax = fig.add_axes([0.927, y_top - row_h, 0.046, row_h], frameon=False)
    star_ax.set_xlim(-1, 1)
    star_ax.set_ylim(-1, 1)
    star_ax.set_xticks([])
    star_ax.set_yticks([])
    star_ax.set_aspect("equal")
    star_ax.plot(
        [0.0], [0.0], marker="*", markersize=22,
        markerfacecolor=c_star, markeredgecolor="#111111", markeredgewidth=1.4,
        linestyle="None", clip_on=False,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
