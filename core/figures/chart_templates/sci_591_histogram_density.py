import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
import matplotlib.ticker as ticker
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def _mix_hex(h1, h2, w1):
    rgb = w1 * _hex_to_rgb(h1) + (1.0 - w1) * _hex_to_rgb(h2)
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(*(rgb * 255).astype(int))


def _get_colors():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 5:
            pal = pal + pal
        return {
            "high": pal[0],
            "mid": pal[1],
            "low": pal[2],
            "hist_fill": _mix_hex(pal[3], "#FFFFFF", 0.55),
            "hist_edge": _mix_hex(pal[3], "#111111", 0.60),
            "dash": _mix_hex(pal[4], "#222222", 0.72),
            "sil": _mix_hex(pal[3], "#FFFFFF", 0.38),
            "baseline": _mix_hex(pal[2], "#FFFFFF", 0.25),
            "brace": _mix_hex(pal[0], "#111111", 0.15),
        }
    return {
        "high": "#8A0000",
        "mid": "#B7850B",
        "low": "#4681B3",
        "hist_fill": "#E6E1D2",
        "hist_edge": "#3A3A3A",
        "dash": "#777777",
        "sil": "#DADADA",
        "baseline": "#DEDEDE",
        "brace": "#000000",
    }


# ---------------------------------------------------------------------------
# Vector life-stage silhouettes (normalized: y in [0, 1], x centered at 0)
# ---------------------------------------------------------------------------
def _draw_silhouette(ax, kind, x_center, y_base, height, x_span_ratio, color, zorder=1):
    """Draw a clean editorial vector silhouette in data coordinates.

    `x_span_ratio` converts normalized silhouette height units into data x units
    so the aspect ratio of the human figure is preserved regardless of axis limits.
    """
    sx = height * x_span_ratio
    sy = height

    def add_poly(pts):
        arr = np.asarray(pts, dtype=float)
        arr[:, 0] = x_center + arr[:, 0] * sx
        arr[:, 1] = y_base + arr[:, 1] * sy
        ax.add_patch(mpatches.Polygon(arr, closed=True, facecolor=color, edgecolor="none", zorder=zorder))

    def add_ellipse(cx, cy, rx, ry, angle=0.0):
        e = mpatches.Ellipse(
            (x_center + cx * sx, y_base + cy * sy),
            width=2.0 * rx * sx,
            height=2.0 * ry * sy,
            angle=angle,
            facecolor=color,
            edgecolor="none",
            zorder=zorder,
        )
        ax.add_patch(e)

    def add_limb(p0, p1, w):
        x0, y0 = p0
        x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        length = np.hypot(dx, dy)
        if length < 1e-6:
            return
        nx, ny = -dy / length * (w / 2.0), dx / length * (w / 2.0)
        add_poly([
            (x0 + nx, y0 + ny),
            (x1 + nx, y1 + ny),
            (x1 - nx, y1 - ny),
            (x0 - nx, y0 - ny),
        ])
        add_ellipse(x0, y0, w / 2.0, w / 2.0)
        add_ellipse(x1, y1, w / 2.0, w / 2.0)

    if kind == "baby":
        # Crawling infant facing right
        add_ellipse(0.32, 0.68, 0.24, 0.24)  # head
        add_ellipse(-0.08, 0.42, 0.34, 0.19, angle=14)  # torso
        add_limb((-0.34, 0.34), (-0.42, 0.10), 0.14)  # back thigh
        add_limb((-0.42, 0.10), (-0.66, 0.08), 0.11)  # back shin
        add_limb((-0.24, 0.32), (-0.18, 0.08), 0.13)  # front thigh
        add_limb((-0.18, 0.08), (-0.34, 0.06), 0.10)  # front shin
        add_limb((0.18, 0.46), (0.30, 0.08), 0.11)  # front arm
        add_limb((0.08, 0.44), (0.14, 0.08), 0.10)  # far arm
        add_ellipse(0.34, 0.06, 0.08, 0.05)  # hand

    elif kind == "child_ball":
        # Child kicking soccer ball
        add_ellipse(-0.06, 0.87, 0.10, 0.11)  # head
        add_poly([(-0.18, 0.74), (0.04, 0.74), (0.07, 0.42), (-0.19, 0.42)])  # torso/shirt
        add_limb((-0.14, 0.44), (-0.18, 0.22), 0.095)  # standing thigh
        add_limb((-0.18, 0.22), (-0.18, 0.04), 0.075)  # standing shin
        add_ellipse(-0.14, 0.03, 0.07, 0.032)  # foot
        add_limb((0.02, 0.44), (0.10, 0.24), 0.09)  # kicking thigh
        add_limb((0.10, 0.24), (0.18, 0.09), 0.075)  # kicking shin
        add_ellipse(0.22, 0.08, 0.065, 0.032)  # kicking foot
        add_limb((-0.16, 0.71), (-0.28, 0.50), 0.065)  # back arm
        add_limb((0.03, 0.71), (0.15, 0.54), 0.065)  # front arm
        add_ellipse(0.30, 0.08, 0.075, 0.075)  # ball

    elif kind == "child_bag":
        # Schoolchild with backpack walking right
        add_ellipse(0.02, 0.87, 0.10, 0.11)  # head
        add_poly([(-0.22, 0.72), (-0.06, 0.74), (-0.08, 0.48), (-0.23, 0.50)])  # backpack
        add_poly([(-0.09, 0.74), (0.10, 0.73), (0.12, 0.44), (-0.10, 0.44)])  # torso
        add_limb((-0.05, 0.46), (-0.13, 0.24), 0.095)
        add_limb((-0.13, 0.24), (-0.15, 0.04), 0.075)
        add_ellipse(-0.10, 0.03, 0.075, 0.032)
        add_limb((0.05, 0.46), (0.12, 0.24), 0.095)
        add_limb((0.12, 0.24), (0.10, 0.04), 0.075)
        add_ellipse(0.16, 0.03, 0.075, 0.032)
        add_limb((0.06, 0.71), (0.16, 0.50), 0.065)

    elif kind == "adult_walk":
        # Young adult walking briskly right
        add_ellipse(0.03, 0.91, 0.068, 0.078)  # head
        add_poly([(-0.08, 0.81), (0.11, 0.81), (0.08, 0.49), (-0.09, 0.49)])  # torso
        add_limb((-0.05, 0.51), (-0.17, 0.26), 0.085)  # back thigh
        add_limb((-0.17, 0.26), (-0.24, 0.03), 0.065)  # back shin
        add_ellipse(-0.19, 0.02, 0.065, 0.025)
        add_limb((0.05, 0.51), (0.14, 0.26), 0.085)  # front thigh
        add_limb((0.14, 0.26), (0.18, 0.03), 0.065)  # front shin
        add_ellipse(0.24, 0.02, 0.065, 0.025)
        add_limb((-0.06, 0.78), (-0.16, 0.53), 0.055)  # back arm
        add_limb((0.09, 0.78), (0.20, 0.57), 0.055)  # front arm

    elif kind == "adult_phone":
        # Young adult standing/talking on phone
        add_ellipse(0.00, 0.91, 0.068, 0.078)  # head
        add_poly([(-0.11, 0.81), (0.11, 0.81), (0.09, 0.48), (-0.10, 0.48)])  # torso
        add_limb((-0.05, 0.50), (-0.07, 0.25), 0.08)
        add_limb((-0.07, 0.25), (-0.06, 0.03), 0.062)
        add_ellipse(-0.04, 0.02, 0.06, 0.025)
        add_limb((0.05, 0.50), (0.07, 0.25), 0.08)
        add_limb((0.07, 0.25), (0.06, 0.03), 0.062)
        add_ellipse(0.09, 0.02, 0.06, 0.025)
        add_limb((-0.10, 0.78), (-0.12, 0.52), 0.052)
        add_limb((0.09, 0.78), (0.14, 0.68), 0.052)
        add_limb((0.14, 0.68), (0.08, 0.88), 0.046)  # hand near ear

    elif kind == "adult_briefcase":
        # Adult in coat holding briefcase
        add_ellipse(0.01, 0.91, 0.068, 0.078)  # head
        add_poly([(-0.10, 0.81), (0.11, 0.81), (0.10, 0.42), (-0.12, 0.42)])  # coat torso
        add_limb((-0.05, 0.46), (-0.09, 0.22), 0.08)
        add_limb((-0.09, 0.22), (-0.08, 0.03), 0.062)
        add_ellipse(-0.04, 0.02, 0.065, 0.025)
        add_limb((0.05, 0.46), (0.10, 0.22), 0.08)
        add_limb((0.10, 0.22), (0.11, 0.03), 0.062)
        add_ellipse(0.16, 0.02, 0.065, 0.025)
        add_limb((-0.10, 0.77), (-0.15, 0.52), 0.052)
        add_limb((0.09, 0.77), (0.12, 0.52), 0.052)
        # briefcase
        add_poly([(-0.06, 0.47), (0.12, 0.47), (0.12, 0.30), (-0.06, 0.30)])

    elif kind == "adult_bag":
        # Woman walking with coat & tote bag
        add_ellipse(0.01, 0.91, 0.066, 0.076)  # head
        add_poly([(-0.08, 0.81), (0.09, 0.81), (0.13, 0.34), (-0.14, 0.34)])  # skirt/coat
        add_limb((-0.05, 0.36), (-0.08, 0.16), 0.065)
        add_limb((-0.08, 0.16), (-0.10, 0.03), 0.050)
        add_ellipse(-0.06, 0.02, 0.06, 0.024)
        add_limb((0.05, 0.36), (0.09, 0.16), 0.065)
        add_limb((0.09, 0.16), (0.12, 0.03), 0.050)
        add_ellipse(0.17, 0.02, 0.06, 0.024)
        add_limb((-0.08, 0.78), (-0.18, 0.56), 0.05)
        add_limb((0.08, 0.78), (0.18, 0.56), 0.05)
        add_poly([(0.06, 0.62), (0.20, 0.62), (0.18, 0.46), (0.05, 0.46)])

    elif kind == "elder_cane":
        # Older adult walking with cane
        add_ellipse(-0.02, 0.90, 0.066, 0.076)  # head
        add_poly([(-0.11, 0.80), (0.08, 0.80), (0.10, 0.40), (-0.14, 0.40)])  # coat
        add_limb((-0.06, 0.42), (-0.08, 0.21), 0.075)
        add_limb((-0.08, 0.21), (-0.10, 0.03), 0.058)
        add_ellipse(-0.06, 0.02, 0.06, 0.024)
        add_limb((0.04, 0.42), (0.07, 0.21), 0.075)
        add_limb((0.07, 0.21), (0.06, 0.03), 0.058)
        add_ellipse(0.11, 0.02, 0.06, 0.024)
        add_limb((0.06, 0.76), (0.16, 0.52), 0.05)  # arm holding cane
        add_limb((0.16, 0.52), (0.24, 0.02), 0.022)  # cane

    elif kind == "elder_stand":
        # Older woman standing with subtle curve
        add_ellipse(0.01, 0.90, 0.066, 0.076)
        add_poly([(-0.09, 0.80), (0.08, 0.80), (0.12, 0.36), (-0.13, 0.36)])
        add_limb((-0.05, 0.38), (-0.06, 0.18), 0.065)
        add_limb((-0.06, 0.18), (-0.06, 0.03), 0.050)
        add_ellipse(-0.02, 0.02, 0.06, 0.024)
        add_limb((0.05, 0.38), (0.06, 0.18), 0.065)
        add_limb((0.06, 0.18), (0.07, 0.03), 0.050)
        add_ellipse(0.11, 0.02, 0.06, 0.024)
        add_limb((-0.08, 0.77), (-0.12, 0.52), 0.05)
        add_limb((0.07, 0.77), (0.14, 0.52), 0.05)


# ---------------------------------------------------------------------------
# Smooth curve helper with thickening past threshold y = 6.0
# ---------------------------------------------------------------------------
def _plot_threshold_curve(ax, x_pts, y_pts, color, threshold=6.0, lw_thin=2.0, lw_thick=5.4, zorder=3):
    x_pts = np.asarray(x_pts, dtype=float)
    y_pts = np.asarray(y_pts, dtype=float)
    interp = PchipInterpolator(x_pts, y_pts)
    xs = np.linspace(x_pts[0], x_pts[-1], 420)
    ys = interp(xs)

    above = ys >= threshold
    if not np.any(above):
        ax.plot(xs, ys, color=color, lw=lw_thin, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
    else:
        idx = int(np.argmax(above))
        ax.plot(xs[:idx + 1], ys[:idx + 1], color=color, lw=lw_thin, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
        ax.plot(xs[idx:], ys[idx:], color=color, lw=lw_thick, solid_capstyle="round", solid_joinstyle="round", zorder=zorder + 0.1)


# ---------------------------------------------------------------------------
# Crisp right-pointing curly brace in axes/data coords
# ---------------------------------------------------------------------------
def _draw_curly_brace(ax, x_left, x_right, y_bot, y_top, color="#000000", lw=3.0, zorder=8):
    ym = 0.5 * (y_bot + y_top)
    xm = x_left + 0.52 * (x_right - x_left)
    h = y_top - y_bot
    d = min(0.08 * h, 1.0)
    verts = [
        (x_left, y_bot),
        (xm, y_bot),
        (xm, y_bot + d),
        (xm, ym - 0.5 * d),
        (xm, ym),
        (x_right, ym),
        (xm, ym),
        (xm, ym + 0.5 * d),
        (xm, y_top - d),
        (xm, y_top),
        (x_left, y_top),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
    ]
    path = MplPath(verts, codes)
    patch = mpatches.PathPatch(
        path,
        facecolor="none",
        edgecolor=color,
        lw=lw,
        capstyle="round",
        joinstyle="round",
        clip_on=False,
        zorder=zorder,
    )
    ax.add_patch(patch)


def _style_clean_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.8, labelsize=10.5, colors="#111111", pad=4)
    ax.tick_params(axis="both", which="minor", direction="out", length=3.0, width=0.7, colors="#111111")


def build_figure():
    C = _get_colors()
    THRESHOLD = 6.0

    # Reference figure aspect ratio: 1777 x 1604 (AR = 1.1079)
    fig_w, fig_h = 10.0, 9.026
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Shared x scale (years -> fig width) matching original 96 px / 10 yrs
    yr_to_fx = 0.00538
    x_left_col = 0.090
    x_right_col = 0.674
    w_hist = 0.114

    # Shared y scale matching reference px/unit proportions across rows
    # Row 1 (a, b): 1960 cohort, y max ~7.0
    # Row 2 (c, d): 1990 cohort, y max ~12.0
    # Row 3 (e, f): 2020 cohort, y max ~27.0
    y_bot_a, h_a = 0.816, 0.100
    y_bot_c, h_c = 0.544, 0.146
    y_bot_e, h_e = 0.150, 0.300

    # Right panel bottoms extend slightly down to y=-2.5 while keeping same unit scale
    ax_a = fig.add_axes([x_left_col, y_bot_a, 78 * yr_to_fx, h_a])
    ax_c = fig.add_axes([x_left_col, y_bot_c, 83 * yr_to_fx, h_c])
    ax_e = fig.add_axes([x_left_col, y_bot_e, 88 * yr_to_fx, h_e])

    # Compute exact unit heights so right panels match left panel y-scales 1:1
    u_a = h_a / 7.2
    u_c = h_c / 12.0
    u_e = h_e / 27.2

    ax_b = fig.add_axes([x_right_col, y_bot_a - 0.004, w_hist, 9.6 * u_a])
    ax_d = fig.add_axes([x_right_col, y_bot_c - 0.004, w_hist, 14.5 * u_c])
    ax_f = fig.add_axes([x_right_col, y_bot_e - 0.004, w_hist, 29.5 * u_e])

    # Pre-industrial lifetime exposure histogram (bin centers 0..4, width 1.0)
    hist_bins = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.0])
    hist_vals = np.array([17150, 14120, 5970, 1710, 285, 45], dtype=float)

    # -----------------------------------------------------------------------
    # Panel data (smooth trajectories calibrated directly from Nature Fig. 1)
    # -----------------------------------------------------------------------
    # Panel a: 1960 cohort (1960 -> 2038)
    xa = np.array([1960, 1970, 1980, 1990, 1998, 2003, 2008, 2013, 2018, 2023, 2028, 2033, 2038])
    ya_low  = np.array([0.22, 0.22, 0.22, 0.22, 0.30, 0.56, 0.72, 0.85, 1.05, 1.48, 1.88, 2.05, 2.38])
    ya_mid  = np.array([0.22, 0.22, 0.22, 0.22, 0.25, 0.44, 0.58, 0.65, 0.78, 1.15, 1.56, 1.85, 2.48])
    ya_high = np.array([0.22, 0.22, 0.22, 0.22, 0.28, 0.62, 0.68, 0.75, 0.96, 1.18, 1.24, 1.72, 2.58])

    # Panel c: 1990 cohort (1990 -> 2073)
    xc = np.array([1990, 1998, 2003, 2008, 2013, 2018, 2023, 2028, 2033, 2038, 2043, 2048, 2053, 2058, 2063, 2068, 2073])
    yc_low  = np.array([0.20, 0.25, 0.52, 0.55, 0.72, 1.02, 1.25, 1.82, 2.08, 2.35, 2.65, 3.25, 4.10, 5.05, 5.42, 5.55, 5.89])
    yc_mid  = np.array([0.20, 0.32, 0.62, 0.65, 0.78, 1.12, 1.32, 1.52, 2.05, 2.65, 3.15, 4.25, 5.25, 6.28, 6.65, 7.25, 7.84])
    yc_high = np.array([0.20, 0.28, 0.58, 0.62, 0.68, 1.05, 1.18, 1.32, 1.68, 2.45, 3.45, 4.05, 4.65, 6.08, 7.35, 9.25, 10.63])

    # Panel e: 2020 cohort (2020 -> 2108)
    xe = np.array([2020, 2026, 2032, 2038, 2044, 2050, 2056, 2062, 2068, 2074, 2080, 2086, 2092, 2098, 2104, 2108])
    ye_low  = np.array([0.35, 0.42, 0.85, 1.35, 1.65, 2.15, 3.25, 4.25, 4.45, 4.82, 5.55, 6.45, 7.75, 9.15, 10.05, 10.50])
    ye_mid  = np.array([0.82, 1.05, 1.55, 2.25, 3.35, 4.55, 5.85, 6.45, 7.25, 7.72, 8.35, 9.75, 11.75, 13.85, 16.35, 17.80])
    ye_high = np.array([0.48, 0.48, 0.88, 1.85, 2.95, 3.55, 4.95, 6.45, 8.25, 9.95, 11.55, 13.45, 15.85, 18.65, 22.85, 25.80])

    # -----------------------------------------------------------------------
    # Helper to compute x_span_ratio preserving physical shape of silhouettes
    # -----------------------------------------------------------------------
    def sil_ratio(ax):
        pos = ax.get_position()
        pw = pos.width * fig_w
        ph = pos.height * fig_h
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        return ((x1 - x0) / pw) / ((y1 - y0) / ph)

    # -----------------------------------------------------------------------
    # Plot left column panels (a, c, e)
    # -----------------------------------------------------------------------
    left_configs = [
        (ax_a, (1960, 2038), (-0.15, 7.05), [1960, 1980, 2000, 2020], [1970, 1990, 2010, 2030],
         [0, 5], xa, ya_low, ya_mid, ya_high, 5.65,
         [("baby", 1964, 0.28), ("child_ball", 1974, 0.62), ("adult_walk", 1989, 1.00),
          ("adult_briefcase", 2007, 0.99), ("elder_cane", 2026, 0.97)]),
        (ax_c, (1990, 2073), (-0.20, 11.8), [2000, 2020, 2040, 2060], [1990, 2010, 2030, 2050, 2070],
         [0, 5, 10], xc, yc_low, yc_mid, yc_high, 6.25,
         [("baby", 1993, 0.28), ("child_bag", 2003, 0.62), ("adult_phone", 2018, 1.00),
          ("adult_briefcase", 2041, 0.99), ("elder_stand", 2059, 0.97)]),
        (ax_e, (2020, 2108), (-0.25, 26.95), [2020, 2040, 2060, 2080, 2100], [2030, 2050, 2070, 2090],
         [0, 5, 10, 15, 20, 25], xe, ye_low, ye_mid, ye_high, 6.35,
         [("baby", 2023, 0.28), ("child_bag", 2033, 0.62), ("adult_walk", 2050, 1.00),
          ("adult_bag", 2071, 0.99), ("elder_cane", 2091, 0.97)]),
    ]

    for ax, xlim, ylim, xmaj, xmin, ymaj, xx, yl, ym, yh, sil_h, sils in left_configs:
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        _style_clean_axes(ax)
        ax.set_xticks(xmaj)
        ax.set_xticks(xmin, minor=True)
        ax.set_yticks(ymaj)
        ax.set_xlabel("时间", fontsize=11, labelpad=5, color="#111111")
        ax.set_ylabel("出生以来累计\n热浪暴露次数", fontsize=10.5, labelpad=8, color="#111111")

        # Subtle baseline band along y = 0 (like original Nature figure)
        band_h = 0.015 * (ylim[1] - ylim[0])
        ax.axhspan(0.0, band_h, facecolor=C["baseline"], edgecolor="none", zorder=0.5)

        # Life-stage silhouettes behind the curves
        sr = sil_ratio(ax)
        for kind, xc_pos, sc in sils:
            _draw_silhouette(ax, kind, xc_pos, band_h * 0.6, sil_h * sc, sr, C["sil"], zorder=1.0)

        # 99.99% pre-industrial threshold dashed line
        ax.axhline(THRESHOLD, color=C["dash"], linestyle=(0, (4.2, 2.5)), linewidth=2.0, zorder=2.2)

        # Curves (blue back, gold mid, red front)
        _plot_threshold_curve(ax, xx, yl, C["low"], threshold=THRESHOLD, lw_thin=1.9, lw_thick=5.1, zorder=3.0)
        _plot_threshold_curve(ax, xx, ym, C["mid"], threshold=THRESHOLD, lw_thin=1.9, lw_thick=5.1, zorder=4.0)
        _plot_threshold_curve(ax, xx, yh, C["high"], threshold=THRESHOLD, lw_thin=1.9, lw_thick=5.1, zorder=5.0)

    # Panel e callout annotation (crossing at age 40)
    ax_e.annotate(
        "40岁时即突破\n该阈值线",
        xy=(2061.2, 6.45),
        xytext=(2046.0, 12.2),
        ha="center",
        va="bottom",
        fontsize=10.5,
        color="#111111",
        linespacing=1.35,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.32",
            color="#111111",
            lw=1.3,
            connectionstyle="arc3,rad=-0.22",
            shrinkB=2,
        ),
        zorder=9,
    )

    # -----------------------------------------------------------------------
    # Plot right column panels (b, d, f)
    # -----------------------------------------------------------------------
    right_configs = [
        (ax_b, (-2.5, 7.1), [0, 5], (ya_low[-1], ya_mid[-1], ya_high[-1])),
        (ax_d, (-2.5, 12.0), [0, 5, 10], (yc_low[-1], yc_mid[-1], yc_high[-1])),
        (ax_f, (-2.5, 27.0), [0, 5, 10, 15, 20, 25], (ye_low[-1], ye_mid[-1], ye_high[-1])),
    ]

    for ax, ylim, ymaj, (vf_low, vf_mid, vf_high) in right_configs:
        ax.set_xlim(0, 18200)
        ax.set_ylim(*ylim)
        _style_clean_axes(ax)
        ax.set_xticks([0, 10000])
        ax.set_xticklabels(["0", "10,000"])
        ax.set_yticks(ymaj)
        ax.set_xlabel("分布密度", fontsize=11, labelpad=5, color="#111111")
        ax.set_ylabel("出生以来累计\n热浪暴露次数", fontsize=10.5, labelpad=8, color="#111111")

        # Horizontal histogram of pre-industrial lifetime exposure
        ax.barh(
            hist_bins,
            hist_vals,
            height=0.98,
            color=C["hist_fill"],
            edgecolor=C["hist_edge"],
            linewidth=0.55,
            zorder=2,
        )

        # Dashed threshold line at y = 6.0
        ax.plot([0, 17800], [THRESHOLD, THRESHOLD], color=C["dash"], linestyle=(0, (4.2, 2.5)), linewidth=2.0, zorder=3.5)

        # Scenario terminal exposure lines
        ax.plot([0, 17900], [vf_low, vf_low], color=C["low"], linewidth=2.2, zorder=4.0)
        ax.plot([0, 17900], [vf_mid, vf_mid], color=C["mid"], linewidth=2.2, zorder=4.2)
        ax.plot([0, 17900], [vf_high, vf_high], color=C["high"], linewidth=2.2, zorder=4.4)

    # Panel b right annotations (threshold + baseline expected)
    ax_b.annotate(
        "工业化前极端罕见\n情景的暴露阈值",
        xy=(18800, THRESHOLD),
        xytext=(23800, 3.1),
        ha="left",
        va="center",
        fontsize=10.2,
        color="#111111",
        linespacing=1.35,
        annotation_clip=False,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.32",
            color="#111111",
            lw=1.35,
            connectionstyle="arc3,rad=0.20",
        ),
    )
    ax_b.annotate(
        "无气候变化下\n预期经历的热浪次数",
        xy=(18800, 0.0),
        xytext=(23800, -1.6),
        ha="left",
        va="top",
        fontsize=10.0,
        fontstyle="italic",
        color="#111111",
        linespacing=1.35,
        annotation_clip=False,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.32",
            color="#111111",
            lw=1.35,
            connectionstyle="arc3,rad=-0.20",
        ),
    )

    # Panel d curly brace + annotation
    _draw_curly_brace(ax_d, 19200, 22200, yc_mid[-1] - 0.15, yc_high[-1] + 0.15, color=C["brace"], lw=2.8)
    ax_d.text(
        24000, 0.5 * (yc_mid[-1] + yc_high[-1]),
        "3种情景中2种出现\n21,000人前所未有\n的一生暴露",
        ha="left",
        va="center",
        fontsize=10.2,
        color="#111111",
        linespacing=1.35,
        clip_on=False,
    )

    # Panel f curly brace + annotation
    _draw_curly_brace(ax_f, 19200, 22800, ye_low[-1] - 0.25, ye_high[-1] + 0.25, color=C["brace"], lw=3.0)
    ax_f.text(
        24600, 0.5 * (ye_low[-1] + ye_high[-1]),
        "全部3种情景均出现\n24,000人前所未有\n的一生暴露",
        ha="left",
        va="center",
        fontsize=10.2,
        color="#111111",
        linespacing=1.35,
        clip_on=False,
    )

    # -----------------------------------------------------------------------
    # Panel labels (a-f) aligned precisely above top-left of each subplot
    # -----------------------------------------------------------------------
    label_specs = [
        ("a", 0.010, 0.958),
        ("b", 0.606, 0.958),
        ("c", 0.010, 0.726),
        ("d", 0.606, 0.726),
        ("e", 0.010, 0.464),
        ("f", 0.606, 0.464),
    ]
    for ch, lx, ly in label_specs:
        fig.text(lx, ly, ch, fontsize=14.5, fontweight="bold", color="#000000", ha="left", va="bottom")

    # -----------------------------------------------------------------------
    # Bottom Legend (2 neat rows matching Nature layout)
    # -----------------------------------------------------------------------
    leg_row1 = [
        Line2D([0], [0], color=C["high"], lw=3.5, label="2100年全球升温 3.5 °C"),
        Line2D([0], [0], color=C["mid"], lw=3.5, label="2100年全球升温 2.5 °C"),
        Line2D([0], [0], color=C["low"], lw=3.5, label="2100年全球升温 1.5 °C"),
    ]
    leg_row2 = [
        Line2D([0], [0], color=C["dash"], lw=2.2, linestyle=(0, (4.0, 2.4)), label="工业化前一生暴露 99.99% 分位"),
        mpatches.Patch(facecolor=C["hist_fill"], edgecolor=C["hist_edge"], linewidth=0.7, label="工业化前一生暴露分布直方图"),
    ]
    fig.legend(
        handles=leg_row1,
        loc="lower left",
        bbox_to_anchor=(0.016, 0.044),
        ncol=3,
        frameon=False,
        fontsize=11.0,
        handlelength=2.4,
        handletextpad=0.7,
        columnspacing=3.4,
    )
    fig.legend(
        handles=leg_row2,
        loc="lower left",
        bbox_to_anchor=(0.016, 0.008),
        ncol=2,
        frameon=False,
        fontsize=11.0,
        handlelength=2.4,
        handletextpad=0.7,
        columnspacing=3.0,
    )

    # Invisible padding anchor so bbox_inches="tight" preserves full reference aspect ratio cleanly
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.patch.set_alpha(0.0)
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    build_figure()
