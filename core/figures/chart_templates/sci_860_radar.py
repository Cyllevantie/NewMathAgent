# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
import matplotlib.colors as mcolors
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


def _lighten(hex_col, amt=0.45):
    rgb = np.array(mcolors.to_rgb(hex_col))
    return mcolors.to_hex(rgb * (1 - amt) + np.ones(3) * amt)


def _darken(hex_col, amt=0.38):
    rgb = np.array(mcolors.to_rgb(hex_col))
    return mcolors.to_hex(rgb * (1 - amt))


def _resolve_colors():
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference palette (default 1:1)
    base_light = ["#55ABE7", "#FF7F20", "#62D37B", "#FF2A28", "#C69A53", "#C69AEF"]
    base_dark = ["#33668B", "#994C13", "#3B7F4A", "#991918", "#775C32", "#775C90"]
    sw_light = ["#99CDF1", "#FFB279", "#A1E5B0", "#FF7F7E", "#DDC298", "#DDC2F5"]
    sw_dark = ["#85A3B9", "#C29471", "#89B292", "#C27574", "#AD9D84", "#AD9DBC"]
    inner_grays = ["#9A9B9D", "#E5E5E5", "#C9C9CA"]  # anterior, upper-rear, lower-rear
    dot_color = "#5794BD"
    median_color = "#CEBF3A"
    radar_fill = "#C8C8C8"
    radar_edge = "#6B6B6B"
    spoke_gray = "#8C8C8C"
    pie_left_solid = "#000000"
    icon_shade = "#B8B8B8"

    if use_recolor or cmap_name:
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            pal = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 6)]
        else:
            raw = list(get_palette("auto"))
            while len(raw) < 6:
                raw.extend(raw)
            pal = [mcolors.to_hex(c) for c in raw[:6]]
        base_light = [_lighten(c, 0.12) for c in pal]
        base_dark = [_darken(c, 0.35) for c in pal]
        sw_light = [_lighten(c, 0.38) for c in pal]
        sw_dark = [_darken(c, 0.15) for c in pal]
        inner_grays = [_darken(pal[0], 0.10), _lighten(pal[2], 0.35), _lighten(pal[1], 0.15)]
        dot_color = pal[0]
        median_color = pal[3]
        radar_fill = _lighten(pal[1], 0.25)
        radar_edge = _darken(pal[1], 0.25)
        spoke_gray = _darken(pal[4], 0.10)
        pie_left_solid = _darken(pal[0], 0.25)
        icon_shade = _lighten(pal[2], 0.20)
        is_recolor = True
    else:
        is_recolor = False

    return dict(
        light=base_light,
        dark=base_dark,
        sw_light=sw_light,
        sw_dark=sw_dark,
        inner=inner_grays,
        dot=dot_color,
        median=median_color,
        radar_fill=radar_fill,
        radar_edge=radar_edge,
        spoke_gray=spoke_gray,
        pie_solid=pie_left_solid,
        icon_shade=icon_shade,
        is_recolor=is_recolor,
    )


def _draw_donut(fig, cx, cy, size, outer_left_segs, outer_right_segs, inner_fracs, col_l, col_r, inner_cols, label):
    ax = fig.add_axes([cx - size / 2, cy - size / 2, size, size])
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-1.12, 1.12)
    ax.set_aspect("equal")
    ax.axis("off")

    r_out = 1.0
    r_mid = 0.69
    r_in = 0.39

    # Outer ring: start at 90 deg, left side CCW, right side CW
    total_l = sum(outer_left_segs)
    total_r = sum(outer_right_segs)
    total = total_l + total_r
    gap = 2.0  # degrees

    ang = 90.0
    for s in outer_left_segs:
        span = 360.0 * s / total
        w = mpatches.Wedge(
            (0, 0), r_out, ang + gap / 2, ang + span - gap / 2,
            width=r_out - r_mid, facecolor=col_l, edgecolor="none"
        )
        ax.add_patch(w)
        ang += span

    ang = 90.0
    for s in outer_right_segs:
        span = 360.0 * s / total
        w = mpatches.Wedge(
            (0, 0), r_out, ang - span + gap / 2, ang - gap / 2,
            width=r_out - r_mid, facecolor=col_r, edgecolor="none"
        )
        ax.add_patch(w)
        ang -= span

    # Inner ring: 3 contiguous region segments [dark_gray, light_gray, mid_gray] starting 90 deg CCW
    in_tot = sum(inner_fracs)
    ang = 90.0
    for frac, ic in zip(inner_fracs, inner_cols):
        span = 360.0 * frac / in_tot
        w = mpatches.Wedge(
            (0, 0), r_mid - 0.015, ang, ang + span,
            width=(r_mid - 0.015) - r_in, facecolor=ic, edgecolor="none"
        )
        ax.add_patch(w)
        ang += span

    # Thin white outer ring separator for crispness
    ring_sep = mpatches.Circle((0, 0), r_mid - 0.007, fill=False, edgecolor="#FFFFFF", linewidth=1.2)
    ax.add_patch(ring_sep)

    # Label below
    fig.text(
        cx, cy - size * 0.56, label,
        ha="center", va="top", fontsize=9.8, color="#111111", linespacing=1.18
    )


def _draw_legend_pie(fig, cx, cy, size, left_frac, left_color, edge_color="#7A7A7A"):
    ax = fig.add_axes([cx - size / 2, cy - size / 2, size, size])
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-1.12, 1.12)
    ax.set_aspect("equal")
    ax.axis("off")

    ang_span = 360.0 * left_frac
    # Solid left portion starting from 90 deg CCW
    w_left = mpatches.Wedge((0, 0), 1.0, 90.0, 90.0 + ang_span, facecolor=left_color, edgecolor="none")
    # Hatched right portion
    w_right = mpatches.Wedge(
        (0, 0), 1.0, 90.0 + ang_span, 450.0,
        facecolor="#FFFFFF", edgecolor="#A0A0A0", hatch="////", linewidth=0.5
    )
    ax.add_patch(w_left)
    ax.add_patch(w_right)
    # Crisp outer border ring
    circ = mpatches.Circle((0, 0), 1.0, fill=False, edgecolor=edge_color, linewidth=1.8)
    ax.add_patch(circ)


def _draw_brace(ax, x0, x1, y_top, height=0.012, lw=1.4):
    """Draw a smooth downward-pointing curly brace from x0 to x1."""
    xm = 0.5 * (x0 + x1)
    dx = (x1 - x0)
    verts = [
        (x0, y_top),
        (x0, y_top - height * 0.55),
        (x0 + dx * 0.08, y_top - height * 0.65),
        (xm - dx * 0.06, y_top - height * 0.65),
        (xm - dx * 0.01, y_top - height * 0.72),
        (xm, y_top - height * 1.15),
        (xm + dx * 0.01, y_top - height * 0.72),
        (xm + dx * 0.06, y_top - height * 0.65),
        (x1 - dx * 0.08, y_top - height * 0.65),
        (x1, y_top - height * 0.55),
        (x1, y_top),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    patch = mpatches.PathPatch(MplPath(verts, codes), facecolor="none", edgecolor="#111111", linewidth=lw, capstyle="round")
    ax.add_patch(patch)


def _draw_top_view_icon(fig, rect, side="left", shade_col="#B8B8B8"):
    """Abstract symmetric dual-chamber top-view schematic icon (desensitized)."""
    ax = fig.add_axes(rect)
    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(-1.26, 1.56)
    ax.set_aspect("equal")
    ax.axis("off")

    # Left lobe outline (smooth bean/egg shape)
    t = np.linspace(0, 2 * np.pi, 180)
    x_l = -0.025 - np.abs(np.cos(t)) ** 0.75 * (0.64 + 0.22 * np.sin(t) - 0.10 * np.cos(2 * t))
    y_l = 1.08 * np.sin(t) + 0.05 * np.cos(t)
    x_l *= (0.85 + 0.20 * (1 - (np.abs(np.sin(t))) ** 1.8))
    mask_in = np.cos(t) > 0
    x_l[mask_in] = -0.02 - 0.05 * (1 - np.abs(np.sin(t[mask_in])) ** 3)
    x_l[~mask_in] = -0.03 - (0.68 + 0.12 * np.sin(t[~mask_in] - 0.4)) * (np.abs(np.cos(t[~mask_in])) ** 0.52)

    # Mirror for right lobe
    x_r = -x_l
    y_r = y_l

    # Filled lobes & clip paths
    lobe_l = mpatches.Polygon(np.column_stack([x_l, y_l]), closed=True, facecolor="#FFFFFF", edgecolor="#383838", linewidth=1.35, zorder=2)
    lobe_r = mpatches.Polygon(np.column_stack([x_r, y_r]), closed=True, facecolor="#FFFFFF", edgecolor="#383838", linewidth=1.35, zorder=2)
    ax.add_patch(lobe_l)
    ax.add_patch(lobe_r)

    # Highlighted outer sector patch on selected side
    sx = -1.0 if side == "left" else 1.0
    ang_p = np.linspace(0, 2 * np.pi, 100)
    px = sx * (0.46 + 0.22 * np.cos(ang_p) + 0.04 * np.sin(2 * ang_p))
    py = 0.06 + 0.52 * np.sin(ang_p)
    target_lobe = lobe_l if side == "left" else lobe_r
    shade = mpatches.Polygon(np.column_stack([px, py]), closed=True, facecolor=shade_col, edgecolor="none", alpha=0.88, zorder=2.5)
    shade.set_clip_path(target_lobe)
    ax.add_patch(shade)

    # Stylized contour ridges inside both chambers (clipped cleanly inside lobes)
    contour_defs = [
        ([-0.14, -0.32, -0.52], [0.76, 0.70, 0.60]),
        ([-0.10, -0.28, -0.56], [0.45, 0.37, 0.27]),
        ([-0.08, -0.34, -0.60], [0.15, 0.07, 0.01]),
        ([-0.10, -0.32, -0.58], [-0.15, -0.23, -0.29]),
        ([-0.14, -0.35, -0.52], [-0.46, -0.52, -0.58]),
        ([-0.18, -0.36], [-0.74, -0.82]),
    ]
    for xs, ys in contour_defs:
        xs_arr = np.array(xs)
        ys_arr = np.array(ys)
        ln_l, = ax.plot(xs_arr, ys_arr, color="#4A4A4A", linewidth=0.85, solid_capstyle="round", zorder=3)
        ln_l.set_clip_path(lobe_l)
        ln_r, = ax.plot(-xs_arr, ys_arr, color="#4A4A4A", linewidth=0.85, solid_capstyle="round", zorder=3)
        ln_r.set_clip_path(lobe_r)
    for sgn, clip_p in ((-1, lobe_l), (1, lobe_r)):
        ys_v = np.linspace(-0.82, 0.85, 30)
        xs_v = sgn * (0.20 + 0.06 * np.sin(ys_v * 3.8))
        ln_v, = ax.plot(xs_v, ys_v, color="#4A4A4A", linewidth=0.75, zorder=3)
        ln_v.set_clip_path(clip_p)

    # Redraw crisp outer contour over shading
    ax.plot(x_l, y_l, color="#383838", linewidth=1.35, zorder=4)
    ax.plot(x_r, y_r, color="#383838", linewidth=1.35, zorder=4)

    ax.text(-0.42, 1.32, "左", ha="center", va="center", fontsize=10.2, color="#111111")
    ax.text(0.42, 1.32, "右", ha="center", va="center", fontsize=10.2, color="#111111")


def _draw_side_view_icon(fig, rect, zone="front_low", shade_col="#B8B8B8"):
    """Abstract side-view curved shell schematic icon (desensitized)."""
    ax = fig.add_axes(rect)
    ax.set_xlim(-1.42, 1.42)
    ax.set_ylim(-0.98, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")

    # Smooth shell outer contour (Bezier closed curve)
    verts = [
        (-1.22, -0.18),
        (-1.20, 0.45), (-0.60, 0.86), (0.15, 0.88),
        (0.85, 0.84), (1.28, 0.44), (1.25, -0.10),
        (1.22, -0.32), (0.85, -0.45), (0.48, -0.40),
        (0.18, -0.44), (-0.28, -0.68), (-0.68, -0.78),
        (-1.05, -0.68), (-1.24, -0.42), (-1.22, -0.18),
    ]
    codes = [MplPath.MOVETO] + [MplPath.CURVE4] * 15
    shell_path = MplPath(verts, codes)
    shell_patch = mpatches.PathPatch(shell_path, facecolor="#FFFFFF", edgecolor="#383838", linewidth=1.35, zorder=2)
    ax.add_patch(shell_patch)

    # Lower secondary base arc
    verts_b = [
        (-0.22, -0.48), (0.05, -0.78), (0.58, -0.76), (0.78, -0.40)
    ]
    base_patch = mpatches.PathPatch(
        MplPath(verts_b, [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]),
        facecolor="#FFFFFF", edgecolor="#383838", linewidth=1.15, zorder=1.5
    )
    ax.add_patch(base_patch)

    # Highlighted sub-region patch
    if zone == "front_low":
        patch_el = mpatches.Ellipse((-0.34, -0.40), 0.72, 0.24, angle=24, facecolor=shade_col, edgecolor="none", alpha=0.92, zorder=2.5)
    elif zone == "rear_low":
        patch_el = mpatches.Ellipse((0.28, -0.18), 0.76, 0.30, angle=18, facecolor=shade_col, edgecolor="none", alpha=0.92, zorder=2.5)
    else:  # rear_high
        patch_el = mpatches.Ellipse((-0.46, 0.36), 0.42, 0.56, angle=-14, facecolor=shade_col, edgecolor="none", alpha=0.92, zorder=2.5)
    patch_el.set_clip_path(shell_patch)
    ax.add_patch(patch_el)

    # Smooth internal flow lines (clipped cleanly inside shell contour)
    lines = [
        ([-0.75, -0.25, 0.35, 0.78], [-0.36, -0.14, 0.05, 0.16]),
        ([-0.52, -0.05, 0.42, 0.88], [-0.54, -0.34, -0.16, -0.06]),
        ([-0.82, -0.60, -0.40], [0.12, 0.35, 0.62]),
        ([-0.38, -0.18, -0.02], [0.18, 0.48, 0.72]),
        ([0.08, 0.28, 0.42], [0.22, 0.50, 0.70]),
        ([0.48, 0.72, 0.92], [0.16, 0.34, 0.46]),
    ]
    for xs, ys in lines:
        t = np.linspace(0, 1, len(xs))
        tf = np.linspace(0, 1, 30)
        xf = np.interp(tf, t, xs)
        yf = np.interp(tf, t, ys)
        ln, = ax.plot(xf, yf, color="#4A4A4A", linewidth=0.82, solid_capstyle="round", zorder=3)
        ln.set_clip_path(shell_patch)

    # Crisp re-stroke of outer contour
    ax.add_patch(mpatches.PathPatch(shell_path, facecolor="none", edgecolor="#383838", linewidth=1.35, zorder=4))


def _draw_radar(
    fig, cx, cy, size, values, spoke_colors, fill_color, edge_color,
    is_recolor=False, show_axis_labels=False, show_scale_info=False, axis_labels=None
):
    ax = fig.add_axes([cx - size / 2, cy - size / 2, size, size])
    ax.set_xlim(-1.62, 1.62)
    ax.set_ylim(-1.62, 1.62)
    ax.set_aspect("equal")
    ax.axis("off")

    # Concentric circles at 0.5, 1.0, 1.5
    for r, ec, lw in [(0.5, "#B0B0B0", 0.9), (1.0, "#B0B0B0", 0.9), (1.5, "#111111", 1.15)]:
        ax.add_patch(mpatches.Circle((0, 0), r, fill=False, edgecolor=ec, linewidth=lw, zorder=1))

    # 8 radial spokes: angles 0, 45, 90, 135, 180, 225, 270, 315 deg
    angles = np.deg2rad([0, 45, 90, 135, 180, 225, 270, 315])
    for ang, sc in zip(angles, spoke_colors):
        ax.plot([0, 1.5 * np.cos(ang)], [0, 1.5 * np.sin(ang)], color=sc, linewidth=1.35, zorder=2)

    # Radar polygon
    vals = np.asarray(values, dtype=float)
    xs = vals * np.cos(angles)
    ys = vals * np.sin(angles)
    poly_x = np.append(xs, xs[0])
    poly_y = np.append(ys, ys[0])
    alpha_val = 0.52 if is_recolor else 0.72
    ax.fill(poly_x, poly_y, facecolor=fill_color, edgecolor="none", alpha=alpha_val, zorder=3)
    ax.plot(poly_x, poly_y, color=edge_color, linewidth=1.75, solid_joinstyle="round", zorder=4)

    # Axis labels (only on top-middle radar)
    if show_axis_labels and axis_labels:
        # (angle_deg, ha, va, radius_offset)
        pos_cfg = [
            (0, "left", "center", 1.60),
            (45, "left", "bottom", 1.60),
            (90, "center", "bottom", 1.60),
            (135, "right", "bottom", 1.60),
            (180, "right", "center", 1.62),
            (225, "right", "top", 1.60),
            (270, "center", "top", 1.62),
            (315, "left", "top", 1.60),
        ]
        for (adeg, ha, va, roff), txt in zip(pos_cfg, axis_labels):
            ar = np.deg2rad(adeg)
            ax.text(
                roff * np.cos(ar), roff * np.sin(ar), txt,
                ha=ha, va=va, fontsize=9.2, color="#111111", linespacing=1.08, clip_on=False
            )

    # Scale labels & arrows (only on top-right radar)
    if show_scale_info:
        ax.text(0.10, -0.52, "0.5", ha="left", va="center", fontsize=8.8, color="#111111", zorder=6)
        ax.text(0.10, -1.03, "1.0", ha="left", va="center", fontsize=8.8, color="#111111", zorder=6)
        ax.text(0.10, -1.58, "1.5", ha="left", va="top", fontsize=8.8, color="#111111", zorder=6)
        ax.text(-0.78, -1.80, "$z$ 分数", ha="center", va="top", fontsize=9.8, color="#111111", clip_on=False)

        # Two crisp pointer arrows for higher/lower selectivity
        ax.annotate(
            "", xy=(-1.36, -0.48), xytext=(-1.64, -0.68),
            arrowprops=dict(arrowstyle="->", color="#B0B0B0", lw=1.25),
            annotation_clip=False
        )
        ax.text(-1.66, -0.62, "高选择性", ha="right", va="center", fontsize=8.8, color="#111111", clip_on=False)

        ax.annotate(
            "", xy=(-0.54, -0.44), xytext=(-1.56, -1.16),
            arrowprops=dict(arrowstyle="->", color="#B0B0B0", lw=1.25),
            annotation_clip=False
        )
        ax.text(-1.60, -1.16, "低选择性", ha="right", va="center", fontsize=8.8, color="#111111", clip_on=False)


def _draw_boxplot_panel(fig, rect, groups, labels, brackets, dot_col, median_col, y_max=1.38):
    ax = fig.add_axes(rect)
    rng_positions = np.arange(1, len(groups) + 1)

    for i, (pos, vals) in enumerate(zip(rng_positions, groups)):
        q25, q50, q75 = np.percentile(vals, [25, 50, 75])
        iqr = q75 - q25
        low_w = max(np.min(vals), q25 - 1.5 * iqr)
        high_w = min(np.max(vals), q75 + 1.5 * iqr)
        # Keep whisker bounds faithful to reference visual range
        bw = 0.24
        # Whiskers
        ax.plot([pos, pos], [low_w, q25], color="#1A1A1A", linewidth=1.0, zorder=3)
        ax.plot([pos, pos], [q75, high_w], color="#1A1A1A", linewidth=1.0, zorder=3)
        ax.plot([pos - bw * 0.36, pos + bw * 0.36], [low_w, low_w], color="#1A1A1A", linewidth=1.0, zorder=3)
        ax.plot([pos - bw * 0.36, pos + bw * 0.36], [high_w, high_w], color="#1A1A1A", linewidth=1.0, zorder=3)
        # Box
        box = mpatches.Rectangle((pos - bw / 2, q25), bw, iqr, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=1.05, alpha=0.85, zorder=2.8)
        ax.add_patch(box)
        # Thick yellow-green median bar
        ax.plot([pos - bw / 2 - 0.015, pos + bw / 2 + 0.015], [q50, q50], color=median_col, linewidth=3.4, solid_capstyle="butt", zorder=4)

        # Jittered scatter points
        rng = np.random.default_rng(860 + i * 37 + len(groups) * 11)
        jitter = rng.uniform(-0.085, 0.085, size=len(vals))
        ax.scatter(pos + jitter, vals, s=7.5, color=dot_col, alpha=0.68, edgecolors="none", zorder=2.0)

    # Significance brackets
    for x1, x2, y_b, star in brackets:
        ax.plot([x1, x2], [y_b, y_b], color="#B0B0B0", linewidth=1.15, zorder=5)
        ax.text(0.5 * (x1 + x2), y_b + 0.01, star, ha="center", va="bottom", fontsize=11.0, color="#A8A8A8", zorder=5)

    # Right-side selectivity arrows (rotated vertical labels inside right edge)
    x_arr = len(groups) + 0.62
    ax.annotate("", xy=(x_arr, 1.08), xytext=(x_arr, 0.72), arrowprops=dict(arrowstyle="->", color="#B0B0B0", lw=1.2))
    ax.text(x_arr + 0.14, 0.90, "高选择性", rotation=90, ha="left", va="center", fontsize=8.8, color="#111111")

    ax.annotate("", xy=(x_arr, 0.16), xytext=(x_arr, 0.52), arrowprops=dict(arrowstyle="->", color="#B0B0B0", lw=1.2))
    ax.text(x_arr + 0.14, 0.34, "低选择性", rotation=90, ha="left", va="center", fontsize=8.8, color="#111111")

    ax.set_xlim(0.35, len(groups) + 1.10)
    ax.set_ylim(-0.03, y_max)
    ax.set_xticks(rng_positions)
    ax.set_xticklabels(labels, rotation=42, ha="right", rotation_mode="anchor", fontsize=9.8, color="#111111")
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["0", "1"], fontsize=9.8, color="#111111")
    ax.set_ylabel("$z$ 分数", fontsize=10.6, color="#111111", labelpad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", length=3.5, width=0.85, color="#222222", pad=4)


def _synth_scores(seed, n, mean_log, sigma_log, scale=1.0, low=0.06, high=1.32, outlier_hi=None):
    rng = np.random.default_rng(seed)
    vals = np.exp(rng.normal(mean_log, sigma_log, size=n)) * scale
    vals = np.clip(vals, low, high)
    if outlier_hi is not None:
        idx = rng.choice(n, size=len(outlier_hi), replace=False)
        vals[idx] = outlier_hi
    return vals


def build_figure():
    cols = _resolve_colors()
    # Reference: 1545 x 1697 -> AR = 0.9104
    fig = plt.figure(figsize=(8.6, 9.45), facecolor="#FFFFFF")

    # Full-figure overlay axis for panel labels, headers, braces, swatches, and aspect lock
    ax_ov = fig.add_axes([0, 0, 1, 1])
    ax_ov.set_xlim(0, 1)
    ax_ov.set_ylim(0, 1)
    ax_ov.axis("off")
    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches="tight"
    ax_ov.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0)

    # Panel labels & top header
    fig.text(0.012, 0.985, "a", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.305, 0.982, "具有选择性的全部响应单元", fontsize=11.0, ha="center", va="top", color="#111111")
    fig.text(0.012, 0.625, "b", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")

    # ── Panel a: 6 Double-ring Donut Charts ────────────────────────────────────
    # Coordinates converted from bottom-up y (reference top-down ~0.098 -> bottom-up ~0.902)
    donut_specs = [
        # (cx, outer_left_segs, outer_right_segs, inner_fracs [dark, light, mid], label)
        (0.088, [34, 48, 32, 46], [58, 34, 30, 52], [0.41, 0.24, 0.35], "层级深度"),
        (0.220, [36, 38, 22, 34, 24], [62, 22, 46, 40], [0.40, 0.22, 0.38], "闭合阶数"),
        (0.355, [42, 30, 18, 48], [86, 22, 62], [0.36, 0.26, 0.38], "构成单元"),
        (0.490, [40, 52, 36], [68, 32, 42, 44], [0.37, 0.23, 0.40], "类别标签"),
        (0.728, [18, 48, 56], [42, 24, 38, 34, 32], [0.39, 0.23, 0.38], "依赖关系"),
        (0.862, [46, 20, 42, 22], [68, 22, 44, 36], [0.39, 0.22, 0.39], "依赖深度"),
    ]
    for i, (cx, l_segs, r_segs, in_fr, lbl) in enumerate(donut_specs):
        _draw_donut(
            fig, cx, 0.905, 0.128, l_segs, r_segs, in_fr,
            cols["light"][i], cols["dark"][i], cols["inner"], lbl
        )

    # ── Panel a: Legend row (Outer circle: groups | Inner circle: sub-regions) ─
    fig.text(0.042, 0.778, "外环：样本分组", fontsize=10.2, ha="left", va="bottom", color="#111111")
    fig.text(0.478, 0.778, "内环：子区域", fontsize=10.2, ha="left", va="bottom", color="#111111")

    # Left group legend pie & brace & 6 light swatches
    fig.text(0.125, 0.726, "左侧组\n$n$ = 122/254", fontsize=9.6, ha="right", va="center", color="#111111", linespacing=1.22)
    _draw_legend_pie(fig, 0.168, 0.726, 0.080, 122.0 / 254.0, cols["pie_solid"], edge_color="#7A7A7A")
    _draw_brace(ax_ov, 0.058, 0.206, 0.674, height=0.011, lw=1.35)
    for k, sw_c in enumerate(cols["sw_light"]):
        rect_sw = mpatches.Rectangle((0.062 + k * 0.0246, 0.640), 0.0185, 0.0190, facecolor=sw_c, edgecolor="none")
        ax_ov.add_patch(rect_sw)

    # Right group legend pie & brace & 6 dark swatches
    fig.text(0.340, 0.726, "右侧组\n$n$ = 167/325", fontsize=9.6, ha="right", va="center", color="#111111", linespacing=1.22)
    _draw_legend_pie(fig, 0.384, 0.726, 0.080, 167.0 / 325.0, cols["pie_solid"], edge_color="#7A7A7A")
    _draw_brace(ax_ov, 0.275, 0.423, 0.674, height=0.011, lw=1.35)
    for k, sw_c in enumerate(cols["sw_dark"]):
        rect_sw = mpatches.Rectangle((0.279 + k * 0.0246, 0.640), 0.0185, 0.0190, facecolor=sw_c, edgecolor="none")
        ax_ov.add_patch(rect_sw)

    # Inner circle legend pies (3 sub-regions)
    inner_items = [
        (0.556, 0.598, "前区通道\n$n$ = 115/241", 115.0 / 241.0, cols["inner"][0]),
        (0.728, 0.770, "后上通道\n$n$ = 33/66", 33.0 / 66.0, cols["inner"][1]),
        (0.908, 0.950, "后下通道\n$n$ = 141/272", 141.0 / 272.0, cols["inner"][2]),
    ]
    for tx, px, txt, frac, ic in inner_items:
        fig.text(tx, 0.726, txt, fontsize=9.6, ha="right", va="center", color="#111111", linespacing=1.22)
        _draw_legend_pie(fig, px, 0.726, 0.072, frac, ic, edge_color="#8C8C8C")

    # ── Panel b (top row): Boxplot Left vs Right + 2 Top-view icons + 2 Radars ─
    g_left = _synth_scores(101, 118, np.log(0.41), 0.42, low=0.14, high=1.16, outlier_hi=[1.02, 1.09, 1.15])
    g_right = _synth_scores(202, 152, np.log(0.35), 0.50, low=0.07, high=1.26, outlier_hi=[1.12, 1.24, 1.26])
    _draw_boxplot_panel(
        fig,
        rect=[0.076, 0.414, 0.168, 0.198],
        groups=[g_left, g_right],
        labels=["左侧组", "右侧组"],
        brackets=[(1, 2, 1.29, "*")],
        dot_col=cols["dot"],
        median_col=cols["median"],
        y_max=1.38,
    )

    # Spoke colors for radar plots (0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°)
    spoke_cols = [
        cols["light"][0],  # 0° 层级深度 (blue)
        cols["light"][1],  # 45° 闭合阶数 (orange)
        cols["light"][2],  # 90° 构成单元 (green)
        cols["light"][3],  # 135° 类别标签 (red)
        cols["spoke_gray"],  # 180° 位置特征 (gray)
        cols["spoke_gray"],  # 225° 基频特征 (gray)
        cols["dark"][4],   # 270° 依赖关系 (brown)
        cols["dark"][5],   # 315° 依赖深度 (purple)
    ]
    radar_axis_labels = [
        "层级\n深度",
        "闭合\n阶数",
        "构成单元",
        "类别\n标签",
        "位置特征",
        "基频特征",
        "依赖关系",
        "依赖\n深度",
    ]

    # Top-middle schematic + radar (Left group)
    _draw_top_view_icon(fig, [0.278, 0.498, 0.110, 0.122], side="left", shade_col=cols["icon_shade"])
    fig.text(0.388, 0.598, "左侧组", fontsize=10.2, ha="left", va="center", color="#111111")
    _draw_radar(
        fig, 0.506, 0.452, 0.228,
        values=[0.84, 1.25, 1.12, 0.90, 0.72, 0.58, 0.96, 0.56],
        spoke_colors=spoke_cols,
        fill_color=cols["radar_fill"],
        edge_color=cols["radar_edge"],
        is_recolor=cols["is_recolor"],
        show_axis_labels=True,
        show_scale_info=False,
        axis_labels=radar_axis_labels,
    )

    # Top-right schematic + radar (Right group)
    _draw_top_view_icon(fig, [0.726, 0.498, 0.110, 0.122], side="right", shade_col=cols["icon_shade"])
    fig.text(0.836, 0.598, "右侧组", fontsize=10.2, ha="left", va="center", color="#111111")
    _draw_radar(
        fig, 0.888, 0.452, 0.228,
        values=[0.64, 1.10, 1.15, 0.52, 0.48, 0.30, 0.70, 0.90],
        spoke_colors=spoke_cols,
        fill_color=cols["radar_fill"],
        edge_color=cols["radar_edge"],
        is_recolor=cols["is_recolor"],
        show_axis_labels=False,
        show_scale_info=True,
    )

    # ── Panel b (bottom row): Boxplot 3 sub-regions + 3 Side-view icons + 3 Radars ─
    g_front = _synth_scores(303, 98, np.log(0.32), 0.38, low=0.11, high=1.08, outlier_hi=[0.88, 1.02, 1.05])
    g_low_r = _synth_scores(404, 128, np.log(0.39), 0.52, low=0.07, high=1.28, outlier_hi=[1.10, 1.18, 1.25])
    g_high_r = _synth_scores(505, 34, np.log(0.62), 0.36, low=0.18, high=1.10, outlier_hi=[1.02, 1.08])
    _draw_boxplot_panel(
        fig,
        rect=[0.068, 0.088, 0.214, 0.205],
        groups=[g_front, g_low_r, g_high_r],
        labels=["前区通道", "后下通道", "后上通道"],
        brackets=[
            (1.0, 1.94, 1.23, "*"),
            (2.06, 3.0, 1.23, "**"),
            (1.0, 3.0, 1.40, "***"),
        ],
        dot_col=cols["dot"],
        median_col=cols["median"],
        y_max=1.52,
    )

    sub_specs = [
        (0.456, "前区通道", "front_low", [0.40, 1.22, 0.72, 0.32, 0.60, 0.44, 0.72, 0.76]),
        (0.668, "后下通道", "rear_low",  [0.62, 1.20, 1.48, 0.58, 0.60, 0.46, 0.64, 0.86]),
        (0.880, "后上通道", "rear_high", [0.88, 1.00, 1.10, 1.38, 1.02, 0.70, 1.40, 1.06]),
    ]
    for cx, title, zcode, vals in sub_specs:
        fig.text(cx - 0.056, 0.272, title, fontsize=9.8, ha="right", va="center", color="#111111")
        _draw_side_view_icon(fig, [cx - 0.052, 0.208, 0.132, 0.095], zone=zcode, shade_col=cols["icon_shade"])
        _draw_radar(
            fig, cx, 0.124, 0.202,
            values=vals,
            spoke_colors=spoke_cols,
            fill_color=cols["radar_fill"],
            edge_color=cols["radar_edge"],
            is_recolor=cols["is_recolor"],
            show_axis_labels=False,
            show_scale_info=False,
        )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    build_figure()
