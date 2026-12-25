"""1:1 publication-grade matplotlib replication of d00221 (Cell Genomics Fig4).
All labels localized to Chinese and desensitized to generic signal-detection benchmarks.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 12:
            pal = pal + pal
        caller_colors = {
            "A1": pal[0], "A2": pal[1], "A3": pal[2], "A4": pal[3], "A5": pal[4],
            "B1": pal[5], "B2": pal[6], "B3": pal[7], "B4": pal[8], "B5": pal[9],
        }
        ref_bar_colors = [pal[1], pal[0]]
        stack_colors = [pal[2], pal[3], pal[4], pal[5], pal[0]]
    else:
        caller_colors = {
            "A1": "#EC7BB7",  # pink
            "A2": "#8C4B9E",  # purple
            "A3": "#2D7CB8",  # blue
            "A4": "#47B04D",  # green
            "A5": "#F58220",  # orange
            "B1": "#F2DF22",  # yellow
            "B2": "#299E76",  # teal
            "B3": "#7E6BB0",  # lavender
            "B4": "#E52E89",  # magenta
            "B5": "#DF642B",  # rust orange
        }
        ref_bar_colors = ["#4584B5", "#F2644D"]  # CHM13 blue, GRCh38 red-orange
        # bottom to top: k24 (purple), k50 (sky blue), k36 (green), k100 (olive), Remaining (salmon)
        stack_colors = ["#BC77B3", "#33AEE2", "#2AB574", "#9E9D24", "#F5746D"]
    return caller_colors, ref_bar_colors, stack_colors


def _build_data():
    vaf_labels = [
        "0-0.005", "0.005-0.01", "0.01-0.015", "0.015-0.02",
        "0.02-0.03", "0.03-0.04", "0.04-0.05", "0.05-0.1", "0.1-0.165",
    ]
    map_labels = ["k24", "k36", "k50", "k100", "其余", "仅基准一"]

    # Panel A: VAF performance (SR: A1..A5, LR: B1..B5)
    a_data = {
        ("Recall", "SNV"): {
            "A1": ([0.50, 0.89, 0.94, 0.96, 0.96, 0.97, 0.97, 0.97, 0.97],
                   [0.50, 0.88, 0.94, 0.95, 0.95, 0.96, 0.96, 0.96, 0.96]),
            "A2": ([0.02, 0.49, 0.72, 0.87, 0.91, 0.92, 0.92, 0.92, 0.92],
                   [0.02, 0.46, 0.69, 0.85, 0.90, 0.91, 0.91, 0.91, 0.91]),
            "A3": ([0.02, 0.40, 0.67, 0.85, 0.90, 0.91, 0.92, 0.93, 0.93],
                   [0.02, 0.35, 0.59, 0.84, 0.90, 0.91, 0.92, 0.93, 0.93]),
            "A4": ([0.02, 0.05, 0.11, 0.27, 0.48, 0.70, 0.84, 0.88, 0.91],
                   [0.02, 0.05, 0.09, 0.24, 0.44, 0.66, 0.83, 0.87, 0.90]),
            "A5": ([0.01, 0.02, 0.04, 0.08, 0.17, 0.31, 0.53, 0.67, 0.83],
                   [0.01, 0.01, 0.02, 0.04, 0.09, 0.21, 0.37, 0.55, 0.79]),
        },
        ("Recall", "Indel"): {
            "A1": ([0.16, 0.34, 0.32, 0.30, 0.37, 0.44, 0.43, 0.53, 0.63],
                   [0.16, 0.34, 0.31, 0.29, 0.36, 0.44, 0.42, 0.52, 0.63]),
            "A2": ([0.05, 0.15, 0.21, 0.39, 0.38, 0.42, 0.41, 0.48, 0.63],
                   [0.05, 0.15, 0.20, 0.38, 0.36, 0.40, 0.38, 0.46, 0.61]),
            "A3": ([0.04, 0.20, 0.27, 0.37, 0.41, 0.49, 0.49, 0.51, 0.62],
                   [0.04, 0.18, 0.26, 0.36, 0.40, 0.48, 0.48, 0.50, 0.61]),
            "A4": ([0.01, 0.03, 0.04, 0.09, 0.15, 0.21, 0.28, 0.34, 0.53],
                   [0.01, 0.03, 0.04, 0.09, 0.15, 0.20, 0.27, 0.33, 0.52]),
            "A5": ([0.02, 0.08, 0.12, 0.17, 0.28, 0.37, 0.45, 0.60, 0.80],
                   [0.02, 0.08, 0.12, 0.17, 0.28, 0.37, 0.44, 0.59, 0.79]),
        },
        ("Recall", "SV"): {
            "B1": ([0.65, 0.74, 0.82, 0.82, 0.85, 0.86, 0.83, 0.84, 0.89],
                   [0.64, 0.73, 0.81, 0.81, 0.83, 0.85, 0.82, 0.82, 0.86]),
            "B2": ([0.24, 0.37, 0.42, 0.50, 0.52, 0.56, 0.63, 0.54, 0.61],
                   [0.21, 0.34, 0.38, 0.45, 0.47, 0.50, 0.57, 0.50, 0.56]),
            "B3": ([0.21, 0.33, 0.39, 0.46, 0.47, 0.49, 0.50, 0.52, 0.59],
                   [0.18, 0.30, 0.36, 0.43, 0.44, 0.46, 0.47, 0.48, 0.55]),
            "B4": ([0.17, 0.28, 0.31, 0.36, 0.36, 0.38, 0.41, 0.42, 0.47],
                   [0.15, 0.25, 0.28, 0.32, 0.31, 0.34, 0.37, 0.39, 0.44]),
            "B5": ([0.19, 0.30, 0.35, 0.41, 0.41, 0.43, 0.45, 0.43, 0.49],
                   [0.16, 0.27, 0.31, 0.37, 0.37, 0.39, 0.40, 0.39, 0.45]),
        },
        ("Precision", "SNV"): {
            "A1": ([0.01, 0.08, 0.25, 0.35, 0.38, 0.39, 0.53, 0.87, 0.92],
                   [0.01, 0.08, 0.24, 0.35, 0.37, 0.38, 0.52, 0.86, 0.91]),
            "A2": ([0.01, 0.49, 0.93, 0.95, 0.95, 0.95, 0.95, 0.95, 0.95],
                   [0.01, 0.45, 0.92, 0.95, 0.95, 0.95, 0.95, 0.95, 0.95]),
            "A3": ([0.01, 0.53, 0.94, 0.94, 0.88, 0.68, 0.51, 0.69, 0.72],
                   [0.01, 0.37, 0.93, 0.95, 0.89, 0.75, 0.54, 0.69, 0.72]),
            "A4": ([0.01, 0.62, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99],
                   [0.01, 0.58, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99]),
            "A5": ([0.01, 0.50, 0.94, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99],
                   [0.01, 0.48, 0.93, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99]),
        },
        ("Precision", "Indel"): {
            "A1": ([0.08, 0.25, 0.42, 0.50, 0.55, 0.56, 0.60, 0.80, 0.86],
                   [0.08, 0.25, 0.41, 0.49, 0.54, 0.55, 0.59, 0.79, 0.85]),
            "A2": ([0.11, 0.22, 0.73, 0.74, 0.71, 0.70, 0.68, 0.82, 0.85],
                   [0.11, 0.21, 0.71, 0.72, 0.70, 0.69, 0.67, 0.81, 0.84]),
            "A3": ([0.04, 0.06, 0.87, 0.78, 0.71, 0.69, 0.68, 0.78, 0.75],
                   [0.04, 0.06, 0.86, 0.77, 0.70, 0.68, 0.67, 0.77, 0.74]),
            "A4": ([0.03, 0.28, 0.49, 0.64, 0.77, 0.80, 0.85, 0.91, 0.91],
                   [0.03, 0.27, 0.48, 0.63, 0.76, 0.79, 0.84, 0.90, 0.90]),
            "A5": ([np.nan, np.nan, np.nan, np.nan, 0.02, 0.02, 0.05, 0.58, 0.68],
                   [np.nan, np.nan, np.nan, np.nan, 0.01, 0.02, 0.04, 0.56, 0.65]),
        },
        ("Precision", "SV"): {
            "B1": ([0.35, 0.56, 0.66, 0.69, 0.65, 0.64, 0.62, 0.67, 0.75],
                   [0.33, 0.53, 0.64, 0.66, 0.62, 0.61, 0.59, 0.64, 0.72]),
            "B2": ([0.06, 0.30, 0.64, 0.70, 0.68, 0.67, 0.73, 0.78, 0.84],
                   [0.04, 0.26, 0.61, 0.67, 0.66, 0.64, 0.70, 0.75, 0.81]),
            "B3": ([0.18, 0.57, 0.67, 0.73, 0.71, 0.72, 0.75, 0.78, 0.83],
                   [0.15, 0.54, 0.64, 0.70, 0.68, 0.69, 0.72, 0.75, 0.80]),
            "B4": ([0.37, 0.72, 0.80, 0.79, 0.80, 0.78, 0.80, 0.86, 0.89],
                   [0.34, 0.69, 0.78, 0.77, 0.77, 0.75, 0.77, 0.83, 0.86]),
            "B5": ([0.20, 0.62, 0.72, 0.77, 0.75, 0.74, 0.76, 0.81, 0.85],
                   [0.17, 0.59, 0.69, 0.74, 0.72, 0.71, 0.73, 0.78, 0.82]),
        },
    }

    # Panel B: MEI grouped bars -> (ref1, ref2) for [module P, module X]
    b_data = {
        "Recall": {
            "类别 I": [(0.64, 0.58), (0.40, 0.34)],
            "类别 II": [(0.56, 0.56), (0.31, 0.30)],
            "类别 III": [(0.34, 0.29), (0.13, 0.09)],
        },
        "Precision": {
            "类别 I": [(0.45, 0.45), (0.85, 0.86)],
            "类别 II": [(0.64, 0.59), (0.91, 0.89)],
            "类别 III": [(0.70, 0.73), (0.89, 0.89)],
        },
    }

    # Panel C: Mappability performance
    c_data = {
        ("Recall", "SNV"): {
            "A1": ([0.86, 0.76, 0.76, 0.67, 0.54, 0.06],
                   [0.86, 0.76, 0.76, 0.68, 0.36, 0.03]),
            "A2": ([0.65, 0.58, 0.56, 0.46, 0.26, 0.04],
                   [0.65, 0.58, 0.56, 0.46, 0.14, 0.02]),
            "A3": ([0.70, 0.60, 0.57, 0.47, 0.22, 0.04],
                   [0.69, 0.60, 0.57, 0.47, 0.11, 0.02]),
            "A4": ([0.44, 0.32, 0.30, 0.24, 0.09, 0.02],
                   [0.44, 0.32, 0.30, 0.24, 0.05, 0.01]),
            "A5": ([0.34, 0.24, 0.23, 0.17, 0.05, 0.02],
                   [0.26, 0.19, 0.17, 0.13, 0.03, 0.01]),
        },
        ("Recall", "Indel"): {
            "A1": ([0.43, 0.22, 0.19, 0.24, 0.28, 0.08],
                   [0.43, 0.22, 0.19, 0.24, 0.17, 0.03]),
            "A2": ([0.37, 0.17, 0.15, 0.20, 0.14, 0.04],
                   [0.37, 0.17, 0.15, 0.20, 0.08, 0.02]),
            "A3": ([0.39, 0.21, 0.18, 0.21, 0.15, 0.04],
                   [0.39, 0.21, 0.18, 0.21, 0.09, 0.02]),
            "A4": ([0.21, 0.08, 0.07, 0.09, 0.04, 0.01],
                   [0.21, 0.08, 0.07, 0.09, 0.02, 0.01]),
            "A5": ([0.42, 0.24, 0.20, 0.21, 0.12, 0.03],
                   [0.42, 0.24, 0.20, 0.21, 0.07, 0.02]),
        },
        ("Recall", "SV"): {
            "B1": ([0.53, 0.34, 0.26, 0.25, 0.25, 0.11],
                   [0.52, 0.32, 0.25, 0.23, 0.22, 0.08]),
            "B2": ([0.42, 0.23, 0.18, 0.16, 0.14, 0.06],
                   [0.39, 0.21, 0.16, 0.14, 0.12, 0.05]),
            "B3": ([0.38, 0.21, 0.16, 0.14, 0.12, 0.06],
                   [0.35, 0.19, 0.14, 0.12, 0.10, 0.05]),
            "B4": ([0.30, 0.16, 0.13, 0.12, 0.10, 0.05],
                   [0.27, 0.14, 0.11, 0.10, 0.08, 0.04]),
            "B5": ([0.33, 0.18, 0.14, 0.13, 0.11, 0.05],
                   [0.30, 0.16, 0.12, 0.11, 0.09, 0.04]),
        },
        ("Precision", "SNV"): {
            "A1": ([0.14, 0.10, 0.09, 0.08, 0.08, 0.04],
                   [0.14, 0.10, 0.09, 0.08, 0.08, 0.04]),
            "A2": ([0.87, 0.77, 0.69, 0.49, 0.54, 0.21],
                   [0.87, 0.77, 0.69, 0.52, 0.54, 0.21]),
            "A3": ([0.56, 0.46, 0.44, 0.36, 0.55, 0.21],
                   [0.56, 0.46, 0.49, 0.46, 0.55, 0.21]),
            "A4": ([0.93, 0.90, 0.89, 0.86, 0.89, 0.47],
                   [0.93, 0.90, 0.89, 0.87, 0.89, 0.47]),
            "A5": ([0.95, 0.93, 0.92, 0.89, 0.91, 0.43],
                   [0.95, 0.93, 0.92, 0.91, 0.91, 0.43]),
        },
        ("Precision", "Indel"): {
            "A1": ([0.45, 0.32, 0.25, 0.17, 0.26, 0.12],
                   [0.45, 0.32, 0.25, 0.17, 0.26, 0.12]),
            "A2": ([0.73, 0.51, 0.38, 0.25, 0.45, 0.18],
                   [0.73, 0.51, 0.38, 0.30, 0.34, 0.18]),
            "A3": ([0.58, 0.44, 0.36, 0.31, 0.62, 0.29],
                   [0.58, 0.44, 0.36, 0.44, 0.59, 0.29]),
            "A4": ([0.81, 0.69, 0.64, 0.64, 0.77, 0.53],
                   [0.81, 0.69, 0.64, 0.64, 0.72, 0.53]),
            "A5": ([0.52, 0.38, 0.28, 0.15, 0.24, 0.14],
                   [0.52, 0.38, 0.28, 0.15, 0.22, 0.14]),
        },
        ("Precision", "SV"): {
            "B1": ([0.49, 0.20, 0.14, 0.13, 0.23, 0.11],
                   [0.46, 0.18, 0.13, 0.12, 0.20, 0.09]),
            "B2": ([0.57, 0.31, 0.24, 0.21, 0.31, 0.08],
                   [0.54, 0.29, 0.22, 0.19, 0.28, 0.07]),
            "B3": ([0.69, 0.33, 0.27, 0.25, 0.43, 0.22],
                   [0.66, 0.31, 0.25, 0.23, 0.40, 0.20]),
            "B4": ([0.62, 0.31, 0.29, 0.31, 0.40, 0.21],
                   [0.59, 0.29, 0.27, 0.29, 0.37, 0.19]),
            "B5": ([0.40, 0.16, 0.11, 0.11, 0.21, 0.11],
                   [0.37, 0.14, 0.10, 0.10, 0.18, 0.09]),
        },
    }

    # Panel D: Stacked percentages (bottom to top: k24, k50, k36, k100, Remaining)
    d_categories = ["全量域\n(n=3.1G)", "核心子集\n(n=4,978)", "基准样本\n(n=5.6M)"]
    d_stack_names = ["k24", "k50", "k36", "k100", "其余"]
    d_values = np.array([
        [81.0, 90.0, 85.0],  # k24
        [5.6,  5.8,  7.6],   # k50
        [2.6,  2.4,  3.4],   # k36
        [1.6,  0.8,  1.6],   # k100
        [9.2,  1.0,  2.4],   # 其余
    ])
    return vaf_labels, map_labels, a_data, b_data, c_data, d_categories, d_stack_names, d_values


def _style_boxed_ax(ax, show_yticks=True):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#1A1A1A")
        sp.set_linewidth(1.0)
    ax.grid(True, color="#E6E6E6", linewidth=0.75, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", which="major", labelsize=8.6, length=0, pad=3.5, colors="#222222")
    if not show_yticks:
        ax.tick_params(axis="y", labelleft=False)


def _plot_line_panel(fig, rect_grid, data, x_labels, caller_colors, x_title, panel_title, panel_letter,
                     row_gap=0.072, xtick_rot=40, xtick_fs=8.0, x_title_offset=0.068):
    left, bottom, width, height = rect_grid
    col_keys = ["SNV", "Indel", "SV"]
    col_titles = ["单点信号", "局域偏移", "结构事件"]
    col_tags = ["500× 短程", "500× 短程", "320× 长程"]
    row_keys = ["Recall", "Precision"]
    row_labels = ["召回率", "精确率"]

    col_gap = 0.008
    ax_w = (width - 2 * col_gap) / 3.0
    ax_h = (height - row_gap) / 2.0
    x = np.arange(len(x_labels))

    fig.text(left - 0.044, bottom + height + 0.025, panel_letter,
             fontsize=15.5, fontweight="bold", ha="left", va="bottom", color="#111111")
    fig.text(left + width / 2.0, bottom + height + 0.026, panel_title,
             fontsize=13.5, ha="center", va="bottom", color="#111111")

    for r, (rkey, rlbl) in enumerate(zip(row_keys, row_labels)):
        ay = bottom + (1 - r) * (ax_h + row_gap)
        for c, (ckey, ctitle, ctag) in enumerate(zip(col_keys, col_titles, col_tags)):
            ax_x = left + c * (ax_w + col_gap)
            ax = fig.add_axes([ax_x, ay, ax_w, ax_h])
            _style_boxed_ax(ax, show_yticks=(c == 0))

            series_dict = data[(rkey, ckey)]
            for alg, (y1, y2) in series_dict.items():
                col = caller_colors[alg]
                # Reference 1: solid + circle
                ax.plot(x, y1, color=col, linewidth=2.3, linestyle="-",
                        marker="o", markersize=4.2, markeredgewidth=0.0, zorder=3)
                # Reference 2: dashed + triangle
                ax.plot(x, y2, color=col, linewidth=1.9, linestyle=(0, (3.2, 2.0)),
                        marker="^", markersize=4.5, markeredgewidth=0.0, zorder=2.8)

            ax.set_ylim(-0.04, 1.04)
            ax.set_xlim(-0.45, len(x_labels) - 0.55)
            ax.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
            if c == 0:
                ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"])
                ax.set_ylabel(rlbl, fontsize=10.5, labelpad=5, color="#1A1A1A")

            ax.set_xticks(x)
            if xtick_rot == 90:
                ax.set_xticklabels(x_labels, rotation=90, ha="center", va="top", fontsize=xtick_fs)
                ax.tick_params(axis="x", pad=2.5)
            else:
                ax.set_xticklabels(x_labels, rotation=xtick_rot, ha="right",
                                   rotation_mode="anchor", fontsize=xtick_fs)

            ax.set_title(ctitle, fontsize=9.8, pad=4.0, color="#1A1A1A")
            ax.text(1.0, 1.022, ctag, transform=ax.transAxes,
                    ha="right", va="bottom", fontsize=7.9, color="#8D8D8D")

    fig.text(left + width / 2.0, bottom - x_title_offset, x_title,
             fontsize=10.5, ha="center", va="top", color="#1A1A1A")


def _draw_panel_a_legends(fig, caller_colors):
    # Centered under Panel A, above Panel C
    y_top = 0.515
    fig.text(0.056, y_top, "检测算法", fontsize=9.2, color="#1A1A1A", ha="left", va="center")
    fig.text(0.555, y_top, "基准配置", fontsize=9.2, color="#1A1A1A", ha="left", va="center")

    cols = [
        (0.056, [("A1", "算法 A1"), ("A2", "算法 A2"), ("A3", "算法 A3")]),
        (0.168, [("A4", "算法 A4"), ("A5", "算法 A5")]),
        (0.295, [("B1", "算法 B1"), ("B2", "算法 B2"), ("B3", "算法 B3")]),
        (0.405, [("B4", "算法 B4"), ("B5", "算法 B5")]),
    ]
    row_ys = [0.493, 0.471, 0.449]
    for cx, items in cols:
        for idx, (code, label) in enumerate(items):
            ry = row_ys[idx]
            fig.add_artist(Line2D([cx, cx + 0.025], [ry, ry],
                                  color=caller_colors[code], linewidth=3.0, transform=fig.transFigure))
            fig.text(cx + 0.032, ry, label, fontsize=8.8, color="#222222", ha="left", va="center")

    # References legend
    ref_items = [
        ("-", "o", "基准一"),
        ((0, (3.2, 2.0)), "^", "基准二"),
    ]
    for idx, (ls, mk, lbl) in enumerate(ref_items):
        ry = row_ys[idx]
        fig.add_artist(Line2D([0.555, 0.592], [ry, ry], color="#111111", linewidth=2.2,
                              linestyle=ls, marker=mk, markersize=5.2, transform=fig.transFigure))
        fig.text(0.600, ry, lbl, fontsize=8.8, color="#222222", ha="left", va="center")


def _plot_panel_b(fig, rect_grid, b_data, ref_bar_colors):
    left, bottom, width, height = rect_grid
    row_keys = ["Recall", "Precision"]
    row_labels = ["召回率", "精确率"]
    cat_keys = ["类别 I", "类别 II", "类别 III"]

    col_gap = 0.004
    row_gap = 0.086
    ax_w = (width - 2 * col_gap) / 3.0
    ax_h = (height - row_gap) / 2.0

    fig.text(left - 0.038, bottom + height + 0.025, "B",
             fontsize=15.5, fontweight="bold", ha="left", va="bottom", color="#111111")
    fig.text(left + width / 2.0, bottom + height + 0.026, "突发事件检测器性能",
             fontsize=13.5, ha="center", va="bottom", color="#111111")
    fig.text(left + width, bottom + height + 0.023, "100× 长程",
             fontsize=8.2, ha="right", va="bottom", color="#8D8D8D")

    x = np.array([0, 1])
    bw = 0.37

    for r, (rkey, rlbl) in enumerate(zip(row_keys, row_labels)):
        ay = bottom + (1 - r) * (ax_h + row_gap)
        for c, ckey in enumerate(cat_keys):
            ax_x = left + c * (ax_w + col_gap)
            ax = fig.add_axes([ax_x, ay, ax_w, ax_h])
            _style_boxed_ax(ax, show_yticks=(c == 0))

            pairs = b_data[rkey][ckey]
            y1 = [p[0] for p in pairs]
            y2 = [p[1] for p in pairs]
            ax.bar(x - bw / 2, y1, width=bw, color=ref_bar_colors[0], edgecolor="none", zorder=3)
            ax.bar(x + bw / 2, y2, width=bw, color=ref_bar_colors[1], edgecolor="none", zorder=3)

            if rkey == "Recall":
                ax.set_ylim(0, 0.70)
                ax.set_yticks([0.0, 0.2, 0.4, 0.6])
                if c == 0:
                    ax.set_yticklabels(["0.0", "0.2", "0.4", "0.6"])
            else:
                ax.set_ylim(0, 1.00)
                ax.set_yticks([0.00, 0.25, 0.50, 0.75])
                if c == 0:
                    ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75"])

            if c == 0:
                ax.set_ylabel(rlbl, fontsize=10.5, labelpad=5, color="#1A1A1A")

            ax.set_xlim(-0.56, 1.56)
            ax.set_xticks(x)
            ax.set_xticklabels(["模块 P", "模块 X"], rotation=35, ha="right",
                               rotation_mode="anchor", fontsize=8.8)
            ax.set_title(ckey, fontsize=9.8, pad=4.0, color="#1A1A1A")

    # Legend below Panel B
    leg_y = 0.492
    leg_x = left + width / 2.0
    fig.text(leg_x - 0.095, leg_y, "基准配置", fontsize=9.0, ha="right", va="center", color="#1A1A1A")
    handles = [
        Patch(facecolor=ref_bar_colors[0], edgecolor="none", label="基准一"),
        Patch(facecolor=ref_bar_colors[1], edgecolor="none", label="基准二"),
    ]
    fig.legend(handles=handles, loc="center left", bbox_to_anchor=(leg_x - 0.085, leg_y),
               ncol=2, frameon=False, fontsize=8.8, handlelength=1.1, handleheight=1.0,
               columnspacing=1.2, handletextpad=0.5)


def _plot_panel_d(fig, rect, categories, stack_names, values, stack_colors):
    left, bottom, width, height = rect
    ax = fig.add_axes([left, bottom, width, height])

    fig.text(left - 0.044, bottom + height + 0.025, "D",
             fontsize=15.5, fontweight="bold", ha="left", va="bottom", color="#111111")
    fig.text(left + width / 2.0 + 0.015, bottom + height + 0.026, "不同可辨识度等级分布",
             fontsize=13.5, ha="center", va="bottom", color="#111111")

    x = np.arange(len(categories))
    cum = np.zeros(len(categories))
    bar_w = 0.89
    for idx in range(values.shape[0]):
        ax.bar(x, values[idx], bottom=cum, width=bar_w, color=stack_colors[idx],
               edgecolor="none", zorder=3, label=stack_names[idx])
        cum += values[idx]

    ax.set_ylim(0, 102)
    ax.set_xlim(-0.55, len(categories) - 0.45)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("占比 (%)", fontsize=10.5, labelpad=6, color="#1A1A1A")
    ax.set_xticks(x)
    ax.set_xticklabels(categories, rotation=38, ha="right", rotation_mode="anchor", fontsize=8.9)

    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.grid(True, axis="y", color="#EBEBEB", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", which="major", length=0, pad=4, labelsize=8.8, colors="#222222")

    # Legend in reverse order so top item matches top stacked segment ("其余")
    handles = [
        Patch(facecolor=stack_colors[i], edgecolor="none", label=stack_names[i])
        for i in range(len(stack_names) - 1, -1, -1)
    ]
    leg = ax.legend(handles=handles, title="最小唯一\n窗口长度",
                    loc="center left", bbox_to_anchor=(1.01, 0.56),
                    frameon=False, fontsize=8.8, title_fontsize=9.2,
                    handlelength=0.95, handleheight=0.95, labelspacing=0.52)
    leg._legend_box.align = "left"


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    caller_colors, ref_bar_colors, stack_colors = _resolve_colors()
    vaf_labels, map_labels, a_data, b_data, c_data, d_cats, d_names, d_vals = _build_data()

    fig = plt.figure(figsize=(13.2, 12.0), facecolor="#FFFFFF")

    # Panel A (top-left)
    _plot_line_panel(
        fig,
        rect_grid=(0.056, 0.620, 0.625, 0.312),
        data=a_data,
        x_labels=vaf_labels,
        caller_colors=caller_colors,
        x_title="信号幅值分数",
        panel_title="不同信号幅值下的检测器性能",
        panel_letter="A",
        row_gap=0.086,
        xtick_rot=90,
        xtick_fs=6.9,
        x_title_offset=0.062,
    )
    _draw_panel_a_legends(fig, caller_colors)

    # Panel B (top-right)
    _plot_panel_b(
        fig,
        rect_grid=(0.745, 0.620, 0.235, 0.312),
        b_data=b_data,
        ref_bar_colors=ref_bar_colors,
    )

    # Panel C (bottom-left)
    _plot_line_panel(
        fig,
        rect_grid=(0.056, 0.088, 0.625, 0.305),
        data=c_data,
        x_labels=map_labels,
        caller_colors=caller_colors,
        x_title="最小唯一窗口长度",
        panel_title="不同可辨识度下的检测器性能",
        panel_letter="C",
        row_gap=0.072,
        xtick_rot=40,
        xtick_fs=8.2,
        x_title_offset=0.068,
    )

    # Panel D (bottom-right)
    _plot_panel_d(
        fig,
        rect=(0.748, 0.088, 0.178, 0.305),
        categories=d_cats,
        stack_names=d_names,
        values=d_vals,
        stack_colors=stack_colors,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
