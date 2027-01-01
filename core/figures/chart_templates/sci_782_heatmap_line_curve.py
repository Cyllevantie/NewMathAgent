# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.colors import LogNorm, LinearSegmentedColormap
from matplotlib.patches import Circle, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.special import j1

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
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_active = bool(env_cmap or env_pal or env_custom)

    if not recolor_active:
        # Exact reference color schemes (inferno for a,b,d,e,f; hot for c)
        cmap_main = plt.get_cmap("inferno")
        cmap_c = plt.get_cmap("hot")
        colors = {
            "corr_line": "#111111",
            "ind_line": "#808080",
            "exp_a": "#67A9D8",
            "exp_b": "#D86A60",
            "arrow_g": "#4F9A49",
            "node_fill": "#5563B4",
            "box_g": "#D8D8D8",
            "box_h": "#A8A8A8",
        }
        return cmap_main, cmap_c, colors

    pal = list(get_palette("auto"))
    if len(pal) < 4:
        pal = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]

    if env_cmap:
        cmap_main = plt.get_cmap(env_cmap)
        cmap_c = plt.get_cmap(env_cmap)
    else:
        dark = mcolors.to_rgb(pal[0])
        dark_stop = (dark[0] * 0.14, dark[1] * 0.14, dark[2] * 0.18)
        stops = [dark_stop] + [mcolors.to_rgb(c) for c in pal[:5]] + [(0.98, 0.98, 0.95)]
        cmap_main = LinearSegmentedColormap.from_list("nma_main", stops, N=256)
        stops_c = [(0.02, 0.02, 0.04)] + [mcolors.to_rgb(c) for c in pal[:4]] + [(1.0, 0.99, 0.94)]
        cmap_c = LinearSegmentedColormap.from_list("nma_double", stops_c, N=256)

    colors = {
        "corr_line": "#111111",
        "ind_line": "#7E7E7E",
        "exp_a": pal[0],
        "exp_b": pal[1] if len(pal) > 1 else "#D86A60",
        "arrow_g": pal[2] if len(pal) > 2 else "#4F9A49",
        "node_fill": pal[0],
        "box_g": "#DEDEDE",
        "box_h": "#A8A8A8",
    }
    return cmap_main, cmap_c, colors


def _rotated_square_mask(X, Y, angle_deg=26.5, half_side=0.775):
    th = np.deg2rad(angle_deg)
    xr = X * np.cos(th) + Y * np.sin(th)
    yr = -X * np.sin(th) + Y * np.cos(th)
    return (np.abs(xr) <= half_side) & (np.abs(yr) <= half_side)


def _generate_patterns(rng, N=280):
    lin = np.linspace(-1.0, 1.0, N)
    X, Y = np.meshgrid(lin, lin)
    R = np.sqrt(X**2 + Y**2)
    Theta = np.arctan2(Y, X)

    # Coordinate scale: half-width 1.0 corresponds to ~90 mrad
    # Fringe spacing ~14.5 mrad -> ~0.161 in normalized coords
    q_fringe = 2.0 * np.pi / 0.160

    # --- Panel c: Fraunhofer double-aperture model ---
    # 7 tall, vivid vertical fringes filling ~60% of box height inside circular Airy disk
    R_ap = 6.2
    d_ap = 39.0
    qr = np.maximum(R * R_ap, 1e-8)
    airy = (2.0 * j1(qr) / qr) ** 2
    fringe_c = np.cos(0.5 * X * d_ap) ** 2
    img_c = airy * fringe_c
    # Soft outer taper keeping bright outer fringes visible
    img_c *= np.exp(-(R / 0.72) ** 4)
    img_c = np.clip((img_c / np.max(img_c)) ** 0.88, 0.0, 1.0)

    # --- Shared physical diffraction core for a, b, d, e, f ---
    # Crisp 4-fold symmetric crystal-like bright core (rounded square + inner cross + bright center)
    core_center = np.exp(-(R / 0.036) ** 2) * 1.15
    cross_x = np.exp(-(((np.abs(X) - 0.058) / 0.028) ** 2 + (Y / 0.072) ** 2))
    cross_y = np.exp(-((X / 0.072) ** 2 + ((np.abs(Y) - 0.058) / 0.028) ** 2))
    diag_4 = np.exp(-(((R - 0.088) / 0.026) ** 2)) * (0.45 + 0.55 * np.cos(4.0 * (Theta - np.pi / 4.0)))
    inner_square = np.exp(-(((np.abs(X) ** 2.8 + np.abs(Y) ** 2.8) ** (1.0 / 2.8) / 0.118) ** 2.6))
    # Subtle dark pinch between center and inner ring
    pinch = 1.0 - 0.28 * np.exp(-(((R - 0.064) / 0.015) ** 2)) * (0.5 + 0.5 * np.cos(4.0 * Theta))

    base_core = (
        1.25 * core_center
        + 0.36 * inner_square
        + 0.30 * (cross_x + cross_y)
        + 0.22 * diag_4
    ) * pinch

    # Sharp concentric halo rings immediately outside the yellow core
    halo_ring1 = 0.055 * np.exp(-((R - 0.152) / 0.017) ** 2) * (0.65 + 0.35 * np.cos(4.0 * Theta))
    halo_ring2 = 0.018 * np.exp(-((R - 0.212) / 0.019) ** 2) * (0.60 + 0.40 * np.cos(4.0 * Theta))
    base_core += halo_ring1 + halo_ring2

    # Vertical double-slit interference modulation
    # Fringe 2 ~ ±0.23, Fringe 3 ~ ±0.36
    cos_mod_tight = 0.5 + 0.5 * np.cos(q_fringe * X)
    cos_mod_broad = 0.5 + 0.5 * np.cos(0.95 * q_fringe * X)

    # --- Panel d: Static baseline model ---
    # Deep dark field with crisp concentric ripples, strong vertical stripes & bright thin edge ring
    radial_ripples = (
        0.30
        + 0.70 * np.cos(2.0 * np.pi * R / 0.044) ** 2
    ) * (0.55 + 0.45 * np.cos(2.0 * np.pi * R / 0.105) ** 2)
    ang_4 = 0.52 + 0.48 * np.cos(4.0 * Theta) ** 2
    env_d = 1.0 / (1.0 + (R / 0.092) ** 2.95)
    streaks_d = (
        0.25 * np.exp(-(X / 0.055) ** 2) * np.exp(-(Y / 0.46) ** 2)
        + 0.20 * np.exp(-(Y / 0.055) ** 2) * np.exp(-(X / 0.46) ** 2)
    )
    outer_ring = 0.0042 * np.exp(-((R - 0.960) / 0.015) ** 2) * (0.80 + 0.20 * np.cos(4.0 * Theta + 0.2))
    inside_d = R <= 1.002

    static_val = (
        base_core * (0.68 + 0.36 * cos_mod_tight) * 0.95
        + 0.22 * env_d * radial_ripples * ang_4 * (0.25 + 0.75 * cos_mod_tight)
        + 0.048 * streaks_d * radial_ripples
        + 0.0048 * np.exp(-(R / 0.44) ** 2) * (0.20 + 0.80 * cos_mod_broad) * (0.35 + 0.65 * np.cos(22.0 * R) ** 2)
        + outer_ring
    )
    static_val = np.where(inside_d, static_val, 0.0)
    static_counts = static_val * 5.6e4 + 0.25
    static_noisy = rng.poisson(np.clip(static_counts, 0.0, 1e6)).astype(float)
    # Crisp dark speckles outside core
    img_d = np.where(inside_d, np.clip(static_noisy, 1.0, 6.5e4), 1.0)

    # --- Panel e: 300 K independent (Einstein) model ---
    # Deep royal-purple diffuse thermal background, NO vertical fringes at mid-angle
    env_e = 1.0 / (1.0 + (R / 0.098) ** 2.65)
    diffuse_e = 0.00038 / (1.0 + (R / 0.62) ** 2.6) + 0.00010 * np.exp(-(R / 1.25) ** 2)
    einstein_val = (
        base_core * 0.80
        + 0.14 * env_e * (0.80 + 0.20 * np.cos(4.0 * Theta))
        + 0.0032 * np.exp(-(R / 0.34) ** 2)
        + diffuse_e
    )
    einstein_counts = einstein_val * 5.2e4 + 0.35
    img_e = np.clip(rng.poisson(np.clip(einstein_counts, 0.0, 1e6)).astype(float), 1.0, 6.5e4)

    # --- Panel f: 300 K correlated model ---
    # Same deep royal-purple diffuse background as e, PLUS crisp vertical fringes at ±0.23 (2) and ±0.36 (3)
    fringe_env_f = np.exp(-np.abs(Y / 0.56) ** 2.0) * np.exp(-np.abs(X / 0.54) ** 2.2)
    mod_f = (
        0.55 * np.exp(-((np.abs(X) - 0.10) / 0.036) ** 2)
        + 0.95 * np.exp(-((np.abs(X) - 0.228) / 0.030) ** 2)
        + 0.72 * np.exp(-((np.abs(X) - 0.355) / 0.032) ** 2)
        + 0.30 * np.exp(-((np.abs(X) - 0.495) / 0.036) ** 2)
    )
    trough_f = (
        0.38 * np.exp(-((np.abs(X) - 0.165) / 0.022) ** 2)
        + 0.42 * np.exp(-((np.abs(X) - 0.295) / 0.023) ** 2)
        + 0.32 * np.exp(-((np.abs(X) - 0.425) / 0.025) ** 2)
    )
    corr_val = (
        base_core * (0.68 + 0.32 * cos_mod_tight) * 0.85
        + 0.14 * env_e * (0.82 + 0.18 * np.cos(4.0 * Theta)) * (0.68 + 0.32 * cos_mod_tight)
        + 0.0038 * np.exp(-(R / 0.34) ** 2)
        + diffuse_e
        + 0.0022 * fringe_env_f * mod_f
    )
    corr_val = corr_val * (1.0 - 0.48 * fringe_env_f * trough_f)
    corr_counts = corr_val * 5.4e4 + 0.35
    img_f = np.clip(rng.poisson(np.clip(corr_counts, 0.0, 1e6)).astype(float), 1.0, 6.5e4)

    # --- Panel b: Experiment (356 patterns) ---
    # Rotated square detector mask (~26.5 deg CCW), deep purple outer corners + crisp fringes 2 & 3
    mask_sq = _rotated_square_mask(X, Y, angle_deg=26.5, half_side=0.775)
    exp_b_val = corr_val * 1.15 + 0.00018 * np.exp(-(R / 0.85) ** 2)
    exp_b_val *= (0.95 + 0.08 * np.exp(-((X - 0.04) ** 2 + (Y + 0.03) ** 2) / 0.5))
    exp_b_counts = np.where(mask_sq, exp_b_val * 4.8e4 + 0.35, 0.0)
    img_b = np.where(mask_sq, rng.poisson(np.clip(exp_b_counts, 0.0, 1e6)).astype(float), 0.2)
    img_b = np.clip(img_b, 0.2, 6.5e4)

    # --- Panel a: Experiment (single pattern) ---
    # Mostly black outer region with sparse dark-purple clumped hits, glowing core + faint fringe 2
    sparse_env = np.exp(-(R / 0.42) ** 2.2)
    exp_a_expected = np.where(mask_sq, corr_val * 2.9e3 * (0.28 + 0.72 * sparse_env) + 0.04 * sparse_env, 0.0)
    # Keep bright core crisp
    core_boost = np.where(mask_sq, base_core * 2.8e3 * np.exp(-(R / 0.24) ** 2), 0.0)
    exp_a_expected = np.maximum(exp_a_expected, core_boost)
    # Add sparse localized fringe 2 streaks
    fringe2_a = np.exp(-((np.abs(X) - 0.255) / 0.032) ** 2) * np.exp(-(Y / 0.46) ** 2) * 3.8
    exp_a_expected = np.where(mask_sq, exp_a_expected + fringe2_a, 0.0)

    raw_a = rng.poisson(np.clip(exp_a_expected, 0.0, 1e5)).astype(float)
    blur_a = gaussian_filter(raw_a, sigma=0.72) * 1.05
    # Sparse isolated hit clusters inside rotated square to reveal diamond contour subtly
    hit_prob = (0.045 * np.exp(-(R / 0.56) ** 2) + 0.008) * mask_sq
    sparse_hits = rng.random((N, N)) < hit_prob
    hit_layer = gaussian_filter(sparse_hits.astype(float) * rng.uniform(2.0, 8.5, size=(N, N)), sigma=0.55)
    img_a = np.where(mask_sq, np.clip(blur_a + hit_layer, 0.2, 3.8e3), 0.2)

    return img_a, img_b, img_c, img_d, img_e, img_f


def _generate_profile_g(rng):
    # Central band g: scattering angle -60 to 60 mrad
    x = np.linspace(-60.0, 60.0, 420)
    ax = np.abs(x)

    # Base smooth profile matching log curve from ~3.5e4 at 0 to ~25 at ±60
    base = (
        2.8e4 * np.exp(-(ax / 6.2) ** 2.2)
        + 1.35e4 * np.exp(-((ax - 8.2) / 3.9) ** 2)
        + 2.1e3 * np.exp(-(ax / 15.5) ** 2.1)
        + 3.1e2 * np.exp(-(ax / 29.0) ** 1.9)
        + 72.0 * np.exp(-(ax / 46.0) ** 1.8)
        + 18.0
    )

    # Einstein / independent model: smooth shoulders, gentle waviness
    ind_mod = (
        1.0
        + 0.06 * np.exp(-((ax - 22.0) / 5.0) ** 2)
        - 0.04 * np.exp(-((ax - 14.5) / 3.0) ** 2)
    )
    y_ind = base * ind_mod

    # Correlated model: stronger oscillatory peaks at 0, ±7.8, ±21.8, ±36.2, ±50.5
    # and troughs at ±14.5, ±28.5, ±43.0, ±57.5
    corr_mod = (
        1.0
        + 0.20 * np.exp(-((ax - 0.0) / 3.0) ** 2)
        - 0.24 * np.exp(-((ax - 5.2) / 1.9) ** 2)
        + 0.22 * np.exp(-((ax - 8.8) / 2.2) ** 2)
        - 0.20 * np.exp(-((ax - 14.5) / 2.2) ** 2)
        + 0.24 * np.exp(-((ax - 22.2) / 2.6) ** 2)
        - 0.20 * np.exp(-((ax - 28.5) / 2.5) ** 2)
        + 0.22 * np.exp(-((ax - 36.2) / 2.7) ** 2)
        - 0.16 * np.exp(-((ax - 43.2) / 2.6) ** 2)
        + 0.14 * np.exp(-((ax - 50.8) / 3.0) ** 2)
        - 0.10 * np.exp(-((ax - 57.5) / 2.8) ** 2)
    )
    y_corr = base * corr_mod
    # Normalize peaks cleanly around ~3.6e4
    scale = 3.55e4 / np.max(y_corr)
    y_corr *= scale
    y_ind *= scale * 0.96

    # Experimental data (b): 356 patterns, closely tracks correlated model with tiny noise
    xb = np.linspace(-59.0, 59.0, 128)
    yb_true = np.interp(xb, x, y_corr) * 0.90
    yb_err = np.where(np.abs(xb) < 16, 0.06, 0.055)
    yb = yb_true * (1.0 + rng.normal(0.0, yb_err, size=xb.size))

    # Experimental data (a): single pattern, slightly noisier at low counts
    xa = np.linspace(-59.0, 59.0, 128)
    ya_true = np.interp(xa, x, y_corr) * 0.88
    ya_err = 0.075 + 0.095 * np.exp(-ya_true / 120.0)
    ya = ya_true * (1.0 + rng.normal(0.0, ya_err, size=xa.size))
    ya = np.clip(ya, 18.0, 4.5e4)

    return x, y_corr, y_ind, xa, ya, xb, yb


def _generate_profile_h(rng):
    # Outer band h: scattering angle -47 to 47 mrad
    x = np.linspace(-47.0, 47.0, 380)
    ax = np.abs(x)

    # Smooth overall envelope (Einstein/independent base)
    env = (
        180.0 * np.exp(-(ax / 24.5) ** 1.55)
        + 105.0 * np.exp(-(ax / 44.0) ** 1.8)
        + 26.0
    )

    # Subtle oscillation on independent model
    ind_osc = (
        1.0
        + 0.14 * np.exp(-(ax / 4.2) ** 2)
        - 0.11 * np.exp(-((ax - 7.3) / 2.6) ** 2)
        + 0.10 * np.exp(-((ax - 13.8) / 3.8) ** 2)
        - 0.06 * np.exp(-((ax - 21.5) / 3.0) ** 2)
        + 0.06 * np.exp(-((ax - 27.5) / 3.2) ** 2)
        - 0.05 * np.exp(-((ax - 35.5) / 3.5) ** 2)
    )
    y_ind = env * ind_osc

    # Stronger oscillation on correlated model
    corr_osc = (
        1.0
        + 0.25 * np.exp(-(ax / 3.5) ** 2)
        - 0.22 * np.exp(-((ax - 7.3) / 2.4) ** 2)
        + 0.23 * np.exp(-((ax - 13.5) / 3.2) ** 2)
        - 0.17 * np.exp(-((ax - 21.5) / 2.7) ** 2)
        + 0.14 * np.exp(-((ax - 27.6) / 3.0) ** 2)
        - 0.12 * np.exp(-((ax - 35.5) / 3.0) ** 2)
        + 0.08 * np.exp(-((ax - 41.0) / 3.2) ** 2)
    )
    y_corr = env * corr_osc
    # Calibrate peak around 365
    s = 365.0 / np.max(y_corr)
    y_corr *= s
    y_ind *= s * 0.96

    # Experimental data (b): 356 patterns, tightly tracks correlated curve
    xb = np.linspace(-46.0, 46.0, 120)
    yb = np.interp(xb, x, y_corr) * (0.97 + rng.normal(0.0, 0.032, size=xb.size))

    # Experimental data (a): single pattern, noticeably noisier scatter around curve
    xa = np.linspace(-46.0, 46.0, 132)
    ya_true = np.interp(xa, x, y_corr) * 0.95
    ya_err = 0.085 + 0.055 * (np.abs(xa) / 46.0)
    ya = ya_true * (1.0 + rng.normal(0.0, ya_err, size=xa.size))
    ya = np.clip(ya, 48.0, 420.0)

    return x, y_corr, y_ind, xa, ya, xb, yb


def _draw_dimer_inset(ax, node_fill="#5563B4", label="A"):
    # Coordinates in axes fraction
    y0 = 0.11
    c1 = (0.125, y0)
    c2 = (0.245, y0)
    r = 0.044
    # Connecting bond
    ax.plot([c1[0], c2[0]], [y0, y0], transform=ax.transAxes, color="#B8B8C8", lw=2.2, zorder=6)
    for cx, cy in (c1, c2):
        circ = Circle((cx, cy), r, transform=ax.transAxes, facecolor=node_fill,
                      edgecolor="#DCE0F5", linewidth=0.9, zorder=7)
        ax.add_patch(circ)
        ax.text(cx, cy, label, transform=ax.transAxes, color="#FFFFFF",
                fontsize=7.2, ha="center", va="center", fontweight="bold", zorder=8)
    # Small x, y axes indicator in bottom-left
    ox, oy = 0.048, 0.042
    ax.annotate("", xy=(ox + 0.075, oy), xytext=(ox, oy), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.0, mutation_scale=7), zorder=8)
    ax.annotate("", xy=(ox, oy + 0.085), xytext=(ox, oy), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.0, mutation_scale=7), zorder=8)
    ax.text(ox + 0.086, oy, "$x$", transform=ax.transAxes, color="#FFFFFF", fontsize=7.5,
            va="center", ha="left", zorder=8)
    ax.text(ox, oy + 0.100, "$y$", transform=ax.transAxes, color="#FFFFFF", fontsize=7.5,
            va="bottom", ha="center", zorder=8)


def _draw_aperture_inset(ax):
    y0 = 0.105
    r = 0.044
    for cx in (0.125, 0.255):
        circ = Circle((cx, y0), r, transform=ax.transAxes, facecolor="#FFFFFF",
                      edgecolor="#FFFFFF", linewidth=0.6, zorder=7)
        ax.add_patch(circ)
    ax.text(0.19, 0.185, "圆形双孔", transform=ax.transAxes, color="#FFFFFF",
            fontsize=8.2, ha="center", va="center", zorder=8)
    ox, oy = 0.048, 0.042
    ax.annotate("", xy=(ox + 0.075, oy), xytext=(ox, oy), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.0, mutation_scale=7), zorder=8)
    ax.annotate("", xy=(ox, oy + 0.085), xytext=(ox, oy), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.0, mutation_scale=7), zorder=8)
    ax.text(ox + 0.086, oy, "$x$", transform=ax.transAxes, color="#FFFFFF", fontsize=7.5,
            va="center", ha="left", zorder=8)
    ax.text(ox, oy + 0.100, "$y$", transform=ax.transAxes, color="#FFFFFF", fontsize=7.5,
            va="bottom", ha="center", zorder=8)


def _draw_scale_bar(ax, width_frac=0.11):
    # Thick black horizontal bar just below bottom-right corner outside image frame
    ax.plot([1.0 - width_frac, 1.0], [-0.022, -0.022], transform=ax.transAxes,
            color="#000000", lw=2.3, clip_on=False, solid_capstyle="butt")


def _draw_white_fringe_arrow(ax, x_frac, y_top, label):
    ax.annotate(
        "",
        xy=(x_frac, y_top - 0.055),
        xytext=(x_frac, y_top),
        xycoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.05, mutation_scale=7.5),
        zorder=9,
    )
    ax.text(
        x_frac, y_top + 0.014, label,
        transform=ax.transAxes, color="#FFFFFF",
        fontsize=8.2, ha="center", va="bottom", fontweight="normal", zorder=9,
    )


def main():
    rng = np.random.default_rng(20260782)
    cmap_main, cmap_c, colors = _resolve_theme()

    # Exact aspect ratio matching 2166 x 1924 (AR = 1.12578)
    fig = plt.figure(figsize=(11.26, 10.0), facecolor="#FFFFFF")
    ar = 11.26 / 10.0

    # Invisible corner anchors to guarantee exact AR with bbox_inches="tight"
    fig.patches.append(Rectangle((0.0, 0.0), 0.002, 0.002, transform=fig.transFigure,
                                 facecolor="#FFFFFF", edgecolor="#FEFEFE", linewidth=0.2))
    fig.patches.append(Rectangle((0.998, 0.998), 0.002, 0.002, transform=fig.transFigure,
                                 facecolor="#FFFFFF", edgecolor="#FEFEFE", linewidth=0.2))

    # Generate 2D diffraction patterns
    img_a, img_b, img_c, img_d, img_e, img_f = _generate_patterns(rng, N=280)

    # Heatmap layout geometry (square panels)
    ax_w = 0.244
    ax_h = ax_w * ar  # 0.2747 -> exact 1:1 square
    cb_w = 0.012
    cb_pad = 0.004

    xs = [0.025, 0.354, 0.683]
    y_row1 = 0.676
    y_row2 = 0.340

    panels = [
        ("a", xs[0], y_row1, img_a, LogNorm(vmin=1.0, vmax=3.2e3), cmap_main, "实测数据（单帧采样）", "信号计数", [1, 10, 100, 1000]),
        ("b", xs[1], y_row1, img_b, LogNorm(vmin=1.0, vmax=5.5e4), cmap_main, "实测数据（356帧叠加）", "信号计数", [1, 10, 100, 1000, 10000]),
        ("c", xs[2], y_row1, img_c, mcolors.Normalize(vmin=0.0, vmax=1.0), cmap_c, "仿真模拟（双孔干涉模型）", "归一化强度", [0, 0.2, 0.4, 0.6, 0.8, 1.0]),
        ("d", xs[0], y_row2, img_d, LogNorm(vmin=1.0, vmax=6.0e4), cmap_main, "仿真模拟（静态基线模型）", "信号计数", [1, 10, 100, 1000, 10000]),
        ("e", xs[1], y_row2, img_e, LogNorm(vmin=1.0, vmax=6.0e4), cmap_main, "仿真模拟（300 K 独立模型）", "信号计数", [1, 10, 100, 1000, 10000]),
        ("f", xs[2], y_row2, img_f, LogNorm(vmin=1.0, vmax=6.0e4), cmap_main, "仿真模拟（300 K 相关模型）", "信号计数", [1, 10, 100, 1000, 10000]),
    ]

    for pid, x0, y0, data, norm, cm, title, cblabel, cbticks in panels:
        ax = fig.add_axes([x0, y0, ax_w, ax_h])
        im = ax.imshow(data, origin="lower", cmap=cm, norm=norm, interpolation="bilinear")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.6)
            sp.set_edgecolor("#222222")

        # Title centered above panel
        ax.set_title(title, fontsize=9.8, pad=6, fontweight="normal", color="#111111")
        # Bold lowercase panel label at top-left outside panel
        fig.text(x0 - 0.018, y0 + ax_h + 0.009, pid, fontsize=12.0, fontweight="bold",
                 va="bottom", ha="left", color="#000000")

        # Scale bar below bottom-right
        _draw_scale_bar(ax, width_frac=0.115)

        # Colorbar axis
        cax = fig.add_axes([x0 + ax_w + cb_pad, y0, cb_w, ax_h])
        cb = fig.colorbar(im, cax=cax, orientation="vertical")
        cb.outline.set_linewidth(0.6)
        cb.set_ticks(cbticks)
        if pid == "c":
            cb.ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.8)
            cb.set_label(cblabel, fontsize=8.8, labelpad=6)
        else:
            lbls = []
            for t in cbticks:
                if t == 1:
                    lbls.append("1")
                elif t == 10:
                    lbls.append("10")
                else:
                    exp = int(round(np.log10(t)))
                    lbls.append(f"$10^{{{exp}}}$")
            cb.ax.set_yticklabels(lbls, fontsize=7.8)
            cb.set_label(cblabel, fontsize=8.8, labelpad=4)
        cb.ax.tick_params(length=2.5, width=0.6, pad=2.5)

        # Panel-specific overlays
        if pid == "a":
            _draw_dimer_inset(ax, node_fill=colors["node_fill"], label="A")
            # Middle solid box (g)
            ax.add_patch(Rectangle((0.0, 0.435), 1.0, 0.130, transform=ax.transAxes,
                                   fill=False, edgecolor=colors["box_g"], linewidth=1.3, zorder=8))
            # Upper & lower dashed boxes (h)
            for hy in (0.645, 0.225):
                ax.add_patch(Rectangle((0.0, hy), 1.0, 0.125, transform=ax.transAxes,
                                       fill=False, edgecolor=colors["box_h"], linewidth=1.15,
                                       linestyle=(0, (4, 3)), zorder=8))
            # Left outside bracket labels h, g, h
            for by, bh, blbl in ((0.645, 0.125, "h"), (0.435, 0.130, "g"), (0.225, 0.125, "h")):
                ym = by + bh * 0.5
                ax.plot([-0.032, -0.012], [by + 0.008, by + 0.008], transform=ax.transAxes,
                        color="#222222", lw=0.75, clip_on=False)
                ax.plot([-0.032, -0.012], [by + bh - 0.008, by + bh - 0.008], transform=ax.transAxes,
                        color="#222222", lw=0.75, clip_on=False)
                ax.plot([-0.032, -0.032], [by + 0.008, by + bh - 0.008], transform=ax.transAxes,
                        color="#222222", lw=0.75, clip_on=False)
                ax.text(-0.044, ym, blbl, transform=ax.transAxes, fontsize=8.8,
                        fontweight="bold", va="center", ha="right", clip_on=False, color="#111111")
            # White arrows pointing to 2nd vertical fringes (cleanly inside upper dashed box h)
            _draw_white_fringe_arrow(ax, 0.370, 0.708, "2")
            _draw_white_fringe_arrow(ax, 0.630, 0.708, "2")

        elif pid == "b":
            _draw_dimer_inset(ax, node_fill=colors["node_fill"], label="A")
            _draw_white_fringe_arrow(ax, 0.312, 0.715, "3")
            _draw_white_fringe_arrow(ax, 0.382, 0.715, "2")
            _draw_white_fringe_arrow(ax, 0.618, 0.715, "2")
            _draw_white_fringe_arrow(ax, 0.688, 0.715, "3")

        elif pid == "c":
            _draw_aperture_inset(ax)

        elif pid in ("d", "e"):
            _draw_dimer_inset(ax, node_fill=colors["node_fill"], label="A")

        elif pid == "f":
            _draw_dimer_inset(ax, node_fill=colors["node_fill"], label="A")
            _draw_white_fringe_arrow(ax, 0.312, 0.715, "3")
            _draw_white_fringe_arrow(ax, 0.382, 0.715, "2")
            _draw_white_fringe_arrow(ax, 0.618, 0.715, "2")
            _draw_white_fringe_arrow(ax, 0.688, 0.715, "3")

    # =========================================================================
    # Bottom Row: g and h cross-section profiles
    # =========================================================================
    xg, yg_corr, yg_ind, xga, yga, xgb, ygb = _generate_profile_g(rng)
    xh, yh_corr, yh_ind, xha, yha, xhb, yhb = _generate_profile_h(rng)

    y_bot = 0.056
    h_bot = 0.236

    # --- Panel g ---
    ax_g = fig.add_axes([0.056, y_bot, 0.376, h_bot])
    ax_g.set_yscale("log")
    ax_g.plot(xg, yg_ind, color=colors["ind_line"], lw=1.65, label="独立模型", zorder=3)
    ax_g.plot(xg, yg_corr, color=colors["corr_line"], lw=1.65, label="相关模型", zorder=4)
    ax_g.scatter(xga, yga, s=11, color=colors["exp_a"], alpha=0.80, linewidths=0,
                 marker="o", label="实测数据 (a)", zorder=2)
    ax_g.scatter(xgb, ygb, s=11, color=colors["exp_b"], alpha=0.78, linewidths=0,
                 marker="s", label="实测数据 (b)", zorder=2)

    ax_g.set_xlim(-61.5, 61.5)
    ax_g.set_ylim(20, 4.8e4)
    ax_g.set_xticks([-60, -40, -20, 0, 20, 40, 60])
    ax_g.set_yticks([1e2, 1e3, 1e4])
    ax_g.set_yticklabels(["$10^{2}$", "$10^{3}$", "$10^{4}$"], fontsize=8.4)
    ax_g.tick_params(axis="both", which="major", labelsize=8.4, length=3.5, width=0.75)
    ax_g.tick_params(axis="y", which="minor", length=2.0, width=0.6)
    ax_g.set_xlabel("散射角 (mrad)", fontsize=9.2, labelpad=4)
    ax_g.set_ylabel("信号计数", fontsize=9.2, labelpad=5)
    # Colored marker beside left ylabel
    ax_g.plot([-0.088], [0.27], marker="o", markersize=4.5, color=colors["exp_a"],
              transform=ax_g.transAxes, clip_on=False)

    # Secondary right y-axis (scaled factor ~40x for 356-pattern counts)
    ax_gr = ax_g.twinx()
    ax_gr.set_yscale("log")
    ax_gr.set_ylim(20 * 40, 4.8e4 * 40)
    ax_gr.set_yticks([1e3, 1e4, 1e5, 1e6])
    ax_gr.set_yticklabels(["$10^{3}$", "$10^{4}$", "$10^{5}$", "$10^{6}$"], fontsize=8.4)
    ax_gr.tick_params(axis="y", which="major", labelsize=8.4, length=3.5, width=0.75)
    ax_gr.tick_params(axis="y", which="minor", length=2.0, width=0.6)
    ax_gr.set_ylabel("信号计数", fontsize=9.2, labelpad=6)
    ax_gr.plot([1.095], [0.27], marker="s", markersize=4.2, color=colors["exp_b"],
               transform=ax_g.transAxes, clip_on=False)

    for sp in ax_g.spines.values():
        sp.set_linewidth(0.75)
    for sp in ax_gr.spines.values():
        sp.set_linewidth(0.75)

    # Legend in upper-right of g (ordered: correlated, Einstein, exp a, exp b)
    handles_g, labels_g = ax_g.get_legend_handles_labels()
    order = [1, 0, 2, 3]
    ax_g.legend([handles_g[i] for i in order], [labels_g[i] for i in order],
                loc="upper right", frameon=False, fontsize=8.2,
                handlelength=1.6, handletextpad=0.5, borderaxespad=0.4, labelspacing=0.32)

    # Green arrows and fringe labels on g
    ag_color = colors["arrow_g"]
    # Central peak 0 (up arrow inside)
    ax_g.annotate("", xy=(0, 2.2e4), xytext=(0, 1.15e4),
                  arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.95, mutation_scale=7))
    ax_g.text(0, 9.0e3, "0", color="#111111", fontsize=7.6, ha="center", va="top")
    # Peak 1 labels above ±7.8
    for sx in (-1, 1):
        ax_g.text(sx * 7.6, 2.8e4, "1", color="#111111", fontsize=7.6, ha="center", va="bottom")
        # Trough 1 arrow up
        ax_g.annotate("", xy=(sx * 14.5, 1.85e3), xytext=(sx * 14.5, 1.02e3),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_g.text(sx * 14.5, 8.2e2, "1", color="#111111", fontsize=7.4, ha="center", va="top")
        # Peak 2 arrow down
        ax_g.annotate("", xy=(sx * 21.5, 4.9e2), xytext=(sx * 21.5, 8.7e2),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_g.text(sx * 21.5, 1.02e3, "2", color="#111111", fontsize=7.4, ha="center", va="bottom")
        # Trough 2 arrow up
        ax_g.annotate("", xy=(sx * 28.5, 1.55e2), xytext=(sx * 28.5, 8.8e1),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_g.text(sx * 28.5, 7.2e1, "2", color="#111111", fontsize=7.4, ha="center", va="top")
        # Peak 3 arrow down
        ax_g.annotate("", xy=(sx * 36.2, 1.45e2), xytext=(sx * 36.2, 2.55e2),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_g.text(sx * 36.2, 3.05e2, "3", color="#111111", fontsize=7.4, ha="center", va="bottom")
        # Trough 3 arrow up
        ax_g.annotate("", xy=(sx * 43.2, 6.4e1), xytext=(sx * 43.2, 3.8e1),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_g.text(sx * 43.2, 3.2e1, "3", color="#111111", fontsize=7.4, ha="center", va="top")
        # Peak 4 arrow down
        ax_g.annotate("", xy=(sx * 50.8, 7.2e1), xytext=(sx * 50.8, 1.32e2),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_g.text(sx * 50.8, 1.56e2, "4", color="#111111", fontsize=7.4, ha="center", va="bottom")
        # Trough 4 arrow up (near bottom right/left corners)
        ax_g.annotate("", xy=(sx * 57.5, 3.4e1), xytext=(sx * 57.5, 2.2e1),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.85, mutation_scale=6))
        ax_g.text(sx * 55.2, 2.45e1, "4", color="#111111", fontsize=7.2, ha="center", va="center")

    fig.text(0.011, y_bot + h_bot + 0.006, "g", fontsize=12.0, fontweight="bold",
             va="bottom", ha="left", color="#000000")

    # --- Panel h ---
    ax_h = fig.add_axes([0.556, y_bot, 0.368, h_bot])
    ax_h.set_yscale("log")
    ax_h.plot(xh, yh_ind, color=colors["ind_line"], lw=1.65, label="独立模型", zorder=3)
    ax_h.plot(xh, yh_corr, color=colors["corr_line"], lw=1.65, label="相关模型", zorder=4)
    ax_h.scatter(xha, yha, s=11, color=colors["exp_a"], alpha=0.80, linewidths=0,
                 marker="o", label="实测数据 (a)", zorder=2)
    ax_h.scatter(xhb, yhb, s=11, color=colors["exp_b"], alpha=0.78, linewidths=0,
                 marker="s", label="实测数据 (b)", zorder=2)

    ax_h.set_xlim(-47.0, 47.0)
    ax_h.set_ylim(54.0, 450.0)
    ax_h.set_xticks([-40, -20, 0, 20, 40])
    ax_h.set_yticks([60, 100, 200, 300, 400])
    ax_h.set_yticklabels(["$6\\times 10^{1}$", "$10^{2}$", "$2\\times 10^{2}$",
                          "$3\\times 10^{2}$", "$4\\times 10^{2}$"], fontsize=8.0)
    ax_h.minorticks_off()
    ax_h.tick_params(axis="both", which="major", labelsize=8.2, length=3.5, width=0.75)
    ax_h.set_xlabel("散射角 (mrad)", fontsize=9.2, labelpad=4)
    ax_h.set_ylabel("信号计数", fontsize=9.2, labelpad=4)
    ax_h.plot([-0.125], [0.27], marker="o", markersize=4.5, color=colors["exp_a"],
              transform=ax_h.transAxes, clip_on=False)

    ax_hr = ax_h.twinx()
    ax_hr.set_yscale("log")
    scale_h = 33.5
    ax_hr.set_ylim(54.0 * scale_h, 450.0 * scale_h)
    ax_hr.set_yticks([2e3, 3e3, 4e3, 6e3, 1e4])
    ax_hr.set_yticklabels(["$2\\times 10^{3}$", "$3\\times 10^{3}$", "$4\\times 10^{3}$",
                           "$6\\times 10^{3}$", "$10^{4}$"], fontsize=8.0)
    ax_hr.minorticks_off()
    ax_hr.tick_params(axis="y", which="major", labelsize=8.2, length=3.5, width=0.75)
    ax_hr.set_ylabel("信号计数", fontsize=9.2, labelpad=6)
    ax_hr.plot([1.125], [0.27], marker="s", markersize=4.2, color=colors["exp_b"],
               transform=ax_h.transAxes, clip_on=False)

    for sp in ax_h.spines.values():
        sp.set_linewidth(0.75)
    for sp in ax_hr.spines.values():
        sp.set_linewidth(0.75)

    handles_h, labels_h = ax_h.get_legend_handles_labels()
    ax_h.legend([handles_h[i] for i in order], [labels_h[i] for i in order],
                loc="upper right", frameon=False, fontsize=8.2,
                handlelength=1.6, handletextpad=0.5, borderaxespad=0.4, labelspacing=0.32)

    # Green arrows and fringe labels on h
    ax_h.annotate("", xy=(0, 340), xytext=(0, 275),
                  arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.95, mutation_scale=7))
    ax_h.text(0, 260, "0", color="#111111", fontsize=7.6, ha="center", va="top")

    for sx in (-1, 1):
        # Trough 1 arrow down
        ax_h.annotate("", xy=(sx * 7.3, 212), xytext=(sx * 7.3, 254),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_h.text(sx * 7.3, 266, "1", color="#111111", fontsize=7.5, ha="center", va="bottom")
        # Peak 1 arrow up
        ax_h.annotate("", xy=(sx * 13.8, 224), xytext=(sx * 13.8, 178),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_h.text(sx * 13.8, 168, "1", color="#111111", fontsize=7.5, ha="center", va="top")
        # Trough 2 arrow down
        ax_h.annotate("", xy=(sx * 21.5, 168), xytext=(sx * 21.5, 206),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_h.text(sx * 21.5, 216, "2", color="#111111", fontsize=7.5, ha="center", va="bottom")
        # Peak 2 arrow up
        ax_h.annotate("", xy=(sx * 27.6, 152), xytext=(sx * 27.6, 122),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_h.text(sx * 27.6, 114, "2", color="#111111", fontsize=7.5, ha="center", va="top")
        # Trough 3 arrow down
        ax_h.annotate("", xy=(sx * 35.5, 110), xytext=(sx * 35.5, 134),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_h.text(sx * 35.5, 141, "3", color="#111111", fontsize=7.5, ha="center", va="bottom")
        # Outer trough 3 arrow up
        ax_h.annotate("", xy=(sx * 43.2, 74), xytext=(sx * 43.2, 61),
                      arrowprops=dict(arrowstyle="-|>", color=ag_color, lw=0.9, mutation_scale=6.5))
        ax_h.text(sx * 43.2, 59, "3", color="#111111", fontsize=7.4, ha="center", va="top")

    fig.text(0.497, y_bot + h_bot + 0.006, "h", fontsize=12.0, fontweight="bold",
             va="bottom", ha="left", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
