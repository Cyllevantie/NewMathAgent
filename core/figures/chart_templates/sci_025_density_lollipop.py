# -*- coding: utf-8 -*-
"""d00025: 序列关键节点异常/特征冲击双向上下镜像棒棒糖图 (1:1 replication of lib1_03850_m01.png)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认 100% 忠实原图深海青绿/淡青区段/高级灰镜像配色，支持 NMA 环境变量实时换色。"""
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = [pal[0], "#8A8A8A"]
        top_color = pal[0]
        band_fill = to_rgba(pal[0], 0.28)
        band_edge = to_rgba(pal[0], 0.72)
        bot_color = pal[1]
        bot_stem = to_rgba(pal[1], 0.78)
    else:
        top_color = "#008080"
        band_fill = "#B0D7D7"
        band_edge = "#6B9898"
        bot_color = "#8A8A8A"
        bot_stem = "#9E9E9E"
    return top_color, band_fill, band_edge, bot_color, bot_stem


def _build_lower_data():
    """构造 1:1 对齐原图节奏与疏密分布的下半镜像基线冲击棒棒糖数据。"""
    rng = np.random.default_rng(202625)

    # 关键锚点高度（精确呼应原图中长针、中针与超长极值空心针）
    anchors_snv = {
        3: 96, 8: 44, 11: 42, 16: 62, 18: 88, 22: 112, 23: 102,
        27: 410, 28: 238, 29: 210, 30: 95, 37: 1022, 41: 88, 42: 120,
        51: 101, 58: 108, 60: 185, 61: 72, 81: 142, 86: 214, 87: 145,
        90: 66, 92: 201, 93: 203, 94: 304, 95: 216, 102: 568,
        104: 88, 105: 98, 108: 165, 112: 422, 115: 80, 127: 194,
        128: 88, 131: 234, 137: 152,
    }

    # 顶部插入/缺失（倒三角 ▼，与原图一样分布在前缘浅层）
    indel_x = np.array([
        1, 2, 7, 11, 14, 24, 28, 39, 43, 45,
        46, 51, 54, 60, 64, 65, 66, 77, 89, 90,
        94, 95, 103, 113, 125, 129, 130, 138,
    ])
    indel_y = np.array([
        8, 6, 10, 12, 7, 11, 8, 9, 15, 7,
        9, 10, 7, 10, 8, 10, 7, 14, 9, 11,
        8, 9, 12, 11, 8, 14, 9, 10,
    ], dtype=float)

    # 其余密集浅层 SNV 点（保留原图空白小缺口，如 x≈70-75 一带稀疏）
    skip = {36, 53, 54, 62, 63, 67, 69, 70, 75, 78, 79, 80, 97, 98, 116}
    snv_x = []
    snv_y = []
    for x in range(1, 142):
        if x in anchors_snv:
            snv_x.append(x)
            snv_y.append(float(anchors_snv[x]))
        elif x not in skip and (x not in indel_x or rng.random() < 0.35):
            # 大部分浅层事件分布在 4 ~ 68 之间
            if rng.random() < 0.86:
                y = float(rng.uniform(4, 62))
                # 形成轻微起伏聚类感
                if 31 <= x <= 36 or 44 <= x <= 50 or 71 <= x <= 74 or 117 <= x <= 125:
                    y = float(rng.uniform(3, 28))
                snv_x.append(x)
                snv_y.append(y)

    return np.array(snv_x), np.array(snv_y), indel_x, indel_y


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00025.png")
    top_color, band_fill, band_edge, bot_color, bot_stem = _resolve_colors()

    # 画布尺寸精确匹配原图 1645x1112 (纵横比 1.4793)
    fig = plt.figure(figsize=(10.28, 6.95), dpi=240, facecolor="#FFFFFF")

    # 隐藏角落锚点避免 bbox_inches="tight" 过度裁边破坏留白与纵横比
    fig.text(0.006, 0.990, " ", fontsize=1)
    fig.text(0.994, 0.010, " ", fontsize=1)

    # 左上角面板字母 a
    fig.text(0.042, 0.946, "a", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")

    # 共用横坐标范围与水平位置
    x_left, x_width = 0.122, 0.833
    ax_top = fig.add_axes([x_left, 0.538, x_width, 0.376])
    ax_mid = fig.add_axes([x_left, 0.455, x_width, 0.086])
    ax_bot = fig.add_axes([x_left, 0.084, x_width, 0.372])

    # ==========================================================
    # 1. 上半子图：主样本新发异常事件（逐个堆叠三角形 / 圆点）
    # ==========================================================
    # 数据：(x, kind_list, label, dx_lbl, y_lbl) 其中 'tri'=插入/缺失扰动, 'dot'=单点数值异常
    top_events = [
        (3, ["dot"], "N03·A", 0.0, 2.5),
        (42, ["dot", "dot"], "N42·B", 0.0, 3.6),
        (65, ["tri"] * 40 + ["dot"], "N64_65i, N65·G", -1.65, 31.5),
        (66, ["tri", "tri"], "N65_66i", 0.55, 3.8),
        (67, ["dot"], "N67·G", 2.35, 2.5),
        (76, ["dot"], "N76·T", -0.35, 2.5),
        (78, ["tri"], "N77_78i", 0.35, 2.5),
    ]

    for x, kinds, lbl, dx_lbl, y_lbl in top_events:
        for i, k in enumerate(kinds):
            y_val = i + 1
            if k == "tri":
                ax_top.scatter(x, y_val, s=21, marker="^", color=top_color, edgecolors="none", zorder=4)
            else:
                ax_top.scatter(x, y_val, s=21, marker="o", color=top_color, edgecolors="none", zorder=4)
        va = "center" if x == 65 else "bottom"
        ax_top.text(
            x + dx_lbl,
            y_lbl,
            lbl,
            rotation=90,
            ha="center",
            va=va,
            fontsize=8.6,
            color="#111111",
            zorder=5,
        )

    # 关键窗口顶部括号线与说明文字（覆盖 x=62..79）
    ax_top.plot([62.0, 79.0], [49.7, 49.7], color=top_color, lw=1.1, solid_capstyle="butt", clip_on=False)
    ax_top.plot([62.0, 62.0], [49.0, 50.4], color=top_color, lw=1.1, clip_on=False)
    ax_top.plot([79.0, 79.0], [49.0, 50.4], color=top_color, lw=1.1, clip_on=False)
    ax_top.text(70.5, 48.2, "关键窗口", ha="center", va="top", fontsize=10.4, color="#111111")

    # 标题
    ax_top.text(2.0, 50.5, "主样本新发异常事件", ha="left", va="bottom", fontsize=10.6, color="#111111")

    # 图例（左上无边框，纯净无描边图标）
    leg_top = [
        Line2D([0], [0], marker="^", color="none", markerfacecolor=top_color, markeredgecolor="none", markersize=6.8, label="插入/缺失扰动"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=top_color, markeredgecolor="none", markersize=6.5, label="单点数值异常"),
    ]
    ax_top.legend(
        handles=leg_top,
        loc="upper left",
        bbox_to_anchor=(0.032, 0.915),
        frameon=False,
        handletextpad=0.38,
        labelspacing=0.40,
        fontsize=10.0,
    )

    ax_top.set_xlim(0, 141.5)
    ax_top.set_ylim(-0.3, 50.5)
    ax_top.set_xticks([])
    ax_top.set_yticks([0, 10, 20, 30, 40, 50])
    ax_top.set_ylabel("异常频次", fontsize=11.0, labelpad=6, color="#111111")
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["bottom"].set_visible(False)
    ax_top.spines["left"].set_linewidth(1.0)
    ax_top.spines["left"].set_color("#111111")
    ax_top.tick_params(axis="y", direction="out", length=4.8, width=1.0, labelsize=10.5, colors="#111111", pad=3)

    # ==========================================================
    # 2. 中轴：节点序列坐标轴 + 功能区段色块 D1–D6
    # ==========================================================
    ax_mid.set_xlim(0, 141.5)
    ax_mid.set_ylim(-1.0, 1.0)
    ax_mid.patch.set_alpha(0.0)

    # 5 个淡青矩形区段（精确对应原图位置，右长框标 D5–D6 覆盖全部 D1–D6 脱敏）
    segments = [
        (2.0, 15.0, "区段 D1"),
        (56.0, 61.0, "D2"),
        (63.0, 69.0, "D3"),
        (76.0, 79.0, "D4"),
        (85.0, 141.0, "功能区段 D5–D6"),
    ]
    for x0, x1, seg_name in segments:
        rect = Rectangle(
            (x0, -0.56),
            x1 - x0,
            1.16,
            facecolor=band_fill,
            edgecolor=band_edge,
            linewidth=0.95,
            zorder=1,
        )
        ax_mid.add_patch(rect)
        ax_mid.text(
            (x0 + x1) / 2.0,
            0.30,
            seg_name,
            ha="center",
            va="center",
            fontsize=9.2,
            color="#111111",
            zorder=4,
        )

    # 中央水平坐标轴线（y=0）
    ax_mid.plot([0, 141.0], [0.0, 0.0], color="#000000", lw=1.15, zorder=3)
    for xv in range(0, 142):
        if xv % 10 == 0:
            ax_mid.plot([xv, xv], [0.0, -0.17], color="#000000", lw=1.05, zorder=3)
            ax_mid.text(xv, -0.25, f"{xv}", ha="center", va="top", fontsize=7.8, color="#111111", zorder=4)
        else:
            ax_mid.plot([xv, xv], [0.0, -0.09], color="#000000", lw=0.65, zorder=3)

    # 左侧横轴名称
    ax_mid.text(-1.2, -0.02, "节点序号", ha="right", va="center", fontsize=10.4, color="#111111", clip_on=False)

    ax_mid.axis("off")

    # ==========================================================
    # 3. 下半子图：镜像大规模基线异常棒棒糖图（y 轴倒置 0 -> 1,000）
    # ==========================================================
    snv_x, snv_y, indel_x, indel_y = _build_lower_data()

    # 绘制细灰茎杆
    ax_bot.vlines(snv_x, 0.0, snv_y, color=bot_stem, lw=0.75, zorder=2)
    ax_bot.vlines(indel_x, 0.0, indel_y, color=bot_stem, lw=0.75, zorder=2)

    # 分离超长极值点（x=37 处空心圆点，严格还原原图细节！）
    is_extreme = snv_x == 37
    ax_bot.scatter(snv_x[~is_extreme], snv_y[~is_extreme], s=18, marker="o", color=bot_color, edgecolors="none", zorder=4)
    ax_bot.scatter(
        snv_x[is_extreme],
        snv_y[is_extreme],
        s=19,
        marker="o",
        facecolors="#FFFFFF",
        edgecolors=bot_color,
        linewidths=1.0,
        zorder=5,
    )
    ax_bot.scatter(indel_x, indel_y, s=20, marker="v", color=bot_color, edgecolors="none", zorder=4.5)

    # 图例（左下无边框，纯净无描边图标）
    leg_bot = [
        Line2D([0], [0], marker="^", color="none", markerfacecolor=bot_color, markeredgecolor="none", markersize=6.8, label="插入/缺失扰动"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=bot_color, markeredgecolor="none", markersize=6.5, label="单点数值异常"),
    ]
    ax_bot.legend(
        handles=leg_bot,
        loc="lower left",
        bbox_to_anchor=(0.032, 0.140),
        frameon=False,
        handletextpad=0.38,
        labelspacing=0.40,
        fontsize=10.0,
    )

    # 左下角说明标题
    ax_bot.text(1.8, 1054, "大规模基线全量异常记录（低频与常见）", ha="left", va="top", fontsize=10.2, color="#111111")

    ax_bot.set_xlim(0, 141.5)
    ax_bot.set_ylim(1048, -12)  # 倒置 y 轴：0 在顶部，1,000 在底部
    ax_bot.set_xticks([])
    ax_bot.set_yticks([0, 200, 400, 600, 800, 1000])
    ax_bot.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}" if v >= 0 else ""))
    ax_bot.set_ylabel("基准频次", fontsize=11.0, labelpad=4, color="#111111")

    ax_bot.spines["top"].set_visible(False)
    ax_bot.spines["right"].set_visible(False)
    ax_bot.spines["bottom"].set_visible(False)
    ax_bot.spines["left"].set_linewidth(1.0)
    ax_bot.spines["left"].set_color("#111111")
    ax_bot.tick_params(axis="y", direction="out", length=4.8, width=1.0, labelsize=10.5, colors="#111111", pad=3)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.03, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
