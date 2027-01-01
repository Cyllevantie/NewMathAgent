# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon, Rectangle, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.ticker import FixedLocator, FixedFormatter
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


def _mix_with_white(color, weight_color=0.45):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(np.clip(rgb * weight_color + (1.0 - weight_color), 0.0, 1.0))


def _darken(color, factor=0.72):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _is_recolor_mode():
    return any(
        os.environ.get(k, "").strip()
        for k in ("NMA_FIG_PALETTE", "NMA_FIG_CUSTOM_COLORS", "NMA_FIG_CMAP")
    )


def _resolve_colors():
    """Return default reference palette or theme-recolored palette."""
    default_curves = {
        "fa": "#F38F9B",   # pink - ascending
        "md": "#D8B471",   # ochre/tan - descending
        "ad": "#A3C17B",   # sage olive - descending
        "rd": "#6BC0AB",   # teal mint - descending
        "vol": "#62B3C5",  # sky cyan - ascending
        "sa": "#96A8F2",   # periwinkle - ascending
        "len": "#ED7DE0",  # orchid magenta - ascending
    }
    default_theme = {
        "bar_dash_fc": "#F7D3D5",
        "bar_dash_ec": "#C3999C",
        "bar_solid_fc": "#F8E0E1",
        "bar_solid_ec": "#232323",
        "wedge_fc": "#E1EFF4",
        "wedge_ec": "#8E9CA1",
        "wedge_div": "#9AAAB0",
        "legend_box_dash_fc": "#F7D3D5",
        "legend_box_dash_ec": "#C3999C",
        "legend_box_solid_fc": "#FFFFFF",
        "legend_box_solid_ec": "#1F1F1F",
        "legend_box_blue_fc": "#DFEEF3",
        "legend_box_blue_ec": "#8E9CA1",
        "stream_colors": ["#44C86E", "#4A7FE6", "#D95FBD", "#63C5BA"],
    }

    if not _is_recolor_mode():
        return default_curves, default_theme

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name and not (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    ):
        cmap = plt.get_cmap(cmap_name)
        pal = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 7)]
    else:
        raw_pal = list(get_palette("auto"))
        if len(raw_pal) < 7:
            cmap = plt.get_cmap("viridis" if not cmap_name else cmap_name)
            while len(raw_pal) < 7:
                raw_pal.append(mcolors.to_hex(cmap(len(raw_pal) / 7.0)))
        pal = raw_pal[:7]

    keys = ["fa", "md", "ad", "rd", "vol", "sa", "len"]
    curves = {k: pal[i] for i, k in enumerate(keys)}

    c_bar = pal[0]
    c_solid = pal[1]
    c_wedge = pal[2]
    theme = {
        "bar_dash_fc": _mix_with_white(c_bar, 0.42),
        "bar_dash_ec": _darken(c_bar, 0.72),
        "bar_solid_fc": _mix_with_white(c_solid, 0.36),
        "bar_solid_ec": "#1F1F1F",
        "wedge_fc": _mix_with_white(c_wedge, 0.44),
        "wedge_ec": _darken(c_wedge, 0.68),
        "wedge_div": _darken(c_wedge, 0.60),
        "legend_box_dash_fc": _mix_with_white(c_bar, 0.42),
        "legend_box_dash_ec": _darken(c_bar, 0.72),
        "legend_box_solid_fc": "#FFFFFF",
        "legend_box_solid_ec": "#1F1F1F",
        "legend_box_blue_fc": _mix_with_white(c_wedge, 0.44),
        "legend_box_blue_ec": _darken(c_wedge, 0.68),
        "stream_colors": [pal[0], pal[2], pal[4], pal[6]],
    }
    return curves, theme


def _curve_ascending(age, age_min, age_max, age_peak, y_end, p_left=1.85, p_right=1.95):
    u_min = np.log10(age_min)
    u_max = np.log10(age_max)
    s = (np.log10(age) - u_min) / (u_max - u_min)
    s_p = (np.log10(age_peak) - u_min) / (u_max - u_min)
    y = np.empty_like(s)
    left = s <= s_p
    y[left] = 100.0 * (1.0 - np.power(np.clip((s_p - s[left]) / max(s_p, 1e-6), 0.0, 1.0), p_left))
    y[~left] = 100.0 - (100.0 - y_end) * np.power(
        np.clip((s[~left] - s_p) / max(1.0 - s_p, 1e-6), 0.0, 1.0), p_right
    )
    return y


def _curve_descending(age, age_min, age_max, age_trough, y_end, p_left=3.0, p_right=2.5):
    u_min = np.log10(age_min)
    u_max = np.log10(age_max)
    s = (np.log10(age) - u_min) / (u_max - u_min)
    s_m = (np.log10(age_trough) - u_min) / (u_max - u_min)
    y = np.empty_like(s)
    left = s <= s_m
    y[left] = 100.0 * np.power(np.clip((s_m - s[left]) / max(s_m, 1e-6), 0.0, 1.0), p_left)
    y[~left] = y_end * np.power(
        np.clip((s[~left] - s_m) / max(1.0 - s_m, 1e-6), 0.0, 1.0), p_right
    )
    return y


def _draw_manifold_inset(ax_parent, bounds, variant, stream_colors, seed=42):
    """Draw a clean, domain-desensitized translucent 3D manifold shell with curved streamline bundle."""
    iax = ax_parent.inset_axes(bounds)
    iax.set_xlim(-1.25, 1.25)
    iax.set_ylim(-1.05, 1.05)
    iax.set_aspect("equal")
    iax.axis("off")

    # Smooth translucent 3D outer shell (rounded organic ellipsoid/hull, non-biological)
    theta = np.linspace(0, 2 * np.pi, 240)
    rx = 1.02 + 0.05 * np.cos(2 * theta - 0.3) - 0.03 * np.sin(3 * theta)
    ry = 0.72 + 0.06 * np.sin(theta) + 0.04 * np.cos(2 * theta + 0.5)
    sx = rx * np.cos(theta)
    sy = ry * np.sin(theta) + 0.02

    # Layered soft glass-shell shading
    outer = Polygon(
        np.column_stack([sx, sy]),
        closed=True,
        facecolor="#EAECEF",
        edgecolor="#AEB4BA",
        linewidth=0.85,
        alpha=0.52,
        zorder=1,
    )
    iax.add_patch(outer)

    # Inner soft highlight & depth lobe
    inner_1 = Polygon(
        np.column_stack([sx * 0.86 - 0.05, sy * 0.82 + 0.05]),
        closed=True,
        facecolor="#F6F7F9",
        edgecolor="#C8CDD3",
        linewidth=0.45,
        alpha=0.48,
        zorder=2,
    )
    iax.add_patch(inner_1)

    # Faint translucent contour rings for 3D depth cue
    for scale, ox, oy, al in ((0.68, 0.08, -0.06, 0.25), (0.48, -0.18, 0.10, 0.22)):
        cx = sx * scale + ox
        cy = sy * scale + oy
        iax.plot(cx, cy, color="#B6BCC2", lw=0.45, alpha=al, zorder=2)

    # Lower subtle shadow pod to balance composition
    pod_t = np.linspace(0, 2 * np.pi, 100)
    px = 0.34 * np.cos(pod_t) + 0.26
    py = 0.20 * np.sin(pod_t) - 0.44
    pod = Polygon(
        np.column_stack([px, py]),
        closed=True,
        facecolor="#DDE1E5",
        edgecolor="#B2B8BE",
        linewidth=0.55,
        alpha=0.46,
        zorder=2,
    )
    iax.add_patch(pod)

    # Curved multi-color streamline bundle inside the shell
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, 60)

    if variant == "compact_arch":
        n_lines = 78
        for i in range(n_lines):
            # Compact curved arch-loop bundle on right-center of shell
            spread = rng.normal(0.0, 0.095)
            phase = rng.uniform(-0.08, 0.08)
            x = -0.30 + 0.86 * t + 0.12 * np.sin(np.pi * t) * spread * 4.0 + phase * 0.4
            y = -0.10 + 0.40 * np.sin(np.pi * (t * 0.96 + 0.02)) + spread * (0.75 + 0.55 * t)
            # Some streamlines flare gently downward on right tail
            if i % 4 == 0:
                y -= 0.34 * np.power(np.clip((t - 0.48) / 0.52, 0.0, 1.0), 1.8)
            elif i % 7 == 0:
                x -= 0.14 * np.power(t, 2.0)
                y -= 0.18 * t

            # Segment-level orientation-based coloring for crisp 3D direction-map look
            dx = np.gradient(x)
            dy = np.gradient(y)
            ang = np.abs(np.arctan2(dy, dx)) / (np.pi / 2.0)  # 0=horiz, 1=vert
            pts = np.column_stack([x, y]).reshape(-1, 1, 2)
            segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
            seg_ang = 0.5 * (ang[:-1] + ang[1:])
            c0 = np.array(mcolors.to_rgb(stream_colors[0]))  # horiz (green)
            c1 = np.array(mcolors.to_rgb(stream_colors[1]))  # oblique (blue)
            c2 = np.array(mcolors.to_rgb(stream_colors[2]))  # steep/tail (magenta)
            seg_colors = np.zeros((len(segs), 4))
            for k, a in enumerate(seg_ang):
                if a < 0.42:
                    w = a / 0.42
                    rgb = (1.0 - w) * c0 + w * c1
                else:
                    w = min((a - 0.42) / 0.48, 1.0)
                    rgb = (1.0 - w) * c1 + w * c2
                if i % 9 == 0:
                    rgb = 0.55 * rgb + 0.45 * np.array(mcolors.to_rgb(stream_colors[3]))
                seg_colors[k, :3] = rgb
                seg_colors[k, 3] = 0.46
            lc = LineCollection(segs, colors=seg_colors, linewidths=0.65, capstyle="round", zorder=3)
            iax.add_collection(lc)
    else:
        n_lines = 86
        for i in range(n_lines):
            # Wider gently arched longitudinal stream bundle spanning the shell
            spread = rng.normal(0.0, 0.09)
            u_shift = rng.uniform(-0.09, 0.09)
            x = -0.74 + 1.46 * t + u_shift * 0.5
            y = 0.06 + 0.25 * np.sin(np.pi * t) + spread * (0.65 + 0.5 * (1.0 - np.sin(np.pi * t)))
            if i % 3 == 0:
                # Subtle anterior/posterior fan flare
                y -= 0.16 * np.power(np.clip((0.28 - t) / 0.28, 0.0, 1.0), 1.7)
            if i % 5 == 0:
                y += 0.18 * np.power(np.clip((t - 0.68) / 0.32, 0.0, 1.0), 1.5)
            if i % 6 == 0:
                y -= 0.20 * np.power(np.clip((t - 0.72) / 0.28, 0.0, 1.0), 1.6)

            dx = np.gradient(x)
            dy = np.gradient(y)
            ang = np.abs(np.arctan2(dy, dx)) / (np.pi / 2.0)
            pts = np.column_stack([x, y]).reshape(-1, 1, 2)
            segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
            seg_ang = 0.5 * (ang[:-1] + ang[1:])
            c0 = np.array(mcolors.to_rgb(stream_colors[0]))
            c1 = np.array(mcolors.to_rgb(stream_colors[1]))
            c2 = np.array(mcolors.to_rgb(stream_colors[2]))
            seg_colors = np.zeros((len(segs), 4))
            for k, a in enumerate(seg_ang):
                if a < 0.35:
                    w = a / 0.35
                    rgb = (1.0 - w) * c0 + w * c2
                else:
                    w = min((a - 0.35) / 0.50, 1.0)
                    rgb = (1.0 - w) * c2 + w * c1
                if i % 8 == 0:
                    rgb = 0.55 * rgb + 0.45 * np.array(mcolors.to_rgb(stream_colors[3]))
                seg_colors[k, :3] = rgb
                seg_colors[k, 3] = 0.44
            lc = LineCollection(segs, colors=seg_colors, linewidths=0.60, capstyle="round", zorder=3)
            iax.add_collection(lc)


def _draw_zigzag_wedge(ax, x_start, x_end, y_center, half_h_left, half_h_right,
                       facecolor, edgecolor, div_color, zigzag_side=None,
                       dividers=None, label="", label_align="left", label_x=None):
    """Draw a tapered polygon wedge in log-x data coordinates with optional zigzag end cap."""
    u0, u1 = np.log10(x_start), np.log10(x_end)
    n_teeth = 4
    amp_u = 0.022  # subtle zigzag width in log10 units

    top_pts = [(u0, y_center + half_h_left), (u1, y_center + half_h_right)]
    bot_pts = [(u1, y_center - half_h_right), (u0, y_center - half_h_left)]

    verts_u_y = []
    if zigzag_side == "left":
        ys = np.linspace(y_center - half_h_left, y_center + half_h_left, 2 * n_teeth + 1)
        for idx, yy in enumerate(ys):
            uu = u0 - amp_u if (idx % 2 == 1) else u0 + amp_u * 0.35
            verts_u_y.append((uu, yy))
        verts_u_y.append(top_pts[1])
        verts_u_y.append(bot_pts[0])
    elif zigzag_side == "right":
        verts_u_y.append(bot_pts[1])
        verts_u_y.append(top_pts[0])
        ys = np.linspace(y_center + half_h_right, y_center - half_h_right, 2 * n_teeth + 1)
        for idx, yy in enumerate(ys):
            uu = u1 + amp_u if (idx % 2 == 1) else u1 - amp_u * 0.35
            verts_u_y.append((uu, yy))
    else:
        verts_u_y = [bot_pts[1], top_pts[0], top_pts[1], bot_pts[0]]

    verts_xy = [(10.0 ** uu, yy) for uu, yy in verts_u_y]
    poly = Polygon(
        verts_xy,
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=0.72,
        zorder=2,
    )
    ax.add_patch(poly)

    # Subtle vertical reference dividers clipped smoothly inside wedge envelope
    if dividers:
        for d in dividers:
            ud = np.log10(d)
            if u0 < ud < u1:
                frac = (ud - u0) / (u1 - u0)
                hh = half_h_left * (1.0 - frac) + half_h_right * frac
                if hh > 0.04:
                    ax.plot(
                        [d, d],
                        [y_center - hh, y_center + hh],
                        color=div_color,
                        lw=0.65,
                        alpha=0.80,
                        zorder=3,
                    )

    if label:
        lx = label_x if label_x is not None else (x_start * 1.15 if label_align == "left" else x_end * 0.90)
        ax.text(
            lx,
            y_center,
            label,
            ha=label_align,
            va="center",
            fontsize=7.6,
            color="#1A1A1A",
            zorder=5,
        )


def _draw_open_right_rect(ax, x0, x1, y0, h, facecolor, edgecolor, lw=0.95, ls="-", zorder=3):
    """Draw a filled rectangle with left, top, and bottom edges (open on the right)."""
    rect = Rectangle(
        (x0, y0),
        x1 - x0,
        h,
        facecolor=facecolor,
        edgecolor="none",
        zorder=zorder,
    )
    ax.add_patch(rect)
    path = MplPath(
        [(x1, y0 + h), (x0, y0 + h), (x0, y0), (x1, y0)],
        [MplPath.MOVETO, MplPath.LINETO, MplPath.LINETO, MplPath.LINETO],
    )
    patch = PathPatch(path, facecolor="none", edgecolor=edgecolor, linewidth=lw, linestyle=ls, zorder=zorder + 0.2)
    ax.add_patch(patch)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    curves_pal, theme = _resolve_colors()

    fig = plt.figure(figsize=(7.5, 10.0), facecolor="#FFFFFF")

    # Lock exact aspect ratio (0.750 vs reference 0.751) even under bbox_inches="tight"
    fig.add_artist(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FEFEFE",
            linewidth=0.25,
            zorder=0,
        )
    )

    # Panel label 'a'
    fig.text(0.048, 0.949, "a", fontsize=15, fontweight="bold", color="#111111", ha="left", va="center")

    # Shared axis range (logarithmic period/age axis)
    age_min = 0.32
    age_max = 92.0
    x_ticks = [0.5, 2, 6, 18, 40, 80]
    x_tick_labels = ["0.5", "2", "6", "18", "40", "80"]
    ages = np.geomspace(age_min, age_max, 500)

    # Main layout boxes (balanced cleanly with crisp Nature whitespace)
    left, width = 0.138, 0.802
    ax_top = fig.add_axes([left, 0.598, width, 0.220])
    ax_bot = fig.add_axes([left, 0.358, width, 0.220])
    ax_tl = fig.add_axes([left, 0.148, width, 0.194])

    # Top Legend (2 rows matching original grouping & marker orientation)
    legend_row1 = [
        ("fa", "定向均值", "v"),
        ("md", "综合均值", "^"),
        ("ad", "轴向均值", "^"),
        ("rd", "径向均值", "^"),
    ]
    legend_row2 = [
        ("vol", "包络容积", "v"),
        ("sa", "表面积", "v"),
        ("len", "平均长度", "v"),
    ]

    leg_ax = fig.add_axes([0.10, 0.835, 0.84, 0.082])
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.axis("off")

    x_pos_r1 = [0.055, 0.285, 0.515, 0.745]
    for (key, label, mk), xp in zip(legend_row1, x_pos_r1):
        c = curves_pal[key]
        leg_ax.plot([xp, xp + 0.036], [0.70, 0.70], color=c, lw=3.2, solid_capstyle="butt")
        leg_ax.plot(
            xp + 0.058, 0.70, marker=mk, markersize=6.6,
            markerfacecolor=c, markeredgecolor="#1A1A1A", markeredgewidth=0.95,
        )
        leg_ax.text(xp + 0.082, 0.70, label, fontsize=10.2, color="#111111", va="center", ha="left")

    x_pos_r2 = [0.055, 0.285, 0.515]
    for (key, label, mk), xp in zip(legend_row2, x_pos_r2):
        c = curves_pal[key]
        leg_ax.plot([xp, xp + 0.036], [0.27, 0.27], color=c, lw=3.2, solid_capstyle="butt")
        leg_ax.plot(
            xp + 0.058, 0.27, marker=mk, markersize=6.6,
            markerfacecolor=c, markeredgecolor="#1A1A1A", markeredgewidth=0.95,
        )
        leg_ax.text(xp + 0.082, 0.27, label, fontsize=10.2, color="#111111", va="center", ha="left")

    # Curve definitions: (key, kind, opt_age, y_end, p_left, p_right)
    top_specs = [
        ("ad", "desc", 40.0, 23.0, 2.75, 2.55),
        ("md", "desc", 35.0, 12.0, 3.05, 2.40),
        ("rd", "desc", 31.0, 12.0, 3.45, 2.35),
        ("sa", "asc", 15.0, 61.0, 1.88, 1.95),
        ("vol", "asc", 15.8, 65.0, 1.90, 1.92),
        ("len", "asc", 18.6, 85.0, 1.80, 1.95),
        ("fa", "asc", 33.5, 88.0, 1.62, 1.95),
    ]

    bot_specs = [
        ("ad", "desc", 44.0, 16.0, 2.65, 2.45),
        ("md", "desc", 35.0, 11.5, 3.15, 2.40),
        ("rd", "desc", 33.5, 11.5, 3.30, 2.35),
        ("sa", "asc", 18.5, 51.0, 1.68, 1.95),
        ("vol", "asc", 24.8, 47.0, 1.56, 2.02),
        ("len", "asc", 29.8, 66.0, 1.52, 2.08),
        ("fa", "asc", 30.2, 82.0, 1.50, 1.95),
    ]

    for ax, specs, variant, seed in (
        (ax_top, top_specs, "compact_arch", 101),
        (ax_bot, bot_specs, "wide_arch", 202),
    ):
        ax.set_xscale("log")
        ax.set_xlim(0.25, 92.0)
        ax.set_ylim(-8.5, 110.0)
        ax.set_xticks(x_ticks)
        ax.set_xticklabels([])
        ax.xaxis.set_minor_locator(FixedLocator([]))
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=9.8, color="#1A1A1A")
        ax.set_ylabel("占最大值百分比", fontsize=11.0, color="#111111", labelpad=8)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#222222")
        ax.spines["bottom"].set_color("#222222")
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.tick_params(axis="both", which="major", length=4.5, width=0.85, color="#222222", direction="out")

        # Draw curves first
        for key, kind, opt_age, y_end, p_l, p_r in specs:
            c = curves_pal[key]
            if kind == "asc":
                y = _curve_ascending(ages, age_min, age_max, opt_age, y_end, p_l, p_r)
                ax.plot(ages, y, color=c, lw=2.35, alpha=0.82, solid_capstyle="round", zorder=3)
            else:
                y = _curve_descending(ages, age_min, age_max, opt_age, y_end, p_l, p_r)
                ax.plot(ages, y, color=c, lw=2.35, alpha=0.82, solid_capstyle="round", zorder=3)

        # Draw peak/trough triangles above 100 and below 0
        for key, kind, opt_age, _y_end, _p_l, _p_r in specs:
            c = curves_pal[key]
            if kind == "asc":
                ax.plot(
                    opt_age, 104.2, marker="v", markersize=5.8,
                    markerfacecolor=c, markeredgecolor="#1A1A1A", markeredgewidth=0.9,
                    clip_on=False, zorder=5,
                )
            else:
                ax.plot(
                    opt_age, -4.6, marker="^", markersize=5.8,
                    markerfacecolor=c, markeredgecolor="#1A1A1A", markeredgewidth=0.9,
                    clip_on=False, zorder=5,
                )

        # Embedded translucent 3D manifold + streamline inset
        _draw_manifold_inset(ax, [0.585, 0.31, 0.215, 0.36], variant, theme["stream_colors"], seed=seed)

    # Bottom Timeline Panel
    ax_tl.set_xscale("log")
    ax_tl.set_xlim(0.25, 92.0)
    ax_tl.set_ylim(-0.92, 10.75)
    ax_tl.set_xticks(x_ticks)
    ax_tl.xaxis.set_minor_locator(FixedLocator([]))
    ax_tl.xaxis.set_major_formatter(FixedFormatter(x_tick_labels))
    ax_tl.tick_params(axis="x", which="major", labelsize=10.2, length=4.5, width=0.85, color="#222222", pad=4)
    ax_tl.set_yticks([])
    ax_tl.set_xlabel("阶段周期（年）", fontsize=11.0, color="#111111", labelpad=8)

    ax_tl.spines["top"].set_visible(False)
    ax_tl.spines["right"].set_visible(False)
    ax_tl.spines["left"].set_visible(False)
    ax_tl.spines["bottom"].set_color("#222222")
    ax_tl.spines["bottom"].set_linewidth(0.85)

    # 7 Regime Bars: (y_row, dash_start, dash_end, solid_start, solid_end, label, open_right)
    regimes = [
        (9.62, 9.0, 62.5, 20.0, 48.0, "高阶失稳", False),
        (8.48, 43.8, 91.5, 40.5, 91.5, "退化态", True),
        (7.34, 9.0, 60.5, 21.8, 48.0, "双态振荡", False),
        (6.20, 5.9, 75.0, 20.5, 43.0, "低谷响应", False),
        (5.06, 5.6, 72.0, 9.0, 24.5, "高敏波动", False),
        (3.92, 5.1, 66.5, 8.0, 18.0, "高频扰动", False),
        (2.78, 0.50, 64.0, 5.1, 14.2, "早期偏置", False),
    ]

    bar_h = 0.89
    for y_c, d0, d1, s0, s1, lbl, open_right in regimes:
        y0 = y_c - bar_h / 2.0
        if open_right:
            # Solid white/pale band starting before dashed inner band (matching original detail)
            _draw_open_right_rect(
                ax_tl, s0, s1, y0, bar_h,
                facecolor=theme["bar_solid_fc"],
                edgecolor=theme["bar_solid_ec"],
                lw=0.95, ls="-", zorder=2,
            )
            _draw_open_right_rect(
                ax_tl, d0, d1, y0 + 0.03, bar_h - 0.06,
                facecolor=theme["bar_dash_fc"],
                edgecolor=theme["bar_dash_ec"],
                lw=0.80, ls=(0, (3.0, 2.0)), zorder=3,
            )
            ax_tl.text(
                np.sqrt(s0 * s1) * 1.03,
                y_c,
                lbl,
                ha="center",
                va="center",
                fontsize=7.7,
                color="#1A1A1A",
                zorder=5,
            )
        else:
            r_dash = Rectangle(
                (d0, y0),
                d1 - d0,
                bar_h,
                facecolor=theme["bar_dash_fc"],
                edgecolor=theme["bar_dash_ec"],
                linewidth=0.85,
                linestyle=(0, (3.0, 1.8)),
                zorder=2,
            )
            ax_tl.add_patch(r_dash)
            r_solid = Rectangle(
                (s0, y0),
                s1 - s0,
                bar_h,
                facecolor=theme["bar_solid_fc"],
                edgecolor=theme["bar_solid_ec"],
                linewidth=0.95,
                linestyle="-",
                zorder=3,
            )
            ax_tl.add_patch(r_solid)
            ax_tl.text(
                np.sqrt(s0 * s1),
                y_c,
                lbl,
                ha="center",
                va="center",
                fontsize=7.7,
                color="#1A1A1A",
                zorder=5,
            )

    # 3 Tapered Signal-Cluster Activity Wedges (clean breathing room above x-axis spine)
    _draw_zigzag_wedge(
        ax_tl, 0.34, 83.0, y_center=1.74, half_h_left=0.05, half_h_right=0.39,
        facecolor=theme["wedge_fc"], edgecolor=theme["wedge_ec"], div_color=theme["wedge_div"],
        zigzag_side="right", dividers=[2, 18, 40],
        label="信号簇 C 活跃度", label_align="right", label_x=72.0,
    )
    _draw_zigzag_wedge(
        ax_tl, 0.34, 68.0, y_center=0.77, half_h_left=0.38, half_h_right=0.03,
        facecolor=theme["wedge_fc"], edgecolor=theme["wedge_ec"], div_color=theme["wedge_div"],
        zigzag_side="left", dividers=[2, 6, 18, 40],
        label="信号簇 B 活跃度", label_align="left", label_x=0.43,
    )
    _draw_zigzag_wedge(
        ax_tl, 0.34, 64.0, y_center=-0.20, half_h_left=0.38, half_h_right=0.02,
        facecolor=theme["wedge_fc"], edgecolor=theme["wedge_ec"], div_color=theme["wedge_div"],
        zigzag_side="left", dividers=[2, 6, 18, 40],
        label="信号簇 A 活跃度", label_align="left", label_x=0.43,
    )

    # Bottom 3 Legend Swatch Boxes
    bl_ax = fig.add_axes([0.138, 0.024, 0.802, 0.058])
    bl_ax.set_xlim(0.0, 1.0)
    bl_ax.set_ylim(0.0, 1.0)
    bl_ax.axis("off")

    box_w = 0.312
    box_h = 0.86
    boxes = [
        (0.008, theme["legend_box_dash_fc"], theme["legend_box_dash_ec"], (0, (3.2, 1.8)), "数据集中\n观测区间"),
        (0.344, theme["legend_box_solid_fc"], theme["legend_box_solid_ec"], "-", "文献定义\n基准区间"),
        (0.680, theme["legend_box_blue_fc"], theme["legend_box_blue_ec"], "-", "文献定义\n活跃区间"),
    ]
    for bx, fc, ec, ls, text in boxes:
        rect = Rectangle(
            (bx, 0.07),
            box_w,
            box_h,
            facecolor=fc,
            edgecolor=ec,
            linewidth=0.95,
            linestyle=ls,
        )
        bl_ax.add_patch(rect)
        bl_ax.text(
            bx + box_w / 2.0,
            0.07 + box_h / 2.0,
            text,
            ha="center",
            va="center",
            fontsize=9.3,
            color="#111111",
            linespacing=1.22,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
