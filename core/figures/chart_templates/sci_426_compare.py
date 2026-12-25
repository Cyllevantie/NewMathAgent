# -*- coding: utf-8 -*-
"""1:1 replication of Nature-style stacked rainbow FFT peak-splitting spectrum."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return 9 spectrum colors and arrow colors, honoring NMA recolor env vars."""
    default_curves = [
        "#CB4224",  # bottom: brick red
        "#F05B12",  # red-orange
        "#FEA431",  # orange/amber
        "#E5E151",  # yellow
        "#7FE704",  # lime (node)
        "#07C64A",  # bright green
        "#19D5CD",  # cyan
        "#3E9BFE",  # sky blue
        "#4B5ECC",  # top: indigo blue
    ]
    default_arrows = {
        "teal": "#2B9A9A",
        "brown": "#9E4538",
        "red": "#EE1111",
        "black": "#111111",
    }

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        curves = [cmap(v) for v in np.linspace(0.06, 0.94, 9)]
        arrows = {
            "teal": cmap(0.75),
            "brown": cmap(0.22),
            "red": cmap(0.95),
            "black": "#111111",
        }
        return curves, arrows

    if pal_env or cust_env:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            rgb = np.array([matplotlib.colors.to_rgb(c) for c in pal])
            xs_src = np.linspace(0, 1, len(rgb))
            xs_dst = np.linspace(0, 1, 9)
            interp = np.column_stack([np.interp(xs_dst, xs_src, rgb[:, k]) for k in range(3)])
            curves = [tuple(row) for row in interp]
            arrows = {
                "teal": pal[0],
                "brown": pal[min(1, len(pal) - 1)],
                "red": pal[min(2, len(pal) - 1)],
                "black": "#111111",
            }
            return curves, arrows

    return default_curves, default_arrows


def _make_spectrum(x, f1, h1, s1, f2, h2, s2, rng, noise_amp=0.006, extra_peaks=()):
    """Generate a realistic FFT amplitude spectrum with sharp peaks and mild ripples."""
    # Blend Lorentzian and Gaussian lineshape for authentic windowed FFT peaks
    def peak(center, amp, width):
        g = np.exp(-0.5 * ((x - center) / width) ** 2)
        lor = 1.0 / (1.0 + ((x - center) / (width * 1.15)) ** 2)
        return amp * (0.72 * g + 0.28 * lor)

    y = peak(f1, h1, s1)
    if h2 > 0:
        y += peak(f2, h2, s2)
    for c, a, w in extra_peaks:
        y += peak(c, a, w)

    # Subtle side-lobe / experimental baseline fluctuations
    raw = rng.normal(0.0, noise_amp, size=x.size)
    ripples = gaussian_filter1d(raw, sigma=2.2)
    # Slightly stronger ripples near the peak region
    env = 0.45 + 1.8 * np.exp(-0.5 * ((x - 3.6) / 0.85) ** 2)
    y = np.maximum(0.0, y + ripples * env)
    # Clamp very edges slightly flatter like real windowed FFT
    y[:8] *= np.linspace(0.4, 1.0, 8)
    return y


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    curves, arrows = _resolve_colors()
    rng = np.random.default_rng(20250426)

    x = np.linspace(0.0, 7.0, 701)

    # Bottom (i=0) to top (i=8)
    # Each entry: dict of peaks, labels, arrow specs
    specs = [
        # i=0: bottom brick red
        dict(
            f1=3.28, h1=0.66, s1=0.052, f2=3.84, h2=0.08, s2=0.048, noise=0.004,
            extras=[(3.56, 0.025, 0.08)],
            lbl1=r"$f_1 = 3.3\ \mathrm{kT}$", x1=2.92, y1=0.63,
            lbl2=r"$f_2 = 3.9\ \mathrm{kT}$", x2=4.15, y2=0.31,
            arr1=(3.28, 0.69, 3.28, 0.96, "brown"),
            arr2=(3.84, 0.12, 3.84, 0.39, "teal"),
        ),
        # i=1: red-orange
        dict(
            f1=3.37, h1=0.66, s1=0.050, f2=3.77, h2=0.20, s2=0.045, noise=0.0045,
            extras=[(3.55, 0.02, 0.08)],
            lbl1=r"$f_1 = 3.4\ \mathrm{kT}$", x1=3.02, y1=0.63,
            lbl2=r"$f_2 = 3.8\ \mathrm{kT}$", x2=4.12, y2=0.32,
            arr1=(3.37, 0.69, 3.37, 0.96, "brown"),
            arr2=(3.77, 0.24, 3.77, 0.51, "teal"),
        ),
        # i=2: orange
        dict(
            f1=3.45, h1=0.66, s1=0.050, f2=3.78, h2=0.23, s2=0.045, noise=0.005,
            extras=[(3.25, 0.02, 0.09)],
            lbl1=r"$f_1 = 3.4\ \mathrm{kT}$", x1=3.10, y1=0.63,
            lbl2=r"$f_2 = 3.7\ \mathrm{kT}$", x2=4.12, y2=0.32,
            arr1=(3.45, 0.69, 3.45, 0.96, "brown"),
            arr2=(3.78, 0.27, 3.78, 0.54, "teal"),
        ),
        # i=3: yellow (split equal double peak, arrows swapped: brown left, teal right)
        dict(
            f1=3.54, h1=0.64, s1=0.036, f2=3.69, h2=0.64, s2=0.036, noise=0.0055,
            extras=[],
            lbl1=r"$f_1 = 3.5\ \mathrm{kT}$", x1=3.04, y1=0.63,
            lbl2=r"$f_2 = 3.7\ \mathrm{kT}$", x2=4.10, y2=0.30,
            arr1=(3.54, 0.67, 3.43, 0.96, "brown"),
            arr2=(3.69, 0.67, 3.80, 0.96, "teal"),
        ),
        # i=4: lime green (Node / single merged peak)
        dict(
            f1=3.59, h1=0.64, s1=0.058, f2=3.59, h2=0.0, s2=0.05, noise=0.014,
            extras=[(3.20, 0.04, 0.08), (4.05, 0.03, 0.10)],
            lbl1=r"$f_1 = 3.6\ \mathrm{kT}$", x1=3.12, y1=0.62,
            lbl2="节点", x2=4.78, y2=0.32,
            arr1=(3.59, 0.67, 3.59, 0.96, "black"),
            arr2=None,
        ),
        # i=5: bright green (split equal double peak, teal left, red right)
        dict(
            f1=3.55, h1=0.63, s1=0.038, f2=3.68, h2=0.63, s2=0.038, noise=0.0055,
            extras=[(3.615, 0.08, 0.03)],
            lbl1=r"$f_1 = 3.6\ \mathrm{kT}$", x1=3.05, y1=0.63,
            lbl2=r"$f_2 = 3.7\ \mathrm{kT}$", x2=4.10, y2=0.30,
            arr1=(3.55, 0.66, 3.44, 0.95, "teal"),
            arr2=(3.68, 0.66, 3.79, 0.95, "red"),
        ),
        # i=6: cyan
        dict(
            f1=3.45, h1=0.65, s1=0.046, f2=3.69, h2=0.34, s2=0.046, noise=0.007,
            extras=[(3.10, 0.03, 0.12), (4.10, 0.025, 0.15)],
            lbl1=r"$f_1 = 3.5\ \mathrm{kT}$", x1=3.08, y1=0.63,
            lbl2=r"$f_2 = 3.7\ \mathrm{kT}$", x2=4.10, y2=0.31,
            arr1=(3.45, 0.68, 3.45, 0.96, "teal"),
            arr2=(3.69, 0.38, 3.69, 0.66, "brown"),
        ),
        # i=7: sky blue
        dict(
            f1=3.43, h1=0.66, s1=0.048, f2=3.79, h2=0.18, s2=0.044, noise=0.0048,
            extras=[(3.62, 0.015, 0.07)],
            lbl1=r"$f_1 = 3.4\ \mathrm{kT}$", x1=3.06, y1=0.63,
            lbl2=r"$f_2 = 3.8\ \mathrm{kT}$", x2=4.12, y2=0.31,
            arr1=(3.43, 0.69, 3.43, 0.96, "teal"),
            arr2=(3.79, 0.22, 3.79, 0.49, "brown"),
        ),
        # i=8: top indigo blue
        dict(
            f1=3.32, h1=0.66, s1=0.048, f2=3.79, h2=0.16, s2=0.042, noise=0.0052,
            extras=[(3.62, 0.02, 0.06)],
            lbl1=r"$f_1 = 3.3\ \mathrm{kT}$", x1=2.95, y1=0.63,
            lbl2=r"$f_2 = 3.9\ \mathrm{kT}$", x2=4.12, y2=0.31,
            arr1=(3.32, 0.69, 3.32, 0.96, "teal"),
            arr2=(3.79, 0.20, 3.79, 0.47, "brown"),
        ),
    ]

    fig = plt.figure(figsize=(3.95, 8.61), facecolor="#FFFFFF")
    ax = fig.add_axes([0.195, 0.125, 0.725, 0.815])
    ax.set_facecolor("#FFFFFF")

    for i, sp in enumerate(specs):
        y_off = float(i)
        y = _make_spectrum(
            x,
            sp["f1"], sp["h1"], sp["s1"],
            sp["f2"], sp["h2"], sp["s2"],
            rng,
            noise_amp=sp["noise"],
            extra_peaks=sp["extras"],
        )
        # Keep peak strictly below 0.67 so arrows always sit cleanly inside each band
        y = np.minimum(y, 0.67)
        ax.plot(x, y + y_off, color=curves[i], lw=2.05, solid_joinstyle="round", solid_capstyle="round", zorder=3 + i)

        # Left label f1
        ax.text(
            sp["x1"], y_off + sp["y1"], sp["lbl1"],
            ha="right", va="center", fontsize=12.8, color="#111111", zorder=20,
        )
        # Right label f2 / 节点
        ax.text(
            sp["x2"], y_off + sp["y2"], sp["lbl2"],
            ha="left", va="center", fontsize=12.8, color="#111111", zorder=20,
        )

        # Arrows
        for arr in (sp["arr1"], sp["arr2"]):
            if arr is None:
                continue
            xt, yt, x0, y0, ckey = arr
            ax.annotate(
                "",
                xy=(xt, y_off + yt),
                xytext=(x0, y_off + y0),
                arrowprops=dict(
                    arrowstyle="-|>",
                    color=arrows[ckey],
                    lw=1.35,
                    mutation_scale=8.8,
                    shrinkA=0,
                    shrinkB=0,
                ),
                zorder=25,
            )

    # Axes limits, ticks, and spines
    ax.set_xlim(0.0, 7.0)
    ax.set_ylim(-0.44, 8.98)

    ax.set_xticks([0, 2, 4, 6])
    ax.set_xticklabels(["0", "2", "4", "6"], fontsize=13.5, color="#111111")
    ax.set_yticks(np.arange(0.0, 9.0, 1.25))
    ax.set_yticklabels([])

    ax.tick_params(axis="x", which="major", direction="in", length=5.5, width=1.0, pad=6, top=False, color="#111111")
    ax.tick_params(axis="y", which="major", direction="in", length=5.5, width=1.0, right=False, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.set_xlabel("频率 (kT)", fontsize=14.0, color="#111111", labelpad=8)
    ax.set_ylabel("FFT 幅值 (a.u.)", fontsize=14.0, color="#111111", labelpad=14)

    # Bold panel label 'j' top-left outside spine
    fig.text(0.088, 0.935, "j", fontsize=19.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
