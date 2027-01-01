# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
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


def _build_colormap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("theme_recolor_cmap", pal, N=256)

    # Exact reference colorbar stops from 0 to ~460 (matches reference swatches)
    stops = [
        (0.00, "#1D3F6E"),
        (0.10, "#204A7D"),
        (0.26, "#2D719E"),
        (0.42, "#3E8FB7"),
        (0.58, "#52BCD9"),
        (0.68, "#5CC4DE"),
        (0.79, "#82D1B5"),
        (0.87, "#A4D27B"),
        (0.94, "#CFCB3B"),
        (1.00, "#DECE1F"),
    ]
    return LinearSegmentedColormap.from_list("phase_res_ref", stops, N=256)


def _generate_phase_field(n_grid: np.ndarray, d_grid: np.ndarray):
    rng = np.random.default_rng(20250818)
    n = n_grid
    d = d_grid

    # Diamond scan boundary in (n, D) plane
    slope_bl = 0.091
    slope_tl = 0.092
    slope_tr = 0.095
    slope_br = 0.088

    inside = (
        (d + slope_bl * n >= -1.032)
        & (d - slope_tl * n <= 1.778)
        & (d + slope_tr * n <= 0.175)
        & (d - slope_br * n >= -0.495)
        & (n >= -15.40)
        & (n <= 0.00)
        & (d >= -0.80)
        & (d <= 0.85)
    )

    # Smooth background resistance increasing toward n -> -3.5
    base = 128.0 + 128.0 * np.exp(-((n + 2.9) / 7.2) ** 2)
    base += 16.0 * np.exp(-((n + 8.3) / 1.5) ** 2) * np.exp(-(d / 0.55) ** 2)

    # Slight overall tilt so the upper-left corner is slightly cooler blue
    base -= 14.0 * np.clip((-n - 10.0) / 5.5, 0.0, 1.0)
    base -= 14.0 * np.clip((np.abs(d) - 0.35) / 0.5, 0.0, 1.0) * (n < -4.5)

    # Broad cyan band flanking the central lobe around n ~ -3.2 to -5.5
    right_halo = 88.0 * np.exp(-((n + 3.1) / 1.75) ** 2) * np.exp(-(d / 0.40) ** 2)

    # Curved upper & lower R^LP ridges
    # Ridge center curve: for n < -3.0, |d| follows a gentle bow outward
    x_rel = np.maximum(0.0, -3.0 - n)
    d_ridge_pos = 0.11 + 0.155 * (x_rel ** 0.72)
    d_ridge_neg = -0.10 - 0.165 * (x_rel ** 0.74)

    w_ridge = 0.048 + 0.022 * np.clip(x_rel / 6.0, 0.0, 1.0)
    env_ridge = np.exp(-((n + 4.4) / 3.2) ** 2) * (n < -2.3)
    ridge_up = 88.0 * env_ridge * np.exp(-((d - d_ridge_pos) / w_ridge) ** 2)
    ridge_dn = 82.0 * env_ridge * np.exp(-((d - d_ridge_neg) / w_ridge) ** 2)

    # Subtle secondary straight diagonal ridge fanning outward above the dashed box
    coord_diag = (d - 0.51) + 0.155 * (n + 8.85)
    coord_along = -(n + 8.85) + 0.155 * (d - 0.51)
    # Bright cyan plume heading upper-left from (-8.85, 0.51) to (-10.2, 0.85)
    plume = (
        92.0
        * np.exp(-(coord_diag / 0.105) ** 2)
        * np.exp(-((coord_along - 0.72) / 1.05) ** 2)
        * (d > 0.36)
    )
    plume_narrow = (
        58.0
        * np.exp(-((d - 0.55) + 0.21 * (n + 9.0)) ** 2 / (0.042 ** 2))
        * np.exp(-((n + 9.2) / 1.15) ** 2)
    )

    # Sharp tilted dark-navy dip inside dashed box at (-8.85, 0.48)
    dx_d = n + 8.80
    dy_d = d - 0.482
    # Rotate slightly so major axis tilts down-right
    u_dip = dx_d * np.cos(0.42) - dy_d * 4.2 * np.sin(0.42)
    v_dip = dx_d * np.sin(0.42) + dy_d * 4.2 * np.cos(0.42)
    dip_core = np.exp(-((u_dip / 0.34) ** 2 + (v_dip / 0.14) ** 2) ** 1.45)
    dip_halo = np.exp(-((u_dip / 0.56) ** 2 + (v_dip / 0.28) ** 2))

    # Subtle dark diagonal trough near (-8.2, 0.68)
    trough = 36.0 * np.exp(-(((d - 0.63) + 0.115 * (n + 8.4)) / 0.06) ** 2) * np.exp(-((n + 8.0) / 1.4) ** 2)

    # Faint high-frequency diagonal sweep striations across the diamond
    s1 = d + 0.095 * n
    s2 = d - 0.095 * n
    stri_1d = gaussian_filter(rng.normal(0.0, 1.0, size=2048), sigma=1.6)
    idx_s = np.clip(((s1 + 1.8) / 2.6 * 2047).astype(int), 0, 2047)
    striations = 8.5 * stri_1d[idx_s]
    # Secondary weaker cross-striations
    stri_2d = gaussian_filter(rng.normal(0.0, 1.0, size=2048), sigma=2.8)
    idx_s2 = np.clip(((s2 + 1.0) / 3.0 * 2047).astype(int), 0, 2047)
    striations += 3.8 * stri_2d[idx_s2]

    # Combine smooth field
    r = base + right_halo + ridge_up + ridge_dn + plume + plume_narrow - 155.0 * dip_core - 35.0 * dip_halo - trough + striations

    # Bright high-resistance yellow central lobe near n=0, D in [-0.14, 0.13]
    # Soft outer flare transitioning cyan -> green -> yellow
    lobe_y = np.exp(-((np.abs(d) / 0.115) ** 2.4)) * (1.0 / (1.0 + np.exp(-(n + 3.05) / 0.36)))
    # Two subtle upper/lower diagonal yellow-green wings around n ~ -2.0..-0.5
    wing_up = 0.86 * np.exp(-((d - (0.045 + 0.13 * np.maximum(0.0, -n - 0.45))) / 0.068) ** 2) * (1.0 / (1.0 + np.exp(-(n + 2.15) / 0.28)))
    wing_dn = 0.82 * np.exp(-((d - (-0.045 - 0.115 * np.maximum(0.0, -n - 0.50))) / 0.078) ** 2) * (1.0 / (1.0 + np.exp(-(n + 2.45) / 0.30)))
    lobe_env = np.clip(lobe_y + 0.62 * wing_up + 0.58 * wing_dn, 0.0, 1.0)

    # Extra bright yellow fill reaching the right edge n=0 for |d| < 0.16 and near edges of dark wedges
    r = r * (1.0 - 0.72 * lobe_env) + 465.0 * lobe_env

    # Fine isotropic grain for experimental authenticity
    fine_noise = gaussian_filter(rng.normal(0.0, 1.0, size=r.shape), sigma=0.7)
    r += 4.5 * fine_noise

    # Sharp dark-navy lower-right wedge with ragged yellow/green rim
    edge_noise_raw = gaussian_filter(rng.normal(0.0, 1.0, size=r.shape), sigma=1.9)
    edge_noise_fine = gaussian_filter(rng.normal(0.0, 1.0, size=r.shape), sigma=0.9)
    jag = 0.24 * edge_noise_raw + 0.12 * edge_noise_fine

    # Curved left boundary of the lower-right dark navy wedge
    n_wedge_left = -2.25 + 1.55 * np.exp(-((d + 0.18) / 0.22) ** 2) - 0.55 * np.clip((-d - 0.48) / 0.30, 0.0, 1.0)
    # Indentation near (-1.4, -0.22)
    n_wedge_left += 0.42 * np.exp(-((d + 0.18) / 0.09) ** 2)
    # Top arch of the lower-right dark wedge around D ~ -0.10 to -0.14
    d_wedge_top = -0.115 - 0.14 * np.exp(-((n + 1.45) / 0.55) ** 2) - 0.04 * (n + 0.6) ** 2

    # Thin yellow strip along the very right edge (n in [-0.22, 0.0]) for D in [-0.50, -0.10]
    wedge_core = (
        (n + jag > n_wedge_left)
        & (d + 0.045 * jag < d_wedge_top)
        & (n + 0.08 * edge_noise_raw < -0.20 + 0.12 * np.clip((d + 0.32) / 0.22, 0.0, 1.0))
    )

    # Narrow yellow/green collar right outside the lower-right wedge
    wedge_collar = (
        (n + jag > n_wedge_left - 0.42)
        & (d + 0.045 * jag < d_wedge_top + 0.065)
        & (~wedge_core)
        & (d < -0.05)
    )
    # Stronger yellow on the right edge (n > -0.25) and upper edge of the wedge
    right_yellow_strip = (n >= -0.28) & (d >= -0.52) & (d <= 0.19) & (~wedge_core)
    r[wedge_collar] = np.maximum(r[wedge_collar], 340.0 + 135.0 * np.exp(-((n[wedge_collar] + 1.65) / 0.95) ** 2) + 45.0 * edge_noise_raw[wedge_collar])
    r[right_yellow_strip] = 455.0 + 12.0 * fine_noise[right_yellow_strip]

    # Upper-right irregular dark navy patches with crisp yellow borders
    # Patch 1: angled oval around (-0.82, 0.15)
    px1 = (n + 0.80) + 1.8 * (d - 0.155)
    py1 = (d - 0.155) - 0.08 * (n + 0.80)
    up_patch1 = ((px1 / 0.46) ** 2 + (py1 / 0.058) ** 2 + 0.35 * edge_noise_raw) < 1.0
    up_collar1 = ((px1 / 0.62) ** 2 + (py1 / 0.092) ** 2 < 1.0) & (~up_patch1)

    # Patch 2: sliver along top-right boundary near (-0.75, 0.26)
    px2 = (n + 0.72) + 6.5 * (d - 0.235)
    py2 = (d - 0.235) + 0.095 * (n + 0.72)
    up_patch2 = ((px2 / 0.62) ** 2 + (py2 / 0.025) ** 2 + 0.3 * edge_noise_fine) < 1.0

    # Patch 3: tiny notch at (-1.55, 0.25)
    up_patch3 = (((n + 1.52) / 0.16) ** 2 + ((d - 0.25) / 0.028) ** 2) < 1.0

    # Yellow high-resistance surround for upper patches
    up_yellow_zone = (n > -1.85) & (d > 0.08) & (d < 0.31) & (d + 0.095 * n > 0.015)
    r[up_yellow_zone] = np.maximum(r[up_yellow_zone], 435.0 + 18.0 * edge_noise_raw[up_yellow_zone])
    r[up_collar1] = 452.0

    # Clip dark pocket regions cleanly into lowest navy blue
    r[wedge_core] = 12.0 + 6.0 * fine_noise[wedge_core]
    r[up_patch1 | up_patch2 | up_patch3] = 14.0 + 5.0 * fine_noise[up_patch1 | up_patch2 | up_patch3]

    # Sharp vertical yellow strip at very bottom of right edge next to wedge
    bot_right_tip = (n >= -0.22) & (d >= -0.50) & (d <= -0.10)
    r[bot_right_tip] = 455.0

    r = np.clip(r, 0.0, 465.0)
    r = np.where(inside, r, np.nan)
    return r


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact reference aspect ratio: 830 / 925 = 0.8973
    fig = plt.figure(figsize=(6.64, 7.40), facecolor="#FFFFFF")

    # Lock exact canvas aspect ratio under bbox_inches="tight" via invisible corner anchors
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF")
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF")

    # Exact plot box fractions matching reference pixel bounds (x:157..782/830, y:129..782/925)
    ax = fig.add_axes([0.189, 0.155, 0.753, 0.706])
    ax.set_facecolor("#FFFFFF")

    # Grid resolution high enough for crisp diamond edges and delicate striations
    n_vals = np.linspace(-15.40, 0.00, 620)
    d_vals = np.linspace(-0.80, 0.85, 650)
    n_grid, d_grid = np.meshgrid(n_vals, d_vals)
    z = _generate_phase_field(n_grid, d_grid)

    cmap = _build_colormap().copy()
    cmap.set_bad(color="#FFFFFF", alpha=0.0)

    im = ax.imshow(
        z,
        origin="lower",
        extent=[-15.40, 0.00, -0.80, 0.85],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=455.0,
        interpolation="nearest",
        zorder=2,
    )

    # Axes limits and ticks
    ax.set_xlim(-15.40, 0.00)
    ax.set_ylim(-0.80, 0.85)
    ax.set_xticks([-14, -12, -10, -8, -6, -4, -2, 0])
    ax.set_yticks([-0.8, -0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8])
    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.95, labelsize=12.5, pad=5.5, color="#1A1A1A")
    ax.set_xlabel(r"调控密度 $n$ ($\times 10^{12}\ \mathrm{cm}^{-2}$)", fontsize=13.5, labelpad=10.5, color="#111111")
    ax.set_ylabel(r"偏置场强 $D$ ($\mathrm{V\ nm^{-1}}$)", fontsize=13.5, labelpad=7.0, color="#111111")

    for spine in ax.spines.values():
        spine.set_linewidth(0.95)
        spine.set_color("#1A1A1A")

    # Secondary top x-axis for normalized filling factor nu = n / n_m (n_m = 8.215)
    n_m = 8.215
    ax_top = ax.twiny()
    ax_top.set_xlim(-15.40 / n_m, 0.0)
    ax_top.set_xticks([-1.5, -1.0, -0.5, 0.0])
    ax_top.set_xticklabels([r"$-1.5$", r"$-1.0$", r"$-0.5$", r"$0$"])
    ax_top.tick_params(axis="x", which="major", direction="out", length=4.2, width=0.95, labelsize=12.5, pad=5.0, color="#1A1A1A")
    ax_top.set_xlabel(r"归一化参数 $\nu$ ($n/n_{\mathrm{m}}$)", fontsize=13.5, labelpad=10.0, color="#111111")
    ax_top.spines["top"].set_linewidth(0.95)
    ax_top.spines["top"].set_color("#1A1A1A")
    ax_top.spines["bottom"].set_visible(False)
    ax_top.spines["left"].set_visible(False)
    ax_top.spines["right"].set_visible(False)

    # White dashed zoom rectangle in upper region
    dash_rect = mpatches.Rectangle(
        (-10.85, 0.32),
        3.83,
        0.505,
        fill=False,
        edgecolor="#FFFFFF",
        linestyle=(0, (4.5, 2.5)),
        linewidth=1.15,
        alpha=0.92,
        zorder=5,
    )
    ax.add_patch(dash_rect)

    # Minimalist white leader lines + Chinese-localized mathematical annotations
    # Middle feature: R^{VHs}
    ax.plot([-8.47, -8.06], [0.052, 0.052], color="#FFFFFF", linewidth=1.15, zorder=6)
    ax.text(
        -8.52, 0.052, r"奇点 $R^{\mathrm{VH}}$",
        color="#FFFFFF", fontsize=11.0, ha="right", va="center", zorder=6,
    )

    # Upper ridge feature: R^{LP}
    ax.plot([-5.06, -4.74], [0.348, 0.392], color="#FFFFFF", linewidth=1.15, zorder=6)
    ax.text(
        -4.96, 0.408, r"支峰 $R^{\mathrm{LP}}$",
        color="#FFFFFF", fontsize=10.5, ha="center", va="bottom", zorder=6,
    )

    # Lower ridge feature: R^{LP}
    ax.plot([-5.15, -4.83], [-0.382, -0.432], color="#FFFFFF", linewidth=1.15, zorder=6)
    ax.text(
        -4.80, -0.448, r"支峰 $R^{\mathrm{LP}}$",
        color="#FFFFFF", fontsize=10.5, ha="left", va="top", zorder=6,
    )

    # Inset colorbar inside lower-left white triangle
    # Position in figure coordinates matching reference
    cax = fig.add_axes([0.189 + 0.050, 0.155 + 0.032, 0.019, 0.255])
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_ticks([0, 100, 200, 300, 400])
    cbar.ax.tick_params(
        axis="y", direction="in", right=True, left=False,
        labelright=True, labelleft=False, length=2.8, width=0.85,
        labelsize=11.8, pad=4.5, color="#1A1A1A",
    )
    cbar.outline.set_linewidth(0.85)
    cbar.outline.set_edgecolor("#1A1A1A")
    cax.set_title(r"电阻 $R$ ($\Omega$)", fontsize=12.0, pad=8.5, loc="center", color="#111111")

    # Panel label "g" at upper-left outside the frame
    fig.text(0.055, 0.892, "g", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
