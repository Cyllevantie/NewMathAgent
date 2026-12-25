"""1:1 replication of Nat Photonics (lib1_05070_p07.png) -> d00098.

Desensitized general title: 双联广角散射时间分辨一维谱演化伪彩热图
Supports live theme switching via NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette
try:
    from core.figures.plot_utils import get_colormap
except ImportError:
    get_colormap = None

# Typography matching journal sans-serif + crisp Chinese
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Pixel-sampled colormap stops from the original figure (low=700 -> high=10,000)
_ORIG_CMAP_STOPS = [
    (0.00, "#5B8EC2"),
    (0.09, "#6490BF"),
    (0.20, "#7DA1B9"),
    (0.30, "#9AB2B2"),
    (0.40, "#BDC5AD"),
    (0.48, "#D9D5A8"),
    (0.57, "#F3E3A5"),
    (0.66, "#F9D092"),
    (0.74, "#F4B37B"),
    (0.82, "#ED956D"),
    (0.90, "#E97051"),
    (0.96, "#E0543D"),
    (1.00, "#DF3D30"),
]


def _resolve_colormap() -> LinearSegmentedColormap:
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        if get_colormap is not None:
            try:
                return get_colormap(env_cmap)
            except Exception:
                pass
        return plt.get_cmap(env_cmap)

    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        if pal and len(pal) >= 3:
            # Anchor dark-to-warm contrast using first few palette tones + light midpoint
            cols = [pal[0], pal[min(2, len(pal) - 1)], "#F2E6BE", pal[min(1, len(pal) - 1)]]
            if len(pal) >= 4:
                cols = [pal[1], pal[3], "#F0E6C8", pal[2], pal[0]]
            return LinearSegmentedColormap.from_list("nma_dynamic_giwaxs", cols, N=512)

    return LinearSegmentedColormap.from_list("orig_giwaxs", _ORIG_CMAP_STOPS, N=512)


def _pseudo_voigt(q: np.ndarray, q0: np.ndarray, sigma: np.ndarray, eta: float = 0.25) -> np.ndarray:
    dx = q - q0
    gauss = np.exp(-0.5 * (dx / sigma) ** 2)
    lorentz = 1.0 / (1.0 + (dx / (sigma * 1.15)) ** 2)
    return (1.0 - eta) * gauss + eta * lorentz


def _smooth_1d(arr: np.ndarray, sigma: float = 4.0) -> np.ndarray:
    return gaussian_filter(arr, sigma=sigma, mode="nearest")


def _synthesize_maps(t: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(20260409)
    T, Q = np.meshgrid(t, q)  # shape (nq, nt)
    nt = t.size
    nq = q.size

    # Shared low-level baseline variation across q (subtle broad scattering bands)
    base_q = (
        850.0
        + 140.0 * np.exp(-0.5 * ((q - 0.84) / 0.085) ** 2)
        - 75.0 * np.exp(-0.5 * ((q - 0.635) / 0.045) ** 2)
        - 65.0 * np.exp(-0.5 * ((q - 0.962) / 0.024) ** 2)
        - 55.0 * np.exp(-0.5 * ((q - 1.040) / 0.026) ** 2)
        + 95.0 * np.exp(-0.5 * ((q - 1.135) / 0.065) ** 2)
    )[:, None]

    # ---------- TOP PANEL (Control / 对照组) ----------
    # Subtle time-dependent displacement / kink around t=54.5 s (crisp flat line matching original)
    kink = -0.0068 * np.exp(-0.5 * ((t - 55.2) / 1.4) ** 2)
    step_shift = -0.0028 * (0.5 * (1.0 + np.tanh((t - 54.0) / 1.9)))
    drift_top = (
        0.9982
        + 0.0020 * np.sin(2.0 * np.pi * t / 56.0 + 0.15)
        - 0.0024 * np.exp(-0.5 * ((t - 34.5) / 10.0) ** 2)
        + 0.0010 * np.sin(2.0 * np.pi * t / 24.0 - 0.8)
        + kink
        + step_shift
    )
    drift_top = _smooth_1d(drift_top, sigma=1.8)

    # Slight time-dependent background breathing & detector striations
    bg_t_top = 1.0 + 0.055 * np.sin(2.0 * np.pi * t / 60.0 + 0.6) + 0.032 * _smooth_1d(rng.normal(size=nt), 4.2)
    bg_t_top = bg_t_top[None, :]
    noise_top = gaussian_filter(rng.normal(0.0, 1.0, size=(nq, nt)), sigma=(0.85, 3.8))
    vert_jitter_top = 14.0 * _smooth_1d(rng.normal(size=nt), 1.4)[None, :]
    z_top = base_q * bg_t_top + 42.0 * noise_top + vert_jitter_top

    # Main peak around q = 1.00 A^-1 (razor-sharp coral-red core, crisp narrow width)
    amp1_top = (
        9100.0
        + 580.0 * np.sin(2.0 * np.pi * t / 85.0 + 0.1)
        - 520.0 * np.exp(-0.5 * ((t - 54.5) / 2.0) ** 2)
        + 480.0 * np.exp(-0.5 * ((t - 78.0) / 14.0) ** 2)
    )[None, :]
    sig1_top = (0.0066 + 0.0005 * np.sin(2.0 * np.pi * t / 50.0))[None, :]
    z_top += amp1_top * _pseudo_voigt(Q, drift_top[None, :], sig1_top, eta=0.14)

    # Subtle secondary halo shoulders around q=0.955 and q=1.06
    z_top += (260.0 + 80.0 * np.sin(2.0 * np.pi * t / 70.0))[None, :] * _pseudo_voigt(
        Q, drift_top[None, :] - 0.052, 0.0125, eta=0.22
    )
    z_top += (165.0 * (0.65 + 0.35 * np.exp(-t / 55.0)))[None, :] * _pseudo_voigt(
        Q, drift_top[None, :] + 0.068, 0.016, eta=0.2
    )

    # Disappearing intermediate-phase band around q = 0.70 A^-1
    fade_top = 0.5 * (1.0 - np.tanh((t - 22.0) / 8.8))
    q0_low_top = 0.703 + 0.0014 * np.sin(2.0 * np.pi * t / 30.0)
    amp_low_top = (2450.0 * fade_top + 170.0 * np.exp(-t / 65.0))[None, :]
    z_top += amp_low_top * _pseudo_voigt(Q, q0_low_top[None, :], 0.0072, eta=0.18)

    # Faint emerging band around q = 0.748 A^-1
    emerge_top = 0.5 * (1.0 + np.tanh((t - 28.0) / 9.0)) * (0.65 + 0.35 * np.exp(-0.5 * ((t - 58.0) / 26.0) ** 2))
    z_top += (560.0 * emerge_top)[None, :] * _pseudo_voigt(Q, 0.748 + 0.0015 * np.sin(T / 18.0), 0.013, eta=0.2)

    # Faint upper band near q = 1.112 A^-1 decaying from t=0..35
    z_top += (340.0 * 0.5 * (1.0 - np.tanh((t - 18.0) / 11.0)))[None, :] * _pseudo_voigt(Q, 1.112, 0.012, eta=0.2)

    # Very subtle horizontal sensor band texture
    row_ripple = 22.0 * _smooth_1d(rng.normal(size=nq), 1.3)[:, None]
    z_top = np.clip(z_top + row_ripple, 700.0, 10000.0)

    # ---------- BOTTOM PANEL (Modulated / 调制组) ----------
    # Smooth trajectory with small double-ripple/constriction around t = 28..35 s
    dip_bot = (
        -0.0032 * np.exp(-0.5 * ((t - 29.0) / 1.6) ** 2)
        + 0.0026 * np.exp(-0.5 * ((t - 33.0) / 1.9) ** 2)
    )
    drift_bot = (
        0.9985
        + 0.0026 * np.exp(-0.5 * ((t - 19.0) / 10.0) ** 2)
        - 0.0040 * (0.5 * (1.0 + np.tanh((t - 35.0) / 6.5)))
        + 0.0009 * np.sin(2.0 * np.pi * t / 36.0 + 0.9)
        + dip_bot
    )
    drift_bot = _smooth_1d(drift_bot, sigma=1.7)

    bg_t_bot = 1.0 + 0.050 * np.sin(2.0 * np.pi * t / 54.0 - 0.5) + 0.028 * _smooth_1d(rng.normal(size=nt), 4.5)
    bg_t_bot = bg_t_bot[None, :]
    noise_bot = gaussian_filter(rng.normal(0.0, 1.0, size=(nq, nt)), sigma=(0.85, 3.8))
    vert_jitter_bot = (
        13.0 * _smooth_1d(rng.normal(size=nt), 1.3)
        + 55.0 * np.exp(-0.5 * ((t - 30.0) / 1.4) ** 2)
    )[None, :]
    z_bot = (base_q * 0.97 + 18.0) * bg_t_bot + 38.0 * noise_bot + vert_jitter_bot

    # Main peak around q = 1.00 A^-1 (slightly softer orange-coral peak than control, brief dip at t~30)
    pinch = 1.0 - 0.36 * np.exp(-0.5 * ((t - 29.2) / 1.5) ** 2)
    amp1_bot = (
        6450.0
        + 750.0 * (0.5 * (1.0 + np.tanh((t - 42.0) / 15.0)))
        - 380.0 * np.exp(-0.5 * ((t - 99.0) / 7.5) ** 2)
    ) * pinch
    sig1_bot = (0.0069 + 0.0012 * np.exp(-0.5 * ((t - 30.0) / 2.5) ** 2))[None, :]
    z_bot += amp1_bot[None, :] * _pseudo_voigt(Q, drift_bot[None, :], sig1_bot, eta=0.18)

    # Very faint halo around q=0.955 and q=1.08
    z_bot += (230.0 * (0.75 + 0.25 * np.cos(2.0 * np.pi * t / 68.0)))[None, :] * _pseudo_voigt(
        Q, drift_bot[None, :] - 0.050, 0.013, eta=0.22
    )
    z_bot += (250.0 * 0.5 * (1.0 - np.tanh((t - 22.0) / 12.0)))[None, :] * _pseudo_voigt(Q, 1.088, 0.0125, eta=0.2)

    # Secondary band around q = 0.70 A^-1: brighter & persists slightly longer, small dip at t=29 then bright island at t=33
    fade_bot = 0.5 * (1.0 - np.tanh((t - 28.5) / 7.5))
    island = 0.46 * np.exp(-0.5 * ((t - 33.2) / 2.8) ** 2)
    dip_low = 1.0 - 0.45 * np.exp(-0.5 * ((t - 29.2) / 1.3) ** 2)
    amp_low_bot = (2950.0 * fade_bot + 2200.0 * island) * dip_low
    z_bot += amp_low_bot[None, :] * _pseudo_voigt(Q, 0.703 + 0.0009 * np.sin(T / 15.0), 0.0072, eta=0.18)

    # Faint continuous diffuse band around q = 0.742 A^-1 from t~28 to end
    emerge_bot = 0.5 * (1.0 + np.tanh((t - 30.0) / 8.0))
    z_bot += (490.0 * emerge_bot)[None, :] * _pseudo_voigt(Q, 0.740, 0.012, eta=0.2)

    z_bot = np.clip(z_bot + row_ripple * 0.85, 700.0, 10000.0)

    # Final tiny smoothing to match clean detector optical PSF
    z_top = gaussian_filter(z_top, sigma=(0.35, 0.45))
    z_bot = gaussian_filter(z_bot, sigma=(0.35, 0.45))
    return z_top, z_bot


def build_figure() -> plt.Figure:
    # Exact original aspect ratio 802 / 629 = 1.275
    fig = plt.figure(figsize=(6.40, 5.02), dpi=240, facecolor="#FFFFFF")

    cmap = _resolve_colormap()
    norm = LogNorm(vmin=700.0, vmax=10000.0)

    # Data grid
    t = np.linspace(0.0, 102.0, 520)
    q = np.linspace(0.60, 1.20, 320)
    z_top, z_bot = _synthesize_maps(t, q)

    # Exact measured layout proportions from original image
    ax_left, ax_w = 0.195, 0.618
    top_bottom, top_h = 0.542, 0.308
    bot_bottom, bot_h = 0.195, 0.308

    ax_top = fig.add_axes([ax_left, top_bottom, ax_w, top_h])
    ax_bot = fig.add_axes([ax_left, bot_bottom, ax_w, bot_h], sharex=ax_top)

    extent = [float(t[0]), float(t[-1]), float(q[0]), float(q[-1])]
    im_top = ax_top.imshow(
        z_top,
        origin="lower",
        aspect="auto",
        extent=extent,
        cmap=cmap,
        norm=norm,
        interpolation="bilinear",
    )
    ax_bot.imshow(
        z_bot,
        origin="lower",
        aspect="auto",
        extent=extent,
        cmap=cmap,
        norm=norm,
        interpolation="bilinear",
    )

    # Axis formatting matching original crisp black frame + outward ticks
    xticks = [0, 25, 50, 75, 100]
    yticks = [0.6, 0.8, 1.0, 1.2]

    for ax in (ax_top, ax_bot):
        ax.set_xlim(0.0, 102.0)
        ax.set_ylim(0.60, 1.20)
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)
        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.8,
            width=0.95,
            color="#111111",
            labelcolor="#111111",
            labelsize=10.5,
            pad=4.0,
        )
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.95)
            sp.set_edgecolor("#111111")

    ax_top.tick_params(axis="x", labelbottom=False)
    ax_bot.set_xticklabels(["0", "25", "50", "75", "100"])
    ax_top.set_yticklabels(["0.6", "0.8", "1.0", "1.2"])
    ax_bot.set_yticklabels(["0.6", "0.8", "1.0", "1.2"])

    # In-panel desensitized concise Chinese labels (exact placement & weight)
    txt_kw = dict(color="#FFFFFF", fontsize=11.0, fontweight="normal")
    ax_top.text(0.975, 0.945, "退火处理\n对照组", transform=ax_top.transAxes, ha="right", va="top", linespacing=1.18, **txt_kw)
    ax_bot.text(0.975, 0.945, "退火处理\n调制组", transform=ax_bot.transAxes, ha="right", va="top", linespacing=1.18, **txt_kw)

    ax_top.text(0.025, 0.055, r"中间相 $\mathrm{M}_2\mathrm{X}_4$", transform=ax_top.transAxes, ha="left", va="bottom", color="#FFFFFF", fontsize=10.5)
    ax_bot.text(0.025, 0.055, r"中间相 $\mathrm{M}_2\mathrm{X}_4$", transform=ax_bot.transAxes, ha="left", va="bottom", color="#FFFFFF", fontsize=10.5)

    # Shared axis labels
    ax_bot.set_xlabel("时间 (s)", fontsize=12.0, color="#111111", labelpad=8.0)
    y_center = 0.5 * (bot_bottom + top_bottom + top_h)
    fig.text(
        0.072,
        y_center,
        r"波矢 $q$ ($\mathrm{\AA}^{-1}$)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )

    # Shared colorbar aligned precisely from bottom panel bottom to top panel top
    cb_left, cb_w = 0.858, 0.036
    cax = fig.add_axes([cb_left, bot_bottom, cb_w, (top_bottom + top_h) - bot_bottom])
    cbar = fig.colorbar(im_top, cax=cax)
    cbar.set_ticks([])
    cbar.minorticks_off()
    cbar.outline.set_linewidth(0.95)
    cbar.outline.set_edgecolor("#111111")

    # Top/bottom numeric labels centered on colorbar (no tick marks, exact Nat Photonics style)
    cb_cx = cb_left + cb_w * 0.5
    fig.text(cb_cx, top_bottom + top_h + 0.018, "10,000", ha="center", va="bottom", fontsize=10.5, color="#111111")
    fig.text(cb_cx, bot_bottom - 0.018, "700", ha="center", va="top", fontsize=10.5, color="#111111")
    fig.text(
        cb_left + cb_w + 0.042,
        y_center,
        "散射强度 (a.u.)",
        rotation=270,
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )

    # Panel label top-left matching original bold 'g'
    fig.text(0.068, 0.905, "g", ha="left", va="center", fontsize=17.5, fontweight="bold", color="#000000")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00098.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
