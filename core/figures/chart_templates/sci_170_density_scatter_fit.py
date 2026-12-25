# -*- coding: utf-8 -*-
"""d00170: 多组二维散点分布、分组均值及偏度示意曲线图（1:1复刻，去生物化中文版）."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.transforms import blended_transform_factory

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格采用原图采样主色；开启主题换色时自动切换离散色板。"""
    default_colors = ["#4EC6FE", "#F500FE", "#F59701"]  # 天蓝, 品红, 琥珀橙
    use_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_pal:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return [pal[0], pal[1], pal[2]], True
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        return [mcolors.to_hex(cm(v)) for v in (0.18, 0.55, 0.88)], True
    return default_colors, False


def _darker(hex_color, factor=0.72):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _build_skew_curve(high_skew=True):
    """生成左侧边缘的偏度形态示意曲线（高偏度尖峰长尾 / 低偏度宽缓峰）。"""
    t = np.linspace(0.0, 1.0, 240)
    if high_skew:
        # 左侧陡升至尖峰，随后平滑长尾向右下延伸
        s1 = np.clip(np.sin((np.clip(t, 0.0, 0.055) / 0.055) * (np.pi / 2.0)), 0.0, 1.0) ** 0.72
        s2 = (
            0.38 * np.exp(-np.clip(t - 0.055, 0.0, 1.0) / 0.095)
            + 0.62 * np.clip(1.0 - np.clip(t - 0.055, 0.0, 1.0) / 0.945, 0.0, 1.0) ** 0.78
        )
        y = np.where(t < 0.055, s1, s2)
        y = np.clip(y, 0.0, 1.0)
        y = (y - y[-1]) / (y.max() - y[-1])
        return t, y
    else:
        # 左侧陡升至圆缓峰，随后平缓下降（窄身形避免靠近刻度"1"）
        s1 = np.clip(np.sin((np.clip(t, 0.0, 0.22) / 0.22) * (np.pi / 2.0)), 0.0, 1.0) ** 0.70
        s2 = np.clip(np.cos((np.clip(t - 0.22, 0.0, 0.78) / 0.78) * (np.pi / 2.0)), 0.0, 1.0) ** 1.15
        y = np.where(t < 0.22, s1, s2)
        y = np.clip(y, 0.0, 1.0)
        return t, y


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, is_recolor = _resolve_colors()
    c_h, c_ref, c_g = colors
    text_color = "#111111"
    accent_dark = _darker(c_h, 0.48) if is_recolor else "#111111"

    # 与原图 548x598 (ar=0.9164) 严格等比例
    fig = plt.figure(figsize=(5.48, 5.98), facecolor="#FFFFFF")

    # 主坐标轴精确对应原图 spine 范围，保持 1:1 紧凑比例与右侧标注余量
    ax = fig.add_axes([0.248, 0.212, 0.562, 0.540])
    ax.set_facecolor("#FFFFFF")

    # 三档密度水平，采用 1:2:4 几何间距以 1:1 匹配原图刻度间距比例 (1:2)
    x_levels = [1.0, 2.0, 4.0]
    x_labels = ["低密度", "中密度", "高密度"]

    # 各组 × 各密度的观测散点 (x_offset, y_val)，均值严格由样本点实时计算
    data = {
        "H": {
            1.0: [
                (0.22, 2.13), (0.09, 1.35), (-0.05, 1.24), (-0.02, 1.17),
                (0.03, 1.07), (-0.04, 1.02), (0.01, 1.12), (-0.08, 1.09),
            ],
            2.0: [
                (0.15, 2.71), (0.17, 2.41), (0.04, 2.34), (0.24, 2.05),
                (0.09, 1.92), (0.03, 1.80), (-0.06, 2.28), (-0.01, 2.25),
            ],
            4.0: [
                (-0.19, 4.35), (-0.04, 3.96), (-0.26, 3.90), (0.05, 3.69),
                (0.04, 3.51), (-0.19, 3.45), (0.02, 3.24), (-0.09, 2.30),
            ],
        },
        "REF": {
            1.0: [
                (0.30, 1.88), (0.18, 1.13), (0.20, 1.08), (0.16, 1.05),
                (-0.03, 1.04), (0.05, 1.02), (-0.01, 1.00), (0.11, 0.99),
            ],
            2.0: [
                (0.10, 1.52), (0.14, 1.45), (0.12, 1.38), (0.04, 1.32),
                (0.15, 1.21), (-0.06, 1.16), (0.09, 1.01), (-0.02, 1.56),
            ],
            4.0: [
                (-0.14, 1.10), (-0.05, 1.08), (0.01, 1.06), (0.10, 0.96),
                (0.09, 0.87), (0.12, 0.84), (0.04, 0.95),
            ],
        },
        "G": {
            1.0: [
                (0.18, 1.92), (0.17, 1.81), (0.05, 1.62), (0.02, 1.53),
                (0.03, 1.46), (-0.02, 1.39), (0.22, 1.22), (-0.04, 1.05),
            ],
            2.0: [
                (0.16, 1.72), (0.17, 1.46), (0.10, 1.54), (0.04, 1.28),
                (-0.04, 1.22), (-0.06, 1.20), (0.03, 1.25),
            ],
            4.0: [
                (-0.02, 1.72), (0.01, 1.66), (0.20, 1.23), (0.09, 1.20),
                (-0.02, 1.12), (0.11, 1.04), (-0.04, 1.20),
            ],
        },
    }

    # 先绘制全部半透明个体观测点
    group_specs = [
        ("G", c_g, 1.5, 4),
        ("H", c_h, 1.5, 5),
        ("REF", c_ref, 1.5, 6),
    ]
    for key, col, _lw, _z in group_specs:
        edge_col = _darker(col, 0.78)
        xs_all, ys_all = [], []
        for x0 in x_levels:
            for dx, yv in data[key][x0]:
                xs_all.append(x0 + dx)
                ys_all.append(yv)
        ax.scatter(
            xs_all, ys_all,
            s=82,
            facecolor=mcolors.to_rgba(col, alpha=0.33),
            edgecolor=mcolors.to_rgba(edge_col, alpha=0.55),
            linewidths=0.75,
            zorder=2,
        )

    # 再绘制各组均值大圆点（带清晰黑边）
    mean_zorder = {
        ("G", 1.0): 6, ("H", 1.0): 4, ("REF", 1.0): 5,
        ("G", 2.0): 4, ("H", 2.0): 5, ("REF", 2.0): 6,
        ("G", 4.0): 5, ("H", 4.0): 5, ("REF", 4.0): 6,
    }
    for key, col, lw, _ in group_specs:
        for x0 in x_levels:
            ys_lvl = [yv for _dx, yv in data[key][x0]]
            y_mean = float(np.mean(ys_lvl))
            ax.scatter(
                [x0], [y_mean],
                s=220,
                facecolor=mcolors.to_rgba(col, alpha=0.92),
                edgecolor="#111111",
                linewidths=lw,
                zorder=mean_zorder[(key, x0)],
            )

    # 坐标轴范围与刻度
    ax.set_xlim(0.5, 4.5)
    ax.set_ylim(0.69, 4.54)
    ax.set_xticks(x_levels)
    ax.set_xticklabels(x_labels, fontsize=11.5, color=text_color)
    ax.set_yticks([1, 2, 3, 4])
    ax.set_yticklabels(["1", "2", "3", "4"], fontsize=11.5, color=text_color)

    ax.set_xlabel("密度梯度", fontsize=14, color=text_color, labelpad=10)
    ax.set_ylabel("偏度系数", fontsize=14, color=text_color, labelpad=11)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color(text_color)
    ax.spines["bottom"].set_color(text_color)
    ax.tick_params(axis="both", which="major", direction="out", length=6.5, width=0.9, colors=text_color, pad=5)

    # 左上角无框图例（顺序：变体 H / 基准组 / 变体 G）
    legend_handles = [
        Line2D([0], [0], marker="o", linestyle="None", markersize=11.5,
               markerfacecolor=c_h, markeredgecolor="#111111", markeredgewidth=1.4, label="变体 H"),
        Line2D([0], [0], marker="o", linestyle="None", markersize=11.5,
               markerfacecolor=c_ref, markeredgecolor="#111111", markeredgewidth=1.4, label="基准组"),
        Line2D([0], [0], marker="o", linestyle="None", markersize=11.5,
               markerfacecolor=c_g, markeredgecolor="#111111", markeredgewidth=1.4, label="变体 G"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.0, 1.03),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.68,
        borderpad=0.2,
        fontsize=12.5,
    )

    # 右侧虚线趋势箭头与旋转标签（使用 x=axes frac, y=data 混合坐标）
    btrans = blended_transform_factory(ax.transAxes, ax.transData)
    # 上箭头：聚集趋势
    ax.annotate(
        "",
        xy=(1.09, 4.38), xycoords=btrans,
        xytext=(1.09, 3.40), textcoords=btrans,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.52,head_width=0.28",
            linestyle=(0, (3.2, 2.0)),
            linewidth=2.0,
            color=accent_dark,
            shrinkA=0, shrinkB=0,
        ),
        annotation_clip=False,
    )
    ax.text(
        1.165, 3.89, "聚集趋势",
        transform=btrans,
        rotation=-90,
        va="center", ha="center",
        fontsize=12.5,
        color=text_color,
        clip_on=False,
    )
    # 下箭头：分散趋势
    ax.annotate(
        "",
        xy=(1.09, 0.72), xycoords=btrans,
        xytext=(1.09, 1.66), textcoords=btrans,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.52,head_width=0.28",
            linestyle=(0, (3.2, 2.0)),
            linewidth=2.0,
            color=accent_dark,
            shrinkA=0, shrinkB=0,
        ),
        annotation_clip=False,
    )
    ax.text(
        1.165, 1.19, "分散趋势",
        transform=btrans,
        rotation=-90,
        va="center", ha="center",
        fontsize=12.5,
        color=text_color,
        clip_on=False,
    )

    # 左侧上下两枚偏度分布形态示意曲线（严格对应原图位置，与刻度"1"保留充裕留白）
    ax_skew_top = fig.add_axes([0.072, 0.728, 0.156, 0.098])
    tx, ty = _build_skew_curve(high_skew=True)
    ax_skew_top.plot(tx, ty, color=accent_dark, linewidth=1.6, solid_capstyle="round")
    ax_skew_top.set_xlim(-0.04, 1.04)
    ax_skew_top.set_ylim(-0.04, 1.06)
    ax_skew_top.axis("off")

    ax_skew_bot = fig.add_axes([0.076, 0.212, 0.092, 0.118])
    bx, by = _build_skew_curve(high_skew=False)
    ax_skew_bot.plot(bx, by, color=accent_dark, linewidth=1.6, solid_capstyle="round")
    ax_skew_bot.set_xlim(-0.04, 1.04)
    ax_skew_bot.set_ylim(-0.02, 1.06)
    ax_skew_bot.axis("off")

    # 左上角粗体子图序号
    fig.text(0.068, 0.878, "d", fontsize=22, fontweight="bold", color=text_color, va="bottom", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.10)
    plt.close(fig)


if __name__ == "__main__":
    main()
