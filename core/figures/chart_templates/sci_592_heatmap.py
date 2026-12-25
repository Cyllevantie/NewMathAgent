# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())


def _get_cmap_override():
    cm_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    return plt.get_cmap(cm_name) if cm_name else None


def _draw_curly_brace(ax, x_left, x_right, y_bot, y_top, color="#222222", lw=1.0):
    """Draw a smooth right-facing curly brace spanning [y_bot, y_top]."""
    y_mid = 0.5 * (y_bot + y_top)
    dx = x_right - x_left
    r = min(0.18 * (y_top - y_bot), 0.7)
    # Build smooth cubic Bezier right brace
    verts = [
        (x_left, y_top),
        (x_left + 0.65 * dx, y_top), (x_left + 0.55 * dx, y_top - 0.5 * r), (x_left + 0.55 * dx, y_top - r),
        (x_left + 0.55 * dx, y_mid + 0.6 * r),
        (x_left + 0.55 * dx, y_mid + 0.1 * r), (x_right, y_mid), (x_right, y_mid),
        (x_left + 0.55 * dx, y_mid - 0.1 * r), (x_left + 0.55 * dx, y_mid - 0.6 * r), (x_left + 0.55 * dx, y_bot + r),
        (x_left + 0.55 * dx, y_bot + 0.5 * r), (x_left + 0.65 * dx, y_bot), (x_left, y_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    patch = PathPatch(MplPath(verts, codes), facecolor="none", edgecolor=color,
                      linewidth=lw, clip_on=False)
    ax.add_patch(patch)


def _draw_break_mark(ax, x, y, w=0.008, h=0.028, lw=1.0, color="#111111"):
    """Draw a diagonal axis break mark in axes coordinates."""
    ax.plot([x - w, x + w], [y - h, y + h], transform=ax.transAxes,
            color=color, linewidth=lw, clip_on=False, solid_capstyle="butt")


def build_figure():
    recolor = _is_recolor_mode()
    cmap_override = _get_cmap_override()
    pal = get_palette("auto") if recolor else None

    # Default colors matching reference Science Fig. 2
    default_seg_colors = [
        "#7E549F",  # 1 purple
        "#94D2CA",  # 2 light teal
        "#009792",  # 3 teal
        "#EE8B1E",  # 4 orange
        "#EE2C24",  # 5 red
        "#0A4E9B",  # 6 dark blue
        "#1B7E3A",  # 7 forest green
        "#63BC46",  # 8 lime green
        "#BA55A3",  # 9 orchid
        "#EC2227",  # 10 crimson
        "#8C4E19",  # 11 brown
        "#8B8B8B",  # 12 gray
        "#8A124C",  # 13 maroon
        "#6F6F6F",  # 14 dark gray
    ]
    if recolor and pal:
        seg_colors = [pal[i % len(pal)] for i in range(14)]
    else:
        seg_colors = default_seg_colors

    # Heatmap discrete colormap (14 steps from black -> navy -> blue -> green -> yellow)
    default_hm_colors = [
        "#050608", "#0A1424", "#0F2749", "#18427B", "#225DA4",
        "#356DAE", "#4C83BA", "#6498C5", "#6CA0A4", "#89B67F",
        "#AFCE5B", "#D2DD3B", "#E1E42D", "#F9F328",
    ]
    if cmap_override is not None:
        hm_colors = [cmap_override(v) for v in np.linspace(0.04, 0.98, 14)]
    else:
        hm_colors = default_hm_colors
    hm_cmap = ListedColormap(hm_colors)
    hm_cmap.set_bad(color="#FFFFFF")
    hm_bounds = np.linspace(-0.7, 0.7, 15)
    hm_norm = BoundaryNorm(hm_bounds, hm_cmap.N)

    # Panel C bar colors
    if recolor and pal:
        c_bar1 = pal[0]
        c_bar2 = pal[1 % len(pal)]
    else:
        c_bar1 = "#B39AC9"
        c_bar2 = "#30C5F3"

    # Panel D line color
    if recolor and pal:
        d_line_color = pal[0]
    else:
        d_line_color = "#1F369E"

    # Accent colors for Panel B box & triangles
    if recolor and pal:
        box_color = pal[2 % len(pal)]
        tri_color = pal[3 % len(pal)]
    else:
        box_color = "#1DAEF2"
        tri_color = "#E31A1C"

    fig = plt.figure(figsize=(13.21, 9.0), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: Broken-axis stacked amplification peak plot across 14 segments
    # =========================================================================
    ax_a_top = fig.add_axes([0.088, 0.818, 0.896, 0.145])
    ax_a_bot = fig.add_axes([0.088, 0.680, 0.896, 0.125], sharex=ax_a_top)

    # Segment lengths (normalized visually to match Chr 1..14)
    seg_lens = np.array([0.64, 0.94, 1.06, 1.20, 1.34, 1.41, 1.44, 1.47, 1.54, 1.68, 2.04, 2.27, 2.91, 3.29])
    # Better match to actual relative widths in reference Fig 2A
    seg_lens = np.array([0.68, 0.88, 0.96, 1.15, 1.30, 1.30, 1.32, 1.32, 1.42, 1.62, 1.92, 2.15, 2.65, 3.00])
    # Wait: in reference image, Chr 1..14 progressively widen more gently:
    seg_lens = np.array([0.62, 0.84, 0.96, 1.08, 1.20, 1.26, 1.32, 1.34, 1.42, 1.58, 1.80, 2.00, 2.45, 2.75])
    seg_starts = np.concatenate([[0.0], np.cumsum(seg_lens[:-1])])
    seg_ends = seg_starts + seg_lens
    seg_mids = 0.5 * (seg_starts + seg_ends)
    total_x = seg_ends[-1]

    seg_markers = ["o", "s", "^", "v", "d", "o", "s", "^", "v", "d", "*", "*", "o", "x"]
    seg_ms = [3.6, 3.6, 3.8, 3.8, 3.8, 3.6, 3.6, 3.8, 3.8, 3.8, 4.6, 4.8, 3.6, 4.0]

    # Each peak entry: (seg_idx 0-based, frac_x in [0,1], heights list)
    peaks = [
        # Seg 1 (cPheRS)
        (0, 0.25, [1, 2]),
        (0, 0.36, [1, 3, 5, 7, 9, 11, 13]),
        (0, 0.45, [5, 6, 8, 10, 12]),
        (0, 0.52, [5, 6]),
        (0, 0.58, [5, 6]),
        (0, 0.65, [5, 6]),
        (0, 0.72, [5, 6]),
        (0, 0.80, [1]),
        # Seg 2 (AsnRS)
        (1, 0.22, [1]),
        (1, 0.46, [1, 2, 3]),
        (1, 0.56, [1]),
        (1, 0.82, [1]),
        # Seg 3 (ABCI3)
        (2, 0.46, [1]),
        (2, 0.62, [1]),
        (2, 0.74, [1, 2, 3, 5, 7, 9, 11, 12, 13, 14, 15, 20, 22, 24, 26, 27, 29]),
        (2, 0.80, [1, 2, 4, 6, 8, 10, 12, 13]),
        (2, 0.88, [1, 2, 3]),
        (2, 0.94, [1]),
        # Seg 4
        (3, 0.14, [1]),
        (3, 0.74, [1]),
        (3, 0.82, [1]),
        (3, 0.88, [1]),
        # Seg 5 (PI4K, MDR1)
        (4, 0.14, [1]),
        (4, 0.28, [1, 2, 3, 4, 5]),
        (4, 0.35, [1, 3, 4]),
        (4, 0.50, [1, 2, 3]),
        (4, 0.66, [2, 3, 4, 5, 7, 9, 11, 13, 15, 19, 20, 22, 24, 27, 30, 33, 37, 41, 45, 47]),
        (4, 0.73, [2, 3, 5, 8, 10, 13, 15, 19, 21, 24, 27, 30, 33, 36]),
        (4, 0.80, [1, 2, 3]),
        # Seg 6 (DHODH)
        (5, 0.12, [1, 2, 3, 4, 5, 6, 8, 10, 12]),
        (5, 0.20, [1, 3, 5, 6, 8]),
        (5, 0.32, [1]),
        (5, 0.45, [1, 2]),
        (5, 0.60, [1, 2]),
        (5, 0.68, [1]),
        (5, 0.77, [1, 2]),
        (5, 0.84, [1]),
        # Seg 7
        (6, 0.16, [1, 2, 3, 4]),
        (6, 0.42, [1]),
        (6, 0.50, [1]),
        (6, 0.90, [1]),
        # Seg 8
        (7, 0.56, [1]),
        (7, 0.63, [1]),
        (7, 0.80, [1]),
        (7, 0.88, [1, 2, 3, 4]),
        # Seg 9 (aPRS)
        (8, 0.62, [1, 2, 3, 4, 5]),
        (8, 0.88, [1, 2]),
        # Seg 10 (ApiAP2, ADA)
        (9, 0.18, [1, 2, 3, 4, 5, 6, 8, 9, 10]),
        (9, 0.23, [1, 2, 4]),
        (9, 0.70, [1, 2, 3, 4, 5, 6, 7]),
        (9, 0.76, [1, 2, 3, 4, 5]),
        (9, 0.84, [1, 2, 3]),
        (9, 0.93, [1, 2]),
        # Seg 11
        (10, 0.12, [1]),
        (10, 0.28, [1, 2]),
        (10, 0.56, [1]),
        (10, 0.64, [1]),
        # Seg 12 (PRS, PF3D7_1237400)
        (11, 0.14, [1, 2]),
        (11, 0.22, [1, 2, 3, 4, 5, 6]),
        (11, 0.27, [1, 3, 5, 6]),
        (11, 0.34, [1, 2, 3, 4]),
        (11, 0.42, [1, 2, 3]),
        (11, 0.66, [1, 2, 3, 4, 5, 7, 9, 11, 13, 15]),
        (11, 0.81, [1, 2]),
        (11, 0.88, [1]),
        # Seg 13 (KRS1)
        (12, 0.13, [1]),
        (12, 0.32, [1]),
        (12, 0.42, [1, 2, 3, 4]),
        (12, 0.68, [1, 2, 3, 4]),
        (12, 0.74, [1, 2, 3]),
        (12, 0.92, [1]),
        # Seg 14
        (13, 0.12, [1]),
        (13, 0.69, [1, 2]),
        (13, 0.73, [1, 2]),
        (13, 0.96, [1]),
    ]

    # Plot baselines and separator ticks in bottom panel
    for i in range(14):
        c = seg_colors[i]
        ax_a_bot.plot([seg_starts[i] + 0.03, seg_ends[i] - 0.03], [0, 0],
                      color=c, lw=3.8, solid_capstyle="butt", zorder=2, clip_on=False)
        ax_a_bot.plot([seg_starts[i], seg_starts[i]], [0, 0.72],
                      color=c, lw=1.1, zorder=2)
        ax_a_bot.plot([seg_ends[i], seg_ends[i]], [0, 0.72],
                      color=c, lw=1.1, zorder=2)

    # Plot peak stems & markers across both broken axes
    for seg_idx, fx, heights in peaks:
        x = seg_starts[seg_idx] + fx * seg_lens[seg_idx]
        c = seg_colors[seg_idx]
        mk = seg_markers[seg_idx]
        ms = seg_ms[seg_idx]
        h_max = max(heights)

        # Bottom axis
        bot_h = [h for h in heights if h <= 16]
        if h_max > 16:
            ax_a_bot.plot([x, x], [0, 16.0], color=c, lw=0.65, alpha=0.85, zorder=3)
        elif bot_h:
            ax_a_bot.plot([x, x], [0, max(bot_h)], color=c, lw=0.65, alpha=0.85, zorder=3)
        if bot_h:
            ax_a_bot.plot([x] * len(bot_h), bot_h, linestyle="none", marker=mk,
                          color=c, markersize=ms, markeredgewidth=0.3,
                          markeredgecolor=c, zorder=4)

        # Top axis
        top_h = [h for h in heights if h >= 18]
        if top_h:
            ax_a_top.plot([x, x], [18.0, max(top_h)], color=c, lw=0.65, alpha=0.85, zorder=3)
            ax_a_top.plot([x] * len(top_h), top_h, linestyle="none", marker=mk,
                          color=c, markersize=ms, markeredgewidth=0.3,
                          markeredgecolor=c, zorder=4)

    # Special thin vertical gray leader line for S12-400 (peaks at 15, label sits in top panel)
    x_s12 = seg_starts[11] + 0.66 * seg_lens[11]
    ax_a_bot.plot([x_s12, x_s12], [15.0, 16.2], color="#999999", lw=0.75, zorder=2)
    ax_a_top.plot([x_s12, x_s12], [18.0, 21.4], color="#999999", lw=0.75, zorder=2)

    # Annotations in Panel A (fully desensitized Chinese labels)
    # Bottom axis annotations
    bot_annots = [
        (0, 0.56, 11.4, "节点 A1", "left"),
        (1, 0.48, 3.8, "节点 A2", "center"),
        (4, 0.25, 6.2, "子核 K4", "center"),
        (5, 0.17, 13.0, "枢纽 D6", "left"),
        (8, 0.62, 6.2, "节点 P9", "center"),
        (9, 0.20, 11.2, "枢纽 P10", "center"),
        (9, 0.72, 8.2, "节点 D10", "center"),
        (11, 0.24, 7.2, "节点 R12", "center"),
        (12, 0.66, 5.2, "节点 K13", "center"),
    ]
    for sidx, fx, yy, txt, ha in bot_annots:
        ax_a_bot.text(seg_starts[sidx] + fx * seg_lens[sidx], yy, txt,
                      fontsize=8.3, color="#111111", ha=ha, va="bottom")

    # Top axis annotations
    ax_a_top.text(seg_starts[2] + 0.74 * seg_lens[2], 31.2, "核心节点 C3",
                  fontsize=8.5, color="#111111", ha="center", va="bottom")
    ax_a_top.text(seg_starts[4] + 0.66 * seg_lens[4], 49.0, "核心枢纽 M1",
                  fontsize=8.5, color="#111111", ha="center", va="bottom")
    ax_a_top.text(x_s12, 22.2, "位点 S12-400\n(调节模块，推断)",
                  fontsize=8.0, color="#111111", ha="center", va="bottom", linespacing=1.18)

    # Configure Panel A axes
    ax_a_top.set_xlim(-0.08, total_x + 0.08)
    ax_a_top.set_ylim(18, 55)
    ax_a_top.set_yticks([20, 30, 40, 50])
    ax_a_top.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax_a_top.tick_params(axis="y", labelsize=9.0, length=4.5, width=1.1, pad=5)
    for sp in ("top", "right", "bottom"):
        ax_a_top.spines[sp].set_visible(False)
    ax_a_top.spines["left"].set_linewidth(1.15)
    for lbl in ax_a_top.get_yticklabels():
        lbl.set_fontweight("bold")

    ax_a_bot.set_ylim(0, 16.5)
    ax_a_bot.set_yticks([0, 5, 10, 15])
    ax_a_bot.set_xticks(seg_mids)
    ax_a_bot.set_xticklabels([f"分区 {i+1}" for i in range(14)],
                             rotation=45, ha="right", rotation_mode="anchor",
                             fontsize=8.8, fontweight="bold", color="#111111")
    ax_a_bot.tick_params(axis="x", length=0, pad=6)
    ax_a_bot.tick_params(axis="y", labelsize=9.0, length=4.5, width=1.1, pad=5)
    for sp in ("top", "right", "bottom"):
        ax_a_bot.spines[sp].set_visible(False)
    ax_a_bot.spines["left"].set_linewidth(1.15)
    for lbl in ax_a_bot.get_yticklabels():
        lbl.set_fontweight("bold")

    # Axis break ticks
    _draw_break_mark(ax_a_top, 0.0, 0.0, w=0.007, h=0.032, lw=1.15)
    _draw_break_mark(ax_a_bot, 0.0, 1.0, w=0.007, h=0.032, lw=1.15)

    # Panel A labels
    fig.text(0.032, 0.822, "独立放大次数", rotation=90, va="center", ha="center",
             fontsize=11.0, fontweight="bold", color="#111111")
    fig.text(0.536, 0.598, "序列分区", ha="center", va="center",
             fontsize=11.0, fontweight="bold", color="#111111")
    fig.text(0.008, 0.968, "A", fontsize=14.0, fontweight="bold", color="#111111", va="top")

    # =========================================================================
    # PANEL B: Heatmap with discrete colorbar, white gaps, box & triangles
    # =========================================================================
    row_labels = [
        # Group I (15 rows)
        "工况 A01:1C",
        "方案 B01:C3-3T-11",
        "方案 B02:C4-4T-11",
        "序列 C01:2E3",
        "序列 C02:3B3",
        "序列 C03:4B8",
        "序列 D01:A1",
        "序列 D02:G2",
        "序列 E01:2A-C9",
        "序列 E02:2C-A9",
        "序列 E03:4B2",
        "序列 F01:1B5",
        "序列 F02:2D7",
        "测试 G01:批次B",
        "测试 H01:R2",
        # Group II (16 rows)
        "编号 J01:N1",
        "编号 J02:N3",
        "方案 K01:F1-B6",
        "编号 L01:AE9",
        "编号 L02:BE11",
        "编号 M01:5H9",
        "编号 M02:3C4",
        "编号 N01:F5b-B1",
        "序列 P01:6G9",
        "序列 Q01:F1",
        "序列 R01:1B1",
        "序列 S01:D5",
        "序列 E04:1-A12",
        "序列 T01:F-A",
        "方案 U01:F2-F02",
        "测试 G02:BE11",
    ]
    n_rows = len(row_labels)  # 31
    n_cols = 220
    x_min, x_max = 0.812, 1.070  # in units of 1e6
    xs = np.linspace(x_min, x_max, n_cols)

    # Amplified segment intervals per row (matching reference visual bands)
    amp_ranges = [
        (0.942, 1.057), (0.941, 1.057), (0.941, 1.053),
        (0.943, 0.980), (0.938, 0.995), (0.942, 1.053),
        (0.936, 0.973), (0.943, 0.973), (0.865, 1.031),
        (0.942, 0.974), (0.937, 0.972), (0.934, 1.009),
        (0.939, 1.007), (0.943, 0.971), (0.945, 0.971),
    ] + [(0.885, 0.971)] * 16
    amp_ranges[19] = (0.885, 0.978)

    rng = np.random.default_rng(202612)
    mat = np.zeros((n_rows, n_cols), dtype=float)

    # Shared column-level background noise to mimic real genomic bin GC bias (smoother blocks)
    block_size = 5
    col_blocks = np.repeat(rng.normal(-0.04, 0.085, size=n_cols // block_size + 1), block_size)[:n_cols]
    col_bias = rng.normal(-0.02, 0.035, size=n_cols)

    for r in range(n_rows):
        row_noise = rng.normal(0.0, 0.025, size=n_cols)
        # Coarse block noise per row
        rb = np.repeat(rng.normal(0.0, 0.042, size=n_cols // 10 + 1), 10)[:n_cols]
        mat[r] = -0.02 + col_bias * 0.55 + col_blocks * 0.72 + row_noise * 0.55 + rb

        # Amplify region
        lo, hi = amp_ranges[r]
        mask = (xs >= lo) & (xs <= hi)
        sub_x = xs[mask]
        if r >= 15:
            # Smoother conserved Dd2 amplicon with subtle greenish gradient on left edge
            block_amp = np.repeat(rng.normal(0.0, 0.028, size=sub_x.size // 6 + 1), 6)[:sub_x.size]
            grad = np.where(sub_x < 0.902, -0.09,
                            np.where(sub_x > 0.962, -0.06, 0.02))
            # Soft vertical tone modulation mimicking real read-depth windows
            mid_wave = 0.04 * np.sin((sub_x - 0.89) * 95.0)
            amp_val = 0.50 + grad + mid_wave + block_amp
            # Make rows near bottom slightly cooler olive-yellow like reference
            if r >= 23:
                amp_val = amp_val - 0.05
        else:
            block_amp = np.repeat(rng.normal(0.0, 0.032, size=sub_x.size // 6 + 1), 6)[:sub_x.size]
            amp_val = 0.58 + block_amp
        mat[r, mask] = amp_val

    # Add distinct dark blue/black flanking bands on specific Group I rows (like reference)
    dark_specs = [
        (1, 0.822, 0.941, -0.45),
        (2, 0.820, 0.858, -0.32),
        (4, 0.820, 0.840, -0.48),
        (5, 0.820, 0.838, -0.46),
        (9, 0.866, 0.941, -0.34),
        (11, 0.820, 0.850, -0.58),
        (12, 0.818, 0.938, -0.56),
        (12, 1.008, 1.068, -0.52),
        (13, 0.820, 0.942, -0.44),
        (14, 0.866, 0.945, -0.60),
        (14, 0.972, 1.068, -0.38),
    ]
    for r, lo, hi, val in dark_specs:
        m = (xs >= lo) & (xs <= hi)
        mat[r, m] = np.minimum(mat[r, m], val + rng.normal(0.0, 0.09, size=m.sum()))

    # Bright localized yellow spots on a few left-flank bins matching reference
    spot_specs = [
        (0, 0.852, 0.856, 0.62), (1, 0.828, 0.831, 0.60), (2, 0.831, 0.839, 0.62),
        (5, 0.858, 0.864, 0.60), (7, 0.858, 0.865, 0.58), (11, 0.842, 0.849, 0.60),
        (12, 0.845, 0.849, 0.58), (14, 0.846, 0.851, 0.58), (14, 0.860, 0.865, 0.62),
        (1, 0.900, 0.906, 0.60), (2, 0.875, 0.880, 0.58), (11, 1.000, 1.006, 0.58),
    ]
    for r, lo, hi, val in spot_specs:
        m = (xs >= lo) & (xs <= hi)
        mat[r, m] = val

    # Crisp dark core stripe around 0.935-0.940 for rows 1..5, 11..14
    for r in [2, 3, 4, 5, 12, 14]:
        m = (xs >= 0.892) & (xs <= 0.938) & (xs < amp_ranges[r][0])
        mat[r, m] = -0.35 + rng.normal(0.0, 0.10, size=m.sum())

    # Occasional deep-amplified yellow stripes inside 0.945..0.968 for all rows
    core_m = (xs >= 0.946) & (xs <= 0.966)
    for r in range(n_rows):
        if r == 0:
            mat[r, core_m] = 0.58 + rng.normal(0.0, 0.04, size=core_m.sum())
        else:
            mat[r, core_m] = np.maximum(mat[r, core_m], 0.56 + rng.normal(0.0, 0.04, size=core_m.sum()))

    # Missing vertical white gap stripes matching reference
    gap_intervals = [
        (0.815, 0.817), (0.831, 0.833), (0.840, 0.8415), (0.854, 0.8555),
        (0.868, 0.8695), (0.874, 0.8755), (0.881, 0.8825), (0.910, 0.9115),
        (0.925, 0.927), (0.934, 0.9355), (0.942, 0.944), (0.947, 0.9485),
        (0.955, 0.957), (0.965, 0.9665), (0.971, 0.9725), (0.985, 0.9865),
        (0.996, 0.998), (1.006, 1.008), (1.018, 1.020), (1.025, 1.027),
        (1.031, 1.0325), (1.037, 1.0385), (1.044, 1.046), (1.052, 1.054),
        (1.061, 1.0625),
    ]
    for lo, hi in gap_intervals:
        mat[:, (xs >= lo) & (xs <= hi)] = np.nan

    # Slight extra dark/light noise around 0.85-0.88 for Group II
    for r in range(15, n_rows):
        m = (xs >= 0.812) & (xs < 0.885) & ~np.isnan(mat[r])
        mat[r, m] = np.clip(mat[r, m], -0.35, 0.12)

    mat = np.clip(mat, -0.7, 0.7)

    ax_b = fig.add_axes([0.118, 0.072, 0.452, 0.404])
    im = ax_b.imshow(
        mat, aspect="auto", cmap=hm_cmap, norm=hm_norm, interpolation="nearest",
        extent=[x_min, x_max, n_rows - 0.5, -0.5],
    )

    # Cyan highlight box around core locus M1 (MDR1 position ~0.957 to 0.964)
    box_x0, box_x1 = 0.9575, 0.9630
    rect = Rectangle((box_x0, -0.55), box_x1 - box_x0, n_rows + 0.10,
                     fill=False, edgecolor=box_color, linewidth=1.8, zorder=6, clip_on=False)
    ax_b.add_patch(rect)
    ax_b.text(0.5 * (box_x0 + box_x1), -0.95, "核心枢纽 M1",
              ha="center", va="bottom", fontsize=9.0, fontweight="bold",
              color="#111111", clip_on=False)

    # Red triangle breakpoint markers
    left_tri_rows = [
        (1, 0.9415), (3, 0.9430), (4, 0.9385), (6, 0.9365),
        (8, 0.8655), (10, 0.9380), (11, 0.9345), (13, 0.9425), (14, 0.9450),
        (15, 0.8855), (17, 0.8855), (19, 0.8855), (22, 0.8855),
        (24, 0.8855), (27, 0.8855), (29, 0.8855),
    ]
    right_tri_rows = [
        (1, 1.0575), (3, 0.9800), (4, 0.9950), (6, 0.9730), (7, 0.9730),
        (8, 1.0310), (11, 1.0085), (13, 0.9715), (14, 0.9715),
        (15, 0.9715), (17, 0.9715), (19, 0.9785), (22, 0.9715),
        (24, 0.9715), (27, 0.9715), (29, 0.9715),
    ]
    for r, x_pos in left_tri_rows:
        ax_b.plot(x_pos, r, marker=">", color=tri_color, markersize=6.4,
                  markeredgecolor="#8B0000" if not recolor else "#222222",
                  markeredgewidth=0.35, zorder=7)
    for r, x_pos in right_tri_rows:
        ax_b.plot(x_pos, r, marker="<", color=tri_color, markersize=6.4,
                  markeredgecolor="#8B0000" if not recolor else "#222222",
                  markeredgewidth=0.35, zorder=7)

    # Axes styling for Panel B
    ax_b.set_xlim(x_min, x_max)
    ax_b.set_ylim(n_rows - 0.5, -0.5)
    ax_b.set_yticks(range(n_rows))
    ax_b.set_yticklabels(row_labels, fontsize=7.1, color="#111111")
    ax_b.tick_params(axis="y", length=2.2, pad=3, width=0.8)
    ax_b.set_xticks([0.85, 0.90, 0.95, 1.00, 1.05])
    ax_b.set_xticklabels(["0.85", "0.90", "0.95", "1.00", "1.05"],
                         fontsize=9.0, fontweight="bold", color="#111111")
    ax_b.tick_params(axis="x", length=3.8, pad=4, width=1.0)
    for sp in ("top", "right", "left", "bottom"):
        ax_b.spines[sp].set_visible(False)

    ax_b.text(1.070, n_rows + 1.45, "1e6", fontsize=8.8, fontweight="bold",
              ha="right", va="top", color="#111111", clip_on=False)
    ax_b.set_xlabel("分区 5 坐标位置", fontsize=10.8, fontweight="bold",
                    labelpad=10, color="#111111")

    # Right-side curly braces for Group I and Group II
    _draw_curly_brace(ax_b, 1.073, 1.080, -0.25, 14.35, color="#111111", lw=1.05)
    ax_b.text(1.084, 7.05, "组别 I", fontsize=10.2, fontweight="bold",
              va="center", ha="left", color="#111111", clip_on=False)

    _draw_curly_brace(ax_b, 1.073, 1.080, 14.75, 30.30, color="#111111", lw=1.05)
    ax_b.text(1.084, 22.55, "组别 II", fontsize=10.2, fontweight="bold",
              va="center", ha="left", color="#111111", clip_on=False)

    # Discrete horizontal colorbar above Panel B
    cax = fig.add_axes([0.156, 0.530, 0.404, 0.0155])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", boundaries=hm_bounds,
                      ticks=[-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6])
    cb.outline.set_visible(False)
    cb.ax.set_xticklabels(["-0.6", "-0.4", "-0.2", "0", "0.2", "0.4", "0.6"],
                          fontsize=7.6, color="#111111")
    cb.ax.tick_params(length=2.8, width=0.8, pad=2)
    fig.text(0.146, 0.538, r"$\log_2$ 增益比值", ha="right", va="center",
             fontsize=10.5, fontweight="bold", color="#111111")
    fig.text(0.008, 0.578, "B", fontsize=14.0, fontweight="bold", color="#111111", va="top")

    # =========================================================================
    # PANEL C: Dual-y-axis grouped bar chart
    # =========================================================================
    ax_c = fig.add_axes([0.718, 0.362, 0.214, 0.162])
    ax_c2 = ax_c.twinx()

    cats = ["间隔区", "非编码区", "边缘区", "主编码区"]
    xc = np.arange(len(cats))
    bw = 0.36

    vals_bp = [228, 30, 2, 24]
    vals_ref = [7901855, 1321597, 97910, 10000000]
    labels_bp = ["228", "30", "2", "24"]
    labels_ref = ["7,901,855", "1,321,597", "97,910", r"$1\times10^7$"]

    b1 = ax_c.bar(xc - bw / 2, vals_bp, width=bw, color=c_bar1, edgecolor="none",
                  label="串联重复断点 (n=284)", zorder=3)
    b2 = ax_c2.bar(xc + bw / 2, vals_ref, width=bw, color=c_bar2, edgecolor="none",
                   label="核心参考集 (n=20,917,461)", zorder=3)

    # Vertical labels above bars
    for rect_b, lbl in zip(b1, labels_bp):
        h = rect_b.get_height()
        ax_c.text(rect_b.get_x() + rect_b.get_width() / 2, h + 7, lbl,
                  rotation=90, ha="center", va="bottom", fontsize=7.6, color="#111111")
    for rect_b, lbl in zip(b2, labels_ref):
        h = rect_b.get_height()
        ax_c2.text(rect_b.get_x() + rect_b.get_width() / 2, h + 5.5e5, lbl,
                   rotation=90, ha="center", va="bottom", fontsize=7.6, color="#111111")

    ax_c.set_ylim(0, 285)
    ax_c.set_yticks([0, 100, 200])
    ax_c.set_yticklabels(["0", "100", "200"], fontsize=9.0, fontweight="bold", color="#111111")
    ax_c.set_ylabel("计数", fontsize=10.5, fontweight="bold", labelpad=5, color="#111111")

    ax_c2.set_ylim(0, 2.0e7)
    ax_c2.set_yticks([0, 5.0e6, 1.0e7, 1.5e7, 2.0e7])
    ax_c2.set_yticklabels(["0", "5.0e6", "1.0e7", "1.5e7", "2.0e7"],
                          fontsize=8.6, fontweight="bold", color="#111111")

    ax_c.set_xticks(xc)
    ax_c.set_xticklabels(cats, fontsize=8.8, fontweight="bold", color="#111111")
    ax_c.set_xlabel("结构分区类别", fontsize=10.5, fontweight="bold", labelpad=7, color="#111111")
    ax_c.tick_params(axis="x", length=3.5, width=1.0, pad=4)
    ax_c.tick_params(axis="y", length=3.5, width=1.0, pad=3)
    ax_c2.tick_params(axis="y", length=3.5, width=1.0, pad=3)

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c2.spines["top"].set_visible(False)
    ax_c2.spines["left"].set_visible(False)
    ax_c.spines["left"].set_linewidth(1.1)
    ax_c.spines["bottom"].set_linewidth(1.1)
    ax_c2.spines["right"].set_linewidth(1.1)

    # Legend above Panel C
    handles = [b1, b2]
    labels = ["串联重复断点 (n=284)", "核心参考集 (n=20,917,461)"]
    ax_c.legend(handles, labels, loc="lower left", bbox_to_anchor=(-0.03, 1.03),
                frameon=False, fontsize=8.6, handlelength=1.4, handletextpad=0.6,
                labelspacing=0.4)
    fig.text(0.658, 0.578, "C", fontsize=14.0, fontweight="bold", color="#111111", va="top")

    # =========================================================================
    # PANEL D: Composition peak profile around breakpoint
    # =========================================================================
    ax_d = fig.add_axes([0.718, 0.072, 0.252, 0.165])

    xr = np.linspace(-5000, 5000, 600)
    rng_d = np.random.default_rng(10512)
    # Realistic fine-grained random walk + smooth mean-reverting baseline
    raw_noise = rng_d.normal(0.0, 0.0055, size=xr.size)
    kernel = np.exp(-0.5 * (np.linspace(-2.5, 2.5, 9)) ** 2)
    kernel /= kernel.sum()
    smooth_noise = np.convolve(raw_noise, kernel, mode="same")
    # High-freq jitter
    jitter = rng_d.normal(0.0, 0.0022, size=xr.size)
    # Gentle downward drift from left to right + crisp central peak at x=-40
    baseline = 0.811 - 0.0012 * (xr / 5000.0) + 0.004 * np.sin(xr / 1150.0)
    peak_broad = 0.022 * np.exp(-0.5 * ((xr + 180.0) / 620.0) ** 2)
    peak_sharp = 0.028 * np.exp(-0.5 * ((xr + 30.0) / 180.0) ** 2)
    yr = baseline + peak_broad + peak_sharp + smooth_noise * 2.1 + jitter

    ax_d.axvline(0, color="#CCCCCC", linewidth=1.1, zorder=1)
    ax_d.plot(xr, yr, color=d_line_color, linewidth=0.9, zorder=3)

    # Top annotation with short downward arrow
    ax_d.annotate(
        "串联重复断点",
        xy=(0, 0.864), xytext=(0, 0.892),
        ha="center", va="bottom",
        fontsize=9.2, color="#111111",
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0,
                        mutation_scale=9, shrinkA=1, shrinkB=1),
        annotation_clip=False,
    )

    ax_d.set_xlim(-5000, 5000)
    ax_d.set_ylim(0.755, 0.885)
    ax_d.set_xticks([-4000, -2000, 0, 2000, 4000])
    ax_d.set_xticklabels(["-4000", "-2000", "0", "2000", "4000"],
                         fontsize=8.8, fontweight="bold", color="#111111")
    ax_d.set_yticks([0.76, 0.78, 0.80, 0.82, 0.84, 0.86, 0.88])
    ax_d.set_yticklabels(["0.76", "0.78", "0.80", "0.82", "0.84", "0.86", "0.88"],
                         fontsize=8.6, fontweight="bold", color="#111111")
    ax_d.set_xlabel("相对位置", fontsize=10.8, fontweight="bold", labelpad=8, color="#111111")
    ax_d.set_ylabel("特征占比", fontsize=10.5, fontweight="bold", labelpad=6, color="#111111")
    ax_d.tick_params(axis="both", length=3.5, width=1.0, pad=3.5)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(1.1)
    ax_d.spines["bottom"].set_linewidth(1.1)

    fig.text(0.658, 0.268, "D", fontsize=14.0, fontweight="bold", color="#111111", va="top")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
