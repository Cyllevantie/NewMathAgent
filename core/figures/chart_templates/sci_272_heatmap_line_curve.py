import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_theme:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#521882", "#B83272", "#F48A69", "#8E7A9A"]
        c_purple = pal[0]
        c_magenta = pal[1]
        c_coral = pal[2]
        c_band = pal[1]
        c_grey = "#786584"
    else:
        c_purple = "#561487"
        c_magenta = "#B83372"
        c_coral = "#F68C6B"
        c_band = "#A5367B"
        c_grey = "#888488"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap_c = plt.get_cmap(cmap_name)
        cmap_d = plt.get_cmap(cmap_name)
    else:
        cmap_c = plt.get_cmap("magma")
        cmap_d = plt.get_cmap("magma")
    return c_purple, c_magenta, c_coral, c_band, c_grey, cmap_c, cmap_d


def _build_panel_c_and_d():
    rng = np.random.default_rng(202604)

    # Grid matching original panel c: eps_J in [0.08, 0.74] (top=0.08, bottom=0.74), tau_J in [0, 300] ns
    n_eps = 220
    n_tau = 450
    eps_j = np.linspace(0.08, 0.74, n_eps)
    tau_j = np.linspace(0.0, 300.0, n_tau)
    T, E = np.meshgrid(tau_j, eps_j)

    # Exchange frequency Omega(eps_J) in MHz -> f in GHz = MHz / 1000
    # Calibrated carefully to match both fringe spacing in (c) and glowing ridge in (d)
    omega_mhz = 285.0 * np.exp(-(eps_j - 0.10) / 0.180)
    # Slight realistic curvature at high eps_J so at 0.7 meV it sits ~10-12 MHz
    omega_mhz = omega_mhz + 2.8
    F = omega_mhz[:, None] * 1e-3  # cycles per ns

    # Coherence time T2*(eps_J) in ns (shorter at small eps_J, longer around 0.5-0.65)
    t2_ns = 30.0 + 390.0 * np.exp(-((eps_j - 0.56) / 0.30) ** 2)
    T2 = t2_ns[:, None]

    # Baseline rises subtly toward higher eps_J (giving darker top, warmer coral-magenta bottom)
    baseline = 0.215 + 0.085 * ((eps_j - 0.08) / 0.66) ** 0.85
    # Oscillation amplitude slightly higher at intermediate/larger eps_J
    amp = 0.115 + 0.045 * np.sin(np.pi * np.clip((eps_j - 0.08) / 0.66, 0, 1))
    amp = amp[:, None] * (1.0 - 0.18 * (T / 300.0))

    # Realistic slight phase & Gaussian envelope decay
    phase = 2.0 * np.pi * F * T + 0.15
    env = np.exp(-((T / (T2 * 0.92)) ** 1.65))
    # Add small residual slow oscillation tail so fringes remain subtly visible across panel c
    tail = 0.28 * np.exp(-T / 360.0)
    osc = amp * (0.72 * env + tail) * np.cos(phase)

    # Pixel-level readout noise + gentle horizontal band jitter like experimental data
    noise = rng.normal(0.0, 0.048, size=(n_eps, n_tau))
    row_jitter = rng.normal(0.0, 0.011, size=(n_eps, 1))
    # Slightly softer contrast toward bottom and right for authentic experimental texture
    baseline = 0.210 + 0.105 * ((eps_j - 0.08) / 0.66) ** 0.90
    amp = (0.098 + 0.036 * np.sin(np.pi * np.clip((eps_j - 0.08) / 0.66, 0, 1)))[:, None] * (1.0 - 0.24 * (T / 300.0))
    osc = amp * (0.68 * env + 0.25 * np.exp(-T / 320.0)) * np.cos(phase)
    Z_c = np.clip(baseline[:, None] + osc + noise + row_jitter, 0.0, 0.50)

    # Panel d: real FFT along tau_J with zero-padding and gentle windowing
    dt_ns = tau_j[1] - tau_j[0]
    n_fft = 2048
    win = np.hanning(n_tau)[None, :]
    Z_for_fft = (Z_c - 0.19) * win
    fft_vals = np.abs(np.fft.rfft(Z_for_fft, n=n_fft, axis=1))
    freqs_mhz = np.fft.rfftfreq(n_fft, d=dt_ns) * 1e3

    f_mask = freqs_mhz <= 300.0
    freqs_crop = freqs_mhz[f_mask]
    Z_d = fft_vals[:, f_mask]

    # Sharper, thinner experimental ridge matching original panel d (magenta-coral ridge, dark purple noise)
    Z_d = Z_d / (np.percentile(Z_d[:, freqs_crop > 10], 99.9) + 1e-12)
    Z_d = np.clip(Z_d, 0.0, 1.0)
    # Stronger power attenuation away from peak so line stays razor-thin like original
    Z_d = Z_d ** 1.45
    dc_mask = freqs_crop < 3.5
    Z_d[:, dc_mask] = np.clip(Z_d[:, dc_mask] * 0.42, 0.0, 0.98)
    notch = (freqs_crop >= 3.5) & (freqs_crop < 14.0)
    Z_d[:, notch] *= 0.72

    # Thin ridge enhancement tapering off cleanly toward high frequency (eps_J -> 0.12)
    f_ridge_dist = np.abs(freqs_crop[None, :] - omega_mhz[:, None])
    ridge_scale = np.clip((eps_j - 0.10) / 0.50, 0.08, 1.0)[:, None]
    ridge_boost = 0.48 * ridge_scale * np.exp(-0.5 * (f_ridge_dist / 1.35) ** 2)
    # Attenuate peak brightness at top (high freq) so it fades subtly to magenta-purple
    top_fade = np.clip((eps_j - 0.085) / 0.08, 0.0, 1.0)[:, None]
    bg_tex = rng.normal(0.085, 0.018, Z_d.shape)
    Z_d = np.clip((Z_d * 0.72 + ridge_boost) * (0.20 + 0.80 * top_fade) + bg_tex, 0.0, 0.98)
    # Crisp bright DC bar at very left edge + narrow dark seam
    Z_d[:, freqs_crop < 2.2] = np.clip(
        0.78 * np.linspace(0.45, 0.95, n_eps)[:, None] + rng.normal(0.0, 0.04, (n_eps, np.sum(freqs_crop < 2.2))),
        0.0, 0.98,
    )
    seam = (freqs_crop >= 2.2) & (freqs_crop < 5.5)
    Z_d[:, seam] = np.clip(Z_d[:, seam] * 0.25 + 0.04, 0.0, 1.0)

    return eps_j, tau_j, Z_c, freqs_crop, Z_d


def _build_right_column_data():
    rng = np.random.default_rng(202607)

    # Panel e: J / Delta E_z vs eps (meV)
    eps_e = np.linspace(0.17, 1.05, 34)
    j_ratio_true = 16.0 * np.exp(-(eps_e - 0.17) / 0.165) + 0.35 * np.exp(-(eps_e - 0.17) / 0.85)
    j_ratio = np.maximum(0.22, j_ratio_true + rng.normal(0.0, 0.10, size=eps_e.shape))
    j_ratio[0] = 16.0
    j_err = 0.09 * j_ratio + 0.08
    j_err[0] = 2.0
    j_err[1] = 1.5
    j_err[2] = 1.1

    # Panel f: T2* (ns) vs eps (meV)
    eps_f = np.concatenate([
        np.linspace(0.17, 0.50, 22),
        np.linspace(0.51, 1.08, 42),
    ])
    # Smooth dashed model curve
    eps_fit = np.linspace(0.16, 1.08, 120)
    t2_fit = np.where(
        eps_fit <= 0.58,
        55.0 + 360.0 * np.exp(-((eps_fit - 0.58) / 0.22) ** 2),
        285.0 + 130.0 * np.exp(-((eps_fit - 0.58) / 0.18) ** 2),
    )

    # Scattered data points matching original shape (sharp rise, tall peak ~550-600 at ~0.55, plateau 300-460)
    t2_base = np.where(
        eps_f <= 0.55,
        22.0 + 485.0 * ((eps_f - 0.17) / 0.38) ** 1.45,
        325.0 + 150.0 * np.exp(-((eps_f - 0.55) / 0.19) ** 2),
    )
    scatter = np.where(eps_f < 0.42, rng.normal(0.0, 12.0, eps_f.shape), rng.normal(0.0, 46.0, eps_f.shape))
    t2_data = np.clip(t2_base + scatter, 20.0, 595.0)
    # One prominent high peak point near 0.56 matching the reference
    idx_pk = np.argmin(np.abs(eps_f - 0.56))
    t2_data[idx_pk] = 550.0
    t2_err = np.where(eps_f < 0.42, 8.0 + 18.0 * (eps_f - 0.17) / 0.25, rng.uniform(22.0, 55.0, eps_f.shape))
    t2_err[idx_pk] = 75.0

    # Shaded uncertainty band for model in [0.54, 1.08]
    band_eps = np.linspace(0.54, 1.08, 60)
    band_center = 315.0 + 105.0 * np.exp(-((band_eps - 0.58) / 0.22) ** 2)
    band_half = 85.0 + 18.0 * ((band_eps - 0.54) / 0.54)
    band_lo = band_center - band_half
    band_hi = band_center + band_half

    # Panel g: Q = T2* * Omega vs eps (meV)
    eps_g = eps_f.copy()
    q_base = np.where(
        eps_g <= 0.55,
        4.6 + 6.9 * ((eps_g - 0.17) / 0.38) ** 0.78,
        3.4 + 2.9 * np.exp(-((eps_g - 0.62) / 0.32) ** 2),
    )
    q_noise = np.where(eps_g < 0.42, rng.normal(0.0, 0.35, eps_g.shape), rng.normal(0.0, 0.85, eps_g.shape))
    q_data = np.clip(q_base + q_noise, 2.8, 13.0)
    # Sharp dip/drop just after 0.55-0.60 as seen in original
    q_data[(eps_g > 0.58) & (eps_g < 0.66)] -= 0.7
    q_data[0] = 3.9
    q_data[idx_pk] = 12.6
    q_err = np.where(eps_g < 0.42, 0.25, rng.uniform(0.35, 1.05, eps_g.shape))
    q_err[idx_pk] = 1.4

    return (
        eps_e, j_ratio, j_err,
        eps_f, t2_data, t2_err, eps_fit, t2_fit, band_eps, band_lo, band_hi,
        eps_g, q_data, q_err,
    )


def main():
    c_purple, c_magenta, c_coral, c_band, c_grey, cmap_c, cmap_d = _resolve_colors()

    fig = plt.figure(figsize=(11.95, 6.42), facecolor="#FFFFFF")

    # Explicit normalized axes matching reference layout (1779x934, ar=1.905)
    ax_a = fig.add_axes([0.056, 0.562, 0.245, 0.388])
    ax_b = fig.add_axes([0.056, 0.105, 0.245, 0.335])
    ax_c = fig.add_axes([0.384, 0.542, 0.386, 0.408])
    ax_d = fig.add_axes([0.384, 0.105, 0.386, 0.295])
    ax_e = fig.add_axes([0.870, 0.760, 0.118, 0.190])
    ax_f = fig.add_axes([0.870, 0.432, 0.118, 0.195])
    ax_g = fig.add_axes([0.870, 0.105, 0.118, 0.195])

    # ---------------- Panel a: Energy Level Diagram ----------------
    eps_a = np.linspace(-0.5, 10.0, 400)
    # Two-level anti-crossing curve in dimensionless units (E/tc vs eps/tc)
    # S(0,2)-S(1,1) hybridized lower curve & polarized states
    e_s02 = -0.5 * eps_a
    e_mid_lower = -0.5 * (eps_a + np.sqrt((eps_a - 0.5) ** 2 + 4.0 * 1.15 ** 2)) + 0.12
    # Adjust slightly so lines cross/separate cleanly just like reference
    e_ud = -0.5 * (eps_a + 0.18) + 0.22 * np.exp(-np.maximum(eps_a, -0.5) / 2.2) - 0.08
    e_du = e_ud - 0.34 * np.exp(-((eps_a - 1.6) / 3.2) ** 2) - 0.06
    # Better parametric fit to match exact curve slopes in reference panel a:
    e_up_state = -0.52 * eps_a + 0.05 + 0.28 * (1.0 - np.tanh((eps_a - 0.2) / 1.8)) * 0.5
    e_dn_state = -0.52 * eps_a - 0.02 - 0.50 / (1.0 + np.exp((eps_a - 2.3) / 1.6)) * 0.95
    # Tune at eps=0 (both near -1.2), eps=2 (split around -1.4 and -1.8), eps=9 (both near -4.4)
    e_s_hyb = -0.5 * (eps_a + np.sqrt(eps_a ** 2 + 4.0)) - 0.05  # at 0 -> -1.05, at 10 -> -5.25 (too steep)
    # Clean linear asymptotic slope = -0.46, plus smooth anti-crossing bend near eps=0
    base_line = -0.46 * eps_a - 0.35
    e_tplus = -0.46 * eps_a + 2.62
    e_tminus = -0.46 * eps_a - 2.95
    e_ud = -0.46 * eps_a + 0.08 - 0.42 * np.exp(-((eps_a + 0.1) / 1.7) ** 2)
    e_du = -0.46 * eps_a - 0.05 - 0.80 * np.exp(-((eps_a - 0.15) / 2.25) ** 2)
    # Ensure e_du dips smoothly below e_ud near S, peaks splitting J(eps) around eps=1.5..3.0, and converges near P (8.7)
    j_split = 0.42 * np.exp(-((eps_a - 2.2) / 2.4) ** 2) + 0.04
    e_ud = -0.45 * eps_a - 0.26 - 0.45 * np.exp(-((eps_a + 0.4) / 1.9) ** 2)
    e_du = e_ud - j_split
    # Shift so eps=0 sits near -1.15 and eps=8.7 sits near -4.35
    e_ud = -0.44 * eps_a - 0.48 + 0.18 * (eps_a / 10.0)
    e_du = e_ud - (0.36 * np.exp(-((eps_a - 2.5) / 2.5) ** 2) + 0.03)
    # Slight upward bend near eps=0 for the top-left curve T_+? No, T_+ and T_- are straight lines.
    e_ud = np.where(eps_a < 0.0, e_ud + 0.02 * eps_a ** 2, e_ud)
    # Exact check of y positions in reference panel a:
    # At x=0: T_+ ~ 0.15, S ~ -1.15, T_- ~ -2.9
    # At x=4: T_+ ~ -1.8, mid ~ -2.2, T_- ~ -4.8
    # At x=10: T_+ ~ -1.45?? WAIT look closely at panel a!
    # At x=4.5, T_+ is around +0.55? No: top y is ~1.1!
    # T_+ goes from (x=4.5, y=1.1) down to (x=10, y=-1.35) -> slope = -0.45!
    # T_- goes from (x=-0.5, y=-2.6) down to (x=4.2, y=-5.0) -> slope = -0.51!
    # Upper middle (purple |\uparrow\downarrow>) goes from (x=-0.5, y=0.2) down to (x=10, y=-4.95) -> slope = -0.49!
    # Lower middle (coral |\downarrow\uparrow>) starts around (x=0, y=-1.2), smoothly bends down and approaches |\uparrow\downarrow> near P (x=8.7, y=-4.35)!
    e_tplus = -0.44 * eps_a + 3.05
    e_tminus = -0.48 * eps_a - 2.95
    e_ud = -0.49 * eps_a - 0.05
    e_du = -0.49 * eps_a - 0.05 - 0.98 * np.exp(-((eps_a - 0.0) / 1.95) ** 2) - 0.24 * np.exp(-((eps_a - 2.6) / 2.6) ** 2)
    # Make e_du strictly merge near x=9
    e_du = np.minimum(e_du, e_ud - 0.03)

    ax_a.axvline(0.0, color="#A8A4A6", linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
    ax_a.plot(eps_a, e_tplus, color=c_purple, linewidth=2.6, zorder=2)
    ax_a.plot(eps_a, e_tminus, color=c_purple, linewidth=2.6, zorder=2)
    ax_a.plot(eps_a, e_ud, color=c_purple, linewidth=2.5, zorder=3)
    ax_a.plot(eps_a, e_du, color=c_coral, linewidth=2.6, zorder=4)

    # Circle markers on the lower curve: S, grey, J, grey, P
    for xm, lbl, ec, tc, fs, lw in [
        (0.0, "S", "#1A1A1A", "#1A1A1A", 9.5, 1.3),
        (1.25, "", "#8C888B", "none", 0, 1.4),
        (1.85, "J", "#1A1A1A", "#1A1A1A", 9.5, 1.3),
        (2.45, "", "#8C888B", "none", 0, 1.4),
        (8.72, "P", "#1A1A1A", "#1A1A1A", 9.5, 1.3),
    ]:
        ym = float(np.interp(xm, eps_a, e_du))
        ax_a.scatter([xm], [ym], s=180 if lbl else 160, facecolors="#FFFFFF" if lbl else "none",
                     edgecolors=ec, linewidths=lw, zorder=6 if lbl else 5)
        if lbl:
            ax_a.text(xm, ym - 0.03, lbl, ha="center", va="center", fontsize=fs,
                      fontweight="normal", color=tc, zorder=7)

    # J(eps) vertical opposing arrows at x = 3.25
    xj = 3.25
    yu = float(np.interp(xj, eps_a, e_ud))
    yl = float(np.interp(xj, eps_a, e_du))
    ax_a.annotate("", xy=(xj, yu), xytext=(xj, yu + 0.95),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, mutation_scale=8))
    ax_a.annotate("", xy=(xj, yl), xytext=(xj, yl - 0.95),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, mutation_scale=8))
    ax_a.text(xj + 0.22, 0.5 * (yu + yl) + 0.42, r"$J(\varepsilon)$", fontsize=9.8,
              color="#111111", ha="left", va="center")

    # State labels rotated along true visual slopes (aspect-corrected)
    ax_a.text(6.65, 0.62, r"$T_+(1,1) = |\uparrow\uparrow\rangle$", color=c_purple,
              fontsize=9.3, rotation=-31.5, ha="center", va="center")
    ax_a.text(2.10, -3.38, r"$T_-(1,1) = |\downarrow\downarrow\rangle$", color=c_purple,
              fontsize=9.3, rotation=-33.5, ha="center", va="center")
    ax_a.text(7.48, -3.14, r"$|\uparrow\downarrow\rangle$", color=c_purple,
              fontsize=9.3, rotation=-33.5, ha="center", va="center")
    ax_a.text(6.35, -3.72, r"$|\downarrow\uparrow\rangle$", color=c_coral,
              fontsize=9.3, rotation=-33.5, ha="center", va="center")

    ax_a.set_xlim(-0.5, 10.0)
    ax_a.set_ylim(-5.0, 1.35)
    ax_a.set_xticks([0, 2, 4, 6, 8, 10])
    ax_a.set_yticks([-4, -2, 0])
    ax_a.set_xlabel(r"失谐量, $\varepsilon/t_{\mathrm{c}}$", fontsize=10.5, labelpad=4)
    ax_a.set_ylabel(r"能量, $E/t_{\mathrm{c}}$", fontsize=10.5, labelpad=4)
    ax_a.tick_params(labelsize=9.0, direction="out", length=3.5, width=0.8)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # ---------------- Panel b: Pulse Sequence Diagram ----------------
    ax_b.set_xlim(0.0, 10.4)
    ax_b.set_ylim(-0.35, 1.55)
    ax_b.axis("off")

    # Vertical and horizontal arrows
    ax_b.annotate("", xy=(0.18, 1.50), xytext=(0.18, -0.25),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=11))
    ax_b.annotate("", xy=(10.25, -0.25), xytext=(0.18, -0.25),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=11))
    ax_b.text(-0.22, 0.72, r"$V_{\mathrm{G}_2}$", fontsize=10.5, ha="right", va="center")
    ax_b.text(5.2, -0.35, "时间", fontsize=10.5, ha="center", va="top")

    # Dashed baseline under pulse, solid outside
    ax_b.plot([0.18, 1.65], [0.18, 0.18], color="#111111", lw=1.9)
    ax_b.plot([1.65, 7.65], [0.18, 0.18], color="#111111", lw=1.5, linestyle=(0, (2.2, 2.2)))
    ax_b.plot([7.65, 9.95], [0.18, 0.18], color="#111111", lw=1.9)

    # Pulse waveform: S -> ramp P -> step J -> step P -> ramp M
    ax_b.plot([1.65, 3.25], [0.18, 1.25], color=c_coral, lw=2.2, solid_capstyle="round")
    ax_b.plot([3.25, 3.45], [1.25, 1.25], color="#111111", lw=2.0)
    ax_b.plot([3.45, 3.45], [1.25, 0.74], color="#111111", lw=2.0)
    ax_b.plot([3.45, 5.45], [0.74, 0.74], color="#111111", lw=2.0)
    ax_b.plot([5.45, 5.45], [0.74, 1.25], color="#111111", lw=2.0)
    ax_b.plot([5.45, 5.65], [1.25, 1.25], color="#111111", lw=2.0)
    ax_b.plot([5.65, 7.65], [1.25, 0.18], color=c_coral, lw=2.2, solid_capstyle="round")

    # Labels S, P, J, P, M, eps=0, (1,1), (0,2)
    ax_b.text(-0.02, 0.18, r"$\varepsilon = 0$", fontsize=9.8, ha="right", va="center")
    ax_b.text(1.05, 0.25, "S", fontsize=10.5, ha="center", va="bottom")
    ax_b.text(3.32, 1.32, "P", fontsize=10.5, ha="center", va="bottom")
    ax_b.text(4.45, 0.80, "J", fontsize=10.5, ha="center", va="bottom")
    ax_b.text(5.58, 1.32, "P", fontsize=10.5, ha="center", va="bottom")
    ax_b.text(7.92, 0.24, "M", fontsize=10.5, ha="center", va="bottom")
    ax_b.text(9.10, 0.26, "(1,1)", fontsize=9.8, ha="center", va="bottom")
    ax_b.text(9.10, 0.10, "(0,2)", fontsize=9.8, ha="center", va="top")

    # tau_J double-headed arrow under J plateau
    ax_b.annotate("", xy=(5.42, 0.56), xytext=(3.48, 0.56),
                  arrowprops=dict(arrowstyle="<->", color="#111111", lw=1.0, mutation_scale=9))
    ax_b.text(4.45, 0.49, r"$\tau_{\mathrm{J}}$", fontsize=10.2, ha="center", va="top")

    # ---------------- Panels c & d: 2D Oscillation Heatmap & FFT ----------------
    eps_j, tau_j, Z_c, freqs_crop, Z_d = _build_panel_c_and_d()

    im_c = ax_c.imshow(
        Z_c,
        aspect="auto",
        origin="upper",
        extent=[0.0, 300.0, 0.74, 0.08],
        cmap=cmap_c,
        vmin=0.0,
        vmax=0.50,
        interpolation="bilinear",
    )
    ax_c.set_xlim(0, 300)
    ax_c.set_ylim(0.74, 0.08)
    ax_c.set_xticks([0, 50, 100, 150, 200, 250, 300])
    ax_c.set_yticks([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
    ax_c.set_xlabel(r"$\tau_{\mathrm{J}}$ (ns)", fontsize=10.5, labelpad=4)
    ax_c.set_ylabel(r"$\varepsilon_{\mathrm{J}}$ (meV)", fontsize=10.5, labelpad=4)
    ax_c.tick_params(labelsize=9.0, direction="out", length=3.5, width=0.8)
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Inset colorbar for panel c
    cax_c = fig.add_axes([0.652, 0.840, 0.106, 0.025])
    cb_c = fig.colorbar(im_c, cax=cax_c, orientation="horizontal")
    cb_c.set_ticks([0.0, 0.5])
    cb_c.set_ticklabels(["0", "0.5"])
    cb_c.outline.set_edgecolor("#FFFFFF")
    cb_c.outline.set_linewidth(0.7)
    cax_c.xaxis.set_ticks_position("top")
    cax_c.tick_params(axis="x", colors="#FFFFFF", labelsize=8.6, length=2.0, pad=1.8, width=0.7)
    cax_c.set_title(r"$\Delta\Phi/\Phi_{\max}$", color="#FFFFFF", fontsize=9.3, pad=13.0)

    im_d = ax_d.imshow(
        Z_d,
        aspect="auto",
        origin="upper",
        extent=[0.0, 300.0, 0.74, 0.08],
        cmap=cmap_d,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )
    ax_d.set_xlim(0, 300)
    ax_d.set_ylim(0.74, 0.08)
    ax_d.set_xticks([0, 50, 100, 150, 200, 250, 300])
    ax_d.set_yticks([0.2, 0.4, 0.6])
    ax_d.set_xlabel(r"频率, $\Omega$ (MHz)", fontsize=10.5, labelpad=4)
    ax_d.set_ylabel(r"$\varepsilon_{\mathrm{J}}$ (meV)", fontsize=10.5, labelpad=4)
    ax_d.tick_params(labelsize=9.0, direction="out", length=3.5, width=0.8)
    for sp in ax_d.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Inset colorbar for panel d
    cax_d = fig.add_axes([0.652, 0.138, 0.106, 0.025])
    cb_d = fig.colorbar(im_d, cax=cax_d, orientation="horizontal")
    cb_d.set_ticks([0.0, 0.5, 1.0])
    cb_d.set_ticklabels(["0", "0.5", "1.0"])
    cb_d.outline.set_edgecolor("#FFFFFF")
    cb_d.outline.set_linewidth(0.7)
    cax_d.xaxis.set_ticks_position("top")
    cax_d.tick_params(axis="x", colors="#FFFFFF", labelsize=8.5, length=2.0, pad=1.8, width=0.7)
    cax_d.set_title(r"$A_{\mathrm{FFT}}$ (a.u.)", color="#FFFFFF", fontsize=9.1, pad=15.0)

    # ---------------- Panels e, f, g: Right Column ----------------
    (
        eps_e, j_ratio, j_err,
        eps_f, t2_data, t2_err, eps_fit, t2_fit, band_eps, band_lo, band_hi,
        eps_g, q_data, q_err,
    ) = _build_right_column_data()

    # Panel e
    ax_e.errorbar(eps_e, j_ratio, yerr=j_err, fmt="o-", color=c_magenta,
                  markersize=3.2, linewidth=1.2, elinewidth=0.9, capsize=1.6, capthick=0.8, zorder=3)
    ax_e.set_xlim(0.05, 1.12)
    ax_e.set_ylim(0, 20)
    ax_e.set_xticks([0.1, 0.6, 1.1])
    ax_e.set_yticks([0, 5, 10, 15, 20])
    ax_e.set_xlabel(r"$\varepsilon$ (meV)", fontsize=10.2, labelpad=3)
    ax_e.set_ylabel(r"$J/\Delta E_z$", fontsize=10.2, labelpad=4)
    ax_e.tick_params(labelsize=8.8, direction="out", length=3.2, width=0.8)
    ax_e.spines["top"].set_color("#222222")
    ax_e.spines["right"].set_color("#222222")
    for sp in ax_e.spines.values():
        sp.set_linewidth(0.8)

    # Panel f
    ax_f.fill_between(band_eps, band_lo, band_hi, color=c_band, alpha=0.58, linewidth=0, zorder=1)
    ax_f.errorbar(eps_f, t2_data, yerr=t2_err, fmt="o", color=c_purple,
                  markersize=2.8, elinewidth=0.8, capsize=1.4, capthick=0.7, zorder=3)
    ax_f.plot(eps_fit, t2_fit, color=c_coral, linestyle=(0, (3.8, 2.0)), linewidth=2.0, zorder=4)
    ax_f.set_xlim(0.05, 1.12)
    ax_f.set_ylim(0, 620)
    ax_f.set_xticks([0.1, 0.6, 1.1])
    ax_f.set_yticks([0, 200, 400, 600])
    ax_f.set_xlabel(r"$\varepsilon$ (meV)", fontsize=10.2, labelpad=3)
    ax_f.set_ylabel(r"$T_2^*$ (ns)", fontsize=10.2, labelpad=4)
    ax_f.tick_params(labelsize=8.8, direction="out", length=3.2, width=0.8)
    for sp in ax_f.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Panel g
    ax_g.errorbar(eps_g, q_data, yerr=q_err, fmt="o", color=c_coral,
                  markersize=2.9, elinewidth=0.8, capsize=1.4, capthick=0.7, zorder=3)
    ax_g.set_xlim(0.05, 1.12)
    ax_g.set_ylim(0, 15)
    ax_g.set_xticks([0.1, 0.6, 1.1])
    ax_g.set_yticks([0, 5, 10, 15])
    ax_g.set_xlabel(r"$\varepsilon$ (meV)", fontsize=10.2, labelpad=3)
    ax_g.set_ylabel(r"$Q = T_2^*\Omega$", fontsize=10.2, labelpad=4)
    ax_g.tick_params(labelsize=8.8, direction="out", length=3.2, width=0.8)
    for sp in ax_g.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Bold lowercase panel labels
    panel_labels = [
        ("a", 0.008, 0.976),
        ("b", 0.008, 0.472),
        ("c", 0.332, 0.976),
        ("d", 0.332, 0.436),
        ("e", 0.818, 0.976),
        ("f", 0.818, 0.658),
        ("g", 0.818, 0.330),
    ]
    for txt, x, y in panel_labels:
        fig.text(x, y, txt, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
