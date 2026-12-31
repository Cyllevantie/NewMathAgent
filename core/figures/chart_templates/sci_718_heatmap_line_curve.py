# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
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


def _build_colormap():
    """Return reference-matched colormap, or recolored cmap under env override."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            colors = ["#FFFFFF"] + pal[: min(6, len(pal))]
            return LinearSegmentedColormap.from_list("nma_recolor", colors, N=256)

    stops = [
        (0.00, "#FAF9FD"),
        (0.11, "#DDDDF6"),
        (0.22, "#AFAEEB"),
        (0.32, "#8783DC"),
        (0.42, "#4B3DC3"),
        (0.54, "#6D2789"),
        (0.66, "#A8174F"),
        (0.76, "#ED141B"),
        (0.88, "#FC8B4E"),
        (1.00, "#FCE252"),
    ]
    return LinearSegmentedColormap.from_list("dispersion_ref", stops, N=256)


def _synthesize_field(theta, y):
    """Synthesize angle-resolved spectral intensity map matching reference structure."""
    rng = np.random.default_rng(718)
    tt, yy = np.meshgrid(theta, y)  # (ny, nx)
    ny, nx = yy.shape
    tn = tt / 25.0  # [-1, 1]

    # Dispersion curves (normalized y in [0, 1])
    y_cav = 0.623 + 0.098 * (tn ** 2)
    y_b1 = 0.330 + 0.048 * (tn ** 2)
    y_b2 = 0.175 + 0.048 * (tn ** 2)
    y_b3 = 0.061 + 0.048 * (tn ** 2)

    field = np.zeros_like(yy, dtype=float)

    # 1) Upper pale lavender-white wash (y > 0.65)
    upper = 0.37 * np.exp(-((np.maximum(yy - 0.652, 0.0)) / 0.215) ** 1.38)
    # Soft fade near very top (above exciton line)
    top_fade = np.clip((0.975 - yy) / 0.14, 0.18, 1.0)
    upper *= top_fade
    # Faint cavity trail slightly above main bright band
    cav_halo = 0.11 * np.exp(-((yy - y_cav) / 0.062) ** 2) * (0.45 + 0.55 * tn ** 2)
    field += np.where(yy >= 0.645, upper + cav_halo, 0.0)

    # Subtle vertical CCD column streaks in upper half
    col_var = gaussian_filter(rng.normal(0.0, 0.024, size=nx), sigma=1.1)
    upper_mask = np.clip((yy - 0.65) / 0.05, 0.0, 1.0) * np.clip((0.96 - yy) / 0.12, 0.0, 1.0)
    field += upper_mask * (col_var[None, :] + rng.normal(0.0, 0.014, size=(ny, nx)))

    # 2) Main bright emission band (0.47 <= y <= 0.65) with rich crimson-orange fringes
    asym = 0.11 * np.clip((tt + 2.0) / 27.0, 0.0, 1.0) ** 1.45 + 0.04 * (tn ** 2)
    edge_left = 0.08 * np.exp(-((tt + 22.8) / 2.2) ** 2)
    base_mid = 0.72 * np.exp(-(np.abs((yy - 0.568) / 0.066)) ** 2.6)
    s1 = 0.24 * np.exp(-((yy - (0.618 + 0.003 * tn)) / 0.026) ** 2) * (0.85 + 0.55 * asym + 0.35 * edge_left)
    s2 = 0.22 * np.exp(-((yy - (0.552 + 0.003 * tn)) / 0.032) ** 2) * (0.75 + 0.85 * asym)
    s3 = 0.14 * np.exp(-((yy - (0.514 - 0.004 * tn)) / 0.026) ** 2) * (0.85 + 0.65 * asym + 0.25 * edge_left)
    dip12 = -0.10 * np.exp(-((yy - 0.588) / 0.011) ** 2)
    main_band = np.clip(base_mid + s1 + s2 + s3 + dip12, 0.0, 1.0)
    # Soft blue-violet dome centered around theta=0, y=0.40-0.46
    dome = 0.11 * np.exp(-(tt / 9.5) ** 2) * np.exp(-((yy - 0.422) / 0.038) ** 2)
    blue_valley = 0.42 - dome + 0.08 * np.exp(-((yy - 0.482) / 0.032) ** 2)

    mid_mask = (yy >= 0.39) & (yy < 0.652)
    field[mid_mask] = np.maximum(main_band[mid_mask], blue_valley[mid_mask])
    # Smooth dip into dark indigo-blue between 0.39 and 0.485
    dip_valley = np.clip((0.495 - yy) / 0.052, 0.0, 1.0) * (yy >= 0.39)
    field[mid_mask] = field[mid_mask] * (1.0 - 0.72 * dip_valley[mid_mask]) + blue_valley[mid_mask] * (0.72 * dip_valley[mid_mask])

    # Add realistic slight horizontal bright patches on right edge in main band
    main_hot = 0.15 * np.exp(-((tt - 22.0) / 8.5) ** 2) * (
        np.exp(-((yy - 0.612) / 0.025) ** 2)
        + 0.95 * np.exp(-((yy - 0.548) / 0.030) ** 2)
    )
    left_dots = 0.13 * (
        np.exp(-((tt + 22.8) / 1.7) ** 2 - ((yy - 0.555) / 0.017) ** 2)
        + 0.85 * np.exp(-((tt + 23.0) / 1.8) ** 2 - ((yy - 0.614) / 0.015) ** 2)
    )
    field += np.where(mid_mask, main_hot + left_dots, 0.0)

    # 3) Middle amplified region (0.151 <= y < 0.389): x3 scaled visually
    box_mask = (yy >= 0.151) & (yy < 0.389)
    upper_ridge = 0.82 * np.exp(-((yy - (y_b1 + 0.028)) / 0.048) ** 2) * (0.94 + 0.24 * (tn ** 2))
    # Bright orange-yellow corners at top-left and top-right of the x3 box
    box_corners = 0.22 * (tn ** 2) * np.exp(-((yy - 0.378) / 0.028) ** 2)
    # Central mottled blue-purple-crimson valley (y ~ 0.21..0.32)
    box_mid = 0.49 + 0.20 * np.exp(-((yy - 0.265) / 0.065) ** 2) * (0.35 + 0.65 * (tn ** 2))
    # Lower bright ridge hugging b2 (y ~ 0.16..0.23)
    lower_ridge = 0.82 * np.exp(-((yy - (y_b2 + 0.014)) / 0.048) ** 2) * (0.95 + 0.16 * (tn ** 2))
    # Warm red-orange spots matching experimental grain inside x3 box
    spot_l = 0.26 * np.exp(-((tt + 18.0) / 2.2) ** 2 - ((yy - 0.226) / 0.022) ** 2)
    spot_r = 0.20 * np.exp(-((tt - 22.0) / 5.0) ** 2 - ((yy - 0.320) / 0.030) ** 2)
    spot_c = 0.15 * np.exp(-((tt + 5.5) / 6.0) ** 2 - ((yy - 0.285) / 0.028) ** 2)
    # Subtle blue strip right on the lower dashed line edge
    low_edge_blue = -0.36 * np.exp(-((yy - 0.151) / 0.011) ** 2)
    box_val = np.maximum.reduce([upper_ridge + box_corners, lower_ridge, box_mid]) + spot_l + spot_r + spot_c + low_edge_blue
    # Smaller mottled deep-blue pocket inside central valley
    blue_pocket = 0.20 * np.exp(-((tt + 2.0) / 6.5) ** 2 - ((yy - 0.266) / 0.034) ** 2)
    box_val -= blue_pocket
    # Sharp left/right red boost inside x3 box
    edge_boost = 0.20 * (np.abs(tn) ** 2.0) * np.exp(-((yy - 0.260) / 0.105) ** 2)
    box_val += edge_boost
    field[box_mask] = box_val[box_mask]

    # 4) Bottom region (y < 0.151)
    bot_mask = yy < 0.151
    bot_blue_lip = 0.30 * np.exp(-((yy - 0.149) / 0.013) ** 2)
    bot_ridge = 0.80 * np.exp(-((yy - (y_b3 + 0.016)) / 0.048) ** 2) * (0.95 + 0.26 * (tn ** 2))
    bot_yellow = 0.22 * (np.abs(tn) ** 1.45) * np.exp(-((yy - (y_b3 + 0.020)) / 0.034) ** 2)
    bot_floor = 0.45 + 0.10 * np.exp(-((yy - 0.018) / 0.024) ** 2)
    bot_val = np.maximum(bot_ridge + bot_yellow, bot_floor)
    bot_val = np.where(yy > 0.132, bot_val * 0.50 + bot_blue_lip * 0.50, bot_val)
    field[bot_mask] = bot_val[bot_mask]

    # Add realistic anisotropic CCD/spectrometer experimental texture per region
    # (coarse vertical streaks + fine pixel grain)
    raw_n1 = rng.normal(0.0, 1.0, size=(ny, nx))
    streak = gaussian_filter(raw_n1, sigma=(1.1, 2.6))
    fine = gaussian_filter(rng.normal(0.0, 1.0, size=(ny, nx)), sigma=(0.8, 0.9))
    col_stripe = gaussian_filter(rng.normal(0.0, 1.0, size=(1, nx)), sigma=(0.0, 1.0))

    amp_upper = np.where(yy >= 0.655, 0.032, 0.0)
    amp_mid = np.where(mid_mask, 0.088, 0.0)
    amp_box = np.where(box_mask, 0.115, 0.0)
    amp_bot = np.where(bot_mask, 0.072, 0.0)
    amp = amp_upper + amp_mid + amp_box + amp_bot

    field += amp * (0.65 * streak + 0.30 * fine + 0.20 * col_stripe)

    # Extra crisp mottled hot/cold fluctuations inside the x3 amplified window
    mottle = gaussian_filter(rng.normal(0.0, 1.0, size=(ny, nx)), sigma=(1.8, 2.2))
    field[box_mask] += 0.095 * mottle[box_mask]

    # Smooth softly within each contiguous horizontal region so boundaries stay razor-sharp
    for mask_arr, sig in ((yy >= 0.655, (1.0, 1.2)), (mid_mask, (0.9, 1.1)), (box_mask, (0.8, 0.9)), (bot_mask, (0.9, 1.0))):
        sub = np.where(mask_arr, field, 0.0)
        wgt = gaussian_filter(mask_arr.astype(float), sigma=sig)
        sm = gaussian_filter(sub, sigma=sig) / np.maximum(wgt, 1e-6)
        field[mask_arr] = sm[mask_arr]

    return np.clip(field, 0.0, 1.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact reference canvas proportions (491 x 603 -> AR = 0.8143)
    fig = plt.figure(figsize=(4.91, 6.03), facecolor="#FFFFFF")
    # Invisible full-figure border frame keeps bbox_inches="tight" aspect ratio locked 1:1
    fig.add_artist(
        Rectangle(
            (0.002, 0.002), 0.996, 0.996,
            transform=fig.transFigure,
            fill=False, edgecolor="#FFFFFF", linewidth=0.5,
        )
    )

    # Square plot box matching probed margins: x=[0.108, 0.912], y=[0.217, 0.872]
    ax = fig.add_axes([0.108, 0.217, 0.804, 0.655])

    nx, ny = 128, 220
    theta = np.linspace(-25.0, 25.0, nx)
    y = np.linspace(0.0, 1.0, ny)
    field = _synthesize_field(theta, y)

    cmap = _build_colormap()
    ax.imshow(
        field,
        extent=[-25.0, 25.0, 0.0, 1.0],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=1,
    )

    # Overlay dispersion curves
    t_curve = np.linspace(-25.0, 25.0, 300)
    tn = t_curve / 25.0
    y_exc = np.full_like(t_curve, 0.957)
    y_cav = 0.623 + 0.098 * (tn ** 2)
    y_b1 = 0.330 + 0.048 * (tn ** 2)
    y_b2 = 0.175 + 0.048 * (tn ** 2)
    y_b3 = 0.061 + 0.048 * (tn ** 2)

    ax.plot(t_curve, y_exc, color="#111111", lw=2.1, ls=(0, (5.2, 2.8)), zorder=4)
    ax.plot(t_curve, y_cav, color="#111111", lw=2.1, ls=(0, (5.2, 2.8)), zorder=4)

    # White dashed magnification box (x3 region)
    dash_kw = dict(color="#FFFFFF", lw=2.3, ls=(0, (3.8, 2.5)), zorder=3)
    ax.plot([-25.0, 25.0], [0.389, 0.389], **dash_kw)
    ax.plot([-25.0, 25.0], [0.151, 0.151], **dash_kw)
    ax.plot([-24.85, -24.85], [0.151, 0.389], **dash_kw)
    ax.plot([24.85, 24.85], [0.151, 0.389], **dash_kw)

    # Solid black coupled-branch fit curves
    ax.plot(t_curve, y_b1, color="#0C0C0C", lw=2.2, zorder=5)
    ax.plot(t_curve, y_b2, color="#0C0C0C", lw=2.2, zorder=5)
    ax.plot(t_curve, y_b3, color="#0C0C0C", lw=2.2, zorder=5)

    # Chinese-localized annotations
    ax.text(0.0, 0.896, "激子", ha="center", va="center", fontsize=12.5, color="#111111", zorder=6)
    ax.text(0.0, 0.692, "腔模", ha="center", va="center", fontsize=12.5, color="#111111", zorder=6)
    ax.text(23.5, 0.402, "×3", ha="right", va="bottom", fontsize=12.5, fontweight="normal", color="#FFFFFF", zorder=6)

    # Panel label 'f' at top-left outside axes
    fig.text(0.108, 0.880, "f", ha="left", va="bottom", fontsize=22, fontweight="bold", color="#000000")

    # Axes ticks, spines, and limits
    ax.set_xlim(-25.0, 25.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([-20, 0, 20])
    ax.set_xticklabels(["−20", "0", "20"], fontsize=13.5, color="#111111")
    ax.set_yticks([0.005, 0.290, 0.575, 0.858])
    ax.set_yticklabels([])
    ax.tick_params(axis="x", which="major", direction="out", length=6.5, width=0.9, pad=6, top=False)
    ax.tick_params(axis="y", which="major", direction="out", length=6.5, width=0.9, right=False)

    ax.set_xlabel(r"观测角 $\theta_a$ (°)", fontsize=14.5, color="#111111", labelpad=10)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
