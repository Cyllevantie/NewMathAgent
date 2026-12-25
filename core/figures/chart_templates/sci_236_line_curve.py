import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference palette by default, or theme-swapped colors when requested."""
    default_curves = [
        "#8000FF",  # CO
        "#3374DB",  # H2O
        "#33E375",  # CH3OH
        "#99FC0F",  # 羟乙醛
        "#E5CE00",  # 乙二醇
        "#FF9600",  # 二羟基丙酮
        "#FF0000",  # 甘油醛
        "#000000",  # 赤藓酮糖
    ]
    default_bands = [
        ("#33E375", 0.21),  # 绿带 (对应 CH3OH)
        ("#E5CE00", 0.26),  # 黄带 (对应 乙二醇)
        ("#000000", 0.25),  # 灰带 (对应 赤藓酮糖)
    ]

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            extra_cmap = plt.get_cmap(cmap_env if cmap_env else "tab10")
            extra = [matplotlib.colors.to_hex(extra_cmap(i / 8.0)) for i in range(8)]
            pal = (pal + extra)[:8]
        colors = pal[:8]
        bands = [
            (colors[2], 0.24),
            (colors[4], 0.28),
            (colors[7], 0.24),
        ]
        return colors, bands

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        colors = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.08, 0.92, 8)]
        bands = [
            (colors[2], 0.24),
            (colors[4], 0.28),
            (colors[7], 0.24),
        ]
        return colors, bands

    return default_curves, default_bands


def _interp_curve(t, knots_t, knots_log_y):
    """Smooth monotone-friendly interpolation in log10 space using piecewise linear + light smoothing."""
    base = np.interp(t, knots_t, knots_log_y)
    # Light Gaussian smoothing to soften sharp corners while keeping exact anchors
    kernel = np.exp(-0.5 * (np.arange(-3, 4) / 1.3) ** 2)
    kernel /= kernel.sum()
    padded = np.pad(base, (3, 3), mode="edge")
    smooth = np.convolve(padded, kernel, mode="valid")
    smooth[0] = base[0]
    smooth[-1] = base[-1]
    return smooth


def _add_noise(rng, log_y, amp_base=0.0, scale_low=0.0, low_thresh=-7.2, smooth_win=1, extra_mask=None):
    """Generate realistic abundance noise + symmetric log-space uncertainty ribbon half-width."""
    n = len(log_y)
    raw = rng.normal(0.0, 1.0, size=n)
    if smooth_win > 1:
        k = np.ones(smooth_win) / smooth_win
        raw = np.convolve(np.pad(raw, (smooth_win // 2, smooth_win - 1 - smooth_win // 2), mode="edge"), k, mode="valid")
        raw /= max(np.std(raw), 1e-6)

    # Counting-noise-like amplification when abundance drops below low_thresh
    low_factor = np.clip((low_thresh - log_y) / 1.9, 0.0, 1.8) ** 1.35
    if extra_mask is not None:
        low_factor = low_factor * extra_mask
    sigma = amp_base + scale_low * low_factor
    noisy = log_y + raw * sigma
    # Band half-width tracks local sigma smoothly
    half_w = np.clip(sigma * 1.15, 0.0, 0.42)
    return noisy, half_w


def _density_profile(t):
    """Gas number density n_H (cm^-3), rising from 1e3 to a flat plateau at 2e4 cm^-3 near t=1.55 Myr."""
    t_plat = 1.545
    ratio = np.clip(t / t_plat, 0.0, 1.0)
    n_h = 1.0e3 * np.exp((ratio ** 2.75) * np.log(20.0))
    return np.minimum(n_h, 2.0e4)


def _n_h_to_left_log(n_h):
    """Map right-axis n_H [10^2, 10^5] onto left-axis log10 abundance [-10, -4]."""
    return -10.0 + 2.0 * (np.log10(n_h) - 2.0)


def _build_panel_data(panel_idx, t):
    rng = np.random.default_rng(202603 + panel_idx * 97)
    curves = {}
    bands = {}

    if panel_idx == 0:
        # Panel 1: zeta = 1.3e-17 s^-1
        curves["CO"] = _interp_curve(
            t,
            [0.0, 0.015, 0.05, 0.12, 0.25, 0.45, 0.70, 1.00, 1.30, 1.55, 1.70],
            [-10.1, -8.35, -7.45, -6.92, -6.50, -6.22, -6.02, -5.86, -5.73, -5.58, -5.49],
        )
        bands["CO"] = np.zeros_like(t)

        curves["H2O"] = _interp_curve(
            t,
            [0.0, 0.01, 0.03, 0.07, 0.15, 0.30, 0.55, 0.85, 1.15, 1.34, 1.70],
            [-10.0, -6.30, -5.35, -4.95, -4.74, -4.60, -4.45, -4.27, -4.09, -3.99, -3.88],
        )
        bands["H2O"] = np.zeros_like(t)

        base_ch3oh = _interp_curve(
            t,
            [0.0, 0.01, 0.04, 0.20, 0.35, 0.55, 0.75, 0.95, 1.15, 1.35, 1.55, 1.68],
            [-10.1, -8.30, -7.70, -7.68, -7.60, -7.42, -7.17, -6.84, -6.60, -6.48, -6.43, -6.42],
        )
        curves["CH3OH"], bands["CH3OH"] = _add_noise(rng, base_ch3oh, amp_base=0.008, scale_low=0.035, low_thresh=-6.7, smooth_win=2)
        bands["CH3OH"] *= np.clip((1.35 - t) / 0.5, 0.25, 1.0)

        base_glyc = _interp_curve(
            t,
            [0.0, 0.04, 0.12, 0.25, 0.38, 0.52, 0.68, 0.85, 1.02, 1.18, 1.32, 1.68],
            [-10.3, -9.60, -9.28, -9.35, -9.05, -8.55, -8.08, -7.50, -7.06, -6.83, -6.76, -6.75],
        )
        curves["glyc"], bands["glyc"] = _add_noise(rng, base_glyc, amp_base=0.006, scale_low=0.22, low_thresh=-7.6, smooth_win=2)
        bands["glyc"] *= np.where(t < 0.75, 1.0, np.clip((1.05 - t) / 0.3, 0.15, 1.0))

        base_eg = _interp_curve(
            t,
            [0.0, 0.02, 0.08, 0.22, 0.40, 0.60, 0.80, 1.00, 1.20, 1.40, 1.70],
            [-10.2, -8.45, -8.25, -8.22, -8.06, -7.90, -7.62, -7.35, -7.25, -7.22, -7.22],
        )
        curves["eg"], bands["eg"] = _add_noise(rng, base_eg, amp_base=0.005, scale_low=0.075, low_thresh=-7.2, smooth_win=2)
        bands["eg"] *= np.clip((1.3 - t) / 0.5, 0.2, 1.0)

        base_dha = _interp_curve(
            t,
            [0.0, 0.03, 0.10, 0.24, 0.38, 0.55, 0.72, 0.90, 1.08, 1.28, 1.70],
            [-10.1, -8.85, -8.62, -8.88, -8.55, -8.26, -7.95, -7.62, -7.37, -7.25, -7.22],
        )
        curves["dha"], bands["dha"] = _add_noise(rng, base_dha, amp_base=0.006, scale_low=0.19, low_thresh=-7.5, smooth_win=2)
        bands["dha"] *= np.where(t < 0.75, 1.0, np.clip((1.1 - t) / 0.35, 0.18, 1.0))

        base_ga = _interp_curve(
            t,
            [0.0, 0.03, 0.10, 0.25, 0.40, 0.56, 0.72, 0.88, 1.05, 1.25, 1.68],
            [-10.1, -8.90, -8.68, -9.05, -8.65, -8.25, -7.98, -7.75, -7.62, -7.52, -7.51],
        )
        curves["ga"], bands["ga"] = _add_noise(rng, base_ga, amp_base=0.007, scale_low=0.21, low_thresh=-7.7, smooth_win=2)
        bands["ga"] *= np.where(t < 0.70, 1.0, np.clip((1.1 - t) / 0.4, 0.22, 1.0))

        base_ery = _interp_curve(
            t,
            [0.0, 0.03, 0.08, 0.18, 0.28, 0.42, 0.58, 0.75, 0.92, 1.12, 1.35, 1.68],
            [-10.0, -8.70, -8.35, -8.72, -8.92, -8.50, -8.22, -8.00, -7.80, -7.71, -7.69, -7.68],
        )
        curves["ery"], bands["ery"] = _add_noise(rng, base_ery, amp_base=0.008, scale_low=0.21, low_thresh=-7.8, smooth_win=2)
        bands["ery"] *= np.where(t < 0.68, 1.0, np.clip((1.15 - t) / 0.47, 0.24, 1.0))

    elif panel_idx == 1:
        # Panel 2: zeta = 1.3e-15 s^-1
        curves["CO"] = _interp_curve(
            t,
            [0.0, 0.02, 0.08, 0.20, 0.35, 0.55, 0.75, 0.88, 0.95, 1.05, 1.25, 1.50, 1.68],
            [-10.1, -8.25, -7.40, -6.82, -6.48, -6.22, -6.02, -5.94, -6.03, -5.90, -5.66, -5.50, -5.36],
        )
        bands["CO"] = np.zeros_like(t)

        curves["H2O"] = _interp_curve(
            t,
            [0.0, 0.015, 0.05, 0.12, 0.28, 0.55, 0.82, 0.98, 1.15, 1.40, 1.58, 1.68],
            [-10.0, -5.65, -5.12, -4.93, -4.88, -4.86, -4.84, -4.71, -4.66, -4.60, -4.58, -4.65],
        )
        bands["H2O"] = np.zeros_like(t)

        base_ch3oh = _interp_curve(
            t,
            [0.0, 0.02, 0.10, 0.28, 0.48, 0.70, 0.90, 1.10, 1.30, 1.48, 1.59, 1.68],
            [-10.0, -8.10, -7.90, -7.86, -7.75, -7.58, -7.40, -7.24, -7.02, -6.92, -6.90, -6.54],
        )
        curves["CH3OH"], bands["CH3OH"] = _add_noise(rng, base_ch3oh, amp_base=0.018, scale_low=0.045, low_thresh=-6.9, smooth_win=2)

        base_glyc = _interp_curve(
            t,
            [0.0, 0.04, 0.12, 0.28, 0.45, 0.65, 0.80, 0.92, 1.05, 1.22, 1.40, 1.58, 1.68],
            [-10.3, -9.20, -9.60, -9.70, -9.55, -9.10, -8.90, -8.50, -8.25, -7.92, -7.70, -7.62, -7.38],
        )
        curves["glyc"], bands["glyc"] = _add_noise(rng, base_glyc, amp_base=0.045, scale_low=0.21, low_thresh=-7.6, smooth_win=2)

        base_eg = _interp_curve(
            t,
            [0.0, 0.02, 0.10, 0.28, 0.45, 0.65, 0.85, 1.05, 1.25, 1.48, 1.68],
            [-10.2, -8.55, -8.40, -8.52, -8.32, -8.18, -7.88, -7.58, -7.32, -7.12, -7.00],
        )
        curves["eg"], bands["eg"] = _add_noise(rng, base_eg, amp_base=0.020, scale_low=0.095, low_thresh=-7.2, smooth_win=2)

        base_dha = _interp_curve(
            t,
            [0.0, 0.04, 0.14, 0.28, 0.42, 0.58, 0.78, 0.95, 1.15, 1.38, 1.58, 1.68],
            [-10.2, -9.00, -9.12, -9.55, -9.10, -8.62, -8.16, -7.90, -7.68, -7.52, -7.38, -7.32],
        )
        curves["dha"], bands["dha"] = _add_noise(rng, base_dha, amp_base=0.025, scale_low=0.20, low_thresh=-7.6, smooth_win=2)

        base_ga = _interp_curve(
            t,
            [0.0, 0.04, 0.15, 0.30, 0.48, 0.65, 0.82, 0.98, 1.18, 1.40, 1.60, 1.68],
            [-10.2, -8.98, -9.25, -9.60, -8.95, -8.60, -8.25, -8.02, -7.84, -7.75, -7.66, -7.60],
        )
        curves["ga"], bands["ga"] = _add_noise(rng, base_ga, amp_base=0.026, scale_low=0.21, low_thresh=-7.6, smooth_win=2)

        base_ery = _interp_curve(
            t,
            [0.0, 0.04, 0.12, 0.25, 0.38, 0.55, 0.72, 0.90, 1.10, 1.30, 1.50, 1.68],
            [-10.1, -8.45, -8.62, -9.35, -8.95, -8.48, -8.10, -7.84, -7.66, -7.50, -7.42, -7.34],
        )
        curves["ery"], bands["ery"] = _add_noise(rng, base_ery, amp_base=0.024, scale_low=0.21, low_thresh=-7.6, smooth_win=2)

    else:
        # Panel 3: zeta = 1.3e-14 s^-1
        curves["CO"] = _interp_curve(
            t,
            [0.0, 0.03, 0.10, 0.25, 0.45, 0.65, 0.78, 0.92, 1.05, 1.20, 1.35, 1.52, 1.68],
            [-10.2, -8.05, -7.68, -7.46, -7.24, -6.96, -6.48, -6.44, -6.26, -6.02, -5.84, -5.72, -5.58],
        )
        bands["CO"] = np.zeros_like(t)

        # H2O enters behind legend box near t=0.06..0.96 and re-emerges flat then arches cleanly
        h2o_log = _interp_curve(
            t,
            [0.0, 0.02, 0.06, 0.35, 0.96, 1.20, 1.34, 1.42, 1.52, 1.60, 1.70],
            [-10.2, -5.55, -5.22, -5.20, -5.28, -5.26, -5.22, -5.06, -5.01, -5.08, -5.42],
        )
        h2o_log[(t > 0.065) & (t < 0.96)] = np.nan
        curves["H2O"] = h2o_log
        bands["H2O"] = np.zeros_like(t)

        base_ch3oh = _interp_curve(
            t,
            [0.0, 0.03, 0.12, 0.35, 0.60, 0.85, 0.98, 1.06, 1.20, 1.32, 1.37, 1.48, 1.70],
            [-10.1, -8.00, -7.96, -7.86, -7.76, -7.64, -7.56, -7.36, -7.25, -7.18, -7.46, -7.55, -7.50],
        )
        curves["CH3OH"], bands["CH3OH"] = _add_noise(rng, base_ch3oh, amp_base=0.022, scale_low=0.050, low_thresh=-7.0, smooth_win=2)

        base_eg = _interp_curve(
            t,
            [0.0, 0.04, 0.25, 0.55, 0.82, 0.95, 1.08, 1.24, 1.33, 1.38, 1.50, 1.70],
            [-10.3, -9.00, -8.78, -8.62, -8.56, -8.46, -8.00, -7.75, -7.62, -7.94, -7.92, -7.88],
        )
        curves["eg"], bands["eg"] = _add_noise(rng, base_eg, amp_base=0.038, scale_low=0.12, low_thresh=-7.6, smooth_win=1)

        base_dha = _interp_curve(
            t,
            [0.0, 0.08, 0.35, 0.68, 0.88, 0.96, 1.08, 1.22, 1.34, 1.42, 1.52, 1.70],
            [-10.4, -10.22, -10.35, -10.05, -9.75, -9.18, -8.45, -8.28, -8.02, -8.26, -8.32, -8.35],
        )
        curves["dha"], bands["dha"] = _add_noise(rng, base_dha, amp_base=0.035, scale_low=0.16, low_thresh=-7.9, smooth_win=1)

        base_ery = _interp_curve(
            t,
            [0.0, 0.08, 0.35, 0.68, 0.88, 0.96, 1.08, 1.22, 1.35, 1.45, 1.55, 1.70],
            [-10.3, -10.18, -10.30, -9.98, -9.75, -9.22, -8.38, -8.15, -7.92, -8.45, -8.62, -8.75],
        )
        curves["ery"], bands["ery"] = _add_noise(rng, base_ery, amp_base=0.038, scale_low=0.16, low_thresh=-7.9, smooth_win=1)

        base_ga = _interp_curve(
            t,
            [0.0, 0.08, 0.35, 0.68, 0.88, 0.96, 1.08, 1.22, 1.34, 1.45, 1.55, 1.70],
            [-10.4, -10.32, -10.42, -10.22, -9.85, -9.28, -8.52, -8.32, -8.14, -8.58, -8.72, -8.82],
        )
        curves["ga"], bands["ga"] = _add_noise(rng, base_ga, amp_base=0.040, scale_low=0.16, low_thresh=-7.9, smooth_win=1)

        base_glyc = _interp_curve(
            t,
            [0.0, 0.08, 0.35, 0.68, 0.88, 0.96, 1.08, 1.22, 1.34, 1.45, 1.55, 1.70],
            [-10.4, -10.36, -10.46, -10.26, -9.90, -9.32, -8.58, -8.36, -8.22, -8.60, -8.75, -8.85],
        )
        curves["glyc"], bands["glyc"] = _add_noise(rng, base_glyc, amp_base=0.042, scale_low=0.16, low_thresh=-7.9, smooth_win=1)

    return curves, bands


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, band_specs = _resolve_colors()
    color_map = {
        "CO": colors[0],
        "H2O": colors[1],
        "CH3OH": colors[2],
        "glyc": colors[3],
        "eg": colors[4],
        "dha": colors[5],
        "ga": colors[6],
        "ery": colors[7],
    }

    titles = [
        r"$\zeta = 1.3 \times 10^{-17}\ \mathrm{s}^{-1}$",
        r"$\zeta = 1.3 \times 10^{-15}\ \mathrm{s}^{-1}$",
        r"$\zeta = 1.3 \times 10^{-14}\ \mathrm{s}^{-1}$",
    ]

    legend_items = [
        ("CO", "CO"),
        ("H2O", r"H$_{\mathrm{2}}$O"),
        ("CH3OH", r"CH$_{\mathrm{3}}$OH"),
        ("glyc", "羟乙醛"),
        ("eg", "乙二醇"),
        ("dha", "二羟基丙酮"),
        ("ga", "甘油醛"),
        ("ery", "赤藓酮糖"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(11.0, 5.34), sharey=True)
    fig.subplots_adjust(left=0.068, right=0.942, bottom=0.095, top=0.945, wspace=0.0)

    t = np.linspace(0.0, 1.70, 290)
    n_h = _density_profile(t)
    dens_left_log = _n_h_to_left_log(n_h)

    # Shaded horizontal reference bands (exact log10 ranges matching reference)
    band_ranges = [
        (10.0 ** -7.04, 10.0 ** -6.70),  # green band
        (10.0 ** -8.84, 10.0 ** -8.65),  # yellow band
        (10.0 ** -9.21, 10.0 ** -9.12),  # grey band
    ]

    draw_order = [
        ("glyc", 0.90, 2.2),
        ("eg", 1.00, 2.6),
        ("dha", 1.05, 2.8),
        ("ga", 1.00, 3.0),
        ("ery", 1.05, 3.2),
        ("CH3OH", 1.15, 3.4),
        ("CO", 1.25, 3.6),
        ("H2O", 1.25, 3.8),
    ]

    for i, ax in enumerate(axes):
        # Reference horizontal bands behind curves
        for (y_lo, y_hi), (b_col, b_alpha) in zip(band_ranges, band_specs):
            ax.axhspan(y_lo, y_hi, color=b_col, alpha=b_alpha, lw=0, zorder=0)

        curves, bands = _build_panel_data(i, t)

        # Shaded uncertainty envelopes
        for key, lw, zo in draw_order:
            hw = bands[key]
            if np.any(hw > 0.002):
                lo = 10.0 ** np.clip(curves[key] - hw, -11.0, -3.5)
                hi = 10.0 ** np.clip(curves[key] + hw, -11.0, -3.5)
                env_alpha = 0.22 if i == 2 else 0.27
                ax.fill_between(t, lo, hi, color=color_map[key], alpha=env_alpha, lw=0, zorder=zo - 0.5)

        # Solid abundance curves
        for key, lw, zo in draw_order:
            y = 10.0 ** curves[key]
            ax.plot(t, y, color=color_map[key], lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=zo)

        # Dashed density curve mapped onto left axis
        ax.plot(t, 10.0 ** dens_left_log, color="#000000", lw=0.85, linestyle=(0, (6, 4.5)), zorder=4.2)

        ax.set_yscale("log")
        ax.set_xlim(0.0, 1.70)
        ax.set_ylim(1.0e-10, 1.0e-4)

        ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6])
        ax.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0", "1.2", "1.4", "1.6"], fontsize=9.6)
        ax.set_xlabel("时间 (Myr)", fontsize=12.5, labelpad=6)

        ax.yaxis.set_major_locator(mticker.LogLocator(base=10.0, numticks=10))
        ax.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
        ax.yaxis.set_minor_formatter(mticker.NullFormatter())

        ax.tick_params(axis="x", which="major", direction="in", length=5.0, width=0.85, pad=6, top=False)
        ax.tick_params(axis="y", which="major", direction="in", length=5.5, width=0.85, right=True, left=True, labelsize=10.5, pad=5)
        ax.tick_params(axis="y", which="minor", direction="in", length=2.8, width=0.7, right=True, left=True)

        if i > 0:
            ax.tick_params(axis="y", labelleft=False)
        else:
            ax.set_ylabel(r"颗粒相丰度 $n(\mathrm{X})_{\mathrm{grain}}/n_{\mathrm{H}}$", fontsize=12.5, labelpad=8)

        ax.set_title(titles[i], fontsize=12.5, pad=8)

        for sp in ax.spines.values():
            sp.set_linewidth(0.9)
            sp.set_color("#000000")

    # Right secondary y-axis on panel 3 for n_H (cm^-3)
    ax_r = axes[2].twinx()
    ax_r.set_yscale("log")
    ax_r.set_ylim(1.0e2, 1.0e5)
    ax_r.set_yticks([1.0e2, 1.0e3, 1.0e4, 1.0e5])
    ax_r.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=10))
    ax_r.yaxis.set_minor_formatter(mticker.NullFormatter())
    ax_r.tick_params(axis="y", which="major", direction="in", length=5.5, width=0.85, labelsize=10.5, pad=5)
    ax_r.tick_params(axis="y", which="minor", direction="in", length=2.8, width=0.7)
    ax_r.set_ylabel(r"数密度 $n_{\mathrm{H}}\ (\mathrm{cm}^{-3})$", fontsize=12.5, rotation=270, labelpad=17)
    for sp_name in ("top", "bottom", "left"):
        ax_r.spines[sp_name].set_visible(False)
    ax_r.spines["right"].set_linewidth(0.9)
    ax_r.spines["right"].set_color("#000000")

    # Legend inside upper-left of Panel 3 with solid white box masking curves behind it
    handles = [
        plt.Line2D([0], [0], color=color_map[k], lw=2.6, solid_capstyle="butt", label=lbl)
        for k, lbl in legend_items
    ]
    leg = axes[2].legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.015, 0.992),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="none",
        framealpha=1.0,
        handlelength=0.95,
        handletextpad=0.55,
        labelspacing=0.30,
        borderpad=0.45,
        fontsize=10.2,
    )
    leg.set_zorder(10)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
