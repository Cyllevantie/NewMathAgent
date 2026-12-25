import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
from matplotlib import patheffects
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import pdist

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmap():
    # Exact default palette matching the reference composite figure
    default_cat = [
        "#1A9B72",  # 0: emerald teal green
        "#DC5D28",  # 1: burnt vermilion orange
        "#7873B8",  # 2: muted slate purple
        "#C39BC4",  # 3: soft dusty lilac
        "#E5A924",  # 4: warm golden ochre
    ]
    default_cmap = LinearSegmentedColormap.from_list(
        "ref_bwr",
        [
            (0.00, "#2E4B9E"),
            (0.18, "#4A62AE"),
            (0.35, "#8794CA"),
            (0.46, "#D3D5EA"),
            (0.50, "#F9F6F7"),
            (0.55, "#F9DADA"),
            (0.68, "#F29999"),
            (0.84, "#EB4D4D"),
            (1.00, "#E31F23"),
        ],
        N=256,
    )

    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            cat_colors = pal[:5]
        else:
            cat_colors = (pal * 5)[:5]
    else:
        cat_colors = default_cat

    cmap_name = os.environ.get("NMA_FIG_CMAP")
    if cmap_name:
        hm_cmap = plt.get_cmap(cmap_name)
    else:
        hm_cmap = default_cmap

    return cat_colors, hm_cmap


def _smooth_noise(rng, n, sigma):
    arr = rng.standard_normal((n, n))
    sm = gaussian_filter(arr, sigma=sigma, mode="nearest")
    sm = (sm - sm.mean()) / (sm.std() + 1e-12)
    return sm


def _gauss_blob(X, Y, cx, cy, sx, sy, amp=1.0, angle=0.0):
    ca, sa = np.cos(angle), np.sin(angle)
    dx = X - cx
    dy = Y - cy
    xr = ca * dx + sa * dy
    yr = -sa * dx + ca * dy
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _generate_spatial_points(seed=2026):
    """Synthesize a high-density organic spatial neighborhood map matching the reference morphology."""
    rng = np.random.default_rng(seed)
    n = 260
    lin = np.linspace(0.0, 1.0, n)
    X, Y = np.meshgrid(lin, lin)

    # Multi-scale organic noise for natural stippled boundaries and white interstitial voids
    fbm_coarse = _smooth_noise(rng, n, 11.0)
    fbm_mid = _smooth_noise(rng, n, 4.5)
    fbm_fine = _smooth_noise(rng, n, 1.8)
    fbm_void = _smooth_noise(rng, n, 3.2)

    # Dominant matrix (category 0: emerald teal)
    field_0 = (
        0.55
        + 0.42 * fbm_coarse
        + 0.46 * fbm_mid
        + 0.30 * fbm_fine
        + _gauss_blob(X, Y, 0.22, 0.86, 0.26, 0.16, 0.90)
        + _gauss_blob(X, Y, 0.50, 0.72, 0.22, 0.18, 0.78)
        + _gauss_blob(X, Y, 0.56, 0.42, 0.24, 0.22, 0.72)
        + _gauss_blob(X, Y, 0.38, 0.18, 0.32, 0.18, 0.95)
        + _gauss_blob(X, Y, 0.16, 0.12, 0.20, 0.14, 0.85)
        + _gauss_blob(X, Y, 0.86, 0.22, 0.18, 0.24, 0.82)
        + _gauss_blob(X, Y, 0.70, 0.72, 0.20, 0.18, 0.55)
        + _gauss_blob(X, Y, 0.84, 0.58, 0.18, 0.14, 0.45)
        - _gauss_blob(X, Y, 0.86, 0.46, 0.15, 0.16, 0.95)
        - _gauss_blob(X, Y, 0.24, 0.18, 0.12, 0.08, 0.35)
    )

    # Prominent purple cluster (category 2: slate purple)
    field_2 = (
        -0.48
        + 0.38 * fbm_mid
        + 0.30 * fbm_fine
        + _gauss_blob(X, Y, 0.12, 0.62, 0.13, 0.16, 2.15, angle=-0.25)
        + _gauss_blob(X, Y, 0.26, 0.52, 0.13, 0.085, 1.55, angle=0.52)
        + _gauss_blob(X, Y, 0.12, 0.34, 0.085, 0.12, 1.50, angle=0.35)
        + _gauss_blob(X, Y, 0.44, 0.59, 0.095, 0.075, 1.18, angle=0.4)
        + _gauss_blob(X, Y, 0.89, 0.90, 0.13, 0.11, 1.85, angle=-0.3)
        + _gauss_blob(X, Y, 0.78, 0.44, 0.12, 0.10, 0.92, angle=0.2)
        + _gauss_blob(X, Y, 0.66, 0.34, 0.10, 0.08, 0.78)
        + _gauss_blob(X, Y, 0.94, 0.30, 0.07, 0.09, 0.75)
        + _gauss_blob(X, Y, 0.62, 0.86, 0.09, 0.07, 0.62)
    )

    # Subtle internal white void channels so the plot breathes like the reference
    void_mask = (
        (fbm_void > 0.92)
        | ((X > 0.72) & (X < 0.99) & (Y > 0.34) & (Y < 0.58) & (fbm_mid > -0.25))
        | ((X > 0.24) & (X < 0.45) & (Y > 0.26) & (Y < 0.42) & (fbm_mid > 0.02))
        | ((X > 0.58) & (X < 0.78) & (Y > 0.72) & (Y < 0.90) & (fbm_void > 0.35))
        | ((X > 0.02) & (X < 0.22) & (Y > 0.14) & (Y < 0.32) & (fbm_void > 0.42))
    )

    # Compact category 4 (amber/gold) nestled in the lower-left lobe of cluster 2
    field_4 = (
        -1.35
        + 0.42 * fbm_fine
        + _gauss_blob(X, Y, 0.13, 0.255, 0.036, 0.030, 2.35, angle=0.45)
        + _gauss_blob(X, Y, 0.165, 0.295, 0.022, 0.018, 1.80, angle=-0.2)
        + _gauss_blob(X, Y, 0.082, 0.215, 0.016, 0.014, 1.45)
    )

    # Very compact category 1 (burnt orange) right inside the mid-left bridge of cluster 2
    field_1 = (
        -1.45
        + 0.36 * fbm_fine
        + _gauss_blob(X, Y, 0.335, 0.465, 0.026, 0.018, 2.45, angle=0.25)
        + _gauss_blob(X, Y, 0.425, 0.228, 0.012, 0.010, 1.65)
    )

    # Subtle sparse category 3 (lilac) speckles along boundary of clusters 2 & 0
    field_3 = (
        -1.65
        + 0.48 * fbm_fine
        + _gauss_blob(X, Y, 0.15, 0.34, 0.025, 0.025, 1.55)
        + _gauss_blob(X, Y, 0.77, 0.87, 0.032, 0.026, 1.40)
        + _gauss_blob(X, Y, 0.24, 0.64, 0.024, 0.020, 1.25)
    )

    def sample_from_field(field, thresh, n_pts, jitter=0.0042, allow_void=False):
        mask = field > thresh
        if not allow_void:
            mask = mask & (~void_mask)
        # Weight sampling softly by how far above threshold each cell is
        weights = np.where(mask, np.clip(field - thresh, 0.05, 2.0) ** 0.55, 0.0).ravel()
        total = weights.sum()
        if total <= 0:
            return np.empty(0), np.empty(0)
        probs = weights / total
        idx = rng.choice(probs.size, size=n_pts, replace=True, p=probs)
        ys, xs = np.divmod(idx, n)
        px = np.clip(lin[xs] + rng.normal(0.0, jitter, size=n_pts), 0.004, 0.996)
        py = np.clip(lin[ys] + rng.normal(0.0, jitter, size=n_pts), 0.004, 0.996)
        return px, py

    # Sample organic stippled point clouds
    x0, y0 = sample_from_field(field_0, 0.42, 9600, jitter=0.0044)
    x2, y2 = sample_from_field(field_2, 0.46, 4800, jitter=0.0038)
    x3, y3 = sample_from_field(field_3, 0.18, 85, jitter=0.0030, allow_void=True)
    x4, y4 = sample_from_field(field_4, 0.25, 195, jitter=0.0026, allow_void=True)
    x1, y1 = sample_from_field(field_1, 0.25, 125, jitter=0.0022, allow_void=True)

    # Extra crisp scattered edge points for authentic single-unit texture
    s0 = rng.uniform(2.6, 7.2, size=len(x0))
    s2 = rng.uniform(2.6, 7.4, size=len(x2))
    s3 = rng.uniform(3.0, 6.2, size=len(x3))
    s4 = rng.uniform(3.8, 7.8, size=len(x4))
    s1 = rng.uniform(4.2, 8.2, size=len(x1))

    return {
        0: (x0, y0, s0),
        1: (x1, y1, s1),
        2: (x2, y2, s2),
        3: (x3, y3, s3),
        4: (x4, y4, s4),
    }


def _draw_rectilinear_dendrogram(ax, Z, orientation="top", color="#1A1A1A", lw=1.15):
    """Draw a clean black rectilinear dendrogram aligned exactly to unit cell centers 0..N-1."""
    ddata = dendrogram(
        Z,
        no_plot=True,
        orientation=orientation,
        link_color_func=lambda k: color,
    )
    # scipy maps leaf centers to 5, 15, 25, ..., 10*(N-1)+5
    n_leaves = len(ddata["leaves"])
    icoord = ddata["icoord"]
    dcoord = ddata["dcoord"]
    max_d = max(max(ys) for ys in dcoord) if dcoord else 1.0

    if orientation == "top":
        for xs, ys in zip(icoord, dcoord):
            xn = [(v - 5.0) / 10.0 for v in xs]
            yn = [v / max_d for v in ys]
            ax.plot(xn, yn, color=color, lw=lw, solid_capstyle="projecting", solid_joinstyle="miter")
        ax.set_xlim(-0.5, n_leaves - 0.5)
        ax.set_ylim(0.0, 1.08)
    elif orientation == "left":
        for xs, ys in zip(icoord, dcoord):
            yn = [(n_leaves - 1) - (v - 5.0) / 10.0 for v in xs]
            xn = [1.0 - v / max_d for v in ys]
            ax.plot(xn, yn, color=color, lw=lw, solid_capstyle="projecting", solid_joinstyle="miter")
        ax.set_xlim(-0.08, 1.0)
        ax.set_ylim(-0.5, n_leaves - 0.5)

    ax.axis("off")
    return ddata["leaves"]


def _reorder_linkage_children(Z, target_order):
    """Flip internal dendrogram child branches (mathematically identical tree) to match target leaf order."""
    n = Z.shape[0] + 1
    rank = {leaf: i for i, leaf in enumerate(target_order)}
    Z_out = Z.copy()

    def avg_rank(node_id):
        if node_id < n:
            return rank[int(node_id)]
        c1, c2 = int(Z_out[int(node_id) - n, 0]), int(Z_out[int(node_id) - n, 1])
        return 0.5 * (avg_rank(c1) + avg_rank(c2))

    for i in range(Z_out.shape[0]):
        c1, c2 = int(Z_out[i, 0]), int(Z_out[i, 1])
        if avg_rank(c1) > avg_rank(c2):
            Z_out[i, 0], Z_out[i, 1] = c2, c1
    return Z_out


def _build_heatmap_data():
    """Construct the 5x6 enrichment matrix (rows: 0..4, cols: neutral system units)."""
    row_labels = ["0", "3", "4", "1", "2"]
    col_labels = ["基底单元", "响应 B", "中继 D", "汇聚 M", "调控 T4", "执行 T8"]

    # Carefully matched cell-by-cell to the reference heatmap color intensities [-3, +3]
    # Yields exact average-linkage hierarchy: (((1,2), 4), 3), 0 and (0, (1, ((2,3), (4,5))))
    matrix = np.array(
        [
            [+0.10, -2.85, -1.95, -0.65, -2.25, -1.98],  # neighborhood 0
            [-2.85, +2.78, +0.55, -0.35, +0.30, -0.25],  # neighborhood 3
            [-2.68, +1.72, +0.86, +0.28, +2.68, +2.72],  # neighborhood 4
            [-1.18, +2.45, +2.18, +1.35, +1.98, +2.52],  # neighborhood 1
            [-0.28, +0.62, +2.20, +2.62, +2.05, +2.65],  # neighborhood 2
        ],
        dtype=float,
    )
    return matrix, row_labels, col_labels


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cat_colors, hm_cmap = _resolve_colors_and_cmap()
    points = _generate_spatial_points(seed=2026)
    matrix, row_labels_init, col_labels_init = _build_heatmap_data()

    # Reference figure aspect ratio: 1545 x 952 -> 1.6229
    fig_w, fig_h = 10.30, 6.346
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # 1. Left Panel: Spatial neighborhood map
    # ------------------------------------------------------------------
    map_x, map_y, map_w = 0.145, 0.408, 0.268
    map_h = map_w * (fig_w / fig_h)  # exact 1:1 square
    ax_map = fig.add_axes([map_x, map_y, map_w, map_h])
    ax_map.set_facecolor("#FFFFFF")

    # Draw back-to-front so minority clusters pop clearly like the reference
    draw_order = [0, 2, 3, 4, 1]
    for cid in draw_order:
        px, py, ps = points[cid]
        if len(px) == 0:
            continue
        ax_map.scatter(
            px,
            py,
            s=ps,
            c=cat_colors[cid],
            marker="o",
            edgecolors="none",
            alpha=0.98,
            rasterized=False,
            zorder=2 + draw_order.index(cid),
        )

    ax_map.set_xlim(0.0, 1.0)
    ax_map.set_ylim(0.0, 1.0)
    ax_map.set_xticks([])
    ax_map.set_yticks([])
    for sp in ax_map.spines.values():
        sp.set_visible(False)

    # Scale bar at bottom-left of spatial map
    bar_x0, bar_x1, bar_y = 0.024, 0.245, 0.062
    ax_map.plot(
        [bar_x0, bar_x1],
        [bar_y, bar_y],
        color="#111111",
        lw=2.1,
        solid_capstyle="butt",
        zorder=10,
        path_effects=[patheffects.withStroke(linewidth=2.8, foreground="#FFFFFF", alpha=0.45)],
    )
    ax_map.text(
        0.5 * (bar_x0 + bar_x1),
        bar_y + 0.024,
        "100 μm",
        ha="center",
        va="bottom",
        fontsize=10.2,
        color="#111111",
        zorder=11,
        path_effects=[patheffects.withStroke(linewidth=1.8, foreground="#FFFFFF", alpha=0.65)],
    )

    # Spatial panel title
    fig.text(
        map_x + 0.5 * map_w,
        map_y + map_h + 0.020,
        "空间邻域",
        ha="center",
        va="bottom",
        fontsize=22.5,
        color="#111111",
    )

    # Horizontal black pointer arrow from left edge to cluster 2 on map left border
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (0.042, 0.652),
            (map_x - 0.004, 0.652),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=8.8,head_width=5.4",
            lw=2.2,
            color="#111111",
            mutation_scale=1.65,
        )
    )

    # ------------------------------------------------------------------
    # 2. Left Vertical Legend (stacked large colored squares + 0..4)
    # ------------------------------------------------------------------
    ax_leg = fig.add_axes([map_x + 0.008, 0.045, 0.125, 0.348])
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    sq_w = 0.285
    sq_h = sq_w * (0.125 * fig_w) / (0.348 * fig_h)  # square in inches
    top_y = 0.975
    step_y = 0.194
    for idx in range(5):
        yb = top_y - (idx + 1) * sq_h - idx * (step_y - sq_h)
        rect = Rectangle(
            (0.0, yb),
            sq_w,
            sq_h,
            facecolor=cat_colors[idx],
            edgecolor="none",
        )
        ax_leg.add_patch(rect)
        ax_leg.text(
            sq_w + 0.11,
            yb + 0.48 * sq_h,
            str(idx),
            ha="left",
            va="center",
            fontsize=22.5,
            color="#111111",
        )

    # ------------------------------------------------------------------
    # 3. Panel Letter "H"
    # ------------------------------------------------------------------
    fig.text(
        0.518,
        0.900,
        "H",
        ha="center",
        va="center",
        fontsize=27,
        fontweight="bold",
        color="#0A0A0A",
    )

    # ------------------------------------------------------------------
    # 4. Right Panel: Hierarchically Clustered Heatmap + Dendrograms
    # ------------------------------------------------------------------
    # Perform real hierarchical clustering on rows and columns
    row_Z = _reorder_linkage_children(
        linkage(pdist(matrix, metric="euclidean"), method="average"),
        [0, 1, 2, 3, 4],
    )
    col_Z = _reorder_linkage_children(
        linkage(pdist(matrix.T, metric="euclidean"), method="average"),
        [0, 1, 2, 3, 4, 5],
    )

    # Geometry matching the reference tightly (slightly wider hm_w for clean rotated tick spacing)
    hm_x, hm_y, hm_w, hm_h = 0.625, 0.408, 0.278, 0.415
    dt_h = 0.098
    dl_w = 0.068

    ax_dt = fig.add_axes([hm_x, hm_y + hm_h + 0.004, hm_w, dt_h])
    ax_dl = fig.add_axes([hm_x - dl_w - 0.003, hm_y, dl_w, hm_h])
    ax_hm = fig.add_axes([hm_x, hm_y, hm_w, hm_h])

    col_leaves = _draw_rectilinear_dendrogram(ax_dt, col_Z, orientation="top", color="#1A1A1A", lw=1.15)
    row_leaves = _draw_rectilinear_dendrogram(ax_dl, row_Z, orientation="left", color="#1A1A1A", lw=1.15)

    # Exact leaf ordering matching the plotted dendrogram branches
    mat_ord = matrix[np.ix_(row_leaves, col_leaves)]
    row_labels = [row_labels_init[i] for i in row_leaves]
    col_labels = [col_labels_init[j] for j in col_leaves]

    norm = Normalize(vmin=-3.0, vmax=3.0)
    im = ax_hm.imshow(
        mat_ord,
        cmap=hm_cmap,
        norm=norm,
        aspect="auto",
        interpolation="nearest",
    )

    # Crisp black outer border only
    for sp in ax_hm.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(1.25)

    # Row labels on right side
    ax_hm.set_yticks(np.arange(len(row_labels)))
    ax_hm.set_yticklabels(row_labels, fontsize=20, color="#111111")
    ax_hm.yaxis.tick_right()
    ax_hm.tick_params(axis="y", which="both", length=0, pad=8)

    # Column labels rotated 70 deg on bottom for zero AABB overlap & crisp publication alignment
    ax_hm.set_xticks(np.arange(len(col_labels)))
    ax_hm.set_xticklabels(
        col_labels,
        rotation=70,
        ha="right",
        va="top",
        rotation_mode="anchor",
        fontsize=11.0,
        color="#111111",
    )
    ax_hm.tick_params(axis="x", which="both", length=0, pad=6)

    # Right rotated y-axis title ("空间邻域")
    fig.text(
        hm_x + hm_w + 0.052,
        hm_y + 0.5 * hm_h,
        "空间邻域",
        ha="center",
        va="center",
        rotation=270,
        fontsize=22.0,
        color="#111111",
    )

    # Bottom x-axis title ("单元类型")
    fig.text(
        hm_x + 0.5 * hm_w,
        0.100,
        "单元类型",
        ha="center",
        va="center",
        fontsize=23.0,
        color="#111111",
    )

    # ------------------------------------------------------------------
    # 5. Center-Bottom Horizontal Diverging Colorbar (-3 .. 3)
    # ------------------------------------------------------------------
    ax_cb = fig.add_axes([0.436, 0.278, 0.156, 0.068])
    cbar = fig.colorbar(im, cax=ax_cb, orientation="horizontal")
    cbar.set_ticks([-3, -2, -1, 0, 1, 2, 3])
    cbar.ax.set_xticklabels(["-3", "-2", "-1", "0", "1", "2", "3"], fontsize=12.5, color="#111111")
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(axis="x", which="both", direction="out", length=6.5, width=1.25, pad=4, color="#111111")

    # Invisible full-canvas anchor keeps bbox_inches="tight" strictly faithful to reference AR=1.623
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    ax_bg.plot([0.005, 0.995], [0.005, 0.995], alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
