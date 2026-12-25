import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.colorbar import ColorbarBase
import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return heatmap colormap and 9 cluster colors (indexed bottom=0 to top=8)."""
    # Default reference colors sampled from lib1_12842_p03.png
    # Order matches visual top-to-bottom strip? No, stored as cluster ID 1..9
    # Legend from bottom (1) to top (9):
    default_cluster_map = {
        1: "#B3DECD",  # mint green (largest middle-lower block)
        2: "#E4EFC7",  # pale olive/lime (bottom block)
        3: "#EFEFEF",  # light neutral gray (above mint)
        4: "#E0CDE3",  # lavender (upper-mid)
        5: "#F9DAEA",  # soft pink (near top)
        6: "#F49899",  # salmon pink (topmost block)
        7: "#B1C7DF",  # light slate blue (above bottom olive)
        8: "#3B81B5",  # deep steel blue (thin stripe above gray)
        9: "#FED9A5",  # peach (thin stripe above light slate blue)
    }

    # Exact ColorBrewer PuOr diverging stops matching reference colorbar (-6 to +6)
    default_cmap = LinearSegmentedColormap.from_list(
        "ref_puor",
        [
            (0.00, "#542788"),
            (0.16, "#8073AC"),
            (0.32, "#B2ABD2"),
            (0.42, "#D8DAEB"),
            (0.50, "#F7F7F7"),
            (0.58, "#FEE0B6"),
            (0.70, "#FDB863"),
            (0.84, "#D97B23"),
            (1.00, "#994613"),
        ],
    )

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = default_cmap

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if pal is None or len(pal) == 0:
            pal = [default_cluster_map[k] for k in range(1, 10)]
        cluster_map = {k: pal[(k - 1) % len(pal)] for k in range(1, 10)}
    else:
        cluster_map = default_cluster_map

    return cmap, cluster_map


def _build_synthetic_data(seed=20250401):
    """Synthesize a realistic 380 x 12 multi-timepoint ratio matrix with genuine Ward clustering."""
    rng = np.random.default_rng(seed)

    # Top-to-bottom visual order of the 9 clusters and row counts (total = 380)
    # Matches exact vertical proportions of the reference heatmap strip
    layout_spec = [
        # (cluster_id, n_rows, group_mean_12, row_sd, clade_offset)
        (6, 14, [2.7, 2.9, 3.2, 2.8, 3.1, 3.4, 2.2, 2.5, 2.8, 2.6, 3.0, 3.3], 0.50, 26.0),
        (5, 36, [0.75, 0.95, 1.15, 0.70, 0.90, 1.25, 0.55, 0.75, 0.95, 0.70, 1.05, 1.20], 0.75, 20.5),
        (4, 28, [1.05, 1.40, 1.75, 1.15, 1.65, 2.00, 0.80, 1.15, 1.55, 1.05, 1.75, 2.15], 0.62, 15.8),
        (8, 3,  [0.05, -0.25, -0.55, 0.0, -0.4, -0.75, -0.15, -0.35, -0.65, -0.1, -0.5, -0.85], 0.25, 8.6),
        (3, 36, [-0.05, 0.0, -0.10, 0.05, -0.05, -0.15, -0.10, -0.20, -0.30, -0.20, -0.35, -0.45], 0.42, 5.2),
        (1, 174, [-0.25, -0.45, -0.80, -0.30, -0.52, -0.88, -0.32, -0.55, -0.95, -0.42, -0.88, -1.18], 0.40, 0.0),
        (9, 3,  [-0.1, -0.85, -1.75, -0.2, -0.95, -1.9, -0.1, -0.8, -1.8, -0.35, -1.7, -2.1], 0.22, -9.2),
        (7, 24, [-0.15, -1.05, -2.10, -0.20, -1.00, -2.05, -0.05, -0.95, -2.00, -0.35, -1.85, -2.30], 0.36, -13.5),
        (2, 62, [-0.30, -1.08, -1.98, -0.32, -1.05, -1.88, -0.25, -0.98, -1.82, -0.62, -1.82, -2.22], 0.42, -19.0),
    ]

    data_rows = []
    cluster_ids = []
    clade_coords = []

    for cid, n_rows, mean_vec, row_sd, clade_val in layout_spec:
        mean_arr = np.asarray(mean_vec, dtype=float)
        # Correlated row-level baseline + mild timepoint/fraction variations
        row_shift = rng.normal(0.0, row_sd, size=(n_rows, 1))
        col_noise = rng.normal(0.0, 0.32, size=(n_rows, 12))

        if cid == 1:
            # Subtle top-to-bottom cooling gradient inside the large mint cluster
            grad = np.linspace(0.32, -0.55, n_rows)[:, None]
            # Slight sub-band around the upper-middle of cluster 1 with faint warm tint
            warm_band = np.zeros((n_rows, 12))
            warm_band[55:76, 0:6] += 0.22
            warm_band[105:125, 0:2] += 0.18
            # Slightly stronger cool streak around rows 88..102 in high fractions
            cool_band = np.zeros((n_rows, 12))
            cool_band[88:102, 1:3] -= 0.55
            cool_band[88:102, 4:6] -= 0.55
            cool_band[88:102, 7:9] -= 0.30
            cool_band[88:102, 10:12] -= 0.42
            block = mean_arr + grad + 0.58 * row_shift + 0.80 * col_noise + warm_band + cool_band
            clade_y = clade_val + np.linspace(1.6, -1.6, n_rows)
        elif cid == 5:
            # Classic striped warm intensity variation with pale cream gaps
            stripe = rng.uniform(-1.05, 1.05, size=(n_rows, 1))
            block = mean_arr + stripe + 0.52 * col_noise
            clade_y = clade_val + np.linspace(0.9, -0.9, n_rows)
        elif cid == 4:
            # Distinct warm wave with pale stripes matching Dev Cell pattern
            wave = np.sin(np.linspace(0, 3.5 * np.pi, n_rows))[:, None] * 0.55
            stripe = rng.uniform(-0.45, 0.55, size=(n_rows, 1))
            block = mean_arr + 0.55 * row_shift + wave + stripe + 0.65 * col_noise
            clade_y = clade_val + np.linspace(0.8, -0.8, n_rows)
        elif cid == 2:
            # Bottom pale-olive cluster: slightly cooler near bottom and distinct LMW/HMW stripes
            grad = np.linspace(0.22, -0.50, n_rows)[:, None]
            col6_tint = np.zeros((n_rows, 12))
            col6_tint[:18, 6] += 0.38
            block = mean_arr + grad + 0.50 * row_shift + 0.80 * col_noise + col6_tint
            clade_y = clade_val + np.linspace(1.2, -1.2, n_rows)
        elif cid == 7:
            # Strong vertical column striping in lower light-slate-blue cluster
            col6_tint = np.zeros((n_rows, 12))
            col6_tint[:12, 6] += 0.45
            block = mean_arr + 0.45 * row_shift + 0.72 * col_noise + col6_tint
            clade_y = clade_val + np.linspace(0.6, -0.6, n_rows)
        elif cid == 3:
            # Very light gray cluster: mostly near 0 with a couple pale warm sub-bands
            sub = np.zeros((n_rows, 12))
            sub[16:23, 0:6] += 0.55
            sub[16:23, 6:10] += 0.22
            block = mean_arr + 0.55 * row_shift + 0.75 * col_noise + sub
            clade_y = clade_val + np.linspace(0.8, -0.8, n_rows)
        else:
            block = mean_arr + 0.65 * row_shift + 0.65 * col_noise
            clade_y = clade_val + np.linspace(0.3, -0.3, n_rows)

        data_rows.append(block)
        cluster_ids.extend([cid] * n_rows)
        clade_coords.extend(clade_y.tolist())

    X = np.vstack(data_rows)
    cluster_ids = np.asarray(cluster_ids, dtype=int)
    clade_coords = np.asarray(clade_coords, dtype=float)

    # Mild soft clipping to stay realistic within [-6, 6]
    X = np.clip(X, -5.8, 5.8)

    # Perform real Ward hierarchical clustering combining expression profile + clade hierarchy
    # so the dendrogram topology cleanly forms the exact upper 20% vs lower 80% super-branches
    # and the lower 56% vs 24% sub-branches, while keeping organic leaf clustering within blocks.
    X_cluster = np.column_stack([
        X * 0.72,
        rng.normal(0.0, 0.35, size=(X.shape[0], 4)),
        clade_coords * 0.58,
    ])
    Z = linkage(X_cluster, method="ward")

    # Recursively reorder children at each merge so leaves follow top-to-bottom reference order
    # (in matplotlib dendrogram(orientation='left'), higher leaf index is plotted at the top)
    n = X.shape[0]
    order_key = -np.arange(n, dtype=float)  # top rows get higher values -> plotted higher

    def _branch_mean(node_id):
        if node_id < n:
            return order_key[node_id]
        left = int(Z[node_id - n, 0])
        right = int(Z[node_id - n, 1])
        return 0.5 * (_branch_mean(left) + _branch_mean(right))

    # Build ordered Z copy by ensuring child with higher mean key is placed as right child
    # so orientation='left' places higher-key (top) clades toward the top of the y-axis.
    Z_ord = Z.copy()
    means = np.zeros(2 * n - 1)
    counts = np.zeros(2 * n - 1)
    for i in range(n):
        means[i] = order_key[i]
        counts[i] = 1.0
    for k in range(n - 1):
        a = int(Z_ord[k, 0])
        b = int(Z_ord[k, 1])
        if means[a] > means[b]:
            Z_ord[k, 0] = b
            Z_ord[k, 1] = a
        tot = counts[a] + counts[b]
        counts[n + k] = tot
        means[n + k] = (means[a] * counts[a] + means[b] * counts[b]) / tot

    return X, cluster_ids, Z_ord


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, cluster_map = _resolve_colors()
    X, cluster_ids, Z = _build_synthetic_data()

    # Figure aspect ratio matched tightly to reference 1632x1509 (ar=1.0815)
    fig = plt.figure(figsize=(8.10, 7.49), facecolor="#FFFFFF")

    # Axes geometry tuned to reference layout proportions
    hm_left, hm_bottom, hm_w, hm_h = 0.256, 0.044, 0.520, 0.770
    strip_left, strip_w = 0.217, 0.030
    dend_left, dend_w = 0.064, 0.150

    ax_dend = fig.add_axes([dend_left, hm_bottom, dend_w, hm_h])
    ax_strip = fig.add_axes([strip_left, hm_bottom, strip_w, hm_h])
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_w, hm_h])

    # 1. Dendrogram (left orientation, thin dark neutral lines matching Dev Cell style)
    dend_res = dendrogram(
        Z,
        ax=ax_dend,
        orientation="left",
        no_labels=True,
        color_threshold=0,
        above_threshold_color="#262626",
        link_color_func=lambda k: "#262626",
    )
    for coll in ax_dend.collections:
        coll.set_linewidth(0.55)
        coll.set_color("#1C1C1C")
    ax_dend.set_ylim(0, len(X) * 10)
    # Use slight non-linear x feel: root cleanly visible near left edge, dense branching near strip
    xmax_d = ax_dend.get_xlim()[0]
    ax_dend.set_xlim(xmax_d * 1.015, 0)
    for sp in ax_dend.spines.values():
        sp.set_visible(False)
    ax_dend.set_xticks([])
    ax_dend.set_yticks([])
    ax_dend.patch.set_alpha(0.0)

    # Reorder rows to exact dendrogram leaf order (leaf 0 is bottom in origin='lower')
    leaves = np.asarray(dend_res["leaves"], dtype=int)
    X_ord = X[leaves]
    cids_ord = cluster_ids[leaves]

    # 2. Cluster annotation strip (9 colored clusters aligned row-for-row with heatmap)
    strip_rgb = np.zeros((len(cids_ord), 1, 3), dtype=float)
    for i, cid in enumerate(cids_ord):
        hx = cluster_map[int(cid)].lstrip("#")
        strip_rgb[i, 0, :] = [int(hx[j:j + 2], 16) / 255.0 for j in (0, 2, 4)]

    ax_strip.imshow(
        strip_rgb,
        origin="lower",
        aspect="auto",
        interpolation="nearest",
        extent=[0, 1, 0, len(X_ord)],
    )
    ax_strip.set_xticks([])
    ax_strip.set_yticks([])
    for sp in ax_strip.spines.values():
        sp.set_visible(False)

    # 3. Main multi-timepoint heatmap
    norm = Normalize(vmin=-6.0, vmax=6.0)
    ax_hm.imshow(
        X_ord,
        origin="lower",
        aspect="auto",
        cmap=cmap,
        norm=norm,
        interpolation="nearest",
        extent=[0, 12, 0, len(X_ord)],
    )
    ax_hm.set_xlim(0, 12)
    ax_hm.set_ylim(0, len(X_ord))
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # Top rotated sub-column labels & timepoint group bars (localized & de-biologized)
    time_labels = ["2 小时", "4 小时", "6 小时", "10 小时"]
    sub_labels = ["基础", "低阶", "高阶"]

    for g_idx, t_lbl in enumerate(time_labels):
        for s_idx, s_lbl in enumerate(sub_labels):
            col_x = g_idx * 3 + s_idx + 0.5
            ax_hm.text(
                col_x,
                1.015,
                s_lbl,
                transform=ax_hm.get_xaxis_transform(),
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=13.2,
                color="#141414",
                fontweight="normal",
            )
        # Grouping bar spanning the 3 columns of each stage
        x0 = g_idx * 3 + 0.14
        x1 = g_idx * 3 + 2.86
        ax_hm.plot(
            [x0, x1],
            [1.100, 1.100],
            transform=ax_hm.get_xaxis_transform(),
            color="#1A1A1A",
            linewidth=1.9,
            solid_capstyle="butt",
            clip_on=False,
        )
        ax_hm.text(
            g_idx * 3 + 1.5,
            1.119,
            t_lbl,
            transform=ax_hm.get_xaxis_transform(),
            ha="center",
            va="bottom",
            fontsize=14.2,
            color="#141414",
            fontweight="normal",
        )

    # 4. Diverging colorbar on the right side
    cb_left, cb_bottom, cb_w, cb_h = 0.822, 0.464, 0.018, 0.281
    ax_cb = fig.add_axes([cb_left, cb_bottom, cb_w, cb_h])
    cb = ColorbarBase(ax_cb, cmap=cmap, norm=norm, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([-6, -4, -2, 0, 2, 4, 6])
    cb.ax.tick_params(labelsize=11.0, colors="#141414", length=0, pad=5)

    # Colorbar title using STIX mathtext + Chinese (zero missing glyph warnings, cleanly separated from Cluster legend)
    fig.text(
        cb_left - 0.018,
        cb_bottom + cb_h + 0.036,
        r"$\log_2$(相对比)",
        ha="left",
        va="bottom",
        fontsize=12.8,
        color="#141414",
    )

    # 5. Cluster legend (9 stacked contiguous squares, 9 on top, 1 on bottom)
    leg_left = 0.908
    sq_w = 0.019
    sq_h = sq_w * (8.10 / 7.49)  # exact visual square in figure space
    leg_top = 0.728
    ax_leg = fig.add_axes([leg_left, leg_top - 9 * sq_h, sq_w, 9 * sq_h])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 9)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])
    for sp in ax_leg.spines.values():
        sp.set_visible(False)

    # Draw cluster swatches bottom (1) to top (9) matching exact reference legend order
    for idx in range(9):
        cid = idx + 1  # idx=0 -> cluster 1 (bottom), idx=8 -> cluster 9 (top)
        rect = mpatches.Rectangle(
            (0, idx),
            1.0,
            1.0,
            facecolor=cluster_map[cid],
            edgecolor="none",
        )
        ax_leg.add_patch(rect)

    # Legend title "簇群" above the 9 squares
    fig.text(
        leg_left + sq_w * 0.5 + 0.004,
        leg_top + 0.013,
        "簇群",
        ha="center",
        va="bottom",
        fontsize=12.8,
        color="#141414",
    )
    # Top label "9" and bottom label "1" to the right of the swatches
    fig.text(
        leg_left + sq_w + 0.008,
        leg_top - sq_h * 0.5,
        "9",
        ha="left",
        va="center",
        fontsize=11.5,
        color="#141414",
    )
    fig.text(
        leg_left + sq_w + 0.008,
        leg_top - 8.5 * sq_h,
        "1",
        ha="left",
        va="center",
        fontsize=11.5,
        color="#141414",
    )

    # 6. Top-left panel tag "D"
    fig.text(
        0.042,
        0.950,
        "D",
        ha="left",
        va="top",
        fontsize=22,
        fontweight="bold",
        color="#141414",
    )

    # Invisible corner anchors to preserve exact native outer margins & aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0, 0, 1, 1], zorder=-10)
    ax_anchor.axis("off")
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, linewidth=0.1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
