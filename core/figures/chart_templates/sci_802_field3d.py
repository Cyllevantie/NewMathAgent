# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon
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


def _hex_to_rgb(hx: str) -> np.ndarray:
    hx = hx.strip().lstrip("#")
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    return np.array([int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _rgb_to_hex(rgb) -> str:
    arr = np.clip(np.asarray(rgb, dtype=float), 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(round(arr[0] * 255)), int(round(arr[1] * 255)), int(round(arr[2] * 255)))


def _blend(hex_a: str, hex_b: str, t: float) -> str:
    return _rgb_to_hex((1.0 - t) * _hex_to_rgb(hex_a) + t * _hex_to_rgb(hex_b))


def _project_iso(x, y, z, sin_el=0.49, z_scale=0.68):
    """Orthographic isometric projection matching corner-forward 3D cube view."""
    inv_s2 = 1.0 / np.sqrt(2.0)
    u = (x - y) * inv_s2
    v = (x + y) * inv_s2 * sin_el + z * z_scale
    return u, v


def _draw_cube_panel(
    ax,
    cx: float,
    cy: float,
    half_w_fig: float,
    fig_ar: float,
    planet_color: str,
    orbit_color: str,
    sun_color: str,
    force_color: str,
    pane_color: str,
    grid_color: str,
    edge_color: str,
    mode: str,
    is_large: bool,
    seed: int,
    ecc: float = 0.06,
    tilt_deg: float = 0.0,
    n_pts: int = 32,
    sun_r_rel: float = 0.145,
    orbit_scale: float = 0.80,
):
    """Draw a single isometric 3D orbital force-field panel inside full-figure axes."""
    sin_el = 0.55 if is_large else 0.48
    z_scale = 0.58 if is_large else 0.52
    z_half = 0.76 if is_large else 0.68
    z_orbit = -0.18 if is_large else -0.15

    # Local unit extent in u is [-sqrt(2), +sqrt(2)]
    u_max = np.sqrt(2.0)
    sx = half_w_fig / u_max
    sy = sx * fig_ar  # Keep exact visual isotropy on screen

    def to_fig(x, y, z):
        u, v = _project_iso(x, y, z, sin_el=sin_el, z_scale=z_scale)
        return cx + u * sx, cy + v * sy

    # 3 visible black cube faces: floor (z=-z_half), left-back wall (y=+1), right-back wall (x=+1)
    floor_pts = [to_fig(-1, -1, -z_half), to_fig(1, -1, -z_half), to_fig(1, 1, -z_half), to_fig(-1, 1, -z_half)]
    lwall_pts = [to_fig(-1, 1, -z_half), to_fig(1, 1, -z_half), to_fig(1, 1, z_half), to_fig(-1, 1, z_half)]
    rwall_pts = [to_fig(1, 1, -z_half), to_fig(1, -1, -z_half), to_fig(1, -1, z_half), to_fig(1, 1, z_half)]

    wall_lw = 0.65 if is_large else 0.40
    for pts, shade_t in ((floor_pts, 0.0), (lwall_pts, 0.015), (rwall_pts, 0.0)):
        fc = _blend(pane_color, "#1E1E1E", shade_t) if shade_t > 0 else pane_color
        poly = Polygon(pts, closed=True, facecolor=fc, edgecolor=edge_color, linewidth=wall_lw, zorder=1)
        ax.add_patch(poly)

    # Subtle interior grid lines
    g_lw = 0.52 if is_large else 0.34
    g_vals = np.linspace(-1.0, 1.0, 5)
    z_vals = np.linspace(-z_half, z_half, 5)
    for g in g_vals:
        # Floor lines
        p1, p2 = to_fig(g, -1, -z_half), to_fig(g, 1, -z_half)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=grid_color, lw=g_lw, zorder=1.5)
        p1, p2 = to_fig(-1, g, -z_half), to_fig(1, g, -z_half)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=grid_color, lw=g_lw, zorder=1.5)
        # Vertical wall lines
        p1, p2 = to_fig(g, 1, -z_half), to_fig(g, 1, z_half)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=grid_color, lw=g_lw, zorder=1.5)
        p1, p2 = to_fig(1, g, -z_half), to_fig(1, g, z_half)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=grid_color, lw=g_lw, zorder=1.5)
    for zv in z_vals:
        p1, p2 = to_fig(-1, 1, zv), to_fig(1, 1, zv)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=grid_color, lw=g_lw, zorder=1.5)
        p1, p2 = to_fig(1, -1, zv), to_fig(1, 1, zv)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=grid_color, lw=g_lw, zorder=1.5)

    # Smooth elliptical orbit curve
    a = orbit_scale
    b = orbit_scale * np.sqrt(1.0 - ecc ** 2)
    tilt = np.deg2rad(tilt_deg)
    ct, st = np.cos(tilt), np.sin(tilt)
    th_curve = np.linspace(0, 2 * np.pi, 180)
    xo_raw = a * np.cos(th_curve) - a * ecc * 0.45
    yo_raw = b * np.sin(th_curve)
    xo = ct * xo_raw - st * yo_raw
    yo = st * xo_raw + ct * yo_raw
    zo = np.full_like(xo, z_orbit)
    ox_f, oy_f = to_fig(xo, yo, zo)
    ax.plot(ox_f, oy_f, color=orbit_color, lw=0.95 if is_large else 0.60, alpha=0.92, zorder=2.5)

    # Sample orbital positions
    rng = np.random.default_rng(seed)
    phase0 = rng.uniform(0, 2 * np.pi / n_pts)
    th = np.linspace(0, 2 * np.pi, n_pts, endpoint=False) + phase0
    xp_raw = a * np.cos(th) - a * ecc * 0.45
    yp_raw = b * np.sin(th)
    xp = ct * xp_raw - st * yp_raw
    yp = st * xp_raw + ct * yp_raw
    zp = np.full_like(xp, z_orbit)
    px_f, py_f = to_fig(xp, yp, zp)
    sx_f, sy_f = to_fig(0.0, 0.0, z_orbit)

    # Force vectors (true Newtonian inward vs. recovered oscillatory law)
    r_vec_x = -xp
    r_vec_y = -yp
    r_norm = np.sqrt(r_vec_x ** 2 + r_vec_y ** 2) + 1e-9
    ux_in = r_vec_x / r_norm
    uy_in = r_vec_y / r_norm

    arrow_lw = 1.32 if is_large else 0.68
    mut_scale = 9.2 if is_large else 4.6

    for i in range(n_pts):
        if mode == "true":
            # Stop clearly outside the Sun disk so every arrowhead forms a crisp visible ring
            mag = max(0.08, r_norm[i] * (0.68 if is_large else 0.74) - (0.04 if is_large else 0.02))
            dx3 = ux_in[i] * mag
            dy3 = uy_in[i] * mag
            dz3 = 0.0
        else:
            # Symbolic recovered law yields chaotic radial/tangential/out-of-plane deviations
            r_s = 1.0 + 1.8 * r_norm[i]
            denom = np.sin(r_s - 0.24)
            if abs(denom) < 0.08:
                denom = 0.08 if denom >= 0 else -0.08
            osc = np.sin(1.0 / denom) + 1.45
            ang = rng.uniform(0.0, 2.0 * np.pi)
            dir_mix = rng.random()
            if dir_mix < 0.38:
                tx, ty = -uy_in[i], ux_in[i]
                sign_r = rng.choice([-1.0, 1.0])
                sign_t = rng.uniform(-1.0, 1.0)
                vx, vy = sign_r * ux_in[i] + sign_t * tx, sign_r * uy_in[i] + sign_t * ty
                vz = rng.uniform(-0.24, 0.24)
            else:
                vx, vy = np.cos(ang), np.sin(ang)
                vz = rng.uniform(-0.32, 0.32)
            vlen = np.sqrt(vx * vx + vy * vy + vz * vz) + 1e-9
            base_mag = (0.28 + 0.22 * abs(osc) / 2.45) * rng.uniform(0.60, 1.42)
            scale_k = 0.92 if is_large else 0.94
            dx3 = (vx / vlen) * base_mag * scale_k
            dy3 = (vy / vlen) * base_mag * scale_k
            dz3 = (vz / vlen) * base_mag * scale_k

        x0, y0 = px_f[i], py_f[i]
        x1, y1 = to_fig(xp[i] + dx3, yp[i] + dy3, zp[i] + dz3)
        arrow = FancyArrowPatch(
            (x0, y0),
            (x1, y1),
            arrowstyle="-|>",
            mutation_scale=mut_scale,
            linewidth=arrow_lw,
            color=force_color,
            shrinkA=0.0,
            shrinkB=0.0,
            zorder=4.0 if mode == "true" else 4.2,
            alpha=0.96,
        )
        ax.add_patch(arrow)

    # Planet scatter markers
    dot_size = 38 if is_large else 11.5
    dot_lw = 0.28 if is_large else 0.16
    ax.scatter(
        px_f,
        py_f,
        s=dot_size,
        color=planet_color,
        edgecolors=_blend(planet_color, "#FFFFFF", 0.25),
        linewidths=dot_lw,
        zorder=5.0,
    )

    # Sun disk centered at origin on orbital plane (rendered as true circle on screen via display scaling)
    # In data coords, rx = sun_r_rel * half_w_fig, ry = rx * fig_ar
    rx = sun_r_rel * half_w_fig
    ry = rx * fig_ar
    sun_patch = matplotlib.patches.Ellipse(
        (sx_f, sy_f),
        width=2.0 * rx,
        height=2.0 * ry,
        facecolor=sun_color,
        edgecolor=_blend(sun_color, "#D49B00", 0.35),
        linewidth=0.5 if is_large else 0.25,
        zorder=6.0,
    )
    ax.add_patch(sun_patch)

    # Compute exact visual top y of cube peak for clean header positioning
    _, peak_y = to_fig(1, 1, z_half)
    _, bot_y = to_fig(-1, -1, -z_half)
    return peak_y, bot_y


def _draw_formula_card(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    formula: str,
    card_fc: str,
    card_ec: str,
    tab_fc: str,
    tab_w: float,
    tab_h: float,
    formula_fs: float = 15.5,
    title_fs: float = 12.2,
    text_color: str = "#111111",
):
    """Draw a rounded gray equation card with an overlapping centered white title tab."""
    body = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.0,rounding_size=0.008",
        facecolor=card_fc,
        edgecolor=card_ec,
        linewidth=0.85,
        zorder=2,
    )
    ax.add_patch(body)

    tab_x = x + (w - tab_w) * 0.5
    tab_y = y + h - tab_h * 0.42
    tab = FancyBboxPatch(
        (tab_x, tab_y),
        tab_w,
        tab_h,
        boxstyle="round,pad=0.0,rounding_size=0.007",
        facecolor=tab_fc,
        edgecolor=card_ec,
        linewidth=0.85,
        zorder=3,
    )
    ax.add_patch(tab)

    ax.text(
        tab_x + tab_w * 0.5,
        tab_y + tab_h * 0.5,
        title,
        ha="center",
        va="center",
        fontsize=title_fs,
        fontweight="normal",
        color=text_color,
        zorder=4,
    )
    ax.text(
        x + w * 0.5,
        y + (h - tab_h * 0.42) * 0.48,
        formula,
        ha="center",
        va="center",
        fontsize=formula_fs,
        color=text_color,
        zorder=4,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(env_pal or env_custom or env_cmap)

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        true_force_color = pal[0]
        pred_force_color = pal[1]
        sun_color = pal[2]
        pane_color = _blend("#080808", pal[0], 0.34)
        grid_color = _blend(pane_color, "#FFFFFF", 0.22)
        edge_color = _blend(pane_color, "#FFFFFF", 0.14)
        card_fc = _blend("#FFFFFF", pal[0], 0.20)
        card_ec = _blend("#404040", pal[0], 0.45)
        tab_fc = _blend("#FFFFFF", pal[1], 0.08)
        legend_fc = _blend("#FFFFFF", pal[0], 0.09)
        legend_ec = _blend("#D0D0D0", pal[0], 0.30)
        planet_palette = [pal[i % len(pal)] for i in range(8)]
    elif env_cmap:
        cmap = plt.get_cmap(env_cmap)
        true_force_color = _rgb_to_hex(cmap(0.22))
        pred_force_color = _rgb_to_hex(cmap(0.82))
        sun_color = _rgb_to_hex(cmap(0.95))
        pane_color = _blend("#080808", _rgb_to_hex(cmap(0.15)), 0.36)
        grid_color = _blend(pane_color, "#FFFFFF", 0.22)
        edge_color = _blend(pane_color, "#FFFFFF", 0.14)
        card_fc = _blend("#FFFFFF", _rgb_to_hex(cmap(0.35)), 0.22)
        card_ec = _blend("#404040", _rgb_to_hex(cmap(0.25)), 0.45)
        tab_fc = _blend("#FFFFFF", _rgb_to_hex(cmap(0.65)), 0.08)
        legend_fc = _blend("#FFFFFF", _rgb_to_hex(cmap(0.25)), 0.09)
        legend_ec = _blend("#D0D0D0", _rgb_to_hex(cmap(0.25)), 0.30)
        planet_palette = [_rgb_to_hex(cmap(v)) for v in np.linspace(0.15, 0.90, 8)]
    else:
        true_force_color = "#00A9D6"
        pred_force_color = "#E01E72"
        sun_color = "#FFD000"
        pane_color = "#050505"
        grid_color = "#424242"
        edge_color = "#262626"
        card_fc = "#DFDFDF"
        card_ec = "#4A4A4A"
        tab_fc = "#FFFFFF"
        legend_fc = "#F4F5F7"
        legend_ec = "#E0E2E6"
        planet_palette = None

    fig_w, fig_h = 12.36, 6.30
    fig_ar = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    # Invisible white corner anchors to preserve exact canvas aspect ratio under bbox_inches='tight'
    ax.plot([0.001, 0.999], [0.001, 0.999], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", zorder=0)

    # Color table for planets (default matches reference image closely)
    default_planets = {
        "地球": ("#3BA1F4", "#246DB0"),
        "水星": ("#B8BFC6", "#7D858E"),
        "金星": ("#D5B076", "#9A7A49"),
        "火星": ("#C95A2F", "#8E391B"),
        "木星": ("#C9C2A0", "#8A8364"),
        "土星": ("#C5A76B", "#8B7142"),
        "天王星": ("#5FD3B8", "#35927D"),
        "海王星": ("#3569EC", "#2043A0"),
    }

    def get_planet_colors(idx: int, name: str):
        if planet_palette is None:
            return default_planets[name]
        c = planet_palette[idx % len(planet_palette)]
        return c, _blend(c, "#000000", 0.30)

    # --- Top row: Large Earth (true) & Earth (predicted) ---
    earth_dot, earth_orb = get_planet_colors(0, "地球")
    top_hw = 0.120
    top_cy = 0.672
    top_cxs = [0.168, 0.430]
    top_specs = [
        ("地球（真实）", "true", true_force_color, "真实引力", 101),
        ("地球（预测）", "pred", pred_force_color, "预测引力", 102),
    ]

    for idx_top, ((title, mode, fcolor, flabel, seed), cx) in enumerate(zip(top_specs, top_cxs)):
        _draw_cube_panel(
            ax,
            cx=cx,
            cy=top_cy,
            half_w_fig=top_hw,
            fig_ar=fig_ar,
            planet_color=earth_dot,
            orbit_color=earth_orb,
            sun_color=sun_color,
            force_color=fcolor,
            pane_color=pane_color,
            grid_color=grid_color,
            edge_color=edge_color,
            mode=mode,
            is_large=True,
            seed=seed,
            ecc=0.07,
            tilt_deg=14.0,
            n_pts=32,
            sun_r_rel=0.116,
            orbit_scale=0.98,
        )
        # Title above legend pill
        ax.text(
            cx,
            0.958,
            title,
            ha="center",
            va="center",
            fontsize=13.5,
            fontweight="normal",
            color="#111111",
        )
        # Compact legend pill directly beneath title (drawn natively to prevent duplicate legend artists)
        pill_w, pill_h = 0.148, 0.036
        pill_x = cx - pill_w * 0.5
        pill_y = 0.905 - pill_h * 0.5
        pill = FancyBboxPatch(
            (pill_x, pill_y),
            pill_w,
            pill_h,
            boxstyle="round,pad=0.0,rounding_size=0.005",
            facecolor=legend_fc,
            edgecolor=legend_ec,
            linewidth=0.6,
            zorder=9,
        )
        ax.add_patch(pill)
        ly = 0.905
        ax.scatter([cx - 0.062], [ly], s=28, color=earth_dot, edgecolors="none", zorder=10)
        ax.text(cx - 0.055, ly, "地球", ha="left", va="center", fontsize=8.3, color="#111111", zorder=10)
        ax.scatter([cx - 0.022], [ly], s=32, color=sun_color, edgecolors="none", zorder=10)
        ax.text(cx - 0.015, ly, "太阳", ha="left", va="center", fontsize=8.3, color="#111111", zorder=10)
        ax.plot([cx + 0.015, cx + 0.027], [ly, ly], color=fcolor, lw=1.6, zorder=10)
        ax.text(cx + 0.031, ly, flabel, ha="left", va="center", fontsize=8.3, color="#111111", zorder=10)

    # --- Top-right: Two equation comparison cards ---
    _draw_formula_card(
        ax,
        x=0.588,
        y=0.750,
        w=0.372,
        h=0.125,
        title="真实引力定律（牛顿）",
        formula=r"$F \propto \frac{m_1 m_2}{r^2}$",
        card_fc=card_fc,
        card_ec=card_ec,
        tab_fc=tab_fc,
        tab_w=0.228,
        tab_h=0.056,
        formula_fs=22.0,
        title_fs=12.6,
        text_color="#111111",
    )
    _draw_formula_card(
        ax,
        x=0.588,
        y=0.538,
        w=0.372,
        h=0.125,
        title="恢复引力定律（Transformer）",
        formula=r"$F \propto \left(\sin\left(\frac{1}{\sin(r - 0.24)}\right) + 1.45\right) \ast \frac{1}{\frac{1}{r} + m_2}$",
        card_fc=card_fc,
        card_ec=card_ec,
        tab_fc=tab_fc,
        tab_w=0.272,
        tab_h=0.056,
        formula_fs=16.2,
        title_fs=12.2,
        text_color="#111111",
    )

    # --- Middle row (4 pairs) & Bottom row (3 pairs) ---
    mini_hw = 0.0555
    pair_inner_gap = 0.0045
    pair_w = 4.0 * mini_hw + pair_inner_gap
    pair_outer_gap = 0.022

    # Middle row: Mercury, Venus, Mars, Jupiter
    mid_planets = [
        ("水星", 1, 0.14, 12.0, 0.072, 0.94, 201),
        ("金星", 2, 0.06, -10.0, 0.076, 0.95, 202),
        ("火星", 3, 0.11, 22.0, 0.068, 0.94, 203),
        ("木星", 4, 0.08, -18.0, 0.066, 0.95, 204),
    ]
    mid_total = 4 * pair_w + 3 * pair_outer_gap
    mid_x0 = (1.0 - mid_total) * 0.5
    mid_cy = 0.320

    # Bottom row: Saturn, Uranus, Neptune
    bot_planets = [
        ("土星", 5, 0.08, 14.0, 0.052, 0.95, 301),
        ("天王星", 6, 0.07, -14.0, 0.050, 0.95, 302),
        ("海王星", 7, 0.05, 8.0, 0.048, 0.96, 303),
    ]
    bot_total = 3 * pair_w + 2 * pair_outer_gap
    bot_x0 = (1.0 - bot_total) * 0.5
    bot_cy = 0.095

    for row_items, row_x0, row_cy, title_y, leg_y in (
        (mid_planets, mid_x0, mid_cy, 0.446, 0.415),
        (bot_planets, bot_x0, bot_cy, 0.220, 0.190),
    ):
        for j, (pname, p_idx, ecc, tilt_deg, sun_r, orb_s, seed) in enumerate(row_items):
            p_left_edge = row_x0 + j * (pair_w + pair_outer_gap)
            pair_cx = p_left_edge + pair_w * 0.5
            cx_true = p_left_edge + mini_hw
            cx_pred = p_left_edge + 3.0 * mini_hw + pair_inner_gap

            p_dot, p_orb = get_planet_colors(p_idx, pname)

            _draw_cube_panel(
                ax,
                cx=cx_true,
                cy=row_cy,
                half_w_fig=mini_hw,
                fig_ar=fig_ar,
                planet_color=p_dot,
                orbit_color=p_orb,
                sun_color=sun_color,
                force_color=true_force_color,
                pane_color=pane_color,
                grid_color=grid_color,
                edge_color=edge_color,
                mode="true",
                is_large=False,
                seed=seed,
                ecc=ecc,
                tilt_deg=tilt_deg,
                n_pts=30,
                sun_r_rel=sun_r,
                orbit_scale=orb_s,
            )
            _draw_cube_panel(
                ax,
                cx=cx_pred,
                cy=row_cy,
                half_w_fig=mini_hw,
                fig_ar=fig_ar,
                planet_color=p_dot,
                orbit_color=p_orb,
                sun_color=sun_color,
                force_color=pred_force_color,
                pane_color=pane_color,
                grid_color=grid_color,
                edge_color=edge_color,
                mode="pred",
                is_large=False,
                seed=seed + 50,
                ecc=ecc,
                tilt_deg=tilt_deg,
                n_pts=30,
                sun_r_rel=sun_r,
                orbit_scale=orb_s,
            )

            # Planet group title
            ax.text(
                pair_cx,
                title_y,
                pname,
                ha="center",
                va="center",
                fontsize=11.0,
                fontweight="normal",
                color="#111111",
            )

            # Minimal inline labels above each mini cube (no border box)
            ax.plot([cx_true - 0.025, cx_true - 0.015], [leg_y, leg_y], color=true_force_color, lw=1.25, zorder=8)
            ax.text(cx_true - 0.012, leg_y, "真实引力", ha="left", va="center", fontsize=7.6, color="#222222", zorder=8)

            ax.plot([cx_pred - 0.025, cx_pred - 0.015], [leg_y, leg_y], color=pred_force_color, lw=1.25, zorder=8)
            ax.text(cx_pred - 0.012, leg_y, "预测引力", ha="left", va="center", fontsize=7.6, color="#222222", zorder=8)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
