# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Ellipse, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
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


def _resolve_colors_and_cmaps():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # Default authentic Nature palette matched to source image
    colors = {
        "s1": "#A62E2D",       # Crimson red (S1)
        "s2": "#3573A8",       # Steel blue (S2)
        "s3": "#358A35",       # Forest green (S3)
        "s4": "#D4902A",       # Amber ochre (S4)
        "s1_light": "#D46A62",
        "s2_light": "#78A9D1",
        "s3_light": "#7AC176",
        "s4_light": "#E8B85C",
        "purple": "#9E2E8C",   # Panel a/b S-cluster magenta
        "gold": "#E6CA3C",     # Panel a/b T-node yellow
        "teal": "#4DB6B3",     # Panel a/b ring cyan-teal
        "ring_dark": "#276C9E",
    }

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 8)[:8]
        colors["s1"] = pal[0]
        colors["s2"] = pal[1]
        colors["s3"] = pal[2]
        colors["s4"] = pal[3]
        colors["s1_light"] = pal[4]
        colors["s2_light"] = pal[5]
        colors["s3_light"] = pal[6]
        colors["s4_light"] = pal[7]
        colors["purple"] = pal[0]
        colors["gold"] = pal[3]
        colors["teal"] = pal[1]
        colors["ring_dark"] = pal[2]

    if has_cmap:
        base_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        cmap_greens = base_cmap
        cmap_red = base_cmap
        cmap_teal = base_cmap
    else:
        cmap_greens = LinearSegmentedColormap.from_list(
            "nat_greens", ["#FAFDF9", "#E5F3E4", "#A4D4A0", "#4A9E56", "#18642D", "#0B3F1B"]
        )
        cmap_red = LinearSegmentedColormap.from_list(
            "nat_red", ["#FFFFFF", "#FBEDE6", "#F0B9A2", "#D96A4D", "#A8241C", "#5B0A0A"]
        )
        cmap_teal = LinearSegmentedColormap.from_list(
            "nat_teal", ["#FFFFFF", "#EAF4F4", "#B6DADB", "#6CAEB1", "#2B7A7E", "#0A4A4F"]
        )

    return colors, cmap_greens, cmap_red, cmap_teal


def _chassis_outer_path(scale_x=1.0, scale_y=1.0, cx=0.0, cy=0.0):
    """Smooth symmetric dual-lobe network chassis silhouette."""
    pts = np.array([
        # Start top center, go right clockwise
        (0.00, 0.30), (0.11, 0.36), (0.24, 0.40), (0.37, 0.38),
        (0.45, 0.30), (0.50, 0.18), (0.56, 0.25), (0.64, 0.37),
        (0.76, 0.42), (0.87, 0.36), (0.95, 0.22), (1.00, 0.02),
        (0.98, -0.18), (0.90, -0.34), (0.78, -0.45), (0.66, -0.46),
        (0.57, -0.36), (0.51, -0.22), (0.44, -0.32), (0.33, -0.39),
        (0.22, -0.46), (0.10, -0.44), (0.00, -0.40),
    ])
    # Mirror to left
    left = pts[1:-1][::-1].copy()
    left[:, 0] = -left[:, 0]
    poly = np.vstack([pts, left])
    poly[:, 0] = poly[:, 0] * scale_x + cx
    poly[:, 1] = poly[:, 1] * scale_y + cy
    return poly


def _smooth_closed_poly(pts, n_sub=4):
    """Chaikin corner-cutting smoothing for closed polygons."""
    p = pts.copy()
    for _ in range(n_sub):
        new_p = []
        n = len(p)
        for i in range(n):
            p0 = p[i]
            p1 = p[(i + 1) % n]
            new_p.append(0.75 * p0 + 0.25 * p1)
            new_p.append(0.25 * p0 + 0.75 * p1)
        p = np.array(new_p)
    return p


def _draw_soft_3d_chassis(ax, cx=0.0, cy=0.0, sx=1.0, sy=1.0, alpha_base=0.55):
    """Draw a translucent layered 3D-like gray silhouette for panels b and e."""
    outer = _smooth_closed_poly(_chassis_outer_path(sx, sy, cx, cy), n_sub=3)
    ax.add_patch(Polygon(outer, closed=True, facecolor="#E6E8E8", edgecolor="#D8DADA",
                         linewidth=0.45, alpha=0.88, zorder=1))

    # Inner recessed core shading
    mid = _smooth_closed_poly(_chassis_outer_path(sx * 0.88, sy * 0.84, cx, cy + 0.01 * sy), n_sub=3)
    ax.add_patch(Polygon(mid, closed=True, facecolor="#F0F1F1", edgecolor="none",
                         alpha=0.65, zorder=1.2))

    # Central bulbous lobes
    for sign in (-1, 1):
        # Upper lobe
        ax.add_patch(Ellipse((cx + sign * 0.24 * sx, cy + 0.14 * sy), 0.36 * sx, 0.36 * sy,
                             angle=sign * 18, facecolor="#E4E6E6", edgecolor="#D4D6D6",
                             linewidth=0.35, alpha=alpha_base, zorder=1.3))
        # Lower ventral lobe
        ax.add_patch(Ellipse((cx + sign * 0.19 * sx, cy - 0.21 * sy), 0.26 * sx, 0.24 * sy,
                             angle=-sign * 12, facecolor="#DFE1E1", edgecolor="none",
                             alpha=alpha_base * 0.85, zorder=1.3))
        # Outer ear/input dome
        ax.add_patch(Ellipse((cx + sign * 0.76 * sx, cy - 0.02 * sy), 0.42 * sx, 0.68 * sy,
                             angle=sign * 16, facecolor="#E3E5E5", edgecolor="#D5D7D7",
                             linewidth=0.35, alpha=alpha_base * 0.9, zorder=1.3))
        # Highlight on outer dome
        ax.add_patch(Ellipse((cx + sign * 0.75 * sx, cy + 0.05 * sy), 0.24 * sx, 0.44 * sy,
                             angle=sign * 16, facecolor="#F5F6F6", edgecolor="none",
                             alpha=0.55, zorder=1.4))

    # Central core ring cavity
    ax.add_patch(Ellipse((cx, cy + 0.05 * sy), 0.34 * sx, 0.30 * sy,
                         facecolor="#EAECEC", edgecolor="#D2D4D4", linewidth=0.35, alpha=0.8, zorder=1.5))
    ax.add_patch(Ellipse((cx, cy + 0.05 * sy), 0.22 * sx, 0.16 * sy,
                         facecolor="#F8F9F9", edgecolor="none", alpha=0.7, zorder=1.6))


def _bezier_quad(p0, p1, p2, t):
    return (1 - t)[:, None] ** 2 * p0 + 2 * ((1 - t) * t)[:, None] * p1 + (t ** 2)[:, None] * p2


def _bezier_cubic(p0, p1, p2, p3, t):
    mt = 1 - t
    return (
        (mt ** 3)[:, None] * p0
        + 3 * (mt ** 2 * t)[:, None] * p1
        + 3 * (mt * t ** 2)[:, None] * p2
        + (t ** 3)[:, None] * p3
    )


def _generate_s_fan(rng, side, n_fibers, y_spread=(0.0, 1.0), hub_offset=(0.0, 0.0),
                    sx=1.0, sy=1.0, cx=0.0, cy=0.0, thick_fan=True):
    """Generate bilateral sweeping fan trajectories from outer input lobe to relay hub."""
    segs = []
    dots_x = []
    dots_y = []
    t = np.linspace(0.0, 1.0, 22)

    for _ in range(n_fibers):
        # Sample target point along outer dome arc
        u = rng.uniform(y_spread[0], y_spread[1])
        ang = np.deg2rad(-68 + u * 126)
        rad = rng.uniform(0.55, 1.05) if thick_fan else rng.uniform(0.68, 1.00)
        ex = side * (0.73 + 0.23 * rad * np.cos(ang)) * sx + cx
        ey = (-0.05 + 0.35 * rad * np.sin(ang) - 0.08 * (1 - u)) * sy + cy

        # Small outer terminal jitter
        if rng.random() < 0.78:
            dots_x.append(ex + rng.normal(0, 0.014 * sx))
            dots_y.append(ey + rng.normal(0, 0.014 * sy))

        # Relay hub terminus
        hx = side * (0.37 + hub_offset[0] + rng.normal(0, 0.025)) * sx + cx
        hy = (0.14 + hub_offset[1] + rng.normal(0, 0.028)) * sy + cy

        # Control points creating graceful inward neck and downward outer fan
        c1x = side * (0.46 + rng.normal(0, 0.03)) * sx + cx
        c1y = (0.20 + rng.normal(0, 0.04)) * sy + cy
        c2x = side * (0.56 + 0.14 * (1 - u) + rng.normal(0, 0.04)) * sx + cx
        c2y = (-0.06 + 0.26 * u + rng.normal(0, 0.04)) * sy + cy

        pts = _bezier_cubic(np.array([hx, hy]), np.array([c1x, c1y]),
                            np.array([c2x, c2y]), np.array([ex, ey]), t)
        segs.append(pts)

    return segs, np.array(dots_x), np.array(dots_y)


def _draw_panel_a(fig, colors):
    ax = fig.add_axes([0.008, 0.805, 0.312, 0.185])
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-0.56, 0.56)
    ax.set_aspect("equal")
    ax.axis("off")

    # Outer flat silhouette
    outer = _smooth_closed_poly(_chassis_outer_path(0.95, 0.96, 0.0, -0.02), n_sub=3)
    ax.add_patch(Polygon(outer, closed=True, facecolor="#BDBFC0", edgecolor="none", zorder=1))

    # Inner decorative light lobes (upper flanking cavities)
    for sign in (-1, 1):
        ax.add_patch(Ellipse((sign * 0.22, 0.14), 0.26, 0.18, angle=sign * 22,
                             facecolor="#E2E3E3", edgecolor="none", zorder=2))
        ax.add_patch(Ellipse((sign * 0.38, -0.17), 0.18, 0.24, angle=-sign * 30,
                             facecolor="#B2B4B5", edgecolor="none", alpha=0.3, zorder=1.5))

    # Outer input lobes subtle tint
    for sign in (-1, 1):
        ax.add_patch(Ellipse((sign * 0.72, -0.04), 0.36, 0.56, angle=sign * 16,
                             facecolor="#AEAFB0", edgecolor="none", alpha=0.35, zorder=1.6))

    # Left-side highlights: Relay hub (H), Buffer (B), Core ring
    # Core ring body (ellipsoid)
    ax.add_patch(Ellipse((0.0, 0.05), 0.25, 0.19, facecolor="#8E9092", edgecolor="#7C7E80",
                         linewidth=0.6, zorder=3))
    # Ring layer (cyan-teal torus overlay)
    ax.add_patch(Ellipse((0.0, 0.05), 0.21, 0.14, facecolor="none", edgecolor=colors["teal"],
                         linewidth=4.0, alpha=0.92, zorder=4))
    ax.add_patch(Ellipse((0.0, 0.05), 0.08, 0.045, facecolor="#8E9092", edgecolor=colors["teal"],
                         linewidth=0.8, zorder=4.5))

    # Small left buffer node
    ax.add_patch(Ellipse((-0.18, 0.15), 0.075, 0.095, angle=15,
                         facecolor="#7D7F81", edgecolor="#5E6062", linewidth=0.5, zorder=3.5))
    # Left relay hub
    ax.add_patch(Ellipse((-0.38, 0.14), 0.085, 0.115, angle=-10,
                         facecolor="#7D7F81", edgecolor="#5E6062", linewidth=0.5, zorder=3.5))

    # Pathway arrows
    # Purple curved arrow: outer lobe -> relay hub (S簇)
    ax.annotate("", xy=(-0.39, 0.11), xytext=(-0.67, -0.11),
                arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.30",
                                color=colors["purple"], lw=2.0,
                                connectionstyle="arc3,rad=-0.22"), zorder=5)
    # Gold arrow: relay hub -> buffer (T节点)
    ax.annotate("", xy=(-0.20, 0.15), xytext=(-0.36, 0.15),
                arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.30",
                                color=colors["gold"], lw=2.0), zorder=5)
    # Teal curved arrow: buffer -> ring
    ax.annotate("", xy=(-0.06, 0.09), xytext=(-0.16, 0.14),
                arrowprops=dict(arrowstyle="-|>,head_width=0.20,head_length=0.26",
                                color=colors["teal"], lw=2.0,
                                connectionstyle="arc3,rad=0.18"), zorder=5)

    # Subtle dots on pathway endpoints
    ax.scatter([-0.67], [-0.11], s=14, color=colors["purple"], zorder=6)

    # Clean Chinese annotations with thin black leader lines
    lbl_kw = dict(fontsize=6.5, color="#111111", va="center")
    line_kw = dict(color="#222222", lw=0.6)

    ax.text(-0.99, 0.24, "输入域", ha="left", **lbl_kw)
    ax.plot([-0.79, -0.70], [0.21, 0.12], **line_kw)

    ax.text(-0.48, 0.43, "中继枢纽", ha="center", **lbl_kw)
    ax.plot([-0.44, -0.39], [0.37, 0.20], **line_kw)

    ax.text(-0.18, 0.34, "缓冲簇", ha="center", **lbl_kw)
    ax.plot([-0.18, -0.18], [0.28, 0.21], **line_kw)

    ax.text(0.03, 0.42, "核心环体", ha="center", **lbl_kw)
    ax.plot([0.02, 0.01], [0.33, 0.15], **line_kw)

    ax.text(0.0, -0.21, "环路层", ha="center", **lbl_kw)
    ax.plot([0.0, 0.0], [-0.15, -0.02], **line_kw)

    ax.text(-0.56, -0.15, "S簇", ha="center", color="#222222", fontsize=6.6, va="center")
    ax.text(-0.34, 0.05, "T节点", ha="center", color="#222222", fontsize=6.4, va="center")


def _draw_panel_b(fig, colors):
    ax = fig.add_axes([0.008, 0.618, 0.312, 0.175])
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-0.54, 0.62)
    ax.set_aspect("equal")
    ax.axis("off")

    _draw_soft_3d_chassis(ax, cx=0.0, cy=-0.04, sx=0.96, sy=0.92, alpha_base=0.65)
    rng = np.random.default_rng(102)

    # Bilateral S-cluster dense magenta fibers
    for side in (-1, 1):
        segs, dx, dy = _generate_s_fan(rng, side, 260, y_spread=(0.0, 1.0),
                                       sx=0.96, sy=0.92, cx=0.0, cy=-0.04)
        lc = LineCollection(segs, colors=colors["purple"], linewidths=0.34, alpha=0.46, zorder=3)
        ax.add_collection(lc)
        ax.scatter(dx, dy, s=1.2, color=colors["purple"], alpha=0.72, edgecolors="none", zorder=3.5)

        # Gold T-node bridges
        t = np.linspace(0, 1, 16)
        t_segs = []
        for _ in range(42):
            p0 = np.array([side * (0.38 + rng.normal(0, 0.022)) * 0.96,
                           (-0.04 + 0.14 + rng.normal(0, 0.028)) * 0.92])
            p2 = np.array([side * (0.18 + rng.normal(0, 0.02)) * 0.96,
                           (-0.04 + 0.16 + rng.normal(0, 0.025)) * 0.92])
            p1 = (p0 + p2) * 0.5 + np.array([0, rng.normal(0.02, 0.025)])
            t_segs.append(_bezier_quad(p0, p1, p2, t))
        ax.add_collection(LineCollection(t_segs, colors=colors["gold"], linewidths=0.55, alpha=0.75, zorder=4))
        # Terminal tuft
        ax.scatter(rng.normal(side * 0.36, 0.03, 55), rng.normal(0.11, 0.03, 55),
                   s=2.6, color="#C9A218", alpha=0.7, edgecolors="none", zorder=4.2)

        # Teal ring arbors entering central core
        r_segs = []
        for _ in range(46):
            p0 = np.array([side * (0.18 + rng.normal(0, 0.02)) * 0.96,
                           (-0.04 + 0.14 + rng.normal(0, 0.025)) * 0.92])
            ang = rng.uniform(0, 2 * np.pi)
            p2 = np.array([0.08 * np.cos(ang), 0.03 + 0.055 * np.sin(ang)])
            p1 = np.array([side * 0.11 + rng.normal(0, 0.018), 0.04 + rng.normal(0, 0.03)])
            r_segs.append(_bezier_quad(p0, p1, p2, t))
        c_ring = colors["teal"] if side == -1 else colors["ring_dark"]
        ax.add_collection(LineCollection(r_segs, colors=c_ring, linewidths=0.45, alpha=0.62, zorder=4.5))

    # Ring center glow
    ax.add_patch(Ellipse((0.0, 0.03), 0.21, 0.13, facecolor="none",
                         edgecolor=colors["ring_dark"], linewidth=2.6, alpha=0.45, zorder=4.7))
    ax.add_patch(Ellipse((0.0, 0.03), 0.15, 0.09, facecolor="#1F6F96",
                         edgecolor="none", alpha=0.55, zorder=4.8))

    # Clean top annotations
    labels = [
        (-0.82, 0.45, "S簇\n$n_{\\mathrm{R}}=441$"),
        (-0.46, 0.48, "T节点\n$n_{\\mathrm{R}}=75$"),
        (-0.16, 0.48, "环路层\n$n_{\\mathrm{R}}=116$"),
        (0.16, 0.48, "环路层\n$n_{\\mathrm{L}}=116$"),
        (0.46, 0.48, "T节点\n$n_{\\mathrm{L}}=75$"),
        (0.82, 0.45, "S簇\n$n_{\\mathrm{L}}=453$"),
    ]
    for lx, ly, txt in labels:
        ax.text(lx, ly, txt, fontsize=5.8, ha="center", va="center", color="#111111", linespacing=1.25)


def _kidney_poly(cx=0.0, cy=0.0, sx=1.0, sy=1.0):
    """Organic H_R cross-section blob used across panel c."""
    pts = np.array([
        (-0.32, 0.35), (-0.18, 0.45), (0.02, 0.42), (0.12, 0.25),
        (0.18, 0.08), (0.34, 0.05), (0.46, 0.15), (0.49, 0.00),
        (0.42, -0.22), (0.28, -0.40), (0.08, -0.47), (-0.14, -0.44),
        (-0.31, -0.31), (-0.42, -0.10), (-0.41, 0.14),
    ])
    sm = _smooth_closed_poly(pts, n_sub=2)
    sm[:, 0] = sm[:, 0] * sx + cx
    sm[:, 1] = sm[:, 1] * sy + cy
    return sm


def _draw_blob_cloud(ax, cx, cy, pts_xy, color, title="", scale=0.38):
    poly = _kidney_poly(cx, cy, sx=scale, sy=scale * 0.96)
    ax.add_patch(Polygon(poly, closed=True, facecolor="#A3A6A8", edgecolor="none", zorder=1))

    # Clip scatter points strictly inside the organic kidney contour
    if len(pts_xy) > 0:
        cand = np.column_stack([cx + pts_xy[:, 0] * scale, cy + pts_xy[:, 1] * scale])
        inside = MplPath(poly).contains_points(cand)
        if np.any(inside):
            ax.scatter(cand[inside, 0], cand[inside, 1],
                       s=2.2, color=color, alpha=0.86, edgecolors="none", zorder=2)

    if title:
        ax.text(cx, cy + scale * 0.56, title, fontsize=6.0, ha="center", va="bottom", color="#111111")


def _sample_region_cloud(rng, center, std, n=260, extra_scatter=None):
    pts = rng.normal(loc=center, scale=std, size=(n, 2))
    # Soft boundary clamping to look crisp like voxel projections
    if extra_scatter is not None:
        sc = rng.normal(loc=extra_scatter[0], scale=extra_scatter[1], size=(extra_scatter[2], 2))
        pts = np.vstack([pts, sc])
    # Keep mostly inside blob
    norm = np.sqrt((pts[:, 0] / 0.43) ** 2 + (pts[:, 1] / 0.45) ** 2)
    keep = norm < 1.03
    return pts[keep]


def _draw_panel_c(fig, colors):
    # Left grid of kidney cross-sections
    ax = fig.add_axes([0.335, 0.618, 0.245, 0.370])
    ax.set_xlim(0.0, 2.52)
    ax.set_ylim(0.0, 3.85)
    ax.set_aspect("equal")
    ax.axis("off")

    rng = np.random.default_rng(202)
    # Row labels on far left
    row_labels = [
        (3.40, "后外侧"),
        (2.60, "后中央"),
        (1.68, "前侧"),
        (0.62, "内侧"),
    ]
    for ry, rtxt in row_labels:
        ax.text(0.11, ry, rtxt, fontsize=6.3, rotation=90, ha="center", va="center", color="#111111")

    # Row 1: Posterior lateral — T08, S1 (red)
    p_t08 = _sample_region_cloud(rng, (-0.20, -0.05), (0.11, 0.14), 320, ((-0.12, 0.10), (0.08, 0.10), 90))
    _draw_blob_cloud(ax, 0.68, 3.38, p_t08, colors["s1"], "T08", scale=0.45)
    p_s1 = _sample_region_cloud(rng, (-0.18, -0.06), (0.11, 0.14), 300, ((0.06, 0.12), (0.16, 0.16), 95))
    _draw_blob_cloud(ax, 1.88, 3.38, p_s1, colors["s1"], "S1", scale=0.45)

    # Row 2: Posterior central — T01, T06, S2 (blue)
    p_t01 = _sample_region_cloud(rng, (-0.12, 0.04), (0.12, 0.16), 280)
    _draw_blob_cloud(ax, 0.68, 2.58, p_t01, colors["s2"], "T01", scale=0.45)
    p_t06 = _sample_region_cloud(rng, (-0.10, -0.02), (0.11, 0.15), 260)
    _draw_blob_cloud(ax, 1.28, 2.58, p_t06, colors["s2"], "T06", scale=0.45)
    p_s2 = _sample_region_cloud(rng, (-0.08, 0.01), (0.12, 0.15), 340, ((0.08, 0.08), (0.12, 0.12), 80))
    _draw_blob_cloud(ax, 1.88, 2.58, p_s2, colors["s2"], "S2", scale=0.45)

    # Row 3: Anterior — T07 (upper mid), T09, T10 (lower), S3 (right) (green)
    p_t07 = _sample_region_cloud(rng, (-0.15, -0.18), (0.12, 0.10), 260)
    _draw_blob_cloud(ax, 1.00, 1.92, p_t07, colors["s3"], "T07", scale=0.40)
    p_t09 = _sample_region_cloud(rng, (-0.06, -0.28), (0.15, 0.09), 260)
    _draw_blob_cloud(ax, 0.68, 1.38, p_t09, colors["s3"], "T09", scale=0.40)
    p_t10 = _sample_region_cloud(rng, (0.04, -0.25), (0.14, 0.10), 260)
    _draw_blob_cloud(ax, 1.28, 1.38, p_t10, colors["s3"], "T10", scale=0.40)
    p_s3 = _sample_region_cloud(rng, (-0.05, -0.24), (0.16, 0.12), 340, ((-0.15, 0.05), (0.10, 0.15), 60))
    _draw_blob_cloud(ax, 1.88, 1.66, p_s3, colors["s3"], "S3", scale=0.45)

    # Row 4: Medial — T02, T03, T04, T05, S4 (orange)
    p_t02 = _sample_region_cloud(rng, (-0.22, 0.08), (0.11, 0.16), 240)
    _draw_blob_cloud(ax, 0.68, 0.85, p_t02, colors["s4"], "T02", scale=0.39)
    p_t03 = _sample_region_cloud(rng, (-0.20, 0.04), (0.11, 0.15), 240)
    _draw_blob_cloud(ax, 1.28, 0.85, p_t03, colors["s4"], "T03", scale=0.39)
    p_t04 = _sample_region_cloud(rng, (-0.18, -0.14), (0.12, 0.13), 240)
    _draw_blob_cloud(ax, 0.68, 0.30, p_t04, colors["s4"], "T04", scale=0.39)
    p_t05 = _sample_region_cloud(rng, (-0.16, -0.16), (0.12, 0.12), 240)
    _draw_blob_cloud(ax, 1.28, 0.30, p_t05, colors["s4"], "T05", scale=0.39)
    p_s4 = _sample_region_cloud(rng, (-0.17, 0.0), (0.15, 0.23), 500, ((-0.12, -0.22), (0.14, 0.12), 140))
    _draw_blob_cloud(ax, 1.88, 0.56, p_s4, colors["s4"], "S4", scale=0.46)

    # Right column: 3 rich 3D-rendered-looking cluster visualizations
    # Top: T节点 (H_R)
    ax_r1 = fig.add_axes([0.578, 0.856, 0.155, 0.128])
    ax_r1.set_xlim(-1.08, 1.08)
    ax_r1.set_ylim(-0.82, 1.02)
    ax_r1.set_aspect("equal")
    ax_r1.axis("off")

    t_curve = np.linspace(0, 1, 20)
    # Draw shaded 3D lobe tufts for T节点 (H_R)
    tuft_specs = [
        ((-0.02, -0.25), 0.50, 0.44, colors["s3"], 2.0),   # Green bottom
        ((-0.34, 0.14), 0.44, 0.46, colors["s2"], 3.0),    # Blue mid-left
        ((-0.56, 0.22), 0.34, 0.38, colors["s1"], 4.0),    # Red far-left
        ((0.35, 0.16), 0.48, 0.50, colors["s4"], 2.5),     # Orange right
    ]
    for (tx, ty), tw, th, tcol, z in tuft_specs:
        # Sweeping fiber stems
        segs = []
        for _ in range(44):
            p0 = np.array([tx + rng.normal(0, tw * 0.24), ty + rng.normal(0, th * 0.24)])
            if tcol == colors["s4"]:
                p2 = np.array([rng.uniform(0.62, 1.04), rng.uniform(-0.35, 0.62)])
            elif tcol == colors["s2"]:
                p2 = np.array([rng.uniform(-0.34, 0.20), rng.uniform(0.45, 0.78)])
            elif tcol == colors["s1"]:
                p2 = np.array([rng.uniform(-0.76, -0.22), rng.uniform(0.46, 0.74)])
            else:
                p2 = np.array([rng.uniform(0.50, 1.00), rng.uniform(-0.72, 0.10)])
            p1 = (p0 + p2) * 0.5 + np.array([rng.normal(0, 0.08), rng.normal(0.06, 0.08)])
            segs.append(_bezier_quad(p0, p1, p2, t_curve))
        ax_r1.add_collection(LineCollection(segs, colors=tcol, linewidths=0.9, alpha=0.80, zorder=z - 0.5))

        # Cohesive volumetric 3D lobe body (smooth shaded core + surface bumps)
        ax_r1.add_patch(Ellipse((tx, ty), tw * 0.92, th * 0.92, facecolor=tcol,
                                edgecolor="none", alpha=0.90, zorder=z - 0.1))
        bx = tx + rng.normal(0, tw * 0.23, 280)
        by = ty + rng.normal(0, th * 0.23, 280)
        ax_r1.scatter(bx, by, s=22, color=tcol, alpha=0.92, edgecolors="none", zorder=z)
        ax_r1.scatter(tx + rng.normal(-0.07, tw * 0.14, 90),
                      ty + rng.normal(0.08, th * 0.14, 90),
                      s=12, color="#FFFFFF", alpha=0.14, edgecolors="none", zorder=z + 0.1)
        ax_r1.scatter(tx + rng.normal(0.08, tw * 0.16, 70),
                      ty + rng.normal(-0.09, th * 0.16, 70),
                      s=14, color="#1A1A1A", alpha=0.12, edgecolors="none", zorder=z + 0.05)

    ax_r1.text(0.05, 0.87, "T节点 (H_R)", fontsize=6.3, ha="center", va="bottom", color="#111111")
    # Small orientation arrow (右 / 前)
    ax_r1.annotate("", xy=(-0.86, 0.84), xytext=(-0.86, 0.58),
                   arrowprops=dict(arrowstyle="->", color="#222222", lw=0.75))
    ax_r1.annotate("", xy=(-0.60, 0.58), xytext=(-0.86, 0.58),
                   arrowprops=dict(arrowstyle="->", color="#222222", lw=0.75))
    ax_r1.text(-0.95, 0.78, "右", fontsize=5.2, ha="right", va="center")
    ax_r1.text(-0.73, 0.49, "前", fontsize=5.2, ha="center", va="top")

    # Middle: S簇 (H_R)
    ax_r2 = fig.add_axes([0.578, 0.740, 0.155, 0.114])
    ax_r2.set_xlim(-1.08, 1.08)
    ax_r2.set_ylim(-0.80, 1.00)
    ax_r2.set_aspect("equal")
    ax_r2.axis("off")

    s_tufts = [
        ((-0.02, -0.32), 0.50, 0.34, colors["s3"], 2.0),
        ((-0.34, 0.10), 0.42, 0.38, colors["s2"], 3.0),
        ((-0.58, 0.08), 0.36, 0.40, colors["s1"], 4.0),
        ((0.28, 0.06), 0.44, 0.40, colors["s4"], 2.5),
    ]
    for (tx, ty), tw, th, tcol, z in s_tufts:
        segs = []
        for _ in range(52):
            p0 = np.array([tx + rng.normal(0, tw * 0.23), ty + rng.normal(0, th * 0.20)])
            p2 = np.array([rng.uniform(0.32, 1.04), rng.uniform(0.40, 0.78)])
            if tcol == colors["s1"]:
                p2 = np.array([rng.uniform(-1.00, 0.12), rng.uniform(0.48, 0.78)])
            p1 = (p0 + p2) * 0.5 + np.array([rng.normal(-0.06, 0.10), rng.normal(0.16, 0.09)])
            segs.append(_bezier_quad(p0, p1, p2, t_curve))
        ax_r2.add_collection(LineCollection(segs, colors=tcol, linewidths=0.78, alpha=0.80, zorder=z - 0.5))

        ax_r2.add_patch(Ellipse((tx, ty), tw * 0.90, th * 0.90, facecolor=tcol,
                                edgecolor="none", alpha=0.90, zorder=z - 0.1))
        bx = tx + rng.normal(0, tw * 0.22, 260)
        by = ty + rng.normal(0, th * 0.20, 260)
        ax_r2.scatter(bx, by, s=20, color=tcol, alpha=0.92, edgecolors="none", zorder=z)
        ax_r2.scatter(tx + rng.normal(-0.06, tw * 0.14, 80),
                      ty + rng.normal(0.07, th * 0.14, 80),
                      s=10, color="#FFFFFF", alpha=0.14, edgecolors="none", zorder=z + 0.1)
        ax_r2.scatter(tx + rng.normal(0.07, tw * 0.15, 65),
                      ty + rng.normal(-0.08, th * 0.15, 65),
                      s=12, color="#1A1A1A", alpha=0.12, edgecolors="none", zorder=z + 0.05)

    ax_r2.text(0.05, 0.84, "S簇 (H_R)", fontsize=6.3, ha="center", va="bottom", color="#111111")

    # Bottom: S簇 (M_R) oval dome packed with crisscrossing colored arbors & dots
    ax_r3 = fig.add_axes([0.578, 0.616, 0.155, 0.122])
    ax_r3.set_xlim(-1.05, 1.05)
    ax_r3.set_ylim(-0.92, 0.90)
    ax_r3.set_aspect("equal")
    ax_r3.axis("off")

    ax_r3.add_patch(Ellipse((0.02, -0.05), 1.32, 1.56, angle=-6,
                            facecolor="#EBE9DF", edgecolor="#B5B2A8", linewidth=0.5, alpha=0.9, zorder=1))

    # Draw dense crisscrossing fiber web in 4 cluster colors
    cols_4 = [colors["s4"], colors["s3"], colors["s1"], colors["s2"]]
    for idx, col in enumerate(cols_4):
        segs = []
        pts_x, pts_y = [], []
        for _ in range(95):
            r = np.sqrt(rng.uniform(0.0, 0.96))
            th = rng.uniform(0, 2 * np.pi)
            px = 0.02 + 0.62 * r * np.cos(th)
            py = -0.05 + 0.72 * r * np.sin(th)
            pts_x.append(px)
            pts_y.append(py)
            # Converge upward-right neck
            p0 = np.array([px, py])
            p2 = np.array([0.82 + rng.normal(0, 0.04), 0.36 + rng.normal(0, 0.05)])
            p1 = np.array([px * 0.5 + 0.35 + rng.normal(0, 0.08),
                           py * 0.4 + 0.32 + rng.normal(0, 0.10)])
            segs.append(_bezier_quad(p0, p1, p2, t_curve))
        ax_r3.add_collection(LineCollection(segs, colors=col, linewidths=0.35, alpha=0.55, zorder=2 + idx * 0.1))
        ax_r3.scatter(pts_x, pts_y, s=3.6, color=col, alpha=0.88, edgecolors="#222222",
                      linewidths=0.12, zorder=3 + idx * 0.1)

    ax_r3.text(0.02, 0.80, "S簇 (M_R)", fontsize=6.4, ha="center", va="bottom", color="#111111")
    ax_r3.annotate("", xy=(-0.82, 0.60), xytext=(-0.82, 0.30),
                   arrowprops=dict(arrowstyle="->", color="#222222", lw=0.75))
    ax_r3.annotate("", xy=(-0.56, 0.30), xytext=(-0.82, 0.30),
                   arrowprops=dict(arrowstyle="->", color="#222222", lw=0.75))
    ax_r3.text(-0.92, 0.52, "后", fontsize=5.2, ha="right", va="center")
    ax_r3.text(-0.70, 0.19, "下", fontsize=5.2, ha="center", va="top")


def _draw_panel_d(fig, cmap_greens):
    # Top heatmap: 4 x 10
    ax1 = fig.add_axes([0.800, 0.892, 0.168, 0.080])
    mat_top = np.array([
        [0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.72, 0.01, 0.01],
        [0.58, 0.01, 0.01, 0.01, 0.01, 0.58, 0.01, 0.01, 0.01, 0.01],
        [0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.70, 0.01, 0.68, 0.68],
        [0.01, 0.62, 0.64, 0.64, 0.61, 0.01, 0.01, 0.01, 0.01, 0.01],
    ])
    im1 = ax1.imshow(mat_top, cmap=cmap_greens, vmin=0, vmax=0.78, aspect="auto", interpolation="nearest")
    ax1.set_yticks(np.arange(4))
    ax1.set_yticklabels(["S1_R", "S2_R", "S3_R", "S4_R"], fontsize=5.8)
    ax1.set_xticks(np.arange(10))
    ax1.set_xticklabels([f"T{i:02d}_R" for i in range(1, 11)], fontsize=5.3, rotation=90)
    ax1.tick_params(length=2, width=0.6, pad=1.5)
    for sp in ax1.spines.values():
        sp.set_linewidth(0.75)

    cax1 = fig.add_axes([0.972, 0.892, 0.009, 0.080])
    cb1 = fig.colorbar(im1, cax=cax1)
    cb1.set_ticks([0, 0.5])
    cb1.ax.tick_params(labelsize=5.4, length=2, width=0.5, pad=1.5)
    cb1.outline.set_linewidth(0.6)

    # Bottom heatmap: 10 x 10
    ax2 = fig.add_axes([0.800, 0.668, 0.168, 0.180])
    mat_bot = np.array([
        [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.68, 0.00, 0.00],  # S1_R
        [0.44, 0.00, 0.00, 0.00, 0.00, 0.46, 0.00, 0.00, 0.00, 0.00],  # S2a_R
        [0.24, 0.00, 0.00, 0.00, 0.00, 0.28, 0.00, 0.00, 0.00, 0.00],  # S2b_R
        [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.34, 0.00, 0.00, 0.00],  # S3a_R
        [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.32, 0.00, 0.00, 0.00],  # S3b_R
        [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.59, 0.58],  # S3c_R
        [0.00, 0.02, 0.57, 0.55, 0.02, 0.00, 0.00, 0.00, 0.00, 0.00],  # S4a_R
        [0.00, 0.44, 0.02, 0.01, 0.02, 0.00, 0.00, 0.00, 0.00, 0.00],  # S4b_R
        [0.00, 0.02, 0.05, 0.16, 0.37, 0.00, 0.00, 0.00, 0.00, 0.00],  # S4c_R
        [0.00, 0.01, 0.01, 0.02, 0.45, 0.00, 0.00, 0.00, 0.00, 0.00],  # S4d_R
    ])
    im2 = ax2.imshow(mat_bot, cmap=cmap_greens, vmin=0, vmax=0.72, aspect="auto", interpolation="nearest")
    ax2.set_yticks(np.arange(10))
    ax2.set_yticklabels(["S1_R", "S2a_R", "S2b_R", "S3a_R", "S3b_R",
                         "S3c_R", "S4a_R", "S4b_R", "S4c_R", "S4d_R"], fontsize=5.6)
    ax2.set_xticks(np.arange(10))
    ax2.set_xticklabels([f"T{i:02d}_R" for i in range(1, 11)], fontsize=5.3, rotation=90)
    ax2.tick_params(length=2, width=0.6, pad=1.5)
    for sp in ax2.spines.values():
        sp.set_linewidth(0.75)

    cax2 = fig.add_axes([0.972, 0.668, 0.009, 0.180])
    cb2 = fig.colorbar(im2, cax=cax2)
    cb2.set_ticks([0, 0.2, 0.4, 0.6])
    cb2.ax.tick_params(labelsize=5.4, length=2, width=0.5, pad=1.5)
    cb2.outline.set_linewidth(0.6)

    fig.text(0.748, 0.822, "上游源节点", fontsize=6.6, rotation=90, ha="center", va="center", color="#111111")
    fig.text(0.884, 0.614, "下游目标节点", fontsize=6.6, ha="center", va="center", color="#111111")


def _draw_panel_e(fig, colors):
    specs = [
        ("S1", colors["s1"], 124, 121, 220, (0.04, 0.96), (-0.01, 0.01), True),
        ("S2", colors["s2"], 50, 50, 115, (0.24, 0.92), (0.02, 0.03), False),
        ("S3", colors["s3"], 129, 145, 245, (0.02, 0.96), (0.01, -0.02), True),
        ("S4", colors["s4"], 138, 137, 240, (0.00, 0.98), (0.02, 0.00), True),
    ]
    w = 0.242
    x0 = 0.008
    for i, (name, col, nr, nl, n_fib, ysp, hoff, thick) in enumerate(specs):
        ax = fig.add_axes([x0 + i * (w + 0.005), 0.415, w, 0.156])
        ax.set_xlim(-1.05, 1.05)
        ax.set_ylim(-0.56, 0.62)
        ax.set_aspect("equal")
        ax.axis("off")

        _draw_soft_3d_chassis(ax, cx=0.0, cy=-0.05, sx=0.98, sy=0.95, alpha_base=0.60)
        rng = np.random.default_rng(300 + i)
        for side in (-1, 1):
            segs, dx, dy = _generate_s_fan(rng, side, n_fib, y_spread=ysp, hub_offset=hoff,
                                           sx=0.98, sy=0.95, cx=0.0, cy=-0.05, thick_fan=thick)
            lw = 0.36 if thick else 0.30
            ax.add_collection(LineCollection(segs, colors=col, linewidths=lw, alpha=0.52, zorder=3))
            ax.scatter(dx, dy, s=1.4, color=col, alpha=0.78, edgecolors="none", zorder=3.5)

        ax.text(0.0, 0.56, name, fontsize=6.6, ha="center", va="center", color="#111111")
        ax.text(-0.80, 0.33, f"$n_{{\\mathrm{{R}}}}={nr}$", fontsize=5.8, ha="center", va="center", color="#111111")
        ax.text(0.80, 0.33, f"$n_{{\\mathrm{{L}}}}={nl}$", fontsize=5.8, ha="center", va="center", color="#111111")

    # Small orientation arrow (右 / 下) cleanly above S1 n_R label
    ax_ori = fig.add_axes([0.032, 0.556, 0.032, 0.032])
    ax_ori.set_xlim(0, 1)
    ax_ori.set_ylim(0, 1)
    ax_ori.axis("off")
    ax_ori.annotate("", xy=(0.78, 0.72), xytext=(0.25, 0.72),
                    arrowprops=dict(arrowstyle="->", color="#222222", lw=0.7))
    ax_ori.annotate("", xy=(0.25, 0.22), xytext=(0.25, 0.72),
                    arrowprops=dict(arrowstyle="->", color="#222222", lw=0.7))
    ax_ori.text(0.16, 0.76, "右", fontsize=5.2, ha="right", va="bottom")
    ax_ori.text(0.32, 0.16, "下", fontsize=5.2, ha="left", va="top")


def _draw_panel_f(fig, colors):
    rng = np.random.default_rng(404)

    # Top scatter: joint embedding
    ax1 = fig.add_axes([0.012, 0.254, 0.162, 0.116])
    clusters_top = [
        ((0.72, 0.50), 0.018, 22, colors["s1"]),
        ((0.50, 0.87), 0.015, 16, colors["s2"]),
        ((0.08, 0.24), 0.016, 18, colors["s3"]),
        ((0.35, 0.28), 0.020, 20, colors["s3_light"]),
        ((0.88, 0.88), 0.017, 18, colors["s4"]),
        ((0.84, 0.30), 0.022, 22, colors["s4_light"]),
        ((0.89, 0.16), 0.018, 16, colors["s4"]),
        ((0.73, 0.45), 0.016, 12, colors["s1_light"]),
        ((0.86, 0.76), 0.015, 12, colors["s2_light"]),
    ]
    for (cx, cy), sd, n, col in clusters_top:
        ax1.scatter(rng.normal(cx, sd, n), rng.normal(cy, sd, n),
                    s=3.8, color=col, alpha=0.88, edgecolors="none")
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1)
    ax1.set_xticks([])
    ax1.set_yticks([])
    for sp in ax1.spines.values():
        sp.set_linewidth(0.75)

    # Embedded corner axis arrows cleanly INSIDE top-left corner of top box
    ax1.plot([0.13, 0.39], [0.91, 0.91], color="#222222", lw=0.75)
    ax1.plot([0.13, 0.13], [0.91, 0.59], color="#222222", lw=0.75)
    ax1.text(0.26, 0.87, "嵌入轴1", fontsize=4.9, ha="center", va="top")
    ax1.text(0.10, 0.75, "嵌入轴2", fontsize=4.9, rotation=90, ha="right", va="center")
    ax1.text(0.5, -0.09, "输入与中继联合嵌入", fontsize=5.9, ha="center", va="top", transform=ax1.transAxes)

    # Bottom scatter: input-only embedding
    ax2 = fig.add_axes([0.012, 0.068, 0.162, 0.150])
    clusters_bot = [
        ((0.72, 0.49), 0.018, 22, colors["s1"]),
        ((0.74, 0.68), 0.016, 16, colors["s2"]),
        ((0.16, 0.12), 0.016, 18, colors["s3"]),
        ((0.59, 0.34), 0.018, 20, colors["s3_light"]),
        ((0.70, 0.45), 0.022, 22, colors["s4"]),
        ((0.74, 0.48), 0.020, 18, colors["s4_light"]),
        ((0.68, 0.52), 0.016, 14, colors["s4"]),
        ((0.71, 0.46), 0.014, 12, colors["s2_light"]),
    ]
    for (cx, cy), sd, n, col in clusters_bot:
        ax2.scatter(rng.normal(cx, sd, n), rng.normal(cy, sd, n),
                    s=3.5, color=col, alpha=0.88, edgecolors="none")
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.set_xticks([])
    ax2.set_yticks([])
    for sp in ax2.spines.values():
        sp.set_linewidth(0.75)
    ax2.text(0.5, -0.07, "仅输入域特征嵌入", fontsize=5.9, ha="center", va="top", transform=ax2.transAxes)

    # Legend below
    ax_leg = fig.add_axes([0.008, 0.008, 0.172, 0.045])
    ax_leg.axis("off")
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=colors["s1"], markersize=4.8, label="S1"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=colors["s2"], markersize=4.8, label="S2a/b"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=colors["s3"], markersize=4.8, label="S3a/b/c"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=colors["s4"], markersize=4.8, label="S4a/b/c/d"),
    ]
    ax_leg.legend(handles=handles, loc="center", ncol=2, frameon=False,
                  fontsize=5.8, handletextpad=0.35, columnspacing=0.9, labelspacing=0.3)


def _draw_subtree_binary(ax, x_coords, y_base, y_top, color, rng, lw=0.9):
    """Draw a clean binary dendrogram spanning x_coords and return root (rx, y_top)."""
    n = len(x_coords)
    if n == 1:
        ax.plot([x_coords[0], x_coords[0]], [y_base, y_top], color=color, lw=lw, solid_capstyle="butt")
        return x_coords[0], y_top

    nodes = [(float(x), y_base) for x in x_coords]
    # Agglomeratively pair adjacent nodes with natural-looking heights
    step = 0
    while len(nodes) > 1:
        idx = int(rng.integers(0, len(nodes) - 1))
        x1, y1 = nodes[idx]
        x2, y2 = nodes[idx + 1]
        step += 1
        frac = min(1.0, (step / max(1, n - 1)) ** 0.72)
        h = max(y1, y2) + (y_top - max(y1, y2)) * (0.28 + 0.55 * frac) if len(nodes) > 2 else y_top
        ax.plot([x1, x1, x2, x2], [y1, h, h, y2], color=color, lw=lw, solid_capstyle="butt")
        nodes[idx:idx + 2] = [(0.5 * (x1 + x2), h)]
    return nodes[0]


def _draw_panel_g(fig, colors, cmap_red, cmap_teal):
    # 10 blocks totaling 67 columns
    blocks = [
        ("4a", 10, "s4"),
        ("4c", 6,  "s4"),
        ("4d", 5,  "s4"),
        ("4b", 4,  "s4"),
        ("3a", 5,  "s1"),
        ("3c", 9,  "s1"),
        ("3b", 7,  "s1"),
        ("1",  13, "s2"),
        ("2a", 4,  "s3"),
        ("2b", 4,  "s3"),
    ]
    total_cols = sum(b[1] for b in blocks)
    gap_units = 0.55
    total_w = total_cols + (len(blocks) - 1) * gap_units

    x_left = 0.246
    plot_w = 0.690
    scale_x = plot_w / total_w

    # Compute exact block x-ranges
    block_pos = []
    cur = 0.0
    for lbl, ncols, gkey in blocks:
        block_pos.append((lbl, ncols, gkey, cur, cur + ncols))
        cur += ncols + gap_units

    # Row labels
    top_rows = ["T08", "T07", "T02", "T05", "T10", "T09", "T03", "T04", "T06", "T01"]
    bot_rows = [
        "F15", "C02", "K17", "C01", "K06", "K16", "K15", "S1", "K07", "K23",
        "S3b", "M01", "K12", "E01a", "K04", "R07", "K18", "K42", "K14", "B01c",
        "R07b", "M02", "S3c", "K25", "B08a", "B13", "T31", "A19b", "B12", "M03", "B02b"
    ]

    rng = np.random.default_rng(505)

    # Generate realistic upper matrix (10 x ncols) and lower matrix (31 x ncols) per block
    top_mats = []
    bot_mats = []
    for lbl, ncols, gkey in blocks:
        mt = np.abs(rng.normal(0.5, 0.9, (len(top_rows), ncols)))
        mt = np.clip(mt, 0, 4.0)
        if lbl == "4a":
            mt[6, :] = rng.uniform(14, 30, ncols)  # T03
            mt[7, :] = rng.uniform(1, 5, ncols)    # T04
        elif lbl == "4c":
            mt[3, :] = rng.uniform(10, 22, ncols)  # T05
            mt[7, :] = rng.uniform(1, 4, ncols)    # T04
        elif lbl == "4d":
            mt[3, :] = rng.uniform(18, 34, ncols)  # T05
            mt[2, :] = rng.uniform(0, 6, ncols)    # T02
        elif lbl == "4b":
            mt[2, :] = rng.uniform(34, 50, ncols)  # T02
            mt[3, :] = rng.uniform(2, 8, ncols)    # T05
        elif lbl == "3a":
            mt[1, :] = rng.uniform(18, 32, ncols)  # T07
        elif lbl == "3c":
            half = ncols // 2
            mt[5, :half] = rng.uniform(18, 32, half)          # T09
            mt[4, half:] = rng.uniform(18, 32, ncols - half)  # T10
        elif lbl == "3b":
            mt[1, :] = rng.uniform(14, 30, ncols)  # T07
            mt[0, :] = rng.uniform(1, 6, ncols)    # T08
        elif lbl == "1":
            mt[0, :] = rng.uniform(42, 52, ncols)  # T08
        elif lbl == "2a":
            mt[8, :] = rng.uniform(20, 38, ncols)  # T06
            mt[9, :] = rng.uniform(6, 16, ncols)   # T01
        elif lbl == "2b":
            mt[8, :] = rng.uniform(18, 32, ncols)  # T06
            mt[9, :] = rng.uniform(18, 34, ncols)  # T01
        top_mats.append(mt)

        mb = np.abs(rng.normal(0.6, 1.0, (len(bot_rows), ncols)))
        mb = np.clip(mb, 0, 5.0)
        # Shared strong top channel F15 across all clusters
        mb[0, :] = rng.uniform(44, 59, ncols)
        if lbl in ("4a", "4c", "4d", "4b"):
            mb[1, :] = rng.uniform(8, 22, ncols)
            mb[2, :] = rng.uniform(3, 12, ncols)
            mb[4:7, :] = rng.uniform(4, 15, (3, ncols))
            mb[15, :] = rng.uniform(12, 26, ncols)  # R07
            mb[16, :] = rng.uniform(3, 11, ncols)
            mb[18, :] = rng.uniform(4, 14, ncols)
            mb[23, :] = rng.uniform(5, 16, ncols)
            if lbl == "4a":
                mb[7, :] = rng.uniform(4, 14, ncols)
                mb[12, :] = rng.uniform(6, 16, ncols)
        elif lbl in ("3a", "3c", "3b"):
            mb[1, :] = rng.uniform(6, 20, ncols)
            mb[4:6, :] = rng.uniform(5, 17, (2, ncols))
            mb[8:10, :] = rng.uniform(4, 14, (2, ncols))
            mb[15, :] = rng.uniform(10, 25, ncols)  # R07
            mb[19, :] = rng.uniform(3, 12, ncols)
            if lbl == "3c":
                mb[22, :] = rng.uniform(6, 18, ncols)
            if lbl == "3b":
                mb[10, :] = rng.uniform(5, 14, ncols)
        elif lbl == "1":
            mb[1, :] = rng.uniform(18, 36, ncols)
            mb[4:9, :] = rng.uniform(6, 18, (5, ncols))
            mb[12, :] = rng.uniform(5, 14, ncols)
            mb[13, :] = rng.uniform(4, 12, ncols)
            mb[15, :] = rng.uniform(10, 24, ncols)
            mb[20, :] = rng.uniform(3, 10, ncols)
        elif lbl in ("2a", "2b"):
            mb[1, :] = rng.uniform(8, 22, ncols)
            mb[4, :] = rng.uniform(5, 16, ncols)
            mb[8, :] = rng.uniform(5, 15, ncols)
            mb[15, :] = rng.uniform(10, 22, ncols)
            mb[23, :] = rng.uniform(6, 18, ncols)
            mb[26, :] = rng.uniform(3, 10, ncols)
        bot_mats.append(mb)

    # Dendrogram axis above the heatmaps
    ax_d = fig.add_axes([x_left, 0.340, plot_w, 0.052])
    ax_d.set_xlim(0, total_w)
    ax_d.set_ylim(0, 1.08)
    ax_d.axis("off")

    roots = {}
    for lbl, ncols, gkey, xs, xe in block_pos:
        cols_x = np.linspace(xs + 0.5, xe - 0.5, ncols)
        if lbl in ("4a", "4c", "4d", "4b"):
            h_top = {"4a": 0.48, "4c": 0.42, "4d": 0.46, "4b": 0.44}[lbl]
        elif lbl in ("3a", "3c", "3b"):
            h_top = {"3a": 0.46, "3c": 0.48, "3b": 0.43}[lbl]
        elif lbl == "1":
            h_top = 0.52
        else:
            h_top = 0.44
        roots[lbl] = _draw_subtree_binary(ax_d, cols_x, 0.0, h_top, colors[gkey], rng, lw=1.0)

    def _join(r1, r2, h, color):
        ax_d.plot([r1[0], r1[0], r2[0], r2[0]], [r1[1], h, h, r2[1]],
                  color=color, lw=1.05, solid_capstyle="butt")
        return (0.5 * (r1[0] + r2[0]), h)

    # Group internal linkages
    r_4cd = _join(roots["4c"], roots["4d"], 0.62, colors["s4"])
    r_4cdb = _join(r_4cd, roots["4b"], 0.72, colors["s4"])
    r_4 = _join(roots["4a"], r_4cdb, 0.80, "#111111")

    r_3cb = _join(roots["3c"], roots["3b"], 0.64, colors["s1"])
    r_3 = _join(roots["3a"], r_3cb, 0.78, colors["s1"])

    r_2 = _join(roots["2a"], roots["2b"], 0.68, colors["s3"])
    r_12 = _join(roots["1"], r_2, 0.90, "#111111")
    r_312 = _join(r_3, r_12, 0.95, "#111111")
    _join(r_4, r_312, 1.02, "#111111")

    # Draw upper & lower heatmap blocks
    y_top_hm, h_top_hm = 0.258, 0.078
    y_bot_hm, h_bot_hm = 0.032, 0.219

    last_im_top = None
    last_im_bot = None
    for idx, (lbl, ncols, gkey, xs, xe) in enumerate(block_pos):
        ax_x = x_left + xs * scale_x
        ax_w = ncols * scale_x

        axt = fig.add_axes([ax_x, y_top_hm, ax_w, h_top_hm])
        last_im_top = axt.imshow(top_mats[idx], cmap=cmap_red, vmin=0, vmax=52,
                                 aspect="auto", interpolation="nearest")
        axt.set_xticks([])
        if idx == 0:
            axt.set_yticks(np.arange(len(top_rows)))
            axt.set_yticklabels(top_rows, fontsize=5.0)
            axt.tick_params(axis="y", length=0, pad=2.0)
        else:
            axt.set_yticks([])
        for sp in axt.spines.values():
            sp.set_linewidth(0.7)

        axb = fig.add_axes([ax_x, y_bot_hm, ax_w, h_bot_hm])
        last_im_bot = axb.imshow(bot_mats[idx], cmap=cmap_teal, vmin=0, vmax=60,
                                 aspect="auto", interpolation="nearest")
        axb.set_xticks(np.arange(ncols))
        axb.set_xticklabels([lbl] * ncols, fontsize=4.6, rotation=90)
        axb.tick_params(axis="x", length=0, pad=1.5)
        if idx == 0:
            axb.set_yticks(np.arange(len(bot_rows)))
            axb.set_yticklabels(bot_rows, fontsize=4.7)
            axb.tick_params(axis="y", length=0, pad=2.0)
        else:
            axb.set_yticks([])
        for sp in axb.spines.values():
            sp.set_linewidth(0.7)

    # Colorbars on right
    cax_t = fig.add_axes([0.946, y_top_hm, 0.009, h_top_hm])
    cb_t = fig.colorbar(last_im_top, cax=cax_t)
    cb_t.set_ticks([0, 10, 20, 30, 40, 50])
    cb_t.ax.tick_params(labelsize=5.2, length=1.8, width=0.5, pad=1.5)
    cb_t.outline.set_linewidth(0.6)
    fig.text(0.985, y_top_hm + h_top_hm / 2, "中继输出 (%)", fontsize=6.0,
             rotation=90, ha="center", va="center", color="#111111")

    cax_b = fig.add_axes([0.946, y_bot_hm + 0.045, 0.009, 0.095])
    cb_b = fig.colorbar(last_im_bot, cax=cax_b)
    cb_b.set_ticks([0, 20, 40, 60])
    cb_b.ax.tick_params(labelsize=5.2, length=1.8, width=0.5, pad=1.5)
    cb_b.outline.set_linewidth(0.6)
    fig.text(0.985, y_bot_hm + 0.092, "输入权重 (%)", fontsize=6.0,
             rotation=90, ha="center", va="center", color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, cmap_greens, cmap_red, cmap_teal = _resolve_colors_and_cmaps()

    # Exact target aspect ratio 2126 / 2103 = 1.01094
    fig = plt.figure(figsize=(10.11, 10.00), facecolor="#FFFFFF")

    # Tiny near-invisible corner anchors to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.001, 0.999], [0.001, 0.999], s=0.1, color="#FFFFFE", edgecolors="none")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)
    _draw_panel_d(fig, cmap_greens)
    _draw_panel_e(fig, colors)
    _draw_panel_f(fig, colors)
    _draw_panel_g(fig, colors, cmap_red, cmap_teal)

    # Nature-style bold lowercase panel labels
    panel_tags = [
        (0.007, 0.988, "a"),
        (0.007, 0.793, "b"),
        (0.335, 0.988, "c"),
        (0.742, 0.988, "d"),
        (0.007, 0.596, "e"),
        (0.007, 0.398, "f"),
        (0.194, 0.398, "g"),
    ]
    for px, py, tag in panel_tags:
        fig.text(px, py, tag, fontsize=11.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
