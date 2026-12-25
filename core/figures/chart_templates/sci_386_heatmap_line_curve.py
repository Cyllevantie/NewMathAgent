# -*- coding: utf-8 -*-
"""1:1 standalone replica of Nature Raman spectroscopy multi-curve comparison (d00386)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087"]
        return {
            "blue": pal[0],
            "orange": pal[1],
            "pink": pal[2],
            "fill_blue": pal[0],
            "fill_orange": pal[1],
            "alpha_blue": 0.32,
            "alpha_orange": 0.30,
            "zero": "#525C65",
        }
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c0, c1, c2 = cmap(0.18), cmap(0.55), cmap(0.86)
        return {
            "blue": c0,
            "orange": c1,
            "pink": c2,
            "fill_blue": c0,
            "fill_orange": c1,
            "alpha_blue": 0.32,
            "alpha_orange": 0.30,
            "zero": "#525C65",
        }
    return {
        "blue": "#0072BD",
        "orange": "#D95319",
        "pink": "#D70051",
        "fill_blue": "#0098E0",
        "fill_orange": "#FCD06B",
        "alpha_blue": 0.25,
        "alpha_orange": 0.45,
        "zero": "#53626E",
    }


def _build_spectra():
    rng = np.random.default_rng(386)
    x = np.linspace(2800.0, 3800.0, 620)

    # 0.29% pure water smooth reference spectrum (classic O-H stretch doublet)
    w_x = np.array([
        2800, 2840, 2880, 2920, 2960, 3000, 3035, 3070, 3100, 3130,
        3160, 3190, 3218, 3245, 3275, 3305, 3335, 3365, 3395, 3412,
        3435, 3465, 3495, 3525, 3555, 3585, 3615, 3645, 3675, 3705,
        3735, 3765, 3800,
    ], dtype=float)
    w_y = np.array([
        0.18, 0.32, 0.62, 1.15, 2.02, 3.25, 4.85, 7.25, 10.6, 14.5,
        18.7, 22.8, 25.9, 27.0, 27.5, 28.0, 28.9, 30.4, 31.5, 31.7,
        30.9, 28.4, 24.4, 20.1, 16.4, 13.4, 10.5, 7.1, 3.9, 1.75,
        0.65, 0.22, 0.12,
    ], dtype=float)
    y_water = PchipInterpolator(w_x, w_y)(x) + rng.normal(0.0, 0.05, size=x.size)
    y_water = np.maximum(y_water, 0.05)

    # Nanoemulsion component spectrum (noisy measured Raman trace)
    n_x = np.array([
        2800, 2822, 2845, 2862, 2875, 2890, 2905, 2925, 2945, 2965,
        2985, 3005, 3025, 3045, 3065, 3085, 3105, 3125, 3145, 3165,
        3182, 3198, 3212, 3228, 3242, 3255, 3268, 3282, 3296, 3312,
        3326, 3340, 3355, 3370, 3386, 3400, 3414, 3428, 3442, 3456,
        3470, 3485, 3500, 3516, 3532, 3548, 3566, 3585, 3602, 3620,
        3638, 3655, 3672, 3690, 3710, 3735, 3760, 3782, 3800,
    ], dtype=float)
    n_y = np.array([
        1.4, 1.0, 1.8, 3.1, 6.2, 10.2, 7.6, 5.8, 4.9, 3.8,
        4.6, 4.1, 4.3, 3.9, 3.6, 4.2, 3.7, 3.2, 3.4, 3.6,
        6.5, 8.1, 7.2, 8.6, 11.4, 11.8, 13.8, 18.2, 22.8, 26.8,
        29.5, 36.2, 40.5, 42.8, 44.5, 49.0, 46.2, 49.1, 43.2, 44.8,
        40.2, 38.4, 35.8, 34.4, 33.4, 32.8, 31.2, 28.2, 24.4, 18.6,
        11.2, 3.4, -1.2, -0.3, -0.4, 0.0, 0.1, 0.2, 0.0,
    ], dtype=float)
    y_nano_base = PchipInterpolator(n_x, n_y)(x)

    # Structured high-frequency Raman ripple matching the original trace character
    ripple = (
        1.05 * np.sin((x - 3000) * 0.28)
        + 0.75 * np.cos((x - 3000) * 0.51 + 0.7)
        + 0.55 * np.sin((x - 3000) * 0.87 + 1.4)
        + rng.normal(0.0, 0.72, size=x.size)
    )
    # Stronger jitter in [3020, 3580], calmer in CH region [2800, 2970] and tail [3660, 3800]
    amp_env = np.zeros_like(x)
    amp_env += 0.22 * np.exp(-((x - 2850) / 110.0) ** 2)
    amp_env += 0.85 * ((x >= 3010) & (x <= 3180))
    amp_env += 1.45 * ((x > 3180) & (x <= 3330))
    amp_env += 2.05 * ((x > 3330) & (x <= 3520))
    amp_env += 0.95 * ((x > 3520) & (x <= 3620))
    amp_env += 0.30 * (x > 3620)
    # Smooth amplitude envelope gently
    kern = np.hanning(19)
    kern /= kern.sum()
    amp_env = np.convolve(amp_env, kern, mode="same")

    # Add a few crisp characteristic sharp spikes near the peak (3395-3495) and 3180-3260
    spikes = (
        2.6 * np.exp(-((x - 3456) / 4.2) ** 2)
        - 3.8 * np.exp(-((x - 3447) / 4.5) ** 2)
        + 1.6 * np.exp(-((x - 3428) / 4.5) ** 2)
        - 3.6 * np.exp(-((x - 3412) / 4.5) ** 2)
        + 2.0 * np.exp(-((x - 3399) / 4.5) ** 2)
        + 2.2 * np.exp(-((x - 3478) / 4.5) ** 2)
        - 2.4 * np.exp(-((x - 3468) / 4.0) ** 2)
        + 2.0 * np.exp(-((x - 3550) / 5.5) ** 2)
        + 2.4 * np.exp(-((x - 3246) / 4.8) ** 2)
        - 2.2 * np.exp(-((x - 3233) / 4.8) ** 2)
        + 2.2 * np.exp(-((x - 3184) / 4.8) ** 2)
        - 2.0 * np.exp(-((x - 3172) / 4.8) ** 2)
        + 1.8 * np.exp(-((x - 3206) / 4.8) ** 2)
    )
    y_nano = y_nano_base + amp_env * ripple * 0.65 + spikes
    # Light 3-point smoothing to emulate spectrometer pixel width
    sk = np.array([0.2, 0.6, 0.2])
    y_nano = np.convolve(np.pad(y_nano, 1, mode="edge"), sk, mode="valid")
    y_nano = np.minimum(y_nano, 49.8)

    # Reference component dashed magenta spectrum (clipped at y=50 under the legend gap)
    t_x = np.array([
        2800, 2812, 2823, 2834, 2845, 2855,
        3021, 3032, 3046, 3060, 3076, 3095, 3115, 3136, 3158, 3180,
        3200, 3220, 3238, 3255, 3272, 3290, 3310, 3330, 3352, 3375,
        3398, 3422, 3445, 3468, 3492, 3516, 3542, 3568, 3592, 3612,
        3632, 3654, 3676, 3702, 3732, 3765, 3800,
    ], dtype=float)
    t_y = np.array([
        26.5, 17.8, 15.1, 18.8, 29.5, 50.0,
        50.0, 36.2, 24.5, 17.2, 13.5, 11.4, 13.0, 16.5, 21.6, 30.8,
        40.8, 49.5, 53.5, 56.8, 52.8, 47.8, 45.6, 44.5, 40.4, 43.8,
        48.5, 51.6, 49.0, 47.2, 38.8, 27.6, 17.0, 8.2, 3.4, 1.0,
        5.8, 14.2, 9.8, 4.1, 1.4, 0.4, 0.2,
    ], dtype=float)
    y_tba_left = PchipInterpolator(t_x[:6], t_y[:6])(x[x <= 2855])
    y_tba_right = PchipInterpolator(t_x[6:], t_y[6:])(x[x >= 3021])
    tba_noise_l = rng.normal(0.0, 0.35, size=y_tba_left.size)
    tba_noise_r = rng.normal(0.0, 0.52, size=y_tba_right.size)
    tba_noise_r *= np.where(x[x >= 3021] < 3680, 1.0, 0.25)
    y_tba = np.full_like(x, np.nan)
    y_tba[x <= 2855] = y_tba_left + tba_noise_l
    y_tba[x >= 3021] = y_tba_right + tba_noise_r
    y_tba = np.clip(y_tba, 0.0, 57.5)
    # Keep exact legend cutout endpoints at y=49.8
    idx_l = np.where(x <= 2855)[0]
    idx_r = np.where(x >= 3021)[0]
    y_tba[idx_l[-1]] = 49.6
    y_tba[idx_r[0]] = 49.6

    return x, y_nano, y_water, y_tba


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    x, y_nano, y_water, y_tba = _build_spectra()

    # Exact aspect ratio 811 x 657 (ar = 1.234)
    fig = plt.figure(figsize=(6.35, 5.20), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.165, 0.175, 0.748, 0.735], facecolor="#FFFFFF")

    # Shaded areas: orange (full span), blue (starting at x = 3100 matching reference)
    # Place water line below blue fill so it subtly mutes inside the overlap region like the reference
    ax.fill_between(x, 0.0, y_water, color=c["fill_orange"], alpha=c["alpha_orange"], linewidth=0, zorder=1)
    l_water, = ax.plot(x, y_water, color=c["orange"], linewidth=1.45, solid_capstyle="round", zorder=2, label="0.29% 纯水")
    mask_blue = x >= 3100.0
    ax.fill_between(
        x[mask_blue],
        0.0,
        np.maximum(y_nano[mask_blue], 0.0),
        color=c["fill_blue"],
        alpha=c["alpha_blue"],
        linewidth=0,
        zorder=3,
    )

    # Zero dashed baseline clearly visible across the entire plot width
    ax.axhline(0.0, color=c["zero"], linestyle=(0, (4.2, 3.2)), linewidth=1.25, zorder=4)

    # Curves
    l_tba, = ax.plot(
        x, y_tba, color=c["pink"], linewidth=1.75,
        linestyle=(0, (2.0, 1.7)), dash_capstyle="butt", zorder=5, label="参比组分光谱",
    )
    l_nano, = ax.plot(x, y_nano, color=c["blue"], linewidth=1.85, solid_joinstyle="round", solid_capstyle="round", zorder=6, label="纳米乳液光谱")

    # Limits, ticks & spines (exact Nature boxed inward-tick styling)
    ax.set_xlim(2800.0, 3800.0)
    ax.set_ylim(-4.8, 64.2)
    ax.set_xticks([2800, 3000, 3200, 3400, 3600, 3800])
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(round(v)):,}"))
    ax.set_yticks([0, 10, 20, 30, 40, 50, 60])

    ax.tick_params(
        axis="both", which="major", direction="in",
        top=True, right=True, bottom=True, left=True,
        length=4.8, width=0.95, pad=6, labelsize=12.5, colors="#111111",
    )
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.95)

    # Axis labels (Chinese, domain-neutral)
    ax.set_xlabel("拉曼位移 (cm$^{-1}$)", fontsize=13.5, labelpad=8, color="#111111")
    ax.set_ylabel("5 s 内光子计数", fontsize=13.5, labelpad=9, color="#111111")

    # Top-left panel tag aligned with top spine just like reference
    fig.text(0.048, 0.892, "d", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#000000")

    # Inline legend inside top area matching 2-column Nature layout:
    # row 1: blue "纳米乳液光谱" (left), orange "0.29% 纯水" (right)
    # row 2: pink dashed "参比组分光谱" (left)
    ax.legend(
        handles=[l_nano, l_tba, l_water],
        labels=["纳米乳液光谱", "参比组分光谱", "0.29% 纯水"],
        loc="upper left",
        bbox_to_anchor=(0.015, 0.992),
        ncol=2,
        frameon=False,
        handlelength=1.15,
        handletextpad=0.55,
        columnspacing=2.65,
        labelspacing=0.65,
        fontsize=11.6,
        borderaxespad=0.25,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
