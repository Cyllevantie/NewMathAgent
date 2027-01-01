# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon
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


def _resolve_cmap_and_accent():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        star_color = cmap(0.92)
        glow_color = cmap(0.85)
        return cmap, star_color, glow_color

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            colors = [pal[0], "#F0EFF2", pal[1]]
            star_color = pal[2]
            glow_color = pal[2]
        elif len(pal) == 2:
            colors = [pal[0], "#F0EFF2", pal[1]]
            star_color = pal[1]
            glow_color = pal[1]
        else:
            colors = [pal[0], "#F0EFF2", "#C44F48"]
            star_color = pal[0]
            glow_color = pal[0]
        cmap = LinearSegmentedColormap.from_list("d00946_custom", colors, N=512)
        return cmap, star_color, glow_color

    # Exact Nature figure diverging blue-lavender-cream-terracotta-crimson palette
    colors = [
        (0.00, "#355BB8"),
        (0.20, "#5E6FAC"),
        (0.37, "#8B8EB4"),
        (0.50, "#E5DFE0"),
        (0.68, "#D8A28F"),
        (0.86, "#C44F48"),
        (1.00, "#A93836"),
    ]
    cmap = LinearSegmentedColormap.from_list("d00946_nature", colors, N=512)
    return cmap, "#C41C21", "#DC4842"


def _star_vertices(cx, cy, r_outer, r_inner, n_points=5, angle_offset_deg=90.0):
    verts = []
    for i in range(2 * n_points):
        r = r_outer if i % 2 == 0 else r_inner
        ang = np.deg2rad(angle_offset_deg + i * 180.0 / n_points)
        verts.append((cx + r * np.cos(ang), cy + r * np.sin(ang)))
    return np.array(verts)


def _draw_stealth_arrow(ax, start, end, color="#0D0D0D", lw=1.65, head_len=0.036, head_w=0.0155, notch=0.30, zorder=20):
    start = np.asarray(start, dtype=float)
    end = np.asarray(end, dtype=float)
    vec = end - start
    length = np.linalg.norm(vec)
    u = vec / length
    n = np.array([-u[1], u[0]])

    line_end = end - u * (head_len * (1.0 - notch) * 0.85)
    ax.plot([start[0], line_end[0]], [start[1], line_end[1]], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)

    base_left = end - u * head_len + n * (head_w * 0.5)
    base_right = end - u * head_len - n * (head_w * 0.5)
    inner = end - u * (head_len * (1.0 - notch))
    arrow_poly = np.array([end, base_left, inner, base_right])
    ax.add_patch(Polygon(arrow_poly, closed=True, facecolor=color, edgecolor="none", zorder=zorder + 0.1))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, star_color, glow_color = _resolve_cmap_and_accent()

    # Exact target aspect ratio: 653x542 (AR = 1.205)
    fig_w, fig_h = 6.53, 5.42
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    # Invisible anchors at exact canvas corners to lock AR under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", alpha=0.01)

    # Parallel 3D projection basis matching original isometric-tilted box
    # Note: work in normalized figure space; correct horizontal scale for star/circles later
    O = np.array([0.415, 0.178])
    v_s = np.array([-0.248, 0.210])   # Space axis (up-left)
    v_t = np.array([0.382, 0.104])    # Time axis (up-right)
    v_z = np.array([0.0, 0.278])      # Detection ability (vertical)

    def proj(s, t, z):
        return O + s * v_s + t * v_t + z * v_z

    # Cube corners
    c000 = proj(0.0, 0.0, 0.0)
    c100 = proj(1.0, 0.0, 0.0)
    c010 = proj(0.0, 1.0, 0.0)
    c110 = proj(1.0, 1.0, 0.0)

    c001 = proj(0.0, 0.0, 1.0)
    c101 = proj(1.0, 0.0, 1.0)
    c011 = proj(0.0, 1.0, 1.0)
    c111 = proj(1.0, 1.0, 1.0)

    # 1. Back translucent box faces (behind surface)
    ax.add_patch(Polygon([c100, c110, c111, c101], closed=True, facecolor="#E8E8EB", edgecolor="none", zorder=1))
    ax.add_patch(Polygon([c010, c110, c111, c011], closed=True, facecolor="#F0F0F2", edgecolor="none", zorder=1))
    # Floor face
    ax.add_patch(Polygon([c000, c100, c110, c010], closed=True, facecolor="#CFCFD4", edgecolor="none", zorder=2))

    # Subtle internal back edges
    for a, b in [(c100, c110), (c010, c110), (c110, c111)]:
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#FFFFFF", lw=0.7, alpha=0.85, zorder=2.5)

    # 2. Smooth 3D surface mesh (painter's algorithm back-to-front)
    n_grid = 96
    s_vals = np.linspace(0.0, 1.0, n_grid + 1)
    t_vals = np.linspace(0.0, 1.0, n_grid + 1)

    def surf_z(s, t):
        # Smooth upward-curving saddle-like performance surface rising sharply at (1, 1)
        return 0.045 + 0.19 * (s + t) + 0.50 * (s * t)

    S, T = np.meshgrid(s_vals, t_vals, indexing="ij")
    Z = surf_z(S, T)
    V_min, V_max = 0.045, 0.925
    norm = Normalize(vmin=V_min, vmax=V_max)

    # Compute projected grid vertices
    Px = O[0] + S * v_s[0] + T * v_t[0] + Z * v_z[0]
    Py = O[1] + S * v_s[1] + T * v_t[1] + Z * v_z[1]

    # Build quads sorted back-to-front by (i + j) descending
    quads = []
    q_vals = []
    for i in range(n_grid):
        for j in range(n_grid):
            depth = -(i + j)
            quads.append((depth, i, j))
    quads.sort(key=lambda item: item[0])

    verts_list = []
    colors_list = []
    for _, i, j in quads:
        poly = [
            (Px[i, j], Py[i, j]),
            (Px[i + 1, j], Py[i + 1, j]),
            (Px[i + 1, j + 1], Py[i + 1, j + 1]),
            (Px[i, j + 1], Py[i, j + 1]),
        ]
        z_avg = 0.25 * (Z[i, j] + Z[i + 1, j] + Z[i + 1, j + 1] + Z[i, j + 1])
        verts_list.append(poly)
        colors_list.append(cmap(norm(z_avg)))

    poly_coll = PolyCollection(
        verts_list,
        facecolors=colors_list,
        edgecolors=colors_list,
        linewidths=0.35,
        antialiased=True,
        zorder=5,
    )
    ax.add_collection(poly_coll)

    # 3. Semi-transparent front frosted glass walls + crisp white box edges
    ax.add_patch(Polygon([c000, c100, c101, c001], closed=True, facecolor="#E8E8EC", edgecolor="none", alpha=0.25, zorder=8))
    ax.add_patch(Polygon([c000, c010, c011, c001], closed=True, facecolor="#EAEAEF", edgecolor="none", alpha=0.23, zorder=8))

    # White crisp cube frame edges on front/top/sides
    white_edges = [
        (c100, c101),
        (c010, c011),
        (c001, c101),
        (c001, c011),
        (c101, c111),
        (c011, c111),
        (c000, c001),
    ]
    for a, b in white_edges:
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#FFFFFF", lw=1.05, solid_capstyle="round", zorder=10)

    # 4. Three primary black coordinate axes with sleek stealth arrowheads
    s_end = proj(1.16, 0.0, 0.0)
    t_end = proj(0.0, 1.13, 0.0)
    z_end = proj(0.0, 0.0, 2.34)

    _draw_stealth_arrow(ax, c000, s_end, color="#0D0D0D", lw=1.60, head_len=0.034, head_w=0.0148, notch=0.32, zorder=15)
    _draw_stealth_arrow(ax, c000, t_end, color="#0D0D0D", lw=1.60, head_len=0.034, head_w=0.0148, notch=0.32, zorder=15)
    _draw_stealth_arrow(ax, c000, z_end, color="#0D0D0D", lw=1.60, head_len=0.037, head_w=0.0158, notch=0.32, zorder=15)

    # 5. Soft radial glow halo + crisp 5-pointed star ("本文方法") on the z-axis
    star_cx, star_cy = O[0], proj(0.0, 0.0, 1.98)[1]

    # Build radial RGBA glow adjusted for figure aspect ratio so halo is truly circular
    gw, gh = 220, 220
    gx = np.linspace(-1.0, 1.0, gw)
    gy = np.linspace(-1.0, 1.0, gh)
    GX, GY = np.meshgrid(gx, gy)
    GR = np.sqrt(GX**2 + GY**2)
    halo_alpha = np.exp(-(GR / 0.46) ** 1.65) * 0.45
    halo_alpha = np.where(GR <= 1.0, halo_alpha, 0.0)
    glow_rgb = matplotlib.colors.to_rgb(glow_color)
    glow_img = np.zeros((gh, gw, 4), dtype=float)
    glow_img[..., 0] = glow_rgb[0]
    glow_img[..., 1] = glow_rgb[1]
    glow_img[..., 2] = glow_rgb[2]
    glow_img[..., 3] = halo_alpha

    r_box_y = 0.112
    r_box_x = r_box_y * (fig_h / fig_w)
    ax.imshow(
        glow_img,
        extent=(star_cx - r_box_x, star_cx + r_box_x, star_cy - r_box_y, star_cy + r_box_y),
        origin="lower",
        aspect="auto",
        zorder=16,
    )

    # True circular 5-pointed star compensating for canvas aspect ratio (fig_w / fig_h)
    r_star_outer_y = 0.050
    r_star_inner_y = r_star_outer_y * 0.40
    raw_star = _star_vertices(0.0, 0.0, r_star_outer_y, r_star_inner_y, n_points=5, angle_offset_deg=90.0)
    star_verts = np.column_stack([star_cx + raw_star[:, 0] * (fig_h / fig_w), star_cy + raw_star[:, 1]])
    ax.add_patch(
        Polygon(
            star_verts,
            closed=True,
            facecolor=star_color,
            edgecolor="#FFFFFF",
            linewidth=1.1,
            joinstyle="miter",
            zorder=18,
        )
    )

    # 6. Labels (Chinese localized & domain-neutral)
    ax.text(O[0], z_end[1] + 0.020, "探测能力", fontsize=14.2, color="#111111", ha="center", va="bottom", zorder=22)
    ax.text(star_cx - 0.062, star_cy + 0.002, "本文方法", fontsize=13.5, color="#111111", ha="right", va="center", zorder=22)

    # Origin & infinity symbols
    ax.text(O[0], O[1] - 0.014, "0", fontsize=13.5, color="#111111", ha="center", va="top", zorder=22)
    ax.text(s_end[0] - 0.010, s_end[1] + 0.028, "∞", fontsize=14.0, color="#111111", ha="center", va="center", zorder=22)
    ax.text(t_end[0] + 0.024, t_end[1] + 0.016, "∞", fontsize=14.0, color="#111111", ha="left", va="center", zorder=22)

    # Rotated axis labels parallel to projected axis vectors (accounting for fig_w/fig_h)
    ang_s = np.rad2deg(np.arctan2(v_s[1] * fig_h, v_s[0] * fig_w))
    ang_s_text = ang_s + 180.0 if ang_s > 90.0 else ang_s  # keep upright left-to-right
    mid_s = O + 0.56 * v_s
    # Offset perpendicular downward-left
    ns_vec = np.array([v_s[1] * fig_h, -v_s[0] * fig_w])
    ns_vec /= np.linalg.norm(ns_vec)
    ns_off = np.array([-ns_vec[0] / fig_w, -ns_vec[1] / fig_h]) * 0.175
    ax.text(
        mid_s[0] + ns_off[0],
        mid_s[1] + ns_off[1],
        "空间维度积分",
        fontsize=12.8,
        color="#111111",
        ha="center",
        va="center",
        rotation=ang_s_text,
        rotation_mode="anchor",
        zorder=22,
    )

    ang_t = np.rad2deg(np.arctan2(v_t[1] * fig_h, v_t[0] * fig_w))
    mid_t = O + 0.54 * v_t
    nt_vec = np.array([v_t[1] * fig_h, -v_t[0] * fig_w])
    nt_vec /= np.linalg.norm(nt_vec)
    nt_off = np.array([nt_vec[0] / fig_w, nt_vec[1] / fig_h]) * 0.185
    ax.text(
        mid_t[0] + nt_off[0],
        mid_t[1] + nt_off[1],
        "时间维度积分",
        fontsize=12.8,
        color="#111111",
        ha="center",
        va="center",
        rotation=ang_t,
        rotation_mode="anchor",
        zorder=22,
    )

    # 7. Horizontal colorbar at bottom center
    cb_x0, cb_x1 = 0.308, 0.632
    cb_y0, cb_y1 = 0.068, 0.097
    cb_grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax.imshow(
        cb_grad,
        extent=(cb_x0, cb_x1, cb_y0, cb_y1),
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        zorder=20,
    )
    ax.add_patch(
        Polygon(
            [(cb_x0, cb_y0), (cb_x1, cb_y0), (cb_x1, cb_y1), (cb_x0, cb_y1)],
            closed=True,
            facecolor="none",
            edgecolor="#1E1E1E",
            linewidth=1.05,
            zorder=21,
        )
    )
    cb_yc = 0.5 * (cb_y0 + cb_y1)
    ax.text(cb_x0 - 0.018, cb_yc, "低", fontsize=13.5, color="#111111", ha="right", va="center", zorder=22)
    ax.text(cb_x1 + 0.018, cb_yc, "高", fontsize=13.5, color="#111111", ha="left", va="center", zorder=22)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
