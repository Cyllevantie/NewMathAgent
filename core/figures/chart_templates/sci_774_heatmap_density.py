# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.collections import PolyCollection
from matplotlib.patches import Arc, Circle, Ellipse, FancyArrowPatch, Polygon, Wedge
from matplotlib.transforms import Affine2D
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


def _mix_color(c1, c2, t):
    r1 = np.array(mcolors.to_rgb(c1))
    r2 = np.array(mcolors.to_rgb(c2))
    return tuple(np.clip((1.0 - t) * r1 + t * r2, 0.0, 1.0))


def _resolve_colors():
    """Return exact reference colors by default, or recolored palette when env flags are set."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        bloch_col = pal[0]
        rabi_col = pal[1]
        slab_base = pal[2]
        micro_base = pal[3]
        slab_side_front = _mix_color(slab_base, "#FFFFFF", 0.58)
        slab_side_right = _mix_color(slab_base, "#808FA0", 0.36)
        slab_grid_edge = _mix_color(slab_base, "#FFFFFF", 0.48)
        slab_tile_dark = _mix_color(slab_base, "#0F1E3D", 0.32)
        slab_tile_mid = slab_base
        ball_col = pal[0]
        micro_light = _mix_color(micro_base, "#FFFFFF", 0.22)
        micro_mid = micro_base
        micro_dark = _mix_color(micro_base, "#1F2418", 0.22)
        lens_outer = _mix_color(micro_base, "#B8B8C0", 0.55)
        lens_inner = _mix_color(pal[0], "#8C8CA2", 0.45)
        if cmap_name:
            density_cmap = plt.get_cmap(cmap_name)
        else:
            density_cmap = mcolors.LinearSegmentedColormap.from_list(
                "recolor_density",
                ["#FFFFFF", _mix_color(pal[0], "#FFFFFF", 0.58), pal[0], _mix_color(pal[0], "#07162E", 0.48)],
            )
    else:
        bloch_col = "#1B63AC"
        rabi_col = "#D42A2A"
        slab_tile_dark = "#344FA0"
        slab_tile_mid = "#5472B8"
        slab_grid_edge = "#A6BEE2"
        slab_side_front = "#AAC7E2"
        slab_side_right = "#8FAAC8"
        ball_col = "#1F7CB7"
        micro_light = "#F0F06E"
        micro_mid = "#E8E858"
        micro_dark = "#CCCC49"
        lens_outer = "#CBCBCE"
        lens_inner = "#8684A4"
        if cmap_name:
            density_cmap = plt.get_cmap(cmap_name)
        else:
            density_cmap = mcolors.LinearSegmentedColormap.from_list(
                "nature_od",
                [
                    (0.00, "#FFFFFF"),
                    (0.18, "#E2EEF8"),
                    (0.45, "#78ADD6"),
                    (0.76, "#1E66A6"),
                    (1.00, "#083A73"),
                ],
            )

    return dict(
        bloch=bloch_col,
        rabi=rabi_col,
        slab_tile_dark=slab_tile_dark,
        slab_tile_mid=slab_tile_mid,
        slab_grid_edge=slab_grid_edge,
        slab_side_front=slab_side_front,
        slab_side_right=slab_side_right,
        ball=ball_col,
        micro_light=micro_light,
        micro_mid=micro_mid,
        micro_dark=micro_dark,
        lens_outer=lens_outer,
        lens_inner=lens_inner,
        cmap=density_cmap,
    )


def _draw_arrow(ax, p0, p1, color="#111111", lw=1.6, ms=13, style="-|>", zorder=10):
    arr = FancyArrowPatch(
        p0,
        p1,
        arrowstyle=style,
        mutation_scale=ms,
        linewidth=lw,
        color=color,
        shrinkA=0,
        shrinkB=0,
        zorder=zorder,
    )
    ax.add_patch(arr)
    return arr


def _draw_bloch_sphere(
    ax,
    center,
    R,
    bloch_tip_rel,
    rabi_tip_rel,
    colors,
    show_phi_arc=False,
):
    cx, cy = center
    # Vertical grey meridian ellipse (slightly angled around Z)
    theta = np.linspace(0, 2 * np.pi, 240)
    # 3D tilt: elevation = 18 deg, camera views slightly from front-left
    tilt = 0.25
    # Equator: front solid black, back dotted grey
    th_front = np.linspace(np.pi, 2 * np.pi, 140)
    th_back = np.linspace(0, np.pi, 140)
    ax.plot(
        cx + R * np.cos(th_front),
        cy + R * tilt * np.sin(th_front),
        color="#111111",
        lw=1.35,
        zorder=15,
    )
    ax.plot(
        cx + R * np.cos(th_back),
        cy + R * tilt * np.sin(th_back),
        color="#8F949A",
        lw=1.1,
        ls=(0, (1.8, 2.5)),
        zorder=12,
    )

    # Tilted vertical meridian circle
    phi_m = np.deg2rad(-35)
    cos_p, sin_p = np.cos(phi_m), np.sin(phi_m)
    # Parametric great circle in XZ plane rotated by phi_m around Z, then viewed with elevation
    elev = np.deg2rad(14.5)
    t_vals = np.linspace(0, 2 * np.pi, 260)
    x3 = np.cos(t_vals) * cos_p
    y3 = np.cos(t_vals) * sin_p
    z3 = np.sin(t_vals)
    # Orthographic projection: screen x = x3, screen y = z3*cos(elev) - y3*sin(elev), depth = y3*cos(elev) + z3*sin(elev)
    sx = cx + R * x3
    sy = cy + R * (z3 * np.cos(elev) - y3 * np.sin(elev))
    depth = y3 * np.cos(elev) + z3 * np.sin(elev)
    front_mask = depth <= 0
    # Split contiguous segments for clean dotted/solid rendering
    for mask, col, ls, lw, zo in [
        (front_mask, "#8E939A", "-", 1.15, 13),
        (~front_mask, "#A5ABB2", (0, (1.5, 2.5)), 1.0, 11),
    ]:
        # Break jumps across wrap
        idx = np.where(mask)[0]
        if len(idx) == 0:
            continue
        splits = np.where(np.diff(idx) > 1)[0] + 1
        for seg in np.split(idx, splits):
            if len(seg) > 1:
                ax.plot(sx[seg], sy[seg], color=col, ls=ls, lw=lw, zorder=zo)

    # Outer sphere circle
    circ = Circle((cx, cy), R, facecolor="#FFFFFF", edgecolor="#111111", lw=1.65, zorder=10)
    ax.add_patch(circ)
    # Overlay crisp outer ring above meridians
    circ_edge = Circle((cx, cy), R, facecolor="none", edgecolor="#111111", lw=1.65, zorder=17)
    ax.add_patch(circ_edge)

    # Axes: Z up, Y right, X front-down-left, -X back-up-right
    ax.plot([cx, cx], [cy, cy + R + 18], color="#111111", lw=1.45, zorder=14)
    _draw_arrow(ax, (cx, cy + R + 14), (cx, cy + R + 27), color="#111111", lw=1.45, ms=12, zorder=18)
    ax.text(cx, cy + R + 40, r"$Z$", ha="center", va="center", fontsize=17, color="#111111", zorder=20)

    ax.plot([cx, cx + R + 18], [cy, cy], color="#111111", lw=1.45, zorder=14)
    _draw_arrow(ax, (cx + R + 14, cy), (cx + R + 27, cy), color="#111111", lw=1.45, ms=12, zorder=18)
    ax.text(cx + R + 40, cy, r"$Y$", ha="center", va="center", fontsize=17, color="#111111", zorder=20)

    # X axis direction (down-left)
    x_dir = np.array([-0.68, -0.73])
    x_dir /= np.linalg.norm(x_dir)
    p_x_back = (cx - x_dir[0] * (R + 12), cy - x_dir[1] * (R + 12))
    p_x_front = (cx + x_dir[0] * (R + 30), cy + x_dir[1] * (R + 30))
    ax.plot([p_x_back[0], cx], [p_x_back[1], cy], color="#222222", lw=1.2, zorder=12)
    _draw_arrow(ax, (cx, cy), p_x_front, color="#111111", lw=1.45, ms=12, zorder=18)
    ax.text(
        p_x_front[0] + x_dir[0] * 14,
        p_x_front[1] + x_dir[1] * 14,
        r"$X$",
        ha="center",
        va="center",
        fontsize=17,
        color="#111111",
        zorder=20,
    )

    # Optional azimuthal phi curved arrow on right sphere
    if show_phi_arc:
        th_arc = np.linspace(np.deg2rad(218), np.deg2rad(306), 80)
        rx, ry = R * 0.66, R * 0.44
        ax_pts = cx + rx * np.cos(th_arc)
        ay_pts = cy + ry * np.sin(th_arc) - 4
        ax.plot(ax_pts, ay_pts, color="#6A6F75", lw=1.55, zorder=19)
        _draw_arrow(
            ax,
            (ax_pts[-2], ay_pts[-2]),
            (ax_pts[-1], ay_pts[-1]),
            color="#6A6F75",
            lw=1.4,
            ms=11,
            zorder=20,
        )
        ax.text(cx + 2, cy - R * 0.56, r"$\phi$", ha="center", va="center", fontsize=17, color="#222222", zorder=21)

    # Rabi vector (red) and Bloch vector (blue)
    rabi_tip = (cx + rabi_tip_rel[0] * R, cy + rabi_tip_rel[1] * R)
    bloch_tip = (cx + bloch_tip_rel[0] * R, cy + bloch_tip_rel[1] * R)
    _draw_arrow(ax, (cx, cy), rabi_tip, color=colors["rabi"], lw=2.9, ms=15, zorder=22)
    _draw_arrow(ax, (cx, cy), bloch_tip, color=colors["bloch"], lw=2.9, ms=15, zorder=23)


def _draw_wavy_slab(ax, colors):
    """Draw the 3D oblique wavy quantum lattice slab with PolyCollection tiles."""
    # Base corners in oblique projection:
    # u runs along y-axis (front-left -> front-right), v runs along -x-axis (front -> back)
    p0 = np.array([28.0, 304.0])
    vec_u = np.array([314.0, -76.0])
    vec_v = np.array([150.0, 96.0])
    thickness = 46.0

    def wave_h(u, v):
        # Subtle two-period wave matching the original Nature lattice slab
        return 6.2 * np.cos(2.0 * np.pi * (u * 2.05 - 0.56)) + 1.1 * np.sin(2.0 * np.pi * v * 0.9)

    def proj(u, v, z=0.0):
        return p0 + u * vec_u + v * vec_v + np.array([0.0, z])

    nu, nv = 28, 15
    us = np.linspace(0.0, 1.0, nu + 1)
    vs = np.linspace(0.0, 1.0, nv + 1)

    rng = np.random.default_rng(774)
    polys = []
    facecolors = []
    for i in range(nu):
        for j in range(nv):
            u0, u1 = us[i], us[i + 1]
            v0, v1 = vs[j], vs[j + 1]
            h00 = wave_h(u0, v0)
            h10 = wave_h(u1, v0)
            h11 = wave_h(u1, v1)
            h01 = wave_h(u0, v1)
            quad = [proj(u0, v0, h00), proj(u1, v0, h10), proj(u1, v1, h11), proj(u0, v1, h01)]
            polys.append(quad)
            slope = (h10 - h00) * 0.08
            jitter = rng.uniform(-0.22, 0.24)
            t = np.clip(0.46 + slope + jitter + 0.14 * (v0 - 0.3), 0.0, 1.0)
            facecolors.append(_mix_color(colors["slab_tile_dark"], colors["slab_tile_mid"], t))

    pc = PolyCollection(
        polys,
        facecolors=facecolors,
        edgecolors=colors["slab_grid_edge"],
        linewidths=0.82,
        zorder=5,
    )
    ax.add_collection(pc)

    # Outer edge curves of the top surface
    u_fine = np.linspace(0.0, 1.0, 120)
    v_fine = np.linspace(0.0, 1.0, 60)
    front_top = np.array([proj(u, 0.0, wave_h(u, 0.0)) for u in u_fine])
    back_top = np.array([proj(u, 1.0, wave_h(u, 1.0)) for u in u_fine])
    right_top = np.array([proj(1.0, v, wave_h(1.0, v)) for v in v_fine])
    left_top = np.array([proj(0.0, v, wave_h(0.0, v)) for v in v_fine])

    # Front vertical wall (flat bottom shifted down by thickness)
    front_bot_r = proj(1.0, 0.0, -thickness)
    front_bot_l = proj(0.0, 0.0, -thickness)
    front_poly = np.vstack([front_top, [front_bot_r, front_bot_l]])
    ax.add_patch(Polygon(front_poly, closed=True, facecolor=colors["slab_side_front"], edgecolor="#111111", lw=1.35, zorder=6))

    # Right vertical wall
    right_bot_b = proj(1.0, 1.0, -thickness)
    right_poly = np.vstack([right_top, [right_bot_b, front_bot_r]])
    ax.add_patch(Polygon(right_poly, closed=True, facecolor=colors["slab_side_right"], edgecolor="#111111", lw=1.35, zorder=6))

    # Crisp back & left top edges
    ax.plot(back_top[:, 0], back_top[:, 1], color="#273258", lw=1.15, zorder=6)
    ax.plot(left_top[:, 0], left_top[:, 1], color="#273258", lw=1.15, zorder=6)

    # Small vertical drop edge shading along front corners
    ax.plot([front_bot_r[0], right_top[0, 0]], [front_bot_r[1], right_top[0, 1]], color="#111111", lw=1.3, zorder=7)

    # Landing coordinates for left and right Bloch sphere stems (wide separation)
    p_left = proj(0.14, 0.33, wave_h(0.14, 0.33))
    p_right = proj(0.86, 0.42, wave_h(0.86, 0.42))
    return p_left, p_right


def _make_density_image(mode, seed):
    """Synthesize realistic quantum-gas optical density 2D array (range ~ 0.0..1.18)."""
    rng = np.random.default_rng(seed)
    N = 260
    u = np.linspace(-1.0, 1.0, N)
    v = np.linspace(-1.0, 1.0, N)
    U, V = np.meshgrid(u, v)

    # Square cloud mask with soft edge (occupies ~54% width/height)
    edge_u = 1.0 / (1.0 + np.exp((np.abs(U) - 0.56) / 0.025))
    edge_v = 1.0 / (1.0 + np.exp((np.abs(V) - 0.55) / 0.025))
    box = edge_u * edge_v

    # Slightly thicker rim like original experimental density map
    rim = np.exp(-((np.maximum(np.abs(U) / 0.55, np.abs(V) / 0.54) - 0.90) / 0.12) ** 2) * box

    # Crisp multi-scale speckle noise matching real absorption-imaging grain
    noise_fine = rng.normal(0.0, 0.15, (N, N))
    noise_coarse = gaussian_filter(rng.normal(0.0, 0.34, (N, N)), sigma=1.15)

    # Screen-aligned nearly-horizontal tilted stripe coordinate (parallel to down-right edge)
    coord = 0.85 * U - 0.92 * V

    if mode == "uniform":
        sig = box * (0.68 + 0.28 * rim + 0.52 * noise_coarse) + 0.08 * np.abs(rng.normal(0, 0.65, (N, N)))
    elif mode == "stripe_mid":
        fringes = 0.5 + 0.5 * np.cos(2.0 * np.pi * (coord * 2.15 + 0.08))
        fringes = np.clip((fringes - 0.20) / 0.45, 0.0, 1.0)
        sig = box * fringes * (0.96 + 0.26 * rim + 0.48 * noise_coarse) + 0.06 * np.abs(rng.normal(0, 0.68, (N, N)))
    else:  # stripe_top
        fringes = 0.5 + 0.5 * np.cos(2.0 * np.pi * (coord * 2.15 - 0.36))
        fringes = np.clip((fringes - 0.22) / 0.42, 0.0, 1.0)
        sig = box * fringes * (1.00 + 0.26 * rim + 0.44 * noise_coarse) + 0.055 * np.abs(rng.normal(0, 0.68, (N, N)))

    sig = sig + noise_fine * (0.42 + 0.72 * box)
    # Faint background specks across the entire imaging plane
    bg_speck = np.clip(rng.normal(0.04, 0.06, (N, N)), 0.0, 0.28)
    return np.clip(np.maximum(sig, bg_speck), 0.0, 1.2)


def _draw_perspective_plane(ax, left_corner, vec_u, vec_v, img_data, cmap, label_text, show_scalebar=False, zbase=20):
    """Draw a rhombus imaging plane with an affine-transformed 2D density map."""
    L = np.array(left_corner, dtype=float)
    vu = np.array(vec_u, dtype=float)
    vv = np.array(vec_v, dtype=float)
    corners = np.array([L, L + vu, L + vu + vv, L + vv])

    # White backing rhombus
    ax.add_patch(Polygon(corners, closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=zbase))

    # Map unit square [0,1] x [0,1] -> parallelogram corners
    # x' = L[0] + vu[0]*x + vv[0]*y
    # y' = L[1] + vu[1]*x + vv[1]*y
    trans_aff = Affine2D().from_values(vu[0], vu[1], vv[0], vv[1], L[0], L[1]) + ax.transData
    im = ax.imshow(
        img_data,
        origin="lower",
        extent=(0.0, 1.0, 0.0, 1.0),
        cmap=cmap,
        vmin=0.0,
        vmax=1.2,
        interpolation="bilinear",
        zorder=zbase + 1,
        aspect="auto",
    )
    im.set_transform(trans_aff)

    # Clip image cleanly inside rhombus border
    clip_poly = Polygon(corners, closed=True, facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(clip_poly)
    im.set_clip_path(clip_poly)

    # Crisp black parallelogram outline
    ax.add_patch(Polygon(corners, closed=True, facecolor="none", edgecolor="#1A1A1A", lw=1.25, zorder=zbase + 3))

    # Plane label positioned inside left corner
    lbl_pt = L + 0.14 * vu + 0.36 * vv
    ax.text(lbl_pt[0], lbl_pt[1], label_text, ha="center", va="center", fontsize=17, color="#111111", zorder=zbase + 4)

    # Optional scale bar on top plane (nearly horizontal tilted slightly down-right)
    if show_scalebar:
        sb0 = L + 0.49 * vu + 0.72 * vv
        sb1 = L + 0.65 * vu + 0.87 * vv
        ax.plot([sb0[0], sb1[0]], [sb0[1], sb1[1]], color="#111111", lw=3.0, solid_capstyle="butt", zorder=zbase + 5)


def _draw_microscope(ax, colors):
    """Draw the high-resolution microscope objective cylinder and top lens collar."""
    cx = 762.0
    hw = 158.0  # cylinder half-width
    y_bot = 8.0
    y_cyl_top = 184.0
    y_collar_top = 234.0

    # Smooth horizontal cylindrical shading across body using vertical strips
    nx = 80
    xs = np.linspace(cx - hw, cx + hw, nx + 1)
    for i in range(nx):
        u = (i + 0.5) / nx  # 0 left -> 1 right
        if u < 0.25:
            col = _mix_color(colors["micro_mid"], colors["micro_light"], u / 0.25)
        elif u < 0.62:
            col = _mix_color(colors["micro_light"], colors["micro_mid"], (u - 0.25) / 0.37)
        else:
            col = _mix_color(colors["micro_mid"], colors["micro_dark"], (u - 0.62) / 0.38)
        ax.add_patch(
            mpatches.Rectangle(
                (xs[i], y_bot),
                xs[i + 1] - xs[i] + 0.4,
                y_cyl_top - y_bot,
                facecolor=col,
                edgecolor="none",
                zorder=2,
            )
        )

    # Tapered upper shoulder (frustum)
    hw_top = 128.0
    for i in range(nx):
        u0 = i / nx
        u1 = (i + 1) / nx
        um = 0.5 * (u0 + u1)
        if um < 0.25:
            col = _mix_color(colors["micro_mid"], colors["micro_light"], um / 0.25)
        elif um < 0.62:
            col = _mix_color(colors["micro_light"], colors["micro_mid"], (um - 0.25) / 0.37)
        else:
            col = _mix_color(colors["micro_mid"], colors["micro_dark"], (um - 0.62) / 0.38)
        xb0 = cx - hw + 2 * hw * u0
        xb1 = cx - hw + 2 * hw * u1
        xt0 = cx - hw_top + 2 * hw_top * u0
        xt1 = cx - hw_top + 2 * hw_top * u1
        poly = [(xb0, y_cyl_top - 0.4), (xb1 + 0.35, y_cyl_top - 0.4), (xt1 + 0.35, y_collar_top), (xt0, y_collar_top)]
        ax.add_patch(Polygon(poly, closed=True, facecolor=col, edgecolor="none", zorder=2))

    # Elliptical top rim where shoulder meets cylinder
    ax.add_patch(Ellipse((cx, y_cyl_top), width=2 * hw, height=62, facecolor="none", edgecolor="none", zorder=3))
    # Top metallic yellow shoulder cap and recessed silver/lavender lens aperture
    ax.add_patch(
        Ellipse(
            (cx, y_collar_top),
            width=2 * hw_top,
            height=58,
            facecolor=_mix_color(colors["micro_mid"], "#FFFFFF", 0.32),
            edgecolor="#B8B85A",
            lw=0.8,
            zorder=3,
        )
    )
    ax.add_patch(
        Ellipse(
            (cx, y_collar_top + 2),
            width=2 * hw_top * 0.78,
            height=44,
            facecolor=colors["lens_outer"],
            edgecolor="#7D7D85",
            lw=1.1,
            zorder=4,
        )
    )
    ax.add_patch(
        Ellipse(
            (cx, y_collar_top + 3),
            width=2 * hw_top * 0.68,
            height=36,
            facecolor=colors["lens_inner"],
            edgecolor="none",
            zorder=5,
        )
    )

    # Objective label
    ax.text(
        cx,
        74,
        "高分辨\n显微镜",
        ha="center",
        va="center",
        fontsize=21,
        fontweight="normal",
        linespacing=1.22,
        color="#111111",
        zorder=8,
    )


def _draw_rf_diagram(ax, colors):
    """Draw the panel c top quantum-state table, curved transition arrow, and RF field."""
    # Table lines
    ax.plot([616, 616], [620, 738], color="#111111", lw=1.6, zorder=15)
    ax.plot([552, 762], [696, 696], color="#111111", lw=1.6, zorder=15)

    # Table math labels
    ax.text(688, 718, r"$|F, m_F\rangle$", ha="center", va="center", fontsize=17.5, color="#111111", zorder=16)
    ax.text(584, 672, r"$|\uparrow\rangle$", ha="center", va="center", fontsize=18.5, color="#111111", zorder=16)
    ax.text(584, 636, r"$|\downarrow\rangle$", ha="center", va="center", fontsize=18.5, color="#111111", zorder=16)
    ax.text(688, 672, r"$|1, -1\rangle$", ha="center", va="center", fontsize=18.0, color="#111111", zorder=16)
    ax.text(688, 636, r"$|1,\;\;0\rangle$", ha="center", va="center", fontsize=18.0, color="#111111", zorder=16)

    # Curved double-headed arrow connecting the two states
    arr = FancyArrowPatch(
        (764, 677),
        (764, 630),
        connectionstyle="arc3,rad=-0.50",
        arrowstyle="<|-|>",
        mutation_scale=9.5,
        lw=1.45,
        color="#111111",
        zorder=16,
    )
    ax.add_patch(arr)

    # Red RF emitter dot + 4 concentric left-opening wave arcs
    dot_x, dot_y = 842.0, 654.0
    ax.add_patch(Circle((dot_x, dot_y), 4.2, facecolor=colors["rabi"], edgecolor=colors["rabi"], zorder=17))
    for rad in (12, 20, 28, 36):
        arc = Arc(
            (dot_x, dot_y),
            width=2 * rad,
            height=2 * rad,
            angle=0,
            theta1=136,
            theta2=224,
            color=colors["rabi"],
            lw=2.1,
            zorder=16,
        )
        ax.add_patch(arc)

    ax.text(862, 654, "射频场", ha="left", va="center", fontsize=19, color="#111111", zorder=16)


def _draw_colorbar(ax, colors):
    """Draw the optical density vertical colorbar (0 to 1.2) next to the stacked planes."""
    x0, y0, w, h = 969.0, 290.0, 23.0, 204.0
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    ax.imshow(
        grad,
        origin="lower",
        extent=(x0, x0 + w, y0, y0 + h),
        cmap=colors["cmap"],
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        zorder=35,
    )
    ax.add_patch(mpatches.Rectangle((x0, y0), w, h, facecolor="none", edgecolor="#1A1A1A", lw=1.25, zorder=36))

    # Ticks at 0, 0.5, 1.0 out of full height 1.2
    for val, lbl in [(0.0, "0"), (0.5, "0.5"), (1.0, "1.0")]:
        ty = y0 + (val / 1.2) * h
        if val > 0:
            ax.plot([x0 + w, x0 + w + 8], [ty, ty], color="#1A1A1A", lw=1.3, zorder=36)
        ax.text(x0 + w + 14, ty, lbl, ha="left", va="center", fontsize=15.5, color="#111111", zorder=37)

    ax.text(x0 + w * 0.35, y0 + h + 30, "光学\n密度", ha="center", va="center", fontsize=17.5, linespacing=1.18, color="#111111", zorder=37)


def _draw_panel_b(ax, colors):
    """Draw panel b: cosine potential curve with rolling blue ball, 2pi period, and hbar*Omega height."""
    x = np.linspace(40.0, 496.0, 500)
    y_mid = 94.0
    amp = 54.0
    x_peak1 = 62.0
    period = 196.0
    y = y_mid + amp * np.cos(2.0 * np.pi * (x - x_peak1) / period)
    ax.plot(x, y, color="#111111", lw=1.85, zorder=10)

    # Blue ball perched slightly above the descending slope
    xb = 104.0
    theta_b = 2.0 * np.pi * (xb - x_peak1) / period
    yb = y_mid + amp * np.cos(theta_b)
    dy_dx = -amp * (2.0 * np.pi / period) * np.sin(theta_b)
    tangent = np.array([1.0, dy_dx])
    tangent /= np.linalg.norm(tangent)
    normal = np.array([-tangent[1], tangent[0]])
    if normal[1] < 0:
        normal = -normal
    ball_r = 11.5
    ball_c = np.array([xb, yb]) + normal * (ball_r + 1.0)
    ax.add_patch(Circle(ball_c, ball_r, facecolor=colors["ball"], edgecolor="#111111", lw=1.15, zorder=12))
    # Subtle specular highlight on ball
    ax.add_patch(
        Circle(
            ball_c + np.array([-3.3, 3.6]),
            ball_r * 0.28,
            facecolor=_mix_color(colors["ball"], "#FFFFFF", 0.58),
            edgecolor="none",
            zorder=13,
        )
    )
    # Small tangent arrow pointing downhill
    arr_start = ball_c + tangent * (ball_r + 1.0) + np.array([0.0, -4.0])
    arr_end = arr_start + tangent * 27.0
    _draw_arrow(ax, arr_start, arr_end, color="#111111", lw=1.5, ms=11, zorder=13)

    # Small U-phi axes at bottom-left
    ox, oy = 39.0, 18.0
    _draw_arrow(ax, (ox, oy), (ox, oy + 48.0), color="#111111", lw=1.6, ms=12, zorder=12)
    _draw_arrow(ax, (ox, oy), (ox + 44.0, oy), color="#111111", lw=1.6, ms=12, zorder=12)
    ax.text(ox, oy + 62.0, r"$U$", ha="center", va="center", fontsize=17.5, color="#111111", zorder=13)
    ax.text(ox + 57.0, oy, r"$\phi$", ha="center", va="center", fontsize=17.5, color="#111111", zorder=13)

    # Horizontal 2*pi arrow between trough 1 and trough 2
    t1 = x_peak1 + 0.5 * period
    t2 = x_peak1 + 1.5 * period
    _draw_arrow(ax, (t1, 16.0), (t2, 16.0), color="#111111", lw=1.55, ms=12, style="<|-|>", zorder=12)
    ax.text(0.5 * (t1 + t2), 46.0, r"$2\pi$", ha="center", va="center", fontsize=17.5, color="#111111", zorder=13)

    # Vertical hbar*Omega arrow at peak 3
    p3 = x_peak1 + 2.0 * period
    y_trough = y_mid - amp
    y_peak = y_mid + amp
    _draw_arrow(ax, (p3, y_trough), (p3, y_peak), color="#111111", lw=1.55, ms=12, style="<|-|>", zorder=12)
    ax.text(p3 + 12.0, y_mid, r"$\hbar\Omega$", ha="left", va="center", fontsize=18.5, color="#111111", zorder=13)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    colors = _resolve_colors()

    W, H = 1056.0, 762.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible corner anchors to guarantee exact 1056:762 aspect ratio under bbox_inches='tight'
    ax.plot([0.5, W - 0.5], [0.5, H - 0.5], linestyle="none", marker=".", markersize=0.1, alpha=0.0)

    # Panel labels
    ax.text(10.0, 742.0, "a", ha="left", va="center", fontsize=22, fontweight="bold", color="#111111", zorder=40)
    ax.text(10.0, 150.0, "b", ha="left", va="center", fontsize=22, fontweight="bold", color="#111111", zorder=40)
    ax.text(536.0, 742.0, "c", ha="left", va="center", fontsize=22, fontweight="bold", color="#111111", zorder=40)

    # Top legend in panel a
    _draw_arrow(ax, (198.0, 730.0), (278.0, 730.0), color=colors["bloch"], lw=3.0, ms=14, zorder=30)
    ax.text(290.0, 730.0, "布洛赫矢量", ha="left", va="center", fontsize=17.5, color="#111111", zorder=30)
    _draw_arrow(ax, (198.0, 696.0), (278.0, 696.0), color=colors["rabi"], lw=3.0, ms=14, zorder=30)
    ax.text(290.0, 696.0, "拉比矢量", ha="left", va="center", fontsize=17.5, color="#111111", zorder=30)

    # 3D wavy lattice slab
    stem_l, stem_r = _draw_wavy_slab(ax, colors)

    # Vertical grey stems connecting slab surface to Bloch spheres
    ax.plot([stem_l[0], stem_l[0]], [stem_l[1], 492.0], color="#888C91", lw=2.3, zorder=8)
    ax.add_patch(Circle((stem_l[0], stem_l[1]), 4.2, facecolor="#111111", edgecolor="none", zorder=9))

    ax.plot([stem_r[0], stem_r[0]], [stem_r[1], 446.0], color="#888C91", lw=2.3, zorder=8)
    ax.add_patch(Circle((stem_r[0], stem_r[1]), 4.2, facecolor="#111111", edgecolor="none", zorder=9))

    # Left & Right Bloch spheres (wide horizontal spacing so Y never touches right sphere)
    _draw_bloch_sphere(
        ax,
        center=(stem_l[0], 576.0),
        R=84.0,
        bloch_tip_rel=(-0.74, -0.17),
        rabi_tip_rel=(-0.60, -0.64),
        colors=colors,
        show_phi_arc=False,
    )
    _draw_bloch_sphere(
        ax,
        center=(stem_r[0], 530.0),
        R=84.0,
        bloch_tip_rel=(0.59, -0.31),
        rabi_tip_rel=(-0.60, -0.64),
        colors=colors,
        show_phi_arc=True,
    )

    # Small (n, x, y) coordinate triad near bottom-left of slab (clear of both slab border and label b)
    tx, ty = 56.0, 200.0
    _draw_arrow(ax, (tx, ty), (tx, ty + 30.0), color="#111111", lw=1.6, ms=12, zorder=12)
    _draw_arrow(ax, (tx, ty), (tx - 22.0, ty - 15.0), color="#111111", lw=1.6, ms=12, zorder=12)
    _draw_arrow(ax, (tx, ty), (tx + 34.0, ty - 11.0), color="#111111", lw=1.6, ms=12, zorder=12)
    ax.text(tx - 15.0, ty + 27.0, r"$n$", ha="center", va="center", fontsize=17.0, color="#111111", zorder=13)
    ax.text(tx - 32.0, ty - 19.0, r"$x$", ha="center", va="center", fontsize=17.0, color="#111111", zorder=13)
    ax.text(tx + 47.0, ty - 13.0, r"$y$", ha="center", va="center", fontsize=17.0, color="#111111", zorder=13)

    # Panel b: Cosine potential curve
    _draw_panel_b(ax, colors)

    # Panel c: Microscope objective
    _draw_microscope(ax, colors)

    # Panel c: Three stacked perspective density planes (drawn bottom -> middle -> top for occlusion)
    img_bot = _make_density_image("uniform", seed=101)
    img_mid = _make_density_image("stripe_mid", seed=202)
    img_top = _make_density_image("stripe_top", seed=303)

    vu_plane = (196.0, 68.0)
    vv_plane = (146.0, -88.0)
    _draw_perspective_plane(
        ax, (574.0, 266.0), vu_plane, vv_plane, img_bot, colors["cmap"], r"$n_\uparrow$", show_scalebar=False, zbase=12
    )
    _draw_perspective_plane(
        ax, (574.0, 390.0), vu_plane, vv_plane, img_mid, colors["cmap"], r"$n_{-i}$", show_scalebar=False, zbase=18
    )
    _draw_perspective_plane(
        ax, (574.0, 514.0), vu_plane, vv_plane, img_top, colors["cmap"], r"$n_+$", show_scalebar=True, zbase=24
    )

    # Panel c: Colorbar & RF state-coupling diagram
    _draw_colorbar(ax, colors)
    _draw_rf_diagram(ax, colors)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.0)
    plt.close(fig)


if __name__ == "__main__":
    main()
