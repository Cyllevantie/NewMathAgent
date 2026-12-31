# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle, FancyArrowPatch, PathPatch, Circle
from matplotlib.path import Path as MplPath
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


def _resolve_theme():
    """Return colors and colormap respecting NMA_FIG_* environment overrides."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_pal = bool(pal_env or cus_env)

    # Exact default Nature palette matching source figure
    colors = {
        "pump_blue": "#1FA0E8",
        "out_red": "#D93829",
        "arrow_mag": "#A81D63",
        "wg_olive": "#C4DD80",
        "wg_green": "#39CC4B",
        "grating_grey": "#8E9198",
        "grating_blue": "#3B62F0",
        "heater_gold": "#F4C93B",
        "heater_side": "#C79619",
        "chip_top": "#E3E5EB",
        "chip_front": "#BEC3CE",
        "chip_edge": "#A6ABB7",
        "split_red": "#F62A04",
        "text_dark": "#111111",
    }

    default_cmap = LinearSegmentedColormap.from_list(
        "nature_spm",
        [
            (0.00, "#070B7A"),
            (0.18, "#0C21B5"),
            (0.32, "#0F84E5"),
            (0.46, "#3CE3D6"),
            (0.58, "#DEE922"),
            (0.70, "#FD9402"),
            (0.84, "#F63301"),
            (1.00, "#8B0000"),
        ],
    )
    default_spec_cmap = LinearSegmentedColormap.from_list(
        "spec_fill",
        [
            (0.00, "#FA9C02"),
            (0.18, "#E5E81A"),
            (0.45, "#36C228"),
            (0.72, "#199488"),
            (1.00, "#10289E"),
        ],
    )

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + list(pal)
        colors["arrow_mag"] = pal[0]
        colors["split_red"] = pal[0]
        colors["out_red"] = pal[0]
        colors["pump_blue"] = pal[1]
        colors["grating_blue"] = pal[1]
        colors["wg_green"] = pal[2]
        colors["wg_olive"] = pal[2]
        colors["heater_gold"] = pal[3]
        colors["heater_side"] = pal[4]
        colors["chip_front"] = "#C6CAD3"
        cmap_main = LinearSegmentedColormap.from_list("pal_cmap", pal[: min(6, len(pal))])
        cmap_spec = cmap_main
    else:
        cmap_main = default_cmap
        cmap_spec = default_spec_cmap

    if cmap_env:
        cmap_main = plt.get_cmap(cmap_env)
        cmap_spec = cmap_main

    return colors, cmap_main, cmap_spec


def _draw_corrugated_grating(ax, x0, x1, y_mid, h_base, h_tooth, n_teeth=7,
                             fc="#8E9198", ec="#2A2A2A", lw=0.75, z=4):
    """Draw a schematic corrugated Bragg grating bar in axes coordinates."""
    width = x1 - x0
    step = width / n_teeth
    pts_top = [(x0, y_mid + h_base / 2)]
    pts_bot = [(x0, y_mid - h_base / 2)]
    for i in range(n_teeth):
        xa = x0 + i * step
        xb = xa + 0.30 * step
        xc = xa + 0.68 * step
        xd = xa + step
        pts_top.extend([
            (xb, y_mid + h_base / 2),
            (xb, y_mid + h_tooth / 2),
            (xc, y_mid + h_tooth / 2),
            (xc, y_mid + h_base / 2),
            (xd, y_mid + h_base / 2),
        ])
        pts_bot.extend([
            (xb, y_mid - h_base / 2),
            (xb, y_mid - h_tooth / 2),
            (xc, y_mid - h_tooth / 2),
            (xc, y_mid - h_base / 2),
            (xd, y_mid - h_base / 2),
        ])
    poly_pts = pts_top + pts_bot[::-1]
    poly = Polygon(poly_pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z)
    ax.add_patch(poly)


def _draw_mini_spectrum(ax, xc, yb, w, h, kind, spec_cmap, z=5):
    """Draw a mini optical spectrum with horizontal color gradient fill."""
    u = np.linspace(0.0, 1.0, 260)
    # Build smooth bimodal/flat-top envelopes matching the original figure
    left_peak = np.exp(-((u - 0.32) / 0.11) ** 4)
    right_peak = np.exp(-((u - 0.62) / 0.11) ** 4)
    dip = 1.0 - 0.18 * np.exp(-((u - 0.47) / 0.06) ** 2)
    broad = (0.98 * np.exp(-((u - 0.34) / 0.12) ** 4)
             + 0.90 * np.exp(-((u - 0.58) / 0.13) ** 4)) * dip
    broad = np.clip(broad, 0.0, 1.0)
    broad *= (1.0 - 0.07 * np.sin(np.pi * u))
    broad = np.maximum(0.0, broad)
    left_only = 0.96 * np.exp(-((u - 0.34) / 0.10) ** 4)
    right_only = 0.92 * np.exp(-((u - 0.60) / 0.10) ** 4)

    # Ripple on flat-top for realistic SPM shape
    ripple = 1.0 + 0.045 * np.sin(24 * u) * np.exp(-((u - 0.47) / 0.22) ** 2)
    if kind == "out_left":
        y_fill = np.clip(left_only * ripple, 0, 1.0)
        y_dash = right_only
        grad_u = np.clip((u - 0.16) / 0.58, 0.0, 1.0)
    elif kind == "broad_left":
        y_fill = np.clip(broad * ripple, 0, 1.0)
        y_dash = None
        grad_u = np.clip((u - 0.15) / 0.62, 0.0, 1.0)
    elif kind == "narrow_right_l":
        y_fill = np.clip(right_only * ripple, 0, 1.0)
        y_dash = left_only
        grad_u = np.clip((u - 0.16) / 0.62, 0.0, 1.0)
    elif kind == "narrow_left_r":
        y_fill = np.clip(left_only * ripple, 0, 1.0)
        y_dash = right_only
        grad_u = np.clip((u - 0.16) / 0.62, 0.0, 1.0)
    elif kind == "broad_right":
        y_fill = np.clip(broad * ripple, 0, 1.0)
        y_dash = None
        grad_u = np.clip((u - 0.15) / 0.62, 0.0, 1.0)
    else:  # out_right
        y_fill = np.clip(right_only * ripple, 0, 1.0)
        y_dash = left_only
        grad_u = np.clip((u - 0.16) / 0.62, 0.0, 1.0)

    x_pts = xc + (u - 0.5) * w
    y_pts = yb + y_fill * h

    # Fill using clipped horizontal gradient image
    grad_img = spec_cmap(grad_u)[np.newaxis, :, :]
    verts = [(x_pts[0], yb)] + list(zip(x_pts, y_pts)) + [(x_pts[-1], yb)]
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
    clip_patch = PathPatch(MplPath(verts, codes), facecolor="none", edgecolor="none", zorder=z)
    ax.add_patch(clip_patch)

    im = ax.imshow(
        grad_img,
        extent=[x_pts[0], x_pts[-1], yb, yb + h * 1.02],
        aspect="auto",
        origin="lower",
        interpolation="bilinear",
        zorder=z,
    )
    im.set_clip_path(clip_patch)

    # Solid black contour over filled peak
    ax.plot(x_pts, y_pts, color="#222222", lw=0.75, zorder=z + 1)

    # Optional dashed companion peak
    if y_dash is not None:
        yd_pts = yb + y_dash * h
        mask = y_dash > 0.025
        ax.plot(x_pts[mask], yd_pts[mask], color="#202A60", lw=0.80,
                linestyle=(0, (2.2, 1.8)), zorder=z + 1)

    # Baseline and frequency symbol
    ax.plot([xc - w * 0.50, xc + w * 0.50], [yb, yb], color="#1A1A1A", lw=0.9, zorder=z + 2)
    ax.text(xc + w * 0.52, yb + 0.008, r"$\nu$", fontsize=9.0, va="bottom", ha="left",
            color="#111111", zorder=z + 2)


def _draw_panel_a(ax, colors, spec_cmap):
    """Panel a: bidirectional waveguide amplifier principle and spectral evolution."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Panel label
    ax.text(0.015, 0.94, "a", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    # Waveguide horizontal bar coordinates
    wy = 0.24
    wh = 0.044

    # Left & right grey fiber stubs
    ax.add_patch(Rectangle((0.155, wy - wh / 2), 0.038, wh, facecolor="#9A9CA3",
                           edgecolor="#2A2A2A", lw=0.75, zorder=3))
    ax.add_patch(Rectangle((0.835, wy - wh / 2), 0.040, wh, facecolor="#9A9CA3",
                           edgecolor="#2A2A2A", lw=0.75, zorder=3))

    # Left & right corrugated Bragg gratings
    _draw_corrugated_grating(ax, 0.193, 0.268, wy, wh, wh * 2.25, n_teeth=7,
                             fc=colors["grating_grey"], ec="#2A2A2A", lw=0.72, z=4)
    _draw_corrugated_grating(ax, 0.760, 0.835, wy, wh, wh * 2.25, n_teeth=7,
                             fc=colors["grating_grey"], ec="#2A2A2A", lw=0.72, z=4)

    # Middle doped gain waveguide bar
    ax.add_patch(Rectangle((0.268, wy - wh / 2), 0.492, wh, facecolor=colors["wg_olive"],
                           edgecolor="#2A2A2A", lw=0.75, zorder=3))

    # Labels above waveguide
    ax.text(0.230, 0.342, "红移\n布拉格光栅", fontsize=8.4, ha="center", va="bottom",
            color=colors["text_dark"], linespacing=1.18)
    ax.text(0.514, 0.358, "增益光波导", fontsize=8.8, ha="center", va="bottom",
            color=colors["text_dark"])
    ax.text(0.798, 0.342, "蓝移\n布拉格光栅", fontsize=8.4, ha="center", va="bottom",
            color=colors["text_dark"], linespacing=1.18)

    # Length dimension bracket below waveguide: 42 cm
    by = 0.135
    ax.plot([0.270, 0.758], [by, by], color="#1A1A1A", lw=1.05, zorder=4)
    ax.plot([0.270, 0.270], [by - 0.025, by + 0.025], color="#1A1A1A", lw=1.05, zorder=4)
    ax.plot([0.758, 0.758], [by - 0.025, by + 0.025], color="#1A1A1A", lw=1.05, zorder=4)
    ax.text(0.514, by - 0.042, "42 cm", fontsize=8.8, ha="center", va="top", color=colors["text_dark"])

    # Pump arrows and labels
    ax.annotate("", xy=(0.146, wy), xytext=(0.068, wy),
                arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28",
                                color=colors["pump_blue"], lw=1.9))
    ax.text(0.105, wy - 0.055, "1,480 nm\n连续泵浦", fontsize=8.0, ha="center", va="top",
            color=colors["text_dark"], linespacing=1.15)

    ax.annotate("", xy=(0.884, wy), xytext=(0.962, wy),
                arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28",
                                color=colors["pump_blue"], lw=1.9))
    ax.text(0.925, wy - 0.055, "1,480 nm\n连续泵浦", fontsize=8.0, ha="center", va="top",
            color=colors["text_dark"], linespacing=1.15)

    # Six mini-spectra showing spectral regeneration cycle
    sw, sh = 0.088, 0.165
    _draw_mini_spectrum(ax, 0.105, 0.720, sw, sh, "out_left", spec_cmap)
    ax.text(0.105, 0.688, "输出", fontsize=8.4, ha="center", va="top", color=colors["text_dark"])

    _draw_mini_spectrum(ax, 0.345, 0.745, sw, sh, "broad_left", spec_cmap)
    _draw_mini_spectrum(ax, 0.345, 0.495, sw, sh, "narrow_right_l", spec_cmap)

    _draw_mini_spectrum(ax, 0.690, 0.745, sw, sh, "narrow_left_r", spec_cmap)
    _draw_mini_spectrum(ax, 0.690, 0.495, sw, sh, "broad_right", spec_cmap)

    _draw_mini_spectrum(ax, 0.925, 0.495, sw, sh, "out_right", spec_cmap)
    ax.text(0.925, 0.463, "输出", fontsize=8.4, ha="center", va="top", color=colors["text_dark"])

    # Middle horizontal arrows and caption
    am = colors["arrow_mag"]
    ax.annotate("", xy=(0.438, 0.802), xytext=(0.598, 0.802),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", color=am, lw=1.85))
    ax.annotate("", xy=(0.598, 0.548), xytext=(0.438, 0.548),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", color=am, lw=1.85))
    ax.text(0.518, 0.675, "放大与自相位\n调制展宽", fontsize=8.4, ha="center", va="center",
            color=colors["text_dark"], linespacing=1.22)

    # Left split & loopback magenta arrow
    ax.annotate("", xy=(0.155, 0.802), xytext=(0.285, 0.802),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", color=am, lw=1.85))
    # Smooth C-loop curving down from x=0.245, y=0.802 to x=0.285, y=0.548
    t = np.linspace(0.0, 1.0, 60)
    cx_l = 0.245 - 0.056 * np.sin(np.pi * t)
    cy_l = 0.802 - 0.254 * t
    # Connect horizontal lead-in at bottom smoothly
    x_loop_l = np.concatenate([[0.255], cx_l, [0.275]])
    y_loop_l = np.concatenate([[0.802], cy_l, [0.548]])
    ax.plot(x_loop_l[:-1], y_loop_l[:-1], color=am, lw=1.85, solid_capstyle="round", zorder=4)
    ax.annotate("", xy=(0.289, 0.548), xytext=(0.268, 0.548),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", color=am, lw=1.85))

    # Right split & loopback magenta arrow
    ax.annotate("", xy=(0.876, 0.548), xytext=(0.745, 0.548),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", color=am, lw=1.85))
    cx_r = 0.785 + 0.056 * np.sin(np.pi * t)
    cy_r = 0.548 + 0.254 * t
    x_loop_r = np.concatenate([[0.775], cx_r, [0.755]])
    y_loop_r = np.concatenate([[0.548], cy_r, [0.802]])
    ax.plot(x_loop_r[:-1], y_loop_r[:-1], color=am, lw=1.85, solid_capstyle="round", zorder=4)
    ax.annotate("", xy=(0.742, 0.802), xytext=(0.763, 0.802),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", color=am, lw=1.85))


def _chip_project(u, v):
    """Map normalized chip coordinates (u,v in [0,1]) to perspective 2D axes coords."""
    u = np.asarray(u, dtype=float)
    v = np.asarray(v, dtype=float)
    # Slight perspective trapezoid: wider at front (v=0), narrower at back (v=1)
    half_w = 0.378 - 0.036 * v
    x = 0.500 + (u - 0.5) * 2.0 * half_w
    y = 0.195 + 0.515 * (v ** 0.94)
    return x, y


def _rounded_polyline(pts, radius=0.45, n_arc=10):
    """Round corners of a 2D polyline with circular arcs."""
    pts = np.asarray(pts, dtype=float)
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        v1 = p0 - p1
        v2 = p2 - p1
        l1 = np.linalg.norm(v1)
        l2 = np.linalg.norm(v2)
        if l1 < 1e-6 or l2 < 1e-6:
            out.append(p1)
            continue
        r = min(radius, 0.42 * l1, 0.42 * l2)
        u1 = v1 / l1
        u2 = v2 / l2
        a = p1 + u1 * r
        b = p1 + u2 * r
        # Quadratic Bezier corner gives super clean rounded track in perspective
        ts = np.linspace(0.0, 1.0, n_arc)
        curve = (1 - ts)[:, None] ** 2 * a + 2 * (1 - ts)[:, None] * ts[:, None] * p1 + ts[:, None] ** 2 * b
        out.extend(curve)
    out.append(pts[-1])
    return np.asarray(out)


def _draw_panel_b(ax, colors):
    """Panel b: 3D perspective spiral waveguide chip schematic."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    ax.text(0.018, 0.94, "b", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    # Substrate top face
    c00 = _chip_project(0.0, 0.0)
    c10 = _chip_project(1.0, 0.0)
    c11 = _chip_project(1.0, 1.0)
    c01 = _chip_project(0.0, 1.0)

    # Subtle drop shadow below front edge
    front_h = 0.068
    shadow_poly = Polygon(
        [(c00[0] + 0.010, c00[1] - front_h - 0.018),
         (c10[0] + 0.010, c10[1] - front_h - 0.018),
         (c10[0], c10[1] - front_h),
         (c00[0], c00[1] - front_h)],
        closed=True, facecolor="#E8EAF0", edgecolor="none", zorder=0,
    )
    ax.add_patch(shadow_poly)

    # Front vertical thickness face
    front_face = Polygon(
        [c00, c10, (c10[0], c10[1] - front_h), (c00[0], c00[1] - front_h)],
        closed=True, facecolor=colors["chip_front"], edgecolor=colors["chip_edge"], lw=0.65, zorder=1,
    )
    ax.add_patch(front_face)

    # Top face with faint sheen gradient inside polygon
    top_face = Polygon([c00, c10, c11, c01], closed=True,
                       facecolor=colors["chip_top"], edgecolor=colors["chip_edge"], lw=0.65, zorder=2)
    ax.add_patch(top_face)

    # Soft light gradient on top substrate
    gx = np.linspace(0, 1, 80)
    gy = np.linspace(0, 1, 60)
    GXX, GYY = np.meshgrid(gx, gy)
    shade = 0.90 + 0.08 * (1.0 - np.abs(GYY - 0.55) * 1.4) + 0.02 * GXX
    shade = np.clip(shade, 0.84, 0.98)
    rgb = np.stack([shade * 0.96, shade * 0.97, shade * 1.0], axis=-1)
    # Use top_face as clip path for subtle realism
    im_sub = ax.imshow(rgb, extent=[0.10, 0.90, 0.19, 0.72], origin="lower", aspect="auto", zorder=2)
    im_sub.set_clip_path(top_face)

    # Left & right cylindrical fiber stubs (ferrules)
    def draw_fiber(x_start, x_end, y_mid, thick=0.036):
        yy = np.linspace(y_mid - thick / 2, y_mid + thick / 2, 40)
        # Metallic cylindrical shading profile
        prof = 0.52 + 0.44 * np.maximum(0.0, np.sin(np.pi * (yy - yy[0]) / thick)) ** 1.3
        prof = np.where(yy > y_mid + 0.15 * thick, prof * 1.06, prof)
        img = np.clip(np.repeat(prof[:, None], 2, axis=1), 0.30, 0.98)
        ax.imshow(img, cmap="gray", vmin=0.0, vmax=1.0,
                  extent=[min(x_start, x_end), max(x_start, x_end), yy[0], yy[-1]],
                  aspect="auto", origin="lower", zorder=3)
        ax.add_patch(Rectangle((min(x_start, x_end), yy[0]), abs(x_end - x_start), thick,
                               facecolor="none", edgecolor="#555A64", lw=0.65, zorder=4))

    y_l_fib = float(_chip_project(0.0, 0.145)[1])
    y_r_fib = float(_chip_project(1.0, 0.865)[1])
    x_l_edge = float(_chip_project(0.0, 0.145)[0])
    x_r_edge = float(_chip_project(1.0, 0.865)[0])

    draw_fiber(0.008, x_l_edge + 0.004, y_l_fib, thick=0.038)
    draw_fiber(x_r_edge - 0.004, 0.992, y_r_fib, thick=0.038)

    # Fiber port directional arrows (red output, blue pump)
    ax.annotate("", xy=(0.014, y_l_fib + 0.052), xytext=(0.072, y_l_fib + 0.052),
                arrowprops=dict(arrowstyle="-|>,head_length=0.42,head_width=0.22",
                                color=colors["out_red"], lw=1.45), zorder=5)
    ax.annotate("", xy=(0.072, y_l_fib - 0.052), xytext=(0.014, y_l_fib - 0.052),
                arrowprops=dict(arrowstyle="-|>,head_length=0.42,head_width=0.22",
                                color=colors["pump_blue"], lw=1.45), zorder=5)

    ax.annotate("", xy=(0.986, y_r_fib + 0.052), xytext=(0.928, y_r_fib + 0.052),
                arrowprops=dict(arrowstyle="-|>,head_length=0.42,head_width=0.22",
                                color=colors["out_red"], lw=1.45), zorder=5)
    ax.annotate("", xy=(0.928, y_r_fib - 0.052), xytext=(0.986, y_r_fib - 0.052),
                arrowprops=dict(arrowstyle="-|>,head_length=0.42,head_width=0.22",
                                color=colors["pump_blue"], lw=1.45), zorder=5)

    # ------------------------------------------------------------------
    # Planar zero-crossing double-spiral waveguide with central S-curve
    # Coordinates in grid: x in [-1..19], y in [0..9]
    # ------------------------------------------------------------------
    arm_a_grid = [
        (0.0, 0.0), (19.0, 0.0), (19.0, 8.0), (0.0, 8.0),
        (0.0, 2.0), (17.0, 2.0), (17.0, 6.0), (2.0, 6.0),
        (2.0, 3.85), (4.2, 3.85),
    ]
    arm_b_grid = [
        (19.0, 9.0), (-1.0, 9.0), (-1.0, 1.0), (18.0, 1.0),
        (18.0, 7.0), (1.0, 7.0), (1.0, 3.0), (16.0, 3.0),
        (16.0, 5.15), (13.8, 5.15),
    ]

    # Map grid (gx, gy) -> chip (u, v)
    def grid_to_uv(pts):
        pts = np.asarray(pts, dtype=float)
        u = 0.068 + (pts[:, 0] + 1.0) / 20.0 * 0.864
        v = 0.145 + (pts[:, 1] / 9.0) * 0.720
        return np.column_stack([u, v])

    a_smooth = _rounded_polyline(arm_a_grid, radius=0.48, n_arc=12)
    b_smooth = _rounded_polyline(arm_b_grid, radius=0.48, n_arc=12)

    # Smooth S-bend connecting (4.2, 3.85) -> (13.8, 5.15) with zero crossing
    ts = np.linspace(0.0, 1.0, 80)
    p0 = np.array([4.2, 3.85])
    p1 = np.array([8.8, 3.85])
    p2 = np.array([9.2, 5.15])
    p3 = np.array([13.8, 5.15])
    s_curve = (
        (1 - ts)[:, None] ** 3 * p0
        + 3 * (1 - ts)[:, None] ** 2 * ts[:, None] * p1
        + 3 * (1 - ts)[:, None] * ts[:, None] ** 2 * p2
        + ts[:, None] ** 3 * p3
    )

    # Combine Arm A -> S-bend -> reversed Arm B
    full_grid = np.vstack([a_smooth, s_curve[1:-1], b_smooth[::-1]])
    full_uv = grid_to_uv(full_grid)
    fx, fy = _chip_project(full_uv[:, 0], full_uv[:, 1])

    # Subtle bright glow halo under green waveguide for crisp Nature look
    ax.plot(fx, fy, color="#8EEA98", lw=1.9, alpha=0.45, solid_capstyle="round", zorder=3)
    ax.plot(fx, fy, color=colors["wg_green"], lw=1.02, solid_capstyle="round", zorder=4)

    # Straight entry/exit segments colored softly blue-green with Bragg grating modulation
    # Bottom-left entry from fiber edge to grating start
    u_ent = np.linspace(0.0, 0.37, 80)
    xe, ye = _chip_project(u_ent, np.full_like(u_ent, 0.145))
    ax.plot(xe, ye, color=colors["grating_blue"], lw=1.15, alpha=0.72, zorder=4)
    # Periodic Bragg grating teeth (sinusoidal/beaded pattern) on bottom-left
    ug1 = np.linspace(0.185, 0.365, 220)
    xg1, yg1 = _chip_project(ug1, np.full_like(ug1, 0.145))
    ax.plot(xg1, yg1 + 0.0085 * np.sin(2 * np.pi * (ug1 - 0.185) / 0.011),
            color=colors["grating_blue"], lw=1.25, zorder=5)
    ax.plot(xg1, yg1 - 0.0085 * np.sin(2 * np.pi * (ug1 - 0.185) / 0.011),
            color="#6A8BFF", lw=0.70, alpha=0.75, zorder=5)

    # Top-right exit segment and Bragg grating
    u_ext = np.linspace(0.62, 1.0, 80)
    xx, yx = _chip_project(u_ext, np.full_like(u_ext, 0.865))
    ax.plot(xx, yx, color=colors["grating_blue"], lw=1.15, alpha=0.72, zorder=4)
    ug2 = np.linspace(0.625, 0.805, 220)
    xg2, yg2 = _chip_project(ug2, np.full_like(ug2, 0.865))
    ax.plot(xg2, yg2 + 0.0075 * np.sin(2 * np.pi * (ug2 - 0.625) / 0.011),
            color=colors["grating_blue"], lw=1.20, zorder=5)
    ax.plot(xg2, yg2 - 0.0075 * np.sin(2 * np.pi * (ug2 - 0.625) / 0.011),
            color="#6A8BFF", lw=0.68, alpha=0.75, zorder=5)

    # Gold U-shaped microheater pad near bottom-left grating
    mh_pts = [
        _chip_project(0.165, 0.025),
        _chip_project(0.220, 0.025),
        _chip_project(0.220, 0.088),
        _chip_project(0.325, 0.088),
        _chip_project(0.325, 0.025),
        _chip_project(0.380, 0.025),
        _chip_project(0.380, 0.118),
        _chip_project(0.165, 0.118),
    ]
    # Extrude slightly downward for 3D block feel
    mh_drop = 0.032
    mh_front_1 = Polygon(
        [mh_pts[0], mh_pts[1], (mh_pts[1][0], mh_pts[1][1] - mh_drop), (mh_pts[0][0], mh_pts[0][1] - mh_drop)],
        closed=True, facecolor=colors["heater_side"], edgecolor="#B08414", lw=0.5, zorder=5,
    )
    mh_front_2 = Polygon(
        [mh_pts[4], mh_pts[5], (mh_pts[5][0], mh_pts[5][1] - mh_drop), (mh_pts[4][0], mh_pts[4][1] - mh_drop)],
        closed=True, facecolor=colors["heater_side"], edgecolor="#B08414", lw=0.5, zorder=5,
    )
    mh_front_mid = Polygon(
        [mh_pts[2], mh_pts[3], (mh_pts[3][0], mh_pts[3][1] - 0.020), (mh_pts[2][0], mh_pts[2][1] - 0.020)],
        closed=True, facecolor=colors["heater_side"], edgecolor="#B08414", lw=0.4, zorder=4,
    )
    ax.add_patch(mh_front_mid)
    ax.add_patch(mh_front_1)
    ax.add_patch(mh_front_2)
    ax.add_patch(Polygon(mh_pts, closed=True, facecolor=colors["heater_gold"],
                         edgecolor="#C69416", lw=0.65, zorder=6))

    # Callout labels with black circular anchor dots
    def callout(text_xy, target_uv, label="", ha="center", va="bottom", dot_offset=(0.0, 0.0)):
        tx, ty = _chip_project(target_uv[0], target_uv[1])
        tx = float(tx) + dot_offset[0]
        ty = float(ty) + dot_offset[1]
        ax.plot([text_xy[0], tx], [text_xy[1], ty], color="#181818", lw=1.05, zorder=7)
        ax.add_patch(Circle((tx, ty), 0.0085, facecolor="#111111", edgecolor="none", zorder=8))
        if label:
            ax.text(text_xy[0], text_xy[1] + (0.018 if va == "bottom" else -0.018),
                    label, fontsize=8.8, ha=ha, va=va, color=colors["text_dark"], zorder=8)

    callout((0.295, 0.805), (0.315, 0.865), "掺杂增益波导", ha="center", va="bottom")
    callout((0.675, 0.815), (0.715, 0.865), "布拉格光栅", ha="center", va="bottom")
    callout((0.650, 0.805), (0.320, 0.165), "")  # Second pointer to bottom-left grating
    callout((0.460, 0.052), (0.295, 0.095), "微加热器", ha="left", va="center", dot_offset=(0.0, -0.012))
    # Align microheater text cleanly in whitespace below substrate front edge
    ax.texts[-1].set_position((0.474, 0.050))


def _simulate_spm_evolution():
    """Analytic laminar SPM-broadened spectrogram matching bidirectional waveguide evolution."""
    nz_half = 260
    nf = 220
    f_sub = np.linspace(-6.8, 6.8, nf)
    z_half = np.linspace(0.0, 0.42, nz_half)

    def build_pass(f0_lo, f0_hi, df_lo, df_hi, z_tau, core_tilt, n_ripples, seed):
        rng = np.random.default_rng(seed)
        # Convex saturating spectral edges matching published Nature evolution
        env = 1.0 - np.exp(-z_half / z_tau)
        # Mild linear continuation so the band keeps gently widening toward z=0.42
        env = 0.88 * env + 0.12 * (z_half / 0.42)
        f_lo = f0_lo - df_lo * env
        f_hi = f0_hi + df_hi * env
        f_c = 0.5 * (f_lo + f_hi)
        hw = 0.5 * (f_hi - f_lo)

        Z, F = np.meshgrid(z_half, f_sub)
        FC = f_c[np.newaxis, :]
        HW = hw[np.newaxis, :]
        # Normalized frequency coordinate inside the broadened fan ([-1, 1] at main edges)
        u = (F - FC) / HW

        # Flat-top red-orange core with rapid yellow-cyan-blue spectral roll-off
        core_db = -3.8 * np.abs(u) ** 3.6 - 10.5 * np.maximum(0.0, np.abs(u) - 0.68) ** 1.55
        # Far wings drop steeply down to -40 dB navy background
        wing_db = -32.0 * np.maximum(0.0, np.abs(u) - 0.80) ** 1.15
        S_db = core_db + wing_db

        # Subtle asymmetric core brightness (matches slightly warmer lower half in original)
        in_core = np.exp(-((u) / 0.92) ** 8)
        S_db -= core_tilt * (u + 0.15) * in_core

        # Crisp laminar horizontal/fanning SPM interference fringes inside the core
        fringe1 = 2.6 * np.cos(2.0 * np.pi * n_ripples * u * (0.45 + 0.55 * (Z / 0.42) ** 0.55))
        fringe2 = 1.7 * np.cos(2.0 * np.pi * (n_ripples * 1.9) * (F - (f0_lo + f0_hi) * 0.5) / 3.8 + 0.7)
        # Prominent twin bright streaks running near the center-lower band
        streak = 2.4 * np.exp(-((F - (FC - 0.34 * HW)) / (0.14 * HW + 0.15)) ** 2)
        streak += 1.6 * np.exp(-((F - (FC - 0.04 * HW)) / (0.10 * HW + 0.12)) ** 2)

        S_db += in_core * (fringe1 * 0.48 + fringe2 * 0.36 + streak * 0.55 - 2.6)

        # Tiny vertical spectral-edge modulation & slight fine texture
        S_db += 0.45 * rng.standard_normal(S_db.shape) * (0.35 + 0.65 * in_core)

        # Smooth mildly along z to mimic experimental/coarse simulation traces
        from scipy.ndimage import gaussian_filter
        S_db = gaussian_filter(S_db, sigma=(0.45, 0.95))

        # Slight upward clip near 0 dB so core glows rich orange-red like published figure
        S_db = np.clip(S_db + 0.8, -40.0, 0.0)
        return S_db

    # Forward pass (0 -> 0.42): starts slightly positive (+0.6 THz), widens asymmetrically
    S1 = build_pass(f0_lo=0.10, f0_hi=1.25, df_lo=4.25, df_hi=4.20,
                    z_tau=0.135, core_tilt=0.95, n_ripples=3.8, seed=11)
    # Backward pass (0.42 -> 0.84): filtered around -0.35 THz, widens slightly broader
    S2 = build_pass(f0_lo=-0.95, f0_hi=0.30, df_lo=4.10, df_hi=5.45,
                    z_tau=0.155, core_tilt=0.65, n_ripples=4.2, seed=23)

    S_db = np.concatenate([S1, S2], axis=1)
    z_grid = np.linspace(0.0, 0.84, S_db.shape[1])
    return z_grid, f_sub, S_db


def _draw_panel_c(ax, cax, colors, cmap_main):
    """Panel c: normalized power spectral evolution heatmap."""
    z_grid, f_sub, S_db = _simulate_spm_evolution()

    im = ax.imshow(
        S_db,
        extent=[z_grid[0], z_grid[-1], f_sub[0], f_sub[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap_main,
        vmin=-40.0,
        vmax=0.0,
        interpolation="bilinear",
    )

    # Vertical dashed red separator at midpoint z = 0.42
    ax.axvline(0.42, color=colors["split_red"], linestyle=(0, (2.2, 2.0)), lw=2.1, zorder=5)

    # In-panel labels for forward and backward propagation
    ax.text(0.009, -5.65, "正向传输", fontsize=8.8, color="#FFFFFF", ha="left", va="bottom", zorder=6)
    ax.text(0.431, -5.65, "反向传输", fontsize=8.8, color="#FFFFFF", ha="left", va="bottom", zorder=6)

    ax.set_xlim(0.0, 0.84)
    ax.set_ylim(-6.8, 6.8)
    ax.set_xticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
    ax.set_xticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7", "0.8"], fontsize=8.8)
    ax.set_yticks([-5, 0, 5])
    ax.set_yticklabels(["−5", "0", "5"], fontsize=8.8)
    ax.set_ylabel(r"$\nu - \nu_0$ (THz)", fontsize=9.6, labelpad=4)

    ax.tick_params(axis="both", which="major", direction="in", length=3.8, width=0.85,
                   color="#111111", top=False, right=False, pad=3.5)
    for sp in ax.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.85)

    # Colorbar
    cb = plt.colorbar(im, cax=cax)
    cb.set_ticks([-40, -20, 0])
    cb.set_ticklabels(["−40", "−20", "0"])
    cb.ax.tick_params(labelsize=8.8, direction="in", length=3.5, width=0.8, pad=4, color="#111111")
    cb.outline.set_linewidth(0.8)
    cb.outline.set_edgecolor("#111111")
    cb.set_label("归一化功率\n(a.u.)", rotation=270, va="bottom", ha="center",
                 fontsize=9.2, labelpad=16, linespacing=1.18)


def main():
    colors, cmap_main, cmap_spec = _resolve_theme()

    # Exact aspect ratio of source image: 2252 x 777 (AR = 2.898)
    fig = plt.figure(figsize=(11.26, 3.885), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact AR under bbox_inches='tight'
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    ax_bg.scatter([0.002, 0.998], [0.002, 0.998], s=1.0, color="#FFFFFF", alpha=0.01, zorder=-10)

    # Panel a (top-left)
    ax_a = fig.add_axes([0.025, 0.445, 0.542, 0.495])
    _draw_panel_a(ax_a, colors, cmap_spec)

    # Panel b (top-right)
    ax_b = fig.add_axes([0.578, 0.445, 0.398, 0.495])
    _draw_panel_b(ax_b, colors)

    # Panel c label aligned with panel a
    fig.text(0.033, 0.402, "c", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    # Panel c heatmap + colorbar (kept slightly inset so right label stays within canvas AR)
    ax_c = fig.add_axes([0.088, 0.145, 0.774, 0.258])
    cax = fig.add_axes([0.874, 0.145, 0.022, 0.258])
    _draw_panel_c(ax_c, cax, colors, cmap_main)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
