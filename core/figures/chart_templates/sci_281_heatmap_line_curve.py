import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import FancyArrowPatch, Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_hex(c1: str, c2: str, t: float) -> tuple[float, float, float]:
    a = np.array(mcolors.to_rgb(c1))
    b = np.array(mcolors.to_rgb(c2))
    return tuple(np.clip((1.0 - t) * a + t * b, 0.0, 1.0))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#3C5488", "#00A087", "#F39B7F", "#8491B4", "#91D1C2"]
        c_curve = pal[0]
        c_arrow_start = mcolors.to_hex(_blend_hex(pal[0], "#FFFFFF", 0.45))
        c_arrow_end = pal[0]
        c_lune_top = pal[1]
        c_lune_bot = pal[2]
        c_eq_start = pal[3]
        c_eq_end = pal[4]
        c_eq_back = "#6B6F73"
        c_sphere_cmap = plt.get_cmap(cmap_name) if cmap_name else None
    else:
        c_curve = "#316FA2"
        c_arrow_start = "#7BB0DE"
        c_arrow_end = "#29609A"
        c_lune_top = "#4E92C4"
        c_lune_bot = "#C66E5E"
        c_eq_start = "#C7DC28"
        c_eq_end = "#39B52A"
        c_eq_back = "#7F8180"
        c_sphere_cmap = plt.get_cmap(cmap_name) if cmap_name else None
    return {
        "has_recolor": has_pal or bool(cmap_name),
        "curve": c_curve,
        "arrow_start": c_arrow_start,
        "arrow_end": c_arrow_end,
        "lune_top": c_lune_top,
        "lune_bot": c_lune_bot,
        "eq_start": c_eq_start,
        "eq_end": c_eq_end,
        "eq_back": c_eq_back,
        "sphere_cmap": c_sphere_cmap,
    }


def _proj_3d(x, y, z, elev_deg=17.0, azim_deg=-64.0):
    """Orthographic projection placing S3 up, S2 right, S1 front-left."""
    az = np.radians(azim_deg)
    el = np.radians(elev_deg)
    # Standard right-handed view:
    # Horizontal screen axis u points along (-sin(az), cos(az), 0)
    # Vertical screen axis v points along (-cos(az)*sin(el), -sin(az)*sin(el), cos(el))
    # Depth axis w points toward viewer: (cos(az)*cos(el), sin(az)*cos(el), sin(el))
    u = -np.sin(az) * x + np.cos(az) * y
    v = -np.cos(az) * np.sin(el) * x - np.sin(az) * np.sin(el) * y + np.cos(el) * z
    w = np.cos(az) * np.cos(el) * x + np.sin(az) * np.cos(el) * y + np.sin(el) * z
    return u, v, w


def _build_sphere_rgba(size=420, sphere_cmap=None):
    yy, xx = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    yy = -yy  # y up
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    zz = np.zeros_like(r2)
    zz[mask] = np.sqrt(np.clip(1.0 - r2[mask], 0.0, 1.0))

    # Soft studio lighting from upper-front-right matching Nature reference
    light_dir = np.array([0.22, 0.36, 0.90])
    light_dir /= np.linalg.norm(light_dir)
    ndotl = np.clip(xx * light_dir[0] + yy * light_dir[1] + zz * light_dir[2], 0.0, 1.0)

    # Second subtle fill from upper-left so sphere stays bright and airy
    fill_dir = np.array([-0.55, 0.25, 0.80])
    fill_dir /= np.linalg.norm(fill_dir)
    fill = np.clip(xx * fill_dir[0] + yy * fill_dir[1] + zz * fill_dir[2], 0.0, 1.0)

    # Bottom rim darkening like reference
    bottom_shade = np.clip((yy + 1.0) * 0.5, 0.0, 1.0) ** 0.45
    rim = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))

    lum = 0.68 + 0.22 * ndotl + 0.06 * fill
    lum *= (0.86 + 0.14 * bottom_shade)
    lum = lum * (0.91 + 0.09 * rim)
    lum = np.clip(lum, 0.66, 0.95)

    rgba = np.zeros((size, size, 4), dtype=float)
    if sphere_cmap is not None:
        # Strong tint under explicit cmap recolor mode
        norm_t = np.clip((lum - 0.66) / (0.95 - 0.66), 0.0, 1.0)
        cm_rgb = sphere_cmap(0.15 + 0.72 * norm_t)[..., :3]
        rgba[mask, :3] = 0.72 * cm_rgb[mask] + 0.28 * lum[mask, None]
        rgba[mask, 3] = 0.90
    else:
        rgba[mask, 0] = lum[mask]
        rgba[mask, 1] = lum[mask] + 0.002
        rgba[mask, 2] = lum[mask] + 0.006
        rgba[mask, 3] = 0.92

    # Smooth antialiased outer edge
    edge_alpha = np.clip((1.0 - np.sqrt(r2)) * size * 0.5, 0.0, 1.0)
    rgba[..., 3] *= edge_alpha
    return rgba


def _draw_poincare_sphere(ax_s, colors):
    ax_s.set_xlim(-1.42, 1.56)
    ax_s.set_ylim(-1.26, 1.48)
    ax_s.set_aspect("equal")
    ax_s.axis("off")

    # 1. Translucent 3D gray sphere backdrop
    sphere_rgba = _build_sphere_rgba(size=480, sphere_cmap=colors["sphere_cmap"])
    ax_s.imshow(sphere_rgba, extent=[-1.0, 1.0, -1.0, 1.0], origin="lower", zorder=1, interpolation="bilinear")

    # 2. Equator ellipse (centered at origin, rx=1.0, ry=0.25)
    # Front half (lower arc) black, back half (upper arc) medium gray
    rx_eq, ry_eq = 1.00, 0.25
    th_back = np.linspace(0.0, np.pi, 200)
    th_front = np.linspace(np.pi, 2.0 * np.pi, 200)
    ax_s.plot(rx_eq * np.cos(th_back), ry_eq * np.sin(th_back), color=colors["eq_back"], lw=1.5, solid_capstyle="round", zorder=2)

    # Key symmetric geometric vertices matching Nature reference:
    # North pole cleanly inside upper sphere; South pole sharply at bottom limb
    n_pole = (0.0, 0.86)
    s_pole = (0.0, -0.99)
    # Symmetric front equator intersections P1 (left, along S1) and P2 (right)
    alpha = np.radians(22.5)  # half opening angle in projection
    p1_u, p1_v = -np.sin(alpha) * rx_eq, -np.cos(alpha) * ry_eq
    p2_u, p2_v = np.sin(alpha) * rx_eq, -np.cos(alpha) * ry_eq

    # Smooth meridian arcs connecting P1/P2 cleanly to pointed N and S poles (matching Nature leaf shape)
    def _meridian_arc(pu, pv, pole_y, n=80, bulge=1.28):
        t = np.linspace(0.0, np.pi / 2.0, n)
        u = pu * (np.cos(t) ** bulge)
        v = pv + (pole_y - pv) * np.sin(t)
        return u, v

    # Equator arc between P1 and P2 (along front equator)
    th_p1 = np.pi + (np.pi / 2.0 - alpha)
    th_p2 = 2.0 * np.pi - (np.pi / 2.0 - alpha)
    th_seg = np.linspace(th_p1, th_p2, 80)
    u_eq = rx_eq * np.cos(th_seg)
    v_eq = ry_eq * np.sin(th_seg)

    # Upper lune (cerulean blue)
    u_m2t, v_m2t = _meridian_arc(p2_u, p2_v, n_pole[1], bulge=1.24)
    u_m1t, v_m1t = _meridian_arc(p1_u, p1_v, n_pole[1], bulge=1.24)
    poly_top = np.column_stack([
        np.concatenate([u_eq, u_m2t, u_m1t[::-1]]),
        np.concatenate([v_eq, v_m2t, v_m1t[::-1]]),
    ])
    ax_s.add_patch(Polygon(poly_top, closed=True, facecolor=colors["lune_top"], edgecolor="none", alpha=0.94, zorder=3))

    # Lower lune (terracotta coral)
    u_m2b, v_m2b = _meridian_arc(p2_u, p2_v, s_pole[1], bulge=1.36)
    u_m1b, v_m1b = _meridian_arc(p1_u, p1_v, s_pole[1], bulge=1.36)
    poly_bot = np.column_stack([
        np.concatenate([u_eq, u_m2b, u_m1b[::-1]]),
        np.concatenate([v_eq, v_m2b, v_m1b[::-1]]),
    ])
    ax_s.add_patch(Polygon(poly_bot, closed=True, facecolor=colors["lune_bot"], edgecolor="none", alpha=0.92, zorder=3))

    # Dashed black meridian boundaries (upper and lower, meeting sharply at N and S poles)
    for um, vm in ((u_m1t, v_m1t), (u_m2t, v_m2t), (u_m1b, v_m1b), (u_m2b, v_m2b)):
        ax_s.plot(um, vm, color="#111111", lw=1.35, ls=(0, (4.2, 2.5)), zorder=4)

    # Front half of equator (crisp black)
    ax_s.plot(rx_eq * np.cos(th_front), ry_eq * np.sin(th_front), color="#111111", lw=1.6, solid_capstyle="round", zorder=5)

    # 4. Internal radial segments from origin to P1, P2 and angle arc 2theta
    ax_s.plot([0.0, p1_u], [0.0, p1_v], color="#111111", lw=1.35, zorder=6)
    ax_s.plot([0.0, p2_u], [0.0, p2_v], color="#111111", lw=1.35, zorder=6)

    # Small angle arc for 2theta between the two radial lines
    ang1 = np.arctan2(p1_v, p1_u)
    ang2 = np.arctan2(p2_v, p2_u)
    arc_t = np.linspace(ang1, ang2, 40)
    r_arc = 0.14
    ax_s.plot(r_arc * np.cos(arc_t), r_arc * np.sin(arc_t), color="#111111", lw=1.1, zorder=6)

    # Label 2theta centered right inside the blue lune just above equator arrow
    ax_s.text(0.08, -0.142, r"$2\theta$", fontsize=10.5, ha="center", va="center", color="#111111", zorder=8)

    # 5. Bold yellow-green gradient arrow along the front equator chord from P1 to P2
    n_seg = 48
    th_arr = np.linspace(th_p1 + 0.015, th_p2 - 0.11, n_seg + 1)
    gu = rx_eq * np.cos(th_arr)
    gv = ry_eq * np.sin(th_arr)
    for i in range(n_seg):
        t = i / max(1, n_seg - 1)
        col = _blend_hex(colors["eq_start"], colors["eq_end"], t)
        ax_s.plot(gu[i:i + 2], gv[i:i + 2], color=col, lw=4.0, solid_capstyle="round", zorder=7)
    tip_u, tip_v = p2_u + 0.01, p2_v
    tail_u, tail_v = rx_eq * np.cos(th_p2 - 0.16), ry_eq * np.sin(th_p2 - 0.16)
    ax_s.annotate(
        "",
        xy=(tip_u, tip_v),
        xytext=(tail_u, tail_v),
        arrowprops=dict(arrowstyle="-|>,head_width=0.38,head_length=0.58", color=colors["eq_end"], lw=0.0, shrinkA=0, shrinkB=0),
        zorder=8,
    )

    # 6. Coordinate axes S1 (front-left), S2 (strictly horizontal right), S3 (strictly vertical up)
    # S1 extends past P1 along the radial direction
    s1_scale = 1.62
    s1_end = (p1_u * s1_scale, p1_v * s1_scale)
    s2_end = (1.28, 0.0)
    s3_end = (0.0, 1.24)
    for end, lbl, dx, dy, ha, va in (
        (s1_end, r"$\mathrm{S}_1$", -0.02, -0.08, "center", "top"),
        (s2_end, r"$\mathrm{S}_2$", 0.01, 0.09, "left", "bottom"),
        (s3_end, r"$\mathrm{S}_3$", 0.09, -0.03, "left", "top"),
    ):
        ax_s.annotate(
            "",
            xy=end,
            xytext=(0.0, 0.0),
            arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.40", color="#111111", lw=1.4, shrinkA=0, shrinkB=0),
            zorder=7,
        )
        ax_s.text(end[0] + dx, end[1] + dy, lbl, fontsize=12.5, color="#111111", ha=ha, va=va, zorder=9)

    # Solid angle annotation Omega = 2theta with clean leader line into upper blue lune
    ax_s.text(-0.62, 1.15, r"$\Omega = 2\theta$", fontsize=12.5, color="#111111", ha="center", va="center", zorder=10)
    ax_s.plot([-0.74, -0.17], [0.95, 0.34], color="#111111", lw=1.35, zorder=9)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00281.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    colors = _resolve_colors()

    fig = plt.figure(figsize=(7.08, 5.74), dpi=240, facecolor="#FFFFFF")
    # Match exact Nature subplot box inside 708x574 canvas
    ax = fig.add_axes([0.196, 0.125, 0.722, 0.661])
    ax.set_facecolor("none")

    # Polarization angle curve (exact 10-deg samples visually extracted from reference)
    x_data = np.array([0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180], dtype=float)
    y_data = np.array([-90, -75, -62.5, -54.0, -47.5, -41.5, -35.5, -26.5, -13.5, 0.0, 15.0, 27.5, 36.0, 42.0, 47.0, 54.0, 62.5, 74.5, 90.0], dtype=float)

    ax.plot(x_data, y_data, color=colors["curve"], lw=2.6, solid_joinstyle="round", solid_capstyle="round", zorder=2)

    # Axes limits, spines, ticks (inward)
    ax.set_xlim(-3.0, 182.0)
    ax.set_ylim(-94.0, 96.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.set_xticks([0, 30, 60, 90, 120, 150, 180])
    ax.set_xticks([15, 45, 75, 105, 135, 165], minor=True)
    ax.set_yticks([-90, -60, -30, 0, 30, 60, 90])
    ax.set_yticks([-75, -45, -15, 15, 45, 75], minor=True)

    ax.tick_params(axis="both", which="major", direction="in", length=5.5, width=1.25, pad=6, labelsize=12.5, colors="#111111")
    ax.tick_params(axis="both", which="minor", direction="in", length=3.2, width=1.0, colors="#111111")

    ax.set_ylabel("偏振角 (°)", fontsize=14.0, color="#111111", labelpad=8)

    # Top row of 10 polarization-vector arrows (aligned in figure coordinates just above the axes)
    ax_top = fig.add_axes([0.196, 0.798, 0.722, 0.122])
    ax_top.set_xlim(-3.0, 182.0)
    ax_top.set_ylim(-1.25, 1.25)
    ax_top.axis("off")

    arrow_x = np.array([0, 19, 38, 57, 78, 103, 124, 143, 161, 180], dtype=float)
    arrow_ang_deg = np.array([-90, -62, -45, -31, -15, 15, 31, 45, 62, 90], dtype=float)
    # Match physical aspect ratio of ax_top so every arrow has equal visual length
    fig_w, fig_h = fig.get_size_inches()
    top_w_in = 0.722 * fig_w
    top_h_in = 0.122 * fig_h
    dx_per_in = (182.0 - (-3.0)) / top_w_in
    dy_per_in = 2.50 / top_h_in
    arrow_len_in = 0.42  # equal physical length for all 10 arrows

    for i, (xc, ang_d) in enumerate(zip(arrow_x, arrow_ang_deg)):
        t = i / (len(arrow_x) - 1)
        col = _blend_hex(colors["arrow_start"], colors["arrow_end"], t)
        ang = np.radians(ang_d)
        ux = np.cos(ang) * 0.5 * arrow_len_in * dx_per_in
        uy = np.sin(ang) * 0.5 * arrow_len_in * dy_per_in
        arr = FancyArrowPatch(
            (xc - ux, -uy),
            (xc + ux, uy),
            arrowstyle="-|>,head_width=3.2,head_length=5.6",
            color=col,
            lw=2.55,
            mutation_scale=1.0,
            shrinkA=0,
            shrinkB=0,
        )
        ax_top.add_patch(arr)

    # Panel label 'b' at top-left
    fig.text(0.088, 0.892, "b", fontsize=17.5, fontweight="bold", color="#111111", ha="center", va="center")

    # Inset axes for Poincaré sphere (strictly square physical inches -> perfect circle)
    sphere_side_in = 2.94
    s_w = sphere_side_in / fig_w
    s_h = sphere_side_in / fig_h
    # Center near data (41, 21) inside main ax
    cx_fig = 0.196 + ((41.0 - (-3.0)) / 185.0) * 0.722
    cy_fig = 0.125 + ((23.5 - (-94.0)) / 190.0) * 0.661
    ax_s = fig.add_axes([cx_fig - 0.5 * s_w, cy_fig - 0.5 * s_h, s_w, s_h])
    _draw_poincare_sphere(ax_s, colors)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
