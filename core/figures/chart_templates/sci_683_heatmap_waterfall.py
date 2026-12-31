# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as MplPath
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _has_custom_palette() -> bool:
    return bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())


def _has_custom_cmap() -> bool:
    return bool(os.environ.get("NMA_FIG_CMAP", "").strip())


def _build_colorthemes():
    use_pal = _has_custom_palette()
    use_cmap = _has_custom_cmap()

    if use_cmap:
        cmap_env = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
    else:
        cmap_env = None

    if use_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
    else:
        pal = None

    # Panel b signal-amplitude colormap (reference: periwinkle -> teal -> dark -> rust -> salmon pink)
    if cmap_env is not None:
        cmap_b = cmap_env
    elif pal is not None:
        cmap_b = mcolors.LinearSegmentedColormap.from_list("recolor_b", pal[: min(len(pal), 6)], N=256)
    else:
        cmap_b = mcolors.LinearSegmentedColormap.from_list(
            "pl_amp",
            [
                (0.00, "#97B5FD"),
                (0.14, "#72A0E2"),
                (0.28, "#2C6D91"),
                (0.41, "#0B2433"),
                (0.50, "#120D0C"),
                (0.64, "#5E2114"),
                (0.79, "#AE5848"),
                (0.91, "#E28884"),
                (1.00, "#FBA8B0"),
            ],
            N=256,
        )

    # Panel d transport-mode colormap (reference: deep navy -> steel blue -> off-white -> ochre -> dark espresso)
    if cmap_env is not None:
        cmap_d = cmap_env
    elif pal is not None:
        cmap_d = mcolors.LinearSegmentedColormap.from_list("recolor_d", [pal[0], "#F0F2F4", pal[min(2, len(pal) - 1)]], N=256)
    else:
        cmap_d = mcolors.LinearSegmentedColormap.from_list(
            "transport_mode",
            [
                (0.00, "#001C55"),
                (0.18, "#024A7A"),
                (0.34, "#40799A"),
                (0.47, "#E8EFF2"),
                (0.56, "#DED1BE"),
                (0.73, "#A37234"),
                (0.88, "#63320A"),
                (1.00, "#3A1502"),
            ],
            N=256,
        )

    # Panel a waterfall curve colors (18 curves, bottom 4.6 K -> top 300 K)
    if pal is not None:
        cmap_a = mcolors.LinearSegmentedColormap.from_list("recolor_a", pal[: min(len(pal), 6)], N=256)
        curve_colors = [cmap_a(v) for v in np.linspace(0.0, 1.0, 18)]
        band_left = mcolors.to_rgba(pal[0], alpha=0.22)
        band_right = mcolors.to_rgba(pal[1], alpha=0.22)
    elif cmap_env is not None:
        curve_colors = [cmap_env(v) for v in np.linspace(0.08, 0.92, 18)]
        band_left = mcolors.to_rgba(cmap_env(0.2), alpha=0.22)
        band_right = mcolors.to_rgba(cmap_env(0.8), alpha=0.22)
    else:
        cmap_a = mcolors.LinearSegmentedColormap.from_list(
            "waterfall_ref",
            [
                (0.00, "#4B1840"),
                (0.10, "#3C275A"),
                (0.22, "#2D4C7A"),
                (0.35, "#497AA8"),
                (0.48, "#93AFC9"),
                (0.56, "#C5C3C9"),
                (0.66, "#D8BDA8"),
                (0.76, "#D09572"),
                (0.86, "#A6523A"),
                (0.94, "#7B2527"),
                (1.00, "#5B1A33"),
            ],
            N=256,
        )
        curve_colors = [cmap_a(v) for v in np.linspace(0.0, 1.0, 18)]
        band_left = "#EDD6C6"
        band_right = "#BDD3E4"

    # Panel c curve colors
    if pal is not None:
        c_t1 = pal[0]
        c_t2 = pal[1]
    elif cmap_env is not None:
        c_t1 = cmap_env(0.20)
        c_t2 = cmap_env(0.82)
    else:
        c_t1 = "#0E5D94"
        c_t2 = "#8E2810"

    return cmap_b, cmap_d, curve_colors, band_left, band_right, c_t1, c_t2


def _gauss(x, mu, sig, amp):
    return amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)


def _asym_peak(x, mu, sig_l, sig_r, amp):
    sig = np.where(x < mu, sig_l, sig_r)
    return amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)


def _generate_spectra(e: np.ndarray, rng: np.random.Generator):
    temps = [4.6, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 150, 200, 250, 300]
    specs = []

    for i, t in enumerate(temps):
        if t <= 20:
            # Low T: smaller peak at ~1.28 eV + dominant asymmetric broad band at ~1.335 eV
            a_l = 0.42 + 0.008 * t
            a_m = 0.90 - 0.002 * t
            y = (
                _asym_peak(e, 1.279, 0.0085, 0.011, a_l)
                + _asym_peak(e, 1.337, 0.025, 0.0065, a_m)
                + _gauss(e, 1.309, 0.013, 0.25)
                + _gauss(e, 1.356, 0.014, 0.04)
            )
            if t == 4.6:
                y += _gauss(e, 1.338, 0.004, 0.08) + _gauss(e, 1.279, 0.004, 0.12)
            elif t == 10:
                y += _gauss(e, 1.338, 0.0045, 0.08) + _gauss(e, 1.331, 0.005, 0.05)
            elif t == 20:
                y += _gauss(e, 1.331, 0.005, 0.08) + _gauss(e, 1.309, 0.005, 0.05)
            noise_amp = 0.007
        elif t <= 40:
            frac = (t - 20) / 20.0
            y = (
                _asym_peak(e, 1.278, 0.0085, 0.0095, 0.72 + 0.18 * frac)
                + _asym_peak(e, 1.326, 0.022, 0.016, 0.65 - 0.20 * frac)
                + _gauss(e, 1.358, 0.024, 0.10 + 0.03 * frac)
                + _gauss(e, 1.402, 0.014, 0.035)
            )
            noise_amp = 0.005
        elif t <= 80:
            frac = (t - 50) / 30.0
            y = (
                _asym_peak(e, 1.277 - 0.003 * frac, 0.0085, 0.010, 0.96 - 0.04 * abs(frac - 0.4))
                + _gauss(e, 1.318 - 0.002 * frac, 0.020, 0.28 - 0.08 * frac)
                + _gauss(e, 1.358 + 0.008 * frac, 0.026, 0.20 + 0.14 * frac)
            )
            if t == 80:
                y += _gauss(e, 1.367, 0.0028, 0.06)
            noise_amp = 0.004
        elif t == 90:
            y = (
                _gauss(e, 1.273, 0.009, 0.34)
                + _gauss(e, 1.330, 0.024, 0.22)
                + _asym_peak(e, 1.368, 0.021, 0.021, 0.85)
                + _gauss(e, 1.369, 0.003, 0.06)
            )
            noise_amp = 0.004
        elif t <= 150:
            frac = (t - 100) / 50.0
            mu_r = 1.369 - 0.0025 * frac
            a_l = max(0.03, 0.14 - 0.09 * frac)
            y = (
                _gauss(e, 1.271, 0.0095, a_l)
                + _gauss(e, 1.332, 0.025, 0.24 + 0.04 * frac)
                + _asym_peak(e, mu_r, 0.018 + 0.004 * frac, 0.019 + 0.003 * frac, 0.92 + 0.05 * frac)
            )
            if t == 150:
                y += _gauss(e, 1.357, 0.004, 0.09)
            noise_amp = 0.004
        elif t == 200:
            y = (
                _asym_peak(e, 1.356, 0.024, 0.022, 0.78)
                + _gauss(e, 1.357, 0.006, 0.17)
                + _gauss(e, 1.339, 0.007, 0.26)
                + _gauss(e, 1.318, 0.020, 0.13)
            )
            noise_amp = 0.005
        elif t == 250:
            y = (
                _asym_peak(e, 1.324, 0.022, 0.023, 0.65)
                + _gauss(e, 1.320, 0.007, 0.22)
                + _gauss(e, 1.339, 0.006, 0.23)
            )
            noise_amp = 0.006
        else:  # 300 K
            y = _asym_peak(e, 1.312, 0.021, 0.019, 0.94) + _gauss(e, 1.274, 0.012, 0.05)
            noise_amp = 0.013

        noise = rng.normal(0.0, noise_amp, size=e.shape)
        if t < 300:
            noise = gaussian_filter(noise, sigma=0.7)
        y = np.clip(y + noise, 0.0, None)
        # Normalize peak near ~0.95 (except very high/low kept visually faithful)
        y = y / max(y.max(), 1e-6) * (0.98 if t in (30, 50, 60, 70, 80, 100, 110, 120, 150) else 0.95)
        # Slight edge tapering so baseline meets 0 cleanly
        taper = np.clip((e - 1.23) / 0.02, 0.0, 1.0) * np.clip((1.46 - e) / 0.02, 0.0, 1.0)
        y = y * (0.35 + 0.65 * taper)
        specs.append(y)

    return temps, specs


def _generate_map_fields(rng: np.random.Generator):
    ny, nx = 175, 135
    yy, xx = np.mgrid[0:ny, 0:nx]
    x = xx / (nx - 1.0)
    y = yy / (ny - 1.0)  # y=0 bottom, y=1 top

    # Shared polygonal sample outline (normalized coords)
    poly = np.array([
        [0.05, 0.96],
        [0.10, 0.72],
        [0.24, 0.45],
        [0.37, 0.14],
        [0.50, 0.02],
        [0.92, 0.02],
        [0.95, 0.16],
        [0.94, 0.36],
        [0.82, 0.54],
        [0.64, 0.74],
        [0.51, 0.88],
        [0.44, 0.97],
        [0.05, 0.96],
    ])

    poly_path = MplPath(poly[:-1])
    pts = np.column_stack([x.ravel(), y.ravel()])
    inside = poly_path.contains_points(pts).reshape(ny, nx)
    inside_soft = gaussian_filter(inside.astype(float), sigma=5.0)

    # Fixed reference circle marker
    circle_xy = (0.65, 0.21)
    circle_r = 0.072

    def spot(x0, y0, sx, sy, amp):
        return amp * np.exp(-0.5 * (((x - x0) / sx) ** 2 + ((y - y0) / sy) ** 2))

    # Base gentle smooth fluctuation
    smooth_bg = gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=12.0)
    smooth_bg = smooth_bg / (np.std(smooth_bg) + 1e-6) * 0.028

    # 300 K (top): grainy cyan-teal noisy background + single bright spot in circle
    bg_300 = 0.24 + 0.05 * inside_soft + rng.normal(0.0, 0.075, (ny, nx))
    field_300 = (
        bg_300
        + spot(0.65, 0.21, 0.066, 0.062, 0.74)
        + spot(0.56, 0.26, 0.088, 0.082, 0.36)
        + spot(0.46, 0.33, 0.105, 0.095, 0.18)
    )
    field_300 = np.clip(field_300, 0.03, 0.99)

    # 110 K: smooth periwinkle background + intense hot spot in circle + faint upper-left spots
    field_110 = (
        0.07 + 0.045 * inside_soft + smooth_bg * 0.8
        + spot(0.65, 0.21, 0.068, 0.062, 0.92)
        + spot(0.60, 0.22, 0.100, 0.090, 0.24)
        + spot(0.31, 0.82, 0.055, 0.050, 0.17)
        + spot(0.38, 0.62, 0.065, 0.060, 0.12)
        + spot(0.56, 0.34, 0.070, 0.065, 0.13)
    )
    field_110 = np.clip(field_110, 0.02, 0.99)

    # 80 K: several bright dark-ringed spots along the left + bright spot overlapping bottom-left of circle
    field_80 = (
        0.065 + 0.095 * inside_soft + smooth_bg
        + spot(0.31, 0.81, 0.060, 0.055, 0.88)
        + spot(0.33, 0.63, 0.060, 0.055, 0.42)
        + spot(0.41, 0.36, 0.062, 0.058, 0.84)
        + spot(0.65, 0.20, 0.072, 0.066, 0.82)
        + spot(0.58, 0.13, 0.058, 0.050, 0.72)
        + spot(0.75, 0.27, 0.100, 0.100, 0.19)
    )
    field_80 = np.clip(field_80, 0.02, 0.99)

    # 4.6 K: sharp isolated bright spots inside polygon
    field_4 = (
        0.06 + 0.045 * inside_soft + smooth_bg
        + spot(0.31, 0.84, 0.055, 0.050, 0.88)
        + spot(0.34, 0.63, 0.052, 0.048, 0.80)
        + spot(0.77, 0.54, 0.058, 0.053, 0.85)
        + spot(0.52, 0.12, 0.062, 0.052, 0.88)
        + spot(0.60, 0.16, 0.048, 0.042, 0.55)
        + spot(0.41, 0.38, 0.058, 0.055, 0.38)
        + spot(0.24, 0.90, 0.045, 0.040, 0.22)
    )
    field_4 = np.clip(field_4, 0.02, 0.99)

    return [field_300, field_110, field_80, field_4], poly, circle_xy, circle_r


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(683)
    cmap_b, cmap_d, curve_colors, band_left, band_right, c_t1, c_t2 = _build_colorthemes()

    # Reference dimensions: 1537 x 1350 -> AR = 1.1385
    fig = plt.figure(figsize=(10.25, 9.00), facecolor="#FFFFFF")

    # Invisible corner anchors on a full-figure axis to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], marker=",", linestyle="none", color="#FFFFFF", alpha=0.01)

    # Panel labels (bold lowercase sans-serif matching Nature style)
    fig.text(0.008, 0.992, "a", fontsize=16, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.360, 0.992, "b", fontsize=16, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.648, 0.992, "c", fontsize=16, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.648, 0.464, "d", fontsize=16, fontweight="bold", ha="left", va="top", color="#111111")

    # =========================================================================
    # Panel a: Waterfall spectrum plot
    # =========================================================================
    ax_a = fig.add_axes([0.072, 0.068, 0.270, 0.892])
    e = np.linspace(1.23, 1.46, 520)
    temps, specs = _generate_spectra(e, rng)

    ax_a.axvspan(1.261, 1.285, color=band_left, alpha=0.82, lw=0, zorder=0)
    ax_a.axvspan(1.357, 1.381, color=band_right, alpha=0.82, lw=0, zorder=0)

    offsets = np.arange(len(temps), dtype=float)
    for i, (y, off, col) in enumerate(zip(specs, offsets, curve_colors)):
        # Subtle white mask beneath each curve? No, reference curves overlap cleanly without fill
        ax_a.plot(e, y + off, color=col, lw=1.65, solid_capstyle="round", zorder=2 + i * 0.1)

    ax_a.set_xlim(1.23, 1.46)
    ax_a.set_ylim(0.0, 18.18)
    ax_a.set_xticks([1.25, 1.30, 1.35, 1.40, 1.45])
    ax_a.set_xticklabels(["1.25", "1.3", "1.35", "1.4", "1.45"], fontsize=10.5)
    ax_a.set_yticks(offsets)
    ax_a.set_yticklabels([f"{t:g}" for t in temps], fontsize=10.5)
    ax_a.tick_params(axis="both", which="major", direction="in", length=4, width=0.9, pad=5, color="#222222")
    ax_a.set_xlabel("能量 (eV)", fontsize=12, labelpad=7, color="#111111")
    ax_a.set_ylabel("温度 (K)", fontsize=12, labelpad=8, color="#111111")
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#222222")

    # =========================================================================
    # Panel b: Vertical colorbar + 4 stacked 2D signal-amplitude maps + T arrow
    # =========================================================================
    fields, poly, circle_xy, circle_r = _generate_map_fields(rng)
    norm_b = mcolors.Normalize(vmin=0.0, vmax=1.0)

    # Colorbar
    ax_cb_b = fig.add_axes([0.402, 0.068, 0.019, 0.892])
    grad_b = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    ax_cb_b.imshow(grad_b, aspect="auto", origin="lower", cmap=cmap_b, norm=norm_b, extent=[0, 1, 0, 1])
    ax_cb_b.set_xticks([])
    ax_cb_b.set_yticks([0.0, 1.0])
    ax_cb_b.set_yticklabels(["0", "1"], fontsize=10.5)
    ax_cb_b.tick_params(axis="y", length=0, pad=4)
    ax_cb_b.set_ylabel("信号幅值 (au)", fontsize=12, labelpad=-2, color="#111111")
    for sp in ax_cb_b.spines.values():
        sp.set_linewidth(0.9)
        sp.set_color("#222222")

    # 4 stacked maps: top=300 K, 110 K, 80 K, bottom=4.6 K
    img_x = 0.436
    img_w = 0.145
    img_h = 0.2185
    img_gap = 0.006
    map_labels = ["300", "110", "80", "4.6"]
    img_centers = []

    for idx, field in enumerate(fields):
        y0 = 0.068 + (3 - idx) * (img_h + img_gap)
        img_centers.append(y0 + 0.5 * img_h)
        ax_m = fig.add_axes([img_x, y0, img_w, img_h])
        ax_m.imshow(
            field,
            cmap=cmap_b,
            norm=norm_b,
            origin="lower",
            extent=[0.0, 1.0, 0.0, 1.0],
            aspect="auto",
            interpolation="bicubic",
        )
        # Dashed white sample outline
        ax_m.plot(
            poly[:, 0],
            poly[:, 1],
            color="#FFFFFF",
            linestyle=(0, (3.2, 2.2)),
            linewidth=1.35,
            zorder=4,
        )
        # Solid white circular reference marker
        circ = mpatches.Circle(
            circle_xy,
            radius=circle_r,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=1.55,
            zorder=5,
        )
        ax_m.add_patch(circ)

        # Scale bar on top map (300 K)
        if idx == 0:
            ax_m.plot([0.55, 0.94], [0.895, 0.895], color="#FFFFFF", linewidth=3.4, solid_capstyle="butt", zorder=6)
            ax_m.text(0.745, 0.855, "5 μm", color="#FFFFFF", fontsize=9.8, ha="center", va="top", zorder=6)

        ax_m.set_xlim(0.0, 1.0)
        ax_m.set_ylim(0.0, 1.0)
        ax_m.set_xticks([])
        ax_m.set_yticks([])
        for sp in ax_m.spines.values():
            sp.set_visible(False)

    # Vertical temperature arrow axis right of the 4 maps
    ax_arrow = fig.add_axes([0.595, 0.068, 0.048, 0.892], frameon=False)
    ax_arrow.set_xlim(0.0, 1.0)
    ax_arrow.set_ylim(0.068, 0.960)
    ax_arrow.set_xticks([])
    ax_arrow.set_yticks([])
    ax_arrow.annotate(
        "",
        xy=(0.24, 0.958),
        xytext=(0.24, 0.068),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.05, mutation_scale=11),
    )
    ax_arrow.text(0.24, 0.916, "T (K)", ha="center", va="bottom", fontsize=10.5, color="#111111",
                  bbox=dict(boxstyle="square,pad=0.18", facecolor="#FFFFFF", edgecolor="none"))
    for yc, lbl in zip(img_centers, map_labels):
        ax_arrow.plot([0.11, 0.37], [yc, yc], color="#111111", lw=1.0)
        ax_arrow.text(0.45, yc, lbl, ha="left", va="center", fontsize=10.5, color="#111111")

    # =========================================================================
    # Panel c: Lifetime vs Temperature
    # =========================================================================
    ax_c = fig.add_axes([0.668, 0.538, 0.268, 0.422])

    t1_x = np.array([4.6, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 150, 200, 250, 300])
    t1_y = np.array([125.5, 131.0, 138.0, 143.0, 152.0, 156.0, 152.5, 149.8, 149.0, 141.0, 134.5, 126.0, 119.5, 116.5, 97.5, 71.0, 71.0, 62.5])
    t1_yerr = np.full_like(t1_y, 0.8)

    t2_x = np.array([4.6, 10, 20, 30, 40, 50, 60, 70])
    t2_y = np.array([97.5, 89.5, 85.0, 73.5, 66.0, 69.0, 58.5, 57.0])
    t2_yerr = np.full_like(t2_y, 0.6)

    ax_c.errorbar(
        t1_x, t1_y, yerr=t1_yerr,
        color=c_t1, marker="o", markersize=4.6, lw=1.7,
        elinewidth=1.0, capsize=3.8, capthick=1.0,
        label=r"$T_1$ 寿命", zorder=4,
    )
    ax_c.errorbar(
        t2_x, t2_y, yerr=t2_yerr,
        color=c_t2, marker="o", markersize=4.6, lw=1.7,
        elinewidth=1.0, capsize=3.8, capthick=1.0,
        label=r"$T_2$ 寿命", zorder=4,
    )

    ax_c.text(232, 74.0, "×100", color=c_t1, fontsize=10.5, ha="center", va="bottom")

    ax_c.set_xlim(-2, 304)
    ax_c.set_ylim(38, 160)
    ax_c.set_xticks([0, 100, 200, 300])
    ax_c.set_yticks([40, 60, 80, 100, 120, 140, 160])
    ax_c.yaxis.tick_right()
    ax_c.yaxis.set_label_position("right")
    ax_c.tick_params(axis="x", direction="in", length=4, width=0.9, pad=5, labelsize=10.5)
    ax_c.tick_params(axis="y", which="both", left=True, right=True, direction="in", length=4, width=0.9, pad=5, labelsize=10.5)
    ax_c.set_xlabel("温度 (K)", fontsize=12, labelpad=6, color="#111111")
    ax_c.set_ylabel("弛豫寿命 (ns)", fontsize=12, labelpad=10, color="#111111")
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#222222")

    leg = ax_c.legend(
        loc="upper right",
        bbox_to_anchor=(0.94, 0.96),
        frameon=False,
        fontsize=10.8,
        handlelength=1.6,
        labelspacing=0.65,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    # =========================================================================
    # Panel d: Transport-mode colorbar + gradient-filled weighted distance curve
    # =========================================================================
    ax_cb_d = fig.add_axes([0.668, 0.388, 0.268, 0.024])
    grad_d = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax_cb_d.imshow(grad_d, aspect="auto", origin="lower", cmap=cmap_d, extent=[0, 1, 0, 1])
    ax_cb_d.set_xticks([])
    ax_cb_d.set_yticks([])
    ax_cb_d.text(0.5, 2.55, "传输模式分类", ha="center", va="bottom", fontsize=11.8, color="#111111", transform=ax_cb_d.transAxes)
    ax_cb_d.text(0.0, 1.28, "漂移主导", ha="left", va="bottom", fontsize=10.0, color="#111111", transform=ax_cb_d.transAxes)
    ax_cb_d.text(1.0, 1.28, "跃迁主导", ha="right", va="bottom", fontsize=10.0, color="#111111", transform=ax_cb_d.transAxes)
    for sp in ax_cb_d.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    ax_d = fig.add_axes([0.668, 0.068, 0.268, 0.312])

    # Reference nonlinear horizontal layout matching 50, 100, 200, 300 ticks
    tick_t = np.array([50.0, 100.0, 200.0, 300.0])
    tick_u = np.array([0.0, 0.33, 0.66, 1.0])

    # Curve points (temperature -> weighted average distance)
    d_t = np.array([50, 60, 68, 76, 85, 95, 100, 110, 120, 130, 145, 200, 250, 300], dtype=float)
    d_u = np.interp(d_t, tick_t, tick_u)
    d_y = np.array([6.17, 6.29, 6.32, 5.75, 4.70, 3.68, 3.40, 3.34, 3.16, 2.75, 2.24, 2.58, 2.88, 2.94], dtype=float)

    # Fine interpolation for smooth polygon clip
    u_fine = np.linspace(0.0, 1.0, 300)
    y_fine = np.interp(u_fine, d_u, d_y)

    # Draw horizontal gradient image clipped under the curve
    grad_img = np.linspace(0.0, 1.0, 320).reshape(1, -1)
    im_d = ax_d.imshow(
        grad_img,
        aspect="auto",
        origin="lower",
        cmap=cmap_d,
        extent=[0.0, 1.0, 2.0, 6.4],
        zorder=1,
    )
    verts = [(0.0, 2.0)] + list(zip(u_fine, y_fine)) + [(1.0, 2.0), (0.0, 2.0)]
    clip_patch = mpatches.Polygon(verts, closed=True, facecolor="none", edgecolor="none", transform=ax_d.transData)
    ax_d.add_patch(clip_patch)
    im_d.set_clip_path(clip_patch)

    ax_d.set_xlim(0.0, 1.0)
    ax_d.set_ylim(2.0, 6.4)
    ax_d.set_xticks(tick_u)
    ax_d.set_xticklabels(["50", "100", "200", "300"], fontsize=10.5)
    ax_d.set_yticks([2, 3, 4, 5, 6])
    ax_d.yaxis.tick_right()
    ax_d.yaxis.set_label_position("right")
    ax_d.tick_params(axis="x", direction="in", length=4, width=0.9, pad=9, labelsize=10.5)
    ax_d.tick_params(axis="y", which="both", left=True, right=True, direction="in", length=4, width=0.9, pad=7, labelsize=10.5)
    ax_d.set_xlabel("温度 (K)", fontsize=12, labelpad=6, color="#111111")
    ax_d.set_ylabel("强度加权平均距离 (μm)", fontsize=12, labelpad=10, color="#111111")
    for sp in ax_d.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#222222")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
