# -*- coding: utf-8 -*-
"""d00552: 带数值双向检验矩阵热图 (1:1 中文脱敏复刻)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# 1. Data (desensitized domain terminology, exact numerical structure)
# ---------------------------------------------------------------------------
LABELS = [
    "顶层主体簇",
    "中层主体簇",
    "底层主体簇",
    "表层辅助簇",
    "深层辅助簇",
    "过渡状态簇",
    r"$\mathit{M}^+$ 基态",
    "稳态调节簇",
    "信号反馈簇",
    "稀疏监测簇",
]

COUNTS = np.array([88, 282, 1474, 62, 318, 956, 401, 25, 14, 6], dtype=float)

# (row, col) -> (matrix_value_for_color, display_text_or_None, marker)
# marker: "***", "**", "*", "#", or ""
CELL_SPECS = {
    # Row 0
    (0, 0): (4.8, "4.8", "***"),
    # Row 1
    (1, 0): (2.1, "2.1", "***"),
    (1, 1): (2.3, "2.3", "***"),
    # Row 2
    (2, 0): (-3.2, "-3.2", "***"),
    (2, 1): (0.4, "0.4", "***"),
    (2, 2): (0.7, "0.7", "***"),
    # Row 3
    (3, 0): (None, None, "#"),
    (3, 1): (None, None, "#"),
    (3, 2): (0.15, None, ""),
    (3, 3): (2.2, "2.2", "*"),
    # Row 4
    (4, 0): (None, None, "#"),
    (4, 1): (-2.2, "-2.2", "***"),
    (4, 2): (-1.1, "-1.1", "***"),
    (4, 3): (0.15, None, ""),
    (4, 4): (1.0, "1.0", "***"),
    # Row 5
    (5, 0): (-2.0, "-2.0", "***"),
    (5, 1): (-4.6, "-4.6", "***"),
    (5, 2): (-1.1, "-1.1", "***"),
    (5, 3): (-0.7, "-0.7", "*"),
    (5, 4): (0.7, "0.7", "***"),
    (5, 5): (0.8, "0.8", "***"),
    # Row 6
    (6, 0): (None, None, "#"),
    (6, 1): (-3.1, "-3.1", "***"),
    (6, 2): (-2.1, "-2.1", "***"),
    (6, 3): (-0.45, None, ""),
    (6, 4): (0.05, None, ""),
    (6, 5): (0.4, "0.4", "***"),
    (6, 6): (1.9, "1.9", "***"),
    # Row 7
    (7, 0): (None, None, "#"),
    (7, 1): (None, None, "#"),
    (7, 2): (-1.7, "-1.7", "**"),
    (7, 3): (None, None, "#"),
    (7, 4): (0.55, None, ""),
    (7, 5): (0.05, None, ""),
    (7, 6): (1.7, "1.7", "**"),
    (7, 7): (None, None, "#"),
    # Row 8
    (8, 0): (None, None, "#"),
    (8, 1): (None, None, "#"),
    (8, 2): (-2.5, "-2.5", "**"),
    (8, 3): (None, None, "#"),
    (8, 4): (None, None, "#"),
    (8, 5): (0.55, None, ""),
    (8, 6): (-0.20, None, ""),
    (8, 7): (None, None, "#"),
    (8, 8): (None, None, "#"),
    # Row 9
    **{(9, c): (None, None, "#") for c in range(10)},
}

# Highlight boxes: (col_start, row_start, width, height) in data coords
HIGHLIGHT_BOXES = [
    (-0.5, -0.5, 3.0, 3.0),  # top-left 3x3 cluster block
    (3.5, 4.5, 1.0, 1.0),    # cell (5, 4): 0.7***
    (5.5, 6.5, 1.0, 1.0),    # cell (7, 6): 1.7**
]


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(env_pal or env_custom or env_cmap)

    if env_pal or env_custom:
        pal = get_palette("auto")
        box_color = pal[0]
        bar_edge = pal[1] if len(pal) > 1 else "#F5B95A"
    else:
        box_color = "#C30D23"
        bar_edge = "#F5B95A"

    if env_cmap:
        cmap = plt.get_cmap(env_cmap).copy()
    else:
        # Exact reference diverging olive-white-amber colormap (-5 to +5)
        stops = [
            (0.00, "#B3BA90"),
            (0.10, "#BAC09A"),
            (0.25, "#DBDECB"),
            (0.40, "#F2F3ED"),
            (0.50, "#FFFFFF"),
            (0.60, "#FEF0D3"),
            (0.75, "#FBDD95"),
            (0.90, "#FCC858"),
            (1.00, "#F9BF3B"),
        ]
        cmap = LinearSegmentedColormap.from_list("ref_olive_amber", stops, N=512)

    cmap.set_bad(color="#FFFFFF", alpha=0.0)
    return cmap, box_color, bar_edge, is_recolor


def build_figure():
    n = len(LABELS)
    cmap, box_color, bar_edge, is_recolor = _resolve_theme()

    mat = np.full((n, n), np.nan, dtype=float)
    for (r, c), (val, _txt, _mk) in CELL_SPECS.items():
        if val is not None:
            mat[r, c] = val

    norm = TwoSlopeNorm(vmin=-5.0, vcenter=0.0, vmax=5.0)

    # Match reference aspect ratio 841 x 772 (AR = 1.0894)
    fig = plt.figure(figsize=(8.41, 7.72), facecolor="#FFFFFF")

    # Precise panel geometry matching reference proportions (841 x 772, AR=1.0894)
    hm_left = 0.365
    hm_width = 0.490
    hm_height = hm_width * (841.0 / 772.0)  # square cells in pixel space (~0.534)
    hm_bottom = 0.275

    bar_bottom = hm_bottom + hm_height + 0.016
    bar_height = 0.088

    cb_left = hm_left + hm_width + 0.030
    cb_width = 0.025
    cb_bottom = hm_bottom + 0.008
    cb_height = hm_height + 0.012

    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])
    ax_bar = fig.add_axes([hm_left, bar_bottom, hm_width, bar_height])
    ax_cb = fig.add_axes([cb_left, cb_bottom, cb_width, cb_height])

    # -----------------------------------------------------------------------
    # 2. Top bar chart (sample counts)
    # -----------------------------------------------------------------------
    xs = np.arange(n)
    bar_width = 0.96
    ax_bar.bar(
        xs,
        COUNTS,
        width=bar_width,
        color="#FFFFFF",
        edgecolor=bar_edge,
        linewidth=1.15,
        zorder=2,
    )
    ax_bar.set_xlim(-0.5, n - 0.5)
    ax_bar.set_ylim(0, 1600)
    ax_bar.set_xticks([])
    ax_bar.set_yticks([0, 1000])
    ax_bar.set_yticklabels(["0", "1,000"], fontsize=12.5, color="#111111")
    ax_bar.tick_params(axis="y", length=3.8, width=1.0, pad=5, color="#222222")

    for spine in ("top", "right"):
        ax_bar.spines[spine].set_visible(False)
    ax_bar.spines["left"].set_linewidth(1.0)
    ax_bar.spines["left"].set_color("#222222")
    ax_bar.spines["bottom"].set_linewidth(1.0)
    ax_bar.spines["bottom"].set_color("#222222")
    ax_bar.patch.set_alpha(0.0)

    for i, cnt in enumerate(COUNTS):
        label_str = f"{int(cnt):,}"
        if cnt > 1200:
            # Place tall bar label just inside the top of its bar to match ref
            ax_bar.text(
                i,
                cnt - 120,
                label_str,
                ha="center",
                va="top",
                fontsize=9.0,
                fontweight="bold",
                color="#111111",
                zorder=4,
            )
        else:
            ax_bar.text(
                i,
                cnt + 55,
                label_str,
                ha="center",
                va="bottom",
                fontsize=9.0,
                fontweight="bold",
                color="#111111",
                zorder=4,
            )

    # Bar axis descriptor ("样本\n数量") positioned left of the 1,000 tick label
    ax_bar.text(
        -2.05,
        760,
        "样本\n数量",
        ha="right",
        va="center",
        fontsize=13.0,
        color="#111111",
        linespacing=1.18,
    )

    # -----------------------------------------------------------------------
    # 3. Lower-triangular permutation test heatmap
    # -----------------------------------------------------------------------
    im = ax_hm.imshow(
        mat,
        cmap=cmap,
        norm=norm,
        origin="upper",
        aspect="equal",
        interpolation="nearest",
        zorder=1,
    )

    ax_hm.set_xlim(-0.5, n - 0.5)
    ax_hm.set_ylim(n - 0.5, -0.5)
    ax_hm.set_xticks(xs)
    ax_hm.set_yticks(xs)
    ax_hm.set_xticklabels(
        LABELS,
        rotation=72,
        ha="right",
        va="center",
        rotation_mode="anchor",
        fontsize=10.0,
        color="#111111",
    )
    ax_hm.set_yticklabels(LABELS, fontsize=12.5, color="#111111")
    ax_hm.tick_params(axis="both", length=0, pad=7)

    for spine in ax_hm.spines.values():
        spine.set_visible(False)

    # Cell annotations
    for (r, c), (val, txt, mk) in CELL_SPECS.items():
        if mk == "#":
            ax_hm.text(
                c,
                r + 0.03,
                "#",
                ha="center",
                va="center",
                fontsize=10.5,
                color="#111111",
                zorder=3,
            )
            continue

        if txt is not None:
            if is_recolor:
                rgba = cmap(norm(val))
                lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
                tcolor = "#FFFFFF" if lum < 0.52 else "#111111"
            else:
                tcolor = "#FFFFFF" if val >= 4.0 else "#111111"

            ax_hm.text(
                c,
                r - 0.13,
                txt,
                ha="center",
                va="center",
                fontsize=8.3,
                color=tcolor,
                zorder=3,
            )
            if mk:
                ax_hm.text(
                    c,
                    r + 0.26,
                    mk,
                    ha="center",
                    va="center",
                    fontsize=8.5,
                    color=tcolor,
                    zorder=3,
                )

    # Highlight rectangles
    for (bx, by, bw, bh) in HIGHLIGHT_BOXES:
        rect = Rectangle(
            (bx, by),
            bw,
            bh,
            facecolor="none",
            edgecolor=box_color,
            linewidth=1.9,
            joinstyle="miter",
            zorder=5,
        )
        ax_hm.add_patch(rect)

    # -----------------------------------------------------------------------
    # 4. Colorbar (borderless vertical strip with right ticks)
    # -----------------------------------------------------------------------
    cb = fig.colorbar(im, cax=ax_cb, orientation="vertical")
    cb.set_ticks([-4, -2, 0, 2, 4])
    cb.set_ticklabels(["-4", "-2", "0", "2", "4"])
    cb.outline.set_visible(False)
    cb.ax.tick_params(
        axis="y",
        which="both",
        length=4.0,
        width=0.95,
        direction="in",
        pad=6,
        labelsize=12.5,
        colors="#111111",
    )

    # -----------------------------------------------------------------------
    # 5. Panel label & title
    # -----------------------------------------------------------------------
    fig.text(
        0.105,
        0.968,
        "e",
        fontsize=19.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )
    fig.text(
        hm_left + hm_width * 0.5,
        0.968,
        "置换检验",
        fontsize=16.0,
        color="#111111",
        ha="center",
        va="top",
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
