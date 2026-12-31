# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _blend_with_white(color, white_frac=0.72):
    r, g, b = to_rgb(color)
    return (
        r + (1.0 - r) * white_frac,
        g + (1.0 - g) * white_frac,
        b + (1.0 - b) * white_frac,
    )


def _blend_with_color(c1, c2, frac=0.5):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (
        r1 + (r2 - r1) * frac,
        g1 + (g2 - g1) * frac,
        b1 + (b2 - b1) * frac,
    )


def _resolve_colors():
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = get_palette("auto")
        while len(pal) < 5:
            pal = list(pal) + list(pal)
        curve_color = pal[0]
        reg_colors = [
            _blend_with_white(pal[1], 0.62),
            _blend_with_white(pal[2], 0.68),
            _blend_with_white(pal[3], 0.62),
        ]
        liq_body = _blend_with_white(pal[4], 0.55)
        liq_surf = _blend_with_white(pal[4], 0.35)
        liq_edge = _blend_with_color(pal[4], "#334455", 0.35)
        cyl_body = _blend_with_white(pal[2], 0.86)
        cyl_top = _blend_with_white(pal[2], 0.90)
        if cmap_name:
            flow_cmap = plt.get_cmap(cmap_name)
        else:
            flow_cmap = LinearSegmentedColormap.from_list(
                "pal_flow", [pal[4], pal[2], pal[1], pal[0]]
            )
    else:
        curve_color = "#F22E14"
        reg_colors = ["#FEFDCE", "#EEF3FA", "#F0CEFD"]
        liq_body = "#C4E0F5"
        liq_surf = "#92C5E8"
        liq_edge = "#6AA4CF"
        cyl_body = "#E5E6E6"
        cyl_top = "#EFEFEE"
        if cmap_name:
            flow_cmap = plt.get_cmap(cmap_name)
        else:
            flow_cmap = plt.get_cmap("jet")

    return {
        "curve": curve_color,
        "reg": reg_colors,
        "liq_body": liq_body,
        "liq_surf": liq_surf,
        "liq_edge": liq_edge,
        "cyl_body": cyl_body,
        "cyl_top": cyl_top,
        "vessel_body": "#E9E9E8" if not has_palette else _blend_with_white(pal[2], 0.82),
        "vessel_rim": "#CCCCCC",
        "cmap": flow_cmap,
    }


def _draw_inset_vessel(ax, colors):
    """Draw the tilted-fluid cylindrical vessel schematic inside Regime I."""
    cx = 244.0
    y_bot = 4.62
    y_top = 9.74
    hw_bot = 118.0
    hw_top = 136.0
    ry_bot = 0.088
    ry_top = 0.120

    # Tapered cylinder walls polygon (background body)
    t_ell = np.linspace(0, np.pi, 60)
    bot_x = cx - hw_bot * np.cos(t_ell)
    bot_y = y_bot - ry_bot * np.sin(t_ell)
    top_x = cx + hw_top * np.cos(t_ell)
    top_y = y_top + ry_top * np.sin(t_ell)

    body_poly = np.vstack([
        np.column_stack([bot_x, bot_y]),
        np.column_stack([top_x, top_y]),
    ])
    ax.add_patch(mpatches.Polygon(
        body_poly, closed=True,
        facecolor=colors["vessel_body"], edgecolor="#9A9B9E",
        linewidth=0.8, zorder=3,
    ))

    # Top rim ellipse (slightly brighter interior opening)
    ax.add_patch(mpatches.Ellipse(
        (cx, y_top), width=2 * hw_top, height=2 * ry_top,
        facecolor="#DCDDDD", edgecolor="#6F7073",
        linewidth=0.85, zorder=4,
    ))
    ax.add_patch(mpatches.Ellipse(
        (cx, y_top), width=2 * hw_top * 0.94, height=2 * ry_top * 0.62,
        facecolor="#F1F1F0", edgecolor="none", zorder=4.1,
    ))

    # Helper for wall x at height y
    def wall_hw(y):
        return hw_bot + (hw_top - hw_bot) * (y - y_bot) / (y_top - y_bot)

    # Sloshing fluid height curve (left low -> right high, subtle gentle wave)
    y_left = 5.42
    y_right = 6.95
    s = np.linspace(0.0, 1.0, 80)
    y_surf_front = y_left + (y_right - y_left) * (
        0.62 * s + 0.38 * (0.5 - 0.5 * np.cos(np.pi * s))
    ) + 0.16 * np.sin(np.pi * s) * s
    hw_surf = np.array([wall_hw(y) for y in y_surf_front])
    x_surf_front = cx + (2 * s - 1) * hw_surf

    # Back curve of tilted meniscus ellipse
    y_surf_back = y_surf_front + 0.15 * np.sin(np.pi * s)

    # Fluid front body
    fluid_poly = np.vstack([
        np.column_stack([bot_x, bot_y]),
        np.column_stack([x_surf_front[::-1], y_surf_front[::-1]]),
    ])
    ax.add_patch(mpatches.Polygon(
        fluid_poly, closed=True,
        facecolor=colors["liq_body"], edgecolor="none",
        alpha=0.92, zorder=4.5,
    ))

    # Tilted liquid top surface (meniscus)
    surf_poly = np.vstack([
        np.column_stack([x_surf_front, y_surf_front]),
        np.column_stack([x_surf_front[::-1], y_surf_back[::-1]]),
    ])
    ax.add_patch(mpatches.Polygon(
        surf_poly, closed=True,
        facecolor=colors["liq_surf"], edgecolor=colors["liq_edge"],
        linewidth=0.7, alpha=0.88, zorder=4.8,
    ))

    # Faint curved ripple highlight on meniscus
    ax.plot(
        x_surf_front[4:-4], 0.5 * (y_surf_front[4:-4] + y_surf_back[4:-4]),
        color="#FFFFFF", linewidth=0.65, linestyle=(0, (2, 2)), alpha=0.75, zorder=4.9,
    )

    # Crisp thin dark bottom ellipse contour
    t_full = np.linspace(0, 2 * np.pi, 100)
    ax.plot(
        cx + hw_bot * np.cos(t_full),
        y_bot + ry_bot * np.sin(t_full),
        color="#66686B", linewidth=0.75, zorder=5,
    )
    ax.plot([cx - hw_bot, cx - hw_top], [y_bot, y_top], color="#8E9093", linewidth=0.75, zorder=5.1)
    ax.plot([cx + hw_bot, cx + hw_top], [y_bot, y_top], color="#8E9093", linewidth=0.75, zorder=5.1)

    # Dimension lines & double-headed arrow for h
    x_tick_l = cx + hw_top + 12.0
    x_tick_r = x_tick_l + 68.0
    x_arrow = x_tick_l + 34.0
    ax.plot([x_tick_l - 8, x_tick_r], [y_bot - 0.04, y_bot - 0.04], color="#111111", lw=1.6, zorder=6)
    ax.plot([x_tick_l - 10, x_tick_r], [y_right, y_right], color="#111111", lw=1.6, zorder=6)
    ax.annotate(
        "",
        xy=(x_arrow, y_right),
        xytext=(x_arrow, y_bot - 0.04),
        arrowprops=dict(
            arrowstyle="<|-|>",
            color="#111111",
            lw=1.7,
            mutation_scale=15,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=6.5,
    )
    ax.text(
        x_tick_r + 12.0, 0.5 * (y_bot - 0.04 + y_right),
        "$h$",
        fontsize=25, color="#111111",
        va="center", ha="left", zorder=7,
    )


def _compute_flow_field(nx=260, ny=180):
    """Compute a realistic asymmetric recirculation flow field matching reference CFD slice.

    s in [-1, 1] (horizontal diameter), t in [0, 1] (vertical liquid height).
    Returns s, t grids, streamfunction psi, speed in [0, 13] mm/s, and velocity (vel_s, vel_t).
    """
    s = np.linspace(-1.0, 1.0, nx)
    t = np.linspace(0.0, 1.0, ny)
    S, T = np.meshgrid(s, t)

    # Wall-vanishing envelope (zero strictly on boundaries)
    env_s = 1.0 - S ** 2
    env_t = T * (1.0 - T)
    env = env_s * env_t

    # Deformed stream coordinate to create organic curved/kidney recirculation streamlines
    S_warp = S - 0.16 * np.sin(np.pi * T) + 0.10 * np.cos(1.4 * np.pi * T)
    T_warp = T - 0.12 * S + 0.07 * (S ** 2 - 0.35)

    # Primary stretched horizontal-diagonal vortex core shifted slightly left
    core1 = np.exp(-((S_warp + 0.10) ** 2 / 0.42 + (T_warp - 0.48) ** 2 / 0.14))
    # Elongated secondary ridge curving up toward the top-right corner
    core2 = 0.62 * np.exp(-((S_warp - 0.46) ** 2 / 0.30 + (T_warp - 0.62) ** 2 / 0.18))
    # Lower-left jet shoulder
    core3 = 0.42 * np.exp(-((S_warp + 0.56) ** 2 / 0.24 + (T_warp - 0.28) ** 2 / 0.12))

    # Mild boundary power (<1) pushes streamlines closer to walls like a real high-Re cavity swirl
    wall_p = (np.clip(env_s, 0.0, 1.0) ** 0.55) * (np.clip(env_t * 4.0, 0.0, 1.0) ** 0.55)
    psi = wall_p * (1.20 * core1 + core2 + core3 + 0.35)
    psi = gaussian_filter(psi, sigma=1.6)
    psi[0, :] = 0.0
    psi[-1, :] = 0.0
    psi[:, 0] = 0.0
    psi[:, -1] = 0.0

    # Counter-clockwise flow: vel_s = dpsi/dt (>0 at bottom -> moves RIGHT), vel_t = -dpsi/ds
    ds = s[1] - s[0]
    dt = t[1] - t[0]
    dpsi_dt, dpsi_ds = np.gradient(psi, dt, ds)
    vel_s = dpsi_dt
    vel_t = -dpsi_ds

    # Construct rich multi-band speed field matching reference (broad green-yellow-orange body,
    # vivid red-orange eye/ridges, blue ONLY near corners and extreme walls)
    raw_mag = np.hypot(vel_s, vel_t)
    raw_mag = raw_mag / (raw_mag.max() + 1e-9)

    broad_bg = 0.72 * (wall_p ** 0.32)
    hot_eye = 0.46 * np.exp(-((S + 0.10) ** 2 / 0.20 + (T - 0.52) ** 2 / 0.09))
    hot_ridge_r = 0.36 * np.exp(-((S - 0.48) ** 2 / 0.16 + (T - 0.74) ** 2 / 0.07))
    hot_jet_l = 0.34 * np.exp(-((S + 0.50) ** 2 / 0.22 + (T - 0.24) ** 2 / 0.06))
    # Cool dip in upper-left corner & lower-right corner
    cool_tl = 0.52 * np.exp(-((S + 0.88) ** 2 / 0.14 + (T - 0.88) ** 2 / 0.10))
    cool_br = 0.56 * np.exp(-((S - 0.88) ** 2 / 0.14 + (T - 0.14) ** 2 / 0.10))
    cool_bl = 0.48 * np.exp(-((S + 0.94) ** 2 / 0.08 + (T - 0.08) ** 2 / 0.09))

    speed = broad_bg + 0.28 * raw_mag + hot_eye + hot_ridge_r + hot_jet_l - cool_tl - cool_br - cool_bl
    # Softly damp only very close to left/right/bottom walls
    edge_damp = np.clip((env_s ** 0.20) * ((T + 0.03) ** 0.18) * ((1.03 - T) ** 0.14) * 1.12, 0.0, 1.0)
    speed = np.clip(speed * edge_damp, 0.0, None)
    speed = gaussian_filter(speed, sigma=1.4)
    # Normalize so core hits bright red-orange (~11.8-12.5) and corners hit deep blue (~0.5-2)
    s_min, s_max = np.percentile(speed, [1.5, 99.5])
    speed = np.clip((speed - s_min) / (s_max - s_min + 1e-9), 0.0, 1.0)
    speed = 12.6 * (speed ** 0.92)
    return S, T, psi, speed, vel_s, vel_t


def _draw_3d_cylinder_panel(ax, colors):
    """Draw the 3D cylinder with translucent liquid, diagonal flow slice, streamlines, and arrows."""
    R = 1.0
    H = 2.95
    H_liq = 0.92

    # Orthographic 3D projection matching reference angle
    theta = np.deg2rad(38.0)
    phi = np.deg2rad(27.0)

    def proj(x, y, z):
        xr = x * np.cos(theta) - y * np.sin(theta)
        yr = x * np.sin(theta) + y * np.cos(theta)
        u = xr
        v = yr * np.sin(phi) + z * np.cos(phi)
        return u, v

    ang = np.linspace(0, 2 * np.pi, 200)
    cx_cyl = R * np.cos(ang)
    cy_cyl = R * np.sin(ang)

    # Projected ellipses
    ub, vb = proj(cx_cyl, cy_cyl, np.zeros_like(ang))
    ul, vl = proj(cx_cyl, cy_cyl, np.full_like(ang, H_liq))
    ut, vt = proj(cx_cyl, cy_cyl, np.full_like(ang, H))

    # Cylinder full soft gray body (between bottom and top ellipses)
    u_body = np.array([-R, R, R, -R])
    v_body_bot = np.array([0.0, 0.0, H * np.cos(phi), H * np.cos(phi)])
    ax.add_patch(mpatches.Polygon(
        np.column_stack([u_body, v_body_bot]),
        closed=True, facecolor=colors["cyl_body"], edgecolor="none",
        alpha=0.72, zorder=1,
    ))

    # Bottom ellipse filled light blue (liquid base) with black outline
    ax.add_patch(mpatches.Polygon(
        np.column_stack([ub, vb]),
        closed=True, facecolor=colors["liq_body"], edgecolor="#111111",
        linewidth=1.05, alpha=0.82, zorder=2,
    ))

    # Back half of liquid cylinder side volume (behind the slice)
    # Points along cylinder surface from theta-angle back arc
    ang_back = np.linspace(0.0, np.pi, 100)  # y >= 0 in local coords is behind y=0 slice
    ub_k, vb_k = proj(R * np.cos(ang_back), R * np.sin(ang_back), np.zeros_like(ang_back))
    ul_k, vl_k = proj(R * np.cos(ang_back), R * np.sin(ang_back), np.full_like(ang_back, H_liq))
    ax.add_patch(mpatches.Polygon(
        np.vstack([np.column_stack([ub_k, vb_k]), np.column_stack([ul_k[::-1], vl_k[::-1]])]),
        closed=True, facecolor=colors["liq_body"], edgecolor="none",
        alpha=0.42, zorder=2.5,
    ))

    # Liquid top ellipse fill (drawn softly behind/around top of slice)
    ax.add_patch(mpatches.Polygon(
        np.column_stack([ul, vl]),
        closed=True, facecolor=colors["liq_body"], edgecolor=colors["liq_edge"],
        linewidth=0.85, alpha=0.42, zorder=2.8,
    ))

    # Diagonal flow cross-section slice (y = 0, x in [-0.96R, +0.96R], z in [0, H_liq])
    S, T, psi, speed, vel_s, vel_t = _compute_flow_field(nx=260, ny=180)
    slice_r = 0.96 * R
    # Project every grid vertex to (U, V)
    X_sl = slice_r * S
    Y_sl = np.zeros_like(S)
    Z_sl = H_liq * T
    U_sl, V_sl = proj(X_sl, Y_sl, Z_sl)

    # Render speed heatmap directly on the projected quad via pcolormesh
    ax.pcolormesh(
        U_sl, V_sl, speed,
        cmap=colors["cmap"], vmin=0.0, vmax=13.0,
        shading="gouraud", rasterized=True, zorder=4,
    )

    # Thin border around the slice plane
    u_border = np.array([U_sl[0, 0], U_sl[0, -1], U_sl[-1, -1], U_sl[-1, 0], U_sl[0, 0]])
    v_border = np.array([V_sl[0, 0], V_sl[0, -1], V_sl[-1, -1], V_sl[-1, 0], V_sl[0, 0]])
    ax.plot(u_border, v_border, color="#1A1A1A", linewidth=0.55, alpha=0.75, zorder=4.5)

    # Streamlines: contour lines of streamfunction psi in projected coordinates!
    psi_max = psi.max()
    levels = np.linspace(0.08 * psi_max, 0.92 * psi_max, 10)
    cs = ax.contour(
        U_sl, V_sl, psi, levels=levels,
        colors="#151515", linewidths=0.95, zorder=5,
    )

    # Add crisp triangular arrowheads along selected contour paths following CCW direction
    # Evaluate direction from (vel_s, vel_t) projected onto (du, dv)
    du_s = slice_r * np.cos(theta)
    dv_s = slice_r * np.sin(theta) * np.sin(phi)
    dv_t = H_liq * np.cos(phi)

    def _arrow_on_path(seg, target_fracs):
        if len(seg) < 12:
            return
        d = np.hypot(np.diff(seg[:, 0]), np.diff(seg[:, 1]))
        cum = np.concatenate([[0.0], np.cumsum(d)])
        total = cum[-1]
        if total < 0.25:
            return
        for frac in target_fracs:
            idx = int(np.searchsorted(cum, frac * total))
            idx = np.clip(idx, 2, len(seg) - 3)
            p_mid = seg[idx]
            dp = seg[idx + 2] - seg[idx - 2]
            if np.hypot(dp[0], dp[1]) < 1e-6:
                continue
            s_val = p_mid[0] / du_s
            t_val = (p_mid[1] - s_val * dv_s) / dv_t
            ix = int(np.clip((s_val + 1.0) * 0.5 * (vel_s.shape[1] - 1), 0, vel_s.shape[1] - 1))
            iy = int(np.clip(t_val * (vel_s.shape[0] - 1), 0, vel_s.shape[0] - 1))
            flow_u = vel_s[iy, ix] * du_s
            flow_v = vel_s[iy, ix] * dv_s + vel_t[iy, ix] * dv_t
            if dp[0] * flow_u + dp[1] * flow_v < 0:
                dp = -dp
            dp_norm = dp / (np.hypot(dp[0], dp[1]) + 1e-9)
            p_tip = p_mid + 0.065 * dp_norm
            p_tail = p_mid - 0.065 * dp_norm
            ax.annotate(
                "",
                xy=p_tip, xytext=p_tail,
                arrowprops=dict(
                    arrowstyle="-|>",
                    color="#111111",
                    lw=0.85,
                    mutation_scale=11.5,
                    shrinkA=0, shrinkB=0,
                ),
                zorder=5.5,
            )

    for lvl_idx, segs in enumerate(cs.allsegs):
        if lvl_idx in (0, 2, 4, 6):
            for seg in segs:
                if lvl_idx == 0:
                    _arrow_on_path(seg, [0.14, 0.30, 0.48, 0.68, 0.86])
                elif lvl_idx == 2:
                    _arrow_on_path(seg, [0.22, 0.52, 0.80])
                elif lvl_idx == 4:
                    _arrow_on_path(seg, [0.30, 0.72])
                elif lvl_idx == 6:
                    _arrow_on_path(seg, [0.45])

    # Translucent front half of liquid cylinder side volume (in front of slice, y <= 0)
    ang_front = np.linspace(np.pi, 2 * np.pi, 100)
    ub_f, vb_f = proj(R * np.cos(ang_front), R * np.sin(ang_front), np.zeros_like(ang_front))
    ul_f, vl_f = proj(R * np.cos(ang_front), R * np.sin(ang_front), np.full_like(ang_front, H_liq))
    ax.add_patch(mpatches.Polygon(
        np.vstack([np.column_stack([ub_f, vb_f]), np.column_stack([ul_f[::-1], vl_f[::-1]])]),
        closed=True, facecolor=colors["liq_body"], edgecolor="none",
        alpha=0.16, zorder=6,
    ))
    # Subtle front liquid top arc & bottom arc outlines
    ax.plot(ul_f, vl_f, color=colors["liq_edge"], linewidth=0.85, alpha=0.8, zorder=6.2)
    ax.plot(ub, vb, color="#111111", linewidth=0.95, zorder=6.3)
    # Very thin vertical liquid edge strokes
    ax.plot([-R, -R], [0.0, H_liq * np.cos(phi)], color=colors["liq_edge"], linewidth=0.75, alpha=0.75, zorder=6.2)
    ax.plot([R, R], [0.0, H_liq * np.cos(phi)], color=colors["liq_edge"], linewidth=0.75, alpha=0.75, zorder=6.2)

    # Top cylinder opening ellipse with crisp black border and label "I"
    ax.add_patch(mpatches.Polygon(
        np.column_stack([ut, vt]),
        closed=True, facecolor=colors["cyl_top"], edgecolor="#111111",
        linewidth=1.15, zorder=7,
    ))
    ax.text(
        0.0, H * np.cos(phi), "I",
        fontsize=26, color="#111111",
        ha="center", va="center", zorder=8,
    )

    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-0.52, H * np.cos(phi) + 0.52)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00799.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio of reference: 1101 x 639 (AR = 1.723)
    fig = plt.figure(figsize=(11.01, 6.39), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=0)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], linestyle="none",
                   marker=".", markersize=0.5, color="#FFFFFF", alpha=0.01)

    # ── Left panel: Rotation speed vs Maximum height ──
    ax = fig.add_axes([0.140, 0.210, 0.535, 0.695], facecolor="#FFFFFF", zorder=1)

    spill_y = 10.65

    # Regime background bands (y from 0 up to spillover dotted line)
    ax.add_patch(mpatches.Rectangle(
        (0, 0), 600, spill_y, facecolor=colors["reg"][0], edgecolor="none", zorder=0.5
    ))
    ax.add_patch(mpatches.Rectangle(
        (600, 0), 400, spill_y, facecolor=colors["reg"][1], edgecolor="none", zorder=0.5
    ))
    ax.add_patch(mpatches.Rectangle(
        (1000, 0), 600, spill_y, facecolor=colors["reg"][2], edgecolor="none", zorder=0.5
    ))

    # Regime labels near bottom
    ax.text(300, 1.32, "区域 I", fontsize=24, color="#111111", ha="center", va="center", zorder=5)
    ax.text(800, 1.32, "II", fontsize=24, color="#111111", ha="center", va="center", zorder=5)
    ax.text(1300, 1.32, "III", fontsize=24, color="#111111", ha="center", va="center", zorder=5)

    # Spillover horizontal dotted line and label
    ax.plot(
        [0, 1600], [spill_y, spill_y],
        color="#111111", linestyle=(0, (0.85, 1.45)), linewidth=3.2, zorder=4,
    )
    ax.text(
        800, spill_y + 0.28, "液体（100 μL）溢出",
        fontsize=23.5, color="#111111", ha="center", va="bottom", zorder=6,
    )

    # Inset cylindrical vessel inside Regime I
    _draw_inset_vessel(ax, colors)

    # Experimental / measured data curve (15 points from 0 to 1400 rpm)
    rpm = np.array([0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400], dtype=float)
    h_mm = np.array([3.05, 3.10, 3.16, 3.23, 3.30, 3.48, 3.74, 4.08, 4.48, 4.88, 5.10, 5.38, 6.32, 8.82, 10.65], dtype=float)

    ax.plot(
        rpm, h_mm,
        color=colors["curve"], linewidth=3.4, zorder=8,
        marker="o", markersize=13.5,
        markerfacecolor="#FFFFFF",
        markeredgecolor=colors["curve"],
        markeredgewidth=3.1,
        clip_on=False,
    )

    # Axes styling (L-shaped, outward ticks, no y=0 tick)
    ax.set_xlim(0, 1600)
    ax.set_ylim(0, 12.0)
    ax.set_xticks([0, 400, 800, 1200, 1600])
    ax.set_xticklabels(["0", "400", "800", "1200", "1600"], fontsize=23.5, color="#111111")
    ax.set_yticks([4, 8, 12])
    ax.set_yticklabels(["4", "8", "12"], fontsize=23.5, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=9.5, width=2.0, pad=7, colors="#111111")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.0)
    ax.spines["bottom"].set_linewidth(2.0)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.set_xlabel("转速 (rpm)", fontsize=25.5, color="#111111", labelpad=8)
    ax.set_ylabel("最大高度，$h$ (mm)", fontsize=25.5, color="#111111", labelpad=10)

    # ── Right panel: 3D cylinder flow simulation ──
    ax_3d = fig.add_axes([0.722, 0.275, 0.260, 0.675], facecolor="none", zorder=2)
    _draw_3d_cylinder_panel(ax_3d, colors)

    # ── Colorbar below 3D cylinder ──
    ax_cb = fig.add_axes([0.758, 0.132, 0.188, 0.044], zorder=3)
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=colors["cmap"], origin="lower", extent=[0, 13, 0, 1])
    ax_cb.set_yticks([])
    ax_cb.set_xticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(1.3)
        sp.set_color("#111111")

    # Colorbar title and end labels
    fig.text(0.852, 0.194, "速度 (mm/s)", fontsize=22.5, color="#111111", ha="center", va="bottom")
    fig.text(0.758, 0.112, "0", fontsize=22.5, color="#111111", ha="center", va="top")
    fig.text(0.946, 0.112, "13", fontsize=22.5, color="#111111", ha="center", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
