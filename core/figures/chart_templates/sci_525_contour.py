# -*- coding: utf-8 -*-
"""d00525: 引力波参数后验角图与天区等高线 (Nature Fig. 1 1:1 pure-code replication)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(color, factor=0.72):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _lighten(color, amount=0.45):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(np.clip(rgb + (1.0 - rgb) * amount, 0.0, 1.0))


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c_early, c_full, c_ref = pal[0], pal[1], pal[2]
        if cmap_name:
            # Blend slightly with cmap endpoints when both are requested
            cm = plt.get_cmap(cmap_name)
            c_early = mcolors.to_hex(cm(0.20))
            c_full = mcolors.to_hex(cm(0.82))
        return {
            "early_line": c_early,
            "early_edge_90": _darken(c_early, 0.85),
            "early_edge_50": _darken(c_early, 0.58),
            "early_fill_90": (*mcolors.to_rgb(_lighten(c_early, 0.25)), 0.42),
            "early_fill_50": (*mcolors.to_rgb(_darken(c_early, 0.80)), 0.45),
            "full_line": c_full,
            "full_edge_90": _darken(c_full, 0.78),
            "full_edge_50": _darken(c_full, 0.58),
            "full_fill_90": (*mcolors.to_rgb(_lighten(c_full, 0.35)), 0.48),
            "full_fill_50": (*mcolors.to_rgb(c_full), 0.35),
            "ref_line": c_ref,
            "ref_edge_90": _darken(c_ref, 0.90),
            "ref_edge_50": _darken(c_ref, 0.70),
            "ref_fill_90": (*mcolors.to_rgb(_lighten(c_ref, 0.30)), 0.32),
            "ref_fill_50": (*mcolors.to_rgb(c_ref), 0.36),
            "sky_fill_90": (*mcolors.to_rgb(_lighten(c_early, 0.28)), 0.52),
            "sky_fill_50": (*mcolors.to_rgb(c_early), 0.62),
            "sky_edge_90": _darken(c_early, 0.88),
            "sky_edge_50": _darken(c_early, 0.62),
        }
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        c_early = mcolors.to_hex(cm(0.22))
        c_full = mcolors.to_hex(cm(0.78))
        c_ref = mcolors.to_hex(cm(0.50))
        return {
            "early_line": c_early,
            "early_edge_90": _darken(c_early, 0.85),
            "early_edge_50": _darken(c_early, 0.60),
            "early_fill_90": (*mcolors.to_rgb(_lighten(c_early, 0.25)), 0.45),
            "early_fill_50": (*mcolors.to_rgb(_darken(c_early, 0.80)), 0.48),
            "full_line": c_full,
            "full_edge_90": _darken(c_full, 0.80),
            "full_edge_50": _darken(c_full, 0.60),
            "full_fill_90": (*mcolors.to_rgb(_lighten(c_full, 0.35)), 0.45),
            "full_fill_50": (*mcolors.to_rgb(c_full), 0.35),
            "ref_line": c_ref,
            "ref_edge_90": _darken(c_ref, 0.90),
            "ref_edge_50": _darken(c_ref, 0.70),
            "ref_fill_90": (*mcolors.to_rgb(_lighten(c_ref, 0.30)), 0.32),
            "ref_fill_50": (*mcolors.to_rgb(c_ref), 0.36),
            "sky_fill_90": (*mcolors.to_rgb(_lighten(c_early, 0.28)), 0.55),
            "sky_fill_50": (*mcolors.to_rgb(c_early), 0.65),
            "sky_edge_90": _darken(c_early, 0.88),
            "sky_edge_50": _darken(c_early, 0.62),
        }

    # Exact reference palette (GW170817 Nature Fig. 1)
    return {
        "early_line": "#008080",
        "early_edge_90": "#007878",
        "early_edge_50": "#0D4E4D",
        "early_fill_90": (0.36, 0.80, 0.80, 0.48),
        "early_fill_50": (0.52, 0.70, 0.69, 0.66),
        "full_line": "#FF7F0E",
        "full_edge_90": "#BF7C00",
        "full_edge_50": "#963E00",
        "full_fill_90": (1.00, 0.85, 0.52, 0.72),
        "full_fill_50": (0.90, 0.71, 0.34, 0.55),
        "ref_line": "#333333",
        "ref_edge_90": "#484844",
        "ref_edge_50": "#363632",
        "ref_fill_90": (0.50, 0.54, 0.48, 0.24),
        "ref_fill_50": (0.40, 0.42, 0.39, 0.34),
        "sky_fill_90": (0.38, 0.80, 0.80, 0.52),
        "sky_fill_50": (0.24, 0.64, 0.64, 0.62),
        "sky_edge_90": "#007E7E",
        "sky_edge_50": "#0B5555",
    }


def _hpd_levels(density, fracs=(0.90, 0.50)):
    """Compute density thresholds enclosing exact credible fractions (sorted ascending)."""
    flat = np.sort(density.ravel())[::-1]
    cdf = np.cumsum(flat)
    cdf /= cdf[-1]
    levels = []
    for f in fracs:
        idx = np.searchsorted(cdf, f)
        idx = min(idx, len(flat) - 1)
        levels.append(float(flat[idx]))
    return sorted(levels)


def _generate_posteriors(seed=20240525):
    """Synthesize physically consistent GW-like posterior samples for 3 methods."""
    rng = np.random.default_rng(seed)

    # ---- 1. DINGO-BNS (10 s before merger) ----
    # Strong Mc-q correlation and classic D - cos(inc) bimodal degeneracy
    n_e = 40000
    # Mass ratio: smooth rounded peak near 0.55 with gentle declining tail up to 1.0
    is_low = rng.random(n_e) < 0.56
    q_e = np.empty(n_e)
    q_e[is_low] = 0.522 + 0.42 * rng.beta(1.35, 4.4, is_low.sum())
    q_e[~is_low] = 0.545 + 0.453 * (rng.random((~is_low).sum()) ** 0.92)
    q_e = np.clip(q_e + rng.normal(0.0, 0.008, n_e), 0.522, 0.996)

    # Chirp mass correlated with q (rising from ~1.19712 at q=0.53 to ~1.19752 at q=0.95)
    mc_mean_e = 1.19711 + 0.00060 * (q_e - 0.52) + 0.00018 * np.sin((q_e - 0.52) * 3.0)
    mc_e = mc_mean_e + rng.normal(0.0, 0.000112, n_e)
    mix_mc = rng.random(n_e) < 0.34
    mc_e[mix_mc] = 1.19741 + rng.normal(0.0, 0.000138, mix_mc.sum())
    mc_e = np.clip(mc_e, 1.19684, 1.19784)

    # Inclination: crisp bimodal peaks at ~0.55 and ~2.55 with deep waist near 1.57
    sign_e = np.where(rng.random(n_e) < 0.505, 1.0, -1.0)
    raw_cos = sign_e * rng.beta(4.3, 1.45, n_e)
    # Very thin bridge near cos=0 (inc ~ 1.57) that hugs low q
    bridge = rng.random(n_e) < 0.055
    raw_cos[bridge] = rng.normal(0.0, 0.20, bridge.sum())
    # Push bridge samples predominantly toward low q so (q, inc) has the iconic C-shaped right gap
    q_e[bridge] = 0.525 + 0.14 * rng.random(bridge.sum())
    cos_i_e = np.clip(raw_cos, -0.990, 0.990)
    inc_e = np.arccos(cos_i_e)
    inc_e = np.clip(inc_e + rng.normal(0.0, 0.035, n_e), 0.08, np.pi - 0.08)

    # Distance: classic boomerang degeneracy D ~ D0 + D1*|cos(i)|
    d_base = 25.5 + 30.0 * (np.abs(np.cos(inc_e)) ** 1.08)
    d_sig = 3.4 + 2.7 * np.abs(np.cos(inc_e))
    dist_e = d_base + rng.normal(0.0, d_sig, n_e)
    dist_e = np.clip(dist_e - 4.2 * (q_e - 0.72), 20.5, 65.5)

    # ---- 2. DINGO-BNS (full signal) ----
    n_f = 30000
    # Narrow chirp mass peaked at 1.19754
    mc_f = rng.normal(1.197538, 0.000046, n_f)
    # Mass ratio spanning ~0.68..1.0, peaked cleanly near 0.87
    q_f = 0.625 + 0.375 * rng.beta(3.0, 1.35, n_f)
    q_f = np.clip(q_f + rng.normal(0.0, 0.010, n_f), 0.655, 0.996)

    # Skewed distance peaked at ~43 Mpc, fuller belly down to ~22 Mpc, cap near 49 Mpc
    u_d = rng.beta(3.15, 1.25, n_f)
    dist_f = 18.5 + 31.2 * u_d
    # Inclination coupled along upper arm of boomerang (spanning ~1.92..3.06, peaked at ~2.58)
    inc_f = 1.62 + 1.40 * ((dist_f - 16.5) / 34.5) ** 0.86 + rng.normal(0.0, 0.078, n_f)
    inc_f = np.clip(inc_f, 1.90, np.pi - 0.07)
    mc_f = mc_f + 0.000018 * (q_f - 0.85) + rng.normal(0.0, 0.000010, n_f)
    dist_f = np.clip(dist_f + 1.6 * (q_f - 0.85), 19.5, 49.3)

    # ---- 3. LVK result (almost identical to full signal, very slightly wider tails) ----
    n_r = 30000
    mc_r = rng.normal(1.197538, 0.000050, n_r)
    q_r = 0.625 + 0.375 * rng.beta(2.9, 1.32, n_r)
    q_r = np.clip(q_r + rng.normal(0.0, 0.012, n_r), 0.650, 0.996)
    u_dr = rng.beta(3.10, 1.24, n_r)
    dist_r = 18.5 + 31.4 * u_dr
    inc_r = 1.62 + 1.41 * ((dist_r - 16.5) / 34.5) ** 0.87 + rng.normal(0.0, 0.082, n_r)
    inc_r = np.clip(inc_r, 1.88, np.pi - 0.06)
    mc_r = mc_r + 0.000016 * (q_r - 0.85) + rng.normal(0.0, 0.000012, n_r)
    dist_r = np.clip(dist_r + 1.4 * (q_r - 0.85), 19.5, 49.5)

    early = np.vstack([mc_e, q_e, dist_e, inc_e])
    full = np.vstack([mc_f, q_f, dist_f, inc_f])
    ref = np.vstack([mc_r, q_r, dist_r, inc_r])
    return early, full, ref


def _draw_2d_kde_contour(
    ax,
    x,
    y,
    xlim,
    ylim,
    fill_90,
    fill_50,
    edge_90,
    edge_50,
    lw_90=1.55,
    lw_50=1.55,
    grid_n=130,
    bw_scale=0.82,
    smooth_sigma=0.85,
    zorder=2,
):
    # Normalize axes for isotropic KDE smoothing
    xs = (x - xlim[0]) / (xlim[1] - xlim[0])
    ys = (y - ylim[0]) / (ylim[1] - ylim[0])
    # Subsample for fast crisp KDE with authentic organic texture
    if len(xs) > 9000:
        xs = xs[:9000]
        ys = ys[:9000]
    kde = gaussian_kde(np.vstack([xs, ys]))
    kde.set_bandwidth(bw_method=kde.factor * bw_scale)

    gx = np.linspace(0.0, 1.0, grid_n)
    gy = np.linspace(0.0, 1.0, grid_n)
    XX, YY = np.meshgrid(gx, gy)
    Z = kde(np.vstack([XX.ravel(), YY.ravel()])).reshape(grid_n, grid_n)
    if smooth_sigma > 0:
        Z = gaussian_filter(Z, sigma=smooth_sigma)
    # Pad edges slightly to zero so closed contours don't leak past hard limits only where natural
    Z_plot = Z.copy()
    lvl90, lvl50 = _hpd_levels(Z_plot, (0.90, 0.50))
    zmax = float(Z_plot.max()) * 1.05

    X_real = xlim[0] + XX * (xlim[1] - xlim[0])
    Y_real = ylim[0] + YY * (ylim[1] - ylim[0])

    ax.contourf(
        X_real,
        Y_real,
        Z_plot,
        levels=[lvl90, lvl50],
        colors=[fill_90],
        zorder=zorder,
    )
    ax.contourf(
        X_real,
        Y_real,
        Z_plot,
        levels=[lvl50, zmax],
        colors=[fill_50],
        zorder=zorder + 0.1,
    )
    ax.contour(
        X_real,
        Y_real,
        Z_plot,
        levels=[lvl90],
        colors=[edge_90],
        linewidths=[lw_90],
        zorder=zorder + 0.3,
    )
    ax.contour(
        X_real,
        Y_real,
        Z_plot,
        levels=[lvl50],
        colors=[edge_50],
        linewidths=[lw_50],
        zorder=zorder + 0.35,
    )


def _draw_1d_kde(ax, data, xlim, color, lw=1.7, bw_scale=0.80, zorder=3, n_pts=280):
    kde = gaussian_kde(data)
    kde.set_bandwidth(bw_method=kde.factor * bw_scale)
    xs = np.linspace(xlim[0], xlim[1], n_pts)
    ys = kde(xs)
    ax.plot(xs, ys, color=color, lw=lw, zorder=zorder, solid_capstyle="round")
    return float(ys.max())


def _build_mollweide_sky_map(fig, rect, colors):
    """Draw the Mollweide sky localization oval with two GW antipodal contour patches."""
    ax = fig.add_axes(rect, projection="mollweide")
    ax.set_facecolor("#FFFFFF")

    # Standard 30-degree longitude and latitude graticule
    lon_ticks = np.deg2rad(np.arange(-150, 180, 30))
    lat_ticks = np.deg2rad(np.arange(-60, 90, 30))
    ax.set_xticks(lon_ticks)
    ax.set_yticks(lat_ticks)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.grid(True, color="#9E9E9E", linewidth=0.95, linestyle="-", zorder=1)
    for spine in ax.spines.values():
        spine.set_edgecolor("#111111")
        spine.set_linewidth(0.95)
        spine.set_zorder(8)

    # Evaluate smooth 2D sky probability density on a (lon, lat) grid
    lon_g = np.linspace(-np.pi, np.pi, 360)
    lat_g = np.linspace(-np.pi / 2, np.pi / 2, 180)
    LON, LAT = np.meshgrid(lon_g, lat_g)

    def _curved_ridge(lon_deg_pts, lat_deg_pts, sig_lon_deg, sig_lat_deg, weights):
        """Build smooth curved arc density along polyline control points."""
        dens = np.zeros_like(LON)
        l_pts = np.deg2rad(lon_deg_pts)
        b_pts = np.deg2rad(lat_deg_pts)
        sl = np.deg2rad(sig_lon_deg)
        sb = np.deg2rad(sig_lat_deg)
        for lo, la, s1, s2, w in zip(l_pts, b_pts, sl, sb, weights):
            dlon = (LON - lo + np.pi) % (2 * np.pi) - np.pi
            dlat = LAT - la
            dens += w * np.exp(-0.5 * ((dlon * np.cos(la) / s1) ** 2 + (dlat / s2) ** 2))
        return dens

    # Patch 1: lower-left curved elongated band around (-22, +6) -> (-52, -52)
    p1_lon = [-22, -28, -32, -37, -42, -48, -53]
    p1_lat = [6, -3, -12, -22, -33, -43, -51]
    p1_sl = [7.6, 8.2, 7.2, 6.6, 6.2, 5.8, 5.0]
    p1_sb = [5.2, 6.2, 6.2, 6.2, 5.8, 5.4, 4.6]
    p1_w = [0.68, 0.95, 1.10, 1.14, 1.04, 0.88, 0.58]
    Z1 = _curved_ridge(p1_lon, p1_lat, p1_sl, p1_sb, p1_w)

    # Patch 2: upper-right antipodal crescent arc hugging top-right rim (+48, +58) -> (+150, +3)
    p2_lon = [48, 65, 83, 102, 118, 132, 143, 150]
    p2_lat = [58, 55, 50, 43, 35, 25, 14, 3]
    p2_sl = [9.5, 10.2, 10.0, 9.5, 8.8, 7.8, 6.6, 5.2]
    p2_sb = [3.6, 4.0, 4.2, 4.4, 4.5, 4.4, 4.2, 3.6]
    p2_w = [0.58, 0.88, 1.08, 1.15, 1.10, 0.96, 0.78, 0.50]
    Z2 = _curved_ridge(p2_lon, p2_lat, p2_sl, p2_sb, p2_w)

    # Slight organic variation along contours matching MCMC posterior roughness
    rng_sky = np.random.default_rng(77)
    noise = gaussian_filter(rng_sky.normal(0.0, 0.14, Z1.shape), sigma=(3.0, 3.5))
    Z = (Z1 + 0.98 * Z2) * (1.0 + noise)
    Z = np.clip(Z, 0.0, None)
    # Weight by cos(lat) for spherical HPD credibility area
    area_Z = Z * np.maximum(np.cos(LAT), 0.02)
    flat = np.sort(Z.ravel())[::-1]
    weights_sorted = area_Z.ravel()[np.argsort(Z.ravel())[::-1]]
    cdf = np.cumsum(weights_sorted) / weights_sorted.sum()
    lvl90 = float(flat[min(np.searchsorted(cdf, 0.90), len(flat) - 1)])
    lvl50 = float(flat[min(np.searchsorted(cdf, 0.50), len(flat) - 1)])
    zmax = float(Z.max()) * 1.05

    ax.contourf(
        LON,
        LAT,
        Z,
        levels=[lvl90, lvl50],
        colors=[colors["sky_fill_90"]],
        zorder=2,
    )
    ax.contourf(
        LON,
        LAT,
        Z,
        levels=[lvl50, zmax],
        colors=[colors["sky_fill_50"]],
        zorder=2.5,
    )
    ax.contour(
        LON,
        LAT,
        Z,
        levels=[lvl90],
        colors=[colors["sky_edge_90"]],
        linewidths=[1.25],
        zorder=3.2,
    )
    ax.contour(
        LON,
        LAT,
        Z,
        levels=[lvl50],
        colors=[colors["sky_edge_50"]],
        linewidths=[1.25],
        zorder=3.5,
    )

    # True source position crosshair '+'
    ax.plot(
        np.deg2rad(-24.0),
        np.deg2rad(-14.0),
        marker="+",
        color="#000000",
        markersize=13.5,
        markeredgewidth=2.3,
        linestyle="None",
        zorder=9,
    )


def build_figure(out_png: Path):
    colors = _resolve_colors()
    early, full, ref = _generate_posteriors(seed=20240525)

    # Limits tuned 1:1 to reference image tick geometry
    limits = [
        (1.19670, 1.19790),  # Chirp mass (M_sun)
        (0.515, 1.000),      # Mass ratio
        (12.0, 72.0),        # Distance (Mpc)
        (0.02, np.pi - 0.02),  # Inclination (rad)
    ]
    labels = [
        r"啁啾质量 ($M_\odot$)",
        "质量比",
        "距离 (Mpc)",
        "倾角",
    ]
    ticks = [
        [1.1968, 1.1972, 1.1976],
        [0.60, 0.75, 0.90],
        [20, 40, 60],
        [0.8, 1.6, 2.4],
    ]
    tick_fmts = [
        ["1.1968", "1.1972", "1.1976"],
        ["0.60", "0.75", "0.90"],
        ["20", "40", "60"],
        ["0.8", "1.6", "2.4"],
    ]

    # Exact square 4x4 grid with reference aspect ratio 1056/1074 = 0.983
    fig = plt.figure(figsize=(8.0, 8.136), facecolor="#FFFFFF")
    left, right = 0.112, 0.988
    bottom, top = 0.132, 0.992
    gs = fig.add_gridspec(
        4,
        4,
        left=left,
        right=right,
        bottom=bottom,
        top=top,
        wspace=0.0,
        hspace=0.0,
    )

    axes = np.empty((4, 4), dtype=object)
    for r in range(4):
        for c in range(4):
            if c > r:
                axes[r, c] = None
                continue
            ax = fig.add_subplot(gs[r, c])
            axes[r, c] = ax
            ax.set_facecolor("#FFFFFF")
            for spine in ax.spines.values():
                spine.set_edgecolor("#111111")
                spine.set_linewidth(0.85)
                spine.set_zorder(10)

            ax.set_xlim(limits[c])
            ax.set_xticks(ticks[c])
            if r == 3:
                ax.set_xticklabels(tick_fmts[c], fontsize=11.2, color="#111111")
                if c == 0:
                    for lbl in ax.get_xticklabels():
                        lbl.set_rotation(45)
                        lbl.set_ha("right")
                        lbl.set_rotation_mode("anchor")
                ax.set_xlabel(labels[c], fontsize=12.4, color="#111111", labelpad=8)
            else:
                ax.set_xticklabels([])

            if r == c:
                # 1D marginal posterior
                m_e = _draw_1d_kde(
                    ax, early[r], limits[r], colors["early_line"], lw=1.65, bw_scale=0.88, zorder=3
                )
                m_r = _draw_1d_kde(
                    ax, ref[r], limits[r], colors["ref_line"], lw=1.60, bw_scale=0.78, zorder=4
                )
                m_f = _draw_1d_kde(
                    ax, full[r], limits[r], colors["full_line"], lw=1.65, bw_scale=0.76, zorder=5
                )
                ymax = max(m_e, m_r, m_f) * 1.12
                ax.set_ylim(0.0, ymax)
                ax.set_yticks([])
                ax.tick_params(axis="x", direction="out", length=5.0, width=0.85, top=False, bottom=(r == 3))
            else:
                # 2D joint posterior contours
                ax.set_ylim(limits[r])
                ax.set_yticks(ticks[r])
                if c == 0:
                    ax.set_yticklabels(tick_fmts[r], fontsize=11.2, color="#111111")
                    ax.set_ylabel(labels[r], fontsize=12.4, color="#111111", labelpad=8)
                else:
                    ax.set_yticklabels([])
                ax.tick_params(
                    axis="both",
                    direction="out",
                    length=5.0,
                    width=0.85,
                    top=False,
                    right=False,
                    left=(c == 0),
                    bottom=(r == 3),
                )

                # Layer 1: DINGO-BNS (10 s before merger)
                _draw_2d_kde_contour(
                    ax,
                    early[c],
                    early[r],
                    limits[c],
                    limits[r],
                    fill_90=colors["early_fill_90"],
                    fill_50=colors["early_fill_50"],
                    edge_90=colors["early_edge_90"],
                    edge_50=colors["early_edge_50"],
                    lw_90=1.55,
                    lw_50=1.50,
                    bw_scale=0.88,
                    smooth_sigma=0.95,
                    zorder=2,
                )
                # Layer 2: DINGO-BNS (full signal)
                _draw_2d_kde_contour(
                    ax,
                    full[c],
                    full[r],
                    limits[c],
                    limits[r],
                    fill_90=colors["full_fill_90"],
                    fill_50=colors["full_fill_50"],
                    edge_90=colors["full_edge_90"],
                    edge_50=colors["full_edge_50"],
                    lw_90=1.70,
                    lw_50=1.60,
                    bw_scale=0.80,
                    smooth_sigma=0.75,
                    zorder=4,
                )
                # Layer 3: LVK benchmark result
                _draw_2d_kde_contour(
                    ax,
                    ref[c],
                    ref[r],
                    limits[c],
                    limits[r],
                    fill_90=colors["ref_fill_90"],
                    fill_50=colors["ref_fill_50"],
                    edge_90=colors["ref_edge_90"],
                    edge_50=colors["ref_edge_50"],
                    lw_90=1.35,
                    lw_50=1.35,
                    bw_scale=0.80,
                    smooth_sigma=0.75,
                    zorder=6,
                )

    # Align x-label vertical baseline slightly for clean bottom row alignment
    axes[3, 0].xaxis.set_label_coords(0.5, -0.34)
    for c in (1, 2, 3):
        axes[3, c].xaxis.set_label_coords(0.5, -0.24)
    for r in (1, 2, 3):
        axes[r, 0].yaxis.set_label_coords(-0.34, 0.5)

    # Upper-right Mollweide sky localization map (exact 2:1 aspect ratio)
    # Row 1 spans y = [bottom + 0.25*(top-bottom), bottom + 0.50*(top-bottom)] -> wait: row 1 from top is [top - 2*h, top - h]
    panel_h = (top - bottom) / 4.0
    panel_w = (right - left) / 4.0
    moll_w = panel_w * 1.94
    moll_h = moll_w * 0.5 * (8.0 / 8.136)
    moll_left = left + panel_w * 2.06
    moll_bottom = top - 2.0 * panel_h + (panel_h - moll_h) * 0.5
    _build_mollweide_sky_map(fig, [moll_left, moll_bottom, moll_w, moll_h], colors)

    # Top legend box matching reference placement and proportions
    legend_handles = [
        Line2D([0], [0], color=colors["early_line"], lw=1.9, label="DINGO-BNS（并合前 10 s）"),
        Line2D([0], [0], color=colors["full_line"], lw=1.9, label="DINGO-BNS（完整信号）"),
        Line2D([0], [0], color=colors["ref_line"], lw=1.9, label=r"LVK 基准结果$^5$"),
    ]
    leg = fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.662, 0.992),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#555555",
        fancybox=False,
        framealpha=1.0,
        borderpad=0.58,
        labelspacing=0.48,
        handlelength=1.45,
        handletextpad=0.75,
        fontsize=12.3,
    )
    leg.get_frame().set_linewidth(0.85)
    leg.set_zorder(20)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
