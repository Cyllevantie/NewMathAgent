"""1:1 Replicated Template: d00106 (Nature Sustainability)
High-density time-resolved rainbow-gradient transient absorption spectra evolution.
Supports live recoloring via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# Chinese + publication typography setup
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# Exact rainbow gradient stops sampled from lib1_11214_p01.png (0.1 ps -> 7 ns)
# Thin dark-green rim -> broad luminous yellow-gold -> bright orange -> vivid fiery red
_DEFAULT_STOPS = [
    (0.00, "#2E6A2A"),  # deep forest green (0.1 ps thin top rim & 500-570nm valley)
    (0.08, "#6E982A"),  # olive green
    (0.18, "#B8BD2A"),  # chartreuse-olive
    (0.32, "#EBC526"),  # luminous golden yellow
    (0.48, "#F2A526"),  # sunny amber-orange
    (0.64, "#F66F25"),  # bright tangerine orange
    (0.80, "#F93C23"),  # fiery orange-red
    (1.00, "#FA1F22"),  # vivid crimson-vermilion red (7 ns)
]


def _resolve_colormap() -> LinearSegmentedColormap:
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        try:
            return plt.get_cmap(cmap_env)
        except Exception:
            pass

    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        if isinstance(pal, (list, tuple)) and len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_custom_ta", list(pal), N=256)

    return LinearSegmentedColormap.from_list("orig_nat_sustain_ta", _DEFAULT_STOPS, N=256)


def _simulate_spectra(seed: int = 42):
    rng = np.random.default_rng(seed)

    # Dense wavelength grids for the two broken spectral windows
    wl_l = np.linspace(500.0, 750.0, 260)
    wl_r = np.linspace(960.0, 1300.0, 260)

    # 86 logarithmic delay curves from 0.1 ps to 7 ns
    # Slight non-uniform cluster spacing reproduces the authentic airy white gaps in the orange region
    u_early = np.linspace(0.00, 0.56, 46)
    u_mid = np.array([0.59, 0.62, 0.65, 0.68, 0.705, 0.735, 0.765, 0.79, 0.815])
    u_late = np.linspace(0.835, 1.00, 31)
    u = np.concatenate([u_early, u_mid, u_late])

    # Exact rainbow physical envelope matching lib1_11214_p01.png 1:1:
    # - Fast rise at 500-565 nm so ONLY dark forest green sticks out below red on the left!
    # - Broad smooth decay at 570-750 nm so peak at 690 nm is glowing golden-yellow with thin olive crest!
    b_l_peak = (
        0.58
        + 1.66 * np.exp(-((wl_l - 694.0) / 118.0) ** 2)
        - 0.14 * np.exp(-((wl_l - 750.0) / 38.0) ** 2)
    )
    b_l_late = (
        0.58
        + 0.34 * np.exp(-((wl_l - 635.0) / 86.0) ** 2)
        - 0.08 * np.exp(-((wl_l - 750.0) / 36.0) ** 2)
    )
    bleach_fast = -0.68 * np.exp(-((wl_l - 500.0) / 48.0) ** 2)

    # Right panel (960–1300 nm): broad plateau ~1.54 -> 1.38 early, decays to ~0.26 -> 0.02 late with crisp dip near 1280 nm
    r_env = np.linspace(1.0, 0.14, len(u)) ** 1.06
    jump_r = 0.055 * np.tanh((0.58 - u) * 28.0) + 0.048 * np.tanh((0.72 - u) * 28.0)

    spectra_l = []
    spectra_r = []
    for k, uk in enumerate(u):
        # Smooth linear-ish decay at main peak (keeps golden-yellow rich all the way up to ~2.18!)
        w_peak = (1.0 - uk) ** 1.04
        # Ultra-fast recovery of the 500-565 nm dip (only dark green peeks below fiery red!)
        w_bleach = np.exp(-10.5 * uk)
        yl = w_peak * b_l_peak + (1.0 - w_peak) * b_l_late + w_bleach * bleach_fast
        # Gentle broader shoulder around 580-660 nm
        yl += 0.10 * np.sin(np.pi * uk) * np.exp(-((wl_l - 600.0) / 92.0) ** 2)
        sig_l = 0.058 + 0.040 * ((wl_l - 500.0) / 250.0) ** 1.2
        noise_l = rng.normal(0.0, sig_l, size=wl_l.shape)
        ripple_l = 0.026 * np.sin(wl_l * 0.44 + k * 0.7) * np.exp(-((wl_l - 690.0) / 88.0) ** 2)
        yl = np.clip(yl + noise_l + ripple_l, -0.14, 2.34)
        spectra_l.append(yl)

        yr_base = (
            1.28 * r_env[k] * (1.0 - 0.13 * ((wl_r - 960.0) / 340.0))
            + jump_r[k]
            + 0.12
            - 0.14 * (1.0 - r_env[k]) * np.exp(-((wl_r - 1282.0) / 14.0) ** 2)
            + 0.048 * np.exp(-((wl_r - 1045.0) / 110.0) ** 2)
        )
        # Slight early top green curve cap around 1.58
        if uk < 0.08:
            yr_base -= 0.08 * (1.0 - uk / 0.08)
        sig_r = 0.036 + 0.028 * ((wl_r - 960.0) / 340.0) ** 1.8
        raw_nr = rng.normal(0.0, sig_r * 1.15, size=wl_r.shape)
        kernel = np.array([0.2, 0.6, 0.2])
        noise_r = np.convolve(raw_nr, kernel, mode="same")
        yr = yr_base + noise_r
        spectra_r.append(yr)

    return wl_l, wl_r, u, spectra_l, spectra_r


def _draw_break_marks(ax_l, ax_r):
    """Crisp parallel double-slash break marks (//) across top and bottom borders inside the gap."""
    kw = dict(color="#000000", linewidth=1.15, clip_on=False, solid_capstyle="round")
    dx_half = 0.011
    dy_half = 0.024
    # Place slashes centered inside the small gap on the left axis right edge and right axis left edge
    # Using axis-fraction coordinates so placement stays razor-sharp at any DPI
    for xpos in (1.008, 1.040):
        # Bottom spine break
        ax_l.plot([xpos - dx_half, xpos + dx_half], [-dy_half, dy_half], transform=ax_l.transAxes, **kw)
        # Top spine break
        ax_l.plot([xpos - dx_half, xpos + dx_half], [1.0 - dy_half, 1.0 + dy_half], transform=ax_l.transAxes, **kw)


def build_figure() -> plt.Figure:
    cmap = _resolve_colormap()
    wl_l, wl_r, u, spectra_l, spectra_r = _simulate_spectra(seed=42)

    # Exact aspect ratio matching original 788x666 (1.183)
    fig = plt.figure(figsize=(6.45, 5.45), facecolor="#FFFFFF")
    gs = gridspec.GridSpec(
        1, 2,
        width_ratios=[237, 330],
        wspace=0.042,
        left=0.175,
        right=0.955,
        bottom=0.155,
        top=0.905,
    )
    ax_l = fig.add_subplot(gs[0, 0])
    ax_r = fig.add_subplot(gs[0, 1], sharey=ax_l)

    for ax in (ax_l, ax_r):
        ax.set_facecolor("#FFFFFF")
        ax.axhline(0.0, color="#111111", linewidth=0.95, zorder=10)

    # Draw dense curves from early (dark green, back) -> late (fiery red, front)
    # That accurately lets dark green peak tops show ABOVE red at 690 nm AND green dip show BELOW red at 510 nm!
    for k, uk in enumerate(u):
        # Slightly shift curve coloring so top green is rich and bottom red is luminous
        col = cmap(float(np.clip(uk, 0.0, 1.0)))
        lw = 1.25 if k < 6 else (1.15 if k % 3 == 0 else 1.05)
        ax_l.plot(wl_l, spectra_l[k], color=col, linewidth=lw, alpha=0.96, zorder=2 + k * 0.01)
        ax_r.plot(wl_r, spectra_r[k], color=col, linewidth=lw, alpha=0.96, zorder=2 + k * 0.01)

    # Exact axis limits
    ax_l.set_xlim(500.0, 750.0)
    ax_r.set_xlim(960.0, 1300.0)
    ax_l.set_ylim(-0.18, 2.50)

    # Exact tick positions & clean outward style
    ax_l.set_xticks([500, 600, 700])
    ax_r.set_xticks([1000, 1100, 1200, 1300])
    ax_r.xaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))
    ax_l.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax_l.yaxis.set_major_formatter(FuncFormatter(lambda y, pos: "0" if abs(y) < 1e-9 else f"{y:.1f}"))

    for ax in (ax_l, ax_r):
        ax.tick_params(
            axis="x", which="major", direction="out", length=6.0, width=0.95,
            labelsize=12.5, colors="#000000", pad=6.5, top=False,
        )
        for sp in ("top", "bottom"):
            ax.spines[sp].set_color("#000000")
            ax.spines[sp].set_linewidth(0.95)

    ax_l.tick_params(
        axis="y", which="major", direction="out", length=6.0, width=0.95,
        labelsize=12.5, colors="#000000", pad=6.0, right=False,
    )
    ax_l.spines["left"].set_color("#000000")
    ax_l.spines["left"].set_linewidth(0.95)
    ax_l.spines["right"].set_visible(False)

    ax_r.spines["left"].set_visible(False)
    ax_r.spines["right"].set_color("#000000")
    ax_r.spines["right"].set_linewidth(0.95)
    ax_r.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)

    # Crisp double-slash axis break marks on top & bottom
    _draw_break_marks(ax_l, ax_r)

    # Exact match: peak sits gently right near 2.30, red fills densely across 500-750 nm
    ax_l.annotate(
        "",
        xy=(619.0, 0.30),
        xytext=(505.0, 1.88),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.22",
            color="#000000",
            linewidth=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=20,
    )
    ax_l.text(508.0, 2.04, "0.1 ps", fontsize=11.5, color="#000000", ha="left", va="bottom", zorder=21)
    ax_l.text(622.0, 0.21, "7 ns", fontsize=11.5, color="#000000", ha="left", va="top", zorder=21)

    # Clean publication axis labels (concise Chinese + universal physics units)
    ax_l.set_ylabel("瞬态光密度变化 (m$\\Delta$OD)", fontsize=13.5, color="#000000", labelpad=9.0)
    fig.text(0.565, 0.052, "波长 (nm)", fontsize=13.5, color="#000000", ha="center", va="center")

    # Bold lowercase panel tag "a" at top-left outside axis frame
    fig.text(0.072, 0.922, "a", fontsize=19, fontweight="bold", color="#000000", ha="left", va="center")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00106.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
