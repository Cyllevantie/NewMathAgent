# -*- coding: utf-8 -*-
"""d00084: 角分辨透射光谱二维色散热图与一维特征切片曲线 (1:1 Nature Nanotechnology-style replication)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

try:
    from core.figures.plot_utils import get_colormap  # type: ignore  # noqa: E402
except Exception:
    get_colormap = None


# ---- Typography & vector export defaults ----
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Default to exact Nature Nanotechnol deep-navy/white/black colormap + emerald slice curve."""
    env_pal = str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
    env_custom = str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    env_cmap = str(os.environ.get("NMA_FIG_CMAP") or "").strip()

    has_pal_override = bool(env_pal or env_custom)
    has_cmap_override = bool(env_cmap)

    if has_pal_override:
        pal = list(get_palette("auto"))
        slice_color = pal[0]
        guide_color = "#1F2937"
    else:
        pal = [
            "#214F7E",
            "#295A90",
            "#16395B",
            "#40BF87",
            "#59759A",
            "#9098A1",
            "#DFE3E2",
            "#B5C1C1",
        ]
        slice_color = "#12A862"
        guide_color = "#141619"

    if has_cmap_override:
        cmap = None
        if get_colormap is not None:
            try:
                cmap = get_colormap(env_cmap)
            except Exception:
                cmap = None
        if cmap is None:
            try:
                cmap = plt.get_cmap(env_cmap)
            except Exception:
                cmap = None
        if cmap is None:
            cmap = LinearSegmentedColormap.from_list("custom_env", ["#FFFFFF", pal[0], "#05070A"])
    elif has_pal_override:
        c_mid = pal[1] if len(pal) > 1 else pal[0]
        c_hi = pal[2] if len(pal) > 2 else pal[0]
        cmap = LinearSegmentedColormap.from_list(
            "nma_pal_trans",
            [
                (0.00, "#FFFFFF"),
                (0.20, "#DCE3EA"),
                (0.45, c_hi),
                (0.72, c_mid),
                (1.00, "#05080D"),
            ],
        )
    else:
        # Exact color ramp sampled from lib1_11656_p06.png colorbar:
        # 0.0 white -> 0.2 silver-gray -> 0.4 periwinkle -> 0.6 deep ocean blue -> 0.8 midnight navy -> 1.0 black
        cmap = LinearSegmentedColormap.from_list(
            "nat_nano_transmission",
            [
                (0.00, "#FFFFFF"),
                (0.14, "#DFE2E8"),
                (0.30, "#A0AECC"),
                (0.46, "#5C7BB8"),
                (0.60, "#2A5C93"),
                (0.74, "#15365A"),
                (0.88, "#081421"),
                (1.00, "#000000"),
            ],
        )

    return cmap, slice_color, guide_color


def _fano_field(lam_grid, theta_grid, lam_res, gamma, depth=1.0, peak=0.92, q=-1.0):
    """Smooth asymmetric Fano resonance contribution in transmission [0, 1]."""
    eps = (lam_grid - lam_res) / np.maximum(gamma, 1e-4)
    # Normalized Fano factor in [0, 1]: equals 0 at eps = -q, 1 at eps = 1/q
    f_val = (q + eps) ** 2 / ((1.0 + q**2) * (1.0 + eps**2))
    # Baseline of the Fano factor far from resonance is 1/(1+q^2)
    f_base = 1.0 / (1.0 + q**2)
    return (f_val - f_base), depth, peak


def _simulate_transmission(lam, theta):
    """Synthesize physically realistic angle-resolved photonic-crystal Fano transmission T(theta, lam)."""
    L, Th = np.meshgrid(lam, theta)

    # Slowly varying Fabry-Perot slab background matching original steel-blue gradient
    t_bg = (
        0.595
        + 0.135 * np.power((L - 1500.0) / 120.0, 1.15)
        - 0.018 * (Th / 8.2) * np.sin(np.pi * (L - 1500.0) / 120.0)
        + 0.028 * np.sin(np.pi * (L - 1500.0) / 120.0)
        - 0.022 * (Th / 8.2)
    )
    T = t_bg.copy()

    def apply_mode(lam_c, gamma, q, target_dip=0.02, target_peak=0.86, strength=1.0):
        nonlocal T
        eps = (L - lam_c) / np.maximum(gamma, 1e-3)
        # Positive peak lobe and negative dip lobe derived cleanly from Fano profile
        denom = 1.0 + eps**2
        # Asymmetric normalized deviation in roughly [-1, +1]
        # Dip at eps = -q, peak at eps = 1/q (when q > 0, dip is left and peak is right!)
        if q >= 0:
            dip_raw = ((1.0 + q**2) - (q + eps) ** 2) / denom
        else:
            dip_raw = ((1.0 + q**2) - (q + eps) ** 2) / denom
        f_norm = ((q + eps) ** 2) / ((1.0 + q**2) * denom)  # in [0, 1]
        f_far = 1.0 / (1.0 + q**2)
        # Map cleanly onto [target_dip, target_peak] while keeping far-field == T
        weight = np.clip(strength, 0.0, 1.0)
        blend_w = np.clip((1.0 / (1.0 + 0.12 * eps**2)) * weight, 0.0, 1.0)
        # Exact multiplicative-additive envelope: smooth far tails, true dip & peak near resonance
        local_val = np.where(
            f_norm < f_far,
            target_dip + (T - target_dip) * (f_norm / max(f_far, 1e-4)),
            T + (target_peak - T) * ((f_norm - f_far) / max(1.0 - f_far, 1e-4)),
        )
        T = (1.0 - blend_w) * T + blend_w * local_val
        _ = dip_raw

    # ---- Mode A: Counter-propagating linear guided modes splitting from 1543.0 nm ----
    lam_A_left = 1543.0 - 4.65 * Th
    lam_A_right = 1543.0 + 4.45 * Th
    apply_mode(lam_A_left, gamma=0.19 + 0.011 * Th, q=1.18, target_dip=0.08, target_peak=0.79, strength=0.99)
    apply_mode(lam_A_right, gamma=0.17 + 0.009 * Th, q=1.12, target_dip=0.14, target_peak=0.80, strength=0.98)

    # ---- Mode B- (left-going) and B+/C polaritonic coupled modes ----
    lam_B_left = 1579.4 - 4.72 * Th
    # Ultra-narrow crisp guided resonance fading slightly past the crossing at theta=4 deg
    str_B_left = 1.00 - 0.14 * np.clip((Th - 2.0) / 6.0, 0.0, 1.0)
    apply_mode(lam_B_left, gamma=0.115 + 0.004 * Th, q=1.08, target_dip=0.0, target_peak=0.84, strength=str_B_left)

    # ---- Coupled 2x2 avoided crossing between vertical bright mode C and steep mode B+ ----
    lam_C_bare = 1598.45 - 0.10 * Th - 0.008 * Th**2
    lam_B_right_bare = 1579.6 + 4.78 * Th
    V_coup = 1.45  # coupling strength (nm) producing crisp avoided crossing at ~4.0 deg

    avg = 0.5 * (lam_C_bare + lam_B_right_bare)
    diff = 0.5 * (lam_C_bare - lam_B_right_bare)
    rad = np.sqrt(diff**2 + V_coup**2)
    lam_lower = avg - rad
    lam_upper = avg + rad

    cos2 = 0.5 * (1.0 + diff / rad)
    sin2 = 1.0 - cos2

    gamma_bright = 0.54
    gamma_dark = 0.115
    gam_upper = sin2 * gamma_dark + cos2 * gamma_bright
    gam_lower = cos2 * gamma_dark + sin2 * gamma_bright

    apply_mode(
        lam_lower,
        gamma=gam_lower,
        q=1.18,
        target_dip=0.0,
        target_peak=0.84 + 0.08 * sin2,
        strength=1.0,
    )
    apply_mode(
        lam_upper,
        gamma=gam_upper,
        q=1.20,
        target_dip=0.0,
        target_peak=0.93 - 0.09 * sin2,
        strength=1.0,
    )

    return np.clip(T, 0.0, 1.0)


def main():
    cmap, slice_color, guide_color = _resolve_theme()

    # Exact aspect ratio of lib1_11656_p06.png (1126 x 921 -> ar = 1.223)
    fig = plt.figure(figsize=(7.50, 6.13), dpi=240, facecolor="#FFFFFF")

    # Precise subplot geometry matching original Nature Nanotechnol proportions
    left, width = 0.132, 0.692
    ax_top = fig.add_axes([left, 0.432, width, 0.496], facecolor="#FFFFFF")
    ax_bot = fig.add_axes([left, 0.155, width, 0.186], facecolor="#FFFFFF", sharex=ax_top)
    cax = fig.add_axes([left + width + 0.015, 0.432, 0.032, 0.496])

    # High-resolution spectral & angular grid so razor-sharp Fano dips reach true 0.00
    lam = np.linspace(1500.0, 1620.0, 2400)
    theta = np.linspace(0.0, 8.2, 680)
    T_map = _simulate_transmission(lam, theta)

    slice_angle = 0.30
    slice_idx = int(np.argmin(np.abs(theta - slice_angle)))
    T_slice = T_map[slice_idx, :]

    # ---- Top panel: 2D angle-resolved transmission heatmap ----
    im = ax_top.imshow(
        T_map,
        extent=[lam[0], lam[-1], theta[0], theta[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )

    # Horizontal green dashed slice line at 0.3°
    ax_top.axhline(slice_angle, color=slice_color, ls=(0, (4.0, 2.8)), lw=1.6, zorder=4)
    ax_top.text(
        1501.4,
        slice_angle + 0.28,
        "切片",
        color=slice_color,
        fontsize=11.5,
        ha="left",
        va="bottom",
        zorder=5,
    )

    # Ticks & spines (top panel: clean left + bottom spines, ticks outward)
    ax_top.set_xlim(1500.0, 1620.0)
    ax_top.set_ylim(0.0, 8.2)
    ax_top.set_xticks([1500, 1520, 1540, 1560, 1580, 1600, 1620])
    ax_top.set_xticklabels([])
    ax_top.set_yticks([0, 2, 4, 6, 8])
    ax_top.tick_params(axis="both", which="major", direction="out", length=5.0, width=0.95, labelsize=10.5, colors="#141619")
    ax_top.set_ylabel("入射角 (°)", fontsize=12.5, color="#141619", labelpad=8)
    for spine in ("top", "right"):
        ax_top.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax_top.spines[spine].set_color("#141619")
        ax_top.spines[spine].set_linewidth(0.95)

    # ---- Colorbar ----
    cb = fig.colorbar(im, cax=cax, orientation="vertical")
    cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.set_ticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    cb.ax.tick_params(direction="out", length=4.5, width=0.9, labelsize=10.5, colors="#141619")
    cb.outline.set_edgecolor("#141619")
    cb.outline.set_linewidth(0.75)
    cb.set_label("透射率", fontsize=12.5, color="#141619", rotation=270, labelpad=17)

    # ---- Bottom panel: 1D transmission slice curve at 0.3° ----
    ax_bot.plot(lam, T_slice, color=slice_color, lw=1.80, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    ax_bot.set_ylim(0.0, 1.0)
    ax_bot.set_yticks([0.0, 0.5, 1.0])
    ax_bot.set_yticklabels(["0", "0.5", "1.0"])
    ax_bot.set_xticks([1500, 1520, 1540, 1560, 1580, 1600, 1620])
    ax_bot.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, pos: f"{int(round(x)):,}"))
    # Ensure top shared panel never displays duplicate x-tick labels!
    ax_top.tick_params(axis="x", labelbottom=False)
    ax_bot.tick_params(axis="both", which="major", direction="out", length=5.0, width=0.95, labelsize=10.5, colors="#141619")
    ax_bot.set_ylabel("透射率", fontsize=12.5, color="#141619", labelpad=8)
    ax_bot.set_xlabel("波长 (nm)", fontsize=12.5, color="#141619", labelpad=9)
    for spine in ("top", "right"):
        ax_bot.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax_bot.spines[spine].set_color("#141619")
        ax_bot.spines[spine].set_linewidth(0.95)

    # Inside label "0.3°"
    ax_bot.text(1502.5, 0.90, "0.3°", fontsize=11.5, color="#141619", ha="left", va="top")

    # ---- Linked continuous vertical dashed lines A, B, C spanning both panels (behind emerald curve!) ----
    modes = [
        ("A", 1543.0),
        ("B", 1579.4),
        ("C", 1598.25),
    ]
    for label, lam_m in modes:
        ax_top.axvline(lam_m, color=guide_color, ls=(0, (3.8, 3.0)), lw=1.08, zorder=5)
        ax_bot.axvline(lam_m, color=guide_color, ls=(0, (3.8, 3.0)), lw=1.08, zorder=2)
        fx = left + width * ((lam_m - 1500.0) / 120.0)
        gap_line = Line2D(
            [fx, fx],
            [0.341, 0.432],
            transform=fig.transFigure,
            color=guide_color,
            ls=(0, (3.8, 3.0)),
            lw=1.08,
            zorder=2,
        )
        fig.add_artist(gap_line)
        ax_bot.text(
            lam_m - 1.6,
            0.97,
            label,
            fontsize=11.8,
            color="#141619",
            ha="right",
            va="center",
            clip_on=False,
        )

    # ---- Panel labels ("a" and "b", clean Nature Nanotechnol bold sans-serif) ----
    fig.text(0.040, 0.935, "a", fontsize=17.5, fontweight="bold", color="#0F1115", ha="left", va="center")
    fig.text(0.040, 0.352, "b", fontsize=17.5, fontweight="bold", color="#0F1115", ha="left", va="center")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00084.png")
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
