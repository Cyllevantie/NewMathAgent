# -*- coding: utf-8 -*-
"""
Replication of Cell Fig. 2 composite panel (d00417):
- Panel A: Variation ratio histogram with zoom inset
- Panel B: Hierarchical dendrogram + PC2 & origin annotation strips + expression heatmap
- Panel C: Dual PCA scatter panels (PC1 vs PC2 with inset colorbar & dashed box; PC1 vs PC3)
- Panel D: Interpretive schematic + 4 square 2D distance correlation binmaps
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle, FancyArrowPatch
import numpy as np
from scipy.cluster.hierarchy import linkage, leaves_list

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmaps():
    """Return exact reference palette by default, or dynamic theme hooks when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        pal = get_palette("auto")
        while len(pal) < 8:
            pal = list(pal) + list(pal)
        colors = {
            "c1": pal[2],        # Teal / Green
            "c2": pal[1],        # Blue
            "c4": pal[0],        # Red
            "hist_hi": pal[0],
            "hist_lo": "#BDBDBD",
            "orig_a_hi": pal[3],
            "orig_a_lo": pal[5],
            "orig_b": "#C2C2C2",
            "diag_red": pal[0],
        }
    else:
        colors = {
            "c1": "#1B9E77",
            "c2": "#466196",
            "c4": "#C84646",
            "hist_hi": "#C84343",
            "hist_lo": "#C2C2C2",
            "orig_a_hi": "#D977AB",
            "orig_a_lo": "#F2C6D8",
            "orig_b": "#BEBEBE",
            "diag_red": "#BA4A45",
        }

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        hm_cmap = base_cmap
        pc2_cmap = base_cmap
        d_cmap = LinearSegmentedColormap.from_list(
            "d_recolor", ["#FFFFFF", base_cmap(0.25), base_cmap(0.55), base_cmap(0.82), base_cmap(0.98)]
        )
    else:
        hm_cmap = LinearSegmentedColormap.from_list(
            "cell_div",
            [
                (0.00, "#97C3EE"),
                (0.24, "#54739B"),
                (0.47, "#1F232A"),
                (0.53, "#1D1F22"),
                (0.76, "#8D7528"),
                (1.00, "#EBC439"),
            ],
        )
        pc2_cmap = plt.get_cmap("inferno_r")
        d_cmap = LinearSegmentedColormap.from_list(
            "cell_blue_bin",
            [
                (0.00, "#FFFFFF"),
                (0.01, "#B8D4F2"),
                (0.25, "#74A4DA"),
                (0.55, "#47709E"),
                (0.82, "#2B415E"),
                (1.00, "#1D2838"),
            ],
        )
    return colors, hm_cmap, pc2_cmap, d_cmap


def _draw_clade_dendrogram(ax, feat_mat, x_positions, color="#111111", lw=0.8):
    """Build a Ward dendrogram mapped to exact column x_positions and return crown (x_top, y_top)."""
    Z = linkage(feat_mat, method="ward")
    n = feat_mat.shape[0]
    order = leaves_list(Z)
    # Map each original index to the sorted x_position on the plot
    xs = {int(orig_idx): float(x_positions[pos]) for pos, orig_idx in enumerate(order)}
    ys = {i: 0.0 for i in range(n)}
    for step, row in enumerate(Z):
        i, j, dist = int(row[0]), int(row[1]), float(row[2])
        xi, yi = xs[i], ys[i]
        xj, yj = xs[j], ys[j]
        h = dist
        ax.plot([xi, xi], [yi, h], color=color, lw=lw, solid_capstyle="butt")
        ax.plot([xj, xj], [yj, h], color=color, lw=lw, solid_capstyle="butt")
        ax.plot([xi, xj], [h, h], color=color, lw=lw, solid_capstyle="butt")
        nid = n + step
        xs[nid] = 0.5 * (xi + xj)
        ys[nid] = h
    root = n + len(Z) - 1
    return xs[root], ys[root]


def _make_structured_heatmap(rng, n_rows, n_c2, n_c4, n_c1, pc2_c2):
    """Generate a structured expression-like matrix matching the horizontal banding of Cell Fig. 2B."""
    n_cols = n_c2 + n_c4 + n_c1
    mat = rng.normal(0.0, 0.58, size=(n_rows, n_cols))

    # Normalized PC2 gradient across C2 (0 on left -> 1 on right)
    pc2_n = (pc2_c2 - pc2_c2.min()) / (pc2_c2.max() - pc2_c2.min() + 1e-9)

    c2_sl = slice(0, n_c2)
    c4_sl = slice(n_c2, n_c2 + n_c4)
    c1_sl = slice(n_c2 + n_c4, n_cols)

    # Top rows (note imshow origin='upper' puts row 0 at top)
    # 0..10: C1 mildly blue, C2 dark/olive, C4 right edge slightly blue
    mat[0:8, c2_sl] += 0.65 - 0.9 * pc2_n
    mat[0:8, c4_sl] += -0.65
    mat[0:8, c1_sl] += -1.05 + rng.normal(0, 0.35, (8, n_c1))

    # 8..18: C2 olive-gold with distinct sky-blue stripe on left (first ~16 samples)
    mat[8:18, c2_sl] += 0.95 - 0.35 * pc2_n
    mat[11:18, 0:16] += -2.55
    mat[10:15, 0:14] += -0.55
    mat[8:18, c4_sl] += 0.70
    mat[8:18, c1_sl] += -0.25

    # 18..36: C2 subtle olive-gold, C4 mixed, C1 strong sky-blue block
    mat[18:36, c2_sl] += 0.85 * (1.0 - 0.55 * pc2_n)
    mat[18:36, c4_sl] += 0.30
    mat[18:36, c1_sl] += -1.85 + rng.normal(0, 0.45, (18, n_c1))
    # Sub-bands inside C1 blue block
    mat[23:25, c1_sl] += 1.4
    mat[29:31, c1_sl] += 0.9

    # 36..52: strong gold band across C1, darker neutral across C2/C4
    mat[36:50, c1_sl] += 1.85 + rng.normal(0, 0.45, (14, n_c1))
    mat[36:50, c2_sl] += 0.42 * np.sin(np.linspace(0, np.pi, n_c2))[None, :] + 0.2
    mat[36:50, c4_sl] += 0.55
    mat[43:45, :] -= 1.25  # crisp thin dark/blue divider line

    # 50..68: dark charcoal with isolated blue patches in C2-right/C4 and C1 stripes
    mat[50:68, c2_sl] += 0.15 - 0.55 * (pc2_n > 0.68)
    mat[53:58, n_c2 - 6 : n_c2 + 10] += -1.55
    mat[59:64, n_c2 - 14 : n_c2 + 2] += -1.65
    mat[50:68, c1_sl] += -0.35
    mat[54:57, c1_sl] += 1.75
    mat[61:64, c1_sl] += -1.05

    # 68..96: finely textured mixed band with subtle horizontal co-variation
    row_bias_c2 = rng.uniform(-0.75, 0.85, size=(28, 1))
    row_bias_c1 = rng.uniform(-1.15, 0.95, size=(28, 1))
    mat[68:96, c2_sl] += row_bias_c2 + 0.35 * (rng.random((28, 1)) - 0.5) * pc2_n
    mat[68:96, c4_sl] += 0.5 * row_bias_c2 + 0.5 * row_bias_c1
    mat[68:96, c1_sl] += row_bias_c1

    # 96..118: prominent bright marker stripes (blue patch in C2-right/C4, sharp gold line in C2)
    mat[96:118, c2_sl] += 0.35 + 0.25 * (rng.random((22, 1)) - 0.5)
    mat[98:102, n_c2 - 18 : n_c2 + 8] += -1.75
    mat[103:106, c1_sl] += 1.35
    mat[110:112, 0:62] += 2.15  # crisp warm gold horizontal line matching Cell Fig. 2B
    mat[112:118, 0:24] += 1.15

    # 118..136: bottom gold-dominated C2 vs cool blue-slate C1
    mat[118:n_rows, c2_sl] += 1.25 - 0.35 * pc2_n + rng.uniform(-0.35, 0.55, size=(n_rows - 118, 1))
    mat[118:n_rows, c4_sl] += 0.85 - 0.65 * np.linspace(0, 1, n_c4)[None, :]
    mat[118:n_rows, c1_sl] += -0.95 + rng.uniform(-0.55, 0.65, size=(n_rows - 118, 1))
    mat[124:127, c1_sl] += -0.85
    mat[130:133, c1_sl] += 1.15

    # Subtle sample-level offset
    col_shift = rng.normal(0.0, 0.16, size=(1, n_cols))
    mat += col_shift
    return np.clip(mat, -3.0, 3.0)


def _populate_d_grid(rng, mode):
    """Build realistic 12x12 sparse density matrix for Panel D matching reference distribution."""
    grid = np.zeros((12, 12), dtype=float)
    if mode == "all":
        pts = [
            (0, 0, 0.45), (0, 1, 0.25), (1, 0, 0.35), (1, 1, 0.45), (1, 2, 0.22),
            (2, 0, 0.25), (2, 1, 0.35), (2, 2, 0.55), (2, 3, 0.28),
            (1, 4, 0.22), (2, 4, 0.25), (3, 4, 0.32), (4, 4, 0.18),
            (4, 2, 0.28), (5, 3, 0.22), (5, 4, 0.35),
            (10, 11, 0.35), (11, 11, 0.92), (11, 10, 0.62), (10, 10, 0.42),
        ]
    elif mode == "c1":
        pts = [
            (1, 1, 0.28), (1, 2, 0.36), (1, 3, 0.42), (1, 4, 0.25),
            (2, 1, 0.35), (2, 2, 0.48), (2, 3, 0.55), (2, 4, 0.65), (2, 5, 0.78),
            (3, 2, 0.26), (3, 3, 0.42), (3, 4, 0.55), (3, 5, 0.85),
            (4, 4, 0.18), (6, 6, 0.28), (7, 7, 0.22),
            (10, 9, 0.55), (11, 9, 0.62), (10, 11, 0.42), (11, 11, 0.92), (11, 10, 0.52),
        ]
    elif mode == "c2":
        pts = [
            (0, 0, 0.24), (0, 1, 0.32), (0, 2, 0.42), (0, 3, 0.52),
            (1, 0, 0.28), (1, 1, 0.45), (1, 2, 0.38), (1, 3, 0.45), (1, 4, 0.32),
            (2, 1, 0.48), (2, 2, 0.62), (2, 3, 0.46), (2, 4, 0.35), (2, 5, 0.24),
            (3, 1, 0.58), (3, 2, 0.75), (3, 3, 0.42), (3, 4, 0.30),
            (4, 2, 0.22), (4, 3, 0.18), (4, 5, 0.22),
            (2, 7, 0.45), (3, 7, 0.62), (4, 7, 0.25), (5, 7, 0.36), (6, 7, 0.28),
            (10, 7, 0.26), (6, 8, 0.22),
            (2, 11, 0.68), (3, 11, 0.95), (4, 11, 0.45), (6, 11, 0.25),
            (10, 11, 0.62), (11, 11, 0.85), (11, 10, 0.35),
        ]
    else:  # c4
        pts = [
            (1, 2, 0.24), (1, 3, 0.35), (2, 3, 0.45), (2, 4, 0.52), (3, 4, 0.42),
            (3, 5, 0.28), (4, 5, 0.22), (5, 6, 0.20),
            (4, 11, 0.34), (6, 7, 0.24), (7, 6, 0.35), (8, 6, 0.45), (8, 7, 0.32),
            (9, 7, 0.55), (9, 8, 0.35),
            (8, 10, 0.28), (9, 10, 0.32), (9, 11, 0.52), (10, 10, 0.48), (10, 11, 0.72),
            (11, 11, 0.96), (11, 10, 0.55),
        ]
    for cx, cy, val in pts:
        grid[cy, cx] = min(1.0, max(0.05, val + rng.uniform(-0.04, 0.04)))
    return grid


def build_figure(out_png: Path):
    rng = np.random.default_rng(42017)
    colors, hm_cmap, pc2_cmap, d_cmap = _resolve_colors_and_cmaps()

    # Exact aspect ratio matching 2882 x 2713 (ar = 1.062)
    fig = plt.figure(figsize=(10.62, 10.0), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: Histogram with zoom inset
    # =========================================================================
    ax_a = fig.add_axes([0.072, 0.732, 0.318, 0.204])
    bins_main = np.arange(0.6, 4.35, 0.14)
    # Construct crisp synthetic variation ratio distributions
    lo_vals = np.concatenate([
        rng.normal(1.05, 0.11, 1280),
        rng.normal(1.26, 0.16, 420),
        rng.uniform(1.40, 1.82, 95),
    ])
    lo_vals = lo_vals[(lo_vals >= 0.65) & (lo_vals <= 1.82)]
    hi_vals = np.concatenate([
        rng.exponential(0.55, 118) + 1.72,
        rng.uniform(2.5, 5.9, 18),
    ])
    hi_vals = hi_vals[(hi_vals >= 1.70) & (hi_vals <= 6.0)]

    c_lo, _ = np.histogram(lo_vals, bins=bins_main)
    c_hi, _ = np.histogram(hi_vals, bins=bins_main)
    bw = bins_main[1] - bins_main[0]
    ax_a.bar(bins_main[:-1], c_lo, width=bw, align="edge", color=colors["hist_lo"],
             edgecolor="#1F1F1F", linewidth=0.65, label="其余指标", zorder=2)
    ax_a.bar(bins_main[:-1], c_hi, width=bw, align="edge", bottom=c_lo, color=colors["hist_hi"],
             edgecolor="#1F1F1F", linewidth=0.65, label="高分异指标", zorder=3)

    ax_a.set_xlim(0.55, 4.25)
    ax_a.set_ylim(0, 740)
    ax_a.set_xticks([1, 2, 3, 4])
    ax_a.set_yticks([0, 200, 400, 600])
    ax_a.set_xlabel("样本间 : 重复间 变异比", fontsize=11.0, labelpad=4)
    ax_a.set_ylabel("指标数 (n)", fontsize=11.0, labelpad=4)
    ax_a.tick_params(axis="both", labelsize=9.5, length=4, width=0.9)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_a.spines[sp].set_linewidth(1.0)

    # Top diversity arrow annotation above Panel A
    fig.text(0.232, 0.960, "更高样本分异度", ha="center", va="center", fontsize=11.2, color="#1A1A1A")
    arr_left = FancyArrowPatch((0.158, 0.960), (0.112, 0.960), transform=fig.transFigure,
                               arrowstyle="-", linewidth=1.2, color="#1A1A1A")
    arr_right = FancyArrowPatch((0.306, 0.960), (0.362, 0.960), transform=fig.transFigure,
                                arrowstyle="-|>", mutation_scale=12, linewidth=1.2, color="#1A1A1A")
    fig.add_artist(arr_left)
    fig.add_artist(arr_right)

    # Inset zoom axis
    ax_in = fig.add_axes([0.192, 0.818, 0.190, 0.116])
    bins_in = np.arange(1.45, 6.20, 0.24)
    ci_lo, _ = np.histogram(lo_vals, bins=bins_in)
    ci_hi, _ = np.histogram(hi_vals, bins=bins_in)
    bwi = bins_in[1] - bins_in[0]
    ax_in.bar(bins_in[:-1], ci_lo, width=bwi, align="edge", color=colors["hist_lo"],
              edgecolor="#1F1F1F", linewidth=0.6)
    ax_in.bar(bins_in[:-1], ci_hi, width=bwi, align="edge", bottom=ci_lo, color=colors["hist_hi"],
              edgecolor="#1F1F1F", linewidth=0.6)
    ax_in.set_xlim(1.50, 6.08)
    ax_in.set_ylim(0, 72)
    ax_in.set_xticks([2, 4, 6])
    ax_in.set_yticks([0, 25, 50])
    ax_in.tick_params(axis="both", labelsize=8.8, length=3.2, width=0.8)
    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_in.spines[sp].set_linewidth(0.9)

    # Legend inside inset top-right
    from matplotlib.patches import Patch
    handles_a = [
        Patch(facecolor=colors["hist_hi"], edgecolor="#1F1F1F", linewidth=0.7, label="高分异指标"),
        Patch(facecolor=colors["hist_lo"], edgecolor="#1F1F1F", linewidth=0.7, label="其余指标"),
    ]
    ax_in.legend(handles=handles_a, frameon=False, loc="upper right",
                 bbox_to_anchor=(1.04, 1.07), fontsize=8.8, handlelength=0.95,
                 handleheight=0.95, handletextpad=0.45, labelspacing=0.35)

    # Dashed zoom guide lines from main histogram to inset bottom corners
    ax_a.plot([1.50, 1.82], [28, 305], ls="--", lw=0.8, color="#333333")
    ax_a.plot([4.18, 4.18], [0, 305], ls="--", lw=0.8, color="#333333")

    # =========================================================================
    # PANEL C: Dual PCA scatter plots (sample coordinates also drive Panel B)
    # =========================================================================
    n_c2, n_c4, n_c1 = 86, 16, 46
    # C2: tilted linear cloud along PC2
    pc2_c2 = np.sort(rng.uniform(-6.5, 7.6, n_c2))
    pc1_c2 = -5.5 + 0.23 * pc2_c2 + rng.normal(0.0, 0.72, n_c2)
    pc3_c2 = -2.2 - 0.34 * pc2_c2 + rng.normal(0.0, 0.92, n_c2)
    # C4: small cluster centered near PC1~0.8, PC2~5.3, stretched along PC3
    pc2_c4 = rng.normal(5.3, 1.15, n_c4)
    pc1_c4 = rng.normal(0.85, 0.78, n_c4)
    pc3_c4 = np.concatenate([rng.uniform(2.5, 5.8, 10), rng.uniform(7.5, 11.4, 6)])
    # C1: tight upper cluster
    pc2_c1 = rng.normal(-0.5, 1.35, n_c1)
    pc1_c1 = rng.normal(9.9, 1.85, n_c1)
    pc3_c1 = rng.normal(-0.5, 1.25, n_c1)

    ax_c1 = fig.add_axes([0.502, 0.732, 0.212, 0.204])
    ax_c2 = fig.add_axes([0.743, 0.732, 0.212, 0.204], sharey=ax_c1)

    kw_sc = dict(s=18, edgecolor="#FFFFFF", linewidth=0.45, zorder=3)
    ax_c1.scatter(pc2_c1, pc1_c1, color=colors["c1"], **kw_sc)
    ax_c1.scatter(pc2_c4, pc1_c4, color=colors["c4"], **kw_sc)
    ax_c1.scatter(pc2_c2, pc1_c2, color=colors["c2"], **kw_sc)

    ax_c1.set_xlim(-8.5, 9.5)
    ax_c1.set_ylim(-12.8, 14.5)
    ax_c1.set_xticks([-5, 0, 5])
    ax_c1.set_yticks([-10, -5, 0, 5, 10, 15])
    ax_c1.set_xlabel("PC2（8% 方差）", fontsize=11.0, labelpad=4)
    ax_c1.set_ylabel("PC1（45% 方差）", fontsize=11.0, labelpad=3)
    ax_c1.tick_params(axis="both", labelsize=9.2, length=3.8, width=0.9)
    ax_c1.spines["top"].set_visible(False)
    ax_c1.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_c1.spines[sp].set_linewidth(1.0)

    # Dashed rectangle enclosing C2 cloud in PC1 vs PC2
    rect_c2 = Rectangle((-7.4, -9.0), 15.6, 10.6, fill=False, linestyle="--",
                        edgecolor="#222222", linewidth=0.9, zorder=4)
    ax_c1.add_patch(rect_c2)

    # Inset horizontal PC2 colorbar directly at the bottom of ax_c1
    ax_pc2_cb = fig.add_axes([0.502, 0.733, 0.212, 0.017])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_pc2_cb.imshow(grad, aspect="auto", cmap=pc2_cmap, origin="lower")
    ax_pc2_cb.set_xticks([])
    ax_pc2_cb.set_yticks([])
    for sp in ax_pc2_cb.spines.values():
        sp.set_linewidth(0.8)
        sp.set_edgecolor("#1A1A1A")

    # Right scatter: PC1 vs PC3
    ax_c2.scatter(pc3_c1, pc1_c1, color=colors["c1"], **kw_sc)
    ax_c2.scatter(pc3_c4, pc1_c4, color=colors["c4"], **kw_sc)
    ax_c2.scatter(pc3_c2, pc1_c2, color=colors["c2"], **kw_sc)
    ax_c2.set_xlim(-6.5, 12.8)
    ax_c2.set_xticks([-5, 0, 5, 10])
    ax_c2.set_xlabel("PC3（5% 方差）", fontsize=11.0, labelpad=4)
    ax_c2.tick_params(axis="x", labelsize=9.2, length=3.8, width=0.9)
    ax_c2.tick_params(axis="y", labelleft=False, length=3.8, width=0.9)
    ax_c2.spines["top"].set_visible(False)
    ax_c2.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_c2.spines[sp].set_linewidth(1.0)

    # Direct bold cluster annotations inside PC1 vs PC3
    ax_c2.text(3.2, 12.2, "C1", color=colors["c1"], fontsize=13.5, fontweight="bold", ha="center", va="center")
    ax_c2.text(9.8, -3.5, "C4", color=colors["c4"], fontsize=13.5, fontweight="bold", ha="center", va="center")
    ax_c2.text(2.4, -8.8, "C2", color=colors["c2"], fontsize=13.5, fontweight="bold", ha="center", va="center")

    # =========================================================================
    # PANEL B: Dendrogram + PC2 strip + Origin strip + Heatmap + Colorbar
    # =========================================================================
    x_hm, w_hm = 0.112, 0.843  # right edge = 0.955
    n_cols = n_c2 + n_c4 + n_c1
    n_rows = 136

    # Dendrogram axis
    ax_den = fig.add_axes([x_hm, 0.586, w_hm, 0.064])
    ax_den.set_xlim(0, n_cols)
    ax_den.axis("off")

    # Subtle vertical dotted lines connecting C1 leaves through PC2 gap down to origin strip
    ax_pc2 = fig.add_axes([x_hm, 0.553, w_hm, 0.027])
    ax_ori = fig.add_axes([x_hm, 0.527, w_hm, 0.020])
    ax_hm = fig.add_axes([x_hm, 0.276, w_hm, 0.247])

    # Build clade feature matrices so Ward linkage yields natural, authentic branching heights
    f_c2 = np.column_stack([pc2_c2 * 0.45, np.linspace(0, 1, n_c2) * 2.5, rng.normal(0, 0.4, (n_c2, 3))])
    f_c4 = np.column_stack([pc3_c4 * 0.35, rng.normal(0, 0.45, (n_c4, 3))])
    f_c1 = np.column_stack([pc1_c1 * 0.25, pc2_c1 * 0.3, rng.normal(0, 0.45, (n_c1, 3))])

    x2, y2 = _draw_clade_dendrogram(ax_den, f_c2, np.arange(0, n_c2) + 0.5, color="#1A1A1A", lw=0.75)
    x4, y4 = _draw_clade_dendrogram(ax_den, f_c4, np.arange(n_c2, n_c2 + n_c4) + 0.5, color="#1A1A1A", lw=0.75)
    x1, y1 = _draw_clade_dendrogram(ax_den, f_c1, np.arange(n_c2 + n_c4, n_cols) + 0.5, color="#1A1A1A", lw=0.75)

    # Normalize join heights neatly on top
    h_24 = max(y2, y4) * 1.18 + 0.6
    h_all = max(h_24, y1) * 1.24 + 0.6
    ax_den.plot([x2, x2], [y2, h_24], color="#1A1A1A", lw=0.85)
    ax_den.plot([x4, x4], [y4, h_24], color="#1A1A1A", lw=0.85)
    ax_den.plot([x2, x4], [h_24, h_24], color="#1A1A1A", lw=0.85)
    x_24 = 0.5 * (x2 + x4)
    ax_den.plot([x_24, x_24], [h_24, h_all], color="#1A1A1A", lw=0.85)
    ax_den.plot([x1, x1], [y1, h_all], color="#1A1A1A", lw=0.85)
    ax_den.plot([x_24, x1], [h_all, h_all], color="#1A1A1A", lw=0.85)
    ax_den.set_ylim(-0.1, h_all * 1.12)

    # Clade labels directly above their crowns (in matching colors)
    ax_den.text(x2 + 18, h_24 * 1.05, "C2", color=colors["c2"], fontsize=13.5, fontweight="bold", ha="center", va="bottom")
    ax_den.text(x4 + 2, h_24 * 1.05, "C4", color=colors["c4"], fontsize=13.5, fontweight="bold", ha="center", va="bottom")
    ax_den.text(x1 + 3, y1 * 1.32, "C1", color=colors["c1"], fontsize=13.5, fontweight="bold", ha="center", va="bottom")

    # PC2 score annotation strip (colored for C2 & C4; dotted white for C1 matching reference)
    pc2_strip_vals = np.concatenate([
        pc2_c2 + rng.normal(0, 0.45, n_c2),
        np.clip(pc2_c4 + rng.normal(0, 0.7, n_c4), 3.0, 8.2),
    ])
    norm_pc2 = Normalize(vmin=-6.5, vmax=7.8)
    pc2_rgba = np.ones((1, n_cols, 4), dtype=float)
    pc2_rgba[0, : n_c2 + n_c4, :] = pc2_cmap(norm_pc2(pc2_strip_vals))
    ax_pc2.imshow(pc2_rgba, aspect="auto", interpolation="nearest", extent=[0, n_cols, 0, 1])
    # Subtle dotted vertical tick matrix inside C1 region of PC2 strip
    for xc in np.arange(n_c2 + n_c4 + 0.5, n_cols, 1.0):
        ax_pc2.plot([xc, xc], [0.05, 0.95], ls=":", lw=0.55, color="#8E8E8E")
    ax_pc2.set_xlim(0, n_cols)
    ax_pc2.set_ylim(0, 1)
    ax_pc2.set_xticks([])
    ax_pc2.set_yticks([])
    for sp in ax_pc2.spines.values():
        sp.set_visible(False)
    fig.text(x_hm - 0.008, 0.566, "PC2 得分", fontsize=10.2, ha="right", va="center", color="#1A1A1A")

    # Origin strip (来源组): 0=区域甲-高, 1=区域甲-低, 2=区域乙
    ori_codes = np.full(n_cols, 2, dtype=int)
    ori_codes[0:12] = 0
    for idx in [15, 22, 43, 44, 45, 51, 56, 70, 85, 86]:
        if idx < n_cols:
            ori_codes[idx] = 1
    from matplotlib.colors import to_rgba
    ori_rgba = np.zeros((1, n_cols, 4), dtype=float)
    pal_ori = [to_rgba(colors["orig_a_hi"]), to_rgba(colors["orig_a_lo"]), to_rgba(colors["orig_b"])]
    for j in range(n_cols):
        ori_rgba[0, j, :] = pal_ori[ori_codes[j]]
    ax_ori.imshow(ori_rgba, aspect="auto", interpolation="nearest", extent=[0, n_cols, 0, 1])
    ax_ori.set_xlim(0, n_cols)
    ax_ori.set_ylim(0, 1)
    ax_ori.set_xticks([])
    ax_ori.set_yticks([])
    for sp in ax_ori.spines.values():
        sp.set_visible(False)
    fig.text(x_hm - 0.008, 0.537, "来源组", fontsize=10.2, fontweight="bold", ha="right", va="center", color="#1A1A1A")
    # Short underline beneath 来源组 matching reference
    fig.lines.append(plt.Line2D([x_hm - 0.056, x_hm - 0.008], [0.526, 0.526],
                                transform=fig.transFigure, color="#1A1A1A", lw=0.9))

    # Origin legend placed cleanly in left margin above colorbar
    leg_ori = [
        Patch(facecolor=colors["orig_a_hi"], edgecolor="#1F1F1F", linewidth=0.65, label="区域甲-高"),
        Patch(facecolor=colors["orig_a_lo"], edgecolor="#1F1F1F", linewidth=0.65, label="区域甲-低"),
        Patch(facecolor=colors["orig_b"], edgecolor="#1F1F1F", linewidth=0.65, label="区域乙"),
    ]
    ax_leg_ori = fig.add_axes([0.006, 0.455, 0.098, 0.068])
    ax_leg_ori.axis("off")
    ax_leg_ori.legend(handles=leg_ori, frameon=False, loc="center left", fontsize=8.8,
                      handlelength=0.95, handleheight=0.95, handletextpad=0.45, labelspacing=0.35)

    # Main heatmap matrix
    hm_mat = _make_structured_heatmap(rng, n_rows, n_c2, n_c4, n_c1, pc2_c2)
    im_hm = ax_hm.imshow(hm_mat, aspect="auto", cmap=hm_cmap, vmin=-3.0, vmax=3.0,
                         interpolation="nearest", origin="upper")
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # Right vertical label for heatmap
    fig.text(0.975, 0.400, "高分异指标响应谱", rotation=-90, ha="center", va="center",
             fontsize=11.0, color="#1A1A1A")

    # Left vertical colorbar (-3 at top to 3 at bottom matching Cell Fig. 2B)
    ax_cb = fig.add_axes([0.080, 0.285, 0.017, 0.162])
    cb_grad = np.linspace(-3.0, 3.0, 256).reshape(-1, 1)
    ax_cb.imshow(cb_grad, aspect="auto", cmap=hm_cmap, vmin=-3.0, vmax=3.0,
                 origin="upper", extent=[0, 1, 3.0, -3.0])
    ax_cb.set_xticks([])
    ax_cb.set_yticks([-3, -2, -1, 0, 1, 2, 3])
    ax_cb.tick_params(axis="y", labelsize=8.8, length=3.0, width=0.8, pad=2.5)
    for sp in ax_cb.spines.values():
        sp.set_linewidth(0.9)
        sp.set_edgecolor("#1A1A1A")
    fig.text(0.032, 0.366, "$\\log_2$ 变化量（相对均值）", rotation=90, ha="center", va="center",
             fontsize=10.2, color="#1A1A1A")

    # =========================================================================
    # PANEL D: Left interpretive schematic + 4 square 2D bin heatmaps
    # =========================================================================
    ax_sch = fig.add_axes([0.042, 0.032, 0.195, 0.165])
    ax_sch.set_xlim(0, 1)
    ax_sch.set_ylim(0, 1)
    ax_sch.axis("off")

    ax_sch.plot([0.22, 0.80], [0.22, 0.80], ls="--", color=colors["diag_red"], lw=2.3, dashes=(3.5, 2.5))
    arr_sch = FancyArrowPatch((0.64, 0.36), (0.37, 0.63), arrowstyle="-|>", mutation_scale=15,
                              color=colors["diag_red"], lw=2.3)
    ax_sch.add_patch(arr_sch)
    ax_sch.text(0.28, 0.80, "相近样本的\n响应差异更大", color=colors["diag_red"],
                fontsize=9.6, ha="center", va="center", linespacing=1.28)
    ax_sch.text(0.73, 0.19, "远距样本的\n响应更趋相似", color=colors["diag_red"],
                fontsize=9.6, ha="center", va="center", linespacing=1.28)

    d_specs = [
        ("all", "全样本树\n$R^2$=0.89"),
        ("c1", "簇群 1\n$R^2$=0.41"),
        ("c2", "簇群 2\n$R^2$=0.17"),
        ("c4", "簇群 4\n$R^2$=0.55"),
    ]
    w_d = 0.144
    gap_d = 0.019
    h_d = w_d * 1.062  # exact square in figure inches (figsize 10.62 x 10.0)
    x0_d = 0.322
    y0_d = 0.060

    for i, (mode, title) in enumerate(d_specs):
        ax_d = fig.add_axes([x0_d + i * (w_d + gap_d), y0_d, w_d, h_d])
        grid = _populate_d_grid(rng, mode)
        ax_d.imshow(grid, origin="lower", extent=[0, 100, 0, 100], cmap=d_cmap,
                    vmin=0.0, vmax=1.0, interpolation="nearest", aspect="equal")
        ax_d.plot([0, 100], [0, 100], ls="--", color=colors["diag_red"], lw=1.05, dashes=(3.2, 2.2))
        ax_d.set_xlim(0, 100)
        ax_d.set_ylim(0, 100)
        ax_d.set_xticks([0, 50, 100])
        ax_d.set_yticks([0, 50, 100])
        ax_d.set_title(title, fontsize=10.5, pad=6, linespacing=1.18, color="#1A1A1A")
        ax_d.tick_params(axis="x", labelsize=9.2, length=3.5, width=0.9)
        if i == 0:
            ax_d.tick_params(axis="y", labelsize=9.2, length=3.5, width=0.9)
            ax_d.set_ylabel("响应距离\n（% 最大值）", fontsize=10.8, labelpad=6, linespacing=1.2)
        else:
            ax_d.tick_params(axis="y", labelleft=False, length=3.5, width=0.9)
        for sp in ax_d.spines.values():
            sp.set_linewidth(1.0)
            sp.set_edgecolor("#1A1A1A")

    # Shared x-axis label centered beneath the 4 square subplots
    fig.text(x0_d + 2 * w_d + 1.5 * gap_d, 0.018, "结构距离（% 最大值）",
             ha="center", va="center", fontsize=11.0, color="#1A1A1A")

    # =========================================================================
    # Panel letters A, B, C, D
    # =========================================================================
    fig.text(0.014, 0.962, "A", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#1A1A1A")
    fig.text(0.448, 0.962, "C", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#1A1A1A")
    fig.text(0.014, 0.654, "B", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#1A1A1A")
    fig.text(0.014, 0.212, "D", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#1A1A1A")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00417.png"))
    build_figure(out_path)
