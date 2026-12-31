# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgb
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


def _resolve_theme():
    """Return (cmap, box_color, bar_edge_color, is_default)."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    is_recolor = bool(env_cmap or env_pal or env_custom)

    if not is_recolor:
        cmap = LinearSegmentedColormap.from_list(
            "ref_terracotta",
            [
                (0.00, "#FFFFFF"),
                (0.14, "#FBF1EC"),
                (0.32, "#F5CEB8"),
                (0.55, "#EC9F76"),
                (0.76, "#E2763F"),
                (1.00, "#D85C1C"),
            ],
            N=256,
        )
        return cmap, "#B21E24", "#E5A528", True

    pal = list(get_palette("auto"))
    primary = pal[0] if len(pal) > 0 else "#1F6FA8"
    secondary = pal[1] if len(pal) > 1 else "#D64550"
    tertiary = pal[2] if len(pal) > 2 else "#2A9D8F"

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        r, g, b = to_rgb(primary)
        # Build a vivid white -> light tint -> primary -> deeper shade ramp
        light = (0.78 + 0.22 * r, 0.78 + 0.22 * g, 0.78 + 0.22 * b)
        mid = (0.40 + 0.60 * r, 0.40 + 0.60 * g, 0.40 + 0.60 * b)
        deep = (max(0.0, r * 0.72), max(0.0, g * 0.72), max(0.0, b * 0.72))
        cmap = LinearSegmentedColormap.from_list(
            "recolor_ramp",
            [(0.0, "#FFFFFF"), (0.28, light), (0.58, mid), (0.85, primary), (1.0, deep)],
            N=256,
        )
    return cmap, secondary, tertiary, False


def build_figure():
    # Domain-desensitized cluster/module labels matching original visual cadence
    labels = [
        "顶层主导簇",
        "中层主导簇",
        "底层主导簇",
        "表层辅助簇",
        "深层辅助簇",
        "过渡簇",
        "基态锚点簇",
        "调控簇",
        "响应簇",
        "稀疏簇",
    ]

    # Top bar chart counts (exact values from reference)
    counts = np.array([88, 282, 1474, 62, 318, 956, 401, 25, 14, 6], dtype=float)

    # Lower-triangular interaction strength matrix (exact values from reference)
    # Upper triangle is np.nan; values in (0, 1) keep subtle tint without text label
    mat = np.full((10, 10), np.nan, dtype=float)
    data_rows = [
        [22.9],
        [12.9, 13.3],
        [0.10, 15.7, 23.0],
        [2.7, 0.08, 6.9, 2.5],
        [0.05, 1.2, 6.1, 3.3, 5.7],
        [1.3, 0.15, 10.2, 2.7, 17.1, 16.0],
        [0.02, 0.45, 3.5, 1.9, 7.0, 15.3, 14.6],
        [0.02, 0.10, 1.1, 2.5, 2.7, 3.1, 5.9, 8.0],
        [0.02, 0.20, 0.02, 0.02, 0.02, 3.4, 1.1, 0.02, 14.3],
        [0.02, 4.9, 0.60, 0.02, 0.35, 1.3, 0.02, 0.02, 0.02, 0.02],
    ]
    for r, row_vals in enumerate(data_rows):
        for c, val in enumerate(row_vals):
            mat[r, c] = val

    cmap, box_color, bar_edge, is_default = _resolve_theme()
    cmap_disp = cmap.copy()
    cmap_disp.set_bad(color="#FFFFFF", alpha=0.0)

    # Figure matches reference aspect ratio (871 x 785 -> AR = 1.1096)
    fig_w, fig_h = 8.71, 7.85
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Precise manual layout matching reference proportions
    left = 0.376
    width = 0.444
    # Square cells in physical space: height = width * (fig_w / fig_h)
    heat_h = width * (fig_w / fig_h)  # ~0.4926
    heat_bottom = 0.300
    hist_bottom = heat_bottom + heat_h + 0.022
    hist_h = 0.068
    cbar_left = left + width + 0.026
    cbar_w = 0.026

    ax_hist = fig.add_axes([left, hist_bottom, width, hist_h])
    ax_heat = fig.add_axes([left, heat_bottom, width, heat_h])
    ax_cbar = fig.add_axes([cbar_left, heat_bottom, cbar_w, heat_h])

    # Tiny near-white anchors at figure corners to preserve exact AR under bbox_inches='tight'
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FEFEFE")
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FEFEFE")

    # --- Panel label ---
    fig.text(0.088, 0.905, "d", fontsize=26, fontweight="bold", color="#000000", ha="left", va="center")

    # --- Top histogram ---
    x_pos = np.arange(10)
    bar_fill = "#FFFFFF" if is_default else (bar_edge if False else "#FFFFFF")
    ax_hist.bar(
        x_pos,
        counts,
        width=1.0,
        facecolor=bar_fill,
        edgecolor=bar_edge,
        linewidth=1.25 if is_default else 1.8,
        zorder=2,
        align="center",
    )
    ax_hist.set_xlim(-0.5, 9.5)
    ax_hist.set_ylim(0, 1620)
    ax_hist.set_xticks([])
    ax_hist.set_yticks([0, 1000])
    ax_hist.set_yticklabels(["0", "1,000"], fontsize=13, color="#111111")
    ax_hist.tick_params(axis="y", direction="out", length=4.5, width=1.1, pad=5)
    ax_hist.spines["top"].set_visible(False)
    ax_hist.spines["right"].set_visible(False)
    ax_hist.spines["left"].set_linewidth(1.15)
    ax_hist.spines["bottom"].set_linewidth(1.15)
    ax_hist.spines["left"].set_color("#111111")
    ax_hist.spines["bottom"].set_color("#111111")
    ax_hist.set_ylabel(
        "节点\n数量",
        fontsize=14,
        color="#111111",
        rotation=0,
        ha="center",
        va="center",
        labelpad=32,
        linespacing=1.18,
    )
    ax_hist.set_title("频次分布", fontsize=16.5, color="#111111", pad=16, fontweight="normal")

    # Bar value labels (1,474 tucked inside the tall bar just like reference)
    for i, val in enumerate(counts):
        lbl = f"{int(val):,}"
        if i == 2:
            ax_hist.text(
                i,
                val - 125,
                lbl,
                ha="center",
                va="top",
                fontsize=9.2,
                fontweight="bold",
                color="#111111",
                zorder=4,
            )
        else:
            ax_hist.text(
                i,
                val + 55,
                lbl,
                ha="center",
                va="bottom",
                fontsize=9.2,
                fontweight="bold",
                color="#111111",
                zorder=4,
            )

    # --- Heatmap ---
    vmin, vmax = 0.0, 20.0
    im = ax_heat.imshow(
        mat,
        cmap=cmap_disp,
        vmin=vmin,
        vmax=vmax,
        aspect="equal",
        interpolation="nearest",
        origin="upper",
    )

    # Numeric labels inside cells >= 1.0
    for r in range(10):
        for c in range(r + 1):
            val = mat[r, c]
            if np.isnan(val) or val < 1.0:
                continue
            if is_default:
                txt_color = "#FFFFFF" if val >= 14.0 else "#1A1A1A"
            else:
                norm_v = float(np.clip((val - vmin) / (vmax - vmin), 0.0, 1.0))
                rr, gg, bb, _ = cmap(norm_v)
                lum = 0.299 * rr + 0.587 * gg + 0.114 * bb
                txt_color = "#FFFFFF" if lum < 0.58 else "#1A1A1A"
            ax_heat.text(
                c,
                r,
                f"{val:.1f}",
                ha="center",
                va="center",
                fontsize=9.2,
                color=txt_color,
                zorder=3,
            )

    # Highlighted cluster/cell border frames matching reference exact positions
    highlight_boxes = [
        (-0.5, -0.5, 3.0, 3.0),  # Top-left 3x3 block (includes empty upper triangle inside box)
        (1.5, 2.5, 1.0, 1.0),    # (row 3, col 2) = 6.9
        (3.5, 4.5, 1.0, 1.0),    # (row 5, col 4) = 17.1
        (5.5, 6.5, 1.0, 1.0),    # (row 7, col 6) = 5.9
    ]
    for bx, by, bw, bh in highlight_boxes:
        rect = patches.Rectangle(
            (bx, by),
            bw,
            bh,
            fill=False,
            edgecolor=box_color,
            linewidth=2.0,
            zorder=5,
            clip_on=False,
        )
        ax_heat.add_patch(rect)

    # Clean axes: hide spines and tick lines, keep labels crisp
    for sp in ax_heat.spines.values():
        sp.set_visible(False)
    ax_heat.set_xlim(-0.5, 9.5)
    ax_heat.set_ylim(9.5, -0.5)
    ax_heat.set_xticks(np.arange(10))
    ax_heat.set_yticks(np.arange(10))
    ax_heat.set_xticklabels(
        labels,
        fontsize=10.5,
        color="#111111",
        rotation=78,
        ha="right",
        va="top",
        rotation_mode="anchor",
    )
    ax_heat.set_yticklabels(labels, fontsize=12.0, color="#111111")
    ax_heat.tick_params(axis="x", length=0, pad=5)
    ax_heat.tick_params(axis="y", length=0, pad=9)

    # --- Colorbar ---
    cb = fig.colorbar(im, cax=ax_cbar)
    cb.outline.set_visible(False)
    cb_ticks = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0]
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels(["0" if t == 0 else f"{t:.1f}" for t in cb_ticks])
    cb.ax.tick_params(axis="y", labelsize=13.0, colors="#111111", length=4.5, width=1.0, pad=5)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
