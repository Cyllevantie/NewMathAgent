# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Wedge
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.special import erf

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


def _hex_to_rgb(c):
    if isinstance(c, str) and c.startswith("#") and len(c) in (7, 9):
        h = c[1:7]
        return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return matplotlib.colors.to_rgb(c)


def _blend_rgb(c1, c2, t):
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _build_colormaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        base = plt.get_cmap(env_cmap)
        cmap_a = base
        cmap_div = base
        cmap_d = base.copy()
        cmap_d.set_over(base(0.99))
        cmap_d.set_under(base(0.01))
        return cmap_a, cmap_div, cmap_d

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c0, c1, c2, c3 = pal[0], pal[1], pal[2], pal[3]
        cmap_a = LinearSegmentedColormap.from_list(
            "pal_a", [c3, _blend_rgb(c3, c1, 0.5), c1, _blend_rgb(c1, c0, 0.5), c0]
        )
        cmap_div = LinearSegmentedColormap.from_list(
            "pal_div", [c2, _blend_rgb(c2, "#F6F6F6", 0.55), "#F6F6F6", _blend_rgb("#F6F6F6", c0, 0.55), c0]
        )
        cmap_d = LinearSegmentedColormap.from_list(
            "pal_d", [c0, c1, "#F4F1C8", c3, c2]
        )
        cmap_d.set_over(_blend_rgb(c2, "#111111", 0.25))
        cmap_d.set_under(_blend_rgb(c0, "#111111", 0.25))
        return cmap_a, cmap_div, cmap_d

    # Exact default Nature colormaps
    cmap_a = LinearSegmentedColormap.from_list(
        "nat_a",
        [
            (0.00, "#FAF76E"),
            (0.16, "#E3EA66"),
            (0.36, "#A4D273"),
            (0.56, "#5DBA80"),
            (0.76, "#1B9C73"),
            (1.00, "#007E5C"),
        ],
    )
    cmap_div = LinearSegmentedColormap.from_list(
        "nat_div",
        [
            (0.00, "#67000D"),
            (0.12, "#9E1418"),
            (0.28, "#D45E4A"),
            (0.42, "#F3C2AE"),
            (0.50, "#F6F6F6"),
            (0.58, "#C6DEEE"),
            (0.72, "#599FCF"),
            (0.88, "#104E8B"),
            (1.00, "#053061"),
        ],
    )
    cmap_d = LinearSegmentedColormap.from_list(
        "nat_d",
        [
            (0.00, "#1A2C7E"),
            (0.13, "#2754A6"),
            (0.27, "#54A7CE"),
            (0.41, "#9FD5C0"),
            (0.54, "#D7DF7E"),
            (0.65, "#EFCF59"),
            (0.78, "#E57A39"),
            (0.90, "#BA3420"),
            (1.00, "#7C1F17"),
        ],
    )
    cmap_d.set_over("#731B14")
    cmap_d.set_under("#16256E")
    return cmap_a, cmap_div, cmap_d


def _gauss2d(r, phi, r0, phi0, sr, sp):
    return np.exp(-0.5 * (((r - r0) / sr) ** 2 + ((phi - phi0) / sp) ** 2))


def _build_top_fields(n=360):
    """Build physically consistent quadrant fields for panels a, b, c."""
    x = np.linspace(0.0, 1.0, n)
    y = np.linspace(0.0, 1.0, n)
    X, Y = np.meshgrid(x, y)
    R = np.hypot(X, Y)
    Phi = np.arctan2(Y, X)          # 0 at equator (bottom), pi/2 at pole (top)
    Theta = 0.5 * np.pi - Phi       # colatitude: 0 at pole (top), pi/2 at equator (bottom)
    sin_p = np.sin(Phi)
    sin_t = np.sin(Theta)

    # Panel a: Angular rate field Omega(r, phi) in nHz
    omega_core = 434.0
    # Smooth equatorial-to-polar differential rotation (keeps mid-high lat yellow-green, not clipped yellow)
    omega_env = 456.0 - 48.0 * (sin_p ** 2) - 66.0 * (sin_p ** 4)
    # Focused polar minimum dip creating the tight yellow U-shaped loops right at top (y ~ 0.88..1.0)
    polar_dip = -42.0 * _gauss2d(R, Phi, 0.96, 1.50, 0.11, 0.14)
    polar_dip += -18.0 * _gauss2d(R, Phi, 0.87, 1.38, 0.10, 0.15)
    omega_env = omega_env + polar_dip

    # Transition layer (tachocline) slightly shallower at high latitude, smooth width so contours fan out
    r_tac = 0.684 + 0.018 * (sin_p ** 2)
    w_tac = 0.036 + 0.014 * (1.0 - sin_p ** 2)
    f_tac = 0.5 * (1.0 + erf((R - r_tac) / w_tac))

    omega = omega_core + f_tac * (omega_env - omega_core)

    # Equatorial local maximum ridge (~460 nHz near r=0.90, phi=0.08)
    omega += 8.0 * _gauss2d(R, Phi, 0.90, 0.08, 0.06, 0.24)
    omega += 5.0 * _gauss2d(R, Phi, 0.78, 0.22, 0.08, 0.28)

    # Near-surface shear layer (slight drop near r=1.0, strong negative dOmega/dr)
    nssl_profile = np.exp(-((np.maximum(1.0 - R, 0.0)) / 0.032) ** 1.55)
    nssl_lat = 1.0 - 0.85 * (sin_p ** 6)
    omega -= 17.5 * nssl_profile * nssl_lat * f_tac

    # Subtle realistic wavy undulations (inversion ripples) matching Nature Fig.1a contours
    ripple = (
        5.0 * np.sin(13.0 * Phi + 7.5 * R) * np.exp(-((R - 0.83) / 0.14) ** 2)
        + 3.6 * np.cos(19.0 * Phi - 11.0 * R) * np.exp(-((R - 0.79) / 0.13) ** 2)
        + 2.8 * np.sin(25.0 * R + 5.5 * Phi) * np.exp(-((R - 0.86) / 0.11) ** 2)
        + 3.2 * _gauss2d(R, Phi, 0.86, 0.74, 0.055, 0.13)
        - 3.8 * _gauss2d(R, Phi, 0.78, 0.86, 0.06, 0.14)
        - 3.4 * _gauss2d(R, Phi, 0.85, 1.15, 0.055, 0.13)
        + 3.6 * _gauss2d(R, Phi, 0.81, 0.45, 0.06, 0.14)
    )
    omega += ripple * f_tac
    omega = gaussian_filter(omega, sigma=1.1)

    # Panel b: Latitudinal shear sin(theta) * dOmega/dtheta
    # Compute analytical/finite-diff style smoothly in polar coordinates for crisp look
    dr = 1.0 / (n - 1)
    dphi = (0.5 * np.pi) / (n - 1)
    r_1d = np.linspace(0.55, 1.02, 260)
    p_1d = np.linspace(0.0, 0.5 * np.pi, 260)
    Rp, Pp = np.meshgrid(r_1d, p_1d, indexing="ij")
    Thp = 0.5 * np.pi - Pp
    # Base smooth Omega on polar grid for clean gradients
    om_p_env = (
        456.0
        - 58.0 * (np.sin(Pp) ** 2)
        - 82.0 * (np.sin(Pp) ** 4)
        - 22.0 * _gauss2d(Rp, Pp, 0.94, 1.46, 0.14, 0.19)
    )
    r_t_p = 0.692 + 0.015 * (np.sin(Pp) ** 2)
    w_t_p = 0.026 + 0.012 * (1.0 - np.sin(Pp) ** 2)
    ft_p = 0.5 * (1.0 + erf((Rp - r_t_p) / w_t_p))
    om_p = 432.0 + ft_p * (om_p_env - 432.0)

    # Latitudinal shear on Cartesian grid directly via smooth physics + realistic features
    b_base = (
        ft_p
        * np.sin(Thp)
        * (2.0 * 58.0 * np.sin(Pp) * np.cos(Pp) + 4.0 * 82.0 * (np.sin(Pp) ** 3) * np.cos(Pp))
    )
    # Enhance mid-latitude dark blue core matching Nature Fig.1b
    b_field_p = 0.56 * b_base
    b_field_p += 46.0 * _gauss2d(Rp, Pp, 0.84, 0.84, 0.12, 0.25)
    b_field_p += 34.0 * _gauss2d(Rp, Pp, 0.90, 0.56, 0.09, 0.23)
    b_field_p += 24.0 * _gauss2d(Rp, Pp, 0.82, 1.22, 0.08, 0.19)
    # Soft inner peach negative band along r=0.60..0.68
    b_field_p -= 13.0 * np.exp(-((Rp - 0.635) / 0.032) ** 2) * (0.45 + 0.55 * np.sin(1.8 * Pp + 0.2))
    # Subtle near-equator orange-red smudge at r=0.96, phi=0.05
    b_field_p -= 22.0 * _gauss2d(Rp, Pp, 0.965, 0.05, 0.035, 0.08)
    # Gentle streaky modulation fading to white at theta=0
    b_field_p += 14.0 * np.sin(26.0 * Pp + 12.0 * Rp) * np.exp(-((Rp - 0.86) / 0.10) ** 2) * (np.sin(Thp) ** 0.7)
    b_field_p += 10.0 * np.cos(18.0 * Pp - 16.0 * Rp) * np.exp(-((Rp - 0.78) / 0.08) ** 2) * (np.sin(Thp) ** 0.8)
    b_field_p *= np.clip(np.sin(Thp) / 0.24, 0.0, 1.0) ** 0.7
    b_field_p = gaussian_filter(b_field_p, sigma=(1.4, 2.1))

    # Panel c: Radial shear r * sin(theta) * dOmega/dr
    # Core-to-envelope transition derivative
    d_ft_dr = (2.0 / (np.sqrt(np.pi) * w_t_p)) * np.exp(-((Rp - r_t_p) / w_t_p) ** 2)
    c_tac = Rp * np.sin(Thp) * d_ft_dr * (om_p_env - 432.0) * 0.36
    # Accentuate high-latitude red tachocline band (r~0.70, phi~1.08)
    c_tac -= 235.0 * _gauss2d(Rp, Pp, 0.705, 1.08, 0.030, 0.23)
    # Accentuate low-latitude blue tachocline band (r~0.68, phi~0.22)
    c_tac += 175.0 * _gauss2d(Rp, Pp, 0.680, 0.22, 0.025, 0.25)
    # Near-surface shear layer: crisp dark red outer rim from phi=0 to phi=1.34
    c_nssl = -515.0 * np.exp(-((np.maximum(1.0 - Rp, 0.0)) / 0.020) ** 1.45) * (0.96 - 0.48 * (np.sin(Pp) ** 3))
    c_nssl *= np.clip(1.0 - np.exp(-((1.44 - Pp) / 0.13) ** 2), 0.0, 1.0)
    # Delicate thin dark blue polar cap right on the outer edge (r=0.985..1.00, phi=1.36..1.52)
    c_nssl += 420.0 * _gauss2d(Rp, Pp, 0.996, 1.40, 0.011, 0.075)
    # Concentric alternating shear ripples in the convection zone (r=0.75..0.95)
    c_rip = (
        85.0 * np.sin(54.0 * (Rp - 0.72) + 1.2 * Pp) * np.exp(-((Rp - 0.86) / 0.10) ** 2)
        - 60.0 * np.cos(80.0 * (Rp - 0.74) - 2.0 * Pp) * np.exp(-((Rp - 0.89) / 0.08) ** 2)
    ) * (np.sin(Thp) ** 0.7)
    # Soft pale red halo inside r=0.63..0.67 at high latitude
    c_inner = -50.0 * np.exp(-((Rp - 0.645) / 0.025) ** 2) * (np.sin(Pp) ** 1.4) * np.sin(Thp)

    c_field_p = c_tac + c_nssl + c_rip + c_inner
    c_field_p = gaussian_filter(c_field_p, sigma=(1.2, 2.0))

    # Map polar fields back to Cartesian (X, Y) via bilinear interpolation
    from scipy.ndimage import map_coordinates
    ri = (R - r_1d[0]) / (r_1d[-1] - r_1d[0]) * (len(r_1d) - 1)
    pi = (Phi - p_1d[0]) / (p_1d[-1] - p_1d[0]) * (len(p_1d) - 1)
    coords = np.vstack([ri.ravel(), pi.ravel()])
    B = map_coordinates(b_field_p, coords, order=1, mode="nearest").reshape(n, n)
    C = map_coordinates(c_field_p, coords, order=1, mode="nearest").reshape(n, n)

    # Mask smoothly outside [0.60, 1.00] for contours (keep unmasked copy for smooth clip)
    mask_in = (R >= 0.60) & (R <= 1.00)
    return X, Y, R, omega, B, C, mask_in


def _build_d_field(stage_idx, n=320):
    """Build smooth evolving residual oscillation field for panel d (stages 0..3)."""
    x = np.linspace(0.0, 1.0, n)
    y = np.linspace(0.0, 1.0, n)
    X, Y = np.meshgrid(x, y)
    R = np.hypot(X, Y)
    Phi = np.arctan2(Y, X)

    s = stage_idx  # 0: +1yr, 1: +2yr, 2: +3yr, 3: +4yr
    f_amp = 0.72 + 0.34 * s

    # Base soft green-yellow interior texture
    Z = (
        0.04 * np.sin(8.5 * Phi + 7.5 * R + 0.35 * s)
        + 0.09 * np.cos(14.0 * Phi - 5.0 * R + 0.2 * s)
        - 0.14 * _gauss2d(R, Phi, 0.36, 0.85, 0.22, 0.38)
        - 0.12 * _gauss2d(R, Phi, 0.48, 0.22, 0.20, 0.28)
        + 0.18 * _gauss2d(R, Phi, 0.52, 0.58, 0.19, 0.28)
        + 0.10 * _gauss2d(R, Phi, 0.18, 0.45, 0.18, 0.45)
    )

    # Main high-latitude warm positive band migrating & amplifying across stages
    r_pos = 0.82 - 0.028 * s
    p_pos = 1.08 + 0.012 * s
    sr_pos = 0.13 + 0.032 * s
    sp_pos = 0.21 + 0.042 * s
    pos_amp = [0.46, 1.12, 1.56, 1.98][s]
    Z += pos_amp * _gauss2d(R, Phi, r_pos, p_pos, sr_pos, sp_pos)

    # Oblique extension arching down toward mid-latitude outer edge (r=0.90, phi=0.74)
    Z += [0.42, 0.72, 0.90, 1.06][s] * _gauss2d(R, Phi, 0.89 - 0.012 * s, 0.78 - 0.022 * s, 0.10, 0.18)
    # Inner arm extending softly to r=0.55..0.68
    Z += [0.18, 0.42, 0.62, 0.82][s] * _gauss2d(R, Phi, 0.63 - 0.018 * s, 1.14, 0.10, 0.20)
    # Secondary positive shoulder along r=0.78, phi=0.52
    Z += [0.18, 0.38, 0.56, 0.72][s] * _gauss2d(R, Phi, 0.79, 0.52 - 0.025 * s, 0.10, 0.15)

    # Lower equatorial red/maroon migrating spot (near r=0.94, phi=0.24..0.14)
    p_low = 0.26 - 0.035 * s
    r_low = 0.948 - 0.004 * s
    Z += [0.62, 1.02, 1.34, 1.62][s] * _gauss2d(R, Phi, r_low, p_low, 0.062, 0.088)
    # Subtle warm streak tail behind lower spot
    Z += [0.18, 0.28, 0.36, 0.42][s] * _gauss2d(R, Phi, 0.84, p_low + 0.05, 0.085, 0.10)

    # Polar deep-blue/navy thin crescent cap hugging the very top outer edge (r=0.92..1.0, phi=1.38..1.55)
    Z -= [1.18, 1.48, 1.72, 1.96][s] * _gauss2d(R, Phi, 0.96, 1.46, 0.058, 0.145)
    Z -= [0.45, 0.68, 0.86, 1.02][s] * _gauss2d(R, Phi, 0.87, 1.42, 0.062, 0.13)

    # Mid-latitude deep-blue/navy pocket hugging outer arc just above lower red spot
    p_mid_neg = 0.48 - 0.042 * s
    r_mid_neg = 0.94 - 0.015 * s
    Z -= [0.68, 1.15, 1.54, 1.88][s] * _gauss2d(R, Phi, r_mid_neg, p_mid_neg, 0.072, 0.11)
    # Aqua-cyan halo extending inward from the mid-lat blue trough
    Z -= [0.28, 0.44, 0.56, 0.66][s] * _gauss2d(R, Phi, 0.78 - 0.02 * s, p_mid_neg + 0.04, 0.11, 0.17)

    # Extra small negative dip near bottom-right corner (r=0.95, phi=0.05) in early stages
    Z -= [0.72, 0.52, 0.32, 0.18][s] * _gauss2d(R, Phi, 0.97, 0.04, 0.065, 0.075)

    # Subtle cyan band near middle radius (r=0.62, phi=0.18..0.45)
    Z -= 0.28 * f_amp * _gauss2d(R, Phi, 0.62, 0.28 - 0.02 * s, 0.10, 0.18)

    # Organic gentle low-pass perturbations mimicking helioseismic inversion noise
    rng = np.random.default_rng(2026 + stage_idx * 17)
    noise = gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=8.0)
    noise /= (np.std(noise) + 1e-8)
    Z += (0.065 + 0.015 * s) * noise * np.clip(R / 0.35, 0.25, 1.0)
    Z = gaussian_filter(Z, sigma=1.8)

    return X, Y, R, Z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_a, cmap_div, cmap_d = _build_colormaps()

    # Exact aspect ratio of reference image: 2129 x 1560 (AR = 1.36474)
    fig_w, fig_h = 10.645, 7.800
    fig_ar = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-figure anchor to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0)

    # ── Top Row: Panels a, b, c ──────────────────────────────────────────────
    X, Y, R, omega, B, C, mask_in = _build_top_fields(n=360)

    top_h = 0.386
    top_w = top_h / fig_ar  # exact square axes in physical units
    top_y = 0.568
    top_xs = [0.056, 0.385, 0.714]
    panel_letters = ["a", "b", "c"]
    ylabels = [
        r"角频率 $\Omega$",
        r"$\sin(\theta)\partial_\theta\Omega$",
        r"$r\sin(\theta)\partial_r\Omega$",
    ]
    fields = [omega, B, C]
    cmaps = [cmap_a, cmap_div, cmap_div]
    norms = [
        Normalize(vmin=290.0, vmax=470.0),
        Normalize(vmin=-100.0, vmax=100.0),
        Normalize(vmin=-500.0, vmax=500.0),
    ]
    cbar_ticks = [
        [300, 350, 400, 450],
        [-100, -50, 0, 50, 100],
        [-500, 0, 500],
    ]
    ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    tick_labels = ["0", "0.2", "0.4", "0.6", "0.8", "1.0"]

    for i in range(3):
        ax = fig.add_axes([top_xs[i], top_y, top_w, top_h])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_aspect("equal", adjustable="box")

        # Plot smooth field clipped precisely to quadrant annulus [0.60, 1.00]
        im = ax.imshow(
            fields[i],
            origin="lower",
            extent=[0.0, 1.0, 0.0, 1.0],
            cmap=cmaps[i],
            norm=norms[i],
            interpolation="bilinear",
            zorder=1,
        )
        annulus = Wedge(
            (0.0, 0.0),
            r=1.0,
            theta1=0.0,
            theta2=90.0,
            width=0.40,
            facecolor="none",
            edgecolor="none",
            transform=ax.transData,
        )
        ax.add_patch(annulus)
        im.set_clip_path(annulus)

        # Panel a black contour lines
        if i == 0:
            z_contour = np.where(mask_in, fields[i], np.nan)
            levels_a = np.linspace(300.0, 460.0, 17)
            cs = ax.contour(
                X,
                Y,
                z_contour,
                levels=levels_a,
                colors="#0F1412",
                linewidths=1.05,
                linestyles="solid",
                zorder=2,
            )
            # Clip contours cleanly to annulus edge as well
            cs.set_clip_path(annulus)

        # Spines and ticks
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_color("#1A1A1A")
        ax.set_xticks(ticks)
        ax.set_xticklabels(tick_labels, fontsize=9.0, color="#1A1A1A")
        ax.set_yticks(ticks)
        ax.set_yticklabels(tick_labels, fontsize=9.0, color="#1A1A1A")
        ax.tick_params(direction="out", length=3.2, width=0.8, pad=3.0)

        ax.set_xlabel(r"归一化半径 $r/R_0$", fontsize=9.8, labelpad=4.5, color="#111111")
        ax.set_ylabel(ylabels[i], fontsize=9.8, labelpad=5.0 if i == 0 else 4.0, color="#111111")

        # Panel letter positioned above top-left corner
        fig.text(
            top_xs[i] - 0.044,
            top_y + top_h + 0.016,
            panel_letters[i],
            fontsize=11.5,
            fontweight="bold",
            color="#111111",
            ha="left",
            va="bottom",
        )

        # Slim vertical colorbar tucked inside the white inner hole (r < 0.6)
        cb_x = top_xs[i] + 0.045 * top_w
        cb_y = top_y + 0.088 * top_h
        cb_w = 0.046 * top_w
        cb_h = 0.365 * top_h
        cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
        cb = fig.colorbar(im, cax=cax, orientation="vertical")
        cb.set_ticks(cbar_ticks[i])
        cb.ax.tick_params(labelsize=8.8, length=2.4, width=0.75, pad=3.0, color="#111111")
        cb.outline.set_linewidth(0.8)
        cb.outline.set_edgecolor("#1A1A1A")
        cax.set_title("nHz", fontsize=9.2, pad=5.0, loc="left", color="#111111")

    # ── Bottom Row: Panel d (4 overlapping quadrant heatmaps) ────────────────
    d_y0 = 0.042
    d_h = 0.464
    d_w = d_h / fig_ar  # exact square radius in figure coords (0.340)
    d_dx = 0.177
    d_x0 = 0.054

    fig.text(
        0.012,
        d_y0 + d_h + 0.004,
        "d",
        fontsize=11.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="bottom",
    )

    stage_labels = [
        "基准+1年 − 基准",
        "基准+2年 − 基准",
        "基准+3年 − 基准",
        "基准+4年 − 基准",
    ]
    norm_d = Normalize(vmin=-1.0, vmax=1.0, clip=False)
    pos_levels = [1.05, 1.35, 1.65, 1.95, 2.25]
    neg_levels = [-2.15, -1.85, -1.55, -1.25, -1.02]

    # Precompute dotted polar grid points (r=0.70 arc + 30°, 60° rays)
    arc_phi = np.linspace(0.0, 0.5 * np.pi, 42)
    arc_x = 0.70 * np.cos(arc_phi)
    arc_y = 0.70 * np.sin(arc_phi)
    ray_r = np.linspace(0.03, 0.99, 28)
    ray1_x = ray_r * np.cos(np.deg2rad(30.0))
    ray1_y = ray_r * np.sin(np.deg2rad(30.0))
    ray2_x = ray_r * np.cos(np.deg2rad(60.0))
    ray2_y = ray_r * np.sin(np.deg2rad(60.0))

    # Draw from back (stage 3) to front (stage 0) so leftmost quadrant overlaps rightward!
    for s in range(3, -1, -1):
        xs = d_x0 + s * d_dx
        ax_d = fig.add_axes([xs, d_y0, d_w, d_h], facecolor="none")
        ax_d.set_xlim(-0.01, 1.03)
        ax_d.set_ylim(-0.01, 1.03)
        ax_d.set_aspect("equal", adjustable="box")
        ax_d.axis("off")

        Xd, Yd, Rd, Zd = _build_d_field(s, n=300)

        # Crisp white halo arc behind front quadrants to create clean shingled separation
        if s < 3:
            halo_phi = np.linspace(0.0, 0.5 * np.pi, 200)
            ax_d.plot(
                1.007 * np.cos(halo_phi),
                1.007 * np.sin(halo_phi),
                color="#FFFFFF",
                linewidth=4.6,
                solid_capstyle="butt",
                zorder=1,
            )

        im_d = ax_d.imshow(
            Zd,
            origin="lower",
            extent=[0.0, 1.0, 0.0, 1.0],
            cmap=cmap_d,
            norm=norm_d,
            interpolation="bilinear",
            zorder=2,
        )
        wedge_d = Wedge(
            (0.0, 0.0),
            r=1.0,
            theta1=0.0,
            theta2=90.0,
            facecolor="none",
            edgecolor="none",
            transform=ax_d.transData,
        )
        ax_d.add_patch(wedge_d)
        im_d.set_clip_path(wedge_d)

        # Contour lines inside clipped maroon (>1.0) and navy (<-1.0) zones
        zd_masked = np.where(Rd <= 1.0, Zd, np.nan)
        cs_pos = ax_d.contour(
            Xd,
            Yd,
            zd_masked,
            levels=pos_levels,
            colors="#1B1210",
            linewidths=0.78,
            linestyles="solid",
            zorder=3,
        )
        cs_pos.set_clip_path(wedge_d)

        cs_neg = ax_d.contour(
            Xd,
            Yd,
            zd_masked,
            levels=neg_levels,
            colors="#D8E4F8",
            linewidths=0.68,
            linestyles="solid",
            zorder=3,
        )
        cs_neg.set_clip_path(wedge_d)

        # Dotted polar reference grid (r=0.70 arc and 30°, 60° rays)
        ax_d.scatter(arc_x, arc_y, s=3.4, c="#222428", alpha=0.62, edgecolors="none", zorder=4)
        ax_d.scatter(ray1_x, ray1_y, s=3.4, c="#222428", alpha=0.62, edgecolors="none", zorder=4)
        ax_d.scatter(ray2_x, ray2_y, s=3.4, c="#222428", alpha=0.62, edgecolors="none", zorder=4)

        # Thin crisp outer white rim on every quadrant
        rim_phi = np.linspace(0.0, 0.5 * np.pi, 200)
        ax_d.plot(np.cos(rim_phi), np.sin(rim_phi), color="#FFFFFF", linewidth=1.1, zorder=5)

        # Label centered cleanly below the visible bottom edge of each slice
        label_x = xs + d_w * 0.775
        fig.text(
            label_x,
            d_y0 - 0.012,
            stage_labels[s],
            fontsize=9.4,
            color="#111111",
            ha="center",
            va="top",
        )

    # Panel d vertical colorbar on the right
    cax_d = fig.add_axes([0.936, d_y0 + 0.032, 0.016, d_h - 0.062])
    sm_d = matplotlib.cm.ScalarMappable(norm=Normalize(vmin=-1.0, vmax=1.0), cmap=cmap_d)
    sm_d.set_array([])
    cb_d = fig.colorbar(sm_d, cax=cax_d, orientation="vertical")
    cb_d.set_ticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    cb_d.set_ticklabels(["−1.0", "−0.5", "0", "0.5", "1.0"])
    cb_d.ax.tick_params(labelsize=9.0, length=2.8, width=0.8, pad=3.5, color="#111111")
    cb_d.outline.set_linewidth(0.8)
    cb_d.outline.set_edgecolor("#1A1A1A")
    cb_d.set_label("nHz", fontsize=9.6, labelpad=6.0, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
