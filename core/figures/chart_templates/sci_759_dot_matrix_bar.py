# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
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
    """Return default exact reference colors, or palette overrides when recolor env is set."""
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    if not recolor_on:
        return ["#941E1C", "#D16020", "#1E78A1"], "#000000", "#F3F3F3", False

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c_bars = pal[:3]
    else:
        cmap = plt.get_cmap(cmap_name)
        c_bars = [cmap(0.18), cmap(0.55), cmap(0.85)]

    return c_bars, c_bars[0], "#EEF1F4", True


def build_figure():
    bar_colors, dot_active_color, band_color, is_recolor = _resolve_colors()

    # 28 desensitized system-metric identifiers (matching original column order & count)
    labels = [
        "M01", "D01", "D02", "M02", "S01", "D03", "M03",
        "E01", "M04", "E02", "S02", "D04", "D05", "ML1",
        "M05", "S03", "D06", "D07", "L01", "L02", "D08",
        "L03", "D09", "D10", "S04", "D11", "L04", "S05",
    ]

    # Log2 relative response change [Condition ΔA, Condition ΔB, Condition ΔC]
    vals = np.array([
        [ 1.74,  1.94,  0.11],  # M01
        [ 2.04,  1.88,  0.46],  # D01
        [ 1.79,  1.77, -0.09],  # D02
        [ 1.64,  1.38,  0.25],  # M02
        [ 1.17,  0.87,  0.12],  # S01
        [ 0.78,  0.82, -0.14],  # D03
        [ 0.61,  0.80,  0.06],  # M03
        [ 0.71,  0.74,  0.45],  # E01
        [ 0.50,  0.40, -0.13],  # M04
        [ 0.90,  0.40,  0.13],  # E02
        [ 1.04,  0.47,  0.16],  # S02
        [ 0.11,  0.06, -0.13],  # D04
        [ 0.19, -0.02, -0.04],  # D05
        [-0.31, -0.23,  0.18],  # ML1
        [-0.53, -0.28,  0.06],  # M05
        [-0.37, -0.35,  0.11],  # S03
        [-0.63, -0.64,  0.62],  # D06
        [-0.75, -0.69,  0.22],  # D07
        [-1.00, -1.16,  0.13],  # L01
        [-1.36, -1.21,  0.01],  # L02
        [-1.08, -1.25,  0.56],  # D08
        [-1.18, -1.43, -0.14],  # L03
        [-1.56, -1.59, -0.14],  # D09
        [-1.88, -1.70, -0.99],  # D10
        [-1.58, -1.71, -0.19],  # S04
        [-2.14, -2.18,  0.05],  # D11
        [-2.27, -2.29,  0.12],  # L04
        [-2.83, -2.85, -0.57],  # S05
    ], dtype=float)

    # Symmetric error-bar half-widths
    errs = np.array([
        [0.24, 0.23, 0.22],  # M01
        [0.21, 0.21, 0.26],  # D01
        [0.30, 0.30, 0.35],  # D02
        [0.24, 0.23, 0.24],  # M02
        [0.28, 0.28, 0.26],  # S01
        [0.16, 0.16, 0.17],  # D03
        [0.18, 0.19, 0.21],  # M03
        [0.28, 0.29, 0.29],  # E01
        [0.23, 0.25, 0.25],  # M04
        [0.22, 0.27, 0.22],  # E02
        [0.19, 0.24, 0.20],  # S02
        [0.19, 0.18, 0.21],  # D04
        [0.20, 0.20, 0.21],  # D05
        [0.22, 0.21, 0.21],  # ML1
        [0.16, 0.15, 0.15],  # M05
        [0.26, 0.26, 0.25],  # S03
        [0.32, 0.34, 0.31],  # D06
        [0.27, 0.27, 0.26],  # D07
        [0.19, 0.18, 0.18],  # L01
        [0.29, 0.29, 0.29],  # L02
        [0.27, 0.27, 0.26],  # D08
        [0.20, 0.20, 0.20],  # L03
        [0.18, 0.19, 0.19],  # D09
        [0.32, 0.32, 0.32],  # D10
        [0.24, 0.23, 0.24],  # S04
        [0.28, 0.28, 0.29],  # D11
        [0.34, 0.35, 0.35],  # L04
        [0.50, 0.52, 0.49],  # S05
    ], dtype=float)

    # 5-row functional category dot matrix (top to bottom)
    cat_names = [
        "级联调控单元",
        "界面感知单元",
        "光敏响应通道",
        "状态记忆机制",
        "核心决策因子",
    ]
    n_items = len(labels)
    n_cats = len(cat_names)
    dot_mat = np.zeros((n_cats, n_items), dtype=int)
    # Row 0: 级联调控单元 (cols 0,3,6,8,13,14)
    for idx in (0, 3, 6, 8, 13, 14):
        dot_mat[0, idx] = 1
    # Row 1: 界面感知单元 (cols 4,10,15,24,27)
    for idx in (4, 10, 15, 24, 27):
        dot_mat[1, idx] = 1
    # Row 2: 光敏响应通道 (cols 13,18,19,21,26)
    for idx in (13, 18, 19, 21, 26):
        dot_mat[2, idx] = 1
    # Row 3: 状态记忆机制 (cols 7,9)
    for idx in (7, 9):
        dot_mat[3, idx] = 1
    # Row 4: 核心决策因子 (cols 1,2,5,11,12,16,17,20,22,23,25)
    for idx in (1, 2, 5, 11, 12, 16, 17, 20, 22, 23, 25):
        dot_mat[4, idx] = 1

    # Reference aspect ratio: 3437 / 1844 = 1.8639
    fig = plt.figure(figsize=(11.184, 6.0), facecolor="#FFFFFF")

    # Bar chart axes & aligned dot-matrix axes
    left, right = 0.188, 0.978
    ax_bar = fig.add_axes([left, 0.365, right - left, 0.590])
    ax_dot = fig.add_axes([left, 0.042, right - left, 0.175], sharex=ax_bar)

    x = np.arange(n_items, dtype=float)
    bar_w = 0.245
    offsets = [-bar_w, 0.0, bar_w]

    # Gridlines behind bars (horizontal at integer ticks -3..2, vertical at group centers)
    ax_bar.set_facecolor("#FFFFFF")
    grid_color = "#DCDCDC"
    if is_recolor:
        ax_bar.set_facecolor("#FAFBFD")
    for gy in (-3, -2, -1, 1, 2):
        ax_bar.axhline(gy, color=grid_color, linewidth=0.85, zorder=0)
    for gx in x:
        ax_bar.axvline(gx, color="#E4E4E4", linewidth=0.8, zorder=0)

    # Zero baseline drawn slightly behind or over bar roots
    ax_bar.axhline(0.0, color="#000000", linewidth=2.2, zorder=2.5)

    # Grouped bars + capless black error bars
    series_labels = [r"工况 $A\Delta$", r"工况 $B\Delta$", r"工况 $C\Delta$"]
    for s_idx in range(3):
        xpos = x + offsets[s_idx]
        ax_bar.bar(
            xpos,
            vals[:, s_idx],
            width=bar_w * 0.96,
            color=bar_colors[s_idx],
            edgecolor="none",
            zorder=2,
        )
        ax_bar.errorbar(
            xpos,
            vals[:, s_idx],
            yerr=errs[:, s_idx],
            fmt="none",
            ecolor="#111111",
            elinewidth=1.05,
            capsize=0,
            zorder=3,
        )

    ax_bar.set_xlim(-0.62, n_items - 0.38)
    ax_bar.set_ylim(-3.48, 2.48)
    ax_bar.set_yticks([-2, 0, 2])
    ax_bar.set_yticklabels(["-2", "0", "2"], fontsize=11.5, color="#111111")
    ax_bar.tick_params(axis="y", length=0, pad=7)
    ax_bar.set_ylabel(r"$\log_2$ 指标相对变化量", fontsize=12.0, color="#111111", labelpad=8)

    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels(
        labels,
        rotation=38,
        ha="right",
        va="top",
        fontsize=9.8,
        fontstyle="italic",
        color="#111111",
    )
    ax_bar.tick_params(axis="x", length=0, pad=5)

    for spine in ax_bar.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.35)

    # Inside lower-left white legend box with crisp square swatches
    handles = [
        Patch(facecolor=bar_colors[i], edgecolor="none", label=series_labels[i])
        for i in range(3)
    ]
    leg = ax_bar.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.042, 0.135),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#111111",
        framealpha=1.0,
        fancybox=False,
        borderpad=0.68,
        labelspacing=0.62,
        handlelength=1.25,
        handleheight=1.25,
        handletextpad=0.65,
        fontsize=10.5,
    )
    leg.get_frame().set_linewidth(1.35)
    leg.set_zorder(10)

    # Bottom dot-matrix category panel
    ax_dot.set_facecolor("#FFFFFF")
    for r in range(n_cats):
        y_pos = n_cats - 1 - r
        if r % 2 == 0:
            ax_dot.add_patch(
                Rectangle(
                    (-0.62, y_pos - 0.5),
                    n_items + 0.24,
                    1.0,
                    facecolor=band_color,
                    edgecolor="none",
                    zorder=0,
                )
            )
        inactive_x = x[dot_mat[r] == 0]
        active_x = x[dot_mat[r] == 1]
        if len(inactive_x) > 0:
            ax_dot.scatter(
                inactive_x,
                np.full_like(inactive_x, y_pos),
                s=54,
                c="#DFDFDF",
                edgecolors="none",
                zorder=2,
            )
        if len(active_x) > 0:
            ax_dot.scatter(
                active_x,
                np.full_like(active_x, y_pos),
                s=54,
                c=dot_active_color,
                edgecolors="none",
                zorder=3,
            )

    ax_dot.set_ylim(-0.52, n_cats - 0.48)
    ax_dot.set_yticks(np.arange(n_cats)[::-1])
    ax_dot.set_yticklabels(cat_names, fontsize=10.0, color="#111111")
    ax_dot.tick_params(axis="y", length=0, pad=10)
    ax_dot.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    for spine in ax_dot.spines.values():
        spine.set_visible(False)

    # Panel letter C
    fig.text(0.025, 0.946, "C", fontsize=15.0, fontweight="bold", color="#000000", ha="left", va="center")

    # Invisible corner anchors to preserve exact reference aspect ratio under bbox_inches="tight"
    fig.text(0.003, 0.003, ".", fontsize=1, color="#FEFEFE", ha="left", va="bottom")
    fig.text(0.997, 0.997, ".", fontsize=1, color="#FEFEFE", ha="right", va="top")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
