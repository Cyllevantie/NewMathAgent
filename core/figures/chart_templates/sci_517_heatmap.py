import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter, gaussian_filter1d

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


def _build_cmaps_and_colors():
    """Return colormaps and categorical label colors, honoring theme env hooks."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        label_c1, label_c2 = pal[0], pal[1]
    else:
        label_c1, label_c2 = "#1D9E38", "#E31E24"

    if env_cmap:
        base_cm = plt.get_cmap(env_cmap)
        cmap_spec = base_cm
        cmap_speed = base_cm
        cmap_coh = base_cm
        cmap_phase = base_cm
    elif env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        cmap_spec = LinearSegmentedColormap.from_list("pal_spec", pal[:5])
        cmap_speed = LinearSegmentedColormap.from_list("pal_speed", ["#111111", pal[0], pal[1], "#FFFFFF"])
        cmap_coh = LinearSegmentedColormap.from_list("pal_coh", pal[:5])
        cmap_phase = LinearSegmentedColormap.from_list("pal_phase", pal[:5][::-1])
    else:
        cmap_spec = LinearSegmentedColormap.from_list(
            "cell_spec",
            [
                (0.00, "#314298"),
                (0.20, "#2E73B4"),
                (0.42, "#3BA6AE"),
                (0.62, "#6FC07D"),
                (0.80, "#C0CA44"),
                (1.00, "#FCD225"),
            ],
        )
        cmap_speed = LinearSegmentedColormap.from_list(
            "cell_speed",
            [
                (0.00, "#090303"),
                (0.18, "#3B0606"),
                (0.40, "#A91214"),
                (0.62, "#E44A18"),
                (0.82, "#F9BC26"),
                (1.00, "#FFFBD2"),
            ],
        )
        cmap_coh = LinearSegmentedColormap.from_list(
            "cell_coh",
            [
                (0.00, "#2B3B8E"),
                (0.18, "#2C59B5"),
                (0.36, "#39A6D6"),
                (0.54, "#7ED3B2"),
                (0.70, "#EFE23B"),
                (0.85, "#F38A24"),
                (1.00, "#DD2D1E"),
            ],
        )
        cmap_phase = LinearSegmentedColormap.from_list(
            "cell_phase",
            [
                (0.00, "#2C3B96"),
                (0.16, "#2C73CF"),
                (0.32, "#45C2DD"),
                (0.48, "#A3DC73"),
                (0.62, "#F7DF36"),
                (0.76, "#F38524"),
                (0.88, "#DE3122"),
                (1.00, "#C6201D"),
            ],
        )

    return cmap_spec, cmap_speed, cmap_coh, cmap_phase, label_c1, label_c2


def _make_speed_and_spectrogram(rng):
    t_max = 12.85
    nt = 780
    nf = 110
    t = np.linspace(0.0, t_max, nt)
    f = np.linspace(0.0, 15.0, nf)

    # 1. Speed strip (0..5 cm/s) matching resting vs sharp striated active bursts
    speed = np.abs(rng.normal(0.12, 0.16, nt))
    bursts = [
        (0.72, 0.90, 1.15),
        (1.36, 1.54, 0.95),
        (2.04, 2.58, 4.5),
        (2.62, 3.16, 4.85),
        (3.16, 3.60, 2.1),
        (3.75, 4.18, 0.85),
        (4.52, 4.85, 0.9),
        (5.02, 5.36, 4.65),
        (5.36, 5.82, 1.75),
        (6.15, 6.48, 1.05),
        (7.10, 7.80, 1.25),
        (8.15, 8.52, 1.0),
        (9.35, 9.58, 1.55),
        (9.62, 10.24, 4.7),
        (10.80, 11.16, 3.9),
        (11.16, 11.50, 1.85),
        (11.54, 12.06, 4.35),
        (12.06, 12.60, 3.7),
    ]
    for t0, t1, amp in bursts:
        mask = (t >= t0) & (t <= t1)
        if np.any(mask):
            rel = (t[mask] - t0) / max(t1 - t0, 1e-6)
            env = np.sin(np.pi * np.clip(rel, 0.0, 1.0)) ** 0.35
            mod = 0.45 + 0.72 * rng.random(mask.sum())
            speed[mask] = np.maximum(speed[mask], amp * env * mod)
    # Sharp isolated resting pulses so vertical stripes match reference
    for p_idx in rng.integers(0, nt, 45):
        speed[p_idx] = max(speed[p_idx], rng.uniform(0.6, 2.2))
    speed = gaussian_filter1d(speed, sigma=0.35)
    speed = np.clip(speed, 0.0, 5.0)

    # 2. Spectrogram (10..52 dB/Hz) with crisp fine vertical striations + golden band near 6.5-9.5 Hz
    raw = rng.normal(0.0, 1.0, (nf, nt))
    # Preserve razor-sharp vertical striations along time
    tex = gaussian_filter(raw, sigma=(0.72, 0.22))
    tex = tex / (tex.std() + 1e-8)

    col_jitter = gaussian_filter1d(rng.normal(0.0, 1.0, nt), sigma=0.45)
    col_jitter /= (col_jitter.std() + 1e-8)

    # Brighter, warmer baseline matching Cell parula density
    base_f = 30.8 - 0.56 * f[:, None] + 3.8 * np.exp(-((f[:, None] - 5.5) / 4.5) ** 2)
    spec = base_f + 7.2 * tex + 3.1 * col_jitter[None, :]

    # Meandering ridge frequency center ~7.2-8.8 Hz
    fc = (
        7.85
        + 0.48 * np.sin(2.0 * np.pi * t / 4.0 + 0.3)
        + 0.34 * np.cos(2.0 * np.pi * t / 1.85 - 0.6)
    )
    fc += 0.65 * np.exp(-((t - 2.15) / 0.36) ** 2) - 0.62 * np.exp(-((t - 3.05) / 0.45) ** 2)
    fc += 0.58 * np.exp(-((t - 12.1) / 0.78) ** 2)

    band_env = np.zeros(nt)
    active_bands = [
        (0.10, 1.90, 0.32),
        (2.02, 2.55, 1.12),
        (2.55, 3.30, 1.05),
        (3.30, 3.75, 0.58),
        (3.75, 4.92, 0.38),
        (5.00, 5.42, 1.05),
        (5.45, 7.25, 0.52),
        (7.25, 9.00, 0.45),
        (9.42, 9.72, 0.96),
        (9.80, 10.25, 1.02),
        (10.75, 11.45, 0.68),
        (11.45, 12.84, 1.12),
    ]
    for t0, t1, amp in active_bands:
        mask = (t >= t0) & (t <= t1)
        if np.any(mask):
            rel = (t[mask] - t0) / max(t1 - t0, 1e-6)
            win = np.sin(np.pi * np.clip(rel, 0.0, 1.0)) ** 0.40
            band_env[mask] = np.maximum(band_env[mask], amp * win)
    band_env = gaussian_filter1d(band_env, sigma=1.6)

    # Narrow frequency modulation with realistic noise spikes
    spike_mod = 0.72 + 0.58 * np.abs(gaussian_filter1d(rng.normal(0.0, 1.0, nt), sigma=0.55))
    ridge_shape = np.exp(-((f[:, None] - fc[None, :]) / 1.32) ** 2)
    spec += 22.8 * ridge_shape * (band_env * spike_mod)[None, :]

    # Secondary broad energy across lower frequencies during strong motion
    low_shape = np.exp(-((f[:, None] - 2.0) / 2.6) ** 2)
    spec += 7.2 * low_shape * (band_env ** 1.05)[None, :]

    # Fine vertical power streaks & dark dips
    n_streaks = 34
    streak_idx = rng.integers(5, nt - 5, n_streaks)
    for idx in streak_idx:
        amp = rng.uniform(5.5, 11.5) if rng.random() > 0.32 else rng.uniform(-10.0, -5.5)
        f_mid = rng.uniform(1.8, 11.8)
        f_w = rng.uniform(1.8, 4.8)
        spec[:, idx : idx + 2] += amp * np.exp(-((f - f_mid) / f_w) ** 2)[:, None]

    spec = np.clip(spec, 8.0, 54.0)

    # Event marker asterisk positions (matching clustered distribution along y~13.85 Hz)
    star_times = np.array([
        0.24, 0.76, 0.93, 1.53, 1.69, 2.61, 3.53, 3.98, 4.04, 4.65, 4.78,
        5.62, 5.76, 5.82, 6.00, 6.06, 6.18, 6.25, 6.59, 6.71, 6.76, 6.89,
        7.45, 7.64, 7.88, 8.02, 8.07, 8.28, 8.34, 8.40, 8.70, 8.82,
        9.27, 9.32, 9.38, 9.48, 9.54, 10.12,
        10.42, 10.48, 10.53, 10.59, 10.72, 10.77, 10.82, 10.87, 10.92,
        10.97, 11.02, 11.07, 11.12, 11.17, 11.22, 11.27, 11.35, 11.42, 11.47,
    ])
    return t, f, speed, spec, star_times


def _gauss2d(X, Y, x0, y0, sx, sy):
    return np.exp(-0.5 * (((X - x0) / sx) ** 2 + ((Y - y0) / sy) ** 2))


def _make_coherence_maps():
    nx, ny = 280, 140
    x = np.linspace(0.0, 1.0, nx)
    y = np.linspace(-550.0, 400.0, ny)
    X, Y = np.meshgrid(x, y)

    # ---- Group 1 (快响应组) Magnitude ----
    mag1 = np.full_like(X, 0.017)
    # Taller upper lobe (warm yellow-lime) and strong bottom lobe reaching y=-550
    mag1 += 0.106 * _gauss2d(X, Y, 0.222, 215.0, 0.056, 225.0)
    mag1 += 0.028 * _gauss2d(X, Y, 0.35, 210.0, 0.19, 165.0)
    mag1 += 0.148 * _gauss2d(X, Y, 0.216, -425.0, 0.056, 155.0)
    mag1 += 0.026 * _gauss2d(X, Y, 0.37, -420.0, 0.18, 130.0)
    # Subtle horizontal channel striations across left/middle depth
    mag1 += 0.019 * _gauss2d(X, Y, 0.05, 200.0, 0.09, 150.0)
    mag1 += 0.017 * _gauss2d(X, Y, 0.05, -415.0, 0.09, 115.0)
    mag1 += 0.008 * np.sin(2.0 * np.pi * Y / 170.0) * np.exp(-((X - 0.18) / 0.28) ** 2)
    # Dark dipole null around y=-125
    mag1 -= 0.014 * np.exp(-0.5 * ((Y + 125.0) / 72.0) ** 2) * (1.0 - 0.30 * X)
    # Soft right-edge decay
    mag1 -= 0.008 * np.clip((X - 0.56) / 0.44, 0.0, 1.0)
    mag1 = np.clip(gaussian_filter(mag1, sigma=(1.0, 1.4)), 0.0, 0.20)

    # ---- Group 2 (主响应组) Magnitude ----
    mag2 = np.full_like(X, 0.012)
    # Upper wide strong red-orange lobe extending up to top edge y=400
    mag2 += 0.176 * _gauss2d(X, Y, 0.170, 325.0, 0.076, 165.0)
    mag2 += 0.048 * _gauss2d(X, Y, 0.112, 325.0, 0.048, 115.0)
    # Middle cyan-green-yellow band
    mag2 += 0.092 * _gauss2d(X, Y, 0.175, -15.0, 0.074, 86.0)
    # Lower elongated strong red lobe
    mag2 += 0.182 * _gauss2d(X, Y, 0.145, -415.0, 0.084, 118.0)
    mag2 += 0.045 * _gauss2d(X, Y, 0.072, -415.0, 0.048, 92.0)
    # Secondary weaker lobe pair near x=0.37
    mag2 += 0.078 * _gauss2d(X, Y, 0.365, 255.0, 0.068, 145.0)
    mag2 += 0.036 * _gauss2d(X, Y, 0.365, -20.0, 0.058, 78.0)
    mag2 += 0.074 * _gauss2d(X, Y, 0.382, -415.0, 0.076, 118.0)
    # Faint cyan halo extending to x~0.58
    mag2 += 0.020 * _gauss2d(X, Y, 0.50, 195.0, 0.13, 185.0)
    mag2 += 0.020 * _gauss2d(X, Y, 0.51, -405.0, 0.12, 130.0)
    # Subtle horizontal channel striations
    mag2 += 0.007 * np.sin(2.0 * np.pi * Y / 145.0 + 0.5) * np.exp(-((X - 0.22) / 0.32) ** 2)
    # Dark narrow troughs separating the three horizontal zones
    mag2 -= 0.011 * np.exp(-0.5 * ((Y + 215.0) / 56.0) ** 2) * np.clip(1.0 - X * 1.35, 0.0, 1.0)
    mag2 = np.clip(gaussian_filter(mag2, sigma=(1.0, 1.4)), 0.0, 0.20)

    # ---- Group 1 (快响应组) Phase (-180..180 deg) ----
    # Sharp transition line separating warm upper half from cool lower half
    y_split1 = -168.0 - 44.0 * np.exp(-((X - 0.05) / 0.078) ** 2) - 22.0 * np.exp(-((X - 0.88) / 0.12) ** 2)
    s_vert1 = 0.5 * (1.0 + np.tanh((Y - y_split1) / 22.0))

    # Rich horizontal band structure across upper red-orange region (like real depth layers)
    upper1 = (
        136.0
        + 16.0 * np.exp(-((Y - 365.0) / 65.0) ** 2)
        - 22.0 * np.exp(-((Y - 220.0) / 72.0) ** 2)
        - 10.0 * np.exp(-((Y - 105.0) / 48.0) ** 2)
        + 24.0 * np.exp(-((Y - 15.0) / 78.0) ** 2)
        + 18.0 * np.exp(-((Y + 130.0) / 36.0) ** 2)
        + 5.0 * np.sin(2.0 * np.pi * Y / 105.0)
    )
    # Left edge wrap to deep navy-blue rising subtly leftward
    left_wrap1 = 0.5 * (1.0 - np.tanh((X - (0.068 + 0.018 * (Y + 180.0) / 580.0)) / 0.020))
    upper1 = upper1 * (1.0 - left_wrap1) + (-158.0 + 38.0 * np.exp(-((Y - 210.0) / 145.0) ** 2)) * left_wrap1
    # Right-side phase wrap across +-180 deg (no artificial yellow-green halo from linear blend across 0)
    notch_x1 = np.exp(-((X - 0.892) / 0.056) ** 2)
    notch_y1 = 0.5 * (1.0 - np.tanh((Y - 360.0) / 70.0)) * 0.5 * (1.0 + np.tanh((Y + 170.0) / 48.0))
    notch_strength = np.clip(1.05 * notch_x1 * notch_y1, 0.0, 1.0)
    # Push continuously past +180 so it wraps cleanly crimson -> deep blue-indigo
    upper1_unwrapped = upper1 + 66.0 * notch_strength
    upper1 = ((upper1_unwrapped + 180.0) % 360.0) - 180.0

    lower1 = -148.0 + 132.0 * np.clip((-175.0 - Y) / 375.0, 0.0, 1.0) ** 1.08
    lower1 += 28.0 * np.clip((X - 0.62) / 0.38, 0.0, 1.0) * np.clip((-300.0 - Y) / 250.0, 0.0, 1.0)
    lower1 += 6.0 * np.sin(2.0 * np.pi * Y / 130.0)
    # Left lower warm yellow patch near x<0.10, y~-250
    left_low1 = 0.5 * (1.0 - np.tanh((X - 0.095) / 0.026))
    lower1_left = 78.0 - 118.0 * np.clip((-215.0 - Y) / 335.0, 0.0, 1.0)
    lower1 = lower1 * (1.0 - left_low1) + lower1_left * left_low1

    # Also blend left edge upper wrap softly via circular interpolation
    phase1 = s_vert1 * upper1 + (1.0 - s_vert1) * lower1
    phase1 = np.clip(phase1, -180.0, 180.0)

    # ---- Group 2 (主响应组) Phase (-180..180 deg) ----
    # Inverse polarity: cool cyan-blue upper half with depth banding, warm yellow-red lower half
    y_split2 = -222.0 + 22.0 * X - 14.0 * np.exp(-((X - 0.05) / 0.08) ** 2)
    s_vert2 = 0.5 * (1.0 + np.tanh((Y - y_split2) / 22.0))

    upper2 = (
        -104.0
        - 42.0 * np.exp(-((Y - 365.0) / 80.0) ** 2)
        - 44.0 * np.exp(-((Y + 150.0) / 70.0) ** 2)
        + 32.0 * np.exp(-((Y - 125.0) / 105.0) ** 2) * (1.0 - 0.45 * X)
        + 24.0 * np.exp(-((X - 0.04) / 0.07) ** 2) * np.exp(-((Y - 135.0) / 150.0) ** 2)
        - 24.0 * np.exp(-((X - 0.85) / 0.14) ** 2) * np.exp(-((Y + 60.0) / 140.0) ** 2)
        + 7.0 * np.sin(2.0 * np.pi * Y / 115.0 + 0.4)
    )

    lower2 = (
        54.0
        + 104.0 * (0.5 * (1.0 + np.tanh((X - 0.64) / 0.24)))
        + 26.0 * np.exp(-((Y + 410.0) / 135.0) ** 2)
        - 26.0 * np.exp(-((X - 0.03) / 0.06) ** 2) * np.exp(-((Y + 495.0) / 90.0) ** 2)
        + 5.0 * np.sin(2.0 * np.pi * Y / 120.0)
    )
    # Bright orange-red band hugging right under transition on far left
    lip2 = 98.0 * np.exp(-((X - 0.048) / 0.065) ** 2) * np.exp(-((Y + 245.0) / 48.0) ** 2)
    lower2 += lip2

    phase2 = s_vert2 * upper2 + (1.0 - s_vert2) * lower2
    phase2 = np.clip(gaussian_filter(phase2, sigma=(0.8, 1.1)), -180.0, 180.0)

    return x, y, mag1, mag2, phase1, phase2


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260517)
    cmap_spec, cmap_speed, cmap_coh, cmap_phase, label_c1, label_c2 = _build_cmaps_and_colors()

    t, f, speed, spec, star_times = _make_speed_and_spectrogram(rng)
    x_c, y_c, mag1, mag2, phase1, phase2 = _make_coherence_maps()

    # Exact aspect ratio of reference (2558 x 1210 -> AR = 2.114)
    fig = plt.figure(figsize=(12.68, 6.00), facecolor="#FFFFFF")

    # ---- Panel A: Speed strip + Spectrogram ----
    ax_speed = fig.add_axes([0.091, 0.864, 0.831, 0.019])
    ax_speed.imshow(
        speed[None, :],
        aspect="auto",
        origin="lower",
        extent=[t[0], t[-1], 0.0, 1.0],
        cmap=cmap_speed,
        vmin=0.0,
        vmax=5.0,
        interpolation="nearest",
    )
    ax_speed.set_xticks([])
    ax_speed.set_yticks([])
    for sp in ax_speed.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Compact horizontal speed colorbar right above right end of speed strip
    ax_sp_cb = fig.add_axes([0.873, 0.896, 0.042, 0.013])
    grad_sp = np.linspace(0.0, 1.0, 256)[None, :]
    ax_sp_cb.imshow(grad_sp, aspect="auto", cmap=cmap_speed, vmin=0.0, vmax=1.0)
    ax_sp_cb.set_xticks([])
    ax_sp_cb.set_yticks([])
    for sp in ax_sp_cb.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")
    fig.text(0.849, 0.903, "速率 (cm/s)", fontsize=10.5, ha="right", va="center", color="#111111")
    fig.text(0.869, 0.903, "0", fontsize=10.0, ha="right", va="center", color="#111111")
    fig.text(0.919, 0.903, "5", fontsize=10.0, ha="left", va="center", color="#111111")

    ax_spec = fig.add_axes([0.091, 0.648, 0.831, 0.209])
    im_spec = ax_spec.imshow(
        spec,
        aspect="auto",
        origin="lower",
        extent=[t[0], t[-1], f[0], f[-1]],
        cmap=cmap_spec,
        vmin=10.0,
        vmax=52.0,
        interpolation="nearest",
    )
    # White asterisk event markers along y~13.8 Hz
    ax_spec.scatter(
        star_times,
        np.full_like(star_times, 13.85),
        marker=(6, 2, 0),
        s=22,
        linewidths=0.95,
        color="#FFFFFF",
        zorder=5,
    )
    ax_spec.set_xlim(0.0, 12.85)
    ax_spec.set_ylim(0.0, 15.0)
    ax_spec.set_xticks([0, 2, 4, 6, 8, 10, 12])
    ax_spec.set_yticks([0, 5, 10, 15])
    ax_spec.tick_params(axis="both", which="major", labelsize=10.2, length=3.2, width=0.8, direction="in", pad=4)
    ax_spec.set_xlabel("时间 (min)", fontsize=11.5, labelpad=3, color="#111111")
    ax_spec.set_ylabel("频率 (Hz)", fontsize=11.5, labelpad=4, color="#111111")
    for sp in ax_spec.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # Vertical spectrogram colorbar
    cax_spec = fig.add_axes([0.928, 0.680, 0.011, 0.145])
    cb_spec = fig.colorbar(im_spec, cax=cax_spec, orientation="vertical")
    cb_spec.set_ticks([10, 30, 50])
    cb_spec.ax.tick_params(labelsize=9.8, length=2.2, width=0.7, pad=2.5)
    cb_spec.outline.set_linewidth(0.7)
    cb_spec.outline.set_edgecolor("#222222")
    fig.text(
        0.968,
        0.7525,
        "功率 (dB/Hz)",
        fontsize=11.0,
        rotation=-90,
        ha="center",
        va="center",
        color="#111111",
    )

    # Panel A letter
    fig.text(0.028, 0.916, "A", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ---- Panel B: 2x2 Coherence Magnitude & Phase ----
    fig.text(0.028, 0.515, "B", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.097, 0.478, "与基准信号相干性（静息态）", fontsize=12.8, ha="left", va="center", color="#111111")

    # Magnitude compact horizontal colorbar (right-aligned above left column)
    ax_mag_cb = fig.add_axes([0.442, 0.467, 0.058, 0.013])
    im_mcb = ax_mag_cb.imshow(np.linspace(0.0, 0.2, 256)[None, :], aspect="auto", cmap=cmap_coh, vmin=0.0, vmax=0.2)
    ax_mag_cb.set_xticks([])
    ax_mag_cb.set_yticks([])
    for sp in ax_mag_cb.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")
    fig.text(0.471, 0.511, "幅值", fontsize=10.5, ha="center", va="bottom", color="#111111")
    fig.text(0.442, 0.486, "0", fontsize=9.8, ha="center", va="bottom", color="#111111")
    fig.text(0.471, 0.486, "0.1", fontsize=9.8, ha="center", va="bottom", color="#111111")
    fig.text(0.500, 0.486, "0.2", fontsize=9.8, ha="center", va="bottom", color="#111111")

    # Phase compact horizontal colorbar (left-aligned above right column)
    ax_ph_cb = fig.add_axes([0.526, 0.467, 0.058, 0.013])
    ax_ph_cb.imshow(np.linspace(-180.0, 180.0, 256)[None, :], aspect="auto", cmap=cmap_phase, vmin=-180.0, vmax=180.0)
    ax_ph_cb.set_xticks([])
    ax_ph_cb.set_yticks([])
    for sp in ax_ph_cb.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")
    fig.text(0.555, 0.511, "相位 (°)", fontsize=10.5, ha="center", va="bottom", color="#111111")
    fig.text(0.526, 0.486, "-180", fontsize=9.8, ha="center", va="bottom", color="#111111")
    fig.text(0.555, 0.486, "0", fontsize=9.8, ha="center", va="bottom", color="#111111")
    fig.text(0.584, 0.486, "180", fontsize=9.8, ha="center", va="bottom", color="#111111")

    # Subplots geometry matching exact reference boxes
    boxes = [
        ([0.097, 0.279, 0.404, 0.178], mag1, cmap_coh, 0.0, 0.2, True, True),
        ([0.524, 0.279, 0.404, 0.178], phase1, cmap_phase, -180.0, 180.0, False, False),
        ([0.097, 0.065, 0.404, 0.178], mag2, cmap_coh, 0.0, 0.2, True, False),
        ([0.524, 0.065, 0.404, 0.178], phase2, cmap_phase, -180.0, 180.0, False, False),
    ]

    for rect, data, cmap, vmin, vmax, show_y, show_layers in boxes:
        ax = fig.add_axes(rect)
        ax.imshow(
            data,
            aspect="auto",
            origin="lower",
            extent=[x_c[0], x_c[-1], y_c[0], y_c[-1]],
            cmap=cmap,
            vmin=vmin,
            vmax=vmax,
            interpolation="bilinear",
        )
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(-550.0, 400.0)
        ax.set_xticks([0.05, 0.275, 0.50, 0.725, 0.95])
        ax.set_xticklabels([])
        ax.set_yticks([-400, 0, 400])
        if show_y:
            ax.tick_params(axis="y", labelsize=10.0, length=3.2, width=0.8, direction="in", pad=4)
            ax.set_ylabel("深度 (μm)", fontsize=11.0, labelpad=3, color="#111111")
        else:
            ax.set_yticklabels([])
            ax.tick_params(axis="y", length=3.2, width=0.8, direction="in")
        ax.tick_params(axis="x", length=3.2, width=0.8, direction="in")
        for sp in ax.spines.values():
            sp.set_linewidth(0.8)
            sp.set_color("#222222")

        # Inside top-left heatmap: generic dashed layer boundaries & labels
        if show_layers:
            for y_div in [125.0, -75.0, -295.0]:
                ax.plot([0.935, 0.992], [y_div, y_div], color="#FFFFFF", linestyle=(0, (2.4, 2.0)), linewidth=0.95, alpha=0.90)
            for y_lbl, lbl in [(255.0, "L1"), (20.0, "L2"), (-190.0, "L3"), (-425.0, "L4")]:
                ax.text(
                    0.985,
                    y_lbl,
                    lbl,
                    color="#FFFFFF",
                    fontsize=9.2,
                    fontstyle="italic",
                    ha="right",
                    va="center",
                )

    # Row labels on the far right (rotated -90 like reference)
    fig.text(
        0.953,
        0.368,
        "快响应组",
        fontsize=15.0,
        fontweight="bold",
        color=label_c1,
        rotation=-90,
        ha="center",
        va="center",
    )
    fig.text(
        0.953,
        0.154,
        "主响应组",
        fontsize=15.0,
        fontweight="bold",
        color=label_c2,
        rotation=-90,
        ha="center",
        va="center",
    )

    # Subtle invisible corner anchors to keep exact AR under bbox_inches='tight'
    fig.text(0.012, 0.018, " ", fontsize=2)
    fig.text(0.986, 0.978, " ", fontsize=2)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
