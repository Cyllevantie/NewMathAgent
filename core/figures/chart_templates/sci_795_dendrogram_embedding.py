# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.collections as mcoll
import matplotlib.patches as mpatches
import numpy as np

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
    """Return 6 cluster colors (bottom->top in stacked bar) and 2 group colors."""
    # Exact reference palette sampled from original figure
    default_clusters = [
        "#53215C",  # 0: 深梅紫 (bottom)
        "#9B6DA6",  # 1: 浅薰衣草紫
        "#0F4D2A",  # 2: 深森林绿
        "#59AD61",  # 3: 中翠绿
        "#D8E8D3",  # 4: 浅薄荷灰绿
        "#C8B0A4",  # 5: 暖灰褐
    ]
    default_groups = ["#7ECBF2", "#EF8D8D"]  # A组 (浅蓝), B组 (珊瑚粉)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        clusters = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.28, 0.45, 0.62, 0.78, 0.92)]
        groups = [matplotlib.colors.to_hex(cmap(0.20)), matplotlib.colors.to_hex(cmap(0.85))]
        return clusters, groups

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        clusters = [pal[i % len(pal)] for i in range(6)]
        groups = [pal[0], pal[1 % len(pal)]]
        return clusters, groups

    return default_clusters, default_groups


def _make_curve(rng, x0, y0, angle0, n_pts, step, turn_sd, attract=None, attract_k=0.0):
    """Generate a directional, slightly curved fibrous UMAP strand (no loopy spaghetti)."""
    xs = np.empty(n_pts, dtype=float)
    ys = np.empty(n_pts, dtype=float)
    xs[0], ys[0] = x0, y0
    ang = angle0
    d_ang = rng.normal(0.0, turn_sd * 0.25)
    for i in range(1, n_pts):
        d_ang = 0.45 * d_ang + rng.normal(0.0, turn_sd)
        # Mildly pull back toward original heading so strands branch instead of coiling
        heading_err = np.arctan2(np.sin(angle0 - ang), np.cos(angle0 - ang))
        ang += d_ang + 0.08 * heading_err
        vx = np.cos(ang) * step
        vy = np.sin(ang) * step
        if attract is not None:
            tx, ty = attract
            dx, dy = tx - xs[i - 1], ty - ys[i - 1]
            dist = np.hypot(dx, dy) + 1e-6
            vx += attract_k * (dx / dist) * step
            vy += attract_k * (dy / dist) * step
            ang = np.arctan2(vy, vx)
        xs[i] = xs[i - 1] + vx
        ys[i] = ys[i - 1] + vy
    return np.column_stack([xs, ys])


def _make_bundle(rng, x0, y0, angle0, n_strands, n_pts, step, turn_sd, spread=0.022,
                 attract=None, attract_k=0.0):
    """Generate a sheaf of sub-parallel curving trajectories mimicking real UMAP fibers."""
    strands = []
    base = _make_curve(rng, x0, y0, angle0, n_pts, step, turn_sd, attract, attract_k)
    # Normal direction along curve for parallel offset
    tang = np.gradient(base, axis=0)
    norm_len = np.hypot(tang[:, 0], tang[:, 1])[:, None] + 1e-6
    normals = np.column_stack([-tang[:, 1], tang[:, 0]]) / norm_len
    for _ in range(n_strands):
        off_base = rng.normal(0.0, spread)
        drift = np.cumsum(rng.normal(0.0, spread * 0.14, size=n_pts))
        s = base + normals * (off_base + drift)[:, None]
        # Slightly clip start/end lengths so tips feather naturally
        i0 = int(rng.integers(0, max(1, n_pts // 6)))
        i1 = int(rng.integers(int(n_pts * 0.72), n_pts + 1))
        if i1 - i0 >= 6:
            strands.append(s[i0:i1])
    return strands


def _make_arc(rng, cx, cy, rx, ry, a0, a1, n_pts=65, wobble=0.015):
    """Generate a smooth curving peripheral arc trajectory."""
    t = np.linspace(a0, a1, n_pts)
    rad_j = np.cumsum(rng.normal(0.0, wobble * 0.28, size=n_pts))
    rad_j -= rad_j.mean()
    x = cx + (rx + rad_j) * np.cos(t)
    y = cy + (ry + rad_j * 0.85) * np.sin(t)
    return np.column_stack([x, y])


def _build_umap_filaments(rng):
    """Synthesize branched, fibrous trajectory bundles matching the reference UMAP topology."""
    batches = []

    def add_bundle(color_idx, x0, y0, ang, n_strands, n_pts, step, turn_sd,
                   spread=0.018, lw=(0.30, 0.56), z_range=(0.2, 0.9), attract=None, attract_k=0.0):
        strands = _make_bundle(rng, x0, y0, ang, n_strands, n_pts, step, turn_sd,
                               spread=spread, attract=attract, attract_k=attract_k)
        for seg in strands:
            batches.append((seg, color_idx, rng.uniform(*lw), 0.90, rng.uniform(*z_range)))

    # 5: Warm taupe / beige inner-right patch (clearly visible between dark green & purple)
    for _ in range(52):
        x0 = rng.normal(0.15, 0.068)
        y0 = rng.normal(0.18, 0.13)
        ang = rng.uniform(0.9, 2.2) if rng.random() < 0.5 else rng.uniform(-2.1, -0.8)
        add_bundle(5, x0, y0, ang, int(rng.integers(4, 7)), int(rng.integers(18, 36)),
                   0.0085, 0.09, spread=0.017, lw=(0.55, 0.98), z_range=(0.35, 0.68),
                   attract=(0.15, 0.17), attract_k=0.14)

    # 4: Pale mint green soft interior flecks (subtle, near upper center-left)
    for _ in range(14):
        x0 = rng.normal(-0.14, 0.12)
        y0 = rng.normal(0.32, 0.14)
        add_bundle(4, x0, y0, rng.uniform(0, 2 * np.pi), 3, int(rng.integers(16, 30)),
                   0.008, 0.10, spread=0.014, lw=(0.40, 0.72), z_range=(0.25, 0.55))

    # 2: Deep forest green dense central-left, bottom-center & branching tendrils
    dg_specs = [
        (-0.24, -0.04, 0.12, 0.15, 58, (1.1, 2.3)),   # main central-left pillar
        (-0.08, -0.32, 0.14, 0.15, 62, (1.2, 2.4)),   # dense bottom-center core
        (-0.06, 0.16, 0.11, 0.16, 44, (1.2, 2.1)),    # vertical central bridge
        (-0.38, -0.22, 0.13, 0.11, 32, (0.3, 1.4)),   # lower-left mass
        (0.06, -0.45, 0.11, 0.09, 28, (0.5, 1.7)),    # lower-right green foot
        (0.24, -0.50, 0.09, 0.07, 16, (0.1, 0.9)),    # sparse lower-right claw
    ]
    for cx, cy, sx, sy, n_b, (a0, a1) in dg_specs:
        for _ in range(n_b):
            x0 = rng.normal(cx, sx)
            y0 = rng.normal(cy, sy)
            ang = rng.uniform(a0, a1) + (np.pi if rng.random() < 0.45 else 0.0)
            add_bundle(2, x0, y0, ang, int(rng.integers(4, 7)), int(rng.integers(18, 40)),
                       rng.uniform(0.008, 0.013), rng.uniform(0.06, 0.13),
                       spread=0.018, lw=(0.40, 0.78), z_range=(0.20, 0.92),
                       attract=(cx, cy), attract_k=rng.uniform(0.05, 0.18))

    # Crisp dark-green spiky upward whiskers from top-center & bottom-left
    for _ in range(18):
        x0 = rng.normal(-0.08, 0.16)
        y0 = rng.normal(0.32, 0.12)
        ang = rng.uniform(1.15, 2.05)
        add_bundle(2, x0, y0, ang, 2, int(rng.integers(24, 46)),
                   0.011, 0.07, spread=0.010, lw=(0.28, 0.50), z_range=(0.45, 0.95))
    # Lower-left curving dark green outer arcs (compact, no dangling spaghetti)
    for _ in range(14):
        r0 = rng.uniform(0.56, 0.72)
        ang = rng.uniform(-np.pi * 0.90, -np.pi * 0.52)
        seg = _make_arc(rng, 0.02, 0.0, r0 * 0.96, r0 * 0.85, ang, ang + rng.uniform(0.28, 0.55),
                        n_pts=45, wobble=0.016)
        batches.append((seg, 2, rng.uniform(0.30, 0.52), 0.88, rng.uniform(0.35, 0.88)))
    # Lower-right thin dark green claws
    for _ in range(12):
        r0 = rng.uniform(0.50, 0.68)
        ang = rng.uniform(-np.pi * 0.34, -np.pi * 0.08)
        seg = _make_arc(rng, 0.05, 0.02, r0 * 0.95, r0 * 0.86, ang, ang + rng.uniform(0.22, 0.45),
                        n_pts=38, wobble=0.018)
        batches.append((seg, 2, rng.uniform(0.28, 0.48), 0.86, rng.uniform(0.40, 0.92)))

    # 3: Medium vibrant green — spiky top crown tuft, far-left crescent lobe, central veins
    mg_specs = [
        (-0.10, 0.60, 0.09, 0.11, 36, (1.2, 2.0)),    # top crown lobe
        (-0.56, 0.08, 0.12, 0.12, 42, (2.2, 3.3)),    # far-left crescent lobe
        (-0.40, 0.34, 0.11, 0.11, 30, (1.8, 2.8)),    # upper-left radiating flare
        (-0.20, 0.12, 0.11, 0.14, 28, (1.0, 2.2)),    # central-left interwoven veins
        (-0.26, -0.18, 0.11, 0.10, 18, (0.6, 1.8)),   # mid-lower green highlights
    ]
    for cx, cy, sx, sy, n_b, (a0, a1) in mg_specs:
        for _ in range(n_b):
            x0 = rng.normal(cx, sx)
            y0 = rng.normal(cy, sy)
            ang = rng.uniform(a0, a1) + (np.pi if rng.random() < 0.35 else 0.0)
            add_bundle(3, x0, y0, ang, int(rng.integers(3, 6)), int(rng.integers(18, 38)),
                       rng.uniform(0.008, 0.012), rng.uniform(0.06, 0.12),
                       spread=0.017, lw=(0.38, 0.72), z_range=(0.25, 0.98),
                       attract=(cx, cy), attract_k=rng.uniform(0.06, 0.16))

    # Spiky upward-left radiating green filaments (iconic upper-left silhouette of ref panel c)
    for _ in range(22):
        ang = rng.uniform(1.85, 2.95)
        r0 = rng.uniform(0.45, 0.62)
        x0, y0 = r0 * np.cos(ang), r0 * np.sin(ang)
        add_bundle(3, x0, y0, ang + rng.uniform(-0.35, 0.35), 2, int(rng.integers(16, 34)),
                   0.010, 0.06, spread=0.010, lw=(0.28, 0.48), z_range=(0.40, 0.96))
    # Top tuft fanning wispy hairs
    for _ in range(16):
        x0 = rng.normal(-0.10, 0.08)
        y0 = rng.normal(0.58, 0.07)
        ang = rng.uniform(1.25, 2.15)
        add_bundle(3, x0, y0, ang, 2, int(rng.integers(18, 34)),
                   0.010, 0.06, spread=0.009, lw=(0.28, 0.48), z_range=(0.42, 0.96))

    # 1: Subtle lavender/light purple accents inside right purple cluster
    for _ in range(8):
        x0 = rng.normal(0.40, 0.14)
        y0 = rng.normal(0.02, 0.18)
        add_bundle(1, x0, y0, rng.uniform(0.6, 2.2), 2, int(rng.integers(14, 28)),
                   0.009, 0.09, spread=0.012, lw=(0.30, 0.52), z_range=(0.35, 0.85))

    # 0: Deep plum/purple — airy fibrous right cluster (visible white gaps!), tight knot at (0.50, -0.22)
    pp_specs = [
        (0.35, -0.02, 0.11, 0.20, 34, (0.9, 2.2)),    # right main branched column
        (0.51, -0.22, 0.048, 0.052, 32, (0.0, 6.28)), # iconic dense dark-purple knot
        (0.31, 0.36, 0.10, 0.12, 18, (0.8, 2.1)),     # upper-right airy wisps
        (0.57, 0.14, 0.11, 0.13, 18, (0.5, 1.9)),     # mid-right feathery branches
        (0.30, -0.35, 0.10, 0.10, 18, (0.3, 1.6)),    # lower-right branches
    ]
    for cx, cy, sx, sy, n_b, (a0, a1) in pp_specs:
        for _ in range(n_b):
            x0 = rng.normal(cx, sx)
            y0 = rng.normal(cy, sy)
            ang = rng.uniform(a0, a1)
            n_s = int(rng.integers(4, 7)) if (cx > 0.48 and cy < -0.15) else int(rng.integers(2, 5))
            add_bundle(0, x0, y0, ang, n_s, int(rng.integers(18, 36)),
                       rng.uniform(0.008, 0.012), rng.uniform(0.07, 0.13),
                       spread=0.014, lw=(0.38, 0.72), z_range=(0.30, 0.99),
                       attract=(cx, cy), attract_k=rng.uniform(0.06, 0.24))

    # Far-right curved outward purple whiskers (crisp, sparse, delicate)
    for _ in range(22):
        ang = rng.uniform(-0.55, 0.72)
        r0 = rng.uniform(0.52, 0.78)
        x0, y0 = r0 * np.cos(ang), r0 * np.sin(ang)
        add_bundle(0, x0, y0, ang + rng.uniform(-0.45, 0.45), 1, int(rng.integers(18, 36)),
                   0.010, 0.08, spread=0.008, lw=(0.28, 0.50), z_range=(0.45, 0.98))

    # Characteristic tight bottom sweeping purple arcs (signature of reference panel c)
    bottom_arcs = [
        (-0.08, -0.05, 0.54, 0.55, -2.50, -1.52, 0.58),
        (-0.05, -0.02, 0.62, 0.60, -2.42, -1.58, 0.52),
        (-0.09, -0.08, 0.50, 0.52, -2.35, -1.42, 0.48),
        (0.02, -0.04, 0.56, 0.56, -2.02, -1.25, 0.46),
        (-0.03, -0.05, 0.66, 0.63, -2.28, -1.78, 0.42),
    ]
    for cx, cy, rx, ry, a0, a1, lw in bottom_arcs:
        for _ in range(3):
            seg = _make_arc(
                rng, cx + rng.normal(0, 0.014), cy + rng.normal(0, 0.014),
                rx + rng.normal(0, 0.018), ry + rng.normal(0, 0.018),
                a0 + rng.normal(0, 0.06), a1 + rng.normal(0, 0.06),
                n_pts=58, wobble=0.014,
            )
            batches.append((seg, 0, lw * rng.uniform(0.80, 1.15), 0.92, rng.uniform(0.55, 0.98)))

    # Sort by random weaving order
    batches.sort(key=lambda item: item[4])
    return batches


def _draw_dendrogram(ax, y_base=1.005):
    """Draw the exact hierarchical clustering tree above the 20 stacked bars."""
    # Node definitions: id -> (x_pos, y_height)
    pos = {i: (float(i), y_base) for i in range(20)}

    # Merges: (left_id, right_id, new_id, height_above_base)
    merges = [
        (0, 1, 20, 0.048),
        (20, 2, 21, 0.088),

        (4, 5, 22, 0.036),
        (3, 22, 23, 0.068),

        (8, 9, 24, 0.026),
        (10, 11, 25, 0.032),
        (24, 25, 26, 0.046),
        (7, 26, 27, 0.060),
        (6, 27, 28, 0.075),

        (23, 28, 29, 0.095),

        (12, 13, 30, 0.030),
        (30, 14, 31, 0.046),

        (29, 31, 32, 0.118),

        (15, 16, 33, 0.046),
        (17, 18, 34, 0.032),
        (34, 19, 35, 0.065),
        (33, 35, 36, 0.105),

        (32, 36, 37, 0.140),
        (21, 37, 38, 0.172),
    ]

    for lid, rid, nid, h in merges:
        lx, ly = pos[lid]
        rx, ry = pos[rid]
        yh = y_base + h
        ax.plot([lx, lx, rx, rx], [ly, yh, yh, ry], color="#1A1A1A", linewidth=0.95,
                solid_capstyle="projecting", solid_joinstyle="miter", zorder=4)
        pos[nid] = (0.5 * (lx + rx), yh)


def main():
    rng = np.random.default_rng(202504)
    cluster_colors, group_colors = _resolve_colors()

    # Exact figure size matching reference 874x466 (AR=1.876)
    fig = plt.figure(figsize=(8.74, 4.66), facecolor="#FFFFFF")

    # Invisible full-canvas border anchor to lock aspect ratio under bbox_inches="tight"
    fig.add_artist(
        mpatches.Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure, facecolor="none", edgecolor="#FEFEFE",
            linewidth=0.25, zorder=-20,
        )
    )

    # Top floating localized label (matching original layout position)
    fig.text(
        0.415, 0.878, r"帧序号 ($\times 10^3$)",
        ha="center", va="center", fontsize=14.0, color="#111111",
    )

    # ── Panel c: High-density UMAP trajectory manifold ────────────────────────
    fig.text(0.044, 0.728, "c", ha="left", va="center", fontsize=19.5,
             fontfamily="DejaVu Sans", fontweight="bold", color="#000000")

    ax_c = fig.add_axes([0.095, 0.140, 0.345, 0.675])
    ax_c.set_facecolor("#FFFFFF")

    batches = _build_umap_filaments(rng)
    segs_list = [b[0] for b in batches]
    cols_list = [cluster_colors[b[1]] for b in batches]
    lws_list = [b[2] for b in batches]
    lc = mcoll.LineCollection(
        segs_list, colors=cols_list, linewidths=lws_list, alpha=0.86,
        capstyle="round", joinstyle="round", rasterized=False,
    )
    ax_c.add_collection(lc)

    # Crisp stippled micro-points along every strand for authentic UMAP scatter-filament grain
    pts_x, pts_y, pts_c = [], [], []
    for seg, c_idx, _, _, _ in batches:
        step_idx = np.arange(0, len(seg), 3)
        pts_x.append(seg[step_idx, 0])
        pts_y.append(seg[step_idx, 1])
        pts_c.extend([cluster_colors[c_idx]] * len(step_idx))
    ax_c.scatter(
        np.concatenate(pts_x), np.concatenate(pts_y),
        s=0.42, c=pts_c, linewidths=0, alpha=0.88, zorder=3,
    )

    ax_c.set_xlim(-0.96, 0.96)
    ax_c.set_ylim(-0.90, 0.96)
    ax_c.set_aspect("equal", adjustable="box")
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_visible(False)

    ax_c.set_xlabel("UMAP 1", fontsize=13.5, color="#111111", labelpad=5)
    ax_c.set_ylabel("UMAP 2", fontsize=13.5, color="#111111", labelpad=5)

    # ── Panel d: Hierarchical dendrogram + stacked proportion bars ────────────
    fig.text(0.478, 0.728, "d", ha="left", va="center", fontsize=19.5,
             fontfamily="DejaVu Sans", fontweight="bold", color="#000000")

    # 20 samples x 6 clusters (bottom -> top: 深梅紫, 浅薰衣草紫, 深森林绿, 中翠绿, 浅薄荷灰绿, 暖灰褐)
    props = np.array([
        [0.148, 0.006, 0.348, 0.015, 0.000, 0.483],
        [0.132, 0.008, 0.305, 0.025, 0.012, 0.518],
        [0.246, 0.018, 0.362, 0.068, 0.080, 0.226],
        [0.030, 0.000, 0.545, 0.372, 0.000, 0.053],
        [0.090, 0.000, 0.595, 0.145, 0.000, 0.170],
        [0.062, 0.006, 0.482, 0.248, 0.025, 0.177],
        [0.200, 0.015, 0.460, 0.265, 0.020, 0.040],
        [0.140, 0.018, 0.448, 0.246, 0.090, 0.058],
        [0.142, 0.002, 0.436, 0.240, 0.170, 0.010],
        [0.118, 0.004, 0.510, 0.180, 0.183, 0.005],
        [0.142, 0.018, 0.510, 0.228, 0.080, 0.022],
        [0.134, 0.008, 0.576, 0.185, 0.062, 0.035],
        [0.110, 0.056, 0.728, 0.052, 0.042, 0.012],
        [0.172, 0.000, 0.656, 0.098, 0.070, 0.004],
        [0.120, 0.002, 0.680, 0.158, 0.028, 0.012],
        [0.032, 0.004, 0.314, 0.484, 0.134, 0.032],
        [0.034, 0.004, 0.362, 0.472, 0.054, 0.074],
        [0.390, 0.004, 0.376, 0.218, 0.004, 0.008],
        [0.184, 0.006, 0.335, 0.435, 0.008, 0.032],
        [0.262, 0.034, 0.290, 0.368, 0.006, 0.040],
    ], dtype=float)
    # Normalize each row strictly to 1.0
    props = props / props.sum(axis=1, keepdims=True)

    # Group indicators below each bar: 0 = 组A (浅蓝), 1 = 组B (珊瑚粉)
    groups = [0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0]

    ax_d = fig.add_axes([0.562, 0.182, 0.388, 0.608])
    ax_d.set_facecolor("#FFFFFF")

    x = np.arange(len(props))
    bar_w = 0.86
    bottoms = np.zeros(len(props), dtype=float)
    for k in range(6):
        ax_d.bar(
            x, props[:, k], width=bar_w, bottom=bottoms,
            color=cluster_colors[k], edgecolor="none", linewidth=0.0, zorder=2,
        )
        bottoms += props[:, k]

    # Hierarchical dendrogram directly above bars
    _draw_dendrogram(ax_d, y_base=1.004)

    # Colored sample group dots below x-axis
    dot_colors = [group_colors[g] for g in groups]
    ax_d.scatter(
        x, np.full_like(x, -0.052, dtype=float),
        s=34, c=dot_colors, linewidths=0.0, clip_on=False, zorder=5,
    )

    # Domain-desensitized group key markers matching bottom-right visual weight
    ax_d.text(
        17.0, -0.145, "A", ha="center", va="center",
        fontsize=11.0, fontweight="bold", color=group_colors[0],
        clip_on=False,
        bbox=dict(boxstyle="circle,pad=0.18", facecolor="#FFFFFF", edgecolor=group_colors[0], linewidth=1.6),
    )
    ax_d.text(
        19.0, -0.145, "B", ha="center", va="center",
        fontsize=11.0, fontweight="bold", color=group_colors[1],
        clip_on=False,
        bbox=dict(boxstyle="circle,pad=0.18", facecolor="#FFFFFF", edgecolor=group_colors[1], linewidth=1.6),
    )

    ax_d.set_xlim(-0.62, 19.62)
    ax_d.set_ylim(0.0, 1.20)
    ax_d.set_xticks([])
    yticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    ax_d.set_yticks(yticks)
    ax_d.set_yticklabels([f"{v:.1f}" for v in yticks], fontsize=12.5, color="#111111")
    ax_d.tick_params(axis="y", direction="out", length=4.5, width=1.1, color="#111111", pad=5)

    for sp_name in ("top", "right", "bottom"):
        ax_d.spines[sp_name].set_visible(False)
    ax_d.spines["left"].set_color("#111111")
    ax_d.spines["left"].set_linewidth(1.1)
    ax_d.spines["left"].set_bounds(0.0, 1.0)

    # Center "占比" vertically on the [0, 1] bar range with generous gap from tick labels
    ax_d.text(
        -0.178, 0.50 / 1.20, "占比",
        transform=ax_d.transAxes, rotation=90,
        ha="center", va="center", fontsize=13.5, color="#111111",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
