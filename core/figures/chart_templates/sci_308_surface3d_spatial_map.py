import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.interpolate import splprep, splev

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return default reference colors, or swap smoothly under NMA recolor env vars."""
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#2E6B8A", "#C45B2C", "#3A8668", "#7A4EA3", "#D19A2A"]
        cyl_color = pal[2] if len(pal) > 2 else pal[0]
        sw_color = pal[3] if len(pal) > 3 else pal[1]
        c_p1, c_p2, c_p3 = pal[0], pal[1], pal[4] if len(pal) > 4 else pal[2]
        scale_col = pal[1]
    else:
        cyl_color = "#1E6F12"
        sw_color = "#00696A"
        c_p1 = "#214F9C"
        c_p2 = "#B36319"
        c_p3 = "#4B7A4A"
        scale_col = "#FF2200"

    if cmap_name:
        base_cmap = plt.get_cmap(cmap_name)
        phase_cmap = base_cmap
        dens_cb_cmap = base_cmap
        # Blend very lowest values to white for clean momentum-space boxes
        cols_box = base_cmap(np.linspace(0.0, 1.0, 256))
        fade = np.clip(np.linspace(0, 1, 22), 0, 1)[:, None]
        cols_box[:22, :3] = (1.0 - fade) * 1.0 + fade * cols_box[:22, :3]
        dens_box_cmap = LinearSegmentedColormap.from_list("recolor_dens_box", cols_box)
        cols_mono = base_cmap(np.linspace(0.08, 0.92, 256))
        t_m = np.linspace(0.0, 1.0, 256)[:, None]
        cols_mono[:, :3] = (1.0 - t_m ** 0.72) * 1.0 + (t_m ** 0.72) * cols_mono[:, :3]
        mono_cmap = LinearSegmentedColormap.from_list("recolor_mono", cols_mono)
    else:
        # Exact sampled cyclic phase colormap (0 -> 2pi): blue-violet -> magenta -> red -> yellow -> green -> cyan -> blue
        phase_stops = [
            (0.00, "#2519FF"),
            (0.13, "#D819FF"),
            (0.25, "#FF1981"),
            (0.38, "#FF5719"),
            (0.50, "#FDFE19"),
            (0.63, "#5AFF19"),
            (0.75, "#19FF80"),
            (0.88, "#19DBFF"),
            (1.00, "#1930FF"),
        ]
        phase_cmap = LinearSegmentedColormap.from_list("nature_phase", phase_stops)

        # Classic jet-like density colorbar matching reference
        dens_stops = [
            (0.00, "#000090"),
            (0.11, "#0000E6"),
            (0.25, "#0082FF"),
            (0.39, "#1AFFE5"),
            (0.52, "#6BFF94"),
            (0.64, "#E9FF16"),
            (0.77, "#FF9A00"),
            (0.89, "#EB1A00"),
            (1.00, "#7D0000"),
        ]
        dens_cb_cmap = LinearSegmentedColormap.from_list("nature_dens_cb", dens_stops)

        # White-background density map for middle & right momentum-space frames
        dens_box_stops = [
            (0.00, "#FFFFFF"),
            (0.03, "#F1F2FA"),
            (0.08, "#9FA5D6"),
            (0.16, "#1E22AD"),
            (0.28, "#0059F0"),
            (0.42, "#00DDF8"),
            (0.55, "#60FF90"),
            (0.68, "#F2FF10"),
            (0.80, "#FF6E00"),
            (0.91, "#D80000"),
            (1.00, "#7A0000"),
        ]
        dens_box_cmap = LinearSegmentedColormap.from_list("nature_dens_box", dens_box_stops)

        # Monochromatic indigo-blue map for P1, P2, P3
        mono_stops = [
            (0.00, "#FFFFFF"),
            (0.10, "#ECEEF8"),
            (0.28, "#B4BBE5"),
            (0.52, "#6471C6"),
            (0.76, "#2434A6"),
            (1.00, "#00068E"),
        ]
        mono_cmap = LinearSegmentedColormap.from_list("nature_mono_blue", mono_stops)

    return {
        "cyl_color": cyl_color,
        "sw_color": sw_color,
        "c_p1": c_p1,
        "c_p2": c_p2,
        "c_p3": c_p3,
        "scale_col": scale_col,
        "phase_cmap": phase_cmap,
        "dens_cb_cmap": dens_cb_cmap,
        "dens_box_cmap": dens_box_cmap,
        "mono_cmap": mono_cmap,
        "sw_fill": tuple(np.array(to_rgb(sw_color)) * 0.45 + 0.55),
    }


def _make_3d_phase_field(stage: int, seed: int = 42, n: int = 128):
    """Generate a coherent 3D periodic phase field in [0, 1] showing domain coarsening."""
    rng = np.random.default_rng(seed + stage * 13)
    if stage == 0:
        # Fine-grained random phase mosaic (t = 0)
        raw = rng.uniform(0.0, 1.0, size=(n, n, n))
        # Very slight smoothing to avoid harsh aliasing while keeping sharp confetti texture
        ang = 2.0 * np.pi * raw
        re = gaussian_filter(np.cos(ang), sigma=0.75)
        im = gaussian_filter(np.sin(ang), sigma=0.75)
        phi = (np.arctan2(im, re) / (2.0 * np.pi)) % 1.0
        return phi
    elif stage == 1:
        # Intermediate coarsening: distinct colorful domains with sharp boundaries
        raw = rng.normal(0.0, 1.0, size=(n, n, n))
        raw2 = rng.normal(0.0, 1.0, size=(n, n, n))
        re = gaussian_filter(raw, sigma=5.2)
        im = gaussian_filter(raw2, sigma=5.2)
        phi = (np.arctan2(im, re) / (2.0 * np.pi)) % 1.0
        # Add subtle smaller-scale granularity so it feels like a physical snapshot
        n_re = gaussian_filter(rng.normal(0.0, 1.0, size=(n, n, n)), sigma=1.6)
        n_im = gaussian_filter(rng.normal(0.0, 1.0, size=(n, n, n)), sigma=1.6)
        phi = (phi + 0.08 * np.arctan2(n_im, n_re) / np.pi) % 1.0
        return phi
    else:
        # Late coarsening: large smooth phase patches spanning the cutaway (warm yellow/red/green/magenta/blue)
        raw = rng.normal(0.0, 1.0, size=(n, n, n))
        raw2 = rng.normal(0.0, 1.0, size=(n, n, n))
        re = gaussian_filter(raw, sigma=22.0)
        im = gaussian_filter(raw2, sigma=22.0)
        # Shift hue so vibrant red, orange, yellow, green, and magenta regions dominate the cutaway
        phi = (np.arctan2(im, re) / (2.0 * np.pi) + 0.62) % 1.0
        # Subtle fine-scale roughness for realism
        m_re = gaussian_filter(rng.normal(0.0, 1.0, size=(n, n, n)), sigma=4.0)
        m_im = gaussian_filter(rng.normal(0.0, 1.0, size=(n, n, n)), sigma=4.0)
        phi = (phi + 0.04 * np.arctan2(m_im, m_re) / np.pi) % 1.0
        return phi


def _sample_phase_field(phi3d, x, y, z, R, half_L):
    """Trilinear-like nearest lookup of 3D phase field in cylinder bounds."""
    n = phi3d.shape[0]
    ix = np.clip(((x / R + 1.0) * 0.5 * (n - 1)).astype(np.int32), 0, n - 1)
    iy = np.clip(((y / R + 1.0) * 0.5 * (n - 1)).astype(np.int32), 0, n - 1)
    iz = np.clip(((z / half_L + 1.0) * 0.5 * (n - 1)).astype(np.int32), 0, n - 1)
    return phi3d[ix, iy, iz]


def _render_cutaway_cylinder(stage: int, base_hex: str, phase_cmap, res: int = 440):
    """
    Exact analytic orthographic ray-casting of a 3D green cutaway cylinder with a
    missing front-upper-left octant exposing 3 coherent phase-colored interior planes.
    Returns RGBA float array (res, res, 4) with transparent background.
    """
    # Cylinder dimensions in local 3D frame: axis along z in [-half_L, +half_L], radius R
    R = 1.0
    half_L = 1.08
    z_cut = -0.26  # cutaway removes z in [z_cut, +half_L], x >= 0, y >= 0

    # Orthonormal camera basis (columns of M map local [x, y, z] -> screen [u, v, w], w toward viewer)
    e_z = np.array([0.62, -0.34, 0.71], dtype=np.float64)
    e_z /= np.linalg.norm(e_z)
    world_up = np.array([-0.08, 1.0, 0.0], dtype=np.float64)
    e_y = world_up - np.dot(world_up, e_z) * e_z
    e_y /= np.linalg.norm(e_y)
    # Choose e_x so +x points front-left toward viewer
    e_x = np.cross(e_z, e_y)
    if e_x[2] < 0:
        e_x = -e_x
    if e_x[0] > 0:
        e_x = -e_x

    # Rows of M = [e_x, e_y, e_z] as columns -> local = M^T @ screen
    M = np.column_stack([e_x, e_y, e_z])
    # Ray direction in local space pointing away from camera (along -w)
    d = M.T @ np.array([0.0, 0.0, -1.0])

    # Screen grid
    ext = 1.56
    us = np.linspace(-ext, ext, res)
    vs = np.linspace(ext, -ext, res)  # top-to-bottom for imshow
    U, V = np.meshgrid(us, vs)

    # Ray origin in local coords at w = +5.0 (well in front of cylinder)
    w0 = 5.0
    ox = M[0, 0] * U + M[1, 0] * V + M[2, 0] * w0
    oy = M[0, 1] * U + M[1, 1] * V + M[2, 1] * w0
    oz = M[0, 2] * U + M[1, 2] * V + M[2, 2] * w0

    # Track closest hit (smallest t along ray)
    t_best = np.full((res, res), np.inf, dtype=np.float64)
    face_id = np.zeros((res, res), dtype=np.int8)  # 0=bg, 1=outer_cyl, 2=front_cap, 3=back_cap, 4=zcut, 5=x0, 6=y0
    hit_x = np.zeros((res, res), dtype=np.float64)
    hit_y = np.zeros((res, res), dtype=np.float64)
    hit_z = np.zeros((res, res), dtype=np.float64)
    nx = np.zeros((res, res), dtype=np.float64)
    ny = np.zeros((res, res), dtype=np.float64)
    nz = np.zeros((res, res), dtype=np.float64)

    def _update(mask, t_val, fid, px, py, pz, fnx, fny, fnz):
        m = mask & (t_val > 0.0) & (t_val < t_best)
        if np.any(m):
            t_best[m] = t_val[m]
            face_id[m] = fid
            hit_x[m] = px[m]
            hit_y[m] = py[m]
            hit_z[m] = pz[m]
            nx[m] = fnx[m] if np.ndim(fnx) > 0 else fnx
            ny[m] = fny[m] if np.ndim(fny) > 0 else fny
            nz[m] = fnz[m] if np.ndim(fnz) > 0 else fnz

    def _in_cutout(px, py, pz):
        return (pz > z_cut + 1e-6) & (px > 1e-6) & (py > 1e-6)

    # 1. Outer cylindrical surface: x^2 + y^2 = R^2
    a = d[0] ** 2 + d[1] ** 2
    b = 2.0 * (ox * d[0] + oy * d[1])
    c = ox ** 2 + oy ** 2 - R ** 2
    disc = b ** 2 - 4.0 * a * c
    valid_cyl = disc >= 0.0
    sqrt_d = np.sqrt(np.maximum(disc, 0.0))
    for sign in (-1.0, 1.0):
        t_c = (-b + sign * sqrt_d) / (2.0 * a)
        px = ox + t_c * d[0]
        py = oy + t_c * d[1]
        pz = oz + t_c * d[2]
        mask = valid_cyl & (pz >= -half_L) & (pz <= half_L) & (~_in_cutout(px, py, pz))
        _update(mask, t_c, 1, px, py, pz, px / R, py / R, np.zeros_like(px))

    # 2. Front cap: z = +half_L (missing x>0 & y>0 quadrant)
    if abs(d[2]) > 1e-9:
        t_f = (half_L - oz) / d[2]
        px = ox + t_f * d[0]
        py = oy + t_f * d[1]
        pz = np.full_like(px, half_L)
        mask = (px ** 2 + py ** 2 <= R ** 2) & ~((px > 0.0) & (py > 0.0))
        _update(mask, t_f, 2, px, py, pz, 0.0, 0.0, 1.0)

        # 3. Back cap: z = -half_L
        t_b = (-half_L - oz) / d[2]
        px = ox + t_b * d[0]
        py = oy + t_b * d[1]
        pz = np.full_like(px, -half_L)
        mask = px ** 2 + py ** 2 <= R ** 2
        _update(mask, t_b, 3, px, py, pz, 0.0, 0.0, -1.0)

        # 4. Cutaway back wall: z = z_cut, x >= 0, y >= 0, r <= R
        t_zc = (z_cut - oz) / d[2]
        px = ox + t_zc * d[0]
        py = oy + t_zc * d[1]
        pz = np.full_like(px, z_cut)
        mask = (px ** 2 + py ** 2 <= R ** 2) & (px >= 0.0) & (py >= 0.0)
        _update(mask, t_zc, 4, px, py, pz, 0.0, 0.0, 1.0)

    # 5. Cutaway vertical axial wall: x = 0, y in [0, R], z in [z_cut, half_L]
    if abs(d[0]) > 1e-9:
        t_x0 = (0.0 - ox) / d[0]
        px = np.zeros_like(ox)
        py = oy + t_x0 * d[1]
        pz = oz + t_x0 * d[2]
        mask = (py >= 0.0) & (py <= R) & (pz >= z_cut) & (pz <= half_L)
        _update(mask, t_x0, 5, px, py, pz, 1.0, 0.0, 0.0)

    # 6. Cutaway horizontal axial wall: y = 0, x in [0, R], z in [z_cut, half_L]
    if abs(d[1]) > 1e-9:
        t_y0 = (0.0 - oy) / d[1]
        px = ox + t_y0 * d[0]
        py = np.zeros_like(oy)
        pz = oz + t_y0 * d[2]
        mask = (px >= 0.0) & (px <= R) & (pz >= z_cut) & (pz <= half_L)
        _update(mask, t_y0, 6, px, py, pz, 0.0, 1.0, 0.0)

    # Build RGBA image
    rgba = np.zeros((res, res, 4), dtype=np.float64)
    base_rgb = np.array(to_rgb(base_hex), dtype=np.float64)

    # Directional lighting in screen space converted to local space
    light_scr = np.array([-0.32, 0.62, 0.71], dtype=np.float64)
    light_scr /= np.linalg.norm(light_scr)
    light_loc = M.T @ light_scr

    ndotl = np.clip(nx * light_loc[0] + ny * light_loc[1] + nz * light_loc[2], 0.0, 1.0)

    # Outer shell shading (subtle natural cylindrical gradient matching Nature style)
    m_shell = face_id == 1
    shade_shell = 0.68 + 0.42 * ndotl[m_shell]
    rgba[m_shell, :3] = np.clip(base_rgb[None, :] * shade_shell[:, None], 0.0, 1.0)
    rgba[m_shell, 3] = 1.0

    # Front & back green caps (clean matte dark green)
    m_cap = (face_id == 2) | (face_id == 3)
    rgba[m_cap, :3] = np.clip(base_rgb[None, :] * 0.90, 0.0, 1.0)
    rgba[m_cap, 3] = 1.0

    # 3D coherent phase field for interior cutaway faces
    phi3d = _make_3d_phase_field(stage=stage, seed=71 if stage == 0 else (33 if stage == 1 else 27), n=128)
    for fid, shade_f in [(4, 0.97), (5, 0.87), (6, 1.03)]:
        m_f = face_id == fid
        if np.any(m_f):
            pvals = _sample_phase_field(phi3d, hit_x[m_f], hit_y[m_f], hit_z[m_f], R, half_L)
            # Subtle spatial shading near inner corner for crisp 3D depth cue
            if fid == 4:
                ao = 0.88 + 0.14 * np.clip(np.sqrt(hit_x[m_f] ** 2 + hit_y[m_f] ** 2) / R, 0.0, 1.0)
            elif fid == 5:
                ao = 0.84 + 0.16 * np.clip(hit_y[m_f] / R, 0.0, 1.0)
            else:
                ao = 0.86 + 0.16 * np.clip(hit_x[m_f] / R, 0.0, 1.0)
            cols = phase_cmap(pvals)[:, :3]
            rgba[m_f, :3] = np.clip(cols * shade_f * ao[:, None], 0.0, 1.0)
            rgba[m_f, 3] = 1.0

    # Trim empty transparent margins so cylinder aligns precisely in target axes
    ys, xs = np.where(rgba[:, :, 3] > 0.1)
    pad = 4
    y0, y1 = max(0, ys.min() - pad), min(res, ys.max() + pad + 1)
    x0, x1 = max(0, xs.min() - pad), min(res, xs.max() + pad + 1)
    return rgba[y0:y1, x0:x1]


def _draw_stopwatch(ax, stroke_color: str, fill_color: str, fraction: float):
    """Draw a minimal crisp Nature-style stopwatch icon with elapsed shaded wedge."""
    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(-1.18, 1.52)
    ax.set_aspect("equal")
    ax.axis("off")

    R = 0.96
    # White face background
    ax.add_patch(patches.Circle((0, 0), R, facecolor="#FFFFFF", edgecolor="none", zorder=1))

    # Shaded elapsed sector starting at 12 o'clock (90 deg) going clockwise
    if fraction > 0.0:
        theta2 = 90.0
        theta1 = 90.0 - 360.0 * fraction
        ax.add_patch(patches.Wedge((0, 0), R * 0.93, theta1, theta2, facecolor=fill_color, edgecolor="none", zorder=2))

    # Outer teal ring
    ax.add_patch(patches.Circle((0, 0), R, facecolor="none", edgecolor=stroke_color, linewidth=3.4, zorder=4))

    # Top crown stem & flat cap
    ax.plot([0, 0], [R, R + 0.25], color=stroke_color, linewidth=3.4, solid_capstyle="butt", zorder=3)
    ax.plot([-0.28, 0.28], [R + 0.27, R + 0.27], color=stroke_color, linewidth=3.8, solid_capstyle="round", zorder=3)

    # Diagonal side pusher (~46 deg upper right)
    ang_p = np.deg2rad(46.0)
    ux, uy = np.cos(ang_p), np.sin(ang_p)
    tx, ty = -uy, ux
    ax.plot([ux * R, ux * (R + 0.20)], [uy * R, uy * (R + 0.20)], color=stroke_color, linewidth=2.8, zorder=3)
    ax.plot(
        [ux * (R + 0.20) - tx * 0.14, ux * (R + 0.20) + tx * 0.14],
        [uy * (R + 0.20) - ty * 0.14, uy * (R + 0.20) + ty * 0.14],
        color=stroke_color,
        linewidth=3.2,
        solid_capstyle="round",
        zorder=3,
    )

    # Clock hand pointing to elapsed angle
    hand_ang = np.deg2rad(90.0 - 360.0 * fraction)
    hx, hy = np.cos(hand_ang) * R * 0.72, np.sin(hand_ang) * R * 0.72
    ax.plot([0, hx], [0, hy], color="#111111", linewidth=2.5, solid_capstyle="round", zorder=5)
    ax.add_patch(patches.Circle((0, 0), 0.085, facecolor="#111111", edgecolor="none", zorder=6))


def _make_momentum_image(kind: str, seed: int = 100, size: int = 240):
    """Synthesize realistic noisy experimental momentum-space distributions."""
    rng = np.random.default_rng(seed)
    c = np.linspace(-1.0, 1.0, size)
    X, Y = np.meshgrid(c, c)
    R = np.sqrt(X ** 2 + Y ** 2)
    TH = np.arctan2(Y, X)

    # Subtle realistic shot noise + sparse outer speckle
    noise = rng.normal(0.0, 0.045, size=(size, size))
    speckle = gaussian_filter(rng.normal(0.0, 1.0, size=(size, size)), sigma=1.1)

    if kind == "P1":
        # Thin annular ring distribution (shell momentum mode) with lighter center
        ring = np.exp(-((R - 0.45) ** 2) / (2.0 * 0.115 ** 2))
        core = 0.14 * np.exp(-(R ** 2) / (2.0 * 0.25 ** 2))
        mod = 1.0 + 0.08 * np.cos(2 * TH + 0.5) + 0.15 * speckle
        img = 0.64 * ring * mod + core * (0.9 + 0.18 * speckle) + noise * 1.15
        img *= np.clip(1.25 - R, 0.0, 1.0) ** 0.35
        img = np.clip(img + rng.normal(0.008, 0.042, size=(size, size)), 0.0, 1.0)
        return img

    elif kind == "P2":
        # Broad diffuse Gaussian momentum cloud
        cloud = 0.66 * np.exp(-(R ** 2) / (2.0 * 0.36 ** 2))
        mod = 1.0 + 0.18 * speckle + 0.05 * np.sin(3 * TH - 0.4)
        img = cloud * mod + rng.normal(0.008, 0.045, size=(size, size))
        img = np.clip(img, 0.0, 1.0)
        return img

    elif kind == "P3":
        # Dense compact dark-blue central core with faint outer halo
        core = 1.12 * np.exp(-(R ** 2) / (2.0 * 0.175 ** 2))
        halo = 0.26 * np.exp(-(R ** 2) / (2.0 * 0.40 ** 2))
        img = core + halo * (0.82 + 0.22 * speckle) + rng.normal(0.004, 0.032, size=(size, size))
        img = np.clip(img, 0.0, 1.0)
        return img

    elif kind == "mid":
        # Intermediate condensation state: tighter bright cyan/blue central peak + faint concentric ripples
        peak = 0.44 * np.exp(-(R ** 2) / (2.0 * 0.068 ** 2))
        base = 0.17 * np.exp(-(R ** 2) / (2.0 * 0.145 ** 2))
        ripples = 0.042 * np.exp(-((R - 0.34) ** 2) / 0.020) * (0.5 + 0.5 * np.cos(30.0 * R + 0.6 * TH))
        ripples += 0.025 * np.exp(-((R - 0.55) ** 2) / 0.026) * (0.5 + 0.5 * np.sin(26.0 * R - TH))
        sp = gaussian_filter(rng.normal(0.0, 1.0, size=(size, size)), sigma=0.85)
        img = peak + base + ripples + 0.022 * sp * np.exp(-R ** 2 / 0.65) + rng.normal(0.0, 0.011, size=(size, size))
        return np.clip(img, 0.0, 0.54)

    else:  # "right"
        # Sharp condensed coherent peak reaching 1.0 (dark red bullseye) + subtle concentric fringe halo
        peak = 1.02 * np.exp(-(R ** 2) / (2.0 * 0.034 ** 2))
        mid = 0.40 * np.exp(-(R ** 2) / (2.0 * 0.072 ** 2))
        cross = 0.055 * np.exp(-((R - 0.09) ** 2) / 0.0018) * (np.cos(4 * TH) ** 2)
        halo = 0.095 * np.exp(-(R ** 2) / (2.0 * 0.24 ** 2))
        ripples = 0.030 * np.exp(-((R - 0.36) ** 2) / 0.035) * (0.5 + 0.5 * np.cos(32.0 * R + 0.3 * TH))
        sp = gaussian_filter(rng.normal(0.0, 1.0, size=(size, size)), sigma=0.85)
        img = peak + mid * 0.65 + cross + halo + ripples + 0.018 * sp * np.exp(-R ** 2 / 0.55) + rng.normal(0.0, 0.009, size=(size, size))
        return np.clip(img, 0.0, 1.0)


def _draw_wiggly_arrow(ax, ctrl_pts, color, lw=1.65, head_fracs=(0.28, 0.62, 0.92), head_size=0.011):
    """Draw a smooth tortuous curve with multiple small chevron arrowheads along the tangent."""
    pts = np.asarray(ctrl_pts, dtype=np.float64)
    tck, _ = splprep([pts[:, 0], pts[:, 1]], s=0.0, k=min(3, len(pts) - 1))
    u = np.linspace(0.0, 1.0, 260)
    xs, ys = splev(u, tck)
    ax.plot(xs, ys, color=color, linewidth=lw, solid_capstyle="round", solid_joinstyle="round", zorder=5)

    # Inline chevrons (properly vectorized tangent & normal!)
    for f in head_fracs:
        idx = int(np.clip(f * (len(xs) - 1), 3, len(xs) - 4))
        dx = xs[idx + 3] - xs[idx - 3]
        dy = ys[idx + 3] - ys[idx - 3]
        norm = np.hypot(dx, dy) + 1e-12
        t_vec = np.array([dx / norm, dy / norm])
        n_vec = np.array([-t_vec[1], t_vec[0]])
        tip = np.array([xs[idx], ys[idx]])
        p1 = tip - t_vec * head_size * 1.15 + n_vec * head_size * 0.68
        p2 = tip - t_vec * head_size * 1.15 - n_vec * head_size * 0.68
        ax.plot([p1[0], tip[0], p2[0]], [p1[1], tip[1], p2[1]], color=color, linewidth=lw * 1.05,
                solid_capstyle="round", solid_joinstyle="round", zorder=6)

    # Final arrowhead at end pointing cleanly into destination box
    dx = xs[-1] - xs[-4]
    dy = ys[-1] - ys[-4]
    norm = np.hypot(dx, dy) + 1e-12
    t_vec = np.array([dx / norm, dy / norm])
    n_vec = np.array([-t_vec[1], t_vec[0]])
    tip = np.array([xs[-1], ys[-1]])
    b1 = tip - t_vec * head_size * 1.30 + n_vec * head_size * 0.62
    b2 = tip - t_vec * head_size * 1.30 - n_vec * head_size * 0.62
    ax.add_patch(patches.Polygon([tip, b1, b2], closed=True, facecolor=color, edgecolor="none", zorder=6))


def _draw_colorbar(fig, rect, cmap, vmin_lbl, vmax_lbl, side_lbl, tick_pad=0.013):
    """Draw a clean vertical colorbar with top/bottom value labels and vertical Chinese title."""
    x0, y0, w, h = rect
    ax_cb = fig.add_axes([x0, y0, w, h])
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    ax_cb.imshow(grad, aspect="auto", origin="lower", cmap=cmap, extent=[0, 1, 0, 1], interpolation="bicubic")
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.95)

    fig.text(x0 + w * 0.5, y0 + h + tick_pad, vmax_lbl, ha="center", va="bottom", fontsize=14.5, color="#111111")
    fig.text(x0 + w * 0.5, y0 - tick_pad, vmin_lbl, ha="center", va="top", fontsize=14.5, color="#111111")
    fig.text(x0 + w + 0.022, y0 + h * 0.5, side_lbl, ha="center", va="center", rotation=90,
             fontsize=14.0, color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    theme = _resolve_theme()

    # Exact reference aspect ratio: 1126 / 946 = 1.1903
    fig = plt.figure(figsize=(9.52, 8.00), facecolor="#FFFFFF")

    # Full-figure overlay axes for crisp vector arrows, labels, triad & legend
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.axis("off")

    # ---------------- Panel labels & vertical section titles ----------------
    fig.text(0.032, 0.946, "a", fontsize=18, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.032, 0.625, "b", fontsize=18, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.092, 0.758, "实空间", fontsize=15.0, ha="center", va="center", rotation=90, color="#111111")
    fig.text(0.092, 0.358, "动量空间", fontsize=15.0, ha="center", va="center", rotation=90, color="#111111")

    # ---------------- Panel a: Stopwatches & 3D cutaway cylinders ----------------
    col_centers = [0.252, 0.527, 0.804]
    sw_fracs = [0.0, 0.29, 0.58]

    # "t = 0" label next to first stopwatch
    fig.text(0.172, 0.903, r"$t = 0$", fontsize=15.0, ha="center", va="center", color="#111111")

    for i, (cx, frac) in enumerate(zip(col_centers, sw_fracs)):
        # Stopwatch inset axes (aspect='equal' in figure coords -> circle stays circular!)
        sw_w = 0.072
        sw_h = sw_w * (9.52 / 8.00) * 1.06
        ax_sw = fig.add_axes([cx - sw_w * 0.5, 0.904 - sw_h * 0.44, sw_w, sw_h])
        _draw_stopwatch(ax_sw, theme["sw_color"], theme["sw_fill"], frac)

        # 3D cutaway cylinder rendered via exact analytic ray-casting
        rgba = _render_cutaway_cylinder(stage=i, base_hex=theme["cyl_color"], phase_cmap=theme["phase_cmap"], res=420)
        cyl_w = 0.172
        cyl_h = 0.180
        ax_cyl = fig.add_axes([cx - cyl_w * 0.5, 0.668, cyl_w, cyl_h])
        ax_cyl.imshow(rgba, interpolation="bilinear")
        ax_cyl.axis("off")

    # Phase colorbar (right of Panel a)
    _draw_colorbar(
        fig,
        rect=(0.931, 0.669, 0.020, 0.172),
        cmap=theme["phase_cmap"],
        vmin_lbl=r"$0$",
        vmax_lbl=r"$2\pi$",
        side_lbl="相位",
        tick_pad=0.011,
    )

    # ---------------- Panel b: Momentum-space boxes ----------------
    box_w = 0.171
    box_h = 0.168
    left_x = 0.179
    p_ys = [0.453, 0.274, 0.094]  # P1 (top), P2 (mid), P3 (bottom)
    p_labels = [r"$\mathrm{P}_1$", r"$\mathrm{P}_2$", r"$\mathrm{P}_3$"]
    p_kinds = ["P1", "P2", "P3"]
    p_borders = [theme["c_p1"], theme["c_p2"], theme["c_p3"]]
    p_seeds = [101, 202, 303]

    for k, (py, lbl, kind, bcol, sd) in enumerate(zip(p_ys, p_labels, p_kinds, p_borders, p_seeds)):
        ax_p = fig.add_axes([left_x, py, box_w, box_h])
        img = _make_momentum_image(kind, seed=sd, size=220)
        ax_p.imshow(img, cmap=theme["mono_cmap"], vmin=0.0, vmax=1.0, aspect="auto", interpolation="bilinear")
        ax_p.set_xticks([])
        ax_p.set_yticks([])
        for sp in ax_p.spines.values():
            sp.set_edgecolor(bcol)
            sp.set_linewidth(1.8)
        ax_p.text(0.06, 0.92, lbl, transform=ax_p.transAxes, fontsize=15.0, ha="left", va="top", color="#111111")
        if k == 0:
            # Red scale bar at bottom-right inside P1
            ax_p.plot([0.78, 0.93], [0.075, 0.075], transform=ax_p.transAxes, color=theme["scale_col"],
                      linewidth=3.0, solid_capstyle="butt")

    # Middle and right black-framed momentum-space boxes
    mid_x = 0.455
    right_x = 0.735
    mid_y = 0.274

    ax_mid = fig.add_axes([mid_x, mid_y, box_w, box_h])
    ax_mid.imshow(_make_momentum_image("mid", seed=404, size=240), cmap=theme["dens_box_cmap"],
                  vmin=0.0, vmax=1.0, aspect="auto", interpolation="bilinear")
    ax_mid.set_xticks([])
    ax_mid.set_yticks([])
    for sp in ax_mid.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(1.3)

    ax_rt = fig.add_axes([right_x, mid_y, box_w, box_h])
    ax_rt.imshow(_make_momentum_image("right", seed=505, size=240), cmap=theme["dens_box_cmap"],
                 vmin=0.0, vmax=1.0, aspect="auto", interpolation="bilinear")
    ax_rt.set_xticks([])
    ax_rt.set_yticks([])
    for sp in ax_rt.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(1.3)

    # Density colorbar (right of Panel b)
    _draw_colorbar(
        fig,
        rect=(0.931, mid_y, 0.020, box_h),
        cmap=theme["dens_cb_cmap"],
        vmin_lbl=r"$0$",
        vmax_lbl=r"$1$",
        side_lbl="密度 (a.u.)",
        tick_pad=0.011,
    )

    # ---------------- Coordinate triad below-left of P3 ----------------
    ox, oy = 0.168, 0.068
    ax_ov.annotate("", xy=(ox + 0.056, oy), xytext=(ox, oy),
                   arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.2, mutation_scale=11), zorder=5)
    ax_ov.annotate("", xy=(ox, oy + 0.062), xytext=(ox, oy),
                   arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.2, mutation_scale=11), zorder=5)
    ax_ov.text(ox + 0.032, oy - 0.024, r"$k_x$", fontsize=14.0, ha="center", va="center", color="#111111")
    ax_ov.text(ox - 0.022, oy + 0.036, r"$k_y$", fontsize=14.0, ha="center", va="center", color="#111111")

    # ---------------- Tortuous colored flow arrows ----------------
    # Blue arrow (P1 -> mid upper-left)
    ctrl_blue = [
        (0.354, 0.525),
        (0.382, 0.510),
        (0.415, 0.530),
        (0.402, 0.494),
        (0.376, 0.464),
        (0.412, 0.440),
        (0.427, 0.412),
        (0.406, 0.388),
        (0.431, 0.375),
        (0.450, 0.369),
    ]
    _draw_wiggly_arrow(ax_ov, ctrl_blue, theme["c_p1"], lw=1.65, head_fracs=(0.18, 0.43, 0.67, 0.87), head_size=0.0115)

    # Orange-brown arrow (P2 -> mid lower-left)
    ctrl_orange = [
        (0.354, 0.365),
        (0.380, 0.391),
        (0.367, 0.422),
        (0.398, 0.427),
        (0.413, 0.401),
        (0.402, 0.372),
        (0.422, 0.353),
        (0.450, 0.344),
    ]
    _draw_wiggly_arrow(ax_ov, ctrl_orange, theme["c_p2"], lw=1.65, head_fracs=(0.18, 0.48, 0.78), head_size=0.0115)

    # Green arrow (P3 -> mid bottom-left)
    ctrl_green = [
        (0.354, 0.194),
        (0.379, 0.220),
        (0.376, 0.268),
        (0.398, 0.305),
        (0.422, 0.318),
        (0.450, 0.324),
    ]
    _draw_wiggly_arrow(ax_ov, ctrl_green, theme["c_p3"], lw=1.65, head_fracs=(0.40, 0.76), head_size=0.0115)

    # Straight black arrow (mid -> right) with an inline chevron
    ay = mid_y + box_h * 0.5
    ax_ov.plot([mid_x + box_w + 0.005, right_x - 0.011], [ay, ay], color="#111111", lw=1.6, zorder=5)
    # Inline chevron near midpoint
    xm = (mid_x + box_w + right_x) * 0.49
    ax_ov.plot([xm - 0.009, xm, xm - 0.009], [ay + 0.0065, ay, ay - 0.0065], color="#111111", lw=1.6,
               solid_capstyle="round", solid_joinstyle="round", zorder=6)
    ax_ov.add_patch(patches.Polygon(
        [[right_x - 0.006, ay], [right_x - 0.019, ay + 0.0065], [right_x - 0.019, ay - 0.0065]],
        closed=True, facecolor="#111111", edgecolor="none", zorder=6,
    ))

    # ---------------- Time-evolution legend under middle box ----------------
    leg_items = [
        (theme["c_p1"], r"$t_1 = 115\,\mathrm{ms}$", 0.214),
        (theme["c_p2"], r"$t_2 = 105\,\mathrm{ms}$", 0.174),
        (theme["c_p3"], r"$t_3 = 32\,\mathrm{ms}$", 0.134),
    ]
    lx0 = mid_x + 0.010
    for col, txt, ly in leg_items:
        ax_ov.plot([lx0, lx0 + 0.023], [ly, ly], color=col, linewidth=2.8, solid_capstyle="butt", zorder=5)
        ax_ov.text(lx0 + 0.031, ly, txt, fontsize=14.2, ha="left", va="center", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
