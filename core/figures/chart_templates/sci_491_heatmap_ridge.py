import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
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

# Original 18 curve colors (bottom 4.6 K -> top 300 K)
_ORIG_CURVE_COLORS = [
    "#4F1A3D",
    "#452450",
    "#3A3567",
    "#334B7F",
    "#3A6595",
    "#5383AB",
    "#759EBC",
    "#9BB5C7",
    "#BEC2C6",
    "#D4BFB5",
    "#D9AF99",
    "#D49879",
    "#C67E58",
    "#B25F3B",
    "#953E25",
    "#7C271E",
    "#691922",
    "#5B152C",
]

# Original vertical shaded band colors
_ORIG_BAND_LEFT_COLOR = "#F1DFD4"
_ORIG_BAND_RIGHT_COLOR = "#CEDFE9"

# Original colorbar gradient stops (0 -> 1)
_ORIG_CB_STOPS = [
    (0.000, "#9EB0FF"),
    (0.062, "#79ABED"),
    (0.125, "#519FD3"),
    (0.188, "#3685AD"),
    (0.250, "#296988"),
    (0.312, "#1E4C62"),
    (0.375, "#14313F"),
    (0.438, "#111B21"),
    (0.500, "#190C0A"),
    (0.562, "#2A0E01"),
    (0.625, "#3F1201"),
    (0.688, "#591C07"),
    (0.750, "#7B321C"),
    (0.812, "#9C4F3D"),
    (0.875, "#BC6D61"),
    (0.938, "#DD8D86"),
    (1.000, "#FFADAD"),
]

_TEMP_LABELS = [
    "4.6", "10", "20", "30", "40", "50", "60", "70", "80",
    "90", "100", "110", "120", "130", "150", "200", "250", "300",
]


def _gauss(x: np.ndarray, mu: float, sigma: float, amp: float = 1.0) -> np.ndarray:
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _asym_gauss(x: np.ndarray, mu: float, sig_l: float, sig_r: float, amp: float = 1.0) -> np.ndarray:
    sig = np.where(x < mu, sig_l, sig_r)
    return amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)


def _lorentz_blend(x: np.ndarray, mu: float, w: float, amp: float = 1.0, eta: float = 0.3) -> np.ndarray:
    g = np.exp(-0.5 * ((x - mu) / w) ** 2)
    lor = 1.0 / (1.0 + ((x - mu) / (w * 1.15)) ** 2)
    return amp * ((1.0 - eta) * g + eta * lor)


def _generate_spectra(x: np.ndarray) -> list[np.ndarray]:
    rng = np.random.default_rng(491)
    curves: list[np.ndarray] = []

    # 0: 4.6 K — sharper doublet in peach band + steeper rising complex with crisp crest notch
    y0 = (
        _gauss(x, 1.2758, 0.0046, 0.34)
        + _gauss(x, 1.2836, 0.0045, 0.28)
        + _gauss(x, 1.300, 0.0100, 0.24)
        + _gauss(x, 1.316, 0.0095, 0.44)
        + _asym_gauss(x, 1.3330, 0.0110, 0.0055, 0.68)
        + _gauss(x, 1.3412, 0.0033, 0.44)
        + _lorentz_blend(x, 1.328, 0.022, 0.12, 0.35)
        - _gauss(x, 1.3372, 0.0019, 0.11)
    )
    y0 = y0 / y0.max() * 0.86
    curves.append(np.clip(y0, 0.0, None))

    # 1: 10 K
    y1 = (
        _gauss(x, 1.2756, 0.0047, 0.39)
        + _gauss(x, 1.2835, 0.0045, 0.31)
        + _gauss(x, 1.300, 0.0105, 0.25)
        + _gauss(x, 1.316, 0.0098, 0.47)
        + _asym_gauss(x, 1.3326, 0.0112, 0.0058, 0.70)
        + _gauss(x, 1.3408, 0.0035, 0.42)
        + _lorentz_blend(x, 1.328, 0.023, 0.13, 0.35)
        - _gauss(x, 1.3368, 0.0020, 0.11)
    )
    y1 = y1 / y1.max() * 0.87
    curves.append(np.clip(y1, 0.0, None))

    # 2: 20 K
    y2 = (
        _gauss(x, 1.2752, 0.0048, 0.44)
        + _gauss(x, 1.2830, 0.0047, 0.34)
        + _gauss(x, 1.300, 0.0108, 0.23)
        + _gauss(x, 1.316, 0.0100, 0.48)
        + _asym_gauss(x, 1.3320, 0.0115, 0.0080, 0.74)
        + _gauss(x, 1.3395, 0.0040, 0.30)
        + _lorentz_blend(x, 1.334, 0.025, 0.11, 0.30)
    )
    y2 = y2 / y2.max() * 0.88
    curves.append(np.clip(y2, 0.0, None))

    # 3: 30 K — left peak rises sharply to match right broad peak
    y3 = (
        _asym_gauss(x, 1.2768, 0.0072, 0.0080, 0.89)
        + _gauss(x, 1.298, 0.0100, 0.17)
        + _asym_gauss(x, 1.328, 0.0170, 0.0115, 0.74)
        + _gauss(x, 1.356, 0.0170, 0.13)
        + _gauss(x, 1.385, 0.0210, 0.04)
    )
    y3 = y3 / y3.max() * 0.94
    curves.append(np.clip(y3, 0.0, None))

    # 4: 40 K — peach peak dominates, mid-energy hump shrinks
    y4 = (
        _asym_gauss(x, 1.2762, 0.0074, 0.0086, 0.92)
        + _asym_gauss(x, 1.322, 0.0200, 0.0240, 0.36)
        + _gauss(x, 1.366, 0.0190, 0.09)
        + _gauss(x, 1.402, 0.0190, 0.03)
    )
    y4 = y4 / y4.max() * 0.94
    curves.append(np.clip(y4, 0.0, None))

    # 5: 50 K
    y5 = (
        _asym_gauss(x, 1.2752, 0.0074, 0.0086, 0.93)
        + _asym_gauss(x, 1.318, 0.0220, 0.0240, 0.25)
        + _gauss(x, 1.364, 0.0210, 0.11)
        + _gauss(x, 1.398, 0.0190, 0.03)
    )
    y5 = y5 / y5.max() * 0.95
    curves.append(np.clip(y5, 0.0, None))

    # 6: 60 K
    y6 = (
        _asym_gauss(x, 1.2742, 0.0072, 0.0088, 0.93)
        + _gauss(x, 1.315, 0.0230, 0.15)
        + _gauss(x, 1.365, 0.0220, 0.15)
        + _gauss(x, 1.392, 0.0190, 0.04)
    )
    y6 = y6 / y6.max() * 0.94
    curves.append(np.clip(y6, 0.0, None))

    # 7: 70 K — blue peak starts clearly rising
    y7 = (
        _asym_gauss(x, 1.2735, 0.0072, 0.0088, 0.92)
        + _gauss(x, 1.315, 0.0230, 0.11)
        + _lorentz_blend(x, 1.367, 0.0220, 0.29, 0.35)
    )
    y7 = y7 / y7.max() * 0.94
    curves.append(np.clip(y7, 0.0, None))

    # 8: 80 K — both peaks prominent, tiny sharp spike at 1.366
    y8 = (
        _asym_gauss(x, 1.2732, 0.0073, 0.0092, 0.90)
        + _gauss(x, 1.312, 0.0220, 0.11)
        + _asym_gauss(x, 1.369, 0.0250, 0.0240, 0.72)
        + _gauss(x, 1.3655, 0.0012, 0.11)
    )
    curves.append(np.clip(y8, 0.0, None))

    # 9: 90 K — peach peak drops below blue peak
    y9 = (
        _asym_gauss(x, 1.2718, 0.0078, 0.0096, 0.42)
        + _gauss(x, 1.308, 0.0200, 0.07)
        + _asym_gauss(x, 1.370, 0.0215, 0.0195, 0.76)
        + _gauss(x, 1.388, 0.0090, 0.06)
    )
    curves.append(np.clip(y9, 0.0, None))

    # 10: 100 K
    y10 = (
        _asym_gauss(x, 1.2715, 0.0078, 0.0096, 0.29)
        + _gauss(x, 1.310, 0.0200, 0.06)
        + _asym_gauss(x, 1.370, 0.0205, 0.0190, 0.74)
        + _gauss(x, 1.387, 0.0085, 0.10)
    )
    curves.append(np.clip(y10, 0.0, None))

    # 11: 110 K
    y11 = (
        _asym_gauss(x, 1.2710, 0.0082, 0.0096, 0.17)
        + _gauss(x, 1.310, 0.0200, 0.05)
        + _asym_gauss(x, 1.369, 0.0210, 0.0190, 0.75)
        + _gauss(x, 1.379, 0.0095, 0.08)
    )
    curves.append(np.clip(y11, 0.0, None))

    # 12: 120 K
    y12 = (
        _gauss(x, 1.2710, 0.0092, 0.11)
        + _gauss(x, 1.310, 0.0200, 0.04)
        + _asym_gauss(x, 1.3705, 0.0210, 0.0165, 0.77)
        + _gauss(x, 1.378, 0.0078, 0.06)
    )
    curves.append(np.clip(y12, 0.0, None))

    # 13: 130 K
    y13 = (
        _gauss(x, 1.2710, 0.0100, 0.06)
        + _gauss(x, 1.312, 0.0200, 0.04)
        + _asym_gauss(x, 1.3695, 0.0200, 0.0155, 0.79)
        + _gauss(x, 1.361, 0.0055, 0.09)
    )
    curves.append(np.clip(y13, 0.0, None))

    # 14: 150 K — crisp notch at 1.360 creating a small left sub-peak
    y14 = (
        _gauss(x, 1.2700, 0.0130, 0.04)
        + _asym_gauss(x, 1.3675, 0.0215, 0.0145, 0.80)
        + _gauss(x, 1.3565, 0.0046, 0.14)
        - _gauss(x, 1.3600, 0.0017, 0.15)
    )
    y14 = y14 / y14.max() * 0.81
    curves.append(np.clip(y14, 0.0, None))

    # 15: 200 K — crisp triangular peak at ~1.357, sharp V-notch at 1.345, sub-peak at 1.339
    y15 = (
        _lorentz_blend(x, 1.3568, 0.0135, 0.76, 0.35)
        + _gauss(x, 1.3395, 0.0058, 0.40)
        + _asym_gauss(x, 1.335, 0.0240, 0.0100, 0.14)
        - _gauss(x, 1.3448, 0.0032, 0.28)
        + rng.normal(0.0, 0.004, size=x.shape)
    )
    y15 = np.clip(y15, 0.0, None)
    y15 = y15 / y15.max() * 0.77
    curves.append(y15)

    # 16: 250 K — striking twin-peak: main peak at ~1.320, deep V-notch at 1.333, sharp secondary at 1.340
    y16 = (
        _lorentz_blend(x, 1.3202, 0.0135, 0.78, 0.35)
        + _gauss(x, 1.3405, 0.0068, 0.56)
        + _gauss(x, 1.300, 0.0200, 0.10)
        - _gauss(x, 1.3328, 0.0042, 0.38)
        + _gauss(x, 1.375, 0.0200, 0.04)
        + rng.normal(0.0, 0.008, size=x.shape)
    )
    y16 = np.clip(y16, 0.0, None)
    y16 = y16 / y16.max() * 0.79
    curves.append(y16)

    # 17: 300 K — broad asymmetric peak centered ~1.312 reaching close to top border
    y17 = (
        _lorentz_blend(x, 1.3125, 0.0175, 0.86, 0.42)
        + _gauss(x, 1.292, 0.0160, 0.07)
        + _gauss(x, 1.345, 0.0200, 0.05)
        + rng.normal(0.0, 0.011, size=x.shape)
    )
    y17 = np.clip(y17, 0.0, None)
    y17 = y17 / y17.max() * 0.87
    curves.append(y17)

    return curves


def _resolve_colors(n_curves: int):
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env or cmap_env)
    if not recolor:
        cmap = mcolors.LinearSegmentedColormap.from_list("orig_cb", _ORIG_CB_STOPS, N=512)
        return list(_ORIG_CURVE_COLORS), cmap, _ORIG_BAND_LEFT_COLOR, _ORIG_BAND_RIGHT_COLOR

    # Active theme recoloring
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        pal = get_palette("auto")
        cmap = mcolors.LinearSegmentedColormap.from_list("pal_cb", pal[: min(len(pal), 6)], N=512)

    if pal_env or custom_env:
        pal = get_palette("auto")
        curve_cmap = mcolors.LinearSegmentedColormap.from_list("pal_curves", pal[: min(len(pal), 6)], N=256)
        curve_colors = [mcolors.to_hex(curve_cmap(t)) for t in np.linspace(0.0, 1.0, n_curves)]
        band_left = mcolors.to_rgba(pal[0], alpha=0.28)
        band_right = mcolors.to_rgba(pal[1 % len(pal)], alpha=0.28)
    else:
        curve_colors = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.06, 0.94, n_curves)]
        band_left = mcolors.to_rgba(cmap(0.22), alpha=0.26)
        band_right = mcolors.to_rgba(cmap(0.78), alpha=0.26)

    return curve_colors, cmap, band_left, band_right


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    x = np.linspace(1.23, 1.46, 650)
    curves = _generate_spectra(x)
    n_curves = len(curves)
    curve_colors, cb_cmap, band_left, band_right = _resolve_colors(n_curves)

    # Match reference aspect ratio 748 x 1451 (AR = 0.5155) tightly after bbox_inches="tight"
    fig = plt.figure(figsize=(5.52, 9.85), facecolor="#FFFFFF")

    ax = fig.add_axes([0.195, 0.095, 0.595, 0.838])
    cax = fig.add_axes([0.888, 0.095, 0.038, 0.838])

    # Vertical shaded feature bands
    ax.axvspan(1.2615, 1.2855, color=band_left, linewidth=0, zorder=1)
    ax.axvspan(1.3570, 1.3810, color=band_right, linewidth=0, zorder=1)

    # Plot 18 stacked spectra
    for idx, (y_raw, col) in enumerate(zip(curves, curve_colors)):
        y_plot = y_raw + idx
        ax.plot(
            x,
            y_plot,
            color=col,
            linewidth=1.55,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3 + idx,
        )

    # Axis limits and ticks
    ax.set_xlim(1.23, 1.46)
    ax.set_ylim(-0.03, 17.90)

    xticks = [1.25, 1.30, 1.35, 1.40, 1.45]
    ax.set_xticks(xticks)
    ax.set_xticklabels(["1.25", "1.3", "1.35", "1.4", "1.45"], fontsize=11.0, color="#111111")
    ax.tick_params(axis="x", which="major", direction="in", length=5.5, width=1.05, pad=6, top=False)

    ax.set_yticks(np.arange(n_curves))
    ax.set_yticklabels(_TEMP_LABELS, fontsize=11.2, color="#111111")
    ax.tick_params(axis="y", which="major", length=0, pad=6, right=False)

    ax.set_xlabel("能量 (eV)", fontsize=13.0, labelpad=6, color="#111111")
    ax.set_ylabel("温度 (K)", fontsize=13.0, labelpad=8, color="#111111")

    for spine in ax.spines.values():
        spine.set_color("#111111")
        spine.set_linewidth(1.0)

    # Colorbar panel b
    sm = plt.cm.ScalarMappable(norm=mcolors.Normalize(vmin=0.0, vmax=1.0), cmap=cb_cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(1.0)

    cax.yaxis.set_ticks_position("left")
    cax.yaxis.set_label_position("left")
    cax.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
    cax.set_yticklabels(["0", "", "", "", "1"], fontsize=11.0, color="#111111")
    cax.tick_params(axis="y", direction="in", length=3.8, width=0.95, pad=4, right=False)
    cax.set_ylabel("发光信号幅值 (au)", fontsize=12.4, labelpad=6, color="#111111")

    # Panel labels positioned clearly with zero overlap
    fig.text(0.068, 0.938, "a", fontsize=18.5, fontweight="bold", ha="left", va="bottom", color="#000000")
    fig.text(0.822, 0.938, "b", fontsize=18.5, fontweight="bold", ha="left", va="bottom", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
