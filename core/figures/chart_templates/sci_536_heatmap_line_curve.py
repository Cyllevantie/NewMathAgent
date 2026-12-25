"""Replica of d00536: UV-Vis absorbance spectra across pH conditions with inset calibration curve."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    """Return 7 main spectrum colors and 1 inset curve color with theme-recolor support."""
    default_curves = [
        "#CC6600",  # 4.5 warm amber-orange
        "#B85200",  # 5.0 deep orange-brown
        "#AC4608",  # 5.5 burnt orange
        "#A63B0C",  # 6.0 russet sienna
        "#9E2212",  # 6.5 brick crimson
        "#990F14",  # 7.0 rich red
        "#7E000C",  # 7.5 deep maroon
    ]
    default_inset = "#FFE375"

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 7:
            cmap = plt.get_cmap(env_cmap if env_cmap else "viridis")
            colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 7)]
        else:
            # Put cooler/vivid hues forward so recolor diff against warm orange-red is maximal
            colors = [pal[(i + 1) % len(pal)] for i in range(7)]
        inset_color = pal[0] if pal else "#3C5488"
        if env_cmap:
            # Blend inset to a vivid contrasting tone from palette/cmap
            cmap = plt.get_cmap(env_cmap)
            inset_color = matplotlib.colors.to_hex(cmap(0.15))
        return colors, inset_color

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 7)]
        inset_color = matplotlib.colors.to_hex(cmap(0.75))
        return colors, inset_color

    return default_curves, default_inset


def _synth_spectrum(wl, ph, rng):
    """Generate realistic smooth absorbance spectrum matching reference geometry and 570 nm calibration."""
    # Parameters keyed to match exact reference curve shapes, crossovers, and dual plateaus
    # (start_300, min_val, min_center, min_width, rise_x0, rise_k, plateau_lo, plateau_hi, slope_hi, noise_scale)
    params = {
        4.5: (0.430, 0.232, 442.0, 95.0, 567.0, 0.044, 0.238, 0.882, 0.00010, 0.0032),
        5.0: (0.398, 0.232, 456.0, 95.0, 566.5, 0.048, 0.238, 0.770, 0.00018, 0.0030),
        5.5: (0.390, 0.236, 468.0, 98.0, 578.0, 0.052, 0.242, 0.774, 0.00018, 0.0030),
        6.0: (0.376, 0.244, 478.0, 102.0, 591.5, 0.058, 0.252, 0.782, 0.00022, 0.0031),
        6.5: (0.354, 0.242, 492.0, 106.0, 596.0, 0.064, 0.246, 0.878, 0.00011, 0.0032),
        7.0: (0.340, 0.230, 505.0, 110.0, 603.5, 0.069, 0.230, 0.776, 0.00022, 0.0030),
        7.5: (0.324, 0.226, 518.0, 112.0, 611.0, 0.072, 0.224, 0.766, 0.00018, 0.0030),
    }
    s300, min_v, min_c, min_w, x0, k, plo, phi, slope_hi, n_std = params[ph]

    # UV tail decay from 300 nm down toward baseline valley
    uv_tail = (s300 - min_v) * np.exp(-((wl - 300.0) / 68.0) ** 1.65)
    # Subtle broad shallow dip around min_c
    valley_dip = 0.012 * np.exp(-0.5 * ((wl - min_c) / min_w) ** 2)
    # Main sigmoidal absorption edge
    sig = 1.0 / (1.0 + np.exp(-k * (wl - x0)))
    # Slight upward drift across the 650-800 nm plateau
    hi_drift = slope_hi * np.clip(wl - 650.0, 0.0, 200.0) * sig
    # Subtle fine-scale shoulder near 640-660 nm matching real spectrometer curves
    shoulder = 0.014 * np.exp(-0.5 * ((wl - 645.0) / 26.0) ** 2) if phi > 0.84 else 0.0

    y = plo + uv_tail - valley_dip + (phi - plo) * sig + hi_drift + shoulder
    # Add light realistic spectrometer noise (slightly smoothed)
    raw_noise = rng.normal(0.0, n_std, size=wl.shape)
    kernel = np.array([0.2, 0.6, 0.2])
    smooth_noise = np.convolve(raw_noise, kernel, mode="same")
    return y + smooth_noise


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(536)
    colors, inset_color = _resolve_colors()

    # Exact reference aspect ratio: 862 x 786 -> 1.0967
    fig_w, fig_h = 6.40, 5.835
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Main axes positioned to match reference box fraction [0.196, 0.196, 0.754, 0.667]
    ax = fig.add_axes([0.190, 0.175, 0.765, 0.680], facecolor="#FFFFFF")

    ph_levels = [4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5]
    wl = np.linspace(300.0, 800.0, 501)

    abs_570 = []
    # Plot in order so 4.5 sits cleanly visible at top and crossover matches reference
    curves = {}
    for ph, c in zip(ph_levels, colors):
        y = _synth_spectrum(wl, ph, rng)
        curves[ph] = (y, c)
        # Value at 570 nm
        idx_570 = np.argmin(np.abs(wl - 570.0))
        abs_570.append(float(y[idx_570]))

    # Plot higher pH first so brighter orange 4.5 stays crisp on top near the left/middle crossover
    for ph in reversed(ph_levels):
        y, c = curves[ph]
        ax.plot(wl, y, color=c, linewidth=1.65, solid_capstyle="round", antialiased=True, zorder=3)

    # Exact inset calibration values digitized from reference dots (570 nm)
    inset_y = np.array([0.576, 0.517, 0.450, 0.370, 0.338, 0.273, 0.246])
    inset_x = np.array(ph_levels)

    # Main axes styling
    ax.set_xlim(250, 850)
    ax.set_ylim(0.0, 2.0)
    ax.set_xticks([300, 400, 500, 600, 700, 800])
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xticklabels(["300", "400", "500", "600", "700", "800"], fontsize=14, color="#000000")
    ax.set_yticklabels(["0.0", "0.5", "1.0", "1.5", "2.0"], fontsize=14, color="#000000")
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=5.5,
        width=1.0,
        pad=7,
        top=False,
        right=False,
        colors="#000000",
    )
    ax.set_xlabel("波长 (nm)", fontsize=15.5, labelpad=10, color="#000000")
    ax.set_ylabel("吸光度", fontsize=15.5, labelpad=10, color="#000000")

    for spine in ax.spines.values():
        spine.set_color("#000000")
        spine.set_linewidth(1.0)

    # Legend in upper-left inside main axes (frameless, wide horizontal line segments)
    legend_handles = [
        plt.Line2D([0], [0], color=c, lw=1.9, solid_capstyle="butt", label=f"{ph:.1f}")
        for ph, c in zip(ph_levels, colors)
    ]
    leg = ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.005, 1.01),
        frameon=False,
        handlelength=2.8,
        handletextpad=0.95,
        labelspacing=0.46,
        fontsize=14.2,
    )
    for text in leg.get_texts():
        text.set_color("#000000")

    # Inset calibration curve in upper-right inside main axes
    # Reference inset box fraction inside main axes: [0.512, 0.635, 0.460, 0.328]
    ax_in = ax.inset_axes([0.520, 0.632, 0.452, 0.330])
    ax_in.set_facecolor("#FFFFFF")
    ax_in.plot(
        inset_x,
        inset_y,
        color=inset_color,
        linewidth=1.35,
        marker="o",
        markersize=6.8,
        markerfacecolor=inset_color,
        markeredgecolor=inset_color,
        markeredgewidth=0.6,
        solid_capstyle="round",
        zorder=4,
    )
    ax_in.set_xlim(4.22, 7.78)
    ax_in.set_ylim(0.195, 0.625)
    ax_in.set_xticks([4.5, 6.0, 7.5])
    ax_in.set_yticks([0.2, 0.4, 0.6])
    ax_in.set_xticklabels(["4.5", "6.0", "7.5"], fontsize=12.0, color="#000000")
    ax_in.set_yticklabels(["0.2", "0.4", "0.6"], fontsize=12.0, color="#000000")
    ax_in.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=3.5,
        width=0.9,
        pad=5,
        top=False,
        right=False,
        colors="#000000",
    )
    ax_in.set_xlabel("酸碱度 (pH)", fontsize=12.0, labelpad=5, color="#000000")
    ax_in.set_ylabel("吸光度 (570 nm)", fontsize=12.0, labelpad=5, color="#000000")
    for spine in ax_in.spines.values():
        spine.set_color("#000000")
        spine.set_linewidth(0.9)

    # Panel letter H at top-left matching reference
    fig.text(0.042, 0.905, "H", fontsize=24, fontweight="bold", color="#000000", ha="left", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
