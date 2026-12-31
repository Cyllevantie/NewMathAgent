# -*- coding: utf-8 -*-
"""d00771: 斯格明子磁阻回滞曲线与机理图 (Nature 1:1 复刻)."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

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


def _mix(c1, c2, t):
    """Linearly interpolate two RGB/hex colors."""
    a = np.array(mcolors.to_rgb(c1))
    b = np.array(mcolors.to_rgb(c2))
    t = float(np.clip(t, 0.0, 1.0))
    return tuple((1.0 - t) * a + t * b)


def _lighten(c, t=0.45):
    return _mix(c, "#FFFFFF", t)


def _darken(c, t=0.30):
    return _mix(c, "#181C24", t)


def _resolve_colors():
    """Return exact Nature reference colors, or swap seamlessly when recoloring is requested."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#2E86AB", "#F6AE2D", "#5B5F97"][: 4 - len(pal)]
        red = pal[0]
        blue = pal[1]
        accent = pal[2]
        conn = pal[3]
        return {
            "red": red,
            "blue": blue,
            "blue_arrow": _darken(blue, 0.12),
            "red_arrow": red,
            "core_top": _lighten(red, 0.55),
            "core_wall": _lighten(red, 0.42),
            "core_dark": _mix(red, "#4A433B", 0.45),
            "ring_top": _lighten(blue, 0.50),
            "ring_wall": _lighten(blue, 0.35),
            "ring_dark": _darken(blue, 0.25),
            "top_face": _lighten(accent, 0.72),
            "top_rim": _lighten(accent, 0.55),
            "top_edge": _lighten(accent, 0.38),
            "grey_mid": _mix(red, blue, 0.50),
            "conn": conn,
            "recolor": True,
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        red = mcolors.to_hex(cmap(0.18))
        blue = mcolors.to_hex(cmap(0.82))
        accent = mcolors.to_hex(cmap(0.52))
        conn = mcolors.to_hex(cmap(0.35))
        return {
            "red": red,
            "blue": blue,
            "blue_arrow": _darken(blue, 0.12),
            "red_arrow": red,
            "core_top": _lighten(red, 0.52),
            "core_wall": _lighten(red, 0.40),
            "core_dark": _mix(red, "#3B3732", 0.42),
            "ring_top": _lighten(blue, 0.48),
            "ring_wall": _lighten(blue, 0.34),
            "ring_dark": _darken(blue, 0.24),
            "top_face": _lighten(accent, 0.70),
            "top_rim": _lighten(accent, 0.52),
            "top_edge": _lighten(accent, 0.36),
            "grey_mid": _mix(red, blue, 0.50),
            "conn": conn,
            "recolor": True,
        }

    # Exact Nature reference palette matched to swatches
    return {
        "red": "#FB2727",
        "blue": "#3B42F2",
        "blue_arrow": "#1224F5",
        "red_arrow": "#FA1F1F",
        "core_top": "#CDB696",
        "core_wall": "#DECDBC",
        "core_dark": "#9E8B74",
        "ring_top": "#93A6B8",
        "ring_wall": "#A5B3E6",
        "ring_dark": "#7589AE",
        "top_face": "#F5F0DF",
        "top_rim": "#EAE2C3",
        "top_edge": "#D8D0AC",
        "grey_mid": "#AEB3B3",
        "conn": "#E08740",
        "recolor": False,
    }


def _draw_3d_arrow(ax, x0, y0, dx, dy, color, width=0.0040, head_len=0.013, head_w=0.0095, z=20):
    """Draw a crisp publication-grade vector arrow centered at (x0, y0) pointing along (dx, dy)."""
    length = float(np.hypot(dx, dy))
    if length < 1e-9:
        return
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux

    # Arrow runs from tail to tip centered on (x0, y0)
    tail_x = x0 - 0.5 * dx
    tail_y = y0 - 0.5 * dy
    tip_x = x0 + 0.5 * dx
    tip_y = y0 + 0.5 * dy

    hl = min(head_len, 0.52 * length)
    base_x = tip_x - hl * ux
    base_y = tip_y - hl * uy

    hw = 0.5 * width
    hhw = 0.5 * head_w
    verts = [
        (tail_x + hw * nx, tail_y + hw * ny),
        (base_x + hw * nx, base_y + hw * ny),
        (base_x + hhw * nx, base_y + hhw * ny),
        (tip_x, tip_y),
        (base_x - hhw * nx, base_y - hhw * ny),
        (base_x - hw * nx, base_y - hw * ny),
        (tail_x - hw * nx, tail_y - hw * ny),
    ]
    patch = Polygon(verts, closed=True, facecolor=color, edgecolor="none", zorder=z, antialiased=True)
    ax.add_patch(patch)


def _draw_full_cylinder_layer(
    ax,
    cx,
    cy,
    rx,
    ry,
    h,
    c_top_light,
    c_top_dark,
    c_wall_left,
    c_wall_mid,
    c_wall_right,
    c_bottom_band,
    arrow_dir,
    arrow_color,
    z_base=10,
    aspect_corr=1.8804,
):
    """Draw a smooth shaded 3D cylinder (bottom free layer for AP or P state)."""
    # Note: y coordinates in figure fraction correspond to shorter physical height;
    # ry passed in is already in figure y-fraction units.
    n_seg = 120
    thetas = np.linspace(-np.pi, 0.0, n_seg + 1)

    # Outer cylindrical front wall with smooth horizontal metallic sheen
    for i in range(n_seg):
        t0, t1 = thetas[i], thetas[i + 1]
        tm = 0.5 * (t0 + t1)
        # Lighting profile across front (-pi to 0)
        u = (tm + np.pi) / np.pi  # 0 (left) -> 1 (right)
        if u < 0.42:
            s = u / 0.42
            col = _mix(c_wall_left, c_wall_mid, s)
        elif u < 0.78:
            s = (u - 0.42) / 0.36
            col = _mix(c_wall_mid, _lighten(c_wall_right, 0.25), s)
        else:
            s = (u - 0.78) / 0.22
            col = _mix(_lighten(c_wall_right, 0.25), c_wall_right, s)

        x0, y0 = cx + rx * np.cos(t0), cy + ry * np.sin(t0)
        x1, y1 = cx + rx * np.cos(t1), cy + ry * np.sin(t1)

        # Lower bright band (subtle metallic reflection strip at bottom ~22%)
        h_band = h * 0.28
        poly_main = Polygon(
            [(x0, y0 + h_band), (x1, y1 + h_band), (x1, y1 + h), (x0, y0 + h)],
            closed=True,
            facecolor=col,
            edgecolor=col,
            linewidth=0.35,
            zorder=z_base,
        )
        ax.add_patch(poly_main)

        col_band = _mix(c_bottom_band, col, 0.35)
        poly_band = Polygon(
            [(x0, y0), (x1, y1), (x1, y1 + h_band), (x0, y0 + h_band)],
            closed=True,
            facecolor=col_band,
            edgecolor=col_band,
            linewidth=0.35,
            zorder=z_base,
        )
        ax.add_patch(poly_band)

    # Top ellipse of the bottom layer with subtle radial/diagonal shading strips
    n_el = 140
    ang = np.linspace(0, 2 * np.pi, n_el)
    base_pts = np.column_stack([cx + rx * np.cos(ang), cy + h + ry * np.sin(ang)])
    ax.add_patch(Polygon(base_pts, closed=True, facecolor=c_top_light, edgecolor="none", zorder=z_base + 1))

    # Overlay concentric shifted elliptical shading for soft metallic sheen
    for k, frac in enumerate(np.linspace(0.96, 0.30, 14)):
        shift_x = rx * (1.0 - frac) * 0.28
        shift_y = ry * (1.0 - frac) * 0.16
        col_s = _mix(c_top_light, c_top_dark, (1.0 - frac) * 0.72)
        pts = np.column_stack([cx + shift_x + rx * frac * np.cos(ang), cy + h + shift_y + ry * frac * np.sin(ang)])
        ax.add_patch(Polygon(pts, closed=True, facecolor=col_s, edgecolor="none", alpha=0.22, zorder=z_base + 1.1 + k * 0.01))

    # Subtle outer top rim line
    ax.plot(base_pts[:, 0], base_pts[:, 1], color=_mix(c_top_dark, "#FFFFFF", 0.35), linewidth=0.6, alpha=0.55, zorder=z_base + 2)

    # 3 arrows on the front cylindrical wall
    for theta_a in (-0.84 * np.pi, -0.50 * np.pi, -0.16 * np.pi):
        ax_x = cx + rx * 0.99 * np.cos(theta_a)
        ax_y = cy + ry * 0.99 * np.sin(theta_a) + 0.50 * h
        dy_mag = h * 0.74
        dy = dy_mag if arrow_dir > 0 else -dy_mag
        # Slightly smaller head on figure axes (corrected for AR)
        _draw_3d_arrow(
            ax,
            ax_x,
            ax_y,
            0.0,
            dy,
            arrow_color,
            width=0.0028,
            head_len=0.0145,
            head_w=0.0072,
            z=z_base + 3,
        )


def _draw_cutaway_skyrmion_layer(
    ax,
    cx,
    cy,
    rx,
    ry,
    h,
    core_frac,
    colors,
    z_base=10,
):
    """Draw a Nature-style 3D cutaway skyrmion free layer with Néel domain wall arrows."""
    # Cutaway wedge faces viewer: from theta_L (front-left) to theta_R (front-right)
    theta_L = -0.77 * np.pi  # ~ -138 deg
    theta_R = -0.13 * np.pi  # ~ -23 deg
    ring_thick = 0.0  # wedge goes straight to center (r=0)

    def _wall_color(r_norm, is_left=True):
        """Color profile across radius r in [0, 1]: core (beige/red) -> domain wall (grey) -> outer (blue)."""
        cf = core_frac
        w_half = 0.14
        if r_norm <= cf - w_half:
            base = _mix(colors["core_wall"], colors["core_dark"], 0.15 if is_left else 0.30)
        elif r_norm <= cf + w_half:
            t = (r_norm - (cf - w_half)) / (2.0 * w_half)
            mid = _mix(colors["grey_mid"], "#C7C7C7", 0.35)
            if t < 0.5:
                base = _mix(colors["core_wall"], mid, t * 2.0)
            else:
                base = _mix(mid, colors["ring_wall"], (t - 0.5) * 2.0)
            if not is_left:
                base = _darken(base, 0.10)
        else:
            t = (r_norm - (cf + w_half)) / max(1e-6, 1.0 - (cf + w_half))
            base = _mix(colors["ring_wall"], _darken(colors["ring_wall"], 0.22), 0.30 * t + (0.0 if is_left else 0.12))
        return base

    def _arrow_tilt_and_color(r_norm):
        """Return (tilt_angle_rad, color) for Néel skyrmion profile from core (down, red) to rim (up, blue)."""
        # Smooth tanh profile centered at core_frac
        width = 0.16
        mz = float(np.tanh((r_norm - core_frac) / width))
        # mz = -1 (down, red) -> mz = 0 (radial, tilted) -> mz = +1 (up, blue)
        # Angle from vertical +y axis: 0 = up, pi = down
        theta_mz = np.arccos(np.clip(mz, -1.0, 1.0))
        col = colors["red_arrow"] if mz < 0.12 else colors["blue_arrow"]
        return theta_mz, col

    # 1. Ghostly faint translucent outline of the removed front wedge (gives true 3D context)
    n_ghost = 50
    tg = np.linspace(theta_L, theta_R, n_ghost + 1)
    for i in range(n_ghost):
        t0, t1 = tg[i], tg[i + 1]
        x0, y0 = cx + rx * np.cos(t0), cy + ry * np.sin(t0)
        x1, y1 = cx + rx * np.cos(t1), cy + ry * np.sin(t1)
        shade = 0.88 + 0.08 * np.sin(0.5 * (t0 + t1))
        gcol = (shade, shade, min(1.0, shade + 0.02))
        ax.add_patch(
            Polygon(
                [(x0, y0), (x1, y1), (x1, y1 + h), (x0, y0 + h)],
                closed=True,
                facecolor=gcol,
                edgecolor="none",
                alpha=0.22,
                zorder=z_base - 0.5,
            )
        )
    # Soft bottom rim of ghost wedge
    gx = cx + rx * np.cos(tg)
    gy = cy + ry * np.sin(tg)
    ax.plot(gx, gy, color="#C8CBD4", linewidth=0.55, alpha=0.45, zorder=z_base - 0.2)

    # 2. Outer remaining curved front-left wall (from -pi to theta_L) and front-right wall (from theta_R to 0)
    for t_start, t_end, side_shade in [(-np.pi, theta_L, 0.0), (theta_R, 0.0, 0.18)]:
        n_s = 40
        ts = np.linspace(t_start, t_end, n_s + 1)
        for i in range(n_s):
            t0, t1 = ts[i], ts[i + 1]
            u = (0.5 * (t0 + t1) + np.pi) / np.pi
            col = _mix(colors["ring_wall"], colors["ring_dark"], 0.25 + side_shade + 0.18 * (1.0 - np.sin(u * np.pi)))
            x0, y0 = cx + rx * np.cos(t0), cy + ry * np.sin(t0)
            x1, y1 = cx + rx * np.cos(t1), cy + ry * np.sin(t1)
            ax.add_patch(
                Polygon(
                    [(x0, y0), (x1, y1), (x1, y1 + h), (x0, y0 + h)],
                    closed=True,
                    facecolor=col,
                    edgecolor=col,
                    linewidth=0.3,
                    zorder=z_base + 0.5,
                )
            )
            # Subtle bottom highlight rim
            ax.add_patch(
                Polygon(
                    [(x0, y0), (x1, y1), (x1, y1 + h * 0.22), (x0, y0 + h * 0.22)],
                    closed=True,
                    facecolor=_lighten(col, 0.28),
                    edgecolor="none",
                    zorder=z_base + 0.6,
                )
            )

    # 3. Radial cutaway cross-section walls (LEFT at theta_L, RIGHT at theta_R)
    n_r = 45
    rs = np.linspace(ring_thick, 1.0, n_r + 1)
    for theta_cut, is_left in [(theta_L, True), (theta_R, False)]:
        cos_t, sin_t = np.cos(theta_cut), np.sin(theta_cut)
        for i in range(n_r):
            r0, r1 = rs[i], rs[i + 1]
            rm = 0.5 * (r0 + r1)
            col = _wall_color(rm, is_left=is_left)
            x0, y0 = cx + rx * r0 * cos_t, cy + ry * r0 * sin_t
            x1, y1 = cx + rx * r1 * cos_t, cy + ry * r1 * sin_t
            ax.add_patch(
                Polygon(
                    [(x0, y0), (x1, y1), (x1, y1 + h), (x0, y0 + h)],
                    closed=True,
                    facecolor=col,
                    edgecolor=col,
                    linewidth=0.35,
                    zorder=z_base + 1.2,
                )
            )
        # Subtle white/grey edge highlight along top edge of radial cut
        ax.plot(
            [cx, cx + rx * cos_t],
            [cy + h, cy + h + ry * sin_t],
            color="#E8EAEE",
            linewidth=0.75,
            alpha=0.80,
            zorder=z_base + 2.8,
        )
        # Thin vertical corner line at outer edge
        ax.plot(
            [cx + rx * cos_t, cx + rx * cos_t],
            [cy + ry * sin_t, cy + ry * sin_t + h],
            color="#7E8696",
            linewidth=0.45,
            alpha=0.55,
            zorder=z_base + 1.8,
        )

    # 4. Top surface of the bottom cutaway layer (outer blue ring sector + inner warm core sector)
    # Build sector polygon going CCW from theta_R around back to theta_L + 2*pi
    ang_sector = np.linspace(theta_R, theta_L + 2.0 * np.pi, 160)
    outer_pts = [(cx, cy + h)] + [(cx + rx * np.cos(a), cy + h + ry * np.sin(a)) for a in ang_sector]
    ax.add_patch(
        Polygon(outer_pts, closed=True, facecolor=colors["ring_top"], edgecolor="none", zorder=z_base + 2.0)
    )
    # Soft outer rim sheen
    outer_arc_x = cx + rx * np.cos(ang_sector)
    outer_arc_y = cy + h + ry * np.sin(ang_sector)
    ax.plot(outer_arc_x, outer_arc_y, color="#CBD3E2", linewidth=0.65, alpha=0.65, zorder=z_base + 2.5)

    # Inner core top sector with smooth gradient at domain wall boundary
    for k, rf in enumerate(np.linspace(core_frac + 0.08, max(0.08, core_frac - 0.06), 7)):
        t_mix = np.clip((rf - (core_frac - 0.06)) / 0.14, 0.0, 1.0)
        ccol = _mix(colors["core_top"], colors["ring_top"], t_mix)
        c_pts = [(cx, cy + h)] + [(cx + rx * rf * np.cos(a), cy + h + ry * rf * np.sin(a)) for a in ang_sector]
        ax.add_patch(
            Polygon(c_pts, closed=True, facecolor=ccol, edgecolor="none", zorder=z_base + 2.1 + k * 0.02)
        )

    # 5. Subtle core shading inside the cutaway center apex
    # 6. Néel skyrmion spin arrows along both radial cutaway faces (cleanly spaced, zero overlap)
    if core_frac > 0.50:
        # Large core (Cylinder 2): 2 blue on outer rim, 3 red sloping down inside core
        r_left = [0.24, 0.45, 0.66, 0.84, 0.96]
        r_right = [0.26, 0.48, 0.68, 0.85, 0.96]
    else:
        # Small core (Cylinder 3): 1-2 red near center, 3 blue across wide outer ring
        r_left = [0.22, 0.41, 0.60, 0.78, 0.94]
        r_right = [0.24, 0.43, 0.61, 0.78, 0.94]

    ar_y_to_x = 1.8804

    for theta_cut, r_list in [(theta_L, r_left), (theta_R, r_right)]:
        cos_t, sin_t = np.cos(theta_cut), np.sin(theta_cut)
        for r_pos in r_list:
            px = cx + rx * r_pos * cos_t
            py = cy + ry * r_pos * sin_t + 0.50 * h
            ang_mz, acol = _arrow_tilt_and_color(r_pos)
            # Gentle Néel canting so arrows stay compact, legible, and non-overlapping inside cross-section
            tilt = np.sin(ang_mz) * 0.55
            L_y = h * 0.62
            dx_n = tilt * np.sign(cos_t) * (L_y / ar_y_to_x) * 1.15
            dy_n = np.cos(ang_mz) * L_y
            if abs(dy_n) < L_y * 0.45:
                dy_n = np.sign(dy_n if dy_n != 0 else -1.0) * L_y * 0.45
            _draw_3d_arrow(
                ax,
                px,
                py,
                dx_n,
                dy_n,
                acol,
                width=0.0022,
                head_len=0.0118,
                head_w=0.0058,
                z=z_base + 4.0,
            )

    # Center vertical red arrow directly inside the apex of the core
    _draw_3d_arrow(
        ax,
        cx,
        cy + 0.47 * h,
        0.0,
        -h * 0.64,
        colors["red_arrow"],
        width=0.0022,
        head_len=0.0118,
        head_w=0.0058,
        z=z_base + 4.2,
    )


def _draw_top_reference_layer(ax, cx, cy, rx, ry, h_top, colors, z_base=20):
    """Draw the translucent pale-cream fixed reference layer with central blue UP arrow."""
    n_seg = 100
    thetas = np.linspace(-np.pi, 0.0, n_seg + 1)

    # Translucent front rim
    pts_rim = (
        [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in thetas]
        + [(cx + rx * np.cos(t), cy + h_top + ry * np.sin(t)) for t in thetas[::-1]]
    )
    ax.add_patch(
        Polygon(
            pts_rim,
            closed=True,
            facecolor=colors["top_rim"],
            edgecolor="none",
            alpha=0.58,
            zorder=z_base,
        )
    )

    # Top translucent cream ellipse
    ang = np.linspace(0, 2 * np.pi, 140)
    pts_top = np.column_stack([cx + rx * np.cos(ang), cy + h_top + ry * np.sin(ang)])
    ax.add_patch(
        Polygon(
            pts_top,
            closed=True,
            facecolor=colors["top_face"],
            edgecolor="none",
            alpha=0.68,
            zorder=z_base + 0.5,
        )
    )
    # Very subtle rim edges
    ax.plot(pts_top[:, 0], pts_top[:, 1], color=colors["top_edge"], linewidth=0.55, alpha=0.55, zorder=z_base + 0.8)

    # Single bold blue upward arrow centered inside the reference layer
    _draw_3d_arrow(
        ax,
        cx,
        cy + 0.52 * h_top + 0.002,
        0.0,
        h_top * 0.94,
        colors["blue_arrow"],
        width=0.0040,
        head_len=0.0180,
        head_w=0.0095,
        z=z_base + 1.5,
    )


def _draw_mtj_stack(ax, cx, cy, mode, colors, core_frac=0.60, scale=1.0):
    """Compose a compact Nature-style 3D MTJ stack (free layer + thin gap + translucent reference layer)."""
    rx = 0.084 * scale
    ry = 0.049 * scale
    h_free = 0.052 * scale
    h_gap = 0.015 * scale
    h_top = 0.044 * scale

    if mode == "AP":
        _draw_full_cylinder_layer(
            ax,
            cx,
            cy,
            rx,
            ry,
            h_free,
            c_top_light=_lighten(colors["core_top"], 0.14),
            c_top_dark=colors["core_dark"],
            c_wall_left=colors["core_dark"],
            c_wall_mid=_mix(colors["core_wall"], colors["core_dark"], 0.35),
            c_wall_right=_lighten(colors["core_wall"], 0.25),
            c_bottom_band=_lighten(colors["core_wall"], 0.60),
            arrow_dir=-1,
            arrow_color=colors["red_arrow"],
            z_base=10,
        )
    elif mode == "P":
        _draw_full_cylinder_layer(
            ax,
            cx,
            cy,
            rx,
            ry,
            h_free,
            c_top_light=_lighten(colors["ring_top"], 0.18),
            c_top_dark=_darken(colors["ring_top"], 0.22),
            c_wall_left=_mix(colors["ring_wall"], colors["ring_dark"], 0.30),
            c_wall_mid=_lighten(colors["ring_wall"], 0.22),
            c_wall_right=colors["ring_dark"],
            c_bottom_band=_lighten(colors["ring_wall"], 0.45),
            arrow_dir=+1,
            arrow_color=colors["blue_arrow"],
            z_base=10,
        )
    else:  # "SK"
        _draw_cutaway_skyrmion_layer(
            ax,
            cx,
            cy,
            rx,
            ry,
            h_free,
            core_frac=core_frac,
            colors=colors,
            z_base=10,
        )

    _draw_top_reference_layer(ax, cx, cy + h_free + h_gap, rx * 1.01, ry * 1.01, h_top, colors, z_base=20)


def _draw_connector_arrow(ax, x0, y0, x1, y1, color):
    """Draw short dashed orange pointer arrow from a 3D stack to the curve state."""
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(
            arrowstyle="-|>",
            color=color,
            lw=1.35,
            ls=(0, (1.6, 1.4)),
            mutation_scale=9.5,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=25,
    )


def _draw_inset_sk_mtj(ax, colors):
    """Draw top-left schematic hysteresis loop: 斯格明子结 (SK-MTJ)."""
    red = colors["red"]
    blue = colors["blue"]
    lw = 2.45
    lw_dot = 2.25

    y_bot = 0.405
    y_top = 0.602
    y_mid_r = 0.528

    # Red branch (left -> right)
    ax.plot([0.138, 0.158], [y_bot, y_bot], color=red, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=6)
    ax.plot([0.158, 0.172], [y_bot, y_bot], color=red, lw=lw, zorder=6)
    ax.plot([0.172, 0.172], [y_bot, y_top], color=red, lw=lw_dot, ls=(0, (1.3, 1.0)), zorder=6)
    ax.annotate(
        "",
        xy=(0.172, 0.484),
        xytext=(0.172, 0.520),
        arrowprops=dict(arrowstyle="-|>", color=red, lw=1.2, mutation_scale=11.0),
        zorder=7,
    )
    t_r = np.linspace(0.0, 1.0, 60)
    xr_curve = 0.205 + 0.065 * t_r
    yr_curve = y_mid_r - 0.064 * (t_r**0.40)
    ax.plot([0.172, 0.205, 0.205], [y_top, y_top, y_mid_r], color=red, lw=lw, solid_capstyle="butt", zorder=6)
    ax.plot(xr_curve, yr_curve, color=red, lw=lw, zorder=6)
    ax.plot([0.270, 0.270, 0.296], [yr_curve[-1], y_bot, y_bot], color=red, lw=lw, zorder=6)
    ax.plot([0.296, 0.314], [y_bot, y_bot], color=red, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=5)

    # Blue branch (symmetric mirror about x=0.246)
    xc = 0.246
    ax.plot([2 * xc - 0.138, 2 * xc - 0.158], [y_bot, y_bot], color=blue, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=7)
    ax.plot([2 * xc - 0.158, 2 * xc - 0.172], [y_bot, y_bot], color=blue, lw=lw, zorder=7)
    ax.plot([2 * xc - 0.172, 2 * xc - 0.172], [y_bot, y_top], color=blue, lw=lw_dot, ls=(0, (1.3, 1.0)), zorder=7)
    ax.annotate(
        "",
        xy=(2 * xc - 0.172, 0.484),
        xytext=(2 * xc - 0.172, 0.520),
        arrowprops=dict(arrowstyle="-|>", color=blue, lw=1.2, mutation_scale=11.0),
        zorder=8,
    )
    xb_curve = 2 * xc - xr_curve
    yb_curve = yr_curve
    ax.plot([2 * xc - 0.172, 2 * xc - 0.205, 2 * xc - 0.205], [y_top, y_top, y_mid_r], color=blue, lw=lw, zorder=7)
    ax.plot(xb_curve, yb_curve, color=blue, lw=lw, zorder=7)
    ax.plot([2 * xc - 0.270, 2 * xc - 0.270, 2 * xc - 0.296], [yr_curve[-1], y_bot, y_bot], color=blue, lw=lw, zorder=7)
    ax.plot([2 * xc - 0.296, 2 * xc - 0.314], [y_bot, y_bot], color=blue, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=6)


def _draw_inset_p_mtj(ax, colors):
    """Draw bottom-left schematic hysteresis loop: 常规平行结 (P-MTJ)."""
    red = colors["red"]
    blue = colors["blue"]
    lw = 2.45
    lw_dot = 2.25

    y_bot = 0.165
    y_top = 0.345
    xc = 0.246

    # Red branch
    ax.plot([0.130, 0.153], [y_bot, y_bot], color=red, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=6)
    ax.plot([0.153, 0.172], [y_bot, y_bot], color=red, lw=lw, zorder=6)
    ax.plot([0.172, 0.172], [y_bot, y_top], color=red, lw=lw_dot, ls=(0, (1.3, 1.0)), zorder=6)
    ax.annotate(
        "",
        xy=(0.172, 0.238),
        xytext=(0.172, 0.272),
        arrowprops=dict(arrowstyle="-|>", color=red, lw=1.2, mutation_scale=11.0),
        zorder=7,
    )
    ax.plot([0.172, 0.205, 0.205, 0.308], [y_top, y_top, y_bot, y_bot], color=red, lw=lw, zorder=6)
    ax.annotate(
        "",
        xy=(0.205, 0.272),
        xytext=(0.205, 0.238),
        arrowprops=dict(arrowstyle="-|>", color=red, lw=1.2, mutation_scale=11.0),
        zorder=7,
    )
    ax.plot([0.308, 0.324], [y_bot, y_bot], color=red, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=5)

    # Blue branch (symmetric mirror)
    ax.plot([2 * xc - 0.130, 2 * xc - 0.153], [y_bot, y_bot], color=blue, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=7)
    ax.plot([2 * xc - 0.153, 2 * xc - 0.172], [y_bot, y_bot], color=blue, lw=lw, zorder=7)
    ax.plot([2 * xc - 0.172, 2 * xc - 0.172], [y_bot, y_top], color=blue, lw=lw_dot, ls=(0, (1.3, 1.0)), zorder=7)
    ax.annotate(
        "",
        xy=(2 * xc - 0.172, 0.238),
        xytext=(2 * xc - 0.172, 0.272),
        arrowprops=dict(arrowstyle="-|>", color=blue, lw=1.2, mutation_scale=11.0),
        zorder=8,
    )
    ax.plot(
        [2 * xc - 0.172, 2 * xc - 0.205, 2 * xc - 0.205, 2 * xc - 0.302],
        [y_top, y_top, y_bot, y_bot],
        color=blue,
        lw=lw,
        zorder=7,
    )
    ax.annotate(
        "",
        xy=(2 * xc - 0.205, 0.272),
        xytext=(2 * xc - 0.205, 0.238),
        arrowprops=dict(arrowstyle="-|>", color=blue, lw=1.2, mutation_scale=11.0),
        zorder=8,
    )
    ax.plot([2 * xc - 0.302, 2 * xc - 0.318], [y_bot, y_bot], color=blue, lw=lw_dot, ls=(0, (1.1, 1.0)), zorder=6)


def build_figure(out_png: Path):
    colors = _resolve_colors()

    # Exact aspect ratio of reference (1256 x 668, AR = 1.88024)
    fig = plt.figure(figsize=(10.0, 5.3185), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Corner anchors lock exact bbox_inches="tight" aspect ratio (invisible on white)
    ax.plot([0.001, 0.999], [0.001, 0.999], linestyle="none", marker=".", markersize=0.6, color="#FEFEFE", zorder=0)

    # Panel label 'e'
    ax.text(0.056, 0.875, "e", fontsize=17.5, fontweight="bold", color="#000000", ha="center", va="center", zorder=30)

    # --- Main Axes (clean black arrowed Cartesian axes with gap behind SK1 cylinder) ---
    # Horizontal axis (magnetic field)
    ax.annotate(
        "",
        xy=(0.958, 0.125),
        xytext=(0.132, 0.125),
        arrowprops=dict(arrowstyle="->", color="#111111", lw=1.35, mutation_scale=13.5, shrinkA=0, shrinkB=0),
        zorder=4,
    )
    # Vertical axis lower segment (below Cylinder 2)
    ax.plot([0.520, 0.520], [0.062, 0.548], color="#111111", lw=1.35, zorder=4)
    # Vertical axis upper segment with arrowhead (above Cylinder 2)
    ax.annotate(
        "",
        xy=(0.520, 0.895),
        xytext=(0.520, 0.780),
        arrowprops=dict(arrowstyle="->", color="#111111", lw=1.35, mutation_scale=13.5, shrinkA=0, shrinkB=0),
        zorder=4,
    )

    # Axis labels (Chinese localized)
    ax.text(0.534, 0.858, "磁阻 MR", fontsize=13.0, color="#111111", ha="left", va="center", zorder=30)
    ax.text(0.920, 0.072, r"磁场 $\mu_0 H$", fontsize=13.0, color="#111111", ha="center", va="center", zorder=30)
    ax.text(0.536, 0.088, "0", fontsize=12.0, color="#111111", ha="center", va="center", zorder=30)

    # --- Main Red MR Curve (AP -> SK -> P) ---
    t_sk = np.linspace(0.0, 1.0, 140)
    x_sk = 0.382 + (0.594 - 0.382) * t_sk
    # Smooth convex-down curve closely matching original Nature SK branch
    y_sk = 0.538 - (0.538 - 0.320) * (t_sk**0.36)

    xs_main = np.concatenate([[0.316, 0.382], x_sk, [0.594, 0.708]])
    ys_main = np.concatenate([[0.750, 0.750], y_sk, [0.146, 0.146]])
    ax.plot(xs_main, ys_main, color=colors["red"], lw=3.55, solid_capstyle="butt", solid_joinstyle="round", zorder=12)

    # Directional red arrowhead along the middle of the SK curve
    idx_a = 42
    ax.annotate(
        "",
        xy=(x_sk[idx_a + 4], y_sk[idx_a + 4]),
        xytext=(x_sk[idx_a], y_sk[idx_a]),
        arrowprops=dict(arrowstyle="-|>", color=colors["red"], lw=1.2, mutation_scale=15.0),
        zorder=15,
    )

    # --- Two Left Schematic Inset Hysteresis Loops ---
    _draw_inset_sk_mtj(ax, colors)
    _draw_inset_p_mtj(ax, colors)

    # Inset labels (Chinese localized)
    ax.text(0.072, 0.505, "斯格明子结\n(SK-MTJ)", fontsize=11.0, color="#111111", ha="center", va="center", linespacing=1.22, zorder=30)
    ax.text(0.072, 0.256, "常规平行结\n(P-MTJ)", fontsize=11.0, color="#111111", ha="center", va="center", linespacing=1.22, zorder=30)

    # --- Four 3D MTJ Cylindrical Cutaway Schematics (compact Nature stack spacing) ---
    # 1. AP state (top-left, full beige bottom layer, down arrows)
    _draw_mtj_stack(ax, cx=0.200, cy=0.735, mode="AP", colors=colors, scale=1.02)
    # 2. Large-core SK state (center-top, cutaway)
    _draw_mtj_stack(ax, cx=0.505, cy=0.592, mode="SK", colors=colors, core_frac=0.62, scale=1.04)
    # 3. Small-core SK state (center-right, cutaway)
    _draw_mtj_stack(ax, cx=0.718, cy=0.432, mode="SK", colors=colors, core_frac=0.38, scale=1.04)
    # 4. P state (bottom-right, full blue bottom layer, up arrows)
    _draw_mtj_stack(ax, cx=0.865, cy=0.188, mode="P", colors=colors, scale=1.02)

    # --- Dashed Orange Pointer Arrows ---
    _draw_connector_arrow(ax, 0.292, 0.768, 0.313, 0.758, colors["conn"])  # AP stack -> AP plateau
    _draw_connector_arrow(ax, 0.415, 0.585, 0.391, 0.542, colors["conn"])  # Large SK -> curve shoulder
    _draw_connector_arrow(ax, 0.628, 0.405, 0.601, 0.340, colors["conn"])  # Small SK -> SK end
    _draw_connector_arrow(ax, 0.772, 0.194, 0.715, 0.155, colors["conn"])  # P stack -> P plateau

    # --- State Labels on Main Curve (Chinese localized, zero overlap) ---
    ax.text(0.342, 0.794, "反平行态 (AP)", fontsize=10.8, color="#111111", ha="center", va="center", zorder=30)
    ax.text(0.558, 0.380, "斯格明子态\n(SK)", fontsize=10.0, color="#111111", ha="center", va="center", linespacing=1.10, zorder=30)
    ax.text(0.668, 0.184, "平行态 (P)", fontsize=10.8, color="#111111", ha="center", va="center", zorder=30)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
