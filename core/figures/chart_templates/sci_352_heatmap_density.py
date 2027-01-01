import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.colors as mcolors
from matplotlib.gridspec import GridSpec
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _smooth_step(t, t0, width=0.14):
    return 0.5 * (1.0 + np.tanh((t - t0) / width))


def _moving_avg(arr, k=7):
    kernel = np.ones(k) / k
    pad = k // 2
    padded = np.pad(arr, (pad, pad), mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def _build_synthetic_data():
    rng = np.random.default_rng(20221027)

    # Time in hours since 2022-10-27 00:00 UTC: 09:00 to 03:40 next day (27.67 h)
    t_min, t_max = 9.0, 27.62
    n_t = 620
    t = np.linspace(t_min, t_max, n_t)

    # 8 phase transition times (hours)
    t_phases = [9.93, 12.92, 15.17, 15.97, 16.47, 19.55, 22.48, 25.30]
    t1, t2, t3, t4, t5, t6, t7, t8 = t_phases

    # --- Panel a: 6 species/signal time series (cm^-3) ---
    # S1 (hot pink): ~6.5e6 -> jump at t1 to ~5.2e7
    s1_base = 6.5e6 + (5.2e7 - 6.5e6) * _smooth_step(t, t1, width=0.06)
    s1 = s1_base * np.exp(rng.normal(0.0, 0.085, n_t))
    s1 *= (1.0 + 0.05 * np.sin(2 * np.pi * (t - 9.0) / 5.5))

    # S2 (light pink): very low before t1, rises to ~2.0e6, dips near 14:30, rises near 16:15
    s2_env = 4.0e2 + 2.0e6 * _smooth_step(t, t1 + 0.35, width=0.28)
    s2_mod = (
        1.0
        + 0.25 * np.exp(-((t - 13.1) / 0.55) ** 2)
        - 0.52 * np.exp(-((t - 14.45) / 0.58) ** 2)
        + 0.72 * np.exp(-((t - 16.25) / 0.50) ** 2)
        + 0.22 * np.exp(-((t - 18.6) / 0.85) ** 2)
        - 0.20 * np.exp(-((t - 20.6) / 0.65) ** 2)
        + 0.24 * np.exp(-((t - 23.7) / 0.90) ** 2)
    )
    s2 = s2_env * np.clip(s2_mod, 0.32, 2.2) * np.exp(_moving_avg(rng.normal(0.0, 0.16, n_t), 5))
    s2 = np.where(t < t1 + 0.08, np.nan, s2)

    # P0 (orange): ~2.2e6 before 09:45, gap, jump to ~1.5e7 with tiny measurement gaps
    p0_base = 2.15e6 + (1.48e7 - 2.15e6) * _smooth_step(t, t1, width=0.09)
    p0_drift = 1.0 - 0.10 * (np.clip(t - t1, 0, None) / 18.0)
    p0 = p0_base * p0_drift * np.exp(_moving_avg(rng.normal(0.0, 0.09, n_t), 5))
    for g0, g1 in [(9.73, 9.96), (14.80, 14.90), (19.65, 19.74), (22.65, 22.74), (24.78, 24.90)]:
        p0[(t >= g0) & (t <= g1)] = np.nan

    # M1 (coral red): ~1.2e4 -> peak 3.3e4 at t1 -> decay ~1.3e4 -> 4 steps upward at t5..t8
    m1_low = 1.2e4 + 2.2e4 * _smooth_step(t, t1, width=0.08) * np.exp(-np.clip(t - t1, 0, None) / 1.55)
    m1_steps = (
        2.65e5 * _smooth_step(t, t5 + 0.16, width=0.14)
        + 1.75e5 * _smooth_step(t, t6 + 0.18, width=0.16)
        + 3.55e5 * _smooth_step(t, t7 + 0.18, width=0.16)
        + 5.55e5 * _smooth_step(t, t8 + 0.18, width=0.16)
    )
    m1_base = m1_low + m1_steps
    # slightly noisier at low concentration, tighter at high concentration
    noise_sigma = np.where(t < t5, 0.16, 0.045)
    m1 = m1_base * np.exp(rng.normal(0.0, 1.0, n_t) * noise_sigma)

    # M2 (orchid purple): ~3.5e3 before t1 -> jump to ~4.9e4 -> gentle decay to ~2.2e4
    m2_base = 3.6e3 + (4.9e4 - 3.6e3) * _smooth_step(t, t1, width=0.07)
    m2_decay = np.where(t > t1, np.exp(-0.044 * (t - t1)), 1.0)
    m2 = m2_base * m2_decay * np.exp(rng.normal(0.0, 0.095, n_t))

    # M3 (sky blue): noisy around ~2.8e3
    m3_base = 2.0e3 + 1.2e3 * _smooth_step(t, t1, width=0.15) - 4.0e2 * (np.clip(t - t1, 0, None) / 18.0)
    m3 = m3_base * np.exp(rng.normal(0.0, 0.30, n_t))

    # --- Panel b: J_1.7 measured & expected (cm^-3 s^-1) ---
    # Measured J1.7
    log_j_base = np.zeros(n_t)
    # 09:00 -> 10:15 drop from 0.25 down to 0.02
    pre_dip = -0.60 - 1.08 * _smooth_step(t, 9.65, width=0.38)
    # recover 10:25 -> 11:30 to ~0.46
    rec = 1.34 * _smooth_step(t, 10.65, width=0.22)
    # gentle climb 12:00 -> 16:30 to ~0.70
    gentle = 0.20 * _smooth_step(t, 13.4, width=0.55)
    log_j_low = pre_dip + rec + gentle
    j_low = 10.0 ** log_j_low

    j_steps = (
        6.0 * _smooth_step(t, t5 + 0.42, width=0.22)
        + 4.1 * _smooth_step(t, t6 + 0.42, width=0.26)
        + 10.8 * _smooth_step(t, t7 + 0.42, width=0.26)
        + 13.5 * _smooth_step(t, t8 + 0.42, width=0.26)
    )
    j_meas = (j_low + j_steps) * (1.0 + 0.03 * np.sin(2 * np.pi * t / 3.1))
    j_meas *= np.exp(_moving_avg(rng.normal(0.0, 0.035, n_t), 7))
    # Subtle dip right around t5 start and tiny drop near end
    j_meas *= 1.0 - 0.08 * np.exp(-((t - 15.6) / 0.55) ** 2)
    j_meas *= 1.0 - 0.12 * np.exp(-((t - 27.6) / 0.7) ** 2)
    j_meas = np.clip(j_meas, 1.8e-2, 42.0)

    # Expected J1.7 (dotted): rises above 1e-3 at ~16:40, steps in sync with M1
    j_exp_base = (
        0.0085 * _smooth_step(t, t5 + 0.52, width=0.18)
        + 0.0235 * _smooth_step(t, t6 + 0.52, width=0.24)
        + 0.133 * _smooth_step(t, t7 + 0.52, width=0.24)
        + 0.58 * _smooth_step(t, t8 + 0.52, width=0.28)
    )
    # Force below 1e-3 before 16:45
    j_exp_base = np.where(t < 16.65, 2.0e-4, j_exp_base)
    j_exp = j_exp_base * np.exp(rng.normal(0.0, 0.11, n_t))
    j_exp = np.where(t < 16.70, np.nan, j_exp)

    # --- Panel c: Particle size distribution heatmap dN/dlogDp (cm^-3) ---
    # Authentic vertical column-striped SMPS/PSM scan texture matching original
    n_tx = 185
    n_dp = 88
    t_grid = np.linspace(t_min, t_max, n_tx)
    dp_grid = np.geomspace(0.68, 45.0, n_dp)
    T, D = np.meshgrid(t_grid, dp_grid)
    logD = np.log10(D)

    # Base log10(dN/dlogDp) matrix (target range 1.0 .. 2.7 -> 10 .. 500 cm^-3)
    logZ = np.full((n_dp, n_tx), np.nan)

    # Helper for vertical-streak correlated dropout masks (true to SMPS scan columns)
    def _streak_mask(prob_2d, run_smooth=11):
        raw = rng.normal(0.0, 1.0, (n_dp, n_tx))
        # Strongly smooth vertically along Dp so gaps form tall vertical stripes
        kernel = np.ones(run_smooth) / run_smooth
        pad = run_smooth // 2
        vert = np.apply_along_axis(
            lambda c: np.convolve(np.pad(c, (pad, pad), mode="edge"), kernel, mode="valid"),
            0,
            raw,
        )
        # Normalize std back to ~1 and blend with column-wide bias
        vert /= (np.std(vert) + 1e-8)
        col_bias = rng.normal(0.0, 0.85, (1, n_tx))
        field = 0.72 * vert + 0.58 * col_bias
        # Threshold using logistic-like mapping matched to prob_2d
        thresh = np.clip((0.5 - prob_2d) * 2.7, -2.5, 2.5)
        return field > thresh

    # Faint patchy blue background throughout (stronger after t2)
    bg_strength = 1.06 + 0.24 * _smooth_step(T, t2, width=0.25) + 0.14 * _smooth_step(T, t6, width=0.8)
    bg_noise = rng.normal(0.0, 0.15, (n_dp, n_tx))
    col_noise = rng.normal(0.0, 0.13, (1, n_tx))
    Z_bg = bg_strength + bg_noise + col_noise

    # Before 13:00 (t2): tall vertical blue streaks with clean white column gaps
    pre_mask = T < t2
    prob_pre = (
        0.52 * np.exp(-((logD - 0.15) / 0.36) ** 2)
        + 0.36 * np.exp(-((logD - 1.48) / 0.32) ** 2)
        + 0.18
    )
    keep_pre = _streak_mask(prob_pre, run_smooth=13)
    # Add occasional crisp full-column white gaps matching original left side
    full_gap_pre = rng.random((1, n_tx)) < 0.24
    keep_pre &= ~full_gap_pre
    logZ[pre_mask & keep_pre] = np.clip(Z_bg[pre_mask & keep_pre] - 0.08, 0.96, 1.78)

    # After 13:00 (t2): continuous sub-1.6 nm cluster band (vivid coral-orange!)
    post_mask = T >= t2
    cluster_band = 1.72 * np.exp(-((logD - 0.02) / 0.165) ** 2)
    cluster_tail = 0.58 * np.exp(-((logD - 0.34) / 0.32) ** 2) * (0.68 + 0.32 * _smooth_step(T, t5, width=0.4))

    # Growing plumes corresponding to the 4 growth-rate stages after t5
    plumes = np.zeros_like(T)
    stage_specs = [
        # (t_start, t_peak_end, logDp_start, logDp_end, amp)
        (16.6, 20.1, 0.20, 0.95, 0.62),
        (19.5, 22.9, 0.20, 1.05, 0.74),
        (22.4, 25.8, 0.22, 1.18, 0.90),
        (25.1, 27.9, 0.22, 1.32, 1.08),
    ]
    for ts, te, d0, d1, amp in stage_specs:
        active = (T >= ts) & (T <= te + 1.4)
        frac = np.clip((T - ts) / (te - ts), 0.0, 1.2)
        mu_d = d0 + (d1 - d0) * np.clip(frac, 0.0, 1.08)
        sig_d = 0.20 + 0.16 * np.clip(frac, 0.0, 1.0)
        fade_in = _smooth_step(T, ts + 0.3, width=0.25)
        fade_out = 1.0 - _smooth_step(T, te + 0.35, width=0.48)
        plumes += np.where(
            active,
            amp * fade_in * fade_out * np.exp(-((logD - mu_d) / sig_d) ** 2),
            0.0,
        )

    # Combine post-t2 signal
    Z_post = 1.06 + cluster_band + cluster_tail + plumes + rng.normal(0.0, 0.09, (n_dp, n_tx))
    # Vertical instrumentation streak modulation (distinctive SMPS look)
    Z_post += rng.normal(0.0, 0.085, (1, n_tx))
    # Smooth slightly along Dp to mimic continuous size bins
    Z_post = np.apply_along_axis(lambda c: _moving_avg(c, 3), 0, Z_post)

    # Upper Dp (> 10 nm) tall vertical white dropouts matching reference SMPS texture
    upper_prob = (
        1.0
        - 0.56
        * _smooth_step(logD, 1.02, width=0.22)
        * (1.0 - 0.52 * _smooth_step(T, 21.0, width=2.8))
    )
    keep_post = _streak_mask(np.clip(upper_prob, 0.18, 0.99), run_smooth=15)
    # Extra crisp vertical white gaps in upper region (>12 nm) before ~21:00
    upper_col_gap = (rng.random((1, n_tx)) < 0.28) & (logD > 1.02) & (T < 22.8)
    keep_post &= ~upper_col_gap
    # Always keep the strong cluster band & growing lower plume (< 5.5 nm) filled after 13:00
    keep_post |= (logD < 0.72) & (T >= t2 + 0.06)

    # Smooth onset edge at t2 = 12.92 for the orange cluster band
    onset_edge = (T >= t2 + 0.04) | (logD > 0.35)
    logZ[post_mask & keep_post & onset_edge] = np.clip(Z_post[post_mask & keep_post & onset_edge], 0.96, 2.74)

    # A tiny crisp ramp at the very bottom left of the cluster band (12.92..13.15)
    ramp = (T >= t2 - 0.08) & (T < t2 + 0.12) & (logD < 0.28)
    logZ[ramp] = np.where(
        rng.random(logZ.shape)[ramp] < 0.62,
        np.clip(Z_post[ramp] - 0.32, 1.05, 2.28),
        logZ[ramp],
    )

    Z = 10.0 ** logZ

    # 4 Black growth-rate (GR) fit curves in panel c
    gr_fits = [
        # (t_start, t_end, dp_start, dp_end, label)
        (17.90, 18.95, 2.55, 5.55, "2.6"),
        (20.60, 21.70, 2.35, 6.05, "2.7"),
        (23.68, 24.75, 2.45, 6.80, "3.3"),
        (26.22, 27.22, 2.40, 7.65, "4.1"),
    ]

    return t, t_phases, s1, s2, p0, m1, m2, m3, j_meas, j_exp, t_grid, dp_grid, Z, gr_fits


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme recoloring hook (default = exact reference palette)
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c_s1, c_s2, c_p0, c_m1, c_m2, c_m3 = pal[0], pal[1], pal[2], pal[3], pal[4], pal[5]
        c_j_meas = pal[0]
        c_j_exp = pal[3]
    else:
        c_s1 = "#F0569B"  # Hot pink
        c_s2 = "#F1A6B6"  # Blush light pink
        c_p0 = "#FFA500"  # Vibrant orange
        c_m1 = "#FF4D4D"  # Coral red
        c_m2 = "#A64DA6"  # Orchid purple
        c_m3 = "#7DA6EF"  # Cornflower sky blue
        c_j_meas = "#000000"
        c_j_exp = "#000000"

    if env_cmap:
        cmap = plt.get_cmap(env_cmap).copy()
    else:
        # Exact sampled blue -> sky-blue -> cool-gray -> coral-orange colormap
        stops = [
            "#416CE0",
            "#4F7DE3",
            "#5C91E5",
            "#6BA5E7",
            "#78B8E9",
            "#86CDEB",
            "#9BBCCC",
            "#B0A9AC",
            "#C6968B",
            "#DC8269",
            "#F26F48",
        ]
        cmap = mcolors.LinearSegmentedColormap.from_list("ref_size_dist", stops, N=256)
    cmap.set_bad(color="#FFFFFF")

    (
        t,
        t_phases,
        s1,
        s2,
        p0,
        m1,
        m2,
        m3,
        j_meas,
        j_exp,
        t_grid,
        dp_grid,
        Z,
        gr_fits,
    ) = _build_synthetic_data()

    # Exact aspect ratio match: reference is 1055x1400 (ar = 0.754)
    fig = plt.figure(figsize=(7.54, 10.0), facecolor="#FFFFFF")
    gs = GridSpec(
        3,
        1,
        height_ratios=[2.02, 2.00, 1.00],
        hspace=0.0,
        left=0.125,
        right=0.985,
        top=0.988,
        bottom=0.072,
    )
    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1], sharex=ax_a)
    ax_c = fig.add_subplot(gs[2], sharex=ax_a)

    # Subtle vertical dashed phase lines across all 3 panels
    for tp in t_phases:
        for ax in (ax_a, ax_b, ax_c):
            ax.axvline(tp, color="#A8A8A8", linestyle=(0, (3.2, 2.5)), linewidth=0.95, zorder=3)

    # ---------------- Panel a ----------------
    ax_a.plot(t, s1, color=c_s1, lw=2.3, solid_capstyle="round", label="信号 $S_1$", zorder=5)
    ax_a.plot(t, s2, color=c_s2, lw=2.3, solid_capstyle="round", label="信号 $S_2$", zorder=4)
    ax_a.plot(t, p0, color=c_p0, lw=2.3, solid_capstyle="round", label="态 $P_0$", zorder=5)
    ax_a.plot(t, m1, color=c_m1, lw=2.0, solid_capstyle="round", label="组分 $M_1$", zorder=5)
    ax_a.plot(t, m2, color=c_m2, lw=2.0, solid_capstyle="round", label="组分 $M_2$", zorder=4)
    ax_a.plot(t, m3, color=c_m3, lw=2.0, solid_capstyle="round", label="组分 $M_3$", zorder=4)

    ax_a.set_yscale("log")
    ax_a.set_ylim(1.0e3, 2.3e8)
    ax_a.set_ylabel("浓度 (cm$^{-3}$)", fontsize=14, labelpad=8)
    ax_a.set_yticks([1e3, 1e4, 1e5, 1e6, 1e7, 1e8])
    ax_a.set_yticklabels(["$10^3$", "$10^4$", "$10^5$", "$10^6$", "$10^7$", "$10^8$"])

    def _set_log_minor(ax, y_min, y_max, labeled_mants, fontsize=6.5, pad=3.5):
        lo_exp = int(np.floor(np.log10(y_min))) - 1
        hi_exp = int(np.ceil(np.log10(y_max))) + 1
        minor_vals = []
        minor_labels = []
        for e in range(lo_exp, hi_exp + 1):
            for m in range(2, 10):
                v = m * (10.0 ** e)
                if y_min * 1.05 < v < y_max * 0.96:
                    minor_vals.append(v)
                    minor_labels.append(str(m) if m in labeled_mants else "")
        ax.yaxis.set_minor_locator(mticker.FixedLocator(minor_vals))
        ax.yaxis.set_minor_formatter(mticker.FixedFormatter(minor_labels))
        ax.tick_params(axis="y", which="minor", length=3.0, width=0.8, labelsize=fontsize, direction="out", pad=pad)

    # Minor log ticks strictly inside ylim (zero ghost labels across stacked axes)
    _set_log_minor(ax_a, 1.0e3, 2.3e8, (2, 4, 6), fontsize=6.2, pad=3.5)
    ax_a.tick_params(axis="y", which="major", length=5.5, width=1.0, labelsize=12.5, direction="out", pad=8.5)
    ax_a.tick_params(axis="x", which="both", bottom=True, top=False, labelbottom=False, direction="in", length=3.5)

    # Top horizontal legend inside panel a
    leg_a = ax_a.legend(
        loc="upper center",
        bbox_to_anchor=(0.515, 0.992),
        ncol=6,
        frameon=False,
        fontsize=11.0,
        handlelength=1.1,
        handletextpad=0.4,
        columnspacing=1.05,
    )
    for line in leg_a.get_lines():
        line.set_linewidth(2.8)

    # Phase labels between S1 (~5e7) and P0 (~1.5e7) with zero overlap
    phase_labels = [
        (t_phases[0] + 0.08, 2.35e7, "1: 中性态", "left"),
        (t_phases[1] + 0.08, 2.35e7, "2: 工况A", "left"),
        (t_phases[2] - 0.12, 2.35e7, "3: 激励态", "left"),
        (t_phases[3] - 0.12, 3.60e7, "4: 工况A", "left"),
        (t_phases[4] + 0.08, 2.35e7, "5: 工况A", "left"),
        (t_phases[5] + 0.08, 2.35e7, "6: 工况A", "left"),
        (t_phases[6] + 0.08, 2.35e7, "7: 工况A", "left"),
        (t_phases[7] + 0.08, 2.35e7, "8: 工况A", "left"),
    ]
    for xp, yp, txt, ha in phase_labels:
        ax_a.text(
            xp,
            yp,
            txt,
            fontsize=8.8,
            color="#111111",
            ha=ha,
            va="center",
            zorder=7,
            bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none", alpha=0.78),
        )

    # Panel label 'a'
    ax_a.text(0.008, 0.978, "a", transform=ax_a.transAxes, fontsize=16, fontweight="bold", va="top", ha="left", zorder=8)

    # ---------------- Panel b ----------------
    ax_b.plot(
        t,
        j_meas,
        color=c_j_meas,
        lw=2.5,
        solid_capstyle="round",
        label="实测 $J_{1.7}$",
        zorder=5,
    )
    ax_b.plot(
        t,
        j_exp,
        color=c_j_exp,
        lw=2.3,
        linestyle=(0, (1.1, 1.8)),
        solid_capstyle="round",
        label="理论 $J_{1.7}$（$M_1$–基准）",
        zorder=5,
    )

    ax_b.set_yscale("log")
    ax_b.set_ylim(1.0e-3, 5.2e1)
    ax_b.set_ylabel("生成速率 $J_{1.7}$ (cm$^{-3}$ s$^{-1}$)", fontsize=14, labelpad=8)
    ax_b.set_yticks([1e-3, 1e-2, 1e-1, 1e0, 1e1])
    ax_b.set_yticklabels(["$10^{-3}$", "$10^{-2}$", "$10^{-1}$", "$10^{0}$", "$10^{1}$"])

    _set_log_minor(ax_b, 1.0e-3, 5.2e1, (2, 4, 6), fontsize=7.0, pad=3.5)
    ax_b.tick_params(axis="y", which="major", length=5.5, width=1.0, labelsize=12.5, direction="out", pad=8.5)
    ax_b.tick_params(axis="x", which="both", bottom=True, top=False, labelbottom=False, direction="in", length=3.5)

    ax_b.legend(
        loc="upper left",
        bbox_to_anchor=(0.008, 0.925),
        frameon=False,
        fontsize=12.0,
        handlelength=1.9,
        handletextpad=0.55,
        labelspacing=0.45,
    )

    ax_b.text(0.008, 0.978, "b", transform=ax_b.transAxes, fontsize=16, fontweight="bold", va="top", ha="left", zorder=8)

    # ---------------- Panel c ----------------
    norm = mcolors.LogNorm(vmin=10.0, vmax=500.0)
    mesh = ax_c.pcolormesh(
        t_grid,
        dp_grid,
        Z,
        cmap=cmap,
        norm=norm,
        shading="auto",
        rasterized=True,
        zorder=1,
    )

    # Plot 4 black growth-rate fit curves
    for idx, (ts, te, dp0, dp1, lbl) in enumerate(gr_fits):
        tf = np.linspace(ts, te, 40)
        # Slightly curved gentle growth trajectory on log scale
        u = (tf - ts) / (te - ts)
        dpf = dp0 + (dp1 - dp0) * (0.85 * u + 0.15 * u ** 0.72)
        ax_c.plot(
            tf,
            dpf,
            color="#0A0A0A",
            lw=2.5,
            solid_capstyle="round",
            label="增长率拟合曲线" if idx == 0 else None,
            zorder=6,
        )
        # Pill badge label centered near top of panel c
        ax_c.text(
            0.5 * (ts + te),
            27.0,
            lbl,
            fontsize=11.5,
            color="#111111",
            ha="center",
            va="center",
            zorder=7,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF", edgecolor="none", alpha=0.95),
        )

    # Header pill box for growth rate units
    ax_c.text(
        15.65,
        24.5,
        "$\\mathrm{GR}_{3.2-8}$\n(nm h$^{-1}$)",
        fontsize=10.8,
        color="#111111",
        ha="center",
        va="center",
        linespacing=1.18,
        zorder=7,
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#FFFFFF", edgecolor="none", alpha=0.96),
    )

    ax_c.set_yscale("log")
    ax_c.set_ylim(0.68, 45.0)
    ax_c.set_ylabel("粒径 $D_{\\mathrm{p}}$ (nm)", fontsize=14, labelpad=8)
    ax_c.set_yticks([1.0, 10.0])
    ax_c.set_yticklabels(["$10^{0}$", "$10^{1}$"])

    _set_log_minor(ax_c, 0.68, 45.0, (2, 4, 6), fontsize=7.8, pad=3.5)
    ax_c.tick_params(axis="y", which="major", length=5.5, width=1.0, labelsize=12.5, direction="out", pad=8.5)

    ax_c.legend(
        loc="center left",
        bbox_to_anchor=(0.012, 0.50),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="none",
        framealpha=0.94,
        fontsize=11.5,
        handlelength=1.8,
        handletextpad=0.5,
        borderpad=0.35,
    )

    ax_c.text(
        0.008,
        0.955,
        "c",
        transform=ax_c.transAxes,
        fontsize=16,
        fontweight="bold",
        va="top",
        ha="left",
        zorder=8,
        bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none", alpha=0.90),
    )

    # Inset horizontal colorbar placed in lower-left of panel b (exact match to original)
    cax = ax_b.inset_axes([0.06, 0.032, 0.25, 0.044])
    cb = fig.colorbar(mesh, cax=cax, orientation="horizontal")
    cb.ax.xaxis.set_ticks_position("top")
    cb.ax.xaxis.set_label_position("top")
    cb.set_ticks([10.0, 100.0])
    cb.set_ticklabels(["$10^{1}$", "$10^{2}$"])
    cb.ax.xaxis.set_minor_locator(
        mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=30)
    )
    cb.ax.tick_params(axis="x", which="major", length=4.0, width=0.9, labelsize=11.0, pad=2.5)
    cb.ax.tick_params(axis="x", which="minor", length=2.4, width=0.75)
    cb.outline.set_linewidth(1.0)
    cb.outline.set_edgecolor("#111111")
    cax.set_title(
        "$\\mathrm{d}N/\\mathrm{d}\\log D_{\\mathrm{p}}$ (cm$^{-3}$)",
        fontsize=12.0,
        pad=16.0,
        color="#111111",
    )

    # ---------------- Shared X-axis ----------------
    ax_c.set_xlim(t[0], t[-1])
    major_xticks = np.arange(10.0, 27.0, 2.0)
    major_labels = [f"{int(h) % 24:02d}:00" for h in major_xticks]
    ax_c.set_xticks(major_xticks)
    ax_c.set_xticklabels(major_labels)
    ax_c.xaxis.set_minor_locator(mticker.MultipleLocator(0.5))
    ax_c.tick_params(axis="x", which="major", length=5.5, width=1.0, labelsize=12.0, direction="out", pad=6)
    ax_c.tick_params(axis="x", which="minor", length=3.0, width=0.8, direction="out")
    ax_c.set_xlabel("时间（2022年10月27日，UTC）", fontsize=14, labelpad=8)

    # Crisp frame spines on all three panels
    for ax in (ax_a, ax_b, ax_c):
        for spine in ax.spines.values():
            spine.set_linewidth(1.05)
            spine.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
