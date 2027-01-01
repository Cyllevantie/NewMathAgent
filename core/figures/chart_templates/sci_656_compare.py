# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _hex_to_rgb(h: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(h), dtype=float)


def _shade_ramp(base_hex: str, n: int, rng: np.random.Generator) -> list[str]:
    """Generate a rich multi-shade palette around a single base color."""
    rgb = _hex_to_rgb(base_hex)
    hsv = mcolors.rgb_to_hsv(rgb)
    h0, s0, v0 = float(hsv[0]), float(hsv[1]), float(hsv[2])
    colors = []
    for i in range(n):
        t = i / max(n - 1, 1)
        dh = float(rng.uniform(-0.022, 0.022))
        s = np.clip(s0 * (0.58 + 0.50 * (0.5 + 0.5 * np.sin(t * 9.0 + 0.4))), 0.25, 0.98)
        v = np.clip(0.32 + 0.60 * (0.5 + 0.5 * np.cos(t * 11.0 + 1.0)) * (0.8 + 0.25 * v0), 0.26, 0.95)
        h = (h0 + dh) % 1.0
        colors.append(mcolors.to_hex(mcolors.hsv_to_rgb([h, s, v])))
    return colors


def _resolve_colors():
    """Return row palettes, hatch fills, row label colors, and panel bg."""
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    rng = np.random.default_rng(65601)

    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        b1 = mcolors.to_hex(cmap(0.20))
        b2 = mcolors.to_hex(cmap(0.55))
        b3 = mcolors.to_hex(cmap(0.86))
        row_colors = [
            _shade_ramp(b1, 30, rng),
            _shade_ramp(b2, 22, rng),
            _shade_ramp(b3, 14, rng),
        ]
        bottom_colors = [
            mcolors.to_hex(cmap(0.28)),
            mcolors.to_hex(cmap(0.62)),
            mcolors.to_hex(cmap(0.82)),
        ]
        hatch_colors = [
            mcolors.to_hex(cmap(0.22)),
            mcolors.to_hex(cmap(0.58)),
            mcolors.to_hex(cmap(0.85)),
        ]
        label_colors = [b1, b2, b3]
        bg_color = "#D4D3D4"
        return row_colors, bottom_colors, hatch_colors, label_colors, bg_color

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        b1, b2, b3 = pal[0], pal[1], pal[2]
        row_colors = [
            _shade_ramp(b1, 30, rng),
            _shade_ramp(b2, 22, rng),
            _shade_ramp(b3, 14, rng),
        ]
        bottom_colors = [b1, b2, b3]
        hatch_colors = [b1, b2, b3]
        label_colors = [b1, b2, b3]
        bg_color = "#D4D3D4"
        return row_colors, bottom_colors, hatch_colors, label_colors, bg_color

    # Exact reference colors
    blue_palette = [
        "#589BCB", "#1D6FB3", "#125293", "#3B84BF", "#76B4DF", "#2368A5",
        "#0E4B8A", "#4A90C7", "#8EC3E7", "#195B99", "#2B74B2", "#69A9D7",
        "#124F8C", "#3D85C0", "#7BB8E2", "#2064A0", "#0C447D", "#5196CA",
        "#92C6EA", "#1D639F", "#2E78B6", "#62A4D3", "#104A84", "#448BC3",
        "#81BCE4", "#2770AD", "#165792", "#5C9ED0", "#3882BD", "#0F4E8A",
    ]
    orange_palette = [
        "#F68232", "#C84018", "#F37B2A", "#8B3911", "#E66D1F", "#B2450D",
        "#D95616", "#F89346", "#9E3B0F", "#CD4B14", "#EB7424", "#782E0A",
        "#E2621A", "#F58638", "#AD410D", "#BF4E14", "#DA5D1A", "#88340E",
        "#F07728", "#C44812", "#E86C22", "#6E2808",
    ]
    red_palette = [
        "#F7694C", "#D92D26", "#B81D18", "#E64635", "#C4231D", "#9E1915",
        "#EF5841", "#B9201B", "#DC362B", "#E84B37", "#A61A16", "#CD2922",
        "#961714", "#C92720",
    ]
    return (
        [blue_palette, orange_palette, red_palette],
        ["#68AAD8", "#FA8D3B", "#F7694C"],
        ["#4E97CE", "#F68232", "#F7694C"],
        ["#1A3CE6", "#F68232", "#F22624"],
        "#D4D3D4",
    )


def _interp_curve(t: np.ndarray, knots_t: list[float], knots_y: list[float]) -> np.ndarray:
    return np.interp(t, knots_t, knots_y, left=knots_y[0], right=knots_y[-1])


def _draw_hatched_band(
    ax: plt.Axes,
    t: np.ndarray,
    y_lo: np.ndarray,
    y_hi: np.ndarray,
    facecolor: str,
    direction: str = "\\",
    spacing: float = 0.035,
    lw: float = 1.65,
) -> None:
    """Draw a crisp diagonal-striped band clipped cleanly to [y_lo, y_hi]."""
    mask = (y_hi - y_lo) > 1e-4
    if not np.any(mask):
        return
    idx = np.where(mask)[0]
    i0 = max(0, idx[0] - 1)
    i1 = min(len(t) - 1, idx[-1] + 1)
    ts = t[i0: i1 + 1]
    lo = y_lo[i0: i1 + 1]
    hi = y_hi[i0: i1 + 1]

    verts = np.vstack([np.column_stack([ts, lo]), np.column_stack([ts[::-1], hi[::-1]])])
    poly = mpatches.Polygon(
        verts,
        closed=True,
        facecolor=facecolor,
        edgecolor="none",
        zorder=5,
    )
    ax.add_patch(poly)

    # Convert to axes-relative normalized slope so stripes always appear at ~45 deg visually
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    bbox = ax.get_position()
    fig = ax.figure
    fw, fh = fig.get_size_inches()
    aspect = (bbox.height * fh) / max(bbox.width * fw, 1e-6)
    x_span = xlim[1] - xlim[0]
    y_span = ylim[1] - ylim[0]
    # slope dy/dx in data coordinates for visual angle ~45 deg
    slope = (y_span / x_span) / max(aspect, 1e-6)
    if direction == "\\":
        slope = -slope

    # Sweep intercept in normalized y-space
    xs = np.array([ts[0], ts[-1]])
    y_norm_step = spacing / max(aspect, 1e-6) if direction == "/" else spacing
    # Use a generous range covering the whole wedge box
    y_base_min = np.min(lo - slope * (ts - xlim[0])) - y_span * 0.2
    y_base_max = np.max(hi - slope * (ts - xlim[0])) + y_span * 0.2
    intercepts = np.arange(y_base_min, y_base_max, max(y_span * spacing * 1.45, 0.045))
    for c in intercepts:
        ys = c + slope * (xs - xlim[0])
        line, = ax.plot(xs, ys, color="#0B0B0B", linewidth=lw, solid_capstyle="butt", zorder=6)
        line.set_clip_path(poly)

    # Subtle edge contours for crispness
    ax.plot(ts, lo, color="#1A1A1A", linewidth=0.25, alpha=0.35, zorder=7)
    ax.plot(ts, hi, color="#1A1A1A", linewidth=0.25, alpha=0.35, zorder=7)


def _build_blue_panel(col: int, t: np.ndarray, rng: np.random.Generator):
    """Build (bottom_band, hatch_band, upper_bands) for Row 1 (SD P2)."""
    if col == 0:
        total = _interp_curve(
            t,
            [0, 5, 7, 10, 14, 18, 21, 23, 28, 33, 35, 40, 44, 49, 54],
            [0.000, 0.002, 0.015, 0.085, 0.255, 0.440, 0.595, 0.695, 0.750, 0.735, 0.745, 0.850, 0.875, 0.900, 0.925],
        )
        bottom = _interp_curve(
            t,
            [0, 5, 7, 11, 14, 18, 21, 24, 28, 34, 40, 48, 54],
            [0.000, 0.001, 0.012, 0.080, 0.140, 0.205, 0.215, 0.205, 0.185, 0.200, 0.180, 0.165, 0.148],
        )
        hatch = _interp_curve(
            t,
            [0, 33.5, 35.0, 38.0, 41.0, 46.0, 54.0],
            [0.0, 0.0, 0.055, 0.175, 0.280, 0.345, 0.415],
        )
        dark_mid = _interp_curve(
            t,
            [0, 10, 14, 18, 21, 24, 28, 34, 38, 41, 48, 54],
            [0.0, 0.005, 0.025, 0.095, 0.180, 0.235, 0.255, 0.195, 0.135, 0.110, 0.100, 0.090],
        )
        # 18 thinner bands above
        weights = np.array([0.08, 0.05, 0.11, 0.06, 0.04, 0.09, 0.05, 0.03, 0.10, 0.06, 0.04, 0.07, 0.05, 0.03, 0.06, 0.04, 0.025, 0.015])
        weights /= weights.sum()
    elif col == 1:
        total = _interp_curve(
            t,
            [0, 5, 7, 10, 14, 18, 20, 21, 22.5, 27, 30, 35, 42, 49, 54],
            [0.000, 0.002, 0.025, 0.145, 0.345, 0.560, 0.675, 0.605, 0.720, 0.700, 0.745, 0.775, 0.825, 0.885, 0.920],
        )
        bottom = _interp_curve(
            t,
            [0, 5, 7, 10, 14, 18, 20, 21, 22.5, 28, 35, 40, 48, 54],
            [0.000, 0.001, 0.005, 0.012, 0.018, 0.022, 0.022, 0.018, 0.020, 0.015, 0.010, 0.005, 0.002, 0.002],
        )
        hatch = _interp_curve(
            t,
            [0, 38.5, 42.0, 46.5, 50.0, 54.0],
            [0.0, 0.0, 0.095, 0.215, 0.305, 0.365],
        )
        dark_mid = _interp_curve(
            t,
            [0, 7, 10, 14, 18, 20, 21, 22.5, 27, 33, 39, 44, 49, 54],
            [0.0, 0.015, 0.105, 0.245, 0.390, 0.455, 0.380, 0.440, 0.285, 0.215, 0.185, 0.195, 0.205, 0.185],
        )
        weights = np.array([0.09, 0.04, 0.10, 0.05, 0.07, 0.03, 0.11, 0.05, 0.08, 0.04, 0.06, 0.03, 0.07, 0.05, 0.04, 0.04, 0.03, 0.02])
        weights /= weights.sum()
    else:
        total = _interp_curve(
            t,
            [0, 4, 7, 10, 14, 17, 21, 25, 30, 35, 40, 45, 50, 54],
            [0.000, 0.003, 0.030, 0.125, 0.330, 0.515, 0.640, 0.675, 0.720, 0.760, 0.805, 0.855, 0.900, 0.935],
        )
        bottom = _interp_curve(
            t,
            [0, 4, 7, 10, 14, 18, 21, 27, 34, 41, 47, 54],
            [0.000, 0.002, 0.020, 0.085, 0.195, 0.215, 0.198, 0.185, 0.165, 0.155, 0.130, 0.098],
        )
        hatch = _interp_curve(
            t,
            [0, 39.5, 42.0, 46.0, 50.0, 54.0],
            [0.0, 0.0, 0.075, 0.190, 0.295, 0.375],
        )
        dark_mid = _interp_curve(
            t,
            [0, 10, 14, 17, 21, 26, 33, 40, 46, 54],
            [0.0, 0.015, 0.045, 0.065, 0.075, 0.105, 0.125, 0.110, 0.100, 0.085],
        )
        weights = np.array([0.11, 0.06, 0.09, 0.05, 0.12, 0.07, 0.04, 0.08, 0.06, 0.04, 0.07, 0.05, 0.04, 0.04, 0.03, 0.02, 0.02, 0.01])
        weights /= weights.sum()

    # Slight realistic wave modulation in upper layers
    rem = np.maximum(total - bottom - hatch - dark_mid, 0.0)
    upper = [dark_mid]
    for i, w in enumerate(weights):
        mod = 1.0 + 0.18 * np.sin(t * 0.28 + i * 1.3 + col * 2.1)
        upper.append(rem * w * mod)
    # Normalize upper thin bands so sum matches exact total
    thin_sum = np.sum(upper[1:], axis=0)
    scale = np.where(thin_sum > 1e-8, rem / np.maximum(thin_sum, 1e-8), 0.0)
    upper[1:] = [u * scale for u in upper[1:]]
    return bottom, hatch, upper


def _build_orange_panel(col: int, t: np.ndarray, rng: np.random.Generator):
    """Build (bottom_band, hatch_band, upper_bands) for Row 2 (SD P1)."""
    if col == 0:
        total = _interp_curve(
            t,
            [0, 5, 7, 10, 14, 17, 19, 20, 21.5, 28, 35, 39, 43, 46, 50, 54],
            [0.000, 0.002, 0.020, 0.195, 0.560, 0.675, 0.765, 0.740, 0.770, 0.785, 0.805, 0.825, 0.885, 0.945, 0.960, 0.965],
        )
        bottom = _interp_curve(
            t,
            [0, 5, 7, 10, 14, 16, 19, 21, 28, 35, 38, 43, 47, 54],
            [0.000, 0.001, 0.015, 0.145, 0.440, 0.355, 0.440, 0.385, 0.310, 0.225, 0.215, 0.175, 0.125, 0.095],
        )
        hatch = _interp_curve(
            t,
            [0, 36.5, 38.5, 42.0, 45.5, 50.0, 54.0],
            [0.0, 0.0, 0.060, 0.285, 0.485, 0.505, 0.500],
        )
        band1 = _interp_curve(
            t,
            [0, 10, 14, 19, 28, 36, 42, 46, 50, 54],
            [0.0, 0.018, 0.045, 0.085, 0.140, 0.185, 0.215, 0.185, 0.195, 0.205],
        )
        band2 = _interp_curve(
            t,
            [0, 12, 16, 20, 28, 38, 43, 46, 50, 54],
            [0.0, 0.010, 0.040, 0.060, 0.065, 0.060, 0.085, 0.105, 0.115, 0.125],
        )
        weights = np.array([0.18, 0.12, 0.09, 0.13, 0.08, 0.11, 0.07, 0.08, 0.06, 0.04, 0.04])
        weights /= weights.sum()
    elif col == 1:
        total = _interp_curve(
            t,
            [0, 5, 7, 10, 14, 17, 19.5, 21, 22.5, 28, 35, 39, 43, 47, 51, 54],
            [0.000, 0.002, 0.032, 0.245, 0.545, 0.665, 0.725, 0.710, 0.790, 0.815, 0.850, 0.875, 0.925, 0.970, 0.960, 0.955],
        )
        bottom = _interp_curve(
            t,
            [0, 5, 7, 10, 14, 16, 19, 21, 23, 28, 34, 38, 43, 47, 54],
            [0.000, 0.001, 0.025, 0.145, 0.240, 0.265, 0.220, 0.340, 0.285, 0.220, 0.235, 0.165, 0.125, 0.080, 0.095],
        )
        hatch = _interp_curve(
            t,
            [0, 37.5, 40.0, 44.0, 47.0, 51.0, 54.0],
            [0.0, 0.0, 0.120, 0.385, 0.625, 0.585, 0.530],
        )
        band1 = _interp_curve(
            t,
            [0, 7, 11, 16, 20, 22, 28, 35, 41, 46, 51, 54],
            [0.0, 0.006, 0.095, 0.280, 0.290, 0.250, 0.225, 0.205, 0.195, 0.145, 0.155, 0.160],
        )
        band2 = _interp_curve(
            t,
            [0, 12, 18, 22, 28, 35, 42, 47, 54],
            [0.0, 0.015, 0.075, 0.085, 0.115, 0.145, 0.125, 0.095, 0.110],
        )
        weights = np.array([0.20, 0.13, 0.11, 0.09, 0.10, 0.08, 0.09, 0.07, 0.05, 0.04, 0.04])
        weights /= weights.sum()
    else:
        total = _interp_curve(
            t,
            [0, 4, 6.5, 8.5, 11, 14, 17, 19, 20.5, 23, 28, 35, 40, 44, 47, 54],
            [0.000, 0.003, 0.135, 0.165, 0.275, 0.445, 0.605, 0.665, 0.680, 0.685, 0.725, 0.775, 0.855, 0.915, 0.960, 0.970],
        )
        bottom = _interp_curve(
            t,
            [0, 4, 6.5, 8.5, 11, 14, 17, 20, 22, 28, 34, 39, 46, 54],
            [0.000, 0.002, 0.128, 0.150, 0.235, 0.255, 0.365, 0.395, 0.340, 0.285, 0.210, 0.160, 0.095, 0.082],
        )
        hatch = _interp_curve(
            t,
            [0, 33.5, 36.0, 40.0, 44.0, 47.0, 51.0, 54.0],
            [0.0, 0.0, 0.075, 0.255, 0.455, 0.635, 0.625, 0.600],
        )
        band1 = _interp_curve(
            t,
            [0, 9, 13, 17, 21, 28, 35, 42, 47, 54],
            [0.0, 0.010, 0.065, 0.100, 0.115, 0.145, 0.155, 0.145, 0.165, 0.175],
        )
        band2 = _interp_curve(
            t,
            [0, 12, 16, 21, 28, 35, 42, 47, 54],
            [0.0, 0.015, 0.055, 0.085, 0.115, 0.120, 0.105, 0.065, 0.070],
        )
        weights = np.array([0.19, 0.14, 0.10, 0.11, 0.09, 0.08, 0.08, 0.07, 0.06, 0.04, 0.04])
        weights /= weights.sum()

    # Keep band1/band2 bounded by remaining capacity
    rem_all = np.maximum(total - bottom - hatch, 0.0)
    b1 = np.minimum(band1, rem_all * 0.72)
    b2 = np.minimum(band2, np.maximum(rem_all - b1, 0.0) * 0.68)
    rem = np.maximum(rem_all - b1 - b2, 0.0)
    upper = [b1, b2]
    for i, w in enumerate(weights):
        mod = 1.0 + 0.14 * np.sin(t * 0.25 + i * 1.1 + col * 1.7)
        upper.append(rem * w * mod)
    thin_sum = np.sum(upper[2:], axis=0)
    scale = np.where(thin_sum > 1e-8, rem / np.maximum(thin_sum, 1e-8), 0.0)
    upper[2:] = [u * scale for u in upper[2:]]
    return bottom, None, upper


def _build_orange_with_hatch(col: int, t: np.ndarray, rng: np.random.Generator):
    bottom, _, upper = _build_orange_panel(col, t, rng)
    if col == 0:
        hatch = _interp_curve(t, [0, 36.5, 38.5, 42.0, 45.5, 50.0, 54.0], [0.0, 0.0, 0.060, 0.285, 0.485, 0.505, 0.500])
    elif col == 1:
        hatch = _interp_curve(t, [0, 37.5, 40.0, 44.0, 47.0, 51.0, 54.0], [0.0, 0.0, 0.120, 0.385, 0.625, 0.585, 0.530])
    else:
        hatch = _interp_curve(t, [0, 33.5, 36.0, 40.0, 44.0, 47.0, 51.0, 54.0], [0.0, 0.0, 0.075, 0.255, 0.455, 0.635, 0.625, 0.600])
    return bottom, hatch, upper


def _build_red_panel(col: int, t: np.ndarray):
    """Build (bottom_band, upper_bands) for Row 3 (MD P1)."""
    if col == 0:
        total = _interp_curve(
            t,
            [0, 3, 5, 7, 10, 12, 14, 15.5, 17, 18.5, 20, 22, 26, 33, 40, 51],
            [0.000, 0.005, 0.105, 0.280, 0.525, 0.680, 0.685, 0.785, 0.720, 0.815, 0.770, 0.840, 0.905, 0.955, 0.952, 0.955],
        )
        bottom = _interp_curve(
            t,
            [0, 3, 5.5, 7.5, 9, 12, 14, 15.5, 17, 18.5, 20, 22, 26, 33, 40, 46, 51],
            [0.000, 0.002, 0.015, 0.055, 0.145, 0.610, 0.605, 0.695, 0.625, 0.715, 0.695, 0.755, 0.805, 0.835, 0.790, 0.745, 0.705],
        )
        b_scarlet = _interp_curve(
            t,
            [0, 4, 6.5, 9, 12, 18, 26, 33, 40, 51],
            [0.0, 0.004, 0.145, 0.305, 0.032, 0.025, 0.020, 0.022, 0.035, 0.068],
        )
        b_crimson = _interp_curve(
            t,
            [0, 10, 14, 20, 26, 33, 40, 46, 51],
            [0.0, 0.012, 0.025, 0.032, 0.042, 0.052, 0.075, 0.105, 0.125],
        )
    elif col == 1:
        total = _interp_curve(
            t,
            [0, 2.5, 5, 7, 10, 12, 14, 16, 17.5, 19, 20.5, 23, 28, 35, 42, 51],
            [0.000, 0.006, 0.130, 0.335, 0.560, 0.680, 0.715, 0.825, 0.745, 0.840, 0.795, 0.855, 0.920, 0.910, 0.900, 0.920],
        )
        bottom = _interp_curve(
            t,
            [0, 2.5, 5, 7, 9.5, 12, 14, 16, 17.5, 19, 20.5, 23, 28, 35, 42, 47, 51],
            [0.000, 0.002, 0.035, 0.135, 0.385, 0.625, 0.620, 0.680, 0.615, 0.715, 0.655, 0.715, 0.785, 0.770, 0.710, 0.640, 0.585],
        )
        b_scarlet = _interp_curve(
            t,
            [0, 4, 6.5, 9, 12, 20, 28, 35, 42, 51],
            [0.0, 0.008, 0.155, 0.155, 0.025, 0.022, 0.030, 0.035, 0.065, 0.145],
        )
        b_crimson = _interp_curve(
            t,
            [0, 10, 16, 23, 28, 35, 42, 47, 51],
            [0.0, 0.015, 0.040, 0.048, 0.055, 0.052, 0.072, 0.100, 0.115],
        )
    else:
        total = _interp_curve(
            t,
            [0, 2.5, 4.5, 7, 9.5, 13, 16, 19.5, 24, 29, 34, 40],
            [0.000, 0.005, 0.085, 0.285, 0.555, 0.705, 0.815, 0.900, 0.905, 0.955, 0.960, 0.970],
        )
        bottom = _interp_curve(
            t,
            [0, 2.5, 4.5, 7, 9.5, 13, 16, 19.5, 24, 29, 34, 40],
            [0.000, 0.002, 0.035, 0.175, 0.425, 0.485, 0.560, 0.635, 0.620, 0.615, 0.520, 0.415],
        )
        b_scarlet = _interp_curve(
            t,
            [0, 4, 6.5, 9.5, 13, 19.5, 24, 29, 34, 40],
            [0.0, 0.005, 0.095, 0.085, 0.075, 0.145, 0.155, 0.175, 0.215, 0.265],
        )
        b_crimson = _interp_curve(
            t,
            [0, 7, 13, 19.5, 24, 29, 34, 40],
            [0.0, 0.015, 0.070, 0.068, 0.080, 0.095, 0.145, 0.215],
        )

    rem_all = np.maximum(total - bottom, 0.0)
    b1 = np.minimum(b_scarlet, rem_all * 0.62)
    b2 = np.minimum(b_crimson, np.maximum(rem_all - b1, 0.0) * 0.72)
    rem = np.maximum(rem_all - b1 - b2, 0.0)
    weights = np.array([0.28, 0.22, 0.18, 0.14, 0.10, 0.08])
    upper = [b1, b2] + [rem * w for w in weights]
    return bottom, None, upper


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    row_palettes, bottom_colors, hatch_colors, label_colors, bg_color = _resolve_colors()
    rng = np.random.default_rng(2026)

    fig = plt.figure(figsize=(10.65, 7.14), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches='tight'
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    left = 0.152
    right = 0.942
    bottom = 0.115
    top = 0.942
    xgap = 0.022
    ygap = 0.068

    col_w = (right - left - 2 * xgap) / 3.0
    row_h = (top - bottom - 2 * ygap) / 3.0

    row_labels = ["单次 (P2)", "单次 (P1)", "多次 (P1)"]
    row_builders = [
        lambda c, t: _build_blue_panel(c, t, rng),
        lambda c, t: _build_orange_with_hatch(c, t, rng),
        lambda c, t: _build_red_panel(c, t),
    ]
    hatch_dirs = ["\\", "/", None]

    for r in range(3):
        y0 = top - (r + 1) * row_h - r * ygap
        # Row label on far left
        fig.text(
            0.052,
            y0 + row_h * 0.5,
            row_labels[r],
            rotation=90,
            va="center",
            ha="center",
            fontsize=15.5,
            fontweight="normal",
            color=label_colors[r],
        )
        for c in range(3):
            x0 = left + c * (col_w + xgap)
            if r < 2:
                xmax = 54.0
                xticks = [0, 7, 14, 21, 28, 35, 42, 49]
                w = col_w
            elif c < 2:
                xmax = 51.0
                xticks = [0, 7, 14, 21, 28, 35, 42, 49]
                w = col_w
            else:
                xmax = 40.0
                xticks = [0, 7, 14, 21, 28, 35]
                w = col_w * (40.0 / 51.0)

            ax = fig.add_axes([x0, y0, w, row_h], facecolor=bg_color)
            t = np.linspace(0.0, xmax, 280)

            bot, hatch, upper = row_builders[r](c, t)
            pal = row_palettes[r]

            # Build stack y_low -> y_high
            y_cur = np.zeros_like(t)
            y_next = np.clip(y_cur + bot, 0.0, 1.0)
            ax.fill_between(
                t, y_cur, y_next,
                facecolor=bottom_colors[r],
                edgecolor="#1A1A1A" if r < 2 else "none",
                linewidth=0.10 if r < 2 else 0.0,
                zorder=3,
            )
            y_cur = y_next

            h_lo = h_hi = None
            if hatch is not None:
                h_lo = y_cur.copy()
                h_hi = np.clip(y_cur + hatch, 0.0, 1.0)
                y_cur = h_hi

            for k, band in enumerate(upper):
                y_next = np.clip(y_cur + band, 0.0, 1.0)
                if r == 0 and c == 1 and k == 0:
                    col_hex = pal[1]  # Vibrant medium blue for Row 1 Col 2 base
                elif r == 1 and c == 1 and k == 0:
                    col_hex = pal[3]  # Dark brown dominant mid-band for Row 2 Col 2
                elif r == 2:
                    col_hex = pal[(k + 1) % len(pal)]
                else:
                    col_hex = pal[(k + 1) % len(pal)]
                ax.fill_between(
                    t, y_cur, y_next,
                    facecolor=col_hex,
                    edgecolor="#1A1A1A" if r < 2 else "none",
                    linewidth=0.14 if r < 2 else 0.0,
                    zorder=4,
                )
                y_cur = y_next

            ax.set_xlim(0.0, xmax)
            ax.set_ylim(0.0, 1.0)

            if h_lo is not None and h_hi is not None and hatch_dirs[r] is not None:
                _draw_hatched_band(
                    ax, t, h_lo, h_hi,
                    facecolor=hatch_colors[r],
                    direction=hatch_dirs[r],
                    spacing=0.060 if r == 0 else 0.064,
                    lw=1.45 if r == 0 else 1.35,
                )

            ax.set_xticks(xticks)
            ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
            ax.set_xticklabels([str(v) for v in xticks], fontsize=12.0, color="#111111")
            if c == 0:
                ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=12.0, color="#111111")
            else:
                ax.set_yticklabels([])

            ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.85, color="#111111", pad=4)
            ax.tick_params(axis="x", which="major", top=False)
            ax.tick_params(axis="y", which="major", right=False)

            for spine in ax.spines.values():
                spine.set_linewidth(0.85)
                spine.set_color("#1A1A1A")

            if r == 2:
                ax.set_xlabel("时间 (天)", fontsize=15.0, labelpad=6.0, color="#111111")

    # Shared Y-axis label centered at middle row (matching reference placement)
    fig.text(
        0.090,
        bottom + row_h * 1.5 + ygap,
        "编码频率",
        rotation=90,
        va="center",
        ha="center",
        fontsize=15.5,
        color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
