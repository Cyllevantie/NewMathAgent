# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as MplPath
import matplotlib.pyplot as plt
import numpy as np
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


# ---------------------------------------------------------------------------
# Color helpers (supports NMA theme recolor hooks)
# ---------------------------------------------------------------------------
_DEFAULT_GROUP_COLORS = [
    "#A6DE9F",  # 0  Z1 (L2/3)
    "#23B5D3",  # 1  Z2 (L4)
    "#2FD4C6",  # 2  Z3 (L4/5)
    "#1C9129",  # 3  Z4-1
    "#2EE045",  # 4  Z4-2
    "#4EC484",  # 5  Z4-3
    "#CAD82E",  # 6  Z5-1
    "#8EC722",  # 7  Z5-2
    "#A39A22",  # 8  Z5-3
    "#6D37F3",  # 9  Z5/6-A
    "#2A4BEF",  # 10 Z6-1-B
    "#255973",  # 11 Z6-2
    "#2BA076",  # 12 Z6-3
    "#72B277",  # 13 Z7
    "#7AC4F6",  # 14 Z8-1
    "#7398ED",  # 15 Z8-2
    "#3F6989",  # 16 Z8b
]


def _get_group_colors():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [mcolors.to_hex(cmap(v)) for v in np.linspace(0.06, 0.94, len(_DEFAULT_GROUP_COLORS))]
    if pal_name or custom_raw:
        base = list(get_palette("auto"))
        if len(base) >= 2:
            # Interpolate smoothly across the provided discrete palette to keep 17 distinct colors
            rgbs = np.array([mcolors.to_rgb(c) for c in base])
            xs = np.linspace(0.0, 1.0, len(rgbs))
            xt = np.linspace(0.0, 1.0, len(_DEFAULT_GROUP_COLORS))
            out = []
            for t in xt:
                r = float(np.interp(t, xs, rgbs[:, 0]))
                g = float(np.interp(t, xs, rgbs[:, 1]))
                b = float(np.interp(t, xs, rgbs[:, 2]))
                out.append(mcolors.to_hex((r, g, b)))
            return out
    return list(_DEFAULT_GROUP_COLORS)


def _tint(color_hex, factor=0.45):
    rgb = np.array(mcolors.to_rgb(color_hex))
    # factor > 0 blends toward white; factor < 0 blends toward dark slate
    if factor >= 0:
        out = rgb * (1.0 - factor) + np.array([1.0, 1.0, 1.0]) * factor
    else:
        out = rgb * (1.0 + factor)
    return mcolors.to_hex(np.clip(out, 0.0, 1.0))


def _desat_tint(color_hex, sat_keep=0.48, val_blend=0.18):
    rgb = np.array(mcolors.to_rgb(color_hex))
    gray = np.mean(rgb)
    out = rgb * sat_keep + gray * (1.0 - sat_keep)
    out = out * (1.0 - val_blend) + np.array([0.85, 0.87, 0.87]) * val_blend
    return mcolors.to_hex(np.clip(out, 0.0, 1.0))


# ---------------------------------------------------------------------------
# Generic metadata (domain-desensitized & Chinese localized)
# ---------------------------------------------------------------------------
GROUP_LABELS_E = [
    "Z1\n主型", "Z2\n主型", "Z3\n主型",
    "Z4-1", "Z4-2", "Z4-3\n副型",
    "Z5-1", "Z5-2", "Z5-3",
    "Z5/6\n甲", "Z6-1\n乙", "Z6-2", "Z6-3",
    "Z7\n丙", "Z8-1", "Z8-2", "Z8b",
]
GROUP_LABELS_G = [
    "Z1 型", "Z2 型", "Z3 型", "Z4-1", "Z4-2", "Z4-3\n副型",
    "Z5-1", "Z5-2", "Z5-3", "Z5/6\n甲", "Z6-1\n乙", "Z6-2",
    "Z6-3", "Z7 丙", "Z8-1", "Z8-2", "Z8b",
]

# Top fine classes in panel e: (label, count, color_group_idx, list of (bottom_idx, weight))
TOP_CLASSES = [
    ("M1-a (2)", 4, 0, [(0, 4)]),
    ("M1-b (20)", 20, 0, [(0, 20)]),
    ("M1-c (28)", 28, 0, [(0, 24), (1, 4)]),
    ("M2-a (15)", 15, 1, [(1, 8), (2, 7)]),
    ("M3-a (8)", 8, 2, [(2, 8)]),
    ("M3-b (18)", 18, 2, [(2, 18)]),
    ("M4-a (16)", 16, 3, [(3, 16)]),
    ("M4-b (7)", 7, 4, [(4, 7)]),
    ("M4-c (5)", 5, 5, [(5, 5)]),
    ("M5-a (15)", 15, 6, [(6, 10), (7, 3), (8, 2)]),
    ("M5-b (19)", 19, 6, [(6, 12), (7, 5), (8, 2)]),
    ("M5-c (15)", 15, 7, [(6, 3), (7, 9), (8, 3)]),
    ("M5-d (16)", 16, 7, [(6, 2), (7, 7), (8, 7)]),
    ("M5/6 (11)", 11, 9, [(9, 11)]),
    ("M6-a (16)", 16, 10, [(10, 16)]),
    ("M6-b (10)", 10, 11, [(11, 10)]),
    ("M6-c (21)", 21, 12, [(12, 14), (11, 7)]),
    ("M6-d (12)", 12, 12, [(12, 12)]),
    ("M6-e (18)", 18, 12, [(12, 18)]),
    ("M7-a (17)", 17, 13, [(13, 17)]),
    ("M7-b (2)", 4, 13, [(13, 4)]),
    ("M8-a (19)", 19, 14, [(14, 19)]),
    ("M8-b (6)", 6, 14, [(14, 6)]),
    ("M8-c (16)", 16, 14, [(14, 16)]),
    ("M8-d (7)", 7, 15, [(15, 7)]),
    ("M8-e (11)", 11, 15, [(15, 11)]),
    ("M8-f (7)", 7, 16, [(16, 7)]),
    ("M8-g (9)", 9, 16, [(16, 9)]),
    ("M8-h (5)", 5, 16, [(16, 5)]),
    ("M8-i (13)", 13, 16, [(16, 13)]),
    ("M8-j (7)", 7, 16, [(16, 7)]),
]

# Panel f counts (left, right) and approximate layer depth (0=S6b bottom, 1=S1 top)
LAYER_Y = {
    "S1": 0.90,
    "S2/3": 0.72,
    "S4": 0.52,
    "S5": 0.31,
    "S6a": 0.13,
    "S6b": 0.04,
}
LAYER_LINES = [0.98, 0.80, 0.62, 0.43, 0.21, 0.09, 0.015]

PANEL_F_SPECS = [
    (99, 57, 0.72, 0.09, 0.70, 0.08),
    (98, 20, 0.54, 0.08, 0.55, 0.06),
    (145, 41, 0.48, 0.10, 0.50, 0.07),
    (61, 0, 0.39, 0.09, 0.40, 0.0),
    (16, 8, 0.38, 0.08, 0.41, 0.06),
    (12, 0, 0.30, 0.09, 0.30, 0.0),
    (29, 1, 0.21, 0.07, 0.23, 0.02),
    (53, 1, 0.22, 0.09, 0.24, 0.02),
    (10, 1, 0.19, 0.06, 0.21, 0.02),
    (24, 10, 0.28, 0.08, 0.24, 0.07),
    (42, 56, 0.41, 0.06, 0.40, 0.06),
    (82, 40, 0.39, 0.08, 0.36, 0.08),
    (307, 47, 0.41, 0.08, 0.43, 0.06),
    (34, 3, 0.40, 0.06, 0.42, 0.04),
    (255, 16, 0.18, 0.08, 0.17, 0.05),
    (53, 23, 0.18, 0.08, 0.16, 0.07),
    (100, 17, 0.08, 0.05, 0.05, 0.04),
]

# Panel g soma depths (normalized inside panel g) and morphology archetype
# (soma_y, apical_top_y, apical_spread, basal_spread, tuft_density, basal_density, style)
PANEL_G_SPECS = [
    (0.68, 0.94, 0.28, 0.24, 14, 10, "tuft"),     # 0 Z1
    (0.49, 0.85, 0.10, 0.26, 4, 12, "slender"),   # 1 Z2
    (0.45, 0.88, 0.16, 0.28, 7, 13, "tuft"),      # 2 Z3
    (0.39, 0.93, 0.14, 0.24, 6, 11, "tall"),      # 3 Z4-1
    (0.32, 0.94, 0.18, 0.26, 8, 12, "tall"),      # 4 Z4-2
    (0.26, 0.56, 0.28, 0.24, 8, 9, "stellate"),   # 5 Z4-3
    (0.22, 0.90, 0.16, 0.26, 5, 11, "tall"),      # 6 Z5-1
    (0.22, 0.62, 0.22, 0.26, 7, 10, "short"),     # 7 Z5-2
    (0.11, 0.31, 0.24, 0.30, 6, 12, "flat"),      # 8 Z5-3
    (0.16, 0.34, 0.20, 0.24, 5, 10, "flat"),      # 9 Z5/6-A
    (0.35, 0.94, 0.26, 0.28, 11, 14, "thick"),    # 10 Z6-1-B
    (0.33, 0.92, 0.22, 0.26, 9, 13, "thick"),     # 11 Z6-2
    (0.42, 0.94, 0.18, 0.24, 8, 11, "tall"),      # 12 Z6-3
    (0.32, 0.86, 0.14, 0.34, 5, 11, "wide"),      # 13 Z7
    (0.16, 0.78, 0.14, 0.26, 5, 10, "ct"),        # 14 Z8-1
    (0.16, 0.74, 0.14, 0.26, 5, 11, "ct"),        # 15 Z8-2
    (0.08, 0.44, 0.20, 0.28, 6, 10, "flat"),      # 16 Z8b
]


# ---------------------------------------------------------------------------
# Procedural drawing helpers
# ---------------------------------------------------------------------------
def _draw_branch_tree(ax, cx, sy, top_y, apical_spread, basal_spread, tuft_n, basal_n,
                      color_main, color_basal, rng, lw_base=0.75, style="tuft", alpha=0.95):
    """Draw a realistic stylized branching dendritic tree inside axes coordinates."""
    # Soma marker
    ax.scatter([cx], [sy], s=9, color=color_basal, zorder=6, linewidths=0.2, edgecolors="#1A1A1A")

    # Basal dendrites
    for i in range(basal_n):
        ang = rng.uniform(-np.pi * 0.95, np.pi * 0.15) if style != "flat" else rng.uniform(-np.pi * 0.98, np.pi * 0.05)
        if rng.random() < 0.25:
            ang = rng.uniform(np.pi * 0.1, np.pi * 0.9)
        length = rng.uniform(0.07, 0.18) * (basal_spread / 0.25)
        dx = np.cos(ang) * length * 1.15
        dy = np.sin(ang) * length * 0.65
        mx = cx + dx * 0.48 + rng.uniform(-0.025, 0.025)
        my = sy + dy * 0.48 + rng.uniform(-0.02, 0.02)
        ex = cx + dx
        ey = max(0.015, min(0.97, sy + dy))
        ax.plot([cx, mx, ex], [sy, my, ey], color=color_basal, lw=lw_base * rng.uniform(0.55, 0.95),
                alpha=alpha, solid_capstyle="round", zorder=4)
        # Sub-branches
        for _ in range(rng.integers(1, 3)):
            ang2 = ang + rng.uniform(-0.7, 0.7)
            len2 = length * rng.uniform(0.35, 0.65)
            bx = ex + np.cos(ang2) * len2 * 0.95
            by = max(0.012, min(0.97, ey + np.sin(ang2) * len2 * 0.55))
            ax.plot([ex, bx], [ey, by], color=color_basal, lw=lw_base * 0.48,
                    alpha=alpha * 0.9, solid_capstyle="round", zorder=4)

    # Apical shaft (slightly meandering)
    n_seg = 7
    ys = np.linspace(sy, top_y, n_seg)
    xs = cx + np.cumsum(rng.normal(0, 0.008, n_seg))
    xs[0] = cx
    ax.plot(xs, ys, color=color_main, lw=lw_base * 1.45, alpha=alpha, solid_capstyle="round", zorder=5)

    # Oblique side branches along shaft
    n_obl = 4 if style in ("thick", "tall", "wide") else 2
    for k in range(n_obl):
        idx = int(rng.integers(1, n_seg - 2))
        sx, sy_k = xs[idx], ys[idx]
        side = -1 if k % 2 == 0 else 1
        ol = rng.uniform(0.08, 0.22) * (apical_spread / 0.22)
        ox = sx + side * ol
        oy = min(0.96, sy_k + rng.uniform(0.02, 0.09))
        ax.plot([sx, (sx + ox) / 2, ox], [sy_k, (sy_k + oy) / 2 + 0.01, oy],
                color=color_main, lw=lw_base * 0.62, alpha=alpha, zorder=4)
        if rng.random() < 0.7:
            ax.plot([ox, ox + side * ol * 0.45], [oy, min(0.97, oy + 0.04)],
                    color=color_main, lw=lw_base * 0.42, alpha=alpha * 0.85, zorder=4)

    # Apical tuft branches near top
    tx, ty = xs[-1], ys[-1]
    for _ in range(tuft_n):
        frac = rng.uniform(0.62, 1.0)
        si = min(n_seg - 1, max(1, int(frac * (n_seg - 1))))
        bx0, by0 = xs[si], ys[si]
        ang = rng.uniform(np.pi * 0.12, np.pi * 0.88)
        blen = rng.uniform(0.06, 0.22) * (apical_spread / 0.22)
        bx1 = bx0 + np.cos(ang) * blen * 1.2
        by1 = min(0.985, by0 + np.sin(ang) * blen * 0.55)
        ax.plot([bx0, bx1], [by0, by1], color=color_main, lw=lw_base * rng.uniform(0.45, 0.82),
                alpha=alpha, solid_capstyle="round", zorder=4)
        # Fine twigs
        if rng.random() < 0.8:
            ang2 = ang + rng.uniform(-0.55, 0.55)
            bx2 = bx1 + np.cos(ang2) * blen * 0.55
            by2 = min(0.99, by1 + np.sin(ang2) * blen * 0.30)
            ax.plot([bx1, bx2], [by1, by2], color=color_main, lw=lw_base * 0.36,
                    alpha=alpha * 0.85, solid_capstyle="round", zorder=4)


def _shell_top_polygon(cx=0.5, cy=0.5, rx=0.39, ry=0.43, n=120):
    """Create a smooth organic symmetric 3D-shell top-view silhouette."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    # Slightly wider posteriorly, tapering gently anteriorly
    x = cx + rx * np.sin(t) * (0.90 + 0.14 * np.cos(t) - 0.08 * np.cos(2 * t))
    y = cy + ry * np.cos(t) * (1.0 - 0.06 * np.cos(t))
    # Subtle notch at the top-middle
    notch = np.exp(-((t) / 0.22) ** 2) * 0.045 + np.exp(-((t - 2 * np.pi) / 0.22) ** 2) * 0.045
    y -= notch * ry
    return np.column_stack([x, y])


def _shell_side_polygon(cx=0.5, cy=0.52, rx=0.44, ry=0.34, n=140):
    """Create a smooth organic side-view shell silhouette."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r_mod = 1.0 + 0.10 * np.cos(t - 0.4) - 0.09 * np.sin(2 * t) + 0.05 * np.cos(3 * t + 0.6)
    x = cx + rx * np.cos(t) * r_mod
    y = cy + ry * np.sin(t) * (0.92 - 0.12 * np.cos(t))
    # Slightly flatten ventral bottom and taper left anterior tip
    y = np.where(y < cy - 0.18 * ry, cy - 0.18 * ry + (y - (cy - 0.18 * ry)) * 0.45, y)
    return np.column_stack([x, y])


def _draw_top_shell(ax, color, rng, seed_mode="local", show_labels=False):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    poly = _shell_top_polygon(0.50, 0.50, 0.40, 0.44)
    ax.add_patch(Polygon(poly, closed=True, facecolor="#EFEFF1", edgecolor="#DCDCE0", lw=0.6, zorder=1))
    # Subtle inner bilateral contour shading
    poly_in = _shell_top_polygon(0.50, 0.51, 0.29, 0.34)
    ax.add_patch(Polygon(poly_in, closed=True, facecolor="#E4E4E8", edgecolor="none", alpha=0.55, zorder=2))
    # Target translucent zone (lavender-blue) on left-upper region
    ell1 = mpatches.Ellipse((0.36, 0.72), 0.26, 0.18, angle=18,
                            facecolor="#BEB8F2", edgecolor="none", alpha=0.38, zorder=3)
    ell2 = mpatches.Ellipse((0.46, 0.76), 0.12, 0.11, angle=-10,
                            facecolor="#B0AAE8", edgecolor="none", alpha=0.32, zorder=3)
    ax.add_patch(ell1)
    ax.add_patch(ell2)

    if show_labels:
        ax.text(0.16, 0.85, "主区", fontsize=5.8, color="#333333", ha="center", va="center", zorder=8)
        ax.text(0.54, 0.88, "次区", fontsize=5.8, color="#333333", ha="center", va="center", zorder=8)

    # Centerline subtle crease
    ax.plot([0.50, 0.50], [0.09, 0.88], color="#D6D6DC", lw=0.5, alpha=0.7, zorder=2)

    # Draw branching projection pathways
    sx, sy = rng.uniform(0.32, 0.44), rng.uniform(0.68, 0.78)
    n_paths = 14 if seed_mode == "dense" else (9 if seed_mode == "medium" else 6)
    darker = _tint(color, -0.32)
    for p_idx in range(n_paths):
        if seed_mode == "dense" and p_idx < 6:
            # Long-range crossing trajectory
            x_pts = [sx]
            y_pts = [sy]
            cx, cy = sx, sy
            steps = rng.integers(8, 16)
            tx = rng.uniform(0.45, 0.80)
            ty = rng.uniform(0.24, 0.76)
            for s in range(steps):
                t = (s + 1) / steps
                nx = cx + (tx - cx) * 0.25 + rng.normal(0, 0.035)
                ny = cy + (ty - cy) * 0.25 + rng.normal(0, 0.035)
                nx = float(np.clip(nx, 0.16, 0.84))
                ny = float(np.clip(ny, 0.14, 0.85))
                x_pts.append(nx)
                y_pts.append(ny)
                cx, cy = nx, ny
            ax.plot(x_pts, y_pts, color=darker if p_idx % 2 == 0 else color,
                    lw=0.62, alpha=0.90, zorder=5)
        else:
            # Local meandering arbor
            x_pts = [sx]
            y_pts = [sy]
            cx, cy = sx, sy
            steps = rng.integers(5, 11)
            ang = rng.uniform(-np.pi, np.pi)
            for _ in range(steps):
                ang += rng.normal(0, 0.75)
                cx = float(np.clip(cx + np.cos(ang) * rng.uniform(0.025, 0.055), 0.18, 0.80))
                cy = float(np.clip(cy + np.sin(ang) * rng.uniform(0.025, 0.055), 0.22, 0.85))
                x_pts.append(cx)
                y_pts.append(cy)
            ax.plot(x_pts, y_pts, color=color if p_idx % 3 != 0 else darker,
                    lw=0.62, alpha=0.90, zorder=5)


def _draw_bezier_ribbon(ax, x0a, x0b, y0, x1a, x1b, y1, color, alpha=0.82, zorder=2):
    ym1 = y0 - (y0 - y1) * 0.45
    ym2 = y1 + (y0 - y1) * 0.45
    verts = [
        (x0a, y0),
        (x0a, ym1), (x1a, ym2), (x1a, y1),
        (x1b, y1),
        (x1b, ym2), (x0b, ym1), (x0b, y0),
        (x0a, y0),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    patch = PathPatch(MplPath(verts, codes), facecolor=color, edgecolor="none", alpha=alpha, zorder=zorder)
    ax.add_patch(patch)


# ---------------------------------------------------------------------------
# Panel builders
# ---------------------------------------------------------------------------
def _build_panel_a(fig, colors, rng):
    """Panel a: 4-step local multi-modal acquisition pipeline."""
    fig.text(0.014, 0.985, "a", fontsize=12, fontweight="bold", ha="left", va="top")
    fig.text(0.008, 0.835, "局部多模采集", fontsize=7.0, color="#222222", rotation=90,
             ha="center", va="center")

    # 1. Cross-section sample (grayscale layered slice)
    ax1 = fig.add_axes([0.032, 0.858, 0.098, 0.122])
    ax1.set_xlim(-1.1, 1.1)
    ax1.set_ylim(-1.1, 1.1)
    ax1.axis("off")
    # Draw smooth synthetic grayscale cross-section (asymmetric crescent arch like reference)
    yy, xx = np.mgrid[-1.0:1.0:140j, -1.0:1.0:140j]
    r_outer = ((xx + 0.12) / 0.86) ** 2 + ((yy + 0.05) / 0.85) ** 2
    mask = (r_outer < 1.0) & (xx > -0.78 - 0.15 * np.sin(yy * 2.1)) & (yy > -0.78)
    # Layered arc bands inside slice
    arc_r = np.sqrt((xx + 0.28) ** 2 + (yy + 0.12) ** 2)
    band1 = np.exp(-((arc_r - 0.62) / 0.09) ** 2)
    band2 = np.exp(-((arc_r - 0.42) / 0.065) ** 2)
    band3 = np.exp(-((xx - 0.22) / 0.12) ** 2) * np.exp(-((yy - 0.05) / 0.48) ** 2)
    img = 0.62 - 0.34 * band1 + 0.16 * band2 - 0.26 * band3 + 0.07 * np.cos(xx * 5 + yy * 3)
    img = np.clip(img, 0.08, 0.90)
    rgba = np.ones((140, 140, 4))
    rgba[..., 0] = img
    rgba[..., 1] = img
    rgba[..., 2] = img
    rgba[..., 3] = np.where(mask, 1.0, 0.0)
    ax1.imshow(rgba, extent=[-1.0, 1.0, -1.0, 1.0], origin="lower", interpolation="bilinear")
    fig.text(0.081, 0.844, "截面样本", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 1 -> 2
    fig.add_artist(FancyArrowPatch((0.128, 0.916), (0.146, 0.916), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 2. Signal response measurement (probe + stylized node + pulse train)
    ax2 = fig.add_axes([0.148, 0.858, 0.126, 0.122])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    # Stylized node with branches
    node_c = (0.20, 0.28)
    for ang, ln in [(2.4, 0.18), (3.0, 0.20), (-2.6, 0.19), (-1.9, 0.17), (-1.2, 0.16), (-0.4, 0.15)]:
        ax2.plot([node_c[0], node_c[0] + np.cos(ang) * ln],
                 [node_c[1], node_c[1] + np.sin(ang) * ln], color="#333333", lw=1.1)
    # Thick upward stem
    ax2.plot([node_c[0], 0.16, 0.14, 0.10], [0.35, 0.56, 0.72, 0.92], color="#222222", lw=2.0)
    ax2.plot([0.14, 0.04], [0.72, 0.90], color="#222222", lw=1.2)
    ax2.plot([0.14, 0.24], [0.72, 0.90], color="#222222", lw=1.2)
    ax2.add_patch(mpatches.Ellipse(node_c, 0.17, 0.20, facecolor="#F3C39B", edgecolor="#1E1E1E", lw=1.0, zorder=5))
    ax2.add_patch(mpatches.Ellipse(node_c, 0.08, 0.10, facecolor=colors[1], edgecolor="#1E1E1E", lw=0.7, zorder=6))
    # Glass pipette probe
    pip = Polygon([(0.24, 0.34), (0.27, 0.30), (0.50, 0.72), (0.43, 0.78)],
                  closed=True, facecolor="#E8F4FA", edgecolor="#1E1E1E", lw=0.9, zorder=7)
    ax2.add_patch(pip)
    ax2.plot([0.28, 0.45], [0.37, 0.72], color=colors[1], lw=0.9, alpha=0.8, zorder=8)
    # Response pulse trace on right
    t = np.linspace(0, 1, 240)
    trace = np.full_like(t, 0.22)
    trace[(t > 0.10) & (t < 0.82)] = 0.28
    for sp_t in np.linspace(0.13, 0.78, 12):
        trace += 0.62 * np.exp(-((t - sp_t) / 0.011) ** 2) - 0.10 * np.exp(-((t - sp_t - 0.018) / 0.014) ** 2)
    ax2.plot(0.50 + t * 0.48, trace * 0.78 + 0.05, color="#1F1F1F", lw=0.75)
    fig.text(0.211, 0.844, "响应测量", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 2 -> 3
    fig.add_artist(FancyArrowPatch((0.276, 0.916), (0.296, 0.916), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 3. Feature extraction (pipette + 2 tubes)
    ax3 = fig.add_axes([0.298, 0.858, 0.088, 0.122])
    ax3.set_xlim(0, 1)
    ax3.set_ylim(0, 1)
    ax3.axis("off")
    # Pipette slanted above left tube
    pip2 = Polygon([(0.12, 0.95), (0.18, 0.95), (0.27, 0.64), (0.24, 0.64)],
                   closed=True, facecolor="#E6F1FA", edgecolor="#1E1E1E", lw=0.8)
    ax3.add_patch(pip2)
    ax3.add_patch(mpatches.Ellipse((0.255, 0.56), 0.055, 0.09, facecolor="#D93B3B", edgecolor="#1E1E1E", lw=0.6))
    # Left tube (blue liquid)
    t1 = Polygon([(0.14, 0.48), (0.37, 0.48), (0.31, 0.14), (0.20, 0.14)],
                 closed=True, facecolor="#F5F7F8", edgecolor="#1E1E1E", lw=0.9)
    ax3.add_patch(t1)
    liq1 = Polygon([(0.18, 0.28), (0.33, 0.28), (0.31, 0.14), (0.20, 0.14)],
                   closed=True, facecolor=colors[1], edgecolor="none", alpha=0.85)
    ax3.add_patch(liq1)
    ax3.plot([0.14, 0.08], [0.48, 0.55], color="#1E1E1E", lw=1.0)
    ax3.plot([0.37, 0.41], [0.48, 0.48], color="#1E1E1E", lw=1.0)
    # Arrow between tubes
    ax3.annotate("", xy=(0.56, 0.30), xytext=(0.41, 0.30),
                 arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.28", color="#222222", lw=0.8))
    # Right tube (red sample)
    t2 = Polygon([(0.59, 0.48), (0.82, 0.48), (0.76, 0.14), (0.65, 0.14)],
                 closed=True, facecolor="#F5F7F8", edgecolor="#1E1E1E", lw=0.9)
    ax3.add_patch(t2)
    liq2 = Polygon([(0.635, 0.26), (0.775, 0.26), (0.76, 0.14), (0.65, 0.14)],
                   closed=True, facecolor="#E05252", edgecolor="none", alpha=0.88)
    ax3.add_patch(liq2)
    ax3.plot([0.59, 0.53], [0.48, 0.55], color="#1E1E1E", lw=1.0)
    fig.text(0.342, 0.844, "特征提取", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 3 -> 4
    fig.add_artist(FancyArrowPatch((0.388, 0.916), (0.408, 0.916), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 4. Local morphology tree
    ax4 = fig.add_axes([0.410, 0.858, 0.088, 0.122])
    ax4.set_xlim(0, 1)
    ax4.set_ylim(0, 1)
    ax4.axis("off")
    for ly in [0.92, 0.72, 0.50, 0.30, 0.12]:
        ax4.axhline(ly, color="#CFCFD4", lw=0.55, zorder=1)
    _draw_branch_tree(ax4, 0.50, 0.26, 0.88, 0.22, 0.24, 9, 11,
                      colors[1], "#222E3C", rng, lw_base=0.72, style="tall")
    fig.text(0.454, 0.844, "局部形态", fontsize=7.0, ha="center", va="top", color="#222222")


def _build_panel_b(fig, colors, rng):
    """Panel b: 3-step global topology reconstruction pipeline."""
    fig.text(0.515, 0.985, "b", fontsize=12, fontweight="bold", ha="left", va="top")
    fig.text(0.990, 0.835, "全局拓扑重建", fontsize=7.0, color="#222222", rotation=-90,
             ha="center", va="center")

    # 1. Sparse labelling & global imaging (dark slate-plum organic volume)
    ax1 = fig.add_axes([0.525, 0.858, 0.165, 0.122])
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1)
    ax1.axis("off")
    t = np.linspace(0, 2 * np.pi, 140, endpoint=False)
    rm = 1.0 + 0.09 * np.cos(t - 0.3) - 0.08 * np.sin(2 * t) + 0.05 * np.cos(3 * t + 0.5)
    xs = 0.50 + 0.44 * np.cos(t) * rm
    ys = 0.50 + 0.42 * np.sin(t) * (0.94 - 0.08 * np.cos(t))
    ax1.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor="#3A2F3D",
                          edgecolor="#2A202D", lw=0.7, zorder=1))
    # Subtle lighter internal volume sheen
    xs2 = 0.53 + 0.33 * np.cos(t) * rm
    ys2 = 0.54 + 0.28 * np.sin(t)
    ax1.add_patch(Polygon(np.column_stack([xs2, ys2]), closed=True, facecolor="#4A3E4E",
                          edgecolor="none", alpha=0.55, zorder=2))
    # Faint sparse bright fibers
    for _ in range(18):
        px, py = rng.uniform(0.32, 0.72), rng.uniform(0.32, 0.78)
        ang = rng.uniform(-np.pi, np.pi)
        xp, yp = [px], [py]
        for _ in range(6):
            ang += rng.normal(0, 0.65)
            px = float(np.clip(px + np.cos(ang) * 0.035, 0.16, 0.82))
            py = float(np.clip(py + np.sin(ang) * 0.035, 0.20, 0.84))
            xp.append(px)
            yp.append(py)
        ax1.plot(xp, yp, color="#C9C5D0", lw=0.40, alpha=0.55, zorder=3)
    fig.text(0.608, 0.844, "稀疏标记与全局成像", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 1 -> 2
    fig.add_artist(FancyArrowPatch((0.692, 0.916), (0.710, 0.916), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 2. Local & long-range routing in 3D bilateral shell
    ax2 = fig.add_axes([0.712, 0.858, 0.135, 0.122])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    # Tilted translucent 3D shell
    poly = _shell_top_polygon(0.50, 0.50, 0.44, 0.43)
    ax2.add_patch(Polygon(poly, closed=True, facecolor="#ECEDF0", edgecolor="#DCDCE2", lw=0.6, zorder=1))
    ax2.add_patch(mpatches.Ellipse((0.36, 0.72), 0.28, 0.18, angle=20,
                                   facecolor="#B6B0EE", edgecolor="none", alpha=0.42, zorder=2))
    ax2.add_patch(mpatches.Ellipse((0.68, 0.42), 0.22, 0.28, angle=-18,
                                   facecolor="#B6B0EE", edgecolor="none", alpha=0.35, zorder=2))
    ax2.add_patch(mpatches.Ellipse((0.50, 0.52), 0.26, 0.16, angle=5,
                                   facecolor="#E1E2E8", edgecolor="none", alpha=0.55, zorder=2))
    # Blue arbor routes
    for _ in range(16):
        cx, cy = 0.46, 0.68
        xp, yp = [cx], [cy]
        ang = rng.uniform(-np.pi, np.pi)
        for _ in range(rng.integers(5, 11)):
            ang += rng.normal(0, 0.65)
            cx = float(np.clip(cx + np.cos(ang) * 0.032, 0.18, 0.80))
            cy = float(np.clip(cy + np.sin(ang) * 0.032, 0.22, 0.86))
            xp.append(cx)
            yp.append(cy)
        ax2.plot(xp, yp, color=colors[15], lw=0.50, alpha=0.88, zorder=4)
    fig.text(0.780, 0.844, "局部与长程路由", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 2 -> 3
    fig.add_artist(FancyArrowPatch((0.849, 0.916), (0.867, 0.916), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 3. Global morphology (dense gray outer arbor + colored core tree)
    ax3 = fig.add_axes([0.869, 0.858, 0.106, 0.122])
    ax3.set_xlim(0, 1)
    ax3.set_ylim(0, 1)
    ax3.axis("off")
    for ly in [0.92, 0.72, 0.50, 0.30, 0.12]:
        ax3.axhline(ly, color="#CFCFD4", lw=0.55, zorder=1)
    # Dense background gray mesh arbor
    for _ in range(38):
        px, py = rng.uniform(0.32, 0.66), rng.uniform(0.20, 0.42)
        xp, yp = [px], [py]
        ang = rng.uniform(0, 2 * np.pi)
        for _ in range(rng.integers(5, 10)):
            ang += rng.normal(0, 0.8)
            px = float(np.clip(px + np.cos(ang) * 0.055, 0.06, 0.94))
            py = float(np.clip(py + np.sin(ang) * 0.045, 0.14, 0.66))
            xp.append(px)
            yp.append(py)
        ax3.plot(xp, yp, color="#6C6E72", lw=0.45, alpha=0.68, zorder=2)
    _draw_branch_tree(ax3, 0.50, 0.24, 0.88, 0.24, 0.24, 8, 12,
                      colors[1], "#222E3C", rng, lw_base=0.72, style="tall")
    fig.text(0.922, 0.844, "全局形态", fontsize=7.0, ha="center", va="top", color="#222222")


def _build_panel_c(fig, colors, rng):
    """Panel c: Feature clusters -> Composite network -> Morphologies -> Decision tree classifier."""
    fig.text(0.014, 0.818, "c", fontsize=12, fontweight="bold", ha="left", va="top")

    # 1. UMAP-like multi-cluster scatter (T-type)
    ax1 = fig.add_axes([0.032, 0.692, 0.105, 0.118])
    ax1.set_xlim(-1.1, 1.1)
    ax1.set_ylim(-1.1, 1.1)
    ax1.axis("off")
    centers = [
        (-0.55, 0.45, 0), (-0.75, 0.05, 1), (-0.42, -0.15, 2), (-0.60, -0.45, 3),
        (-0.20, 0.68, 4), (0.08, 0.55, 6), (0.02, 0.15, 7), (-0.15, -0.40, 8),
        (0.32, 0.35, 9), (0.55, 0.72, 10), (0.68, 0.12, 11), (0.48, -0.25, 12),
        (0.25, -0.68, 13), (0.76, -0.50, 14), (-0.30, -0.78, 16),
    ]
    for cx, cy, ci in centers:
        n_pts = int(rng.integers(55, 95))
        sx = rng.uniform(0.07, 0.12)
        sy = rng.uniform(0.06, 0.13)
        ang = rng.uniform(0, np.pi)
        dx = rng.normal(0, sx, n_pts)
        dy = rng.normal(0, sy, n_pts)
        px = cx + dx * np.cos(ang) - dy * np.sin(ang)
        py = cy + dx * np.sin(ang) + dy * np.cos(ang)
        ax1.scatter(px, py, s=1.8, color=colors[ci], alpha=0.88, linewidths=0)
    fig.text(0.085, 0.682, "特征簇 (T)", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 1 -> 2
    fig.add_artist(FancyArrowPatch((0.140, 0.750), (0.160, 0.750), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 2. Composite cluster network graph (M-type)
    ax2 = fig.add_axes([0.162, 0.692, 0.095, 0.118])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    # Hub positions + surrounding leaf nodes
    hubs = [(0.42, 0.78, colors[1]), (0.48, 0.56, colors[2]), (0.44, 0.34, colors[4]),
            (0.68, 0.42, colors[5]), (0.30, 0.16, colors[3])]
    nodes = list(hubs)
    edges = []
    # Top hub star cluster (like reference)
    for k in range(18):
        ang = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.10, 0.25)
        nx = float(np.clip(0.42 + np.cos(ang) * r, 0.08, 0.90))
        ny = float(np.clip(0.76 + np.sin(ang) * r * 0.75, 0.58, 0.95))
        nodes.append((nx, ny, colors[1] if k % 3 != 0 else colors[2]))
        edges.append((0, len(nodes) - 1))
    # Middle & lower nodes
    for h_idx, (hx, hy, hc) in enumerate(hubs[1:], start=1):
        for _ in range(int(rng.integers(5, 8))):
            ang = rng.uniform(0, 2 * np.pi)
            r = rng.uniform(0.08, 0.18)
            nx = float(np.clip(hx + np.cos(ang) * r, 0.08, 0.92))
            ny = float(np.clip(hy + np.sin(ang) * r, 0.08, 0.88))
            nodes.append((nx, ny, hc))
            edges.append((h_idx, len(nodes) - 1))
    # Cross links between hubs
    edges.extend([(0, 1), (1, 2), (1, 3), (2, 3), (2, 4)])
    for i, j in edges:
        ax2.plot([nodes[i][0], nodes[j][0]], [nodes[i][1], nodes[j][1]],
                 color="#222222", lw=0.65, alpha=0.85, zorder=1)
    for nx, ny, nc in nodes:
        ax2.scatter([nx], [ny], s=26, facecolor=_tint(nc, 0.45), edgecolor="#222222", lw=0.6, zorder=2)
    fig.text(0.210, 0.682, "复合型 (M)", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 2 -> 3
    fig.add_artist(FancyArrowPatch((0.258, 0.750), (0.278, 0.750), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 3. Three stylized morphology icons
    ax3 = fig.add_axes([0.276, 0.692, 0.082, 0.118])
    ax3.set_xlim(0, 1)
    ax3.set_ylim(0, 1)
    ax3.axis("off")
    for idx, (cx, ci) in enumerate([(0.18, 2), (0.50, 5), (0.82, 4)]):
        col = colors[ci]
        # Top triangular tuft + vertical stem + basal roots
        ax3.plot([cx, cx], [0.22, 0.68], color=col, lw=1.6)
        ax3.plot([cx - 0.10, cx], [0.88, 0.68], color=col, lw=1.2)
        ax3.plot([cx, cx], [0.90, 0.68], color=col, lw=1.2)
        ax3.plot([cx + 0.10, cx], [0.88, 0.68], color=col, lw=1.2)
        ax3.add_patch(Polygon([(cx, 0.42), (cx - 0.09, 0.24), (cx + 0.09, 0.24)],
                              closed=True, facecolor=col, edgecolor="none"))
        ax3.plot([cx - 0.11, cx + 0.11], [0.24, 0.24], color=col, lw=1.1)
        ax3.plot([cx - 0.09, cx - 0.12], [0.24, 0.10], color=col, lw=1.1)
        ax3.plot([cx + 0.09, cx + 0.12], [0.24, 0.10], color=col, lw=1.1)
        ax3.plot([cx, cx], [0.24, 0.09], color=col, lw=1.1)
    fig.text(0.317, 0.682, "复合形态", fontsize=7.0, ha="center", va="top", color="#222222")

    # Arrow 3 -> 4
    fig.add_artist(FancyArrowPatch((0.360, 0.750), (0.380, 0.750), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=1.0, transform=fig.transFigure))

    # 4. Binary decision tree classifier box
    ax4 = fig.add_axes([0.383, 0.692, 0.106, 0.118])
    ax4.set_xlim(0, 1)
    ax4.set_ylim(0, 1)
    ax4.axis("off")
    ax4.add_patch(FancyBboxPatch((0.04, 0.06), 0.92, 0.88, boxstyle="round,pad=0.02,rounding_size=0.04",
                                 facecolor="#FFFFFF", edgecolor="#1E1E1E", lw=1.0))
    # Tree nodes and links
    tn = {
        "r": (0.50, 0.78),
        "l": (0.28, 0.56), "ri": (0.70, 0.56),
        "ll": (0.16, 0.32), "lr": (0.40, 0.32),
        "rl": (0.58, 0.32), "rr": (0.82, 0.32),
        "rll": (0.48, 0.16), "rlr": (0.68, 0.16),
    }
    t_edges = [("r", "l"), ("r", "ri"), ("l", "ll"), ("l", "lr"),
               ("ri", "rl"), ("ri", "rr"), ("rl", "rll"), ("rl", "rlr")]
    for a, b in t_edges:
        ax4.plot([tn[a][0], tn[b][0]], [tn[a][1], tn[b][1]], color="#111111", lw=1.0, zorder=1)
    for k, (nx, ny) in tn.items():
        ax4.scatter([nx], [ny], s=28, facecolor="#FFFFFF", edgecolor="#111111", lw=1.0, zorder=2)
    fig.text(0.436, 0.682, "复合形态分类器", fontsize=7.0, ha="center", va="top", color="#222222")


def _build_panel_d(fig, colors, rng):
    """Panel d: Unclassified global morphologies -> classifier -> predicted classes + side projection."""
    fig.text(0.556, 0.818, "d", fontsize=12, fontweight="bold", ha="left", va="top")

    # Arrows between classifier (panel c) and panel d icons
    fig.add_artist(FancyArrowPatch((0.556, 0.778), (0.493, 0.752), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=0.95, transform=fig.transFigure))
    fig.add_artist(FancyArrowPatch((0.493, 0.736), (0.556, 0.710), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=0.95, transform=fig.transFigure))

    # Top row: Unknown class black silhouettes
    fig.text(0.594, 0.785, "未知\n类别?", fontsize=6.8, ha="center", va="center", color="#222222")
    ax_u = fig.add_axes([0.625, 0.755, 0.088, 0.068])
    ax_u.set_xlim(0, 1)
    ax_u.set_ylim(0, 1)
    ax_u.axis("off")
    for cx in [0.18, 0.50, 0.82]:
        ax_u.plot([cx, cx], [0.18, 0.68], color="#111111", lw=1.5)
        ax_u.plot([cx - 0.10, cx], [0.90, 0.68], color="#111111", lw=1.1)
        ax_u.plot([cx, cx], [0.92, 0.68], color="#111111", lw=1.1)
        ax_u.plot([cx + 0.10, cx], [0.90, 0.68], color="#111111", lw=1.1)
        ax_u.add_patch(Polygon([(cx, 0.42), (cx - 0.09, 0.22), (cx + 0.09, 0.22)],
                               closed=True, facecolor="#111111", edgecolor="none"))
        ax_u.plot([cx - 0.11, cx + 0.11], [0.22, 0.22], color="#111111", lw=1.0)
        ax_u.plot([cx - 0.09, cx - 0.12], [0.22, 0.06], color="#111111", lw=1.0)
        ax_u.plot([cx + 0.09, cx + 0.12], [0.22, 0.06], color="#111111", lw=1.0)

    # Bottom row: Predicted colored silhouettes
    fig.text(0.594, 0.706, "预测\n类别", fontsize=6.8, ha="center", va="center", color="#222222")
    ax_p = fig.add_axes([0.625, 0.674, 0.088, 0.068])
    ax_p.set_xlim(0, 1)
    ax_p.set_ylim(0, 1)
    ax_p.axis("off")
    for cx, ci in [(0.18, 2), (0.50, 14), (0.82, 4)]:
        col = colors[ci]
        ax_p.plot([cx, cx], [0.18, 0.68], color=col, lw=1.5)
        ax_p.plot([cx - 0.10, cx], [0.90, 0.68], color=col, lw=1.1)
        ax_p.plot([cx, cx], [0.92, 0.68], color=col, lw=1.1)
        ax_p.plot([cx + 0.10, cx], [0.90, 0.68], color=col, lw=1.1)
        ax_p.add_patch(Polygon([(cx, 0.42), (cx - 0.09, 0.22), (cx + 0.09, 0.22)],
                               closed=True, facecolor=col, edgecolor="none"))
        ax_p.plot([cx - 0.11, cx + 0.11], [0.22, 0.22], color=col, lw=1.0)
        ax_p.plot([cx - 0.09, cx - 0.12], [0.22, 0.06], color=col, lw=1.0)
        ax_p.plot([cx + 0.09, cx + 0.12], [0.22, 0.06], color=col, lw=1.0)

    # Arrow from right side-view shell back to unknown row
    fig.add_artist(FancyArrowPatch((0.735, 0.785), (0.713, 0.785), arrowstyle="-|>,head_width=2.2,head_length=2.8",
                                   color="#111111", lw=0.95, transform=fig.transFigure))

    # Right: Side-view translucent 3D shell with target zones A/B/C
    ax_s = fig.add_axes([0.740, 0.692, 0.175, 0.118])
    ax_s.set_xlim(0, 1)
    ax_s.set_ylim(0, 1)
    ax_s.axis("off")
    poly = _shell_side_polygon(0.44, 0.50, 0.43, 0.38)
    ax_s.add_patch(Polygon(poly, closed=True, facecolor="#DCDCE0", edgecolor="#C8C8CE", lw=0.6, zorder=1))
    poly_in = _shell_side_polygon(0.48, 0.54, 0.30, 0.25)
    ax_s.add_patch(Polygon(poly_in, closed=True, facecolor="#EAEAEF", edgecolor="none", alpha=0.65, zorder=2))
    # Target nodes & colored projection tracks
    c_a, c_b, c_c = "#177E7D", "#DC789B", "#C674B4"
    ax_s.add_patch(mpatches.Ellipse((0.68, 0.74), 0.16, 0.18, angle=15, facecolor=c_a, alpha=0.22, zorder=2))
    ax_s.add_patch(mpatches.Ellipse((0.63, 0.44), 0.12, 0.10, facecolor=c_b, alpha=0.25, zorder=2))
    ax_s.add_patch(mpatches.Ellipse((0.73, 0.34), 0.10, 0.08, facecolor=c_c, alpha=0.25, zorder=2))
    for _ in range(10):
        px, py = 0.66, 0.73
        xp, yp = [px], [py]
        ang = rng.uniform(-np.pi, np.pi)
        for _ in range(7):
            ang += rng.normal(0, 0.55)
            px = float(np.clip(px + np.cos(ang) * 0.032, 0.40, 0.78))
            py = float(np.clip(py + np.sin(ang) * 0.032, 0.52, 0.85))
            xp.append(px)
            yp.append(py)
        ax_s.plot(xp, yp, color=c_a, lw=0.50, alpha=0.88, zorder=4)
    # Descending long-range tracks to B & C
    ax_s.plot([0.65, 0.62, 0.60, 0.63], [0.72, 0.62, 0.50, 0.43], color=c_b, lw=0.65, alpha=0.9, zorder=4)
    ax_s.plot([0.67, 0.68, 0.71, 0.74], [0.72, 0.58, 0.45, 0.34], color=c_c, lw=0.65, alpha=0.9, zorder=4)
    ax_s.plot([0.63, 0.57, 0.53], [0.43, 0.38, 0.35], color=c_b, lw=0.5, alpha=0.8, zorder=4)
    # Legend dots A / B / C on right
    for ly, lc, txt in [(0.76, c_a, "A区"), (0.41, c_b, "B区"), (0.28, c_c, "C区")]:
        ax_s.scatter([0.92], [ly], s=48, color=lc, alpha=0.88, edgecolors="none", zorder=5)
        ax_s.text(0.96, ly, txt, fontsize=6.4, color="#222222", ha="left", va="center")
    fig.text(0.822, 0.682, "投影目标", fontsize=7.0, ha="center", va="top", color="#222222")


def _build_panel_e(fig, colors):
    """Panel e: Sankey / Alluvial flow diagram (31 fine classes -> 17 major classes)."""
    fig.text(0.014, 0.652, "e", fontsize=12, fontweight="bold", ha="left", va="top")

    ax = fig.add_axes([0.032, 0.460, 0.925, 0.194])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Compute top horizontal layout
    gap_top = 0.0042
    total_w_top = sum(item[1] for item in TOP_CLASSES)
    avail_top = 1.0 - gap_top * (len(TOP_CLASSES) - 1)
    top_pos = []
    cur = 0.0
    for lbl, cnt, ci, flows in TOP_CLASSES:
        w = avail_top * cnt / total_w_top
        top_pos.append((cur, cur + w, lbl, cnt, ci, flows))
        cur += w + gap_top

    # Compute bottom horizontal layout aligned with panels f, g, h, i
    n_bot = 17
    bot_totals = np.zeros(n_bot)
    for _, _, _, flows in TOP_CLASSES:
        for bi, wt in flows:
            bot_totals[bi] += wt
    gap_bot = 0.0085
    avail_bot = 1.0 - gap_bot * (n_bot - 1)
    # Blend proportional widths with uniform spacing so every column in f/g/h/i has clean breathing room
    raw_ws = bot_totals / bot_totals.sum()
    unif_w = 1.0 / n_bot
    ws = 0.42 * raw_ws + 0.58 * unif_w
    ws = np.maximum(ws, 0.044)
    ws = ws / ws.sum() * avail_bot
    bot_pos = []
    cur_b = 0.0
    for bi in range(n_bot):
        bot_pos.append((cur_b, cur_b + ws[bi]))
        cur_b += ws[bi] + gap_bot

    # Coordinates inside panel e axis
    y_top_lo, y_top_hi = 0.505, 0.585
    y_bot_lo, y_bot_hi = 0.145, 0.225

    # Track current consumed offset inside each top and bottom bar
    top_off = [pos[0] for pos in top_pos]
    bot_off = [pos[0] for pos in bot_pos]

    # Draw crossing Bezier ribbons
    top_override = {0: "#D5F1A6", 1: "#D5F1A6", 2: "#98E0BC"}
    use_override = not (os.environ.get("NMA_FIG_CMAP", "").strip()
                        or os.environ.get("NMA_FIG_PALETTE", "").strip()
                        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    for ti, (x0, x1, lbl, cnt, ci, flows) in enumerate(top_pos):
        tw = x1 - x0
        tot_f = sum(wt for _, wt in flows)
        col = top_override[ti] if (use_override and ti in top_override) else colors[ci]
        for bi, wt in flows:
            fw_top = tw * wt / tot_f
            tx0 = top_off[ti]
            tx1 = tx0 + fw_top
            top_off[ti] = tx1

            bw = bot_pos[bi][1] - bot_pos[bi][0]
            fw_bot = bw * wt / bot_totals[bi]
            bx0 = bot_off[bi]
            bx1 = bx0 + fw_bot
            bot_off[bi] = bx1

            _draw_bezier_ribbon(ax, tx0, tx1, y_top_lo, bx0, bx1, y_bot_hi, col, alpha=0.72, zorder=2)

    # Spread rotated top label x-positions slightly if too close
    lbl_xs = [(p[0] + p[1]) / 2.0 for p in top_pos]
    min_sep = 0.021
    for _ in range(8):
        for i in range(1, len(lbl_xs)):
            if lbl_xs[i] - lbl_xs[i - 1] < min_sep:
                mid = (lbl_xs[i] + lbl_xs[i - 1]) / 2.0
                lbl_xs[i - 1] = mid - min_sep / 2.0
                lbl_xs[i] = mid + min_sep / 2.0
    lbl_xs = np.clip(lbl_xs, 0.010, 0.992)

    # Draw top bars and vertical rotated labels
    for i, (x0, x1, lbl, cnt, ci, _) in enumerate(top_pos):
        col = top_override[i] if (use_override and i in top_override) else colors[ci]
        ax.add_patch(mpatches.Rectangle((x0, y_top_lo), x1 - x0, y_top_hi - y_top_lo,
                                        facecolor=col, edgecolor="none", zorder=4))
        ax.text(lbl_xs[i], y_top_hi + 0.025, lbl, fontsize=5.8, color="#1F1F1F",
                rotation=90, ha="center", va="bottom", zorder=6)

    # Draw bottom bars and major class labels
    bot_centers = []
    for bi, (x0, x1) in enumerate(bot_pos):
        col = colors[bi]
        ax.add_patch(mpatches.Rectangle((x0, y_bot_lo), x1 - x0, y_bot_hi - y_bot_lo,
                                        facecolor=col, edgecolor="none", zorder=4))
        cx = (x0 + x1) / 2.0
        bot_centers.append(cx)
        ax.text(cx, y_bot_lo - 0.028, GROUP_LABELS_E[bi], fontsize=5.9, color=_tint(col, -0.25),
                ha="center", va="top", linespacing=1.08, zorder=6)

    # Return normalized figure-x centers for panels f, g, h, i alignment
    fig_bot_centers = [0.032 + cx * 0.925 for cx in bot_centers]
    return fig_bot_centers


def _build_panel_f(fig, colors, col_centers, rng):
    """Panel f: Horizontal layered split half-violins with jittered scatter points."""
    fig.text(0.014, 0.460, "f", fontsize=12, fontweight="bold", ha="left", va="top")
    fig.text(0.008, 0.390, "综合分类", fontsize=7.0, color="#222222", rotation=90,
             ha="center", va="center")

    ax = fig.add_axes([0.032, 0.324, 0.925, 0.132])
    ax.set_xlim(0.032, 0.957)
    ax.set_ylim(-0.02, 1.08)
    ax.axis("off")

    # Background thin horizontal layer lines
    for ly in LAYER_LINES:
        ax.axhline(ly, color="#C8C8CE", lw=0.65, zorder=1)

    # Right-side layer labels + scale bar
    for lbl, ly in LAYER_Y.items():
        ax.text(0.961, ly, lbl, fontsize=6.6, color="#222222", ha="left", va="center")
    ax.plot([0.956, 0.956], [0.64, 0.79], color="#111111", lw=1.6, clip_on=False)

    half_max_w = 0.0185
    y_grid = np.linspace(0.0, 1.0, 120)

    for idx, (nl, nr, ml, sl, mr, sr) in enumerate(PANEL_F_SPECS):
        cx = col_centers[idx]
        col = colors[idx]
        col_r = _desat_tint(col, sat_keep=0.42, val_blend=0.22)

        # Left half-violin + black jitter dots
        if nl > 0:
            pts_l = np.clip(rng.normal(ml, max(sl, 0.025), nl), 0.02, 0.96)
            if nl >= 4:
                kde = gaussian_kde(pts_l, bw_method=0.42)
                dens = kde(y_grid)
                dens = dens / (dens.max() + 1e-9) * half_max_w
                # Keep only region with significant mass
                mask = dens > 0.0008
                yg = y_grid[mask]
                dg = dens[mask]
                poly_x = np.concatenate([[cx], cx - dg, [cx]])
                poly_y = np.concatenate([[yg[0]], yg, [yg[-1]]])
                ax.fill(poly_x, poly_y, facecolor=col, edgecolor="#222222", lw=0.55, alpha=0.95, zorder=3)
            # Jittered scatter (cap visual density for huge n so dots look clean & crisp)
            n_show = min(nl, 85)
            idx_s = rng.choice(nl, size=n_show, replace=False) if nl > n_show else np.arange(nl)
            py = pts_l[idx_s]
            px = cx - rng.uniform(0.0018, half_max_w * 0.62, n_show)
            ax.scatter(px, py, s=2.2, color="#141414", linewidths=0, alpha=0.88, zorder=5)

        # Right half-violin + gray jitter dots
        if nr > 0:
            pts_r = np.clip(rng.normal(mr, max(sr, 0.025), nr), 0.02, 0.96)
            if nr >= 4:
                kde = gaussian_kde(pts_r, bw_method=0.45)
                dens = kde(y_grid)
                dens = dens / (dens.max() + 1e-9) * half_max_w
                mask = dens > 0.0008
                yg = y_grid[mask]
                dg = dens[mask]
                poly_x = np.concatenate([[cx], cx + dg, [cx]])
                poly_y = np.concatenate([[yg[0]], yg, [yg[-1]]])
                ax.fill(poly_x, poly_y, facecolor=col_r, edgecolor="#555555", lw=0.50, alpha=0.92, zorder=3)
            n_show = min(nr, 65)
            idx_s = rng.choice(nr, size=n_show, replace=False) if nr > n_show else np.arange(nr)
            py = pts_r[idx_s]
            px = cx + rng.uniform(0.0018, half_max_w * 0.62, n_show)
            ax.scatter(px, py, s=2.2, color="#6A6A70", linewidths=0, alpha=0.85, zorder=5)

        # Center vertical dividing line inside violin
        y_lo = max(0.02, min(ml - 2.0 * sl, mr - 2.0 * sr) if nr > 0 else ml - 2.0 * sl)
        y_hi = min(0.96, max(ml + 2.0 * sl, mr + 2.0 * sr) if nr > 0 else ml + 2.0 * sl)
        ax.plot([cx, cx], [y_lo, y_hi], color="#1F1F1F", lw=0.55, zorder=4)

        # Sample counts above left and right halves (slightly lifted for clarity)
        lift = 0.14 if idx in (3, 4, 5) else 0.075
        top_y = min(1.01, max(y_hi + lift, 0.28))
        ax.text(cx - 0.010, top_y, str(nl), fontsize=6.0, color="#111111", ha="center", va="bottom", zorder=7)
        ax.text(cx + 0.011, top_y, str(nr), fontsize=6.0, color="#222222", ha="center", va="bottom", zorder=7)


def _build_panel_g(fig, colors, col_centers, rng):
    """Panel g: 17 procedurally generated branching tree morphologies aligned by column."""
    fig.text(0.014, 0.318, "g", fontsize=12, fontweight="bold", ha="left", va="top")
    fig.text(0.008, 0.258, "综合分类", fontsize=7.0, color="#222222", rotation=90,
             ha="center", va="center")

    # Background shared layer lines
    ax_bg = fig.add_axes([0.032, 0.200, 0.925, 0.112])
    ax_bg.set_xlim(0.032, 0.957)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    for ly in LAYER_LINES:
        ax_bg.axhline(ly, color="#C8C8CE", lw=0.65, zorder=1)
    for lbl, ly in LAYER_Y.items():
        ax_bg.text(0.961, ly, lbl, fontsize=6.6, color="#222222", ha="left", va="center")
    ax_bg.plot([0.956, 0.956], [0.64, 0.79], color="#111111", lw=1.6, clip_on=False)

    # Individual mini axes per column so branches stay cleanly centered
    box_w = 0.056
    for idx, (sy, top_y, ap_sp, ba_sp, tn, bn, style) in enumerate(PANEL_G_SPECS):
        cx = col_centers[idx]
        ax_m = fig.add_axes([cx - box_w / 2.0, 0.200, box_w, 0.112])
        ax_m.set_xlim(0, 1)
        ax_m.set_ylim(0, 1)
        ax_m.axis("off")
        col = colors[idx]
        _draw_branch_tree(ax_m, 0.50, sy, top_y, ap_sp, ba_sp, tn, bn,
                          col, _tint(col, -0.45), rng, lw_base=0.62, style=style, alpha=0.96)
        # Class label above morphology
        fig.text(cx, 0.312, GROUP_LABELS_G[idx], fontsize=5.8, color="#1F1F1F",
                 ha="center", va="bottom", linespacing=1.05)


def _build_panel_h(fig, colors, col_centers):
    """Panel h: 17 paired step-response waveforms (spiking + hyperpolarizing sag)."""
    fig.text(0.014, 0.194, "h", fontsize=12, fontweight="bold", ha="left", va="top")

    ax_bg = fig.add_axes([0.032, 0.104, 0.925, 0.082])
    ax_bg.set_xlim(0.032, 0.957)
    ax_bg.set_ylim(-108, 60)
    ax_bg.axis("off")

    # Right y-axis scale for panel h
    ax_bg.plot([0.955, 0.955], [-100, 50], color="#111111", lw=0.8, clip_on=False)
    for tv in [-100, -50, 0, 50]:
        ax_bg.plot([0.955, 0.961], [tv, tv], color="#111111", lw=0.8, clip_on=False)
        ax_bg.text(0.965, tv, str(tv), fontsize=6.4, color="#222222", ha="left", va="center")
    ax_bg.text(0.992, -25, "幅值", fontsize=6.8, color="#222222", rotation=-90, ha="center", va="center")

    # Spike counts & sag profiles for each of the 17 groups
    wave_specs = [
        (11, -30, 0.08), (13, -24, 0.06), (11, -26, 0.07), (2, -22, 0.05),
        (14, -20, 0.06), (10, -28, 0.08), (12, -26, 0.07), (12, -24, 0.06),
        (13, -22, 0.06), (11, -28, 0.09), (14, -34, 0.16), (15, -36, 0.18),
        (12, -32, 0.14), (9, -30, 0.12), (10, -34, 0.15), (9, -36, 0.16),
        (9, -38, 0.17),
    ]

    t = np.linspace(0, 1, 220)
    span = 0.036
    for idx, (n_spk, hyp_min, sag) in enumerate(wave_specs):
        cx = col_centers[idx]
        col = colors[idx]
        xs = cx - span / 2.0 + t * span

        # Depolarizing oscillatory trace
        v_base = -68.0
        v_up = np.full_like(t, v_base)
        stim = (t >= 0.14) & (t <= 0.84)
        v_up[stim] = -46.0
        if n_spk <= 3:
            sp_ts = np.linspace(0.16, 0.24, n_spk)
        else:
            sp_ts = np.linspace(0.16, 0.81, n_spk)
        for st in sp_ts:
            v_up += 98.0 * np.exp(-((t - st) / 0.0085) ** 2) - 18.0 * np.exp(-((t - st - 0.014) / 0.011) ** 2)
        v_up = np.clip(v_up, -82, 54)
        ax_bg.plot(xs, v_up, color=col, lw=0.72, zorder=3)

        # Hyperpolarizing sag trace
        v_dn = np.full_like(t, v_base)
        for k, tk in enumerate(t):
            if 0.14 <= tk <= 0.84:
                rel = tk - 0.14
                v_dn[k] = v_base + (hyp_min) * (1.0 - np.exp(-rel / 0.03)) + sag * 45.0 * (1.0 - np.exp(-rel / 0.18))
            elif tk > 0.84:
                rel = tk - 0.84
                v_dn[k] = v_base + (hyp_min + sag * 45.0) * np.exp(-rel / 0.04)
        ax_bg.plot(xs, v_dn, color=col, lw=0.78, zorder=3)

    # Time scale bar under group 16
    sx = col_centers[15]
    ax_bg.plot([sx - 0.014, sx + 0.014], [-103, -103], color="#111111", lw=1.6)


def _build_panel_i(fig, colors, col_centers, rng):
    """Panel i: Translucent top-view 3D projection shells (skipping indices 3 and 5 as in reference)."""
    fig.text(0.014, 0.095, "i", fontsize=12, fontweight="bold", ha="left", va="top")

    modes = {
        0: "medium", 1: "medium", 2: "dense",
        4: "medium",
        6: "local", 7: "local", 8: "local",
        9: "medium", 10: "medium", 11: "medium", 12: "medium",
        13: "local", 14: "local", 15: "local", 16: "local",
    }
    shell_w = 0.064
    shell_h = 0.088
    for idx, mode in modes.items():
        cx = col_centers[idx]
        ax_s = fig.add_axes([cx - shell_w / 2.0, 0.008, shell_w, shell_h])
        _draw_top_shell(ax_s, colors[idx], rng, seed_mode=mode, show_labels=(idx == 0))


# ---------------------------------------------------------------------------
# Main render entry
# ---------------------------------------------------------------------------
def main():
    rng = np.random.default_rng(42)
    colors = _get_group_colors()

    # Exact aspect ratio matching reference image (2167 x 1912 -> AR = 1.1333)
    fig = plt.figure(figsize=(11.33, 10.0), facecolor="#FFFFFF")

    # Tiny white invisible corner anchors to lock exact tight bounding box AR
    ax_lock = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_lock.set_xlim(0, 1)
    ax_lock.set_ylim(0, 1)
    ax_lock.axis("off")
    ax_lock.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FFFFFF", alpha=0.01, zorder=0)

    _build_panel_a(fig, colors, rng)
    _build_panel_b(fig, colors, rng)
    _build_panel_c(fig, colors, rng)
    _build_panel_d(fig, colors, rng)
    col_centers = _build_panel_e(fig, colors)
    _build_panel_f(fig, colors, col_centers, rng)
    _build_panel_g(fig, colors, col_centers, rng)
    _build_panel_h(fig, colors, col_centers)
    _build_panel_i(fig, colors, col_centers, rng)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
