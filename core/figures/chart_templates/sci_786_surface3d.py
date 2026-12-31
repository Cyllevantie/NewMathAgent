# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib.patches import Circle, Wedge, Polygon, FancyArrowPatch
import numpy as np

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


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    recolored = has_pal or has_cmap

    if not recolored:
        return dict(
            recolored=False,
            dome_face="#8C92FC",
            dome_edge="#7078D8",
            mp_line="#0000FF",
            sphere_light="#B8BCC4",
            sphere_dark="#787F89",
            sphere_line="#5D646E",
            night_fill="#B8B8B8",
            side0="#5E4234",
            side1="#12B996",
            side2="#F5923D",
            ca_red="#F01E1E",
            east="#EE1C1C",
            west="#1CA3E6",
            proton="#F48379",
            wedge0="#A65E24",
            wedge1="#7ED459",
            bullseye="#193242",
        )

    if has_cmap and not has_pal:
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        pal = [mcolors.to_hex(cm(v)) for v in (0.15, 0.30, 0.45, 0.60, 0.75, 0.90)]
    else:
        raw = get_palette("auto")
        if has_cmap:
            cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
            pal = [mcolors.to_hex(cm(v)) for v in (0.15, 0.30, 0.45, 0.60, 0.75, 0.90)]
        else:
            pal = [mcolors.to_hex(c) for c in (list(raw) * 2)[:6]]

    def _blend_white(hex_c, amt=0.45):
        rgb = np.array(mcolors.to_rgb(hex_c))
        return mcolors.to_hex(rgb * (1.0 - amt) + np.ones(3) * amt)

    return dict(
        recolored=True,
        dome_face=pal[0],
        dome_edge=pal[1],
        mp_line=pal[0],
        sphere_light=_blend_white(pal[1], 0.35),
        sphere_dark=pal[1],
        sphere_line=pal[2],
        night_fill=_blend_white(pal[0], 0.30),
        side0=pal[2],
        side1=pal[3],
        side2=pal[4],
        ca_red=pal[5],
        east=pal[5],
        west=pal[3],
        proton=pal[4],
        wedge0=pal[2],
        wedge1=pal[3],
        bullseye=pal[1],
    )


def _shue_magnetopause_3d(r0=1.42, alpha=0.60, x_min=-1.55, n_theta=60, n_phi=64):
    """Generate parametric 3D magnetopause surface x >= x_min."""
    # Find max theta where r*cos(theta) >= x_min
    thetas = np.linspace(0.0, np.pi * 0.85, 300)
    rs = r0 * (2.0 / (1.0 + np.cos(thetas))) ** alpha
    xs = rs * np.cos(thetas)
    valid = xs >= x_min
    theta_max = thetas[valid][-1]

    th = np.linspace(0.0, theta_max, n_theta)
    ph = np.linspace(0.0, 2.0 * np.pi, n_phi)
    TH, PH = np.meshgrid(th, ph)
    R = r0 * (2.0 / (1.0 + np.cos(TH))) ** alpha
    X = R * np.cos(TH)
    Y = R * np.sin(TH) * np.cos(PH)
    Z = R * np.sin(TH) * np.sin(PH)
    return X, Y, Z


def _build_sphere_surface(radius=1.0, n_u=44, n_v=28):
    u = np.linspace(0.0, 2.0 * np.pi, n_u)
    v = np.linspace(0.0, np.pi, n_v)
    U, V = np.meshgrid(u, v)
    X = radius * np.cos(U) * np.sin(V)
    Y = radius * np.sin(U) * np.sin(V)
    Z = radius * np.cos(V)
    return X, Y, Z, U, V


def _sphere_facecolors(U, V, X, Y, Z, light_hex, dark_hex, recolored=False):
    """Create a subtle relief-shaded checkered/banded sphere resembling reference."""
    c_light = np.array(mcolors.to_rgb(light_hex))
    c_dark = np.array(mcolors.to_rgb(dark_hex))

    # Subtle directional illumination from front-upper-right
    light_dir = np.array([0.45, -0.55, 0.70])
    light_dir /= np.linalg.norm(light_dir)
    nx = X / (np.sqrt(X**2 + Y**2 + Z**2) + 1e-12)
    ny = Y / (np.sqrt(X**2 + Y**2 + Z**2) + 1e-12)
    nz = Z / (np.sqrt(X**2 + Y**2 + Z**2) + 1e-12)
    ndotl = np.clip(nx * light_dir[0] + ny * light_dir[1] + nz * light_dir[2], 0.0, 1.0)
    shade = 0.52 + 0.48 * ndotl

    # Subtle lat/lon relief pattern (matching textured globe look in panel a)
    lat_idx = np.floor((V[:-1, :-1] / np.pi) * 10.0)
    lon_idx = np.floor((U[:-1, :-1] / (2.0 * np.pi)) * 20.0)
    checker = ((lat_idx + lon_idx) % 2 == 0).astype(float)
    patch_tone = 0.80 * c_light + 0.20 * c_dark
    patch_alt = 0.35 * c_light + 0.65 * c_dark

    # Mix subtle variation with deterministic pseudo-relief
    rng = np.random.default_rng(786)
    noise = rng.uniform(-0.06, 0.06, checker.shape)
    mix = np.clip(0.55 * checker + 0.25 + noise, 0.0, 1.0)[..., None]
    base = mix * patch_tone + (1.0 - mix) * patch_alt

    s_face = 0.25 * (shade[:-1, :-1] + shade[1:, :-1] + shade[:-1, 1:] + shade[1:, 1:])
    rgb = np.clip(base * (0.72 + 0.36 * s_face[..., None]), 0.0, 1.0)
    alpha_val = 0.96 if not recolored else 0.98
    rgba = np.concatenate([rgb, np.full(rgb.shape[:2] + (1,), alpha_val)], axis=-1)
    return rgba


def _draw_bullseye(ax, x, y, r=0.095, color="#193242", zorder=8):
    outer = Circle((x, y), r, facecolor=color, edgecolor=color, linewidth=0.5, zorder=zorder)
    mid = Circle((x, y), r * 0.60, facecolor="#FFFFFF", edgecolor="none", zorder=zorder + 0.1)
    inner = Circle((x, y), r * 0.30, facecolor=color, edgecolor="none", zorder=zorder + 0.2)
    ax.add_patch(outer)
    ax.add_patch(mid)
    ax.add_patch(inner)


def make_figure(out_png):
    col = _resolve_colors()

    # Exact aspect ratio of reference: 1824 x 897 (AR = 2.0334)
    fig = plt.figure(figsize=(10.17, 5.00), facecolor="#FFFFFF")

    # Invisible corner anchors to guarantee bbox_inches="tight" preserves exact AR
    fig.text(0.001, 0.001, ".", color="#FEFEFE", fontsize=1)
    fig.text(0.999, 0.999, ".", color="#FEFEFE", fontsize=1)

    # ------------------------------------------------------------------
    # Panel a: 3D magnetopause + central sphere + spacecraft track & FOV vectors
    # ------------------------------------------------------------------
    ax3d = fig.add_axes([-0.085, -0.025, 0.565, 1.055], projection="3d", computed_zorder=False)
    ax3d.set_facecolor("#FFFFFF")
    ax3d.patch.set_alpha(0.0)

    # Clean white panes with crisp light-grey gridlines
    for axis in (ax3d.xaxis, ax3d.yaxis, ax3d.zaxis):
        axis.set_pane_color((1.0, 1.0, 1.0, 1.0))
        axis._axinfo["grid"]["color"] = (0.82, 0.82, 0.82, 1.0)
        axis._axinfo["grid"]["linewidth"] = 0.65
        axis._axinfo["axisline"]["color"] = (0.20, 0.20, 0.20, 1.0)
        axis._axinfo["axisline"]["linewidth"] = 0.8

    ax3d.set_xlim(-3, 3)
    ax3d.set_ylim(-3, 3)
    ax3d.set_zlim(-3, 3)
    ax3d.set_xticks([-3, -2, -1, 0, 1, 2, 3])
    ax3d.set_yticks([-3, -2, -1, 0, 1, 2, 3])
    ax3d.set_zticks([-3, -2, -1, 0, 1, 2, 3])
    ax3d.tick_params(axis="x", pad=0, labelsize=8.8, colors="#222222")
    ax3d.tick_params(axis="y", pad=1, labelsize=8.8, colors="#222222")
    ax3d.tick_params(axis="z", pad=2, labelsize=8.8, colors="#222222")

    ax3d.set_xlabel(r"$X\ (R_{0})$", labelpad=5, fontsize=10.2, color="#111111")
    ax3d.set_ylabel(r"$Y\ (R_{0})$", labelpad=6, fontsize=10.2, color="#111111")
    ax3d.set_zlabel(r"$Z\ (R_{0})$", labelpad=5, fontsize=10.2, color="#111111")

    ax3d.view_init(elev=15.5, azim=-72.5)
    ax3d.set_box_aspect((1.0, 1.0, 1.0), zoom=1.08)

    # Build 3D magnetopause split into back (y >= 0) and front (y < 0) for clean layering
    Xm, Ym, Zm = _shue_magnetopause_3d(r0=1.45, alpha=0.58, x_min=-1.52, n_theta=38, n_phi=48)
    dome_alpha = 0.16 if not col["recolored"] else 0.30
    edge_alpha = 0.22 if not col["recolored"] else 0.38

    # Back half of dome (phi in [0, pi] -> Y >= 0)
    mask_back = np.arange(0, 25)
    ax3d.plot_surface(
        Xm[mask_back, :], Ym[mask_back, :], Zm[mask_back, :],
        color=col["dome_face"], alpha=dome_alpha,
        edgecolor=col["dome_edge"], linewidth=0.28,
        rstride=3, cstride=3, shade=False, antialiased=True, zorder=1,
    )

    # Central sphere with subtle checkered relief shading + lat/lon wireframe
    Xs, Ys, Zs, Us, Vs = _build_sphere_surface(radius=1.0, n_u=41, n_v=21)
    fcols = _sphere_facecolors(Us, Vs, Xs, Ys, Zs, col["sphere_light"], col["sphere_dark"], recolored=col["recolored"])
    ax3d.plot_surface(
        Xs, Ys, Zs, facecolors=fcols,
        edgecolor=col["sphere_line"], linewidth=0.22,
        rstride=1, cstride=1, shade=False, antialiased=True, zorder=2,
    )

    # Front half of dome (phi in [pi, 2*pi] -> Y <= 0)
    mask_front = np.arange(24, 48)
    ax3d.plot_surface(
        Xm[mask_front, :], Ym[mask_front, :], Zm[mask_front, :],
        color=col["dome_face"], alpha=dome_alpha * 0.90,
        edgecolor=col["dome_edge"], linewidth=0.26,
        rstride=3, cstride=3, shade=False, antialiased=True, zorder=3,
    )

    # Rim circle at tailward truncation x = x_min
    ax3d.plot(Xm[:, -1], Ym[:, -1], Zm[:, -1], color=col["dome_edge"], lw=0.65, alpha=0.45, zorder=3.2)

    # Spacecraft trajectory: 13 points (index 0 = top 21:18:49, index 6 = CA 21:48:49, index 12 = bottom 22:18:49)
    n_pts = 13
    t_norm = np.linspace(-1.0, 1.0, n_pts)
    sx = -0.35 + 0.45 * t_norm
    sy = -1.08 + 0.16 * t_norm
    sz = -2.42 * t_norm - 0.12
    ca_idx = 6

    # Plot subtle connecting path behind points
    ax3d.plot(sx, sy, sz, color="#444444", lw=0.65, alpha=0.45, zorder=4.0)

    # Direction vectors for Side 0 (brown, up-right), Side 1 (teal, down-left), Side 2 (orange, up-left)
    for i in range(n_pts):
        ang_drift = 0.04 * (i - ca_idx)
        # Side 0: steep up-right
        v0 = np.array([0.24 + 0.015 * (i - ca_idx), 0.10, 0.72])
        # Side 1: down-left
        v1 = np.array([-0.68, -0.20, -0.34 - 0.02 * ang_drift])
        # Side 2: up-left
        v2 = np.array([-0.64, -0.18, 0.48 + 0.015 * (i - ca_idx)])

        for vec, vcol in ((v0, col["side0"]), (v1, col["side1"]), (v2, col["side2"])):
            ax3d.quiver(
                sx[i], sy[i], sz[i], vec[0], vec[1], vec[2],
                color=vcol, arrow_length_ratio=0.33, linewidth=1.25,
                normalize=False, zorder=5.0,
            )

    # Spacecraft black dots + large red closest approach dot
    non_ca = [i for i in range(n_pts) if i != ca_idx]
    ax3d.scatter(
        sx[non_ca], sy[non_ca], sz[non_ca],
        s=22, color="#111111", edgecolor="#111111", depthshade=False, zorder=6.0,
    )
    ax3d.scatter(
        [sx[ca_idx]], [sy[ca_idx]], [sz[ca_idx]],
        s=85, color=col["ca_red"], edgecolor=col["ca_red"], depthshade=False, zorder=6.5,
    )

    # Timestamp labels
    ax3d.text(sx[0] + 0.62, sy[0], sz[0] - 0.04, "21:18:49", fontsize=10.2, color="#111111", va="center", ha="left", zorder=7)
    ax3d.text(1.48, -0.28, -0.22, "21:48:49", fontsize=10.6, color=col["ca_red"], va="center", ha="left", zorder=7)
    ax3d.text(sx[-1] + 0.46, sy[-1], sz[-1] - 0.02, "22:18:49", fontsize=10.2, color="#111111", va="center", ha="left", zorder=7)

    # Panel label 'a'
    fig.text(0.012, 0.962, "a", fontsize=16.0, fontweight="bold", color="#000000", va="top", ha="left")

    # ------------------------------------------------------------------
    # Center legend & scalar annotations (between Panel a and Panel b)
    # ------------------------------------------------------------------
    lx = 0.438
    ly_rows = [0.432, 0.388, 0.344, 0.300, 0.256]
    # Black dot
    fig.add_artist(
        plt.Line2D([lx], [ly_rows[0]], marker="o", markersize=5.0, color="#111111",
                   linestyle="none", transform=fig.transFigure)
    )
    fig.text(lx + 0.022, ly_rows[0], "航天器位置", fontsize=10.5, color="#111111", va="center", ha="left")

    # Red CA dot
    fig.add_artist(
        plt.Line2D([lx], [ly_rows[1]], marker="o", markersize=9.8, color=col["ca_red"],
                   linestyle="none", transform=fig.transFigure)
    )
    fig.text(lx + 0.022, ly_rows[1], "最近接近点", fontsize=10.5, color="#111111", va="center", ha="left")

    # Line handles for Side 0, Side 1, Side 2
    for row_y, lcol, ltxt in (
        (ly_rows[2], col["side0"], "侧向 0 方向"),
        (ly_rows[3], col["side1"], "侧向 1 方向"),
        (ly_rows[4], col["side2"], "侧向 2 方向"),
    ):
        fig.add_artist(
            plt.Line2D([lx - 0.012, lx + 0.013], [row_y, row_y], color=lcol,
                       linewidth=3.0, transform=fig.transFigure)
        )
        fig.text(lx + 0.022, row_y, ltxt, fontsize=10.5, color="#111111", va="center", ha="left")

    fig.text(lx - 0.008, 0.194, r"$R_{\mathrm{s}} = 0.314\ \mathrm{AU}$", fontsize=10.5, color="#111111", va="center", ha="left")
    fig.text(lx - 0.008, 0.148, r"$\mathrm{DI} = 27/100$", fontsize=10.5, color="#111111", va="center", ha="left")

    # ------------------------------------------------------------------
    # Panel b: Equatorial XY plane schematic
    # ------------------------------------------------------------------
    ax2 = fig.add_axes([0.562, 0.01, 0.440, 0.98])
    ax2.set_facecolor("#FFFFFF")
    ax2.set_aspect("equal")
    ax2.set_xlim(-2.38, 2.32)
    ax2.set_ylim(-2.88, 2.88)
    ax2.axis("off")

    # Panel label 'b'
    fig.text(0.592, 0.962, "b", fontsize=16.0, fontweight="bold", color="#000000", va="top", ha="left")

    # Grey axes through origin with arrowheads
    ax2.annotate("", xy=(2.18, 0.0), xytext=(-2.36, 0.0),
                 arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#7F7F7F", lw=1.45), zorder=1)
    ax2.annotate("", xy=(0.0, 2.86), xytext=(0.0, -2.85),
                 arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#7F7F7F", lw=1.45), zorder=1)
    ax2.text(2.04, -0.22, r"$x$", fontsize=11.0, color="#7F7F7F", ha="center", va="top")
    ax2.text(-0.16, 2.75, r"$y$", fontsize=11.0, color="#7F7F7F", ha="right", va="center")

    # Central body: white dayside (x >= 0), grey nightside (x <= 0)
    night_wedge = Wedge((0, 0), 1.0, 90, 270, facecolor=col["night_fill"], edgecolor="none", zorder=2)
    day_wedge = Wedge((0, 0), 1.0, -90, 90, facecolor="#FFFFFF", edgecolor="none", zorder=2)
    body_outline = Circle((0, 0), 1.0, facecolor="none", edgecolor="#111111", linewidth=0.95, zorder=2.5)
    ax2.add_patch(night_wedge)
    ax2.add_patch(day_wedge)
    ax2.add_patch(body_outline)

    # Magnetopause curve (Shue model in equatorial plane)
    th_mp = np.linspace(-2.22, 2.22, 400)
    r_mp = 1.42 * (2.0 / (1.0 + np.cos(th_mp))) ** 0.72
    x_mp = r_mp * np.cos(th_mp)
    y_mp = r_mp * np.sin(th_mp)
    mask_mp = (x_mp >= -1.98) & (np.abs(y_mp) <= 2.55)
    ax2.plot(x_mp[mask_mp], y_mp[mask_mp], color=col["mp_line"], lw=1.85, zorder=3)
    ax2.text(1.22, 1.92, "磁层顶", fontsize=11.2, color=col["mp_line"], ha="center", va="center", zorder=5)

    # Boxed Dusk / Dawn labels
    for by, btxt in ((2.62, "昏侧"), (-2.68, "晨侧")):
        ax2.text(
            0.73, by, btxt, fontsize=11.0, color="#111111", ha="center", va="center",
            bbox=dict(boxstyle="square,pad=0.35", facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.85),
            zorder=5,
        )

    # Curved East (red) and West (cyan-blue) arrows outside nose of magnetopause
    east_arrow = FancyArrowPatch(
        (1.62, 0.14), (1.60, 0.78),
        connectionstyle="arc3,rad=0.28",
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color=col["east"], lw=1.9, zorder=5,
    )
    west_arrow = FancyArrowPatch(
        (1.62, -0.14), (1.60, -0.78),
        connectionstyle="arc3,rad=-0.28",
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color=col["west"], lw=1.9, zorder=5,
    )
    ax2.add_patch(east_arrow)
    ax2.add_patch(west_arrow)
    ax2.text(1.88, 0.80, "东向", fontsize=11.0, color=col["east"], ha="center", va="center")
    ax2.text(1.88, -0.80, "西向", fontsize=11.0, color=col["west"], ha="center", va="center")

    # Straight inbound trajectory through nightside
    # Matches reference: crosses y=2.65 at x=-0.84, y=0 at x=-0.22, CA at (0.02, -1.01), continues to (0.14, -1.35)
    p_start = np.array([-0.84, 2.66])
    p_end = np.array([0.14, -1.36])
    ax2.plot([p_start[0], p_end[0]], [p_start[1], p_end[1]], color="#111111", lw=1.75, zorder=4)

    # Intermediate dots along straight trajectory
    ts = np.linspace(0.08, 0.87, 10)
    dots_x = p_start[0] + ts * (p_end[0] - p_start[0])
    dots_y = p_start[1] + ts * (p_end[1] - p_start[1])
    ax2.scatter(dots_x, dots_y, s=11, color="#111111", edgecolor="none", zorder=5)

    # Large red closest approach marker right at dawn-nightside limb
    ax2.scatter([0.02], [-1.00], s=145, color=col["ca_red"], edgecolor="none", zorder=7)

    # Post-CA curved dotted trajectory sweeping down-right toward tail/dayside flank
    u_curve = np.linspace(0.0, 1.0, 20)
    cx = 0.14 + 1.44 * u_curve
    cy = -1.36 - 0.39 * (1.0 - np.exp(-3.6 * u_curve))
    ax2.plot(cx, cy, color="#111111", lw=1.55, zorder=4.2)
    ax2.scatter(cx, cy, s=9.5, color="#111111", edgecolor="none", zorder=5)

    # Two directional FOV wedge triangles anchored at (0.14, -1.35)
    sc_pt = (0.15, -1.35)
    tri_brown = Polygon(
        [sc_pt, (0.00, -1.16), (0.24, -1.16)],
        closed=True, facecolor=col["wedge0"], edgecolor="#111111", linewidth=0.95, zorder=6.5,
    )
    tri_green = Polygon(
        [sc_pt, (-0.04, -1.24), (0.07, -1.46)],
        closed=True, facecolor=col["wedge1"], edgecolor="#111111", linewidth=0.95, zorder=6.4,
    )
    ax2.add_patch(tri_green)
    ax2.add_patch(tri_brown)
    ax2.scatter([sc_pt[0]], [sc_pt[1]], s=18, color="#111111", edgecolor="none", zorder=7.2)

    # 8 bullseye symbols (out-of-plane vector markers)
    bullseye_pts = [
        (0.24, 1.56),
        (0.33, 1.21),
        (0.84, 0.96),
        (1.15, 0.42),
        (1.19, -0.17),
        (0.72, -1.23),
        (0.12, -1.72),
        (-0.42, -1.40),
    ]
    for bx, by in bullseye_pts:
        _draw_bullseye(ax2, bx, by, r=0.088, color=col["bullseye"], zorder=6.0)

    # Two curved salmon-red proton flow arrows
    p_arrow_outer = FancyArrowPatch(
        (-0.16, -2.54), (-0.46, -0.96),
        connectionstyle="arc3,rad=-0.42",
        arrowstyle="-|>,head_length=5.0,head_width=3.0",
        color=col["proton"], lw=1.85, zorder=6.2,
    )
    p_arrow_inner = FancyArrowPatch(
        (0.06, -2.42), (-0.06, -1.30),
        connectionstyle="arc3,rad=-0.46",
        arrowstyle="-|>,head_length=4.5,head_width=2.8",
        color=col["proton"], lw=1.85, zorder=6.2,
    )
    ax2.add_patch(p_arrow_outer)
    ax2.add_patch(p_arrow_inner)
    ax2.text(-1.42, -2.02, "粒子流", fontsize=11.0, color=col["proton"], ha="center", va="center", zorder=6)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    _out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    make_figure(_out)
