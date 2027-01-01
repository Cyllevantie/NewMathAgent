# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap, to_rgb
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
    """Return (color_a, color_b, color_unc) respecting theme/cmap env overrides."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    color_a = "#295496"   # Basin A (deep cobalt blue)
    color_b = "#F4956B"   # Basin B (warm coral orange)
    color_u = "#DBDBDB"   # Uncertain boundary points (light neutral grey)

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            color_a = pal[0]
            color_b = pal[1]
            # Keep uncertain dots clearly light & distinct
            color_u = "#ECECEC"
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        c0 = cm(0.16)[:3]
        c1 = cm(0.84)[:3]
        color_a = "#{:02X}{:02X}{:02X}".format(int(c0[0] * 255), int(c0[1] * 255), int(c0[2] * 255))
        color_b = "#{:02X}{:02X}{:02X}".format(int(c1[0] * 255), int(c1[1] * 255), int(c1[2] * 255))
        color_u = "#ECECEC"

    return color_a, color_b, color_u


def _fbm_hash(ix, iy, seed=0):
    """Fast vectorized integer hash -> [0, 1)."""
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + int(seed) * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)).astype(np.float64)) / 4294967296.0


def _value_noise(x, y, seed=0):
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    v00 = _fbm_hash(ix, iy, seed)
    v10 = _fbm_hash(ix + 1, iy, seed)
    v01 = _fbm_hash(ix, iy + 1, seed)
    v11 = _fbm_hash(ix + 1, iy + 1, seed)
    return (v00 * (1 - ux) + v10 * ux) * (1 - uy) + (v01 * (1 - ux) + v11 * ux) * uy


def _generate_main_basin(n=800, seed=42):
    """Synthesize fine, sweeping folded fractal basin filaments matching panel a."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64) / (n - 1.0)
    x = xx
    y = 1.0 - yy

    # Base coordinate frame tilted bottom-left -> top-right (~32 deg)
    ang = -0.54
    ca, sa = np.cos(ang), np.sin(ang)
    p = (x - 0.5) * ca - (y - 0.5) * sa
    q = (x - 0.5) * sa + (y - 0.5) * ca

    # Global sweeping S-fold arch across the middle-lower region
    q = q + 0.14 * np.sin(5.6 * p + 0.35) - 0.08 * np.cos(9.5 * p - 0.7)
    # Prominent localized horseshoe fold bending upward near (x=0.55, y=0.38)
    hx_f, hy_f = x - 0.58, y - 0.34
    bend_env = np.exp(-(hx_f * hx_f / 0.055 + hy_f * hy_f / 0.048))
    p = p + 0.19 * bend_env * np.sin(6.5 * hy_f + 0.8)
    q = q - 0.24 * bend_env * np.cos(6.0 * hx_f - 0.4)

    # Bottom-left swirling spiral vortex around (x=0.21, y=0.14) with alternating rings
    ex, ey = x - 0.20, y - 0.13
    r_e = np.sqrt(ex * ex + ey * ey) + 1e-6
    swirl_e = 3.6 * np.exp(-(r_e / 0.17) ** 1.35)
    ce, se = np.cos(swirl_e), np.sin(swirl_e)
    bl_e = np.exp(-(r_e / 0.22) ** 2.0)
    p = p + bl_e * ((ex * ce - ey * se - ex) * 0.95)
    q = q + bl_e * ((ex * se + ey * ce - ey) * 0.95)

    # Upper-right closed folded loop / eddy around (x=0.66, y=0.81)
    ux, uy = x - 0.67, y - 0.82
    r_u = np.sqrt(ux * ux + uy * uy) + 1e-6
    swirl_u = -2.8 * np.exp(-(r_u / 0.16) ** 1.55)
    cu, su = np.cos(swirl_u), np.sin(swirl_u)
    bl_u = np.exp(-(r_u / 0.23) ** 2.0)
    p = p + bl_u * ((ux * cu - uy * su - ux) * 0.85)
    q = q + bl_u * ((ux * su + uy * cu - uy) * 0.85)

    # Multi-stage chaotic phase shear (creates nested razor-thin folded filaments)
    xp, yp = p.copy(), q.copy()
    for k in range(3):
        sc = 1.85 ** k
        amp = 0.042 / (1.58 ** k)
        dpx = amp * np.sin(7.5 * sc * yp + 2.4 * sc * xp + k * 1.3)
        dpy = amp * np.cos(6.8 * sc * xp - 2.9 * sc * yp + k * 2.1)
        xp = xp + dpx
        yp = yp + dpy

    # High-frequency alternating blue/orange striations (true fractal look)
    phi = (
        1.00 * np.sin(52.0 * yp + 1.8 * np.sin(8.5 * xp + 0.5))
        + 0.72 * np.sin(108.0 * yp - 4.5 * xp + 1.1 * np.sin(16.0 * yp))
        + 0.48 * np.sin(225.0 * yp + 8.0 * xp + 0.9 * np.cos(28.0 * xp))
        + 0.30 * np.sin(430.0 * yp - 14.0 * xp)
    )

    # Modulate duty cycle (NOT overpowering the stripes!) so:
    # - top-left quadrant is predominantly deep blue with delicate orange dust
    # - middle & lower-right have dramatic bold-plus-fine orange/blue folded bands
    # - bottom-left eddy stays richly striped (never a solid orange blob!)
    bias = (
        0.72 * np.exp(-((y - 0.30 - 0.36 * x) ** 2) / 0.032)
        + 0.42 * np.exp(-((y - 0.58 - 0.25 * (x - 0.55)) ** 2) / 0.018)
        + 0.22 * np.exp(-((x - 0.20) ** 2 + (y - 0.13) ** 2) / 0.035)
        - 1.38 * np.exp(-((x - 0.14) ** 2 / 0.11 + (y - 0.80) ** 2 / 0.10))
        - 0.32
    )

    hf = _value_noise(xp * 240.0 + 13.0, yp * 240.0 + 7.0, seed=11) - 0.5
    hf2 = _value_noise(x * 480.0, y * 480.0, seed=23) - 0.5
    jit = rng.uniform(-0.5, 0.5, size=(n, n))

    score = phi * 0.92 + bias + 0.78 * hf + 0.52 * hf2 + 0.45 * jit
    basin = (score > 0.0).astype(np.int8)

    # Subtle Cantor-like orange peppering in the dark blue top-left region
    tl_mask = (basin == 0) & (rng.random((n, n)) < 0.018)
    basin[tl_mask] = 1

    # Crisp boundary uncertain specks (tiny light-grey dots along fractal interfaces)
    unc_mask = (np.abs(score) < 0.075) & (rng.random((n, n)) < 0.035)
    basin[unc_mask] = 2

    return basin


def _generate_zoom10(n=400, seed=101):
    """Steeply diagonal nested blue/orange striated filaments (x10 zoom)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64) / (n - 1.0)
    x = xx
    y = 1.0 - yy

    # Tilt coordinate so nested bands flow steeply bottom-left -> top-right (~50 deg)
    ca, sa = np.cos(0.76), np.sin(0.76)
    u = (x - 0.5) * ca - (y - 0.5) * sa
    v = (x - 0.5) * sa + (y - 0.5) * ca

    # Curving turn & pinched folded arches mimicking a chaotic horseshoe zoom
    u2 = u + 0.14 * np.sin(4.6 * v + 0.3) - 0.16 * (v ** 2)
    v2 = v + 0.10 * np.cos(4.2 * u - 0.4)

    # Secondary curl on the right & subtle saddle arch in upper middle
    for cx, cy, rad, amp in [(0.86, 0.42, 0.24, 2.05), (0.34, 0.76, 0.22, -1.05)]:
        dx, dy = x - cx, y - cy
        r = np.sqrt(dx * dx + dy * dy) + 1e-6
        th = amp * np.exp(-(r / rad) ** 1.55)
        ct, st = np.cos(th), np.sin(th)
        bl = np.exp(-(r / (rad * 1.25)) ** 2.0)
        u2 += bl * (dx * ct - dy * st - dx) * 0.78
        v2 += bl * (dx * st + dy * ct - dy) * 0.78

    # Fine nested diagonal orange/blue ribbons
    bands = (
        1.05 * np.sin(42.0 * u2 + 1.5 * np.sin(6.5 * v2))
        + 0.68 * np.sin(96.0 * u2 - 3.8 * v2 + 0.7 * np.sin(14.0 * u2))
        + 0.42 * np.sin(205.0 * u2 + 6.5 * v2)
        + 0.24 * np.sin(390.0 * u2 - 11.0 * v2)
    )
    # Slightly richer orange in upper-left/lower-right sweeping petals, deep blue in middle-left loop
    env = (
        0.16
        + 0.42 * np.exp(-((x - 0.68) ** 2 / 0.10 + (y - 0.24) ** 2 / 0.08))
        + 0.28 * np.exp(-((x - 0.22) ** 2 / 0.07 + (y - 0.56) ** 2 / 0.10))
        - 0.55 * np.exp(-((x - 0.46) ** 2 / 0.03 + (y - 0.52) ** 2 / 0.07))
    )
    hf = _value_noise(u2 * 220.0, v2 * 220.0, seed=31) - 0.5
    jit = rng.uniform(-0.5, 0.5, size=(n, n))
    score = bands * 0.90 + env + 0.58 * hf + 0.36 * jit
    basin = (score > 0.0).astype(np.int8)

    # Localized grey uncertain specks near upper ridge (matches reference)
    ridge = np.exp(-((y - 0.84) ** 2 / 0.008 + (x - 0.50) ** 2 / 0.10))
    unc_mask = (np.abs(score) < 0.13) & (rng.random((n, n)) < (0.04 + 0.36 * ridge))
    basin[unc_mask] = 2
    return basin


def _generate_zoom1000(n=400, seed=202):
    """Smooth hyperbolic three-way orange cusp junction flaring right (x10^3 zoom)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64) / (n - 1.0)
    x = xx
    y = 1.0 - yy

    # Hyperbolic cusp centered left-of-center at (0.37, 0.56)
    cx, cy = 0.37, 0.56
    dx = x - cx
    dy = y - cy

    # Gentle organic curvature for the cusp arms
    dx_w = dx + 0.06 * np.sin(5.2 * y - 0.4)
    dy_w = dy - 0.06 * np.sin(4.8 * x + 0.3)

    # Three-arm hyperbolic flare: broad orange sector opening cleanly to the right,
    # curved arm heading up-right/top, curved arm pinching down-left
    right_open = np.maximum(dx_w, 0.0)
    wedge_right = np.exp(-((dy_w + 0.06 * dx_w) ** 2) / (0.0018 + 0.16 * (right_open ** 1.30))) * (dx_w > -0.06)
    left_open = np.maximum(-dx_w, 0.0)
    wedge_left = np.exp(-((dy_w - 0.38 * dx_w + 0.16 * (dx_w ** 2)) ** 2) / (0.0012 + 0.022 * (left_open ** 1.25))) * (dx_w < 0.04)
    top_open = np.maximum(dy_w, 0.0)
    wedge_top = np.exp(-((dx_w - 0.30 * dy_w + 0.18 * (dy_w ** 2)) ** 2) / (0.0015 + 0.042 * (top_open ** 1.35))) * (dy_w > -0.04)

    # Rich parallel striations wrapping smoothly around the cusp core
    s_bot = dy_w + 0.42 * dx_w + 0.09 * np.sin(5.5 * dx_w + 0.3)
    s_top = dy_w - 0.38 * dx_w + 0.08 * np.cos(5.8 * dx_w - 0.4)
    stripes_bot = (
        0.85 * np.sin(64.0 * s_bot + 0.9 * np.sin(9.0 * dx_w))
        + 0.48 * np.sin(142.0 * s_bot)
        + 0.24 * np.sin(260.0 * s_bot)
    )
    stripes_top = (
        0.78 * np.sin(60.0 * s_top + 0.7 * np.sin(8.5 * dx_w))
        + 0.42 * np.sin(138.0 * s_top)
    )
    stripes = np.where(y < 0.50, stripes_bot, stripes_top)

    # Combine broad clean orange cusp with surrounding blue & thin ribbons
    macro = 1.85 * np.maximum.reduce([wedge_right, 0.78 * wedge_left, 0.74 * wedge_top]) - 0.88
    macro += 0.34 * np.exp(-((x - 0.76) ** 2 / 0.11 + (y - 0.42) ** 2 / 0.055))
    macro -= 0.72 * np.exp(-((x - 0.88) ** 2 / 0.04 + (y - 0.90) ** 2 / 0.04))
    macro -= 0.58 * np.exp(-((x - 0.82) ** 2 / 0.06 + (y - 0.08) ** 2 / 0.03))
    # Bias bottom-left quadrant upward slightly so striations show crisp orange/blue bands
    macro += 0.52 * np.exp(-((x - 0.18) ** 2 / 0.09 + (y - 0.20) ** 2 / 0.08))
    macro += 0.36 * np.exp(-((x - 0.16) ** 2 / 0.07 + (y - 0.84) ** 2 / 0.06))

    core_mask = np.clip((macro + 0.05) / 0.50, 0.0, 1.0)
    hf = _value_noise(x * 260.0, y * 260.0, seed=47) - 0.5
    jit = rng.uniform(-0.5, 0.5, size=(n, n))
    score = macro + (1.0 - 0.82 * core_mask) * (0.72 * stripes + 0.32 * hf) + 0.18 * jit

    basin = (score > 0.0).astype(np.int8)

    # Subtle uncertain grey/white clusters right along the cusp saddle & left pinch
    cusp_env = np.exp(-((dx * dx + dy * dy) / 0.018)) + 0.85 * np.exp(-(((x - 0.16) ** 2) / 0.012 + ((y - 0.40) ** 2) / 0.008))
    unc_mask = (np.abs(score) < 0.14) & (rng.random((n, n)) < (0.04 + 0.38 * cusp_env))
    basin[unc_mask] = 2
    return basin


def _generate_zoom1e5(n=360, seed=303):
    """Deep blue field with fine diagonal orange striations strictly in top-right (x10^5 zoom)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64) / (n - 1.0)
    x = xx
    y = 1.0 - yy

    # Diagonal coordinate orthogonal to upper-right sweeping stripes
    s = 0.66 * x + 0.75 * y + 0.035 * np.sin(4.5 * (x - y))
    basin = np.zeros((n, n), dtype=np.int8)

    # Crisp continuous thin parallel orange lines strictly in upper-right corner (s > 0.96)
    band_env = np.clip((s - 0.90) / 0.30, 0.0, 1.0)
    stripes = np.sin(74.0 * s + 0.6 * np.sin(6.0 * x)) + 0.40 * np.sin(160.0 * s)
    line_mask = (stripes > (0.98 - 0.62 * band_env)) & (s > 0.94)
    line_mask &= (rng.random((n, n)) < (0.76 + 0.22 * band_env))
    basin[line_mask] = 1

    # Sparse isolated single-pixel orange specks across the blue background
    p_orange = 0.011 + 0.009 * (s ** 2.0)
    rand_u = rng.random((n, n))
    basin[(basin == 0) & (rand_u < p_orange)] = 1

    # Very sparse isolated light-grey/white uncertain single pixels
    p_unc = 0.0028 + 0.0018 * band_env
    rand_w = rng.random((n, n))
    basin[(basin == 0) & (rand_w < p_unc)] = 2

    return basin


def build_figure():
    color_a, color_b, color_u = _resolve_colors()
    cmap = ListedColormap([color_a, color_b, color_u])

    # Match exact reference aspect ratio 1502 x 1140 = 1.31754
    aspect = 1502.0 / 1140.0
    fig_w = 10.0
    fig_h = fig_w / aspect
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-canvas anchor overlay to preserve exact aspect ratio with bbox_inches="tight"
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=20)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.axis("off")
    # Tiny white-on-white corner dots to lock figure bbox strictly to [0, 1] x [0, 1]
    ax_ov.plot([0.001, 0.999], [0.001, 0.999], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")

    # Exact square layout coordinates (height_fig = width_fig * aspect)
    # ------------------------------------------------------------------
    # Panel a: Main basin boundary (left square)
    w_main = 0.474
    h_main = w_main * aspect
    ax_a = fig.add_axes([0.021, 0.373, w_main, h_main])
    basin_a = _generate_main_basin(n=800, seed=42)
    ax_a.imshow(basin_a, cmap=cmap, vmin=0, vmax=2, origin="upper", interpolation="nearest", aspect="auto")
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.0)
    # White '×' marker in lower-left eddy region (matches reference position)
    ax_a.plot(0.205 * 800, 0.875 * 800, marker="x", markersize=8.5, markeredgewidth=2.2, color="#FFFFFF", zorder=5)

    # Small square panels (2x2 grid on the right)
    w_sm = 0.2225
    h_sm = w_sm * aspect
    x_col1 = 0.525
    x_col2 = 0.775
    y_row1 = 0.7043
    y_row2 = 0.3730

    # Top-middle: ×10
    ax_z1 = fig.add_axes([x_col1, y_row1, w_sm, h_sm])
    basin_z1 = _generate_zoom10(n=400, seed=101)
    ax_z1.imshow(basin_z1, cmap=cmap, vmin=0, vmax=2, origin="upper", interpolation="nearest", aspect="auto")
    ax_z1.set_xticks([])
    ax_z1.set_yticks([])
    for sp in ax_z1.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.0)
    ax_z1.text(
        0.96, 0.04, r"$\times 10$",
        transform=ax_z1.transAxes, ha="right", va="bottom",
        fontsize=12.5, color="#111111",
        bbox=dict(boxstyle="square,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.96),
    )

    # Top-right: ×10³
    ax_z2 = fig.add_axes([x_col2, y_row1, w_sm, h_sm])
    basin_z2 = _generate_zoom1000(n=400, seed=202)
    ax_z2.imshow(basin_z2, cmap=cmap, vmin=0, vmax=2, origin="upper", interpolation="nearest", aspect="auto")
    ax_z2.set_xticks([])
    ax_z2.set_yticks([])
    for sp in ax_z2.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.0)
    ax_z2.text(
        0.96, 0.04, r"$\times 10^{3}$",
        transform=ax_z2.transAxes, ha="right", va="bottom",
        fontsize=12.5, color="#111111",
        bbox=dict(boxstyle="square,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.96),
    )

    # Bottom-right: ×10⁵
    n_e5 = 360
    ax_z3 = fig.add_axes([x_col2, y_row2, w_sm, h_sm])
    basin_z3 = _generate_zoom1e5(n=n_e5, seed=303)
    ax_z3.imshow(basin_z3, cmap=cmap, vmin=0, vmax=2, origin="upper", interpolation="nearest", aspect="auto")
    ax_z3.set_xticks([])
    ax_z3.set_yticks([])
    for sp in ax_z3.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.0)
    ax_z3.text(
        0.96, 0.04, r"$\times 10^{5}$",
        transform=ax_z3.transAxes, ha="right", va="bottom",
        fontsize=12.5, color="#111111",
        bbox=dict(boxstyle="square,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.96),
    )

    # Small black zoom box in exact center of ×10⁵
    sub_half = 28  # 56x56 pixels out of 360x360 (~15.5% side length)
    c_idx = n_e5 // 2
    rect_in = mpatches.Rectangle(
        (c_idx - sub_half, c_idx - sub_half), 2 * sub_half, 2 * sub_half,
        fill=False, edgecolor="#111111", linewidth=1.2, zorder=6,
    )
    ax_z3.add_patch(rect_in)

    # Bottom-middle: Magnified pixel view of exact center patch of ×10⁵
    ax_z3_zoom = fig.add_axes([x_col1, y_row2, w_sm, h_sm])
    patch_center = basin_z3[c_idx - sub_half:c_idx + sub_half, c_idx - sub_half:c_idx + sub_half]
    ax_z3_zoom.imshow(patch_center, cmap=cmap, vmin=0, vmax=2, origin="upper", interpolation="nearest", aspect="auto")
    ax_z3_zoom.set_xticks([])
    ax_z3_zoom.set_yticks([])
    for sp in ax_z3_zoom.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.0)

    # Arrows connecting a -> ×10 -> ×10³ -> ×10⁵
    y_mid_top = y_row1 + 0.5 * h_sm
    arrow_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#111111", lw=1.45, mutation_scale=11)
    ax_ov.annotate("", xy=(x_col1 - 0.002, y_mid_top), xytext=(0.021 + w_main + 0.002, y_mid_top), arrowprops=arrow_kw)
    ax_ov.annotate("", xy=(x_col2 - 0.002, y_mid_top), xytext=(x_col1 + w_sm + 0.002, y_mid_top), arrowprops=arrow_kw)
    x_mid_r = x_col2 + 0.5 * w_sm
    ax_ov.annotate("", xy=(x_mid_r, y_row2 + h_sm + 0.002), xytext=(x_mid_r, y_row1 - 0.002), arrowprops=arrow_kw)

    # Callout perspective lines from left corners of small black square in ×10⁵ to right corners of zoom box
    frac_box = (2 * sub_half) / float(n_e5)
    bx_left = x_col2 + (0.5 - 0.5 * frac_box) * w_sm
    by_bot = y_row2 + (0.5 - 0.5 * frac_box) * h_sm
    by_top = y_row2 + (0.5 + 0.5 * frac_box) * h_sm
    ax_ov.plot([x_col1 + w_sm, bx_left], [y_row2 + h_sm, by_top], color="#111111", lw=1.05)
    ax_ov.plot([x_col1 + w_sm, bx_left], [y_row2, by_bot], color="#111111", lw=1.05)

    # Panel letters a and b (Nature style bold lowercase)
    ax_ov.text(0.003, 0.994, "a", fontsize=17, fontweight="bold", ha="left", va="top", color="#111111")
    ax_ov.text(0.003, 0.342, "b", fontsize=17, fontweight="bold", ha="left", va="top", color="#111111")

    # ------------------------------------------------------------------
    # Panel b (left): Uncertainty scaling f(ε) vs ε
    ax_bl = fig.add_axes([0.132, 0.118, 0.464, 0.160])
    log_eps = np.linspace(-14.0, -8.0, 13)
    eps = 10.0 ** log_eps
    f_vals = np.array([
        0.0462, 0.0445, 0.0478, 0.0475, 0.0479, 0.0446,
        0.0531, 0.0486, 0.0493, 0.0501, 0.0537, 0.0512, 0.0463,
    ])
    y_err = np.full_like(f_vals, 0.0040)

    # Dashed power-law fit: f(ε) = C * ε^0.0050
    phi_exp = 0.0050
    eps_fit = np.logspace(-14.0, -8.0, 200)
    # Least-squares prefactor C in log-space
    log_c = np.mean(np.log(f_vals) - phi_exp * np.log(eps))
    f_fit = np.exp(log_c) * (eps_fit ** phi_exp)

    ax_bl.plot(eps_fit, f_fit, linestyle="--", color="#111111", linewidth=2.0, zorder=2)
    ax_bl.errorbar(
        eps, f_vals, yerr=y_err, fmt="o",
        color="#111111", ecolor="#111111", elinewidth=2.1,
        capsize=0, markersize=6.2, markerfacecolor="#111111", markeredgecolor="#111111",
        zorder=3,
    )

    ax_bl.set_xscale("log")
    ax_bl.set_xlim(10.0 ** (-14.3), 10.0 ** (-7.95))
    ax_bl.set_ylim(0.040, 0.060)
    ax_bl.set_xticks([1e-14, 1e-12, 1e-10, 1e-8])
    ax_bl.set_xticklabels([r"$10^{-14}$", r"$10^{-12}$", r"$10^{-10}$", r"$10^{-8}$"], fontsize=11.5)
    ax_bl.set_yticks([0.04, 0.05, 0.06])
    ax_bl.set_yticklabels(["0.04", "0.05", "0.06"], fontsize=11.5)
    ax_bl.minorticks_off()

    ax_bl.spines["top"].set_visible(False)
    ax_bl.spines["right"].set_visible(False)
    ax_bl.spines["left"].set_color("#222222")
    ax_bl.spines["bottom"].set_color("#222222")
    ax_bl.spines["left"].set_linewidth(1.0)
    ax_bl.spines["bottom"].set_linewidth(1.0)
    ax_bl.tick_params(axis="both", which="major", direction="out", length=6.0, width=1.0, pad=6, color="#222222")

    ax_bl.set_ylabel("不确定比例\n" + r"$f(\varepsilon)$", fontsize=12.5, color="#111111", labelpad=8)
    ax_bl.set_xlabel("不确定度 " + r"$\varepsilon$", fontsize=12.5, color="#111111", labelpad=7)

    # Power-law formula annotation positioned cleanly above data
    ax_bl.text(
        0.50, 1.04,
        r"$f(\varepsilon) \propto \varepsilon^{\phi},\ \phi = 0.0050 \pm 0.0006$",
        transform=ax_bl.transAxes, ha="center", va="bottom",
        fontsize=12.0, color="#111111",
    )

    # ------------------------------------------------------------------
    # Panel b (right): Conceptual bifurcation / uncertain boundary schematic
    ax_br = fig.add_axes([0.673, 0.026, 0.3245, 0.2932])
    ax_br.set_xlim(0.0, 1.0)
    ax_br.set_ylim(0.0, 1.0)
    ax_br.set_xticks([])
    ax_br.set_yticks([])
    for sp in ax_br.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.1)

    # Left incoming damped oscillating boundary meeting a cusp around x = 0.55
    t1 = np.linspace(0.0, 0.56, 300)
    y_osc = 0.52 + 0.215 * np.sin(2.0 * np.pi * t1 / 0.36) * np.exp(-3.0 * t1)
    # Smoothly flatten into the cusp tangent near x = 0.56
    taper = np.clip((0.56 - t1) / 0.14, 0.0, 1.0)
    taper = taper * taper * (3.0 - 2.0 * taper)
    y_in = 0.50 + (y_osc - 0.50) * taper
    ax_br.plot(t1, y_in, color="#111111", lw=1.45, solid_capstyle="round")

    # Upper branch curving smoothly to top-right corner
    t2 = np.linspace(0.54, 0.995, 220)
    u2 = (t2 - 0.54) / (0.995 - 0.54)
    y_upper = 0.50 + 0.50 * (u2 ** 2.7)
    ax_br.plot(t2, y_upper, color="#111111", lw=1.45, solid_capstyle="round")

    # Lower branch curving smoothly to bottom-right corner
    y_lower = 0.50 - 0.50 * (u2 ** 2.35)
    ax_br.plot(t2, y_lower, color="#111111", lw=1.45, solid_capstyle="round")

    # Region labels B (top), A (bottom), ? (middle right)
    ax_br.text(0.84, 0.80, "B", fontsize=17.5, color=color_b, ha="center", va="center")
    ax_br.text(0.84, 0.11, "A", fontsize=17.5, color=color_a, ha="center", va="center")
    ax_br.text(0.90, 0.44, "?", fontsize=17.5, color="#111111", ha="center", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    build_figure()
