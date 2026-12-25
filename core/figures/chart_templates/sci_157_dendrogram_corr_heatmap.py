# -*- coding: utf-8 -*-
"""
d00157 — 多组层次聚类相关系数热图矩阵与结构对比纵排面板
1:1 Matplotlib 纯代码复刻自 Nature 出版级多面板复合热图布局（完全去生物医学术语，通用系统指标表述）。
支持通过环境变量 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """根据环境变量决定默认顶刊配色或动态主题换色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_pal = bool(pal_env or custom_env)
    has_cmap = bool(cmap_env)

    # 默认原图精确配色（冰蓝 / 珊瑚红 / 深青 / 深紫 / 炭灰 / 经典 viridis）
    cmap_a = plt.get_cmap("viridis")
    cmap_c = mcolors.LinearSegmentedColormap.from_list(
        "ice_coral_red",
        [
            (0.00, "#A0D0E0"),
            (0.18, "#AED6E3"),
            (0.30, "#C4C6C6"),
            (0.50, "#DE7D6A"),
            (0.74, "#E24432"),
            (1.00, "#E51610"),
        ],
    )
    dend_colors = ["#1F2B7B", "#146B24", "#000000"]
    binary_fill = "#3B3B3B"
    binary_grid = "#D8D8D8"

    if has_pal:
        pal = get_palette("auto")
        if len(pal) >= 3:
            dend_colors = [pal[0], pal[1], pal[2]]
        elif len(pal) >= 1:
            dend_colors = [pal[0], pal[0], "#222222"]
        binary_fill = pal[3] if len(pal) >= 4 else pal[0]
        if not has_cmap:
            c0 = pal[0]
            c1 = pal[1] if len(pal) > 1 else "#DE5B49"
            c2 = pal[2] if len(pal) > 2 else "#2E8589"
            c3 = pal[3] if len(pal) > 3 else "#443D6A"
            cmap_a = mcolors.LinearSegmentedColormap.from_list("pal_a", [c3, c2, "#F2F2F2", c1])
            cmap_c = mcolors.LinearSegmentedColormap.from_list("pal_c", [c0, "#EAEAEA", c1])

    if has_cmap:
        user_cmap = plt.get_cmap(cmap_env)
        cmap_c = user_cmap
        if not has_pal:
            # 保持与原图 viridis 的显著差异时同步切换 panel a
            cmap_a = user_cmap
        else:
            cmap_a = user_cmap

    return cmap_a, cmap_c, dend_colors, binary_fill, binary_grid


def _draw_top_dendrogram(ax, dend_colors):
    """绘制面板 a 顶部的 11 叶层次聚类树（蓝 / 绿 / 黑三支配色）。"""
    c_blue, c_green, c_black = dend_colors

    def seg(x1, x2, y, col, lw=1.25):
        ax.plot([x1, x2], [y, y], color=col, lw=lw, solid_capstyle="projecting")

    def vseg(x, y1, y2, col, lw=1.25):
        ax.plot([x, x], [y1, y2], color=col, lw=lw, solid_capstyle="projecting")

    # 左侧蓝支: (0, 1)
    vseg(0, 0.0, 0.36, c_blue)
    vseg(1, 0.0, 0.36, c_blue)
    seg(0, 1, 0.36, c_blue)
    vseg(0.5, 0.36, 0.80, c_black)

    # 中部绿支: ((2, 3), (4, 5))
    vseg(2, 0.0, 0.28, c_green)
    vseg(3, 0.0, 0.28, c_green)
    seg(2, 3, 0.28, c_green)
    vseg(2.5, 0.28, 0.44, c_green)

    vseg(4, 0.0, 0.20, c_green)
    vseg(5, 0.0, 0.20, c_green)
    seg(4, 5, 0.20, c_green)
    vseg(4.5, 0.20, 0.44, c_green)

    seg(2.5, 4.5, 0.44, c_green)
    vseg(3.5, 0.44, 0.80, c_green)

    # 左+中合并
    seg(0.5, 3.5, 0.80, c_black)
    vseg(2.0, 0.80, 0.96, c_black)

    # 右侧黑支: ((6, 7), (8, (9, 10)))
    vseg(6, 0.0, 0.40, c_black)
    vseg(7, 0.0, 0.40, c_black)
    seg(6, 7, 0.40, c_black)
    vseg(6.5, 0.40, 0.66, c_black)

    vseg(9, 0.0, 0.22, c_black)
    vseg(10, 0.0, 0.22, c_black)
    seg(9, 10, 0.22, c_black)
    vseg(9.5, 0.22, 0.45, c_black)

    vseg(8, 0.0, 0.45, c_black)
    seg(8, 9.5, 0.45, c_black)
    vseg(8.75, 0.45, 0.66, c_black)

    seg(6.5, 8.75, 0.66, c_black)
    vseg(7.625, 0.66, 0.96, c_black)

    # 顶层主合并
    seg(2.0, 7.625, 0.96, c_black)

    ax.set_xlim(-0.5, 10.5)
    ax.set_ylim(0.0, 1.04)
    ax.axis("off")


def _draw_right_dendrogram(ax, color="#000000"):
    """绘制面板 a 右侧的 13 叶层次聚类树（y=0 为顶部，y=12 为底部）。"""
    def hseg(y, x1, x2, lw=1.15):
        ax.plot([x1, x2], [y, y], color=color, lw=lw, solid_capstyle="projecting")

    def vseg(x, y1, y2, lw=1.15):
        ax.plot([x, x], [y1, y2], color=color, lw=lw, solid_capstyle="projecting")

    # (1, 2)
    hseg(1, 0.0, 0.20)
    hseg(2, 0.0, 0.20)
    vseg(0.20, 1, 2)
    y12 = 1.5

    # (4, 5)
    hseg(4, 0.0, 0.16)
    hseg(5, 0.0, 0.16)
    vseg(0.16, 4, 5)
    y45 = 4.5

    # (3, (4,5))
    hseg(3, 0.0, 0.30)
    hseg(y45, 0.16, 0.30)
    vseg(0.30, 3, y45)
    y345 = 3.75

    # ((1,2), (3,4,5))
    hseg(y12, 0.20, 0.44)
    hseg(y345, 0.30, 0.44)
    vseg(0.44, y12, y345)
    y1_5 = 2.625

    # (6, 7) -> 与 (1..5) 合并
    hseg(6, 0.0, 0.28)
    hseg(7, 0.0, 0.28)
    vseg(0.28, 6, 7)
    y67 = 6.5

    hseg(y1_5, 0.44, 0.58)
    hseg(y67, 0.28, 0.58)
    vseg(0.58, y1_5, y67)
    y1_7 = 4.56

    # (9, 10) -> 与 8 合并
    hseg(9, 0.0, 0.22)
    hseg(10, 0.0, 0.22)
    vseg(0.22, 9, 10)
    y910 = 9.5

    hseg(8, 0.0, 0.36)
    hseg(y910, 0.22, 0.36)
    vseg(0.36, 8, y910)
    y8_10 = 8.75

    # 11 加入 (8..10)
    hseg(11, 0.0, 0.48)
    hseg(y8_10, 0.36, 0.48)
    vseg(0.48, y8_10, 11)
    y8_11 = 9.875

    # (1..7) 与 (8..11) 合并
    hseg(y1_7, 0.58, 0.72)
    hseg(y8_11, 0.48, 0.72)
    vseg(0.72, y1_7, y8_11)
    y1_11 = 7.22

    # 12 加入 (1..11)
    hseg(12, 0.0, 0.84)
    hseg(y1_11, 0.72, 0.84)
    vseg(0.84, y1_11, 12)
    y1_12 = 9.61

    # 0 加入根部
    hseg(0, 0.0, 0.94)
    hseg(y1_12, 0.84, 0.94)
    vseg(0.94, 0, y1_12)

    ax.set_xlim(0.0, 1.02)
    ax.set_ylim(12.5, -0.5)
    ax.axis("off")


def _draw_sub_heatmap(fig, rect, cb_rect, data, stars, row_labels, col_labels,
                      title, vmax, ticks, cmap_c, norm_vmin=0.0):
    """绘制面板 c 的单个发散配色热图子面板及其顶置水平色条与显著性星号。"""
    ax = fig.add_axes(rect)
    nrows, ncols = data.shape

    im = ax.imshow(
        data,
        cmap=cmap_c,
        vmin=norm_vmin,
        vmax=vmax,
        aspect="auto",
        interpolation="nearest",
    )

    ax.set_xticks(np.arange(ncols))
    ax.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=7.6)
    ax.set_yticks(np.arange(nrows))
    ax.set_yticklabels(row_labels, fontsize=8.0)
    ax.tick_params(axis="both", length=2.8, width=0.7, pad=2.0)

    for spine in ax.spines.values():
        spine.set_linewidth(0.7)
        spine.set_color("#222222")

    # 显著性星号标注（使用精简字号确保相邻单元格零重叠）
    for (r, c), mark in stars.items():
        ax.text(
            c, r + 0.05, mark,
            ha="center", va="center",
            color="#111111", fontsize=6.2, fontweight="normal",
        )

    # 子图标题（置于热图正上方左侧偏移，避免与色条碰撞）
    title_x = rect[0] + rect[2] * 0.34
    title_y = rect[1] + rect[3] + 0.008
    fig.text(title_x, title_y, title, ha="center", va="bottom", fontsize=9.2, color="#111111")

    # 顶置紧凑水平色条
    cax = fig.add_axes(cb_rect)
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.outline.set_linewidth(0.0)
    cax.xaxis.set_ticks_position("top")
    cb.set_ticks(ticks)
    cb.set_ticklabels([
        (f"{t:.1f}" if title in ("序列B2", "序列B4") and t > 0 else f"{int(t)}")
        for t in ticks
    ])
    cax.tick_params(axis="x", length=0, pad=1.8, labelsize=7.5)
    return ax


def build_figure():
    cmap_a, cmap_c, dend_colors, binary_fill, binary_grid = _resolve_theme()

    # 1046 x 1655 -> aspect ratio 0.6320
    fig = plt.figure(figsize=(8.0, 12.66), facecolor="#FFFFFF")

    # =========================================================================
    # 通用脱敏标签定义
    # =========================================================================
    cond_labels = ["工况A1", "工况A2", "序列B1", "序列B2", "序列B3", "序列B4",
                   "脉冲C1", "脉冲C2", "激励D1", "激励D2", "激励D3"]
    ind_labels_a = [
        "指标01", "指标02", "指标03", "指标04", "指标05", "指标06", "指标07",
        "指标08", "指标09", "指标10", "指标11", "指标12", "指标13",
    ]
    factor_labels_b = [
        "压力基准值", "采样频率", "壳体周长", "质量密度比", "热负荷输入",
        "历史状态甲", "辅助溶剂量", "累计扰动量", "末次停机间隔", "累计运行时长", "运行模式状态",
    ]

    # 面板 c 的列标签（与面板 a 的 13 个响应指标保持严格对应）
    cols_12 = ["指标06", "指标10", "指标12", "指标01", "指标11", "指标02",
               "指标05", "指标08", "指标09", "指标04", "指标03", "指标07"]
    cols_11 = ["指标06", "指标10", "指标12", "指标01", "指标11", "指标02",
               "指标05", "指标08", "指标09", "指标04", "指标07"]
    cols_7 = ["指标06", "指标12", "指标01", "指标02", "指标05", "指标13", "指标07"]

    # =========================================================================
    # 面板 a：层次聚类标准化差异热图
    # =========================================================================
    fig.text(0.015, 0.972, "a", fontsize=14.5, fontweight="bold", ha="left", va="top")

    data_a = np.array([
        # A1    A2    B1    B2    B3    B4    C1    C2    D1    D2    D3
        [ 0.10, -0.55,  0.42,  0.65, -0.10,  0.02, -0.60, -0.68, -0.82, -0.70,  1.88],  # 01
        [ 0.18, -0.62,  0.88,  1.72,  0.28,  0.06, -0.92, -0.88, -1.02, -0.78, -0.72],  # 02
        [ 0.08, -0.54,  1.05,  1.28,  0.62,  0.74, -1.08, -1.05, -0.98, -0.90, -0.82],  # 03
        [ 0.22,  0.10,  0.58,  0.78,  0.82,  0.88, -0.76, -0.78, -0.82, -0.76, -0.84],  # 04
        [ 0.06, -0.38,  0.56,  1.24,  1.38,  1.30, -0.72, -0.82, -0.78, -0.64, -0.72],  # 05
        [-0.08, -0.48,  0.72,  0.96,  1.34,  1.18, -0.70, -0.80, -0.84, -0.70, -0.68],  # 06
        [ 0.20, -0.42,  0.90,  0.98,  0.38,  0.52, -0.62, -0.74, -0.86,  0.94, -0.74],  # 07
        [ 0.42,  0.18,  1.12,  0.56,  0.22,  0.30, -0.58, -0.88, -0.92, -0.62, -0.72],  # 08
        [ 1.32,  1.62,  0.78, -0.08,  0.20,  0.18, -0.78, -0.88, -1.04, -0.82, -0.92],  # 09
        [ 1.64,  0.74,  0.58,  0.10,  0.58,  0.92, -0.58, -0.78, -1.02, -0.92, -0.94],  # 10
        [ 1.52,  0.28,  0.28,  0.38,  0.64,  0.58, -0.48, -0.72, -1.00, -1.02, -0.84],  # 11
        [ 0.80,  0.08,  0.08,  0.00, -0.10,  0.10,  0.22,  0.10,  2.52, -0.82, -0.90],  # 12
        [-0.38, -0.22,  0.10, -0.32, -0.42, -0.20,  2.65,  0.62, -0.62, -0.72, -0.80],  # 13
    ])

    ax_top_d = fig.add_axes([0.102, 0.926, 0.264, 0.056])
    _draw_top_dendrogram(ax_top_d, dend_colors)

    ax_a = fig.add_axes([0.102, 0.748, 0.264, 0.178])
    im_a = ax_a.imshow(data_a, cmap=cmap_a, vmin=-1.35, vmax=2.65, aspect="auto", interpolation="nearest")
    ax_a.set_xticks(np.arange(11))
    ax_a.set_xticklabels(cond_labels, rotation=90, ha="center", va="top", fontsize=7.6)
    ax_a.set_yticks(np.arange(13))
    ax_a.set_yticklabels(ind_labels_a, fontsize=7.8)
    ax_a.set_ylabel("响应指标", fontsize=9.0, labelpad=4.0)
    ax_a.tick_params(axis="both", length=2.4, width=0.65, pad=2.0)
    for spine in ax_a.spines.values():
        spine.set_linewidth(0.7)
        spine.set_color("#222222")

    ax_right_d = fig.add_axes([0.366, 0.748, 0.064, 0.178])
    _draw_right_dendrogram(ax_right_d, color="#000000")

    # 面板 a 垂直色条（位于热图右侧、与旋转 x 轴标签齐平）
    cax_a = fig.add_axes([0.398, 0.686, 0.013, 0.058])
    cb_a = fig.colorbar(im_a, cax=cax_a, orientation="vertical")
    cb_a.outline.set_linewidth(0.55)
    cax_a.yaxis.set_ticks_position("left")
    cb_a.set_ticks([-1, 0, 1, 2])
    cb_a.set_ticklabels(["-1", "0", "1", "2"])
    cax_a.tick_params(axis="y", length=1.8, width=0.55, pad=1.8, labelsize=7.5)
    fig.text(0.422, 0.715, "标准化对数\n均值差异", rotation=90, ha="left", va="center",
             fontsize=7.3, linespacing=1.18, color="#111111")

    # 面板 a 底部四组下划线分组标签
    group_specs = [
        (0, 1, "类型I"),
        (2, 5, "类型II\n激励组"),
        (6, 7, "类型III"),
        (8, 10, "类型IV"),
    ]
    x0_a, w_a = 0.102, 0.264
    y_bar = 0.695
    for c_start, c_end, g_label in group_specs:
        xl = x0_a + (c_start + 0.08) / 11.0 * w_a
        xr = x0_a + (c_end + 0.92) / 11.0 * w_a
        xm = 0.5 * (xl + xr)
        fig.lines.append(
            plt.Line2D([xl, xr], [y_bar, y_bar], transform=fig.transFigure,
                       color="#222222", lw=0.85)
        )
        fig.text(xm, y_bar - 0.005, g_label, ha="center", va="top",
                 fontsize=7.6, linespacing=1.15, color="#111111")

    # =========================================================================
    # 面板 b：二值显著关联矩阵
    # =========================================================================
    fig.text(0.502, 0.972, "b", fontsize=14.5, fontweight="bold", ha="left", va="top")

    mat_b = np.zeros((11, 11), dtype=float)
    mat_b[0, 5] = 1         # 压力基准值: B4
    mat_b[1, 5] = 1         # 采样频率: B4
    mat_b[2, [0, 5]] = 1    # 壳体周长: A1, B4
    mat_b[3, [0, 5]] = 1    # 质量密度比: A1, B4
    mat_b[4, 0] = 1         # 热负荷输入: A1
    mat_b[5, [0, 1]] = 1    # 历史状态甲: A1, A2
    mat_b[6, 6] = 1         # 辅助溶剂量: C1
    mat_b[7, [0, 1, 3]] = 1 # 累计扰动量: A1, A2, B2
    mat_b[8, [0, 1, 2, 3]] = 1
    mat_b[9, [0, 1, 2, 3]] = 1
    mat_b[10, [0, 1, 2, 3]] = 1

    ax_b = fig.add_axes([0.640, 0.748, 0.332, 0.178])
    cmap_b = mcolors.ListedColormap(["#FFFFFF", binary_fill])
    ax_b.imshow(mat_b, cmap=cmap_b, vmin=0, vmax=1, aspect="auto", interpolation="nearest")

    # 细网格线
    ax_b.set_xticks(np.arange(-0.5, 11, 1), minor=True)
    ax_b.set_yticks(np.arange(-0.5, 11, 1), minor=True)
    ax_b.grid(which="minor", color=binary_grid, linestyle="-", linewidth=0.65)
    ax_b.tick_params(which="minor", length=0)

    ax_b.set_xticks(np.arange(11))
    ax_b.set_xticklabels(cond_labels, rotation=90, ha="center", va="top", fontsize=7.6)
    ax_b.set_yticks(np.arange(11))
    ax_b.set_yticklabels(factor_labels_b, fontsize=8.0)
    ax_b.tick_params(axis="both", length=2.4, width=0.65, pad=2.0)
    for spine in ax_b.spines.values():
        spine.set_linewidth(0.7)
        spine.set_color("#C0C0C0")

    # =========================================================================
    # 面板 c：6 个多工况显著关联热图（3 × 2 网格）
    # =========================================================================
    fig.text(0.015, 0.625, "c", fontsize=14.5, fontweight="bold", ha="left", va="top")

    # --- 1) 工况A1 (8 x 12, vmax=20) ---
    d_a1 = np.zeros((8, 12))
    d_a1[0, 1] = 8.6; d_a1[0, 2] = 11.4; d_a1[0, 11] = 20.0
    d_a1[1, 2] = 3.5; d_a1[1, 4] = 5.4
    d_a1[2, 4] = 4.9; d_a1[2, 9] = 1.6
    d_a1[3, 1] = 4.6; d_a1[3, 4] = 4.5; d_a1[3, 8] = 6.8
    d_a1[4, 1] = 4.7; d_a1[4, 4] = 6.0; d_a1[4, 7] = 4.1; d_a1[4, 8] = 9.9
    d_a1[5, 1] = 5.2; d_a1[5, 4] = 7.1; d_a1[5, 7] = 4.8; d_a1[5, 8] = 10.6
    d_a1[6, 1] = 4.8; d_a1[6, 4] = 6.2; d_a1[6, 7] = 4.1; d_a1[6, 8] = 9.6
    d_a1[7, 8] = 4.9
    d_a1[7, 1] = 1.8; d_a1[7, 4] = 1.6
    stars_a1 = {
        (0, 1): "***", (0, 2): "***", (0, 11): "***",
        (1, 2): "*", (1, 4): "**",
        (2, 4): "**",
        (3, 1): "**", (3, 4): "**", (3, 8): "***",
        (4, 1): "**", (4, 4): "***", (4, 7): "**", (4, 8): "***",
        (5, 1): "***", (5, 4): "***", (5, 7): "***", (5, 8): "***",
        (6, 1): "**", (6, 4): "***", (6, 7): "**", (6, 8): "***",
        (7, 8): "**",
    }
    _draw_sub_heatmap(
        fig,
        rect=[0.268, 0.470, 0.242, 0.132],
        cb_rect=[0.408, 0.610, 0.102, 0.008],
        data=d_a1, stars=stars_a1,
        row_labels=["历史状态甲", "质量密度比", "壳体周长", "累计扰动量",
                    "累计运行时长", "末次停机间隔", "运行模式状态", "热负荷输入"],
        col_labels=cols_12, title="工况A1", vmax=20.0, ticks=[0, 10, 20],
        cmap_c=cmap_c,
    )

    # --- 2) 工况A2 (5 x 11, vmax=6) ---
    d_a2 = np.zeros((5, 11))
    d_a2[0, 1] = 2.1; d_a2[0, 2] = 3.9; d_a2[0, 3] = 0.9; d_a2[0, 4] = 1.1; d_a2[0, 10] = 5.9
    d_a2[1, 1] = 1.9; d_a2[1, 4] = 1.5; d_a2[1, 8] = 4.0
    d_a2[2, 1] = 0.9; d_a2[2, 4] = 2.8; d_a2[2, 8] = 4.3
    d_a2[3, 4] = 4.2; d_a2[3, 7] = 2.2; d_a2[3, 8] = 4.4
    d_a2[4, 4] = 3.8; d_a2[4, 7] = 2.0; d_a2[4, 8] = 4.1
    stars_a2 = {
        (0, 1): "*", (0, 2): "***", (0, 10): "***",
        (1, 8): "***",
        (2, 4): "**", (2, 8): "***",
        (3, 4): "***", (3, 7): "*", (3, 8): "***",
        (4, 4): "***", (4, 7): "*", (4, 8): "***",
    }
    _draw_sub_heatmap(
        fig,
        rect=[0.734, 0.470, 0.242, 0.132],
        cb_rect=[0.884, 0.610, 0.092, 0.008],
        data=d_a2, stars=stars_a2,
        row_labels=["历史状态甲", "累计扰动量", "累计运行时长", "末次停机间隔", "运行模式状态"],
        col_labels=cols_11, title="工况A2", vmax=6.0, ticks=[0, 2, 4, 6],
        cmap_c=cmap_c,
    )

    # --- 3) 序列B1 (3 x 12, vmax=8) ---
    d_b1 = np.zeros((3, 12))
    d_b1[0, 0] = 4.7; d_b1[0, 6] = 3.6
    d_b1[1, 0] = 4.1; d_b1[1, 6] = 2.8
    d_b1[2, 0] = 7.9; d_b1[2, 4] = 1.9; d_b1[2, 6] = 2.9
    stars_b1 = {
        (0, 0): "***", (0, 6): "**",
        (1, 0): "**", (1, 6): "*",
        (2, 0): "***", (2, 6): "*",
    }
    _draw_sub_heatmap(
        fig,
        rect=[0.268, 0.262, 0.242, 0.128],
        cb_rect=[0.418, 0.398, 0.092, 0.008],
        data=d_b1, stars=stars_b1,
        row_labels=["累计运行时长", "末次停机间隔", "运行模式状态"],
        col_labels=cols_12, title="序列B1", vmax=8.0, ticks=[0, 2, 4, 6, 8],
        cmap_c=cmap_c,
    )

    # --- 4) 序列B2 (4 x 12, vmax=10) ---
    d_b2 = np.zeros((4, 12))
    d_b2[0, 0] = 4.4; d_b2[0, 6] = 2.5
    d_b2[1, 0] = 6.2; d_b2[1, 6] = 5.4
    d_b2[2, 0] = 5.9; d_b2[2, 4] = 2.2; d_b2[2, 6] = 4.5
    d_b2[3, 0] = 9.8; d_b2[3, 4] = 2.2; d_b2[3, 6] = 8.1; d_b2[3, 10] = 3.2
    stars_b2 = {
        (0, 0): "***",
        (1, 0): "***", (1, 6): "***",
        (2, 0): "***", (2, 6): "***",
        (3, 0): "***", (3, 6): "***", (3, 10): "*",
    }
    _draw_sub_heatmap(
        fig,
        rect=[0.734, 0.262, 0.242, 0.128],
        cb_rect=[0.874, 0.398, 0.102, 0.008],
        data=d_b2, stars=stars_b2,
        row_labels=["累计扰动量", "累计运行时长", "末次停机间隔", "运行模式状态"],
        col_labels=cols_12, title="序列B2", vmax=10.0, ticks=[0, 5.0, 10.0],
        cmap_c=cmap_c,
    )

    # --- 5) 序列B4 (4 x 12, vmax=2.0) ---
    d_b4 = np.zeros((4, 12))
    d_b4[0, 1] = 0.92; d_b4[0, 2] = 1.48; d_b4[0, 11] = 0.92
    d_b4[1, 1] = 0.80; d_b4[1, 9] = 0.62; d_b4[1, 11] = 1.92
    d_b4[2, 0] = 1.84; d_b4[2, 4] = 0.42; d_b4[2, 10] = 0.40
    d_b4[3, 0] = 1.96; d_b4[3, 10] = 0.45
    stars_b4 = {
        (0, 2): "**",
        (1, 11): "**",
        (2, 0): "**",
        (3, 0): "**",
    }
    _draw_sub_heatmap(
        fig,
        rect=[0.268, 0.054, 0.242, 0.128],
        cb_rect=[0.408, 0.190, 0.102, 0.008],
        data=d_b4, stars=stars_b4,
        row_labels=["压力基准值", "采样频率", "质量密度比", "壳体周长"],
        col_labels=cols_12, title="序列B4", vmax=2.0, ticks=[0, 1.0, 2.0],
        cmap_c=cmap_c,
    )

    # --- 6) 脉冲C1 (2 x 7, vmax=5) ---
    d_c1 = np.zeros((2, 7))
    d_c1[0, 1] = 1.45; d_c1[0, 5] = 4.82; d_c1[0, 6] = 1.42
    d_c1[1, 3] = 1.45; d_c1[1, 5] = 3.22
    stars_c1 = {
        (0, 5): "***",
        (1, 5): "**",
    }
    _draw_sub_heatmap(
        fig,
        rect=[0.734, 0.054, 0.242, 0.128],
        cb_rect=[0.884, 0.190, 0.092, 0.008],
        data=d_c1, stars=stars_c1,
        row_labels=["运行模式状态", "辅助溶剂量"],
        col_labels=cols_7, title="脉冲C1", vmax=5.0, ticks=[0, 1, 2, 3, 4, 5],
        cmap_c=cmap_c,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
