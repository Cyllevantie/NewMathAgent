# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _is_recolor_active() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _expand_palette(base_colors, n: int):
    if len(base_colors) >= n:
        return list(base_colors[:n])
    cmap = mcolors.LinearSegmentedColormap.from_list("ext", base_colors)
    return [mcolors.to_hex(cmap(i / max(n - 1, 1))) for i in range(n)]


def _tint(hex_color: str, factor: float = 0.55) -> str:
    r, g, b = mcolors.to_rgb(hex_color)
    return mcolors.to_hex((r + (1 - r) * factor, g + (1 - g) * factor, b + (1 - b) * factor))


def _darken(hex_color: str, factor: float = 0.72) -> str:
    r, g, b = mcolors.to_rgb(hex_color)
    return mcolors.to_hex((r * factor, g * factor, b * factor))


def _get_colors():
    # Exact 1:1 original palette
    cluster_orig = {
        "C1": "#DFA78B",  # top-left peach
        "A1": "#D57D74",  # upper-left salmon
        "A2": "#E88D8D",  # upper-center coral pink
        "K":  "#DC2020",  # central red hotspot
        "M1": "#6C3E2E",  # upper-right dark brown
        "R1": "#E2CFD3",  # right blush grey
        "U":  "#C7C7C7",  # unassigned light grey
        "G1": "#BD8748",  # ochre right-mid
        "R2": "#92708B",  # dusty mauve right-lower
        "G2": "#E58D38",  # bright orange lower-right
        "B4": "#4284B8",  # steel blue bottom-right
        "B5": "#5F6C76",  # slate grey bottom
        "B3": "#58A8DE",  # sky blue bottom-center
        "B2": "#4690C5",  # cerulean lower-left-center
        "A3": "#1AA64B",  # emerald green left-center
        "A4": "#A3AA3B",  # olive yellow far-left
    }
    group_orig = {
        "L_edge": "#B8292F",
        "L_fill": "#EF9A9A",
        "L_box_fill": "#DE8586",
        "L_mean": "#BF2429",
        "H_edge": "#3E8E4C",
        "H_fill": "#A8E5AE",
        "H_box_edge": "#5A9B76",
        "H_box_fill": "#B9E0C8",
        "H_mean": "#1B5E20",
    }
    sankey_orig = {
        "strong": "#7CB889",
        "expand": "#6DCDA0",
        "contract": "#F3AAAA",
    }
    contour_orig = {
        "C1": "#E5A582",
        "A2": "#D8603C",
        "U":  "#D0D0D0",
        "R":  "#8B59A7",
        "G":  "#E59142",
        "A":  "#2DA957",
        "B":  "#2B4F77",
    }
    density_stops = [
        (0.00, "#FFFFFF"),
        (0.10, "#DCE3F2"),
        (0.22, "#7C9ED1"),
        (0.36, "#3C6BB0"),
        (0.50, "#6EB2CC"),
        (0.64, "#D7E8E6"),
        (0.76, "#F7E6B8"),
        (0.88, "#F29C58"),
        (1.00, "#DE4724"),
    ]
    density_cmap = mcolors.LinearSegmentedColormap.from_list("natgen_dens", density_stops)

    if _is_recolor_active():
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#2B6CB0", "#E53E3E", "#38A169", "#D69E2E", "#805AD5", "#319795"]
        exp = _expand_palette(pal, len(cluster_orig))
        keys = list(cluster_orig.keys())
        cluster_orig = {k: exp[i] for i, k in enumerate(keys)}
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else "#D69E2E"
        c2 = pal[2] if len(pal) > 2 else _darken(c0, 0.72)
        group_orig = {
            "L_edge": _darken(c0, 0.72),
            "L_fill": _tint(c0, 0.45),
            "L_box_fill": _tint(c0, 0.35),
            "L_mean": _darken(c0, 0.65),
            "H_edge": _darken(c1, 0.72),
            "H_fill": _tint(c1, 0.45),
            "H_box_edge": _darken(c1, 0.78),
            "H_box_fill": _tint(c1, 0.50),
            "H_mean": _darken(c1, 0.60),
        }
        sankey_orig = {
            "strong": _darken(c2, 0.85),
            "expand": _tint(c1, 0.25),
            "contract": _tint(c0, 0.40),
        }
        ckeys = list(contour_orig.keys())
        cexp = _expand_palette(pal, len(ckeys))
        contour_orig = {k: cexp[i] for i, k in enumerate(ckeys)}
        if not os.environ.get("NMA_FIG_CMAP", "").strip():
            density_cmap = mcolors.LinearSegmentedColormap.from_list(
                "recolor_dens", ["#FFFFFF", _tint(c0, 0.5), c0, _tint(c1, 0.4), c1]
            )

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        density_cmap = plt.get_cmap(cmap_env)

    return cluster_orig, group_orig, sankey_orig, contour_orig, density_cmap


def _gen_umap_clusters(rng):
    # (key, center, cov_or_scale, n_pts, angle_deg, jitter_curve)
    specs = [
        ("C1", (-5.5, 2.2), (1.15, 0.85), 1400, 32),
        ("A1", (-2.2, 2.6), (1.25, 0.90), 2200, -18),
        ("A2", (0.2, 2.8), (1.05, 0.85), 1200, 15),
        ("K",  (-0.5, 0.4), (0.38, 0.32), 520, 20),
        ("M1", (4.5, 3.6), (0.38, 0.42), 260, -25),
        ("R1", (4.9, 1.3), (0.75, 0.65), 750, 22),
        ("U",  (1.5, 1.2), (1.05, 0.95), 950, -10),
        ("G1", (3.8, 0.2), (0.48, 0.42), 380, 18),
        ("R2", (5.9, -1.2), (0.72, 0.95), 1350, 18),
        ("G2", (2.8, -1.7), (0.46, 0.92), 680, 28),
        ("B4", (3.2, -3.9), (0.78, 0.72), 1150, -15),
        ("B5", (0.6, -5.2), (0.55, 0.36), 340, 8),
        ("B3", (-0.5, -3.7), (1.12, 0.88), 2100, -18),
        ("B2", (-1.8, -2.5), (0.98, 0.78), 1650, -22),
        ("A3", (-3.1, -0.7), (1.08, 1.18), 3200, 16),
        ("A4", (-5.2, -0.2), (0.62, 0.45), 420, -12),
    ]
    data = {}
    for key, (cx, cy), (sx, sy), n, ang in specs:
        th = np.deg2rad(ang)
        rot = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        # slightly truncated Gaussian + small halo
        pts = rng.normal(0.0, 1.0, size=(n, 2))
        r = np.linalg.norm(pts, axis=1)
        keep = r < 2.35
        pts = pts[keep]
        # add mild non-elliptical warp for organic UMAP shape
        pts[:, 0] *= sx
        pts[:, 1] *= sy
        pts[:, 0] += 0.14 * np.sin(pts[:, 1] * 1.4)
        pts[:, 1] += 0.10 * np.cos(pts[:, 0] * 1.3)
        pts = pts @ rot.T
        pts[:, 0] += cx
        pts[:, 1] += cy
        data[key] = pts

    # Fine filament connecting A3 -> C1 and G2 -> B4 to echo biological manifold bridges
    t1 = rng.uniform(0, 1, 350)
    bridge1 = np.column_stack([
        -3.5 - 2.0 * t1 + rng.normal(0, 0.45, len(t1)),
        -0.2 + 2.4 * t1 + rng.normal(0, 0.42, len(t1)),
    ])
    data["C1"] = np.vstack([data["C1"], bridge1[:180]])
    data["A3"] = np.vstack([data["A3"], bridge1[180:]])

    t2 = rng.uniform(0, 1, 220)
    bridge2 = np.column_stack([
        1.7 + 1.8 * t2 + rng.normal(0, 0.25, len(t2)),
        -0.3 - 2.3 * t2 + rng.normal(0, 0.22, len(t2)),
    ])
    data["G2"] = np.vstack([data["G2"], bridge2])
    return data


def _draw_packed_circle(ax, cx, cy, R, color, rng, max_dots=680, min_r=0.14):
    """Draw a large cluster circle filled with tightly packed sub-circles (golden-angle phyllotaxis)."""
    # Soft outer rim of tiny packed circles so cluster silhouette matches Nat Genet panel b
    bg_circle = mpatches.Circle((cx, cy), R, facecolor=color, edgecolor="none", alpha=0.86, zorder=2)
    ax.add_patch(bg_circle)

    golden = np.pi * (3.0 - np.sqrt(5.0))
    n = max(18, int(min(max_dots, (R ** 2) * 32)))
    idx = np.arange(1, n + 1, dtype=float)
    rr = R * 0.94 * np.sqrt(idx / n)
    th = idx * golden + rng.uniform(0, 2 * np.pi)
    xs = cx + rr * np.cos(th)
    ys = cy + rr * np.sin(th)

    # Varying sub-circle radii (larger slightly toward center/random hubs)
    base_rad = (R / np.sqrt(n)) * 0.78
    radii = np.clip(base_rad * rng.uniform(0.55, 1.38, size=n), min_r, R * 0.24)
    # Draw white negative-space rings to create crisp packed bubble mosaic
    # Compute subtle lightness variation for depth
    r0, g0, b0 = mcolors.to_rgb(color)
    for x, y, rad in zip(xs, ys, radii):
        if np.hypot(x - cx, y - cy) + rad * 0.55 > R * 1.02:
            continue
        # slightly brighten interior dots for authentic packed-bubble look
        shift = rng.uniform(-0.08, 0.14)
        col = (
            np.clip(r0 + shift, 0, 1),
            np.clip(g0 + shift, 0, 1),
            np.clip(b0 + shift, 0, 1),
        )
        c = mpatches.Circle(
            (x, y), rad,
            facecolor=col, edgecolor="#FFFFFF", linewidth=0.22,
            alpha=0.96, zorder=3,
        )
        ax.add_patch(c)


def _draw_panel_b(ax, ccols, rng):
    # Ordered back-to-front to recreate exact layered cluster packing
    clusters = [
        # (key, x, y, radius, max_dots)
        ("C1", -9.3,  2.8, 4.1, 460),
        ("A1", -4.7,  4.4, 4.8, 560),
        ("A2",  0.8,  5.6, 2.3, 180),
        ("A4", -6.5, -1.8, 2.1, 140),
        ("A3", -2.9, -1.4, 4.9, 640),
        ("K",  -0.3,  3.1, 1.25, 65),
        ("U",   4.0,  2.6, 3.0, 260),
        ("R1",  3.3,  5.6, 1.5, 85),
        ("M1",  0.4,  2.1, 0.65, 22),
        ("G1",  2.6,  0.4, 0.80, 30),
        ("G2",  3.3, -0.3, 0.72, 26),
        ("R2",  4.8, -0.4, 1.55, 95),
        ("B2", -0.2, -3.5, 4.4, 520),
        ("B3", -0.3, -7.2, 4.3, 520),
        ("B4",  6.1, -3.9, 3.4, 340),
        ("B5",  4.5, -9.2, 1.15, 55),
    ]
    for key, x, y, R, md in clusters:
        _draw_packed_circle(ax, x, y, R, ccols[key], rng, max_dots=md, min_r=0.09)

    ax.set_xlim(-13.8, 12.6)
    ax.set_ylim(-12.2, 12.2)
    ax.set_xticks([-10, -5, 0, 5, 10])
    ax.set_yticks([-10, -5, 0, 5, 10])
    ax.set_xlabel("UMAP 1", fontsize=9.2, labelpad=3)
    ax.set_ylabel("UMAP 2", fontsize=9.2, labelpad=2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8.0, length=3.0)

    # Size legend inside upper right
    ax.text(12.2, 10.7, "簇群规模", fontsize=8.4, ha="right", va="center", color="#1A1A1A")
    ax.scatter([7.9], [9.1], s=26, color="#7E8285", edgecolors="none", zorder=5)
    ax.text(8.9, 9.1, "50", fontsize=7.8, va="center", ha="left", color="#222222")
    ax.scatter([7.9], [7.3], s=145, color="#7E8285", edgecolors="none", zorder=5)
    ax.text(9.2, 7.3, "350", fontsize=7.8, va="center", ha="left", color="#222222")


def _draw_panel_d(ax, gcols):
    # Low-response (L) samples — spaced cleanly for legible numbered bubbles
    L_ids = [10, 11, 13, 14, 16, 17, 21, 23]
    L_x = np.array([0.66, 0.87, 0.77, 1.07, 0.90, 1.03, 0.99, 0.96])
    L_y = np.array([0.023, 0.007, 0.011, 0.008, 0.029, 0.041, 0.012, 0.001])
    L_sz = np.array([4.5, 5.8, 5.5, 6.2, 8.8, 7.2, 6.5, 4.8])

    # High-response (H) samples — wider airy cloud matching source
    H_ids = [1, 2, 3, 5, 6, 7, 8, 9, 12, 15, 18, 19, 20, 22, 25]
    H_x = np.array([1.92, 1.54, 1.71, 1.88, 1.62, 1.43, 1.40, 1.74, 1.51, 1.32, 1.63, 1.81, 1.41, 1.46, 1.46])
    H_y = np.array([0.023, 0.036, 0.031, 0.014, 0.025, 0.016, 0.060, 0.069, 0.019, 0.021, 0.016, 0.023, 0.028, 0.034, 0.135])
    H_sz = np.array([9.5, 9.0, 8.5, 4.5, 7.0, 6.2, 10.5, 9.0, 7.2, 5.5, 6.2, 7.5, 7.0, 5.5, 8.2])

    ax.scatter(
        L_x, L_y, s=L_sz * 15.5,
        facecolor=gcols["L_fill"], edgecolor=gcols["L_edge"],
        linewidth=0.95, alpha=0.78, zorder=3,
    )
    ax.scatter(
        H_x, H_y, s=H_sz * 15.5,
        facecolor=gcols["H_fill"], edgecolor=gcols["H_edge"],
        linewidth=0.95, alpha=0.78, zorder=3,
    )

    # Mean ± SEM error bars
    ax.errorbar(
        [0.85], [0.015], yerr=[0.0045],
        fmt="s", markersize=4.4, color=gcols["L_mean"],
        ecolor=gcols["L_mean"], elinewidth=1.4, capsize=3.8, capthick=1.3, zorder=5,
    )
    ax.errorbar(
        [1.56], [0.028], yerr=[0.0095],
        fmt="s", markersize=4.4, color=gcols["H_mean"],
        ecolor=gcols["H_mean"], elinewidth=1.4, capsize=3.8, capthick=1.3, zorder=5,
    )

    # Clean non-overlapping sample IDs inside/beside bubbles
    L_offsets = {
        11: (-0.06, -0.004), 13: (-0.055, 0.002), 14: (0.045, 0.0),
        21: (0.0, 0.002), 23: (0.0, -0.006),
    }
    for sid, x, y in zip(L_ids, L_x, L_y):
        dx, dy = L_offsets.get(sid, (0.0, 0.0))
        ax.text(x + dx, y + dy, str(sid), fontsize=5.3, ha="center", va="center", color="#222222", zorder=6)

    H_offsets = {
        5: (0.0, -0.007), 15: (-0.045, 0.0), 7: (-0.03, -0.004),
        12: (0.01, -0.002), 20: (-0.05, 0.002), 22: (-0.03, 0.005),
        6: (0.0, 0.001), 3: (0.0, 0.001), 18: (0.015, -0.004),
        19: (0.0, 0.0), 1: (0.01, 0.0),
    }
    for sid, x, y in zip(H_ids, H_x, H_y):
        dx, dy = H_offsets.get(sid, (0.0, 0.0))
        ax.text(x + dx, y + dy, str(sid), fontsize=5.1, ha="center", va="center", color="#1A1A1A", zorder=6)

    # Significance bracket
    by = 0.146
    ax.plot([0.88, 0.88, 1.62, 1.62], [by - 0.003, by, by, by - 0.003], color="#333333", lw=0.8)
    ax.text(1.25, by + 0.003, "$P = 0.050$", fontsize=8.0, ha="center", va="bottom", color="#222222")

    ax.set_xlim(0.52, 2.06)
    ax.set_ylim(-0.010, 0.165)
    ax.set_xticks([0.88, 1.62])
    ax.set_xticklabels(["L组", "H组"], fontsize=9.0)
    ax.set_yticks([0.0, 0.05, 0.10, 0.15])
    ax.set_yticklabels(["0", "0.05", "0.10", "0.15"], fontsize=8.2)
    ax.set_ylabel("平均簇群规模", fontsize=9.2, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Bubble size legend to the right of panel d
    lx = 2.09
    ax.text(lx, 0.158, "规模", fontsize=8.2, ha="left", va="center", color="#222222", clip_on=False)
    for sz_val, yy in [(5, 0.142), (10, 0.125), (15, 0.106)]:
        ax.scatter(
            [lx + 0.04], [yy], s=sz_val * 15.5,
            facecolor="none", edgecolor="#333333", linewidth=0.9, clip_on=False,
        )
        ax.text(lx + 0.15, yy, str(sz_val), fontsize=7.6, va="center", ha="left", color="#222222", clip_on=False)


def _compute_density_grid(X, Y, peaks):
    Z = np.zeros_like(X, dtype=float)
    for (mx, my, sx, sy, amp, ang) in peaks:
        th = np.deg2rad(ang)
        dx = X - mx
        dy = Y - my
        xr = dx * np.cos(th) + dy * np.sin(th)
        yr = -dx * np.sin(th) + dy * np.cos(th)
        Z += amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))
    Z = gaussian_filter(Z, sigma=0.8)
    return Z


def _draw_panel_c(fig, contour_cols, density_cmap):
    xs = np.linspace(-9.0, 9.0, 180)
    ys = np.linspace(-6.8, 6.2, 140)
    X, Y = np.meshgrid(xs, ys)

    # Shared super-cluster outline definitions (x, y, sx, sy, angle)
    outlines = [
        ("C1", [(-6.4, 2.2, 1.35, 1.65, -24), (-5.2, 3.6, 0.95, 0.95, 10)], 0.50),
        ("A2", [(-0.8, 3.4, 1.55, 0.95, 10), (1.0, 3.8, 1.05, 0.85, -18)], 0.52),
        ("U",  [(1.6, 1.4, 1.25, 1.15, -15), (1.0, 0.4, 0.95, 0.80, 15)], 0.52),
        ("R",  [(5.6, -0.3, 1.15, 1.65, 14), (4.8, 1.4, 0.95, 0.85, -12)], 0.50),
        ("G",  [(3.5, -1.3, 0.85, 1.25, 22), (4.5, -2.5, 0.85, 0.72, -18)], 0.52),
        ("A",  [(-3.7, -0.3, 0.85, 1.25, 18), (-4.7, -0.8, 0.75, 0.52, -12)], 0.52),
        ("B",  [
            (-2.0, 1.6, 1.20, 1.45, 8),
            (-1.2, -1.2, 1.45, 1.65, 22),
            (0.8, -3.5, 1.45, 1.45, -18),
            (3.7, -3.8, 1.10, 0.92, 10),
        ], 0.42),
    ]

    # Density peaks for Baseline (T0), Stage (T1), End (T2)
    peaks_T0 = [
        (-6.2, 1.7, 1.05, 0.85, 0.16, 18),
        (-2.5, 2.3, 0.95, 1.15, 0.22, 10),
        (-1.8, -0.1, 1.05, 1.35, 0.34, 18),
        (0.2, -2.6, 1.15, 1.05, 0.23, -22),
        (1.0, -4.3, 1.05, 0.85, 0.36, -18),
        (4.0, -3.8, 0.95, 0.72, 0.19, 12),
        (-0.5, 1.2, 0.92, 0.95, 0.18, 0),
        (-3.2, -1.2, 0.75, 0.85, 0.13, 20),
    ]
    peaks_T1 = [
        (-6.2, 1.8, 0.98, 0.85, 0.38, 18),
        (-2.4, 2.1, 0.92, 1.05, 0.23, 12),
        (-1.5, -0.1, 0.98, 1.25, 0.32, 22),
        (0.8, -3.9, 0.98, 0.98, 0.44, -15),
        (0.2, -1.8, 1.05, 0.95, 0.18, -20),
        (4.2, -3.8, 0.95, 0.68, 0.16, 10),
        (-2.9, -1.2, 0.72, 0.78, 0.12, 20),
    ]
    peaks_T2 = [
        (-6.1, 1.8, 1.02, 0.86, 0.21, 18),
        (-2.3, 2.5, 0.95, 1.08, 0.32, 12),
        (-1.6, 0.2, 1.05, 1.25, 0.30, 20),
        (0.8, -3.8, 1.02, 0.95, 0.41, -15),
        (0.1, -2.1, 1.05, 1.05, 0.23, -20),
        (4.1, -3.8, 0.92, 0.68, 0.19, 10),
        (-2.9, -1.1, 0.72, 0.75, 0.13, 20),
    ]

    titles = ["基线期 (T0)", "阶段期 (T1)", "终止期 (T2)"]
    all_peaks = [peaks_T0, peaks_T1, peaks_T2]
    lefts = [0.058, 0.335, 0.612]
    width = 0.245
    bottom = 0.556
    height = 0.178

    levels = np.linspace(0.055, 0.44, 48)
    mappable = None
    for idx, (lft, title, pks) in enumerate(zip(lefts, titles, all_peaks)):
        ax = fig.add_axes([lft, bottom, width, height])
        Z = _compute_density_grid(X, Y, pks)
        Z_plot = np.ma.masked_less(Z, 0.055)
        cf = ax.contourf(
            X, Y, Z_plot, levels=levels, cmap=density_cmap,
            vmin=0.04, vmax=0.45, extend="max", zorder=1,
        )
        mappable = cf
        # Subtle internal dark contour rings
        ax.contour(X, Y, Z, levels=[0.11, 0.24], colors=["#223344"], linewidths=0.45, alpha=0.55, zorder=2)

        # Super-cluster colored boundary contours
        for key, lobes, thr in outlines:
            H = np.zeros_like(X)
            for (mx, my, sx, sy, ang) in lobes:
                th = np.deg2rad(ang)
                xr = (X - mx) * np.cos(th) + (Y - my) * np.sin(th)
                yr = -(X - mx) * np.sin(th) + (Y - my) * np.cos(th)
                H += np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))
            ax.contour(
                X, Y, H, levels=[thr],
                colors=[contour_cols[key]], linewidths=0.95, zorder=3,
            )

        if idx == 0:
            ax.text(-8.3, 4.1, "调节簇 C1", fontsize=7.5, color=contour_cols["C1"], fontweight="bold")
            ax.text(0.4, 5.1, "低频簇 A2", fontsize=7.5, color=contour_cols["A2"], ha="center", fontweight="bold")
            ax.text(2.4, 2.0, "未标 U", fontsize=7.5, color="#828282", fontweight="bold")
            ax.text(6.3, 1.6, "效应 R", fontsize=7.5, color=contour_cols["R"], ha="left", fontweight="bold")
            ax.text(5.1, -2.5, "分支 G", fontsize=7.5, color=contour_cols["G"], ha="left", fontweight="bold")
            ax.text(-5.2, -2.3, "主簇 A", fontsize=7.5, color=contour_cols["A"], ha="center", fontweight="bold")
            ax.text(-2.6, -5.0, "主簇 B", fontsize=7.5, color=contour_cols["B"], ha="center", fontweight="bold")
            ax.set_ylabel("UMAP 2", fontsize=9.2, labelpad=2)
            ax.set_yticks([-6, -3, 0, 3])
            ax.set_yticklabels(["-6", "-3", "0", "3"], fontsize=8.0)
        else:
            ax.set_yticks([-6, -3, 0, 3])
            ax.set_yticklabels([])

        ax.set_title(title, fontsize=9.2, pad=5, color="#1A1A1A")
        ax.set_xlabel("UMAP 1", fontsize=9.2, labelpad=3)
        ax.set_xlim(-8.8, 8.8)
        ax.set_ylim(-6.6, 6.2)
        ax.set_xticks([-5, 0, 5])
        ax.tick_params(axis="x", labelsize=8.0, length=3.0)
        ax.tick_params(axis="y", length=3.0)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        if idx == 0:
            ax_first = ax

    cax = fig.add_axes([0.902, bottom + 0.032, 0.019, height - 0.056])
    cb = fig.colorbar(mappable, cax=cax, ticks=[0.1, 0.2, 0.3, 0.4])
    cb.ax.tick_params(labelsize=8.2, length=0, pad=3)
    cb.outline.set_visible(False)
    cax.set_title("密度", fontsize=9.0, pad=7, color="#1A1A1A")
    return ax_first


def _bezier_ribbon(ax, x0, y0_bot, y0_top, x1, y1_bot, y1_top, color, alpha=0.78, zorder=2):
    cx0 = x0 + (x1 - x0) * 0.44
    cx1 = x1 - (x1 - x0) * 0.44
    verts = [
        (x0, y0_bot),
        (cx0, y0_bot), (cx1, y1_bot), (x1, y1_bot),
        (x1, y1_top),
        (cx1, y1_top), (cx0, y0_top), (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    patch = mpatches.PathPatch(
        MplPath(verts, codes), facecolor=color, edgecolor="none",
        alpha=alpha, zorder=zorder,
    )
    ax.add_patch(patch)


def _draw_alluvial(ax, title, ylabel, left_labels, left_sizes, right_labels, right_sizes,
                   flows, right_colors, yticks, show_legend=False):
    """
    flows: matrix shape (n_left, n_right), bottom-to-top order for both left & right strata.
    """
    total = float(sum(left_sizes))
    bar_w = 0.24
    xL0, xL1 = 0.0, bar_w
    xR0, xR1 = 1.0 - bar_w, 1.0

    # Cumulative bottom-to-top positions for left & right strata
    L_bot = np.cumsum([0.0] + list(left_sizes[:-1]))
    R_bot = np.cumsum([0.0] + list(right_sizes[:-1]))

    # Track running offset inside each stratum
    L_off = L_bot.copy()
    R_off = R_bot.copy()

    # Draw ribbons ordered so large green sits nicely under coral/strong overlap
    for j in range(len(right_labels)):
        for i in range(len(left_labels)):
            val = float(flows[i][j])
            if val <= 0:
                continue
            y0b, y0t = L_off[i], L_off[i] + val
            y1b, y1t = R_off[j], R_off[j] + val
            L_off[i] += val
            R_off[j] += val
            # Slight transparency mimics exact alluvial blending in source
            z = 2 if j == 1 else (3 if j == 0 else 4)
            _bezier_ribbon(ax, xL1, y0b, y0t, xR0, y1b, y1t, right_colors[j], alpha=0.80, zorder=z)

    # Left white bars with dark borders
    for lbl, b, sz in zip(left_labels, L_bot, left_sizes):
        rect = mpatches.Rectangle(
            (xL0, b), bar_w, sz, facecolor="#FFFFFF",
            edgecolor="#3A3A3A", linewidth=0.75, zorder=5,
        )
        ax.add_patch(rect)
        fs = 6.8 if sz / total < 0.07 else 8.0
        ax.text(xL0 + bar_w * 0.5, b + sz * 0.5, lbl, fontsize=fs, ha="center", va="center", color="#222222", zorder=6)

    # Right colored bars with dark borders
    for lbl, b, sz, col in zip(right_labels, R_bot, right_sizes, right_colors):
        rect = mpatches.Rectangle(
            (xR0, b), bar_w, sz, facecolor=col,
            edgecolor="#3A3A3A", linewidth=0.75, zorder=5,
        )
        ax.add_patch(rect)
        ax.text(xR0 + bar_w * 0.5, b + sz * 0.5, lbl, fontsize=8.0, ha="center", va="center", color="#1A1A1A", zorder=6)

    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-total * 0.015, total * 1.025)
    ax.set_xticks([bar_w * 0.5, 1.0 - bar_w * 0.5])
    ax.set_xticklabels(["基线状态", "基线至 T1"], fontsize=8.8)
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{y:,}" for y in yticks], fontsize=8.0)
    ax.set_ylabel(ylabel, fontsize=9.2, labelpad=4)
    ax.set_title(title, fontsize=9.4, pad=5, color="#1A1A1A")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="x", length=0, pad=5)
    ax.tick_params(axis="y", length=0, pad=4)

    if show_legend:
        handles = [
            mpatches.Patch(facecolor=right_colors[2], edgecolor="none", label="强扩张"),
            mpatches.Patch(facecolor=right_colors[1], edgecolor="none", label="扩张"),
            mpatches.Patch(facecolor=right_colors[0], edgecolor="none", label="收缩"),
        ]
        ax.legend(
            handles=handles, loc="center left", bbox_to_anchor=(1.02, 0.50),
            frameon=False, fontsize=8.4, handlelength=1.0, handleheight=1.0, labelspacing=0.6,
        )


def _repel_labels(ys, min_sep, ylo, yhi):
    """Deterministic bounded 1D label repulsion preserving order with guaranteed min_sep."""
    order = np.argsort(ys)
    out = np.array(ys, dtype=float)
    # Forward pass
    for k in range(1, len(order)):
        i_prev, i_curr = order[k - 1], order[k]
        if out[i_curr] - out[i_prev] < min_sep:
            out[i_curr] = out[i_prev] + min_sep
    # Clamp top and backward pass
    if len(order) > 0 and out[order[-1]] > yhi:
        out[order[-1]] = yhi
        for k in range(len(order) - 2, -1, -1):
            i_curr, i_next = order[k], order[k + 1]
            if out[i_next] - out[i_curr] < min_sep:
                out[i_curr] = out[i_next] - min_sep
    # Clamp bottom and forward pass if needed
    if len(order) > 0 and out[order[0]] < ylo:
        out[order[0]] = ylo
        for k in range(1, len(order)):
            i_prev, i_curr = order[k - 1], order[k]
            if out[i_curr] - out[i_prev] < min_sep:
                out[i_curr] = out[i_prev] + min_sep
    return out


def _draw_box_subpanel(ax, l_vals, l_ids, h_vals, h_ids, title, p_text,
                       ylim, yticks, ylabel, gcols, show_ylabel=True):
    l_arr = np.asarray(l_vals, dtype=float)
    h_arr = np.asarray(h_vals, dtype=float)

    def _plot_box(x, arr, edge, fill):
        q1, med, q3 = np.percentile(arr, [25, 50, 75])
        iqr = q3 - q1
        wlo = np.min(arr[arr >= q1 - 1.5 * iqr])
        whi = np.max(arr[arr <= q3 + 1.5 * iqr])
        bw = 0.50
        rect = mpatches.Rectangle(
            (x - bw / 2, q1), bw, q3 - q1,
            facecolor=fill, edgecolor=edge, linewidth=1.25, zorder=2,
        )
        ax.add_patch(rect)
        ax.plot([x - bw / 2, x + bw / 2], [med, med], color=edge, lw=2.0, zorder=3)
        ax.plot([x, x], [wlo, q1], color=edge, lw=1.0, zorder=2)
        ax.plot([x, x], [q3, whi], color=edge, lw=1.0, zorder=2)

    _plot_box(0.0, l_arr, gcols["L_edge"], gcols["L_box_fill"])
    _plot_box(1.0, h_arr, gcols["H_box_edge"], gcols["H_box_fill"])

    # Plot points with slight deterministic x offset + non-overlapping compact sample IDs
    seed_val = 100 + len(l_vals) + sum(ord(ch) for ch in p_text)
    rng_local = np.random.default_rng(seed_val)
    l_xs = rng_local.uniform(-0.07, 0.07, size=len(l_arr))
    h_xs = 1.0 + rng_local.uniform(-0.07, 0.07, size=len(h_arr))

    ax.scatter(l_xs, l_arr, s=16, color=gcols["L_edge"], zorder=4, linewidths=0)
    ax.scatter(h_xs, h_arr, s=16, color=gcols["H_box_edge"], zorder=4, linewidths=0)

    yr = ylim[1] - ylim[0]
    min_sep = yr * 0.068
    ylo_lab = ylim[0] + yr * 0.032
    yhi_lab = ylim[1] - yr * 0.145
    # Two clean aligned label columns on either side of each box center to prevent any overlap
    for side_base, xs, arr, ids in [(0.0, l_xs, l_arr, l_ids), (1.0, h_xs, h_arr, h_ids)]:
        order = np.argsort(arr)
        left_idx = order[0::2]
        right_idx = order[1::2]
        for grp, lx_pos, ha in [(left_idx, side_base - 0.135, "right"), (right_idx, side_base + 0.135, "left")]:
            if len(grp) == 0:
                continue
            y_lab = _repel_labels(arr[grp], min_sep, ylo_lab, yhi_lab)
            for idx_i, yl in zip(grp, y_lab):
                ax.text(
                    lx_pos, yl, str(ids[idx_i]),
                    fontsize=4.9, ha=ha, va="center", color="#3A3A3A", zorder=5,
                )

    # Significance bracket
    by = ylim[1] - yr * 0.085
    ax.plot([0.0, 0.0, 1.0, 1.0], [by - yr * 0.018, by, by, by - yr * 0.018], color="#333333", lw=0.75)
    ax.text(0.5, by + yr * 0.012, p_text, fontsize=7.3, ha="center", va="bottom", color="#222222")

    ax.set_xlim(-0.56, 1.56)
    ax.set_ylim(ylim)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(["L组", "H组"], fontsize=8.4)
    ax.set_yticks(yticks)
    if show_ylabel:
        ax.set_ylabel(ylabel, fontsize=8.8, labelpad=2)
        ax.tick_params(axis="y", labelsize=7.8, length=2.8)
    else:
        ax.set_yticklabels([])
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
    ax.set_title(title, fontsize=8.2, pad=4, color="#222222")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    ccols, gcols, scols, cont_cols, density_cmap = _get_colors()
    rng = np.random.default_rng(42)

    # Match source aspect ratio 2166 x 2662 (AR = 0.8137)
    fig = plt.figure(figsize=(10.0, 12.29), facecolor="#FFFFFF")

    # Invisible corner anchors to lock tight bounding box to exact 0.814 aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-100)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.plot([0.004, 0.996], [0.004, 0.996], color="#FFFFFF", alpha=0.005, lw=0.4)

    # ===================== ROW 1: a, b, d =====================
    # Panel a: UMAP cluster scatter
    ax_a = fig.add_axes([0.058, 0.806, 0.242, 0.168])
    umap_pts = _gen_umap_clusters(rng)
    draw_order = ["C1", "A1", "A2", "U", "R1", "M1", "G1", "R2", "G2", "B4", "B5", "B3", "B2", "A3", "A4", "K"]
    for key in draw_order:
        pts = umap_pts[key]
        ax_a.scatter(
            pts[:, 0], pts[:, 1], s=1.05, c=ccols[key],
            edgecolors="none", alpha=0.72, rasterized=True, zorder=2,
        )

    # Cluster labels in Panel a (cleanly placed with generous spacing, zero overlap)
    ann_labels = [
        ("调节簇 C1", (-6.8, 3.2),  _darken(ccols["C1"], 0.85), "right"),
        ("主簇 A1",   (-3.6, 5.0),  _darken(ccols["A1"], 0.80), "center"),
        ("低频簇 A2", (0.7, 5.0),   _darken(ccols["A2"], 0.80), "left"),
        ("边缘簇 M1", (5.5, 4.3),   ccols["M1"], "left"),
        ("静息簇 R1", (6.2, 2.3),   _darken(ccols["R1"], 0.62), "left"),
        ("未标簇 U",  (1.7, 1.3),   "#7A7A7A", "left"),
        ("过渡簇 G1", (5.2, 0.6),   _darken(ccols["G1"], 0.82), "left"),
        ("效应簇 R2", (6.8, -1.5),  _darken(ccols["R2"], 0.82), "left"),
        ("分支簇 G2", (3.8, -3.0),  _darken(ccols["G2"], 0.84), "left"),
        ("终末簇 B4", (4.5, -4.6),  _darken(ccols["B4"], 0.88), "left"),
        ("衰竭簇 B5", (1.3, -6.1),  ccols["B5"], "left"),
        ("活跃簇 B3", (-1.8, -4.7), _darken(ccols["B3"], 0.86), "right"),
        ("初始簇 B2", (-3.1, -3.1), _darken(ccols["B2"], 0.86), "right"),
        ("活跃簇 A3", (-4.8, -1.6), _darken(ccols["A3"], 0.86), "right"),
        ("辅助簇 A4", (-6.3, 0.4),  _darken(ccols["A4"], 0.80), "right"),
    ]
    for txt, (tx, ty), col, ha in ann_labels:
        ax_a.text(tx, ty, txt, fontsize=6.0, color=col, ha=ha, va="center", fontweight="bold", zorder=5)

    # Draw pointer line separately so text bbox never swallows interior labels
    ax_a.plot([-0.5, 2.2], [0.4, 3.6], color=ccols["K"], lw=1.0, zorder=5)
    ax_a.text(2.35, 3.65, "尖峰簇 K", fontsize=6.2, fontweight="bold", color=ccols["K"], ha="left", va="center", zorder=6)

    ax_a.set_xlim(-10.2, 11.4)
    ax_a.set_ylim(-6.7, 5.8)
    ax_a.set_xticks([-5, 0, 5])
    ax_a.set_yticks([-6, -3, 0, 3])
    ax_a.set_xlabel("UMAP 1", fontsize=9.2, labelpad=3)
    ax_a.set_ylabel("UMAP 2", fontsize=9.2, labelpad=2)
    ax_a.tick_params(labelsize=8.0, length=3.0)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)

    # Panel b: packed sub-circle cluster network
    ax_b = fig.add_axes([0.376, 0.806, 0.242, 0.168])
    _draw_panel_b(ax_b, ccols, rng)

    # Panel d: average cluster size scatter with size encoding + error bars
    ax_d = fig.add_axes([0.742, 0.806, 0.205, 0.168])
    _draw_panel_d(ax_d, gcols)

    # ===================== ROW 2: c =====================
    _draw_panel_c(fig, cont_cols, density_cmap)

    # ===================== ROW 3: e, f =====================
    left_labels = ["缺失", "单态", "扩张", "强扩张"]
    right_labels = ["收缩", "扩张", "强扩张"]
    right_colors = [scols["contract"], scols["expand"], scols["strong"]]

    # Panel e: High-response group (H)
    ax_e = fig.add_axes([0.088, 0.270, 0.305, 0.220])
    e_left = [560, 115, 300, 55]
    e_right = [270, 635, 125]
    e_flows = [
        [2, 488, 70],     # 缺失 -> [收缩, 扩张, 强扩张]
        [38, 60, 17],     # 单态
        [205, 65, 30],    # 扩张
        [25, 22, 8],      # 强扩张
    ]
    _draw_alluvial(
        ax_e, "高响应组 (H)", "高响应组计数",
        left_labels, e_left, right_labels, e_right,
        e_flows, right_colors, [0, 250, 500, 750, 1000], show_legend=True,
    )

    # Panel f: Low-response group (L)
    ax_f = fig.add_axes([0.635, 0.270, 0.310, 0.220])
    f_left = [280, 100, 450, 90]
    f_right = [445, 375, 100]
    f_flows = [
        [15, 215, 50],    # 缺失
        [30, 50, 20],     # 单态
        [335, 90, 25],    # 扩张
        [65, 20, 5],      # 强扩张
    ]
    _draw_alluvial(
        ax_f, "低响应组 (L)", "低响应组计数",
        left_labels, f_left, right_labels, f_right,
        f_flows, right_colors, [0, 250, 500, 750], show_legend=False,
    )

    # ===================== ROW 4: g, h, i =====================
    l_ids_g = [10, 14, 21, 16, 13, 11, 23, 17]
    h_ids_g = [25, 9, 5, 19, 15, 20, 7, 12, 3, 22, 1, 2, 18, 8, 6]

    box_b = 0.036
    box_h = 0.168
    sub_w = 0.114
    sub_gap = 0.015

    # Panel g: Contracting clusters (%)
    ax_g1 = fig.add_axes([0.058, box_b, sub_w, box_h])
    ax_g2 = fig.add_axes([0.058 + sub_w + sub_gap, box_b, sub_w, box_h])
    _draw_box_subpanel(
        ax_g1,
        [19, 46, 48, 49, 50, 52, 57, 63], l_ids_g,
        [0, 11, 17, 19, 24, 30, 33, 35, 41, 44, 46, 49, 56, 61, 63], h_ids_g,
        "基线期 - T1", "$P = 0.056$", (-4, 105), [0, 25, 50, 75, 100],
        "收缩簇比例 (%)", gcols, show_ylabel=True,
    )
    _draw_box_subpanel(
        ax_g2,
        [31, 48, 54, 60, 71, 89, 90, 94], l_ids_g,
        [0, 3, 9, 13, 18, 20, 28, 30, 33, 45, 55, 62, 68, 70, 75], h_ids_g,
        "基线期 - T2", "$P = 0.013$", (-4, 105), [0, 25, 50, 75, 100],
        "", gcols, show_ylabel=False,
    )

    # Panel h: Expanding clusters (%)
    h_ids_h = [18, 8, 20, 22, 3, 12, 7, 15, 5, 19, 9, 25]
    ax_h1 = fig.add_axes([0.388, box_b, sub_w, box_h])
    ax_h2 = fig.add_axes([0.388 + sub_w + sub_gap, box_b, sub_w, box_h])
    _draw_box_subpanel(
        ax_h1,
        [31, 35, 36, 39, 41, 44, 46, 74], l_ids_g,
        [24, 27, 36, 41, 48, 55, 58, 62, 66, 72, 74, 78], h_ids_h,
        "基线期 - T1", "$P = 0.227$", (-4, 93), [0, 25, 50, 75],
        "扩张簇比例 (%)", gcols, show_ylabel=True,
    )
    _draw_box_subpanel(
        ax_h2,
        [0, 2, 4, 14, 21, 29, 44, 57], l_ids_g,
        [19, 24, 29, 45, 50, 56, 59, 63, 66, 68, 72, 85], h_ids_h,
        "基线期 - T2", "$P = 0.013$", (-4, 93), [0, 25, 50, 75],
        "", gcols, show_ylabel=False,
    )

    # Panel i: Strongly expanding clusters (%)
    h_ids_i = [7, 12, 15, 3, 8, 19, 22, 20, 5, 25, 9]
    ax_i1 = fig.add_axes([0.718, box_b, sub_w, box_h])
    ax_i2 = fig.add_axes([0.718 + sub_w + sub_gap, box_b, sub_w, box_h])
    _draw_box_subpanel(
        ax_i1,
        [1.8, 4.9, 6.4, 7.6, 8.2, 9.5, 10.6, 13.7], l_ids_g,
        [7.1, 8.0, 8.8, 9.6, 10.5, 11.4, 12.6, 15.0, 17.6, 22.8, 24.4], h_ids_i,
        "基线期 - T1", "$P = 0.038$", (-1.2, 27.5), [0, 10, 20],
        "强扩张簇比例 (%)", gcols, show_ylabel=True,
    )
    _draw_box_subpanel(
        ax_i2,
        [0.5, 0.9, 1.3, 3.6, 4.8, 6.7, 9.8, 14.0], l_ids_g,
        [2.4, 3.2, 4.5, 6.6, 9.2, 11.8, 13.4, 14.6, 17.3, 19.8, 22.2], h_ids_i,
        "基线期 - T2", "$P = 0.031$", (-1.2, 27.5), [0, 10, 20],
        "", gcols, show_ylabel=False,
    )

    # ===================== PANEL LETTERS =====================
    letter_specs = [
        ("a", 0.012, 0.985),
        ("b", 0.326, 0.985),
        ("d", 0.680, 0.985),
        ("c", 0.012, 0.752),
        ("e", 0.012, 0.506),
        ("f", 0.575, 0.506),
        ("g", 0.012, 0.224),
        ("h", 0.335, 0.224),
        ("i", 0.665, 0.224),
    ]
    for ch, lx, ly in letter_specs:
        fig.text(lx, ly, ch, fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
