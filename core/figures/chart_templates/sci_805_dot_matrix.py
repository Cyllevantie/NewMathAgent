# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _build_colormap():
    """Return diverging colormap and matching (low_color, high_color) respecting recolor env vars."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap, cmap(0.08), cmap(0.92)

    if pal_name or custom_colors:
        pal = get_palette("auto")
        c_low = pal[0]
        c_high = pal[1] if len(pal) > 1 else pal[-1]
        if mcolors.to_hex(c_low).lower() == mcolors.to_hex(c_high).lower():
            c_low, c_high = "#0F766E", "#D97706"
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolor_div", [c_low, "#FFFFFF", c_high], N=256
        )
        return cmap, c_low, c_high

    # Reference-matched Cell diverging blue-indigo -> white -> vivid red
    stops = [
        (0.00, "#2354A6"),
        (0.18, "#454FA6"),
        (0.36, "#9A9AD4"),
        (0.50, "#FAFAFC"),
        (0.64, "#F0A8AB"),
        (0.82, "#E3585D"),
        (1.00, "#DD0E15"),
    ]
    cmap = mcolors.LinearSegmentedColormap.from_list("ref_cell_div", stops, N=256)
    return cmap, "#2354A6", "#DD0E15"


def _make_wedge_rgba(width=240, height=340):
    """Generate soft-shadow gray wedge expanding from highlighted row band to right labels."""
    x = np.linspace(0.0, 1.0, width)
    y = np.linspace(0.0, 1.0, height)
    xx, yy = np.meshgrid(x, y)

    # Match row A5 highlight band at left (y ~ 0.50..0.60 from bottom -> normalized origin="upper" y ~ 0.40..0.50)
    yc = 0.45
    half_h_top = 0.048 + 0.40 * xx
    half_h_bot = 0.048 + 0.50 * xx
    inside = (yy >= yc - half_h_top) & (yy <= yc + half_h_bot)

    # Normalized vertical distance from wedge center [0 center -> 1 edge]
    rel_d = np.where(yy < yc, (yc - yy) / np.maximum(half_h_top, 1e-6),
                     (yy - yc) / np.maximum(half_h_bot, 1e-6))
    rel_d = np.clip(rel_d, 0.0, 1.0)

    # Soft gray core fading smoothly toward far right & top/bottom outer edges
    gray_val = 0.87 - 0.14 * (xx ** 0.85) * (1.0 - 0.35 * rel_d)
    gray_val = np.clip(gray_val, 0.72, 0.94)
    # Alpha stays visibly strong inside the cone and softly dissolves only at outer edge
    edge_alpha = np.clip((1.0 - rel_d) / 0.12, 0.0, 1.0)
    right_fade = 1.0 - 0.32 * (xx ** 2.4)
    alpha = np.where(inside, 0.92 * edge_alpha * right_fade, 0.0)
    # Blend smoothly across the narrow band at left
    alpha *= np.where(xx < 0.06, 0.78 + 0.22 * (xx / 0.06), 1.0)

    rgba = np.ones((height, width, 4), dtype=float)
    rgba[..., 0] = gray_val
    rgba[..., 1] = gray_val
    rgba[..., 2] = gray_val + 0.008
    rgba[..., 3] = np.clip(alpha, 0.0, 1.0)
    return rgba


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, low_col, high_col = _build_colormap()
    norm = mcolors.Normalize(vmin=-6.0, vmax=6.0)

    # Row labels (top to bottom) and column labels (left to right)
    row_labels_top_to_bottom = [
        "通道 A1", "通道 A2", "通道 A3", "通道 A4", "通道 A5",
        "通道 B1", "通道 C1", "通道 D1", "通道 E1", "通道 F1",
    ]
    col_labels = [
        "A组基态", "A组簇核", "A组离群", "A组界面",
        "B组基态", "B组簇核", "B组离群", "甲/乙过渡簇",
        "D型过渡簇", "E/F过渡簇", "G型离散簇", "H型过渡簇",
    ]

    # Matrix data: (size_value [-log10 adj p], color_value [log2FC])
    # Ordered top row (index 0 -> y=9) to bottom row (index 9 -> y=0)
    sizes_top = np.array([
        [20.0, 23.0, 14.0, 26.0, 19.0, 24.0, 11.0,  7.0, 10.0, 48.0, 13.0, 28.0],  # A1
        [18.0,  7.0,  6.0, 13.0, 22.0,  8.0,  1.2,  1.2, 21.0,  8.0,  7.0,  9.0],  # A2
        [10.0,  1.5, 42.0,  1.5,  7.0,  9.0,142.0,  1.5, 76.0, 18.0,  1.5,  5.5],  # A3
        [ 7.0, 11.0,  5.5,  1.2,  1.2,  1.2,  1.2,  1.2,  1.2,  1.2,  1.2,  1.2],  # A4
        [34.0, 21.0, 12.0, 20.0, 32.0, 14.0, 12.0,  5.5, 13.0, 15.0,  1.4, 13.0],  # A5 (highlight)
        [11.0,  1.5,150.0,  1.4,  8.0,  7.0,150.0, 11.0, 52.0,  5.5, 66.0,  1.4],  # B1
        [ 1.2,  1.2, 10.0, 10.0,  1.2,  1.2,  1.2,  1.2,  1.2, 12.0,  1.2,  1.2],  # C1
        [ 4.0,  4.5,  4.0,  3.0,  3.0,  3.0, 17.0,  3.0,  6.0,  3.0,  3.0, 26.0],  # D1
        [24.0, 14.0, 10.0, 10.0, 18.0, 15.0,  8.0, 26.0, 38.0,  4.5, 11.0, 32.0],  # E1
        [ 8.0, 12.0, 28.0,  8.0, 12.0,  9.0,  8.0, 32.0,  4.5, 40.0, 92.0, 22.0],  # F1
    ], dtype=float)

    fcs_top = np.array([
        [-2.5, -2.5, -2.2, -2.4, -2.2, -2.8, -2.0, -2.0, -2.0, -4.4, -2.0, -4.7],  # A1
        [-3.7, -2.0, -1.8, -4.9, -4.3, -1.8, -1.0, -1.0, -2.0, -1.2,  3.4,  0.9],  # A2
        [ 2.8,  0.8,  3.3, -1.0,  1.5,  1.4,  2.8, -1.0, -4.9,  0.8, -1.0, -2.0],  # A3
        [-1.6, -2.4, -1.8, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5],  # A4
        [ 4.4,  4.8,  3.6,  4.8,  3.7,  3.3,  3.3,  2.8,  3.8,  3.7, -0.8,  3.7],  # A5 (highlight)
        [-2.2, -0.5,  5.9, -0.5, -2.0,  1.8,  5.9, -3.4,  2.2, -2.8, -5.2, -0.5],  # B1
        [-0.5, -0.5,  2.8,  2.6, -0.5, -0.5, -0.5, -0.5, -0.5, -4.4, -0.5, -0.5],  # C1
        [-0.8, -0.8, -0.8, -0.8, -0.8, -0.8,  2.6, -0.8,  1.8, -0.8, -0.8,  2.8],  # D1
        [-1.2, -1.1, -1.1, -1.1, -1.1, -1.1, -0.9, -1.5, -1.6, -0.8,  1.5, -1.2],  # E1
        [-3.2, -2.8, -4.4, -2.5, -2.8, -2.8, -2.6, -3.6, -0.8, -2.9, -5.0, -2.5],  # F1
    ], dtype=float)

    n_rows, n_cols = sizes_top.shape
    assert n_rows == 10 and n_cols == 12

    # Figure canvas matching reference aspect ratio (904 x 973 -> AR = 0.9291)
    fig_w, fig_h = 7.20, 7.75
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas anchor axes to lock aspect ratio strictly under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, lw=0)

    # Panel letter F and two-line title
    fig.text(0.055, 0.968, "F", fontsize=30, fontweight="bold", color="#000000",
             va="top", ha="left")
    fig.text(0.515, 0.964, "跨系统差异特征\n响应强度矩阵", fontsize=22.5, fontweight="normal",
             color="#111111", va="top", ha="center", linespacing=1.18)

    # Main matrix axes (filling frame closely to match reference layout)
    mat_left, mat_bottom, mat_w, mat_h = 0.228, 0.268, 0.625, 0.542
    ax = fig.add_axes([mat_left, mat_bottom, mat_w, mat_h])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-0.62, n_cols - 0.38)
    ax.set_ylim(-0.55, n_rows - 0.45)

    # Highlighted horizontal band for row A5 (top index 4 -> y = 5)
    highlight_y = n_rows - 1 - 4
    ax.axhspan(highlight_y - 0.46, highlight_y + 0.46, facecolor="#E8E8E9", edgecolor="none", zorder=0)

    # Compute bubble area in pt^2 with slight sub-linear perceptual boost matching reference & legend
    box_w_in = mat_w * fig_w
    box_h_in = mat_h * fig_h
    cell_w_in = box_w_in / (n_cols + 0.24)
    cell_h_in = box_h_in / (n_rows + 0.10)
    max_diam_pt = min(cell_w_in, cell_h_in) * 72.0 * 1.18
    max_area_pt2 = np.pi * (max_diam_pt / 2.0) ** 2

    def _val_to_area(v):
        return max_area_pt2 * ((np.maximum(v, 0.5) / 150.0) ** 0.88)

    # Scatter bubbles row by row
    xs_list, ys_list, ss_list, cs_list = [], [], [], []
    for r_top in range(n_rows):
        y = n_rows - 1 - r_top
        for c in range(n_cols):
            xs_list.append(c)
            ys_list.append(y)
            ss_list.append(_val_to_area(sizes_top[r_top, c]))
            cs_list.append(cmap(norm(fcs_top[r_top, c])))

    ax.scatter(
        xs_list, ys_list,
        s=ss_list,
        c=cs_list,
        edgecolors="#2A292A",
        linewidths=0.68,
        zorder=3,
    )

    # Clean box spines on all four sides
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#2A292A")
        spine.set_linewidth(1.05)

    # Tick labels (no tick marks)
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=13.5, color="#111111")
    ax.tick_params(axis="x", which="both", length=0, pad=7)

    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels_top_to_bottom[::-1], ha="right", va="center", fontsize=14.5,
                       fontstyle="italic", color="#111111")
    ax.tick_params(axis="y", which="both", length=0, pad=7)

    # Right-side callout wedge fanning out from highlighted row A5 to vertical labels
    wedge_left = mat_left + mat_w + 0.001
    wedge_w = 0.068
    ax_w = fig.add_axes([wedge_left, mat_bottom + 0.002, wedge_w, mat_h - 0.004], frameon=False)
    ax_w.imshow(_make_wedge_rgba(), aspect="auto", origin="upper", extent=[0, 1, 0, 1],
                interpolation="bilinear")
    ax_w.set_xticks([])
    ax_w.set_yticks([])

    # Right-side vertical labels aligned to the expanded wedge edge
    fig.text(0.950, mat_bottom + mat_h * 0.72, "系统甲阵列验证 (通道 A5)",
             rotation=90, va="center", ha="center", fontsize=14.5, color="#1A1A1A")
    fig.text(0.950, mat_bottom + mat_h * 0.16, "系统乙阵列验证",
             rotation=90, va="center", ha="center", fontsize=14.5, color="#1A1A1A")

    # Bottom-left colorbar legend: log2FC with left/right abstract group badges
    cbar_left, cbar_bottom, cbar_w, cbar_h = 0.072, 0.194, 0.106, 0.036
    cax = fig.add_axes([cbar_left, cbar_bottom, cbar_w, cbar_h])
    grad = np.linspace(0.0, 1.0, 256)[np.newaxis, :]
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[-6.0, 6.0, 0.0, 1.0])
    cax.set_yticks([])
    cax.set_xticks([-6, 0, 6])
    cax.set_xticklabels(["-6", "0", "6"], fontsize=11.0, color="#111111")
    cax.tick_params(axis="x", which="both", length=0, pad=5)
    for spine in cax.spines.values():
        spine.set_color("#2A292A")
        spine.set_linewidth(0.85)

    fig.text(cbar_left + cbar_w / 2.0, cbar_bottom + cbar_h + 0.011,
             r"$\log_2\mathrm{FC}$", fontsize=13.0, ha="center", va="bottom", color="#111111")

    # Minimalist geometric badges cleanly separated from colorbar ticks
    ax_bg.add_patch(mpatches.Polygon(
        [[0.028, cbar_bottom + 0.002], [0.056, cbar_bottom + 0.002], [0.042, cbar_bottom + 0.034]],
        closed=True, facecolor=low_col, edgecolor="none", zorder=5
    ))
    ax_bg.text(0.042, cbar_bottom - 0.012, "甲", fontsize=10.5, fontweight="bold",
               color=low_col, ha="center", va="top")

    ax_bg.add_patch(mpatches.RegularPolygon(
        (0.206, cbar_bottom + cbar_h / 2.0), numVertices=4, radius=0.016,
        facecolor=high_col, edgecolor="none", zorder=5
    ))
    ax_bg.text(0.206, cbar_bottom - 0.012, "乙", fontsize=10.5, fontweight="bold",
               color=high_col, ha="center", va="top")

    # Bottom-left bubble size legend: -log10(adj. p)
    leg_title_x = 0.120
    leg_title_y = 0.114
    fig.text(leg_title_x, leg_title_y, r"$-\log_{10}(\mathrm{adj.\ }p)$",
             fontsize=12.8, ha="center", va="bottom", color="#111111")

    # Dedicated axes in exact figure coordinates for crisp circular legend markers
    ax_leg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])

    leg_y = 0.073
    leg_specs = [
        (0.052, 1.3, "1.3\n(不显著)", 0.055),
        (0.116, 14.0, "14", 0.047),
        (0.180, 150.0, "150", 0.032),
    ]
    for lx, lval, ltxt, ly_txt in leg_specs:
        ax_leg.scatter(
            [lx], [leg_y],
            s=[_val_to_area(lval)],
            c=["#1A1A1A"],
            edgecolors="#111111",
            linewidths=0.5,
            zorder=4,
        )
        ax_leg.text(lx, ly_txt, ltxt, fontsize=10.5, ha="center", va="top",
                    color="#111111", linespacing=1.10)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
