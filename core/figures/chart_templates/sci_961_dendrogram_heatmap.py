# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import pdist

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
    """Return custom blue-lavender-white-coral-red colormap, or NMA_FIG_CMAP override."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    stops = [
        (0.00, "#1A18EE"),
        (0.18, "#3B28F5"),
        (0.32, "#8772F0"),
        (0.43, "#C6B8F2"),
        (0.50, "#F3EFF4"),
        (0.62, "#F9B89D"),
        (0.78, "#FA6E43"),
        (0.90, "#FD3B17"),
        (1.00, "#EC1B06"),
    ]
    return LinearSegmentedColormap.from_list("nma_bwr_custom", stops, N=256)


def _get_discrete_colors():
    """Return cluster, subtype-label, region-label, and region-strip palettes."""
    recolor_active = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor_active:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            base = list(pal)
            while len(pal) < 8:
                pal.extend(base)
        cluster_colors = list(pal[:6])
        region_bar_colors = list(pal[:8])
        subtype_tag_color = pal[5]
        region_tag_color = pal[1]
        return cluster_colors, region_bar_colors, subtype_tag_color, region_tag_color

    # Exact native colors sampled from the source figure
    cluster_colors = [
        "#D6C7E8",  # 簇群 A (soft lavender)
        "#3DA72A",  # 簇群 B (vibrant green)
        "#FF8300",  # 簇群 C (vivid orange)
        "#FFC883",  # 簇群 D (soft peach)
        "#FFFEC4",  # 簇群 E (cream yellow)
        "#FCC5A6",  # 簇群 F (soft salmon)
    ]
    region_bar_colors = [
        "#F6EC7E",  # pale yellow
        "#78BBD9",  # sky blue
        "#73C2B0",  # muted teal
        "#EA967A",  # soft coral
        "#A7D58C",  # sage green
        "#CFC3AE",  # warm stone / taupegrey
        "#9FB8D2",  # steel blue-grey
        "#EFE5B4",  # soft sand
    ]
    subtype_tag_color = "#FCC5A6"
    region_tag_color = "#A9DC6B"
    return cluster_colors, region_bar_colors, subtype_tag_color, region_tag_color


def _generate_data(rng, col_counts, row_counts):
    """Generate realistic clustered response matrix matching the 6x6 block structure."""
    total_rows = sum(row_counts)
    total_cols = sum(col_counts)

    # Row-block x Col-block mean expression matrix (shape: 25 x 6)
    # Row block 0 (4 rows), 1 (4), 2 (4), 3 (4), 4 (4), 5 (5)
    row_means = np.array([
        #   A     B     C     D     E     F
        [0.88, 0.48, 0.40, 0.42, 0.41, 0.10],  # A1
        [0.89, 0.49, 0.37, 0.39, 0.39, 0.09],  # A2
        [0.92, 0.44, 0.15, 0.17, 0.17, 0.11],  # A3
        [0.86, 0.36, 0.12, 0.14, 0.15, 0.10],  # A4

        [0.52, 0.90, 0.41, 0.32, 0.35, 0.49],  # B1
        [0.16, 0.85, 0.35, 0.41, 0.32, 0.14],  # B2
        [0.50, 0.79, 0.27, 0.45, 0.27, 0.12],  # B3
        [0.37, 0.74, 0.10, 0.11, 0.11, 0.10],  # B4

        [0.16, 0.30, 0.80, 0.53, 0.52, 0.38],  # C1
        [0.21, 0.28, 0.79, 0.45, 0.44, 0.40],  # C2
        [0.11, 0.42, 0.80, 0.41, 0.30, 0.12],  # C3
        [0.58, 0.12, 0.70, 0.11, 0.11, 0.10],  # C4

        [0.51, 0.60, 0.52, 0.86, 0.44, 0.48],  # D1
        [0.18, 0.54, 0.49, 0.89, 0.39, 0.45],  # D2
        [0.48, 0.37, 0.36, 0.88, 0.29, 0.12],  # D3
        [0.10, 0.11, 0.17, 0.76, 0.11, 0.10],  # D4

        [0.51, 0.49, 0.49, 0.48, 0.75, 0.49],  # E1
        [0.37, 0.32, 0.34, 0.33, 0.73, 0.46],  # E2
        [0.23, 0.12, 0.24, 0.23, 0.69, 0.34],  # E3
        [0.11, 0.09, 0.11, 0.12, 0.65, 0.12],  # E4

        [0.49, 0.51, 0.50, 0.50, 0.50, 0.90],  # F1
        [0.12, 0.12, 0.18, 0.18, 0.23, 0.91],  # F2
        [0.23, 0.29, 0.29, 0.30, 0.31, 0.90],  # F3
        [0.17, 0.20, 0.21, 0.22, 0.25, 0.88],  # F4
        [0.11, 0.10, 0.11, 0.13, 0.12, 0.76],  # F5
    ])

    data = np.zeros((total_rows, total_cols), dtype=float)
    col_starts = np.cumsum([0] + col_counts[:-1])
    for c_idx, (cs, cc) in enumerate(zip(col_starts, col_counts)):
        base = row_means[:, c_idx : c_idx + 1]
        # Mild sample-level variation matching the smooth velvety Nature heatmap texture
        n_sub = max(3, cc // 24)
        sub_centers = rng.normal(0.0, 0.042, size=(total_rows, n_sub))
        sub_assign = rng.integers(0, n_sub, size=cc)
        col_shift = rng.normal(0.0, 0.036, size=(1, cc))
        noise = rng.normal(0.0, 0.048, size=(total_rows, cc))
        block = base + sub_centers[:, sub_assign] + col_shift + noise
        # Slight extra texture & right-biased intensity on diagonal block E
        r_start = sum(row_counts[:c_idx])
        r_end = r_start + row_counts[c_idx]
        block[r_start:r_end, :] += rng.normal(0.0, 0.038, size=(row_counts[c_idx], cc))
        if c_idx == 4:
            grad = np.linspace(-0.07, 0.10, cc)[None, :]
            block[r_start:r_end, :] += grad
        data[:, cs : cs + cc] = np.clip(block, 0.0, 1.0)

    # Region labels (0..7) with slight block-dependent proportions matching original
    region_probs = [
        [0.14, 0.20, 0.14, 0.10, 0.14, 0.12, 0.08, 0.08],
        [0.24, 0.14, 0.14, 0.10, 0.12, 0.10, 0.08, 0.08],
        [0.12, 0.20, 0.18, 0.14, 0.10, 0.12, 0.08, 0.06],
        [0.20, 0.16, 0.16, 0.10, 0.12, 0.12, 0.08, 0.06],
        [0.16, 0.16, 0.16, 0.14, 0.12, 0.12, 0.08, 0.06],
        [0.10, 0.18, 0.16, 0.14, 0.14, 0.14, 0.08, 0.06],
    ]
    region_ids = np.zeros(total_cols, dtype=int)
    for c_idx, (cs, cc) in enumerate(zip(col_starts, col_counts)):
        p = np.array(region_probs[c_idx], dtype=float)
        p /= p.sum()
        raw = rng.choice(8, size=cc, p=p)
        # Cluster slightly so nearby columns share some regions (more authentic look)
        if c_idx == 1:
            n_left = cc // 4
            raw[:n_left] = rng.choice([0, 4, 7], size=n_left, p=[0.62, 0.22, 0.16])
        region_ids[cs : cs + cc] = raw

    return data, region_ids


def _draw_mini_dendrogram(ax, Z, orientation="top", lw=0.65):
    """Draw a crisp monochrome Ward/average hierarchical clustering dendrogram."""
    dendrogram(
        Z,
        ax=ax,
        orientation=orientation,
        no_labels=True,
        color_threshold=0,
        above_threshold_color="#111111",
        link_color_func=lambda _: "#111111",
    )
    ax.set_axis_off()
    for coll in ax.collections:
        coll.set_linewidth(lw)
        coll.set_edgecolor("#111111")


def build_figure():
    rng = np.random.default_rng(202409)

    col_counts = [46, 208, 149, 189, 200, 39]  # sum = 831
    row_counts = [4, 4, 4, 4, 4, 5]            # sum = 25

    cluster_titles = ["簇群 A", "簇群 B", "簇群 C", "簇群 D", "簇群 E", "域F（簇群 F）"]
    row_labels = [
        ["指标 A1", "指标 A2", "指标 A3", "指标 A4"],
        ["指标 B1", "指标 B2", "指标 B3", "指标 B4"],
        ["指标 C1", "指标 C2", "指标 C3", "指标 C4"],
        ["指标 D1", "指标 D2", "指标 D3", "指标 D4"],
        ["指标 E1", "指标 E2", "指标 E3", "指标 E4"],
        ["指标 F1", "指标 F2", "指标 F3", "指标 F4", "指标 F5"],
    ]

    cmap = _build_colormap()
    cluster_colors, region_bar_colors, subtype_tag_color, region_tag_color = _get_discrete_colors()
    data, region_ids = _generate_data(rng, col_counts, row_counts)

    # Compute hierarchical clustering inside each column block & row block
    col_starts = np.cumsum([0] + col_counts[:-1])
    row_starts = np.cumsum([0] + row_counts[:-1])

    col_Z_list = []
    ordered_data = np.zeros_like(data)
    ordered_regions = np.zeros_like(region_ids)
    for cs, cc in zip(col_starts, col_counts):
        sub_mat = data[:, cs : cs + cc]
        Z_col = linkage(sub_mat.T, method="ward")
        order = dendrogram(Z_col, no_plot=True)["leaves"]
        col_Z_list.append(Z_col)
        ordered_data[:, cs : cs + cc] = sub_mat[:, order]
        ordered_regions[cs : cs + cc] = region_ids[cs : cs + cc][order]

    row_Z_list = []
    final_data = np.zeros_like(ordered_data)
    final_row_labels = []
    for r_idx, (rs, rc) in enumerate(zip(row_starts, row_counts)):
        sub_rows = ordered_data[rs : rs + rc, :]
        Z_row = linkage(pdist(sub_rows, metric="euclidean"), method="average")
        row_Z_list.append(Z_row)
        # Preserve top-to-bottom banded signature matching the original figure layout
        final_data[rs : rs + rc, :] = sub_rows
        final_row_labels.append(row_labels[r_idx])

    # Exact target aspect ratio: 821 x 744 (AR = 1.1035)
    fig = plt.figure(figsize=(8.21, 7.44), facecolor="#FFFFFF")

    # Full-canvas invisible anchor layer to lock aspect ratio under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FEFEFE")

    # Layout geometry (figure normalized coordinates)
    x_left = 0.072
    x_gap = 0.0055
    total_col_w = 0.710
    total_cols = sum(col_counts)
    col_widths = [total_col_w * (cc / total_cols) for cc in col_counts]
    col_xs = []
    cur_x = x_left
    for cw in col_widths:
        col_xs.append(cur_x)
        cur_x += cw + x_gap
    x_right_heat = col_xs[-1] + col_widths[-1]

    y_bot_heat = 0.190
    y_top_heat = 0.785
    y_gap = 0.009
    total_row_h = (y_top_heat - y_bot_heat) - 5 * y_gap
    total_rows = sum(row_counts)
    row_heights = [total_row_h * (rc / total_rows) for rc in row_counts]
    # Top-to-bottom placement
    row_ys = []
    cur_y = y_top_heat
    for rh in row_heights:
        cur_y -= rh
        row_ys.append(cur_y)
        cur_y -= y_gap

    # Vertical strip bands above heatmap
    y_reg_bot, h_reg = 0.794, 0.029
    y_sub_bot, h_sub = 0.829, 0.031
    y_den_bot, h_den = 0.863, 0.024

    # Right annotation column geometry
    x_tag_bar = x_right_heat + 0.0065
    w_tag_bar = 0.0155
    x_tag_txt = x_tag_bar + w_tag_bar + 0.0085

    # Panel identifier "h"
    ax_bg.text(0.044, 0.908, "h", fontsize=22, fontweight="bold", color="#000000", ha="left", va="bottom")

    # Draw 6 column blocks (dendrogram + subtype bar + region strip + 6 row blocks)
    region_rgb = np.array([matplotlib.colors.to_rgb(c) for c in region_bar_colors])

    for c_idx in range(6):
        cx, cw = col_xs[c_idx], col_widths[c_idx]
        cs, cc = col_starts[c_idx], col_counts[c_idx]

        # 1) Top dendrogram
        ax_dend = fig.add_axes([cx, y_den_bot, cw, h_den])
        _draw_mini_dendrogram(ax_dend, col_Z_list[c_idx], orientation="top", lw=0.62)

        # 2) Subtype colored header bar
        ax_sub = fig.add_axes([cx, y_sub_bot, cw, h_sub], frameon=False)
        ax_sub.set_xlim(0, 1)
        ax_sub.set_ylim(0, 1)
        ax_sub.set_xticks([])
        ax_sub.set_yticks([])
        rect = mpatches.Rectangle((0, 0), 1, 1, facecolor=cluster_colors[c_idx], edgecolor="none")
        ax_sub.add_patch(rect)

        if 1 <= c_idx <= 4:
            # Label inside the colored bar
            ax_sub.text(
                0.5, 0.48, cluster_titles[c_idx],
                ha="center", va="center", fontsize=10.5, fontweight="bold", color="#111111"
            )
        elif c_idx == 0:
            # Label above narrow block A
            ax_bg.text(
                cx + cw * 0.5, y_den_bot + h_den + 0.008, cluster_titles[0],
                ha="center", va="bottom", fontsize=9.8, fontweight="normal", color="#111111"
            )
        elif c_idx == 5:
            # Label shifted slightly left above narrow block F with crisp downward arrow
            arr_x = cx + cw * 0.5
            arr_y_tip = y_den_bot + h_den + 0.003
            arr_y_top = arr_y_tip + 0.019
            ax_bg.annotate(
                "",
                xy=(arr_x, arr_y_tip),
                xytext=(arr_x, arr_y_top),
                arrowprops=dict(arrowstyle="->", color="#111111", lw=1.0, shrinkA=0, shrinkB=0),
            )
            ax_bg.text(
                arr_x + 0.016, arr_y_top + 0.004, cluster_titles[5],
                ha="right", va="bottom", fontsize=10.0, fontweight="normal", color="#111111"
            )

        # 3) Region strip
        ax_reg = fig.add_axes([cx, y_reg_bot, cw, h_reg], frameon=False)
        strip = region_rgb[ordered_regions[cs : cs + cc]][None, :, :]
        ax_reg.imshow(strip, aspect="auto", interpolation="nearest")
        ax_reg.set_xticks([])
        ax_reg.set_yticks([])

        # 4) Heatmap 6 row-blocks for this column block
        for r_idx in range(6):
            ry, rh = row_ys[r_idx], row_heights[r_idx]
            rs, rc = row_starts[r_idx], row_counts[r_idx]
            ax_hm = fig.add_axes([cx, ry, cw, rh], frameon=False)
            ax_hm.imshow(
                final_data[rs : rs + rc, cs : cs + cc],
                cmap=cmap,
                vmin=0.0,
                vmax=1.0,
                aspect="auto",
                interpolation="nearest",
            )
            ax_hm.set_xticks([])
            ax_hm.set_yticks([])

    # Draw left row dendrograms + right subtype bars & labels
    x_ldend = 0.044
    w_ldend = x_left - x_ldend - 0.0025

    for r_idx in range(6):
        ry, rh = row_ys[r_idx], row_heights[r_idx]

        # Left dendrogram
        ax_ld = fig.add_axes([x_ldend, ry, w_ldend, rh])
        _draw_mini_dendrogram(ax_ld, row_Z_list[r_idx], orientation="left", lw=0.68)

        # Right cluster color bar
        ax_rb = fig.add_axes([x_tag_bar, ry, w_tag_bar, rh], frameon=False)
        ax_rb.set_xlim(0, 1)
        ax_rb.set_ylim(0, 1)
        ax_rb.set_xticks([])
        ax_rb.set_yticks([])
        ax_rb.add_patch(mpatches.Rectangle((0, 0), 1, 1, facecolor=cluster_colors[r_idx], edgecolor="none"))

        # Right row labels (evenly spaced top-to-bottom within the row block)
        labels = final_row_labels[r_idx]
        n_l = len(labels)
        for j, lbl in enumerate(labels):
            ly = ry + rh * (1.0 - (j + 0.5) / n_l)
            ax_bg.text(
                x_tag_txt, ly, lbl,
                ha="left", va="center", fontsize=8.8, color="#111111"
            )

    # Right header color squares & labels for Subtype / Region
    ax_stag = fig.add_axes([x_tag_bar, y_sub_bot, w_tag_bar, h_sub], frameon=False)
    ax_stag.set_xticks([])
    ax_stag.set_yticks([])
    ax_stag.add_patch(mpatches.Rectangle((0, 0), 1, 1, facecolor=subtype_tag_color, edgecolor="none"))
    ax_bg.text(x_tag_txt, y_sub_bot + h_sub * 0.5, "亚类", ha="left", va="center", fontsize=10.5, color="#111111")

    ax_rtag = fig.add_axes([x_tag_bar, y_reg_bot, w_tag_bar, h_reg], frameon=False)
    ax_rtag.set_xticks([])
    ax_rtag.set_yticks([])
    ax_rtag.add_patch(mpatches.Rectangle((0, 0), 1, 1, facecolor=region_tag_color, edgecolor="none"))
    ax_bg.text(x_tag_txt, y_reg_bot + h_reg * 0.5, "分区", ha="left", va="center", fontsize=10.5, color="#111111")

    # Bottom double-headed arrow with centered desensitized sample label
    y_arrow = 0.156
    x_mid = 0.5 * (x_left + x_right_heat)
    ax_bg.text(
        x_mid, y_arrow, "831 个样本（个体 × 分区 × 子类）",
        ha="center", va="center", fontsize=10.6, color="#111111"
    )
    half_gap = 0.146
    ax_bg.annotate(
        "",
        xy=(x_left + 0.022, y_arrow),
        xytext=(x_mid - half_gap, y_arrow),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.45", color="#111111", lw=1.05),
    )
    ax_bg.annotate(
        "",
        xy=(x_right_heat - 0.018, y_arrow),
        xytext=(x_mid + half_gap, y_arrow),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.45", color="#111111", lw=1.05),
    )

    # Bottom-right horizontal colorbar with crisp border & ticks
    cb_x, cb_y, cb_w, cb_h = 0.830, 0.145, 0.098, 0.030
    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(0.0, 1.0, 256)[None, :]
    ax_cb.imshow(grad, cmap=cmap, aspect="auto", extent=(0.0, 1.0, 0.0, 1.0))
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0.0, 0.5, 1.0])
    ax_cb.set_xticklabels(["0", "0.5", "1.0"], fontsize=9.8, color="#111111")
    ax_cb.tick_params(axis="x", length=2.2, pad=2.5, width=0.8, color="#111111")
    for spine in ax_cb.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.85)

    ax_bg.text(
        cb_x + cb_w * 0.5, cb_y - 0.038, "归一化\n响应强度",
        ha="center", va="top", fontsize=10.2, color="#111111", linespacing=1.18
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
