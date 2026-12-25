import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, ConnectionPatch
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
    pal_env = (os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()
    recolor = bool(pal_env or custom_env)

    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        cohort_colors = [pal[0], pal[1], pal[2], pal[3]]
        accent_left = pal[0]
        accent_right = pal[2]
    else:
        # Exact reference palette: BL6 black, CAST gray, SPRET burnt orange, CAROLI warm gold
        cohort_colors = ["#000000", "#999999", "#B45100", "#FCC960"]
        accent_left = "#680101"
        accent_right = "#016D5D"

    if cmap_env:
        dot_cmap = plt.get_cmap(cmap_env)
    elif recolor:
        dot_cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolor_seq", ["#F5F7FA", pal[0]]
        )
    else:
        # Exact reference white -> periwinkle -> royal blue (#0F0EFF)
        dot_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_royal_blue",
            [
                (0.00, "#FFFFFF"),
                (0.12, "#F2F2FF"),
                (0.35, "#CCCCFE"),
                (0.60, "#8B8AFE"),
                (0.82, "#4544FF"),
                (1.00, "#0F0EFF"),
            ],
        )

    return cohort_colors, accent_left, accent_right, dot_cmap


def _build_left_data():
    col_labels = [f"M{i:02d}" for i in range(1, 29)]
    col_bold = {0, 1, 5, 7, 14}
    # (start_col, end_col_excl, label)
    col_groups = [
        (0, 5, "核心"),
        (5, 6, "前驱"),
        (6, 7, "通道B"),
        (7, 9, "B1型"),
        (9, 11, "B2型"),
        (11, 14, "C型"),
        (14, 17, "基准D"),
        (17, 20, "E型"),
        (20, 21, "E/F过渡"),
        (21, 24, "F型"),
        (24, 26, "周期\n入口"),
        (26, 28, "周期\n运行"),
    ]
    gray_bands = [(0, 5), (6, 7), (9, 11), (14, 17), (20, 21), (24, 26)]

    cohort_names = ["组别1", "组别2", "组别3", "组别4"]
    row_names = [
        "核心态", "早期A态", "激活A态", "早期B态", "B1前驱", "B2前驱",
        "C态", "D前驱", "E前驱", "E/F前驱", "F态", "周期态",
    ]

    rng = np.random.default_rng(32201)
    # Base background noise: very small and pale
    top_mean = rng.uniform(0.05, 0.25, size=(4, 28))
    top_pct = rng.uniform(4, 22, size=(4, 28))
    # Strongly expressed marker columns in the focal state (核心态) across 4 cohorts
    for r in range(4):
        s_scale = [1.0, 0.92, 0.97, 0.90][r]
        vals = [
            (0, 1.45 * s_scale, 76),
            (1, 0.72 * s_scale, 58),
            (2, 0.65 * s_scale, 54),
            (3, 0.58 * s_scale, 50),
            (4, 1.55 * s_scale, 78),
            (5, 0.85 * s_scale, 60),
        ]
        for c, m, p in vals:
            top_mean[r, c] = m + rng.uniform(-0.08, 0.08)
            top_pct[r, c] = np.clip(p + rng.uniform(-6, 6), 25, 96)

    bot_mean = rng.uniform(0.04, 0.24, size=(12, 28))
    bot_pct = rng.uniform(3, 24, size=(12, 28))

    # Row-by-row characteristic dot matrix mirroring the reference figure
    highlights = {
        0: [(0, 1.35, 72), (1, 0.72, 58), (2, 0.64, 52), (3, 0.58, 48), (4, 1.50, 76), (5, 1.05, 65)],
        1: [(4, 1.25, 72), (5, 1.12, 68)],
        2: [(4, 1.08, 66), (5, 1.28, 76), (24, 1.42, 80), (25, 0.88, 60), (26, 0.78, 55), (27, 0.66, 52)],
        3: [(5, 1.65, 86), (6, 0.68, 50), (7, 0.55, 45), (24, 1.38, 78), (25, 0.72, 56), (27, 0.55, 46)],
        4: [(5, 1.02, 66), (6, 0.92, 64), (7, 1.72, 82), (8, 0.92, 62), (24, 1.32, 74), (25, 0.78, 55), (26, 0.86, 58), (27, 0.74, 52)],
        5: [(5, 0.62, 46), (9, 1.58, 84), (10, 1.85, 86), (24, 1.26, 72), (25, 0.75, 52), (26, 0.82, 56), (27, 0.72, 50)],
        6: [(5, 0.85, 58), (11, 0.75, 56), (12, 2.35, 95), (13, 1.48, 82), (24, 0.95, 60), (26, 0.55, 45)],
        7: [(5, 0.70, 50), (14, 1.98, 92), (15, 2.02, 94), (16, 2.32, 96), (24, 0.82, 54)],
        8: [(17, 0.78, 55), (18, 1.45, 76), (19, 1.42, 76), (24, 1.35, 76), (25, 0.70, 50), (26, 0.78, 50), (27, 0.64, 46)],
        9: [(14, 1.42, 78), (19, 0.85, 56), (20, 0.78, 54), (21, 0.68, 50), (24, 1.28, 72), (25, 0.65, 48), (26, 0.72, 48), (27, 0.60, 44)],
        10: [(0, 0.92, 66), (19, 1.12, 72), (20, 1.18, 76), (21, 0.92, 68), (22, 0.86, 66), (23, 0.84, 62), (24, 1.62, 86), (25, 1.48, 84), (26, 1.56, 86), (27, 1.45, 82)],
        11: [(5, 1.10, 74), (24, 1.52, 84), (25, 1.25, 76), (26, 1.62, 88), (27, 1.50, 86)],
    }
    for r, items in highlights.items():
        for c, m, p in items:
            bot_mean[r, c] = m
            bot_pct[r, c] = p

    # Faint continuous background expression in active housekeeping columns (24..27) and Cd34 (5)
    for r in range(12):
        for c in (24, 25, 26, 27):
            if bot_mean[r, c] < 0.35:
                bot_mean[r, c] = rng.uniform(0.28, 0.48)
                bot_pct[r, c] = rng.uniform(22, 38)
        if r == 7:
            bot_mean[r, 14] = 1.98

    # Stacked bar counts: columns correspond to [组别4(yellow), 组别3(brown), 组别2(gray), 组别1(black)]
    # Order matches left-to-right stack order in reference figure
    bar_counts = np.array([
        [1000, 1200, 3800, 2900],   # 核心态
        [1400, 1500, 10200, 8200],  # 早期A态
        [1300, 1500, 5100, 3500],   # 激活A态
        [1100, 1300, 5900, 4800],   # 早期B态
        [1200, 1800, 1100, 900],    # B1前驱
        [1100, 3400, 2400, 1100],   # B2前驱
        [700, 800, 900, 1100],      # C态
        [450, 600, 1150, 2400],     # D前驱
        [600, 550, 1350, 3500],     # E前驱
        [3800, 3200, 4400, 8100],   # E/F前驱
        [11400, 750, 1950, 400],    # F态
        [1800, 1400, 1800, 2200],   # 周期态
    ], dtype=float)

    return {
        "col_labels": col_labels,
        "col_bold": col_bold,
        "col_groups": col_groups,
        "gray_bands": gray_bands,
        "cohort_names": cohort_names,
        "row_names": row_names,
        "top_mean": top_mean,
        "top_pct": top_pct,
        "bot_mean": bot_mean,
        "bot_pct": bot_pct,
        "bar_counts": bar_counts,
        "dot_vmax": 2.4,
        "dot_legend_ticks": [0, 1, 2],
        "bar_xmax": 22500,
        "bar_xticks": [0, 20000],
    }


def _build_right_data():
    col_labels = [f"S{i:02d}" for i in range(1, 29)]
    col_bold = {4, 7}
    col_groups = [
        (0, 3, "基质A"),
        (3, 6, "支承B"),
        (6, 8, "缓冲C"),
        (8, 10, "缓冲/\n纤维"),
        (10, 13, "纤维D"),
        (13, 15, "泛内衬"),
        (15, 17, "主干E"),
        (17, 19, "微管E"),
        (19, 22, "汇流E"),
        (22, 24, "腔隙E"),
        (24, 26, "回流F"),
        (26, 28, "包被G"),
    ]
    gray_bands = [(0, 2), (3, 6), (8, 10), (13, 15), (17, 19), (22, 24), (26, 28)]

    row_names = [
        "基质A型", "支承B型", "缓冲C型", "C/D过渡", "纤维D型",
        "内衬E1", "内衬E2", "内衬E3", "内衬F型", "包被G型",
    ]

    rng = np.random.default_rng(32202)
    top_mean = rng.uniform(0.05, 0.25, size=(4, 28))
    top_pct = rng.uniform(3, 18, size=(4, 28))

    for r in range(4):
        s_scale = [1.05, 0.94, 0.98, 0.90][r]
        vals = [
            (0, 6.2 * s_scale, 98),
            (1, 3.8 * s_scale, 90),
            (2, 2.7 * s_scale, 85),
            (3, 1.3 * s_scale, 62),
            (4, 0.7 * s_scale, 46),
            (18, 1.3 * s_scale, 68),
            (22, 0.65 * s_scale, 42),
        ]
        for c, m, p in vals:
            top_mean[r, c] = m + rng.uniform(-0.18, 0.18)
            top_pct[r, c] = np.clip(p + rng.uniform(-4, 4), 25, 100)

    bot_mean = rng.uniform(0.05, 0.28, size=(10, 28))
    bot_pct = rng.uniform(2, 18, size=(10, 28))

    highlights = {
        0: [(0, 6.0, 96), (1, 3.6, 88), (2, 2.5, 82), (3, 1.3, 62), (4, 0.7, 45), (18, 1.35, 65), (22, 0.75, 42)],
        1: [(0, 3.2, 82), (3, 3.4, 84), (4, 3.2, 86), (5, 3.6, 90), (7, 0.95, 48), (8, 0.9, 45), (18, 1.15, 58), (26, 0.8, 42)],
        2: [(0, 1.5, 55), (4, 1.0, 48), (6, 2.4, 78), (7, 2.8, 86), (8, 4.6, 96), (18, 1.5, 66)],
        3: [(0, 1.4, 56), (7, 3.1, 86), (8, 3.2, 84), (9, 2.7, 78), (10, 0.95, 46), (18, 1.2, 54)],
        4: [(0, 2.1, 70), (8, 1.9, 68), (9, 2.5, 80), (10, 2.6, 82), (11, 2.4, 78), (12, 2.6, 84), (18, 1.25, 56)],
        5: [(0, 3.2, 84), (1, 2.4, 78), (12, 1.85, 72), (13, 2.6, 86), (14, 2.5, 84), (15, 1.6, 72), (17, 1.6, 70), (18, 3.2, 86)],
        6: [(0, 2.2, 72), (1, 1.7, 66), (2, 0.9, 46), (12, 1.8, 72), (13, 2.1, 80), (14, 2.7, 88), (19, 1.8, 72), (20, 1.6, 68), (21, 1.9, 74)],
        7: [(0, 2.5, 76), (12, 1.75, 70), (13, 2.4, 82), (14, 1.85, 72), (18, 1.4, 62), (20, 1.6, 64), (21, 1.5, 62), (22, 2.3, 80), (23, 1.4, 56)],
        8: [(0, 1.5, 58), (13, 1.9, 76), (14, 2.0, 78), (16, 0.85, 46), (24, 1.75, 76), (25, 3.9, 92)],
        9: [(0, 2.1, 66), (1, 1.0, 46), (18, 1.3, 56), (26, 3.2, 90), (27, 3.1, 90)],
    }
    for r, items in highlights.items():
        for c, m, p in items:
            bot_mean[r, c] = m
            bot_pct[r, c] = p

    # Stacked bar counts: [组别4(yellow), 组别3(brown), 组别2(gray), 组别1(black)]
    bar_counts = np.array([
        [450, 1150, 450, 3850],   # 基质A型
        [350, 700, 300, 1050],    # 支承B型
        [80, 120, 90, 110],       # 缓冲C型
        [350, 1550, 320, 1050],   # C/D过渡
        [450, 3100, 350, 3450],   # 纤维D型
        [350, 2000, 480, 5600],   # 内衬E1
        [180, 420, 120, 320],     # 内衬E2
        [380, 1300, 260, 1650],   # 内衬E3
        [50, 70, 60, 70],         # 内衬F型
        [180, 420, 150, 400],     # 包被G型
    ], dtype=float)

    return {
        "col_labels": col_labels,
        "col_bold": col_bold,
        "col_groups": col_groups,
        "gray_bands": gray_bands,
        "cohort_names": None,
        "row_names": row_names,
        "top_mean": top_mean,
        "top_pct": top_pct,
        "bot_mean": bot_mean,
        "bot_pct": bot_pct,
        "bar_counts": bar_counts,
        "dot_vmax": 6.4,
        "dot_legend_ticks": [0, 2, 4, 6],
        "bar_xmax": 9600,
        "bar_xticks": [0, 8000],
    }


def _draw_dot_matrix(ax, mean_mat, pct_mat, dot_cmap, vmax, max_size=135.0):
    n_rows, n_cols = mean_mat.shape
    xs = np.repeat(np.arange(n_cols), n_rows)
    ys = np.tile(np.arange(n_rows), n_cols)
    m_flat = mean_mat.T.ravel()
    p_flat = pct_mat.T.ravel()

    # Scale marker area linearly with expression mean, matching logcounts legend
    sizes = np.clip((m_flat / vmax) * max_size, 2.5, max_size * 1.05)
    norm_p = np.clip(p_flat / 100.0, 0.0, 1.0)
    colors = dot_cmap(norm_p)

    # Very subtle edge only when dots are nearly white in default theme
    ax.scatter(
        xs, ys,
        s=sizes,
        c=colors,
        edgecolors="none",
        linewidths=0,
        zorder=3,
    )
    ax.set_xlim(-0.55, n_cols - 0.45)
    ax.set_ylim(n_rows - 0.5, -0.5)
    ax.set_facecolor("none")


def _draw_panel(fig, data, x_mat, w_mat, y_bot, h_bot, y_top, h_top, x_bar, w_bar,
                cohort_colors, accent_color, dot_cmap, show_cohort_labels=True,
                show_colorbar=True, bracket_offset=0.013, bracket_outer=0.044,
                max_dot_top=105.0, max_dot_bot=132.0):
    n_cols = len(data["col_labels"])
    n_bot = len(data["row_names"])
    n_top = 4

    # Continuous alternating gray background spanning top matrix, gap, and bottom matrix
    bg_y0 = y_bot
    bg_h = (y_top + h_top) - y_bot
    ax_bg = fig.add_axes([x_mat, bg_y0, w_mat, bg_h], zorder=0)
    ax_bg.set_xlim(-0.55, n_cols - 0.45)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")
    for s, e in data["gray_bands"]:
        rect = Rectangle(
            (s - 0.5, 0.0), e - s, 1.0,
            facecolor="#EFEFEF", edgecolor="none", zorder=0,
        )
        ax_bg.add_patch(rect)

    # Top sub-panel (4 cohorts)
    ax_top = fig.add_axes([x_mat, y_top, w_mat, h_top], zorder=2)
    _draw_dot_matrix(ax_top, data["top_mean"], data["top_pct"], dot_cmap, data["dot_vmax"], max_size=max_dot_top)

    ax_top.xaxis.tick_top()
    ax_top.set_xticks(np.arange(n_cols))
    ax_top.set_xticklabels(data["col_labels"], rotation=90, ha="center", va="bottom", fontsize=9.8, color="#111111")
    for idx, tick_lbl in enumerate(ax_top.get_xticklabels()):
        if idx in data["col_bold"]:
            tick_lbl.set_fontweight("bold")
    ax_top.tick_params(axis="x", which="major", length=3.8, width=0.85, pad=2.2, color="#222222")
    ax_top.set_yticks([])

    for sp in ("left", "right", "bottom"):
        ax_top.spines[sp].set_visible(False)
    ax_top.spines["top"].set_visible(True)
    ax_top.spines["top"].set_linewidth(0.9)
    ax_top.spines["top"].set_color("#222222")

    # Group headers rotated 90 deg above marker labels
    y_grp = 1.60
    for s, e, glabel in data["col_groups"]:
        cx = (s + e - 1) / 2.0
        ax_top.text(
            cx, y_grp, glabel,
            transform=ax_top.get_xaxis_transform(),
            rotation=90, ha="center", va="bottom",
            fontsize=9.5, color="#6F6F6F", linespacing=0.95,
        )

    # Right-side cohort dots aligned with top sub-panel rows
    dot_ax_w = 0.018 if not show_cohort_labels else 0.064
    ax_cdot = fig.add_axes([x_bar, y_top, dot_ax_w, h_top], zorder=3)
    ax_cdot.set_xlim(0, 1)
    ax_cdot.set_ylim(n_top - 0.5, -0.5)
    ax_cdot.axis("off")
    for r in range(n_top):
        x_pt = 0.14 if show_cohort_labels else 0.42
        ax_cdot.scatter(
            [x_pt], [r],
            s=80, color=cohort_colors[r], edgecolors="none", zorder=4,
            clip_on=False,
        )
        if show_cohort_labels and data["cohort_names"]:
            ax_cdot.text(
                x_pt + 0.13, r, data["cohort_names"][r],
                ha="left", va="center", fontsize=12.4, color="#111111",
            )

    # Bottom main matrix
    ax_bot = fig.add_axes([x_mat, y_bot, w_mat, h_bot], zorder=2)
    _draw_dot_matrix(ax_bot, data["bot_mean"], data["bot_pct"], dot_cmap, data["dot_vmax"], max_size=max_dot_bot)

    ax_bot.set_xticks([])
    ax_bot.set_yticks(np.arange(n_bot))
    ax_bot.set_yticklabels(data["row_names"], fontsize=12.5, color="#111111")
    ax_bot.get_yticklabels()[0].set_color(accent_color)
    ax_bot.tick_params(axis="y", which="major", length=3.8, width=0.85, pad=3.5, color="#222222")

    for sp in ("top", "right"):
        ax_bot.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_bot.spines[sp].set_visible(True)
        ax_bot.spines[sp].set_linewidth(0.9)
        ax_bot.spines[sp].set_color("#222222")

    # Left L-shaped colored bracket linking top cohort panel to left of row 0 label
    p_top_y0 = y_top + h_top * 0.90
    p_top_y1 = y_top + h_top * 0.10
    p_row0_y = y_bot + h_bot * (1.0 - 0.5 / n_bot)
    bx_left = x_mat - bracket_offset
    bx_top_end = x_mat - 0.0025
    bx_outer = x_mat - bracket_outer
    bx_bot_end = bx_outer + 0.0045

    ax_brk = fig.add_axes([0, 0, 1, 1], zorder=4)
    ax_brk.set_xlim(0, 1)
    ax_brk.set_ylim(0, 1)
    ax_brk.axis("off")
    ax_brk.plot(
        [bx_top_end, bx_left, bx_left, bx_top_end],
        [p_top_y0, p_top_y0, p_top_y1, p_top_y1],
        color=accent_color, linewidth=1.25, solid_capstyle="butt",
    )
    mid_top = 0.5 * (p_top_y0 + p_top_y1)
    ax_brk.plot(
        [bx_left, bx_outer, bx_outer, bx_bot_end],
        [mid_top, mid_top, p_row0_y, p_row0_y],
        color=accent_color, linewidth=1.25, solid_capstyle="butt",
    )

    # Stacked horizontal bar chart (right of bottom matrix)
    ax_bar = fig.add_axes([x_bar, y_bot, w_bar, h_bot], zorder=2)
    y_pos = np.arange(n_bot)
    left_acc = np.zeros(n_bot)
    stack_colors = [cohort_colors[3], cohort_colors[2], cohort_colors[1], cohort_colors[0]]
    for k in range(4):
        vals = data["bar_counts"][:, k]
        ax_bar.barh(
            y_pos, vals, left=left_acc, height=0.81,
            color=stack_colors[k], edgecolor="#FFFFFF", linewidth=0.25, zorder=3,
        )
        left_acc += vals

    ax_bar.set_xlim(0, data["bar_xmax"])
    ax_bar.set_ylim(n_bot - 0.5, -0.5)
    ax_bar.set_yticks([])
    ax_bar.set_xticks(data["bar_xticks"])
    ax_bar.set_xticklabels([str(v) for v in data["bar_xticks"]], fontsize=11.4, color="#111111")
    ax_bar.tick_params(axis="x", which="major", length=3.5, width=0.85, pad=3.0, color="#222222")
    ax_bar.set_xlabel("样本量", fontsize=12.2, color="#111111", labelpad=3.5)

    for sp in ("top", "right"):
        ax_bar.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_bar.spines[sp].set_visible(True)
        ax_bar.spines[sp].set_linewidth(0.9)
        ax_bar.spines[sp].set_color("#222222")

    # Dot-size legend ("对数均值") right beneath bottom matrix
    leg_h = 0.046
    ax_leg = fig.add_axes([x_mat, y_bot - leg_h - 0.008, w_mat, leg_h], zorder=3)
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    ticks = data["dot_legend_ticks"]
    n_t = len(ticks)
    start_x = 0.24
    step_x = 0.14 if n_t == 3 else 0.125
    ax_leg.text(start_x - 0.045, 0.5, "对数均值", ha="right", va="center", fontsize=12.2, color="#111111")

    for i, tval in enumerate(ticks):
        tx = start_x + 0.085 + i * step_x
        ax_leg.text(tx, 0.5, str(tval), ha="center", va="center", fontsize=11.8, color="#111111")
        if tval == 0:
            ax_leg.scatter([tx - 0.048], [0.5], s=3.5, color="#111111", edgecolors="none")
        else:
            sz = np.clip((tval / data["dot_vmax"]) * max_dot_bot * 0.65, 10, 86)
            ax_leg.scatter([tx - 0.048], [0.5], s=sz, color="#111111", edgecolors="none")

    if show_colorbar:
        cb_w = 0.086
        cb_h = 0.036
        cb_x = x_mat + 0.098
        cb_y = y_bot - leg_h - cb_h - 0.014
        ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h], zorder=3)
        grad = np.linspace(0, 1, 256).reshape(1, -1)
        ax_cb.imshow(grad, aspect="auto", cmap=dot_cmap, extent=[0, 100, 0, 1])
        ax_cb.set_yticks([])
        ax_cb.set_xticks([0, 50, 100])
        ax_cb.set_xticklabels(["0", "50", "100"], fontsize=11.4, color="#111111")
        ax_cb.tick_params(axis="x", which="major", length=3.2, width=0.85, pad=2.5, color="#222222")
        for sp in ("top", "right", "left"):
            ax_cb.spines[sp].set_visible(False)
        ax_cb.spines["bottom"].set_linewidth(0.8)
        ax_cb.spines["bottom"].set_color("#222222")

        fig.text(
            cb_x - 0.008, cb_y + cb_h * 0.5, "表达占比 (%)",
            ha="right", va="center", fontsize=12.0, color="#111111",
        )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00322.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cohort_colors, accent_left, accent_right, dot_cmap = _resolve_theme()

    # Exact reference aspect ratio: 3041 / 1408 = 2.1598
    fig = plt.figure(figsize=(15.205, 7.04), facecolor="#FFFFFF")

    # Panel label F
    fig.text(0.024, 0.942, "F", fontsize=16.5, fontweight="bold", color="#000000", ha="left", va="center")

    left_data = _build_left_data()
    right_data = _build_right_data()

    # Shared vertical anchors (tighter vertical fill matching reference)
    y_bot = 0.165
    h_bot = 0.405
    y_top = 0.610
    h_top = 0.125

    _draw_panel(
        fig, left_data,
        x_mat=0.132, w_mat=0.292,
        y_bot=y_bot, h_bot=h_bot,
        y_top=y_top, h_top=h_top,
        x_bar=0.429, w_bar=0.045,
        cohort_colors=cohort_colors,
        accent_color=accent_left,
        dot_cmap=dot_cmap,
        show_cohort_labels=True,
        show_colorbar=True,
        bracket_offset=0.013,
        bracket_outer=0.055,
        max_dot_top=104.0,
        max_dot_bot=128.0,
    )

    _draw_panel(
        fig, right_data,
        x_mat=0.608, w_mat=0.304,
        y_bot=y_bot, h_bot=h_bot,
        y_top=y_top, h_top=h_top,
        x_bar=0.917, w_bar=0.045,
        cohort_colors=cohort_colors,
        accent_color=accent_right,
        dot_cmap=dot_cmap,
        show_cohort_labels=False,
        show_colorbar=False,
        bracket_offset=0.013,
        bracket_outer=0.064,
        max_dot_top=120.0,
        max_dot_bot=132.0,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
