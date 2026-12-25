import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import (
    Circle,
    ConnectionPatch,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
import matplotlib.patches as mpatches
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(env_pal or env_custom or env_cmap)

    if use_recolor:
        pal = get_palette("auto")
        if len(pal) < 8:
            base = list(pal)
            pal = [base[i % len(base)] for i in range(8)]
    else:
        pal = [
            "#AA1B2B", "#C44440", "#E4E6E8", "#C8C9CD",
            "#D98862", "#ACA4A5", "#7AB0CE", "#407198",
        ]

    if env_cmap:
        cmap_a = plt.get_cmap(env_cmap)
        cmap_div = plt.get_cmap(env_cmap)
        cmap_field = plt.get_cmap(env_cmap)
        cmap_series = plt.get_cmap(env_cmap)
        c_red_curve = pal[0]
        c_blue_curve = pal[1]
        c_cavity = pal[2] if len(pal) > 2 else pal[0]
        c_insulator_dot = pal[3] if len(pal) > 3 else pal[0]
        c_metal_dot = pal[1]
        c_cnp_dot = pal[4] if len(pal) > 4 else pal[2]
        c_band_fill = pal[1]
        c_band_top = pal[0]
        c_arrow_e = pal[2] if len(pal) > 2 else pal[1]
        c_gold = pal[4] if len(pal) > 4 else "#4C72B0"
        c_cnp_box = pal[3] if len(pal) > 3 else pal[0]
    else:
        cmap_a = LinearSegmentedColormap.from_list(
            "nature_curr",
            [
                (0.00, "#052C5A"),
                (0.14, "#1C5A92"),
                (0.27, "#5B9BC4"),
                (0.35, "#DCE8EF"),
                (0.42, "#F0D3C3"),
                (0.50, "#DC8D6A"),
                (0.66, "#BE3A34"),
                (0.84, "#9D1826"),
                (1.00, "#750F21"),
            ],
        )
        cmap_div = LinearSegmentedColormap.from_list(
            "nature_thz",
            [
                (0.00, "#042E60"),
                (0.16, "#216199"),
                (0.30, "#6BA3C7"),
                (0.42, "#E5E8EA"),
                (0.50, "#EBC5B0"),
                (0.62, "#DA8460"),
                (0.76, "#BC3733"),
                (0.90, "#971525"),
                (1.00, "#68091A"),
            ],
        )
        cmap_field = LinearSegmentedColormap.from_list(
            "nature_field",
            [
                (0.00, "#FFFFFF"),
                (0.18, "#FDF5F0"),
                (0.38, "#F2B68E"),
                (0.58, "#D44D28"),
                (0.78, "#930B14"),
                (1.00, "#1A0203"),
            ],
        )
        cmap_series = LinearSegmentedColormap.from_list(
            "nature_blue_series",
            [
                (0.00, "#B8E1EE"),
                (0.25, "#74C0DC"),
                (0.55, "#238EC2"),
                (0.80, "#0D5597"),
                (1.00, "#07205E"),
            ],
        )
        c_red_curve = "#DC2624"
        c_blue_curve = "#4173B8"
        c_cavity = "#B8201E"
        c_insulator_dot = "#F28B82"
        c_metal_dot = "#4B97C9"
        c_cnp_dot = "#D69AC6"
        c_band_fill = "#C6E3F4"
        c_band_top = "#EE6A64"
        c_arrow_e = "#75CBE3"
        c_gold = "#CEAE23"
        c_cnp_box = "#E7999F"

    return {
        "use_recolor": use_recolor,
        "pal": pal,
        "cmap_a": cmap_a,
        "cmap_div": cmap_div,
        "cmap_field": cmap_field,
        "cmap_series": cmap_series,
        "c_red_curve": c_red_curve,
        "c_blue_curve": c_blue_curve,
        "c_cavity": c_cavity,
        "c_insulator_dot": c_insulator_dot,
        "c_metal_dot": c_metal_dot,
        "c_cnp_dot": c_cnp_dot,
        "c_band_fill": c_band_fill,
        "c_band_top": c_band_top,
        "c_arrow_e": c_arrow_e,
        "c_gold": c_gold,
        "c_cnp_box": c_cnp_box,
    }


def _draw_band_inset(ax, mode, theme):
    ax.set_xlim(-1.0, 1.0)
    ax.set_ylim(-1.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_linewidth(1.0)
        sp.set_color("#111111")
    ax.set_facecolor("#FFFFFF")

    x = np.linspace(-1.0, 1.0, 240)
    fill_lower = theme["c_band_fill"]
    fill_upper = theme["c_band_top"]

    if mode == "insulator":
        y_top = np.sqrt(0.32**2 + 0.55 * x**2) + 0.08 * np.exp(-10 * x**2) - 0.14
        y_bot = -np.sqrt(0.30**2 + 0.55 * x**2) - 0.08 * np.exp(-10 * x**2) + 0.02
        y_top = 0.15 + 0.52 * x**2 + 0.12 * (1.0 - np.exp(-8 * x**2)) + 0.04 * np.cos(3.0 * x)
        y_bot = -0.22 - 0.52 * x**2 - 0.08 * (1.0 - np.exp(-8 * x**2)) - 0.04 * np.cos(3.0 * x)
        # Smooth Mexican-hat-like gapped bands matching schematic
        y_top = 0.24 + 0.58 * x**2 - 0.10 * np.exp(-22 * x**2)
        y_bot = -0.26 - 0.58 * x**2 + 0.10 * np.exp(-22 * x**2)
        y_top = np.clip(y_top, -0.95, 0.92)
        y_bot = np.clip(y_bot, -0.92, 0.95)
        ax.fill_between(x, -1.0, y_bot, color=fill_lower, alpha=0.88, lw=0)
        ax.plot(x, y_top, color="#111111", lw=1.15)
        ax.plot(x, y_bot, color="#111111", lw=1.15)

    elif mode == "semimetal":
        y_top = 0.95 * np.abs(x) * 0.85 + 0.18 * x**2 - 0.08
        y_bot = -0.95 * np.abs(x) * 0.85 - 0.18 * x**2 - 0.08
        # Smooth hyperbola touching gently near Fermi level
        y_top = np.sqrt(0.002 + 0.90 * x**2) - 0.02
        y_bot = -np.sqrt(0.002 + 0.90 * x**2) - 0.02
        # Slightly curved outer parabola shape like Dirac cone in reference
        y_top = 0.96 - 1.02 * np.sqrt(1.0 - np.clip(x * 0.95, -1, 1) ** 2) * 0.82
        y_top = 0.06 + 0.92 * np.sqrt(x**2 + 0.002) ** 0.82 - 0.06
        y_bot = -0.06 - 0.92 * np.sqrt(x**2 + 0.002) ** 0.82 + 0.06
        # Actually reference shows convex-upward lower band and concave-upward upper band meeting at a point
        y_top = 0.02 + 0.95 * np.abs(x) ** 1.15
        y_bot = -0.02 - 0.95 * np.abs(x) ** 1.15
        # Make slightly rounded like reference
        y_top = -0.02 + 0.85 * np.sin(0.5 * np.pi * np.abs(x) ** 0.72)
        y_bot = -0.02 - 0.85 * np.sin(0.5 * np.pi * np.abs(x) ** 0.72)
        ax.fill_between(x, -1.0, y_bot, color=fill_lower, alpha=0.88, lw=0)
        ax.plot(x, y_top, color="#111111", lw=1.15)
        ax.plot(x, y_bot, color="#111111", lw=1.15)

    elif mode == "metal":
        y_top = 0.05 + 0.88 * np.sin(0.5 * np.pi * np.abs(x) ** 0.75)
        y_bot = -0.05 - 0.88 * np.sin(0.5 * np.pi * np.abs(x) ** 0.75)
        # Draw soft gradient fill above crossing in conduction band
        xg, yg = np.meshgrid(np.linspace(-1, 1, 120), np.linspace(0, 1, 120))
        yt_g = 0.05 + 0.88 * np.sin(0.5 * np.pi * np.abs(xg) ** 0.75)
        mask = yg >= yt_g
        fade = np.clip((0.52 - yg) / 0.48, 0.0, 1.0)
        rgba = np.zeros((*xg.shape, 4))
        rgb = to_rgba(fill_upper)[:3]
        rgba[..., 0] = rgb[0]
        rgba[..., 1] = rgb[1]
        rgba[..., 2] = rgb[2]
        rgba[..., 3] = np.where(mask, 0.78 * fade**1.25, 0.0)
        ax.fill_between(x, -1.0, y_bot, color=fill_lower, alpha=0.88, lw=0)
        ax.imshow(rgba, extent=[-1, 1, 0, 1], origin="lower", aspect="auto", zorder=2)
        ax.plot(x, y_top, color="#111111", lw=1.15, zorder=3)
        ax.plot(x, y_bot, color="#111111", lw=1.15, zorder=3)


def _build_panel_a_data(rng):
    nx, ny = 220, 200
    vbg = np.linspace(-2.60, 1.40, nx)
    vtg = np.linspace(-1.08, 1.62, ny)
    XX, YY = np.meshgrid(vbg, vtg)

    # Diagonal neutrality line running from (-2.50, 1.56) through CNP (0.30, -0.30) to (1.40, -1.03)
    y_diag = -0.30 - 0.665 * (XX - 0.30)
    dist = YY - y_diag

    # Width narrows near CNP (XX ~ 0.30) and widens strongly at negative Vbg (insulator)
    w_left = 0.030 + 0.040 * np.clip((0.30 - XX) / 2.80, 0.0, 1.2) ** 0.85
    w_right = 0.030 + 0.025 * np.clip((XX - 0.30) / 1.10, 0.0, 1.2) ** 0.90
    width = np.where(XX < 0.30, w_left, w_right)

    # Depth of dip: deepest (near 0 nA) at large |D| (top-left), shallower near CNP
    dip_amp = 1.85 + 1.55 * np.clip((0.30 - XX) / 2.80, 0.0, 1.0) ** 0.72 + 0.25 * np.clip((XX - 0.30) / 1.10, 0.0, 1.0)
    # Extra blue core on top-left
    dip = dip_amp * np.exp(-0.5 * (dist / width) ** 2)
    halo = 0.48 * np.exp(-0.5 * (dist / (width * 2.5)) ** 2)

    # Slight background modulation matching horizontal scan lines & subtle band near Vtg=-0.25
    base = 3.32 - 0.14 * np.exp(-0.5 * ((YY + 0.28) / 0.14) ** 2) - 0.06 * np.exp(-0.5 * ((YY - 0.18) / 0.08) ** 2)
    base -= 0.08 * np.clip((YY - 0.6) / 1.0, 0, 1) * np.clip((-XX - 0.8) / 1.8, 0, 1)
    # Tiny horizontal scan streaks
    row_noise = gaussian_filter(rng.normal(0.0, 0.065, ny), sigma=0.7)[:, None]
    fine_noise = gaussian_filter(rng.normal(0.0, 0.055, (ny, nx)), sigma=(0.4, 2.5))
    curr = base - dip - halo + row_noise + fine_noise

    # Slight bright white ridge at CNP itself
    cnp_glow = 0.25 * np.exp(-0.5 * ((XX - 0.30) / 0.12) ** 2 - 0.5 * ((YY + 0.30) / 0.06) ** 2)
    curr = np.clip(curr + cnp_glow, 0.0, 3.65)
    return vbg, vtg, curr


def _build_panel_b_data(rng):
    nx, ny = 34, 30
    vbg = np.linspace(-1.0, 1.5, nx)
    vtg = np.linspace(-1.0, 1.0, ny)
    XX, YY = np.meshgrid(vbg, vtg)

    # Broad diagonal white-blue valley across zoom region
    y_diag = 0.06 - 0.62 * (XX - 0.25)
    dist = YY - y_diag

    # Valley strongest/bluest near top-left (-1.0, 0.65), slightly lighter toward bottom-right
    width = 0.22 + 0.08 * np.clip((XX + 1.0) / 2.5, 0, 1)
    valley_depth = 0.78 - 0.28 * np.clip((XX + 1.0) / 2.5, 0, 1)
    val = 0.94 - valley_depth * np.exp(-0.5 * (dist / width) ** 2)

    # Top-right is slightly darker red (~0.92-1.0); bottom-left is medium salmon (~0.65-0.88)
    lower_left_atten = 0.14 * np.clip((-dist - 0.2) / 1.0, 0, 1)
    val = val - lower_left_atten

    # Add realistic textured measurement granularity
    noise_coarse = gaussian_filter(rng.normal(0.0, 0.09, (ny, nx)), sigma=1.1)
    noise_fine = rng.normal(0.0, 0.045, (ny, nx))
    val = np.clip(val + noise_coarse + noise_fine, 0.06, 1.0)
    return vbg, vtg, val


def _build_panel_c_data():
    t = np.linspace(-1.2, 2.8, 1200)
    # Multi-cycle realistic THz pulse centered near t = 0 ps (sharper main peak & fuller side lobes)
    omega = 2.0 * np.pi * 3.45
    env_main = np.exp(-((t + 0.004) / 0.265) ** 2)
    pulse = env_main * np.cos(omega * t - 0.08)

    # Realistic dispersive ringing tail for t > 0.25 ps
    ring1 = 0.26 * np.exp(-((t - 0.54) / 0.27) ** 2) * np.sin(2.0 * np.pi * 3.05 * (t - 0.28))
    ring2 = 0.11 * np.exp(-((t - 1.12) / 0.35) ** 2) * np.sin(2.0 * np.pi * 2.45 * (t - 0.85))
    ring3 = 0.085 * np.exp(-((t - 1.78) / 0.36) ** 2) * np.sin(2.0 * np.pi * 2.20 * (t - 1.48))
    ring4 = 0.050 * np.exp(-((t - 2.34) / 0.30) ** 2) * np.sin(2.0 * np.pi * 2.30 * (t - 2.05))
    tail_mask = 0.5 * (1.0 + np.tanh((t - 0.20) / 0.11))

    y_base = pulse + tail_mask * (ring1 + ring2 + ring3 + ring4)
    y_cnp = y_base / np.max(y_base)
    # D > 0, n = 0 has peak ~0.992 (99%)
    y_dpos = y_cnp * 0.9925

    # Exact peak shift check
    idx0 = np.argmax(y_cnp)
    t_shift = t - t[idx0]
    return t_shift, y_cnp, y_dpos


def _build_panel_d_data(rng):
    nf, nn = 160, 140
    freq = np.linspace(1.0, 6.0, nf)
    dens = np.linspace(-0.40, 2.15, nn)
    FF, DD = np.meshgrid(freq, dens)

    # Strong blue dip centered near f ~ 2.05-2.25 THz, growing deeper as density rises
    f_dip = 2.02 + 0.16 * np.clip(DD / 2.0, 0, 1)
    w_f = 0.52 + 0.36 * np.clip((2.0 - DD) / 2.4, 0, 1)
    dip_strength = 0.345 * np.clip((DD + 0.15) / 2.15, 0.0, 1.05) ** 1.15
    dip = dip_strength * np.exp(-0.5 * ((FF - f_dip) / w_f) ** 2)

    # Secondary gentle depression near 4.8-5.5 THz at low density
    sec = 0.065 * np.exp(-0.5 * ((FF - 5.15) / 0.72) ** 2) * np.exp(-0.5 * ((DD - 0.18) / 0.55) ** 2)
    # Gentle plateau modulation matching contourf texture
    plateau = 1.015 - 0.03 * np.exp(-0.5 * ((FF - 1.45) / 0.55) ** 2) * np.clip(1.0 - DD / 1.5, 0, 1)
    # Experimental multi-scale smooth patchiness
    patch = gaussian_filter(rng.normal(0.0, 0.035, (nn, nf)), sigma=(14, 14))
    patch2 = gaussian_filter(rng.normal(0.0, 0.020, (nn, nf)), sigma=(6, 7))
    z = plateau - dip - sec + patch + patch2
    # Slightly push bottom-left below 0.99 and peak near 1.06 in red zones
    z += 0.032 * np.exp(-0.5 * ((FF - 4.35) / 1.1) ** 2 - 0.5 * ((DD - 1.45) / 0.65) ** 2)
    z += 0.025 * np.exp(-0.5 * ((FF - 2.65) / 0.75) ** 2 - 0.5 * ((DD + 0.15) / 0.35) ** 2)
    return freq, dens, np.clip(z, 0.68, 1.068)


def _build_panel_e_data(rng):
    freqs = np.array([1.00, 1.32, 1.60, 1.84, 2.02, 2.22, 2.40, 2.62, 2.86, 3.16, 3.46, 3.74, 4.00])
    # n = 0 reference trace
    y_n0 = np.array([1.056, 1.045, 1.031, 1.010, 0.991, 0.980, 0.982, 0.986, 0.991, 0.996, 1.004, 1.011, 1.014])

    # 8 density traces from 0.24 to 2.14 x 10^12 cm^-2
    densities = np.array([0.24, 0.48, 0.72, 1.00, 1.30, 1.60, 1.88, 2.14])
    traces = []
    for i, n_val in enumerate(densities):
        frac = (n_val - densities[0]) / (densities[-1] - densities[0])
        depth = 0.045 + 0.250 * frac**0.95
        f0 = 2.20 + 0.04 * frac
        gamma = 0.44 + 0.18 * (1.0 - frac * 0.4)
        # Asymmetric wing matching reference
        lorentz = depth / (1.0 + ((freqs - f0) / gamma) ** 2)
        baseline = 1.005 + 0.015 * np.clip((freqs - 2.6) / 1.4, 0, 1) - 0.032 * frac * np.exp(-((freqs - 1.0) / 0.55) ** 2)
        jitter = rng.normal(0.0, 0.004, len(freqs))
        y = baseline - lorentz + jitter
        # Keep endpoints tidy
        y[0] = np.clip(y[0], 0.942, 1.012)
        y[-1] = np.clip(y[-1], 0.988, 1.018)
        traces.append(y)

    # Lorentzian cavity mode background curve (sleek peak matching reference)
    f_fine = np.linspace(1.0, 4.0, 320)
    y_cav = 0.700 + 0.378 / (1.0 + ((f_fine - 2.23) / 0.205) ** 2)
    return freqs, y_n0, densities, traces, f_fine, y_cav


def _build_panel_f_data():
    nf, npf = 160, 160
    freq = np.linspace(1.0, 4.0, nf)
    fp = np.linspace(0.0, 80.0, npf)
    FF, FP = np.meshgrid(freq, fp)

    # Analytical coupled cavity-plasmon response producing a V-shaped dip from top (80 THz)
    f0 = 2.22
    gamma_cav = 0.34 + 0.0022 * FP
    coupling = 0.175 * (FP / 80.0) ** 1.38
    dip = coupling / (1.0 + ((FF - f0) / gamma_cav) ** 2)
    # Subtle side brightening on flanks
    z = 1.008 - dip
    return freq, fp, np.clip(z, 0.75, 1.02)


def _draw_panel_g_field(ax, mode, theme):
    n = 180
    u = np.linspace(-1.0, 1.0, n)
    v = np.linspace(-1.0, 1.0, n)
    XX, YY = np.meshgrid(u, v)

    # Curved electrode boundaries on left & right (smooth concave-outward gap)
    gap_half = 0.31 + 0.25 * (YY / 0.85) ** 2
    in_left_metal = XX < -gap_half
    in_right_metal = XX > gap_half
    in_gap = (~in_left_metal) & (~in_right_metal)

    # Gold outer flange rim behind the black electrode edge
    rim_w = 0.12
    in_left_gold = (XX < -gap_half - rim_w) & (XX > -gap_half - rim_w - 0.36)
    in_right_gold = (XX > gap_half + rim_w) & (XX < gap_half + rim_w + 0.36)

    if mode == "80THz":
        # Strong localization along the two inner electrode walls with paler center bridge
        d_left = np.abs(XX + gap_half)
        d_right = np.abs(XX - gap_half)
        e_wall = np.exp(-(d_left / 0.115) ** 1.7) + np.exp(-(d_right / 0.115) ** 1.7)
        e_bridge = 0.38 * np.exp(-(YY / 0.56) ** 2) * np.exp(-(XX / 0.34) ** 2)
        field = (0.78 * e_wall + e_bridge) * np.exp(-0.55 * (YY / 0.78) ** 4)
        field = np.clip(field, 0.0, 1.0)
    else:
        # No doping: intense hotspot tightly filling the central gap
        d_left = np.abs(XX + gap_half)
        d_right = np.abs(XX - gap_half)
        e_core = np.exp(-(XX / 0.28) ** 2) * np.exp(-(YY / 0.44) ** 2)
        e_edge = 0.85 * (np.exp(-(d_left / 0.10) ** 1.5) + np.exp(-(d_right / 0.10) ** 1.5)) * np.exp(-(YY / 0.65) ** 2)
        field = np.clip(0.55 * e_core + 0.68 * e_edge, 0.0, 1.0)

    # Compose RGB image
    cmap_f = theme["cmap_field"]
    rgb = cmap_f(field)[..., :3].copy()

    # Inside metal: pale gold on outer side, thick black stripe at electrode boundary
    gold_rgb = np.array(to_rgba(theme["c_gold"])[:3])
    rgb[in_left_metal | in_right_metal] = gold_rgb

    # Clip strictly to unit circle
    rad = np.sqrt(XX**2 + YY**2)
    alpha = np.where(rad <= 1.0, 1.0, 0.0)
    rgba = np.dstack([rgb, alpha])

    ax.imshow(rgba, extent=[-1, 1, -1, 1], origin="lower", aspect="equal", zorder=1)

    # Thick crisp black curved electrode stripes matching reference
    ys = np.linspace(-0.98, 0.98, 220)
    xs_r = 0.31 + 0.25 * (ys / 0.85) ** 2
    xs_l = -xs_r
    # Slight elbow shape at top & bottom inside circle
    mask_l = xs_l**2 + ys**2 <= 0.99**2
    mask_r = xs_r**2 + ys**2 <= 0.99**2
    ax.plot(xs_l[mask_l] - 0.02, ys[mask_l], color="#111111", lw=3.8, solid_capstyle="butt", zorder=3)
    ax.plot(xs_r[mask_r] + 0.02, ys[mask_r], color="#111111", lw=3.8, solid_capstyle="butt", zorder=3)

    # Outer gold arc fill clipped inside circle
    circ = Circle((0, 0), 0.995, facecolor="none", edgecolor="#111111", linewidth=1.15, zorder=5)
    ax.add_patch(circ)
    ax.set_xlim(-1.08, 1.08)
    ax.set_ylim(-1.08, 1.08)
    ax.set_aspect("equal")
    ax.axis("off")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202504)
    theme = _make_theme()

    # Exact reference aspect ratio: 2159 / 1561 = 1.3831
    fig = plt.figure(figsize=(11.8, 8.532), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL a: Main 2D Current Map + 3 Band-Structure Insets
    # =========================================================================
    ax_a = fig.add_axes([0.136, 0.562, 0.220, 0.298])
    vbg_a, vtg_a, curr_a = _build_panel_a_data(rng)
    im_a = ax_a.imshow(
        curr_a,
        extent=[vbg_a[0], vbg_a[-1], vtg_a[0], vtg_a[-1]],
        origin="lower",
        aspect="auto",
        cmap=theme["cmap_a"],
        vmin=0.0,
        vmax=3.65,
        interpolation="bilinear",
    )
    ax_a.set_xlim(-2.60, 1.40)
    ax_a.set_ylim(-1.08, 1.62)
    ax_a.set_xticks([-2.5, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0])
    ax_a.set_xticklabels(["−2.5", "−2.0", "−1.5", "−1.0", "−0.5", "0", "0.5", "1.0"], fontsize=7.6)
    ax_a.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
    ax_a.set_yticklabels(["−1.0", "−0.5", "0", "0.5", "1.0", "1.5"], fontsize=7.6)
    ax_a.set_xlabel(r"$V_{\mathrm{BG}}\ (\mathrm{V})$", fontsize=8.8, labelpad=3)
    ax_a.set_ylabel(r"$V_{\mathrm{TG}}\ (\mathrm{V})$", fontsize=8.8, labelpad=3)
    ax_a.tick_params(direction="out", length=3, width=0.8, pad=2.5)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.85)

    # Dashed zoom box in panel a (x: -1.0 to 1.4, y: -1.0 to 1.0)
    zoom_rect = Rectangle(
        (-1.0, -1.0), 2.39, 2.0,
        fill=False, edgecolor="#111111", linestyle=(0, (5, 3.5)), linewidth=1.15, zorder=4,
    )
    ax_a.add_patch(zoom_rect)

    # Highlighted marker dots in panel a
    pt_ins = (-2.50, 1.56)
    pt_met = (1.18, 0.30)
    pt_cnp = (0.30, -0.30)
    for (px, py), col in [
        (pt_ins, theme["c_insulator_dot"]),
        (pt_met, theme["c_metal_dot"]),
        (pt_cnp, theme["c_cnp_dot"]),
    ]:
        ax_a.scatter([px], [py], s=115, facecolor=col, edgecolor="#111111", linewidth=1.25, zorder=7)

    # CNP badge & curved arrow inside panel a
    cnp_box = FancyBboxPatch(
        (-0.08, -0.92), 0.68, 0.25,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        facecolor=theme["c_cnp_box"], edgecolor="#111111", linewidth=0.95, zorder=6,
    )
    ax_a.add_patch(cnp_box)
    ax_a.text(0.26, -0.795, "中性点", fontsize=7.6, color="#111111", ha="center", va="center", zorder=7)
    ax_a.annotate(
        "", xy=(0.24, -0.39), xytext=(0.22, -0.66),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.32", color="#111111", lw=1.0, connectionstyle="arc3,rad=-0.28"),
        zorder=7,
    )

    # Colorbar for panel a
    cax_a = fig.add_axes([0.363, 0.562, 0.011, 0.278])
    cb_a = fig.colorbar(im_a, cax=cax_a)
    cb_a.set_ticks([0, 1, 2, 3])
    cb_a.ax.tick_params(labelsize=7.8, length=2.2, width=0.75, pad=2.5)
    cb_a.outline.set_linewidth(0.75)
    fig.text(0.3685, 0.858, "电流\n(nA)", fontsize=8.3, ha="center", va="bottom", linespacing=1.18)

    # 3 Band-structure inset boxes
    ax_ins = fig.add_axes([0.014, 0.818, 0.080, 0.102])
    _draw_band_inset(ax_ins, "insulator", theme)
    fig.text(0.101, 0.916, "绝缘态：\n无电流", fontsize=8.2, ha="left", va="center", linespacing=1.22)

    ax_sm = fig.add_axes([0.014, 0.478, 0.080, 0.102])
    _draw_band_inset(ax_sm, "semimetal", theme)
    fig.text(0.054, 0.464, "半金属态：\n低电流", fontsize=8.2, ha="center", va="top", linespacing=1.22)

    ax_met = fig.add_axes([0.440, 0.858, 0.080, 0.098])
    _draw_band_inset(ax_met, "metal", theme)
    fig.text(0.480, 0.962, "金属态：\n高电流", fontsize=8.2, ha="center", va="bottom", linespacing=1.20)

    # Curved dashed guide lines connecting band insets to dots in panel a
    c_ins_line = ConnectionPatch(
        xyA=(1.0, 0.42), coordsA=ax_ins.transAxes,
        xyB=pt_ins, coordsB=ax_a.transData,
        linestyle=(0, (4.5, 3.0)), linewidth=1.6, color=theme["c_insulator_dot"],
        connectionstyle="arc3,rad=0.18", zorder=3,
    )
    c_met_line = ConnectionPatch(
        xyA=(0.0, 0.62), coordsA=ax_met.transAxes,
        xyB=pt_met, coordsB=ax_a.transData,
        linestyle=(0, (4.5, 3.0)), linewidth=1.6, color=theme["c_metal_dot"],
        connectionstyle="arc3,rad=0.38", zorder=3,
    )
    c_sm_line = ConnectionPatch(
        xyA=(1.0, 0.95), coordsA=ax_sm.transAxes,
        xyB=pt_cnp, coordsB=ax_a.transData,
        linestyle=(0, (4.5, 3.0)), linewidth=1.6, color=theme["c_cnp_dot"],
        connectionstyle="arc3,rad=-0.12", zorder=3,
    )
    for con in (c_ins_line, c_met_line, c_sm_line):
        fig.add_artist(con)

    # Panel label a
    fig.text(0.008, 0.974, "a", fontsize=11.8, fontweight="bold", ha="left", va="top")

    # =========================================================================
    # PANEL b: Zoomed Transmitted Peak THz Field Map
    # =========================================================================
    ax_b = fig.add_axes([0.448, 0.562, 0.166, 0.214])
    vbg_b, vtg_b, val_b = _build_panel_b_data(rng)
    im_b = ax_b.imshow(
        val_b,
        extent=[vbg_b[0], vbg_b[-1], vtg_b[0], vtg_b[-1]],
        origin="lower",
        aspect="auto",
        cmap=theme["cmap_div"],
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
    )
    ax_b.set_xlim(-1.0, 1.5)
    ax_b.set_ylim(-1.0, 1.0)
    ax_b.set_xticks([-1.0, 0.0, 1.5])
    ax_b.set_xticklabels(["−1.0", "0", "1.5"], fontsize=7.6)
    ax_b.set_yticks([-1.0, 0.0, 1.0])
    ax_b.set_yticklabels(["−1.0", "0", "1.0"], fontsize=7.6)
    ax_b.set_xlabel(r"$V_{\mathrm{BG}}\ (\mathrm{V})$", fontsize=8.8, labelpad=3)
    ax_b.set_ylabel(r"$V_{\mathrm{TG}}\ (\mathrm{V})$", fontsize=8.8, labelpad=2)
    ax_b.tick_params(direction="out", length=3, width=0.8, pad=2.5)
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.85)
    ax_b.set_title("透射太赫兹峰值\n电场强度（归一化）", fontsize=8.8, pad=7, linespacing=1.22)

    cax_b = fig.add_axes([0.620, 0.562, 0.011, 0.214])
    cb_b = fig.colorbar(im_b, cax=cax_b)
    cb_b.set_ticks([0, 1])
    cb_b.ax.tick_params(labelsize=7.8, length=2.2, width=0.75, pad=2.5)
    cb_b.outline.set_linewidth(0.75)

    # Dashed connector lines from panel a zoom box right corners to panel b left corners
    con_top = ConnectionPatch(
        xyA=(1.39, 1.0), coordsA=ax_a.transData,
        xyB=(0.0, 1.0), coordsB=ax_b.transAxes,
        linestyle=(0, (5, 3.5)), linewidth=1.05, color="#111111", zorder=5,
    )
    con_bot = ConnectionPatch(
        xyA=(1.39, -1.0), coordsA=ax_a.transData,
        xyB=(0.0, 0.0), coordsB=ax_b.transAxes,
        linestyle=(0, (5, 3.5)), linewidth=1.05, color="#111111", zorder=5,
    )
    fig.add_artist(con_top)
    fig.add_artist(con_bot)
    fig.text(0.415, 0.834, "b", fontsize=11.8, fontweight="bold", ha="left", va="top")

    # =========================================================================
    # PANEL c: THz Time-Domain Waveform + Peak Zoom Inset
    # =========================================================================
    ax_c = fig.add_axes([0.728, 0.562, 0.252, 0.352])
    t_c, y_cnp, y_dpos = _build_panel_c_data()
    ax_c.plot(t_c, y_dpos, color=theme["c_red_curve"], lw=1.35, label=r"$D > 0,\ n = 0$", zorder=3)
    ax_c.plot(t_c, y_cnp, color=theme["c_blue_curve"], lw=1.35, label="中性点", zorder=4)
    ax_c.set_xlim(-1.18, 2.75)
    ax_c.set_ylim(-1.08, 1.08)
    ax_c.set_xticks([-1, 0, 1, 2])
    ax_c.set_xticklabels(["−1", "0", "1", "2"], fontsize=7.8)
    ax_c.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_c.set_yticklabels(["−1.0", "−0.5", "0", "0.5", "1.0"], fontsize=7.8)
    ax_c.set_xlabel("延迟时间 (ps)", fontsize=8.8, labelpad=3)
    ax_c.set_ylabel("太赫兹电场（归一化）", fontsize=8.8, labelpad=3)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)
    ax_c.tick_params(direction="out", length=3, width=0.8, pad=2.5)
    ax_c.legend(
        loc="lower right", bbox_to_anchor=(0.98, 0.16), frameon=False,
        fontsize=8.6, handlelength=1.1, handletextpad=0.5, labelspacing=0.6,
    )

    # Zoom inset of main peak in panel c
    ax_ci = fig.add_axes([0.902, 0.772, 0.072, 0.118])
    mask_peak = (t_c >= -0.042) & (t_c <= 0.042)
    tp = t_c[mask_peak]
    # Subsample discrete points evenly around peak like real sampling points
    pt_idx = np.linspace(0, len(tp) - 1, 7).astype(int)
    ax_ci.plot(tp, y_dpos[mask_peak], color=theme["c_red_curve"], lw=1.25, zorder=3)
    ax_ci.scatter(tp[pt_idx], y_dpos[mask_peak][pt_idx], s=18, color=theme["c_red_curve"], zorder=4)
    ax_ci.plot(tp, y_cnp[mask_peak], color=theme["c_blue_curve"], lw=1.25, zorder=5)
    ax_ci.scatter(tp[pt_idx], y_cnp[mask_peak][pt_idx], s=18, color=theme["c_blue_curve"], zorder=6)
    ax_ci.set_xlim(-0.036, 0.036)
    ax_ci.set_ylim(0.958, 1.012)
    ax_ci.set_xticks([])
    ax_ci.set_yticks([0.99, 1.00])
    ax_ci.set_yticklabels(["99%", "100%"], fontsize=7.6)
    ax_ci.spines["top"].set_visible(False)
    ax_ci.spines["right"].set_visible(False)
    ax_ci.spines["left"].set_linewidth(0.8)
    ax_ci.spines["bottom"].set_linewidth(0.8)
    ax_ci.tick_params(direction="out", length=2.4, width=0.75, pad=2)
    ax_ci.annotate(
        "", xy=(0.0, 1.002), xytext=(0.0, 1.014),
        arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.25", color="#111111", lw=0.9),
        annotation_clip=False,
    )

    con_c1 = ConnectionPatch(
        xyA=(0.01, 1.00), coordsA=ax_c.transData,
        xyB=(0.0, 1.0), coordsB=ax_ci.transAxes,
        linestyle=(0, (4.5, 3.0)), linewidth=0.95, color="#111111", zorder=2,
    )
    con_c2 = ConnectionPatch(
        xyA=(0.01, 0.96), coordsA=ax_c.transData,
        xyB=(0.0, 0.0), coordsB=ax_ci.transAxes,
        linestyle=(0, (4.5, 3.0)), linewidth=0.95, color="#111111", zorder=2,
    )
    fig.add_artist(con_c1)
    fig.add_artist(con_c2)
    fig.text(0.688, 0.946, "c", fontsize=11.8, fontweight="bold", ha="left", va="top")

    # =========================================================================
    # PANEL d: THz Transmission Contourf vs Frequency & Carrier Density
    # =========================================================================
    ax_d = fig.add_axes([0.056, 0.072, 0.220, 0.285])
    freq_d, dens_d, z_d = _build_panel_d_data(rng)
    levels_d = np.linspace(0.68, 1.07, 19)
    cf_d = ax_d.contourf(freq_d, dens_d, z_d, levels=levels_d, cmap=theme["cmap_div"], vmin=0.68, vmax=1.07, extend="both")
    ax_d.axhline(0.0, color="#FFFFFF", linestyle=(0, (7, 5)), linewidth=1.35, zorder=4)
    ax_d.text(1.22, -0.15, "中性点", fontsize=8.3, color="#FFFFFF", ha="left", va="center", zorder=5)
    ax_d.text(5.72, 1.94, "5 K", fontsize=8.6, color="#FFFFFF", ha="right", va="center", zorder=5)
    ax_d.set_xlim(1.0, 6.0)
    ax_d.set_ylim(-0.40, 2.15)
    ax_d.set_xticks([1, 2, 3, 4, 5, 6])
    ax_d.set_xticklabels(["1", "2", "3", "4", "5", "6"], fontsize=7.8)
    ax_d.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax_d.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0"], fontsize=7.8)
    ax_d.set_xlabel("频率 (THz)", fontsize=8.8, labelpad=3)
    ax_d.set_ylabel(r"载流子密度 ($10^{12}\ \mathrm{cm}^{-2}$)", fontsize=8.8, labelpad=3)
    ax_d.tick_params(direction="out", length=3, width=0.8, pad=2.5)
    for sp in ax_d.spines.values():
        sp.set_linewidth(0.85)

    cax_d = fig.add_axes([0.283, 0.072, 0.011, 0.285])
    cb_d = fig.colorbar(cf_d, cax=cax_d, ticks=[0.68, 1.07])
    cb_d.ax.set_yticklabels(["0.68", "1.07"], fontsize=7.8)
    cb_d.ax.tick_params(length=0, pad=3)
    cb_d.outline.set_linewidth(0.75)
    fig.text(0.2885, 0.369, "太赫兹\n透射率", fontsize=8.3, ha="center", va="bottom", linespacing=1.18)
    fig.text(0.008, 0.405, "d", fontsize=11.8, fontweight="bold", ha="left", va="top")

    # =========================================================================
    # PANEL e: THz Transmission Spectra + Cavity Mode Resonance
    # =========================================================================
    ax_e = fig.add_axes([0.394, 0.072, 0.138, 0.285])
    freqs_e, y_n0, densities_e, traces_e, f_fine, y_cav = _build_panel_e_data(rng)

    # Vertical fading fill under cavity mode Lorentzian
    xg_e, yg_e = np.meshgrid(np.linspace(1.0, 4.0, 220), np.linspace(0.68, 1.11, 140))
    yc_g = 0.700 + 0.378 / (1.0 + ((xg_e - 2.23) / 0.205) ** 2)
    mask_e = yg_e <= yc_g
    fade_e = np.clip((yg_e - 0.68) / (yc_g - 0.68 + 1e-6), 0.0, 1.0)
    rgba_e = np.zeros((*xg_e.shape, 4))
    rgb_cav = to_rgba(theme["c_cavity"])[:3]
    rgba_e[..., 0] = rgb_cav[0]
    rgba_e[..., 1] = rgb_cav[1]
    rgba_e[..., 2] = rgb_cav[2]
    rgba_e[..., 3] = np.where(mask_e, 0.56 * fade_e**1.4, 0.0)
    ax_e.imshow(rgba_e, extent=[1.0, 4.0, 0.68, 1.11], origin="lower", aspect="auto", zorder=1)
    ax_e.plot(f_fine, y_cav, color=theme["c_cavity"], lw=1.45, zorder=2)

    # n = 0 gray trace
    ax_e.plot(freqs_e, y_n0, color="#666666", lw=0.85, zorder=3)
    ax_e.scatter(freqs_e, y_n0, s=13, facecolor="#EFEFEF", edgecolor="#222222", linewidth=0.55, zorder=4)
    ax_e.text(1.52, 1.055, r"$n = 0$", fontsize=8.0, color="#111111", ha="center", va="bottom")

    # Density-dependent blue series
    n_tr = len(traces_e)
    for i, y_tr in enumerate(traces_e):
        col = theme["cmap_series"](i / (n_tr - 1))
        ax_e.plot(freqs_e, y_tr, color=col, lw=1.05, zorder=5 + i * 0.1)
        ax_e.scatter(freqs_e, y_tr, s=15, facecolor=col, edgecolor="#111111", linewidth=0.45, zorder=6 + i * 0.1)

    # Vertical arrow showing increasing carrier density
    ax_e.annotate(
        "", xy=(3.55, 0.735), xytext=(3.55, 1.032),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color=theme["c_arrow_e"], lw=1.7),
        zorder=10,
    )
    ax_e.text(3.40, 1.072, "0.24×\n" + r"$10^{12}\ \mathrm{cm}^{-2}$", fontsize=7.5, ha="right", va="center", linespacing=1.18, zorder=11)
    ax_e.text(3.43, 0.706, "2.14×\n" + r"$10^{12}\ \mathrm{cm}^{-2}$", fontsize=7.5, ha="right", va="center", linespacing=1.18, zorder=11)

    # Cavity mode label + short vertical tick pointing to peak
    ax_e.plot([2.23, 2.23], [1.080, 1.122], color="#111111", lw=0.85, clip_on=False)
    ax_e.text(2.23, 1.128, "谐振腔\n模式", fontsize=8.2, ha="center", va="bottom", linespacing=1.12, clip_on=False)

    ax_e.set_xlim(1.0, 4.0)
    ax_e.set_ylim(0.67, 1.12)
    ax_e.set_xticks([1, 2, 3, 4])
    ax_e.set_xticklabels(["1", "2", "3", "4"], fontsize=7.8)
    ax_e.set_yticks([0.7, 0.8, 0.9, 1.0, 1.1])
    ax_e.set_yticklabels(["0.7", "0.8", "0.9", "1.0", "1.1"], fontsize=7.8)
    ax_e.set_xlabel("频率 (THz)", fontsize=8.8, labelpad=3)
    ax_e.set_ylabel("太赫兹透射率", fontsize=8.8, labelpad=3)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.85)
    ax_e.spines["bottom"].set_linewidth(0.85)
    ax_e.tick_params(direction="out", length=3, width=0.8, pad=2.5)
    fig.text(0.352, 0.405, "e", fontsize=11.8, fontweight="bold", ha="left", va="top")

    # =========================================================================
    # PANEL f: Simulated Transmission Map vs Plasma Frequency
    # =========================================================================
    ax_f = fig.add_axes([0.620, 0.072, 0.145, 0.285])
    freq_f, fp_f, z_f = _build_panel_f_data()
    levels_f = np.linspace(0.75, 1.02, 20)
    cf_f = ax_f.contourf(freq_f, fp_f, z_f, levels=levels_f, cmap=theme["cmap_div"], vmin=0.75, vmax=1.02, extend="both")
    ax_f.set_xlim(1.0, 4.0)
    ax_f.set_ylim(0, 80)
    ax_f.set_xticks([1, 2, 3, 4])
    ax_f.set_xticklabels(["1", "2", "3", "4"], fontsize=7.8)
    ax_f.set_yticks([0, 20, 40, 60, 80])
    ax_f.set_yticklabels(["0", "20", "40", "60", "80"], fontsize=7.8)
    ax_f.set_xlabel("频率 (THz)", fontsize=8.8, labelpad=3)
    ax_f.set_ylabel("等离激元频率 (THz)", fontsize=8.8, labelpad=3)
    ax_f.tick_params(direction="out", length=3, width=0.8, pad=2.5)
    for sp in ax_f.spines.values():
        sp.set_linewidth(0.85)

    cax_f = fig.add_axes([0.772, 0.072, 0.011, 0.285])
    cb_f = fig.colorbar(cf_f, cax=cax_f, ticks=[0.75, 1.02])
    cb_f.ax.set_yticklabels(["0.75", "1.02"], fontsize=7.8)
    cb_f.ax.tick_params(length=0, pad=3)
    cb_f.outline.set_linewidth(0.75)
    fig.text(0.7775, 0.369, "太赫兹\n透射率", fontsize=8.3, ha="center", va="bottom", linespacing=1.18)
    fig.text(0.578, 0.405, "f", fontsize=11.8, fontweight="bold", ha="left", va="top")

    # =========================================================================
    # PANEL g: Bowtie Cavity Schematic & Near-Field Distribution Maps
    # =========================================================================
    ax_g_cav = fig.add_axes([0.828, 0.130, 0.064, 0.195])
    ax_g_cav.set_xlim(-1.15, 1.15)
    ax_g_cav.set_ylim(-1.90, 1.90)
    ax_g_cav.set_aspect("equal")
    ax_g_cav.axis("off")

    gold_rect = Rectangle((-0.88, -1.52), 1.76, 3.04, facecolor=theme["c_gold"], edgecolor="#111111", lw=1.05, zorder=1)
    ax_g_cav.add_patch(gold_rect)
    # Bowtie opposing white triangles
    tri_top = Polygon([(-0.62, 1.25), (0.62, 1.25), (0.0, 0.03)], closed=True, facecolor="#FFFFFF", edgecolor="#111111", lw=0.95, zorder=2)
    tri_bot = Polygon([(-0.62, -1.25), (0.62, -1.25), (0.0, -0.03)], closed=True, facecolor="#FFFFFF", edgecolor="#111111", lw=0.95, zorder=2)
    ax_g_cav.add_patch(tri_top)
    ax_g_cav.add_patch(tri_bot)
    # Translucent gray dashed zoom circle
    gap_circ = Circle((0.0, 0.0), 0.38, facecolor="#888888", alpha=0.58, edgecolor="none", zorder=3)
    gap_edge = Circle((0.0, 0.0), 0.38, facecolor="none", edgecolor="#111111", lw=0.85, linestyle=(0, (3, 2)), zorder=4)
    ax_g_cav.add_patch(gap_circ)
    ax_g_cav.add_patch(gap_edge)
    ax_g_cav.text(0.0, 1.68, "谐振腔", fontsize=8.6, ha="center", va="bottom", color="#111111")

    # Top circular field plot: 80 THz
    ax_g_top = fig.add_axes([0.892, 0.232, 0.098, 0.136])
    _draw_panel_g_field(ax_g_top, "80THz", theme)
    fig.text(0.941, 0.371, "80 THz", fontsize=8.6, ha="center", va="bottom", color="#111111")

    # Bottom circular field plot: No doping
    ax_g_bot = fig.add_axes([0.892, 0.068, 0.098, 0.136])
    _draw_panel_g_field(ax_g_bot, "nodoping", theme)
    fig.text(0.941, 0.062, "无掺杂", fontsize=8.6, ha="center", va="top", color="#111111")

    # Dashed zoom lines from gray circle in cavity to left edge of the two field circles
    cg_top = ConnectionPatch(
        xyA=(0.24, 0.29), coordsA=ax_g_cav.transData,
        xyB=(-0.92, 0.36), coordsB=ax_g_top.transData,
        linestyle=(0, (4.5, 3.0)), linewidth=1.0, color="#111111", zorder=2,
    )
    cg_bot = ConnectionPatch(
        xyA=(0.24, -0.29), coordsA=ax_g_cav.transData,
        xyB=(-0.92, -0.36), coordsB=ax_g_bot.transData,
        linestyle=(0, (4.5, 3.0)), linewidth=1.0, color="#111111", zorder=2,
    )
    fig.add_artist(cg_top)
    fig.add_artist(cg_bot)
    fig.text(0.816, 0.405, "g", fontsize=11.8, fontweight="bold", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
