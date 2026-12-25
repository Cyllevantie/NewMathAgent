import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Rectangle
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_discrete_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap_override = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_discrete_override:
        pal = get_palette("auto")
        # Keep 4 distinct cluster colors from overridden palette
        eco_colors = [pal[i % len(pal)] for i in range(4)]
        bracket_colors = eco_colors
        strip_blue = pal[4 % len(pal)]
        strip_gray = "#E8E8EC"
    else:
        eco_colors = ["#F2C136", "#CF6D60", "#5980A7", "#B4D56C"]
        bracket_colors = ["#E8BE24", "#C95244", "#4A7BB5", "#8EC141"]
        strip_blue = "#A5B9DA"
        strip_gray = "#E5E5E5"

    if has_cmap_override:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
    else:
        cmap = LinearSegmentedColormap.from_list(
            "ref_diverging",
            [
                (0.00, "#333FB8"),
                (0.16, "#4D63DC"),
                (0.32, "#97AFF7"),
                (0.42, "#CDD9FC"),
                (0.50, "#F6F7FC"),
                (0.58, "#FCEEEE"),
                (0.70, "#DC6B57"),
                (0.85, "#A32D26"),
                (1.00, "#4F0A0D"),
            ],
            N=256,
        )

    return eco_colors, bracket_colors, strip_blue, strip_gray, cmap


def _build_synthetic_matrix(seed=407):
    """Build a 20 x 280 structured z-score matrix mimicking the reference heatmap.

    Row order (top to bottom) corresponds to 10 matched pairs (blue / gray strip):
      C-IV (rows 0..9):   H09, H02, H08, H03, H10
      C-III (rows 10..13): H07, H01
      C-II (rows 14..15):  H04
      C-I (rows 16..19):   H05, H06
    Column blocks match the reference proportions:
      C-I: 13.9%, C-II: 21.4%, C-III: 35.5%, C-IV: 29.2%
    """
    rng = np.random.default_rng(seed)
    n_cols = 280
    c1_end = int(round(0.139 * n_cols))   # 39
    c2_end = int(round(0.353 * n_cols))   # 99
    c3_end = int(round(0.708 * n_cols))   # 198
    col_bounds = [0, c1_end, c2_end, c3_end, n_cols]

    # Base very soft icy-white background matching the reference Cell heatmap
    mat = rng.normal(loc=-0.10, scale=0.14, size=(20, n_cols))

    # Column-level shared sparse vertical spikes (replicates thin crisp vertical red streaks)
    def add_sparse_spikes(rows, c_start, c_end, prob, amp_low, amp_high, pair_corr=0.62):
        width = c_end - c_start
        for r_idx in range(0, len(rows), 2):
            r_a = rows[r_idx]
            r_b = rows[r_idx + 1]
            mask_a = rng.random(width) < prob
            vals_a = rng.uniform(amp_low, amp_high, size=width)
            mat[r_a, c_start:c_end] += mask_a * vals_a
            # Correlated spike in matched row b
            keep = mask_a & (rng.random(width) < pair_corr)
            extra = rng.random(width) < (prob * 0.30)
            vals_b = vals_a * rng.uniform(0.70, 1.05, size=width)
            mat[r_b, c_start:c_end] += keep * vals_b + extra * rng.uniform(amp_low * 0.80, amp_high * 0.90, size=width)

    # Subtle cool row-band modulation matching reference pastel blues
    # 1. C-IV (rows 0..9: H09, H02, H08, H03, H10)
    mat[0:4, col_bounds[0]:col_bounds[3]] -= 0.14  # H09, H02 soft pale blue
    shared_c2 = (rng.random(col_bounds[2] - col_bounds[1]) < 0.11)
    shared_c2_vals = rng.uniform(0.75, 1.70, size=shared_c2.sum())
    for r in [0, 1, 2, 3]:
        mat[r, col_bounds[1]:col_bounds[2]][shared_c2] += shared_c2_vals * rng.uniform(0.55, 1.05, size=shared_c2.sum())
    add_sparse_spikes([0, 1, 2, 3], col_bounds[3], col_bounds[4], prob=0.18, amp_low=0.60, amp_high=1.65, pair_corr=0.65)

    # H08: cooler pale blue in C-I..C-III, moderate crisp red spikes in C-IV
    mat[4:6, col_bounds[0]:col_bounds[3]] -= 0.24
    add_sparse_spikes([4, 5], col_bounds[3], col_bounds[4], prob=0.26, amp_low=0.60, amp_high=1.55, pair_corr=0.70)
    mat[4:6, col_bounds[3] + 28:col_bounds[4]] += rng.uniform(0.0, 0.24, size=(2, col_bounds[4] - col_bounds[3] - 28))

    # H03: airy off-white across C-I..C-III, sparse spikes in C-I..C-II & C-IV
    mat[6:8, col_bounds[0]:col_bounds[3]] += 0.04
    add_sparse_spikes([6, 7], col_bounds[0], col_bounds[2], prob=0.055, amp_low=0.70, amp_high=1.55, pair_corr=0.52)
    add_sparse_spikes([6, 7], col_bounds[3], col_bounds[4], prob=0.20, amp_low=0.65, amp_high=1.70, pair_corr=0.60)

    # H10: pale blue in C-I..C-III, denser crisp red spikes in C-IV (stronger near right)
    mat[8:10, col_bounds[0]:col_bounds[3]] -= 0.22
    add_sparse_spikes([8, 9], col_bounds[3], col_bounds[4], prob=0.29, amp_low=0.70, amp_high=1.80, pair_corr=0.72)
    ramp = np.linspace(0.0, 0.28, col_bounds[4] - col_bounds[3])
    mat[9, col_bounds[3]:col_bounds[4]] += ramp

    # 2. C-III (rows 10..13: H07, H01)
    mat[10:12, col_bounds[0]:col_bounds[2]] -= 0.28  # H07 distinctly soft blue in C-I..C-II
    mat[10:12, col_bounds[3]:col_bounds[4]] -= 0.14
    add_sparse_spikes([10, 11], col_bounds[2], col_bounds[3], prob=0.26, amp_low=0.62, amp_high=1.55, pair_corr=0.66)

    # H01: warm airy white in C-I..C-II, strong coral/brick cluster in right half of C-III, blue in C-IV
    mat[12:14, col_bounds[0]:col_bounds[2]] += 0.08
    add_sparse_spikes([12, 13], col_bounds[0], col_bounds[2], prob=0.10, amp_low=0.48, amp_high=1.10, pair_corr=0.58)
    add_sparse_spikes([12, 13], col_bounds[2], col_bounds[3], prob=0.30, amp_low=0.65, amp_high=1.65, pair_corr=0.70)
    c3_w = col_bounds[3] - col_bounds[2]
    mat[12:14, col_bounds[2] + int(c3_w * 0.55):col_bounds[3]] += 0.28
    mat[12:14, col_bounds[3]:col_bounds[4]] -= 0.22

    # 3. C-II (rows 14..15: H04)
    mat[14:16, col_bounds[2]:col_bounds[4]] -= 0.16
    add_sparse_spikes([14, 15], col_bounds[0], col_bounds[1], prob=0.14, amp_low=0.60, amp_high=1.40, pair_corr=0.60)
    add_sparse_spikes([14, 15], col_bounds[1], col_bounds[2], prob=0.33, amp_low=0.65, amp_high=1.65, pair_corr=0.70)

    # 4. C-I (rows 16..19: H05, H06)
    mat[16:20, col_bounds[1]:col_bounds[4]] -= 0.11
    # H05: strong red cluster on left half of C-I
    add_sparse_spikes([16, 17], col_bounds[0], col_bounds[0] + 18, prob=0.68, amp_low=0.85, amp_high=1.95, pair_corr=0.78)
    add_sparse_spikes([16, 17], col_bounds[0] + 18, col_bounds[1], prob=0.22, amp_low=0.55, amp_high=1.40, pair_corr=0.62)
    # H06: strong left C-I + sparse vertical streaks extending into C-II
    add_sparse_spikes([18, 19], col_bounds[0], col_bounds[0] + 22, prob=0.48, amp_low=0.80, amp_high=1.85, pair_corr=0.75)
    add_sparse_spikes([18, 19], col_bounds[0] + 22, col_bounds[2], prob=0.11, amp_low=0.60, amp_high=1.65, pair_corr=0.60)

    # Occasional subtle full-width background noise spikes
    for r in range(20):
        idx = rng.random(n_cols) < 0.015
        mat[r, idx] += rng.uniform(0.60, 1.45, size=idx.sum())

    # Mild vertical column band coherence (subtle block-smooth pale stripes)
    col_bias = rng.normal(0.0, 0.09, size=n_cols)
    mat += col_bias[None, :]

    # Keep values well inside the colorbar dynamic range so spikes look brick-red rather than black-maroon
    mat = np.clip(mat, -1.55, 2.05)
    return mat, col_bounds


def _build_exact_dendrogram_linkage():
    """Construct a valid scipy hierarchical linkage matrix matching the reference tree order.

    Leaves 0..19 correspond to rows 0..19 (top-to-bottom in plot, so reversed inside dendrogram).
    Tree matches the 10 paired rows and 4-level nested grouping seen on the left of the reference.
    """
    # Build synthetic feature vectors engineered purely to produce the exact cluster topology
    # when clustered with scipy ward linkage, while displaying the full 20-row matrix.
    # Actually we can directly define the 19 merges of Z (4 columns: idx1, idx2, dist, count).
    # Leaf indices: 0=H05_b ... wait: dendrogram(orientation='left') draws leaf 0 at BOTTOM.
    # So bottom-to-top rows are:
    # 0,1 = H06 | 2,3 = H05 | 4,5 = H04 | 6,7 = H01 | 8,9 = H07
    # 10,11 = H10 | 12,13 = H03 | 14,15 = H08 | 16,17 = H02 | 18,19 = H09
    merges = [
        # 10 matched pairs (indices 20..29)
        (0, 1, 0.90, 2),    # 20: H06
        (2, 3, 0.90, 2),    # 21: H05
        (4, 5, 0.90, 2),    # 22: H04
        (6, 7, 0.90, 2),    # 23: H01
        (8, 9, 0.90, 2),    # 24: H07
        (10, 11, 0.90, 2),  # 25: H10
        (12, 13, 0.90, 2),  # 26: H03
        (14, 15, 0.90, 2),  # 27: H08
        (16, 17, 0.90, 2),  # 28: H02
        (18, 19, 0.90, 2),  # 29: H09
        # Higher-order merges matching exact left-side tree in reference (indices 30..38)
        (20, 21, 1.38, 4),  # 30: (H06, H05)
        (28, 29, 1.44, 4),  # 31: (H02, H09)
        (26, 27, 1.50, 4),  # 32: (H03, H08)
        (24, 25, 1.56, 4),  # 33: (H07, H10)
        (22, 30, 1.72, 6),  # 34: (H04, (H06, H05))
        (32, 31, 1.82, 8),  # 35: ((H03, H08), (H02, H09))
        (23, 34, 2.02, 8),  # 36: (H01, (H04, H06, H05))
        (33, 35, 2.18, 12), # 37: ((H07, H10), (H03, H08, H02, H09))
        (36, 37, 2.48, 20), # 38: root
    ]
    return np.array(merges, dtype=float)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    eco_colors, bracket_colors, strip_blue, strip_gray, cmap = _resolve_colors()
    mat, col_bounds = _build_synthetic_matrix(seed=407)
    n_rows, n_cols = mat.shape

    # Reference aspect ratio: 1032 x 886 (ar = 1.1648)
    fig = plt.figure(figsize=(10.32, 8.86), facecolor="#FFFFFF")

    # Exact normalized coordinates matching reference layout
    hm_left, hm_bottom, hm_w, hm_h = 0.1647, 0.0576, 0.6570, 0.7731

    # 1. Main Heatmap
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_w, hm_h])
    im = ax_hm.imshow(
        mat,
        aspect="auto",
        interpolation="nearest",
        cmap=cmap,
        vmin=-2.05,
        vmax=2.15,
        extent=[0, n_cols, n_rows, 0],
    )
    ax_hm.set_xlim(0, n_cols)
    ax_hm.set_ylim(n_rows, 0)
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(1.0)

    # Diagonal highlight boxes matching exact 4-ecotype blocks
    # C-IV: cols 3..4, rows 0..10 | C-III: cols 2..3, rows 10..14
    # C-II: cols 1..2, rows 14..16 | C-I: cols 0..1, rows 16..20
    diag_boxes = [
        (col_bounds[3], 0, col_bounds[4] - col_bounds[3], 10),
        (col_bounds[2], 10, col_bounds[3] - col_bounds[2], 4),
        (col_bounds[1], 14, col_bounds[2] - col_bounds[1], 2),
        (col_bounds[0], 16, col_bounds[1] - col_bounds[0], 4),
    ]
    # Subtle partial vertical dividers matching reference boundaries
    ax_hm.plot([col_bounds[1], col_bounds[1]], [14, 20], color="#2B2B2B", linewidth=0.95, zorder=4)
    ax_hm.plot([col_bounds[2], col_bounds[2]], [10, 20], color="#2B2B2B", linewidth=0.85, zorder=4)
    ax_hm.plot([col_bounds[3], col_bounds[3]], [0, 14], color="#2B2B2B", linewidth=0.95, zorder=4)

    for bx, by, bw, bh in diag_boxes:
        rect = Rectangle(
            (bx, by), bw, bh,
            facecolor="none", edgecolor="#1A1A1A", linewidth=1.15, zorder=5,
            clip_on=True,
        )
        ax_hm.add_patch(rect)

    # 2. Left Annotation Strip (20 alternating blue/gray blocks)
    strip_w = 0.0155
    strip_left = hm_left - 0.0077 - strip_w
    ax_strip = fig.add_axes([strip_left, hm_bottom, strip_w, hm_h])
    ax_strip.set_xlim(0, 1)
    ax_strip.set_ylim(n_rows, 0)
    ax_strip.set_xticks([])
    ax_strip.set_yticks([])
    for r in range(n_rows):
        color = strip_blue if (r % 2 == 0) else strip_gray
        ax_strip.add_patch(
            Rectangle((0, r), 1, 1, facecolor=color, edgecolor="none")
        )
    for sp in ax_strip.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.95)

    # 3. Left Dendrogram
    dend_w = 0.0600
    dend_left = strip_left - 0.0025 - dend_w
    ax_dend = fig.add_axes([dend_left, hm_bottom, dend_w, hm_h])
    Z = _build_exact_dendrogram_linkage()
    dendrogram(
        Z,
        orientation="left",
        ax=ax_dend,
        no_labels=True,
        color_threshold=0,
        above_threshold_color="#1A1A1A",
        link_color_func=lambda k: "#1A1A1A",
    )
    # Match exact vertical range (20 leaves sit at 5, 15, ..., 195)
    ax_dend.set_ylim(0, n_rows * 10)
    ax_dend.set_xlim(2.62, 0.0)
    ax_dend.axis("off")
    for line in ax_dend.collections:
        line.set_linewidth(1.05)

    # 4. Top Group Annotation Bar + Diagonal Ribbons + Ecotype Bar
    top_bottom = hm_bottom + hm_h + 0.0124
    top_h = 0.0801
    ax_top = fig.add_axes([hm_left, top_bottom, hm_w, top_h])
    ax_top.set_xlim(0, 1)
    ax_top.set_ylim(0, 1)
    ax_top.axis("off")

    top_edges = [0.0, 0.2596, 0.4558, 0.7301, 1.0]
    bot_edges = [b / n_cols for b in col_bounds]
    top_labels = ["高响应态", "阻尼过渡", "核心聚集", "协同活跃"]
    bot_labels = ["C-I", "C-II", "C-III", "C-IV"]

    y_bot0, y_bot1 = 0.02, 0.40
    y_top0, y_top1 = 0.62, 0.99

    # Draw semi-transparent trapezoid ribbons connecting top and bottom bars
    for i in range(4):
        tx0, tx1 = top_edges[i], top_edges[i + 1]
        bx0, bx1 = bot_edges[i], bot_edges[i + 1]
        poly = Polygon(
            [(tx0, y_top0), (tx1, y_top0), (bx1, y_bot1), (bx0, y_bot1)],
            closed=True, facecolor=eco_colors[i], alpha=0.62, edgecolor="none", zorder=1,
        )
        ax_top.add_patch(poly)

    # Draw bottom proportional-width boxes (C-I .. C-IV)
    for i in range(4):
        bx0, bx1 = bot_edges[i], bot_edges[i + 1]
        rect = Rectangle(
            (bx0, y_bot0), bx1 - bx0, y_bot1 - y_bot0,
            facecolor=eco_colors[i], edgecolor="#222222", linewidth=1.05, zorder=2,
        )
        ax_top.add_patch(rect)
        ax_top.text(
            0.5 * (bx0 + bx1), 0.5 * (y_bot0 + y_bot1) - 0.01,
            bot_labels[i],
            ha="center", va="center", fontsize=11.5, fontweight="normal", color="#111111", zorder=3,
        )

    # Draw top state boxes
    for i in range(4):
        tx0, tx1 = top_edges[i], top_edges[i + 1]
        rect = Rectangle(
            (tx0, y_top0), tx1 - tx0, y_top1 - y_top0,
            facecolor=eco_colors[i], edgecolor="#222222", linewidth=1.05, zorder=2,
        )
        ax_top.add_patch(rect)
        ax_top.text(
            0.5 * (tx0 + tx1), 0.5 * (y_top0 + y_top1) - 0.01,
            top_labels[i],
            ha="center", va="center", fontsize=11.5, fontweight="bold", color="#111111", zorder=3,
        )

    # Label left of lower bar (matches "Ecotypes")
    fig.text(
        hm_left - 0.010, top_bottom + 0.21 * top_h,
        "模态簇群",
        ha="right", va="center", fontsize=12.0, fontweight="bold", style="italic", color="#111111",
    )

    # 5. Right-side Colored Group Brackets & Row Labels
    brk_left = hm_left + hm_w + 0.004
    brk_w = 0.072
    ax_brk = fig.add_axes([brk_left, hm_bottom, brk_w, hm_h])
    ax_brk.set_xlim(0, 1)
    ax_brk.set_ylim(n_rows, 0)
    ax_brk.axis("off")

    groups = [
        # (start_row, end_row, color_idx, labels_in_pairs)
        (0.16, 9.84, 3, [(1.0, "H09"), (3.0, "H02"), (5.0, "H08"), (7.0, "H03"), (9.0, "H10")]),
        (10.16, 13.84, 2, [(11.0, "H07"), (13.0, "H01")]),
        (14.16, 15.84, 1, [(15.0, "H04")]),
        (16.16, 19.84, 0, [(17.0, "H05"), (19.0, "H06")]),
    ]
    for r0, r1, c_idx, lbls in groups:
        gc = bracket_colors[c_idx]
        x_bar = 0.11
        tick_len = 0.07
        ax_brk.plot([x_bar, x_bar], [r0, r1], color=gc, linewidth=2.0, solid_capstyle="butt")
        ax_brk.plot([x_bar - tick_len, x_bar + 0.01], [r0, r0], color=gc, linewidth=1.8, solid_capstyle="butt")
        ax_brk.plot([x_bar - tick_len, x_bar + 0.01], [r1, r1], color=gc, linewidth=1.8, solid_capstyle="butt")
        for ry, text in lbls:
            ax_brk.text(
                0.26, ry, text,
                ha="left", va="center", fontsize=11.0, fontweight="normal", color=gc,
            )

    # 6. Right-side Colorbar ("Z 分数" / "高" / "低")
    cb_left, cb_bottom, cb_w, cb_h = 0.900, 0.386, 0.020, 0.136
    ax_cb = fig.add_axes([cb_left, cb_bottom, cb_w, cb_h])
    cb = plt.colorbar(im, cax=ax_cb)
    cb.set_ticks([])
    for sp in ax_cb.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.95)

    fig.text(
        cb_left + cb_w * 0.65, cb_bottom + cb_h + 0.014,
        "Z 分数", ha="center", va="bottom", fontsize=11.5, fontweight="normal", color="#111111",
    )
    fig.text(
        cb_left + cb_w + 0.008, cb_bottom + cb_h - 0.002,
        "高", ha="left", va="top", fontsize=10.5, color="#222222",
    )
    fig.text(
        cb_left + cb_w + 0.008, cb_bottom + 0.002,
        "低", ha="left", va="bottom", fontsize=10.5, color="#222222",
    )

    # 7. Panel Label "F"
    fig.text(
        0.048, 0.908, "F",
        ha="left", va="center", fontsize=34, fontweight="bold", color="#000000",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
