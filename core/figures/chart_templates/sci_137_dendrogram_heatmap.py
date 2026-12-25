import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy.cluster.hierarchy import linkage, leaves_list, dendrogram

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors_and_cmap():
    use_env_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_env_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            bar_left, bar_right = pal[0], pal[1]
        else:
            bar_left, bar_right = pal[0], "#8BC2FF"
    else:
        # Exact colors sampled from the Cancer Cell original
        bar_left = "#FF2222"
        bar_right = "#87C1FF"

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        try:
            cmap = plt.get_cmap(env_cmap)
        except Exception:
            cmap = get_colormap() if get_colormap is not None else plt.get_cmap("viridis")
    else:
        # Exact diverging electric-blue -> muted-slate -> olive -> yellow -> orange -> scarlet
        stops = [
            (0.00, "#0014EE"),
            (0.14, "#1C2CE0"),
            (0.30, "#636AA8"),
            (0.45, "#8E8F7E"),
            (0.57, "#C8C136"),
            (0.67, "#FFF000"),
            (0.79, "#FCB408"),
            (0.90, "#F96E05"),
            (1.00, "#FF0F00"),
        ]
        cmap = LinearSegmentedColormap.from_list("cc_diverging", stops, N=256)

    return bar_left, bar_right, cmap


def build_synthetic_matrix(seed=2026):
    """Build an 18 x 114 synthetic response matrix matching the exact visual density,
    hierarchical cluster structure, vertical sub-bands, and row-wise decay of the original."""
    rng = np.random.default_rng(seed)
    n_rows = 18
    y = np.arange(n_rows, dtype=float)

    # ---------- Group 1: High-robustness group (22 samples) ----------
    n_left = 22
    left = np.zeros((n_rows, n_left))
    for j in range(n_left):
        # Warm orange-red (1.12-1.36) through rows 0-6, bright yellow (0.95-1.12) to row 14-15,
        # sharp electric blue in bottom 2 rows (40, 60) matching original
        top_level = rng.uniform(1.16, 1.36)
        drop_row = rng.uniform(15.5, 16.5)
        steep = rng.uniform(1.8, 2.8)
        if j in (0, 1, 18, 19):
            top_level = rng.uniform(1.26, 1.44)
        if j in (2, 14, 15, 21):
            drop_row = rng.uniform(14.9, 15.8)
        curve = top_level - 0.022 * y - 1.15 / (1.0 + np.exp(-steep * (y - drop_row)))
        curve += 0.06 * np.exp(-((y - 2.0) / 2.2) ** 2)
        curve += 0.05 * np.exp(-((y - 11.2) / 2.4) ** 2)
        noise = rng.normal(0.0, 0.042, size=n_rows)
        left[:, j] = np.clip(curve + noise, 0.0, 1.5)

    # Subtle authentic vertical streaks matching original Resistant block
    left[0:4, 0:2] += 0.08
    left[14:16, 1:3] -= 0.14
    left[15:17, 13:16] -= 0.16
    left[0:5, 19:21] += 0.07
    left[16:18, :] = np.clip(left[16:18, :] * 0.65, 0.0, 1.5)
    left = np.clip(left, 0.0, 1.5)

    # ---------- Group 2: Sensitive group (92 samples across realistic sub-clusters) ----------
    n_right = 92
    right = np.zeros((n_rows, n_right))

    for j in range(n_right):
        if j < 7:
            # Sub-block B1: warm orange-yellow top (rows 0-3), slate-olive mid, smooth transition into B2
            top = rng.uniform(1.10, 1.28)
            mid_val = rng.uniform(0.50, 0.68)
            t1 = rng.uniform(3.2, 4.4)
            t2 = rng.uniform(14.4, 15.6)
            curve = (
                mid_val
                + (top - mid_val) / (1.0 + np.exp(1.15 * (y - t1)))
                - (mid_val - 0.10) / (1.0 + np.exp(-1.5 * (y - t2)))
            )
            if j in (3, 4, 5):
                curve[3:14] += 0.11
        elif j < 58:
            # Sub-block B2: delicate thin orange-red cap (rows 0-2), vivid yellow band (rows 3-6),
            # muted olive-slate middle (rows 7-14) with 3 organic vertical yellow bands, blue bottom (rows 16-17)
            top = rng.uniform(1.12, 1.32)
            mid_val = rng.uniform(0.58, 0.72)
            if 22 <= j <= 26:
                mid_val = rng.uniform(0.78, 0.91)
            elif 38 <= j <= 42:
                mid_val = rng.uniform(0.80, 0.93)
            elif 51 <= j <= 57:
                mid_val = rng.uniform(0.74, 0.87)
            elif 12 <= j <= 20:
                mid_val = rng.uniform(0.60, 0.70)
            elif 7 <= j <= 10:
                top = rng.uniform(1.20, 1.38)
                mid_val = rng.uniform(0.64, 0.74)

            t1 = rng.uniform(3.0, 4.7)
            t2 = rng.uniform(14.9, 15.9)
            curve = (
                mid_val
                + (top - mid_val) / (1.0 + np.exp(1.25 * (y - t1)))
                - (mid_val - 0.10) / (1.0 + np.exp(-1.8 * (y - t2)))
            )
            # Soft yellow ridge at rows 3-6 to match original bright yellow collar
            curve += 0.14 * np.exp(-((y - 4.2) / 1.9) ** 2)
        else:
            # Sub-block B3 (rightmost ~34 cols): sharper transition into cool blue/slate-blue
            # Left half has yellow-olive top; rightmost ~14 cols have rich red-orange top
            if j < 78:
                top = rng.uniform(0.98, 1.18)
                t1 = rng.uniform(2.5, 3.6)
            else:
                top = rng.uniform(1.22, 1.40)
                t1 = rng.uniform(2.6, 3.8)
            mid_val = rng.uniform(0.28, 0.44)
            t2 = rng.uniform(13.6, 15.0)
            if 63 <= j <= 68:
                mid_val = rng.uniform(0.22, 0.35)
                t1 = rng.uniform(2.2, 3.2)
            if 78 <= j <= 86:
                mid_val = rng.uniform(0.32, 0.45)
                t1 = rng.uniform(2.8, 3.9)
            curve = (
                mid_val
                + (top - mid_val) / (1.0 + np.exp(1.45 * (y - t1)))
                - (mid_val - 0.05) / (1.0 + np.exp(-1.4 * (y - t2)))
            )

        noise = rng.normal(0.0, 0.044, size=n_rows)
        col_shift = rng.normal(0.0, 0.022)
        right[:, j] = np.clip(curve + noise + col_shift, 0.0, 1.5)

    # Extra crisp contrast polish matching iconic landmarks in the original
    right[0:3, 0:2] = np.clip(right[0:3, 0:2] - 0.10, 0.0, 1.5)
    right[7:15, 58:62] = np.clip(right[7:15, 58:62] - 0.08, 0.0, 1.5)
    right[4:11, 61:65] = np.clip(right[4:11, 61:65] - 0.10, 0.0, 1.5)
    right[0:2, 58:60] = np.clip(right[0:2, 58:60] + 0.08, 0.0, 1.5)
    right[3:12, 42:44] = np.clip(right[3:12, 42:44] - 0.09, 0.0, 1.5)
    right[15:18, 0:58] = np.clip(right[15:18, 0:58] * 0.80, 0.0, 1.5)
    right[16:18, 0:58] = np.clip(right[16:18, 0:58] * 0.48, 0.0, 1.5)
    right[16:18, 58:n_right] = np.clip(right[16:18, 58:n_right] * 0.45, 0.0, 1.5)

    # Cluster within each group (Ward linkage on standardized profiles gives crisp hierarchical trees!)
    Z_left = linkage(left.T, method="average", metric="euclidean")
    order_left = leaves_list(Z_left)
    left_ord = left[:, order_left]

    # Cluster B1+B2 and B3 separately? Better: cluster the whole right group using Ward linkage
    # OR build Z_b12 and Z_b3 and join them so the dendrogram naturally has the iconic 2-sub-branch look!
    Z_b12 = linkage(right[:, :58].T, method="ward", metric="euclidean")
    ord_b12 = leaves_list(Z_b12)
    Z_b3 = linkage(right[:, 58:].T, method="ward", metric="euclidean")
    ord_b3 = leaves_list(Z_b3)

    # Keep visual ordering matching original: B1 (7 cols) on left of B2 (51 cols), B3 (34 cols) on right
    Z_b1 = linkage(right[:, :7].T, method="average", metric="euclidean")
    ord_b1 = leaves_list(Z_b1)
    Z_b2 = linkage(right[:, 7:58].T, method="average", metric="euclidean")
    ord_b2 = leaves_list(Z_b2)

    right_ord = np.concatenate(
        [right[:, :7][:, ord_b1], right[:, 7:58][:, ord_b2], right[:, 58:][:, ord_b3]],
        axis=1,
    )

    # Recompute exact linkage on the ordered sub-blocks for plotting with crisp leaf correspondence
    def make_sub_tree(mat, method="average"):
        return linkage(mat.T, method=method, metric="euclidean")

    return left_ord, right_ord, Z_left, Z_b1, Z_b2, Z_b3


def draw_dendro_from_linkage(ax, Z, x_start, x_width, y_base, y_max, lw=0.85, color="#111111"):
    """Draw a scipy dendrogram mapped precisely to [x_start, x_start + x_width] and [y_base, y_max]."""
    ddata = dendrogram(Z, no_plot=True)
    icoord = np.array(ddata["icoord"], dtype=float)
    dcoord = np.array(ddata["dcoord"], dtype=float)
    n_leaves = len(ddata["leaves"])

    # Original scipy leaf x coordinates are 5, 15, ..., 10*n_leaves - 5
    old_min = 5.0
    old_max = 10.0 * n_leaves - 5.0
    if old_max > old_min:
        x_norm = (icoord - old_min) / (old_max - old_min)
        x_plot = x_start + 0.5 * (x_width / n_leaves) + x_norm * (x_width * (n_leaves - 1) / n_leaves)
    else:
        x_plot = np.full_like(icoord, x_start + 0.5 * x_width)

    max_d = float(np.max(dcoord)) if dcoord.size else 1.0
    y_plot = y_base + (dcoord / max_d) * (y_max - y_base)

    for xs, ys in zip(x_plot, y_plot):
        ax.plot(xs, ys, color=color, linewidth=lw, solid_capstyle="projecting", solid_joinstyle="miter")

    # Root horizontal position and height
    root_idx = int(np.argmax(np.max(dcoord, axis=1)))
    root_x = float(0.5 * (x_plot[root_idx, 1] + x_plot[root_idx, 2]))
    root_y = float(y_plot[root_idx, 1])
    return root_x, root_y


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    bar_left, bar_right, cmap = resolve_colors_and_cmap()

    left_mat, right_mat, Z_left, Z_b1, Z_b2, Z_b3 = build_synthetic_matrix(seed=2026)
    n_rows, n_left = left_mat.shape
    _, n_right = right_mat.shape

    row_labels = [
        "0.00061", "0.00122", "0.00244", "0.00488", "0.00977", "0.01953",
        "0.03906", "0.07813", "0.15625", "0.3125", "0.625", "1.25",
        "2.5", "5", "10", "20", "40", "60",
    ]

    # Sample IDs (desensitized engineering/math identifiers, length-matched to original DAC-xxx)
    rng_id = np.random.default_rng(77)
    all_ids = rng_id.choice(np.arange(10, 320), size=n_left + n_right, replace=False)
    labels_left = [f"S-{k}" for k in all_ids[:n_left]]
    labels_right = [f"S-{k}" for k in all_ids[n_left:]]

    # Figure sized to match original aspect ratio 3069 / 1035 = 2.965
    fig = plt.figure(figsize=(14.825, 5.0), facecolor="#FFFFFF")

    # Precise horizontal coordinates in figure fraction
    x0_left = 0.058
    total_cols = n_left + n_right
    gap_w = 0.0048
    hm_total_w = 0.865
    w_left = (hm_total_w - gap_w) * (n_left / total_cols)
    x0_right = x0_left + w_left + gap_w
    w_right = (hm_total_w - gap_w) * (n_right / total_cols)

    # Vertical bands in figure fraction
    y_hm_bot = 0.145
    y_hm_h = 0.520
    y_bar_bot = y_hm_bot + y_hm_h + 0.014
    y_bar_h = 0.056
    y_dend_bot = y_bar_bot + y_bar_h + 0.006
    y_dend_h = 0.215

    # Panel label top-left
    fig.text(0.015, 0.945, "H", fontsize=22, fontweight="bold", ha="left", va="top", color="#000000")

    # ==================== Dendrogram Axes ====================
    ax_dend = fig.add_axes([x0_left, y_dend_bot, hm_total_w, y_dend_h])
    ax_dend.set_xlim(0.0, hm_total_w)
    ax_dend.set_ylim(0.0, 1.0)
    ax_dend.axis("off")

    # Left group subtree (spans [0, w_left])
    rx_L, ry_L = draw_dendro_from_linkage(ax_dend, Z_left, 0.0, w_left, 0.0, 0.34, lw=0.95)

    # Right group subtrees (B1: 7 cols, B2: 51 cols, B3: 34 cols)
    x_r0 = w_left + gap_w
    w_b1 = w_right * (7.0 / n_right)
    w_b2 = w_right * (51.0 / n_right)
    w_b3 = w_right * (34.0 / n_right)

    rx_b1, ry_b1 = draw_dendro_from_linkage(ax_dend, Z_b1, x_r0, w_b1, 0.0, 0.31, lw=0.85)
    rx_b2, ry_b2 = draw_dendro_from_linkage(ax_dend, Z_b2, x_r0 + w_b1, w_b2, 0.0, 0.28, lw=0.85)
    rx_b3, ry_b3 = draw_dendro_from_linkage(ax_dend, Z_b3, x_r0 + w_b1 + w_b2, w_b3, 0.0, 0.44, lw=0.85)

    # Connect B1 & B2
    h_b12 = 0.48
    ax_dend.plot([rx_b1, rx_b1, rx_b2, rx_b2], [ry_b1, h_b12, h_b12, ry_b2], color="#111111", lw=0.95,
                 solid_capstyle="projecting", solid_joinstyle="miter")
    rx_b12 = 0.5 * (rx_b1 + rx_b2)

    # Connect (B1+B2) & B3
    h_R = 0.62
    ax_dend.plot([rx_b12, rx_b12, rx_b3, rx_b3], [h_b12, h_R, h_R, ry_b3], color="#111111", lw=0.95,
                 solid_capstyle="projecting", solid_joinstyle="miter")
    rx_R = 0.5 * (rx_b12 + rx_b3)

    # Top root bridge connecting Left group and Right group
    h_root = 0.88
    ax_dend.plot([rx_L, rx_L, rx_R, rx_R], [ry_L, h_root, h_root, h_R], color="#111111", lw=1.05,
                 solid_capstyle="projecting", solid_joinstyle="miter")

    # ==================== Group Annotation Bars ====================
    ax_bar_L = fig.add_axes([x0_left, y_bar_bot, w_left, y_bar_h])
    ax_bar_L.set_facecolor(bar_left)
    ax_bar_L.set_xticks([])
    ax_bar_L.set_yticks([])
    for sp in ax_bar_L.spines.values():
        sp.set_visible(False)
    ax_bar_L.text(0.5, 0.47, "高稳健分组", ha="center", va="center",
                  fontsize=14.5, fontweight="bold", color="#111111", transform=ax_bar_L.transAxes)

    ax_bar_R = fig.add_axes([x0_right, y_bar_bot, w_right, y_bar_h])
    ax_bar_R.set_facecolor(bar_right)
    ax_bar_R.set_xticks([])
    ax_bar_R.set_yticks([])
    for sp in ax_bar_R.spines.values():
        sp.set_visible(False)
    ax_bar_R.text(0.5, 0.47, "高敏响应分组", ha="center", va="center",
                  fontsize=14.5, fontweight="bold", color="#111111", transform=ax_bar_R.transAxes)

    # ==================== Heatmaps ====================
    ax_hm_L = fig.add_axes([x0_left, y_hm_bot, w_left, y_hm_h])
    im_L = ax_hm_L.imshow(left_mat, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.5, interpolation="nearest")
    ax_hm_L.set_yticks(np.arange(n_rows))
    ax_hm_L.set_yticklabels(row_labels, fontsize=9.8, color="#111111")
    ax_hm_L.set_xticks(np.arange(n_left))
    ax_hm_L.set_xticklabels(labels_left, rotation=90, fontsize=8.0, color="#111111", va="top", ha="center")
    ax_hm_L.tick_params(axis="both", length=0, pad=2.5)
    for sp in ax_hm_L.spines.values():
        sp.set_visible(False)

    # Scale unit label directly under bottom y-tick ("60")
    ax_hm_L.text(-0.62, n_rows - 0.18, "尺度 λ", fontsize=9.2, color="#111111", ha="right", va="top")

    ax_hm_R = fig.add_axes([x0_right, y_hm_bot, w_right, y_hm_h])
    ax_hm_R.imshow(right_mat, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.5, interpolation="nearest")
    ax_hm_R.set_yticks([])
    ax_hm_R.set_xticks(np.arange(n_right))
    ax_hm_R.set_xticklabels(labels_right, rotation=90, fontsize=7.6, color="#111111", va="top", ha="center")
    ax_hm_R.tick_params(axis="x", length=0, pad=2.5)
    for sp in ax_hm_R.spines.values():
        sp.set_visible(False)

    # ==================== Colorbar & Title ====================
    cb_x = x0_right + w_right + 0.011
    cb_w = 0.0135
    cb_h = 0.275
    cb_y = y_hm_bot + 0.155

    fig.text(cb_x - 0.002, y_bar_bot + y_bar_h - 0.002, "相对\n响应\n指标",
             fontsize=12.5, color="#111111", ha="left", va="top", linespacing=1.18)

    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    cbar = fig.colorbar(im_L, cax=ax_cb, orientation="vertical")
    cbar.outline.set_visible(False)
    cbar.set_ticks([0.0, 0.5, 1.0, 1.5])
    cbar.set_ticklabels(["0", "0.5", "1", "1.5"])
    ax_cb.tick_params(axis="y", length=3.0, width=0.9, color="#FFFFFF", labelcolor="#111111",
                      labelsize=12.0, pad=3.5, direction="in")
    # Crisp white inner tick lines across edges (just like ComplexHeatmap in Cancer Cell!)
    for tv in [0.0, 0.5, 1.0, 1.5]:
        ax_cb.plot([0.0, 0.30], [tv, tv], color="#FFFFFF", linewidth=1.3, clip_on=False)
        ax_cb.plot([0.70, 1.0], [tv, tv], color="#FFFFFF", linewidth=1.3, clip_on=False)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
