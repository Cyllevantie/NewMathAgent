# -*- coding: utf-8 -*-
"""
1:1 replication of Nature composite UMAP clustering + proportion stacked bar panel (d00234).
All text localized to Chinese and de-biologized to general system/cluster terminology.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _adjust_lightness(hex_color: str, factor: float) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color))
    if factor >= 1.0:
        rgb = rgb + (1.0 - rgb) * min(factor - 1.0, 0.85)
    else:
        rgb = rgb * max(factor, 0.0)
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _resolve_colors():
    """Return exact default Nature colors, or recolored theme palette when env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_clusters = [
        "#A3D172",  # 1: A型主簇 (lime green)
        "#C86878",  # 2: A型基簇 (rose coral)
        "#7CCAA3",  # 3: B型主簇 (mint green)
        "#AB9ACE",  # 4: B型基簇 (lavender)
        "#F6D780",  # 5: C型主簇 (warm butter yellow)
        "#A64798",  # 6: C型基簇 (orchid magenta)
        "#5E4FA2",  # 7: 过渡簇   (deep indigo)
        "#4DA7B0",  # 8: 分泌簇   (teal cyan)
        "#1A7435",  # 9: 稀缺簇   (forest green)
    ]
    default_donors = {
        "A": ["#2F80BB", "#1B5E8D"],
        "B": ["#A6CEE6"],
        "C": ["#0D7355", "#168E6B", "#24A37D", "#0A5C44"],
    }

    if env_pal or env_custom:
        base = list(get_palette("auto"))
        if len(base) < 9:
            cmap_name = env_cmap if env_cmap else "tab10"
            cmap = plt.get_cmap(cmap_name)
            extra = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.08, 0.92, 9)]
            base = (base + extra)[:9]
        else:
            base = [mcolors.to_hex(c) for c in base[:9]]
        donors = {
            "A": [base[1], _adjust_lightness(base[1], 0.72)],
            "B": [_adjust_lightness(base[3], 1.28)],
            "C": [
                _adjust_lightness(base[0], 0.85),
                base[0],
                _adjust_lightness(base[0], 1.18),
                _adjust_lightness(base[0], 0.65),
            ],
        }
        return base, donors

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        clusters = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.06, 0.94, 9)]
        donors = {
            "A": [clusters[1], _adjust_lightness(clusters[1], 0.72)],
            "B": [_adjust_lightness(clusters[3], 1.25)],
            "C": [
                _adjust_lightness(clusters[6], 0.85),
                clusters[6],
                _adjust_lightness(clusters[6], 1.18),
                _adjust_lightness(clusters[6], 0.65),
            ],
        }
        return clusters, donors

    return default_clusters, default_donors


def _smooth_closed_polygon(ctrl_pts, samples_per_seg=12):
    """Catmull-Rom closed spline for natural organic UMAP lobe contours."""
    pts = np.asarray(ctrl_pts, dtype=float)
    n = len(pts)
    out = []
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(pt)
    return np.array(out)


def _sample_inside_poly(rng, poly, n_target, jitter=0.0, hole_polys=None, bias_fn=None):
    """Rejection-sample points uniformly (or with optional density bias) inside a closed polygon."""
    path = MplPath(poly)
    hole_paths = [MplPath(hp) for hp in (hole_polys or [])]
    xmin, ymin = poly.min(axis=0)
    xmax, ymax = poly.max(axis=0)
    collected = []
    total = 0
    while total < n_target:
        batch = max(int((n_target - total) * 2.2), 600)
        xs = rng.uniform(xmin, xmax, batch)
        ys = rng.uniform(ymin, ymax, batch)
        cand = np.column_stack([xs, ys])
        mask = path.contains_points(cand)
        for hp in hole_paths:
            mask &= ~hp.contains_points(cand)
        pts = cand[mask]
        if bias_fn is not None and len(pts) > 0:
            probs = np.clip(bias_fn(pts[:, 0], pts[:, 1]), 0.0, 1.0)
            keep = rng.random(len(pts)) < probs
            pts = pts[keep]
        if len(pts) > 0:
            collected.append(pts)
            total += len(pts)
    out = np.vstack(collected)[:n_target]
    if jitter > 0:
        out = out + rng.normal(0.0, jitter, size=out.shape)
    return out


def _generate_umap_data(seed=42):
    """
    Generate dense, organic 2D UMAP embedding reproducing the exact reference topology:
      - Top lobe: cluster 1 (A型主簇) & lower neck cluster 2 (A型基簇)
      - Upper-left lobe: cluster 3 (B型主簇) & inner edge cluster 4 (B型基簇)
      - Huge bottom lobe: cluster 5 (C型主簇) & right crescent cluster 6 (C型基簇)
      - Central white cavity hole surrounded by subtle scattered bridge points
      - Right curving arm: cluster 7 (过渡簇) & upper right lobe cluster 8 (分泌簇)
      - Far-right detached island: cluster 9 (稀缺簇)
    Returns (xy, cluster_idx[0..8], donor_grp[0=A,1=B,2=C], is_outlier[bool])
    """
    rng = np.random.default_rng(seed)

    # Central cavity hole (white negative space)
    hole_poly = _smooth_closed_polygon([
        (0.42, 0.45), (0.45, 0.50), (0.51, 0.51),
        (0.57, 0.47), (0.57, 0.40), (0.51, 0.36),
        (0.44, 0.38),
    ], samples_per_seg=8)

    # Outer lobe contours (normalized coords in [0, 1] x [0, 1])
    # 1 + 2: Top lobe (A) — wider plump crown matching reference
    poly_top = _smooth_closed_polygon([
        (0.22, 0.87), (0.31, 0.93), (0.43, 0.98), (0.50, 0.94),
        (0.54, 0.86), (0.53, 0.78), (0.51, 0.70), (0.51, 0.63),
        (0.51, 0.57), (0.46, 0.52), (0.38, 0.51), (0.31, 0.53),
        (0.25, 0.59), (0.24, 0.68), (0.23, 0.77), (0.20, 0.83),
    ])

    # 3: Upper-left lobe (B)
    poly_left = _smooth_closed_polygon([
        (0.05, 0.60), (0.11, 0.67), (0.20, 0.68), (0.29, 0.66),
        (0.35, 0.60), (0.36, 0.52), (0.33, 0.44), (0.25, 0.40),
        (0.14, 0.40), (0.07, 0.43), (0.03, 0.49), (0.02, 0.55),
    ])

    # 5 + 6: Large bottom lobe (C) — plump rounded balloon matching reference
    poly_bot = _smooth_closed_polygon([
        (0.05, 0.34), (0.13, 0.40), (0.24, 0.41), (0.36, 0.39),
        (0.45, 0.34), (0.50, 0.25), (0.52, 0.16), (0.48, 0.10),
        (0.41, 0.08), (0.33, 0.04), (0.22, 0.03), (0.12, 0.05),
        (0.05, 0.11), (0.03, 0.19), (0.03, 0.27),
    ])

    # 7: Right lower arm (过渡簇 / TA) — snuggled closer to cluster 6
    poly_ta = _smooth_closed_polygon([
        (0.47, 0.32), (0.54, 0.36), (0.61, 0.35), (0.68, 0.30),
        (0.75, 0.24), (0.77, 0.17), (0.72, 0.13), (0.63, 0.15),
        (0.55, 0.17), (0.48, 0.22),
    ])

    # 8: Right upper lobe (分泌簇 / Goblet)
    poly_gob = _smooth_closed_polygon([
        (0.61, 0.43), (0.65, 0.50), (0.72, 0.52), (0.77, 0.47),
        (0.79, 0.39), (0.79, 0.30), (0.76, 0.23), (0.69, 0.23),
        (0.63, 0.29), (0.60, 0.36),
    ])

    # 9: Detached island (稀缺簇 / EEC)
    poly_eec = _smooth_closed_polygon([
        (0.89, 0.52), (0.93, 0.55), (0.96, 0.54), (0.99, 0.51),
        (0.98, 0.48), (0.94, 0.47), (0.90, 0.49), (0.87, 0.50),
    ])

    all_xy = []
    all_cl = []
    all_dn = []
    all_out = []

    def add_pts(pts, cl_arr, dn_arr, out_flag=False):
        n = len(pts)
        all_xy.append(pts)
        all_cl.append(np.full(n, cl_arr, dtype=int) if np.isscalar(cl_arr) else np.asarray(cl_arr, dtype=int))
        all_dn.append(np.full(n, dn_arr, dtype=int) if np.isscalar(dn_arr) else np.asarray(dn_arr, dtype=int))
        all_out.append(np.full(n, out_flag, dtype=bool) if np.isscalar(out_flag) else np.asarray(out_flag, dtype=bool))

    # --- Top lobe (Clusters 1 and 2) ---
    pts_top = _sample_inside_poly(rng, poly_top, 5200, hole_polys=[hole_poly])
    # Curved boundary between 1 (upper) and 2 (lower-right neck)
    wave_12 = 0.655 + 0.025 * np.sin((pts_top[:, 0] - 0.38) * 14.0) - 0.08 * (pts_top[:, 0] - 0.34)
    p_c2 = 1.0 / (1.0 + np.exp((pts_top[:, 1] - wave_12) / 0.015))
    cl_top = np.where(rng.random(len(pts_top)) < p_c2, 1, 0)  # 0=cluster1, 1=cluster2
    # Add realistic minor yellow/mint scatter near bottom-right rim of cluster 2
    rim_mix = (pts_top[:, 1] < 0.60) & (pts_top[:, 0] > 0.43)
    rand_m = rng.random(len(pts_top))
    cl_top = np.where(rim_mix & (rand_m < 0.12), 4, cl_top)  # yellow
    cl_top = np.where(rim_mix & (rand_m >= 0.12) & (rand_m < 0.18), 2, cl_top)  # mint
    # Donor: overwhelmingly A (0), tiny specks of B (1) and C (2)
    r_d = rng.random(len(pts_top))
    dn_top = np.where(r_d < 0.94, 0, np.where(r_d < 0.975, 1, 2))
    add_pts(pts_top, cl_top, dn_top)

    # Extra dense sub-cluster for rose pink 2 bridging slightly into inner bay
    pts_c2b = rng.multivariate_normal([0.420, 0.592], [[0.0020, -0.0005], [-0.0005, 0.0010]], 520)
    mask_c2b = ~MplPath(hole_poly).contains_points(pts_c2b)
    pts_c2b = pts_c2b[mask_c2b]
    add_pts(pts_c2b, 1, np.where(rng.random(len(pts_c2b)) < 0.90, 0, 2))

    # --- Upper-left lobe (Cluster 3) ---
    pts_left = _sample_inside_poly(rng, poly_left, 4600, hole_polys=[hole_poly])
    # Slightly intermixed with A1/A2/C5 along inner right-lower seam
    seam_r = (pts_left[:, 0] > 0.25) & (pts_left[:, 1] < 0.52)
    rm = rng.random(len(pts_left))
    cl_left = np.full(len(pts_left), 2, dtype=int)
    cl_left = np.where(seam_r & (rm < 0.12), 0, cl_left)
    cl_left = np.where(seam_r & (rm >= 0.12) & (rm < 0.19), 4, cl_left)
    cl_left = np.where(seam_r & (rm >= 0.19) & (rm < 0.25), 3, cl_left)
    r_d = rng.random(len(pts_left))
    dn_left = np.where(r_d < 0.93, 1, np.where(r_d < 0.97, 0, 2))
    add_pts(pts_left, cl_left, dn_left)

    # --- Cluster 4 (lavender, Ile. SC) nestled left-below hole ---
    pts_c4 = rng.multivariate_normal([0.415, 0.418], [[0.0013, 0.0001], [0.0001, 0.0011]], 680)
    mask_c4 = ~MplPath(hole_poly).contains_points(pts_c4)
    pts_c4 = pts_c4[mask_c4]
    r_d = rng.random(len(pts_c4))
    dn_c4 = np.where(r_d < 0.72, 1, np.where(r_d < 0.88, 0, 2))
    rc4 = rng.random(len(pts_c4))
    cl_c4 = np.where(rc4 < 0.82, 3, np.where(rc4 < 0.91, 2, 5))
    add_pts(pts_c4, cl_c4, dn_c4)

    # --- Large bottom lobe (Clusters 5 and 6) ---
    pts_bot = _sample_inside_poly(rng, poly_bot, 10200, hole_polys=[hole_poly])
    # Crescent of cluster 6 (magenta) on right side + feathery infiltration into yellow 5
    score_c6 = (pts_bot[:, 0] - 0.405) * 20.0 - 0.9 * np.abs(pts_bot[:, 1] - 0.21) * 5.0
    p_c6 = 1.0 / (1.0 + np.exp(-score_c6))
    in_spray = (pts_bot[:, 0] > 0.25) & (pts_bot[:, 0] < 0.42) & (pts_bot[:, 1] > 0.18) & (pts_bot[:, 1] < 0.37)
    p_c6 = np.where(in_spray, np.maximum(p_c6, 0.16 * (pts_bot[:, 0] - 0.23) / 0.19), p_c6)
    cl_bot = np.where(rng.random(len(pts_bot)) < p_c6, 5, 4)
    r_extra = rng.random(len(pts_bot))
    cl_bot = np.where((pts_bot[:, 0] > 0.47) & (pts_bot[:, 1] > 0.16) & (r_extra < 0.10), 6, cl_bot)
    r_d = rng.random(len(pts_bot))
    dn_bot = np.where(r_d < 0.968, 2, np.where(r_d < 0.986, 0, 1))
    add_pts(pts_bot, cl_bot, dn_bot)

    # --- Right lower arm: Cluster 7 (TA, deep indigo) ---
    pts_ta = _sample_inside_poly(rng, poly_ta, 3200, hole_polys=[hole_poly])
    cl_ta = np.full(len(pts_ta), 6, dtype=int)
    rt = rng.random(len(pts_ta))
    cl_ta = np.where((pts_ta[:, 0] < 0.525) & (rt < 0.28), 5, cl_ta)
    cl_ta = np.where((pts_ta[:, 1] > 0.29) & (rt > 0.88), 7, cl_ta)
    r_d = rng.random(len(pts_ta))
    dn_ta = np.where(r_d < 0.42, 0, np.where(r_d < 0.80, 2, 1))
    add_pts(pts_ta, cl_ta, dn_ta)

    # --- Right upper lobe: Cluster 8 (Goblet, teal cyan) ---
    pts_gob = _sample_inside_poly(rng, poly_gob, 2400, hole_polys=[hole_poly])
    cl_gob = np.full(len(pts_gob), 7, dtype=int)
    rg = rng.random(len(pts_gob))
    cl_gob = np.where((pts_gob[:, 1] < 0.30) & (rg < 0.18), 6, cl_gob)
    cl_gob = np.where((pts_gob[:, 0] < 0.67) & (pts_gob[:, 1] > 0.31) & (rg > 0.88) & (rg < 0.95), 4, cl_gob)
    cl_gob = np.where((pts_gob[:, 0] < 0.66) & (rg >= 0.95), 2, cl_gob)
    r_d = rng.random(len(pts_gob))
    dn_gob = np.where(
        pts_gob[:, 1] > 0.40,
        np.where(r_d < 0.48, 1, np.where(r_d < 0.84, 0, 2)),
        np.where(r_d < 0.38, 2, np.where(r_d < 0.72, 0, 1)),
    )
    add_pts(pts_gob, cl_gob, dn_gob)

    # --- Detached far-right island: Cluster 9 (EEC, forest green) ---
    pts_eec = _sample_inside_poly(rng, poly_eec, 520)
    cl_eec = np.full(len(pts_eec), 8, dtype=int)
    cl_eec = np.where((pts_eec[:, 0] < 0.895) & (rng.random(len(pts_eec)) < 0.22), 4, cl_eec)
    r_d = rng.random(len(pts_eec))
    dn_eec = np.where(r_d < 0.54, 0, np.where(r_d < 0.78, 2, 1))
    add_pts(pts_eec, cl_eec, dn_eec)

    # --- Scattered bridge & halo outlier points (tighter for crisp white bays) ---
    bridge_clusters = [
        (0.11, 0.71, 0.032, 0.020, 14, [2, 2, 2, 0], [0.15, 0.80, 0.05]),       # above left lobe
        (0.20, 0.80, 0.018, 0.030, 10, [0, 0, 2], [0.85, 0.15, 0.0]),          # left of top lobe
        (0.50, 0.73, 0.022, 0.038, 18, [0, 1, 4], [0.85, 0.05, 0.10]),         # right notch of top lobe
        (0.53, 0.55, 0.025, 0.024, 18, [0, 1, 4, 5], [0.65, 0.15, 0.20]),      # tight scatter right of cluster 2
        (0.59, 0.44, 0.022, 0.028, 14, [7, 4, 6], [0.40, 0.25, 0.35]),         # tight scatter left of goblet
        (0.36, 0.43, 0.042, 0.034, 85, [2, 3, 4, 5, 1], [0.20, 0.45, 0.35]),   # central loose bridge
        (0.39, 0.52, 0.035, 0.022, 65, [1, 2, 3, 0, 4], [0.42, 0.38, 0.20]),   # upper central mix
        (0.30, 0.37, 0.058, 0.028, 110, [4, 2, 5, 3], [0.06, 0.24, 0.70]),     # mix between B and C
        (0.87, 0.49, 0.018, 0.012, 12, [8, 8, 4, 7], [0.55, 0.25, 0.20]),      # tail left of island
    ]
    for cx, cy, sx, sy, n, cl_c, dp in bridge_clusters:
        pts_b = rng.normal([cx, cy], [sx, sy], size=(n, 2))
        mask_b = ~MplPath(hole_poly).contains_points(pts_b)
        pts_b = pts_b[mask_b]
        if len(pts_b) == 0:
            continue
        cl_b = rng.choice(cl_c, size=len(pts_b))
        dn_b = rng.choice([0, 1, 2], size=len(pts_b), p=dp)
        add_pts(pts_b, cl_b, dn_b, out_flag=True)

    xy = np.vstack(all_xy)
    cl = np.concatenate(all_cl)
    dn = np.concatenate(all_dn)
    out = np.concatenate(all_out)

    # Shuffle rendering order so inter-cluster points weave naturally
    order = rng.permutation(len(xy))
    return xy[order], cl[order], dn[order], out[order]


def _draw_umap_arrow(ax, x0, y0, length=0.145, label_x="UMAP1", label_y="UMAP2"):
    """Draw crisp orthogonal L-shaped UMAP1/UMAP2 axis arrows in axes coordinates."""
    arrow_kw = dict(
        arrowstyle="-|>,head_width=0.22,head_length=0.36",
        lw=1.35,
        color="#000000",
        shrinkA=0,
        shrinkB=0,
        mutation_scale=11,
        clip_on=False,
    )
    ax.annotate("", xy=(x0 + length, y0), xytext=(x0, y0), xycoords="axes fraction",
                textcoords="axes fraction", arrowprops=arrow_kw)
    ax.annotate("", xy=(x0, y0 + length * 0.90), xytext=(x0, y0), xycoords="axes fraction",
                textcoords="axes fraction", arrowprops=arrow_kw)
    ax.text(
        x0 + length * 0.50, y0 - 0.022, label_x,
        transform=ax.transAxes, ha="center", va="top",
        fontsize=10.5, color="#000000",
    )
    ax.text(
        x0 - 0.020, y0 + length * 0.45, label_y,
        transform=ax.transAxes, ha="right", va="center", rotation=90,
        fontsize=10.5, color="#000000",
    )


def _draw_donor_legend(fig, donor_colors, x_anchor=0.312, y_top=0.845):
    """Draw clean unframed overlapping-circle legend matching panel h's Donor style."""
    fig.text(
        x_anchor + 0.008, y_top + 0.018, "样本来源",
        fontsize=12.5, ha="left", va="bottom", color="#000000",
    )
    rows = [
        ("区域 A", donor_colors["A"], 0.013),
        ("区域 B", donor_colors["B"], 0.0),
        ("区域 C", donor_colors["C"], 0.010),
    ]
    y_step = 0.050
    for idx, (label, shades, dx) in enumerate(rows):
        yc = y_top - 0.022 - idx * y_step
        n_sh = len(shades)
        # Rightmost circle sits closest to the text label
        for k, col in enumerate(shades):
            xc = x_anchor + 0.016 - (n_sh - 1 - k) * dx
            circ = mpatches.Ellipse(
                (xc, yc), width=0.0145, height=0.0145 * (11.3 / 6.0),
                transform=fig.transFigure,
                facecolor=col, edgecolor="#111111", linewidth=0.85,
                zorder=10 + k, clip_on=False,
            )
            fig.patches.append(circ)
        fig.text(
            x_anchor + 0.032, yc, label,
            fontsize=11.0, ha="left", va="center", color="#000000",
        )


def _draw_cluster_legend(fig, cluster_colors, labels, x_circ=0.818, y_top=0.842):
    """Draw crisp vertical numbered-circle legend matching panel i's Cell type style."""
    fig.text(
        x_circ + 0.008, y_top + 0.018, "簇群类型",
        fontsize=12.5, ha="left", va="bottom", color="#000000",
    )
    y_step = 0.049
    for idx, (col, lbl) in enumerate(zip(cluster_colors, labels)):
        yc = y_top - 0.024 - idx * y_step
        circ = mpatches.Ellipse(
            (x_circ, yc), width=0.0195, height=0.0195 * (11.3 / 6.0),
            transform=fig.transFigure,
            facecolor=col, edgecolor="#111111", linewidth=0.9,
            zorder=10, clip_on=False,
        )
        fig.patches.append(circ)
        fig.text(
            x_circ, yc - 0.001, str(idx + 1),
            fontsize=9.5, ha="center", va="center", color="#000000",
            zorder=11,
        )
        fig.text(
            x_circ + 0.020, yc, lbl,
            fontsize=11.0, ha="left", va="center", color="#000000",
        )


def main():
    cluster_colors, donor_colors = _resolve_colors()
    cluster_labels = [
        "A型主簇",
        "A型基簇",
        "B型主簇",
        "B型基簇",
        "C型主簇",
        "C型基簇",
        "过渡簇",
        "分泌簇",
        "稀缺簇",
    ]

    xy, cl_idx, dn_grp, is_out = _generate_umap_data(seed=2026)

    # Exact aspect ratio matching reference (1409 x 748 => 1.8837)
    fig = plt.figure(figsize=(11.30, 6.00), facecolor="#FFFFFF")

    # Shared axis geometry for left (h) and right (i) UMAPs so shapes match 1:1
    ax_h = fig.add_axes([0.022, 0.145, 0.375, 0.755])
    ax_i = fig.add_axes([0.402, 0.145, 0.375, 0.755])

    rng = np.random.default_rng(777)

    # Build donor shade colors per point (with subtle mottled mosaic inside Region A and C)
    donor_pt_colors = np.empty(len(xy), dtype=object)
    for grp_id, key in [(0, "A"), (1, "B"), (2, "C")]:
        mask = dn_grp == grp_id
        shades = donor_colors[key]
        if len(shades) == 1:
            donor_pt_colors[mask] = shades[0]
        else:
            choices = rng.integers(0, len(shades), size=mask.sum())
            donor_pt_colors[mask] = [shades[c] for c in choices]

    cluster_pt_colors = np.array([cluster_colors[c] for c in cl_idx], dtype=object)

    # --- Panel h: colored by sample source (Donor) — crisp silhouette, clean luminous interior ---
    # Pass 1: crisp ink silhouette underlay
    ax_h.scatter(xy[:, 0], xy[:, 1], s=13.5, c="#111111", edgecolors="none", linewidths=0, zorder=1)
    # Pass 2: smooth rich colored dots (high density fills solid inside, black only around rim & gaps!)
    ax_h.scatter(xy[:, 0], xy[:, 1], s=9.2, c=donor_pt_colors, edgecolors="none", linewidths=0, zorder=2)
    # Pass 3: crisp bordered outlier dots + whisper-light ~2.5% grain matching original Donor panel
    grain_mask = is_out | (rng.random(len(xy)) < 0.025)
    ax_h.scatter(
        xy[grain_mask, 0], xy[grain_mask, 1],
        s=9.5, c=donor_pt_colors[grain_mask],
        edgecolors="#111111", linewidths=0.28, zorder=3,
    )

    # --- Panel i: colored by cluster type (Cell type) — silky flat cluster interiors! ---
    # Pass 1: crisp ink silhouette underlay
    ax_i.scatter(xy[:, 0], xy[:, 1], s=13.5, c="#111111", edgecolors="none", linewidths=0, zorder=1)
    # Pass 2: silky smooth flat cluster fill
    ax_i.scatter(xy[:, 0], xy[:, 1], s=9.4, c=cluster_pt_colors, edgecolors="none", linewidths=0, zorder=2)
    # Pass 3: ONLY scattered bridge/outlier dots receive thin crisp black rings
    ax_i.scatter(
        xy[is_out, 0], xy[is_out, 1],
        s=9.5, c=cluster_pt_colors[is_out],
        edgecolors="#111111", linewidths=0.28, zorder=3,
    )

    # Numbered cluster badge circles (1..9) on Panel i
    badge_positions = [
        (0.390, 0.805),  # 1: A型主簇
        (0.425, 0.625),  # 2: A型基簇
        (0.175, 0.545),  # 3: B型主簇
        (0.425, 0.425),  # 4: B型基簇
        (0.235, 0.215),  # 5: C型主簇
        (0.432, 0.245),  # 6: C型基簇
        (0.665, 0.200),  # 7: 过渡簇
        (0.715, 0.382),  # 8: 分泌簇
        (0.840, 0.605),  # 9: 稀缺簇 (above-left of detached island)
    ]
    for idx, (bx, by) in enumerate(badge_positions):
        ax_i.scatter(
            [bx], [by], s=440, c=[cluster_colors[idx]],
            edgecolors="#111111", linewidths=1.0, zorder=6,
        )
        ax_i.text(
            bx, by - 0.004, str(idx + 1),
            ha="center", va="center", fontsize=11.0,
            color="#000000", zorder=7,
        )

    for ax in (ax_h, ax_i):
        ax.set_xlim(-0.02, 1.03)
        ax.set_ylim(-0.02, 1.03)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")

    # Orthogonal L-shaped axis arrows matching exact corner positions of original
    _draw_umap_arrow(ax_h, x0=0.585, y0=-0.032, length=0.175, label_x="UMAP1", label_y="UMAP2")
    _draw_umap_arrow(ax_i, x0=0.042, y0=-0.032, length=0.175, label_x="UMAP1", label_y="UMAP2")

    # Panel letters h / i
    fig.text(0.032, 0.885, "h", fontsize=17.5, fontweight="bold", ha="left", va="bottom", color="#000000")
    fig.text(0.422, 0.885, "i", fontsize=17.5, fontweight="bold", ha="left", va="bottom", color="#000000")

    # Legends
    _draw_donor_legend(fig, donor_colors, x_anchor=0.285, y_top=0.845)
    _draw_cluster_legend(fig, cluster_colors, cluster_labels, x_circ=0.806, y_top=0.842)

    # --- Bottom-right horizontal 100% stacked bar chart (Proportion) ---
    ax_bar = fig.add_axes([0.694, 0.100, 0.276, 0.154])

    # Segment order (left to right) matching original bar visual exactly:
    # [TA(6), Duo.SC(1), Ile.SC(3), Colon.SC(5), Duo.Ent(0), Ile.Ent(2), Colonocyte(4), EEC(8), Goblet(7)]
    seg_order = [6, 1, 3, 5, 0, 2, 4, 8, 7]
    # Exact proportions (top row = 区域 A, middle = 区域 B, bottom = 区域 C)
    props = {
        "区域 A": [0.038, 0.170, 0.000, 0.000, 0.720, 0.014, 0.011, 0.022, 0.025],
        "区域 B": [0.052, 0.009, 0.008, 0.015, 0.026, 0.790, 0.044, 0.009, 0.047],
        "区域 C": [0.088, 0.000, 0.000, 0.104, 0.008, 0.007, 0.732, 0.011, 0.050],
    }
    bar_labels = ["区域 C", "区域 B", "区域 A"]  # bottom to top on y-axis
    y_pos = np.array([0.0, 1.0, 2.0])
    bar_h = 0.88

    for yi, blbl in zip(y_pos, bar_labels):
        left = 0.0
        for s_idx, val in zip(seg_order, props[blbl]):
            if val <= 0.0:
                continue
            ax_bar.barh(
                yi, val, left=left, height=bar_h,
                color=cluster_colors[s_idx],
                edgecolor="#111111", linewidth=0.75,
            )
            left += val

    ax_bar.set_xlim(0.0, 1.0)
    ax_bar.set_ylim(-0.56, 2.56)
    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(bar_labels, fontsize=10.5, color="#000000")
    ax_bar.set_xticks([0.0, 0.5, 1.0])
    ax_bar.set_xticklabels(["0", "0.5", "1"], fontsize=10.5, color="#000000")
    ax_bar.set_xlabel("占比", fontsize=11.0, labelpad=4, color="#000000")

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(0.95)
    ax_bar.spines["bottom"].set_linewidth(0.95)
    ax_bar.tick_params(axis="y", length=3.2, width=0.9, pad=4)
    ax_bar.tick_params(axis="x", length=3.5, width=0.9, pad=3)

    # Subtle framing rectangle around each bar row's exact 0..1 span is already formed by barh edgecolors

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00234.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
