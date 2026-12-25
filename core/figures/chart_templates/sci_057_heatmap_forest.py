# -*- coding: utf-8 -*-
"""1:1 replication of Nature figure 08507_nature_Fig2 (d00057):
多类别系统异常富集热图与森林误差棒联排矩阵。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette


def _setup_rcparams() -> None:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["font.size"] = 9.5


def _resolve_theme():
    """Return (cmap, forest_colors, bg_gray).
    Defaults strictly to exact colors sampled from 08507_nature_Fig2.png.
    Switches dynamically when NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP is set.
    """
    orig_stops = [
        "#B22D8E", "#C6407F", "#D8576B", "#E76C5C",
        "#F3854A", "#F9A23B", "#FEBC2A", "#F9DE21",
    ]
    orig_cmap = LinearSegmentedColormap.from_list("nature_fig2_plasma", orig_stops, N=256)
    orig_forest = ["#B8A2CE", "#E6A126", "#1B5E89", "#8EC6C7"]

    cmap_env = os.environ.get("NMA_FIG_CMAP")
    pal_env = os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")

    if cmap_env:
        try:
            cmap = plt.get_cmap(cmap_env)
        except Exception:
            cmap = orig_cmap
    else:
        cmap = orig_cmap

    if pal_env:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.extend(pal)
        forest_colors = [pal[4 % len(pal)], pal[1 % len(pal)], pal[3 % len(pal)], pal[2 % len(pal)]]
        if not cmap_env:
            cmap = LinearSegmentedColormap.from_list("custom_pal_ramp", [pal[3 % len(pal)], pal[1 % len(pal)], pal[0]], N=256)
    else:
        forest_colors = orig_forest

    return cmap, forest_colors, "#C0C0C0"


def _build_data():
    """Curated synthetic data faithfully mirroring density, scale, and significance pattern of Nature Fig2."""
    # Desensitized system anomaly categories (13 rows: row 0 = summary, rows 1..12 = categories)
    rows_abc = ["汇总", "失稳", "漂移", "过载", "阻塞", "振动", "谐波", "退化", "畸变", "时延", "泄漏", "抖动", "噪声"]
    rows_d = ["均值"] + rows_abc[1:]

    # Panel a: (13, 4) Jaccard-like consistency index in [0.18, 0.72] and integer hit counts
    a_counts = np.array([
        [1494, 1254, 2470, 3003],
        [237,  204,  408,  540],
        [504,  399,  828,  1052],
        [176,  150,  277,  345],
        [145,  130,  276,  317],
        [53,   44,   100,  130],
        [56,   50,   108,  143],
        [74,   66,   119,  143],
        [58,   50,   111,  165],
        [43,   29,   80,   118],
        [436,  324,  700,  874],
        [129,  93,   214,  266],
        [119,  78,   191,  246],
    ], dtype=int)

    # Matching visual square sizes & colors: left 2 cols magenta/berry (~0.24-0.38), col 3 amber (~0.52-0.58), col 4 bright yellow (~0.64-0.72)
    a_vals = np.array([
        [0.36, 0.30, 0.56, 0.69],
        [0.35, 0.29, 0.56, 0.69],
        [0.37, 0.28, 0.56, 0.71],
        [0.34, 0.29, 0.55, 0.67],
        [0.31, 0.28, 0.57, 0.66],
        [0.29, 0.23, 0.53, 0.68],
        [0.28, 0.24, 0.51, 0.68],
        [0.34, 0.29, 0.54, 0.66],
        [0.25, 0.22, 0.48, 0.68],
        [0.31, 0.20, 0.53, 0.70],
        [0.36, 0.26, 0.56, 0.69],
        [0.34, 0.23, 0.55, 0.68],
        [0.35, 0.22, 0.53, 0.69],
    ], dtype=float)

    # Panel b: 13 rows x 4 methods -> (point_est, ci_low, ci_high, size_val, stars)
    b_data = [
        # 汇总
        [(1.25, 1.15, 1.37, 500, "***"), (1.33, 1.21, 1.46, 440, "***"), (1.50, 1.38, 1.63, 720, "***"), (1.62, 1.50, 1.75, 820, "***")],
        # 失稳
        [(1.34, 1.07, 1.69, 250, "*"),   (1.28, 1.00, 1.64, 210, ""),    (1.31, 1.10, 1.56, 360, "**"),  (1.48, 1.26, 1.74, 420, "***")],
        # 漂移
        [(1.18, 0.96, 1.46, 360, ""),    (1.42, 1.18, 1.72, 300, "**"),  (1.36, 1.20, 1.55, 560, "***"), (1.52, 1.35, 1.72, 650, "***")],
        # 过载
        [(1.02, 0.73, 1.43, 210, ""),    (1.45, 1.08, 1.94, 190, "*"),   (1.31, 1.08, 1.59, 320, "*"),   (1.44, 1.19, 1.74, 380, "***")],
        # 阻塞
        [(1.25, 0.92, 1.70, 220, ""),    (1.30, 0.94, 1.80, 190, ""),    (1.47, 1.21, 1.79, 340, "***"), (1.60, 1.32, 1.93, 400, "***")],
        # 振动
        [(1.36, 0.95, 1.96, 140, ""),    (1.37, 0.91, 2.06, 130, ""),    (1.29, 1.00, 1.66, 210, "*"),   (1.38, 1.08, 1.76, 260, "**")],
        # 谐波
        [(1.38, 0.92, 2.08, 140, ""),    (1.01, 0.63, 1.62, 130, ""),    (1.18, 0.90, 1.55, 200, ""),    (1.40, 1.09, 1.79, 250, "**")],
        # 退化
        [(1.63, 1.09, 2.43, 150, "*"),   (1.85, 1.24, 2.75, 140, "**"),  (1.61, 1.28, 2.03, 240, "***"), (1.46, 1.17, 1.83, 280, "**")],
        # 畸变
        [(1.71, 1.22, 2.39, 150, "*"),   (1.20, 0.81, 1.79, 140, ""),    (1.48, 1.17, 1.88, 230, "**"),  (1.56, 1.24, 1.96, 290, "***")],
        # 时延
        [(1.39, 0.95, 2.04, 140, ""),    (1.03, 0.62, 1.72, 120, ""),    (1.32, 1.01, 1.73, 200, "*"),   (1.54, 1.19, 2.00, 260, "***")],
        # 泄漏
        [(1.17, 0.96, 1.43, 320, ""),    (0.92, 0.70, 1.21, 270, ""),    (1.28, 1.10, 1.49, 480, "**"),  (1.38, 1.19, 1.60, 560, "***")],
        # 抖动
        [(1.44, 1.07, 1.94, 200, "*"),   (1.27, 0.91, 1.78, 170, ""),    (1.26, 1.01, 1.57, 300, "*"),   (1.36, 1.10, 1.68, 350, "**")],
        # 噪声
        [(1.53, 1.13, 2.06, 190, "*"),   (1.45, 1.06, 1.98, 170, "*"),   (1.43, 1.16, 1.76, 290, "**"),  (1.57, 1.28, 1.92, 340, "***")],
    ]

    # Panel c: 13 rows x 2 contrasts -> (point_est, ci_low, ci_high, size_val, stars)
    c_data = [
        # 汇总
        [(2.22, 1.75, 2.81, 380, "***"), (2.68, 2.13, 3.37, 420, "***")],
        # 失稳
        [(2.78, 1.72, 4.49, 220, "***"), (3.44, 2.15, 5.51, 280, "***")],
        # 漂移
        [(2.18, 1.51, 3.16, 310, "***"), (2.77, 1.96, 3.92, 370, "***")],
        # 过载
        [(3.12, 1.72, 5.68, 170, "***"), (3.72, 2.09, 6.62, 220, "***")],
        # 阻塞
        [(2.31, 1.26, 4.25, 180, "**"),  (3.15, 1.74, 5.71, 230, "***")],
        # 振动
        [(2.58, 1.15, 5.81, 120, "*"),   (2.85, 1.32, 6.18, 150, "**")],
        # 谐波
        [(1.30, 0.56, 3.04, 120, ""),    (2.14, 1.02, 4.49, 150, "*")],
        # 退化
        [(2.93, 1.38, 6.23, 140, "**"),  (3.86, 1.85, 8.05, 180, "***")],
        # 畸变
        [(2.66, 1.12, 6.32, 140, "*"),   (4.56, 1.96, 10.60, 190, "***")],
        # 时延
        [(1.60, 0.58, 4.43, 110, ""),    (2.12, 0.86, 5.21, 140, "")],
        # 泄漏
        [(2.41, 1.65, 3.53, 290, "***"), (2.94, 2.04, 4.24, 340, "***")],
        # 抖动
        [(2.88, 1.56, 5.31, 180, "***"), (3.24, 1.78, 5.89, 230, "***")],
        # 噪声
        [(1.86, 1.02, 3.40, 180, "*"),   (2.74, 1.52, 4.94, 230, "***")],
    ]

    # Panel d: (13, 3) color metric (density per region) & dual integer labels (None for row 0 average)
    d_vals = np.array([
        [1.05, 1.35, 1.39],
        [1.04, 1.40, 1.48],
        [1.10, 1.54, 1.60],
        [1.08, 1.52, 1.58],
        [1.05, 1.51, 1.56],
        [1.02, 1.34, 1.33],
        [1.07, 1.44, 1.49],
        [1.11, 1.41, 1.46],
        [1.01, 1.21, 1.23],
        [1.02, 1.27, 1.30],
        [1.08, 1.44, 1.55],
        [1.05, 1.28, 1.26],
        [1.04, 1.28, 1.30],
    ], dtype=float)

    d_pairs = [
        None,  # row 0 shows float values: 1.05, 1.35, 1.39
        [(97, 97),   (249, 185), (382, 265)],
        [(199, 180), (548, 357), (762, 473)],
        [(66, 61),   (172, 115), (234, 149)],
        [(61, 58),   (178, 120), (230, 149)],
        [(17, 17),   (50, 38),   (86, 67)],
        [(26, 24),   (66, 46),   (88, 60)],
        [(29, 26),   (66, 48),   (101, 71)],
        [(25, 25),   (77, 67),   (115, 99)],
        [(8, 8),     (40, 33),   (66, 54)],
        [(173, 161), (488, 344), (690, 450)],
        [(43, 41),   (140, 113), (180, 150)],
        [(43, 41),   (117, 94),  (171, 136)],
    ]

    return rows_abc, rows_d, a_counts, a_vals, b_data, c_data, d_vals, d_pairs


def _luminance(rgba) -> float:
    r, g, b = rgba[0], rgba[1], rgba[2]
    return 0.299 * r + 0.587 * g + 0.114 * b


def build_figure() -> plt.Figure:
    _setup_rcparams()
    cmap, forest_colors, bg_gray = _resolve_theme()
    rows_abc, rows_d, a_counts, a_vals, b_data, c_data, d_vals, d_pairs = _build_data()

    # Exact aspect ratio 2167 / 1291 = 1.6785
    fig = plt.figure(figsize=(13.6, 8.10), facecolor="#FFFFFF")

    # Shared vertical span for all 4 panels (13 rows)
    y_bot = 0.228
    height = 0.728
    n_rows = 13

    # Exact horizontal positions matching 08507_nature_Fig2.png
    ax_a = fig.add_axes([0.072, y_bot, 0.132, height], facecolor=bg_gray)
    ax_b = fig.add_axes([0.285, y_bot, 0.242, height], facecolor="#FFFFFF")
    ax_c = fig.add_axes([0.612, y_bot, 0.200, height], facecolor="#FFFFFF")
    ax_d = fig.add_axes([0.892, y_bot, 0.098, height], facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: Scaled-square consistency heatmap (13 x 4)
    # =========================================================================
    norm_a = Normalize(vmin=0.18, vmax=0.72)
    ax_a.set_xlim(-0.5, 3.5)
    ax_a.set_ylim(n_rows - 0.5, -0.5)
    ax_a.set_facecolor(bg_gray)

    # Outer & cell grid borders (exact Nature box style)
    for r in range(n_rows):
        for c in range(4):
            val = a_vals[r, c]
            cnt = a_counts[r, c]
            # Background cell border
            ax_a.add_patch(Rectangle(
                (c - 0.5, r - 0.5), 1.0, 1.0,
                facecolor=bg_gray, edgecolor="#111111", linewidth=0.75, zorder=1,
            ))
            # Scaled colored square inside cell
            side = 0.52 + 0.34 * np.clip((val - 0.18) / (0.72 - 0.18), 0.0, 1.0)
            rgba = cmap(norm_a(val))
            ax_a.add_patch(Rectangle(
                (c - side / 2.0, r - side / 2.0), side, side,
                facecolor=rgba, edgecolor="#111111", linewidth=0.65, zorder=2,
            ))
            txt_color = "#FFFFFF" if _luminance(rgba) < 0.53 else "#111111"
            cnt_str = f"{cnt:,}" if cnt >= 1000 else str(cnt)
            fs_cnt = 7.6 if cnt >= 1000 else 8.4
            ax_a.text(
                c, r, cnt_str,
                ha="center", va="center",
                fontsize=fs_cnt, color=txt_color, zorder=3,
            )

    ax_a.set_xticks([0, 1, 2, 3])
    ax_a.set_xticklabels(["全局基准", "局部采样", "粗粒度", "细粒度"], rotation=90, fontsize=9.8, va="top", ha="center")
    ax_a.set_yticks(np.arange(n_rows))
    ax_a.set_yticklabels(rows_abc, fontsize=9.8)
    ax_a.set_ylabel("系统类别", fontsize=10.5, labelpad=8)
    ax_a.tick_params(axis="both", length=3.2, width=0.8, pad=4, color="#111111")
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # Panel a colorbar below x labels
    cax_a = fig.add_axes([0.095, 0.048, 0.088, 0.025])
    cb_a = plt.colorbar(
        plt.cm.ScalarMappable(norm=norm_a, cmap=cmap),
        cax=cax_a, orientation="horizontal",
    )
    cb_a.set_ticks([0.3, 0.5, 0.7])
    cb_a.ax.tick_params(labelsize=8.8, length=2.8, width=0.7, pad=3)
    cb_a.outline.set_linewidth(0.55)
    cb_a.outline.set_edgecolor("#888888")
    cax_a.set_title("一致性指数", fontsize=9.8, pad=6)
    fig.text(0.139, 0.118, "评估方法", ha="center", va="center", fontsize=10.2, color="#111111")

    # =========================================================================
    # PANEL B: Forest plot (13 rows x 4 series, log x-axis 0.5..3.0)
    # =========================================================================
    ax_b.set_xscale("log")
    ax_b.set_xlim(0.45, 3.85)
    ax_b.set_ylim(n_rows - 0.5, -0.5)
    ax_b.axvline(1.0, color="#111111", linestyle=(0, (4.5, 3.5)), linewidth=1.05, zorder=1)

    offsets_b = [-0.295, -0.098, 0.098, 0.295]
    for r in range(n_rows):
        for s_idx in range(4):
            est, lo, hi, sz, stars = b_data[r][s_idx]
            y_pos = r + offsets_b[s_idx]
            col = forest_colors[s_idx]
            ms = 3.2 + 3.4 * np.sqrt(sz / 800.0)
            ax_b.errorbar(
                est, y_pos,
                xerr=[[est - lo], [hi - est]],
                fmt="o", color=col, ecolor=col,
                markersize=ms, elinewidth=1.25, capsize=1.9, capthick=0.95,
                zorder=3,
            )
            if stars:
                ax_b.text(
                    hi * 1.035, y_pos, stars,
                    ha="left", va="center",
                    fontsize=7.2, color="#111111", fontweight="bold",
                )

    ax_b.xaxis.set_major_locator(FixedLocator([0.5, 1.0, 2.0, 3.0]))
    ax_b.xaxis.set_major_formatter(FixedFormatter(["0.5", "1.0", "2.0", "3.0"]))
    ax_b.xaxis.set_minor_locator(NullLocator())
    ax_b.set_yticks(np.arange(n_rows))
    ax_b.set_yticklabels(rows_abc, fontsize=9.8)
    ax_b.set_ylabel("系统类别", fontsize=10.5, labelpad=8)
    ax_b.set_xlabel("关键异常特征\n富集优势比 (OR)", fontsize=10.2, labelpad=8)
    ax_b.tick_params(axis="both", length=3.5, width=0.85, pad=4, labelsize=9.8, color="#111111")
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.95)
    ax_b.spines["bottom"].set_linewidth(0.95)

    # Panel b bottom legends (method + intersection size)
    handles_bm = [
        Line2D([0], [0], color=forest_colors[0], marker="o", lw=1.4, markersize=5.0, label="全局基准"),
        Line2D([0], [0], color=forest_colors[1], marker="o", lw=1.4, markersize=5.0, label="局部采样"),
        Line2D([0], [0], color=forest_colors[2], marker="o", lw=1.4, markersize=5.0, label="粗粒度"),
        Line2D([0], [0], color=forest_colors[3], marker="o", lw=1.4, markersize=5.0, label="细粒度"),
    ]
    fig.legend(
        handles=handles_bm, title="评估方法", ncol=2,
        loc="center", bbox_to_anchor=(0.355, 0.068),
        frameon=False, fontsize=8.8, title_fontsize=9.6,
        handlelength=1.6, columnspacing=1.0, labelspacing=0.45,
    )
    handles_bs = [
        Line2D([0], [0], color="none", marker="o", markerfacecolor="#111111", markeredgecolor="#111111", markersize=3.2 + 3.4 * np.sqrt(v / 800.0), label=str(v))
        for v in (200, 400, 600, 800)
    ]
    fig.legend(
        handles=handles_bs, title="交集规模", ncol=2,
        loc="center", bbox_to_anchor=(0.488, 0.068),
        frameon=False, fontsize=8.8, title_fontsize=9.6,
        handletextpad=0.35, columnspacing=0.95, labelspacing=0.45,
    )

    # =========================================================================
    # PANEL C: Forest plot (13 rows x 2 series, log x-axis 0.5..15)
    # =========================================================================
    ax_c.set_xscale("log")
    ax_c.set_xlim(0.45, 19.5)
    ax_c.set_ylim(n_rows - 0.5, -0.5)
    ax_c.axvline(1.0, color="#111111", linestyle=(0, (4.5, 3.5)), linewidth=1.05, zorder=1)

    offsets_c = [-0.14, 0.14]
    c_cols = [forest_colors[2], forest_colors[3]]
    for r in range(n_rows):
        for s_idx in range(2):
            est, lo, hi, sz, stars = c_data[r][s_idx]
            y_pos = r + offsets_c[s_idx]
            col = c_cols[s_idx]
            ms = 3.2 + 3.4 * np.sqrt(sz / 400.0)
            ax_c.errorbar(
                est, y_pos,
                xerr=[[est - lo], [hi - est]],
                fmt="o", color=col, ecolor=col,
                markersize=ms, elinewidth=1.35, capsize=2.0, capthick=0.95,
                zorder=3,
            )
            if stars:
                ax_c.text(
                    hi * 1.055, y_pos, stars,
                    ha="left", va="center",
                    fontsize=7.4, color="#111111", fontweight="bold",
                )

    ax_c.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 3, 4, 5, 10, 15]))
    ax_c.xaxis.set_major_formatter(FixedFormatter(["0.5", "1", "2", "3", "4", "5", "10", "15"]))
    ax_c.xaxis.set_minor_locator(NullLocator())
    ax_c.set_yticks(np.arange(n_rows))
    ax_c.set_yticklabels(rows_abc, fontsize=9.8)
    ax_c.set_xlabel("相对局部采样基线的\n新颖度优势比 (OR)", fontsize=10.2, labelpad=8)
    ax_c.tick_params(axis="both", length=3.5, width=0.85, pad=4, labelsize=9.8, color="#111111")
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.95)
    ax_c.spines["bottom"].set_linewidth(0.95)

    # Panel c bottom legends
    handles_cm = [
        Line2D([0], [0], color=c_cols[0], marker="o", lw=1.4, markersize=5.0, label="粗粒度 vs 采样"),
        Line2D([0], [0], color=c_cols[1], marker="o", lw=1.4, markersize=5.0, label="细粒度 vs 采样"),
    ]
    fig.legend(
        handles=handles_cm, title="层级对比", ncol=1,
        loc="center", bbox_to_anchor=(0.665, 0.068),
        frameon=False, fontsize=8.8, title_fontsize=9.6,
        handlelength=1.6, labelspacing=0.45,
    )
    handles_cs = [
        Line2D([0], [0], color="none", marker="o", markerfacecolor="#111111", markeredgecolor="#111111", markersize=3.2 + 3.4 * np.sqrt(v / 400.0), label=str(v))
        for v in (100, 200, 300, 400)
    ]
    fig.legend(
        handles=handles_cs, title="交集规模", ncol=2,
        loc="center", bbox_to_anchor=(0.795, 0.068),
        frameon=False, fontsize=8.8, title_fontsize=9.6,
        handletextpad=0.35, columnspacing=0.95, labelspacing=0.45,
    )

    # =========================================================================
    # PANEL D: Full-bleed density heatmap with dual stacked counts (13 x 3)
    # =========================================================================
    norm_d = Normalize(vmin=1.0, vmax=1.60)
    ax_d.imshow(d_vals, cmap=cmap, norm=norm_d, aspect="auto", interpolation="nearest", zorder=1)
    ax_d.set_xlim(-0.5, 2.5)
    ax_d.set_ylim(n_rows - 0.5, -0.5)

    # Vertical grid lines separating columns cleanly
    for xline in (0.5, 1.5):
        ax_d.axvline(xline, color="#111111", linewidth=0.9, zorder=2)

    for r in range(n_rows):
        for c in range(3):
            rgba = cmap(norm_d(d_vals[r, c]))
            txt_color = "#FFFFFF" if _luminance(rgba) < 0.53 else "#111111"
            if r == 0:
                ax_d.text(
                    c, r, f"{d_vals[r, c]:.2f}",
                    ha="center", va="center",
                    fontsize=8.9, color=txt_color, zorder=3,
                )
            else:
                n_top, n_bot = d_pairs[r][c]
                ax_d.text(
                    c, r, f"{n_top}\n{n_bot}",
                    ha="center", va="center",
                    fontsize=8.3, color=txt_color, linespacing=1.22, zorder=3,
                )

    ax_d.set_xticks([0, 1, 2])
    ax_d.set_xticklabels(["局部采样", "粗粒度", "细粒度"], rotation=90, fontsize=9.8, va="top", ha="center")
    ax_d.set_yticks(np.arange(n_rows))
    ax_d.set_yticklabels(rows_d, fontsize=9.8)
    ax_d.set_ylabel("系统类别", fontsize=10.5, labelpad=8)
    ax_d.tick_params(axis="both", length=3.2, width=0.8, pad=4, color="#111111")
    for sp in ax_d.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # Panel d colorbar below x labels
    cax_d = fig.add_axes([0.892, 0.048, 0.098, 0.025])
    cb_d = plt.colorbar(
        plt.cm.ScalarMappable(norm=norm_d, cmap=cmap),
        cax=cax_d, orientation="horizontal",
    )
    cb_d.set_ticks([1.0, 1.2, 1.4, 1.6])
    cb_d.ax.tick_params(labelsize=8.8, length=2.8, width=0.7, pad=3)
    cb_d.outline.set_linewidth(0.55)
    cb_d.outline.set_edgecolor("#888888")
    cax_d.set_title("单位区域特征数", fontsize=9.6, pad=6)
    fig.text(0.941, 0.118, "子模型", ha="center", va="center", fontsize=10.2, color="#111111")

    # =========================================================================
    # Shared continuous horizontal dashed line separating Summary/Average row
    # =========================================================================
    y_sep = y_bot + height * (n_rows - 1.0) / n_rows
    fig.add_artist(Line2D(
        [0.014, 0.992], [y_sep, y_sep],
        transform=fig.transFigure, color="#111111",
        linestyle=(0, (5.5, 4.0)), linewidth=1.1, zorder=10,
    ))

    # =========================================================================
    # Panel letters a, b, c, d (bold lowercase, aligned cleanly along top)
    # =========================================================================
    for label, xp in [("a", 0.012), ("b", 0.222), ("c", 0.556), ("d", 0.835)]:
        fig.text(xp, 0.972, label, fontsize=15.5, fontweight="bold", ha="left", va="center", color="#111111")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00057.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
