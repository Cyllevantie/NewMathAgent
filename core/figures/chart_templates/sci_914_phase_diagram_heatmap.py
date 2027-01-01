# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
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


def _has_palette_override() -> bool:
    return bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))


def _has_cmap_override() -> bool:
    return bool(os.environ.get("NMA_FIG_CMAP"))


def _build_colormaps():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_override = _has_palette_override()

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        cmap_div = base_cmap
        cmap_temp = base_cmap
        cmap_phase = base_cmap
        disc_pal = [mcolors.to_hex(base_cmap(v)) for v in (0.15, 0.35, 0.65, 0.85)]
    elif pal_override:
        disc_pal = list(get_palette("auto"))
        if len(disc_pal) < 4:
            disc_pal = (disc_pal * 4)[:4]
        c_lo, c_mid, c_hi = disc_pal[0], "#FFFFFF", disc_pal[min(2, len(disc_pal) - 1)]
        cmap_div = mcolors.LinearSegmentedColormap.from_list("div_ov", [c_lo, c_mid, c_hi])
        seq_stops = disc_pal[: min(5, len(disc_pal))]
        cmap_temp = mcolors.LinearSegmentedColormap.from_list("temp_ov", seq_stops)
        cmap_phase = mcolors.LinearSegmentedColormap.from_list(
            "phase_ov", ["#141024"] + seq_stops
        )
    else:
        cmap_div = mcolors.LinearSegmentedColormap.from_list(
            "natphys_bwr",
            [
                (0.00, "#0010D9"),
                (0.16, "#1C18E6"),
                (0.35, "#787BF0"),
                (0.50, "#FFFFFF"),
                (0.65, "#F68888"),
                (0.84, "#FB0B0D"),
                (1.00, "#C90005"),
            ],
        )
        cmap_temp = mcolors.LinearSegmentedColormap.from_list(
            "natphys_temp",
            [
                (0.00, "#2F4CB8"),
                (0.18, "#4E78D4"),
                (0.34, "#86AEE3"),
                (0.50, "#D6E3F4"),
                (0.64, "#F6BCA3"),
                (0.82, "#E36846"),
                (1.00, "#B01E25"),
            ],
        )
        cmap_phase = mcolors.LinearSegmentedColormap.from_list(
            "natphys_phase",
            [
                (0.00, "#120926"),
                (0.18, "#3B1354"),
                (0.38, "#6E2068"),
                (0.56, "#B83B52"),
                (0.74, "#E66E33"),
                (0.88, "#F8B944"),
                (1.00, "#FCF59A"),
            ],
        )
        disc_pal = ["#8B1E24", "#188A2C", "#111111", "#60216D"]

    return cmap_div, cmap_temp, cmap_phase, disc_pal


def _lorentzian_d2(x, x0, gamma):
    u = (x - x0) / gamma
    return (2.0 * (3.0 * u * u - 1.0)) / ((1.0 + u * u) ** 3)


def _lorentzian_d1(x, x0, gamma):
    u = (x - x0) / gamma
    return -2.0 * u / ((1.0 + u * u) ** 2)


def _make_spectrum_map(rng, E, n_e, T):
    EE, NN = np.meshgrid(E, n_e)
    Z = np.zeros_like(EE)

    # Temperature scaling / broadening
    t_frac = (T - 5.0) / 45.0

    # Carrier density onset mask (sharp transition at charge neutrality n_e = 0)
    onset = 0.5 * (1.0 + np.tanh((NN - 0.05) / 0.14))

    # Branch shifts with temperature
    ap_s_shift = -6.8 * t_frac
    ap_t_shift = -6.0 * t_frac
    x_shift = -4.2 * t_frac

    # Curve trajectories E(n_e)
    n_pos = np.clip(NN, 0.0, None)
    E_ap_s = 1696.2 + ap_s_shift - 0.15 * n_pos - 0.008 * n_pos ** 2
    E_ap_t = 1702.6 + ap_t_shift - 0.03 * n_pos + 0.004 * n_pos ** 2

    # X branch: nearly vertical near n_e = 0..1.5, then bends smoothly right
    E_x = 1731.0 + x_shift + 0.58 * n_pos + 0.145 * n_pos ** 2 - 0.0045 * n_pos ** 3
    E_x_ref = 1731.0 + x_shift + 0.90 * n_pos + 0.115 * n_pos ** 2 - 0.0038 * n_pos ** 3

    # AP_S (singlet attractive polaron) — blue left, red right dipole + slight central feature
    g_aps = 1.05 + 0.90 * t_frac + 0.045 * n_pos
    amp_aps = (56.0 - 20.0 * t_frac) * np.exp(-0.025 * (n_pos - 5.0) ** 2) * onset
    amp_aps *= np.clip((n_pos - 0.05) / 0.9, 0.0, 1.0)
    Z += amp_aps * (
        0.95 * _lorentzian_d1(EE, E_ap_s - 0.35 * g_aps, g_aps)
        + 0.48 * _lorentzian_d2(EE, E_ap_s + 0.1 * g_aps, g_aps * 1.15)
    )

    # AP_T (triplet attractive polaron) — stronger sharper branch
    g_apt = 1.00 + 0.95 * t_frac + 0.040 * n_pos
    amp_apt = (88.0 - 44.0 * t_frac) * (1.0 - 0.028 * n_pos) * onset
    amp_apt *= np.clip((n_pos + 0.05) / 0.65, 0.0, 1.0)
    Z += amp_apt * (
        1.15 * _lorentzian_d1(EE, E_ap_t - 0.25 * g_apt, g_apt)
        + 0.55 * _lorentzian_d2(EE, E_ap_t + 0.15 * g_apt, g_apt * 1.1)
    )

    # Faint sideband left of AP_S (visible in original around 1690..1693 at high n_e)
    E_side = E_ap_s - 4.2
    amp_side = 14.0 * (1.0 - 0.4 * t_frac) * np.clip((n_pos - 2.0) / 5.0, 0.0, 1.0) * onset
    Z += amp_side * _lorentzian_d1(EE, E_side, 1.4 + 0.5 * t_frac)

    # Main exciton X branch: very strong negative (blue) core flanked by strong positive (red) lobes
    g_x = 1.22 + 0.55 * t_frac + 0.18 * n_pos
    amp_x = (126.0 - 28.0 * t_frac) * (1.0 - 0.015 * n_pos) * onset
    # Boost right below n_e=2 to create the intense red-blue-red pinch at charge neutrality
    amp_x *= (1.12 - 0.25 * np.exp(-n_pos / 3.5))
    Z += amp_x * _lorentzian_d2(EE, E_x, g_x)

    # Faint upper asymmetry on the blue/red wings of X
    Z += (22.0 - 8.0 * t_frac) * onset * np.exp(-((EE - (E_x - 1.5 * g_x)) / (1.3 * g_x)) ** 2) * np.clip(n_pos / 4.0, 0.0, 1.0)

    # Subtle WP_S, WP_T, and U_X features (strongest at T = 5 K, fading by 20 K)
    wc_strength = np.exp(-((T - 5.0) / 10.5) ** 2)
    E_wps = 1703.8 + 2.38 * n_pos
    E_wpt = 1710.0 + 2.50 * n_pos
    E_ux = 1732.0 + 3.40 * n_pos
    wc_env = np.exp(-((n_pos - 3.2) / 3.3) ** 2) * onset

    Z += wc_strength * wc_env * (
        -12.5 * np.exp(-((EE - E_wps) / 1.35) ** 2)
        + 7.5 * np.exp(-((EE - (E_wps - 1.9)) / 1.4) ** 2)
        - 16.0 * np.exp(-((EE - E_wpt) / 1.40) ** 2)
        + 8.5 * np.exp(-((EE - (E_wpt - 2.0)) / 1.4) ** 2)
        - 12.0 * np.exp(-((EE - E_ux) / 1.65) ** 2)
    )

    # Subtle broad pale-blue haze between AP_T and X near low-to-mid density
    haze = -10.5 * onset * np.exp(-((EE - (E_ap_t + 17.0)) / 9.5) ** 2) * np.exp(-((n_pos - 2.2) / 3.2) ** 2)
    Z += haze * (0.9 - 0.25 * t_frac)

    # Experimental high-frequency speckle noise (stronger just above n_e = 0, faint below 0)
    noise_amp = 3.2 + 1.8 * onset + 0.9 * t_frac
    Z += rng.normal(0.0, noise_amp, size=Z.shape)
    # Very faint residual strip below n_e = 0
    neg_mask = NN < -0.2
    Z[neg_mask] *= 0.28
    Z[neg_mask] += rng.normal(0.0, 2.5, size=np.sum(neg_mask))

    return np.clip(Z, -72.0, 72.0), (E_ap_s, E_ap_t, E_x, E_x_ref, E_wps, E_wpt, E_ux)


def _melting_dome(n):
    # Dome peaking at (n=2.8, T=32.6) and hitting T=0 at n=7.45
    t = np.zeros_like(n, dtype=float)
    mask_l = n <= 2.8
    mask_r = n > 2.8
    t[mask_l] = 32.6 - 0.85 * (n[mask_l] - 2.8) ** 2
    t[mask_r] = 32.6 * np.clip(1.0 - ((n[mask_r] - 2.8) / (7.45 - 2.8)) ** 1.92, 0.0, 1.0)
    return t


def _make_phase_map(rng, n_edges, t_edges, n_cut, vmax, kind):
    n_c = 0.5 * (n_edges[:-1] + n_edges[1:])
    t_c = 0.5 * (t_edges[:-1] + t_edges[1:])
    NN, TT = np.meshgrid(n_c, t_c)
    dome = _melting_dome(NN)

    if kind == "UX":
        base = 0.80 * np.exp(-((NN - 2.6) / 2.9) ** 2) * np.exp(-(TT / 19.5) ** 1.40)
        tail = 0.30 * np.exp(-((NN - 4.6) / 2.7) ** 2) * np.exp(-(TT / 15.5) ** 1.50)
        above = 0.14 * np.exp(-((TT - dome) / 17.0) ** 2) * np.exp(-((NN - 3.0) / 3.6) ** 2)
        val = (base + tail + above) * vmax
    elif kind == "WPS":
        # Bright hotspot near bottom-left (2.5-3.2, 0-14)
        core = 0.84 * np.exp(-((NN - 2.78) / 0.92) ** 2) * np.exp(-((TT - 5.5) / 11.5) ** 2)
        broad = 0.48 * np.exp(-((NN - 3.9) / 2.6) ** 2) * np.exp(-(TT / 24.0) ** 1.35)
        ridge = 0.26 * np.exp(-((NN - 5.5) / 1.8) ** 2) * np.exp(-(TT / 14.0) ** 1.45)
        above = 0.18 * np.exp(-((TT - 38.0) / 20.0) ** 2) * np.exp(-((NN - 3.6) / 2.8) ** 2)
        val = (core + broad + ridge + above) * vmax
    else:  # WPT
        core = 0.68 * np.exp(-((NN - 2.65) / 1.30) ** 2) * np.exp(-((TT - 7.5) / 15.0) ** 2)
        broad = 0.60 * np.exp(-((NN - 4.35) / 2.35) ** 2) * np.exp(-(TT / 19.0) ** 1.45)
        above = 0.18 * np.exp(-((TT - 40.0) / 18.0) ** 2) * np.exp(-((NN - 3.2) / 3.0) ** 2)
        val = (core + broad + above) * vmax

    # Suppress softly above dome (avoid negative base in fractional power)
    excess = np.maximum(TT - dome, 0.0)
    suppress = np.where(TT > dome, np.exp(-(excess / 16.0) ** 1.5) * 0.48 + 0.36, 1.0)
    val *= suppress

    # Add realistic binned experimental fluctuations
    val += rng.normal(0.0, 0.055 * vmax, size=val.shape)
    val = np.clip(val, 0.06 * vmax, vmax)

    # Mask unmeasured low-density region (white area on the left)
    mask = NN < n_cut
    return np.ma.array(val, mask=mask)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250914)
    cmap_div, cmap_temp, cmap_phase, disc_pal = _build_colormaps()

    col_aps = disc_pal[0] if not _has_palette_override() else disc_pal[0]
    col_apt = disc_pal[1] if not _has_palette_override() else disc_pal[1]
    col_x = "#111111" if not _has_palette_override() else disc_pal[2]
    col_ref = "#B8D8FF" if not _has_palette_override() else "#FFFFFF"

    # Match exact source aspect ratio: 2149 x 1209 -> AR = 1.7775
    fig = plt.figure(figsize=(11.5, 6.47), dpi=240, facecolor="#FFFFFF")

    # Invisible full-figure boundary lock so bbox_inches="tight" preserves exact AR
    fig.patches.append(
        Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure,
            fill=False, edgecolor="#FFFFFF", linewidth=0.5, zorder=0,
        )
    )

    # ------------------------------------------------------------------
    # Row a: 4 spectroscopy heatmaps across T = 5, 20, 35, 50 K
    # ------------------------------------------------------------------
    temps_a = [5, 20, 35, 50]
    E_arr = np.linspace(1676.0, 1762.0, 260)
    n_arr = np.linspace(-1.6, 12.2, 220)

    x0_a = 0.052
    y0_a = 0.618
    h_a = 0.320
    gap_a = 0.011
    w_a = (0.916 - x0_a - 3 * gap_a) / 4.0

    im_a_ref = None
    for i, T in enumerate(temps_a):
        ax = fig.add_axes([x0_a + i * (w_a + gap_a), y0_a, w_a, h_a])
        Z, (E_ap_s, E_ap_t, E_x, E_x_ref, E_wps, E_wpt, E_ux) = _make_spectrum_map(rng, E_arr, n_arr, T)

        im = ax.imshow(
            Z,
            origin="lower",
            extent=[E_arr[0], E_arr[-1], n_arr[0], n_arr[-1]],
            aspect="auto",
            cmap=cmap_div,
            vmin=-62.0,
            vmax=62.0,
            interpolation="bilinear",
            zorder=1,
        )
        im_a_ref = im

        # Charge neutrality horizontal dashed line
        ax.axhline(0.0, color="#222222", linestyle=(0, (5, 4)), linewidth=0.85, zorder=3)

        # Tracked branch lines (for n_e >= 0)
        pos = n_arr >= 0.0
        n_pos = n_arr[pos]
        # AP_S (brown solid)
        ax.plot(E_ap_s[pos, 0], n_pos, color=col_aps, linewidth=1.15, zorder=4)
        # AP_T (green solid)
        ax.plot(E_ap_t[pos, 0], n_pos, color=col_apt, linewidth=1.15, zorder=4)
        # Main exciton X (black solid for upper section + subtle white/blue dotted line right of X)
        x_curve = E_x[pos, 0]
        x_hi = n_pos <= 10.2
        ax.plot(x_curve[x_hi], n_pos[x_hi], color=col_x, linewidth=1.25, zorder=5)
        x_lo = n_pos <= 6.8
        ax.plot(x_curve[x_lo] + 1.55, n_pos[x_lo], color=col_ref, linestyle=(0, (1.8, 1.8)), linewidth=0.95, zorder=4)

        # Only in T = 5 K: dashed guides for WP_S, WP_T, U_X
        if T == 5:
            m_w = n_pos <= 7.2
            ax.plot(E_wps[pos, 0][m_w], n_pos[m_w], color=col_aps, linestyle=(0, (2.6, 1.8)), linewidth=0.95, zorder=4)
            ax.plot(E_wpt[pos, 0][m_w], n_pos[m_w], color=col_apt, linestyle=(0, (2.6, 1.8)), linewidth=0.95, zorder=4)
            ax.plot(E_ux[pos, 0][m_w], n_pos[m_w], color=col_x, linestyle=(0, (2.8, 2.0)), linewidth=0.95, zorder=4)

            ax.text(1693.0, 6.2, r"$\mathrm{AP_S}$", color=col_aps, fontsize=8.0, ha="right", va="center", zorder=6)
            ax.text(1705.5, 9.5, r"$\mathrm{AP_T}$", color=col_apt, fontsize=8.0, ha="left", va="center", zorder=6)
            ax.text(1716.0, 7.6, r"$\mathrm{WP_S}$", color=col_aps, fontsize=7.6, ha="right", va="bottom", zorder=6)
            ax.text(1724.5, 5.8, r"$\mathrm{WP_T}$", color=col_apt, fontsize=7.6, ha="left", va="center", zorder=6)
            ax.text(1738.0, 8.9, r"$\mathrm{X}$", color=col_x, fontsize=8.2, ha="right", va="center", zorder=6)
            ax.text(1753.6, 4.9, r"$\mathrm{U_X}$", color=col_x, fontsize=7.8, ha="left", va="center", zorder=6)
        elif T == 20:
            ax.text(1689.5, 6.6, r"$\mathrm{AP_S}$", color=col_aps, fontsize=8.0, ha="right", va="center", zorder=6)
            ax.text(1704.0, 9.2, r"$\mathrm{AP_T}$", color=col_apt, fontsize=8.0, ha="left", va="center", zorder=6)
            ax.text(1736.8, 8.2, r"$\mathrm{X}$", color=col_x, fontsize=8.2, ha="right", va="center", zorder=6)
        elif T == 35:
            ax.text(1687.5, 6.6, r"$\mathrm{AP_S}$", color=col_aps, fontsize=8.0, ha="right", va="center", zorder=6)
            ax.text(1701.8, 9.2, r"$\mathrm{AP_T}$", color=col_apt, fontsize=8.0, ha="left", va="center", zorder=6)
            ax.text(1736.0, 8.2, r"$\mathrm{X}$", color=col_x, fontsize=8.2, ha="right", va="center", zorder=6)
        else:
            ax.text(1684.5, 6.6, r"$\mathrm{AP_S}$", color=col_aps, fontsize=8.0, ha="right", va="center", zorder=6)
            ax.text(1699.2, 9.2, r"$\mathrm{AP_T}$", color=col_apt, fontsize=8.0, ha="left", va="center", zorder=6)
            ax.text(1734.2, 8.2, r"$\mathrm{X}$", color=col_x, fontsize=8.2, ha="right", va="center", zorder=6)

        ax.set_title(rf"$T = {T}\ \mathrm{{K}}$", fontsize=9.8, pad=5.5, color="#111111")
        ax.set_xlim(1676.0, 1762.0)
        ax.set_ylim(-1.6, 12.2)
        ax.set_xticks([1700, 1740])
        ax.set_xticklabels(["1,700", "1,740"], fontsize=8.6)
        ax.set_xticks([1680, 1720, 1760], minor=True)
        ax.set_yticks([0, 3, 6, 9, 12])
        if i == 0:
            ax.set_yticklabels(["0", "3", "6", "9", "12"], fontsize=8.6)
            ax.set_ylabel(r"$n_{\mathrm{e}}\ (\times 10^{11}\ \mathrm{cm}^{-2})$", fontsize=9.6, labelpad=4.0)
        else:
            ax.set_yticklabels([])
        ax.set_xlabel("光子能量 (meV)", fontsize=9.2, labelpad=4.5)
        ax.tick_params(axis="both", which="major", direction="out", length=3.8, width=0.8)
        ax.tick_params(axis="x", which="minor", direction="out", length=2.2, width=0.65)
        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#222222")

    # Colorbar for row a
    cax_a = fig.add_axes([0.927, y0_a + 0.022, 0.0095, h_a - 0.044])
    cb_a = fig.colorbar(im_a_ref, cax=cax_a, ticks=[-50, 0, 50])
    cb_a.ax.set_yticklabels(["$-50$", "0", "50"], fontsize=8.4)
    cb_a.ax.tick_params(length=2.8, width=0.75, pad=3.0)
    cb_a.outline.set_linewidth(0.75)
    cb_a.set_label(
        r"$\mathrm{d}^2(\Delta R/R_0)/\mathrm{d}V_{\mathrm{TG}}\,\mathrm{d}E\ (\mathrm{V}^{-1}\,\mathrm{eV}^{-1})$",
        fontsize=8.6, labelpad=5.5,
    )

    # Panel letter a
    fig.text(0.011, 0.962, "a", fontsize=12.8, fontweight="bold", va="top", ha="left", color="#000000")

    # ------------------------------------------------------------------
    # Row b (bottom-left): Stacked linecuts at n_e ≈ 3 × 10^11 cm^-2
    # ------------------------------------------------------------------
    fig.text(0.011, 0.532, "b", fontsize=12.8, fontweight="bold", va="top", ha="left", color="#000000")

    x0_b = 0.064
    w_b = 0.146
    y_b1 = 0.308
    h_b1 = 0.178
    y_b2 = 0.088
    h_b2 = 0.178

    ax_b1 = fig.add_axes([x0_b, y_b1, w_b, h_b1])
    ax_b2 = fig.add_axes([x0_b, y_b2, w_b, h_b2])

    # Temperature levels (12 discrete curves from 1.6 K to 50 K)
    temp_vals = np.array([1.6, 4.0, 7.0, 10.0, 14.0, 18.0, 22.0, 26.0, 31.0, 36.0, 42.0, 50.0])
    n_t = len(temp_vals)
    t_colors = [cmap_temp(i / (n_t - 1)) for i in range(n_t)]

    # Top panel b1: U_X energy window
    dE_top = np.linspace(6.0, 22.0, 120)
    ax_b1.axvline(9.4, color="#222222", linestyle=(0, (1.4, 1.4)), linewidth=0.75, zorder=1)
    ax_b1.axvline(14.2, color="#222222", linestyle=(0, (1.4, 1.4)), linewidth=0.75, zorder=1)

    for i, T in enumerate(temp_vals):
        tf = i / (n_t - 1)
        # Main exciton wing peaking around 7.5-8.5, dipping at 11.4 (low T) then bouncing at 15.8
        peak_x = 7.4 + 1.05 * tf
        peak_y = 108.0 - 15.0 * tf
        wing = peak_y * np.exp(-((dE_top - peak_x) / (1.85 + 1.25 * tf)) ** 2)
        ux_dip = -(34.0 * (1.0 - tf) ** 1.45) * np.exp(-((dE_top - (11.1 + 0.55 * tf)) / (1.65 + 0.45 * tf)) ** 2)
        rebound = (18.5 * (1.0 - 0.65 * tf)) * np.exp(-((dE_top - 15.4) / 2.2) ** 2)
        tail = (10.5 * (1.0 - 0.4 * tf)) * np.exp(-((dE_top - 18.2) / 3.8) ** 2)
        y_top = wing + ux_dip + rebound + tail + rng.normal(0.0, 1.15, size=dE_top.shape)
        lw = 1.25 if i in (0, n_t - 1) else 0.90
        ax_b1.plot(dE_top, y_top, color=t_colors[i], linewidth=lw, alpha=0.92, zorder=2 + i * 0.05)

    ax_b1.set_xlim(6.0, 22.0)
    ax_b1.set_ylim(-68.0, 100.0)
    ax_b1.set_xticks([10, 15, 20])
    ax_b1.set_xticklabels(["10", "15", "20"], fontsize=8.0)
    ax_b1.set_yticks([-50, 0, 50, 100])
    ax_b1.set_yticklabels(["$-50$", "0", "50", "100"], fontsize=8.0)
    ax_b1.tick_params(direction="out", length=3.0, width=0.75, pad=2.5)
    ax_b1.set_title(r"$n_{\mathrm{e}} \approx 3 \times 10^{11}\ \mathrm{cm}^{-2}$", fontsize=9.2, pad=6.5)
    ax_b1.annotate(
        r"$\mathrm{U_X}$",
        xy=(13.1, -9.0), xytext=(15.6, -29.0),
        fontsize=8.2, color="#111111", ha="left", va="center",
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.85, mutation_scale=7.5),
        zorder=10,
    )
    for sp in ax_b1.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Bottom panel b2: WP_S and WP_T energy window
    dE_bot = np.linspace(-26.0, -10.0, 120)
    band_l_col = "#FCE0E0" if not _has_palette_override() else "#F4ECEC"
    band_r_col = "#DAF5DA" if not _has_palette_override() else "#ECF4EC"
    ax_b2.axvspan(-24.0, -17.3, facecolor=band_l_col, alpha=0.88, zorder=0)
    ax_b2.axvspan(-16.1, -11.2, facecolor=band_r_col, alpha=0.88, zorder=0)
    for xv in (-24.0, -17.3, -16.1, -11.2):
        ax_b2.axvline(xv, color="#222222", linestyle=(0, (1.2, 1.2)), linewidth=0.70, zorder=1)

    for i, T in enumerate(temp_vals):
        tf = i / (n_t - 1)
        wps_dip = -(15.2 * (1.0 - 0.65 * tf)) * np.exp(-((dE_bot + 21.1 + 0.15 * rng.normal()) / (1.35 + 0.45 * tf)) ** 2)
        wpt_dip = -(20.0 * (1.0 - 0.72 * tf)) * np.exp(-((dE_bot + 14.1 + 0.15 * rng.normal()) / (1.30 + 0.40 * tf)) ** 2)
        baseline = 0.8 - 2.6 * tf - 0.12 * (dE_bot + 18.0) ** 2 * 0.08
        # Slight upward bump near -24.5 and -17.5 and -10.5
        bumps = (4.2 * (1.0 - 0.5 * tf)) * (
            np.exp(-((dE_bot + 25.0) / 1.4) ** 2)
            + 0.8 * np.exp(-((dE_bot + 17.8) / 1.3) ** 2)
            + 0.7 * np.exp(-((dE_bot + 10.3) / 1.3) ** 2)
        )
        y_bot = baseline + wps_dip + wpt_dip + bumps + rng.normal(0.0, 1.15, size=dE_bot.shape)
        lw = 1.25 if i in (0, n_t - 1) else 0.90
        ax_b2.plot(dE_bot, y_bot, color=t_colors[i], linewidth=lw, alpha=0.92, zorder=2 + i * 0.05)

    ax_b2.set_xlim(-26.0, -10.0)
    ax_b2.set_ylim(-24.0, 4.5)
    ax_b2.set_xticks([-25, -20, -15, -10])
    ax_b2.set_xticklabels(["$-25$", "$-20$", "$-15$", "$-10$"], fontsize=8.0)
    ax_b2.set_yticks([-20, -10, 0])
    ax_b2.set_yticklabels(["$-20$", "$-10$", "0"], fontsize=8.0)
    ax_b2.tick_params(direction="out", length=3.0, width=0.75, pad=2.5)
    ax_b2.set_xlabel("光子能量 $- E_{\\mathrm{X}}(T)$\n（电荷中性点，meV）", fontsize=8.6, labelpad=4.0)

    ax_b2.annotate(
        r"$\mathrm{WP_S}$",
        xy=(-21.3, -13.0), xytext=(-18.2, -21.2),
        fontsize=7.9, color=col_aps, ha="right", va="center",
        arrowprops=dict(arrowstyle="-|>", color=col_aps, lw=0.85, mutation_scale=7.0),
        zorder=10,
    )
    ax_b2.annotate(
        r"$\mathrm{WP_T}$",
        xy=(-14.5, -18.2), xytext=(-17.2, -12.6),
        fontsize=7.9, color=col_apt, ha="left", va="center",
        arrowprops=dict(arrowstyle="-|>", color=col_apt, lw=0.85, mutation_scale=7.0),
        zorder=10,
    )
    for sp in ax_b2.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Shared y-axis label for b1 and b2
    fig.text(
        0.017, 0.287,
        r"$\mathrm{d}^2(\Delta R/R_0)/\mathrm{d}V_{\mathrm{TG}}\,\mathrm{d}E\ (\mathrm{V}^{-1}\,\mathrm{eV}^{-1})$",
        rotation=90, va="center", ha="center", fontsize=8.8, color="#111111",
    )

    # Discrete vertical temperature colorbar next to b
    cax_b = fig.add_axes([x0_b + w_b + 0.008, y_b2 + 0.010, 0.0085, (y_b1 + h_b1) - y_b2 - 0.020])
    bounds_b = np.arange(n_t + 1)
    disc_cmap_b = mcolors.ListedColormap(t_colors)
    norm_b = mcolors.BoundaryNorm(bounds_b, disc_cmap_b.N)
    cb_b = matplotlib.colorbar.ColorbarBase(
        cax_b, cmap=disc_cmap_b, norm=norm_b, orientation="vertical",
    )
    cb_b.set_ticks([0.5, 2.5, 4.5, 6.5, 8.5, 11.2])
    cb_b.set_ticklabels(["1.6", "10", "20", "30", "40", "50"])
    cb_b.ax.tick_params(labelsize=8.0, length=0, pad=3.5)
    cb_b.outline.set_linewidth(0.75)
    cb_b.set_label("温度 (K)", fontsize=8.8, labelpad=6.0)

    # ------------------------------------------------------------------
    # Row c (bottom-right): 3 phase diagram heatmaps
    # ------------------------------------------------------------------
    fig.text(0.289, 0.532, "c", fontsize=12.8, fontweight="bold", va="top", ha="left", color="#000000")

    x0_c = 0.326
    y0_c = 0.088
    h_c = 0.336
    gap_c = 0.023
    w_c = (0.978 - x0_c - 2 * gap_c) / 3.0

    # Grid edges (non-uniform rows like experiment: denser near low T)
    t_edges = np.array([0.0, 3.0, 6.0, 9.0, 12.5, 16.0, 20.0, 24.5, 29.0, 34.0, 39.5, 44.8, 50.0])
    n_edges = np.linspace(0.0, 9.0, 25)
    n_dome = np.linspace(1.75, 7.45, 120)
    t_dome = _melting_dome(n_dome)

    phase_specs = [
        ("UX", r"$I_{\mathrm{U_X}}\ (\mathrm{V}^{-1})$", r"$\mathrm{U_X}$", 0.4, "0.4", 1.80),
        ("WPS", r"$I_{\mathrm{WP_S}}\ (\mathrm{V}^{-1})$", r"$\mathrm{WP_S}$", 1.3, "1.3", 2.42),
        ("WPT", r"$I_{\mathrm{WP_T}}\ (\mathrm{V}^{-1})$", r"$\mathrm{WP_T}$", 1.2, "1.2", 2.08),
    ]

    for j, (kind, cb_title, tag, vmax, vmax_str, n_cut) in enumerate(phase_specs):
        ax = fig.add_axes([x0_c + j * (w_c + gap_c), y0_c, w_c, h_c])
        ax.set_facecolor("#FFFFFF")

        Z_p = _make_phase_map(rng, n_edges, t_edges, n_cut, vmax, kind)
        mesh = ax.pcolormesh(
            n_edges, t_edges, Z_p,
            cmap=cmap_phase, vmin=0.0, vmax=vmax,
            shading="flat", rasterized=True, zorder=1,
        )

        # Melting boundary white dashed dome
        mask_vis = n_dome >= n_cut
        ax.plot(n_dome[mask_vis], t_dome[mask_vis], color="#FFFFFF", linestyle=(0, (3.2, 2.0)), linewidth=1.15, zorder=4)

        # Upper-right label
        ax.text(8.55, 45.2, tag, color="#FFFFFF", fontsize=9.0, ha="right", va="top", zorder=5)

        if kind == "UX":
            # Thermal melting upward arrow + label placed cleanly above dome
            ax.annotate(
                "", xy=(2.58, 37.8), xytext=(2.58, 22.8),
                arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.05, mutation_scale=8.0),
                zorder=5,
            )
            ax.text(3.95, 40.8, "热熔化", color="#FFFFFF", fontsize=8.4, ha="center", va="center", zorder=5)

            # Quantum melting rightward arrow + label
            ax.annotate(
                "", xy=(7.75, 6.8), xytext=(6.10, 6.8),
                arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.05, mutation_scale=8.0),
                zorder=5,
            )
            ax.text(6.85, 13.8, "量子\n熔化", color="#FFFFFF", fontsize=8.3, ha="center", va="center", linespacing=1.15, zorder=5)

        ax.set_xlim(0.0, 9.0)
        ax.set_ylim(0.0, 50.0)
        ax.set_xticks([0, 2, 4, 6, 8])
        ax.set_xticklabels(["0", "2", "4", "6", "8"], fontsize=8.4)
        ax.set_yticks([0, 10, 20, 30, 40, 50])
        if j == 0:
            ax.set_yticklabels(["0", "10", "20", "30", "40", "50"], fontsize=8.4)
            ax.set_ylabel("温度 (K)", fontsize=9.5, labelpad=4.0)
        else:
            ax.set_yticklabels([])
        ax.set_xlabel(r"$n_{\mathrm{e}}\ (\times 10^{11}\ \mathrm{cm}^{-2})$", fontsize=9.2, labelpad=4.5)
        ax.tick_params(direction="out", length=3.5, width=0.8)
        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#222222")

        # Horizontal colorbar ABOVE each phase panel
        cb_w = w_c * 0.80
        cb_x = x0_c + j * (w_c + gap_c) + (w_c - cb_w) * 0.5
        cax = fig.add_axes([cb_x, y0_c + h_c + 0.014, cb_w, 0.011])
        cb = fig.colorbar(mesh, cax=cax, orientation="horizontal", ticks=[0.0, vmax])
        cb.ax.xaxis.set_ticks_position("top")
        cb.ax.set_xticklabels(["0", vmax_str], fontsize=8.2)
        cb.ax.tick_params(length=2.2, width=0.7, pad=2.0)
        cb.outline.set_linewidth(0.75)
        cax.set_title(cb_title, fontsize=9.2, pad=18.0, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
