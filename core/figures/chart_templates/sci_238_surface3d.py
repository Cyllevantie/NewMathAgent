import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle, Circle, Wedge
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb01(h: str) -> np.ndarray:
    h = h.strip().lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def _resolve_colors():
    """Return exact reference palette by default, or recolored theme under NMA_FIG_* env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env or cmap_env)
    if not recolor:
        return {
            "red": "#B04D3D",
            "red_dark": "#6E312B",
            "red_hi": "#D46958",
            "teal": "#429999",
            "teal_dark": "#26595D",
            "teal_hi": "#62BDBB",
            "ribbon": "#DBC2CF",
            "ribbon_edge": "#9A8E94",
            "wedge": "#E8B78D",
            "navy_arrow": "#291E5F",
            "box": "#222022",
            "black": "#111011",
        }

    pal = get_palette("auto") if (pal_env or custom_env) else []
    cmap = plt.get_cmap(cmap_env) if cmap_env else None

    if len(pal) >= 2:
        c_red = _hex_to_rgb01(pal[0])
        c_teal = _hex_to_rgb01(pal[1])
        c_wedge = _hex_to_rgb01(pal[2] if len(pal) > 2 else pal[0])
        c_arrow = _hex_to_rgb01(pal[3] if len(pal) > 3 else pal[1])
        c_rib = 0.65 * np.ones(3) + 0.35 * _hex_to_rgb01(pal[4] if len(pal) > 4 else pal[0])
    elif cmap is not None:
        c_red = np.array(cmap(0.18)[:3], dtype=np.float64)
        c_teal = np.array(cmap(0.78)[:3], dtype=np.float64)
        c_wedge = np.array(cmap(0.55)[:3], dtype=np.float64)
        c_arrow = np.array(cmap(0.08)[:3], dtype=np.float64)
        c_rib = 0.65 * np.ones(3) + 0.35 * np.array(cmap(0.42)[:3], dtype=np.float64)
    else:
        c_red = _hex_to_rgb01("#B04D3D")
        c_teal = _hex_to_rgb01("#429999")
        c_wedge = _hex_to_rgb01("#E8B78D")
        c_arrow = _hex_to_rgb01("#291E5F")
        c_rib = _hex_to_rgb01("#DBC2CF")

    if cmap is not None and len(pal) >= 2:
        c_red = 0.55 * c_red + 0.45 * np.array(cmap(0.15)[:3])
        c_teal = 0.55 * c_teal + 0.45 * np.array(cmap(0.82)[:3])

    def _to_hex(rgb):
        rgb = np.clip(rgb, 0.0, 1.0)
        return "#{:02X}{:02X}{:02X}".format(*(int(round(v * 255)) for v in rgb))

    return {
        "red": _to_hex(c_red),
        "red_dark": _to_hex(c_red * 0.48),
        "red_hi": _to_hex(np.clip(c_red * 1.18 + 0.06, 0, 1)),
        "teal": _to_hex(c_teal),
        "teal_dark": _to_hex(c_teal * 0.46),
        "teal_hi": _to_hex(np.clip(c_teal * 1.18 + 0.06, 0, 1)),
        "ribbon": _to_hex(np.clip(c_rib, 0, 1)),
        "ribbon_edge": _to_hex(np.clip(c_rib * 0.72, 0, 1)),
        "wedge": _to_hex(c_wedge),
        "navy_arrow": _to_hex(c_arrow * 0.85),
        "box": "#222022",
        "black": "#111011",
    }


def _surface_profile_radius(z_abs: np.ndarray) -> np.ndarray:
    """Measured silhouette half-width (px) as a function of normalized |z| in [0, 1]."""
    # Sleek hourglass waist + crisp collar lip + concave taper + flared beveled shoulders
    z_knots = np.array([
        0.00, 0.025, 0.06, 0.095, 0.14, 0.19, 0.25, 0.34,
        0.44, 0.54, 0.64, 0.74, 0.805, 0.855, 0.90, 0.94,
        0.97, 0.99, 1.00,
    ])
    r_knots = np.array([
        17.5, 23.0, 29.5, 31.2, 26.8, 23.2, 25.2, 28.8,
        33.4, 38.0, 43.2, 49.0, 54.0, 51.0, 46.2, 40.5,
        32.0, 20.0, 0.0,
    ])
    return np.interp(np.clip(z_abs, 0.0, 1.0), z_knots, r_knots)


def _render_fermi_surface_rgba(colors: dict, half_w_px: int = 68, half_h_px: int = 118, ss: int = 3):
    """
    Render the 3D g-wave alternating dual-color momentum-space surface into an RGBA array
    using a smooth high-resolution Z-buffer with Phong shading and ultra-smooth ceramic finish.
    Coordinate system: x right, y out-of-page toward viewer, z up.
    """
    W = half_w_px * 2 * ss
    H = half_h_px * 2 * ss
    z_scale = 110.0  # px from z=0 to z=±1 (leaves crisp gap inside black box at ±119)

    # Dense parametric grid on visible hemisphere for silky-smooth rendering
    n_z = 600
    n_phi = 640
    z_vals = np.linspace(-0.999, 0.999, n_z)
    phi_vals = np.linspace(-0.08 * np.pi, 1.08 * np.pi, n_phi)
    Z_g, P_g = np.meshgrid(z_vals, phi_vals, indexing="ij")

    za = np.abs(Z_g)
    r_base = _surface_profile_radius(za)

    # 8-fold smooth rounded petal/flute cross-section:
    # Crests at phi = 22.5°, 67.5°, 112.5°, 157.5°; clean V-grooves at color flips k*45°
    flute_env = np.clip(0.35 + 0.65 * np.sin(np.pi * np.minimum(za / 0.95, 1.0)) ** 0.30, 0.30, 1.0)
    s4 = np.abs(np.sin(4.0 * P_g))
    # Smooth bulbous rounded ridge profile (broad glossy columns like original clay render)
    ridge = (s4 + 0.035) ** 0.68 - 0.035 ** 0.68
    ridge = ridge / (1.035 ** 0.68 - 0.035 ** 0.68)

    # Noticeable vertical creases along phi = k*45°, softened slightly at the waist collar
    flute_amp = 0.25 * flute_env * (1.0 - 0.30 * np.exp(-((za - 0.09) / 0.055) ** 2))
    rho = r_base * (1.0 - flute_amp + flute_amp * 1.24 * ridge) / 1.01

    # Smoothly blended beveled top/bottom cap with gentle scalloped lobes (zero step discontinuities!)
    crown_blend = np.clip((za - 0.68) / 0.32, 0.0, 1.0) ** 2.0
    crown_wave = 1.0 + 0.022 * ridge * crown_blend
    rho = rho * (1.0 - 0.08 * np.clip((za - 0.92) / 0.08, 0.0, 1.0) ** 2.0)

    # Ultra-subtle smooth organic DFT-like waviness (NO rough orange-peel noise)
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 1.0, (n_z, n_phi))
    noise = gaussian_filter(noise, sigma=(9.0, 9.0))
    noise = noise / (noise.std() + 1e-9)
    rho = rho + 0.08 * noise * (za < 0.95)

    X = rho * np.cos(P_g)
    Y = rho * np.sin(P_g)
    Z = Z_g * z_scale * crown_wave

    # Crisp sharp hourglass pinch right across the z=0 nodal plane
    waist_pinch = 1.0 - 0.28 * np.exp(-(za / 0.025) ** 2)
    X *= waist_pinch
    Y *= waist_pinch

    # Surface normals via finite differences on (Z_g, P_g)
    dX_dz, dX_dp = np.gradient(X)
    dY_dz, dY_dp = np.gradient(Y)
    dZ_dz, dZ_dp = np.gradient(Z)
    nx = dY_dp * dZ_dz - dZ_dp * dY_dz
    ny = dZ_dp * dX_dz - dX_dp * dZ_dz
    nz = dX_dp * dY_dz - dY_dp * dX_dz
    n_norm = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-12
    nx /= n_norm
    ny /= n_norm
    nz /= n_norm
    flip = (nx * np.cos(P_g) + ny * np.sin(P_g)) < 0
    nx = np.where(flip, -nx, nx)
    ny = np.where(flip, -ny, ny)
    nz = np.where(flip, -nz, nz)

    # Exact 8-octant alternating g-wave spin sign: sign(z) * sign(sin(4*phi))
    spin_pos = (np.sign(Z_g) * np.sin(4.0 * P_g)) >= 0.0

    # Nearly orthographic side view with tiny tilt so bottom cap curves gently
    pitch = np.deg2rad(1.0)
    cp, sp = np.cos(pitch), np.sin(pitch)
    Y_cam = Y * cp + Z * sp
    Z_cam = -Y * sp + Z * cp
    ny_cam = ny * cp + nz * sp
    nz_cam = -ny * sp + nz * cp

    # Smooth studio lighting: soft key from upper-front + gentle fill from lower-front-right
    l1 = np.array([-0.22, 0.84, 0.49])
    l1 /= np.linalg.norm(l1)
    l2 = np.array([0.42, 0.78, -0.45])
    l2 /= np.linalg.norm(l2)
    view = np.array([0.0, 1.0, 0.0])

    # Soft crease AO for sculptural depth in the vertical valleys and waist
    ao = 0.54 + 0.46 * np.clip(ridge, 0.0, 1.0) ** 0.50
    ao *= 0.70 + 0.30 * np.clip(za / 0.14, 0.0, 1.0)
    ao *= 0.82 + 0.18 * np.clip(ny_cam, 0.0, 1.0)

    ndl1 = np.clip(nx * l1[0] + ny_cam * l1[1] + nz_cam * l1[2], 0.0, 1.0)
    ndl2 = np.clip(nx * l2[0] + ny_cam * l2[1] + nz_cam * l2[2], 0.0, 1.0)
    h1 = l1 + view
    h1 /= np.linalg.norm(h1)
    spec1 = np.clip(nx * h1[0] + ny_cam * h1[1] + nz_cam * h1[2], 0.0, 1.0) ** 18.0

    shade_red_base = _hex_to_rgb01(colors["red"])
    shade_red_dark = _hex_to_rgb01(colors["red_dark"])
    shade_red_hi = _hex_to_rgb01(colors["red_hi"])
    shade_teal_base = _hex_to_rgb01(colors["teal"])
    shade_teal_dark = _hex_to_rgb01(colors["teal_dark"])
    shade_teal_hi = _hex_to_rgb01(colors["teal_hi"])

    # Velvety smooth matte shading matching original terracotta & teal finish
    front_lit = np.clip(0.30 + 0.65 * ndl1 + 0.25 * ndl2, 0.0, 1.15) * ao
    rim_dark = np.clip(ny_cam, 0.0, 1.0) ** 0.45
    t_lit = np.clip(front_lit * (0.45 + 0.55 * rim_dark), 0.0, 1.0)

    lo = np.clip(t_lit * 1.32, 0.0, 1.0)[..., None]
    hi = np.clip((t_lit - 0.66) * 1.75, 0.0, 1.0)[..., None]

    col_red = shade_red_dark * (1.0 - lo) + shade_red_base * lo
    col_red = col_red * (1.0 - 0.42 * hi) + shade_red_hi * (0.42 * hi) + spec1[..., None] * np.array([0.14, 0.11, 0.10])

    col_teal = shade_teal_dark * (1.0 - lo) + shade_teal_base * lo
    col_teal = col_teal * (1.0 - 0.42 * hi) + shade_teal_hi * (0.42 * hi) + spec1[..., None] * np.array([0.11, 0.15, 0.15])

    col = np.where(spin_pos[..., None], col_teal, col_red)

    # Subtle dark nodal seam right along x=0 and z=0
    seam_v = np.exp(-((P_g - 0.5 * np.pi) / 0.010) ** 2)
    seam_h = np.exp(-(Z_g / 0.011) ** 2)
    col *= (1.0 - 0.24 * seam_v[..., None]) * (1.0 - 0.18 * seam_h[..., None])
    col = np.clip(col, 0.0, 1.0)

    px = np.round((X + half_w_px) * ss).astype(np.int32)
    py = np.round((half_h_px - Z_cam) * ss).astype(np.int32)
    valid = (px >= 0) & (px < W) & (py >= 0) & (py < H) & (ny_cam > -0.18)

    px_v = px[valid]
    py_v = py[valid]
    depth_v = Y_cam[valid]
    col_v = col[valid]

    order = np.argsort(depth_v)
    rgba_ss = np.zeros((H, W, 4), dtype=np.float64)

    for dy in (0, 1):
        for dx in (0, 1):
            xx = np.clip(px_v[order] + dx, 0, W - 1)
            yy = np.clip(py_v[order] + dy, 0, H - 1)
            rgba_ss[yy, xx, :3] = col_v[order]
            rgba_ss[yy, xx, 3] = 1.0

    rgba = rgba_ss.reshape(half_h_px * 2, ss, half_w_px * 2, ss, 4).mean(axis=(1, 3))
    mask = rgba[..., 3] > 1e-4
    rgba[mask, :3] = np.clip(rgba[mask, :3] / rgba[mask, 3:4], 0.0, 1.0)
    return rgba


def build_figure(out_png: Path) -> None:
    colors = _resolve_colors()

    # Exact reference canvas proportions: 586 x 439 (ar = 1.335)
    W_ref, H_ref = 586.0, 439.0
    fig = plt.figure(figsize=(W_ref / 100.0, H_ref / 100.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W_ref)
    ax.set_ylim(H_ref, 0.0)
    ax.set_aspect("equal")
    ax.axis("off")

    cx, cy = 298.5, 220.0

    # 1. Translucent pink/mauve mirror-plane ribbons (behind the 3D surface)
    h_rib_h = 4.6
    h_rib = Rectangle(
        (53.5, cy - h_rib_h / 2.0),
        490.5, h_rib_h,
        facecolor=colors["ribbon"],
        edgecolor=colors["ribbon_edge"],
        linewidth=0.55,
        zorder=1,
    )
    v_rib_w = 4.6
    v_rib = Rectangle(
        (cx - v_rib_w / 2.0, 48.5),
        v_rib_w, 343.0,
        facecolor=colors["ribbon"],
        edgecolor=colors["ribbon_edge"],
        linewidth=0.55,
        zorder=1.1,
    )
    ax.add_patch(h_rib)
    ax.add_patch(v_rib)

    # 2. Outer black Brillouin-zone frame rectangle
    box = Rectangle(
        (116.5, 101.0),
        364.0, 238.0,
        facecolor="none",
        edgecolor=colors["box"],
        linewidth=0.95,
        zorder=2,
    )
    ax.add_patch(box)

    # 3. 3D g-wave dual-color Fermi surface (high-res smooth Z-buffer rendered)
    half_w, half_h = 68, 118
    surf_rgba = _render_fermi_surface_rgba(colors, half_w_px=half_w, half_h_px=half_h, ss=3)
    ax.imshow(
        surf_rgba,
        extent=[cx - half_w, cx + half_w, cy + half_h, cy - half_h],
        interpolation="bilinear",
        zorder=3,
    )

    # Crisp thin dark central vertical symmetry seam extending cleanly through the surface
    ax.plot([cx, cx], [101.0, 339.0], color="#2B2428", linewidth=0.50, alpha=0.45, zorder=3.4)

    # 4. Black horizontal arrow along ab axis
    arr_ab = FancyArrowPatch(
        (cx + 22.0, cy), (543.5, cy),
        arrowstyle="-|>,head_length=7.8,head_width=3.8",
        color=colors["black"],
        linewidth=2.55,
        shrinkA=0, shrinkB=0,
        zorder=4.2,
    )
    ax.add_patch(arr_ab)

    # 5. Tilted dark-indigo / purple vector arrow at theta ~ 78.7° from c-axis (11.3° above ab)
    tilt_deg = 11.35
    tilt_rad = np.deg2rad(tilt_deg)
    tip_r = 244.5
    tip_x = cx + tip_r * np.cos(tilt_rad)
    tip_y = cy - tip_r * np.sin(tilt_rad)
    arr_tilt = FancyArrowPatch(
        (cx + 20.0 * np.cos(tilt_rad), cy - 20.0 * np.sin(tilt_rad)),
        (tip_x, tip_y),
        arrowstyle="-|>,head_length=8.0,head_width=3.6",
        color=colors["navy_arrow"],
        linewidth=2.3,
        shrinkA=0, shrinkB=0,
        zorder=4.6,
    )
    ax.add_patch(arr_tilt)

    # 6. Translucent warm apricot-orange angle wedge from vertical axis (c) down to horizontal axis (ab)
    wedge_r = 62.5
    ang_w = np.linspace(0.0, 0.5 * np.pi, 90)
    wx = np.concatenate([[cx], cx + wedge_r * np.cos(ang_w)])
    wy = np.concatenate([[cy], cy - wedge_r * np.sin(ang_w)])
    wedge_poly = Polygon(
        np.column_stack([wx, wy]),
        closed=True,
        facecolor=colors["wedge"],
        edgecolor="none",
        alpha=0.66,
        zorder=4.0,
    )
    ax.add_patch(wedge_poly)

    # 7. Crisp black curved arrow arc measuring angle theta from vertical axis to tilted vector
    ang_arc = np.linspace(tilt_rad + 0.045, 0.5 * np.pi, 80)
    arc_x = cx + wedge_r * np.cos(ang_arc)
    arc_y = cy - wedge_r * np.sin(ang_arc)
    ax.plot(arc_x, arc_y, color=colors["black"], linewidth=1.95, solid_capstyle="butt", zorder=5.0)
    arc_head = FancyArrowPatch(
        (cx + wedge_r * np.cos(tilt_rad + 0.14), cy - wedge_r * np.sin(tilt_rad + 0.14)),
        (cx + wedge_r * np.cos(tilt_rad + 0.025), cy - wedge_r * np.sin(tilt_rad + 0.025)),
        arrowstyle="-|>,head_length=6.4,head_width=3.3",
        color=colors["black"],
        linewidth=1.65,
        shrinkA=0, shrinkB=0,
        zorder=5.2,
    )
    ax.add_patch(arc_head)

    # 8. Labels: panel 'c', angle 'θ', axis 'ab'
    ax.text(
        43.0, 56.0, "c",
        fontsize=20, fontweight="bold", fontfamily="DejaVu Sans",
        color=colors["black"], ha="left", va="bottom", zorder=6,
    )
    ax.text(
        cx + (wedge_r + 11.0) * np.cos(np.deg2rad(46.0)),
        cy - (wedge_r + 11.0) * np.sin(np.deg2rad(46.0)),
        r"$\theta$",
        fontsize=16, color=colors["black"], ha="left", va="bottom", zorder=6,
    )
    ax.text(
        504.0, 240.0, r"$\mathit{ab}$",
        fontsize=16, color=colors["black"], ha="center", va="center", zorder=6,
    )

    # 9. Bottom-left crystallographic coordinate triad (a out-of-page, ab right, c up)
    ox, oy = 61.5, 369.5
    tri_len_y = 49.0
    tri_len_x = 63.0
    arr_tri_c = FancyArrowPatch(
        (ox, oy - 7.5), (ox, oy - tri_len_y),
        arrowstyle="-|>,head_length=6.2,head_width=3.4",
        color=colors["black"], linewidth=1.35, shrinkA=0, shrinkB=0, zorder=5,
    )
    arr_tri_ab = FancyArrowPatch(
        (ox + 7.5, oy), (ox + tri_len_x, oy),
        arrowstyle="-|>,head_length=6.2,head_width=3.4",
        color=colors["black"], linewidth=1.35, shrinkA=0, shrinkB=0, zorder=5,
    )
    ax.add_patch(arr_tri_c)
    ax.add_patch(arr_tri_ab)
    circ_out = Circle((ox, oy), 7.4, facecolor="#FFFFFF", edgecolor=colors["black"], linewidth=1.5, zorder=5.2)
    circ_dot = Circle((ox, oy), 2.3, facecolor=colors["black"], edgecolor="none", zorder=5.3)
    ax.add_patch(circ_out)
    ax.add_patch(circ_dot)

    ax.text(ox - 5.0, oy - tri_len_y - 10.5, r"$\mathit{c}$", fontsize=15.5, color=colors["black"], ha="center", va="center", zorder=6)
    ax.text(ox + tri_len_x + 4.0, oy + 17.0, r"$\mathit{ab}$", fontsize=15.5, color=colors["black"], ha="center", va="center", zorder=6)
    ax.text(ox - 14.5, oy + 18.5, r"$\mathit{a}$", fontsize=15.5, color=colors["black"], ha="center", va="center", zorder=6)

    # Preserve exact full-bleed reference canvas proportions & margins under bbox_inches="tight"
    ax.add_patch(Rectangle((0.0, 0.0), W_ref, H_ref, facecolor="none", edgecolor="#FFFFFF", linewidth=0.2, zorder=0))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00238.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
