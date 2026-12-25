"""Replica of Nat Electron double-dot level diagram & coherent oscillation heatmaps (d00249)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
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
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_palette:
        pal = get_palette("auto")
        purple = pal[0] if len(pal) > 0 else "#4E1773"
        magenta = pal[1] if len(pal) > 1 else "#B63A78"
        coral = pal[2] if len(pal) > 2 else "#F1895E"
    else:
        purple = "#4E1773"
        magenta = "#B63A78"
        coral = "#F1895E"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap = plt.get_cmap(cmap_name) if cmap_name else plt.get_cmap("magma")
    return purple, magenta, coral, cmap


def _add_panel_label(fig, x, y, text):
    fig.text(
        x, y, text,
        fontsize=15.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )


def _draw_panel_a(ax, purple, magenta):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Triple points defining honeycomb boundaries
    m_pt = (0.43, 0.445)
    t_pt = (0.56, 0.565)

    # Outer transition lines
    ax.plot([0.04, m_pt[0]], [0.555, m_pt[1]], color=magenta, lw=1.65, solid_capstyle="round", zorder=2)
    ax.plot([m_pt[0], 0.535], [m_pt[1], 0.06], color=purple, lw=1.85, solid_capstyle="round", zorder=2)
    ax.plot([t_pt[0], 0.46], [t_pt[1], 0.94], color=purple, lw=1.85, solid_capstyle="round", zorder=2)
    ax.plot([t_pt[0], 0.98], [t_pt[1], 0.44], color=magenta, lw=1.65, solid_capstyle="round", zorder=2)

    # Central inter-dot transition
    ax.plot([m_pt[0], t_pt[0]], [m_pt[1], t_pt[1]], color="#000000", lw=2.3, solid_capstyle="round", zorder=3)

    # Charge configuration labels
    ax.text(0.18, 0.685, "(1,1)", fontsize=10.5, ha="center", va="center", color="#000000")
    ax.text(0.32, 0.34, "(0,1)", fontsize=10.5, ha="center", va="center", color="#000000")
    ax.text(0.68, 0.66, "(1,2)", fontsize=10.5, ha="center", va="center", color="#000000")
    ax.text(0.65, 0.35, "(0,2)", fontsize=10.5, ha="center", va="center", color="#000000")

    # Operating points
    pts = {
        "E": (0.28, 0.165),
        "I": (0.585, 0.425),
        "S": (0.505, 0.515),
        "P": (0.25, 0.745),
    }
    for name, (px, py) in pts.items():
        ax.scatter([px], [py], s=30, color="#000000", zorder=5)

    # Point labels
    ax.text(0.225, 0.165, "E", fontsize=10.5, ha="right", va="center", color="#000000")
    ax.text(0.38, 0.435, "M", fontsize=10.5, ha="center", va="center", color="#000000")
    ax.text(0.615, 0.455, "I", fontsize=10.5, ha="left", va="center", color="#000000")
    ax.text(0.51, 0.585, "S", fontsize=10.5, ha="center", va="center", color="#000000")
    ax.text(0.305, 0.765, "P", fontsize=10.5, ha="left", va="center", color="#000000")

    # Trajectory arrows
    arrow_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#000000", lw=1.45, mutation_scale=11)
    # E -> I (two-step look matching original arrow mid-segment + tip)
    ax.add_patch(FancyArrowPatch((0.28, 0.165), (0.455, 0.32), **arrow_kw, zorder=4))
    ax.plot([0.44, 0.585], [0.306, 0.425], color="#000000", lw=1.45, zorder=4)
    # I -> S
    ax.add_patch(FancyArrowPatch((0.585, 0.425), (0.505, 0.515), shrinkA=2, shrinkB=4, **arrow_kw, zorder=4))
    # S -> P (upper) and P -> S (lower)
    ax.add_patch(FancyArrowPatch((0.49, 0.555), (0.285, 0.75), **arrow_kw, zorder=4))
    ax.add_patch(FancyArrowPatch((0.245, 0.70), (0.45, 0.505), **arrow_kw, zorder=4))

    # Bottom-left mini gate-voltage axes
    ax.add_patch(FancyArrowPatch(
        (0.055, 0.05), (0.055, 0.24),
        arrowstyle="-|>,head_length=0.45,head_width=0.24",
        color="#000000", lw=1.55, mutation_scale=11, zorder=4,
    ))
    ax.add_patch(FancyArrowPatch(
        (0.055, 0.05), (0.245, 0.05),
        arrowstyle="-|>,head_length=0.45,head_width=0.24",
        color="#000000", lw=1.55, mutation_scale=11, zorder=4,
    ))
    ax.text(0.005, 0.145, r"$V_{\mathrm{G2}}$", fontsize=10.5, ha="center", va="center", rotation=90, color="#000000")
    ax.text(0.15, 0.005, r"$V_{\mathrm{G1}}$", fontsize=10.5, ha="center", va="center", color="#000000")


def _draw_panel_b(ax_top, ax_bot):
    # Shared pulse sequence styling
    for ax in (ax_top, ax_bot):
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.12)
        ax.axis("off")
        # Arrowed axes
        ax.add_patch(FancyArrowPatch(
            (0.0, 0.06), (0.0, 1.04),
            arrowstyle="-|>,head_length=0.42,head_width=0.22",
            color="#000000", lw=1.5, mutation_scale=11, clip_on=False,
        ))
        ax.add_patch(FancyArrowPatch(
            (0.0, 0.06), (1.02, 0.06),
            arrowstyle="-|>,head_length=0.42,head_width=0.22",
            color="#000000", lw=1.5, mutation_scale=11, clip_on=False,
        ))

    # Top waveform: V_G2
    ax_top.plot([0.0, 0.11], [0.28, 0.28], color="#000000", lw=1.7)
    ax_top.plot([0.11, 0.34], [0.28, 0.28], color="#000000", lw=1.7, ls="--", dashes=(2.2, 2.0))
    ax_top.plot([0.34, 0.45], [0.28, 0.28], color="#000000", lw=1.7)
    ax_top.plot([0.45, 0.45, 0.57, 0.615, 0.77, 0.815, 0.94],
                [0.28, 0.42, 0.42, 0.82, 0.82, 0.42, 0.42],
                color="#000000", lw=1.7, solid_joinstyle="miter")
    ax_top.text(0.06, 0.47, "E", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_top.text(0.39, 0.47, "I", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_top.text(0.51, 0.59, "S", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_top.text(0.692, 0.58, "P", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_top.text(0.88, 0.59, "M", fontsize=10.5, ha="center", va="center", color="#000000")

    # Double-headed tau_P arrow
    ax_top.add_patch(FancyArrowPatch(
        (0.61, 0.91), (0.775, 0.91),
        arrowstyle="<->,head_length=0.28,head_width=0.16",
        color="#000000", lw=1.15, mutation_scale=10,
    ))
    ax_top.text(0.692, 1.07, r"$\tau_{\mathrm{P}}$", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_top.text(-0.08, 0.52, r"$V_{\mathrm{G2}}$", fontsize=10.5, ha="center", va="center", rotation=90, color="#000000")

    # Bottom waveform: V_G1
    ax_bot.plot([0.0, 0.11], [0.24, 0.24], color="#000000", lw=1.7)
    ax_bot.plot([0.11, 0.34], [0.24, 0.60], color="#000000", lw=1.7, ls="-.")
    ax_bot.plot([0.34, 0.94], [0.60, 0.60], color="#000000", lw=1.7)
    ax_bot.text(0.06, 0.42, "E", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_bot.text(0.38, 0.41, "I", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_bot.text(0.88, 0.41, "M", fontsize=10.5, ha="center", va="center", color="#000000")
    ax_bot.text(-0.08, 0.50, r"$V_{\mathrm{G1}}$", fontsize=10.5, ha="center", va="center", rotation=90, color="#000000")
    ax_bot.text(0.50, -0.14, "时间", fontsize=10.5, ha="center", va="center", color="#000000")


def _draw_panel_c(ax, purple, coral):
    eps = np.linspace(-10.0, 10.0, 500)
    tc = 1.05
    e_s_up = np.sqrt((0.5 * eps) ** 2 + tc ** 2)
    e_s_lo = -np.sqrt((0.5 * eps) ** 2 + tc ** 2)

    e_t0 = -0.5 * eps
    e_tm = -0.5 * eps - 2.95
    e_tp = -0.5 * eps + 2.95

    ax.axvline(0.0, color="#8A8A8A", ls="--", lw=1.1, zorder=1)
    ax.plot(eps, e_tm, color=purple, lw=2.0, zorder=2)
    ax.plot(eps, e_t0, color=purple, lw=2.0, zorder=2)
    ax.plot(eps, e_tp, color=purple, lw=2.0, zorder=2)
    ax.plot(eps, e_s_up, color=coral, lw=2.0, zorder=3)
    ax.plot(eps, e_s_lo, color=coral, lw=2.0, zorder=3)

    # State labels rotated along asymptotes (screen-space angle ~38 deg for 20x10 on 2.65x2.07 in)
    rot_s = 37.5
    ax.text(-5.6, 2.40, r"S(1,1)", fontsize=10.0, color=coral, rotation=-rot_s, ha="center", va="center")
    ax.text(5.2, -3.70, r"S(1,1)", fontsize=10.0, color=coral, rotation=-rot_s, ha="center", va="center")
    ax.text(-6.8, -2.55, r"S(0,2)", fontsize=10.0, color=coral, rotation=rot_s, ha="center", va="center")
    ax.text(5.6, 3.80, r"S(0,2)", fontsize=10.0, color=coral, rotation=rot_s, ha="center", va="center")

    ax.text(-7.8, 0.25, r"T$_-$(1,1)", fontsize=9.8, color=purple, rotation=-rot_s, ha="center", va="center")
    ax.text(1.9, 0.05, r"T$_0$(1,1)", fontsize=9.8, color=purple, rotation=-rot_s, ha="center", va="center")
    ax.text(7.0, 0.35, r"T$_+$(1,1)", fontsize=9.8, color=purple, rotation=-rot_s, ha="center", va="center")

    # Pulse trajectory arrows
    akw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#000000", lw=1.45, mutation_scale=11)
    # Approach I
    ax.add_patch(FancyArrowPatch((-8.2, -4.75), (-5.5, -3.35), **akw, zorder=4))
    # I -> S curved along upper side of lower singlet
    ax.add_patch(FancyArrowPatch(
        (-4.0, -1.7), (-1.15, -0.62),
        connectionstyle="arc3,rad=-0.16", **akw, zorder=4,
    ))
    # S -> P
    ax.add_patch(FancyArrowPatch((1.3, -1.65), (6.5, -3.7), **akw, zorder=4))
    # Return P -> S along T0/S(1,1) upper side
    ax.add_patch(FancyArrowPatch((9.8, -3.9), (4.0, -1.1), **akw, zorder=4))

    # Circled operating points I, S, P
    for label, cx, cy in [("I", -4.75, -2.55), ("S", 0.0, -1.05), ("P", 8.0, -4.15)]:
        circ = Circle((cx, cy), radius=0.68, facecolor="#FFFFFF", edgecolor="#000000", lw=1.35, zorder=5)
        ax.add_patch(circ)
        # Keep circle visually round despite non-equal data aspect
        circ.remove()
        ax.text(
            cx, cy, label,
            fontsize=9.5, ha="center", va="center", color="#000000", zorder=6,
            bbox=dict(boxstyle="circle,pad=0.20", facecolor="#FFFFFF", edgecolor="#000000", lw=1.25),
        )

    ax.set_xlim(-10.0, 10.0)
    ax.set_ylim(-5.0, 5.0)
    ax.set_xticks([-8, -4, 0, 4, 8])
    ax.set_yticks([-4, -2, 0, 2, 4])
    ax.set_xlabel(r"失谐量 $\varepsilon/t_{\mathrm{c}}$", fontsize=10.5, labelpad=4)
    ax.set_ylabel(r"能量 $E/t_{\mathrm{c}}$", fontsize=10.5, labelpad=4)
    ax.tick_params(axis="both", direction="in", length=4, labelsize=9.5, top=False, right=False)
    for sp in ax.spines.values():
        sp.set_linewidth(0.9)


def _draw_panel_d(ax, cax, cmap):
    rng = np.random.default_rng(202403)
    n_eps, n_tau = 96, 84
    eps = np.linspace(0.51, 1.08, n_eps)
    tau = np.linspace(0.0, 600.0, n_tau)
    EE, TT = np.meshgrid(eps, tau)

    # Coherent oscillation frequency decreases monotonically with detuning (exchange-like)
    freq = 0.029 * (0.55 / EE) ** 1.25  # GHz (cycles per ns)
    # Decay time slightly longer at intermediate detuning
    t2_star = 340.0 + 130.0 * np.exp(-((EE - 0.78) / 0.24) ** 2)
    env = np.exp(-(TT / t2_star) ** 1.35)

    # Base contrast matching original warm berry-orange magma tone
    base = 0.28 + 0.16 * np.exp(-(TT / 290.0)) + 0.14 * np.exp(-((EE - 0.82) / 0.36) ** 2) * np.exp(-(TT / 430.0))
    osc = 0.145 * env * np.cos(2.0 * np.pi * freq * TT - 0.35)

    # Subtle column baseline variations and measurement noise
    col_drift = rng.normal(0.0, 0.025, size=(1, n_eps))
    noise = rng.normal(0.0, 0.055, size=EE.shape)
    data = np.clip(base + osc + col_drift + noise, 0.08, 0.80)

    im = ax.imshow(
        data,
        origin="lower",
        aspect="auto",
        extent=[eps[0], eps[-1], tau[0], tau[-1]],
        cmap=cmap,
        vmin=0.0,
        vmax=0.8,
        interpolation="nearest",
    )

    ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
    ax.set_yticks([0, 100, 200, 300, 400, 500, 600])
    ax.set_xlabel(r"$\varepsilon_{\mathrm{P}}$ (meV)", fontsize=10.5, labelpad=4)
    ax.set_ylabel(r"$\tau_{\mathrm{P}}$ (ns)", fontsize=10.5, labelpad=4)
    ax.tick_params(axis="both", direction="out", length=3.5, labelsize=9.5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)

    cb = plt.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([0, 0.4, 0.8])
    cb.ax.set_xticklabels(["0", "0.4", "0.8"], fontsize=9.2)
    cb.ax.xaxis.set_ticks_position("top")
    cb.ax.xaxis.set_label_position("top")
    cb.ax.tick_params(axis="x", length=0, pad=3)
    cb.outline.set_linewidth(0.85)
    cb.set_label(r"$\Delta\phi/\phi_{\max}$", fontsize=10.5, labelpad=4)


def _aniso_freq_mhz_per_t(phi_deg):
    """Anisotropic precession rate (MHz/T) matching Panels e and f."""
    rad = np.deg2rad(phi_deg)
    val = 30.0 - 15.0 * np.cos(4.0 * rad) - 6.0 * np.sin(2.0 * rad) + 4.0 * np.cos(2.0 * rad)
    return np.maximum(val, 6.0)


def _add_crystal_top_ticks(ax, angles, labels):
    ax_top = ax.twiny()
    ax_top.set_xlim(ax.get_xlim())
    ax_top.set_xticks(angles)
    ax_top.set_xticklabels(labels, fontsize=9.2, rotation=45, ha="left", va="bottom")
    ax_top.tick_params(axis="x", direction="out", length=3.5, pad=2)
    for sp in ax_top.spines.values():
        sp.set_linewidth(0.85)
    return ax_top


def _draw_panel_e(ax, cax, cmap, angles, crystal_labels):
    rng = np.random.default_rng(202405)
    n_phi, n_tau = 160, 84
    phi = np.linspace(-15.0, 345.0, n_phi)
    tau = np.linspace(0.0, 600.0, n_tau)
    PP, TT = np.meshgrid(phi, tau)

    # Convert anisotropy curve to oscillation frequency (GHz) in panel e
    # Slow oscillations at 90/270 deg (~9 MHz) produce wide bright U-arches to ~550 ns;
    # fast oscillations at 45/135/225/315 deg dephase faster.
    rad = np.deg2rad(PP)
    f_aniso = _aniso_freq_mhz_per_t(PP)
    freq_ghz = 0.00050 * f_aniso + 0.0032  # ~0.009 at 90/270, ~0.013 at 0/180, ~0.029 at 135/315

    # Visibility stronger around 90/270 and moderate around 0/180
    peak_90_270 = np.exp(-((np.cos(rad)) ** 2) / 0.14)  # peaks at 90, 270
    peak_0_180 = np.exp(-((np.sin(rad)) ** 2) / 0.16)   # peaks at 0, 180
    t2_star = 230.0 + 250.0 * peak_90_270 + 130.0 * peak_0_180
    env = np.exp(-(TT / t2_star) ** 1.35)

    # Warm velvety baseline with bright glow at low tau around 90/270 and 0/180
    base = (
        0.22
        + 0.34 * np.exp(-(TT / (165.0 + 130.0 * peak_90_270 + 55.0 * peak_0_180)))
        + 0.14 * peak_90_270 * np.exp(-(TT / 480.0))
        + 0.07 * peak_0_180 * np.exp(-(TT / 380.0))
    )
    osc = (0.14 + 0.11 * peak_90_270) * env * np.cos(2.0 * np.pi * freq_ghz * TT - 0.3)

    # Vertical stripe jitter and readout noise
    col_jitter = rng.normal(0.0, 0.032, size=(1, n_phi))
    noise = rng.normal(0.0, 0.056, size=PP.shape)
    data = np.clip(base + osc + col_jitter + noise, 0.09, 0.98)

    im = ax.imshow(
        data,
        origin="lower",
        aspect="auto",
        extent=[phi[0], phi[-1], tau[0], tau[-1]],
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
    )

    ax.set_xlim(-15.0, 345.0)
    ax.set_xticks(angles)
    ax.set_yticks([0, 100, 200, 300, 400, 500, 600])
    ax.set_xlabel(r"$\phi_{\mathrm{B}}$ (deg)", fontsize=10.5, labelpad=4)
    ax.set_ylabel(r"$\tau_{\mathrm{P}}$ (ns)", fontsize=10.5, labelpad=4)
    ax.tick_params(axis="both", direction="out", length=3.5, labelsize=9.5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)

    _add_crystal_top_ticks(ax, angles, crystal_labels)

    cb = plt.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([0, 0.5, 1.0])
    cb.ax.set_xticklabels(["0", "0.5", "1.0"], fontsize=9.2)
    cb.ax.xaxis.set_ticks_position("top")
    cb.ax.xaxis.set_label_position("top")
    cb.ax.tick_params(axis="x", length=0, pad=3)
    cb.outline.set_linewidth(0.85)
    cb.set_label(r"$\Delta\phi/\phi_{\max}$", fontsize=10.5, labelpad=4)


def _draw_panel_f(ax, purple, magenta, coral, angles, crystal_labels):
    rng = np.random.default_rng(202406)
    phi_dense = np.linspace(-15.0, 345.0, 500)
    y_fit = _aniso_freq_mhz_per_t(phi_dense)

    # Shaded uncertainty band widens sharply around minima (0, 90, 180, 270) down to 0
    rad = np.deg2rad(phi_dense)
    near_0_180 = np.exp(-((np.sin(rad)) ** 2) / 0.032)
    near_90_270 = np.exp(-((np.cos(rad)) ** 2) / 0.032)
    band_dn = 2.0 + 20.0 * near_0_180 + 16.0 * near_90_270
    band_up = 1.6 + 8.5 * near_0_180 + 7.5 * near_90_270

    y_lo = np.maximum(0.0, y_fit - band_dn)
    y_hi = y_fit + band_up

    ax.fill_between(phi_dense, y_lo, y_hi, color=magenta, alpha=0.72, lw=0, zorder=1)
    ax.plot(phi_dense, y_fit, color=coral, lw=2.3, zorder=2)

    # Dense experimental-style scatter points
    phi_pts = np.linspace(-12.0, 342.0, 240) + rng.normal(0.0, 0.9, size=240)
    phi_pts = np.clip(phi_pts, -14.0, 344.0)
    y_true = _aniso_freq_mhz_per_t(phi_pts)
    scatter_std = 2.7 + 1.8 * (y_true / 52.0) ** 2
    y_pts = y_true + rng.normal(0.0, scatter_std)
    y_pts = np.clip(y_pts, 8.0, 59.5)

    ax.scatter(phi_pts, y_pts, s=22, color=purple, edgecolors="none", zorder=3)

    ax.set_xlim(-15.0, 345.0)
    ax.set_ylim(0.0, 60.0)
    ax.set_xticks(angles)
    ax.set_yticks([0, 10, 20, 30, 40, 50, 60])
    ax.set_xlabel(r"$\phi_{\mathrm{B}}$ (deg)", fontsize=10.5, labelpad=4)
    ax.set_ylabel(r"$\Delta g\mu_{\mathrm{B}}B/h$ ($\mathrm{MHz\ T}^{-1}$)", fontsize=10.5, labelpad=4)
    ax.tick_params(axis="both", direction="out", length=3.5, labelsize=9.5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)

    _add_crystal_top_ticks(ax, angles, crystal_labels)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    purple, magenta, coral, cmap = _resolve_colors()

    fig = plt.figure(figsize=(10.0, 7.0), facecolor="#FFFFFF")

    angles = [0, 45, 90, 135, 180, 225, 270, 315]
    crystal_labels = [
        r"$[100]$",
        r"$[1\bar{1}0]$",
        r"$[0\bar{1}0]$",
        r"$[\bar{1}\bar{1}0]$",
        r"$[\bar{1}00]$",
        r"$[\bar{1}10]$",
        r"$[010]$",
        r"$[110]$",
    ]

    # Axes geometry tuned to match 1771x1239 (ar=1.429) composition cleanly
    ax_a = fig.add_axes([0.025, 0.520, 0.275, 0.395])
    ax_b_top = fig.add_axes([0.075, 0.265, 0.178, 0.145])
    ax_b_bot = fig.add_axes([0.075, 0.088, 0.178, 0.145])
    ax_c = fig.add_axes([0.358, 0.562, 0.265, 0.295])
    ax_d = fig.add_axes([0.365, 0.085, 0.255, 0.282])
    cax_d = fig.add_axes([0.365, 0.388, 0.112, 0.014])
    ax_e = fig.add_axes([0.708, 0.556, 0.265, 0.285])
    cax_e = fig.add_axes([0.708, 0.916, 0.115, 0.014])
    ax_f = fig.add_axes([0.708, 0.085, 0.265, 0.262])

    _draw_panel_a(ax_a, purple, magenta)
    _draw_panel_b(ax_b_top, ax_b_bot)
    _draw_panel_c(ax_c, purple, coral)
    _draw_panel_d(ax_d, cax_d, cmap)
    _draw_panel_e(ax_e, cax_e, cmap, angles, crystal_labels)
    _draw_panel_f(ax_f, purple, magenta, coral, angles, crystal_labels)

    # Panel letters
    _add_panel_label(fig, 0.008, 0.978, "a")
    _add_panel_label(fig, 0.008, 0.460, "b")
    _add_panel_label(fig, 0.304, 0.978, "c")
    _add_panel_label(fig, 0.304, 0.460, "d")
    _add_panel_label(fig, 0.642, 0.978, "e")
    _add_panel_label(fig, 0.642, 0.460, "f")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
