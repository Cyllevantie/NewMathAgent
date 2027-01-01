# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Ellipse, Polygon, Rectangle, Circle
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


def _make_themes():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    use_pal = bool(pal_env or custom_env)

    # Exact reference palette colors (Nature Fig.2)
    ref_div_stops = [
        (0.00, "#092D5C"),
        (0.14, "#0C366B"),
        (0.28, "#2A6FA3"),
        (0.42, "#5B9EC5"),
        (0.51, "#DCE3E6"),
        (0.58, "#F5DFD1"),
        (0.72, "#F4BCA0"),
        (0.86, "#E47E5E"),
        (1.00, "#9E2A22"),
    ]
    ref_fft_stops = [
        (0.00, "#0A3366"),
        (0.22, "#13477E"),
        (0.42, "#3576AE"),
        (0.60, "#85B8D9"),
        (0.75, "#E9EEF2"),
        (0.87, "#F2B291"),
        (1.00, "#B03426"),
    ]

    if cmap_env:
        cmap_div = plt.get_cmap(cmap_env)
        cmap_fft = plt.get_cmap(cmap_env)
    elif use_pal:
        pal = get_palette("auto")
        c0 = pal[0] if len(pal) > 0 else "#0C366B"
        c1 = pal[1] if len(pal) > 1 else "#E48868"
        c2 = pal[2] if len(pal) > 2 else "#547D4C"
        cmap_div = LinearSegmentedColormap.from_list("nma_div", [c0, "#ECECEC", c1], N=256)
        cmap_fft = LinearSegmentedColormap.from_list("nma_fft", [c0, c2, "#F4F4F4", c1], N=256)
    else:
        cmap_div = LinearSegmentedColormap.from_list("ref_div", ref_div_stops, N=256)
        cmap_fft = LinearSegmentedColormap.from_list("ref_fft", ref_fft_stops, N=256)

    if use_pal:
        pal = get_palette("auto")
        def _pick(i, fallback):
            return pal[i % len(pal)] if len(pal) > 0 else fallback
        colors = {
            "c_0T": _pick(0, "#F08A00"),
            "c_8T": _pick(1, "#1E8A1E"),
            "t_6": _pick(0, "#E51C3A"),
            "t_36": _pick(1, "#F5A000"),
            "t_43": _pick(2, "#228B22"),
            "t_50": _pick(3, "#3D6AD6"),
            "t_70": _pick(4, "#9A6CE6"),
            "t_75": _pick(5, "#5A189A"),
            "pocket": _pick(0, "#F08A00"),
        }
    else:
        colors = {
            "c_0T": "#F28B00",
            "c_8T": "#1B8A1B",
            "t_6": "#E51C3A",
            "t_36": "#F5A400",
            "t_43": "#228B22",
            "t_50": "#3B6FD4",
            "t_70": "#9A6BE6",
            "t_75": "#56148A",
            "pocket": "#F28B00",
        }

    return cmap_div, cmap_fft, colors


def _add_colorbar(fig, rect, cmap, vmin, vmax, left_label, tick_left, tick_right, fontsize=8.0):
    cax = fig.add_axes(rect)
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[vmin, vmax, 0, 1], origin="lower")
    cax.set_yticks([])
    cax.set_xticks([])
    for sp in cax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_edgecolor("#222222")
    x0, y0, w, h = rect
    # Tick labels above colorbar
    fig.text(x0, y0 + h + 0.004, str(tick_left), ha="left", va="bottom", fontsize=fontsize, color="#111111")
    fig.text(x0 + w, y0 + h + 0.004, str(tick_right), ha="right", va="bottom", fontsize=fontsize, color="#111111")
    # Parameter label to the left
    fig.text(x0 - 0.008, y0 + h * 0.45, left_label, ha="right", va="center", fontsize=fontsize, color="#111111")
    return cax


def _style_clean_axes(ax, show_top=False, show_right=False):
    ax.spines["top"].set_visible(show_top)
    ax.spines["right"].set_visible(show_right)
    for sp in ax.spines.values():
        sp.set_linewidth(0.8)
        sp.set_edgecolor("#222222")
    ax.tick_params(direction="out", length=3.0, width=0.75, labelsize=8.0, pad=2.5, colors="#111111")


def _rot_gauss_norm(N, D, cx, cy, sx, sy, angle_deg, xspan, yspan):
    """Gaussian oriented in visual (aspect-normalized) coordinates."""
    dx = (N - cx) / xspan
    dy = (D - cy) / yspan
    th = np.deg2rad(angle_deg)
    xr = dx * np.cos(th) + dy * np.sin(th)
    yr = -dx * np.sin(th) + dy * np.cos(th)
    return np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _ellipse_curve_norm(cx, cy, rx, ry, angle_deg, xspan, yspan, npts=120):
    """Parametric dashed ellipse drawn cleanly in visual (aspect-normalized) coordinates."""
    t = np.linspace(0, 2 * np.pi, npts)
    xr = rx * np.cos(t)
    yr = ry * np.sin(t)
    th = np.deg2rad(angle_deg)
    dx = xr * np.cos(th) - yr * np.sin(th)
    dy = xr * np.sin(th) + yr * np.cos(th)
    return cx + dx * xspan, cy + dy * yspan


def _gen_panel_a_top(rng):
    nx, ny = 220, 150
    n = np.linspace(-1.33, -0.51, nx)
    d = np.linspace(0.044, 0.146, ny)
    xspan = n[-1] - n[0]
    yspan = d[-1] - d[0]
    N, D = np.meshgrid(n, d)

    # Airy cerulean-blue background (~55 to 118 Ohm)
    R = 102.0 - 16.0 * (D - 0.044) / 0.102 - 10.0 * np.exp(-((N + 1.16) / 0.30) ** 2)
    # Bright pale streak along bottom edge
    ridge_y = 0.047 + 0.011 * np.exp(-((N + 1.05) / 0.18) ** 2)
    R += 62.0 * np.exp(-((D - ridge_y) / 0.008) ** 2) * (1.0 - 0.25 * np.exp(-((N + 0.65) / 0.20) ** 2))
    # Subtle pale diagonal sheen near middle
    R += 22.0 * np.exp(-((D - (0.095 + 0.055 * (N + 0.90))) / 0.028) ** 2)
    # Slightly richer blue upper-left
    R -= 14.0 * np.exp(-((D - 0.128) / 0.030) ** 2) * (0.4 + 0.6 * np.clip((-0.7 - N) / 0.5, 0, 1))
    # Subtle horizontal scan line texture
    R += gaussian_filter(rng.normal(0, 1.3, (ny, nx)), sigma=(0.3, 2.5))
    # Faint brightening near bottom-right corner
    R += 18.0 * np.exp(-((N + 0.51) / 0.15) ** 2) * np.exp(-((D - 0.050) / 0.022) ** 2)

    # SC2 (相态2) main tilted dark-blue pocket (angle in visual coords ≈ -24 deg)
    g_sc2 = _rot_gauss_norm(N, D, -1.16, 0.072, 0.112, 0.078, -24.0, xspan, yspan)
    g_sc3 = _rot_gauss_norm(N, D, -1.12, 0.060, 0.072, 0.052, -16.0, xspan, yspan)
    sc_mask = np.clip(1.08 * g_sc2 + 0.65 * g_sc3, 0, 1)
    R = R * (1.0 - 0.92 * np.clip((sc_mask - 0.15) / 0.60, 0, 1))
    # Slight lower-right pale sheen under SC2
    R += 24.0 * _rot_gauss_norm(N, D, -1.02, 0.055, 0.09, 0.045, -18.0, xspan, yspan)
    return n, d, np.clip(R, 0, 300)


def _gen_panel_a_bot(rng):
    nx, ny = 220, 150
    n = np.linspace(-1.21, -0.38, nx)
    d = np.linspace(0.069, 0.172, ny)
    xspan = n[-1] - n[0]
    yspan = d[-1] - d[0]
    N, D = np.meshgrid(n, d)

    # Airy cerulean-blue background
    R = 92.0 - 7.0 * (D - 0.07) / 0.10
    # Subtle pale diagonal feature from (-0.82, 0.125) to (-0.38, 0.162)
    diag_y = 0.120 + 0.095 * (N + 0.85)
    R += 26.0 * np.exp(-((D - diag_y) / 0.012) ** 2) * np.clip((N + 0.85) / 0.25, 0, 1)
    # Pale glow along bottom right before red peak
    R += 34.0 * np.exp(-((N + 0.50) / 0.17) ** 2) * np.exp(-((D - 0.088) / 0.046) ** 2)
    # Strong warm-to-red rise at far right (x > -0.51)
    red_x = np.clip((N + 0.515) / 0.135, 0, 1) ** 1.3
    red_y = 0.52 + 0.48 * np.exp(-((D - 0.098) / 0.044) ** 2)
    R += 180.0 * red_x * red_y
    # Pale band under SC2
    R += 24.0 * _rot_gauss_norm(N, D, -0.95, 0.082, 0.09, 0.048, -18.0, xspan, yspan)
    R += gaussian_filter(rng.normal(0, 1.4, (ny, nx)), sigma=(0.3, 2.5))

    # SC2 (相态2) main tilted dark pocket (visual tilt ≈ -26 deg)
    g_sc2 = _rot_gauss_norm(N, D, -1.01, 0.101, 0.108, 0.082, -26.0, xspan, yspan)
    g_sc3 = _rot_gauss_norm(N, D, -0.97, 0.088, 0.072, 0.055, -18.0, xspan, yspan)
    sc_mask = np.clip(1.08 * g_sc2 + 0.65 * g_sc3, 0, 1)
    R = R * (1.0 - 0.90 * np.clip((sc_mask - 0.15) / 0.58, 0, 1))

    # SC4 (相态4) thin dark horizontal sliver at upper right
    g_sc4 = _rot_gauss_norm(N, D, -0.63, 0.145, 0.068, 0.020, 0.0, xspan, yspan)
    R = R * (1.0 - 0.80 * np.clip((g_sc4 - 0.18) / 0.58, 0, 1))
    return n, d, np.clip(R, 0, 300)


def _gen_inset_b(rng):
    nx, ny = 120, 120
    I = np.linspace(-48, 48, nx)
    B = np.linspace(-8.6, 8.6, ny)
    II, BB = np.meshgrid(I, B)

    # Background pale warm peach (~118 Ohm)
    Z = np.full_like(II, 122.0)
    # Two strong warm-red vertical/curved lobes outside diamond
    r_ell = np.sqrt((II / 22.0) ** 2 + (BB / 3.8) ** 2)
    lobes = np.exp(-((np.abs(II) - 21.5) / 9.5) ** 2) * np.exp(-(BB / 3.8) ** 2)
    Z += 68.0 * lobes
    # Slight cool-blue outer diamond halo + sharp navy vertical diamond core
    diamond = np.abs(II) / 16.5 + np.abs(BB) / 3.8
    # Narrow vertical stem extending up to ±7.2 mT
    stem = np.exp(-(II / 3.6) ** 2) * np.clip(1.0 - (np.abs(BB) / 7.5) ** 3, 0, 1)
    halo = np.clip(1.25 - diamond, 0, 1) ** 1.4
    core = np.clip(1.0 - (np.abs(II) / 12.8 + np.abs(BB) / 3.1), 0, 1)
    cool_mask = np.clip(0.88 * halo + 0.72 * stem, 0, 1)
    Z = Z - 96.0 * cool_mask - 28.0 * core
    # Faint ripple along outside
    Z += gaussian_filter(rng.normal(0, 2.2, (ny, nx)), sigma=(0.8, 0.8))
    return I, B, np.clip(Z, 4, 210)


def _gen_inset_f(rng):
    nx, ny = 120, 120
    I = np.linspace(-25, 25, nx)
    B = np.linspace(-6.5, 6.5, ny)
    II, BB = np.meshgrid(I, B)

    # Background coral-salmon (~130 Ohm)
    Z = np.full_like(II, 132.0)
    # Deep maroon vertical lobes at I ≈ ±12.5 nA
    lobes = np.exp(-((np.abs(II) - 12.5) / 4.2) ** 2) * np.exp(-(BB / 2.9) ** 2)
    Z += 45.0 * lobes
    # Bright white-to-ice outer diamond rim
    rim_dist = np.abs(II) / 8.8 + np.abs(BB) / 4.6
    rim = np.exp(-((rim_dist - 0.92) / 0.25) ** 2)
    # Deep blue diamond core with elongated vertical tip
    core_dist = np.abs(II) / 6.2 + np.abs(BB) / 3.8
    stem = np.exp(-(II / 2.3) ** 2) * np.exp(-(BB / 4.6) ** 2)
    core = np.clip(1.05 - core_dist, 0, 1) ** 1.1
    Z = Z - 38.0 * rim - 108.0 * np.clip(core + 0.58 * stem, 0, 1)
    Z += gaussian_filter(rng.normal(0, 1.8, (ny, nx)), sigma=(0.7, 0.7))
    return I, B, np.clip(Z, 18, 175)


def _gen_fft_c(rng):
    nx, ny = 180, 130
    n = np.linspace(-1.60, -0.60, nx)
    f = np.linspace(0.0, 1.72, ny)
    N, F = np.meshgrid(n, f)

    Z = np.full_like(N, 0.04)
    # Background subtle horizontal FFT bands / noise
    Z += 0.05 * np.exp(-((F - 0.02) / 0.04) ** 2)
    Z += np.abs(gaussian_filter(rng.normal(0, 0.045, (ny, nx)), sigma=(0.4, 3.0)))

    # Main bright dispersive mode f1: curves up from (-1.6, 0.52) to (-0.6, 1.18)
    f1_y = 0.54 + 0.14 * (N + 1.60) + 0.50 * np.clip(N + 1.25, 0, 1) ** 1.35
    amp1 = (
        0.52
        + 0.45 * np.exp(-((N + 1.07) / 0.09) ** 2)
        + 0.55 * np.exp(-((N + 0.88) / 0.10) ** 2)
        + 0.48 * np.exp(-((N + 0.69) / 0.07) ** 2)
    )
    Z += amp1 * np.exp(-((F - f1_y) / 0.028) ** 2)
    # Secondary faint upper replica
    f1_hi = f1_y + 0.52 + 0.08 * (N + 1.1)
    Z += 0.24 * np.exp(-((F - f1_hi) / 0.032) ** 2)
    f1_hi2 = f1_y + 0.34
    Z += 0.16 * np.exp(-((F - f1_hi2) / 0.026) ** 2)

    # Subtle lower branch f2 (left)
    f2_y = 0.14 + 0.25 * (N + 1.60)
    Z += 0.28 * np.exp(-((F - f2_y) / 0.024) ** 2) * np.exp(-((N + 1.35) / 0.24) ** 2)

    # Branch f3 rising from (-1.20, 0.18) to (-0.60, 0.65)
    f3_y = 0.15 + 0.72 * np.clip(N + 1.22, 0, 1)
    Z += 0.34 * np.exp(-((F - f3_y) / 0.026) ** 2) * np.clip((N + 1.25) / 0.22, 0, 1)

    # Faint branch f4 near right edge
    f4_y = 0.65 + 0.88 * np.clip(N + 0.88, 0, 1)
    Z += 0.30 * np.exp(-((F - f4_y) / 0.028) ** 2) * np.exp(-((N + 0.70) / 0.15) ** 2)

    # Discrete vertical pixel fluctuation lines mimicking real FFT
    col_mod = 0.82 + 0.32 * rng.uniform(0, 1, (1, nx))
    Z *= col_mod
    return n, f, np.clip(Z, 0, 1.0)


def _gen_panel_e_top(rng):
    nx, ny = 180, 100
    n = np.linspace(-0.805, -0.545, nx)
    d = np.linspace(140.5, 147.2, ny)
    N, D = np.meshgrid(n, d)

    # Warm peach-salmon background with slight horizontal gradient
    Z = 114.0 + 16.0 * np.exp(-((D - 144.0) / 4.5) ** 2)
    # Diagonal boundary ridge on right side (from (-0.65, 140.5) to (-0.56, 147.2))
    ridge_x = -0.648 + 0.0138 * (D - 140.5)
    ridge = np.exp(-((N - ridge_x) / 0.011) ** 2)
    Z += 30.0 * ridge
    Z += 10.0 * np.clip((N - ridge_x) / 0.04, 0, 1)

    # Rounded triangular pale-blue SC4 pocket inside left of ridge
    top_edge = 145.75 - 12.0 * (N + 0.665) ** 2
    left_edge_y = 142.35 + 34.0 * np.clip(-0.665 - N, 0, 0.2)
    right_edge_y = 142.35 + 48.0 * np.clip(N + 0.665, 0, 0.2)
    in_tri = (
        np.clip((top_edge - D) / 0.55, 0, 1)
        * np.clip((D - np.maximum(left_edge_y, right_edge_y)) / 0.55, 0, 1)
        * np.clip((ridge_x - 0.010 - N) / 0.016, 0, 1)
    )
    Z = Z - 38.0 * np.clip(in_tri * 1.4, 0, 1) - 24.0 * (in_tri ** 1.4)
    row_noise = rng.normal(0, 1.8, (ny, 1))
    Z += row_noise + gaussian_filter(rng.normal(0, 2.2, (ny, nx)), sigma=(0.3, 1.4))
    return n, d, np.clip(Z, 7, 170)


def _gen_panel_e_bot(rng):
    nx, ny = 180, 100
    n = np.linspace(-0.850, -0.585, nx)
    d = np.linspace(136.5, 143.2, ny)
    N, D = np.meshgrid(n, d)

    # Warm salmon background
    Z = 122.0 + 14.0 * np.exp(-((D - 140.0) / 5.0) ** 2)
    # Right diagonal ridge from (-0.695, 136.5) to (-0.60, 143.2)
    ridge_x = -0.695 + 0.0142 * (D - 136.5)
    Z += 26.0 * np.exp(-((N - ridge_x) / 0.012) ** 2)
    Z += 8.0 * np.clip((N - ridge_x) / 0.04, 0, 1)

    # Proper closed triangle: top flat at 141.75, apex at (-0.700, 137.45),
    # left corner at (-0.805, 141.75), right corner at (-0.618, 141.75)
    top_edge = 141.75 - 0.35 * np.abs(N + 0.705)
    left_edge_y = 137.45 + 40.8 * np.clip(-0.700 - N, 0, 0.25)
    right_edge_y = 137.45 + 51.8 * np.clip(N + 0.700, 0, 0.25)
    bot_bound = np.maximum(left_edge_y, right_edge_y)

    halo_mask = (
        np.clip((top_edge + 0.40 - D) / 0.36, 0, 1)
        * np.clip((D - (bot_bound - 0.45)) / 0.36, 0, 1)
        * np.clip((ridge_x - 0.002 - N) / 0.014, 0, 1)
    )
    core_mask = (
        np.clip((top_edge - D) / 0.26, 0, 1)
        * np.clip((D - bot_bound) / 0.28, 0, 1)
        * np.clip((ridge_x - 0.009 - N) / 0.010, 0, 1)
    )
    Z = Z - 54.0 * halo_mask - 58.0 * core_mask
    row_noise = rng.normal(0, 1.8, (ny, 1))
    Z += row_noise + gaussian_filter(rng.normal(0, 2.2, (ny, nx)), sigma=(0.3, 1.3))
    return n, d, np.clip(Z, 7, 170)


def _draw_fermi_box(ax, x_center, y_center, box_w, box_h, color_stroke, filled_dot=True):
    # Outer 2x2 grid rectangle
    x0 = x_center - box_w / 2.0
    y0 = y_center - box_h / 2.0
    rect = Rectangle((x0, y0), box_w, box_h, fill=False, edgecolor="#222222", linewidth=0.75, zorder=4)
    ax.add_patch(rect)
    ax.plot([x_center, x_center], [y0, y0 + box_h], color="#222222", linewidth=0.65, zorder=4)
    ax.plot([x0, x0 + box_w], [y_center, y_center], color="#222222", linewidth=0.65, zorder=4)

    # Top two quadrants: rounded orange triangles
    for side in (-1, 1):
        qc_x = x_center + side * box_w * 0.25
        qc_y = y_center + box_h * 0.25
        tw = box_w * 0.155
        th = box_h * 0.165
        if filled_dot:
            # Pointing UP with rounded base and orange dot inside (matching reference left)
            pts = np.array([
                [qc_x - tw * 0.90, qc_y - th * 0.65],
                [qc_x + tw * 0.90, qc_y - th * 0.65],
                [qc_x, qc_y + th * 0.85],
            ])
        else:
            # Symmetric hollow triangles pointing outward/inward (matching reference right)
            pts = np.array([
                [qc_x + side * tw * 0.85, qc_y - th * 0.68],
                [qc_x - side * tw * 0.85, qc_y],
                [qc_x + side * tw * 0.85, qc_y + th * 0.68],
            ])
        poly = Polygon(pts, closed=True, facecolor="none", edgecolor=color_stroke,
                       linewidth=2.3, joinstyle="round", zorder=5)
        ax.add_patch(poly)
        if filled_dot:
            dot = Ellipse((qc_x, qc_y - th * 0.12),
                          width=tw * 0.56, height=th * 0.56,
                          facecolor=color_stroke, edgecolor="none", zorder=6)
            ax.add_patch(dot)


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260658)
    cmap_div, cmap_fft, col = _make_themes()

    # Figure size matches reference AR = 1584 / 1839 = 0.861
    fig = plt.figure(figsize=(8.6, 10.0), facecolor="#FFFFFF")

    # Invisible tiny near-white corner anchors to lock exact AR under bbox_inches="tight"
    fig.patches.append(Rectangle((0.0005, 0.0005), 0.001, 0.001, transform=fig.transFigure,
                                 facecolor="#FEFEFE", edgecolor="none", zorder=-10))
    fig.patches.append(Rectangle((0.9985, 0.9985), 0.001, 0.001, transform=fig.transFigure,
                                 facecolor="#FEFEFE", edgecolor="none", zorder=-10))

    # =========================================================================
    # PANEL a: Dual phase diagrams (B_parallel = 0 T and 8.0 T)
    # =========================================================================
    fig.text(0.012, 0.976, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    _add_colorbar(fig, [0.415, 0.953, 0.068, 0.018], cmap_div, 0, 300, r"$R_{xx}\ (\Omega)$", "0", "300", fontsize=8.0)

    ax_a1 = fig.add_axes([0.082, 0.752, 0.401, 0.191])
    n1, d1, R1 = _gen_panel_a_top(rng)
    ax_a1.imshow(R1, origin="lower", aspect="auto", cmap=cmap_div, norm=Normalize(0, 300),
                 extent=[n1[0], n1[-1], d1[0], d1[-1]], interpolation="bilinear")
    _style_clean_axes(ax_a1, show_top=True, show_right=True)
    ax_a1.set_xticks([-1.2, -0.9, -0.6])
    ax_a1.set_xticklabels([])
    ax_a1.set_yticks([0.05, 0.09, 0.13])
    ax_a1.text(-1.305, 0.133, r"$B_\parallel = 0\ \mathrm{T}$", color="#FFFFFF", fontsize=8.5, ha="left", va="center")
    # Dashed white ellipse around SC2 (drawn cleanly in visual coords)
    ex1, ey1 = _ellipse_curve_norm(-1.158, 0.0715, 0.148, 0.118, -24.0,
                                   n1[-1] - n1[0], d1[-1] - d1[0])
    ax_a1.plot(ex1, ey1, color="#FFFFFF", linestyle="--", linewidth=0.95, zorder=4)
    ax_a1.text(-1.142, 0.091, "相态2", color="#FFFFFF", fontsize=8.4, ha="center", va="center")
    ax_a1.text(-1.178, 0.052, "相态3", color="#FFFFFF", fontsize=8.4, ha="center", va="center")
    ax_a1.scatter([-1.162], [0.065], s=32, facecolor=col["c_0T"], edgecolor="none", zorder=6)

    ax_a2 = fig.add_axes([0.082, 0.548, 0.401, 0.191])
    n2, d2, R2 = _gen_panel_a_bot(rng)
    ax_a2.imshow(R2, origin="lower", aspect="auto", cmap=cmap_div, norm=Normalize(0, 300),
                 extent=[n2[0], n2[-1], d2[0], d2[-1]], interpolation="bilinear")
    _style_clean_axes(ax_a2, show_top=True, show_right=True)
    ax_a2.set_xticks([-1.1, -0.8, -0.5])
    ax_a2.set_xticklabels(["−1.1", "−0.8", "−0.5"])
    ax_a2.set_yticks([0.08, 0.12, 0.16])
    ax_a2.set_xlabel(r"$n\ (10^{12}\ \mathrm{cm^{-2}})$", fontsize=8.8, labelpad=3)
    ax_a2.text(-1.185, 0.159, r"$B_\parallel = 8.0\ \mathrm{T}$", color="#FFFFFF", fontsize=8.5, ha="left", va="center")
    ex2, ey2 = _ellipse_curve_norm(-1.008, 0.100, 0.145, 0.120, -26.0,
                                   n2[-1] - n2[0], d2[-1] - d2[0])
    ax_a2.plot(ex2, ey2, color="#FFFFFF", linestyle="--", linewidth=0.95, zorder=4)
    ax_a2.text(-0.998, 0.120, "相态2", color="#FFFFFF", fontsize=8.4, ha="center", va="center")
    ax_a2.text(-1.028, 0.080, "相态3", color="#FFFFFF", fontsize=8.4, ha="center", va="center")
    ax_a2.text(-0.625, 0.154, "相态4", color="#FFFFFF", fontsize=8.4, ha="center", va="center")
    ax_a2.scatter([-1.052], [0.095], s=32, facecolor=col["c_8T"], edgecolor="none", zorder=6)

    # Shared y-label for panel a
    fig.text(0.019, 0.745, r"$D/\varepsilon_0\ (\mathrm{V\ nm^{-1}})$", rotation=90,
             ha="center", va="center", fontsize=8.8, color="#111111")

    # =========================================================================
    # PANEL b: R_xx vs T with inset dV_xx/dI
    # =========================================================================
    fig.text(0.517, 0.976, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_b = fig.add_axes([0.592, 0.722, 0.391, 0.222])
    _style_clean_axes(ax_b, show_top=False, show_right=False)
    ax_b.text(0.0, 1.03, "相态2", transform=ax_b.transAxes, fontsize=8.8, ha="left", va="bottom", color="#111111")

    T = np.linspace(25, 130, 110)
    # 0 T curve: transition around 52 mK
    R_0 = 18.0 + 71.0 / (1.0 + np.exp(-(T - 53.5) / 2.2)) + rng.normal(0, 0.65, T.size)
    # 8.0 T curve: transition around 71 mK
    R_8 = 5.5 + 84.0 / (1.0 + np.exp(-(T - 72.5) / 2.0)) + rng.normal(0, 0.65, T.size)
    # Add small gentle upward drift at high T
    R_0 += 0.04 * np.clip(T - 65, 0, 70)
    R_8 += 0.06 * np.clip(T - 85, 0, 50)
    # Slight dip at low T for 0 T matching reference
    R_0[:16] -= np.linspace(1.6, 0.0, 16)

    ax_b.plot(T, R_0, color=col["c_0T"], lw=2.4, label="0", solid_capstyle="round")
    ax_b.plot(T, R_8, color=col["c_8T"], lw=2.4, label="8.0", solid_capstyle="round")
    ax_b.set_xlim(25, 130)
    ax_b.set_ylim(-2, 96)
    ax_b.set_xticks([40, 80, 120])
    ax_b.set_yticks([0, 45, 90])
    ax_b.set_xlabel(r"$T\ (\mathrm{mK})$", fontsize=8.8, labelpad=3)
    ax_b.set_ylabel(r"$R_{xx}\ (\Omega)$", fontsize=8.8, labelpad=4)
    leg_b = ax_b.legend(title=r"$B_\parallel\ (\mathrm{T})$", loc="upper left",
                        bbox_to_anchor=(0.01, 0.90), frameon=False, fontsize=8.0,
                        handlelength=1.4, labelspacing=0.6)
    leg_b.get_title().set_fontsize(8.0)

    # Inset b
    _add_colorbar(fig, [0.922, 0.888, 0.052, 0.011], cmap_div, 4, 210,
                  r"$\mathrm{d}V_{xx}/\mathrm{d}I\ (\Omega)$", "4", "210", fontsize=7.5)
    ax_bi = fig.add_axes([0.818, 0.768, 0.156, 0.114])
    Ib, Bb, Zb = _gen_inset_b(rng)
    ax_bi.imshow(Zb, origin="lower", aspect="auto", cmap=cmap_div, norm=Normalize(4, 210),
                 extent=[Ib[0], Ib[-1], Bb[0], Bb[-1]], interpolation="bilinear")
    _style_clean_axes(ax_bi, show_top=True, show_right=True)
    ax_bi.set_xticks([-30, 0, 30])
    ax_bi.set_xticklabels(["−30", "0", "30"], fontsize=7.5)
    ax_bi.set_yticks([-8, 0, 8])
    ax_bi.set_yticklabels(["−8", "0", "8"], fontsize=7.5)
    ax_bi.tick_params(length=2.2, pad=2)
    ax_bi.set_xlabel(r"$I\ (\mathrm{nA})$", fontsize=7.8, labelpad=1.5)
    ax_bi.set_ylabel(r"$B_\perp\ (\mathrm{mT})$", fontsize=7.8, labelpad=1.5)

    # =========================================================================
    # PANEL c: FFT heatmap + Fermi-surface pocket schematic
    # =========================================================================
    fig.text(0.517, 0.665, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    _add_colorbar(fig, [0.916, 0.625, 0.067, 0.018], cmap_fft, 0, 1,
                  r"FFT 谱 ($R_{xx}(1/B_\perp)$)", "低", "高", fontsize=8.0)

    ax_c1 = fig.add_axes([0.592, 0.449, 0.391, 0.168])
    nc, fc, Zc = _gen_fft_c(rng)
    ax_c1.imshow(Zc, origin="lower", aspect="auto", cmap=cmap_fft, norm=Normalize(0, 1.0),
                 extent=[nc[0], nc[-1], fc[0], fc[-1]], interpolation="nearest")
    _style_clean_axes(ax_c1, show_top=True, show_right=True)
    ax_c1.set_xticks([-1.5, -1.2, -0.9, -0.6])
    ax_c1.set_xticklabels([])
    ax_c1.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax_c1.set_yticklabels(["0", "1/2", "1", "3/2"])
    ax_c1.set_ylabel(r"$f_\nu$", fontsize=9.0, labelpad=5)

    # White dashed arrows & labels f1, f2, f3, f4
    arr_kw = dict(arrowstyle="-|>", color="#FFFFFF", lw=0.85, ls="--", mutation_scale=7)
    ax_c1.annotate(r"$f_1$", xy=(-1.44, 0.68), xytext=(-1.44, 1.15), ha="center", va="bottom",
                   color="#FFFFFF", fontsize=8.5, arrowprops=arr_kw)
    ax_c1.annotate(r"$f_2$", xy=(-1.38, 0.19), xytext=(-1.53, 0.36), ha="center", va="center",
                   color="#FFFFFF", fontsize=8.5, arrowprops=arr_kw)
    ax_c1.annotate(r"$f_3$", xy=(-1.08, 0.21), xytext=(-1.23, 0.38), ha="center", va="center",
                   color="#FFFFFF", fontsize=8.5, arrowprops=arr_kw)
    ax_c1.annotate(r"$f_4$", xy=(-0.69, 0.69), xytext=(-0.66, 1.18), ha="center", va="bottom",
                   color="#FFFFFF", fontsize=8.5, arrowprops=arr_kw)

    # Bottom schematic strip under FFT
    ax_c2 = fig.add_axes([0.592, 0.360, 0.391, 0.080])
    ax_c2.set_xlim(-1.60, -0.60)
    ax_c2.set_ylim(0.0, 1.0)
    _style_clean_axes(ax_c2, show_top=True, show_right=True)
    ax_c2.set_xticks([-1.5, -1.2, -0.9, -0.6])
    ax_c2.set_xticklabels(["−1.5", "−1.2", "−0.9", "−0.6"])
    ax_c2.set_yticks([])
    ax_c2.set_xlabel(r"$n\ (10^{12}\ \mathrm{cm^{-2}})$", fontsize=8.8, labelpad=3)

    # Shaded SC2 region
    ax_c2.axvspan(-1.11, -1.00, color="#D5D5D5", alpha=1.0, zorder=1)
    ax_c2.text(-1.055, 0.50, "相态2", ha="center", va="center", fontsize=8.2, color="#111111", zorder=3)

    # Left & right pocket schematic boxes (crisp square-ish proportions)
    _draw_fermi_box(ax_c2, -1.27, 0.50, 0.150, 0.80, col["pocket"], filled_dot=True)
    _draw_fermi_box(ax_c2, -0.78, 0.50, 0.150, 0.80, col["pocket"], filled_dot=False)

    # =========================================================================
    # PANEL d: Hall resistance R_xy vs B_perp
    # =========================================================================
    fig.text(0.012, 0.483, "d", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_d = fig.add_axes([0.082, 0.360, 0.401, 0.112])
    _style_clean_axes(ax_d, show_top=False, show_right=False)

    B_d = np.linspace(-40, 40, 260)
    Rxy_0 = 0.222 * B_d + rng.normal(0, 0.65, B_d.size)
    Rxy_8 = 0.222 * B_d + 0.18 + rng.normal(0, 0.68, B_d.size)
    ax_d.plot(B_d, Rxy_0, color=col["c_0T"], lw=1.45)
    ax_d.plot(B_d, Rxy_8, color=col["c_8T"], lw=1.45)
    ax_d.set_xlim(-40, 40)
    ax_d.set_ylim(-11.5, 12.5)
    ax_d.set_xticks([-40, -20, 0, 20, 40])
    ax_d.set_xticklabels(["−40", "−20", "0", "20", "40"])
    ax_d.set_yticks([-10, 0, 10])
    ax_d.set_yticklabels(["−10", "0", "10"])
    ax_d.set_xlabel(r"$B_\perp\ (\mathrm{mT})$", fontsize=8.8, labelpad=3)
    ax_d.set_ylabel(r"$R_{xy}\ (\Omega)$", fontsize=8.8, labelpad=3)
    ax_d.text(-37.0, 7.2, "相态2", fontsize=8.6, color="#111111", ha="left", va="center")

    # Sweep direction arrows
    ax_d.annotate("", xy=(-5, 6.2), xytext=(-17, 6.2),
                  arrowprops=dict(arrowstyle="-|>", color=col["c_0T"], lw=1.2, mutation_scale=8))
    ax_d.annotate("", xy=(5, -5.8), xytext=(17, -5.8),
                  arrowprops=dict(arrowstyle="-|>", color=col["c_8T"], lw=1.2, mutation_scale=8))

    # =========================================================================
    # PANEL e: Zoom-in SC4 phase diagrams (8.0 T and 8.835 T)
    # =========================================================================
    fig.text(0.517, 0.305, "e", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    _add_colorbar(fig, [0.916, 0.278, 0.067, 0.018], cmap_div, 7, 170,
                  r"$R_{xx}\ (\Omega)$", "7", "170", fontsize=8.0)

    ax_e1 = fig.add_axes([0.592, 0.160, 0.391, 0.108])
    ne1, de1, Ze1 = _gen_panel_e_top(rng)
    ax_e1.imshow(Ze1, origin="lower", aspect="auto", cmap=cmap_div, norm=Normalize(7, 170),
                 extent=[ne1[0], ne1[-1], de1[0], de1[-1]], interpolation="bilinear")
    _style_clean_axes(ax_e1, show_top=True, show_right=True)
    ax_e1.set_xticks([-0.8, -0.7, -0.6])
    ax_e1.set_xticklabels(["−0.8", "−0.7", "−0.6"])
    ax_e1.set_yticks([141, 146])
    ax_e1.text(-0.798, 146.0, r"$B_\parallel = 8.0\ \mathrm{T}$", fontsize=8.3, color="#111111", ha="left", va="center")
    ax_e1.text(-0.585, 141.7, "相态4", fontsize=8.3, color="#111111", ha="center", va="center")

    ax_e2 = fig.add_axes([0.592, 0.044, 0.391, 0.108])
    ne2, de2, Ze2 = _gen_panel_e_bot(rng)
    ax_e2.imshow(Ze2, origin="lower", aspect="auto", cmap=cmap_div, norm=Normalize(7, 170),
                 extent=[ne2[0], ne2[-1], de2[0], de2[-1]], interpolation="bilinear")
    _style_clean_axes(ax_e2, show_top=True, show_right=True)
    ax_e2.set_xticks([-0.8, -0.7, -0.6])
    ax_e2.set_xticklabels(["−0.8", "−0.7", "−0.6"])
    ax_e2.set_yticks([137, 142])
    ax_e2.set_xlabel(r"$n\ (10^{12}\ \mathrm{cm^{-2}})$", fontsize=8.8, labelpad=3)
    ax_e2.text(-0.842, 137.4, r"$B_\parallel = 8.835\ \mathrm{T}$", fontsize=8.3, color="#111111", ha="left", va="center")
    ax_e2.text(-0.625, 137.6, "相态4", fontsize=8.3, color="#111111", ha="center", va="center")

    fig.text(0.531, 0.156, r"$D/\varepsilon_0\ (\mathrm{mV\ nm^{-1}})$", rotation=90,
             ha="center", va="center", fontsize=8.8, color="#111111")

    # =========================================================================
    # PANEL f: Temperature-dependent R_xx(n) curves + inset dV_xx/dI
    # =========================================================================
    fig.text(0.012, 0.305, "f", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_f = fig.add_axes([0.082, 0.044, 0.401, 0.236])
    _style_clean_axes(ax_f, show_top=False, show_right=False)
    ax_f.text(0.0, 1.03, r"$B_\parallel = 8.835\ \mathrm{T}$, 相态4", transform=ax_f.transAxes,
              fontsize=8.6, ha="left", va="bottom", color="#111111")

    nf = np.linspace(-0.995, -0.605, 180)
    base = 108.0 + 70.0 * (nf + 1.00)
    # Slight roll-off above n = -0.63
    roll = np.where(nf > -0.632, -450.0 * (nf + 0.632), 0.0)
    base += roll
    # Bump right at the edge of SC4 (-0.635)
    base += 5.0 * np.exp(-((nf + 0.632) / 0.010) ** 2)

    # Asymmetric superconducting trough envelope (n from -0.80 to -0.632)
    left_turn = 1.0 / (1.0 + np.exp(-(nf + 0.772) / 0.011))
    right_turn = 1.0 / (1.0 + np.exp((nf + 0.636) / 0.0045))
    trough = left_turn * right_turn * (0.80 + 0.25 * np.exp(-((nf + 0.680) / 0.045) ** 2))
    # Gentle oscillations along the very bottom for 6 mK
    ripple = 1.6 * np.sin(2.0 * np.pi * (nf + 0.76) / 0.022) * trough

    temps = [
        ("6", 1.00, col["t_6"], 1.9, True),
        ("36", 0.78, col["t_36"], 1.8, False),
        ("43", 0.59, col["t_43"], 1.8, False),
        ("50", 0.31, col["t_50"], 1.8, False),
        ("70", 0.03, col["t_70"], 1.7, False),
        ("75", 0.01, col["t_75"], 1.7, False),
    ]
    # Plot from warmest to coldest so 6 mK stays on top
    handles = {}
    for label, depth, c_hex, lw, is_cold in reversed(temps):
        dip = 104.0 * depth * trough
        noise = rng.normal(0, 1.35, nf.size)
        y = np.clip(base - dip + noise + (ripple if is_cold else 0.0), 18.0, 152.0)
        ln, = ax_f.plot(nf, y, color=c_hex, lw=lw, solid_capstyle="round")
        handles[label] = ln

    ax_f.set_xlim(-0.995, -0.605)
    ax_f.set_ylim(8, 155)
    ax_f.set_xticks([-0.95, -0.80, -0.65])
    ax_f.set_xticklabels(["−0.95", "−0.80", "−0.65"])
    ax_f.set_yticks([20, 70, 120])
    ax_f.set_xlabel(r"$n\ (10^{12}\ \mathrm{cm^{-2}})$", fontsize=8.8, labelpad=3)
    ax_f.set_ylabel(r"$R_{xx}\ (\Omega)$", fontsize=8.8, labelpad=3)

    # Dashed downward arrow near minimum
    ax_f.annotate("", xy=(-0.692, 9.5), xytext=(-0.692, 32.0),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, ls="--", mutation_scale=7.5))

    # Compact horizontal 2x3 legend matching reference (col-major order)
    order = ["6", "43", "70", "36", "50", "75"]
    leg_f = ax_f.legend([handles[k] for k in order], order, ncol=3, loc="upper left",
                        bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=7.9,
                        handlelength=1.25, columnspacing=1.0, handletextpad=0.45)
    ax_f.text(0.49, 0.915, r"$T\ (\mathrm{mK})$", transform=ax_f.transAxes,
              fontsize=8.0, ha="left", va="center", color="#111111")

    # Inset f positioned neatly below the curves (zero overlap!)
    _add_colorbar(fig, [0.228, 0.173, 0.050, 0.0095], cmap_div, 18, 175,
                  r"$\mathrm{d}V_{xx}/\mathrm{d}I\ (\Omega)$", "18", "175", fontsize=7.3)
    ax_fi = fig.add_axes([0.140, 0.073, 0.138, 0.092])
    If, Bf, Zf = _gen_inset_f(rng)
    ax_fi.imshow(Zf, origin="lower", aspect="auto", cmap=cmap_div, norm=Normalize(18, 175),
                 extent=[If[0], If[-1], Bf[0], Bf[-1]], interpolation="bilinear")
    _style_clean_axes(ax_fi, show_top=True, show_right=True)
    ax_fi.set_xticks([-20, 0, 20])
    ax_fi.set_xticklabels(["−20", "0", "20"], fontsize=7.5)
    ax_fi.set_yticks([-6, 0, 6])
    ax_fi.set_yticklabels(["−6", "0", "6"], fontsize=7.5)
    ax_fi.tick_params(length=2.2, pad=2)
    ax_fi.set_xlabel(r"$I\ (\mathrm{nA})$", fontsize=7.8, labelpad=1.5)
    ax_fi.set_ylabel(r"$B_\perp\ (\mathrm{mT})$", fontsize=7.8, labelpad=1.5)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
