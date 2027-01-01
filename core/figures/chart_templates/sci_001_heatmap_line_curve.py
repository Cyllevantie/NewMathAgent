# -*- coding: utf-8 -*-
"""1:1 publication-grade replication of coupled nonlinear field correlation map (4-panel layout).

Generic mathematical-modeling theme:
  局部状态关联与模态能量响应演化 (a/b 1D correlation profiles + c/d 2D log-power heatmaps with insets)

Supports NewMathAgent live palette/colormap switching via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, LogLocator, NullFormatter
import numpy as np

# Ensure NewMathAgent root is importable when invoked standalone
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

from core.figures.plot_utils import get_palette

try:
    from core.figures.plot_utils import get_colormap as _nma_get_colormap
except Exception:
    _nma_get_colormap = None


def _configure_style() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.linewidth"] = 0.95
    plt.rcParams["xtick.direction"] = "in"
    plt.rcParams["ytick.direction"] = "in"


def _resolve_colors_and_cmaps():
    """Return exact original colors by default; switch live when NMA_FIG_* env vars are set."""
    orig_palette = ("#3C4EC5", "#F26D21", "#111111", "#67001F", "#043E77", "#6BAED6")
    use_env_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_env_palette:
        pal = get_palette("auto")
        c_blue = pal[0]
        c_orange = pal[1] if len(pal) > 1 else orig_palette[1]
        c_black = "#1E293B"
    else:
        c_blue, c_orange, c_black = orig_palette[0], orig_palette[1], orig_palette[2]

    # Exact sampled diverging crimson -> coral -> peach -> off-white -> sky -> deep navy (panel c)
    orig_cmap_c = LinearSegmentedColormap.from_list(
        "orig_phase_div",
        [
            (0.00, "#67001F"),
            (0.10, "#9E0D26"),
            (0.20, "#CB4A3E"),
            (0.30, "#EA8B6C"),
            (0.40, "#FBCFB4"),
            (0.50, "#F8F3F0"),
            (0.60, "#DBEAF2"),
            (0.70, "#9ECBE2"),
            (0.80, "#559CC8"),
            (0.90, "#246FB3"),
            (1.00, "#04386B"),
        ],
        N=256,
    )
    # Exact sampled sequential ice-white -> royal blue -> deep navy (panel d & insets)
    orig_cmap_d = LinearSegmentedColormap.from_list(
        "orig_modal_seq",
        [
            (0.00, "#F7FBFF"),
            (0.08, "#EFF6FC"),
            (0.18, "#D8E7F5"),
            (0.30, "#BDD7EC"),
            (0.42, "#92C3DE"),
            (0.54, "#67A9D3"),
            (0.66, "#3F8FC5"),
            (0.78, "#2171B5"),
            (0.90, "#08519C"),
            (1.00, "#08306B"),
        ],
        N=256,
    )

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap and _nma_get_colormap is not None:
        try:
            cmap_c = _nma_get_colormap(env_cmap)
            cmap_d = _nma_get_colormap(env_cmap)
        except Exception:
            cmap_c = plt.get_cmap(env_cmap)
            cmap_d = plt.get_cmap(env_cmap)
    elif env_cmap:
        cmap_c = plt.get_cmap(env_cmap)
        cmap_d = plt.get_cmap(env_cmap)
    else:
        cmap_c = orig_cmap_c
        cmap_d = orig_cmap_d

    return c_blue, c_orange, c_black, cmap_c, cmap_d


def _synthesize_profiles(r_dense: np.ndarray):
    """Synthesize high-fidelity symmetric 1D correlation profiles for panels a (P=10^-5) and b (P=10^0)."""
    ar_dense = np.abs(r_dense)

    # Panel a: low-drive linear regime
    n_low = 1.0 / (1.0 + (ar_dense / 0.355) ** 2.0) ** 1.16
    n_low = n_low / n_low.max()
    c_low = np.exp(-((ar_dense / 0.255) ** 2.38))
    c_low = np.where(ar_dense > 0.72, c_low * np.exp(-((ar_dense - 0.72) / 0.08) ** 2), c_low)
    ref_low = np.exp(-((ar_dense / 0.200) ** 2.05))

    # Panel b: high-drive nonlinear plateau with discrete-site interference ripples on N_nn
    r_lat = np.linspace(-2.0, 2.0, 51)
    ar_lat = np.abs(r_lat)

    plateau = 1.0 / (1.0 + (ar_lat / 0.62) ** 7.2)
    tail = 0.42 / (1.0 + (ar_lat / 0.72) ** 2.15)
    base = np.clip(0.82 * plateau + 0.28 * tail, 0.0, 1.0)
    # Discrete lattice-site modulation inside the plateau (|R| < 0.56), matching original notches
    ripple = -0.068 * np.exp(-((ar_lat / 0.46) ** 3.8)) * (np.sin(np.pi * np.arange(51) / 2.0) ** 2)
    # Tiny crisp shoulder horns at |R| ~ 0.48 before the sharp drop-off
    horn = 0.085 * np.exp(-(((ar_lat - 0.48) / 0.045) ** 2))
    n_high_lat = np.clip(base + ripple + horn, 0.0, 1.0)
    # Anchor exact central peak and suppress tiny wing wobble beyond |R|=0.65
    n_high_lat[25] = 0.995
    # Smoothly transition into a graceful Lorentzian tail matching original panel b
    smooth_tail = 0.66 / (1.0 + (ar_lat / 0.66) ** 2.05)
    blend = 1.0 / (1.0 + np.exp(-(ar_lat - 0.59) / 0.068))
    n_high_lat = (1.0 - blend) * n_high_lat + blend * smooth_tail
    n_high_lat = np.clip(n_high_lat, 0.0, 1.0)
    n_high = (r_lat, n_high_lat)

    # Smooth flat-top orange super-Gaussian
    c_high = np.exp(-((ar_dense / 0.495) ** 4.25))
    c_high = np.clip(c_high, 0.0, 1.0)
    # Narrow symmetric dashed reference Gaussian
    ref_high = np.exp(-((ar_dense / 0.220) ** 2.10))

    return (n_low, c_low, ref_low), (n_high, c_high, ref_high)


def _synthesize_heatmaps():
    """Synthesize discrete (51 x 14) 2D correlation maps matching panels c and d."""
    nx, ny = 51, 14
    r = np.linspace(-2.0, 2.0, nx)
    log_p = np.linspace(-3.0, 0.48, ny)  # 10^-3 to ~3.0 mW
    R, LP = np.meshgrid(r, log_p)
    aR = np.abs(R)

    # --- Panel c: Local phase correlation |Z_n| in [0, 2e-3] ---
    # Key exact cross-section features measured from Nature Nanotechnology Fig 4c:
    #  - P < 0.08: deep burgundy with faint stepped crimson cone near R=0
    #  - P ~ 0.10-0.18: horizontal coral skirt appearing over |R| < 0.7
    #  - P ~ 0.20-2.00:
    #      * inner core (|R| < 0.24): warm crimson/coral (0.14..0.28), darkens at top center
    #      * sharp dark-burgundy slit at |R| ~ 0.34 (value ~ 0.04)
    #      * narrow dramatic BLUE bifurcation wing at |R| ~ 0.48-0.54 (value ~ 0.85..1.0!)
    #      * outer white -> peach -> coral -> burgundy decay (|R| = 0.62..1.35)
    # 1) Subtle low-power crimson chevron/cone along R=0
    low_plume = 0.085 * np.exp(-((aR / (0.16 + 0.30 * (LP + 3.0) / 3.5)) ** 1.7)) * (
        0.45 + 0.55 * (1.0 / (1.0 + np.exp(-(LP + 1.55) / 0.35)))
    )
    # Very faint dark-red fork inside low-power cone
    low_fork = 0.04 * np.exp(-(((aR - 0.16) / 0.08) ** 2)) * np.exp(-(((LP + 1.4) / 0.8) ** 2))

    # 2) Sharp activation threshold around P ~ 0.14 (logP ~ -0.85)
    act_soft = 1.0 / (1.0 + np.exp(-(LP + 0.92) / 0.16))
    act_sharp = 1.0 / (1.0 + np.exp(-(LP + 0.56) / 0.14))

    # 3) Outer smooth peach-coral halo fading outside |R| = 0.65..1.35
    outer_halo = (
        act_soft
        * 0.50
        * np.exp(-(((aR - 0.56) / 0.34) ** 2.0))
        * (0.68 + 0.32 * np.exp(-(((LP - 0.02) / 0.62) ** 2)))
    )
    # Inner warm crimson/coral plateau (richer salmon-crimson matching original, never bleached white)
    inner_core = (
        act_soft
        * 0.14
        * np.exp(-((aR / 0.28) ** 2.6))
        * (0.55 + 0.45 * np.exp(-(((LP + 0.16) / 0.48) ** 2)))
    )
    # Subtle darkening right at center top (P > 0.8)
    top_center_dark = 0.16 * np.exp(-((aR / 0.25) ** 2.0)) * np.clip((LP + 0.05) / 0.55, 0.0, 1.0)

    # 4) Sharp symmetric dark-burgundy vertical slit around |R| ~ 0.34 (slightly inward with power)
    slit_pos = 0.35 - 0.028 * np.clip(LP + 0.5, 0.0, 1.0)
    dark_slit = act_soft * 0.46 * np.exp(-((np.abs(aR - slit_pos) / 0.052) ** 2.2))

    # 5) Dramatic narrow symmetric blue-cyan-white bifurcation wings at |R| ~ 0.50-0.55
    wing_pos = 0.51 - 0.022 * np.clip(LP + 0.4, 0.0, 0.9)
    wing_env = act_sharp * (0.78 + 0.28 * np.exp(-(((LP + 0.16) / 0.38) ** 2)))
    # Taper blue wing down gently near top edge (P > 1.5 -> fades back toward white/coral)
    wing_top_fade = 1.0 - 0.22 * np.clip((LP - 0.10) / 0.38, 0.0, 1.0)
    blue_wing = 0.86 * wing_env * wing_top_fade * np.exp(-((np.abs(aR - wing_pos) / 0.068) ** 2.1))

    # Bright coral skirt at P ~ 0.12 - 0.28 right under the wings
    skirt = (
        0.16
        * np.exp(-(((aR - 0.48) / 0.22) ** 2))
        * np.exp(-(((LP + 0.72) / 0.25) ** 2))
    )

    Z_c = low_plume - low_fork + outer_halo + inner_core + blue_wing + skirt - dark_slit - top_center_dark
    # Clip and scale strictly to [0, 2e-3]
    Z_c = np.clip(Z_c, 0.0, 1.0) * 2.0e-3

    # --- Panel d: Modal energy correlation N_nn in [0, 0.2] ---
    # Faint pale-blue vertical column below P = 0.15
    sub_col = 0.020 * np.exp(-((aR / (0.28 + 0.20 * (LP + 3.0) / 3.5)) ** 1.9)) * (0.35 + 0.65 * (LP + 3.0) / 3.48)
    # Main high-power deep-blue band emerging cleanly above P ~ 0.15 (logP ~ -0.82)
    on_p = 1.0 / (1.0 + np.exp(-(LP + 0.78) / 0.08))
    main_band = on_p * (
        0.165 * np.exp(-((aR / 0.56) ** 3.2))
        + 0.032 * np.exp(-(((aR - 0.24) / 0.13) ** 2)) * np.exp(-(((LP + 0.22) / 0.58) ** 2))
        - 0.028 * np.exp(-((aR / 0.095) ** 2)) * np.exp(-(((LP + 0.26) / 0.50) ** 2))
    )
    # Gently lighter near top row P ~ 2..3 (matches original)
    top_soft = 1.0 - 0.15 * np.clip((LP - 0.10) / 0.38, 0.0, 1.0)
    upper_broad = on_p * 0.052 * np.exp(-((aR / 0.88) ** 2.2)) * np.clip((LP + 0.65) / 1.1, 0.0, 1.0)
    Z_d = np.clip(sub_col + (main_band + upper_broad) * top_soft, 0.0, 0.20)

    # --- Insets inside panel d: high-resolution smooth 2D mutual correlation matrices N_nm ---
    m = 81
    xi = np.linspace(-1.0, 1.0, m)
    X, Y = np.meshgrid(xi, xi)
    diag = np.abs(X - Y)
    anti = np.abs(X + Y)
    rad = np.sqrt(X**2 + Y**2)

    # Top inset (high power P=10^0): crisp diagonal + subtle central checkerboard interference blob
    diag_hi = 0.88 * np.exp(-((diag / 0.034) ** 1.35)) * np.exp(-((rad / 0.80) ** 2.2))
    idx = np.arange(m)
    checker = 0.5 + 0.5 * np.cos(np.pi * idx[:, None]) * np.cos(np.pi * idx[None, :])
    blob_hi = (0.12 + 0.26 * checker) * np.exp(-((rad / 0.20) ** 2.9))
    cross_hi = 0.16 * np.exp(-((anti / 0.045) ** 1.7)) * np.exp(-((rad / 0.17) ** 2.2))
    N_nm_hi = np.clip(diag_hi + blob_hi + cross_hi, 0.0, 1.0)

    # Bottom inset (low power P=10^-5): ultra-crisp thin diagonal streak centered at origin
    N_nm_lo = np.clip(0.95 * np.exp(-((diag / 0.024) ** 1.4)) * np.exp(-((rad / 0.42) ** 2.1)), 0.0, 1.0)

    # Convert grid centers to pcolormesh cell edges
    dr = r[1] - r[0]
    r_edges = np.linspace(r[0] - dr / 2, r[-1] + dr / 2, nx + 1)
    dlp = log_p[1] - log_p[0]
    p_edges = 10.0 ** np.linspace(log_p[0] - dlp / 2, log_p[-1] + dlp / 2, ny + 1)

    return r_edges, p_edges, Z_c, Z_d, N_nm_hi, N_nm_lo


def build_figure() -> plt.Figure:
    _configure_style()
    c_blue, c_orange, c_black, cmap_c, cmap_d = _resolve_colors_and_cmaps()

    # Exact original aspect ratio: 1055 / 1303 = 0.8097
    fig = plt.figure(figsize=(7.2, 8.89), facecolor="#FFFFFF")

    # Exact relative subplot rectangles measured from original figure pixels
    ax_a = fig.add_axes([0.243, 0.800, 0.502, 0.189])
    ax_b = fig.add_axes([0.243, 0.588, 0.502, 0.186])
    ax_c = fig.add_axes([0.093, 0.055, 0.388, 0.408])
    ax_d = fig.add_axes([0.606, 0.055, 0.391, 0.408])

    # ---- Top panels a & b: 1D correlation profiles ----
    r_dense = np.linspace(-2.0, 2.0, 401)
    (n_low, c_low, ref_low), ((r_lat, n_high), c_high, ref_high) = _synthesize_profiles(r_dense)

    # Panel a (P = 10^-5)
    ax_a.plot(r_dense, ref_low, color=c_black, lw=2.0, ls=(0, (4.0, 2.6)), zorder=2, clip_on=False)
    ax_a.plot(r_dense, n_low, color=c_blue, lw=3.2, zorder=3, clip_on=False)
    ax_a.plot(r_dense, c_low, color=c_orange, lw=3.2, zorder=4, clip_on=False)
    ax_a.set_xlim(-2.0, 2.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.set_xticks([-2, -1, 0, 1, 2])
    ax_a.set_xticklabels([])
    ax_a.set_yticks([0.0, 0.5, 1.0])
    ax_a.set_yticklabels(["0", "", "1"], fontsize=10.5, color="#111111")
    ax_a.tick_params(axis="both", length=4.5, width=0.95, pad=4)
    ax_a.set_ylabel("关联度", fontsize=11.5, color="#111111", labelpad=4)
    ax_a.text(0.048, 0.875, r"$N_{nn}$", transform=ax_a.transAxes, color=c_blue, fontsize=11.5, va="center")
    ax_a.text(0.048, 0.715, r"$C_{nn}$", transform=ax_a.transAxes, color=c_orange, fontsize=11.5, va="center")
    ax_a.text(0.955, 0.865, r"$P = 10^{-5}$", transform=ax_a.transAxes, color="#111111", fontsize=10.8, ha="right", va="center")

    # Panel b (P = 10^0)
    ax_b.plot(r_dense, ref_high, color=c_black, lw=2.0, ls=(0, (4.0, 2.6)), zorder=2, clip_on=False)
    ax_b.plot(r_lat, n_high, color=c_blue, lw=3.1, zorder=3, clip_on=False)
    ax_b.plot(r_dense, c_high, color=c_orange, lw=3.1, zorder=4, clip_on=False)
    ax_b.set_xlim(-2.0, 2.0)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.set_xticks([-2, -1, 0, 1, 2])
    ax_b.set_xticklabels(["-2", "-1", "0", "1", "2"], fontsize=10.5, color="#111111")
    ax_b.set_yticks([0.0, 0.5, 1.0])
    ax_b.set_yticklabels(["0", "", "1"], fontsize=10.5, color="#111111")
    ax_b.tick_params(axis="both", length=4.5, width=0.95, pad=5)
    ax_b.set_ylabel("关联度", fontsize=11.5, color="#111111", labelpad=4)
    ax_b.set_xlabel(r"相对位置 $R$ ($\mu$m)", fontsize=11.5, color="#111111", labelpad=4)
    ax_b.text(0.955, 0.865, r"$P = 10^{0}$", transform=ax_b.transAxes, color="#111111", fontsize=10.8, ha="right", va="center")

    for ax in (ax_a, ax_b):
        for sp in ax.spines.values():
            sp.set_color("#111111")
            sp.set_linewidth(0.95)
            sp.set_zorder(1)

    # ---- Bottom panels c & d: 2D log-power heatmaps ----
    r_edges, p_edges, Z_c, Z_d, N_nm_hi, N_nm_lo = _synthesize_heatmaps()

    # Panel c: diverging crimson-coral-white-blue heatmap
    mesh_c = ax_c.pcolormesh(r_edges, p_edges, Z_c, cmap=cmap_c, vmin=0.0, vmax=2.0e-3, shading="flat", rasterized=False)
    ax_c.set_yscale("log")
    ax_c.set_xlim(-2.0, 2.0)
    ax_c.set_ylim(1.0e-3, 3.0)
    ax_c.set_xticks([-2, 0, 2])
    ax_c.set_xticklabels(["-2", "0", "2"], fontsize=10.5, color="#111111")
    ax_c.yaxis.set_major_locator(FixedLocator([1e-3, 1e-2, 1e-1, 1.0]))
    ax_c.set_yticklabels([r"$10^{-3}$", r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$"], fontsize=10.5, color="#111111")
    ax_c.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_c.yaxis.set_minor_formatter(NullFormatter())
    ax_c.tick_params(axis="x", length=4.5, width=0.95, pad=5)
    ax_c.tick_params(axis="y", which="major", length=5.0, width=0.95, pad=4)
    ax_c.tick_params(axis="y", which="minor", length=2.6, width=0.75)
    ax_c.set_xlabel(r"相对位置 $R$ ($\mu$m)", fontsize=11.5, color="#111111", labelpad=5)
    ax_c.set_ylabel(r"驱动功率 $P$ (mW)", fontsize=11.5, color="#111111", labelpad=4)
    ax_c.set_title(r"局部相位关联, $|Z_n|$", fontsize=12.0, color="#111111", pad=9)
    for sp in ax_c.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.95)
        sp.set_zorder(5)

    # Embedded colorbar inside bottom-left of panel c
    cax_c = ax_c.inset_axes([0.062, 0.036, 0.044, 0.212])
    cb_c = fig.colorbar(mesh_c, cax=cax_c, orientation="vertical")
    cb_c.set_ticks([0.0, 2.0e-3])
    cb_c.set_ticklabels(["0", r"$2\times10^{-3}$"])
    cb_c.ax.tick_params(axis="y", labelsize=9.8, colors="#FFFFFF", length=0, pad=5)
    cb_c.outline.set_edgecolor("#111111")
    cb_c.outline.set_linewidth(0.95)
    ax_c.text(0.084, 0.278, r"$|Z_n|$", transform=ax_c.transAxes, color="#FFFFFF", fontsize=10.6, ha="center", va="bottom", zorder=8)

    # Panel d: sequential white-blue heatmap
    mesh_d = ax_d.pcolormesh(r_edges, p_edges, Z_d, cmap=cmap_d, vmin=0.0, vmax=0.20, shading="flat", rasterized=False)
    ax_d.set_yscale("log")
    ax_d.set_xlim(-2.0, 2.0)
    ax_d.set_ylim(1.0e-3, 3.0)
    ax_d.set_xticks([-2, 0, 2])
    ax_d.set_xticklabels(["-2", "0", "2"], fontsize=10.5, color="#111111")
    ax_d.yaxis.set_major_locator(FixedLocator([1e-3, 1e-2, 1e-1, 1.0]))
    ax_d.set_yticklabels([r"$10^{-3}$", r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$"], fontsize=10.5, color="#111111")
    ax_d.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_d.yaxis.set_minor_formatter(NullFormatter())
    ax_d.tick_params(axis="x", length=4.5, width=0.95, pad=5)
    ax_d.tick_params(axis="y", which="major", length=5.0, width=0.95, pad=4)
    ax_d.tick_params(axis="y", which="minor", length=2.6, width=0.75)
    ax_d.set_xlabel(r"相对位置 $R$ ($\mu$m)", fontsize=11.5, color="#111111", labelpad=5)
    ax_d.set_ylabel(r"驱动功率 $P$ (mW)", fontsize=11.5, color="#111111", labelpad=4)
    ax_d.set_title(r"模态能量关联, $N_{nn}$", fontsize=12.0, color="#111111", pad=9)
    for sp in ax_d.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.95)
        sp.set_zorder(5)

    # Embedded colorbar inside bottom-left of panel d
    cax_d = ax_d.inset_axes([0.044, 0.036, 0.046, 0.212])
    cb_d = fig.colorbar(mesh_d, cax=cax_d, orientation="vertical")
    cb_d.set_ticks([0.0, 0.20])
    cb_d.set_ticklabels(["0", "0.2"])
    cb_d.ax.tick_params(axis="y", labelsize=9.8, colors="#111111", length=0, pad=5)
    cb_d.outline.set_edgecolor("#111111")
    cb_d.outline.set_linewidth(0.95)
    ax_d.text(0.095, 0.278, r"$N_{nn}$", transform=ax_d.transAxes, color=c_blue, fontsize=10.6, ha="center", va="bottom", zorder=8)

    # Two square 2D mutual correlation insets flush against the right spine of panel d
    in_w, in_h = 0.320, 0.248
    in_x = 1.0 - in_w
    ax_in_hi = ax_d.inset_axes([in_x, 1.0 - in_h, in_w, in_h])
    ax_in_hi.imshow(N_nm_hi, origin="lower", cmap=cmap_d, vmin=0.0, vmax=1.0, aspect="equal", interpolation="bilinear")
    ax_in_hi.set_xticks([])
    ax_in_hi.set_yticks([])
    for sp in ax_in_hi.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.15)
    ax_d.text(in_x + in_w * 0.5, 1.0 - in_h - 0.025, r"$N_{nm}$", transform=ax_d.transAxes, color=c_blue, fontsize=10.6, ha="center", va="top", zorder=8)

    ax_in_lo = ax_d.inset_axes([in_x, 0.0, in_w, in_h])
    ax_in_lo.imshow(N_nm_lo, origin="lower", cmap=cmap_d, vmin=0.0, vmax=1.0, aspect="equal", interpolation="bilinear")
    ax_in_lo.set_xticks([])
    ax_in_lo.set_yticks([])
    for sp in ax_in_lo.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.15)
    ax_d.text(in_x + in_w * 0.5, in_h + 0.022, r"$N_{nm}$", transform=ax_d.transAxes, color=c_blue, fontsize=10.6, ha="center", va="bottom", zorder=8)

    # Panel labels (a, b, c, d) positioned cleanly to match Nature Nanotechnology original
    fig.text(0.180, 0.990, "a", fontsize=18.0, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(0.180, 0.785, "b", fontsize=18.0, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(0.008, 0.510, "c", fontsize=18.0, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(0.515, 0.510, "d", fontsize=18.0, fontweight="bold", color="#000000", va="top", ha="left")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "pilot_d01.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
