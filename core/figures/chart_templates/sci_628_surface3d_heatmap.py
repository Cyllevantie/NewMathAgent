# -*- coding: utf-8 -*-
"""
d00628: 磁振荡频谱热图、模拟分支曲线、波形/FFT瀑布图与三维费米面 (Nature 1:1 pure-code replication)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PolyCollection
from matplotlib.patches import FancyArrowPatch
import numpy as np
from scipy.interpolate import CubicSpline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return default reference palette or theme-recolored palette when env hooks are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    # Exact reference defaults
    cmap_a = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("magma")
    if pal_env or custom_env:
        pal = get_palette("auto")
        col_up = pal[0]
        col_dn = pal[1]
        col_plane = pal[2] if len(pal) > 2 else pal[0]
    else:
        col_up = "#BE453A"
        col_dn = "#31A5A5"
        col_plane = "#B44C8F"

    # 12 series colors (top blue -> bottom dark red) matching panels c & d
    default_12 = [
        "#3E4CB5", "#3C79CA", "#2EA4D6", "#29C2B6",
        "#2ED48B", "#52D83A", "#A8DE22", "#E6CE24",
        "#F59D20", "#F06A1A", "#DA3E14", "#B0220E",
    ]
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        series_12 = [mcolors.to_hex(cm(v)) for v in np.linspace(0.08, 0.92, 12)]
    elif pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 4:
            cm_lin = mcolors.LinearSegmentedColormap.from_list("custom_12", pal[:6])
            series_12 = [mcolors.to_hex(cm_lin(v)) for v in np.linspace(0.0, 1.0, 12)]
        else:
            series_12 = [pal[i % len(pal)] for i in range(12)]
    else:
        series_12 = default_12

    return {
        "is_recolor": is_recolor,
        "cmap_a": cmap_a,
        "col_up": col_up,
        "col_dn": col_dn,
        "col_plane": col_plane,
        "series_12": series_12,
    }


def _build_panel_a_map(rng):
    """Synthesize realistic high-resolution experimental FFT frequency heatmap (Panel a)."""
    nx, ny = 360, 280
    u = np.linspace(-1.0, 1.0, nx)
    f = np.linspace(2.5, 4.5, ny)
    U, F = np.meshgrid(u, f)
    au = np.abs(U)

    # Primary bright ridge spline (symmetric in |u|)
    u_ctrl = np.array([0.00, 0.08, 0.18, 0.30, 0.44, 0.56, 0.66, 0.72, 0.78, 0.88, 1.00])
    f_ctrl = np.array([4.04, 3.99, 3.74, 3.43, 3.24, 3.23, 3.38, 3.60, 3.36, 3.12, 2.91])
    f_main = CubicSpline(u_ctrl, f_ctrl)(au)

    # Secondary upper broader cloud near center
    u_sec = np.array([0.00, 0.12, 0.28, 0.45, 0.62, 0.78, 1.00])
    f_sec = np.array([4.02, 3.96, 3.85, 3.72, 3.62, 3.55, 3.50])
    f_upper = CubicSpline(u_sec, f_sec)(au)

    # Base vertical FFT streakiness (authentic experimental angular-sweep look)
    col_noise = rng.normal(0.0, 1.0, size=(1, nx))
    col_smooth = np.convolve(col_noise[0], np.ones(3) / 3.0, mode="same")[None, :]
    fine_noise = rng.normal(0.0, 1.0, size=(ny, nx))
    # Smooth vertically more than horizontally to produce crisp vertical harmonic streaks
    ky = np.exp(-0.5 * (np.arange(-12, 13) / 5.5) ** 2)
    ky /= ky.sum()
    kx = np.exp(-0.5 * (np.arange(-4, 5) / 1.4) ** 2)
    kx /= kx.sum()
    streak = np.apply_along_axis(lambda v: np.convolve(v, ky, mode="same"), 0, fine_noise)
    streak = np.apply_along_axis(lambda v: np.convolve(v, kx, mode="same"), 1, streak)
    streak = (streak - streak.min()) / (streak.max() - streak.min() + 1e-12)

    # Background vertical ribbed intensity (richer indigo-magenta experimental glow matching reference)
    bg_rib = 0.21 + 0.26 * streak + 0.065 * np.abs(np.cos(21.0 * U + 0.35))
    bg_rib += 0.055 * np.abs(np.sin(37.0 * U - 0.6)) * (0.4 + 0.6 * np.cos(10.0 * F) ** 2)
    bg_rib += 0.09 * np.exp(-0.5 * ((au - 0.72) / 0.04) ** 2) * np.exp(-0.5 * ((F - 3.60) / 0.42) ** 2)
    bg_rib += 0.06 * np.exp(-0.5 * ((au - 0.0) / 0.16) ** 2) * (0.5 + 0.5 * np.cos(110.0 * U))
    bg_rib *= (0.86 + 0.28 * (col_smooth - col_smooth.min()) / (np.ptp(col_smooth) + 1e-12))

    # Main bright ridge width narrows slightly near edges and blooms at center
    sigma_main = 0.062 + 0.048 * np.exp(-0.5 * (au / 0.18) ** 2) + 0.018 * np.exp(-0.5 * ((au - 0.72) / 0.04) ** 2)
    amp_main = 0.62 + 0.24 * np.exp(-0.5 * (au / 0.16) ** 2) + 0.14 * np.exp(-0.5 * ((au - 0.72) / 0.035) ** 2)
    # Slight dip at node valley edges
    amp_main *= (1.0 - 0.08 * np.exp(-0.5 * ((au - 0.58) / 0.09) ** 2))
    ridge_main = amp_main * np.exp(-0.5 * ((F - f_main) / sigma_main) ** 2)

    # Secondary upper lobe between center and ±0.5 (stronger like reference upper cloud)
    amp_upper = 0.30 * np.exp(-0.5 * (au / 0.36) ** 2) * (1.0 - 0.45 * np.exp(-0.5 * (au / 0.08) ** 2))
    ridge_upper = amp_upper * np.exp(-0.5 * ((F - f_upper) / 0.15) ** 2)

    # Subtle vertical cusp spikes directly at u = ±0.72 and center u = ±0.035
    cusp_side = 0.26 * np.exp(-0.5 * ((au - 0.72) / 0.019) ** 2) * np.exp(-0.5 * ((F - 3.60) / 0.22) ** 2)
    cusp_mid_sides = 0.22 * (
        np.exp(-0.5 * ((au - 0.042) / 0.017) ** 2)
        * np.exp(-0.5 * ((F - 3.55) / 0.62) ** 2)
    )
    # Characteristic thin dark vertical interference slit right at u = 0 below the peak
    center_slit = 1.0 - 0.56 * np.exp(-0.5 * (U / 0.012) ** 2) * (1.0 / (1.0 + np.exp((F - 3.92) / 0.08)))
    # Subtle side vertical dark interference grooves around |u| = 0.075
    side_groove = 1.0 - 0.32 * np.exp(-0.5 * ((au - 0.075) / 0.014) ** 2) * (1.0 / (1.0 + np.exp((F - 3.90) / 0.12)))

    # Modulate ridge faintly along u to mirror discrete angular slices
    slice_mod = 1.0 + 0.11 * np.sin(58.0 * U) * np.cos(14.0 * F + 2.0 * U)
    img = (bg_rib + ridge_main * slice_mod + ridge_upper + cusp_side + cusp_mid_sides)
    img *= center_slit * side_groove

    # Soft faint low-frequency sidelobe below main ridge
    low_side = 0.14 * np.exp(-0.5 * ((F - (f_main - 0.24)) / 0.12) ** 2) * (0.4 + 0.6 * streak)
    img += low_side

    # Slight extra darkening in top corners (near f > 4.2, |u| > 0.4)
    corner_fade = 1.0 - 0.22 * (1.0 / (1.0 + np.exp(-(F - 4.18) / 0.16))) * (1.0 / (1.0 + np.exp(-(au - 0.38) / 0.18)))
    img *= corner_fade

    # Subtle bright horizontal harmonic noise bands at the very center around 2.6-3.9
    img += 0.10 * np.exp(-0.5 * ((au - 0.018) / 0.013) ** 2) * (0.5 + 0.5 * np.sin(24.0 * F)) * (F < 3.95)
    img = np.clip((img - 0.06) / 0.94, 0.0, 1.0)
    # Gamma shaping to match rich dark-purple-to-cream magma contrast
    img = np.power(img, 0.92)
    return u, f, img


def _build_panel_b_curves():
    """Return symmetric Up/Dn simulated frequency branches over x in [-1, 1]."""
    x_pos = np.array([0.00, 0.06, 0.14, 0.23, 0.34, 0.44, 0.54, 0.64, 0.74, 0.84, 0.93, 1.00])
    # Up (red) branch: touches center peak 3.39, dips to 3.31 at 0.23, peaks 3.55 at 0.54, drops to 2.56 at 1.0
    y_up_pos = np.array([3.39, 3.37, 3.33, 3.31, 3.36, 3.46, 3.55, 3.36, 3.04, 2.75, 2.60, 2.56])
    # Dn (teal) branch: touches center peak 3.39, drops to 2.81 at 0.44, rises to 3.92 at 1.0
    y_dn_pos = np.array([3.39, 3.32, 3.16, 2.98, 2.84, 2.81, 2.92, 3.11, 3.34, 3.60, 3.82, 3.92])

    x_full = np.concatenate([-x_pos[:0:-1], x_pos])
    cs_up = CubicSpline(x_full, np.concatenate([y_up_pos[:0:-1], y_up_pos]), bc_type="natural")
    cs_dn = CubicSpline(x_full, np.concatenate([y_dn_pos[:0:-1], y_dn_pos]), bc_type="natural")

    xs = np.linspace(-1.0, 1.0, 61)
    # Slightly denser visual dots like reference
    return xs, cs_up(xs), cs_dn(xs)


def _draw_panel_e(ax, col_up, col_dn, col_plane):
    """Render Panel e: 3D hexagonal Brillouin zone, fluted hourglass surface, intersecting planes & axes."""
    ax.set_aspect("equal")
    ax.axis("off")

    # Camera basis (orthographic with nearly front-on hexagonal symmetry matching reference)
    elev = np.deg2rad(16.0)
    azim = np.deg2rad(-82.0)
    # Forward view vector pointing from origin toward camera
    cam = np.array([
        np.cos(elev) * np.cos(azim),
        np.cos(elev) * np.sin(azim),
        np.sin(elev),
    ])
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(world_up, cam)
    right /= np.linalg.norm(right)
    up = np.cross(cam, right)
    up /= np.linalg.norm(up)

    def proj(pts):
        """Project (..., 3) -> (..., 2) and depth (larger = closer to camera)."""
        p = np.asarray(pts, dtype=float)
        x2 = np.dot(p, right)
        y2 = np.dot(p, up)
        z2 = np.dot(p, cam)
        return x2, y2, z2

    # Key lighting vector (from upper-left-front)
    light = np.array([-0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)

    # Hexagonal prism dimensions
    R_hex = 0.96
    z_top, z_bot = 0.86, -0.86
    hex_ang = np.deg2rad(np.arange(0, 360, 60))
    hex_xy = np.column_stack([R_hex * np.cos(hex_ang), R_hex * np.sin(hex_ang)])

    def make_quad_patch(corners, facecolor, edgecolor="none", lw=0.0, alpha=1.0):
        px, py, pz = proj(corners)
        verts = np.column_stack([px, py])
        return float(np.mean(pz)), verts, facecolor, edgecolor, lw, alpha

    # Helper to split a plane along y_cam = 0 (approx z_depth = 0) into back & front halves
    def split_plane_polys(u_vec, v_vec, u_lim, v_lim, nu=12, nv=12):
        us = np.linspace(u_lim[0], u_lim[1], nu + 1)
        vs = np.linspace(v_lim[0], v_lim[1], nv + 1)
        back, front = [], []
        for i in range(nu):
            for j in range(nv):
                c = np.array([
                    us[i] * u_vec + vs[j] * v_vec,
                    us[i + 1] * u_vec + vs[j] * v_vec,
                    us[i + 1] * u_vec + vs[j + 1] * v_vec,
                    us[i] * u_vec + vs[j + 1] * v_vec,
                ])
                _, _, dz = proj(c)
                if np.mean(dz) < 0:
                    back.append(c)
                else:
                    front.append(c)
        return back, front

    # 1. Back translucent vertical gray planes (3 symmetry planes separated by 60 deg)
    gray_plane_rgb = mcolors.to_rgb("#C9C9CC")
    plane_z_lim = (-1.18, 1.18)
    plane_r_lim = (-1.28, 1.28)
    vert_back, vert_front = [], []
    for deg in [0.0, 60.0, 120.0]:
        rad = np.deg2rad(deg)
        u_v = np.array([np.cos(rad), np.sin(rad), 0.0])
        v_v = np.array([0.0, 0.0, 1.0])
        b, f = split_plane_polys(u_v, v_v, plane_r_lim, plane_z_lim, nu=10, nv=8)
        vert_back.extend(b)
        vert_front.extend(f)

    # 2. Horizontal gray plane (z=0)
    h_back, h_front = split_plane_polys(
        np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]),
        (-1.26, 1.26), (-1.26, 1.26), nu=12, nv=12
    )

    # 3. Tilted magenta plane cutting through waist
    tilt = np.deg2rad(7.5)
    t_dir = np.array([1.0, 0.0, 0.0])
    t_perp = np.array([0.0, 1.0, 0.0])
    u_tilt = np.cos(tilt) * t_dir + np.sin(tilt) * np.array([0.0, 0.0, 1.0])
    v_tilt = t_perp
    m_back, m_front = split_plane_polys(u_tilt, v_tilt, (-1.42, 1.42), (-1.38, 1.38), nu=12, nv=12)

    # Build back polygon layer
    def draw_quads(quads, rgb, alpha, edge_rgba="none", lw=0.0, zord=1):
        if not quads:
            return
        polys = [proj(q) for q in quads]
        verts = [np.column_stack([x, y]) for x, y, _ in polys]
        pc = PolyCollection(verts, facecolors=(rgb[0], rgb[1], rgb[2], alpha),
                            edgecolors=edge_rgba, linewidths=lw, zorder=zord, antialiased=True)
        ax.add_collection(pc)

    # Draw back gray vertical planes & horizontal plane
    draw_quads(vert_back, gray_plane_rgb, 0.24, zord=1)
    draw_quads(h_back, gray_plane_rgb, 0.26, zord=2)

    # Back prism wireframe edges
    def draw_hex_edges(which="back", zord=3):
        segs = []
        # Vertical edges
        for i in range(6):
            p0 = np.array([hex_xy[i, 0], hex_xy[i, 1], z_bot])
            p1 = np.array([hex_xy[i, 0], hex_xy[i, 1], z_top])
            segs.append((p0, p1))
        # Top and bottom edges
        for i in range(6):
            j = (i + 1) % 6
            segs.append((np.array([hex_xy[i, 0], hex_xy[i, 1], z_top]),
                         np.array([hex_xy[j, 0], hex_xy[j, 1], z_top])))
            segs.append((np.array([hex_xy[i, 0], hex_xy[i, 1], z_bot]),
                         np.array([hex_xy[j, 0], hex_xy[j, 1], z_bot])))
        for p0, p1 in segs:
            pts = np.vstack([p0, p1])
            px, py, pz = proj(pts)
            mid_z = float(np.mean(pz))
            if (which == "back" and mid_z < -0.10) or (which == "front" and mid_z >= -0.10):
                ax.plot(px, py, color="#1A1A1A", lw=0.95 if which == "front" else 0.72,
                        alpha=0.95 if which == "front" else 0.62, zorder=zord, solid_capstyle="round")

    draw_hex_edges("back", zord=3)

    # Draw back half of tilted magenta plane
    pink_rgb = mcolors.to_rgb(col_plane)
    draw_quads(m_back, pink_rgb, 0.42, zord=4)
    # Outline back border of magenta plane
    mc_corners = np.array([
        -1.42 * u_tilt - 1.38 * v_tilt,
        1.42 * u_tilt - 1.38 * v_tilt,
        1.42 * u_tilt + 1.38 * v_tilt,
        -1.42 * u_tilt + 1.38 * v_tilt,
    ])
    for i in range(4):
        p0, p1 = mc_corners[i], mc_corners[(i + 1) % 4]
        px, py, pz = proj(np.vstack([p0, p1]))
        if np.mean(pz) < 0:
            ax.plot(px, py, color=col_plane, lw=0.85, alpha=0.55, zorder=4.2)

    # 4. Sculpted 3D fluted hourglass Fermi surface (depth-sorted quads with Phong shading)
    nz_s, nphi_s = 56, 72
    z_max_s = 0.57
    zs = np.linspace(-z_max_s, z_max_s, nz_s)
    phis = np.linspace(0.0, 2.0 * np.pi, nphi_s, endpoint=False)
    Z, P = np.meshgrid(zs, phis, indexing="ij")

    # Classic pinched dogbone/hourglass radial profile with flared upper/lower crowns
    zn = Z / z_max_s
    r_base = 0.128 + 0.235 * (np.abs(zn) ** 1.38) + 0.042 * np.exp(-((np.abs(zn) - 0.85) / 0.16) ** 2)
    # Subtle smooth rounded taper right at the very top/bottom caps
    cap_pinch = 1.0 - 0.10 * np.power(np.maximum(np.abs(zn) - 0.86, 0.0) / 0.14, 2.0)
    r_base *= cap_pinch
    # 6-fold azimuthal corrugation (3 red + 3 teal alternating lobes)
    corrug = 0.21 * (0.45 + 0.55 * np.abs(zn)) * np.cos(6.0 * (P + np.deg2rad(0.0)))
    # Slight waist pinch modulation at the neck (z ≈ 0)
    waist_mod = 0.88 + 0.12 * (zn ** 2)
    R = r_base * waist_mod * (1.0 + corrug)

    X = R * np.cos(P)
    Y = R * np.sin(P)

    rgb_up = np.array(mcolors.to_rgb(col_up))
    rgb_dn = np.array(mcolors.to_rgb(col_dn))
    rgb_inner = np.array(mcolors.to_rgb("#262226"))

    # Collect surface facets + inner dark rim cavity
    surf_faces = []
    for i in range(nz_s - 1):
        for j in range(nphi_s):
            jn = (j + 1) % nphi_s
            q = np.array([
                [X[i, j], Y[i, j], Z[i, j]],
                [X[i, jn], Y[i, jn], Z[i, jn]],
                [X[i + 1, jn], Y[i + 1, jn], Z[i + 1, jn]],
                [X[i + 1, j], Y[i + 1, j], Z[i + 1, j]],
            ])
            e1 = q[1] - q[0]
            e2 = q[3] - q[0]
            n = np.cross(e1, e2)
            nn = np.linalg.norm(n)
            if nn < 1e-12:
                continue
            n /= nn
            # Outward orientation check
            center = q.mean(axis=0)
            if n[0] * center[0] + n[1] * center[1] < 0:
                n = -n
            # Backface culling slightly generous for crisp outer silhouette
            if np.dot(n, cam) < -0.18:
                continue
            # Phong shading
            ndotl = max(0.0, float(np.dot(n, light)))
            half_v = light + cam
            half_v /= np.linalg.norm(half_v)
            spec = max(0.0, float(np.dot(n, half_v))) ** 18
            # Slight ambient occlusion darkening near waist
            ao = 0.78 + 0.22 * min(1.0, abs(center[2]) / 0.32)
            shade = (0.38 + 0.62 * ndotl) * ao

            # Alternating 3 red + 3 teal vertical lobes
            phi_mid = 0.5 * (phis[j] + (phis[jn] if jn > j else phis[j] + 2 * np.pi / nphi_s))
            sector = np.sin(3.0 * phi_mid)
            base_c = rgb_up if sector >= 0 else rgb_dn
            fc = np.clip(base_c * shade + 0.16 * spec, 0.0, 1.0)
            px, py, pz = proj(q)
            surf_faces.append((float(np.mean(pz)), np.column_stack([px, py]), fc))

    # Add inner recessed concave top cap so the open crown looks genuinely hollow
    z_cap = z_max_s
    r_inner_ring = 0.58 * R[-1, :]
    for j in range(nphi_s):
        jn = (j + 1) % nphi_s
        q_in = np.array([
            [X[-1, j], Y[-1, j], z_cap],
            [X[-1, jn], Y[-1, jn], z_cap],
            [r_inner_ring[jn] * np.cos(phis[jn]), r_inner_ring[jn] * np.sin(phis[jn]), z_cap - 0.10],
            [r_inner_ring[j] * np.cos(phis[j]), r_inner_ring[j] * np.sin(phis[j]), z_cap - 0.10],
        ])
        px, py, pz = proj(q_in)
        phi_mid = phis[j]
        base_c = rgb_up if np.sin(3.0 * phi_mid) >= 0 else rgb_dn
        fc = np.clip(0.55 * base_c + 0.25 * rgb_inner, 0.0, 1.0)
        surf_faces.append((float(np.mean(pz)) - 0.02, np.column_stack([px, py]), fc))

    # Center dark hollow disc inside top crown
    disc_pts = np.column_stack([
        r_inner_ring * np.cos(phis),
        r_inner_ring * np.sin(phis),
        np.full(nphi_s, z_cap - 0.10),
    ])
    dpx, dpy, dpz = proj(disc_pts)
    surf_faces.append((float(np.mean(dpz)) - 0.05, np.column_stack([dpx, dpy]), np.array([0.16, 0.14, 0.16])))

    # Sort back to front
    surf_faces.sort(key=lambda t: t[0])
    # Split surface into behind waist-dot/arrow (drawn now) and draw as one clean PolyCollection
    s_verts = [t[1] for t in surf_faces]
    s_cols = [t[2] for t in surf_faces]
    pc_surf = PolyCollection(s_verts, facecolors=s_cols, edgecolors=s_cols, linewidths=0.22,
                             zorder=5, antialiased=True)
    ax.add_collection(pc_surf)

    # 5. Bold dark arrow cutting through tilted plane + black dot at front-left
    arrow_start = np.array([-0.10, -0.05, 0.0])
    arrow_end = 1.24 * u_tilt + 0.10 * v_tilt
    ax_p0 = proj(arrow_start)
    ax_p1 = proj(arrow_end)
    arr = FancyArrowPatch((ax_p0[0], ax_p0[1]), (ax_p1[0], ax_p1[1]),
                          arrowstyle="-|>,head_length=6.0,head_width=3.2",
                          color="#261B22", lw=2.3, zorder=6.5)
    ax.add_patch(arr)

    # Front-left reference dot on the waist plane + short pointer stem down-left
    dot_p = -0.34 * u_tilt - 0.72 * v_tilt
    dot_origin = np.array([0.0, 0.0, 0.0])
    dp0, dp1 = proj(dot_origin), proj(dot_p)
    ax.plot([dp0[0], dp1[0]], [dp0[1], dp1[1]], color="#1B1B1B", lw=1.6, zorder=6.4)
    ax.scatter([dp1[0]], [dp1[1]], s=24, color="#111111", zorder=7.5)

    # 6. Front translucent halves of tilted magenta plane, horizontal gray plane & vertical gray planes
    draw_quads(m_front, pink_rgb, 0.34, zord=7)
    for i in range(4):
        p0, p1 = mc_corners[i], mc_corners[(i + 1) % 4]
        px, py, pz = proj(np.vstack([p0, p1]))
        if np.mean(pz) >= 0:
            ax.plot(px, py, color=col_plane, lw=1.05, alpha=0.80, zorder=7.2)

    draw_quads(h_front, gray_plane_rgb, 0.12, zord=8)
    draw_quads(vert_front, gray_plane_rgb, 0.13, zord=9)

    # Front crisp hexagonal prism edges
    draw_hex_edges("front", zord=10)

    # Set clean bounds leaving room for coordinate triad at bottom-left
    ax.set_xlim(-1.55, 1.55)
    ax.set_ylim(-1.60, 1.32)

    # 7. Crisp coordinate triad (a, ab, c) at bottom-left
    o = np.array([-0.86, -1.24])
    ax_len = 0.50
    triad = [
        (o, o + np.array([0.0, ax_len]), "$c$", (0.0, 0.09), "center", "bottom"),
        (o, o + np.array([ax_len, 0.0]), "$ab$", (0.0, -0.09), "center", "top"),
        (o, o + np.array([-0.24, -0.26]), "$a$", (-0.06, -0.04), "right", "top"),
    ]
    for p0, p1, lbl, off, ha, va in triad:
        arr_t = FancyArrowPatch(p0, p1, arrowstyle="-|>,head_length=4.5,head_width=2.6",
                                color="#111111", lw=1.15, zorder=12)
        ax.add_patch(arr_t)
        ax.text(p1[0] + off[0], p1[1] + off[1], lbl, fontsize=10.5, ha=ha, va=va,
                color="#111111", zorder=12)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    cols = _resolve_colors()

    # Exact reference aspect ratio: 1735 / 1597 = 1.0864
    fig = plt.figure(figsize=(10.0, 9.205), facecolor="#FFFFFF")

    # Exact panel rectangles matched to reference layout
    ax_a = fig.add_axes([0.070, 0.592, 0.368, 0.368])
    ax_b = fig.add_axes([0.576, 0.592, 0.368, 0.368])
    ax_c = fig.add_axes([0.070, 0.140, 0.292, 0.352])
    ax_d = fig.add_axes([0.422, 0.140, 0.184, 0.352])
    ax_e = fig.add_axes([0.620, 0.088, 0.372, 0.415])

    # Panel letters (bold lowercase sans, aligned cleanly to reference positions)
    letter_kw = dict(fontsize=13.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.008, 0.990, "a", **letter_kw)
    fig.text(0.514, 0.990, "b", **letter_kw)
    fig.text(0.008, 0.518, "c", **letter_kw)
    fig.text(0.410, 0.518, "d", **letter_kw)
    fig.text(0.618, 0.518, "e", **letter_kw)

    # =========================================================================
    # Panel a: Experimental Frequency Heatmap
    # =========================================================================
    u_a, f_a, map_a = _build_panel_a_map(rng)
    ax_a.imshow(map_a, extent=[-1.0, 1.0, 2.5, 4.5], origin="lower",
                aspect="auto", cmap=cols["cmap_a"], vmin=0.0, vmax=1.0, interpolation="bicubic")
    ax_a.set_xlim(-1.0, 1.0)
    ax_a.set_ylim(2.5, 4.5)
    ax_a.set_yticks([2.5, 3.0, 3.5, 4.0, 4.5])
    ax_a.set_yticklabels(["2.5", "3.0", "3.5", "4.0", "4.5"], fontsize=9.5)
    ax_a.set_ylabel("频率 (kT)", fontsize=10.5, labelpad=4)

    ax_a.set_xticks([-0.56, 0.0, 0.56])
    ax_a.set_xticklabels(["(80°, -45°)", "(90°, 0°)", "(80°, 45°)"], fontsize=9.2)
    ax_a.set_xlabel(r"$\mathbf{\alpha}\ (\theta^\circ, \varphi^\circ)$", fontsize=10.5, labelpad=4)
    ax_a.tick_params(axis="both", direction="in", length=3.8, width=0.8, color="#222222",
                     top=False, right=False, pad=4)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    # Right twin y-axis for cross-sectional area A_perp (F = 10.474 * A_perp)
    conv = 10.474
    ax_ar = ax_a.twinx()
    ax_ar.set_ylim(2.5 / conv, 4.5 / conv)
    ax_ar.set_yticks([0.3, 0.4])
    ax_ar.set_yticklabels(["0.3", "0.4"], fontsize=9.5)
    ax_ar.set_ylabel(r"$\mathcal{A}_{\perp}\ (\mathrm{\AA}^{-2})$", fontsize=10.5, labelpad=6)
    ax_ar.tick_params(axis="y", direction="in", length=3.8, width=0.8, color="#222222", pad=4)
    for sp in ["top", "left", "bottom"]:
        ax_ar.spines[sp].set_visible(False)
    ax_ar.spines["right"].set_linewidth(0.85)
    ax_ar.spines["right"].set_color("#222222")

    # Top x-axis single tick label "a"
    ax_at = ax_a.twiny()
    ax_at.set_xlim(-1.0, 1.0)
    ax_at.set_xticks([0.0])
    ax_at.set_xticklabels([r"$a$"], fontsize=10.5)
    ax_at.tick_params(axis="x", direction="out", length=4.2, width=0.85, color="#222222", pad=3)
    for sp in ["left", "right", "bottom"]:
        ax_at.spines[sp].set_visible(False)
    ax_at.spines["top"].set_linewidth(0.85)
    ax_at.spines["top"].set_color("#222222")

    # White annotations inside Panel a
    ax_a.text(0.66, 4.30, "实测数据", color="#FFFFFF", fontsize=10.2, ha="center", va="center")
    node_specs = [(-0.72, 3.84, 3.65), (0.0, 4.24, 4.05), (0.72, 3.84, 3.65)]
    for nx_pos, yt, ya in node_specs:
        ax_a.annotate("节点", xy=(nx_pos, ya), xytext=(nx_pos, yt),
                      color="#FFFFFF", fontsize=9.5, ha="center", va="bottom",
                      arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=0.95, mutation_scale=9))

    # Vertical double arrow for Delta A_perp
    ax_a.annotate("", xy=(0.49, 3.84), xytext=(0.49, 3.31),
                  arrowprops=dict(arrowstyle="<->", color="#FFFFFF", lw=1.0, mutation_scale=9))
    ax_a.text(0.45, 3.57, r"$\Delta\mathcal{A}_{\perp}$", color="#FFFFFF", fontsize=10.0,
              ha="right", va="center")

    # Bottom horizontal arrows separating nodal / non-nodal regimes
    y_bar = 2.615
    for x0, x1 in [(-0.99, -0.725), (-0.715, -0.005), (0.005, 0.715), (0.725, 0.99)]:
        arr_st = "<->" if (x1 - x0) > 0.4 else ("->" if x0 < 0 else "<-")
        ax_a.annotate("", xy=(x1, y_bar), xytext=(x0, y_bar),
                      arrowprops=dict(arrowstyle=arr_st, color="#FFFFFF", lw=0.9, mutation_scale=8))
    for xv in [-0.72, 0.0, 0.72]:
        ax_a.plot([xv, xv], [y_bar - 0.045, y_bar + 0.045], color="#FFFFFF", lw=0.9)
    ax_a.text(-0.36, 2.695, "无节点区", color="#FFFFFF", fontsize=9.5, ha="center", va="bottom")

    # =========================================================================
    # Panel b: Simulated Frequency Branches
    # =========================================================================
    xs_b, y_up, y_dn = _build_panel_b_curves()
    ax_b.scatter(xs_b, y_up, s=22, color=cols["col_up"], edgecolors="none", zorder=4,
                 label="上支（双瓣）")
    ax_b.scatter(xs_b, y_dn, s=22, color=cols["col_dn"], edgecolors="none", zorder=3,
                 label="下支（双瓣）")

    ax_b.set_xlim(-1.08, 1.08)
    ax_b.set_ylim(2.48, 4.02)
    ax_b.set_yticks([2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8])
    ax_b.set_yticklabels(["2.6", "2.8", "3.0", "3.2", "3.4", "3.6", "3.8"], fontsize=9.5)
    ax_b.set_ylabel("频率 (kT)", fontsize=10.5, labelpad=4)

    ax_b.set_xticks([-1.0, 0.0, 1.0])
    ax_b.set_xticklabels(["(76°, -90°)", "(90°, 0°)", "(104°, 90°)"], fontsize=9.2)
    ax_b.set_xlabel(r"$\mathbf{\alpha}\ (\theta^\circ, \varphi^\circ)$", fontsize=10.5, labelpad=4)
    ax_b.tick_params(axis="both", direction="in", length=3.8, width=0.8, color="#222222", pad=4)
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    ax_b.text(0.20, 3.84, "模拟结果", color="#111111", fontsize=10.5, ha="center", va="center")
    leg_b = ax_b.legend(loc="upper left", bbox_to_anchor=(0.11, 0.96), frameon=False,
                        fontsize=9.2, handletextpad=0.20, labelspacing=0.35, markerscale=1.05)
    for txt in leg_b.get_texts():
        txt.set_color("#111111")

    ax_br = ax_b.twinx()
    ax_br.set_ylim(2.48 / conv, 4.02 / conv)
    ax_br.set_yticks([0.3])
    ax_br.set_yticklabels(["0.3"], fontsize=9.5)
    ax_br.set_ylabel(r"$\mathcal{A}_{\perp}\ (\mathrm{\AA}^{-2})$", fontsize=10.5, labelpad=8)
    ax_br.tick_params(axis="y", direction="in", length=3.8, width=0.8, color="#222222", pad=4)
    for sp in ["top", "left", "bottom"]:
        ax_br.spines[sp].set_visible(False)
    ax_br.spines["right"].set_linewidth(0.85)
    ax_br.spines["right"].set_color("#222222")

    ax_bt = ax_b.twiny()
    ax_bt.set_xlim(-1.08, 1.08)
    ax_bt.set_xticks([0.0])
    ax_bt.set_xticklabels([r"$a$"], fontsize=10.5)
    ax_bt.tick_params(axis="x", direction="out", length=4.2, width=0.85, color="#222222", pad=3)
    for sp in ["left", "right", "bottom"]:
        ax_bt.spines[sp].set_visible(False)
    ax_bt.spines["top"].set_linewidth(0.85)
    ax_bt.spines["top"].set_color("#222222")

    # =========================================================================
    # Panels c & d: Magnetic Oscillation Traces & Corresponding FFT Waterfall
    # =========================================================================
    # 12 experimental angle traces ordered top (blue, 76.7°) to bottom (dark red, 90.0°)
    angles_labels = [
        r"$\theta=76.7^\circ,\ \varphi=72.5^\circ$",
        r"$\theta=77.0^\circ,\ \varphi=68.6^\circ$",
        r"$\theta=77.9^\circ,\ \varphi=60.7^\circ$",
        r"$\theta=78.6^\circ,\ \varphi=55.8^\circ$",
        r"$\theta=79.3^\circ,\ \varphi=50.8^\circ$",
        r"$\theta=80.7^\circ,\ \varphi=42.9^\circ$",
        r"$\theta=81.4^\circ,\ \varphi=38.8^\circ$",
        r"$\theta=82.6^\circ,\ \varphi=32.8^\circ$",
        r"$\theta=84.4^\circ,\ \varphi=24.6^\circ$",
        r"$\theta=86.2^\circ,\ \varphi=16.5^\circ$",
        r"$\theta=88.1^\circ,\ \varphi=8.2^\circ$",
        r"$\theta=90.0^\circ,\ \varphi=0^\circ$",
    ]
    # Vertical baseline positions matching reference exactly
    y_offsets = np.array([3.76, 3.57, 3.42, 3.21, 2.97, 2.75, 2.48, 2.13, 1.32, 0.65, 0.20, 0.00])
    # Primary & secondary FFT peak frequencies (kT) matching Panel d
    f_peaks_main = np.array([2.97, 3.00, 3.13, 3.21, 3.30, 3.27, 3.19, 3.22, 3.40, 3.63, 3.87, 4.06])
    f_peaks_sec  = np.array([3.45, 3.52, 3.62, 3.65, 3.62, 3.60, 3.55, 3.52, 3.65, 3.88, 4.08, 4.22])
    amp_fft_main = np.array([0.34, 0.26, 0.16, 0.31, 0.42, 0.34, 0.24, 0.36, 0.62, 0.49, 0.34, 0.34])
    amp_fft_sec  = np.array([0.06, 0.05, 0.05, 0.06, 0.08, 0.14, 0.06, 0.04, 0.05, 0.12, 0.08, 0.06])
    amp_wave     = np.array([0.036, 0.064, 0.056, 0.088, 0.068, 0.090, 0.066, 0.140, 0.228, 0.195, 0.125, 0.032])

    B = np.linspace(22.0, 41.1, 1400)
    invB = 1.0 / B
    freq_d = np.linspace(0.0, 7.2, 600)

    leg_handles = []
    for i in range(12):
        col = cols["series_12"][i]
        y0 = y_offsets[i]
        fm = f_peaks_main[i]
        fs = f_peaks_sec[i]
        aw = amp_wave[i]

        # Physically realistic dHvA oscillation: Dingle damping + subtle beating envelope
        env = np.exp(-92.0 * (invB - 1.0 / 41.1))
        # Subtle high-field edge taper like bandpass/background subtraction
        edge_taper = np.where(B > 40.3, np.cos(0.5 * np.pi * (B - 40.3) / 0.8) ** 2, 1.0)
        # Beating term
        ratio_sec = amp_fft_sec[i] / (amp_fft_main[i] + 1e-9)
        phi0 = 0.7 * i
        sig = (
            np.cos(2.0 * np.pi * fm * 1000.0 * invB + phi0)
            + 0.75 * ratio_sec * np.cos(2.0 * np.pi * fs * 1000.0 * invB + phi0 + 1.2)
        )
        # Gentle beat modulation near 34-40T for realism
        beat = 0.78 + 0.22 * np.sin(0.38 * (B - 25.0) + 0.9 * i)
        if i == 0:
            # Top curve shows tiny sharp tail oscillation at ~41T
            sig_y = y0 + aw * env * sig * 0.55 + 0.055 * np.exp(-((B - 40.85) / 0.22) ** 2) * np.sin(18.0 * B)
        elif i == 1:
            sig_y = y0 + aw * env * sig * 0.65 + 0.075 * np.exp(-((B - 40.85) / 0.28) ** 2) * np.sin(16.0 * B)
        else:
            sig_y = y0 + aw * env * beat * sig * (0.85 + 0.15 * edge_taper)

        (ln,) = ax_c.plot(B, sig_y, color=col, lw=1.15, solid_capstyle="round")
        leg_handles.append(ln)

        # Panel d: crisp FFT spectrum matching peaks & small baseline ripples
        w_m = 0.058 + 0.008 * (i in (2, 4, 8))
        w_s = 0.068
        p_main = amp_fft_main[i] * np.exp(-0.5 * ((freq_d - fm) / w_m) ** 2)
        p_sec = amp_fft_sec[i] * np.exp(-0.5 * ((freq_d - fs) / w_s) ** 2)
        # Tiny realistic FFT sidelobe ripples around the peak
        ripple = 0.008 * np.exp(-0.5 * ((freq_d - (fm + 0.55)) / 0.75) ** 2) * (0.4 + 0.6 * np.sin(13.0 * freq_d + 1.5 * i) ** 2)
        if i <= 2:
            # Slight extra noise floor on lowest-amplitude top traces
            ripple += 0.015 * np.exp(-0.5 * ((freq_d - 3.9) / 1.4) ** 2) * rng.random(freq_d.size)
        spec_y = y0 + p_main + p_sec + ripple
        ax_d.plot(freq_d, spec_y, color=col, lw=1.35, solid_capstyle="round")

    # Panel c formatting
    ax_c.set_xlim(21.0, 42.0)
    ax_c.set_ylim(-0.12, 4.02)
    ax_c.set_xticks([25, 30, 35, 40])
    ax_c.set_xticklabels(["25", "30", "35", "40"], fontsize=9.5)
    ax_c.set_yticks([0.0, 1.0, 2.0, 3.0, 4.0])
    ax_c.set_yticklabels(["0", "1.0", "2.0", "3.0", "4.0"], fontsize=9.5)
    ax_c.set_xlabel(r"$\mu_0 H\ (\mathrm{T})$", fontsize=10.5, labelpad=4)
    ax_c.set_ylabel(r"$\Delta\tau\ (\mathrm{fF})$", fontsize=10.5, labelpad=4)
    ax_c.tick_params(axis="both", direction="in", length=3.8, width=0.8, color="#222222", pad=4)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)

    # Panel d formatting
    ax_d.set_xlim(-0.35, 7.5)
    ax_d.set_ylim(-0.12, 4.02)
    ax_d.set_xticks([0, 5])
    ax_d.set_xticklabels(["0", "5"], fontsize=9.5)
    ax_d.set_yticks([0.0, 1.0, 2.0, 3.0, 4.0])
    ax_d.set_yticklabels([])
    ax_d.set_xlabel("频率 (kT)", fontsize=10.5, labelpad=4)
    ax_d.set_ylabel("FFT 振幅 (a.u.)", fontsize=10.5, labelpad=6)
    ax_d.tick_params(axis="both", direction="in", length=3.8, width=0.8, color="#222222", pad=4)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)

    # Bottom 4-column × 3-row legend matching reference (column-major ordering)
    fig.legend(
        handles=leg_handles,
        labels=angles_labels,
        loc="lower left",
        bbox_to_anchor=(0.015, 0.002),
        ncol=4,
        frameon=False,
        fontsize=9.2,
        handlelength=1.15,
        handletextpad=0.45,
        columnspacing=1.55,
        labelspacing=0.48,
    )

    # =========================================================================
    # Panel e: 3D Hexagonal Brillouin Zone + Fluted Hourglass Surface
    # =========================================================================
    _draw_panel_e(ax_e, cols["col_up"], cols["col_dn"], cols["col_plane"])

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
