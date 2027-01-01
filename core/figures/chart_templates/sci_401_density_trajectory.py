# -*- coding: utf-8 -*-
"""1:1 publication-grade replication of d00401 (Nat Ecol Evol Fig. 3 style).

Four-panel confidence-band trajectories and error-bar distributions with
inline phylogenetic/topology legends. All terminology localized to Chinese
and sanitized into generic systems/engineering terms.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_color: str, factor: float = 0.68) -> str:
    r, g, b = mcolors.to_rgb(hex_color)
    return mcolors.to_hex((r * factor, g * factor, b * factor))


def _lighten(hex_color: str, mix: float = 0.65) -> str:
    r, g, b = mcolors.to_rgb(hex_color)
    return mcolors.to_hex((r + (1.0 - r) * mix, g + (1.0 - g) * mix, b + (1.0 - b) * mix))


def _resolve_colors():
    use_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_palette:
        pal = get_palette("auto")
        col_red = pal[0]
        col_blue = pal[1 % len(pal)]
        col_green = pal[2 % len(pal)]
        col_band = _lighten(pal[3 % len(pal)], 0.85)
    else:
        # Exact reference colors sampled from Nat Ecol Evol Fig. 3
        col_red = "#A62B2B"
        col_blue = "#2B2D6E"
        col_green = "#99C97C"
        col_band = "#ECEDEC"
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name and not use_palette:
        cmap = plt.get_cmap(cmap_name)
        col_red = mcolors.to_hex(cmap(0.18))
        col_blue = mcolors.to_hex(cmap(0.55))
        col_green = mcolors.to_hex(cmap(0.84))
    return col_red, col_blue, col_green, col_band


def _draw_ribbon(ax, x, mid, lo, hi, color, core_width=3.0, outline_factor=0.62, fill_alpha=0.28):
    edge_col = _darken(color, 0.88)
    core_edge = _darken(color, outline_factor)
    ax.fill_between(x, lo, hi, color=color, alpha=fill_alpha, linewidth=0, zorder=2)
    ax.plot(x, hi, color=edge_col, linewidth=1.05, zorder=3)
    ax.plot(x, lo, color=edge_col, linewidth=1.05, zorder=3)
    line, = ax.plot(x, mid, color=color, linewidth=core_width, solid_capstyle="round",
                    solid_joinstyle="round", zorder=4)
    line.set_path_effects([
        pe.Stroke(linewidth=core_width + 1.35, foreground=core_edge),
        pe.Normal(),
    ])


def _draw_err_series(ax, x_arr, mid_arr, lo_arr, hi_arr, color, marker,
                     markersize=7.6, zorder=4):
    edge_col = "#1D1D1D"
    for xi, yi, li, hi in zip(x_arr, mid_arr, lo_arr, hi_arr):
        if yi is None:
            continue
        ax.plot([xi, xi], [li, hi], color="#1A1A1A", linewidth=1.15,
                solid_capstyle="butt", zorder=zorder - 1)
        ax.plot(xi, yi, marker=marker, markersize=markersize,
                markerfacecolor=color, markeredgecolor=edge_col,
                markeredgewidth=0.75, linestyle="None", zorder=zorder)


def _style_panel(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="both", which="major", colors="#111111",
                   length=4.2, width=0.85, labelsize=9.5, pad=3.5)
    ax.set_facecolor("#FFFFFF")


def _draw_tree_pair(ax, y_center, leaf_colors, leaf_labels, x0=0.03, x1=0.27,
                    x2=0.53, x3=0.69, dy_main=0.062, dy_sub=0.032, lw=1.45,
                    fontsize=9.2, dead_lower=False, dead_color="#C62828"):
    col_line = "#111111"
    # Root trunk
    ax.plot([x0, x1], [y_center, y_center], color=col_line, lw=lw, solid_capstyle="butt")
    y_up = y_center + dy_main
    y_dn = y_center - dy_main
    ax.plot([x1, x1], [y_dn, y_up], color=col_line, lw=lw, solid_capstyle="butt")

    # Upper clade (always bifurcating)
    ax.plot([x1, x2], [y_up, y_up], color=col_line, lw=lw, solid_capstyle="butt")
    ax.plot([x2, x2], [y_up - dy_sub, y_up + dy_sub], color=col_line, lw=lw, solid_capstyle="butt")
    ax.plot([x2, x3], [y_up + dy_sub, y_up + dy_sub], color=col_line, lw=lw, solid_capstyle="butt")
    ax.plot([x2, x3], [y_up - dy_sub, y_up - dy_sub], color=col_line, lw=lw, solid_capstyle="butt")
    ax.text(x3 + 0.045, y_up + dy_sub, leaf_labels[0], color=leaf_colors[0],
            fontsize=fontsize, va="center", ha="left", fontweight="normal")
    ax.text(x3 + 0.045, y_up - dy_sub, leaf_labels[1], color=leaf_colors[1],
            fontsize=fontsize, va="center", ha="left", fontweight="normal")

    # Lower clade (either bifurcating or terminated with X)
    if dead_lower:
        ax.plot([x1, x2], [y_dn, y_dn], color=col_line, lw=lw, solid_capstyle="butt")
        ax.plot(x2, y_dn, marker="x", markersize=9.5, markeredgewidth=2.1,
                color=dead_color, zorder=5)
    else:
        ax.plot([x1, x2], [y_dn, y_dn], color=col_line, lw=lw, solid_capstyle="butt")
        ax.plot([x2, x2], [y_dn - dy_sub, y_dn + dy_sub], color=col_line, lw=lw, solid_capstyle="butt")
        ax.plot([x2, x3], [y_dn + dy_sub, y_dn + dy_sub], color=col_line, lw=lw, solid_capstyle="butt")
        ax.plot([x2, x3], [y_dn - dy_sub, y_dn - dy_sub], color=col_line, lw=lw, solid_capstyle="butt")
        ax.text(x3 + 0.045, y_dn + dy_sub, leaf_labels[2], color=leaf_colors[2],
                fontsize=fontsize, va="center", ha="left", fontweight="normal")
        ax.text(x3 + 0.045, y_dn - dy_sub, leaf_labels[3], color=leaf_colors[3],
                fontsize=fontsize, va="center", ha="left", fontweight="normal")


def build_figure(out_png: Path):
    col_red, col_blue, col_green, col_band = _resolve_colors()

    # Exact aspect ratio of reference: 1505 / 1827 = 0.82375 (compensated for tight bbox)
    fig = plt.figure(figsize=(7.99, 10.0), facecolor="#FFFFFF")

    # Subplot geometry (carefully balanced for zero overlap & exact 0.824 aspect ratio)
    ax_a = fig.add_axes([0.088, 0.558, 0.324, 0.410])
    ax_b = fig.add_axes([0.488, 0.558, 0.312, 0.410])
    ax_c = fig.add_axes([0.088, 0.055, 0.324, 0.415])
    ax_d = fig.add_axes([0.488, 0.055, 0.312, 0.415])

    ax_leg_top = fig.add_axes([0.805, 0.558, 0.190, 0.410])
    ax_leg_mid = fig.add_axes([0.805, 0.468, 0.190, 0.072])
    ax_leg_bot = fig.add_axes([0.805, 0.055, 0.190, 0.415])

    for ax_l in (ax_leg_top, ax_leg_mid, ax_leg_bot):
        ax_l.set_xlim(0, 1)
        ax_l.set_ylim(0, 1)
        ax_l.axis("off")

    # Sanitized generic stage labels (14 sequential stages)
    stage_labels = [
        "初段", "早1", "中1", "晚1", "早2", "中2", "晚2",
        "早3", "过3", "中3", "晚3", "末3", "早4", "晚4"
    ]
    x_stage = np.arange(len(stage_labels), dtype=float)

    # Sanitized generic subsystem labels (8 modules)
    module_labels = ["主控", "励磁", "换热", "输运", "调压", "储能", "驱动", "汇聚"]
    x_mod = np.arange(len(module_labels), dtype=float)

    # ------------------------------------------------------------------
    # Panel a: Confidence-band trajectories (Early vs Late)
    # ------------------------------------------------------------------
    a_red_mid = np.array([0.432, 0.409, 0.386, 0.363, 0.364, 0.359, 0.358,
                          0.352, 0.353, 0.342, 0.337, 0.334, 0.334, 0.336])
    a_red_lo  = np.array([0.427, 0.404, 0.378, 0.352, 0.353, 0.348, 0.347,
                          0.340, 0.341, 0.330, 0.326, 0.322, 0.322, 0.325])
    a_red_hi  = np.array([0.438, 0.415, 0.394, 0.372, 0.375, 0.370, 0.369,
                          0.364, 0.364, 0.353, 0.349, 0.347, 0.346, 0.349])

    a_blu_mid = np.array([0.228, 0.205, 0.175, 0.141, 0.144, 0.135, 0.130,
                          0.136, 0.131, 0.123, 0.116, 0.104, 0.088, 0.081])
    a_blu_lo  = np.array([0.212, 0.186, 0.155, 0.114, 0.117, 0.104, 0.098,
                          0.100, 0.101, 0.094, 0.084, 0.072, 0.059, 0.058])
    a_blu_hi  = np.array([0.244, 0.223, 0.193, 0.167, 0.169, 0.164, 0.162,
                          0.172, 0.161, 0.153, 0.148, 0.135, 0.117, 0.106])

    # Vertical transition band in panel a (around stage 晚1)
    band_a_l, band_a_r = 2.28, 3.30
    ax_a.axvspan(band_a_l, band_a_r, ymin=0.0, ymax=0.975, color=col_band, alpha=0.95, zorder=0)
    ax_a.plot([band_a_l, band_a_l], [0.025, 0.455], color="#333333",
              linewidth=1.15, linestyle=(0, (6, 6)), zorder=1)
    ax_a.plot([band_a_r, band_a_r], [0.025, 0.455], color="#333333",
              linewidth=1.15, linestyle=(0, (6, 6)), zorder=1)

    _draw_ribbon(ax_a, x_stage, a_red_mid, a_red_lo, a_red_hi, col_red,
                 core_width=2.8, outline_factor=0.60, fill_alpha=0.28)
    _draw_ribbon(ax_a, x_stage, a_blu_mid, a_blu_lo, a_blu_hi, col_blue,
                 core_width=2.8, outline_factor=0.55, fill_alpha=0.27)

    _style_panel(ax_a)
    ax_a.set_xlim(-0.45, 13.45)
    ax_a.set_ylim(0.025, 0.465)
    ax_a.set_xticks(x_stage)
    ax_a.set_xticklabels(stage_labels, rotation=90, fontsize=8.8, va="top", ha="center")
    ax_a.set_yticks([0.1, 0.2, 0.3, 0.4])
    ax_a.set_yticklabels(["0.1", "0.2", "0.3", "0.4"])
    ax_a.set_ylabel("归一化响应谱散度 (JSD)", fontsize=10.5, labelpad=6, color="#111111")

    # ------------------------------------------------------------------
    # Panel b: Error-bar distributions across 8 modules
    # ------------------------------------------------------------------
    b_blu_tri_m = [0.213, 0.229, 0.247, 0.256, 0.219, 0.321, 0.078, 0.221]
    b_blu_tri_l = [0.197, 0.202, 0.214, 0.226, 0.192, 0.303, 0.025, 0.117]
    b_blu_tri_h = [0.228, 0.256, 0.281, 0.285, 0.246, 0.340, 0.131, 0.325]

    b_blu_sq_m  = [0.236, 0.281, 0.245, 0.240, 0.222, 0.319, 0.094, 0.211]
    b_blu_sq_l  = [0.223, 0.244, 0.216, 0.213, 0.192, 0.301, 0.025, 0.116]
    b_blu_sq_h  = [0.250, 0.318, 0.275, 0.268, 0.251, 0.336, 0.163, 0.306]

    b_red_tri_m = [0.317, 0.341, 0.352, 0.365, 0.375, 0.397, 0.409, 0.415]
    b_red_tri_l = [0.303, 0.322, 0.341, 0.351, 0.364, 0.391, 0.375, 0.360]
    b_red_tri_h = [0.331, 0.360, 0.364, 0.379, 0.386, 0.402, 0.443, 0.470]

    b_red_sq_m  = [0.334, 0.383, 0.347, 0.357, 0.370, 0.394, 0.412, 0.422]
    b_red_sq_l  = [0.319, 0.359, 0.337, 0.343, 0.356, 0.389, 0.378, 0.376]
    b_red_sq_h  = [0.349, 0.407, 0.358, 0.371, 0.384, 0.399, 0.446, 0.468]

    off_tri, off_sq = -0.095, 0.095
    _draw_err_series(ax_b, x_mod + off_tri, b_blu_tri_m, b_blu_tri_l, b_blu_tri_h,
                     col_blue, "^", markersize=8.0, zorder=4)
    _draw_err_series(ax_b, x_mod + off_sq,  b_blu_sq_m,  b_blu_sq_l,  b_blu_sq_h,
                     col_blue, "s", markersize=6.4, zorder=4)
    _draw_err_series(ax_b, x_mod + off_tri, b_red_tri_m, b_red_tri_l, b_red_tri_h,
                     col_red, "^", markersize=8.0, zorder=5)
    _draw_err_series(ax_b, x_mod + off_sq,  b_red_sq_m,  b_red_sq_l,  b_red_sq_h,
                     col_red, "s", markersize=6.4, zorder=5)

    _style_panel(ax_b)
    ax_b.set_xlim(-0.52, 7.52)
    ax_b.set_ylim(-0.02, 0.525)
    ax_b.set_xticks(x_mod)
    ax_b.set_xticklabels(module_labels, fontsize=8.8)
    ax_b.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax_b.set_yticklabels(["0.0", "0.1", "0.2", "0.3", "0.4", "0.5"])

    # ------------------------------------------------------------------
    # Panel c: Confidence-band trajectories (Singletons vs Ohnologues)
    # ------------------------------------------------------------------
    c_grn_mid = np.array([0.335, 0.357, 0.336, 0.281, 0.275, 0.282, 0.278,
                          0.272, 0.283, 0.284, 0.287, 0.277, 0.288, 0.268])
    c_grn_lo  = np.array([0.328, 0.350, 0.322, 0.264, 0.253, 0.260, 0.257,
                          0.249, 0.255, 0.258, 0.260, 0.252, 0.259, 0.247])
    c_grn_hi  = np.array([0.342, 0.364, 0.349, 0.299, 0.296, 0.304, 0.299,
                          0.295, 0.310, 0.310, 0.313, 0.303, 0.317, 0.289])

    c_red_mid = np.array([0.315, 0.325, 0.300, 0.247, 0.241, 0.250, 0.250,
                          0.233, 0.232, 0.226, 0.231, 0.215, 0.230, 0.226])
    c_red_lo  = np.array([0.311, 0.320, 0.291, 0.236, 0.229, 0.234, 0.238,
                          0.220, 0.219, 0.211, 0.215, 0.203, 0.210, 0.205])
    c_red_hi  = np.array([0.320, 0.331, 0.309, 0.258, 0.253, 0.266, 0.262,
                          0.247, 0.245, 0.240, 0.247, 0.228, 0.251, 0.247])

    # Vertical transition band in panel c (enclosing 中1 & 晚1)
    band_c_l, band_c_r = 1.94, 3.04
    ax_c.axvspan(band_c_l, band_c_r, ymin=0.0, ymax=1.0, color=col_band, alpha=0.95, zorder=0)
    ax_c.plot([band_c_l, band_c_l], [0.193, 0.376], color="#333333",
              linewidth=1.15, linestyle=(0, (6, 6)), zorder=1)
    ax_c.plot([band_c_r, band_c_r], [0.193, 0.376], color="#333333",
              linewidth=1.15, linestyle=(0, (6, 6)), zorder=1)

    _draw_ribbon(ax_c, x_stage, c_red_mid, c_red_lo, c_red_hi, col_red,
                 core_width=2.4, outline_factor=0.62, fill_alpha=0.22)
    _draw_ribbon(ax_c, x_stage, c_grn_mid, c_grn_lo, c_grn_hi, col_green,
                 core_width=2.4, outline_factor=0.64, fill_alpha=0.21)

    _style_panel(ax_c)
    ax_c.set_xlim(-0.45, 13.45)
    ax_c.set_ylim(0.193, 0.376)
    ax_c.set_xticks(x_stage)
    ax_c.set_xticklabels(stage_labels, rotation=90, fontsize=8.8, va="top", ha="center")
    ax_c.set_yticks([0.20, 0.25, 0.30, 0.35])
    ax_c.set_yticklabels(["0.20", "0.25", "0.30", "0.35"])
    ax_c.set_ylabel("归一化响应谱散度 (JSD)", fontsize=10.5, labelpad=6, color="#111111")

    # ------------------------------------------------------------------
    # Panel d: Error-bar distributions (Singletons vs Ohnologues)
    # ------------------------------------------------------------------
    d_x_gt = x_mod + np.array([-0.15, -0.09, -0.15, -0.15, -0.15, -0.15, -0.15, -0.15])
    d_x_rt = x_mod + np.array([-0.05,  0.09, -0.05, -0.05, -0.05, -0.05, -0.05, -0.05])
    d_x_gs = x_mod + np.array([ 0.06,  0.06,  0.06,  0.06,  0.06,  0.06,  0.06,  0.06])
    d_x_rs = x_mod + np.array([ 0.16,  0.16,  0.16,  0.16,  0.16,  0.16,  0.16,  0.16])

    d_grn_tri_m = [0.265, 0.326, 0.312, 0.362, 0.314, 0.282, 0.310, 0.284]
    d_grn_tri_l = [0.249, 0.302, 0.288, 0.332, 0.285, 0.273, 0.282, 0.258]
    d_grn_tri_h = [0.281, 0.351, 0.335, 0.392, 0.343, 0.292, 0.339, 0.310]

    d_grn_sq_m  = [0.290, None,  0.311, 0.363, 0.314, 0.327, 0.333, 0.379]
    d_grn_sq_l  = [0.274, None,  0.287, 0.330, 0.278, 0.310, 0.308, 0.348]
    d_grn_sq_h  = [0.307, None,  0.335, 0.396, 0.350, 0.344, 0.358, 0.410]

    d_red_tri_m = [0.241, 0.316, 0.242, 0.266, 0.237, 0.272, 0.249, 0.333]
    d_red_tri_l = [0.214, 0.282, 0.231, 0.252, 0.223, 0.263, 0.207, 0.290]
    d_red_tri_h = [0.268, 0.351, 0.253, 0.280, 0.252, 0.282, 0.291, 0.377]

    d_red_sq_m  = [0.261, None,  0.235, 0.270, 0.247, 0.317, 0.264, 0.400]
    d_red_sq_l  = [0.244, None,  0.224, 0.257, 0.233, 0.307, 0.238, 0.334]
    d_red_sq_h  = [0.278, None,  0.246, 0.283, 0.261, 0.327, 0.289, 0.465]

    _draw_err_series(ax_d, d_x_gt, d_grn_tri_m, d_grn_tri_l, d_grn_tri_h,
                     col_green, "^", markersize=8.0, zorder=4)
    _draw_err_series(ax_d, d_x_gs, d_grn_sq_m,  d_grn_sq_l,  d_grn_sq_h,
                     col_green, "s", markersize=6.4, zorder=4)
    _draw_err_series(ax_d, d_x_rt, d_red_tri_m, d_red_tri_l, d_red_tri_h,
                     col_red, "^", markersize=8.0, zorder=5)
    _draw_err_series(ax_d, d_x_rs, d_red_sq_m,  d_red_sq_l,  d_red_sq_h,
                     col_red, "s", markersize=6.4, zorder=5)

    _style_panel(ax_d)
    ax_d.set_xlim(-0.52, 7.52)
    ax_d.set_ylim(0.188, 0.482)
    ax_d.set_xticks(x_mod)
    ax_d.set_xticklabels(module_labels, fontsize=8.8)
    ax_d.set_yticks([0.20, 0.30, 0.40])
    ax_d.set_yticklabels(["0.20", "0.30", "0.40"])

    # ------------------------------------------------------------------
    # Right-side inline legends with topology trees
    # ------------------------------------------------------------------
    # Top row legend (Late vs Early)
    ax_leg_top.plot(0.15, 0.905, marker="o", markersize=9.2, color=col_blue,
                    markeredgecolor="none")
    ax_leg_top.text(0.24, 0.905, "晚期再平衡", fontsize=10.2, va="center",
                    ha="left", color="#111111")
    _draw_tree_pair(ax_leg_top, y_center=0.735,
                    leaf_colors=[col_blue, col_blue, "#111111", "#111111"],
                    leaf_labels=["甲1", "甲2", "乙1", "乙2"],
                    dy_main=0.068, dy_sub=0.036, lw=1.45, fontsize=9.2)

    ax_leg_top.plot(0.15, 0.545, marker="o", markersize=9.2, color=col_red,
                    markeredgecolor="none")
    ax_leg_top.text(0.24, 0.545, "早期再平衡", fontsize=10.2, va="center",
                    ha="left", color="#111111")
    _draw_tree_pair(ax_leg_top, y_center=0.375,
                    leaf_colors=[col_red, "#111111", col_red, "#111111"],
                    leaf_labels=["甲1", "乙1", "甲2", "乙2"],
                    dy_main=0.068, dy_sub=0.036, lw=1.45, fontsize=9.2)

    ax_leg_top.text(0.49, 0.195, "偶联支路对", fontsize=10.0, va="center",
                    ha="center", color="#111111")

    # Middle shape legend (Immature vs Mature)
    ax_leg_mid.plot(0.14, 0.70, marker="^", markersize=8.5, color="#111111",
                    markeredgecolor="#111111")
    ax_leg_mid.text(0.24, 0.70, "初态", fontsize=10.0, va="center",
                    ha="left", color="#111111")
    ax_leg_mid.plot(0.14, 0.28, marker="s", markersize=7.2, color="#111111",
                    markeredgecolor="#111111")
    ax_leg_mid.text(0.24, 0.28, "稳态", fontsize=10.0, va="center",
                    ha="left", color="#111111")

    # Bottom row legend (Ohnologues vs Singletons)
    ax_leg_bot.plot(0.15, 0.715, marker="o", markersize=9.2, color=col_red,
                    markeredgecolor="none")
    ax_leg_bot.text(0.24, 0.715, "双支偶联", fontsize=10.2, va="center",
                    ha="left", color="#111111")
    _draw_tree_pair(ax_leg_bot, y_center=0.545,
                    leaf_colors=[col_red, "#111111", col_red, "#111111"],
                    leaf_labels=["甲1", "乙1", "甲2", "乙2"],
                    dy_main=0.068, dy_sub=0.036, lw=1.45, fontsize=9.2)

    ax_leg_bot.plot(0.15, 0.345, marker="o", markersize=9.2, color=col_green,
                    markeredgecolor="none")
    ax_leg_bot.text(0.24, 0.345, "单支独立", fontsize=10.2, va="center",
                    ha="left", color="#111111")
    _draw_tree_pair(ax_leg_bot, y_center=0.195,
                    leaf_colors=[_darken(col_green, 0.78), _darken(col_green, 0.78), "#111111", "#111111"],
                    leaf_labels=["甲1", "乙1", "", ""],
                    dy_main=0.062, dy_sub=0.034, lw=1.45, fontsize=9.2,
                    dead_lower=True, dead_color=col_red)

    ax_leg_bot.text(0.49, 0.038, "跨系对应对", fontsize=10.0, va="center",
                    ha="center", color="#111111")

    # Bold lowercase panel tags (Nature Ecology & Evolution style)
    fig.text(0.014, 0.976, "a", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.436, 0.976, "b", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.014, 0.486, "c", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.436, 0.486, "d", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(
        sys.argv[1]
        if len(sys.argv) > 1
        else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    build_figure(out_path)
