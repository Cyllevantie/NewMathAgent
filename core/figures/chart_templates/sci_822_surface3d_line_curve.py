# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Ellipse, FancyArrowPatch, Polygon, Rectangle
from scipy import sparse
from scipy.sparse.linalg import spsolve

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


def _hex_to_rgb(hx):
    return np.array(mcolors.to_rgb(hx), dtype=float)


def _shade(hx, factor):
    """factor < 1 darkens toward black; factor > 1 lightens toward white."""
    rgb = _hex_to_rgb(hx)
    if factor <= 1.0:
        out = rgb * np.clip(factor, 0.0, 1.0)
    else:
        t = np.clip(factor - 1.0, 0.0, 1.0)
        out = rgb + (1.0 - rgb) * t
    return mcolors.to_hex(np.clip(out, 0.0, 1.0))


def _make_shades(base_hex):
    return [_shade(base_hex, 1.55), base_hex, _shade(base_hex, 0.72), _shade(base_hex, 0.42)]


def _build_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        field_cmap = plt.get_cmap(cmap_name)
    else:
        field_cmap = mcolors.LinearSegmentedColormap.from_list(
            "p_mag_ref",
            [
                (0.00, "#2454D6"),
                (0.22, "#6E92EB"),
                (0.42, "#DCE3F7"),
                (0.52, "#F2F0EE"),
                (0.72, "#F19B81"),
                (0.88, "#E3583B"),
                (1.00, "#D63A24"),
            ],
        )

    if has_pal:
        pal = get_palette("auto")
        c0 = pal[0 % len(pal)]
        c1 = pal[1 % len(pal)]
        c2 = pal[2 % len(pal)]
        c3 = pal[3 % len(pal)]
        c4 = pal[4 % len(pal)]
        rad_colors = _make_shades(c2)
        hyp_colors = _make_shades(c1)
        ring_colors = _make_shades(c0)
        shell_beta_base = _hex_to_rgb(c3)
        shell_alpha_base = _hex_to_rgb(_shade(c4, 1.35))
        scatter_d_color = c4
        band_color = _shade(c0, 1.92)
    else:
        rad_colors = ["#C2C2C2", "#848484", "#4D4D4D", "#121212"]
        hyp_colors = ["#D6B7ED", "#AE65D6", "#7A3CA1", "#4A148C"]
        ring_colors = ["#5D94EA", "#235BD4", "#103BA6", "#052078"]
        shell_beta_base = _hex_to_rgb("#2C6E10")
        shell_alpha_base = _hex_to_rgb("#9B9CA0")
        scatter_d_color = "#0C7F7F"
        band_color = "#F1F1F1"

    return {
        "field_cmap": field_cmap,
        "rad": rad_colors,
        "hyp": hyp_colors,
        "ring": ring_colors,
        "beta_rgb": shell_beta_base,
        "alpha_rgb": shell_alpha_base,
        "d_color": scatter_d_color,
        "band": band_color,
        "vline": "#6D7174",
    }


def _cap_params(v, R_beta=1.0):
    """Return cap center z c_a, radius R_a, pole height z_a for shape parameter v."""
    # Map v in [-0.6, 0.6] smoothly to pole height z_a
    z_a = 0.78 * v * R_beta
    if abs(z_a) < 1e-4:
        return z_a, np.inf, 0.0
    R_a = (R_beta ** 2 + z_a ** 2) / (2.0 * abs(z_a))
    c_a = z_a - np.sign(z_a) * R_a
    return z_a, R_a, c_a


def _z_cap_surface(r, z_a, R_a, c_a):
    """Height of top cap S_alpha at cylindrical radius r."""
    if not np.isfinite(R_a):
        return np.zeros_like(r, dtype=float)
    sgn = 1.0 if z_a >= 0 else -1.0
    inside = np.maximum(R_a ** 2 - r ** 2, 0.0)
    return c_a + sgn * np.sqrt(inside)


def _solve_meridian_field(v, r_def, z_def, nr=68, nz=90):
    """
    Solve an axisymmetric smooth director field (pr, pz) on the (r, z) meridian
    cross-section for shape parameter v, matching planar anchoring on S_alpha and
    homeotropic anchoring on S_beta, with a smooth defect core at (r_def, z_def).
    Returns grids and interpolated field sampler.
    """
    R_beta = 1.0
    z_a, R_a, c_a = _cap_params(v, R_beta)
    z_min = -R_beta - 0.02
    z_max = max(z_a, 0.0) + 0.02
    rs = np.linspace(0.0, R_beta + 0.02, nr)
    zs = np.linspace(z_min, z_max, nz)
    RR, ZZ = np.meshgrid(rs, zs)

    z_top = _z_cap_surface(np.minimum(RR, R_beta), z_a, R_a, c_a)
    z_bot = -np.sqrt(np.maximum(R_beta ** 2 - RR ** 2, 0.0))
    inside = (RR <= R_beta) & (ZZ <= z_top + 1e-6) & (ZZ >= z_bot - 1e-6)

    # Identify boundary pixels inside domain
    padded = np.pad(inside, 1, mode="constant", constant_values=False)
    is_bnd = inside & ~(
        padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
    )
    # Exclude symmetry axis r=0 from Dirichlet except bottom/top corners
    is_axis = is_bnd & (np.arange(nr)[None, :] == 0)
    # Build sparse linear system for smooth Laplace interpolation of (pr, pz)
    N = nr * nz

    def idx(iz, ir):
        return iz * nr + ir

    rows_r, cols_r, vals_r = [], [], []
    rhs_r = np.zeros(N, dtype=float)
    rows_z, cols_z, vals_z = [], [], []
    rhs_z = np.zeros(N, dtype=float)

    for iz in range(nz):
        for ir in range(nr):
            k = idx(iz, ir)
            if not inside[iz, ir]:
                rows_r.append(k); cols_r.append(k); vals_r.append(1.0)
                rows_z.append(k); cols_z.append(k); vals_z.append(1.0)
                continue

            r = rs[ir]
            z = zs[iz]
            d_top = abs(z - z_top[iz, ir])
            d_bot = abs(z - z_bot[iz, ir])

            if is_bnd[iz, ir] and not is_axis[iz, ir]:
                if d_bot <= d_top:
                    # Homeotropic inward on S_beta (points upward-inward)
                    norm = max(np.hypot(r, z), 1e-6)
                    pr_bc = -r / norm
                    pz_bc = -z / norm
                else:
                    # Planar inward tangent along S_alpha toward axis
                    if np.isfinite(R_a):
                        sgn = 1.0 if z_a >= 0 else -1.0
                        nr_s = r / R_a
                        nz_s = (z - c_a) / R_a
                        # tangent pointing toward decreasing r
                        pr_bc = -sgn * nz_s
                        pz_bc = sgn * nr_s
                        if pr_bc > 0:
                            pr_bc, pz_bc = -pr_bc, -pz_bc
                    else:
                        pr_bc, pz_bc = -1.0, 0.0
                    # Smoothly blend with S_beta near equator corner
                    if d_bot < 0.08:
                        w = d_bot / 0.08
                        norm = max(np.hypot(r, z), 1e-6)
                        pr_bc = w * pr_bc + (1.0 - w) * (-r / norm)
                        pz_bc = w * pz_bc + (1.0 - w) * (-z / norm)
                        m = max(np.hypot(pr_bc, pz_bc), 1e-6)
                        pr_bc /= m; pz_bc /= m

                rows_r.append(k); cols_r.append(k); vals_r.append(1.0); rhs_r[k] = pr_bc
                rows_z.append(k); cols_z.append(k); vals_z.append(1.0); rhs_z[k] = pz_bc
            elif is_axis[iz, ir]:
                # r = 0: pr = 0, pz approaches +1 near bottom and -0.2 near top
                rows_r.append(k); cols_r.append(k); vals_r.append(1.0); rhs_r[k] = 0.0
                if iz < nz - 1 and inside[iz + 1, ir] and d_bot > 0.04 and d_top > 0.04:
                    # Neumann dpz/dr = 0
                    rows_z.append(k); cols_z.append(k); vals_z.append(1.0)
                    rows_z.append(k); cols_z.append(idx(iz, ir + 1)); vals_z.append(-1.0)
                    rhs_z[k] = 0.0
                else:
                    pz_bc = 1.0 if d_bot <= d_top else -0.45
                    rows_z.append(k); cols_z.append(k); vals_z.append(1.0); rhs_z[k] = pz_bc
            else:
                # Interior 5-point stencil
                if ir == 0:
                    rows_r.append(k); cols_r.append(k); vals_r.append(1.0); rhs_r[k] = 0.0
                    rows_z.append(k); cols_z.append(k); vals_z.append(1.0)
                    rows_z.append(k); cols_z.append(idx(iz, ir + 1)); vals_z.append(-1.0)
                    rhs_z[k] = 0.0
                else:
                    rows_r.append(k); cols_r.append(k); vals_r.append(-4.0)
                    rows_z.append(k); cols_z.append(k); vals_z.append(-4.0)
                    for dz, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        kn = idx(iz + dz, ir + dr)
                        rows_r.append(k); cols_r.append(kn); vals_r.append(1.0)
                        rows_z.append(k); cols_z.append(kn); vals_z.append(1.0)

    Ar = sparse.csr_matrix((vals_r, (rows_r, cols_r)), shape=(N, N))
    Az = sparse.csr_matrix((vals_z, (rows_z, cols_z)), shape=(N, N))
    pr_sol = spsolve(Ar, rhs_r).reshape(nz, nr)
    pz_sol = spsolve(Az, rhs_z).reshape(nz, nr)

    # Blend subtle radial core deflection + exact smooth order parameter dip at (r_def, z_def)
    dr = RR - r_def
    dz = ZZ - z_def
    dist = np.hypot(dr, dz)

    # Smoothly steer streamlines around the core for crisp defect signature
    w_loc = np.exp(-(dist / 0.30) ** 2)
    ang = np.arctan2(dz, dr)
    # Mix a slight radial/looping local field near the core so arrowheads curve gracefully
    pr_core = -0.35 * np.cos(ang) + 0.25 * np.sin(ang)
    pz_core = 0.55 * np.sin(ang) + 0.30 * np.cos(ang)
    pr_mix = (1.0 - 0.38 * w_loc) * pr_sol + 0.38 * w_loc * pr_core
    pz_mix = (1.0 - 0.38 * w_loc) * pz_sol + 0.38 * w_loc * pz_core

    # Order parameter magnitude |p|: vivid blue (0) at defect core, smooth white halo, coral-red (~1) in bulk
    mag_pde = np.hypot(pr_sol, pz_sol)
    # Elongate core vertically along defect region matching reference Fig 3b
    if v >= 0.2:
        dist_ell = np.hypot(dr * 1.25, dz * 0.72)
        core_scale = 0.34
    elif v >= -0.05:
        dist_ell = np.hypot(dr * 1.22, dz * 0.80)
        core_scale = 0.30
    else:
        dist_ell = np.hypot(dr * 1.18, dz * 0.92)
        core_scale = 0.26
    core_ell = np.tanh((dist_ell / core_scale) ** 1.35)
    # Restore |p| only very close to outer spherical wall S_beta (do NOT erase top-dome core!)
    d_wall_bot = np.maximum(0.0, R_beta - np.hypot(RR, ZZ))
    wall_boost = np.exp(-(d_wall_bot / 0.11) ** 2)
    pmag = np.clip(0.92 * core_ell + 0.08 * mag_pde, 0.0, 1.0)
    pmag = np.clip(pmag * (1.0 - 0.58 * wall_boost) + 0.94 * 0.58 * wall_boost, 0.0, 1.0)
    pmag = np.where(inside, pmag, np.nan)

    # Normalize direction vectors for smooth streamline tracing
    pnorm = np.maximum(np.hypot(pr_mix, pz_mix), 1e-6)
    ur = np.where(inside, pr_mix / pnorm, 0.0)
    uz = np.where(inside, pz_mix / pnorm, 0.0)

    return rs, zs, inside, ur, uz, pmag, z_a, R_a, c_a


def _bilinear_sample(arr, rs, zs, r_q, z_q):
    """Fast vectorized bilinear interpolation."""
    nr = len(rs)
    nz = len(zs)
    fr = (r_q - rs[0]) / (rs[-1] - rs[0]) * (nr - 1)
    fz = (z_q - zs[0]) / (zs[-1] - zs[0]) * (nz - 1)
    ir = np.clip(np.floor(fr).astype(int), 0, nr - 2)
    iz = np.clip(np.floor(fz).astype(int), 0, nz - 2)
    tr = np.clip(fr - ir, 0.0, 1.0)
    tz = np.clip(fz - iz, 0.0, 1.0)
    v00 = arr[iz, ir]
    v01 = arr[iz, ir + 1]
    v10 = arr[iz + 1, ir]
    v11 = arr[iz + 1, ir + 1]
    return (1 - tz) * ((1 - tr) * v00 + tr * v01) + tz * ((1 - tr) * v10 + tr * v11)


def _trace_streamline(r0, z0, rs, zs, ur, uz, z_a, R_a, c_a, step=0.018, max_steps=160, R_max=0.92):
    """Trace forward and backward streamline in (r, z) meridian."""
    pts = [(r0, z0)]

    def valid(r, z):
        if r < 0.02 or r > R_max:
            return False
        if r * r + z * z > R_max * R_max:
            return False
        zt = float(_z_cap_surface(np.array([r]), z_a, R_a, c_a)[0])
        if z > zt - 0.055:
            return False
        if z < -np.sqrt(max(R_max ** 2 - r ** 2, 0.0)) + 0.03:
            return False
        return True

    def march(sgn):
        r, z = r0, z0
        seg = []
        for _ in range(max_steps):
            u1 = float(_bilinear_sample(ur, rs, zs, np.array([r]), np.array([z]))[0])
            w1 = float(_bilinear_sample(uz, rs, zs, np.array([r]), np.array([z]))[0])
            rm = r + 0.5 * sgn * step * u1
            zm = z + 0.5 * sgn * step * w1
            if not valid(rm, zm):
                break
            u2 = float(_bilinear_sample(ur, rs, zs, np.array([rm]), np.array([zm]))[0])
            w2 = float(_bilinear_sample(uz, rs, zs, np.array([rm]), np.array([zm]))[0])
            rn = r + sgn * step * u2
            zn = z + sgn * step * w2
            if not valid(rn, zn):
                break
            seg.append((rn, zn))
            r, z = rn, zn
        return seg

    fwd = march(1.0)
    bwd = march(-1.0)[::-1]
    return np.array(bwd + pts + fwd, dtype=float)


def _camera_basis(az_deg=-62.0, el_deg=19.0):
    """
    Build orthographic camera basis where:
      - z points straight up on screen (slightly tilted by el_deg)
      - x points right
      - y points up-right into the page (matches reference triad!)
    Wait: az=-62 puts +x right-down slightly and +y up-right.
    """
    az = np.radians(az_deg)
    el = np.radians(el_deg)
    # Viewing direction FROM origin TO camera
    cam = np.array([
        np.cos(el) * np.cos(az),
        np.cos(el) * np.sin(az),
        np.sin(el),
    ], dtype=float)
    cam /= np.linalg.norm(cam)
    world_up = np.array([0.0, 0.0, 1.0], dtype=float)
    right = np.cross(world_up, cam)
    right /= np.linalg.norm(right)
    up = np.cross(cam, right)
    up /= np.linalg.norm(up)
    return right, up, cam


def _project_pt(xyz, right, up):
    """Project (..., 3) world coords onto orthographic (u, w) screen coords."""
    return np.dot(xyz, right), np.dot(xyz, up)


def _render_cutaway_droplet(v, r_def, z_def, colors, size_px=340, az_deg=-62.0, el_deg=19.0):
    """
    Ray-cast a crisp 3D cutaway biphasic droplet at shape parameter v with exact
    orthographic camera, Phong-shaded green shell S_beta, gray cap S_alpha,
    thick rim edges, and interior |p| cut planes (xz and yz).
    """
    R_beta = 1.0
    R_in = 0.935
    cap_thick = 0.055
    rs, zs, inside, ur, uz, pmag, z_a, R_a, c_a = _solve_meridian_field(v, r_def, z_def)

    right, up, cam = _camera_basis(az_deg, el_deg)
    light1 = (-0.55 * right + 0.65 * up + 0.52 * cam)
    light1 /= np.linalg.norm(light1)
    light2 = (0.45 * right + 0.25 * up + 0.86 * cam)
    light2 /= np.linalg.norm(light2)

    lim = 1.12
    u_lin = np.linspace(-lim, lim, size_px)
    w_lin = np.linspace(-lim, lim, size_px)
    UU, WW = np.meshgrid(u_lin, w_lin)

    # Orthographic ray: p(t) = o + t * (-cam)
    O = UU[..., None] * right + WW[..., None] * up + 3.0 * cam
    D = -cam  # unit direction into screen

    H, W = size_px, size_px
    rgba = np.zeros((H, W, 4), dtype=float)
    zbuf = np.full((H, W), np.inf, dtype=float)

    beta_rgb = colors["beta_rgb"]
    alpha_rgb = colors["alpha_rgb"]
    field_cmap = colors["field_cmap"]

    def apply_phong(base_col, normal, ambient=0.34, diff_w=0.62, spec_w=0.22, shininess=22.0, rim_col=None):
        n = normal.copy()
        ndc = np.sum(n * cam, axis=-1, keepdims=True)
        n = np.where(ndc < 0, -n, n)
        d1 = np.clip(np.sum(n * light1, axis=-1), 0.0, 1.0)
        d2 = np.clip(np.sum(n * light2, axis=-1), 0.0, 1.0)
        h1 = light1 + cam
        h1 /= np.linalg.norm(h1)
        spec = np.clip(np.sum(n * h1, axis=-1), 0.0, 1.0) ** shininess
        col = base_col * (ambient + diff_w * d1 + 0.16 * d2)[..., None] + spec_w * spec[..., None]
        if rim_col is not None:
            fres = (1.0 - np.clip(np.abs(ndc[..., 0]), 0.0, 1.0)) ** 2.4
            col = col * (1.0 - 0.18 * fres[..., None]) + rim_col * (0.18 * fres[..., None])
        return np.clip(col, 0.0, 1.0)

    def update_buf(mask, t_hit, col):
        better = mask & (t_hit > 0) & (t_hit < zbuf)
        if np.any(better):
            zbuf[better] = t_hit[better]
            rgba[better, :3] = col[better]
            rgba[better, 3] = 1.0

    def sphere_hits(cx, cy, cz, rad):
        OC = O - np.array([cx, cy, cz])
        b = np.sum(OC * D, axis=-1)
        c = np.sum(OC * OC, axis=-1) - rad * rad
        disc = b * b - c
        valid = disc >= 0
        sq = np.sqrt(np.maximum(disc, 0.0))
        t1 = -b - sq
        t2 = -b + sq
        return valid, t1, t2

    def in_cutout(P):
        return (P[..., 0] > 0.0) & (P[..., 1] < 0.0)

    # 1. Outer green spherical shell S_beta (z <= 0, outside cutout)
    val, t1, t2 = sphere_hits(0.0, 0.0, 0.0, R_beta)
    for t in (t1, t2):
        P = O + t[..., None] * D
        m = val & (P[..., 2] <= 0.002) & (~in_cutout(P))
        if np.any(m):
            n = P / R_beta
            col = apply_phong(
                beta_rgb, n, ambient=0.28, diff_w=0.72, spec_w=0.22, shininess=18.0,
                rim_col=np.array([0.45, 0.72, 0.30])
            )
            update_buf(m, t, col)

    # 2. Inner green spherical shell (visible slightly inside concave bowl? no, rim only)
    val_i, t1i, t2i = sphere_hits(0.0, 0.0, 0.0, R_in)
    for t in (t1i, t2i):
        P = O + t[..., None] * D
        m = val_i & (P[..., 2] <= 0.002) & (~in_cutout(P))
        if np.any(m):
            n = -P / R_in
            col = apply_phong(beta_rgb * 0.55, n, ambient=0.25, diff_w=0.45, spec_w=0.05)
            update_buf(m, t, col)

    # 3. Top gray cap S_alpha (both outer surface and underside thickness)
    if np.isfinite(R_a):
        sgn = 1.0 if z_a >= 0 else -1.0
        for z_off, col_mult, is_top in ((0.0, 1.0, True), (-cap_thick, 0.65, False)):
            va, ta1, ta2 = sphere_hits(0.0, 0.0, c_a + z_off, R_a)
            for t in (ta1, ta2):
                P = O + t[..., None] * D
                rr = np.hypot(P[..., 0], P[..., 1])
                if sgn > 0:
                    cap_ok = P[..., 2] >= c_a + z_off
                else:
                    cap_ok = P[..., 2] <= c_a + z_off
                m = va & cap_ok & (rr <= R_beta) & (~in_cutout(P))
                if np.any(m):
                    n = (P - np.array([0.0, 0.0, c_a + z_off])) / R_a
                    if not is_top:
                        n = -n
                    col = apply_phong(
                        alpha_rgb * col_mult, n, ambient=0.42, diff_w=0.55, spec_w=0.16, shininess=16.0
                    )
                    update_buf(m, t, col)
        # Bevel rim along z=0 between cap edge and green shell
        if abs(D[2]) > 1e-6:
            t_eq = -O[..., 2] / D[..., 2]
            P = O + t_eq[..., None] * D
            rr = np.hypot(P[..., 0], P[..., 1])
            m = (rr >= R_in) & (rr <= R_beta + 0.005) & (~in_cutout(P))
            if np.any(m):
                n = np.zeros_like(P); n[..., 2] = 1.0
                col = apply_phong(alpha_rgb * 0.85, n, ambient=0.50, diff_w=0.42, spec_w=0.12)
                update_buf(m, t_eq, col)
    else:
        # Flat disk at z=0 and z=-cap_thick
        if abs(D[2]) > 1e-6:
            for z_pl, cm in ((0.0, 1.0), (-cap_thick, 0.65)):
                t_p = (z_pl - O[..., 2]) / D[..., 2]
                P = O + t_p[..., None] * D
                rr = np.hypot(P[..., 0], P[..., 1])
                m = (rr <= R_beta) & (~in_cutout(P))
                if np.any(m):
                    n = np.zeros_like(P); n[..., 2] = 1.0 if cm == 1.0 else -1.0
                    col = apply_phong(alpha_rgb * cm, n, ambient=0.48, diff_w=0.46, spec_w=0.12)
                    update_buf(m, t_p, col)

    # 4. Cut Plane A: xz-plane (y = 0, x >= 0) — broadside facing camera!
    if abs(D[1]) > 1e-6:
        t_xz = -O[..., 1] / D[..., 1]
        P = O + t_xz[..., None] * D
        rr = np.maximum(P[..., 0], 0.0)
        zz = P[..., 2]
        z_top_p = _z_cap_surface(np.minimum(rr, R_beta), z_a, R_a, c_a)
        z_bot_p = -np.sqrt(np.maximum(R_beta ** 2 - rr ** 2, 0.0))
        z_bot_in = -np.sqrt(np.maximum(R_in ** 2 - rr ** 2, 0.0))

        # Interior fluid field
        m_int = (
            (P[..., 0] >= 0.0)
            & (rr <= R_in)
            & (zz <= z_top_p - cap_thick)
            & (zz >= z_bot_in)
        )
        if np.any(m_int):
            pm = _bilinear_sample(pmag, rs, zs, np.clip(rr, rs[0], rs[-1]), np.clip(zz, zs[0], zs[-1]))
            pm = np.where(np.isnan(pm), 0.78, pm)
            col = field_cmap(np.clip(pm, 0.0, 1.0))[..., :3]
            # Subtle 3D shading across the cut plane (gentle shadow near top & outer edge)
            shade = 0.90 + 0.12 * (1.0 - rr / R_beta)
            col = np.clip(col * shade[..., None], 0.0, 1.0)
            # Crisp thin dark edge near outer corner
            edge = (np.abs(rr) < 0.015)
            col = np.where(edge[..., None], col * 0.65, col)
            update_buf(m_int, t_xz, col)

        # Green shell cross-section rim
        m_rim_b = (
            (P[..., 0] >= 0.0)
            & (rr <= R_beta)
            & (zz < 0.002)
            & (zz >= z_bot_p)
            & ((rr > R_in) | (zz < z_bot_in))
        )
        if np.any(m_rim_b):
            col = np.broadcast_to(np.clip(beta_rgb * 0.78, 0.0, 1.0), P.shape).copy()
            update_buf(m_rim_b, t_xz, col)

        # Gray cap cross-section rim
        m_rim_a = (
            (P[..., 0] >= 0.0)
            & (rr <= R_beta)
            & (zz <= z_top_p + 0.002)
            & (zz > z_top_p - cap_thick)
        )
        if np.any(m_rim_a):
            col = np.broadcast_to(np.clip(alpha_rgb * 0.72, 0.0, 1.0), P.shape).copy()
            update_buf(m_rim_a, t_xz, col)

    # 5. Cut Plane B: yz-plane (x = 0, y <= 0) — oblique left face!
    if abs(D[0]) > 1e-6:
        t_yz = -O[..., 0] / D[..., 0]
        P = O + t_yz[..., None] * D
        rr = np.maximum(-P[..., 1], 0.0)
        zz = P[..., 2]
        z_top_p = _z_cap_surface(np.minimum(rr, R_beta), z_a, R_a, c_a)
        z_bot_p = -np.sqrt(np.maximum(R_beta ** 2 - rr ** 2, 0.0))
        z_bot_in = -np.sqrt(np.maximum(R_in ** 2 - rr ** 2, 0.0))

        m_int = (
            (P[..., 1] <= 0.0)
            & (rr <= R_in)
            & (zz <= z_top_p - cap_thick)
            & (zz >= z_bot_in)
        )
        if np.any(m_int):
            pm = _bilinear_sample(pmag, rs, zs, np.clip(rr, rs[0], rs[-1]), np.clip(zz, zs[0], zs[-1]))
            pm = np.where(np.isnan(pm), 0.78, pm)
            col = field_cmap(np.clip(pm, 0.0, 1.0))[..., :3]
            # Slightly dimmer for left oblique face to create crisp 3D corner contrast!
            shade = 0.74 + 0.12 * (1.0 - rr / R_beta)
            col = np.clip(col * shade[..., None], 0.0, 1.0)
            edge = (np.abs(rr) < 0.015)
            col = np.where(edge[..., None], col * 0.65, col)
            update_buf(m_int, t_yz, col)

        m_rim_b = (
            (P[..., 1] <= 0.0)
            & (rr <= R_beta)
            & (zz < 0.002)
            & (zz >= z_bot_p)
            & ((rr > R_in) | (zz < z_bot_in))
        )
        if np.any(m_rim_b):
            col = np.broadcast_to(np.clip(beta_rgb * 0.56, 0.0, 1.0), P.shape).copy()
            update_buf(m_rim_b, t_yz, col)

        m_rim_a = (
            (P[..., 1] <= 0.0)
            & (rr <= R_beta)
            & (zz <= z_top_p + 0.002)
            & (zz > z_top_p - cap_thick)
        )
        if np.any(m_rim_a):
            col = np.broadcast_to(np.clip(alpha_rgb * 0.55, 0.0, 1.0), P.shape).copy()
            update_buf(m_rim_a, t_yz, col)

    # Flip vertical so origin='lower' maps accurately
    return rgba, lim, (rs, zs, ur, uz, z_a, R_a, c_a, right, up)


def _draw_panel_a(fig, colors):
    """Draw Panel a: 3D-shaded biphasic cap schematic with vectors and geometric annotations."""
    ax = fig.add_axes([0.004, 0.555, 0.214, 0.422])
    ax.set_xlim(-1.18, 1.44)
    ax.set_ylim(-1.18, 1.42)
    ax.set_aspect("equal")
    ax.axis("off")

    R_beta = 1.0
    z_a = 0.47
    R_a = (R_beta ** 2 + z_a ** 2) / (2.0 * z_a)
    c_a = z_a - R_a

    # High-res shaded left hemisphere (x <= 0)
    n = 360
    xs = np.linspace(-1.02, 0.02, n)
    zs = np.linspace(-1.02, 0.52, n)
    XX, ZZ = np.meshgrid(xs, zs)
    rgba = np.zeros((n, n, 4), dtype=float)

    light = np.array([-0.55, 0.48, 0.68])
    light /= np.linalg.norm(light)

    # Bottom green cap S_beta: x<=0, z<=0, r<=1
    r2_b = XX ** 2 + ZZ ** 2
    m_b = (XX <= 0.0) & (ZZ <= 0.0) & (r2_b <= R_beta ** 2)
    if np.any(m_b):
        yy = np.sqrt(np.maximum(R_beta ** 2 - r2_b[m_b], 0.0))
        nx = XX[m_b] / R_beta
        ny = yy / R_beta
        nz = ZZ[m_b] / R_beta
        diff = np.clip(nx * light[0] + nz * light[1] + ny * light[2], 0.0, 1.0)
        hv = light + np.array([0.0, 0.0, 1.0])
        hv /= np.linalg.norm(hv)
        spec = np.clip(nx * hv[0] + nz * hv[1] + ny * hv[2], 0.0, 1.0) ** 14
        col = colors["beta_rgb"][None, :] * (0.28 + 0.85 * diff[:, None]) + 0.16 * spec[:, None]
        rgba[m_b, :3] = np.clip(col, 0.0, 1.0)
        rgba[m_b, 3] = 1.0

    # Top gray cap S_alpha: x<=0, z>=0, inside cap circle centered at (0, c_a) radius R_a
    r2_a = XX ** 2 + (ZZ - c_a) ** 2
    m_a = (XX <= 0.0) & (ZZ >= 0.0) & (r2_a <= R_a ** 2)
    if np.any(m_a):
        yy = np.sqrt(np.maximum(R_a ** 2 - r2_a[m_a], 0.0))
        nx = XX[m_a] / R_a
        ny = yy / R_a
        nz = (ZZ[m_a] - c_a) / R_a
        diff = np.clip(nx * light[0] + nz * light[1] + ny * light[2], 0.0, 1.0)
        col = colors["alpha_rgb"][None, :] * (0.52 + 0.56 * diff[:, None])
        rgba[m_a, :3] = np.clip(col, 0.0, 1.0)
        rgba[m_a, 3] = 1.0

    ax.imshow(rgba, extent=[-1.02, 0.02, -1.02, 0.52], origin="lower", interpolation="bilinear", zorder=1)

    # Smooth subtle horizontal equator on left side
    ax.plot([-1.0, 0.0], [0.0, 0.0], color="#2F3032", lw=0.7, alpha=0.5, zorder=2)

    # Right side cross-section outlines
    th_a = np.linspace(np.pi / 2, np.arcsin(-c_a / R_a), 120)
    ax.plot(R_a * np.cos(th_a), c_a + R_a * np.sin(th_a), color="#68696C", lw=1.7, zorder=3)

    th_b = np.linspace(-np.pi / 2, 0.0, 120)
    beta_hex = mcolors.to_hex(np.clip(colors["beta_rgb"], 0, 1))
    ax.plot(R_beta * np.cos(th_b), R_beta * np.sin(th_b), color=beta_hex, lw=1.8, zorder=3)

    # z and x axes with arrowheads
    ax.annotate("", xy=(0.0, 1.24), xytext=(0.0, -1.14),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.55, mutation_scale=11), zorder=4)
    ax.annotate("", xy=(1.22, 0.0), xytext=(0.0, 0.0),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.55, mutation_scale=11), zorder=4)

    # Rotation arrow phi around z-axis
    arc_phi = Arc((0.0, 0.80), 0.30, 0.14, angle=0, theta1=135, theta2=410, color="#111111", lw=1.2, zorder=5)
    ax.add_patch(arc_phi)
    ax.annotate("", xy=(0.11, 0.745), xytext=(0.06, 0.735),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, mutation_scale=7), zorder=5)

    # Radius R_alpha dashed line from (0, c_a) to cap point (higher up so p0^alpha clears x-axis!)
    ang_a = np.radians(63.0)
    px_a = R_a * np.cos(ang_a)
    pz_a = c_a + R_a * np.sin(ang_a)
    ax.plot([0.0, px_a], [c_a, pz_a], color="#5B5C5E", ls=(0, (4, 3)), lw=1.15, zorder=3)

    # Normal vector n_hat & tangent vector p0^alpha with right-angle mark
    nx_a, nz_a = np.cos(ang_a), np.sin(ang_a)
    tx_a, tz_a = nz_a, -nx_a
    ax.annotate("", xy=(px_a + 0.40 * nx_a, pz_a + 0.40 * nz_a), xytext=(px_a, pz_a),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.3, mutation_scale=9), zorder=5)
    ax.annotate("", xy=(px_a + 0.44 * tx_a, pz_a + 0.44 * tz_a), xytext=(px_a, pz_a),
                arrowprops=dict(arrowstyle="-|>", color="#5F6063", lw=1.35, mutation_scale=9), zorder=5)
    sq = 0.085
    sq_pts = np.array([
        [px_a + sq * nx_a, pz_a + sq * nz_a],
        [px_a + sq * nx_a + sq * tx_a, pz_a + sq * nz_a + sq * tz_a],
        [px_a + sq * tx_a, pz_a + sq * tz_a],
    ])
    ax.plot(sq_pts[:, 0], sq_pts[:, 1], color="#111111", lw=0.9, zorder=5)

    # Radius R_beta dashed line from (0, 0) to green arc & radial vector p0^beta
    ang_b = np.radians(-35.0)
    px_b = R_beta * np.cos(ang_b)
    pz_b = R_beta * np.sin(ang_b)
    ax.plot([0.0, px_b], [0.0, pz_b], color=beta_hex, ls=(0, (4, 3)), lw=1.25, zorder=3)
    ax.annotate("", xy=(px_b + 0.40 * np.cos(ang_b), pz_b + 0.40 * np.sin(ang_b)), xytext=(px_b, pz_b),
                arrowprops=dict(arrowstyle="-|>", color=beta_hex, lw=1.45, mutation_scale=9.5), zorder=5)

    # Clean math annotations (well-separated, ZERO overlaps)
    ax.text(0.0, 1.30, "$z$", fontsize=11, ha="center", va="bottom", color="#111111")
    ax.text(1.28, -0.02, "$x$", fontsize=11, ha="left", va="center", color="#111111")
    ax.text(0.21, 0.86, "$\\phi$", fontsize=10.5, ha="left", va="center", color="#111111")
    ax.text(-0.96, 0.34, "$S_\\alpha$", fontsize=10.5, ha="right", va="center", color="#5F6063")
    ax.text(-0.88, -0.78, "$S_\\beta$", fontsize=10.5, ha="right", va="center", color=beta_hex)
    ax.text(0.06, 0.34, "$z_\\alpha$", fontsize=9.8, ha="left", va="center", color="#222222")
    ax.text(0.06, c_a + 0.02, "$c_\\alpha$", fontsize=9.8, ha="left", va="center", color="#222222")
    ax.text(0.45, -0.16, "$R_\\alpha$", fontsize=9.8, ha="left", va="center", color="#555555")
    ax.text(0.40, -0.58, "$R_\\beta$", fontsize=9.8, ha="left", va="center", color=beta_hex)
    ax.text(px_a + 0.38 * nx_a - 0.14, pz_a + 0.38 * nz_a + 0.04, "$\\hat{\\mathbf{n}}$",
            fontsize=10.5, ha="right", va="bottom", color="#111111")
    ax.text(px_a + 0.42 * tx_a + 0.05, pz_a + 0.42 * tz_a + 0.16, "$\\mathbf{p}_0^\\alpha$",
            fontsize=10.5, ha="left", va="bottom", color="#555555")
    ax.text(px_b + 0.40 * np.cos(ang_b) - 0.01, pz_b + 0.40 * np.sin(ang_b) + 0.12, "$\\mathbf{p}_0^\\beta$",
            fontsize=10.5, ha="left", va="bottom", color=beta_hex)


def _overlay_cut_streamlines(ax, meta, v, r_def, z_def, lim, size_px):
    """Project and draw crisp black streamlines with small directional arrowheads on both cut faces."""
    rs, zs, ur, uz, z_a, R_a, c_a, right, up = meta
    R_beta = 1.0

    # Carefully chosen seed radii & heights for clean evenly spaced streamlines
    r_seeds = [0.14, 0.30, 0.48, 0.66, 0.82]
    z_seeds = [-0.62, -0.35, -0.05, 0.22] if v > 0.2 else [-0.72, -0.48, -0.22]

    seeds = []
    for r0 in r_seeds:
        zb = -np.sqrt(max(R_beta ** 2 - r0 ** 2, 0.0)) + 0.09
        zt = float(_z_cap_surface(np.array([r0]), z_a, R_a, c_a)[0]) - 0.11
        if zt - zb > 0.12:
            for frac in (0.18, 0.50, 0.80):
                seeds.append((r0, zb + frac * (zt - zb)))

    # Keep only well-separated streamlines
    curves = []
    occupied = []
    min_dist = 0.125
    for r0, z0 in seeds:
        if any(np.hypot(r0 - oa, z0 - ob) < min_dist for oa, ob in occupied):
            continue
        tr = _trace_streamline(r0, z0, rs, zs, ur, uz, z_a, R_a, c_a, step=0.022, max_steps=110, R_max=0.90)
        if len(tr) < 10:
            continue
        curves.append(tr)
        for p in tr[::4]:
            occupied.append((p[0], p[1]))

    # Plot on BOTH faces: plane A (xz: x=r, y=0) and plane B (yz: x=0, y=-r)
    for plane_idx, alpha_lw, arrow_sz in ((0, 0.92, 5.2), (1, 0.48, 3.8)):
        for tr in curves:
            if plane_idx == 0:
                xyz = np.column_stack([tr[:, 0], np.zeros(len(tr)), tr[:, 1]])
            else:
                xyz = np.column_stack([np.zeros(len(tr)), -tr[:, 0], tr[:, 1]])
            pu, pw = _project_pt(xyz, right, up)
            ax.plot(pu, pw, color="#0D0D0D", lw=0.72 if plane_idx == 0 else 0.52,
                    alpha=alpha_lw, solid_capstyle="round", zorder=5)
            # Small directional arrowheads along streamline
            n = len(tr)
            idxs = [n // 3, (2 * n) // 3] if n > 28 else [n // 2]
            for k in idxs:
                if 1 <= k < n - 1:
                    du = pu[k + 1] - pu[k - 1]
                    dw = pw[k + 1] - pw[k - 1]
                    seg_len = np.hypot(du, dw)
                    if seg_len > 1e-4:
                        ax.annotate(
                            "",
                            xy=(pu[k] + 0.03 * du / seg_len, pw[k] + 0.03 * dw / seg_len),
                            xytext=(pu[k] - 0.03 * du / seg_len, pw[k] - 0.03 * dw / seg_len),
                            arrowprops=dict(
                                arrowstyle="-|>", color="#0D0D0D", lw=0.55 if plane_idx == 0 else 0.4,
                                mutation_scale=arrow_sz, alpha=alpha_lw, shrinkA=0, shrinkB=0
                            ),
                            zorder=6,
                        )


def _draw_panel_b(fig, colors):
    """Draw Panel b: colorbar, 3D axis triad, shaded transition band, and 5 cutaway spheres."""
    az_deg = -69.0
    el_deg = 13.5

    # Background shaded gray band spanning the middle 3 states (v = -0.3, 0, 0.3)
    bg_ax = fig.add_axes([0.215, 0.555, 0.778, 0.432], zorder=0)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")

    x_left_dash = 0.245
    x_right_dash = 0.822
    bg_ax.add_patch(Rectangle((x_left_dash, 0.14), x_right_dash - x_left_dash, 0.80,
                              facecolor=colors["band"], edgecolor="none", zorder=0))
    bg_ax.plot([x_left_dash, x_left_dash], [0.14, 0.94], color=colors["vline"], ls=(0, (3.2, 2.2)), lw=1.4, zorder=1)
    bg_ax.plot([x_right_dash, x_right_dash], [0.14, 0.94], color=colors["vline"], ls=(0, (3.2, 2.2)), lw=1.4, zorder=1)

    bg_ax.text(x_left_dash, 0.952, "$v = v_c^-$", fontsize=9.8, ha="center", va="bottom", color="#1A1A1A")
    bg_ax.text(x_right_dash, 0.952, "$v = v_c^+$", fontsize=9.8, ha="center", va="bottom", color="#1A1A1A")

    # v label on far left bottom of panel b
    bg_ax.text(0.015, 0.088, "参数 $v =$", fontsize=9.5, ha="left", va="center", color="#1A1A1A")

    # Colorbar at top-left of panel b (clear of label 'b')
    cb_ax = fig.add_axes([0.236, 0.868, 0.084, 0.024], zorder=4)
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cb_ax.imshow(grad, aspect="auto", cmap=colors["field_cmap"], extent=[0, 1, 0, 1], origin="lower")
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.9)
    cb_ax.text(0.0, 1.28, "0", fontsize=8.8, ha="center", va="bottom", color="#111111")
    cb_ax.text(1.0, 1.28, "1", fontsize=8.8, ha="center", va="bottom", color="#111111")
    cb_ax.text(0.5, 2.15, "场强 $|\\mathbf{p}|$", fontsize=9.2, ha="center", va="bottom", color="#111111")

    # 3D axis triad next to colorbar (exact match to camera!)
    tri_ax = fig.add_axes([0.328, 0.828, 0.078, 0.125], zorder=4)
    tri_ax.set_xlim(-0.22, 1.28)
    tri_ax.set_ylim(-0.22, 1.28)
    tri_ax.set_aspect("equal")
    tri_ax.axis("off")
    right, up, _ = _camera_basis(az_deg, el_deg)
    for vec, lbl, off in (
        (np.array([1.0, 0.0, 0.0]), "$x$", (0.10, -0.02)),
        (np.array([0.0, 1.0, 0.0]), "$y$", (0.04, 0.10)),
        (np.array([0.0, 0.0, 1.0]), "$z$", (0.0, 0.13)),
    ):
        pu, pw = _project_pt(vec, right, up)
        tri_ax.annotate("", xy=(pu * 0.82, pw * 0.82), xytext=(0.0, 0.0),
                        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.05, mutation_scale=7.5))
        tri_ax.text(pu * 0.86 + off[0], pw * 0.86 + off[1], lbl, fontsize=8.8, ha="center", va="center", color="#111111")

    # 5 large crisp cutaway spheres nestled across the band (v, r_def, z_def, x_center_fig, label)
    configs = [
        (-0.6, 0.09, -0.78, 0.308, "−0.6"),
        (-0.3, 0.09, -0.45, 0.482, "−0.3"),
        ( 0.0, 0.08, -0.20, 0.632, "0"),
        ( 0.3, 0.15,  0.04, 0.780, "0.3"),
        ( 0.6, 0.24,  0.26, 0.922, "0.6"),
    ]
    sphere_w = 0.168
    sphere_h = 0.374
    y_bot = 0.592

    for v, rd, zd, xc, lbl in configs:
        rgba, lim, meta = _render_cutaway_droplet(v, rd, zd, colors, size_px=280, az_deg=az_deg, el_deg=el_deg)
        sax = fig.add_axes([xc - sphere_w / 2.0, y_bot, sphere_w, sphere_h], zorder=3)
        sax.imshow(rgba, extent=[-lim, lim, -lim, lim], origin="lower", interpolation="bilinear", zorder=2)
        _overlay_cut_streamlines(sax, meta, v, rd, zd, lim, 280)
        sax.set_xlim(-lim, lim)
        sax.set_ylim(-lim, lim)
        sax.set_aspect("equal")
        sax.axis("off")

        fig.text(xc, 0.594, lbl, fontsize=9.5, ha="center", va="top", color="#1A1A1A")


def _draw_legend_box(fig, colors):
    """Draw Panel c custom legend box with topological defect icons and line style matrix."""
    lax = fig.add_axes([0.532, 0.132, 0.194, 0.340], zorder=3)
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")

    # Outer frame
    lax.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#FFFFFF", edgecolor="#A5A6AA", lw=1.0, zorder=0))
    # Subtle gray background strip for radial+1 column
    lax.add_patch(Rectangle((0.025, 0.045), 0.265, 0.915, facecolor=colors["band"], edgecolor="none", zorder=1))

    # --- Top-left icon: radial +1 hedgehog ---
    cx1, cy1 = 0.158, 0.785
    r_arr = 0.105
    for ang_deg in range(0, 360, 45):
        ang = np.radians(ang_deg)
        dx, dy = r_arr * np.cos(ang), r_arr * np.sin(ang) * 1.15
        lax.annotate("", xy=(cx1 + dx, cy1 + dy), xytext=(cx1, cy1),
                     arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=6.2,
                                     shrinkA=0, shrinkB=0), zorder=4)
    lax.plot(cx1, cy1, "o", color="#111111", ms=4.2, zorder=5)

    # --- Top-right icon: hyp+1 / r-ring diagram ---
    cx2, cy2 = 0.575, 0.785
    ring_col = colors["ring"][1]
    ring_fill = _shade(ring_col, 1.78)
    hyp_col = colors["hyp"][3]
    lax.add_patch(Ellipse((cx2, cy2), 0.34, 0.14, facecolor=ring_fill, edgecolor=ring_col,
                          ls=(0, (3, 2)), lw=1.05, zorder=2))
    # Horizontal arrows inward to purple center
    lax.annotate("", xy=(cx2 - 0.02, cy2), xytext=(cx2 - 0.27, cy2),
                 arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=6.2,
                                 shrinkA=0, shrinkB=0), zorder=4)
    lax.annotate("", xy=(cx2 + 0.02, cy2), xytext=(cx2 + 0.27, cy2),
                 arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=6.2,
                                 shrinkA=0, shrinkB=0), zorder=4)
    # Faint gray outgoing diagonal lines inside ring
    for sx in (-1, 1):
        for sy in (-1, 1):
            lax.annotate("", xy=(cx2 + sx * 0.12, cy2 + sy * 0.065), xytext=(cx2, cy2),
                         arrowprops=dict(arrowstyle="-|>", color="#8B8D92", lw=0.75, mutation_scale=5.0,
                                         shrinkA=0, shrinkB=0), zorder=3)
    # Curved black streamlines top & bottom
    for sy in (-1, 1):
        ts = np.linspace(-1.0, 1.0, 40)
        xs_c = cx2 + 0.18 * ts
        ys_c = cy2 + sy * (0.075 + 0.065 * np.exp(-(ts / 0.55) ** 2))
        lax.plot(xs_c, ys_c, color="#111111", lw=0.9, zorder=4)
        lax.annotate("", xy=(cx2, cy2 + sy * 0.165), xytext=(cx2, cy2 + sy * 0.07),
                     arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.85, mutation_scale=5.5), zorder=4)
    # Side white-filled blue-edge ring dots & center purple dot
    lax.plot([cx2 - 0.17, cx2 + 0.17], [cy2, cy2], "o", mfc="#FFFFFF", mec=ring_col, mew=1.2, ms=4.5, zorder=6)
    lax.plot(cx2, cy2, "o", color=hyp_col, ms=4.8, zorder=7)

    # Column headers (localized Chinese!)
    lax.text(0.158, 0.590, "径向+1", fontsize=8.4, ha="center", va="center", color="#1A1A1A", zorder=4)
    lax.text(0.455, 0.590, "双曲+1", fontsize=8.4, ha="center", va="center", color="#1A1A1A", zorder=4)
    lax.text(0.715, 0.590, "径向环", fontsize=8.4, ha="center", va="center", color="#1A1A1A", zorder=4)
    lax.text(0.905, 0.595, "$\\xi/R_0$", fontsize=8.6, ha="center", va="center", color="#1A1A1A", zorder=4)

    # 4 rows for xi/R0 = 0.4, 1, 10, 100
    ys_row = [0.470, 0.345, 0.215, 0.095]
    xi_lbls = ["0.4", "1", "10", "100"]
    x_cols = [(0.068, 0.248, colors["rad"], "o", False),
              (0.365, 0.545, colors["hyp"], "o", False),
              (0.625, 0.805, colors["ring"], "o", True)]

    for ri, (yr, xlbl) in enumerate(zip(ys_row, xi_lbls)):
        for x1, x2, pal, mk, is_open in x_cols:
            c = pal[ri]
            lax.plot([x1, x2], [yr, yr], color=c, lw=1.65, zorder=4)
            if ri == 1:
                xm = 0.5 * (x1 + x2)
                mfc = "#FFFFFF" if is_open else c
                lax.errorbar(
                    xm, yr, yerr=0.044, fmt=mk, color=c, mfc=mfc, mec=c,
                    mew=1.25, ms=4.8, capsize=2.6, elinewidth=1.0, zorder=5
                )
        lax.text(0.905, yr, xlbl, fontsize=8.6, ha="center", va="center", color="#1A1A1A", zorder=4)


def _draw_panels_cd(fig, colors):
    """Draw Panel c (z/R0, x/R0 vs v) and Panel d (P vs v) with exact curves and styling."""
    v_cm, v_cp = -0.52, 0.40

    def style_ax(ax, xticks, yticks, xlim, ylim, xlabel, ylabel):
        ax.axvspan(v_cm, v_cp, color=colors["band"], zorder=0)
        ax.axvline(v_cm, color=colors["vline"], ls=(0, (3.2, 2.2)), lw=1.35, zorder=1)
        ax.axvline(v_cp, color=colors["vline"], ls=(0, (3.2, 2.2)), lw=1.35, zorder=1)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)
        ax.set_xticklabels([f"{t:g}" if t >= 0 else f"−{abs(t):g}" for t in xticks], fontsize=8.5)
        ax.set_yticklabels([f"{t:g}" if t >= 0 else f"−{abs(t):g}" for t in yticks], fontsize=8.5)
        ax.set_xlabel(xlabel, fontsize=9.8, labelpad=3)
        ax.set_ylabel(ylabel, fontsize=9.8, labelpad=3)
        ax.tick_params(direction="out", length=3.2, width=0.8, colors="#222222", pad=2.5)
        for sp in ax.spines.values():
            sp.set_edgecolor("#444444")
            sp.set_linewidth(0.85)

    # ---------- Panel c-left: z / R_0 vs v ----------
    ax_z = fig.add_axes([0.056, 0.088, 0.194, 0.390])
    style_ax(ax_z, [-0.5, 0, 0.5, 1.0], [-1.0, -0.5, 0, 0.5],
             (-0.68, 1.08), (-1.38, 0.72), "形变参数 $v$", "相对高度 $z/R_0$")

    ax_z.text(v_cm - 0.03, 0.65, "$v = v_c^-$", fontsize=8.6, rotation=90, ha="right", va="top", color="#1A1A1A")
    ax_z.text(v_cp - 0.03, 0.65, "$v = v_c^+$", fontsize=8.6, rotation=90, ha="right", va="top", color="#1A1A1A")

    # Mid band: rad+1
    v_mid = np.array([-0.50, -0.40, -0.30, -0.20, -0.10, 0.0, 0.10, 0.20, 0.30, 0.40])
    z_rad1 = np.array([-1.09, -0.92, -0.78, -0.66, -0.55, -0.42, -0.30, -0.19, -0.10, -0.02])
    for ri, off in enumerate((-0.02, 0.0, 0.012, 0.018)):
        ax_z.plot(v_mid, z_rad1 + off, color=colors["rad"][ri], lw=1.25 if ri != 1 else 1.5, zorder=2 + ri * 0.1)
    ax_z.errorbar(v_mid, z_rad1, yerr=0.045, fmt="o", color=colors["rad"][1], mfc=colors["rad"][1],
                  mec=colors["rad"][1], ms=4.1, capsize=1.8, elinewidth=0.9, zorder=5)

    # Right band: hyp+1 and r-ring
    v_rt = np.array([0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.00])
    z_hyp = [
        np.array([-0.04, 0.00, 0.07, 0.13, 0.19, 0.24, 0.31]),
        np.array([-0.02, 0.05, 0.13, 0.21, 0.29, 0.37, 0.44]),
        np.array([ 0.00, 0.07, 0.16, 0.25, 0.33, 0.40, 0.46]),
        np.array([ 0.01, 0.08, 0.17, 0.26, 0.34, 0.42, 0.48]),
    ]
    z_rng = [
        np.array([0.07, 0.15, 0.24, 0.34, 0.43, 0.51, 0.59]),
        np.array([0.06, 0.14, 0.23, 0.32, 0.41, 0.49, 0.57]),
        np.array([0.04, 0.12, 0.21, 0.30, 0.38, 0.46, 0.53]),
        np.array([0.03, 0.11, 0.20, 0.28, 0.36, 0.44, 0.51]),
    ]
    for ri in range(4):
        ax_z.plot(v_rt, z_hyp[ri], color=colors["hyp"][ri], lw=1.3, zorder=3)
        ax_z.plot(v_rt, z_rng[ri], color=colors["ring"][ri], lw=1.3, zorder=3.5)
    ax_z.errorbar(v_rt, z_hyp[1], yerr=0.042, fmt="o", color=colors["hyp"][1], mfc=colors["hyp"][1],
                  mec=colors["hyp"][1], ms=4.1, capsize=1.8, elinewidth=0.9, zorder=5)
    ax_z.errorbar(v_rt, z_rng[1], yerr=0.042, fmt="o", color=colors["ring"][1], mfc="#FFFFFF",
                  mec=colors["ring"][1], mew=1.1, ms=4.2, capsize=1.8, elinewidth=0.9, zorder=6)

    # Short left-hand segments before v_c^-
    v_lf = np.array([-0.60, -0.52])
    ax_z.plot(v_lf, [-1.20, -1.10], color=colors["rad"][1], lw=1.3, zorder=3)
    ax_z.plot(v_lf, [-1.26, -1.12], color=colors["hyp"][1], lw=1.3, zorder=3.5)
    ax_z.plot(v_lf, [-1.18, -1.07], color=colors["ring"][1], lw=1.3, zorder=4)
    ax_z.plot(-0.58, -1.21, "o", mfc="#FFFFFF", mec=colors["ring"][1], mew=1.1, ms=4.0, zorder=6)
    ax_z.plot(-0.58, -1.24, "o", mfc=colors["hyp"][1], mec=colors["hyp"][1], ms=3.8, zorder=5)

    # ---------- Panel c-middle: x / R_0 vs v ----------
    ax_x = fig.add_axes([0.309, 0.088, 0.194, 0.390])
    style_ax(ax_x, [-0.5, 0, 0.5, 1.0], [0, 0.2, 0.4],
             (-0.68, 1.08), (-0.08, 0.53), "形变参数 $v$", "径向偏移 $x/R_0$")

    x_rad1 = np.array([0.022, 0.019, 0.017, 0.015, 0.014, 0.014, 0.014, 0.013, 0.013, 0.013])
    for ri in range(4):
        ax_x.plot(v_mid, x_rad1, color=colors["rad"][ri], lw=1.25, zorder=2.5)
    ax_x.errorbar(v_mid, x_rad1, yerr=0.044, fmt="o", color=colors["rad"][1], mfc=colors["rad"][1],
                  mec=colors["rad"][1], ms=4.0, capsize=2.0, elinewidth=0.9, zorder=5)

    x_hyp1 = np.array([0.012, 0.012, 0.013, 0.013, 0.014, 0.015, 0.015])
    for ri in range(4):
        ax_x.plot(v_rt, x_hyp1, color=colors["hyp"][ri], lw=1.25, zorder=3)
    ax_x.errorbar(v_rt, x_hyp1, yerr=0.042, fmt="o", color=colors["hyp"][1], mfc=colors["hyp"][1],
                  mec=colors["hyp"][1], ms=4.0, capsize=2.0, elinewidth=0.9, zorder=5)

    x_rng = [
        np.array([0.365, 0.392, 0.415, 0.435, 0.456, 0.478, 0.498]),
        np.array([0.212, 0.236, 0.262, 0.280, 0.296, 0.312, 0.328]),
        np.array([0.196, 0.201, 0.218, 0.231, 0.242, 0.252, 0.262]),
        np.array([0.193, 0.198, 0.212, 0.226, 0.238, 0.249, 0.259]),
    ]
    for ri in range(4):
        ax_x.plot(v_rt, x_rng[ri], color=colors["ring"][ri], lw=1.35, zorder=3.5)
    ax_x.errorbar(v_rt, x_rng[1], yerr=0.044, fmt="o", color=colors["ring"][1], mfc="#FFFFFF",
                  mec=colors["ring"][1], mew=1.1, ms=4.2, capsize=2.0, elinewidth=0.9, zorder=6)

    # Left-hand branch before v_c^-
    ax_x.plot(v_lf, [0.202, 0.232], color=colors["ring"][0], lw=1.25, zorder=3)
    ax_x.plot(v_lf, [0.165, 0.175], color=colors["ring"][1], lw=1.25, zorder=3)
    ax_x.plot(v_lf, [0.150, 0.156], color=colors["ring"][2], lw=1.25, zorder=3)
    ax_x.plot(v_lf, [0.148, 0.152], color=colors["ring"][3], lw=1.25, zorder=3)
    ax_x.errorbar(-0.58, 0.170, yerr=0.028, fmt="o", color=colors["ring"][1], mfc="#FFFFFF",
                  mec=colors["ring"][1], mew=1.1, ms=4.2, capsize=2.0, elinewidth=0.9, zorder=6)
    ax_x.errorbar(-0.58, 0.028, yerr=0.038, fmt="o", color=colors["hyp"][1], mfc=colors["hyp"][1],
                  mec=colors["hyp"][1], ms=4.0, capsize=2.0, elinewidth=0.9, zorder=5)

    # ---------- Panel c legend box ----------
    _draw_legend_box(fig, colors)

    # ---------- Panel d: P vs v ----------
    ax_d = fig.add_axes([0.794, 0.088, 0.194, 0.390])
    style_ax(ax_d, [-0.5, 0, 0.5, 1.0], [0.74, 0.77, 0.80],
             (-0.68, 1.08), (0.731, 0.822), "形变参数 $v$", "特征指标 $P$")

    v_d = np.arange(-0.6, 1.01, 0.1)
    p_d = np.array([
        0.816, 0.797, 0.784, 0.772, 0.761, 0.752, 0.744, 0.739,
        0.737, 0.738, 0.741, 0.745, 0.749, 0.753, 0.757, 0.759, 0.759
    ])
    ax_d.scatter(v_d, p_d, s=34, color=colors["d_color"], edgecolors="none", zorder=4)


def build_figure():
    colors = _build_colors()
    # Exact aspect ratio 2168 / 975 = 2.2236
    fig = plt.figure(figsize=(11.12, 5.00), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact figure bounding box & aspect ratio
    anc = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    anc.set_xlim(0, 1)
    anc.set_ylim(0, 1)
    anc.axis("off")
    anc.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, marker=".", ms=1)

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panels_cd(fig, colors)

    # Panel labels a, b, c, d (Nature style bold lowercase)
    fig.text(0.006, 0.966, "a", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.208, 0.966, "b", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.006, 0.488, "c", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.736, 0.488, "d", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
