import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from scipy.special import erf

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return cmap, cmap

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("nma_theme_ramp", pal, N=512)
            return cmap, cmap

    # Exact reference curve ramp (steep azure blue -> steel blue-grey -> olive-tan -> vivid amber-orange)
    curve_stops = [
        (0.00, "#1476EC"),
        (0.28, "#2280EE"),
        (0.46, "#4E89B4"),
        (0.60, "#8E9370"),
        (0.73, "#C79C3A"),
        (0.84, "#F5A207"),
        (1.00, "#FFA700"),
    ]
    curve_cmap = LinearSegmentedColormap.from_list("ref_curve_cmap", curve_stops, N=512)

    # Exact reference inset colorbar ramp (bottom n=1 indigo-violet -> top n=16,520 yellow)
    cb_stops = [
        (0.00, "#4330C4"),
        (0.14, "#4754F4"),
        (0.26, "#2E7FFC"),
        (0.38, "#21A3E2"),
        (0.50, "#04BBC4"),
        (0.62, "#49CA88"),
        (0.74, "#A4C93D"),
        (0.86, "#F8BB3D"),
        (1.00, "#F7E227"),
    ]
    cb_cmap = LinearSegmentedColormap.from_list("ref_cb_cmap", cb_stops, N=512)
    return curve_cmap, cb_cmap


def main():
    rng = np.random.default_rng(20260401)
    curve_cmap, cb_cmap = _build_colormaps()

    fig = plt.figure(figsize=(5.03, 5.37), facecolor="#FFFFFF")
    # Match reference spine geometry exactly: x=[112..461]/503, y=[82..426]/537
    ax = fig.add_axes([0.223, 0.207, 0.694, 0.641])
    ax.set_facecolor("#FFFFFF")

    # Generate dense family of smooth empirical-like cumulative distribution curves
    # Steepest curves (blue) drawn first underneath; widest curves (orange) on top
    n_curves = 1600
    x = np.linspace(-1.0, 1.0, 320)
    t = np.linspace(0.0, 1.0, n_curves)

    # Slight left skew in sigma matching reference bounds tightly:
    # blue core: sigma ~ 0.106, orange outer fan: sigma ~ 0.365 (left) / 0.335 (right)
    sigma_base = 0.106 + (0.345 - 0.106) * (t ** 1.10)
    mu_jitter = rng.normal(0.0, 0.0055, size=n_curves) - 0.010 * t
    sigma_jitter = rng.normal(0.0, 0.0055, size=n_curves)
    sigmas = np.clip(sigma_base + sigma_jitter, 0.098, 0.385)

    # Mild asymmetry factor so left tail spreads slightly wider than right tail,
    # matching reference p=0.05 (x_left=-0.65) vs p=0.95 (x_right=+0.58)
    skew_left = 1.0 + 0.11 * t

    segments = []
    colors = []
    kernel = np.array([0.1, 0.2, 0.4, 0.2, 0.1])
    for i in range(n_curves):
        ti = t[i]
        dx = x - mu_jitter[i]
        eff_sigma = np.where(dx < 0.0, sigmas[i] * skew_left[i], sigmas[i] * (1.0 - 0.03 * ti))
        y = 0.5 * (1.0 + erf(dx / (eff_sigma * np.sqrt(2.0))))

        # Very delicate organic edge texture on outermost orange curves (no stray threads)
        if i > int(0.82 * n_curves):
            noise_amp = 0.0042 * ((ti - 0.82) / 0.18) ** 1.15
            raw_n = rng.normal(0.0, noise_amp, size=len(x))
            smooth_n = np.convolve(raw_n, kernel, mode="same")
            # Zero jitter right at center crossing (0, 0.5) so curves pinch tightly like reference
            pinch = 1.0 - np.exp(-(dx / 0.14) ** 2)
            envelope = 4.0 * y * (1.0 - y)
            y = np.clip(y + smooth_n * envelope * pinch, 0.0, 1.0)
            y = np.maximum.accumulate(y)

        segments.append(np.column_stack([x, y]))
        colors.append(curve_cmap(ti))

    lc = LineCollection(
        segments,
        colors=colors,
        linewidths=0.88,
        alpha=0.86,
        capstyle="round",
        joinstyle="round",
        zorder=2,
        rasterized=False,
    )
    ax.add_collection(lc)

    # Extra subtle orange contour curves tightly hugging the outer boundary
    n_top = 45
    top_segs = []
    for j in range(n_top):
        tj = 0.92 + 0.08 * (j / max(n_top - 1, 1))
        m_j = rng.normal(-0.011, 0.0045)
        s_j = 0.342 + rng.uniform(-0.018, 0.022)
        dx = x - m_j
        eff_s = np.where(dx < 0.0, s_j * 1.11, s_j * 0.97)
        yj = 0.5 * (1.0 + erf(dx / (eff_s * np.sqrt(2.0))))
        raw_n = rng.normal(0.0, 0.006, size=len(x))
        smooth_n = np.convolve(raw_n, kernel, mode="same")
        pinch = 1.0 - np.exp(-(dx / 0.16) ** 2)
        yj = np.clip(yj + smooth_n * (4.0 * yj * (1.0 - yj)) * pinch, 0.0, 1.0)
        yj = np.maximum.accumulate(yj)
        top_segs.append(np.column_stack([x, yj]))
    lc_top = LineCollection(
        top_segs,
        colors=[curve_cmap(0.95 + 0.05 * (k / max(n_top - 1, 1))) for k in range(len(top_segs))],
        linewidths=0.65,
        alpha=0.72,
        zorder=3,
    )
    ax.add_collection(lc_top)

    # Axes limits, ticks, and spines
    ax.set_xlim(-1.0, 1.0)
    ax.set_ylim(0.0, 1.02)

    ax.set_xticks([-0.5, 0.0, 0.5])
    ax.set_xticklabels(["\u22120.5", "0", "0.5"], fontsize=13.5, color="#000000")
    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1.0"], fontsize=13.5, color="#000000")

    ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=1.45, color="#000000", pad=4.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.45)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_linewidth(1.45)
    ax.spines["bottom"].set_color("#000000")
    ax.spines["left"].set_position(("data", -1.0))
    ax.spines["bottom"].set_position(("data", 0.0))

    # Chinese-localized axis labels (zero biomedical terms)
    ax.set_ylabel("概\n率", fontsize=14.5, color="#000000", rotation=0, va="center", ha="center", labelpad=16)
    ax.set_xlabel(r"$G_n - G_n^{\,0}\ (\mathrm{S}\times 10^{-7})$", fontsize=14.5, color="#000000", labelpad=7)

    # Frameless inset vertical colorbar matching reference bbox [0.825, 0.289, 0.070, 0.331]
    cax = fig.add_axes([0.825, 0.289, 0.070, 0.331], zorder=5)
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    cax.imshow(
        grad,
        origin="lower",
        aspect="auto",
        cmap=cb_cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bicubic",
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)

    # Colorbar annotations placed cleanly above and below bar (no overlap)
    cax.text(
        1.06,
        1.05,
        r"$n = 16{,}520$",
        transform=cax.transAxes,
        ha="right",
        va="bottom",
        fontsize=12.5,
        color="#000000",
        clip_on=False,
    )
    cax.text(
        0.50,
        -0.065,
        r"$n = 1$",
        transform=cax.transAxes,
        ha="center",
        va="top",
        fontsize=12.5,
        color="#000000",
        clip_on=False,
    )

    # Bold Nature-style panel letter 'd'
    fig.text(
        0.078,
        0.892,
        "d",
        fontsize=24,
        fontweight="bold",
        fontfamily="DejaVu Sans",
        color="#000000",
        ha="left",
        va="center",
    )

    # Invisible corner anchors preserve exact reference aspect ratio (503x537) under bbox_inches='tight'
    fig.text(0.001, 0.001, " ", fontsize=1)
    fig.text(0.999, 0.999, " ", fontsize=1)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
