# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.transforms import Bbox
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.interpolate import make_interp_spline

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


def _blend_white(color, alpha):
    r, g, b, _ = to_rgba(color)
    return (1.0 - alpha + alpha * r, 1.0 - alpha + alpha * g, 1.0 - alpha + alpha * b)


def _render_quadrupole_cube_rgba(red_hex="#D61E1E", blue_hex="#1438D0", cube_tint="#F0E6EE", arrow_hex="#F5CB18", size=420):
    """Pure numpy 3D z-buffered Phong-shaded renderer for a cubic 8c lattice with tilted quadrupole lobes."""
    img = np.zeros((size, size, 4), dtype=np.float32)
    zbuf = np.full((size, size), -1e9, dtype=np.float32)

    # Coordinate mapping from cube [0,1]^3 centered at (0.5,0.5,0.5) to image pixels
    # Perspective/isometric-like viewing basis matching reference panel a
    e_x = np.array([0.84, 0.08, -0.53])
    e_y = np.array([0.34, 0.68, 0.65])
    e_z = np.cross(e_x, e_y)
    # Build explicit camera right/up/depth vectors for classic 3/4 view
    yaw = np.deg2rad(-16.0)
    pitch = np.deg2rad(16.0)
    Ry = np.array([
        [np.cos(yaw), 0.0, np.sin(yaw)],
        [0.0, 1.0, 0.0],
        [-np.sin(yaw), 0.0, np.cos(yaw)],
    ])
    Rx = np.array([
        [1.0, 0.0, 0.0],
        [0.0, np.cos(pitch), -np.sin(pitch)],
        [0.0, np.sin(pitch), np.cos(pitch)],
    ])
    R = Rx @ Ry

    def proj(pt):
        # Input: (..., 3) in [0,1]^3, center at (0.5, 0.5, 0.5)
        p = np.asarray(pt, dtype=np.float64) - 0.5
        q = p @ R.T
        # Screen coords
        scale = size * 0.54
        u = size * 0.50 + q[..., 0] * scale
        v = size * 0.51 - q[..., 1] * scale
        z = q[..., 2]
        return u, v, z

    # Soft translucent cube faces behind orbitals
    face_rgb = np.array(to_rgba(cube_tint)[:3], dtype=np.float32)
    # Fill cube bounding hex via simple scanline / matplotlib? Do it in caller before imshow for crisp edges.

    # Light direction (from top-front-left)
    L1 = np.array([-0.45, 0.62, 0.64])
    L1 /= np.linalg.norm(L1)
    L2 = np.array([0.55, -0.25, 0.79])
    L2 /= np.linalg.norm(L2)
    V = np.array([0.0, 0.0, 1.0])

    c_red = np.array(to_rgba(red_hex)[:3], dtype=np.float32)
    c_blue = np.array(to_rgba(blue_hex)[:3], dtype=np.float32)

    # Precompute parametric surface of a stacked Gamma_8-like quadrupole orbital
    # Consists of two flared torus rings + two polar caps (alternating blue/red)
    nu, nv = 52, 26
    uu = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    vv = np.linspace(0, np.pi, nv)
    U, Vp = np.meshgrid(uu, vv)

    def make_ellipsoid(rx, ry, rz, cz, color):
        x = rx * np.sin(Vp) * np.cos(U)
        y = rz * np.cos(Vp) + cz
        z = ry * np.sin(Vp) * np.sin(U)
        # Approximate normal for ellipsoid
        nx = np.sin(Vp) * np.cos(U) / rx
        ny = np.cos(Vp) / rz
        nz = np.sin(Vp) * np.sin(U) / ry
        nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
        pts = np.stack([x, y, z], axis=-1)
        nrms = np.stack([nx / nlen, ny / nlen, nz / nlen], axis=-1)
        return pts, nrms, color

    def make_ring_lobe(r_maj, r_min_xy, r_min_y, cy, color):
        tt = np.linspace(0, 2 * np.pi, nu, endpoint=False)
        pp = np.linspace(0, 2 * np.pi, nv, endpoint=False)
        T, P = np.meshgrid(tt, pp)
        r = r_maj + r_min_xy * np.cos(P)
        x = r * np.cos(T)
        z = r * np.sin(T)
        y = cy + r_min_y * np.sin(P)
        nx = np.cos(P) * np.cos(T) / r_min_xy
        nz = np.cos(P) * np.sin(T) / r_min_xy
        ny = np.sin(P) / r_min_y
        nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
        pts = np.stack([x, y, z], axis=-1)
        nrms = np.stack([nx / nlen, ny / nlen, nz / nlen], axis=-1)
        return pts, nrms, color

    def build_rot(ax_ang, ay_ang, az_ang):
        cx, sx = np.cos(ax_ang), np.sin(ax_ang)
        cy, sy = np.cos(ay_ang), np.sin(ay_ang)
        cz, sz = np.cos(az_ang), np.sin(az_ang)
        mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        return mz @ my @ mx

    def splat_surface(pts_local, nrms_local, base_col, center_cube, rot_local, scale_s=0.165):
        # Transform to cube frame then camera frame
        pts_c = (pts_local @ rot_local.T) * scale_s + np.asarray(center_cube)
        nrms_c = nrms_local @ rot_local.T
        nrms_cam = nrms_c @ R.T
        nrms_cam /= (np.linalg.norm(nrms_cam, axis=-1, keepdims=True) + 1e-12)

        px, py, pz = proj(pts_c)
        # Flatten and keep front-facing points (plus slight margin)
        px_f = np.round(px).astype(np.int32).ravel()
        py_f = np.round(py).astype(np.int32).ravel()
        pz_f = pz.ravel()
        nx_f = nrms_cam[..., 0].ravel()
        ny_f = nrms_cam[..., 1].ravel()
        nz_f = nrms_cam[..., 2].ravel()

        # Phong shading
        nd1 = np.clip(nx_f * L1[0] + ny_f * L1[1] + nz_f * L1[2], 0.0, 1.0)
        nd2 = np.clip(nx_f * L2[0] + ny_f * L2[1] + nz_f * L2[2], 0.0, 1.0)
        h1 = L1 + V
        h1 /= np.linalg.norm(h1)
        spec = np.clip(nx_f * h1[0] + ny_f * h1[1] + nz_f * h1[2], 0.0, 1.0) ** 18
        # Subtle dark rim for crisp Nature-style contrast
        rim = np.clip(np.abs(nz_f), 0.0, 1.0) ** 0.35

        shade = (0.28 + 0.62 * nd1 + 0.16 * nd2) * (0.45 + 0.55 * rim)
        rgb = np.clip(base_col[None, :] * shade[:, None] + 0.32 * spec[:, None], 0.0, 1.0)

        # Splat 2x2 neighborhood to eliminate pinholes cleanly
        for dx in (0, 1, -1):
            for dy in (0, 1, -1):
                if abs(dx) + abs(dy) > 1:
                    continue
                ix = px_f + dx
                iy = py_f + dy
                ok = (ix >= 0) & (ix < size) & (iy >= 0) & (iy < size)
                ix = ix[ok]
                iy = iy[ok]
                zz = pz_f[ok]
                cc = rgb[ok]
                # Sort ascending by z so closest writes last
                order = np.argsort(zz)
                ix = ix[order]
                iy = iy[order]
                zz = zz[order]
                cc = cc[order]
                mask = zz > zbuf[iy, ix]
                zbuf[iy[mask], ix[mask]] = zz[mask]
                img[iy[mask], ix[mask], :3] = cc[mask]
                img[iy[mask], ix[mask], 3] = 1.0

    # Define stacked quadrupole orbital parts (alternating blue/red disks & polar caps)
    def draw_orbital(center, tilt_xyz, scale_s=0.17, invert=False):
        rot_l = build_rot(*tilt_xyz)
        c1, c2 = (c_red, c_blue) if invert else (c_blue, c_red)
        # Top polar lobe, upper ring, lower ring, bottom polar lobe + waist core
        parts = [
            make_ellipsoid(0.36, 0.36, 0.34, 0.62, c1),
            make_ring_lobe(0.56, 0.28, 0.17, 0.24, c2),
            make_ring_lobe(0.62, 0.28, 0.16, -0.18, c1),
            make_ellipsoid(0.40, 0.40, 0.34, -0.58, c2),
            make_ellipsoid(0.32, 0.32, 0.30, 0.02, c2),
        ]
        for pts, nrms, col in parts:
            splat_surface(pts, nrms, col, center, rot_l, scale_s=scale_s)

    # Place orbitals at the 7 visible corners of the cube (matching reference Fig. 1a inset)
    orbitals = [
        # (x, y, z), (ax, ay, az), scale, invert
        ((0.0, 1.0, 0.0), (0.35, 0.20, 0.35), 0.185, False),   # back-left top
        ((1.0, 1.0, 0.0), (-0.20, 0.30, -0.45), 0.185, True),  # back-right top
        ((0.0, 1.0, 1.0), (0.28, -0.15, 0.30), 0.195, False),  # front-left top
        ((1.0, 1.0, 1.0), (-0.30, 0.25, -0.35), 0.190, True),  # front-right top
        ((0.0, 0.0, 1.0), (0.32, 0.10, -0.35), 0.185, False),  # front-left bottom
        ((1.0, 0.0, 1.0), (-0.28, -0.20, 0.42), 0.185, True),  # front-right bottom
        ((1.0, 0.0, 0.0), (0.20, 0.15, -0.30), 0.175, False),  # back-right bottom
    ]
    for pos, tilt, sc, inv in orbitals:
        draw_orbital(pos, tilt, scale_s=sc, invert=inv)

    # Light anti-aliasing pass via slight gaussian on alpha/rgb? Keep crisp!
    corners = np.array([
        [0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
        [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1],
    ], dtype=np.float64)
    cu, cv, cz = proj(corners)
    return img, cu, cv, size


def _make_heatmap_data(seed=42):
    rng = np.random.default_rng(seed)
    nx, ny = 115, 110
    xs = np.linspace(-0.35, 2.0, nx)
    ys = np.linspace(-0.35, 2.0, ny)
    X, Y = np.meshgrid(xs, ys)

    # Broad radial + anisotropic scattering intensity mimicking Fig. 1b
    r = np.hypot(X, Y)
    Z = 2.65 * np.exp(-((r - 0.55) / 1.32) ** 2)
    # Bright red-orange hotspots near (0.25, 0.7), (0.55, 0.25), (0.05, 0.9), (0.7, 0.6)
    hotspots = [
        (-0.08, 0.62, 0.36, 0.36, 1.55),
        (0.32, 0.48, 0.38, 0.35, 1.45),
        (0.55, 0.12, 0.36, 0.26, 1.50),
        (0.88, -0.02, 0.26, 0.24, 1.25),
        (0.12, 1.32, 0.40, 0.42, 0.95),
        (0.75, 0.92, 0.42, 0.40, 0.70),
        (1.08, 0.42, 0.35, 0.30, 0.62),
        (0.45, 1.72, 0.45, 0.32, 0.55),
    ]
    for hx, hy, sx, sy, amp in hotspots:
        Z += amp * np.exp(-(((X - hx) / sx) ** 2 + ((Y - hy) / sy) ** 2))

    # Diagonal streak toward (1.4, 1.5) and cooling in upper-right / far-right
    Z -= 1.05 * np.exp(-(((X - 1.78) / 0.58) ** 2 + ((Y - 1.55) / 0.72) ** 2))
    Z -= 0.75 * np.exp(-(((X - 1.85) / 0.38) ** 2 + ((Y - 0.75) / 0.55) ** 2))
    Z -= 0.55 * np.exp(-(((X - 1.35) / 0.45) ** 2 + ((Y - 1.92) / 0.30) ** 2))

    # Multi-scale experimental neutron-scattering fluctuations
    n_coarse = gaussian_filter(rng.normal(0.0, 1.0, Z.shape), sigma=4.0)
    n_mid = gaussian_filter(rng.normal(0.0, 1.0, Z.shape), sigma=1.7)
    n_fine = gaussian_filter(rng.normal(0.0, 1.0, Z.shape), sigma=0.75)
    Z += 0.75 * n_coarse / (np.std(n_coarse) + 1e-9) * 0.42
    Z += 0.52 * n_mid / (np.std(n_mid) + 1e-9) * 0.38
    Z += 0.34 * n_fine / (np.std(n_fine) + 1e-9) * 0.32

    # Subtle diagonal stripe near (0, 0.4) -> (1.8, 2.0)
    Z += 0.16 * np.sin((X - Y) * 5.2) * np.exp(-r / 2.2)

    # Strong peak near corner cut just outside (0,0)
    Z = np.clip(Z, 0.15, 4.95)

    # White cutout in lower-left corner around (0, 0) matching Fig. 1b
    cut_mask = (X < 0.25) & (Y < 0.25)
    # Soft circular notch at (0.25, 0.25) corner
    corner_arc = ((X - 0.10) < 0.20) & ((Y - 0.10) < 0.20) & (np.hypot(np.maximum(X + 0.05, 0), np.maximum(Y + 0.05, 0)) < 0.38)
    mask = (X < 0.27) & (Y < 0.33) & (np.hypot(X - 0.0, Y - 0.0) < 0.40)
    # Also clean outer white margin left of x=-0.35 (already excluded by extent)
    Z_ma = np.ma.array(Z, mask=(cut_mask | corner_arc | mask))
    # Ensure white border under x=0, y=0 isn't completely open outside x<0, y<0.33
    cut2 = (X < -0.02) & (Y < 0.34)
    cut3 = (Y < -0.02) & (X < 0.27)
    Z_ma.mask = Z_ma.mask | cut2 | cut3
    return X, Y, Z_ma


def _draw_panel_star(ax, x, y, color, size=340, zorder=12):
    ax.scatter([x], [y], marker="*", s=size, color=color, edgecolors="none",
               clip_on=False, zorder=zorder)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))

    has_recolor = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                       or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_recolor:
        pal = get_palette("auto")
        while len(pal) < 8:
            pal = list(pal) + list(pal)
        c_afq = pal[0]
        c_afm = pal[1]
        c_star = pal[2]
        c_orb_red = pal[3]
        c_orb_blue = pal[4]
        c_arrow_e = pal[5]
        c_band1 = _blend_white(pal[1], 0.22)
        c_band2 = _blend_white(pal[0], 0.22)
        c_band3 = _blend_white(pal[4], 0.16)
        c_pts = pal[2]
        c_inset_l = _blend_white(pal[4], 0.45)
        c_inset_r = _blend_white(pal[2], 0.45)
        c_d60 = pal[4]
        c_d330 = pal[0]
        c_d910 = pal[2]
        c_circ_l = pal[0]
        c_circ_r = pal[3]
        c_cube_tint = _blend_white(pal[4], 0.10)
        hm_cmap = plt.get_cmap(cmap_env) if cmap_env else LinearSegmentedColormap.from_list(
            "recol_hm", [pal[4], pal[0], pal[1], pal[3], pal[2]], N=256
        )
    else:
        # Exact reference palette from 06261_nature-physics_Fig1.png
        c_afq = "#1BA31B"
        c_afm = "#E1DF5E"
        c_star = "#E02020"
        c_orb_red = "#D61E1E"
        c_orb_blue = "#1236D6"
        c_arrow_e = "#F2C618"
        c_band1 = "#FCF3DF"
        c_band2 = "#E3F2E5"
        c_band3 = "#EFECE7"
        c_pts = "#EE2C1B"
        c_inset_l = "#D2CCC8"
        c_inset_r = "#F2B6AE"
        c_d60 = "#0A0A0A"
        c_d330 = "#0000F2"
        c_d910 = "#F20000"
        c_circ_l = "#169426"
        c_circ_r = "#7B3A0D"
        c_cube_tint = "#F1E8F2"
        if cmap_env:
            hm_cmap = plt.get_cmap(cmap_env)
        else:
            hm_cmap = LinearSegmentedColormap.from_list(
                "natphys_jet",
                [
                    (0.00, "#000090"),
                    (0.10, "#0030E8"),
                    (0.24, "#0C83F4"),
                    (0.38, "#18EBE7"),
                    (0.52, "#88F574"),
                    (0.66, "#E8E217"),
                    (0.79, "#F5980C"),
                    (0.91, "#E5280A"),
                    (1.00, "#9E160E"),
                ],
                N=256,
            )

    # Exact aspect ratio 1556 / 1405 = 1.10747
    fig_w, fig_h = 10.0, 9.03
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Tiny invisible white corner anchors to lock exact figure AR under bbox_inches='tight'
    fig.add_artist(plt.Line2D([0.001, 0.999], [0.001, 0.999], transform=fig.transFigure,
                              linestyle="none", marker=".", markersize=0.6, color="#FFFFFF", alpha=1.0))

    # =========================================================================
    # Panel a: Magnetic field phase diagram + 3D quadrupole lattice inset
    # =========================================================================
    ax_a = fig.add_axes([0.068, 0.556, 0.448, 0.402])
    ax_a.set_xlim(0.0, 4.0)
    ax_a.set_ylim(0.0, 0.65)
    ax_a.set_xticks([0, 1, 2, 3, 4])
    ax_a.set_xticklabels(["0", "1", "2", "3", "4"], fontsize=9.8)
    ax_a.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax_a.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6"], fontsize=9.8)
    ax_a.tick_params(direction="in", length=4.5, width=0.85, top=False, right=False, pad=4)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.95)
    ax_a.spines["bottom"].set_linewidth(0.95)
    ax_a.set_xlabel(r"$B\ (\mathrm{T})$", fontsize=11.0, labelpad=3)
    ax_a.set_ylabel(r"$T\ (\mathrm{K})$", fontsize=11.0, labelpad=4)

    # Smooth AFQ boundary (green)
    afq_t = np.array([0.00, 0.08, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.64, 0.72, 0.80, 0.88, 0.94, 0.98, 1.00])
    afq_b = np.array([0.00, 0.18, 0.32, 0.48, 0.62, 0.78, 0.96, 1.18, 1.42, 1.65, 1.82, 1.91, 1.91, 1.82, 1.72])
    afq_y = np.array([0.380, 0.394, 0.415, 0.452, 0.495, 0.558, 0.594, 0.610, 0.612, 0.596, 0.562, 0.495, 0.380, 0.185, 0.000])
    t_s = np.linspace(0, 1, 240)
    sp_b = make_interp_spline(afq_t, afq_b, k=3)(t_s)
    sp_y = make_interp_spline(afq_t, afq_y, k=3)(t_s)
    sp_b[0], sp_y[0] = 0.0, 0.380
    sp_b[-1], sp_y[-1] = 1.72, 0.0

    # Smooth AFM boundary (yellow-olive)
    afm_t = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    afm_b = np.array([0.00, 0.18, 0.34, 0.46, 0.55, 0.585])
    afm_y = np.array([0.240, 0.228, 0.200, 0.155, 0.095, 0.000])
    afm_sb = make_interp_spline(afm_t, afm_b, k=3)(np.linspace(0, 1, 120))
    afm_sy = make_interp_spline(afm_t, afm_y, k=3)(np.linspace(0, 1, 120))
    afm_sb[0], afm_sy[0] = 0.0, 0.240
    afm_sb[-1], afm_sy[-1] = 0.585, 0.0

    # Fill AFQ & AFM phase regions
    poly_afq_x = np.concatenate([[0.0], sp_b, [0.0]])
    poly_afq_y = np.concatenate([[0.0], sp_y, [0.0]])
    ax_a.fill(poly_afq_x, poly_afq_y, color=_blend_white(c_afq, 0.09), zorder=1)
    poly_afm_x = np.concatenate([[0.0], afm_sb, [0.0]])
    poly_afm_y = np.concatenate([[0.0], afm_sy, [0.0]])
    ax_a.fill(poly_afm_x, poly_afm_y, color=_blend_white(c_afm, 0.14), zorder=2)

    ax_a.plot(sp_b, sp_y, color=c_afq, lw=2.8, zorder=3, solid_capstyle="round")
    ax_a.plot(afm_sb, afm_sy, color=c_afm, lw=2.8, zorder=3, solid_capstyle="round")

    # Experimental boundary markers on AFQ
    circ_afq = np.array([
        (0.00, 0.382), (0.24, 0.404), (0.41, 0.451), (0.51, 0.464), (0.61, 0.506),
        (0.72, 0.562), (0.88, 0.588), (1.03, 0.601), (1.18, 0.608), (1.32, 0.611),
        (1.48, 0.606), (1.62, 0.594), (1.76, 0.581), (1.84, 0.556), (1.92, 0.503),
        (2.02, 0.456), (1.91, 0.435), (1.88, 0.365), (1.83, 0.252), (1.78, 0.155),
    ])
    ax_a.scatter(circ_afq[:, 0], circ_afq[:, 1], s=17, facecolors="none", edgecolors="#111111", lw=0.95, zorder=4)

    x_afq = np.array([
        (1.85, 0.600), (1.94, 0.500), (1.88, 0.300), (1.76, 0.200), (1.74, 0.100), (1.72, 0.050),
    ])
    ax_a.scatter(x_afq[:, 0], x_afq[:, 1], s=48, marker="x", color="#111111", lw=1.25, zorder=5)

    # Experimental boundary markers on AFM
    d_afm = np.array([(0.00, 0.240), (0.20, 0.227), (0.34, 0.205), (0.41, 0.186), (0.48, 0.168)])
    ax_a.scatter(d_afm[:, 0], d_afm[:, 1], s=20, marker="D", facecolors="none", edgecolors="#111111", lw=0.95, zorder=4)
    p_afm = np.array([(0.42, 0.200), (0.55, 0.100), (0.59, 0.050)])
    ax_a.scatter(p_afm[:, 0], p_afm[:, 1], s=58, marker="+", color="#111111", lw=1.1, zorder=5)

    # Phase labels and field orientation
    ax_a.text(0.24, 0.603, r"$\mathbf{B} \parallel [001]$", fontsize=11.5, fontweight="bold", va="center", color="#111111")
    ax_a.text(0.92, 0.34, "四极序\n(AFQ)", fontsize=10.8, fontweight="normal", ha="center", va="center",
              color=c_afq, linespacing=1.15)
    ax_a.text(0.25, 0.088, "磁有序\n(AFM)", fontsize=9.8, fontweight="normal", ha="center", va="center",
              color="#9E9B26" if not has_recolor else c_afm, linespacing=1.15)

    # Red critical star on bottom spine at B = 1.72 T
    _draw_panel_star(ax_a, 1.72, 0.0, color=c_star, size=380, zorder=12)

    # 3D Quadrupole Lattice Cube Inset inside Panel a (right side)
    orb_img, cu, cv, sz_px = _render_quadrupole_cube_rgba(
        red_hex=c_orb_red, blue_hex=c_orb_blue, cube_tint=c_cube_tint, arrow_hex=c_arrow_e, size=420
    )
    # Place inset axes covering x=[2.08, 3.96], y=[0.228, 0.618]
    x0, x1, y0, y1 = 2.08, 3.96, 0.228, 0.618
    # Convert cube pixel corners to ax_a data coords
    cx_d = x0 + (cu / (sz_px - 1.0)) * (x1 - x0)
    cy_d = y1 - (cv / (sz_px - 1.0)) * (y1 - y0)

    # Soft translucent cube faces behind orbitals
    face_front = np.array([[4, 5, 6, 7]])
    face_top = np.array([[0, 1, 2, 3]])
    face_back = np.array([[0, 3, 7, 4]])
    for idxs, alp in [([0, 1, 2, 3], 0.55), ([0, 1, 5, 4], 0.45), ([4, 5, 6, 7], 0.35), ([2, 3, 7, 6], 0.30)]:
        ax_a.fill(cx_d[idxs], cy_d[idxs], color=c_cube_tint, alpha=alp, zorder=2.5, lw=0)

    # Cube wireframe edges (crisp thin dark gray)
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    for i, j in edges:
        ax_a.plot([cx_d[i], cx_d[j]], [cy_d[i], cy_d[j]], color="#555555", lw=0.75, zorder=3.2)

    # Orbitals RGBA image on top of cube edges
    ax_a.imshow(orb_img, extent=[x0, x1, y0, y1], origin="upper", aspect="auto", zorder=4.5, interpolation="bilinear")

    # Yellow conduction electron arrow curving inside the cube
    arr_xs = [3.16, 2.94, 2.81]
    arr_ys = [0.382, 0.409, 0.490]
    # Fading tail segment
    for k in range(10):
        t0, t1 = k / 10.0, (k + 1) / 10.0
        px0 = arr_xs[0] + t0 * (arr_xs[1] - arr_xs[0])
        py0 = arr_ys[0] + t0 * (arr_ys[1] - arr_ys[0])
        px1 = arr_xs[0] + t1 * (arr_xs[1] - arr_xs[0])
        py1 = arr_ys[0] + t1 * (arr_ys[1] - arr_ys[0])
        ax_a.plot([px0, px1], [py0, py1], color=c_arrow_e, lw=3.8, alpha=0.12 + 0.85 * t1,
                  solid_capstyle="round", zorder=5.2)
    ax_a.annotate("", xy=(arr_xs[2], arr_ys[2]), xytext=(arr_xs[1], arr_ys[1]),
                  arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55",
                                  color=c_arrow_e, lw=3.5, shrinkA=0, shrinkB=0),
                  zorder=5.5)
    ax_a.text(2.94, 0.470, r"$\mathrm{e}^-$", fontsize=10.5, fontweight="bold", color=c_arrow_e, zorder=6)

    # Crystal site and symmetry labels cleanly above cube orbitals
    ax_a.text(3.01, 0.618, "格点, 8c", fontsize=10.5, fontweight="normal", color="#111111", ha="center", va="center", zorder=6.5)
    ax_a.text(3.04, 0.576, r"$\Gamma_8$", fontsize=11.2, fontweight="bold", color=c_orb_blue, ha="center", va="center",
              bbox=dict(boxstyle="round,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.70), zorder=6.5)

    # =========================================================================
    # Panel b: 2D Neutron Scattering Intensity Heatmap
    # =========================================================================
    ax_b = fig.add_axes([0.625, 0.556, 0.355, 0.402])
    ax_b.set_xlim(-0.50, 2.00)
    ax_b.set_ylim(-0.36, 2.00)
    ax_b.set_xticks([-0.5, 0.0, 0.5, 1.0, 1.5, 2.0])
    ax_b.set_xticklabels(["0.5", "0", "0.5", "1.0", "1.5", "2.0"], fontsize=9.6)
    ax_b.set_yticks([-0.25, 0.0, 0.5, 1.0, 1.5, 2.0])
    ax_b.set_yticklabels(["0.25", "0", "0.5", "1.0", "1.5", "2.0"], fontsize=9.6)
    ax_b.tick_params(direction="out", length=3.0, width=0.8, pad=3)
    for sp in ("top", "right", "bottom", "left"):
        ax_b.spines[sp].set_visible(False)

    X_hm, Y_hm, Z_hm = _make_heatmap_data(seed=73)
    hm_cmap.set_bad("#FFFFFF")
    im = ax_b.imshow(
        Z_hm, extent=[-0.35, 2.00, -0.35, 2.00], origin="lower",
        cmap=hm_cmap, vmin=0.0, vmax=5.0, aspect="auto", interpolation="bilinear", zorder=1
    )

    # Crisp frame boundary lines & arrows matching Fig. 1b
    ax_b.plot([-0.50, 2.00], [2.00, 2.00], color="#111111", lw=0.85, zorder=4)
    ax_b.plot([2.00, 2.00], [-0.36, 2.00], color="#111111", lw=0.85, zorder=4)
    ax_b.annotate("", xy=(0.0, -0.36), xytext=(0.0, 2.00),
                  arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.38", color="#222222", lw=0.9), zorder=5)
    ax_b.annotate("", xy=(-0.50, 0.0), xytext=(2.00, 0.0),
                  arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.38", color="#222222", lw=0.9), zorder=5)

    # Dashed red-brown highlight along (1,0) -> (1.6,0)
    ax_b.plot([1.0, 1.60], [0.0, 0.0], color="#9B2E2E", lw=2.3, ls="--", zorder=5.2)

    # High-symmetry Bragg/reference points
    ax_b.scatter([0.0, 2.0, 2.0], [2.0, 2.0, 0.0], s=140, color="#4A4A4A", alpha=0.82,
               edgecolors="none", clip_on=False, zorder=6)
    ax_b.scatter([0.0], [0.0], s=125, marker="s", color="#4A4A4A", alpha=0.88, edgecolors="none", zorder=6)

    # X markers along Q-path
    ax_b.scatter([1.0], [0.0], s=140, marker="x", color=c_star, lw=2.8, zorder=7)
    ax_b.scatter([0.72], [0.72], s=110, marker="x", color="#483618", lw=2.5, zorder=7)
    ax_b.scatter([1.60], [0.0], s=110, marker="x", color="#264D3E", lw=2.5, zorder=7)

    # Curved dark olive arrow from (0.72, 0.72) to (0.98, 0.05)
    ax_b.annotate("", xy=(0.98, 0.04), xytext=(0.73, 0.70),
                  arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.45",
                                  color="#4D542E", lw=2.4, connectionstyle="arc3,rad=-0.22", alpha=0.85),
                  zorder=6.5)
    # Downward straight dark arrow at K = 1.0
    ax_b.annotate("", xy=(1.0, -0.35), xytext=(1.0, -0.05),
                  arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.46",
                                  color="#3D3D1C", lw=2.5, alpha=0.88),
                  zorder=6.5)

    # Subtle translucent plane tags inside panel b
    box_kw = dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.68)
    ax_b.text(-0.25, 0.115, r"$(H\ 0\ L)$", fontsize=8.8, ha="center", va="center", bbox=box_kw, zorder=6)
    ax_b.text(1.76, 0.095, r"$(H\ K\ 0)$", fontsize=8.8, ha="center", va="center", bbox=box_kw, zorder=6)
    ax_b.text(1.76, -0.24, r"$(H\ K\ H)$", fontsize=8.8, ha="center", va="center", bbox=box_kw, zorder=6)

    # Energy window tag at top right
    ax_b.text(1.94, 1.84, r"$\hbar\omega = [0.15\ 0.35]\ \mathrm{meV}$", fontsize=8.9, ha="right", va="center",
              bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.35), zorder=6)

    # Top annotation headers above y = 2.0
    ax_b.text(0.0, 2.08, r"$B = 1.7\ \mathrm{T}$", fontsize=10.2, ha="center", va="bottom", color="#111111", clip_on=False)
    ax_b.text(1.98, 2.08, r"$T = 50\ \mathrm{mK},\ \mathbf{B} \parallel [001]$", fontsize=10.2, ha="right", va="bottom", color="#111111", clip_on=False)

    # Split axis labels for dual scattering planes (no overlap!)
    ax_b.text(-0.88, 1.00, r"$(H\ 0\ 0)$ 中的 $H$", fontsize=10.2, rotation=90, ha="center", va="center", clip_on=False)
    ax_b.text(-0.88, -0.18, r"$(H\ 0\ H)$ 中的 $H$", fontsize=9.8, rotation=90, ha="center", va="center", clip_on=False)
    ax_b.text(-0.24, -0.60, r"$(0\ 0\ L)$ 中的 $L$", fontsize=10.0, ha="center", va="center", clip_on=False)
    ax_b.text(1.00, -0.60, r"$(0\ K\ 0)$ 中的 $K$", fontsize=10.2, ha="center", va="center", clip_on=False)

    # Embedded slim vertical colorbar strictly inside lower-left white cutout below y = 0
    cax = fig.add_axes([0.642, 0.563, 0.011, 0.046])
    cb = fig.colorbar(im, cax=cax, orientation="vertical")
    cb.set_ticks([0, 5])
    cb.set_ticklabels(["0", "5"])
    cb.ax.tick_params(labelsize=8.4, length=2.2, width=0.65, pad=2.0, direction="in")
    cb.outline.set_linewidth(0.75)
    cax.text(2.95, 0.50, "强度", transform=cax.transAxes, rotation=-90, ha="left", va="center", fontsize=8.4)

    # =========================================================================
    # Panel c: A vs B transport coefficient with shaded bands and zoom inset
    # =========================================================================
    ax_c = fig.add_axes([0.068, 0.068, 0.448, 0.394])
    ax_c.set_xlim(0.0, 6.0)
    ax_c.set_ylim(0.0, 152.0)
    ax_c.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax_c.set_xticklabels(["0", "1", "2", "3", "4", "5", "6"], fontsize=9.8)
    ax_c.set_yticks([0, 25, 50, 75, 100, 125, 150])
    ax_c.set_yticklabels(["0", "25", "50", "75", "100", "125", "150"], fontsize=9.8)
    ax_c.tick_params(direction="in", length=4.5, width=0.85, top=False, right=False, pad=4)
    for sp in ("top", "right", "bottom", "left"):
        ax_c.spines[sp].set_linewidth(0.95)
    ax_c.set_xlabel(r"$B\ (\mathrm{T})$", fontsize=11.0, labelpad=3)
    ax_c.set_ylabel(r"$A\ (\mu\Omega\,\mathrm{cm}\,\mathrm{K}^{-2})$", fontsize=11.0, labelpad=4)

    # Vertical phase regime shading
    ax_c.axvspan(0.0, 0.66, color=c_band1, zorder=0)
    ax_c.axvspan(0.66, 1.74, color=c_band2, zorder=0)
    ax_c.axvspan(1.74, 6.0, color=c_band3, zorder=0)

    # Transport coefficient data points matching Fig. 1c
    data_c = np.array([
        (0.00, 107.0, 1.2), (0.20, 111.5, 1.3), (0.30, 117.0, 1.5), (0.40, 122.0, 1.4),
        (0.50, 134.0, 1.8), (0.60, 141.0, 2.2), (0.70, 127.0, 1.4), (0.80, 121.5, 1.2),
        (1.00, 114.5, 2.0), (1.20, 102.0, 3.8), (1.50, 101.0, 1.5), (1.60, 103.5, 1.4),
        (1.69, 106.5, 1.6), (1.70, 108.0, 1.5), (1.72, 110.5, 2.0), (1.73, 121.5, 3.6),
        (1.74, 114.0, 2.6), (1.75, 101.5, 2.1), (1.80, 93.0, 1.4),  (2.00, 73.5, 1.3),
        (2.20, 58.0, 1.0),  (2.50, 41.0, 0.8),  (3.00, 27.0, 0.8),  (3.50, 18.0, 1.6),
        (3.80, 14.0, 0.7),  (3.90, 13.0, 0.7),  (4.00, 12.0, 0.7),  (4.20, 10.0, 0.6),
        (4.40, 8.2, 0.5),   (4.60, 7.6, 0.5),   (4.80, 6.2, 0.5),   (5.00, 4.9, 0.5),
        (5.10, 4.5, 0.5),   (5.50, 3.8, 0.5),   (5.70, 3.1, 0.5),
    ])
    ax_c.errorbar(
        data_c[:, 0], data_c[:, 1], yerr=data_c[:, 2],
        fmt="o", color=c_pts, markerfacecolor=c_pts, markeredgecolor="#111111",
        markeredgewidth=0.65, markersize=5.4, ecolor="#111111", elinewidth=0.85,
        capsize=2.4, capthick=0.85, zorder=4
    )

    ax_c.text(0.22, 14.5, r"$\mathbf{B} \parallel [0\ 0\ 1]$", fontsize=11.0, fontweight="bold", va="center")
    _draw_panel_star(ax_c, 1.73, 0.0, color=c_star, size=380, zorder=12)

    # Zoom-in inset inside Panel c (top & right spines only)
    ax_ins = fig.add_axes([0.270, 0.155, 0.175, 0.232], facecolor="none")
    ax_ins.set_xlim(1.67, 2.05)
    ax_ins.set_ylim(68, 128)
    ax_ins.xaxis.tick_top()
    ax_ins.xaxis.set_label_position("top")
    ax_ins.yaxis.tick_right()
    ax_ins.yaxis.set_label_position("right")
    ax_ins.set_xticks([1.7, 1.8, 1.9, 2.0])
    ax_ins.set_xticklabels(["1.7", "1.8", "1.9", "2.0"], fontsize=9.2)
    ax_ins.set_yticks([80, 100, 120])
    ax_ins.set_yticklabels(["80", "100", "120"], fontsize=9.2)
    ax_ins.tick_params(direction="in", length=3.8, width=0.8, pad=3)
    ax_ins.spines["left"].set_visible(False)
    ax_ins.spines["bottom"].set_visible(False)
    ax_ins.spines["top"].set_linewidth(0.85)
    ax_ins.spines["right"].set_linewidth(0.85)
    ax_ins.set_xlabel(r"$B\ (\mathrm{T})$", fontsize=10.2, labelpad=4)
    ax_ins.set_ylabel(r"$A\ (\mu\Omega\,\mathrm{cm}\,\mathrm{K}^{-2})$", fontsize=10.2, rotation=-90, labelpad=14)

    # Smooth thick translucent guide bands around B_Q
    bx_l = np.linspace(1.672, 1.727, 60)
    by_l = 98.0 + 28.0 * ((bx_l - 1.672) / 0.055) ** 1.35
    ax_ins.plot(bx_l, by_l, color=c_inset_l, lw=6.8, alpha=0.65, solid_capstyle="round", zorder=1)

    bx_r = np.linspace(1.734, 2.045, 90)
    by_r = 69.0 + 57.0 * np.exp(-((bx_r - 1.734) / 0.095) ** 0.72)
    ax_ins.plot(bx_r, by_r, color=c_inset_r, lw=6.8, alpha=0.72, solid_capstyle="round", zorder=1)

    # Dashed critical field vertical marker B_Q
    ax_ins.plot([1.732, 1.732], [86, 126], color="#111111", ls="--", lw=1.1, zorder=2)
    ax_ins.text(1.732, 82.5, r"$B_{\mathrm{Q}}$", fontsize=10.5, ha="center", va="top", color="#111111")

    ins_pts = np.array([
        (1.698, 106.5), (1.710, 108.0), (1.722, 110.2), (1.732, 121.8),
        (1.744, 113.5), (1.755, 101.2), (1.800, 93.2),  (2.000, 73.5),
    ])
    ax_ins.scatter(ins_pts[:, 0], ins_pts[:, 1], s=42, color=c_pts, edgecolors="#111111", lw=0.65, zorder=4)

    # =========================================================================
    # Panel d: Normalized derivative crossover curves + symmetry disks
    # =========================================================================
    ax_d = fig.add_axes([0.598, 0.068, 0.382, 0.394])
    ax_d.set_xlim(0.70, 1.30)
    ax_d.set_ylim(-0.08, 1.09)
    ax_d.set_xticks([0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3])
    ax_d.set_xticklabels(["0.7", "0.8", "0.9", "1.0", "1.1", "1.2", "1.3"], fontsize=9.8)
    ax_d.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_d.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=9.8)
    ax_d.tick_params(direction="in", length=4.5, width=0.85, top=False, right=False, pad=4)
    for sp in ("top", "right", "bottom", "left"):
        ax_d.spines[sp].set_linewidth(0.95)
    ax_d.set_xlabel(r"$B / B^*$", fontsize=11.0, labelpad=3)
    ax_d.set_ylabel(r"$\mathrm{d}(\rho_{\mathrm{H,fit}})/\mathrm{d}B/\Delta A$", fontsize=11.0, labelpad=4)

    # Ideal step function (thick light gray)
    ax_d.plot([0.70, 0.998, 1.002, 1.30], [0.0, 0.0, 1.0, 1.0], color="#C0C0C0", lw=4.8, zorder=1, solid_joinstyle="round")

    bx = np.linspace(0.70, 1.30, 400)
    y_60 = 1.0 / (1.0 + np.exp(-(bx - 1.0) / 0.0145))
    y_330 = 1.0 / (1.0 + np.exp(-(bx - 1.0) / 0.058))
    y_910 = 1.0 / (1.0 + np.exp(-(bx - 1.0) / 0.112))

    ax_d.plot(bx, y_60, color=c_d60, lw=2.1, label="60 mK", zorder=3)
    ax_d.plot(bx, y_330, color=c_d330, lw=2.1, label="330 mK", zorder=3)
    ax_d.plot(bx, y_910, color=c_d910, lw=2.1, label="910 mK", zorder=3)

    ax_d.text(0.725, 0.985, r"$\mathbf{B} \parallel [001]$", fontsize=11.2, fontweight="bold", va="center")
    leg = ax_d.legend(loc=(0.035, 0.65), frameon=False, fontsize=10.0, handlelength=1.45,
                      handletextpad=0.55, labelspacing=0.45)

    # Two visually circular phase disks (scaled by display aspect ratio)
    fig.canvas.draw()
    bbox_d = ax_d.get_window_extent()
    px_per_x = bbox_d.width / 0.60
    px_per_y = bbox_d.height / 1.17
    r_px = bbox_d.width * 0.110
    rx_d = 2.0 * r_px / px_per_x
    ry_d = 2.0 * r_px / px_per_y

    ax_d.add_patch(mpatches.Ellipse((0.822, 0.49), width=rx_d, height=ry_d, facecolor=c_circ_l, edgecolor="none", zorder=2))
    ax_d.add_patch(mpatches.Ellipse((1.186, 0.49), width=rx_d, height=ry_d, facecolor=c_circ_r, edgecolor="none", zorder=2))

    # Multi-color algebraic labels beneath each disk
    ax_d.text(0.805, 0.315, r"$\mathrm{c}$", fontsize=10.8, color="#C89E28", ha="right", va="center")
    ax_d.text(0.822, 0.315, r"$+$", fontsize=10.5, color="#111111", ha="center", va="center")
    ax_d.text(0.838, 0.315, r"$\sigma$", fontsize=11.2, color="#2478E0", ha="left", va="center")

    ax_d.text(1.150, 0.315, r"$\mathrm{c}$", fontsize=10.8, color="#B28C22", ha="right", va="center")
    ax_d.text(1.166, 0.315, r"$+$", fontsize=10.5, color="#111111", ha="center", va="center")
    ax_d.text(1.185, 0.315, r"$\sigma$", fontsize=11.2, color="#2478E0", ha="center", va="center")
    ax_d.text(1.203, 0.315, r"$+$", fontsize=10.5, color="#111111", ha="center", va="center")
    ax_d.text(1.220, 0.315, r"$\tau$", fontsize=11.2, color="#8E34BA", ha="left", va="center")

    # Red critical star at crossover (1.0, 0.5)
    _draw_panel_star(ax_d, 1.0, 0.50, color=c_star, size=400, zorder=12)

    # =========================================================================
    # Panel letters (Nature Physics lowercase bold sans-serif)
    # =========================================================================
    for label, px, py in [("a", 0.012, 0.985), ("b", 0.530, 0.985), ("c", 0.012, 0.482), ("d", 0.530, 0.482)]:
        fig.text(px, py, label, fontsize=15.0, fontweight="bold", ha="left", va="top", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
