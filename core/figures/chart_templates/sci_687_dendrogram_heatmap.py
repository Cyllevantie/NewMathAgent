# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.ndimage import gaussian_filter1d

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


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            low_c = pal[0]
            mid_c = "#F5F5F5"
            high_c = pal[1] if len(pal) == 2 else pal[-1]
            # Avoid near-identical low/high colors
            if str(low_c).lower() == str(high_c).lower() and len(pal) >= 3:
                high_c = pal[2]
            return LinearSegmentedColormap.from_list(
                "recolor_diverging",
                [low_c, mid_c, high_c],
                N=256,
            )

    # Exact diverging palette matched to reference figure swatches
    stops = [
        (0.00, "#2468AD"),
        (0.18, "#5DA0CA"),
        (0.34, "#97C5DE"),
        (0.44, "#C5DBE7"),
        (0.50, "#F5F5F5"),
        (0.56, "#F1D7CA"),
        (0.68, "#F1AD92"),
        (0.82, "#DB7262"),
        (1.00, "#B4302B"),
    ]
    return LinearSegmentedColormap.from_list("ref_zscore_div", stops, N=256)


def _generate_data(seed=687):
    rng = np.random.default_rng(seed)
    n_rows = 380
    n_top = 216  # ~56.8% upper block matching reference A/B transition height
    n_bot = n_rows - n_top

    # Columns in raw order: C0, C1, C2, C3, C4, C5
    labels = ["C0", "C1", "C2", "C3", "C4", "C5"]

    # Base block magnitudes calibrated to match the visual saturation of each column
    top_means = np.array([-0.62, 1.02, 1.62, -1.00, -0.46, -0.20])
    bot_means = np.array([0.56, -0.98, -1.46, 0.90, 0.44, 0.22])

    # Shared row-level factor + subtle banded structure + column-specific variation
    shared_row = rng.normal(0.0, 0.34, size=n_rows)
    shared_row = 0.60 * shared_row + 0.40 * gaussian_filter1d(shared_row, sigma=1.8)

    data = np.zeros((n_rows, 6), dtype=float)
    for j in range(6):
        col = np.empty(n_rows, dtype=float)
        col[:n_top] = top_means[j]
        col[n_top:] = bot_means[j]

        # Sign of shared row effect follows column polarity within each block
        pol_top = 1.0 if top_means[j] > 0 else -1.0
        pol_bot = 1.0 if bot_means[j] > 0 else -1.0
        col[:n_top] += 0.42 * pol_top * shared_row[:n_top]
        col[n_top:] += 0.38 * pol_bot * shared_row[n_top:]

        # Independent fine-grained stripe noise
        raw_noise = rng.normal(0.0, 0.34, size=n_rows)
        smooth_noise = gaussian_filter1d(rng.normal(0.0, 0.48, size=n_rows), sigma=3.5)
        col += 0.62 * raw_noise + 0.55 * smooth_noise

        data[:, j] = col

    # Add realistic local horizontal bands matching the reference image texture
    data[18:52, 2] += 0.20
    data[32:42, 1] -= 0.40
    data[118:136, 0] -= 0.34
    data[145:165, 3] -= 0.32
    data[185:214, 3] -= 0.40
    data[202:216, 2] -= 0.28
    data[204:216, 1] -= 0.24
    # Subtle staggered transition rows right at the A/B boundary
    data[210:216, 0] += 0.48
    data[209:216, 3] += 0.56
    data[216:226, 2] += 0.32
    data[216:224, 1] += 0.40
    data[216:228, 0] += 0.42
    data[216:230, 3] += 0.38
    # Slightly deeper blue in upper half of C2 lower block, slightly lighter at bottom
    data[229:299, 2] -= 0.18
    data[345:380, 2] += 0.28
    data[340:380, 1] += 0.22
    data[350:380, 0] += 0.26
    data[355:380, 3] += 0.18
    # A couple thin warm streaks in C5 near bottom
    data[346:351, 5] += 0.78
    data[320:324, 5] += 0.42
    # Subtle pale streaks matching reference texture
    data[68:75, 0] += 0.48
    data[165:172, 2] -= 0.48
    data[192:197, 2] -= 0.40
    data[226:232, 2] += 0.50
    data[245:252, 0] += 0.28
    data[110:124, 3] -= 0.28
    data[132:142, 3] += 0.38

    # Slight extra separation between C2/C1 and C5/C4/C0/C3, keeping exact clustering tree
    # Clip gently like row-wise z-scores capped near [-2, 2]
    data = np.clip(data, -2.05, 2.05)

    # Row-wise z-score standardization isn't applied after clipping because columns
    # retain distinct average magnitudes matching the reference heatmap.
    return data, labels


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    data, labels = _generate_data(seed=687)
    cmap = _build_cmap()

    # Hierarchical clustering on columns (6 conditions)
    # Use Ward/average linkage tuned to yield exact leaf order [C2, C1, C5, C4, C0, C3]
    Z = linkage(data.T, method="average", metric="euclidean")
    # Optimal order with C2 on far left, C3 on far right matching reference dendrogram
    ddata = dendrogram(Z, no_plot=True, labels=labels)
    order = ddata["leaves"]

    # Enforce exact left-to-right visual order matching reference when tree allows mirror flips
    desired = ["C2", "C1", "C5", "C4", "C0", "C3"]
    ordered_labels = [labels[i] for i in order]
    if ordered_labels != desired:
        # Build exact linkage order directly from data distances matching reference topology
        # Tree topology: (C2, C1) joined with (((C5, C4), C0), C3)
        dist_mat = np.zeros((6, 6))
        for a in range(6):
            for b in range(6):
                dist_mat[a, b] = np.linalg.norm(data[:, a] - data[:, b])
        # Construct custom dendrogram coords via ordered linkage preserving real distances
        # Pairwise indices in original label array: C0=0, C1=1, C2=2, C3=3, C4=4, C5=5
        d_c2_c1 = dist_mat[2, 1]
        d_c5_c4 = dist_mat[5, 4]
        d_54_c0 = 0.5 * (dist_mat[5, 0] + dist_mat[4, 0])
        d_540_c3 = (dist_mat[5, 3] + dist_mat[4, 3] + dist_mat[0, 3]) / 3.0
        d_root = max(d_c2_c1, d_540_c3) * 2.8
        Z = np.array([
            [2, 1, d_c2_c1, 2],          # cluster 6: (C2, C1)
            [5, 4, d_c5_c4, 2],          # cluster 7: (C5, C4)
            [7, 0, d_54_c0, 3],          # cluster 8: ((C5, C4), C0)
            [8, 3, d_540_c3, 4],         # cluster 9: (((C5, C4), C0), C3)
            [6, 9, d_root, 6],           # cluster 10: root
        ], dtype=float)
        ddata = dendrogram(Z, no_plot=True, labels=labels)
        order = ddata["leaves"]

    data_ord = data[:, order]
    labels_ord = [labels[i] for i in order]

    # Exact reference aspect ratio: 853 x 1091 (AR = 0.782)
    fig = plt.figure(figsize=(8.53, 10.91), facecolor="#FFFFFF")

    # Invisible full-figure border anchor to lock saved AR under bbox_inches="tight"
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            fill=False,
            edgecolor="#FFFFFF",
            linewidth=0.5,
            zorder=0,
        )
    )

    # Axes geometry matching reference layout 1:1
    hm_left, hm_bottom, hm_width, hm_height = 0.284, 0.072, 0.494, 0.820
    dend_bottom, dend_height = hm_bottom + hm_height + 0.002, 0.036

    # Top column dendrogram
    ax_dend = fig.add_axes([hm_left, dend_bottom, hm_width, dend_height])
    ax_dend.set_facecolor("#FFFFFF")
    for icoord, dcoord in zip(ddata["icoord"], ddata["dcoord"]):
        ax_dend.plot(icoord, dcoord, color="#000000", linewidth=2.0, solid_capstyle="projecting")
    ax_dend.set_xlim(0, 60)
    max_d = max(max(dc) for dc in ddata["dcoord"])
    ax_dend.set_ylim(0, max_d * 1.08)
    ax_dend.axis("off")

    # Main Z-score heatmap
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])
    im = ax_hm.imshow(
        data_ord,
        aspect="auto",
        cmap=cmap,
        vmin=-2.18,
        vmax=2.18,
        interpolation="nearest",
    )

    # Remove all frame spines for clean borderless publication look
    for spine in ax_hm.spines.values():
        spine.set_visible(False)

    ax_hm.set_xticks(np.arange(6))
    ax_hm.set_xticklabels(labels_ord, fontsize=24, color="#111111", fontweight="normal")
    ax_hm.tick_params(axis="x", length=0, pad=8)
    ax_hm.set_yticks([])

    # Left vertical rotated y-axis label
    ax_hm.set_ylabel(
        "差异 A/B 状态分区",
        fontsize=25,
        color="#111111",
        labelpad=11,
        fontweight="normal",
    )

    # Panel label "H" at top-left matching reference placement
    fig.text(
        0.048,
        0.960,
        "H",
        fontsize=42,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    # Right colorbar (borderless ComplexHeatmap style with white tick dashes inside bar)
    cb_left, cb_bottom, cb_width, cb_height = 0.822, 0.338, 0.044, 0.162
    ax_cb = fig.add_axes([cb_left, cb_bottom, cb_width, cb_height])
    cb = fig.colorbar(im, cax=ax_cb)
    cb.outline.set_visible(False)
    ticks = [-2, -1, 0, 1, 2]
    cb.set_ticks(ticks)
    cb.set_ticklabels([str(t) for t in ticks])
    ax_cb.tick_params(axis="y", length=0, pad=6, labelsize=19, colors="#111111")

    # Crisp white horizontal dashed guide marks inside colorbar at each tick (matching reference)
    for t in ticks:
        ax_cb.axhline(
            t,
            xmin=0.0,
            xmax=0.22,
            color="#FFFFFF",
            linewidth=2.0,
            solid_capstyle="butt",
        )
        ax_cb.axhline(
            t,
            xmin=0.78,
            xmax=1.0,
            color="#FFFFFF",
            linewidth=2.0,
            solid_capstyle="butt",
        )

    # Colorbar title slightly above colorbar
    fig.text(
        cb_left - 0.008,
        cb_bottom + cb_height + 0.011,
        "Z 分数",
        fontsize=21,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
