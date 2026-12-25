import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, Polygon, FancyArrowPatch, FancyBboxPatch
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_hex(hex_a, hex_b, t):
    ca = np.array(mcolors.to_rgb(hex_a))
    cb = np.array(mcolors.to_rgb(hex_b))
    c = np.clip((1.0 - t) * ca + t * cb, 0.0, 1.0)
    return mcolors.to_hex(c)


def _resolve_colors():
    """Return exact original palette by default, or dynamically recolored theme."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor_discrete = bool(pal_env or cus_env)
    recolor_cmap = bool(cmap_env)

    # Default original Nat Electron colors
    sub_right_base = "#8391DA"
    sub_right_dark = "#7583CD"
    sub_right_light = "#96A4E6"
    sub_left_base = "#6670A3"
    sub_left_dark = "#5B6495"
    sub_top_base = "#AEBDF2"
    sub_top_glow = "#EDF3FF"

    chalc_main = "#F4F350"
    chalc_dark = "#C6BC22"
    chalc_bright = "#FFFF9C"
    metal_main = "#B7A6B0"
    metal_dark = "#7A6D75"
    metal_bright = "#E3D8DE"
    bond_color = "#9BA9DC"
    arrow_color = "#495468"

    # Exact magma-like 7 curve ramp from original image
    default_curves = [
        "#440F75",
        "#701F82",
        "#9E2E7D",
        "#CC3E70",
        "#F0605D",
        "#FC9365",
        "#FEC88D",
    ]

    if recolor_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:6]
        sub_right_base = pal[0]
        sub_right_dark = _mix_hex(pal[0], "#111111", 0.22)
        sub_right_light = _mix_hex(pal[0], "#FFFFFF", 0.22)
        sub_left_base = _mix_hex(pal[0], "#1A1A2E", 0.30)
        sub_left_dark = _mix_hex(pal[0], "#0F0F1A", 0.42)
        sub_top_base = _mix_hex(pal[0], "#FFFFFF", 0.38)
        sub_top_glow = _mix_hex(pal[0], "#FFFFFF", 0.85)

        chalc_src = pal[2] if len(pal) > 2 else pal[1]
        chalc_main = chalc_src
        chalc_dark = _mix_hex(chalc_src, "#222222", 0.30)
        chalc_bright = _mix_hex(chalc_src, "#FFFFFF", 0.45)

        metal_src = pal[3] if len(pal) > 3 else pal[-1]
        metal_main = metal_src
        metal_dark = _mix_hex(metal_src, "#222222", 0.32)
        metal_bright = _mix_hex(metal_src, "#FFFFFF", 0.45)

        bond_color = _mix_hex(pal[0], "#FFFFFF", 0.45)
        arrow_color = _mix_hex(pal[1] if len(pal) > 1 else pal[0], "#1E222A", 0.45)

    if recolor_cmap:
        cmap = plt.get_cmap(cmap_env)
        curve_colors = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.06, 0.94, 7)]
    elif recolor_discrete:
        pal = list(get_palette("auto"))
        cmap = mcolors.LinearSegmentedColormap.from_list("recolor_ramp", pal[: min(5, len(pal))])
        curve_colors = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.0, 1.0, 7)]
    else:
        curve_colors = default_curves

    return {
        "sub_right_base": sub_right_base,
        "sub_right_dark": sub_right_dark,
        "sub_right_light": sub_right_light,
        "sub_left_base": sub_left_base,
        "sub_left_dark": sub_left_dark,
        "sub_top_base": sub_top_base,
        "sub_top_glow": sub_top_glow,
        "chalc_main": chalc_main,
        "chalc_dark": chalc_dark,
        "chalc_bright": chalc_bright,
        "metal_main": metal_main,
        "metal_dark": metal_dark,
        "metal_bright": metal_bright,
        "bond_color": bond_color,
        "arrow_color": arrow_color,
        "curve_colors": curve_colors,
    }


def _make_projector():
    """Exact pinhole camera projecting 3D substrate & monolayer onto fig coords."""
    # World frame:
    # X: front-right edge direction (0 -> 3.65)
    # Y: depth going back-left-away (0 -> 2.10)
    # Z: vertical up (0 bottom of slab -> 1.85 top of slab)
    # Rotate slightly so front-left face is visible on left and front-right face fills right.
    cam_pos = np.array([-1.05, -3.55, 2.52], dtype=float)
    target = np.array([1.72, 0.65, 1.10], dtype=float)

    forward = target - cam_pos
    forward = forward / np.linalg.norm(forward)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(forward, world_up)
    right = right / np.linalg.norm(right)
    up = np.cross(right, forward)

    # Projection scale calibrated so figure aspect matches 1013 x 718 (1.411)
    ar = 1.4109
    focal = 1.38
    cx, cy = 0.305, 0.455

    def project(pts):
        p = np.asarray(pts, dtype=float)
        single = (p.ndim == 1)
        if single:
            p = p[None, :]
        rel = p - cam_pos[None, :]
        xc = rel @ right
        yc = rel @ up
        zc = rel @ forward
        u = cx + focal * (xc / zc) / ar
        v = cy + focal * (yc / zc)
        if single:
            return float(u[0]), float(v[0]), float(zc[0])
        return u, v, zc

    return project, cam_pos


def _draw_gradient_quad(ax, corners_uv, c00, c10, c11, c01, z_order=2, n=96):
    """Draw a silky-smooth bilinear-shaded quadrilateral using clipped imshow."""
    # corners_uv: [(u0,v0), (u1,v1), (u2,v2), (u3,v3)] in CCW order: BL, BR, TR, TL
    pts = np.asarray(corners_uv, dtype=float)
    xmin, ymin = pts.min(axis=0)
    xmax, ymax = pts.max(axis=0)
    xs = np.linspace(xmin, xmax, n)
    ys = np.linspace(ymin, ymax, n)
    X, Y = np.meshgrid(xs, ys)
    S = np.clip((X - xmin) / max(xmax - xmin, 1e-6), 0.0, 1.0)
    T = np.clip((Y - ymin) / max(ymax - ymin, 1e-6), 0.0, 1.0)

    r00, r10, r11, r01 = [np.array(mcolors.to_rgb(c)) for c in (c00, c10, c11, c01)]
    rgb = (
        (1 - S)[..., None] * (1 - T)[..., None] * r00
        + S[..., None] * (1 - T)[..., None] * r10
        + S[..., None] * T[..., None] * r11
        + (1 - S)[..., None] * T[..., None] * r01
    )
    rgb = np.clip(rgb, 0.0, 1.0)

    poly = Polygon(pts, closed=True, facecolor="none", edgecolor="none", zorder=z_order)
    ax.add_patch(poly)
    im = ax.imshow(
        rgb,
        origin="lower",
        extent=[xmin, xmax, ymin, ymax],
        aspect="auto",
        interpolation="bilinear",
        zorder=z_order,
    )
    im.set_clip_path(poly)


def _draw_glossy_sphere(ax, u, v, r_fig, c_dark, c_main, c_bright, ar, z_order):
    """Draw a crisp specular-shaded 3D sphere as layered ellipses corrected for fig aspect."""
    # In data coords [0,1]x[0,1] of a figure with aspect=ar, a true circle has rx = r/ar, ry = r
    from matplotlib.patches import Ellipse

    rx = r_fig / ar
    ry = r_fig
    # Outer dark rim
    ax.add_patch(Ellipse((u, v), 2.0 * rx, 2.0 * ry,
                         facecolor=c_dark, edgecolor="none", zorder=z_order))
    # Main body shifted slightly upper-left
    ax.add_patch(Ellipse((u - 0.14 * rx, v + 0.14 * ry), 1.72 * rx, 1.72 * ry,
                         facecolor=c_main, edgecolor="none", zorder=z_order + 0.01))
    # Bright lit upper-left lobe
    ax.add_patch(Ellipse((u - 0.25 * rx, v + 0.25 * ry), 1.05 * rx, 1.05 * ry,
                         facecolor=c_bright, edgecolor="none", alpha=0.88, zorder=z_order + 0.02))
    # Tiny specular dot
    ax.add_patch(Ellipse((u - 0.34 * rx, v + 0.34 * ry), 0.36 * rx, 0.36 * ry,
                         facecolor="#FFFFFF", edgecolor="none", alpha=0.92, zorder=z_order + 0.03))


def _pseudo_voigt(x, x0, amp, sigma, eta=0.18):
    dx = (x - x0) / sigma
    gauss = np.exp(-0.5 * dx * dx)
    lorentz = 1.0 / (1.0 + dx * dx)
    return amp * ((1.0 - eta) * gauss + eta * lorentz)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00173.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    ar = 1.4109
    fig_w, fig_h = 8.44, 8.44 / ar  # 8.44 x 5.98 in -> exact 1.411 aspect
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-figure background canvas axes for exact aspect preservation & 2D schematic drawing
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    # Invisible anchor border to preserve exact 1.411 aspect ratio under bbox_inches='tight'
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    # Panel labels
    ax_bg.text(0.042, 0.916, "a", fontsize=21, fontweight="bold", color="#000000",
               va="center", ha="left", zorder=40)
    ax_bg.text(0.544, 0.916, "b", fontsize=21, fontweight="bold", color="#000000",
               va="center", ha="left", zorder=40)

    # ------------------------------------------------------------------
    # PANEL A: 3D Substrate + Monolayer + Depth Brackets + X-ray/e-
    # ------------------------------------------------------------------
    x_clip_r = 0.551

    L_bot = np.array([0.091, 0.398])
    F_bot = np.array([0.190, 0.224])
    R_bot = np.array([x_clip_r, 0.289])

    L_top = np.array([0.091, 0.578])
    F_top = np.array([0.184, 0.555])
    R_top = np.array([x_clip_r, 0.594])

    # Smooth 3-face shading (clipped imshow -> zero seam artifacts, true exact RGB)
    # Left vertical face (darker periwinkle-slate)
    _draw_gradient_quad(
        ax_bg,
        [L_bot, F_bot, F_top, L_top],
        _mix_hex(colors["sub_left_base"], "#FFFFFF", 0.05),
        _mix_hex(colors["sub_left_base"], "#111122", 0.06),
        colors["sub_left_dark"],
        colors["sub_left_base"],
        z_order=2,
        n=64,
    )
    # Front-right vertical face (bright cornflower blue matching #8391DA)
    _draw_gradient_quad(
        ax_bg,
        [F_bot, R_bot, R_top, F_top],
        _mix_hex(colors["sub_right_base"], "#FFFFFF", 0.04),
        colors["sub_right_dark"],
        colors["sub_right_base"],
        colors["sub_right_light"],
        z_order=2,
        n=96,
    )
    # Top horizontal face with smooth radial beam-spot illumination glow
    top_pts = np.array([L_top, F_top, R_top, [x_clip_r, 0.625], [0.165, 0.620]])
    top_poly = Polygon(top_pts, closed=True, facecolor="none", edgecolor="none", zorder=1.5)
    ax_bg.add_patch(top_poly)
    tx0, ty0 = top_pts.min(axis=0)
    tx1, ty1 = top_pts.max(axis=0)
    xg, yg = np.meshgrid(np.linspace(tx0, tx1, 96), np.linspace(ty0, ty1, 48))
    glow = np.exp(-(((xg - 0.348) / 0.068) ** 2 + ((yg - 0.602) / 0.024) ** 2))
    c_tb = np.array(mcolors.to_rgb(colors["sub_top_base"]))
    c_tg = np.array(mcolors.to_rgb(colors["sub_top_glow"]))
    top_rgb = np.clip((1.0 - glow[..., None]) * c_tb + glow[..., None] * c_tg, 0.0, 1.0)
    im_top = ax_bg.imshow(top_rgb, origin="lower", extent=[tx0, tx1, ty0, ty1],
                          aspect="auto", interpolation="bilinear", zorder=1.6)
    im_top.set_clip_path(top_poly)

    # Crisp subtle edge highlight along front corner seam
    ax_bg.plot([F_bot[0], F_top[0]], [F_bot[1], F_top[1]],
               color=_mix_hex(colors["sub_right_base"], "#FFFFFF", 0.22),
               lw=0.65, alpha=0.50, zorder=2.5)

    # ------------------------------------------------------------------
    # TRUE CENTRAL-PERSPECTIVE MONOLAYER LATTICE (MS2 trigonal prismatic)
    # ------------------------------------------------------------------
    # Front edge runs cleanly across top of blue slab, rows converge toward central VP
    VP_top = np.array([0.348, 0.785])
    FL_front = np.array([0.145, 0.556])
    FR_front = np.array([0.588, 0.576])

    def map_lattice(s, t, h_layer):
        # Perspective depth foreshortening (near rows spaced wider, back rows tighter)
        td = (1.65 * t) / (1.0 + 0.65 * t)
        p_front = (1.0 - s) * FL_front + s * FR_front
        # Converge smoothly toward central vanishing point behind beam spot
        base = p_front + (0.285 * td) * (VP_top - p_front)
        scale = 1.0 - 0.36 * td
        # Layer height (bottom chalc=0, metal=0.5, top chalc=1.0)
        dz = h_layer * 0.044 * scale
        return base[0], base[1] + dz, scale, td

    # Build full hexagonal lattice covering s in [-0.12, 1.15] so BOTH left & right edges are filled
    a_s = 0.048
    a_t = 0.225
    metal_nodes = []
    chalc_bot_nodes = []
    chalc_top_nodes = []
    bonds = []

    n_rows = 6
    c_min, c_max = -2, 26
    for r in range(n_rows):
        t_m = r * a_t * 0.866 + 0.045
        s_off = (0.5 * a_s) if (r % 2 == 1) else 0.0
        for c in range(c_min, c_max):
            s_m = c * a_s + s_off
            if s_m < -0.14 or s_m > 1.18 or t_m > 1.04:
                continue
            metal_nodes.append((s_m, t_m))
            ch_offsets = [
                (0.0, a_t * 0.577),
                (-0.5 * a_s, -a_t * 0.289),
                (0.5 * a_s, -a_t * 0.289),
            ]
            for ds, dt in ch_offsets:
                sc, tc = s_m + ds, t_m + dt
                if -0.16 <= sc <= 1.20 and -0.02 <= tc <= 1.08:
                    bonds.append(((s_m, t_m, 0.5), (sc, tc, 0.0)))
                    bonds.append(((s_m, t_m, 0.5), (sc, tc, 1.0)))
            sc_u, tc_u = s_m, t_m + a_t * 0.577
            if -0.14 <= sc_u <= 1.18 and -0.02 <= tc_u <= 1.08:
                chalc_bot_nodes.append((sc_u, tc_u))
                chalc_top_nodes.append((sc_u, tc_u))

    # Front edge row of chalcogens so front edge looks dense and continuous
    for c in range(c_min, c_max):
        sc_f = c * a_s + 0.008
        tc_f = 0.012
        if -0.08 <= sc_f <= 1.14:
            chalc_bot_nodes.append((sc_f, tc_f))
            chalc_top_nodes.append((sc_f, tc_f))

    # Clipping polygon: keep clean left margin for "0.7 nm" and clip strictly at right edge x=0.551
    clip_rect = matplotlib.patches.Rectangle((0.143, 0.0), x_clip_r - 0.143, 1.0,
                                             transform=ax_bg.transData, visible=False)
    ax_bg.add_patch(clip_rect)

    draw_items = []
    for (p0, p1) in bonds:
        u0, v0, sc0, td0 = map_lattice(*p0)
        u1, v1, sc1, td1 = map_lattice(*p1)
        if min(u0, u1) > x_clip_r + 0.015 or max(u0, u1) < 0.135:
            continue
        td_avg = 0.5 * (td0 + td1) + (0.012 if p1[2] == 0.0 else -0.006)
        lw = 1.45 * (0.5 * (sc0 + sc1))
        draw_items.append((td_avg, "bond", (u0, v0, u1, v1, lw)))

    for (s, t) in chalc_bot_nodes:
        u, v, sc, td = map_lattice(s, t, 0.0)
        if u > x_clip_r + 0.015 or u < 0.135:
            continue
        draw_items.append((td + 0.018, "chalc", (u, v, 0.0098 * sc)))

    for (s, t) in metal_nodes:
        u, v, sc, td = map_lattice(s, t, 0.5)
        if u > x_clip_r + 0.015 or u < 0.135:
            continue
        draw_items.append((td, "metal", (u, v, 0.0106 * sc)))

    for (s, t) in chalc_top_nodes:
        u, v, sc, td = map_lattice(s, t, 1.0)
        if u > x_clip_r + 0.015 or u < 0.135:
            continue
        draw_items.append((td - 0.028, "chalc", (u, v, 0.0098 * sc)))

    draw_items.sort(key=lambda it: it[0], reverse=True)

    prev_len = len(ax_bg.patches)
    for idx, (td_val, kind, data) in enumerate(draw_items):
        z = 4.0 + idx * 0.0025
        if kind == "bond":
            u0, v0, u1, v1, lw = data
            ln, = ax_bg.plot([u0, u1], [v0, v1], color=colors["bond_color"],
                             lw=lw, solid_capstyle="round", alpha=0.86, zorder=z)
            ln.set_clip_path(clip_rect)
        elif kind == "chalc":
            u, v, rad = data
            _draw_glossy_sphere(ax_bg, u, v, rad,
                                colors["chalc_dark"], colors["chalc_main"], colors["chalc_bright"],
                                ar, z)
        elif kind == "metal":
            u, v, rad = data
            _draw_glossy_sphere(ax_bg, u, v, rad,
                                colors["metal_dark"], colors["metal_main"], colors["metal_bright"],
                                ar, z)

    for p in ax_bg.patches[prev_len:]:
        p.set_clip_path(clip_rect)

    # ------------------------------------------------------------------
    # Wavy X-ray arrow & outgoing e- arrow & top labels
    # ------------------------------------------------------------------
    ax_bg.text(0.128, 0.742, "软/硬\nX 射线", fontsize=14.0, color="#111111",
               ha="center", va="center", linespacing=1.28, zorder=35)

    # Smooth sinusoidal wavy curve descending diagonally to (0.330, 0.638)
    s_w = np.linspace(0.0, 1.0, 240)
    p_start = np.array([0.218, 0.786])
    p_end = np.array([0.324, 0.648])
    vec = p_end - p_start
    length = np.linalg.norm(vec)
    t_hat = vec / length
    n_hat = np.array([-t_hat[1], t_hat[0]])
    # Fade wave amplitude cleanly to zero near arrowhead
    amp = 0.0115 * np.where(s_w < 0.88, 1.0, np.cos(0.5 * np.pi * (s_w - 0.88) / 0.12))
    wave_pts = (
        p_start[None, :]
        + (s_w[:, None] * vec[None, :])
        + (amp * np.sin(3.0 * 2.0 * np.pi * s_w))[:, None] * n_hat[None, :]
    )
    ax_bg.plot(wave_pts[:, 0], wave_pts[:, 1], color=colors["arrow_color"], lw=1.9,
               solid_capstyle="round", zorder=32)
    ax_bg.annotate(
        "",
        xy=(0.332, 0.637),
        xytext=(wave_pts[-18, 0], wave_pts[-18, 1]),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.26",
                        color=colors["arrow_color"], lw=1.8),
        zorder=33,
    )

    # Outgoing electron arrow
    ax_bg.annotate(
        "",
        xy=(0.464, 0.786),
        xytext=(0.362, 0.635),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.27",
                        color=colors["arrow_color"], lw=1.9),
        zorder=33,
    )
    ax_bg.text(0.474, 0.793, r"$e^{-}$", fontsize=15.0, color="#111111",
               ha="left", va="center", zorder=35)

    # ------------------------------------------------------------------
    # Thickness double-arrow (0.7 nm) cleanly in left white space beside monolayer
    # ------------------------------------------------------------------
    x_nm = 0.132
    y_nm_bot, y_nm_top = 0.568, 0.634
    ax_bg.annotate(
        "",
        xy=(x_nm, y_nm_top),
        xytext=(x_nm, y_nm_bot),
        arrowprops=dict(arrowstyle="<->,head_length=0.35,head_width=0.18",
                        color="#333333", lw=1.0),
        zorder=34,
    )
    ax_bg.text(0.122, 0.601, "0.7 nm", fontsize=11.5, color="#111111",
               ha="right", va="center", zorder=35)

    # ------------------------------------------------------------------
    # Depth brackets on front-right substrate face
    # ------------------------------------------------------------------
    def _draw_bracket(x_b, y_top_b, y_bot_b, y_tick_mid, e_label, d_label, y_e, d_x_off=0.013):
        tick_w = 0.0055
        ax_bg.plot([x_b - tick_w, x_b, x_b, x_b - tick_w],
                   [y_top_b, y_top_b, y_bot_b, y_bot_b],
                   color="#111111", lw=0.95, zorder=30)
        # Middle tick pointing right toward depth label
        ax_bg.plot([x_b, x_b + tick_w * 0.95], [y_tick_mid, y_tick_mid],
                   color="#111111", lw=0.95, zorder=30)
        ax_bg.text(x_b - 0.010, y_e, e_label, fontsize=11.5, color="#111111",
                   ha="right", va="center", zorder=31)
        ax_bg.text(x_b + d_x_off, y_tick_mid, d_label, fontsize=11.5, color="#111111",
                   ha="left", va="center", zorder=31)

    _draw_bracket(0.247, 0.598, 0.468, 0.533, "1 keV", "4 nm", 0.502, d_x_off=0.011)
    _draw_bracket(0.344, 0.598, 0.396, 0.497, "3 keV", "10 nm", 0.422, d_x_off=0.011)
    _draw_bracket(0.439, 0.598, 0.304, 0.451, "5.9 keV", "17.5 nm", 0.330, d_x_off=0.012)

    # ------------------------------------------------------------------
    # PANEL B: Stacked XPS Si 2p3/2 spectra frame & curves
    # ------------------------------------------------------------------
    bx0, by0, bw, bh = 0.639, 0.181, 0.318, 0.696
    ax_b = fig.add_axes([bx0, by0, bw, bh])
    ax_b.set_facecolor("#FFFFFF")

    # Data coordinate mapping: X reversed from 108.5 down to 101.0; Y in [0, 1] matching fig fraction
    ax_b.set_xlim(108.5, 101.0)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.set_xticks([108, 106, 104, 102])
    ax_b.set_yticks([])
    ax_b.tick_params(axis="x", which="major", labelsize=12.0, length=4.5, width=0.9,
                     direction="out", pad=6, colors="#111111")
    ax_b.set_xlabel("结合能 (eV)", fontsize=13.5, labelpad=7, color="#111111")

    for sp in ax_b.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.95)

    # Exact baseline positions in ax_b y-coords (converted from measured fig y coords)
    y_baselines_fig = [0.6630, 0.5877, 0.5139, 0.4387, 0.3649, 0.2897, 0.2145]
    y_baselines_ax = [(yf - by0) / bh for yf in y_baselines_fig]

    # Measured peak parameters: (center_eV, amplitude_in_ax_units, sigma_eV, eta)
    peak_params = [
        (105.54, 0.268, 0.68, 0.12),
        (105.42, 0.194, 0.69, 0.12),
        (105.26, 0.145, 0.72, 0.14),
        (105.10, 0.106, 0.74, 0.15),
        (104.96, 0.078, 0.76, 0.15),
        (104.88, 0.056, 0.78, 0.16),
        (104.76, 0.039, 0.80, 0.16),
    ]

    x_grid = np.linspace(101.0, 108.5, 500)
    for i, (yb, (x0, amp, sig, eta)) in enumerate(zip(y_baselines_ax, peak_params)):
        y_vals = yb + _pseudo_voigt(x_grid, x0, amp, sig, eta)
        ax_b.plot(x_grid, y_vals, color=colors["curve_colors"][i], lw=1.65,
                  solid_capstyle="round", zorder=10 - i * 0.1)

    # Top labels inside panel b
    ax_b.text(108.32, 0.942, r"$\mathrm{Si}2p_{3/2}$", fontsize=14.2,
              color="#111111", ha="left", va="center")
    ax_b.text(101.20, 0.942, r"$\mathrm{SiO_2}$", fontsize=14.0,
              color="#111111", ha="right", va="center")

    # ------------------------------------------------------------------
    # 7 Connector lines linking substrate depth ticks -> XPS baselines
    # ------------------------------------------------------------------
    y_sub_ticks = [0.556, 0.535, 0.511, 0.489, 0.470, 0.452, 0.432]
    x_tick_in = 0.536
    x_tick_out = 0.564
    for ys, yb_fig in zip(y_sub_ticks, y_baselines_fig):
        ax_bg.plot(
            [x_tick_in, x_tick_out, bx0],
            [ys, ys, yb_fig],
            color="#111111",
            lw=1.15,
            solid_joinstyle="round",
            solid_capstyle="round",
            zorder=36,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
