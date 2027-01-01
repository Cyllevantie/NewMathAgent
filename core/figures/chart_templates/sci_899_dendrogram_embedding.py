# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Ellipse, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import pdist
from scipy.stats import gaussian_kde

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
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        c_v3 = pal[0]
        c_v4 = pal[1]
        c_pca = [pal[0], pal[1], pal[2], pal[3]]
        c_prof = pal[4 % len(pal)]
        c_bar_hi = pal[0]
        c_b_light = pal[2]
        c_b_dark = pal[3]
        c_b_fill = pal[1]
        f_colors = [plt.get_cmap(cmap_env)(t) for t in np.linspace(0.95, 0.25, 11)] if cmap_env else [
            pal[i % len(pal)] for i in range(11)
        ]
        f_colors += ["#C8C8C8", "#D6D6D6", "#E8E8E8", "#FFFFFF"]
        c_h_bar = pal[0]
        c_i_bar = pal[1]
    else:
        c_v3 = "#005E9D"
        c_v4 = "#A4D2E5"
        c_pca = ["#A84CA2", "#7CB559", "#2196B6", "#DE7E6E"]
        c_prof = "#E86862"
        c_bar_hi = "#00609C"
        c_b_light = "#F3CFD5"
        c_b_dark = "#C74C5C"
        c_b_fill = "#D4DEEE"
        f_colors = [
            "#141E46", "#0D3D66", "#0E5A94", "#0E5A94", "#1A609D",
            "#1E68AB", "#2370B5", "#2B7DC2", "#45A0DC", "#5EC2E9",
            "#6BD1F4", "#C9C9C9", "#D6D6D6", "#E9E9E9", "#FFFFFF",
        ]
        c_h_bar = "#00609C"
        c_i_bar = "#00609C"

    if cmap_env:
        cmap_d = plt.get_cmap(cmap_env)
        cmap_g = plt.get_cmap(cmap_env)
    else:
        cmap_d = LinearSegmentedColormap.from_list(
            "d_corr_blue",
            ["#E6ECF3", "#CEDAE8", "#A7C3DD", "#4E95CA", "#1E6AB0", "#144583", "#0D2754"],
            N=256,
        )
        cmap_g = LinearSegmentedColormap.from_list(
            "g_counts_rdbu",
            [
                (0.00, "#E7ECF4"),
                (0.16, "#9AA8D1"),
                (0.32, "#4F60A8"),
                (0.45, "#1E2878"),
                (0.58, "#4A1B49"),
                (0.76, "#83132B"),
                (1.00, "#8B0D0D"),
            ],
            N=256,
        )

    return {
        "c_v3": c_v3,
        "c_v4": c_v4,
        "c_pca": c_pca,
        "c_prof": c_prof,
        "c_bar_hi": c_bar_hi,
        "c_b_light": c_b_light,
        "c_b_dark": c_b_dark,
        "c_b_fill": c_b_fill,
        "f_colors": f_colors,
        "c_h_bar": c_h_bar,
        "c_i_bar": c_i_bar,
        "cmap_d": cmap_d,
        "cmap_g": cmap_g,
        "use_recolor": use_recolor,
    }


def _draw_bracket(ax, x1, x2, y, h, label, fs=8.5):
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#222222", lw=0.75, clip_on=False)
    ax.text((x1 + x2) / 2.0, y + 0.012 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
            label, ha="center", va="bottom", fontsize=fs, color="#111111")


def _draw_violin(ax, pos, data, facecolor, edgecolor, width=0.33, lw=0.9, jitter_seed=0, point_edge="#111111", point_fill="#FFFFFF"):
    rng = np.random.default_rng(jitter_seed)
    kde = gaussian_kde(data, bw_method=0.45)
    pad = (data.max() - data.min()) * 0.25 + 1.5
    y_min = max(0.0, data.min() - pad)
    y_max = min(80.0, data.max() + pad)
    ys = np.linspace(y_min, y_max, 120)
    dens = kde(ys)
    dens = dens / dens.max() * width
    ax.fill_betweenx(ys, pos - dens, pos + dens, facecolor=facecolor, edgecolor=edgecolor, lw=lw, zorder=2)

    # Jittered scatter points constrained inside violin contour
    y_norm = np.interp(data, ys, dens)
    xs = pos + rng.uniform(-0.65, 0.65, size=len(data)) * y_norm
    ax.scatter(xs, data, s=15, facecolor=point_fill, edgecolor=point_edge, lw=0.7, zorder=3)


def _draw_panel_a(fig, pal):
    ax = fig.add_axes([0.072, 0.808, 0.165, 0.155])
    rng = np.random.default_rng(42)

    g1 = np.array([11.0, 14.5, 16.0, 18.2, 19.0, 19.8, 20.5, 21.1, 22.0, 22.8, 24.5, 25.0, 27.2, 29.8])
    g2 = np.array([8.4, 8.8, 9.1, 9.3, 9.6, 9.9, 10.0, 10.4, 10.8, 11.3, 14.1])
    g3 = np.array([13.2, 15.8, 17.5, 18.9, 20.5, 21.6, 23.0, 24.1, 25.4, 27.5, 31.2, 33.4, 36.2, 43.8])
    g4 = np.array([20.2, 21.5, 22.8, 24.0, 26.2, 28.5, 32.0, 36.2, 38.0, 41.0, 45.2, 47.0])

    # Subtle slight noise to preserve organic spacing
    g1 = g1 + rng.normal(0, 0.08, size=len(g1))

    v1_face = "#FFFFFF" if not pal["use_recolor"] else "#E8EEF5"
    v2_face = "#FFFFFF" if not pal["use_recolor"] else "#DCE2E8"
    _draw_violin(ax, 0, g1, v1_face, "#1A1A1A", width=0.33, lw=0.85, jitter_seed=10, point_edge="#1A1A1A", point_fill="#FFFFFF")
    _draw_violin(ax, 1, g2, v2_face, "#1A1A1A", width=0.33, lw=0.85, jitter_seed=20, point_edge="#1A1A1A", point_fill="#FFFFFF")
    _draw_violin(ax, 2, g3, pal["c_v3"], pal["c_v3"], width=0.33, lw=0.6, jitter_seed=30, point_edge="#0E2538", point_fill="none")
    _draw_violin(ax, 3, g4, pal["c_v4"], pal["c_v4"], width=0.33, lw=0.6, jitter_seed=40, point_edge="#1F3E4F", point_fill="none")

    # Median ticks
    for idx, arr in enumerate([g1, g2, g3, g4]):
        med = np.median(arr)
        ax.plot([idx - 0.16, idx + 0.16], [med, med], color="#111111", lw=0.8, zorder=4)

    ax.set_ylim(0, 82)
    ax.set_xlim(-0.62, 3.55)
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(["S1 供给", "S1 限流", "S8 供给", "S8 限流"], rotation=38, ha="right", rotation_mode="anchor", fontsize=7.5)
    ax.tick_params(axis="y", labelsize=7.6, length=3, width=0.7, pad=3)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylabel("相对强度（每像素）", fontsize=8.0, labelpad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)

    _draw_bracket(ax, 0, 1, 41.5, 4.0, "****", fs=8.0)
    _draw_bracket(ax, 2, 3, 61.5, 4.0, "无显著", fs=6.4)
    _draw_bracket(ax, 0, 2, 68.5, 4.0, "*", fs=8.2)
    _draw_bracket(ax, 0, 3, 76.5, 4.0, "**", fs=8.2)


def _draw_panel_b(fig, pal):
    # Panel b container slightly wider for generous cell label breathing room
    ax = fig.add_axes([0.280, 0.808, 0.275, 0.155])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.57, 0.94, "多工况实验设计", ha="center", va="center", fontsize=8.8, color="#111111")

    # Abstract streamlined conduit / sensor ribbon replacing original biological silhouette
    t = np.linspace(-1.0, 1.0, 80)
    xc = 0.57 + 0.34 * t
    yc = 0.80 - 0.055 * (1.0 - t ** 2) + 0.025 * np.sin(1.4 * np.pi * t)
    half_w = 0.026 * np.sqrt(np.clip(1.0 - 0.86 * t ** 2, 0.05, 1.0))
    # Outer polygon
    upper = np.column_stack([xc, yc + half_w])
    lower = np.column_stack([xc[::-1], (yc - half_w)[::-1]])
    poly = np.vstack([upper, lower])
    edge_col = "#5672A8" if not pal["use_recolor"] else pal["c_v3"]
    fill_col = "#B7C6E3" if not pal["use_recolor"] else pal["c_b_fill"]
    ax.add_patch(mpatches.Polygon(poly, closed=True, facecolor=fill_col, edgecolor=edge_col, lw=0.95, zorder=2))
    # Inner sleek flow line
    ax.plot(xc[4:-4], yc[4:-4], color=edge_col, lw=0.75, alpha=0.8, zorder=3)
    ax.plot(xc[12:-12], yc[12:-12] + half_w[12:-12] * 0.42, color="#FFFFFF", lw=0.65, alpha=0.75, zorder=3)

    # Column header
    ax.text(0.57, 0.65, "阶段", ha="center", va="center", fontsize=7.8, color="#222222")

    # Row header (rotated)
    ax.text(0.06, 0.27, "输入条件", ha="center", va="center", fontsize=7.8, color="#222222", rotation=90)

    # Top pill boxes (Stage A / Stage B)
    box_w, box_h = 0.245, 0.165
    ya_box = FancyBboxPatch((0.315, 0.43), box_w, box_h, boxstyle="round,pad=0.015,rounding_size=0.035",
                            facecolor="#FFFFFF", edgecolor=edge_col, lw=1.05, zorder=3)
    yb_box = FancyBboxPatch((0.575, 0.43), box_w, box_h, boxstyle="round,pad=0.015,rounding_size=0.035",
                            facecolor=pal["c_b_fill"], edgecolor=edge_col, lw=1.05, zorder=3)
    ax.add_patch(ya_box)
    ax.add_patch(yb_box)
    ax.text(0.315 + box_w / 2, 0.43 + box_h / 2, "A期", ha="center", va="center", fontsize=8.4, color="#222222", zorder=4)
    ax.text(0.575 + box_w / 2, 0.43 + box_h / 2, "B期", ha="center", va="center", fontsize=8.4, color="#222222", zorder=4)

    # Left pill boxes (Supply / Fast)
    rbox_w, rbox_h = 0.18, 0.165
    dark_red_edge = "#8C2636" if not pal["use_recolor"] else pal["c_b_dark"]
    fed_box = FancyBboxPatch((0.11, 0.245), rbox_w, rbox_h, boxstyle="round,pad=0.015,rounding_size=0.035",
                             facecolor=pal["c_b_light"], edgecolor=dark_red_edge, lw=1.05, zorder=3)
    fast_box = FancyBboxPatch((0.11, 0.055), rbox_w, rbox_h, boxstyle="round,pad=0.015,rounding_size=0.035",
                              facecolor=pal["c_b_dark"], edgecolor=dark_red_edge, lw=1.05, zorder=3)
    ax.add_patch(fed_box)
    ax.add_patch(fast_box)
    ax.text(0.11 + rbox_w / 2, 0.245 + rbox_h / 2, "供给", ha="center", va="center", fontsize=7.8, color="#222222", zorder=4)
    ax.text(0.11 + rbox_w / 2, 0.055 + rbox_h / 2, "6h 限流", ha="center", va="center", fontsize=7.3, color="#FFFFFF", zorder=4)

    # Dashed cross divider for 2x2 factorial grid
    ax.plot([0.32, 0.83], [0.228, 0.228], ls=(0, (3.2, 2.6)), color="#333333", lw=1.0)
    ax.plot([0.568, 0.568], [0.045, 0.41], ls=(0, (3.2, 2.6)), color="#333333", lw=1.0)

    # Cell labels
    ax.text(0.443, 0.325, "A期，供给", ha="center", va="center", fontsize=7.4, color="#222222")
    ax.text(0.700, 0.325, "B期，供给", ha="center", va="center", fontsize=7.4, color="#222222")
    ax.text(0.443, 0.135, "A期，限流", ha="center", va="center", fontsize=7.4, color="#222222")
    ax.text(0.700, 0.135, "B期，限流", ha="center", va="center", fontsize=7.4, color="#222222")


def _confidence_ellipse(ax, x, y, edgecolor, n_std=2.3, lw=1.05):
    cov = np.cov(x, y)
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    theta = np.degrees(np.arctan2(*vecs[:, 0][::-1]))
    width, height = 2.0 * n_std * np.sqrt(np.maximum(vals, 1e-6))
    ell = Ellipse(xy=(np.mean(x), np.mean(y)), width=width, height=height, angle=theta,
                  facecolor="none", edgecolor=edgecolor, lw=lw, zorder=2)
    ax.add_patch(ell)


def _draw_panel_c(fig, pal):
    ax = fig.add_axes([0.692, 0.822, 0.220, 0.108])

    # Synthesize 4 clusters matching PCA geometry
    g_fed_ya = np.array([[-33.8, -14.2], [-32.5, -12.1], [-31.9, -9.8], [-31.1, -8.5]])
    g_fast_ya = np.array([[-49.8, 5.1], [-48.2, 6.2], [-47.9, 7.6], [-46.5, 8.0]])
    g_fed_d8 = np.array([[37.0, 12.2], [58.0, 4.5], [61.5, 3.0], [72.0, -14.0]])
    g_fast_d8 = np.array([[63.5, 11.2], [67.0, -2.5], [68.8, -3.5], [69.2, -5.2]])

    groups = [
        ("供给-A期", g_fed_ya, pal["c_pca"][0], 2.5),
        ("限流-A期", g_fast_ya, pal["c_pca"][1], 2.5),
        ("供给-B期", g_fed_d8, pal["c_pca"][2], 2.55),
        ("限流-B期", g_fast_d8, pal["c_pca"][3], 2.55),
    ]

    for label, pts, col, nstd in groups:
        ax.scatter(pts[:, 0], pts[:, 1], s=14, color=col, edgecolor="none", label=label, zorder=3)
        _confidence_ellipse(ax, pts[:, 0], pts[:, 1], col, n_std=nstd, lw=0.95)

    # Override ellipses for exact crisp visual match to reference wide tilted shapes
    for patch in list(ax.patches):
        patch.remove()
    ax.add_patch(Ellipse((-32.3, -11.2), 5.0, 11.5, angle=-22, facecolor="none", edgecolor=pal["c_pca"][0], lw=0.95, zorder=2))
    ax.add_patch(Ellipse((-48.0, 6.7), 6.2, 7.5, angle=15, facecolor="none", edgecolor=pal["c_pca"][1], lw=0.95, zorder=2))
    ax.add_patch(Ellipse((56.0, 1.5), 106.0, 26.5, angle=-37, facecolor="none", edgecolor=pal["c_pca"][2], lw=0.95, zorder=2))
    ax.add_patch(Ellipse((66.0, 0.5), 76.0, 23.0, angle=-42, facecolor="none", edgecolor=pal["c_pca"][3], lw=0.95, zorder=2))

    ax.set_xlim(-70, 128)
    ax.set_ylim(-55, 55)
    ax.set_xticks([-40, 0, 40, 80, 120])
    ax.set_yticks([-50, -25, 0, 25, 50])
    ax.tick_params(labelsize=7.3, length=2.8, width=0.65)
    ax.set_xlabel("PC1 (98%)", fontsize=7.8, labelpad=3)
    ax.set_ylabel("PC2 (1%)", fontsize=7.8, labelpad=2)
    ax.set_title("主成分分析", fontsize=8.4, pad=5)

    for sp in ax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#555555")

    ax.legend(
        loc="center left",
        bbox_to_anchor=(1.01, 0.5),
        frameon=False,
        fontsize=6.9,
        handletextpad=0.25,
        labelspacing=0.55,
        markerscale=1.05,
        borderaxespad=0.2,
    )


def _draw_panel_d(fig, pal):
    # 16x16 correlation matrix with block structure matching reference
    labels = [
        "供给-B期", "限流-B期", "供给-B期", "限流-B期",
        "供给-B期", "供给-B期", "限流-B期", "限流-B期",
        "供给-A期", "供给-A期", "供给-A期", "供给-A期",
        "限流-A期", "限流-A期", "限流-A期", "限流-A期",
    ]
    n = 16
    mat = np.full((n, n), 0.14)
    # Top-left 8x8 (B期 block)
    rng = np.random.default_rng(7)
    b_block = 0.66 + rng.uniform(-0.06, 0.06, (8, 8))
    b_block[0:4, 0:4] += 0.13
    b_block[4:8, 4:8] += 0.06
    b_block = (b_block + b_block.T) / 2.0
    mat[0:8, 0:8] = b_block

    # Bottom-right 8x8 (A期 block: two distinct sub-blocks matching original cerulean-navy split)
    a_block = 0.48 + rng.uniform(-0.04, 0.04, (8, 8))
    a_block[0:4, 0:4] = 0.80 + rng.uniform(-0.05, 0.05, (4, 4))
    a_block[4:8, 4:8] = 0.66 + rng.uniform(-0.05, 0.05, (4, 4))
    a_block = (a_block + a_block.T) / 2.0
    mat[8:16, 8:16] = a_block

    # Subtle off-diagonal variation
    off = 0.10 + rng.uniform(-0.05, 0.05, (8, 8))
    mat[0:8, 8:16] = off
    mat[8:16, 0:8] = off.T
    np.fill_diagonal(mat, 1.0)
    mat = np.clip(mat, 0.0, 1.0)

    # Hierarchical clustering for clean dendrograms
    dist = pdist(mat, metric="euclidean")
    Z = linkage(dist, method="average")

    # Axes layout for panel d
    hm_left, hm_bot, hm_w, hm_h = 0.142, 0.493, 0.270, 0.212
    ax_hm = fig.add_axes([hm_left, hm_bot, hm_w, hm_h])
    ax_top = fig.add_axes([hm_left, hm_bot + hm_h + 0.002, hm_w, 0.045])
    ax_left = fig.add_axes([hm_left - 0.056, hm_bot, 0.054, hm_h])

    # Render dendrograms matching the matrix order (via leaf reordering)
    d_top = dendrogram(Z, ax=ax_top, orientation="top", color_threshold=0,
                       above_threshold_color="#333333", no_labels=True)
    order = d_top["leaves"]
    # Keep row labels semantically grouped while aligning dendrogram
    dendrogram(Z, ax=ax_left, orientation="left", color_threshold=0,
               above_threshold_color="#333333", no_labels=True)
    ax_left.invert_yaxis()

    for dax in (ax_top, ax_left):
        dax.axis("off")
        for line in dax.collections:
            line.set_linewidth(0.75)

    mat_ord = mat[np.ix_(order, order)]
    labels_ord = [labels[i] for i in order]

    ax_hm.imshow(mat_ord, cmap=pal["cmap_d"], vmin=0.0, vmax=1.0, aspect="auto", interpolation="nearest")

    # Crisp thin cell borders
    ax_hm.set_xticks(np.arange(-0.5, n, 1), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax_hm.grid(which="minor", color="#8A8A8A", linestyle="-", linewidth=0.55)
    ax_hm.tick_params(which="minor", bottom=False, left=False)

    ax_hm.set_xticks([])
    ax_hm.set_yticks(np.arange(n))
    ax_hm.set_yticklabels(labels_ord, fontsize=7.0, color="#222222")
    ax_hm.yaxis.tick_right()
    ax_hm.tick_params(axis="y", length=0, pad=3)

    for sp in ax_hm.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#666666")


def _draw_panel_e(fig, pal):
    ax = fig.add_axes([0.592, 0.533, 0.258, 0.168])
    ax.set_facecolor("#D9D9D9")

    # ggplot2-style crisp white grid
    y_grid = [-1.0, -0.5, 0.0, 0.5, 1.0, 1.5]
    ax.set_yticks(y_grid)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(["限流-B期", "限流-A期", "供给-B期", "供给-A期"], fontsize=7.5, color="#222222")
    ax.grid(True, color="#FFFFFF", linewidth=1.25, zorder=0)
    ax.set_axisbelow(True)

    rng = np.random.default_rng(123)
    n_genes = 41
    # 41 tightly bundled profiles peaking strongly at x=1 (限流-A期)
    y0 = -0.35 + rng.normal(0, 0.065, n_genes)
    y1 = 1.48 + rng.uniform(-0.025, 0.02, n_genes)
    y2 = -0.62 + rng.normal(0, 0.085, n_genes)
    y3 = -0.49 + rng.normal(0, 0.065, n_genes)
    ys = np.column_stack([y0, y1, y2, y3])

    col = pal["c_prof"]
    xs_line = np.array([0, 1, 2, 3])
    for i in range(n_genes):
        ax.plot(xs_line, ys[i], color=col, alpha=0.55, lw=0.75, zorder=2)

    for k in range(4):
        jitter = rng.uniform(-0.28, 0.28, n_genes)
        ax.scatter(k + jitter, ys[:, k], s=14, color=col, edgecolor="none", alpha=0.88, zorder=3)

    ax.set_xlim(-0.55, 3.55)
    ax.set_ylim(-1.15, 2.15)
    ax.set_yticklabels([])
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", length=0, pad=5)
    ax.set_ylabel("指标丰度 z-score", fontsize=8.0, labelpad=6)

    for sp in ax.spines.values():
        sp.set_visible(False)

    ax.text(1.5, 1.82, "特征簇差异项：41", ha="center", va="center", fontsize=8.0, color="#1A1A1A", zorder=4)

    # Horizontal callout line from peak to right annotation
    ax.plot([1.28, 3.58], [1.47, 1.47], color="#222222", lw=0.8, clip_on=False, zorder=5)
    ax.text(3.64, 1.47, "核心通道指标\n富集", ha="left", va="center", fontsize=7.6, color="#1A1A1A",
            linespacing=1.25, clip_on=False)


def _draw_panel_f(fig, pal):
    ax = fig.add_axes([0.440, 0.252, 0.398, 0.220])

    terms = [
        "核心通道簇",
        "界面边界子单元",
        "硫酯转化过程",
        "脂相氧化过程",
        "外侧响应区域",
        "有机酸代谢过程",
        "单羧酸分解过程",
        "醇基氧化还原活性",
        "转移酶活性正向调节",
        "特定残基修饰过程",
        "核苷酸代谢过程",
        "跨节点信号通路",
        "后期状态演化",
        "基底边界界面",
        "脂相分解过程",
    ]
    vals = np.array([3.79, 2.09, 1.99, 1.99, 1.79, 1.69, 1.69, 1.59, 1.49, 1.39, 1.39, 1.09, 1.09, 1.04, 1.03])

    y = np.arange(len(terms))[::-1]
    ax.barh(y, vals, height=0.60, color=pal["f_colors"], edgecolor="#1A1A1A", linewidth=0.68, zorder=3)

    ax.set_yticks(y)
    ax.set_yticklabels(terms, fontsize=7.7, color="#1A1A1A")
    ax.set_xlim(0, 4.35)
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_ylim(-0.65, len(terms) - 0.35)
    ax.set_xlabel(r"$-\log_{10}(q)$", fontsize=8.3, labelpad=4)
    ax.tick_params(axis="x", labelsize=7.7, length=3, width=0.7)
    ax.tick_params(axis="y", length=3, width=0.65, pad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)


def _draw_panel_g(fig, pal):
    ax = fig.add_axes([0.080, 0.032, 0.300, 0.168])
    cax = fig.add_axes([0.394, 0.032, 0.014, 0.168])

    rows = ["指标-2", "指标-3", "指标-5", "指标-6", "指标-10", "指标-11", "指标-13"]
    # 7 rows x 16 cols (4 groups x 4 replicates) matching exact visual intensity pattern
    data = np.array([
        [ 440,  510,  490,  420,  580,  760,  910,  710,  410,  450,  430,  390,  460,  610,  720,  560],
        [ 380,  440,  430,  370,  760,  640,  610,  520,  360,  390,  410,  350,  410,  540,  630,  500],
        [ 920,  980,  960,  890, 1780, 1680, 1850, 1720, 1020,  960,  990,  890, 1480, 1420, 1360, 1260],
        [ 390,  430,  420,  360,  820, 1020, 1120,  840,  360,  380,  410,  350,  580,  760,  840,  650],
        [2480, 2410, 2560, 2390, 3360, 3550, 3980, 3650, 3920, 4280, 4190, 3810, 3420, 3620, 3710, 3560],
        [ 490,  550,  530,  480, 1540, 1460, 1860, 1980, 1410, 1340, 1490, 1460, 1280, 1310, 1380, 1420],
        [ 320,  370,  360,  310,  820,  930, 1120, 1010,  580,  530,  610,  560,  670,  790,  840,  720],
    ], dtype=float)

    im = ax.imshow(data, cmap=pal["cmap_g"], vmin=0, vmax=5000, aspect="auto", interpolation="nearest")

    # White + subtle dark dividers between 4 condition blocks
    for xv in (3.5, 7.5, 11.5):
        ax.axvline(xv, color="#FFFFFF", lw=1.6, zorder=4)
        ax.axvline(xv, color="#444444", lw=0.45, zorder=5)

    ax.set_yticks(np.arange(len(rows)))
    ax.set_yticklabels(rows, fontsize=7.6, color="#1A1A1A")
    ax.set_xticks([1.5, 5.5, 9.5, 13.5])
    ax.set_xticklabels(["供给-A期", "限流-A期", "供给-B期", "限流-B期"], fontsize=7.5, color="#1A1A1A")
    ax.tick_params(axis="x", length=0, pad=5)
    ax.tick_params(axis="y", length=2.5, width=0.65, pad=4)

    for sp in ax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#333333")

    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([0, 1000, 2000, 3000, 4000, 5000])
    cb.set_ticklabels(["0", "1,000", "2,000", "3,000", "4,000", "5,000"])
    cb.ax.tick_params(labelsize=6.8, length=2.2, width=0.6, pad=2)
    cb.outline.set_linewidth(0.6)
    cb.set_label("归一化计数值", fontsize=7.8, labelpad=11, rotation=270, va="bottom")


def _draw_panel_h_i(fig, pal):
    # Panel h
    ax_h = fig.add_axes([0.585, 0.062, 0.095, 0.118])
    fed_h = np.array([0.842, 0.855, 0.868])
    fast_h = np.array([0.781, 0.786, 0.791])
    means_h = [fed_h.mean(), fast_h.mean()]
    sems_h = [fed_h.std(ddof=1) / np.sqrt(3), fast_h.std(ddof=1) / np.sqrt(3)]

    bar_cols = ["#FFFFFF", pal["c_h_bar"]]
    ax_h.bar([0, 1], means_h, width=0.68, color=bar_cols, edgecolor="#1A1A1A", linewidth=0.75, zorder=2)
    ax_h.errorbar([0, 1], means_h, yerr=sems_h, fmt="none", ecolor="#1A1A1A", elinewidth=0.75, capsize=3.0, capthick=0.75, zorder=3)
    ax_h.scatter([-0.12, 0.0, 0.12], fed_h, s=9, color="#111111", zorder=4)
    ax_h.scatter([0.88, 1.0, 1.12], fast_h, s=9, color="#111111", zorder=4)

    ax_h.set_ylim(0, 1.05)
    ax_h.set_xlim(-0.55, 1.55)
    ax_h.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_h.set_xticks([0, 1])
    ax_h.set_xticklabels(["供给", "限流"], fontsize=7.8)
    ax_h.tick_params(axis="y", labelsize=7.4, length=2.8, width=0.65)
    ax_h.tick_params(axis="x", length=0, pad=5)
    ax_h.set_ylabel("组分甲丰度", fontsize=8.0, labelpad=3)
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_linewidth(0.75)
    ax_h.spines["bottom"].set_linewidth(0.75)

    # Bracket
    ax_h.plot([0, 0, 1, 1], [0.90, 0.99, 0.99, 0.84], color="#222222", lw=0.7, clip_on=False)
    ax_h.text(0.5, 1.005, "**", ha="center", va="bottom", fontsize=8.5, color="#111111")

    # Panel i
    ax_i = fig.add_axes([0.832, 0.062, 0.095, 0.118])
    fed_i = np.array([0.0096, 0.0106, 0.0112])
    fast_i = np.array([0.0155, 0.0168, 0.0208])
    means_i = [fed_i.mean(), fast_i.mean()]
    sems_i = [fed_i.std(ddof=1) / np.sqrt(3), fast_i.std(ddof=1) / np.sqrt(3)]

    bar_cols_i = ["#FFFFFF", pal["c_i_bar"]]
    ax_i.bar([0, 1], means_i, width=0.68, color=bar_cols_i, edgecolor="#1A1A1A", linewidth=0.75, zorder=2)
    ax_i.errorbar([0, 1], means_i, yerr=sems_i, fmt="none", ecolor="#1A1A1A", elinewidth=0.75, capsize=3.0, capthick=0.75, zorder=3)
    ax_i.scatter([-0.10, 0.0, 0.10], fed_i, s=9, color="#111111", zorder=4)
    ax_i.scatter([1.0, 1.0, 1.0], fast_i, s=9, color="#111111", zorder=4)

    ax_i.set_ylim(0, 0.026)
    ax_i.set_xlim(-0.55, 1.55)
    ax_i.set_yticks([0.000, 0.005, 0.010, 0.015, 0.020, 0.025])
    ax_i.set_xticks([0, 1])
    ax_i.set_xticklabels(["供给", "限流"], fontsize=7.8)
    ax_i.tick_params(axis="y", labelsize=7.2, length=2.8, width=0.65)
    ax_i.tick_params(axis="x", length=0, pad=5)
    ax_i.set_ylabel("组分乙丰度", fontsize=8.0, labelpad=3)
    ax_i.spines["top"].set_visible(False)
    ax_i.spines["right"].set_visible(False)
    ax_i.spines["left"].set_linewidth(0.75)
    ax_i.spines["bottom"].set_linewidth(0.75)

    ax_i.plot([0, 0, 1, 1], [0.013, 0.0235, 0.0235, 0.0218], color="#222222", lw=0.7, clip_on=False)
    ax_i.text(0.5, 0.0238, "*", ha="center", va="bottom", fontsize=8.8, color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal = _resolve_colors()

    # Exact reference aspect ratio: 1993 / 2553 = 0.78065
    fig = plt.figure(figsize=(8.587, 11.00), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", alpha=0.004, lw=0.1)

    _draw_panel_a(fig, pal)
    _draw_panel_b(fig, pal)
    _draw_panel_c(fig, pal)
    _draw_panel_d(fig, pal)
    _draw_panel_e(fig, pal)
    _draw_panel_f(fig, pal)
    _draw_panel_g(fig, pal)
    _draw_panel_h_i(fig, pal)

    # Panel labels (bold lowercase matching Nature Aging typography)
    panel_labels = [
        ("a", 0.008, 0.986),
        ("b", 0.278, 0.986),
        ("c", 0.625, 0.986),
        ("d", 0.008, 0.764),
        ("e", 0.548, 0.764),
        ("f", 0.008, 0.486),
        ("g", 0.008, 0.214),
        ("h", 0.526, 0.214),
        ("i", 0.768, 0.214),
    ]
    for ch, lx, ly in panel_labels:
        fig.text(lx, ly, ch, fontsize=11.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
