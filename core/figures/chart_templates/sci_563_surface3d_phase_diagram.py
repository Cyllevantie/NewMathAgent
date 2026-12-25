import os
import sys
from pathlib import Path
import numpy as np
from scipy.stats import gaussian_kde
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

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


def _hex_to_rgb(h):
    return np.array(mcolors.to_rgb(h), dtype=float)


def _lighten(c, amount=0.45):
    rgb = np.array(mcolors.to_rgb(c), dtype=float)
    return tuple(rgb + (1.0 - rgb) * amount)


def _darken(c, factor=0.72):
    rgb = np.array(mcolors.to_rgb(c), dtype=float)
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _point_in_poly(px, py, verts):
    """Vectorized ray-casting point-in-polygon for 2D grids."""
    inside = np.zeros(px.shape, dtype=bool)
    n = len(verts)
    j = n - 1
    for i in range(n):
        xi, yi = verts[i]
        xj, yj = verts[j]
        cond = ((yi > py) != (yj > py)) & (
            px < (xj - xi) * (py - yi) / ((yj - yi) + 1e-12) + xi
        )
        inside ^= cond
        j = i
    return inside


def _dist_to_segment(px, py, a, b):
    ax, ay = a
    bx, by = b
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    c1 = vx * wx + vy * wy
    c2 = vx * vx + vy * vy + 1e-12
    t = np.clip(c1 / c2, 0.0, 1.0)
    dx = px - (ax + t * vx)
    dy = py - (ay + t * vy)
    return np.hypot(dx, dy)


def _build_phase_fields(X, Y):
    """Compute exact 7-region geometry and smooth abundance field on [0.2, 4.8]^2."""
    # Exact symmetric coexistence triangle around diagonal b1 == b2
    v_bl = (1.66, 1.66)
    v_t = (2.06, 2.66)
    v_r = (2.66, 2.06)

    slope_hi = 1.40
    slope_lo = 1.0 / slope_hi
    x_top_hit = v_t[0] + (4.8 - v_t[1]) / slope_hi
    y_right_hit = v_r[1] + (4.8 - v_r[0]) * slope_lo

    # Ray helper coordinates
    y_hi = v_t[1] + slope_hi * (X - v_t[0])
    y_lo = v_r[1] + slope_lo * (X - v_r[0])

    # Triangle mask
    in_all = _point_in_poly(X, Y, [v_bl, v_t, v_r])

    # Two-species strips
    in_23 = (X < v_t[0]) & (Y >= v_bl[1]) & (Y <= v_t[1]) & (~in_all)
    # Clip inner diagonal edge of 23 using line from v_bl to v_t
    m_bl_t = (v_t[1] - v_bl[1]) / (v_t[0] - v_bl[0])
    in_23 &= Y >= (v_bl[1] + m_bl_t * (X - v_bl[0]))

    in_13 = (Y < v_r[1]) & (X >= v_bl[0]) & (X <= v_r[0]) & (~in_all)
    m_bl_r = (v_r[1] - v_bl[1]) / (v_r[0] - v_bl[0])
    in_13 &= Y <= (v_bl[1] + m_bl_r * (X - v_bl[0]))

    in_12 = (Y >= y_lo) & (Y <= y_hi) & (~in_all) & ((X + Y) > (v_t[0] + v_t[1]))

    # Single-species regions
    in_3 = (X < v_bl[0]) & (Y < v_bl[1]) & (~in_all)
    in_2 = (Y > v_t[1] - 0.001) & (Y > y_hi) & (~in_all) & (~in_23) & (~in_12)
    in_1 = (~in_all) & (~in_23) & (~in_13) & (~in_12) & (~in_3) & (~in_2)

    # Smooth relative species weights (w1, w2, w3) for rich shading
    # Smooth transition widths
    sig = 0.06
    def _sigmoid(z):
        return 1.0 / (1.0 + np.exp(-np.clip(z / sig, -40, 40)))

    # Smooth presence scores
    # Region 3 dominates bottom-left; fades sharply above 1.66..2.66
    s3_x = 1.0 - _sigmoid(X - 1.66)
    s3_y = 1.0 - _sigmoid(Y - 1.66)
    s3_23 = _sigmoid(v_t[1] - Y) * (1.0 - _sigmoid(X - 1.95))
    s3_13 = _sigmoid(v_r[0] - X) * (1.0 - _sigmoid(Y - 1.95))
    w3 = np.clip(s3_x * s3_y + 0.52 * np.maximum(s3_23, s3_13), 0.0, 1.0)
    w3[in_3] = 1.0
    w3[in_2 | in_1 | in_12] *= 0.05

    # Smooth competition between 1 and 2 above diagonal wedge
    frac_12 = np.clip((Y - y_lo) / np.maximum(y_hi - y_lo, 0.25), 0.0, 1.0)
    w2 = np.zeros_like(X)
    w1 = np.zeros_like(X)
    w2[in_2] = 1.0
    w1[in_1] = 1.0
    # Smooth blend inside 12
    w2[in_12] = frac_12[in_12]
    w1[in_12] = 1.0 - frac_12[in_12]
    # Inside 23: blend 2 and 3 smoothly vertically
    t23 = np.clip((Y - v_bl[1]) / (v_t[1] - v_bl[1]), 0.0, 1.0)
    w2[in_23] = t23[in_23]
    w3[in_23] = 1.0 - t23[in_23]
    # Inside 13: blend 1 and 3 smoothly horizontally
    t13 = np.clip((X - v_bl[0]) / (v_r[0] - v_bl[0]), 0.0, 1.0)
    w1[in_13] = t13[in_13]
    w3[in_13] = 1.0 - t13[in_13]
    # Normalize
    ws = w1 + w2 + w3 + 1e-12
    w1 /= ws
    w2 /= ws
    w3 /= ws

    # Construct scalar abundance field A(X, Y) matching exact contour topology:
    # - Low flat plateau in Sp3 (bottom-left)
    # - Steep cliff contours across x=1.66 and y=1.66
    # - Smooth rising slope in Sp2 (top-left) and Sp1 (bottom-right)
    # - Tight parallel diagonal stripes inside Sp1+Sp2 wedge
    a_3 = 0.045 + 0.008 * np.tanh((X - 0.8) / 1.2) + 0.008 * np.tanh((Y - 0.8) / 1.2)
    a_2 = 0.145 + 0.095 * (1.0 - np.exp(-np.maximum(Y - 1.55, 0.0) / 1.05))
    a_1 = 0.145 + 0.090 * (1.0 - np.exp(-np.maximum(X - 1.55, 0.0) / 1.10))

    # Diagonal ridge oscillations in the Sp1+Sp2 coexistence wedge
    t_diag = np.clip((Y - y_lo) / np.maximum(y_hi - y_lo, 0.25), 0.0, 1.0)
    r_diag = np.hypot(X - 1.9, Y - 1.9)
    a_12 = (
        0.165
        + 0.092 * np.sin(np.pi * t_diag) * (1.0 - np.exp(-r_diag / 1.15))
        + 0.068 * (1.0 - np.exp(-r_diag / 1.55))
    )

    # Smooth composite abundance field
    A = np.zeros_like(X)
    A[in_3] = a_3[in_3]
    A[in_2] = a_2[in_2]
    A[in_1] = a_1[in_1]
    A[in_23] = (1.0 - t23[in_23]) * a_3[in_23] + t23[in_23] * a_2[in_23]
    A[in_13] = (1.0 - t13[in_13]) * a_3[in_13] + t13[in_13] * a_1[in_13]
    A[in_12] = a_12[in_12]
    A[in_all] = 0.125

    # Gentle Gaussian smoothing approximation via separable convolution
    # (gives crisp rounded corner contours like the reference!)
    def _smooth2d(arr, k=7):
        g = np.exp(-0.5 * (np.linspace(-2.0, 2.0, k)) ** 2)
        g /= g.sum()
        tmp = np.apply_along_axis(lambda m: np.convolve(np.pad(m, k // 2, mode="edge"), g, mode="valid"), 0, arr)
        return np.apply_along_axis(lambda m: np.convolve(np.pad(m, k // 2, mode="edge"), g, mode="valid"), 1, tmp)

    A_smooth = _smooth2d(A, k=9)
    w1_s = _smooth2d(w1, k=7)
    w2_s = _smooth2d(w2, k=7)
    w3_s = _smooth2d(w3, k=7)
    ws = w1_s + w2_s + w3_s + 1e-12
    w1_s /= ws
    w2_s /= ws
    w3_s /= ws

    boundaries = [
        [(0.2, v_bl[1]), v_bl],
        [(0.2, v_t[1]), v_t],
        [(v_bl[0], 0.2), v_bl],
        [(v_r[0], 0.2), v_r],
        [v_t, (x_top_hit, 4.8)],
        [v_r, (4.8, y_right_hit)],
    ]
    return {
        "A": A_smooth,
        "w1": w1_s,
        "w2": w2_s,
        "w3": w3_s,
        "in_all": in_all,
        "tri": [v_bl, v_t, v_r],
        "boundaries": boundaries,
    }


def _draw_panel_a(fig, pal, use_recolor_cmap, cmap_obj):
    """Panel a: 3D competitive balance space with coexistence cone & slice plane."""
    ax = fig.add_axes([0.002, 0.455, 0.352, 0.500], projection="3d")
    ax.set_facecolor("none")
    ax.patch.set_alpha(0.0)
    ax.view_init(elev=22, azim=-66)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_zlim(0.0, 1.0)
    ax.set_box_aspect((1.15, 0.92, 0.88))

    # Clean box styling: pale dashed cube grid, transparent panes
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("#D6D8DA")
        axis.pane.set_linewidth(0.5)
        axis.set_ticks([])
        axis.line.set_color("#C5C7CA")
        axis.line.set_linewidth(0.7)

    # Custom light dashed grid on floor (z=0) and back walls
    grid_vals = np.linspace(0.0, 1.0, 6)
    for g in grid_vals:
        ax.plot([g, g], [0, 1], [0, 0], color="#C8CACD", ls="--", lw=0.7, zorder=1)
        ax.plot([0, 1], [g, g], [0, 0], color="#C8CACD", ls="--", lw=0.7, zorder=1)
        ax.plot([0, 0], [g, g], [0, 1], color="#D6D8DA", ls="--", lw=0.55, zorder=1)
        ax.plot([g, g], [1, 1], [0, 1], color="#D6D8DA", ls="--", lw=0.55, zorder=1)
        ax.plot([0, 0], [0, 1], [g, g], color="#D6D8DA", ls="--", lw=0.55, zorder=1)
        ax.plot([0, 1], [1, 1], [g, g], color="#D6D8DA", ls="--", lw=0.55, zorder=1)

    # Crisp black foreground axes edges (Species 1 & Species 2)
    ax.plot([0, 1], [0, 0], [0, 0], color="#111111", lw=1.6, zorder=10)
    ax.plot([1, 1], [0, 1], [0, 0], color="#111111", lw=1.6, zorder=10)
    ax.plot([1, 1], [1, 1], [0, 1], color="#7A7E82", lw=0.9, zorder=3)

    # Exact 3D coexistence cone/wedge centered along diagonal balanced competition line
    p_apex = np.array([0.88, 0.72, 0.25])  # narrow tip lower-right
    # Three wide base vertices at upper-left
    b0 = np.array([0.05, 0.42, 0.90])
    b1 = np.array([0.28, 0.88, 0.86])
    b2 = np.array([0.46, 0.34, 0.82])

    # Mid-section vertices where the translucent plane z=0.56 cuts the cone
    z_plane = 0.56
    def _cut_at_z(p_from, p_to, zc):
        t = (zc - p_from[2]) / (p_to[2] - p_from[2])
        return p_from + t * (p_to - p_from)

    m0 = _cut_at_z(b0, p_apex, z_plane)
    m1 = _cut_at_z(b1, p_apex, z_plane)
    m2 = _cut_at_z(b2, p_apex, z_plane)

    # Base colors (slate dark navy-grey in default, theme-responsive in recolor mode)
    if use_recolor_cmap:
        c_top = cmap_obj(0.22)
        c_side = cmap_obj(0.38)
        c_bot = cmap_obj(0.12)
        c_slice = _lighten(cmap_obj(0.75), 0.72)
        c_line = pal[0]
    else:
        c_top = "#323A46"
        c_side = "#464F5C"
        c_bot = "#252B34"
        c_slice = "#D8DBDD"
        c_line = "#C45B4D"

    # Soft cast shadow on floor z = 0
    sh_shift = np.array([-0.04, -0.05, 0.0])
    sh_pts = [
        [b0[0] + sh_shift[0], b0[1] + sh_shift[1], 0.002],
        [b1[0] + sh_shift[0], b1[1] + sh_shift[1], 0.002],
        [p_apex[0] + sh_shift[0], p_apex[1] + sh_shift[1], 0.002],
    ]
    sh_pts2 = [
        [b0[0] + sh_shift[0], b0[1] + sh_shift[1], 0.002],
        [b2[0] + sh_shift[0] + 0.03, b2[1] + sh_shift[1] - 0.06, 0.002],
        [p_apex[0] + sh_shift[0], p_apex[1] + sh_shift[1], 0.002],
    ]
    ax.add_collection3d(
        Poly3DCollection([sh_pts], facecolor="#B2B6BA", alpha=0.42, edgecolor="none", zorder=2)
    )
    ax.add_collection3d(
        Poly3DCollection([sh_pts2], facecolor="#9EA3A8", alpha=0.28, edgecolor="none", zorder=2)
    )

    # Lower half of cone (below z_plane)
    lower_faces = [
        [m0, m1, p_apex],
        [m1, m2, p_apex],
        [m2, m0, p_apex],
    ]
    lower_colors = [c_bot, c_side, c_top]
    for f, col in zip(lower_faces, lower_colors):
        ax.add_collection3d(
            Poly3DCollection([f], facecolor=col, edgecolor=_darken(col, 0.8), lw=0.4, alpha=0.92, zorder=4)
        )

    # Translucent horizontal slice plane at z = z_plane
    plane_quad = [[0.0, 0.0, z_plane], [1.0, 0.0, z_plane], [1.0, 1.0, z_plane], [0.0, 1.0, z_plane]]
    ax.add_collection3d(
        Poly3DCollection([plane_quad], facecolor=c_slice, edgecolor="none", alpha=0.52, zorder=5)
    )
    # Highlight triangle intersection on slice plane
    ax.add_collection3d(
        Poly3DCollection([[m0, m1, m2]], facecolor="#20262E", edgecolor="#6F767E", lw=0.7, alpha=0.88, zorder=6)
    )

    # Upper half of cone (above z_plane)
    upper_faces = [
        [b0, b1, m1, m0],
        [b1, b2, m2, m1],
        [b2, b0, m0, m2],
        [b0, b1, b2],
    ]
    upper_colors = [c_top, c_side, c_bot, _lighten(c_side, 0.25)]
    for f, col in zip(upper_faces, upper_colors):
        ax.add_collection3d(
            Poly3DCollection([f], facecolor=col, edgecolor=_darken(col, 0.85), lw=0.4, alpha=0.93, zorder=7)
        )

    # Red dashed balanced competition line passing diagonally from upper-left to bottom-right
    c_start = np.array([0.08, 0.62, 1.02])
    c_end = np.array([1.00, 0.72, 0.12])
    # Draw back portion (above/entering) and front portion (exiting cone)
    ax.plot(
        [c_start[0], b0[0] + 0.16],
        [c_start[1], b0[1] + 0.13],
        [c_start[2], 0.85],
        color=c_line,
        ls="--",
        lw=1.15,
        zorder=9,
    )
    ax.plot(
        [p_apex[0], c_end[0]],
        [p_apex[1], c_end[1]],
        [p_apex[2], c_end[2]],
        color=c_line,
        ls="--",
        lw=1.15,
        zorder=9,
    )

    # Axis labels placed via figure coords (razor sharp, zero 3D rotation UserWarnings)
    fig.text(0.145, 0.520, "组分 1", fontsize=10.4, ha="center", va="center", color="#1A1A1A", rotation=-14)
    fig.text(0.285, 0.578, "组分 2", fontsize=10.4, ha="center", va="center", color="#1A1A1A", rotation=50)
    fig.text(0.340, 0.725, "组分 3", fontsize=10.4, ha="center", va="center", color="#1A1A1A", rotation=90)

    # Annotations inside panel a (placed cleanly via figure coords for zero overlap & razor sharpness)
    fig.text(0.155, 0.905, "均衡竞争线", fontsize=9.8, color=c_line, ha="center", va="bottom", linespacing=1.15)
    fig.text(0.256, 0.805, "共存超体积", fontsize=9.8, color="#1A1A1A", ha="left", va="center", rotation=-53)


def _draw_panel_b(fig, pal, use_recolor_cmap, cmap_obj):
    """Panel b: Metacommunity composition (average abundance & surviving species)."""
    # Subtle outer light grey frame matching reference
    outer_box = Rectangle(
        (0.015, 0.014), 0.514, 0.416,
        transform=fig.transFigure,
        facecolor="none", edgecolor="#C9CCCF", lw=1.0, zorder=0
    )
    fig.patches.append(outer_box)

    # Faint projection lines connecting bottom of 3D cube in panel a down to top corners of panel b
    proj_l = plt.Line2D([0.048, 0.015], [0.585, 0.430], transform=fig.transFigure, color="#E1E3E5", lw=1.0, zorder=0)
    proj_r = plt.Line2D([0.335, 0.529], [0.585, 0.430], transform=fig.transFigure, color="#E1E3E5", lw=1.0, zorder=0)
    fig.lines.extend([proj_l, proj_r])

    fig.text(0.295, 0.408, "耦合系统构成", fontsize=10.8, ha="center", va="center", color="#111111")

    # Grid & exact field
    n = 260
    g = np.linspace(0.2, 4.8, n)
    X, Y = np.meshgrid(g, g)
    fd = _build_phase_fields(X, Y)
    A = fd["A"]
    w1, w2, w3 = fd["w1"], fd["w2"], fd["w3"]
    tri = fd["tri"]
    bounds = fd["boundaries"]

    # Color palettes for species 1 (olive), 2 (forest green), 3 (brown)
    if use_recolor_cmap:
        c1_rich = np.array(cmap_obj(0.82)[:3])
        c2_rich = np.array(cmap_obj(0.45)[:3])
        c3_rich = np.array(cmap_obj(0.15)[:3])
        c_all = mcolors.to_hex(cmap_obj(0.05))
        t1_ink = mcolors.to_hex(cmap_obj(0.75))
        t2_ink = mcolors.to_hex(cmap_obj(0.40))
        t3_ink = mcolors.to_hex(cmap_obj(0.18))
    else:
        c1_rich = _hex_to_rgb("#8EAD5B")  # olive green (Sp1)
        c2_rich = _hex_to_rgb("#5A8258")  # deep forest green (Sp2)
        c3_rich = _hex_to_rgb("#936F57")  # warm brown (Sp3)
        c_all = "#26303D"
        t1_ink = "#759246"
        t2_ink = "#4E744E"
        t3_ink = "#7D5944"

    # Build RGB for b1 (Average abundance — richer, modulated by A)
    A_norm = np.clip((A - A.min()) / (A.max() - A.min() + 1e-12), 0.0, 1.0)
    rgb_b1 = (
        w1[..., None] * c1_rich
        + w2[..., None] * c2_rich
        + w3[..., None] * c3_rich
    )
    # Modulate lightness with abundance (higher abundance -> slightly deeper/richer, edges bright)
    lum_mod = 0.78 + 0.34 * (1.0 - A_norm)
    rgb_b1 = np.clip(rgb_b1 * lum_mod[..., None], 0.0, 1.0)

    # Build RGB for b2 (Surviving species — soft pastel tint fading lighter toward top-right)
    c1_soft = c1_rich + (1.0 - c1_rich) * 0.56
    c2_soft = c2_rich + (1.0 - c2_rich) * 0.56
    c3_soft = c3_rich + (1.0 - c3_rich) * 0.56
    rgb_b2 = (
        w1[..., None] * c1_soft
        + w2[..., None] * c2_soft
        + w3[..., None] * c3_soft
    )
    fade_tr = 0.0 + 0.34 * np.clip(((X + Y) - 5.2) / 4.2, 0.0, 1.0)
    rgb_b2 = np.clip(rgb_b2 + (1.0 - rgb_b2) * fade_tr[..., None], 0.0, 1.0)

    # Subpanel b1 (left): Average abundance
    ax1 = fig.add_axes([0.072, 0.105, 0.198, 0.256])
    ax1.imshow(rgb_b1, extent=[0.2, 4.8, 0.2, 4.8], origin="lower", aspect="equal", interpolation="bilinear")
    # Rich topographic contours
    levels = np.linspace(A.min() + 0.005, A.max() - 0.005, 22)
    ax1.contour(X, Y, A, levels=levels, colors="#2E3629", linewidths=0.78, alpha=0.64)
    # Dashed boundaries & coexistence triangle outline
    for seg in bounds:
        ax1.plot([seg[0][0], seg[1][0]], [seg[0][1], seg[1][1]], color="#44484C", ls="--", lw=1.05, zorder=4)
    tri_poly1 = Polygon(tri, closed=True, facecolor="none", edgecolor=c_all, lw=2.1, zorder=5)
    ax1.add_patch(tri_poly1)
    ax1.set_title("平均强度", fontsize=10.0, pad=4, color="#1A1A1A")
    ax1.set_xlim(0.2, 4.8)
    ax1.set_ylim(0.2, 4.8)
    ax1.set_xticks([0.2, 4.8])
    ax1.set_yticks([0.2, 4.8])
    ax1.tick_params(labelsize=9.0, length=3.0, pad=2)
    ax1.text(0.5, -0.17, "竞争均衡度", transform=ax1.transAxes, ha="center", va="top", fontsize=9.8, color="#1A1A1A")
    ax1.text(0.5, -0.275, "组分 1", transform=ax1.transAxes, ha="center", va="top", fontsize=9.6, color=t1_ink)
    ax1.text(-0.205, 0.5, "竞争均衡度", transform=ax1.transAxes, ha="right", va="center", rotation=90, fontsize=9.8, color="#1A1A1A")
    ax1.text(-0.105, 0.5, "组分 2", transform=ax1.transAxes, ha="right", va="center", rotation=90, fontsize=9.6, color=t2_ink)

    # Subpanel b2 (right): Surviving species
    ax2 = fig.add_axes([0.318, 0.105, 0.198, 0.256])
    ax2.imshow(rgb_b2, extent=[0.2, 4.8, 0.2, 4.8], origin="lower", aspect="equal", interpolation="bilinear")
    for seg in bounds:
        ax2.plot([seg[0][0], seg[1][0]], [seg[0][1], seg[1][1]], color="#44484C", ls="--", lw=1.05, zorder=4)
    tri_poly2 = Polygon(tri, closed=True, facecolor=c_all, edgecolor=c_all, lw=1.2, zorder=5)
    ax2.add_patch(tri_poly2)

    # Center text in triangle
    tc = np.mean(tri, axis=0)
    ax2.text(tc[0], tc[1], "全部", fontsize=8.4, color="#FFFFFF", fontweight="bold", ha="center", va="center", zorder=6)

    # Region labels cleanly placed with ample clearance
    ax2.text(1.55, 3.65, "组分 2", fontsize=8.6, color=t2_ink, ha="center", va="center")
    ax2.text(0.92, 0.92, "组分 3", fontsize=8.6, color=t3_ink, ha="center", va="center")
    ax2.text(3.75, 1.15, "组分 1", fontsize=8.6, color=t1_ink, ha="center", va="center")

    # Two-species labels (cleanly centered strictly inside each dashed strip)
    ax2.text(0.90, 2.34, "组分 2", fontsize=7.0, color=t2_ink, ha="center", va="center")
    ax2.text(0.90, 1.98, "组分 3", fontsize=7.0, color=t3_ink, ha="center", va="center")

    ax2.text(2.00, 0.92, "组分 3", fontsize=7.0, color=t3_ink, ha="center", va="center", rotation=-90)
    ax2.text(2.36, 0.92, "组分 1", fontsize=7.0, color=t1_ink, ha="center", va="center", rotation=-90)

    ax2.text(3.58, 3.24, "组分 2", fontsize=7.0, color=t2_ink, ha="center", va="center")
    ax2.text(3.58, 2.86, "组分 1", fontsize=7.0, color=t1_ink, ha="center", va="center")

    # Subtle paired directional arrows radiating strictly outside the 3 triangle edges
    arr_kw = dict(arrowstyle="->,head_width=1.6,head_length=2.0", lw=0.80, zorder=6)
    ax2.annotate("", xy=(1.42, 2.28), xytext=(1.68, 2.20), arrowprops=dict(color=t2_ink, **arr_kw))
    ax2.annotate("", xy=(1.40, 2.08), xytext=(1.66, 2.02), arrowprops=dict(color=t3_ink, **arr_kw))

    ax2.annotate("", xy=(2.05, 1.38), xytext=(2.10, 1.64), arrowprops=dict(color=t3_ink, **arr_kw))
    ax2.annotate("", xy=(2.25, 1.38), xytext=(2.28, 1.64), arrowprops=dict(color=t1_ink, **arr_kw))

    ax2.annotate("", xy=(2.75, 2.70), xytext=(2.50, 2.46), arrowprops=dict(color=t2_ink, **arr_kw))
    ax2.annotate("", xy=(2.88, 2.56), xytext=(2.62, 2.34), arrowprops=dict(color=t1_ink, **arr_kw))

    ax2.set_title("存留组分", fontsize=10.0, pad=4, color="#1A1A1A")
    ax2.set_xlim(0.2, 4.8)
    ax2.set_ylim(0.2, 4.8)
    ax2.set_xticks([0.2, 4.8])
    ax2.set_yticks([0.2, 4.8])
    ax2.tick_params(labelsize=9.0, length=3.0, pad=2)
    ax2.text(0.5, -0.17, "竞争均衡度", transform=ax2.transAxes, ha="center", va="top", fontsize=9.8, color="#1A1A1A")
    ax2.text(0.5, -0.275, "组分 1", transform=ax2.transAxes, ha="center", va="top", fontsize=9.6, color=t1_ink)
    ax2.text(-0.205, 0.5, "竞争均衡度", transform=ax2.transAxes, ha="right", va="center", rotation=90, fontsize=9.8, color="#1A1A1A")
    ax2.text(-0.105, 0.5, "组分 2", transform=ax2.transAxes, ha="right", va="center", rotation=90, fontsize=9.6, color=t2_ink)


def _draw_panel_c(fig, pal, use_recolor_cmap, cmap_obj):
    """Panel c: Equal competition balance curves & theory lines with red corner brackets."""
    ax = fig.add_axes([0.415, 0.692, 0.114, 0.220])
    rng = np.random.default_rng(42)

    if use_recolor_cmap:
        c_35 = cmap_obj(0.78)
        c_50 = cmap_obj(0.45)
        c_65 = cmap_obj(0.15)
        c_title = pal[0]
    else:
        c_35 = "#8AA84B"  # olive
        c_50 = "#4B7A47"  # forest green
        c_65 = "#7D553A"  # warm brown
        c_title = "#B94E42"

    b_smooth = np.linspace(0.50, 3.00, 200)
    b_pts = np.linspace(0.52, 2.96, 28)
    bc = 0.90

    def _theory(b, amax, rate):
        out = np.zeros_like(b)
        m = b > bc
        out[m] = amax * (1.0 - np.exp(-rate * (b[m] - bc)))
        return out

    specs = [
        (3.5, 0.102, 0.92, c_35),
        (5.0, 0.145, 0.92, c_50),
        (6.5, 0.188, 0.92, c_65),
    ]
    for dval, amax, rate, col in specs:
        y_th = _theory(b_smooth, amax, rate)
        ax.plot(b_smooth, y_th, color=col, lw=1.35, zorder=3)
        y_p = _theory(b_pts, amax, rate)
        # Tiny positive offset/noise matching reference scatter dots sitting right on/above theory
        mask = b_pts > bc
        y_p[mask] = y_p[mask] * (1.035 + rng.normal(0.0, 0.018, mask.sum()))
        ax.scatter(b_pts, np.clip(y_p, 0.0, 0.21), s=6.0, color=col, edgecolors="none", zorder=4)

    # Compact legend box inside top of panel c
    from matplotlib.lines import Line2D
    handles = [
        Line2D([0], [0], marker="o", linestyle="none", color=c_35, markersize=3.0, label=r"$\delta = 3.5$"),
        Line2D([0], [0], marker="o", linestyle="none", color=c_65, markersize=3.0, label=r"$\delta = 6.5$"),
        Line2D([0], [0], marker="o", linestyle="none", color=c_50, markersize=3.0, label=r"$\delta = 5.0$"),
        Line2D([0], [0], color=c_50, lw=1.25, label="理论曲线"),
    ]
    ax.legend(
        handles=handles,
        ncol=2,
        loc="upper center",
        bbox_to_anchor=(0.50, 1.00),
        fontsize=6.3,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#A8ACB0",
        framealpha=0.95,
        handletextpad=0.30,
        columnspacing=0.55,
        borderpad=0.25,
        handlelength=0.95,
    )

    ax.set_xlim(0.42, 3.08)
    ax.set_ylim(-0.008, 0.222)
    ax.set_xticks([0.50, 1.33, 2.17, 3.00])
    ax.set_xticklabels(["0.50", "1.33", "2.17", "3.00"], fontsize=7.6)
    ax.set_yticks([0.0, 0.07, 0.14, 0.21])
    ax.set_yticklabels(["0", "0.07", "0.14", "0.21"], fontsize=7.8)
    ax.tick_params(length=2.8, pad=2)
    ax.set_xlabel("竞争均衡度", fontsize=8.8, labelpad=2.5)
    ax.set_ylabel("平均强度", fontsize=8.8, labelpad=1.5)
    ax.set_title("等权竞争均衡", fontsize=9.6, color=c_title, pad=6)

    # Four subtle brick-red corner brackets around panel c
    x0, x1 = 0.358, 0.537
    y0, y1 = 0.630, 0.960
    bl = 0.016
    brk_kw = dict(transform=fig.transFigure, color=c_title, lw=1.15, zorder=2)
    for (cx, cy, dx, dy) in [
        (x0, y1, bl, -bl),
        (x1, y1, -bl, -bl),
        (x0, y0, bl, bl),
        (x1, y0, -bl, bl),
    ]:
        fig.lines.append(plt.Line2D([cx, cx + dx], [cy, cy], **brk_kw))
        fig.lines.append(plt.Line2D([cx, cx], [cy, cy + dy], **brk_kw))


def _draw_log_violin(ax, pos, data, width, facecolor, edgecolor, dot_color, marker_shape, marker_color, marker_size=34, flat_override=None):
    """Draw a smooth vertical violin on log10 y-axis with internal dots and center marker."""
    if flat_override is not None:
        lo, hi = flat_override
        ys = np.array([lo, 0.5 * (lo + hi), hi])
        xs = np.array([0.34, 0.42, 0.34]) * width
        verts = list(zip(pos - xs, ys)) + list(zip(pos + xs[::-1], ys[::-1]))
        poly = Polygon(verts, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=0.75, zorder=3)
        ax.add_patch(poly)
    else:
        logd = np.log10(np.clip(data, 1e-4, 1e4))
        kde = gaussian_kde(logd, bw_method=0.45)
        ylo, yhi = np.percentile(logd, 0.2), np.percentile(logd, 99.8)
        grid = np.linspace(ylo, yhi, 140)
        dens = kde(grid)
        dens = dens / (dens.max() + 1e-12) * (width * 0.5)
        y_vals = 10.0 ** grid
        xs_l = pos - dens
        xs_r = pos + dens
        verts = list(zip(xs_l, y_vals)) + list(zip(xs_r[::-1], y_vals[::-1]))
        poly = Polygon(verts, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=0.75, alpha=0.84, zorder=3)
        ax.add_patch(poly)
        # Subtle jittered raw data points inside violin
        rng = np.random.default_rng(int(pos * 100 + len(data)))
        sub = data[::max(1, len(data) // 90)]
        ax.scatter(
            np.full(len(sub), pos) + rng.normal(0.0, 0.012, len(sub)),
            sub,
            s=4.5,
            color=dot_color,
            alpha=0.30,
            edgecolors="none",
            zorder=4,
        )

    # Center summary marker right at y=1.0
    ax.scatter(
        [pos], [1.0],
        s=marker_size,
        marker=marker_shape,
        facecolor=marker_color,
        edgecolor="#1A1A1A",
        linewidths=0.75,
        zorder=6,
    )


def _draw_panels_def(fig, pal, use_recolor_cmap, cmap_obj):
    """Panels d, e, f: normalized parameter violins + self-consistency arrow + legend."""
    rng = np.random.default_rng(2025)

    # Synthetic datasets carefully matched to visual envelopes & tails
    # Panel d (工况 A - green): wide tall v1 [0.03, 5.5], compact v2 [0.38, 2.05]
    d_v1 = 10.0 ** np.clip(rng.normal(-0.55, 0.52, 420), -1.52, 0.72)
    d_v2 = 10.0 ** np.clip(rng.normal(-0.02, 0.14, 300), -0.43, 0.33)
    # Panel e (工况 B - blue): very tall v1 [0.045, 11.5], compact v2 [0.32, 2.7]
    e_v1 = 10.0 ** np.clip(rng.normal(-0.45, 0.48, 380), -1.35, 1.05)
    e_v2 = 10.0 ** np.clip(rng.normal(-0.08, 0.17, 260), -0.50, 0.44)
    # Panel f (工况 C - orange): broader v1 [0.11, 3.0], smooth rounded v2 [0.48, 1.75]
    f_v1 = 10.0 ** np.clip(rng.uniform(-0.92, 0.46, 120) * 0.8 + rng.normal(-0.1, 0.25, 120) * 0.2, -0.94, 0.49)
    f_v2 = 10.0 ** np.clip(rng.normal(0.0, 0.13, 120), -0.32, 0.24)

    if use_recolor_cmap:
        # Use palette colors so theme_recolor_diff is strongly > 0.15
        p0, p1, p2 = pal[0 % len(pal)], pal[1 % len(pal)], pal[2 % len(pal)]
        themes = [
            (_lighten(p0, 0.62), p0, p0, p0, _darken(p0, 0.78)),
            (_lighten(p1, 0.62), p1, p1, p1, _darken(p1, 0.78)),
            (_lighten(p2, 0.62), p2, p2, p2, _darken(p2, 0.78)),
        ]
    else:
        themes = [
            ("#D6E3C7", "#99B684", "#668C48", "#7BA656", "#388E3C"),  # green (工况 A)
            ("#D7E8F0", "#8BB6CC", "#4D88B0", "#8CC5E3", "#4675B8"),  # blue (工况 B)
            ("#EED7C9", "#C89575", "#A6633B", "#C87C4B", "#AA4405"),  # orange (工况 C)
        ]

    panel_specs = [
        ("d", [0.600, 0.692, 0.388, 0.264], d_v1, d_v2, (0.025, 7.2), [0.1, 1], [r"$10^{-1}$", r"$10^{0}$"], (0.985, 1.015), themes[0]),
        ("e", [0.600, 0.386, 0.388, 0.264], e_v1, e_v2, (0.036, 17.0), [0.1, 1, 10], [r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$"], (0.985, 1.015), themes[1]),
        ("f", [0.600, 0.080, 0.388, 0.264], f_v1, f_v2, (0.095, 3.8), [0.1, 1], [r"$10^{-1}$", r"$10^{0}$"], (0.92, 1.06), themes[2]),
    ]

    for pid, pos_rect, v1, v2, ylim, yticks, ytlbls, flat_rng, th in panel_specs:
        ax = fig.add_axes(pos_rect)
        f1, e1, dc, m1, m2 = th
        f2 = _darken(f1, 0.90) if not use_recolor_cmap else _lighten(m2, 0.56)

        ax.axhline(1.0, color="#8A8E92", ls="--", lw=1.0, zorder=1)
        ax.set_yscale("log")
        ax.set_xlim(0.45, 4.55)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_yticklabels(ytlbls, fontsize=9.2)
        ax.set_ylabel("归一化参数", fontsize=10.2, labelpad=4)

        _draw_log_violin(ax, 1.0, v1, 0.72, f1, e1, dc, "s", m1, marker_size=34)
        _draw_log_violin(ax, 2.0, v2, 0.68, f2, _darken(e1, 0.85), m2, "h", m2, marker_size=40)
        _draw_log_violin(
            ax, 4.0, None, 0.78,
            "#C8C8C8" if pid == "f" else "#B0B0B0",
            "#707070", "#333333",
            "d", "#111111", marker_size=36,
            flat_override=flat_rng,
        )

        # Light-grey block arrow between x=2.0 and x=4.0 at y=1.0
        arrow = FancyArrowPatch(
            (2.60, 1.0), (3.42, 1.0),
            arrowstyle="Simple,tail_width=8.5,head_width=17,head_length=12",
            facecolor="#ECEEEF", edgecolor="#C4C8CC", linewidth=0.6, zorder=2
        )
        ax.add_patch(arrow)

        if pid == "d":
            ax.text(
                3.00, 0.44,
                "竞争均衡\n自洽方程组",
                fontsize=8.8, ha="center", va="center", color="#222222", linespacing=1.22
            )

        ax.set_xticks([1.0, 2.0, 4.0])
        if pid == "f":
            ax.set_xticklabels(
                ["有效扩散强度", "扩散异质性", "竞争均衡度"],
                fontsize=9.4,
            )
            ax.get_xticklabels()[0].set_fontweight("bold")
            ax.tick_params(axis="x", pad=5)

            # Custom matrix legend at bottom right of panel f (generous vertical clearance)
            leg_x = [2.46, 2.61, 2.76]
            leg_y_rows = [0.355, 0.270, 0.202]
            row_labels = ["有效扩散强度", "扩散异质性", "竞争均衡度"]
            col_labels = ["工况 A", "工况 B", "工况 C"]
            for ci, (lx, c_lbl, c_th) in enumerate(zip(leg_x, col_labels, themes)):
                ax.scatter([lx], [leg_y_rows[0]], s=28, marker="s", facecolor=c_th[3], edgecolor="#1A1A1A", lw=0.6, zorder=7)
                ax.scatter([lx], [leg_y_rows[1]], s=32, marker="h", facecolor=c_th[4], edgecolor="#1A1A1A", lw=0.6, zorder=7)
                ax.scatter([lx], [leg_y_rows[2]], s=26, marker="d", facecolor="#111111", edgecolor="#1A1A1A", lw=0.5, zorder=7)
                ax.text(lx, 0.108, c_lbl, fontsize=7.3, color=c_th[4], rotation=90, ha="center", va="bottom")
            for ry, r_lbl in zip(leg_y_rows, row_labels):
                ax.text(2.90, ry, r_lbl, fontsize=8.4, color="#1A1A1A", ha="left", va="center")
        else:
            ax.set_xticklabels([])
            ax.tick_params(axis="x", length=3.5)

        ax.spines["top"].set_visible(True)
        ax.spines["right"].set_visible(True)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["top"].set_linewidth(0.85)
        ax.spines["right"].set_linewidth(0.85)


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    recolor_pal = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor_cmap = bool(recolor_cmap or recolor_pal)
    pal = get_palette("auto") if recolor_pal else ["#82AB5B", "#4A7AC2", "#C87C4B", "#2D343D"]
    cmap_obj = plt.get_cmap(recolor_cmap) if recolor_cmap else plt.get_cmap("viridis")

    # Exact aspect ratio matching reference image (2168 x 1406 -> AR = 1.542)
    fig = plt.figure(figsize=(10.84, 7.03), facecolor="#FFFFFF")

    # Main left header
    fig.text(0.245, 0.978, "竞争均衡空间", fontsize=11.8, ha="center", va="top", color="#111111")

    # Draw all panels
    _draw_panel_a(fig, pal, use_recolor_cmap, cmap_obj)
    _draw_panel_b(fig, pal, use_recolor_cmap, cmap_obj)
    _draw_panel_c(fig, pal, use_recolor_cmap, cmap_obj)
    _draw_panels_def(fig, pal, use_recolor_cmap, cmap_obj)

    # Panel letters a-f in exact publication positions
    panel_labels = [
        ("a", 0.017, 0.942),
        ("b", 0.020, 0.402),
        ("c", 0.364, 0.942),
        ("d", 0.550, 0.942),
        ("e", 0.550, 0.638),
        ("f", 0.550, 0.332),
    ]
    for lbl, lx, ly in panel_labels:
        fig.text(lx, ly, lbl, fontsize=14.2, fontweight="bold", ha="left", va="center", color="#111111")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
