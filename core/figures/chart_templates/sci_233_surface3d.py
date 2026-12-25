# -*- coding: utf-8 -*-
"""
d00233 | Nat Geosci | 3D曲面与物理场 | 3D俯冲板块撕裂地质模型
1:1 Matplotlib pure-code replication with theme-recolor support.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import proj3d
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _project_pt(ax, x, y, z):
    """Project 3D data point (x, y, z) to 2D axes-fraction coordinates."""
    x2, y2, _ = proj3d.proj_transform(x, y, z, ax.get_proj())
    disp = ax.transData.transform((x2, y2))
    return ax.transAxes.inverted().transform(disp)


def _shade_colors(rgb, nx, ny, nz, light_dir=(-0.45, -0.55, 0.70), ambient=0.66, diffuse=0.38):
    """Apply soft Lambertian shading to an (..., 3) RGB array given surface normals."""
    ld = np.asarray(light_dir, dtype=float)
    ld /= np.linalg.norm(ld)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
    dot = np.clip((nx * ld[0] + ny * ld[1] + nz * ld[2]) / norm, 0.0, 1.0)
    # Also softly illuminate undersides so the steep bend reads cleanly
    dot_back = np.clip(-(nx * ld[0] + ny * ld[1] + nz * ld[2]) / norm, 0.0, 1.0)
    intensity = np.clip(ambient + diffuse * dot + 0.14 * dot_back, 0.35, 1.06)
    return np.clip(rgb * intensity[..., None], 0.0, 1.0)


def _surface_normals(X, Y, Z):
    """Compute grid normals (nx, ny, nz) for a structured 2D mesh."""
    dX_u, dX_v = np.gradient(X)
    dY_u, dY_v = np.gradient(Y)
    dZ_u, dZ_v = np.gradient(Z)
    nx = dY_u * dZ_v - dZ_u * dY_v
    ny = dZ_u * dX_v - dX_u * dZ_v
    nz = dX_u * dY_v - dY_u * dX_v
    return nx, ny, nz


def _slab_height(U, V):
    """
    Model height Z(U, V) of the 3D bending & tearing plate.
    U in [0, 1000] maps to label `z (km)` (front-left to right).
    V in [0, 1000] maps to label `x (km)` (front-bottom to back-left).
    Z in [0, 250] km vertical elevation (flat plate top ~ 196).
    """
    flat_z = 196.0
    vn = np.clip(V / 1000.0, 0.0, 1.0)

    # Strong front-center plunge (V in 0..480), tapering smoothly to a gentle broad dip in the back (V > 600)
    front_decay = np.exp(-((vn) / 0.56) ** 1.85)
    back_gentle = np.exp(-((vn - 0.78) / 0.42) ** 2)

    # Hingeline stays around U ~ 460 in front and sweeps slightly right to U ~ 600 in back
    u_trough = 485.0 + 185.0 * (vn ** 1.1)
    trough_w = 138.0 + 95.0 * vn
    dip_front = np.exp(-((U - u_trough) / trough_w) ** 2)

    # Broad smooth drop across the right half (U > 500) so the right wing arches smoothly up toward U=1000
    right_roll = 1.0 / (1.0 + np.exp(-(U - (515.0 + 160.0 * vn)) / 95.0))
    right_recover = 58.0 * np.clip((U - 660.0) / 340.0, 0.0, 1.0) ** 1.15

    drop = (128.0 * front_decay + 28.0 * back_gentle) * dip_front + (42.0 * front_decay + 14.0) * right_roll

    # Deep localized front-hinge undercut right beneath the torn corner (V ~ 0..240, U ~ 450..560)
    steep_pinch = 48.0 * np.exp(-((U - 492.0) / 76.0) ** 2 - ((V - 95.0) / 170.0) ** 2)

    Z = flat_z - drop + right_recover * (0.45 + 0.55 * front_decay) - steep_pinch
    return np.clip(Z, 12.0, 204.0)


def build_figure(out_png: Path) -> None:
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_cmap_override = bool(cmap_env)

    # Exact swatches sampled from reference
    c_plate_light = "#CED4D5"
    c_plate_mid = "#C2C8C7"
    c_plate_warm = "#B3B7AE"
    c_olive_mid = "#6C5F41"
    c_olive_dark = "#474222"
    c_gray_line = "#7D7971"
    c_gray_soft = "#9E9993"
    c_bg_box = "#EAEAEA"

    if use_recolor:
        pal = get_palette("auto")
        # Blend discrete palette into plate/tear accents for unmistakable recolor
        c_accent0 = pal[0]
        c_accent1 = pal[1] if len(pal) > 1 else "#D55E00"
        c_accent2 = pal[2] if len(pal) > 2 else "#009E73"
        c_accent3 = pal[3] if len(pal) > 3 else "#3C5488"
        plate_cmap = plt.get_cmap(cmap_env) if has_cmap_override else LinearSegmentedColormap.from_list(
            "recolor_plate", [c_accent3, c_accent2, c_accent0, c_accent1]
        )
        tear_cmap = plt.get_cmap(cmap_env) if has_cmap_override else LinearSegmentedColormap.from_list(
            "recolor_tear", [c_accent3, c_accent1, c_accent0]
        )
        box_line_color = "#6E7681"
        patch_edge_color = c_accent3
    else:
        plate_cmap = LinearSegmentedColormap.from_list(
            "natgeo_slab",
            [
                (0.00, "#B7838B"),  # deep steeply bent rose-mauve tip
                (0.18, "#B4897B"),  # warm dusty terracotta-rose
                (0.36, "#9C8461"),  # warm ochre-taupe hinge
                (0.55, "#B7B9B2"),  # muted warm gray transition
                (0.75, "#C7CDCE"),  # cool pale blue-gray slab
                (1.00, "#D4D9DA"),  # bright pale gray top plate
            ],
        )
        tear_cmap = LinearSegmentedColormap.from_list(
            "natgeo_tear",
            [
                (0.00, "#3D381B"),  # very dark olive-umber
                (0.28, "#5A4F30"),  # dark olive-bronze
                (0.55, "#7A6A45"),  # warm olive-gold
                (0.78, "#9E7D55"),  # ochre-amber shear band
                (1.00, "#BA8886"),  # dusty rose-salmon bottom fold
            ],
        )
        if has_cmap_override:
            plate_cmap = plt.get_cmap(cmap_env)
            tear_cmap = plt.get_cmap(cmap_env)
        box_line_color = "#8D8A84"
        patch_edge_color = "#626969"

    # Match reference aspect ratio 792 x 494 = 1.603
    fig = plt.figure(figsize=(8.0, 4.99), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([-0.06, 0.02, 1.03, 0.96], projection="3d", facecolor="#FFFFFF")
    ax.computed_zorder = False

    # Box dimensions
    U_MAX, V_MAX, Z_MAX = 1000.0, 1000.0, 250.0
    Z_MIN = 0.0

    # Camera matching reference oblique view (wide flatter box filling canvas)
    ax.view_init(elev=25.5, azim=-119.5)
    ax.set_box_aspect((1.18, 1.00, 0.245), zoom=1.18)
    ax.set_xlim(0, U_MAX)
    ax.set_ylim(0, V_MAX)
    ax.set_zlim(Z_MIN, Z_MAX)
    ax.set_axis_off()

    # ---------- 1. Subtle 3D Bounding Box Wireframe (Back Edges) ----------
    # Corner coords
    corners = {
        "000": (0, 0, Z_MIN),
        "100": (U_MAX, 0, Z_MIN),
        "010": (0, V_MAX, Z_MIN),
        "110": (U_MAX, V_MAX, Z_MIN),
        "001": (0, 0, Z_MAX),
        "101": (U_MAX, 0, Z_MAX),
        "011": (0, V_MAX, Z_MAX),
        "111": (U_MAX, V_MAX, Z_MAX),
    }
    back_edges = [
        ("010", "110"), ("110", "100"),
        ("011", "111"), ("111", "101"),
        ("110", "111"), ("010", "011"), ("100", "101"),
    ]
    for a, b in back_edges:
        p, q = corners[a], corners[b]
        ax.plot([p[0], q[0]], [p[1], q[1]], [p[2], q[2]],
                color=box_line_color, lw=0.65, ls=(0, (3.2, 2.6)), alpha=0.68, zorder=1)

    # ---------- 2. Build Main Slab Surface ----------
    nu, nv = 150, 120
    u_lin = np.linspace(0.0, U_MAX, nu)
    v_lin = np.linspace(0.0, V_MAX, nv)
    U, V = np.meshgrid(u_lin, v_lin)
    Z = _slab_height(U, V)

    # Subtle bottom-face offset for plate thickness (42 km near flat, thinner on bent lip)
    thickness = 40.0 * (0.45 + 0.55 * np.clip((Z - 35.0) / 160.0, 0.0, 1.0))
    Z_bot = np.clip(Z - thickness, 4.0, Z_MAX)

    # Compute warm hinge / deep-tip coloring factor:
    # Keep 90% of the smooth plate cool pale blue-gray; warm ochre/rose ONLY inside the deep front bend
    deep_zone = np.exp(-((U - 500.0) / 96.0) ** 2 - ((V - 120.0) / 225.0) ** 2)
    z_norm = np.clip((Z - 18.0) / 172.0, 0.0, 1.0)
    # Push color slightly lower (warmer) strictly in the plunging pocket
    c_val = np.clip(0.84 + 0.16 * z_norm - 0.78 * deep_zone * (1.0 - 0.45 * z_norm), 0.0, 1.0)

    if use_recolor or has_cmap_override:
        # Give the flat plate a subtle vibrant field gradient in recolor mode
        field_wave = 0.14 * np.sin(U / 180.0) * np.cos(V / 220.0)
        c_val_r = np.clip(0.75 * z_norm + 0.25 * (0.5 + field_wave) - 0.20 * deep_zone, 0.0, 1.0)
        rgb = plate_cmap(c_val_r)[..., :3]
        alpha_main = 0.86
    else:
        rgb = plate_cmap(c_val)[..., :3]
        # Subtle warm yellowish-ochre blush strictly left of the tear hinge (matching ref)
        blush_w = (0.38 * np.exp(-((U - 432.0) / 78.0) ** 2 - ((V - 195.0) / 185.0) ** 2))[..., None]
        rgb = (1.0 - blush_w) * rgb + blush_w * np.array([0.76, 0.71, 0.56])
        # Keep right wing cool translucent pale gray
        rc_w = (0.68 * np.clip((U - 600.0) / 220.0, 0.0, 1.0))[..., None]
        rgb = (1.0 - rc_w) * rgb + rc_w * np.array([0.815, 0.842, 0.846])
        alpha_main = 0.79

    nx, ny, nz = _surface_normals(U, V, Z)
    rgb_shaded = _shade_colors(rgb, nx, ny, nz, light_dir=(-0.38, -0.52, 0.76), ambient=0.76, diffuse=0.30)
    facecolors = np.dstack([rgb_shaded, np.full_like(Z, alpha_main)])

    # Plot bottom underside softly below the deep front bend only
    bot_rgb = plate_cmap(np.clip(c_val - 0.08, 0.0, 1.0))[..., :3]
    nx_b, ny_b, nz_b = _surface_normals(U, V, Z_bot)
    bot_shaded = _shade_colors(bot_rgb, -nx_b, -ny_b, -nz_b, light_dir=(-0.4, -0.5, 0.75), ambient=0.66, diffuse=0.32)
    bot_fc = np.dstack([bot_shaded, np.full_like(Z_bot, 0.36 if not use_recolor else 0.72)])

    u_start_b = np.searchsorted(u_lin, 360.0)
    v_end_b = np.searchsorted(v_lin, 560.0)
    ax.plot_surface(
        U[:v_end_b, u_start_b:], V[:v_end_b, u_start_b:], Z_bot[:v_end_b, u_start_b:],
        facecolors=bot_fc[:v_end_b, u_start_b:, :],
        rstride=2, cstride=2, linewidth=0, antialiased=True, shade=False, zorder=2,
    )

    # Plot main plate top surface
    ax.plot_surface(
        U, V, Z,
        facecolors=facecolors,
        rstride=1, cstride=1, linewidth=0, antialiased=True, shade=False, zorder=3,
    )

    # Subtle vertical side walls around the flat-to-bent plate edges so it looks like a solid slab
    def _plot_side_wall(u_arr, v_arr, z_top, z_low, color_rgb, alpha=0.62, zo=3.2):
        verts = []
        n = len(u_arr)
        for i in range(n - 1):
            verts.append([
                (u_arr[i], v_arr[i], z_top[i]),
                (u_arr[i + 1], v_arr[i + 1], z_top[i + 1]),
                (u_arr[i + 1], v_arr[i + 1], z_low[i + 1]),
                (u_arr[i], v_arr[i], z_low[i]),
            ])
        poly = Poly3DCollection(verts, facecolor=color_rgb, edgecolor="none", alpha=alpha, zorder=zo)
        ax.add_collection3d(poly)

    wall_col = plate_cmap(0.76)[:3] if (use_recolor or has_cmap_override) else (0.76, 0.79, 0.80)
    # Front-right edge (V = 0)
    _plot_side_wall(U[0, :], V[0, :], Z[0, :], Z_bot[0, :], wall_col, alpha=0.58, zo=3.1)
    # Front-left edge (U = 0)
    _plot_side_wall(U[:, 0], V[:, 0], Z[:, 0], Z_bot[:, 0],
                    (0.72, 0.75, 0.76) if not (use_recolor or has_cmap_override) else plate_cmap(0.68)[:3],
                    alpha=0.55, zo=3.1)
    # Back-right seam edge (U = U_MAX)
    _plot_side_wall(U[:, -1], V[:, -1], Z[:, -1], Z_bot[:, -1], wall_col, alpha=0.45, zo=2.2)

    # ---------- 3. Subtle Raised Rectangular Plate Patch & Seam Lines (Back-Left) ----------
    pu0, pu1 = 165.0, 505.0
    pv0, pv1 = 590.0, 885.0
    pu = np.linspace(pu0, pu1, 18)
    pv = np.linspace(pv0, pv1, 18)
    PU, PV = np.meshgrid(pu, pv)
    PZ = _slab_height(PU, PV) + 4.8
    patch_color = (0.81, 0.835, 0.835) if not (use_recolor or has_cmap_override) else plate_cmap(0.92)[:3]
    ax.plot_surface(PU, PV, PZ, color=patch_color, alpha=0.68, linewidth=0, antialiased=True, shade=False, zorder=3.5)

    # Thin crisp seam on right side of the inner patch (matching reference detail)
    pv_edge = np.linspace(pv0, pv1, 20)
    pz_edge = _slab_height(np.full_like(pv_edge, pu1), pv_edge) + 5.2
    ax.plot(np.full_like(pv_edge, pu1), pv_edge, pz_edge, color=patch_edge_color, lw=0.72, alpha=0.75, zorder=3.8)
    # Subtle soft border along back and left of patch
    pu_edge = np.linspace(pu0, pu1, 20)
    pz_b = _slab_height(pu_edge, np.full_like(pu_edge, pv1)) + 5.0
    ax.plot(pu_edge, np.full_like(pu_edge, pv1), pz_b, color=c_gray_soft, lw=0.45, alpha=0.45, zorder=3.6)

    # Faint plate margin contour line across flat region
    v_seam = np.linspace(0.0, 960.0, 60)
    u_seam = np.full_like(v_seam, 140.0)
    z_seam = _slab_height(u_seam, v_seam) + 1.2
    ax.plot(u_seam, v_seam, z_seam, color="#FFFFFF", lw=0.55, alpha=0.55, zorder=3.5)

    # ---------- 4. Dramatic Steeply Curved Torn Slab Ribbon & Folded Margin ----------
    rng = np.random.default_rng(42)

    # (a) Primary plunging curved shear ribbon on the front-center hinge
    s_rib = np.linspace(0.0, 1.0, 120)   # along the curved tear arc from front bottom-left up toward back-right
    t_rib = np.linspace(0.0, 1.0, 48)    # across the curved dipping ribbon width
    S, T = np.meshgrid(s_rib, t_rib)

    # Arc spine tracing the dramatic C-shaped torn slab nose from front bottom (s=0)
    # diagonally UP-RIGHT into the ragged back-right plate margin (s=1)
    u_spine = 425.0 + 365.0 * (S ** 1.02) + 52.0 * np.sin(1.20 * np.pi * S) - 58.0 * np.exp(-((S - 0.16) / 0.16) ** 2)
    v_spine = 25.0 + 665.0 * (S ** 1.12) - 25.0 * np.sin(np.pi * S)

    # Ribbon curls strongly inward & down at small S (steeply bent slab front),
    # then tapers and twists upright into jagged dark-olive sheets at S > 0.42
    curl_angle = (1.30 - 0.72 * S) * np.pi * 0.66 * T
    width = 148.0 * np.exp(-((S - 0.16) / 0.30) ** 2) + 38.0 * (1.0 - 0.45 * S) + 16.0
    jag = (
        11.0 * np.sin(21.0 * S + 3.0 * T)
        + 6.0 * np.cos(39.0 * S - 6.0 * T)
        + 3.5 * np.sin(67.0 * S + 11.0 * T)
    ) * (0.24 + 0.76 * S) * (0.35 + 0.65 * T)

    U_r = u_spine + width * (0.60 * np.sin(curl_angle) - 0.42 * T) + jag * 0.65
    V_r = v_spine + 18.0 * np.sin(curl_angle) * (1.0 - S) + jag * 0.35
    z_top_arc = _slab_height(u_spine, v_spine) + 10.0 * np.sin(np.pi * S)
    drop_r = (168.0 * (1.0 - 0.68 * S) + 24.0 * np.sin(3.2 * S)) * (T ** 0.72)
    Z_r = np.clip(z_top_arc - drop_r + 28.0 * (S ** 1.35) * (1.0 - 0.80 * T) + jag * 0.60, 2.0, 232.0)

    # Coloring: dusty rose-salmon deep bottom (low Z, low S) -> warm amber-ochre -> dark olive upper tear
    c_rib = np.clip(
        0.95 * (1.0 - Z_r / 215.0) * (1.0 - 0.60 * S)
        + 0.22 * (1.0 - T)
        + 0.08 * np.sin(24.0 * S + 5.0 * T),
        0.0,
        1.0,
    )
    rib_rgb = tear_cmap(c_rib)[..., :3]
    nx_r, ny_r, nz_r = _surface_normals(U_r, V_r, Z_r)
    rib_shaded = _shade_colors(rib_rgb, nx_r, ny_r, nz_r, light_dir=(-0.35, -0.58, 0.73), ambient=0.58, diffuse=0.45)
    rib_alpha = np.clip(0.62 + 0.34 * (1.0 - 0.45 * T) * np.exp(-((S - 0.30) / 0.52) ** 2), 0.35, 0.96)
    rib_fc = np.dstack([rib_shaded, rib_alpha])

    ax.plot_surface(
        U_r, V_r, Z_r,
        facecolors=rib_fc,
        rstride=1, cstride=1, linewidth=0, antialiased=True, shade=False, zorder=4.2,
    )

    # (b) Secondary nested curved dark-olive fold (sweeping diagonally up-right to match ref!)
    s2 = np.linspace(0.0, 1.0, 90)
    t2 = np.linspace(0.0, 1.0, 32)
    S2, T2 = np.meshgrid(s2, t2)
    u2_spine = 520.0 + 245.0 * S2 + 34.0 * np.sin(2.0 * np.pi * S2)
    v2_spine = 190.0 + 520.0 * S2
    w2 = 48.0 * (0.45 + 0.55 * np.sin(np.pi * S2))
    jag2 = 8.0 * np.sin(27.0 * S2 + 4.0 * T2) + 4.5 * np.cos(49.0 * S2 - 9.0 * T2)

    U2 = u2_spine - w2 * (T2 - 0.25) * np.cos(1.1 * T2) + jag2 * 0.70
    V2 = v2_spine + 18.0 * np.sin(2.8 * S2) * T2 + jag2 * 0.35
    Z2 = np.clip(
        _slab_height(u2_spine, v2_spine) + 32.0 * np.sin(np.pi * S2) * (1.0 - 0.45 * T2)
        - 66.0 * (T2 ** 1.15) * (1.0 - 0.55 * S2) + jag2 * 0.55,
        18.0, 240.0,
    )
    c2 = np.clip(0.18 + 0.42 * (1.0 - S2) * T2 + 0.14 * np.sin(18.0 * S2), 0.0, 1.0)
    r2_rgb = tear_cmap(c2)[..., :3]
    nx2, ny2, nz2 = _surface_normals(U2, V2, Z2)
    r2_shaded = _shade_colors(r2_rgb, nx2, ny2, nz2, light_dir=(-0.32, -0.55, 0.77), ambient=0.56, diffuse=0.46)
    r2_fc = np.dstack([r2_shaded, np.clip(0.58 + 0.35 * np.sin(np.pi * S2), 0.32, 0.92)])

    ax.plot_surface(
        U2, V2, Z2,
        facecolors=r2_fc,
        rstride=1, cstride=1, linewidth=0, antialiased=True, shade=False, zorder=4.6,
    )

    # (c) Ribbed fine shear-band striations along the steep lower front nose (characteristic of ref)
    n_ribs = 32
    s_idx = np.linspace(0.02, 0.36, n_ribs)
    for sv in s_idx:
        tt = np.linspace(0.08, 0.98, 22)
        uu = (425.0 + 365.0 * (sv ** 1.02) + 52.0 * np.sin(1.20 * np.pi * sv)
              - 58.0 * np.exp(-((sv - 0.16) / 0.16) ** 2))
        vv = 25.0 + 665.0 * (sv ** 1.12) - 25.0 * np.sin(np.pi * sv)
        ca = (1.30 - 0.72 * sv) * np.pi * 0.66 * tt
        ww = 148.0 * np.exp(-((sv - 0.16) / 0.30) ** 2) + 38.0 * (1.0 - 0.45 * sv) + 16.0
        ur = uu + ww * (0.60 * np.sin(ca) - 0.42 * tt) - 4.0
        vr = vv + 18.0 * np.sin(ca) * (1.0 - sv)
        zr = np.clip(_slab_height(uu, vv) - (168.0 * (1.0 - 0.68 * sv) + 24.0 * np.sin(3.2 * sv)) * (tt ** 0.72),
                     2.0, 224.0)
        rc = tear_cmap(0.16 + 0.76 * (1.0 - sv * 2.2))[:3]
        ax.plot(ur, vr, zr, color=rc, lw=0.68, alpha=0.62, zorder=4.8)

    # (d) Translucent wispy torn-off crest curling above the back-right margin
    s3 = np.linspace(0.0, 1.0, 50)
    t3 = np.linspace(0.0, 1.0, 18)
    S3, T3 = np.meshgrid(s3, t3)
    U3 = 685.0 + 95.0 * S3 + 22.0 * np.sin(13.0 * S3) * T3
    V3 = 480.0 + 245.0 * S3
    Z3 = 172.0 + 48.0 * np.sin(np.pi * S3) * (0.35 + 0.65 * T3) + 12.0 * np.cos(19.0 * S3 + 3.0 * T3)
    c3 = np.clip(0.24 + 0.36 * S3 * (1.0 - T3), 0.0, 1.0)
    r3_rgb = tear_cmap(c3)[..., :3]
    r3_fc = np.dstack([r3_rgb, np.full_like(Z3, 0.40)])
    ax.plot_surface(
        U3, V3, Z3, facecolors=r3_fc,
        rstride=1, cstride=1, linewidth=0, antialiased=True, shade=False, zorder=4.9,
    )

    # (e) Fine scattered micro-fragments/debris tightly hugging the tear line
    n_pts = 380
    ps = rng.uniform(0.10, 0.96, n_pts)
    pt_spread = rng.normal(0.0, 1.0, n_pts)
    pu_d = (450.0 + 310.0 * (ps ** 1.05) + 42.0 * np.sin(1.25 * np.pi * ps)
            - 50.0 * np.exp(-((ps - 0.18) / 0.16) ** 2) + 18.0 * pt_spread)
    pv_d = 45.0 + 660.0 * (ps ** 1.15) + 16.0 * rng.normal(0.0, 1.0, n_pts)
    pz_base = _slab_height(pu_d, pv_d) + 10.0 * np.sin(np.pi * ps)
    pz_d = np.clip(pz_base + rng.uniform(-52.0, 28.0, n_pts) * (0.4 + 0.6 * (1.0 - ps)), 6.0, 236.0)
    p_cols = tear_cmap(np.clip(0.10 + 0.65 * rng.random(n_pts) * (1.0 - 0.45 * ps), 0.0, 1.0))
    p_sizes = rng.uniform(0.6, 2.8, n_pts)
    ax.scatter(pu_d, pv_d, pz_d, c=p_cols, s=p_sizes, alpha=0.60, edgecolors="none", depthshade=False, zorder=5.0)

    # (f) Subtle warm-rose glowing fold right at the deepest front tip of the steeply bent slab
    sf = np.linspace(0.0, 1.0, 42)
    tf = np.linspace(0.0, 1.0, 24)
    SF, TF = np.meshgrid(sf, tf)
    UF = 515.0 + 92.0 * (SF - 0.5) ** 1 * (0.65 + 0.35 * TF) + 30.0 * (1.0 - TF)
    VF = 80.0 + 145.0 * SF
    ZF = 20.0 + 98.0 * (TF ** 1.15) - 18.0 * np.sin(np.pi * SF) * (1.0 - TF)
    cf = np.clip(0.88 - 0.42 * TF + 0.14 * np.sin(np.pi * SF), 0.0, 1.0)
    rf_rgb = tear_cmap(cf)[..., :3]
    nxf, nyf, nzf = _surface_normals(UF, VF, ZF)
    rf_shaded = _shade_colors(rf_rgb, nxf, nyf, nzf, light_dir=(-0.3, -0.5, 0.8), ambient=0.70, diffuse=0.35)
    rf_fc = np.dstack([rf_shaded, np.clip(0.62 * (1.0 - 0.35 * TF), 0.25, 0.72)])
    ax.plot_surface(
        UF, VF, ZF, facecolors=rf_fc,
        rstride=1, cstride=1, linewidth=0, antialiased=True, shade=False, zorder=4.4,
    )

    # ---------- 5. Front Bounding Box Wireframe & Axis Ticks ----------
    front_edges = [
        ("000", "100"), ("000", "010"),
        ("001", "101"), ("001", "011"),
        ("000", "001"),
    ]
    for a, b in front_edges:
        p, q = corners[a], corners[b]
        ax.plot([p[0], q[0]], [p[1], q[1]], [p[2], q[2]],
                color=box_line_color, lw=0.72, ls=(0, (3.2, 2.6)), alpha=0.80, zorder=6.0)

    # Tick marks at 500 on x (km) edge (V=500, U=0, Z=0) and z (km) edge (U=500, V=0, Z=0)
    ax.plot([0, -28], [500, 500], [Z_MIN, Z_MIN], color="#1F1F1F", lw=1.0, zorder=6.5)
    ax.plot([500, 500], [0, -28], [Z_MIN, Z_MIN], color="#1F1F1F", lw=1.0, zorder=6.5)

    # ---------- 6. Crisp 2D Overlay Annotations & Arrows (Zero Overlap) ----------
    # Force projection matrix update
    fig.canvas.draw()

    def _pt(u, v, z):
        return _project_pt(ax, u, v, z)

    # Panel label `j`
    fig.text(0.045, 0.805, "j", fontsize=20, fontweight="bold",
             color="#1A1A1A", ha="left", va="center", zorder=10)

    # Time / stage label
    fig.text(0.165, 0.770, "15 Myr", fontsize=14.5,
             color="#222222", ha="left", va="center", zorder=10)

    # Axis tick labels & axis titles projected relative to exact box edges
    p_x500 = _pt(-80, 500, Z_MIN)
    ax.text2D(p_x500[0] - 0.015, p_x500[1] - 0.012, "500", transform=ax.transAxes,
              fontsize=13, color="#222222", ha="center", va="top", zorder=10)

    p_xmid = _pt(-165, 500, Z_MIN)
    ax.text2D(p_xmid[0] - 0.025, p_xmid[1] - 0.025, "$x$ (km)", transform=ax.transAxes,
              fontsize=14.5, color="#1A1A1A", ha="center", va="top", zorder=10)

    p_z500 = _pt(500, -55, Z_MIN)
    ax.text2D(p_z500[0] + 0.008, p_z500[1] - 0.014, "500", transform=ax.transAxes,
              fontsize=13, color="#222222", ha="center", va="top", zorder=10)

    # Place z (km) cleanly below the midpoint of the z edge with generous room from the right annotation
    p_zmid = _pt(430, -145, Z_MIN)
    ax.text2D(p_zmid[0] - 0.022, p_zmid[1] - 0.018, "$z$ (km)", transform=ax.transAxes,
              fontsize=14.5, color="#1A1A1A", ha="center", va="top", zorder=10)

    # North arrow `N` on the flat front-left slab surface (parallel to -z edge)
    p_n_tail = _pt(345, 225, 200.0)
    p_n_head = _pt(160, 225, 200.0)
    ax.annotate(
        "",
        xy=p_n_head, xytext=p_n_tail,
        xycoords=ax.transAxes, textcoords=ax.transAxes,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.68,head_width=0.38",
            color="#1D1D1D", lw=3.2, mutation_scale=18, shrinkA=0, shrinkB=0,
        ),
        zorder=10,
    )
    ax.text2D(p_n_head[0] - 0.042, p_n_head[1] - 0.016, "N", transform=ax.transAxes,
              fontsize=14.5, color="#1D1D1D", ha="center", va="center", zorder=10)

    # Annotation 1: Torn apart corner and plate margin (Chinese) — leader line angled diagonally down-left
    p_tear_tip = _pt(605, 515, 168.0)
    p_tear_tip_fig = ax.transAxes.transform(p_tear_tip)
    p_tear_tip_f = fig.transFigure.inverted().transform(p_tear_tip_fig)
    p_tear_txt_f = (0.645, 0.805)
    fig.text(p_tear_txt_f[0], p_tear_txt_f[1], "撕裂角部与\n板块边缘",
             fontsize=13.5, color="#1E1E1E",
             ha="left", va="center", linespacing=1.28, zorder=10)
    fig.add_artist(plt.Line2D(
        [p_tear_txt_f[0] - 0.012, p_tear_tip_f[0]],
        [p_tear_txt_f[1] - 0.068, p_tear_tip_f[1]],
        transform=fig.transFigure, color="#1A1A1A", lw=1.7, zorder=9.5,
    ))

    # Annotation 2: Steeply bent slab (Chinese) — placed far bottom-right, wide clear gap from z (km)
    p_slab_tip = _pt(690, 210, 148.0)
    p_slab_tip_fig = ax.transAxes.transform(p_slab_tip)
    p_slab_tip_f = fig.transFigure.inverted().transform(p_slab_tip_fig)
    p_slab_txt_f = (0.768, 0.145)
    fig.text(p_slab_txt_f[0], p_slab_txt_f[1], "陡倾弯曲\n板片",
             fontsize=13.5, color="#1E1E1E",
             ha="left", va="center", linespacing=1.28, zorder=10)
    fig.add_artist(plt.Line2D(
        [p_slab_txt_f[0] + 0.010, p_slab_tip_f[0]],
        [p_slab_txt_f[1] + 0.072, p_slab_tip_f[1]],
        transform=fig.transFigure, color="#1A1A1A", lw=1.7, zorder=9.5,
    ))

    # Invisible tiny anchor corners to stabilize tight bbox around exact reference AR
    fig.text(0.008, 0.985, " ", fontsize=2)
    fig.text(0.992, 0.015, " ", fontsize=2)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
