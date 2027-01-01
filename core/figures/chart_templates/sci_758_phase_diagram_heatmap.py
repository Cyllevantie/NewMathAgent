# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D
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


def _build_colormap():
    """Return exact reference diverging colormap or theme-recolor override."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = get_palette("auto")
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("custom_div", [pal[0], "#F7F7F7", pal[1]], N=512)
        if len(pal) == 2:
            return LinearSegmentedColormap.from_list("custom_div", [pal[0], "#F7F7F7", pal[1]], N=512)
        return plt.get_cmap("viridis")

    # Tuned to match the Nature reference colorbar & heatmap swatches:
    # deep navy -> steel blue -> sky blue -> pale ice blue -> warm white -> pale peach -> salmon -> brick -> deep wine
    stops = [
        (0.00, "#09345F"),
        (0.08, "#124E82"),
        (0.18, "#3B82B2"),
        (0.30, "#7BB4D4"),
        (0.42, "#CBE2F0"),
        (0.50, "#F9F8F7"),
        (0.57, "#FAE8DD"),
        (0.68, "#F7C0A1"),
        (0.80, "#D97555"),
        (0.91, "#A62822"),
        (1.00, "#62111C"),
    ]
    return LinearSegmentedColormap.from_list("ref_hall_div", stops, N=512)


def _sig(x, center, width):
    """Smooth logistic step from 0 to 1 centered at `center`."""
    z = np.clip((x - center) / width, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-z))


def _gauss(x, mu, sigma):
    return np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _generate_phase_field(n_grid, d_grid):
    """Synthesize the 2D physical response field inside the dual-gate diamond window."""
    N, D = np.meshgrid(n_grid, d_grid)
    rng = np.random.default_rng(42)

    # Dual-gate scan parallelogram mask (slopes ≈ ±0.088 in (n, D) space)
    slope = 0.088
    u = (D - 0.455) + slope * (N - 2.10)
    v = (D - 0.455) - slope * (N - 2.10)
    inside = (u >= -0.378) & (u <= 0.344) & (v >= -0.392) & (v <= 0.326)

    # Base smooth background (airy near-zero white-peach)
    z = np.full_like(N, 0.22, dtype=float)

    # 1. Far-left region (n < -0.22): airy sky blue
    left_mask = _sig(-N, 0.22, 0.05)
    z += left_mask * (-1.35 - 0.35 * _gauss(D, 0.46, 0.14) + 0.35 * _gauss(N, -0.82, 0.30))

    # 2. Gentle warm peach dome across central-upper domain
    dome_top = 0.692 - 0.055 * ((N - 3.22) / 1.40) ** 2
    dome_top = np.where(N < 2.2, 0.655 - 0.030 * ((N - 1.5) / 1.1) ** 2, dome_top)
    dome_env = _sig(dome_top - D, 0.0, 0.025) * _sig(D, 0.245, 0.035)

    # Warm peach base between nu=0..1 (stronger low-right next to nu=0)
    peach_left = _sig(N, 0.02, 0.04) * _sig(1.30 - N, 0.0, 0.05)
    z += peach_left * dome_env * (0.68 + 0.55 * _gauss(D, 0.36, 0.10))

    # Intense crisp red stripe right beside the nu=0 insulating band (D=0.25..0.52)
    nu0_red_center = 0.085 + 0.11 * (D - 0.34)
    nu0_red = np.exp(-0.5 * ((N - nu0_red_center) / 0.058) ** 2) * _sig(0.54 - D, 0.0, 0.042)
    z += 6.4 * nu0_red * _sig(N - (nu0_red_center - 0.045), 0.0, 0.018)

    # 3. Left-center sky-blue triangle/wing (nu ≈ 0.25 .. 1.0)
    d_diag1_top = 0.502 + 0.132 * (N - 0.22)
    d_diag1_bot = 0.495 - 0.052 * (N - 0.22)
    wing1 = (
        _sig(N, 0.32, 0.07)
        * _sig(1.28 - N, 0.0, 0.025)
        * _sig(d_diag1_top - D, 0.0, 0.016)
        * _sig(D - d_diag1_bot, 0.0, 0.020)
    )
    # Rounded blue trough curving down at (n=1.14, D=0.455)
    trough1 = np.exp(-((N - 1.14) ** 2 / 0.024 + (D - 0.46) ** 2 / 0.0028))
    z -= (1.55 * wing1 + 1.45 * trough1)

    # Steep deep-blue ramp right before nu=1 vertical flip (n ≈ 1.16..1.29, D ≈ 0.46..0.64)
    n_nu1 = 1.295 - 0.032 * (D - 0.56)
    nu1_env = _sig(D, 0.468, 0.020) * _sig(0.645 - D, 0.0, 0.015)
    nu1_blue = np.exp(-0.5 * ((N - (n_nu1 - 0.052)) / 0.062) ** 2) * nu1_env * _sig(n_nu1 - N, 0.0, 0.010)
    nu1_red = np.exp(-0.5 * ((N - (n_nu1 + 0.032)) / 0.044) ** 2) * nu1_env * _sig(N - n_nu1, 0.0, 0.010)
    z -= 6.8 * nu1_blue
    z += 6.9 * nu1_red

    # Soft peach tail to the right of nu=1 (n=1.30..1.72)
    nu1_tail = _sig(N - n_nu1, 0.0, 0.014) * _sig(1.68 - N, 0.0, 0.14) * nu1_env
    z += 1.05 * nu1_tail

    # Very soft peach region below wing1 (n=0.16..1.85, D=0.26..0.44)
    low_peach = (
        _sig(N, 0.16, 0.05)
        * _sig(1.80 - N, 0.0, 0.25)
        * _sig(D, 0.255, 0.035)
        * _sig(0.455 - D, 0.0, 0.045)
    )
    z += 0.48 * low_peach

    # 4. Central zigzag / sawtooth valley between nu=1 and nu=2 (n=1.3..2.58)
    d_diag2 = 0.490 + 0.145 * (N - 1.38)
    n_nu2 = 2.525 + 0.175 * (D - 0.40)

    mid_mask = _sig(N, 1.32, 0.03) * _sig(n_nu2 - N, 0.0, 0.015) * _sig(D, 0.255, 0.025)
    # Upper wedge above diag2: airy peach
    upper_wedge = mid_mask * _sig(D - d_diag2, 0.0, 0.014) * _sig(0.66 - D, 0.0, 0.02)
    z += 0.85 * upper_wedge

    # Lower valley below diag2: airy pastel ice-blue
    lower_valley = mid_mask * _sig(d_diag2 - D, 0.0, 0.015)
    z -= 0.92 * lower_valley

    # Deep vertical blue ramp right up against nu=2 wall
    nu2_ramp_env = _sig(D, 0.262, 0.018) * _sig(0.652 - D, 0.0, 0.015)
    dist_left_nu2 = np.clip(n_nu2 - N, 0.0, 2.0)
    nu2_blue_ramp = np.exp(-dist_left_nu2 / 0.15) * _sig(n_nu2 - N, 0.0, 0.008) * nu2_ramp_env
    z -= 5.8 * nu2_blue_ramp

    # Subtle vertical pale-blue streak near (n=2.12, D=0.43)
    lobe_mid = np.exp(-((N - (2.12 + 0.10 * (D - 0.40))) ** 2 / 0.065 + (D - 0.43) ** 2 / 0.028))
    z -= 0.72 * lobe_mid

    # Very gentle warm peach cushion near bottom-left of nu=2 valley
    patch_p = np.exp(-((N - 1.48) ** 2 / 0.13 + (D - 0.34) ** 2 / 0.010))
    z += 0.78 * patch_p

    # Tiny sharp diagonal dark-blue needle near (n=1.90, D=0.566)
    d_needle = 0.566 + 0.22 * (N - 1.90)
    needle = np.exp(-((D - d_needle) ** 2 / 0.00014 + (N - 1.90) ** 2 / 0.0032))
    z -= 6.8 * needle

    # 5. Upper-right broad uniform soft peach plateau (nu=2..4, above diagonal ridge)
    d_diag3 = 0.352 + 0.095 * (N - 2.60)
    right_upper = (
        _sig(N - (n_nu2 + 0.05), 0.0, 0.025)
        * _sig(4.96 - N, 0.0, 0.035)
        * _sig(D - d_diag3, 0.0, 0.022)
        * _sig(dome_top - D, 0.0, 0.024)
    )
    z += 1.48 * right_upper + 0.45 * right_upper * _gauss(N, 3.35, 0.55) * _gauss(D, 0.56, 0.08)

    # Diagonal warm-peach tongue curling up to (4.35, 0.505)
    d_tongue = 0.355 + 0.095 * (N - 2.62)
    tongue_env = _sig(N, 2.75, 0.08) * _sig(4.52 - N, 0.0, 0.07)
    tongue = np.exp(-((D - (d_tongue + 0.022)) ** 2 / 0.0012)) * tongue_env
    cap = np.exp(-((N - 4.30) ** 2 / 0.065 + (D - 0.495) ** 2 / 0.0013))
    z += 1.05 * tongue + 2.05 * cap

    # 6. Lower-right broad airy pastel sky-blue sea below diagonal ridge (n=2.6..4.95)
    right_lower = (
        _sig(N - (n_nu2 + 0.01), 0.0, 0.02)
        * _sig(5.02 - N, 0.0, 0.025)
        * _sig(d_diag3 - D, 0.0, 0.018)
        * _sig(D, 0.24, 0.032)
    )
    z -= 0.96 * right_lower

    # Sharp dark-blue diagonal knife-edge ridge shooting from (2.56, 0.345) up to (4.18, 0.492)
    d_knife = 0.348 + 0.092 * (N - 2.58)
    knife_env = _sig(N, 2.56, 0.025) * _sig(4.18 - N, 0.0, 0.14)
    knife = np.exp(-((D - d_knife) ** 2 / 0.00014)) * knife_env * _sig(d_knife - D + 0.006, 0.0, 0.005)
    z -= 5.8 * knife

    # Secondary faint diagonal blue crease from (3.95, 0.42) up to (4.95, 0.485)
    d_crease = 0.420 + 0.072 * (N - 4.02)
    crease_env = _sig(N, 3.85, 0.14) * _sig(5.00 - N, 0.0, 0.05)
    z -= 1.85 * np.exp(-((D - d_crease) ** 2 / 0.00032)) * crease_env

    # Sky-blue vertical margin flanking left edge of nu=4 band (n=4.48..5.0)
    nu4_left_blue = _sig(N, 4.48, 0.16) * _sig(5.00 - N, 0.0, 0.02) * _sig(D, 0.29, 0.03) * _sig(0.56 - D, 0.0, 0.025)
    z -= 1.38 * nu4_left_blue
    # Sharp thin navy line right at inner edge of nu=4
    n_nu4_left = 5.01 - 0.035 * (D - 0.44)
    z -= 4.8 * np.exp(-((N - (n_nu4_left - 0.02)) ** 2 / 0.0009)) * _sig(D, 0.28, 0.02) * _sig(0.56 - D, 0.0, 0.02)

    # Far-right pale peach beyond nu=4 (n > 5.36)
    far_right = _sig(N, 5.36, 0.03)
    z = z * (1.0 - far_right) + (1.15 + 0.35 * _gauss(D, 0.44, 0.09)) * far_right

    # Softly fade bottom edge below D=0.25 into ultra-pale warm white
    bot_fade = _sig(0.24 - D, 0.0, 0.032)
    z = z * (1.0 - 0.80 * bot_fade) + 0.30 * bot_fade * 0.80

    # Softly fade very top above dome into pure white-peach halo
    top_fade = _sig(D - (dome_top + 0.012), 0.0, 0.026) * _sig(N, 0.65, 0.25)
    z = z * (1.0 - 0.88 * top_fade) + 0.12 * top_fade

    # Subtle diagonal measurement striations
    ripple = 0.07 * np.sin(38.0 * (D - 0.088 * N)) * _sig(0.65 - D, 0.0, 0.05) * _sig(D, 0.27, 0.04)
    z += ripple

    # 7. Crisp bimodal high-frequency noisy bands at nu=0, nu=2, and nu=4 (navy / crimson + sparse white gaps)
    def _make_bimodal_noise(shape, p_white=0.0):
        u_rand = rng.random(shape)
        # Create slight horizontal streaking matching scanned rows
        u_str = 0.65 * u_rand + 0.35 * np.roll(u_rand, 1, axis=1)
        vals = np.where(u_str > 0.52, 7.6 + 0.4 * rng.random(shape), -7.6 - 0.4 * rng.random(shape))
        if p_white > 0.0:
            vals = np.where(rng.random(shape) < p_white, 0.0, vals)
        return vals

    noise_nu0 = _make_bimodal_noise(N.shape, p_white=0.22)
    noise_nu4 = _make_bimodal_noise(N.shape, p_white=0.14)
    noise_nu2 = _make_bimodal_noise(N.shape, p_white=0.10)

    # nu=0 band: crisp dark noisy strip around n ∈ [-0.25, +0.06]
    n0_left = -0.255 + 0.05 * (D - 0.42)
    n0_right = 0.048 + 0.06 * (D - 0.42)
    jit_l = 0.022 * np.sin(140.0 * D) + 0.015 * rng.standard_normal(D.shape[0])[:, None]
    jit_r = 0.020 * np.cos(125.0 * D) + 0.015 * rng.standard_normal(D.shape[0])[:, None]
    band_nu0 = (N > (n0_left + jit_l)) & (N < (n0_right + jit_r))
    fringe_nu0 = (
        (N > (n0_left - 0.06)) & (N < (n0_right + 0.09)) & (~band_nu0)
        & (rng.random(N.shape) < 0.24)
        & (D < 0.56)
    )
    z = np.where(band_nu0 & inside, noise_nu0, z)
    z = np.where(fringe_nu0 & inside, np.where(noise_nu0 > 0, 7.5, -7.5), z)

    # nu=2 thin vertical noisy strip right beside n_nu2
    nu2_strip_l = n_nu2 - 0.005
    nu2_strip_r = n_nu2 + 0.115 * _sig(D, 0.36, 0.04) * _sig(0.65 - D, 0.0, 0.02) + 0.022
    band_nu2 = (
        (N > nu2_strip_l) & (N < nu2_strip_r)
        & (D > 0.345) & (D < 0.652)
        & (rng.random(N.shape) < 0.88)
    )
    z = np.where(band_nu2 & inside, noise_nu2, z)

    # nu=4 vertical noisy strip around n ∈ [5.01, 5.38]
    n4_left = 5.01 - 0.03 * (D - 0.44)
    n4_right = 5.38 - 0.03 * (D - 0.44)
    band_nu4 = (N > (n4_left + 0.012 * jit_l)) & (N < (n4_right + 0.012 * jit_r))
    fringe_nu4 = (
        (N > (n4_left - 0.035)) & (N < (n4_right + 0.035)) & (~band_nu4)
        & (rng.random(N.shape) < 0.24)
    )
    z = np.where(band_nu4 & inside, noise_nu4, z)
    z = np.where(fringe_nu4 & inside, np.where(noise_nu4 > 0, 7.5, -7.5), z)

    # Tiny delicate anomalous dipole pocket inside the black rectangle (n ∈ [0.16, 0.42], D ∈ [0.515, 0.545])
    d_pocket = 0.528 + 0.16 * (N - 0.29)
    pocket_dist = ((N - 0.29) / 0.075) ** 2 + ((D - d_pocket) / 0.006) ** 2
    pocket_blue = (pocket_dist < 0.58) & (D < d_pocket + 0.0005)
    pocket_red = (pocket_dist < 0.72) & (D >= d_pocket + 0.0005) & (N > 0.285)
    z = np.where(pocket_blue, -8.0, z)
    z = np.where(pocket_red, 7.8, z)

    z = np.clip(z, -8.0, 8.0)
    z = np.where(inside, z, np.nan)
    return z


def _draw_ground_symbol(ax, x, y, angle_deg=0.0, scale=0.013, lw=0.95):
    """Draw a crisp electrical ground symbol in axes-fraction coordinates."""
    rad = np.deg2rad(angle_deg)
    c, s = np.cos(rad), np.sin(rad)

    def _rot(px, py):
        return x + px * c - py * s, y + px * s + py * c

    # Stem
    x0, y0 = _rot(0, 0)
    x1, y1 = _rot(0, -scale * 0.85)
    ax.plot([x0, x1], [y0, y1], color="#1A1A1A", lw=lw, solid_capstyle="butt", zorder=20)
    # 3 bars
    for k, half_w in enumerate((scale * 0.95, scale * 0.62, scale * 0.30)):
        yy = -scale * (0.85 + k * 0.36)
        xa, ya = _rot(-half_w, yy)
        xb, yb = _rot(half_w, yy)
        ax.plot([xa, xb], [ya, yb], color="#1A1A1A", lw=lw, solid_capstyle="butt", zorder=20)


def _draw_device_inset(ax):
    """Draw the top-left 3D isometric Hall-bar device schematic in pure matplotlib."""
    # Dedicated inset positioned clearly above the black highlight rectangle (D > 0.56)
    ins = ax.inset_axes([0.020, 0.692, 0.405, 0.295], zorder=25)
    ins.set_xlim(0.0, 1.0)
    ins.set_ylim(0.0, 1.0)
    ins.set_axis_off()
    ins.set_facecolor("none")

    # Isometric chip corners (top rhombus)
    top_pt = (0.52, 0.86)
    right_pt = (0.87, 0.58)
    bot_pt = (0.52, 0.30)
    left_pt = (0.17, 0.58)
    thick = 0.048

    top_poly_pts = [top_pt, right_pt, bot_pt, left_pt]
    # Left & right vertical slab edge faces
    left_face = Polygon(
        [left_pt, bot_pt, (bot_pt[0], bot_pt[1] - thick), (left_pt[0], left_pt[1] - thick)],
        closed=True, facecolor="#BAB4B5", edgecolor="#222222", lw=0.85, zorder=3,
    )
    right_face = Polygon(
        [bot_pt, right_pt, (right_pt[0], right_pt[1] - thick), (bot_pt[0], bot_pt[1] - thick)],
        closed=True, facecolor="#7D7882", edgecolor="#222222", lw=0.85, zorder=3,
    )
    ins.add_patch(left_face)
    ins.add_patch(right_face)

    def _uv_to_xy(u, v):
        """Map chip coordinates (u, v) in [0, 1]^2 to inset axes coords."""
        p0 = np.array(left_pt)
        eu = np.array(bot_pt) - np.array(left_pt)
        ev = np.array(top_pt) - np.array(left_pt)
        return p0 + u * eu + v * ev

    # Add clip rhombus BEFORE calling set_clip_path so imshow & patches clip cleanly
    clip_rhombus = Polygon(top_poly_pts, closed=True, facecolor="#8C6A3B", edgecolor="none", lw=0.0, zorder=4)
    ins.add_patch(clip_rhombus)

    # Procedural mottled bronze/olive/gold optical flake background clipped to rhombus
    rng = np.random.default_rng(7)
    gx, gy = np.meshgrid(np.linspace(0, 1, 180), np.linspace(0, 1, 180))
    bg_noise = (
        0.45 * np.sin(9.0 * gx + 3.0 * gy)
        + 0.35 * np.cos(13.0 * gy - 7.0 * gx)
        + 0.25 * np.sin(24.0 * gx + 17.0 * gy)
    )
    base_rgb = np.zeros((180, 180, 3))
    base_rgb[..., 0] = 0.62 + 0.14 * bg_noise + 0.04 * rng.standard_normal((180, 180))
    base_rgb[..., 1] = 0.47 + 0.13 * bg_noise + 0.03 * rng.standard_normal((180, 180))
    base_rgb[..., 2] = 0.27 + 0.08 * bg_noise + 0.02 * rng.standard_normal((180, 180))
    corner_glow = np.exp(-((gx - 0.20) ** 2 + (gy - 0.50) ** 2) / 0.10)
    corner_glow += 0.90 * np.exp(-((gx - 0.80) ** 2 + (gy - 0.62) ** 2) / 0.12)
    corner_glow += 0.70 * np.exp(-((gx - 0.50) ** 2 + (gy - 0.86) ** 2) / 0.09)
    base_rgb[..., 0] += 0.20 * corner_glow
    base_rgb[..., 1] += 0.17 * corner_glow
    base_rgb[..., 2] += 0.06 * corner_glow
    flake_shade = np.exp(-((gx - 0.48) ** 2 / 0.10 + (gy - 0.52) ** 2 / 0.09))
    base_rgb *= (1.0 - 0.32 * flake_shade[..., None])
    base_rgb = np.clip(base_rgb, 0.0, 1.0)

    im_bg = ins.imshow(base_rgb, extent=[0.17, 0.87, 0.30, 0.86], origin="lower", aspect="auto", zorder=4)
    im_bg.set_clip_path(clip_rhombus)

    def _add_uv_poly(uv_pts, fc, ec="none", lw=0.4, zorder=5, alpha=1.0):
        pts = [_uv_to_xy(u, v) for u, v in uv_pts]
        poly = Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, lw=lw, zorder=zorder, alpha=alpha)
        poly.set_clip_path(clip_rhombus)
        ins.add_patch(poly)
        return poly

    gold_main = "#CCA242"
    gold_hi = "#E1BE62"
    gold_edge = "#5C4315"

    # Golden outer contact pads radiating inward
    _add_uv_poly([(0.0, 0.42), (0.34, 0.44), (0.36, 0.56), (0.0, 0.60)], gold_main, gold_edge, 0.35, zorder=5)
    _add_uv_poly([(0.20, 0.0), (0.38, 0.0), (0.42, 0.28), (0.31, 0.28)], gold_hi, gold_edge, 0.35, zorder=5)
    _add_uv_poly([(0.44, 1.0), (0.58, 1.0), (0.55, 0.72), (0.45, 0.72)], gold_hi, gold_edge, 0.35, zorder=5)
    _add_uv_poly([(0.72, 1.0), (0.94, 1.0), (0.82, 0.66), (0.68, 0.69)], gold_main, gold_edge, 0.35, zorder=5)
    _add_uv_poly([(1.0, 0.36), (1.0, 0.55), (0.76, 0.56), (0.76, 0.44)], gold_hi, gold_edge, 0.35, zorder=5)
    _add_uv_poly([(0.56, 0.0), (0.74, 0.0), (0.68, 0.25), (0.57, 0.25)], gold_main, gold_edge, 0.35, zorder=5)
    _add_uv_poly([(0.0, 0.72), (0.28, 0.96), (0.18, 1.0), (0.0, 0.85)], "#806636", "none", 0.0, zorder=4, alpha=0.55)

    # Central green multi-terminal Hall bar (main spine + 4 pairs of probe fingers)
    green_dark = "#396838"
    green_main = "#568E51"
    _add_uv_poly([(0.16, 0.44), (0.84, 0.44), (0.84, 0.54), (0.16, 0.54)], green_dark, "none", 0.0, zorder=6, alpha=0.65)
    _add_uv_poly([(0.17, 0.46), (0.82, 0.46), (0.82, 0.56), (0.17, 0.56)], green_main, "#2B4D2B", 0.35, zorder=7)
    for u_arm in (0.31, 0.45, 0.59, 0.72):
        _add_uv_poly([(u_arm - 0.032, 0.55), (u_arm + 0.032, 0.55), (u_arm + 0.028, 0.79), (u_arm - 0.028, 0.79)],
                     green_main, "#2B4D2B", 0.3, zorder=7)
        _add_uv_poly([(u_arm - 0.032, 0.24), (u_arm + 0.032, 0.24), (u_arm + 0.028, 0.47), (u_arm - 0.028, 0.47)],
                     green_main, "#2B4D2B", 0.3, zorder=7)
    _add_uv_poly([(0.06, 0.43), (0.21, 0.43), (0.21, 0.59), (0.06, 0.59)], green_main, "#2B4D2B", 0.35, zorder=7)
    _add_uv_poly([(0.78, 0.42), (0.91, 0.42), (0.91, 0.58), (0.78, 0.58)], green_main, "#2B4D2B", 0.35, zorder=7)

    # Tiny white scale bar near the right side of the chip
    _add_uv_poly([(0.82, 0.26), (0.88, 0.26), (0.88, 0.37), (0.82, 0.37)], "#FFFFFF", "none", 0.0, zorder=8)

    # Crisp dark outer rhombus border drawn on top
    border_rhombus = Polygon(top_poly_pts, closed=True, facecolor="none", edgecolor="#222222", lw=0.85, zorder=9)
    ins.add_patch(border_rhombus)

    # Electrical probe wiring & labels kept cleanly inside the inset box
    def _pin(pt):
        ins.add_patch(Circle(pt, radius=0.014, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.75, zorder=15))

    # Ground on far left
    p_left_in = _uv_to_xy(0.0, 0.50)
    ins.plot([p_left_in[0], 0.095], [p_left_in[1], 0.54], color="#1A1A1A", lw=0.95, zorder=12)
    _draw_ground_symbol(ins, 0.095, 0.54, angle_deg=-90, scale=0.030, lw=0.95)
    _pin(p_left_in)

    # Current I lead (left-bottom)
    p_i = _uv_to_xy(0.18, 0.04)
    ins.plot([p_i[0], 0.14], [p_i[1], 0.42], color="#1A1A1A", lw=0.95, zorder=12)
    ins.text(0.115, 0.43, "$I$", fontsize=9.8, ha="right", va="center", color="#111111", zorder=18)
    _pin(p_i)

    # V_xx leads (bottom-left edge probes, cleanly in pure white margin above the diamond edge)
    p_vxx1 = _uv_to_xy(0.32, 0.0)
    p_vxx2 = _uv_to_xy(0.55, 0.0)
    ins.plot([p_vxx1[0], 0.235], [p_vxx1[1], 0.225], color="#1A1A1A", lw=0.9, zorder=12)
    ins.plot([p_vxx2[0], 0.290], [p_vxx2[1], 0.210], color="#1A1A1A", lw=0.9, zorder=12)
    ins.text(0.240, 0.140, "$V_{xx}$", fontsize=9.8, ha="center", va="center", color="#111111", zorder=18,
             bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2, alpha=0.88))
    _pin(p_vxx1)
    _pin(p_vxx2)

    # Ground on bottom-right edge
    p_gnd_r = _uv_to_xy(0.76, 0.0)
    ins.plot([p_gnd_r[0], 0.67], [p_gnd_r[1], 0.19], color="#1A1A1A", lw=0.9, zorder=12)
    _draw_ground_symbol(ins, 0.67, 0.19, angle_deg=-15, scale=0.030, lw=0.9)
    _pin(p_gnd_r)

    # V_xy leads (top-right)
    p_vxy_top = _uv_to_xy(0.72, 1.0)
    p_vxy_side = _uv_to_xy(0.95, 0.56)
    ins.plot([p_vxy_top[0], 0.725], [p_vxy_top[1], 0.89], color="#1A1A1A", lw=0.9, zorder=12)
    ins.plot([p_vxy_top[0], 0.56], [p_vxy_top[1], 0.58], color="#1A1A1A", lw=0.75, ls=(0, (3, 2.5)), zorder=11)
    ins.plot([p_vxy_side[0], 0.88, 0.79], [p_vxy_side[1], 0.79, 0.88], color="#1A1A1A", lw=0.9, zorder=12)
    ins.text(0.755, 0.925, "$V_{xy}$", fontsize=9.5, ha="center", va="center", color="#111111", zorder=18)
    _pin(p_vxy_top)
    _pin(p_vxy_side)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Match reference image aspect ratio (1008 x 981, AR = 1.028)
    fig = plt.figure(figsize=(6.8, 6.62), facecolor="#FFFFFF")
    # Invisible corner anchors to stabilize tight-bbox aspect ratio near 1.028
    fig.text(0.002, 0.002, ".", color="#FFFFFF", fontsize=0.5, alpha=0.01)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", fontsize=0.5, alpha=0.01)

    ax = fig.add_axes([0.148, 0.112, 0.812, 0.778])
    ax.set_facecolor("#FFFFFF")

    # Generate high-resolution field grid
    n_grid = np.linspace(-1.0, 5.72, 760)
    d_grid = np.linspace(0.16, 0.75, 640)
    z = _generate_phase_field(n_grid, d_grid)

    cmap = _build_colormap()
    cmap = cmap.copy()
    cmap.set_bad(color="#FFFFFF", alpha=0.0)
    norm = Normalize(vmin=-8.0, vmax=8.0)

    ax.imshow(
        z,
        extent=[n_grid[0], n_grid[-1], d_grid[0], d_grid[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        norm=norm,
        interpolation="nearest",
        zorder=2,
    )

    # Crisp thin black rectangular highlight box around the tiny pocket near (n=0.29, D=0.53)
    rect = Rectangle(
        (0.075, 0.508), 0.505, 0.042,
        linewidth=1.15, edgecolor="#111111", facecolor="none", zorder=6,
    )
    ax.add_patch(rect)

    # Axes ranges & ticks matching Nature reference
    ax.set_xlim(-1.0, 5.72)
    ax.set_ylim(0.16, 0.75)

    ax.set_xticks([-1, 0, 1, 2, 3, 4, 5])
    ax.set_yticks([0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
    ax.tick_params(axis="both", which="major", direction="in", length=4.5, width=0.85, labelsize=10.5, pad=5, color="#1A1A1A")
    ax.tick_params(axis="x", top=False, bottom=True)
    ax.tick_params(axis="y", left=True, right=False)

    # Clean Nature-style axes spines (bottom, left, top visible; right hidden like reference)
    for sp_name in ("bottom", "left", "top"):
        ax.spines[sp_name].set_visible(True)
        ax.spines[sp_name].set_linewidth(0.85)
        ax.spines[sp_name].set_color("#1A1A1A")
    ax.spines["right"].set_visible(False)

    # Bottom x-axis and left y-axis Chinese-localized labels
    ax.set_xlabel("载流子密度 $n$ ($10^{12}\\ \\mathrm{cm}^{-2}$)", fontsize=11.5, labelpad=8, color="#111111")
    ax.set_ylabel("位移场 $D$ ($\\mathrm{V\\ nm}^{-1}$)", fontsize=11.5, labelpad=7, color="#111111")

    # Top x-axis for filling factor nu = 4n / n_s  (n_s = 5.20 -> nu=1 at n=1.30, nu=4 at n=5.20)
    ax_top = ax.twiny()
    ax_top.set_xlim(ax.get_xlim())
    nu_ticks_n = [0.0, 0.325, 1.30, 2.60, 3.90, 5.20]
    nu_labels = ["0", "1/4", "1", "2", "3", "4"]
    ax_top.set_xticks(nu_ticks_n)
    ax_top.set_xticklabels(nu_labels, fontsize=10.5, color="#111111")
    ax_top.tick_params(axis="x", which="major", direction="in", length=4.5, width=0.85, pad=5, top=True, bottom=False, color="#1A1A1A")
    for sp_name in ("bottom", "left", "right"):
        ax_top.spines[sp_name].set_visible(False)
    ax_top.spines["top"].set_visible(True)
    ax_top.spines["top"].set_linewidth(0.85)
    ax_top.spines["top"].set_color("#1A1A1A")

    # Top filling-factor label cleanly positioned above the top ticks (no overlap with tick labels or device inset)
    fig.text(0.554, 0.942, "填充因子 $\\nu = 4n/n_{\\mathrm{s}}$", fontsize=11.2, ha="center", va="center", color="#111111")

    # Nature panel label "g" at top-left
    fig.text(0.055, 0.942, "g", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")

    # Top-left 3D Hall-bar device schematic inset
    _draw_device_inset(ax)

    # Bottom-left inset horizontal colorbar inside pure white corner
    cb_ax = ax.inset_axes([0.220, 0.055, 0.165, 0.042])
    grad = np.linspace(-8.0, 8.0, 256).reshape(1, -1)
    cb_ax.imshow(grad, extent=[-8.0, 8.0, 0.0, 1.0], aspect="auto", cmap=cmap, norm=norm)
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.8)
        sp.set_color("#1A1A1A")
    # Min/max ticks above colorbar ends
    cb_ax.text(-8.0, 1.24, "$−8$", fontsize=10.0, ha="left", va="bottom", color="#111111")
    cb_ax.text(8.0, 1.24, "$8$", fontsize=10.0, ha="right", va="bottom", color="#111111")
    # Colorbar label cleanly to the left of the bar
    cb_ax.text(-9.4, 0.50, "霍尔阻值\n$\\rho_{xy}$ ($\\mathrm{k}\\Omega$)", fontsize=9.8,
               ha="right", va="center", linespacing=1.18, color="#111111")

    # Bottom-right experimental condition text inside pure white corner
    ax.text(
        5.56, 0.195,
        "温度 $T = 100\\ \\mathrm{mK}$\n磁场 $B_{\\perp} = \\pm 0.9\\ \\mathrm{T}$",
        fontsize=10.2, ha="right", va="bottom", linespacing=1.35, color="#111111", zorder=10,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
