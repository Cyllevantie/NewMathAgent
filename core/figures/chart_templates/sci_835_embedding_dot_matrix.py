# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch
from scipy.spatial import cKDTree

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
    """Return 3 cluster colors and neutral low-expression gray, honoring theme overrides."""
    base_colors = ["#DA911A", "#3CB18B", "#9E81B8"]
    neutral_gray = "#BEBCBA"

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            # Pick well-separated colors across palette if palette has >3
            if len(pal) >= 5:
                return [pal[0], pal[2], pal[4]], neutral_gray
            return [pal[0], pal[1], pal[2]], neutral_gray
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [
            mcolors.to_hex(cmap(0.18)),
            mcolors.to_hex(cmap(0.55)),
            mcolors.to_hex(cmap(0.86)),
        ], neutral_gray
    return base_colors, neutral_gray


def _blend_hex(c_low, c_high, t):
    a = np.array(mcolors.to_rgb(c_low))
    b = np.array(mcolors.to_rgb(c_high))
    t = float(np.clip(t, 0.0, 1.0))
    return mcolors.to_hex(a * (1.0 - t) + b * t)


def _sample_blob(rng, n, cx, cy, sx, sy, angle_deg=0.0):
    pts = rng.normal(size=(n, 2))
    pts[:, 0] *= sx
    pts[:, 1] *= sy
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)
    rot = np.array([[c, -s], [s, c]])
    pts = pts @ rot.T
    pts[:, 0] += cx
    pts[:, 1] += cy
    return pts


def _generate_umap_clusters(seed=42):
    """Synthesize a high-density organic 3-cluster 2D embedding matching the reference silhouette."""
    rng = np.random.default_rng(seed)

    # Cluster 0: far-left compact vertical-oval mass (orange)
    c0_specs = [
        (550, -0.82, 0.25, 0.068, 0.11, -8),
        (360, -0.90, 0.22, 0.055, 0.08, 12),
        (260, -0.76, 0.36, 0.055, 0.065, -25),
        (210, -0.83, 0.07, 0.050, 0.060, 18),
        (140, -0.97, 0.39, 0.032, 0.035, 35),
        (130, -0.71, 0.42, 0.035, 0.035, -15),
        (100, -0.73, 0.15, 0.040, 0.045, 5),
        (70, -0.93, 0.10, 0.025, 0.030, -10),
    ]
    c0 = np.vstack([_sample_blob(rng, *sp) for sp in c0_specs])
    # Trim stray extreme left outliers lightly to keep dense organic contour
    keep0 = (c0[:, 0] > -1.03) & (c0[:, 1] > -0.02) & (c0[:, 1] < 0.50)
    c0 = c0[keep0]
    # Cluster 1: vertical curved band hugging cluster 0 on the right (teal)
    c1_specs = [
        (520, -0.60, 0.22, 0.056, 0.12, 8),
        (360, -0.57, 0.38, 0.048, 0.085, -14),
        (320, -0.59, 0.05, 0.052, 0.080, 14),
        (200, -0.65, 0.29, 0.042, 0.070, 5),
        (180, -0.51, 0.14, 0.042, 0.065, -20),
        (160, -0.50, 0.45, 0.035, 0.042, -30),
        (140, -0.53, -0.06, 0.036, 0.050, 22),
        (90, -0.65, -0.02, 0.032, 0.038, 12),
        (90, -0.46, 0.30, 0.032, 0.052, 8),
    ]
    c1 = np.vstack([_sample_blob(rng, *sp) for sp in c1_specs])
    keep1 = (c1[:, 0] > -0.76) & (c1[:, 0] < -0.34) & (c1[:, 1] > -0.17) & (c1[:, 1] < 0.56)
    c1 = c1[keep1]

    # Cluster 2: large multi-lobed mass filling upper-right and hanging lower-left lobe (purple)
    c2_specs = [
        (1350, -0.18, 0.47, 0.17, 0.12, 8),
        (1150, 0.05, 0.51, 0.16, 0.11, -10),
        (950, 0.24, 0.48, 0.12, 0.10, -18),
        (780, -0.36, 0.39, 0.10, 0.11, -18),
        (650, -0.26, 0.56, 0.11, 0.085, 22),
        (620, 0.17, 0.67, 0.075, 0.085, 18),
        (360, 0.11, 0.74, 0.048, 0.052, -15),
        (320, 0.23, 0.62, 0.052, 0.055, 10),
        (480, 0.36, 0.44, 0.070, 0.075, 20),
        (310, 0.44, 0.40, 0.045, 0.048, -25),
        (260, 0.39, 0.52, 0.042, 0.045, 15),
        (650, 0.10, 0.31, 0.072, 0.095, -12),
        (420, 0.08, 0.17, 0.052, 0.068, 8),
        (280, 0.02, 0.24, 0.045, 0.055, -25),
        (230, 0.18, 0.27, 0.042, 0.052, 22),
        (450, -0.38, 0.24, 0.068, 0.065, 12),
        (300, -0.24, 0.31, 0.062, 0.058, -12),
        (520, -0.33, 0.03, 0.065, 0.072, -10),
        (480, -0.22, -0.02, 0.062, 0.062, 15),
        (320, -0.15, -0.09, 0.046, 0.055, -18),
        (880, -0.38, -0.18, 0.082, 0.105, -6),
        (660, -0.44, -0.29, 0.068, 0.088, 12),
        (520, -0.31, -0.34, 0.064, 0.075, -10),
        (360, -0.36, -0.43, 0.052, 0.048, 5),
        (280, -0.24, -0.22, 0.048, 0.058, 22),
        (220, -0.46, -0.12, 0.042, 0.055, -22),
        (210, -0.12, 0.64, 0.046, 0.048, 5),
        (200, -0.34, 0.49, 0.045, 0.042, -18),
        (190, 0.00, 0.40, 0.055, 0.045, 12),
        (180, -0.27, 0.16, 0.038, 0.042, 10),
        (150, -0.17, 0.21, 0.032, 0.034, -15),
    ]
    c2 = np.vstack([_sample_blob(rng, *sp) for sp in c2_specs])

    # Carve subtle realistic fjords/hollows so silhouette matches reference contour
    d_fjord1 = ((c2[:, 0] + 0.13) / 0.09) ** 2 + ((c2[:, 1] - 0.11) / 0.09) ** 2
    d_fjord2 = ((c2[:, 0] + 0.30) / 0.055) ** 2 + ((c2[:, 1] - 0.19) / 0.050) ** 2
    d_fjord3 = ((c2[:, 0] - 0.28) / 0.068) ** 2 + ((c2[:, 1] - 0.20) / 0.085) ** 2
    d_fjord4 = ((c2[:, 0] + 0.48) / 0.058) ** 2 + ((c2[:, 1] - 0.62) / 0.060) ** 2
    d_fjord5 = ((c2[:, 0] + 0.23) / 0.038) ** 2 + ((c2[:, 1] + 0.12) / 0.032) ** 2
    d_fjord6 = ((c2[:, 0] + 0.12) / 0.065) ** 2 + ((c2[:, 1] + 0.28) / 0.075) ** 2
    mask = (
        (d_fjord1 > 1.0)
        & (d_fjord2 > 1.0)
        & (d_fjord3 > 1.0)
        & (d_fjord4 > 1.0)
        & (d_fjord5 > 1.0)
        & (d_fjord6 > 1.0)
        & (c2[:, 1] > -0.52)
        & (c2[:, 1] < 0.84)
        & (c2[:, 0] > -0.56)
        & (c2[:, 0] < 0.54)
    )
    c2 = c2[mask]

    # Trim sparse outer Gaussian halo so each cluster has a crisp, solid UMAP manifold edge
    def _prune_halo(pts, k=10, q=0.80):
        tree = cKDTree(pts)
        dists, _ = tree.query(pts, k=k + 1)
        score = dists[:, -1]
        return pts[score <= np.quantile(score, q)]

    c0 = _prune_halo(c0, k=12, q=0.78)
    c1 = _prune_halo(c1, k=12, q=0.78)
    c2 = _prune_halo(c2, k=14, q=0.80)

    # Add realistic sparse edge/cross specks matching reference
    c0_specks = np.array([
        [-0.88, 0.45], [-0.96, 0.32], [-0.94, 0.16], [-0.79, 0.03],
        [-0.12, 0.49], [-0.07, 0.46], [-0.39, -0.09], [-0.35, -0.08],
        [-0.56, 0.49], [-0.62, 0.29],
    ])
    c0 = np.vstack([c0, c0_specks])

    c1_specks = np.array([
        [-0.08, 0.72], [-0.46, 0.55], [-0.39, 0.48], [-0.28, 0.43],
        [-0.41, -0.22], [-0.34, -0.20], [-0.45, -0.14], [-0.62, -0.11],
        [-0.75, 0.16], [-0.73, 0.34],
    ])
    c1 = np.vstack([c1, c1_specks])

    # Small cluster-2 specks overlapping slightly into cluster-1 right margin
    c2_specks = np.array([
        [-0.64, 0.11], [-0.58, 0.25], [-0.62, 0.39], [-0.53, -0.02],
        [-0.49, 0.18], [-0.55, 0.33], [-0.47, 0.52], [-0.68, 0.07],
        [-0.66, 0.20], [-0.42, -0.04], [-0.27, 0.09], [-0.08, 0.24],
    ])
    c2 = np.vstack([c2, c2_specks])

    return c0, c1, c2


def _dot_area_from_pct(pct):
    """Map percent [0, 100] linearly in diameter (Seurat-style scale_radius) to scatter area."""
    d_pt = 1.6 + (np.asarray(pct, dtype=float) / 100.0) * 20.6
    return d_pt ** 2


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, neutral_gray = _resolve_colors()
    c_orange, c_teal, c_purple = colors
    cluster_names = ["源态簇", "过渡簇", "稳态簇"]

    fig = plt.figure(figsize=(8.2, 6.95), dpi=240, facecolor="#FFFFFF")

    # Invisible full-figure anchor axis so bbox_inches="tight" locks exact AR=1.180
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=0.5, color="#FEFEFE", edgecolors="none")

    # Panel label
    fig.text(0.042, 0.922, "f", fontsize=21, fontweight="bold", color="#151515", ha="left", va="center")

    # ── 1. UMAP scatter panel ────────────────────────────────────────────────
    ax_umap = fig.add_axes([0.022, 0.455, 0.505, 0.505], facecolor="none", zorder=2)
    c0, c1, c2 = _generate_umap_clusters(seed=2026)

    # Layer points slightly for crisp organic overlap at cluster interfaces
    rng_idx = np.random.default_rng(7)
    ax_umap.scatter(c2[:, 0], c2[:, 1], s=11.5, c=c_purple, edgecolors="none", alpha=1.0, linewidths=0, rasterized=False)
    ax_umap.scatter(c1[:, 0], c1[:, 1], s=11.5, c=c_teal, edgecolors="none", alpha=1.0, linewidths=0, rasterized=False)
    ax_umap.scatter(c0[:, 0], c0[:, 1], s=11.5, c=c_orange, edgecolors="none", alpha=1.0, linewidths=0, rasterized=False)

    # Subtle interwoven dots along seams for realistic embedding texture
    seam_c2 = c2[rng_idx.choice(len(c2), size=160, replace=False)]
    seam_c2 = seam_c2[seam_c2[:, 0] < -0.35]
    if len(seam_c2) > 0:
        ax_umap.scatter(seam_c2[:, 0], seam_c2[:, 1], s=8.5, c=c_purple, edgecolors="none", alpha=1.0, linewidths=0)
    seam_c1 = c1[rng_idx.choice(len(c1), size=120, replace=False)]
    seam_c1 = seam_c1[seam_c1[:, 0] < -0.58]
    if len(seam_c1) > 0:
        ax_umap.scatter(seam_c1[:, 0], seam_c1[:, 1], s=8.5, c=c_teal, edgecolors="none", alpha=1.0, linewidths=0)

    ax_umap.set_xlim(-1.05, 0.53)
    ax_umap.set_ylim(-0.52, 0.85)
    ax_umap.set_aspect("equal", adjustable="box")
    ax_umap.axis("off")

    # ── 2. Cluster legend (right of UMAP upper lobe) ─────────────────────────
    leg_x = 0.502
    leg_ys = [0.648, 0.608, 0.568]
    for y_pos, col, name in zip(leg_ys, colors, cluster_names):
        ax_anchor.scatter([leg_x], [y_pos], s=58, color=col, edgecolors="none", zorder=5)
        ax_anchor.text(leg_x + 0.017, y_pos, name, fontsize=11.5, color="#151515", va="center", ha="left", zorder=5)

    # ── 3. L-shaped arrow axes (corner at lower-right pocket of UMAP) ────────
    ox, oy = 0.440, 0.405
    ax_len_x = 0.122
    ax_len_y = 0.152
    arrow_x = FancyArrowPatch(
        (ox, oy), (ox - ax_len_x, oy),
        arrowstyle="-|>,head_length=6.0,head_width=3.2",
        linewidth=1.15, color="#151515", mutation_scale=1.0, zorder=5,
        transform=ax_anchor.transData,
    )
    arrow_y = FancyArrowPatch(
        (ox, oy), (ox, oy + ax_len_y),
        arrowstyle="-|>,head_length=6.0,head_width=3.2",
        linewidth=1.15, color="#151515", mutation_scale=1.0, zorder=5,
        transform=ax_anchor.transData,
    )
    ax_anchor.add_patch(arrow_x)
    ax_anchor.add_patch(arrow_y)
    ax_anchor.text(ox - ax_len_x * 0.50, oy - 0.032, "降维分量_1", fontsize=11.5, color="#151515", ha="center", va="center")
    ax_anchor.text(ox + 0.028, oy + ax_len_y * 0.50, "降维分量_2", fontsize=11.5, color="#151515", ha="center", va="center", rotation=90)

    # ── 4. Bottom legend: Scaled intensity (3 gradient bars) ─────────────────
    grad_left = 0.333
    grad_bot = 0.095
    grad_w = 0.023
    grad_h = 0.150
    grad_gap = 0.012
    ax_anchor.text(grad_left + 1.5 * grad_w + grad_gap, grad_bot + grad_h + 0.036, "归一化强度",
                   fontsize=12.5, color="#151515", ha="center", va="center")

    for i, col in enumerate(colors):
        cmap_i = mcolors.LinearSegmentedColormap.from_list(f"g_{i}", [neutral_gray, col])
        gx = grad_left + i * (grad_w + grad_gap)
        ax_g = fig.add_axes([gx, grad_bot, grad_w, grad_h], zorder=3)
        grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
        ax_g.imshow(grad, aspect="auto", origin="lower", cmap=cmap_i, interpolation="bilinear")
        ax_g.set_xticks([])
        ax_g.set_yticks([])
        for sp in ax_g.spines.values():
            sp.set_visible(False)

    ax_anchor.text(grad_left + 3 * grad_w + 2 * grad_gap + 0.008, grad_bot + grad_h - 0.006, "高",
                   fontsize=11.0, color="#151515", ha="left", va="center")
    ax_anchor.text(grad_left + 3 * grad_w + 2 * grad_gap + 0.008, grad_bot + 0.006, "低",
                   fontsize=11.0, color="#151515", ha="left", va="center")

    # ── 5. Bottom legend: % active dot sizes ─────────────────────────────────
    pct_x_dot = 0.503
    pct_title_x = 0.520
    ax_anchor.text(pct_title_x, grad_bot + grad_h + 0.036, "占比 (%)",
                   fontsize=12.5, color="#151515", ha="center", va="center")
    pct_vals = [0, 25, 50, 75, 100]
    pct_ys = [0.240, 0.207, 0.172, 0.135, 0.095]
    for pval, py in zip(pct_vals, pct_ys):
        ax_anchor.scatter([pct_x_dot], [py], s=_dot_area_from_pct(pval), color="#151515", edgecolors="none", zorder=5)
        ax_anchor.text(pct_x_dot + 0.026, py, f"{pval}", fontsize=11.2, color="#151515", ha="left", va="center", zorder=5)

    # ── 6. Right-hand dot plot matrix (25 indicators × 3 clusters) ───────────
    # Row tuples: (label, label_color_idx or None, [pct0, pct1, pct2], [exp0, exp1, exp2])
    # Ordered TOP to BOTTOM to match reference exactly
    rows = [
        ("谱峰A1", None, [40, 58, 92], [0.00, 0.00, 1.00]),
        ("包络A2", None, [26, 22, 82], [0.00, 0.00, 1.00]),
        ("主模A3", 2,    [40, 48, 86], [0.00, 0.00, 1.00]),
        ("分量A4", None, [46, 62, 84], [0.00, 0.00, 1.00]),
        ("模态A5", None, [32, 46, 86], [0.00, 0.00, 1.00]),
        ("稳态A6", 2,    [24, 34, 80], [0.00, 0.00, 1.00]),
        ("特征A7", None, [60, 68, 96], [0.00, 0.00, 1.00]),
        ("耦连B1", None, [12, 34, 16], [0.00, 1.00, 0.00]),
        ("相位B2", None, [24, 42, 16], [0.00, 1.00, 0.00]),
        ("主模B3", 1,    [22, 50, 16], [0.00, 1.00, 0.00]),
        ("谐波B4", None, [64, 92, 84], [0.00, 1.00, 0.00]),
        ("支路B5", None, [44, 48, 22], [0.52, 1.00, 0.00]),
        ("频带B6", None, [24, 72, 24], [0.00, 1.00, 0.00]),
        ("阻尼B7", None, [16, 48, 12], [0.00, 1.00, 0.00]),
        ("核心B8", 1,    [18, 72, 16], [0.00, 1.00, 0.00]),
        ("共模B9", None, [96, 80, 32], [0.55, 1.00, 0.00]),
        ("驱动C1", None, [46, 36, 12], [1.00, 0.45, 0.00]),
        ("激励C2", None, [48, 28, 8],  [1.00, 0.45, 0.00]),
        ("增益C3", None, [46, 32, 8],  [1.00, 0.55, 0.00]),
        ("偏置C4", None, [34, 14, 6],  [1.00, 0.00, 0.00]),
        ("门控C5", None, [54, 26, 6],  [1.00, 0.00, 0.00]),
        ("源态C6", 0,    [82, 42, 30], [1.00, 0.00, 0.00]),
        ("初态C7", None, [72, 30, 8],  [1.00, 0.00, 0.00]),
        ("反馈C8", None, [78, 40, 10], [1.00, 0.00, 0.00]),
        ("锚点C9", 0,    [74, 28, 8],  [1.00, 0.00, 0.00]),
    ]

    n_rows = len(rows)
    ax_dot = fig.add_axes([0.785, 0.145, 0.165, 0.775], facecolor="none", zorder=3)

    xs = []
    ys = []
    sizes = []
    dot_colors = []

    for r_idx, (_, _, pcts, exps) in enumerate(rows):
        y = n_rows - 1 - r_idx
        for c_idx in range(3):
            xs.append(c_idx)
            ys.append(y)
            sizes.append(_dot_area_from_pct(pcts[c_idx]))
            dot_colors.append(_blend_hex(neutral_gray, colors[c_idx], exps[c_idx]))

    ax_dot.scatter(xs, ys, s=sizes, c=dot_colors, edgecolors="none", alpha=1.0, zorder=4, clip_on=False)

    # Axes ticks, labels, and color-coded key indicators
    y_ticks = np.arange(n_rows)
    y_labels = [rows[n_rows - 1 - y][0] for y in y_ticks]
    ax_dot.set_yticks(y_ticks)
    ax_dot.set_yticklabels(y_labels, fontsize=10.2)
    for y_idx, tick_lbl in enumerate(ax_dot.get_yticklabels()):
        col_idx = rows[n_rows - 1 - y_idx][1]
        if col_idx is not None:
            tick_lbl.set_color(colors[col_idx])
        else:
            tick_lbl.set_color("#151515")

    ax_dot.set_xticks([0, 1, 2])
    ax_dot.set_xticklabels(cluster_names, fontsize=9.8, color="#151515", rotation=46, ha="right", rotation_mode="anchor")

    ax_dot.set_xlim(-0.52, 2.52)
    ax_dot.set_ylim(-0.65, n_rows - 0.35)
    ax_dot.spines["top"].set_visible(False)
    ax_dot.spines["right"].set_visible(False)
    ax_dot.spines["left"].set_linewidth(0.95)
    ax_dot.spines["bottom"].set_linewidth(0.95)
    ax_dot.spines["left"].set_color("#151515")
    ax_dot.spines["bottom"].set_color("#151515")
    ax_dot.tick_params(axis="both", which="major", length=3.8, width=0.95, color="#151515", pad=4)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
