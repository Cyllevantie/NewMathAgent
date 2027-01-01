# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter, binary_dilation, distance_transform_edt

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


def _get_theme():
    """Return colormap, gap bracket color, and span arrow color respecting env recolor vars."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        pal = get_palette("auto") if (env_pal or env_custom) else None
        gap_color = pal[0] if pal else "#D1362B"
        span_color = pal[1] if (pal and len(pal) > 1) else "#2B4D9B"
        return cmap, gap_color, span_color

    if env_pal or env_custom:
        pal = get_palette("auto")
        c_low = pal[3 % len(pal)] if len(pal) > 3 else pal[0]
        c_mid_low = pal[1 % len(pal)] if len(pal) > 1 else pal[0]
        c_high = pal[0]
        c_mid_high = pal[2 % len(pal)] if len(pal) > 2 else pal[-1]
        cmap = LinearSegmentedColormap.from_list(
            "recolor_div",
            [c_low, c_mid_low, "#F7F8FA", c_mid_high, c_high],
            N=256,
        )
        gap_color = pal[2 % len(pal)] if len(pal) > 2 else "#1A8A6E"
        span_color = pal[0]
        return cmap, gap_color, span_color

    # Exact Nature Physics diverging colormap matching reference swatches:
    # dark indigo (<0) -> royal purple -> violet -> lavender -> white (0) -> lemon yellow -> warm gold -> orange (>0)
    cmap = LinearSegmentedColormap.from_list(
        "berry_natphys",
        [
            (0.00, "#1D1B54"),
            (0.12, "#38247E"),
            (0.24, "#5E35A2"),
            (0.35, "#8352BC"),
            (0.44, "#B59BD3"),
            (0.50, "#FCFCFE"),
            (0.56, "#FAF29E"),
            (0.65, "#FCEA4B"),
            (0.76, "#FAD033"),
            (0.89, "#F19B1D"),
            (1.00, "#EB7611"),
        ],
        N=512,
    )
    return cmap, "#D1362B", "#2B4E9C"


def _fill_tiny_holes(rgba, max_hole_px=3):
    """Fill tiny 1-2 px radial moire gaps inside rendered surfaces cleanly."""
    a = rgba[..., 3]
    solid = a > 0.02
    if not np.any(solid):
        return rgba
    dil = binary_dilation(solid, iterations=1)
    # Only fill pixels completely bordered/bridged within 1 px of solid surface
    from scipy.ndimage import binary_closing
    closed = binary_closing(solid, iterations=2)
    holes = closed & (~solid)
    if np.any(holes):
        _, idx = distance_transform_edt(~solid, return_indices=True)
        out = rgba.copy()
        out[holes] = rgba[idx[0][holes], idx[1][holes]]
        return out
    return rgba


def _project_surface_to_layer(
    width,
    height,
    aspect,
    xc,
    yc,
    r_grid,
    th_grid,
    z_grid,
    val_grid,
    alpha_grid,
    cmap,
    ell_ratio=0.115,
    shade_strength=0.16,
    val_range=(0.0, 1.0),
):
    """
    Rasterize a parametric surface of revolution (r, theta) -> (x, y, z) onto an RGBA buffer
    using a vectorized z-buffer with smooth surface-normal lighting (zero mesh seams).
    """
    rgba = np.zeros((height, width, 4), dtype=np.float32)

    # World coordinates in isotropic width-units
    wx = r_grid * np.cos(th_grid)
    wy = r_grid * np.sin(th_grid)
    wz = z_grid

    # Compute surface normals via finite differences
    dr_x = np.gradient(wx, axis=0)
    dr_y = np.gradient(wy, axis=0)
    dr_z = np.gradient(wz, axis=0)
    dt_x = np.gradient(wx, axis=1)
    dt_y = np.gradient(wy, axis=1)
    dt_z = np.gradient(wz, axis=1)

    nx = dr_y * dt_z - dr_z * dt_y
    ny = dr_z * dt_x - dr_x * dt_z
    nz = dr_x * dt_y - dr_y * dt_x
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
    nx /= nlen
    ny /= nlen
    nz /= nlen

    # Screen coordinates (u, v in [0, 1])
    elev = np.arcsin(np.clip(ell_ratio, 0.04, 0.6))
    cos_e = np.cos(elev)
    sin_e = np.sin(elev)

    u = xc + wx
    v = yc + (wy * sin_e + wz * cos_e) * aspect
    depth = -wy * cos_e + wz * sin_e

    # Orient normals toward viewer (direction (0, -cos_e, sin_e))
    vdot = -ny * cos_e + nz * sin_e
    flip = np.where(vdot < 0.0, -1.0, 1.0)
    nx *= flip
    ny *= flip
    nz *= flip

    # Bright studio lighting matching Nature Physics luminous pastel-vivid rendering
    lx, ly, lz = -0.32, -0.78, 0.54
    ll = np.sqrt(lx * lx + ly * ly + lz * lz)
    ndotl = np.clip((nx * lx + ny * ly + nz * lz) / ll, 0.0, 1.0)
    shade = (1.0 - shade_strength) + shade_strength * (0.45 + 0.55 * ndotl)
    # Very gentle back-wall darkening for crisp concavity without dulling purple
    back_factor = 1.0 - 0.08 * np.clip(wy / (np.max(r_grid) + 1e-6), 0.0, 1.0)
    shade = np.clip(shade * back_factor, 0.80, 1.06)

    # Map normalized value to RGBA using cmap
    vmin, vmax = val_range
    vn = np.clip((val_grid - vmin) / (vmax - vmin + 1e-12), 0.0, 1.0)
    colors = cmap(vn).astype(np.float32)
    colors[..., :3] = np.clip(colors[..., :3] * shade[..., None], 0.0, 1.0)
    # Soft satin specular lift
    hx, hy, hz = lx, ly - cos_e, lz + sin_e
    hl = np.sqrt(hx * hx + hy * hy + hz * hz) + 1e-12
    spec = np.power(np.clip((nx * hx + ny * hy + nz * hz) / hl, 0.0, 1.0), 18.0) * 0.12
    colors[..., :3] = np.clip(colors[..., :3] + spec[..., None], 0.0, 1.0)
    colors[..., 3] = np.clip(alpha_grid, 0.0, 1.0)

    # Convert to integer pixel coordinates (row 0 = top, v=1)
    px = np.rint(u * (width - 1)).astype(np.int32)
    py = np.rint((1.0 - v) * (height - 1)).astype(np.int32)

    valid = (px >= 0) & (px < width) & (py >= 0) & (py < height) & (colors[..., 3] > 0.004)
    px_v = px[valid].ravel()
    py_v = py[valid].ravel()
    d_v = depth[valid].ravel()
    c_v = colors[valid].reshape(-1, 4)

    # Painter's sort back-to-front by depth so closer pixels cleanly overwrite farther ones
    order = np.argsort(d_v)
    px_s = px_v[order]
    py_s = py_v[order]
    c_s = c_v[order]

    rgba[py_s, px_s] = c_s
    rgba = _fill_tiny_holes(rgba)
    return rgba


def _composite_over(dst, src):
    """Porter-Duff src-over-dst RGBA compositing in [0, 1]."""
    sa = src[..., 3:4]
    da = dst[..., 3:4]
    out_a = sa + da * (1.0 - sa)
    out_rgb = (src[..., :3] * sa + dst[..., :3] * da * (1.0 - sa)) / np.maximum(out_a, 1e-8)
    dst[..., :3] = out_rgb
    dst[..., 3:4] = out_a


def _draw_shadow(canvas, xc, yc, rx, ry, strength=0.14):
    """Draw a very soft elliptical drop shadow on the RGBA canvas."""
    h, w, _ = canvas.shape
    yy, xx = np.mgrid[0:h, 0:w]
    u = xx / float(w - 1)
    v = 1.0 - yy / float(h - 1)
    d2 = ((u - xc) / rx) ** 2 + ((v - yc) / ry) ** 2
    alpha = strength * np.exp(-2.1 * d2)
    shadow = np.zeros_like(canvas)
    shadow[..., :3] = np.array([0.76, 0.77, 0.80], dtype=np.float32)
    shadow[..., 3] = np.clip(alpha, 0.0, 1.0)
    _composite_over(canvas, shadow)


def _draw_hex_plane(canvas):
    """Draw the tilted translucent hexagonal Brillouin zone slab with crisp front bevel."""
    h, w, _ = canvas.shape
    yy, xx = np.mgrid[0:h, 0:w]
    u = xx / float(w - 1)
    v = 1.0 - yy / float(h - 1)

    # Top face polygon (normalized figure coords, closely matching reference hexagon)
    top_verts = np.array([
        [0.095, 0.592],  # left
        [0.258, 0.500],  # front-bottom
        [0.618, 0.514],  # front-right
        [0.668, 0.642],  # far-right
        [0.578, 0.694],  # back-right (fades gently)
        [0.215, 0.668],  # back-left (fades gently)
    ], dtype=np.float32)

    pts = np.column_stack([u.ravel(), v.ravel()])
    mask_top = MplPath(top_verts).contains_points(pts).reshape(h, w)

    # Bevel (front thickness slab) below the front visible edges
    thick = 0.011
    bevel_l = np.array([
        [0.095, 0.592],
        [0.258, 0.500],
        [0.258, 0.500 - thick],
        [0.095, 0.592 - thick],
    ], dtype=np.float32)
    bevel_r = np.array([
        [0.258, 0.500],
        [0.618, 0.514],
        [0.618, 0.514 - thick],
        [0.258, 0.500 - thick],
    ], dtype=np.float32)
    bevel_fr = np.array([
        [0.618, 0.514],
        [0.668, 0.642],
        [0.668, 0.642 - thick * 0.85],
        [0.618, 0.514 - thick],
    ], dtype=np.float32)

    mask_bl = MplPath(bevel_l).contains_points(pts).reshape(h, w)
    mask_br = MplPath(bevel_r).contains_points(pts).reshape(h, w)
    mask_bfr = MplPath(bevel_fr).contains_points(pts).reshape(h, w)

    layer = np.zeros_like(canvas)

    # Diagonal color & alpha gradient: cooler light blue-grey near front-left, fading toward white at back-right
    grad_t = np.clip((v - 0.49) / 0.19 + 0.22 * (u - 0.18), 0.0, 1.0)
    # Cool slate-blue grey to near-white
    c_front = np.array([0.74, 0.77, 0.83], dtype=np.float32)
    c_back = np.array([0.95, 0.96, 0.98], dtype=np.float32)
    top_rgb = c_front[None, None, :] * (1.0 - grad_t[..., None]) + c_back[None, None, :] * grad_t[..., None]
    top_alpha = np.clip(0.92 - 0.65 * np.power(grad_t, 1.45), 0.0, 0.94)

    # Slight soft anti-aliasing at edges via light Gaussian blur on mask
    m_top_f = gaussian_filter(mask_top.astype(np.float32), sigma=0.8)
    layer[..., :3] = top_rgb
    layer[..., 3] = m_top_f * top_alpha

    # Soft highlight rim just inside the front-left and front-right top edges
    _composite_over(canvas, layer)

    # Draw beveled side faces (darker slate-grey along front edges)
    b_layer = np.zeros_like(canvas)
    m_bl_f = gaussian_filter(mask_bl.astype(np.float32), sigma=0.55)
    m_br_f = gaussian_filter(mask_br.astype(np.float32), sigma=0.55)
    m_bfr_f = gaussian_filter(mask_bfr.astype(np.float32), sigma=0.55)

    fade_l = np.clip((u - 0.09) / 0.12, 0.35, 1.0)
    fade_r = np.clip(1.0 - 0.35 * ((u - 0.56) / 0.12), 0.55, 1.0)

    b_layer[mask_bl, :3] = np.array([0.55, 0.59, 0.66], dtype=np.float32)
    b_layer[mask_br, :3] = np.array([0.62, 0.66, 0.72], dtype=np.float32)
    b_layer[mask_bfr, :3] = np.array([0.69, 0.72, 0.78], dtype=np.float32)
    b_alpha = np.maximum.reduce([
        m_bl_f * 0.92 * fade_l,
        m_br_f * 0.90 * fade_r,
        m_bfr_f * 0.68,
    ])
    # Fill RGB for softened edge pixels
    rgb_fill = (
        m_bl_f[..., None] * np.array([0.55, 0.59, 0.66], dtype=np.float32)
        + m_br_f[..., None] * np.array([0.62, 0.66, 0.72], dtype=np.float32)
        + m_bfr_f[..., None] * np.array([0.69, 0.72, 0.78], dtype=np.float32)
    )
    denom = (m_bl_f + m_br_f + m_bfr_f)[..., None] + 1e-8
    b_layer[..., :3] = rgb_fill / denom
    b_layer[..., 3] = np.clip(b_alpha, 0.0, 1.0)
    _composite_over(canvas, b_layer)


def _render_band_stack(canvas, width, height, aspect, xc, y_off, cmap, which_bands):
    """
    Render requested subset of the 6 Floquet-Bloch bands for a Dirac valley stack
    centered at (xc, y_off).
    Band indices (bottom to top):
      0: bottom wide dome (6th)
      1: lower medium dome (5th)
      2: lower middle fading cone (4th, just under hexagon)
      3: upper middle fading cone (3rd, just above hexagon)
      4: upper medium bowl (2nd)
      5: top wide bowl (1st)
    """
    nt = 1350
    nr = 420
    th_1d = np.linspace(0.0, 2.0 * np.pi, nt, endpoint=False)

    # Map every band cleanly across royal purple (0.28) -> crisp white (0.50) -> bright lemon yellow (0.65)
    # matching the vivid luminous band hues of the reference image (never dark indigo or harsh orange!)
    VAL_LO, VAL_HI = 0.28, 0.66

    def _band_color_by_z(z_arr):
        z_min, z_max = np.min(z_arr), np.max(z_arr)
        zn = np.clip((z_arr - z_min) / (z_max - z_min + 1e-12), 0.0, 1.0)
        # High z -> purple (VAL_LO), mid z -> white (0.50), low z -> bright lemon yellow (VAL_HI)
        return VAL_HI - (VAL_HI - VAL_LO) * zn

    def _add(r_1d, z_func, val_func, alpha_func, yc_band, ell=0.115, shade=0.16):
        rr, tt = np.meshgrid(r_1d, th_1d, indexing="ij")
        zz = z_func(rr)
        vv = val_func(rr, zz)
        aa = alpha_func(rr)
        layer = _project_surface_to_layer(
            width, height, aspect, xc, yc_band, rr, tt, zz, vv, aa, cmap,
            ell_ratio=ell, shade_strength=shade, val_range=(0.0, 1.0),
        )
        _composite_over(canvas, layer)

    s = 1.0 / aspect

    if 0 in which_bands:
        # Band 0: Bottom wide dome (concave down, flat-ish indented purple top, white mid, bright yellow skirt)
        r_max = 0.149
        r_min = 0.056
        r_1d = np.linspace(r_min, r_max, nr)
        rn = lambda r: (r - r_min) / (r_max - r_min)
        z_f = lambda r: -0.072 * s * np.power(rn(r), 1.32)
        # Inner flat purple top disk closing the center cleanly
        r_cap = np.linspace(0.001, r_min + 0.008, 120)
        _add(
            r_cap,
            lambda r: -0.003 * s * ((r / (r_min + 0.008)) ** 2),
            lambda r, z: 0.34 + 0.04 * (r / (r_min + 0.008)),
            lambda r: np.ones_like(r),
            yc_band=0.287 + y_off,
            ell=0.112,
            shade=0.14,
        )
        _add(
            r_1d,
            z_f,
            lambda r, z: _band_color_by_z(z),
            lambda r: np.ones_like(r),
            yc_band=0.287 + y_off,
            ell=0.112,
            shade=0.18,
        )

    if 1 in which_bands:
        # Band 1: Lower medium dome (slight central crater dip, purple top, white mid, bright yellow rim)
        r_max = 0.115
        r_1d = np.linspace(0.001, r_max, nr)
        z_f = lambda r: (
            -0.068 * s * np.power(np.clip((r - 0.044) / (r_max - 0.044), 0.0, 1.0), 1.28)
            - 0.005 * s * np.exp(-((r / 0.036) ** 2))
            + 0.002 * s * np.exp(-(((r - 0.050) / 0.016) ** 2))
        )
        _add(
            r_1d,
            z_f,
            lambda r, z: _band_color_by_z(z),
            lambda r: np.ones_like(r),
            yc_band=0.376 + y_off,
            ell=0.112,
            shade=0.17,
        )

    if 2 in which_bands:
        # Band 2: Lower-middle Dirac cone (purple tip pointing UP toward hexagon, white mid, fading yellow skirt)
        r_max = 0.095
        r_1d = np.linspace(0.0005, r_max, nr)
        rn = lambda r: r / r_max
        z_f = lambda r: -0.052 * s * (np.sqrt(0.025 + (rn(r) * 1.48) ** 2) - np.sqrt(0.025)) / (np.sqrt(0.025 + 1.48 ** 2) - np.sqrt(0.025))
        alpha_f = lambda r: np.clip(1.0 - np.power(np.clip((rn(r) - 0.36) / 0.58, 0.0, 1.0), 1.45), 0.0, 1.0)
        _add(
            r_1d,
            z_f,
            lambda r, z: VAL_LO + (VAL_HI - VAL_LO) * np.clip(rn(r) / 0.62, 0.0, 1.0),
            alpha_f,
            yc_band=0.483 + y_off,
            ell=0.118,
            shade=0.15,
        )

    if 3 in which_bands:
        # Band 3: Upper-middle Dirac cone (yellow tip pointing DOWN toward hexagon, white mid, fading purple/white skirt)
        r_max = 0.096
        r_1d = np.linspace(0.0005, r_max, nr)
        rn = lambda r: r / r_max
        z_f = lambda r: +0.052 * s * (np.sqrt(0.025 + (rn(r) * 1.50) ** 2) - np.sqrt(0.025)) / (np.sqrt(0.025 + 1.50 ** 2) - np.sqrt(0.025))
        alpha_f = lambda r: np.clip(1.0 - np.power(np.clip((rn(r) - 0.42) / 0.54, 0.0, 1.0), 1.38), 0.0, 1.0)
        _add(
            r_1d,
            z_f,
            lambda r, z: VAL_HI - (VAL_HI - VAL_LO) * np.clip(rn(r) / 0.64, 0.0, 1.0),
            alpha_f,
            yc_band=0.548 + y_off,
            ell=0.118,
            shade=0.15,
        )

    if 4 in which_bands:
        # Band 4: Upper medium bowl (concave up: luminous purple upper wall -> crisp white mid -> bright yellow bottom)
        r_max = 0.114
        r_1d = np.linspace(0.001, r_max, nr)
        z_f = lambda r: (
            +0.068 * s * np.power(np.clip((r - 0.046) / (r_max - 0.046), 0.0, 1.0), 1.25)
            + 0.004 * s * np.exp(-((r / 0.036) ** 2))
            - 0.002 * s * np.exp(-(((r - 0.050) / 0.016) ** 2))
        )
        _add(
            r_1d,
            z_f,
            lambda r, z: _band_color_by_z(z),
            lambda r: np.ones_like(r),
            yc_band=0.662 + y_off,
            ell=0.112,
            shade=0.16,
        )

    if 5 in which_bands:
        # Band 5: Top wide bowl (concave up: broad luminous purple upper wall -> crisp white mid -> bright yellow bottom)
        r_max = 0.152
        r_1d = np.linspace(0.001, r_max, nr)
        z_f = lambda r: +0.076 * s * np.power(np.clip((r - 0.058) / (r_max - 0.058), 0.0, 1.0), 1.22)
        _add(
            r_1d,
            z_f,
            lambda r, z: _band_color_by_z(z),
            lambda r: np.ones_like(r),
            yc_band=0.758 + y_off,
            ell=0.112,
            shade=0.16,
        )


def _draw_gap_bracket(ax, x_mid, y_low, y_high, label, color, tick_half=0.022):
    """Draw a clean red gap-measurement bracket with horizontal ticks and double-headed arrow."""
    ax.plot([x_mid - tick_half, x_mid + tick_half], [y_low, y_low], color=color, lw=2.0, solid_capstyle="butt", zorder=12)
    ax.plot([x_mid - tick_half, x_mid + tick_half], [y_high, y_high], color=color, lw=2.0, solid_capstyle="butt", zorder=12)
    ax.annotate(
        "",
        xy=(x_mid, y_high),
        xytext=(x_mid, y_low),
        arrowprops=dict(arrowstyle="<|-|>,head_width=0.24,head_length=0.38", color=color, lw=1.7, shrinkA=1.0, shrinkB=1.0),
        zorder=13,
    )
    ax.text(
        x_mid - tick_half - 0.008,
        0.5 * (y_low + y_high),
        label,
        color="#111111",
        fontsize=15.5,
        ha="right",
        va="center",
        zorder=14,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, gap_color, span_color = _get_theme()

    # Exact reference canvas dimensions: 967 x 604 (AR = 1.601)
    fig_w, fig_h = 9.67, 6.04
    aspect = fig_w / fig_h

    # Supersampled 3D raster canvas for ultra-smooth edges and seamless surfaces
    rw, rh = 1450, 906
    canvas = np.zeros((rh, rw, 4), dtype=np.float32)

    # 1. Soft floor drop shadows beneath K' and K stacks
    _draw_shadow(canvas, xc=0.285, yc=0.152, rx=0.195, ry=0.064, strength=0.17)
    _draw_shadow(canvas, xc=0.660, yc=0.168, rx=0.205, ry=0.070, strength=0.22)

    # 2. Bottom bands (0, 1) — below the hexagonal plane
    k_prime_x, k_prime_y = 0.284, 0.000
    k_x, k_y = 0.625, 0.026

    _render_band_stack(canvas, rw, rh, aspect, k_prime_x, k_prime_y, cmap, which_bands=(0, 1))
    _render_band_stack(canvas, rw, rh, aspect, k_x, k_y, cmap, which_bands=(0, 1))

    # 3. Tilted translucent hexagonal Brillouin zone slab separating bands 2 and 3
    _draw_hex_plane(canvas)

    # Render lower-middle Dirac cones (2) slightly in front of the bevel edge so both purple tips show cleanly
    _render_band_stack(canvas, rw, rh, aspect, k_prime_x, k_prime_y, cmap, which_bands=(2,))
    _render_band_stack(canvas, rw, rh, aspect, k_x, k_y, cmap, which_bands=(2,))

    # 4. Upper-middle Dirac cones (3) and upper bowls (4, 5) — above the hexagonal plane
    _render_band_stack(canvas, rw, rh, aspect, k_prime_x, k_prime_y, cmap, which_bands=(3, 4, 5))
    _render_band_stack(canvas, rw, rh, aspect, k_x, k_y, cmap, which_bands=(3, 4, 5))

    # Composite onto pure white background
    bg = np.ones((rh, rw, 3), dtype=np.float32)
    alpha = canvas[..., 3:4]
    rgb_final = canvas[..., :3] * alpha + bg * (1.0 - alpha)
    rgb_final = np.clip(rgb_final, 0.0, 1.0)

    # Create figure & full-bleed 2D axes locked to exact reference AR
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible near-white corner anchors lock tight bounding box to exact 9.67x6.04 aspect ratio
    ax.scatter([0.001, 0.999], [0.001, 0.999], s=1.0, color="#FEFEFE", zorder=0, linewidths=0)

    # Draw rendered 3D scene
    ax.imshow(rgb_final, extent=[0.0, 1.0, 0.0, 1.0], origin="upper", aspect="auto", interpolation="bilinear", zorder=1)

    # Panel label 'c'
    ax.text(0.042, 0.915, "c", fontsize=26, fontweight="bold", color="#000000", ha="left", va="center", zorder=15)

    # Valley labels K' and K
    ax.text(0.186, 0.885, "K'", fontsize=18.5, color="#000000", ha="center", va="center", zorder=15)
    ax.text(0.515, 0.920, "K", fontsize=18.5, color="#000000", ha="center", va="center", zorder=15)

    # Three red gap brackets on the left of K'
    _draw_gap_bracket(ax, x_mid=0.116, y_low=0.720, y_high=0.785, label=r"$\Delta_{2\omega}$", color=gap_color, tick_half=0.022)
    _draw_gap_bracket(ax, x_mid=0.141, y_low=0.600, y_high=0.660, label=r"$\Delta_{\omega}$", color=gap_color, tick_half=0.022)
    _draw_gap_bracket(ax, x_mid=0.165, y_low=0.458, y_high=0.520, label=r"$\Delta$", color=gap_color, tick_half=0.022)

    # Tall blue vertical double-headed arrow (2\omega) on the right of K
    arrow_x = 0.758
    ax.annotate(
        "",
        xy=(arrow_x, 0.772),
        xytext=(arrow_x, 0.340),
        arrowprops=dict(arrowstyle="<|-|>,head_width=0.34,head_length=0.55", color=span_color, lw=2.3),
        zorder=15,
    )
    ax.text(arrow_x + 0.015, 0.555, r"$2\omega$", fontsize=18, color="#000000", ha="left", va="center", zorder=15)

    # Vertical Berry curvature colorbar on the far right
    cb_ax = fig.add_axes([0.822, 0.440, 0.026, 0.432])
    grad = np.linspace(0.0, 1.0, 512).reshape(-1, 1)
    cb_ax.imshow(grad, origin="lower", aspect="auto", cmap=cmap, extent=[0, 1, -1, 1])
    cb_ax.set_xticks([])
    cb_ax.set_yticks([-0.92, 0.0, 0.92])
    cb_ax.set_yticklabels(["<0", "0", ">0"], fontsize=14, color="#000000")
    cb_ax.yaxis.tick_right()
    cb_ax.tick_params(axis="y", length=0, pad=7)
    for spine in cb_ax.spines.values():
        spine.set_visible(True)
        spine.set_edgecolor("#111111")
        spine.set_linewidth(1.0)

    # Localized Chinese colorbar title rotated top-to-bottom (-90 deg) matching original orientation
    cb_ax.text(
        2.58,
        0.0,
        "贝里曲率 (任意单位)",
        fontsize=17,
        color="#000000",
        ha="center",
        va="center",
        rotation=-90,
        transform=cb_ax.get_yaxis_transform(),
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
