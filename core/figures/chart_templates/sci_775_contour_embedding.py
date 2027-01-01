# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.interpolate import splprep, splev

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


def _sample_blob(rng, n, center, cov, jitter=0.0, scale=1.0):
    c = np.asarray(cov, dtype=float) * scale
    pts = rng.multivariate_normal(center, c, size=n)
    if jitter > 0:
        pts += rng.normal(0.0, jitter, size=pts.shape)
    return pts


def _sample_curve_band(rng, n, control_pts, width_x, width_y):
    t = rng.uniform(0.0, 1.0, size=n)
    arr = np.asarray(control_pts, dtype=float)
    s = np.linspace(0.0, 1.0, len(arr))
    x = np.interp(t, s, arr[:, 0]) + rng.normal(0.0, width_x, size=n)
    y = np.interp(t, s, arr[:, 1]) + rng.normal(0.0, width_y, size=n)
    return np.column_stack([x, y])


def _get_colors():
    # Default reference palette matched to Nature reference figure
    base_clusters = {
        1: "#E41F46",   # crimson red
        2: "#D84D95",   # bright magenta pink
        3: "#6E5296",   # muted purple
        4: "#3E5CA8",   # cobalt blue
        5: "#3280C4",   # bright medium blue
        6: "#4EAAA0",   # teal green
        7: "#5FB853",   # fresh leaf green
        8: "#6CB254",   # lime-leaf green
        9: "#E2DC3A",   # bright yellow
        10: "#F07A2E",  # vivid orange
        11: "#E81D52",  # berry crimson (zoomed in panel d)
        12: "#BA4892",  # orchid magenta
        13: "#7A5230",  # warm brown (minor scattered)
        14: "#32589C",  # deep indigo blue
        15: "#2C95CF",  # sky cyan blue
        16: "#16613A",  # dark forest green (minor satellite)
        17: "#19635E",  # dark teal (minor satellite)
        18: "#56256C",  # deep plum (minor satellite)
    }
    label_override = {
        9: "#CFC520",   # slightly deeper yellow for label legibility on white
    }
    non_or_colors = ["#CBD0C9", "#D3D7D0", "#BDC6BE", "#E4CCCF"]
    arrow_base = "#9AB1CE"
    arrow_hi = "#1F509E"
    expr_stops = [
        (0.00, "#EFEF3E"),
        (0.28, "#D8D63C"),
        (0.45, "#DB6477"),
        (0.68, "#9E1F7C"),
        (0.86, "#5C2C8C"),
        (1.00, "#263B8C"),
    ]
    expr_cmap = LinearSegmentedColormap.from_list("expr_ref", expr_stops, N=256)

    recolor_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = ["#1B9E77", "#D95F02", "#7570B3", "#E7298A", "#66A61E", "#E6AB02"]
        clusters = {k: pal[(k - 1) % len(pal)] for k in base_clusters}
        label_override = {}
        arrow_hi = pal[0]
        arrow_base = "#CFD6DE"
        non_or_colors = ["#D2D6DA", "#C7CDD3", "#DCE0E3", "#CCD2D8"]
        if not os.environ.get("NMA_FIG_CMAP", "").strip():
            expr_cmap = LinearSegmentedColormap.from_list(
                "expr_pal", [pal[min(3, len(pal) - 1)], pal[min(1, len(pal) - 1)], pal[0]], N=256
            )
    else:
        clusters = base_clusters

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        expr_cmap = plt.get_cmap(env_cmap)

    return clusters, label_override, non_or_colors, arrow_base, arrow_hi, expr_cmap


def _draw_arrow_row(ax, x0, y0, total_w, h, n_arrows, active_idx, base_color, hi_color):
    gap = total_w * 0.012
    step = (total_w - gap * (n_arrows - 1)) / n_arrows
    head_len = step * 0.34
    shaft_h = h * 0.56
    for i in range(n_arrows):
        lx = x0 + i * (step + gap)
        rx = lx + step
        mid_x = rx - head_len
        yc = y0 + h * 0.5
        verts = [
            (lx, yc - shaft_h * 0.5),
            (mid_x, yc - shaft_h * 0.5),
            (mid_x, y0),
            (rx, yc),
            (mid_x, y0 + h),
            (mid_x, yc + shaft_h * 0.5),
            (lx, yc + shaft_h * 0.5),
        ]
        fc = hi_color if i == active_idx else base_color
        poly = Polygon(
            verts,
            closed=True,
            facecolor=fc,
            edgecolor="#344B63",
            linewidth=0.58,
            joinstyle="miter",
            zorder=4,
        )
        ax.add_patch(poly)


def _generate_umap_data(rng):
    chunks = []  # list of (pts, cluster_id, size_scale, alpha)

    def add(pts, cid, s=1.0, alpha=0.95):
        chunks.append((pts, cid, s, alpha))

    # Cluster 1: dense central-right crimson body
    c1 = np.vstack([
        _sample_blob(rng, 620, (55.5, 45.5), [[9.0, 2.0], [2.0, 12.5]]),
        _sample_blob(rng, 380, (59.5, 51.0), [[8.0, 3.0], [3.0, 7.5]]),
        _sample_blob(rng, 250, (51.5, 40.5), [[7.0, 1.2], [1.2, 6.8]]),
        _sample_blob(rng, 160, (44.0, 47.0), [[18.0, -2.5], [-2.5, 14.0]]),
        _sample_curve_band(rng, 120, [(58, 38), (64, 34), (71, 35), (78, 42)], 1.9, 1.7),
    ])
    add(c1, 1)

    # Cluster 2: huge upper-right magenta kidney/cloud
    c2 = np.vstack([
        _sample_blob(rng, 780, (78.5, 71.5), [[13.0, 1.5], [1.5, 11.5]]),
        _sample_blob(rng, 760, (86.5, 72.0), [[16.0, -2.5], [-2.5, 10.0]]),
        _sample_blob(rng, 350, (91.5, 68.5), [[7.5, -1.0], [-1.0, 8.5]]),
        _sample_blob(rng, 220, (73.5, 73.5), [[6.5, 1.0], [1.0, 6.5]]),
        _sample_blob(rng, 220, (84.0, 65.0), [[11.0, 1.5], [1.5, 4.8]]),
    ])
    add(c2, 2)

    # Cluster 3: dense purple cluster upper-center
    c3 = np.vstack([
        _sample_blob(rng, 580, (48.0, 69.5), [[7.0, 0.8], [0.8, 8.5]]),
        _sample_blob(rng, 280, (45.0, 65.5), [[6.2, 1.2], [1.2, 5.2]]),
        _sample_blob(rng, 160, (51.0, 72.5), [[4.5, -0.8], [-0.8, 5.2]]),
    ])
    add(c3, 3)

    # Cluster 4: elongated cobalt-blue cluster lower-left
    c4 = np.vstack([
        _sample_blob(rng, 380, (24.5, 39.5), [[3.8, 1.5], [1.5, 9.5]]),
        _sample_blob(rng, 240, (22.0, 33.5), [[3.5, 0.9], [0.9, 5.8]]),
        _sample_blob(rng, 95, (37.5, 34.0), [[2.4, 0.4], [0.4, 1.8]]),
        # Top satellite cluster mixed with 4 & 16
        _sample_blob(rng, 155, (52.5, 86.0), [[1.8, 0.5], [0.5, 3.8]]),
        _sample_blob(rng, 105, (55.5, 84.0), [[4.2, -0.6], [-0.6, 1.3]]),
    ])
    add(c4, 4)

    # Cluster 5: huge medium-blue cluster middle-right
    c5 = np.vstack([
        _sample_blob(rng, 820, (86.0, 44.5), [[16.0, 1.8], [1.8, 12.5]]),
        _sample_blob(rng, 580, (83.0, 39.5), [[10.0, -1.0], [-1.0, 8.0]]),
        _sample_blob(rng, 310, (90.5, 48.0), [[7.0, 0.6], [0.6, 7.0]]),
        _sample_blob(rng, 250, (88.5, 38.5), [[7.5, 1.0], [1.0, 6.2]]),
        _sample_blob(rng, 180, (80.5, 50.5), [[7.2, -1.8], [-1.8, 4.8]]),
    ])
    add(c5, 5)

    # Cluster 6: teal-green cluster below center
    c6 = np.vstack([
        _sample_blob(rng, 310, (51.0, 27.5), [[4.8, -0.6], [-0.6, 3.8]]),
        _sample_blob(rng, 140, (47.5, 31.5), [[3.8, -1.1], [-1.1, 4.0]]),
        _sample_blob(rng, 65, (52.5, 34.5), [[3.0, 0.4], [0.4, 3.0]]),
    ])
    add(c6, 6)

    # Cluster 7: fresh green patch left-center
    c7 = np.vstack([
        _sample_blob(rng, 380, (37.0, 44.5), [[6.2, 1.2], [1.2, 8.8]]),
        _sample_blob(rng, 240, (34.5, 52.0), [[5.2, -1.5], [-1.5, 7.0]]),
        _sample_blob(rng, 140, (40.5, 40.0), [[4.2, 0.8], [0.8, 4.0]]),
    ])
    add(c7, 7)

    # Cluster 8: two upper-left green lobes
    c8 = np.vstack([
        _sample_blob(rng, 290, (25.5, 73.0), [[2.2, -0.2], [-0.2, 4.5]]),
        _sample_blob(rng, 210, (38.8, 73.2), [[1.7, 0.2], [0.2, 4.2]]),
        _sample_blob(rng, 115, (31.5, 61.5), [[6.2, 0.8], [0.8, 6.8]]),
    ])
    add(c8, 8)

    # Cluster 9: yellow patch tucked between 7 and 1
    c9 = np.vstack([
        _sample_blob(rng, 165, (42.8, 41.2), [[3.6, 0.6], [0.6, 5.2]]),
        _sample_blob(rng, 80, (41.2, 34.2), [[2.2, 0.2], [0.2, 3.2]]),
    ])
    add(c9, 9)

    # Cluster 10: isolated orange cluster far left
    c10 = np.vstack([
        _sample_blob(rng, 280, (14.2, 53.0), [[3.2, 0.3], [0.3, 2.2]]),
        _sample_blob(rng, 100, (12.0, 51.8), [[2.0, 0.2], [0.2, 1.5]]),
        _sample_blob(rng, 65, (18.5, 53.5), [[2.6, 0.4], [0.4, 2.0]]),
    ])
    add(c10, 10)

    # Cluster 11: iconic vertical bean-shaped cluster (reused verbatim in panel d!)
    # Shape: plump rounded upper-middle, subtle waist on right, narrow rounded base
    pts11_list = []
    while len(pts11_list) < 310:
        u = rng.uniform(-1.0, 1.0)
        v = rng.uniform(-1.0, 1.0)
        # Sculpted bean envelope in normalized coords [-1, 1] x [-1, 1]
        center_shift = -0.14 * np.sin(np.pi * v) + 0.08 * (1.0 - v * v)
        half_w = 0.72 * (1.0 - 0.42 * v * v) * (1.0 + 0.16 * v)
        if v < -0.25:
            half_w *= max(0.36, 1.0 + 0.32 * (v + 0.25))
        if abs(u - center_shift) <= half_w:
            px = u + rng.normal(0.0, 0.04)
            py = v + rng.normal(0.0, 0.04)
            pts11_list.append((px, py))
    c11_norm = np.asarray(pts11_list, dtype=float)
    # Map normalized bean to data coordinates inside the black box around (77.3, 29.8)
    c11 = np.column_stack([77.3 + c11_norm[:, 0] * 2.95, 29.8 + c11_norm[:, 1] * 5.1])
    c11_extra = _sample_blob(rng, 10, (78.0, 34.4), [[0.5, 0.1], [0.1, 0.45]])
    add(np.vstack([c11, c11_extra]), 11, s=1.08)

    # Cluster 12: orchid purple upper far-left
    c12 = np.vstack([
        _sample_blob(rng, 260, (19.0, 68.5), [[3.0, -0.7], [-0.7, 3.6]]),
        _sample_blob(rng, 85, (16.5, 67.5), [[2.2, 0.3], [0.3, 1.6]]),
    ])
    add(c12, 12)

    # Cluster 14: dark indigo-blue between bridge and cluster 5
    c14 = np.vstack([
        _sample_blob(rng, 320, (74.0, 50.0), [[5.5, -0.4], [-0.4, 4.6]]),
        _sample_blob(rng, 150, (72.5, 48.0), [[3.8, 0.7], [0.7, 3.2]]),
        _sample_blob(rng, 110, (79.5, 53.5), [[3.2, -0.4], [-0.4, 3.2]]),
    ])
    add(c14, 14)

    # Cluster 15: isolated sky-blue top-left-center
    c15 = np.vstack([
        _sample_blob(rng, 185, (33.6, 82.8), [[1.7, 0.2], [0.2, 3.0]]),
        _sample_blob(rng, 50, (32.5, 81.2), [[1.2, 0.1], [0.1, 1.5]]),
    ])
    add(c15, 15)

    # Minor satellite clusters (authentic fine detail from reference)
    add(_sample_blob(rng, 80, (54.5, 85.2), [[2.4, 0.3], [0.3, 1.2]]), 16)
    add(_sample_blob(rng, 70, (37.2, 65.8), [[1.8, 0.2], [0.2, 2.8]]), 16)
    add(_sample_blob(rng, 45, (28.0, 79.8), [[1.0, -0.4], [-0.4, 2.2]]), 17)
    add(_sample_blob(rng, 65, (43.5, 82.0), [[1.4, 0.5], [0.5, 2.4]]), 18)
    add(_sample_blob(rng, 45, (84.0, 56.8), [[1.8, -0.2], [-0.2, 1.6]]), 13)

    # Dense central mixed cloud (makes the UMAP genuinely Nature-grade!)
    mix_ids = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18]
    mix_probs = np.array([0.13, 0.04, 0.11, 0.08, 0.05, 0.07, 0.13, 0.09, 0.06, 0.04, 0.04, 0.03, 0.04, 0.03, 0.02, 0.02, 0.02])
    mix_probs /= mix_probs.sum()
    n_mix = 1450
    mix_pts = np.vstack([
        _sample_blob(rng, 900, (40.5, 53.5), [[56.0, -10.0], [-10.0, 54.0]]),
        _sample_blob(rng, 320, (34.0, 48.0), [[38.0, 8.0], [8.0, 42.0]]),
        _sample_blob(rng, 230, (48.0, 54.0), [[32.0, -6.0], [-6.0, 28.0]]),
    ])
    mix_cids = rng.choice(mix_ids, size=n_mix, p=mix_probs)
    for cid in mix_ids:
        sel = mix_pts[mix_cids == cid]
        if len(sel):
            add(sel, int(cid), s=0.88, alpha=0.88)

    # Bridge between central mass and clusters 2, 5, 14
    n_bridge = 420
    b_pts = np.vstack([
        _sample_curve_band(rng, 240, [(54, 38), (62, 35), (69, 38), (77, 46), (82, 58)], 2.8, 2.5),
        _sample_blob(rng, 180, (78.0, 58.0), [[16.0, -4.0], [-4.0, 14.0]]),
    ])
    b_ids = [1, 2, 3, 4, 5, 12, 13, 14, 15]
    b_probs = np.array([0.22, 0.16, 0.08, 0.06, 0.18, 0.06, 0.06, 0.12, 0.06])
    b_cids = rng.choice(b_ids, size=n_bridge, p=b_probs)
    for cid in b_ids:
        sel = b_pts[b_cids == cid]
        if len(sel):
            add(sel, int(cid), s=0.9, alpha=0.90)

    # Scattered rim dots connecting cluster 10/12/4/15/11 organically
    rim_pts = np.vstack([
        _sample_curve_band(rng, 55, [(18, 56), (22, 59), (25, 65)], 1.2, 1.2),
        _sample_curve_band(rng, 55, [(24, 48), (28, 46), (32, 46)], 1.4, 1.1),
        _sample_curve_band(rng, 45, [(41, 78), (44, 82), (49, 84)], 1.2, 1.0),
    ])
    rim_cids = rng.choice([1, 3, 4, 6, 7, 10, 12, 15, 17, 18], size=len(rim_pts))
    for cid in np.unique(rim_cids):
        sel = rim_pts[rim_cids == cid]
        add(sel, int(cid), s=0.85, alpha=0.9)

    # Non-Or (background cluster) inside bottom dashed contour
    non_or_pts = np.vstack([
        _sample_blob(rng, 220, (64.5, 11.2), [[8.5, -1.2], [-1.2, 8.8]]),
        _sample_blob(rng, 105, (49.5, 6.2), [[6.5, 1.2], [1.2, 4.2]]),
        _sample_blob(rng, 55, (53.5, 14.0), [[3.8, -0.5], [-0.5, 2.2]]),
        _sample_blob(rng, 28, (60.2, 10.5), [[2.2, 0.4], [0.4, 2.5]]),
        _sample_blob(rng, 18, (43.5, 17.5), [[1.4, -0.4], [-0.4, 1.4]]),
        _sample_blob(rng, 20, (65.0, 17.2), [[3.2, -0.2], [-0.2, 1.2]]),
    ])

    return chunks, non_or_pts, c11_norm


def _non_or_contour():
    # Smooth closed kidney/pear outline matching the dashed gray region at bottom
    ctrl = np.array([
        [43.8, 22.8],
        [41.8, 21.8],
        [41.5, 16.5],
        [42.5, 10.2],
        [44.5, 4.6],
        [49.8, 1.5],
        [56.8, 2.2],
        [63.2, 4.6],
        [68.4, 8.8],
        [71.8, 13.8],
        [71.6, 17.2],
        [67.2, 18.8],
        [60.0, 19.2],
        [52.6, 19.4],
        [46.8, 20.6],
    ])
    x = np.r_[ctrl[:, 0], ctrl[0, 0]]
    y = np.r_[ctrl[:, 1], ctrl[0, 1]]
    tck, _ = splprep([x, y], s=0.0, per=True)
    u = np.linspace(0.0, 1.0, 260)
    xs, ys = splev(u, tck)
    return xs, ys


def _compute_expression(c11_norm, rng, active_frac, mode):
    u = c11_norm[:, 0]
    v = c11_norm[:, 1]
    if mode == "low":
        # Concentrated strongly in the lower-left crescent
        score = -0.78 * u - 0.85 * v + rng.normal(0.0, 0.42, size=len(u))
    elif mode == "mid":
        # Covers lower half + left band, leaving upper-right mostly yellow
        score = -0.68 * u - 0.72 * v + rng.normal(0.0, 0.34, size=len(u))
    else:
        # High coverage across most of the bean, slight yellow along top-right rim
        score = -0.34 * u - 0.48 * v + rng.normal(0.0, 0.38, size=len(u))

    # Calibrate threshold so the fraction of points > 0.46 matches target percentage
    thresh = np.quantile(score, 1.0 - active_frac)
    vals = np.empty_like(score)
    active = score >= thresh
    # Active values distributed across magenta-indigo [0.46, 1.0]
    vals[active] = np.clip(
        0.48 + 0.50 * (score[active] - thresh) / (np.ptp(score[active]) + 1e-6)
        + rng.normal(0.0, 0.09, size=active.sum()),
        0.44,
        0.99,
    )
    # Inactive values mostly crisp yellow [0.02, 0.32]
    vals[~active] = np.clip(
        0.10 + 0.16 * rng.random(size=(~active).sum()),
        0.02,
        0.34,
    )
    return vals


def build_figure():
    rng = np.random.default_rng(20260775)
    clusters, label_override, non_or_colors, arrow_base, arrow_hi, expr_cmap = _get_colors()
    chunks, non_or_pts, c11_norm = _generate_umap_data(rng)

    # Exact reference aspect ratio: 1449 / 1037 = 1.3973
    fig = plt.figure(figsize=(10.5, 7.515), facecolor="#FFFFFF")

    # Invisible full-canvas anchors lock saved aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", color="#FFFFFF", alpha=0.0, fontsize=1)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", alpha=0.0, fontsize=1)

    # ---- Left Panel c: UMAP Cluster Embedding ----
    ax_c = fig.add_axes([0.075, 0.075, 0.635, 0.865])
    ax_c.set_facecolor("#FFFFFF")
    for sp in ax_c.spines.values():
        sp.set_visible(False)
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    ax_c.set_xlim(3.5, 98.0)
    ax_c.set_ylim(-2.0, 96.5)

    # Background dashed contour + Non-Or points
    non_or_cidx = rng.choice(len(non_or_colors), size=len(non_or_pts), p=[0.42, 0.32, 0.14, 0.12])
    for i, col in enumerate(non_or_colors):
        sel = non_or_pts[non_or_cidx == i]
        if len(sel):
            ax_c.scatter(sel[:, 0], sel[:, 1], s=10.5, c=col, edgecolors="none", alpha=0.85, zorder=1, rasterized=False)

    xs, ys = _non_or_contour()
    path = MplPath(np.column_stack([xs, ys]), closed=True)
    ax_c.add_patch(
        PathPatch(
            path,
            facecolor="none",
            edgecolor="#9A9EA2",
            linewidth=1.35,
            linestyle=(0, (3.2, 2.5)),
            zorder=2,
        )
    )
    ax_c.text(39.8, 5.2, "非目标簇", color="#9A9D9E", fontsize=12.0, ha="right", va="center", zorder=6)

    # Combine all UMAP points and shuffle draw order for natural cluster interleaving
    all_x, all_y, all_col, all_sz, all_a = [], [], [], [], []
    for pts, cid, s_scale, alpha in chunks:
        all_x.append(pts[:, 0])
        all_y.append(pts[:, 1])
        all_col.extend([clusters[cid]] * len(pts))
        all_sz.append(np.full(len(pts), 10.2 * s_scale))
        all_a.append(np.full(len(pts), alpha))

    all_x = np.concatenate(all_x)
    all_y = np.concatenate(all_y)
    all_sz = np.concatenate(all_sz)
    all_a = np.concatenate(all_a)
    all_col = np.asarray(all_col)

    order = rng.permutation(len(all_x))
    # Draw non-cluster-11 slightly before cluster 11 so the zoomed box reads crisply
    ax_c.scatter(
        all_x[order],
        all_y[order],
        s=all_sz[order],
        c=all_col[order],
        edgecolors="none",
        alpha=0.93,
        zorder=3,
        rasterized=False,
    )

    # Black box framing cluster 11 (zoom region for panel d)
    box_x, box_y, box_w, box_h = 73.7, 23.9, 7.0, 12.0
    ax_c.add_patch(
        Rectangle(
            (box_x, box_y),
            box_w,
            box_h,
            facecolor="none",
            edgecolor="#111111",
            linewidth=1.2,
            zorder=7,
        )
    )
    ax_c.text(box_x + box_w + 1.0, box_y + 1.5, "d", color="#111111", fontsize=12.8, fontweight="bold", ha="left", va="center", zorder=10)

    # Cluster labels positioned generously clear in open white space
    label_pos = {
        1: (64.2, 60.0),
        2: (85.6, 84.5),
        3: (55.5, 70.6),
        4: (17.2, 27.0),
        5: (93.5, 30.8),
        6: (57.8, 22.8),
        7: (30.8, 33.8),
        8: (24.6, 81.8),
        9: (44.8, 37.8),
        10: (10.0, 44.8),
        11: (72.5, 25.0),
        12: (14.4, 76.2),
        14: (67.2, 56.2),
        15: (33.5, 90.6),
    }
    for cid, (lx, ly) in label_pos.items():
        col = label_override.get(cid, clusters[cid])
        ha = "right" if cid in (11, 12, 14) else "center"
        ax_c.text(lx, ly, str(cid), color=col, fontsize=13.0, ha=ha, va="center", zorder=10)

    # Axis labels (no ticks/spines)
    fig.text(0.415, 0.038, "UMAP 维度 1", fontsize=13.5, color="#1A1A1A", ha="center", va="center")
    fig.text(0.048, 0.505, "UMAP 维度 2", fontsize=13.5, color="#1A1A1A", ha="center", va="center", rotation=90)
    fig.text(0.043, 0.935, "c", fontsize=16.0, fontweight="bold", color="#111111", ha="left", va="center")

    # ---- Right Panel d: Tandem Module Arrows + Cluster 11 Expression ----
    ax_d = fig.add_axes([0.765, 0.03, 0.210, 0.92])
    ax_d.set_facecolor("#FFFFFF")
    for sp in ax_d.spines.values():
        sp.set_visible(False)
    ax_d.set_xticks([])
    ax_d.set_yticks([])
    ax_d.set_xlim(0.0, 1.0)
    ax_d.set_ylim(0.0, 1.0)

    fig.text(0.758, 0.935, "d", fontsize=16.0, fontweight="bold", color="#111111", ha="left", va="center")

    specs = [
        ("模块 M264", 0, 0.22, "low",  0.805),
        ("模块 M267", 3, 0.52, "mid",  0.520),
        ("模块 M271", 7, 0.76, "high", 0.235),
    ]
    norm = Normalize(vmin=0.0, vmax=1.0)
    x_arr0, w_arr = 0.09, 0.80

    for title, active_idx, frac, mode, y_center in specs:
        # Title above arrows
        ax_d.text(x_arr0 + w_arr * 0.5, y_center + 0.128, title, fontsize=13.0, color="#1A1A1A", ha="center", va="bottom")
        # 9-arrow tandem module array
        _draw_arrow_row(
            ax_d,
            x0=x_arr0,
            y0=y_center + 0.094,
            total_w=w_arr,
            h=0.025,
            n_arrows=9,
            active_idx=active_idx,
            base_color=arrow_base,
            hi_color=arrow_hi,
        )
        # Reused cluster 11 points, scaled to fit cleanly below the arrow diagram
        vals = _compute_expression(c11_norm, rng, frac, mode)
        # Sort so highest-value dots render cleanly on top just like standard scRNA/UMAP plots
        ord_d = np.argsort(vals)
        px = 0.42 + c11_norm[ord_d, 0] * 0.27
        py = (y_center - 0.015) + c11_norm[ord_d, 1] * 0.094
        ax_d.scatter(
            px,
            py,
            s=16.5,
            c=expr_cmap(norm(vals[ord_d])),
            edgecolors="none",
            alpha=0.97,
            zorder=5,
            rasterized=False,
        )
        # Percentage label to the right of cluster 11
        ax_d.text(0.69, y_center - 0.012, f"{int(round(frac * 100))}%", fontsize=12.8, color="#1A1A1A", ha="left", va="center")

    # Colorbar & labels at bottom of panel d
    ax_d.text(x_arr0 + w_arr * 0.5, 0.088, "响应强度", fontsize=12.8, color="#1A1A1A", ha="center", va="bottom")
    ax_d.text(x_arr0, 0.056, "低", fontsize=12.0, color="#1A1A1A", ha="left", va="bottom")
    ax_d.text(x_arr0 + w_arr, 0.056, "高", fontsize=12.0, color="#1A1A1A", ha="right", va="bottom")

    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cb_y0, cb_h = 0.032, 0.015
    ax_d.imshow(
        grad,
        aspect="auto",
        cmap=expr_cmap,
        extent=[x_arr0, x_arr0 + w_arr, cb_y0, cb_y0 + cb_h],
        origin="lower",
        zorder=4,
    )
    ax_d.add_patch(
        Rectangle(
            (x_arr0, cb_y0),
            w_arr,
            cb_h,
            facecolor="none",
            edgecolor="#333333",
            linewidth=0.65,
            zorder=5,
        )
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
