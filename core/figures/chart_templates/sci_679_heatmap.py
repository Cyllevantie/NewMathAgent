# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle
from scipy.interpolate import PchipInterpolator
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


def _blend(c1, c2, t):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _shade_hex(hex_c, factor):
    r, g, b = to_rgb(hex_c)
    if factor >= 1.0:
        t = min(factor - 1.0, 1.0)
        return (r + (1.0 - r) * t, g + (1.0 - g) * t, b + (1.0 - b) * t)
    return (max(r * factor, 0.0), max(g * factor, 0.0), max(b * factor, 0.0))


def _resolve_theme():
    """Return colors matching reference by default, or recolored via env overrides."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env)

    if is_recolor:
        pal = get_palette("auto")
        c0 = pal[0]
        c1 = pal[1 % len(pal)]
        c2 = pal[2 % len(pal)]
        c3 = pal[3 % len(pal)]
        sphere_base = c0
        arrow_base = c1
        star_x_col = c0
        star_l_col = c2
        x110_col = _blend(c0, "#FFFFFF", 0.35)
        bg_h = _blend(c3, "#F2F2F2", 0.80)
        gamma_col = _blend(c3, "#B8B8B8", 0.60)
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = LinearSegmentedColormap.from_list(
                "recolor_msrd",
                ["#FFFFFF", _blend(c2, "#FFFFFF", 0.45), c1, _shade_hex(c1, 0.45), "#161018"],
                N=256,
            )
    else:
        sphere_base = "#3040E0"
        arrow_base = "#EB0505"
        star_x_col = "#0A7BFF"
        star_l_col = "#05EA1A"
        x110_col = "#A2D5EE"
        bg_h = "#EAEAEA"
        gamma_col = "#C0C0C0"
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = LinearSegmentedColormap.from_list(
                "msrd_ref",
                [
                    (0.00, "#FFFFFF"),
                    (0.12, "#FFFCE0"),
                    (0.28, "#FFF215"),
                    (0.46, "#FF9A05"),
                    (0.65, "#DB221D"),
                    (0.83, "#780A08"),
                    (1.00, "#0D0404"),
                ],
                N=256,
            )

    return {
        "sphere": sphere_base,
        "arrow": arrow_base,
        "star_x": star_x_col,
        "star_l": star_l_col,
        "x110": x110_col,
        "bg_h": bg_h,
        "gamma": gamma_col,
        "cmap": cmap,
        "is_recolor": is_recolor,
    }


def _project(pt3, cam_dist=4.2, center=(0.50, 0.50, 0.50), az=0.055, el=-0.035):
    """Gentle perspective projection viewing along y (front=y>0, back=y<0), x right, z up."""
    x, y, z = pt3[0] - center[0], pt3[1] - center[1], pt3[2] - center[2]
    # Rotate slightly around z (azimuth) and x (elevation)
    ca, sa = np.cos(az), np.sin(az)
    xr = ca * x + sa * y
    yr = -sa * x + ca * y
    ce, se = np.cos(el), np.sin(el)
    y2 = ce * yr - se * z
    z2 = se * yr + ce * z
    # Scale for slight perspective (front y2>0 larger)
    scale = cam_dist / (cam_dist - y2)
    return xr * scale, z2 * scale, y2


def _build_lattice_data(mode="X_LA"):
    """Build orthorhombic [001]x[-110]x[110] lattice unit cell atoms, bonds, and arrows."""
    # Normalized box dimensions matching reference silhouette
    Lx, Ly, Lz = 1.00, 0.62, 0.76
    # Map (nx, ny, nz) in [0,1]^3 to box coords centered at (0.5, 0.5, 0.5)
    def p(nx, ny, nz):
        return (nx * Lx, ny * Ly, nz * Lz)

    # 14 lattice nodes arranged in two mirrored front/back planes + bridging atoms
    # Matches exact silhouette & connectivity of reference panels f and g
    atoms = [
        # Left corners (front y=1, back y=0)
        p(0.00, 0.00, 1.00),  # 0: top-left back
        p(0.00, 1.00, 1.00),  # 1: top-left front
        p(0.00, 0.00, 0.00),  # 2: bot-left back
        p(0.00, 1.00, 0.00),  # 3: bot-left front
        # Left-inner bridge atoms (x=0.22)
        p(0.22, 0.50, 1.00),  # 4: top-left mid
        p(0.22, 0.50, 0.00),  # 5: bot-left mid
        # Right corners (front y=1, back y=0)
        p(1.00, 0.00, 1.00),  # 6: top-right back
        p(1.00, 1.00, 1.00),  # 7: top-right front
        p(1.00, 0.00, 0.00),  # 8: bot-right back
        p(1.00, 1.00, 0.00),  # 9: bot-right front
        # Center layer atoms (z=0.50)
        p(0.46, 0.00, 0.50),  # 10: center-left back
        p(0.46, 1.00, 0.50),  # 11: center-left front
        p(0.70, 0.00, 0.50),  # 12: center-right back
        p(0.70, 1.00, 0.50),  # 13: center-right front
    ]

    # Bonds (exact tetrahedral-style symmetric X + bridge connectivity)
    bonds = [
        # Top-left bridge
        (0, 4), (1, 4),
        # Bottom-left bridge
        (2, 5), (3, 5),
        # Left big V-arms to center-left
        (0, 10), (1, 11),
        (2, 10), (3, 11),
        (4, 10), (4, 11),
        (5, 10), (5, 11),
        # Center horizontal bridge rods
        (10, 12), (11, 13),
        (10, 13), (11, 12),
        # Right big V-arms from center-right to right corners
        (12, 6), (13, 7),
        (12, 8), (13, 9),
    ]

    # Keep clean subset matching the uncluttered double-X geometry
    bonds = [
        (0, 4), (1, 4),
        (2, 5), (3, 5),
        (4, 10), (1, 11),
        (5, 10), (3, 11),
        (10, 12), (11, 13),
        (12, 6), (13, 7),
        (12, 8), (13, 9),
    ]

    if mode == "X_LA":
        # X-point LA (~12.0 THz): outer layers move +x, middle layer moves -x
        vecs = [
            (+0.18, 0.0, 0.0), (+0.18, 0.0, 0.0),
            (+0.18, 0.0, 0.0), (+0.18, 0.0, 0.0),
            (+0.16, 0.0, 0.0), (+0.16, 0.0, 0.0),
            (+0.18, 0.0, 0.0), (+0.18, 0.0, 0.0),
            (+0.18, 0.0, 0.0), (+0.18, 0.0, 0.0),
            (-0.18, 0.0, 0.0), (-0.18, 0.0, 0.0),
            (-0.15, 0.0, 0.0), (-0.15, 0.0, 0.0),
        ]
    else:
        # L-point TA (~3.02 THz): alternating opposite displacements along +/-x
        vecs = [
            (-0.20, 0.0, 0.0), (+0.18, 0.0, 0.0),
            (-0.20, 0.0, 0.0), (+0.18, 0.0, 0.0),
            (+0.19, 0.0, 0.0), (+0.19, 0.0, 0.0),
            (-0.18, 0.0, 0.0), (+0.19, 0.0, 0.0),
            (-0.18, 0.0, 0.0), (+0.19, 0.0, 0.0),
            (-0.19, 0.0, 0.0), (+0.18, 0.0, 0.0),
            (-0.18, 0.0, 0.0), (+0.19, 0.0, 0.0),
        ]

    box_corners = [
        p(0, 0, 0), p(1, 0, 0), p(1, 0, 1), p(0, 0, 1),  # back face
        p(0, 1, 0), p(1, 1, 0), p(1, 1, 1), p(0, 1, 1),  # front face
    ]
    box_edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    return atoms, bonds, vecs, box_corners, box_edges, (Lx * 0.5, Ly * 0.5, Lz * 0.5)


def _draw_shaded_sphere(ax, cx, cy, r, base_color, zord):
    """Draw a crisp 3D-shaded glossy sphere using layered concentric patches."""
    dark_col = _shade_hex(base_color, 0.36)
    mid_col = base_color
    light_col = _shade_hex(base_color, 1.38)
    spec_col = _shade_hex(base_color, 1.72)

    # Subtle outer dark rim
    ax.add_patch(Circle((cx, cy), r, facecolor=dark_col, edgecolor=_shade_hex(base_color, 0.28),
                        linewidth=0.45, zorder=zord))
    # Main lit body offset toward upper-left light
    layers = [
        (0.90, -0.06, +0.06, _blend(dark_col, mid_col, 0.55)),
        (0.76, -0.11, +0.12, mid_col),
        (0.56, -0.18, +0.20, _blend(mid_col, light_col, 0.55)),
        (0.36, -0.25, +0.27, light_col),
        (0.18, -0.30, +0.33, spec_col),
    ]
    for frac, ox, oy, col in layers:
        ax.add_patch(Circle((cx + ox * r, cy + oy * r), r * frac,
                            facecolor=col, edgecolor="none", zorder=zord + 0.001))


def _draw_cylinder_bond(ax, p1, p2, width, zord):
    """Draw a 3D cylindrical metallic-gray rod connecting p1 to p2."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = np.hypot(dx, dy)
    if length < 1e-6:
        return
    nx, ny = -dy / length, dx / length
    hw = width * 0.5
    # Dark border silhouette
    poly_dark = Polygon(
        [(x1 - nx * hw, y1 - ny * hw), (x2 - nx * hw, y2 - ny * hw),
         (x2 + nx * hw, y2 + ny * hw), (x1 + nx * hw, y1 + ny * hw)],
        closed=True, facecolor="#5D5D62", edgecolor="#48484D", linewidth=0.35, zorder=zord,
    )
    ax.add_patch(poly_dark)
    # Main body
    hw2 = hw * 0.72
    poly_mid = Polygon(
        [(x1 - nx * hw2, y1 - ny * hw2), (x2 - nx * hw2, y2 - ny * hw2),
         (x2 + nx * hw2, y2 + ny * hw2), (x1 + nx * hw2, y1 + ny * hw2)],
        closed=True, facecolor="#98989D", edgecolor="none", zorder=zord + 0.001,
    )
    ax.add_patch(poly_mid)
    # Highlight streak shifted slightly toward upper side
    off = hw * 0.24 * (1.0 if ny >= 0 else -1.0)
    hw3 = hw * 0.28
    poly_hi = Polygon(
        [(x1 + nx * (off - hw3), y1 + ny * (off - hw3)),
         (x2 + nx * (off - hw3), y2 + ny * (off - hw3)),
         (x2 + nx * (off + hw3), y2 + ny * (off + hw3)),
         (x1 + nx * (off + hw3), y1 + ny * (off + hw3))],
        closed=True, facecolor="#C8C8CC", edgecolor="none", zorder=zord + 0.002,
    )
    ax.add_patch(poly_hi)


def _draw_3d_arrow(ax, p_start, p_tip, base_color, zord, shaft_w=0.032, head_w=0.088, head_len=0.095):
    """Draw a 3D-shaded solid arrow (cylindrical shaft + faceted conical head)."""
    x1, y1 = p_start
    x2, y2 = p_tip
    dx, dy = x2 - x1, y2 - y1
    length = np.hypot(dx, dy)
    if length < 1e-6:
        return
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    # Make sure normal points roughly up (+y) for consistent top-lit shading
    if ny < 0:
        nx, ny = -nx, -ny

    hl = min(head_len, length * 0.62)
    bx, by = x2 - ux * hl, y2 - uy * hl

    dark_col = _shade_hex(base_color, 0.62)
    mid_col = base_color
    light_col = _shade_hex(base_color, 1.25)

    # Shaft (bottom dark, middle base, top light)
    hsw = shaft_w * 0.5
    shaft_all = Polygon(
        [(x1 - nx * hsw, y1 - ny * hsw), (bx - nx * hsw, by - ny * hsw),
         (bx + nx * hsw, by + ny * hsw), (x1 + nx * hsw, y1 + ny * hsw)],
        closed=True, facecolor=dark_col, edgecolor=_shade_hex(base_color, 0.45),
        linewidth=0.35, zorder=zord,
    )
    ax.add_patch(shaft_all)
    shaft_hi = Polygon(
        [(x1 - nx * hsw * 0.15, y1 - ny * hsw * 0.15), (bx - nx * hsw * 0.15, by - ny * hsw * 0.15),
         (bx + nx * hsw * 0.85, by + ny * hsw * 0.85), (x1 + nx * hsw * 0.85, y1 + ny * hsw * 0.85)],
        closed=True, facecolor=light_col, edgecolor="none", zorder=zord + 0.001,
    )
    ax.add_patch(shaft_hi)

    # Conical arrowhead (split lower shadow / upper lit facet)
    hhw = head_w * 0.5
    head_lo = Polygon(
        [(bx, by), (bx - nx * hhw, by - ny * hhw), (x2, y2)],
        closed=True, facecolor=dark_col, edgecolor=_shade_hex(base_color, 0.45),
        linewidth=0.35, zorder=zord + 0.002,
    )
    head_hi = Polygon(
        [(bx, by), (bx + nx * hhw, by + ny * hhw), (x2, y2)],
        closed=True, facecolor=mid_col, edgecolor=_shade_hex(base_color, 0.45),
        linewidth=0.35, zorder=zord + 0.003,
    )
    head_spec = Polygon(
        [(bx + nx * hhw * 0.15, by + ny * hhw * 0.15),
         (bx + nx * hhw * 0.72, by + ny * hhw * 0.72),
         (x2, y2)],
        closed=True, facecolor=light_col, edgecolor="none", zorder=zord + 0.004,
    )
    ax.add_patch(head_lo)
    ax.add_patch(head_hi)
    ax.add_patch(head_spec)


def _render_lattice_panel(ax, mode, theme):
    atoms, bonds, vecs, box_corners, box_edges, center = _build_lattice_data(mode)
    ax.set_xlim(-0.80, 0.80)
    ax.set_ylim(-0.50, 0.50)
    ax.set_aspect("equal")
    ax.axis("off")

    az, el = 0.032, -0.025
    proj_c = [_project(c, center=center, az=az, el=el) for c in box_corners]
    proj_a = [_project(a, center=center, az=az, el=el) for a in atoms]

    # Collect depth-sorted draw commands
    draw_ops = []

    # Wireframe box edges (subtle gray/dotted on back vertical edge)
    for i, (u, v) in enumerate(box_edges):
        pu, pv = proj_c[u], proj_c[v]
        depth = 0.5 * (pu[2] + pv[2]) - 0.08
        is_back_left = (u, v) in ((0, 3), (3, 0))
        ls = ":" if is_back_left else "-"
        col = "#A2A2A6" if depth < 0 else "#86868B"
        lw = 0.70 if ls == ":" else 0.85
        draw_ops.append((depth, "box", (pu[:2], pv[:2], col, lw, ls)))

    # Cylindrical bonds (chunky metallic gray rods matching reference)
    for u, v in bonds:
        pu, pv = proj_a[u], proj_a[v]
        depth = 0.5 * (pu[2] + pv[2])
        draw_ops.append((depth, "bond", (pu[:2], pv[:2], 0.040)))

    # Atoms + attached vibration arrows
    for idx, (a, vec) in enumerate(zip(atoms, vecs)):
        pa = proj_a[idx]
        tip3 = (a[0] + vec[0], a[1] + vec[1], a[2] + vec[2])
        pt = _project(tip3, center=center, az=az, el=el)
        # Radius scales slightly with depth (chunky VESTA-style spheres)
        r = 0.068 * (1.0 + 0.14 * pa[2])
        draw_ops.append((pa[2], "atom", (pa[:2], r)))
        dx = pt[0] - pa[0]
        dy = pt[1] - pa[1]
        dlen = np.hypot(dx, dy)
        if dlen > 1e-6:
            ux, uy = dx / dlen, dy / dlen
            start2 = (pa[0] + ux * r * 0.42, pa[1] + uy * r * 0.42)
            tip2 = (pa[0] + ux * (r * 0.48 + dlen * 0.90), pa[1] + uy * (r * 0.48 + dlen * 0.90))
            draw_ops.append((pa[2] + 0.015, "arrow", (start2, tip2, r)))

    draw_ops.sort(key=lambda item: item[0])
    for step, (depth, kind, payload) in enumerate(draw_ops):
        zord = 1.0 + step * 0.02
        if kind == "box":
            p1, p2, col, lw, ls = payload
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=col, linewidth=lw, linestyle=ls, zorder=zord)
        elif kind == "bond":
            p1, p2, bw = payload
            _draw_cylinder_bond(ax, p1, p2, bw, zord)
        elif kind == "atom":
            (cx, cy), r = payload
            _draw_shaded_sphere(ax, cx, cy, r, theme["sphere"], zord)
        elif kind == "arrow":
            start2, tip2, r = payload
            sc = r / 0.068
            _draw_3d_arrow(
                ax, start2, tip2, theme["arrow"], zord,
                shaft_w=0.044 * sc, head_w=0.118 * sc, head_len=0.115 * sc,
            )


def _draw_coord_triad(ax):
    """Draw the crystallographic axes triad near bottom-right of panel g."""
    ax.set_xlim(-0.22, 1.08)
    ax.set_ylim(-0.78, 0.45)
    ax.set_aspect("equal")
    ax.axis("off")

    # Right arrow x [001]
    ax.annotate(
        "", xy=(0.56, 0.0), xytext=(0.08, 0.0),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11, shrinkA=0, shrinkB=0),
        zorder=3,
    )
    ax.text(0.60, -0.04, "$x$ [001]", fontsize=9.8, ha="left", va="top", color="#111111")

    # Down arrow z [110]
    ax.annotate(
        "", xy=(0.0, -0.50), xytext=(0.0, -0.08),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11, shrinkA=0, shrinkB=0),
        zorder=3,
    )
    ax.text(0.0, -0.56, "$z$ [110]", fontsize=9.8, ha="center", va="top", color="#111111")

    # Out-of-page circle-dot y [-1 1 0]
    ax.add_patch(Circle((0.0, 0.0), 0.115, facecolor="#FFFFFF", edgecolor="#111111", linewidth=1.25, zorder=4))
    ax.add_patch(Circle((0.0, 0.0), 0.028, facecolor="#111111", edgecolor="none", zorder=5))
    ax.text(0.0, 0.17, r"$y$ [$\bar{1}$10]", fontsize=9.8, ha="center", va="bottom", color="#111111")


def _colored_line(ax, x, y, vals, cmap, lw=3.8, zorder=5):
    pts = np.column_stack([x, y]).reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    lc = LineCollection(segs, cmap=cmap, norm=plt.Normalize(0.0, 1.0), linewidth=lw,
                        capstyle="round", joinstyle="round", zorder=zorder)
    lc.set_array(0.5 * (vals[:-1] + vals[1:]))
    ax.add_collection(lc)


def _dispersion_curves():
    """Smooth high-fidelity diamond-cubic phonon dispersion along X -> (X110) -> Gamma -> L."""
    x_x110 = 0.270
    x_gam = 0.536

    # Left half: X (0.0) -> Gamma (0.536)
    xl = np.linspace(0.0, x_gam, 360)
    # Right half: Gamma (0.536) -> L (1.0)
    xr = np.linspace(x_gam, 1.0, 300)
    v = (xr - x_gam) / (1.0 - x_gam)

    def _pchip(xs, ys, xnew):
        return PchipInterpolator(xs, ys)(xnew)

    # Exact digitized shapes matching reference panel h
    ta_l = _pchip([0.000, 0.085, 0.185, 0.270, 0.340, 0.430, x_gam],
                  [3.90, 4.16, 4.35, 4.10, 3.55, 2.15, 0.05], xl)
    la_l = _pchip([0.000, 0.135, 0.270, 0.405, x_gam],
                  [12.00, 9.85, 7.25, 3.85, 0.05], xl)
    lo_l = _pchip([0.000, 0.115, 0.270, 0.410, x_gam],
                  [12.00, 13.45, 14.62, 15.14, 15.28], xl)
    to_l = _pchip([0.000, 0.135, 0.270, 0.400, x_gam],
                  [13.70, 13.80, 14.15, 14.96, 15.28], xl)

    ta_r = _pchip([x_gam, 0.625, 0.715, 0.805, 0.885, 0.945, 1.000],
                  [0.05, 1.48, 2.66, 3.24, 3.22, 3.09, 3.02], xr)
    la_r = _pchip([x_gam, 0.650, 0.770, 0.890, 1.000],
                  [0.05, 2.60, 5.75, 8.85, 10.50], xr)
    lo_r = _pchip([x_gam, 0.660, 0.790, 0.915, 1.000],
                  [15.28, 15.05, 14.22, 12.82, 12.05], xr)
    to_r = _pchip([x_gam, 0.665, 0.805, 1.000],
                  [15.28, 14.96, 14.68, 14.60], xr)

    # MSRD contribution scalar [0, 1] along TA branch
    msrd_ta_l = np.where(
        xl <= x_x110,
        0.96 - 0.30 * (xl / x_x110) ** 0.75 + 0.04 * np.sin(np.pi * xl / x_x110),
        0.15 * ((x_gam - xl) / (x_gam - x_x110)) ** 1.35,
    )
    msrd_ta_l = np.clip(msrd_ta_l, 0.0, 1.0)

    msrd_ta_r = _pchip([0.00, 0.08, 0.32, 0.60, 0.84, 1.00],
                       [0.02, 0.24, 0.32, 0.44, 0.56, 0.62], v)
    msrd_ta_r = np.clip(msrd_ta_r, 0.0, 1.0)

    # Subtle yellow highlight on TO near X110 and right half
    msrd_to_l = 0.24 * np.exp(-((xl - (x_x110 + 0.035)) / 0.085) ** 2)
    msrd_to_r = 0.12 * np.sin(np.pi * v) ** 0.65

    return {
        "x_x110": x_x110,
        "x_gam": x_gam,
        "xl": xl, "xr": xr,
        "ta_l": ta_l, "ta_r": ta_r,
        "la_l": la_l, "la_r": la_r,
        "lo_l": lo_l, "lo_r": lo_r,
        "to_l": to_l, "to_r": to_r,
        "msrd_ta_l": msrd_ta_l,
        "msrd_ta_r": msrd_ta_r,
        "msrd_to_l": msrd_to_l,
        "msrd_to_r": msrd_to_r,
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    theme = _resolve_theme()

    # Exact aspect ratio 1117 / 887 = 1.259
    fig = plt.figure(figsize=(10.0, 7.94), facecolor="#FFFFFF")

    # Invisible corner anchors to lock tight-bbox aspect ratio to reference
    fig.text(0.004, 0.004, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.996, 0.996, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Panel labels & titles (exact positions matching reference)
    fig.text(0.062, 0.922, "f", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.242, 0.922, "X 点 LA 模式 (~12.0 THz)", fontsize=12.5, ha="center", va="center", color="#111111")

    fig.text(0.062, 0.484, "g", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.242, 0.484, "L 点 TA 模式 (~3.02 THz)", fontsize=12.5, ha="center", va="center", color="#111111")

    fig.text(0.474, 0.922, "h", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#111111")

    # Left panels: f (top) and g (bottom)
    ax_f = fig.add_axes([0.036, 0.542, 0.412, 0.352])
    _render_lattice_panel(ax_f, "X_LA", theme)

    ax_g = fig.add_axes([0.022, 0.106, 0.420, 0.358])
    _render_lattice_panel(ax_g, "L_TA", theme)

    # Coordinate triad near bottom-right of panel g
    ax_triad = fig.add_axes([0.402, 0.092, 0.105, 0.125])
    _draw_coord_triad(ax_triad)

    # Right panel: h (phonon dispersion)
    hx, hy, hw, hh = 0.542, 0.258, 0.392, 0.642
    ax_h = fig.add_axes([hx, hy, hw, hh], facecolor=theme["bg_h"])

    d = _dispersion_curves()
    x_x110 = d["x_x110"]
    x_gam = d["x_gam"]

    # Vertical guide lines
    ax_h.axvline(x_x110, color=theme["x110"], linestyle=(0, (4.2, 2.8)), linewidth=1.6, zorder=1)
    ax_h.axvline(x_gam, color=theme["gamma"], linestyle="-", linewidth=2.0, zorder=1)

    # White base curves
    lw_base = 3.5
    for x, y in [
        (d["xl"], d["la_l"]), (d["xr"], d["la_r"]),
        (d["xl"], d["lo_l"]), (d["xr"], d["lo_r"]),
        (d["xl"], d["to_l"]), (d["xr"], d["to_r"]),
        (d["xl"], d["ta_l"]), (d["xr"], d["ta_r"]),
    ]:
        ax_h.plot(x, y, color="#FFFFFF", linewidth=lw_base, solid_capstyle="round", zorder=3)

    # Overlaid heatmap contribution curves
    cmap = theme["cmap"]
    _colored_line(ax_h, d["xl"], d["ta_l"], d["msrd_ta_l"], cmap, lw=3.8, zorder=5)
    _colored_line(ax_h, d["xr"], d["ta_r"], d["msrd_ta_r"], cmap, lw=3.8, zorder=5)
    _colored_line(ax_h, d["xl"], d["to_l"], d["msrd_to_l"], cmap, lw=3.5, zorder=4)
    _colored_line(ax_h, d["xr"], d["to_r"], d["msrd_to_r"], cmap, lw=3.5, zorder=4)

    # Star markers at X (TA) and L (TA)
    ax_h.plot(0.0, d["ta_l"][0], marker="*", markersize=15.5, color=theme["star_x"],
              markeredgecolor=theme["star_x"], clip_on=False, zorder=8)
    ax_h.plot(1.0, d["ta_r"][-1], marker="*", markersize=15.5, color=theme["star_l"],
              markeredgecolor=theme["star_l"], clip_on=False, zorder=8)

    # Branch text labels inside panel h (zero overlap with curves)
    ax_h.text(0.252, 15.40, "LO", fontsize=11.0, ha="center", va="bottom", color="#111111", zorder=7)
    ax_h.text(0.305, 13.55, "TO", fontsize=11.0, ha="center", va="top", color="#111111", zorder=7)
    ax_h.text(0.768, 15.45, "TO", fontsize=11.0, ha="center", va="bottom", color="#111111", zorder=7)
    ax_h.text(0.758, 13.38, "LO", fontsize=11.0, ha="center", va="top", color="#111111", zorder=7)
    ax_h.text(0.145, 10.25, "LA", fontsize=11.0, ha="center", va="bottom", color="#111111", zorder=7)
    ax_h.text(0.835, 8.25, "LA", fontsize=11.0, ha="center", va="bottom", color="#111111", zorder=7)
    ax_h.text(0.145, 4.95, "TA", fontsize=11.0, ha="center", va="bottom", color="#111111", zorder=7)
    ax_h.text(0.818, 3.85, "TA", fontsize=11.0, ha="center", va="bottom", color="#111111", zorder=7)

    # Axes limits, ticks & labels
    ax_h.set_xlim(0.0, 1.0)
    ax_h.set_ylim(-2.1, 17.85)
    yticks = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.5]
    ax_h.set_yticks(yticks)
    ax_h.set_yticklabels(["0", "2.5", "5.0", "7.5", "10.0", "12.5", "15.0", "17.5"], fontsize=11.0)
    ax_h.tick_params(axis="y", which="major", direction="in", length=5.5, width=0.9, pad=6,
                     left=True, right=False)

    ax_h.set_xticks([0.0, x_x110, x_gam, 1.0])
    ax_h.set_xticklabels(["X", r"$\mathrm{(X_{110})}$", r"$\Gamma$", "L\n" + r"$\mathrm{(L_z)}$"], fontsize=11.0)
    ax_h.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.9, pad=5,
                     bottom=True, top=False)

    ax_h.set_ylabel("频率 (THz)", fontsize=12.5, labelpad=8, color="#111111")
    ax_h.set_xlabel("波矢", fontsize=12.5, labelpad=5, color="#111111")

    for spine in ax_h.spines.values():
        spine.set_linewidth(0.9)
        spine.set_color("#111111")

    # Horizontal colorbar below panel h (generous vertical clearance below 波矢)
    cb_x = hx + 0.030
    cb_w = hw - 0.025
    cb_ax = fig.add_axes([cb_x, 0.104, cb_w, 0.025])
    grad = np.linspace(0.0, 1.0, 512).reshape(1, -1)
    cb_ax.imshow(grad, aspect="auto", cmap=cmap, extent=[0.0, 1.0, 0.0, 1.0])
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for spine in cb_ax.spines.values():
        spine.set_linewidth(0.8)
        spine.set_color("#111111")

    fig.text(cb_x, 0.080, "小", fontsize=11.5, ha="center", va="center", color="#111111")
    fig.text(cb_x + cb_w, 0.080, "大", fontsize=11.5, ha="center", va="center", color="#111111")
    fig.text(cb_x + cb_w * 0.5, 0.042, "均方相对位移贡献", fontsize=12.5,
             ha="center", va="center", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
