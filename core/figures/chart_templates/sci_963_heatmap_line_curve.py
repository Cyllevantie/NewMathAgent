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
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, filtfilt, spectrogram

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


def _resolve_style():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    parula_stops = [
        (0.00, "#3A2C9A"),
        (0.14, "#3B5BE4"),
        (0.32, "#1E9FD6"),
        (0.46, "#1DB1C6"),
        (0.62, "#59C676"),
        (0.78, "#C3C438"),
        (0.90, "#F0C324"),
        (1.00, "#FCD720"),
    ]
    default_cmap = LinearSegmentedColormap.from_list("ref_parula", parula_stops, N=256)

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    elif env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = ["#1DB1C6", "#3B5BE4", "#C3C438", "#69C76A"]
        cmap = LinearSegmentedColormap.from_list("theme_cmap", pal[: min(len(pal), 6)], N=256)
    else:
        cmap = default_cmap

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        env_color = pal[0] if len(pal) > 0 else "#D62728"
        raw_color = "#202020"
        accent_bar_color = pal[min(1, len(pal) - 1)] if len(pal) > 1 else "#000000"
    else:
        env_color = "#E61414"
        raw_color = "#080808"
        accent_bar_color = "#000000"

    return cmap, env_color, raw_color, accent_bar_color


def _build_signal(duration=9.85, fs=2000, seed=42):
    rng = np.random.default_rng(seed)
    n = int(round(duration * fs))
    t = np.arange(n, dtype=np.float64) / fs

    # 1/f-like colored background noise for natural spectrogram roll-off
    white_bg = rng.standard_normal(n)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    spec_bg = np.fft.rfft(white_bg)
    rolloff = 1.0 / np.maximum(freqs, 22.0) ** 0.92
    rolloff[0] = 0.0
    bg_colored = np.fft.irfft(spec_bg * rolloff, n=n)
    bg_colored = bg_colored / (np.std(bg_colored) + 1e-12) * 0.014

    # High-frequency fine noise for baseline waveform texture
    b_hp, a_hp = butter(3, [45.0 / (fs / 2.0), 820.0 / (fs / 2.0)], btype="band")
    hf_base = filtfilt(b_hp, a_hp, rng.standard_normal(n))
    hf_base = hf_base / (np.std(hf_base) + 1e-12) * 0.010

    # Two burst modulation envelopes matching original spiky waveform & sub-peaks
    def _gauss(tc, sigma, amp):
        return amp * np.exp(-0.5 * ((t - tc) / sigma) ** 2)

    mod = np.zeros(n, dtype=np.float64)
    # Burst 1: ~1.4 - 2.6 s with three sharp distinct sub-peaks & clear valleys
    mod += _gauss(1.48, 0.045, 0.12)
    mod += _gauss(1.66, 0.055, 0.25)
    mod += _gauss(1.88, 0.042, 0.055)
    mod += _gauss(2.13, 0.058, 0.26)
    mod += _gauss(2.34, 0.040, 0.065)
    mod += _gauss(2.49, 0.050, 0.21)

    # Burst 2: ~6.8 - 8.3 s broader jagged multi-peak cluster
    mod += _gauss(6.95, 0.052, 0.16)
    mod += _gauss(7.14, 0.055, 0.14)
    mod += _gauss(7.37, 0.065, 0.28)
    mod += _gauss(7.58, 0.048, 0.11)
    mod += _gauss(7.79, 0.065, 0.24)
    mod += _gauss(7.98, 0.055, 0.20)
    mod += _gauss(8.16, 0.048, 0.10)

    # Broadband burst carrier weighted to low-mid band so high freqs feather cleanly
    b_lo, a_lo = butter(3, [25.0 / (fs / 2.0), 420.0 / (fs / 2.0)], btype="band")
    b_mid, a_mid = butter(3, [320.0 / (fs / 2.0), 680.0 / (fs / 2.0)], btype="band")
    b_hi, a_hi = butter(3, [620.0 / (fs / 2.0), 960.0 / (fs / 2.0)], btype="band")
    burst_lo = filtfilt(b_lo, a_lo, rng.standard_normal(n))
    burst_lo = burst_lo / (np.std(burst_lo) + 1e-12)
    burst_mid = filtfilt(b_mid, a_mid, rng.standard_normal(n))
    burst_mid = burst_mid / (np.std(burst_mid) + 1e-12)
    burst_hi = filtfilt(b_hi, a_hi, rng.standard_normal(n))
    burst_hi = burst_hi / (np.std(burst_hi) + 1e-12)

    burst_sig = mod * (0.95 * burst_lo + 0.42 * burst_mid + 0.16 * burst_hi)

    # Fast irregular amplitude gating inside bursts for authentic airy spike spacing
    gate_noise = np.abs(filtfilt(b_lo, a_lo, rng.standard_normal(n)))
    gate_noise = np.clip(gate_noise / (np.percentile(gate_noise, 85) + 1e-12), 0.15, 1.5)
    burst_sig_airy = burst_sig * gate_noise

    # Sharp bipolar spikes inside the two burst clusters
    spike_times_b1 = [1.49, 1.55, 1.63, 1.67, 1.71, 1.83, 1.98, 2.08, 2.13, 2.17, 2.26, 2.39, 2.47, 2.52]
    spike_amps_b1 = [0.46, -0.52, 0.60, -0.49, 0.45, -0.42, -0.56, 0.57, -0.55, 0.50, -0.54, 0.47, -0.44, 0.37]
    spike_times_b2 = [6.96, 7.05, 7.13, 7.22, 7.34, 7.39, 7.47, 7.57, 7.72, 7.81, 7.89, 7.97, 8.05, 8.13]
    spike_amps_b2 = [-0.48, 0.59, -0.43, -0.52, 0.60, -0.56, 0.49, -0.44, 0.48, -0.57, 0.55, -0.53, 0.44, -0.39]

    spikes = np.zeros(n, dtype=np.float64)
    for tc, amp in zip(spike_times_b1 + spike_times_b2, spike_amps_b1 + spike_amps_b2):
        idx = int(tc * fs)
        if 4 <= idx < n - 4:
            spikes[idx] += amp
            spikes[idx + 1] -= amp * 0.45
            spikes[idx - 1] += amp * 0.25

    raw_wave = bg_colored * 0.35 + hf_base + burst_sig_airy * 0.62 + spikes * 0.92
    raw_wave = np.clip(raw_wave, -0.60, 0.60)

    # Spectrogram input: smooth strong 1/f background + low/mid-heavy burst columns
    spec_input = bg_colored * 1.35 + hf_base * 0.22 + burst_sig * 0.85 + spikes * 0.20

    # Jagged red upper envelope closely hugging burst sub-peaks (tighter smoothing)
    env = np.sqrt(gaussian_filter1d(np.maximum(np.abs(raw_wave) - 0.005, 0.0) ** 2, sigma=int(0.011 * fs)))
    env = np.clip(env * 1.15 + 0.012, 0.0, 0.30)
    env += rng.normal(0.0, 0.0065, size=n)
    env = np.clip(env, 0.004, 0.31)

    return t, raw_wave, env, spec_input, fs


def main():
    cmap, env_color, raw_color, accent_bar_color = _resolve_style()
    t, raw_wave, env, spec_input, fs = _build_signal(duration=9.85, fs=2000, seed=42)

    # Match source aspect ratio 709x669 (AR = 1.060)
    fig = plt.figure(figsize=(5.90, 5.57), facecolor="#FFFFFF")

    # Invisible corner anchors so bbox_inches="tight" locks exact aspect ratio
    fig.add_artist(
        Rectangle(
            (0.001, 0.001),
            0.998,
            0.998,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.1,
            alpha=0.01,
        )
    )

    # Panel coordinates matched proportionally to reference image
    left_x = 0.262
    width_x = 0.676
    ax_bot = fig.add_axes([left_x, 0.194, width_x, 0.350])
    ax_top = fig.add_axes([left_x, 0.548, width_x, 0.398])

    # Top panel: Time-domain waveform + smoothed envelope
    ax_top.plot(t, raw_wave, color=raw_color, linewidth=0.26, antialiased=True, zorder=2)
    ax_top.plot(t, env, color=env_color, linewidth=0.88, antialiased=True, zorder=3)
    ax_top.set_xlim(0.0, 9.85)
    ax_top.set_ylim(-0.62, 0.62)
    ax_top.axis("off")

    # Scale bar to the left of the quiet baseline (1 s horizontal, 0.2 mV vertical)
    bar_x1 = left_x - 0.014
    bar_x0 = bar_x1 - (width_x / 9.85) * 0.96
    bar_y0 = 0.628
    bar_y1 = bar_y0 + (0.398 * 0.20 / 1.24)

    fig.lines.append(
        matplotlib.lines.Line2D(
            [bar_x0, bar_x1], [bar_y0, bar_y0],
            transform=fig.transFigure, color="#111111", linewidth=1.7, solid_capstyle="butt"
        )
    )
    fig.lines.append(
        matplotlib.lines.Line2D(
            [bar_x0, bar_x0], [bar_y0, bar_y1],
            transform=fig.transFigure, color="#111111", linewidth=1.7, solid_capstyle="butt"
        )
    )
    fig.text(
        (bar_x0 + bar_x1) * 0.5, bar_y0 - 0.032, "1 s",
        ha="center", va="center", fontsize=14.0, color="#111111", fontweight="normal"
    )
    fig.text(
        bar_x0 - 0.033, (bar_y0 + bar_y1) * 0.5, "0.2 mV",
        ha="center", va="center", fontsize=14.0, color="#111111", rotation=90, fontweight="normal"
    )

    # Top-left accent bar and localized stage label
    fig.add_artist(
        Rectangle(
            (0.056, 0.848), 0.012, 0.064,
            transform=fig.transFigure, facecolor=accent_bar_color, edgecolor="none"
        )
    )
    fig.text(
        0.104, 0.880, "第 2 周",
        ha="left", va="center", fontsize=15.5, color="#111111", fontweight="normal"
    )

    # Bottom panel: Spectrogram computed directly from synthesized signal
    f_spec, t_spec, sxx = spectrogram(
        spec_input,
        fs=fs,
        window="hann",
        nperseg=144,
        noverlap=112,
        nfft=256,
        scaling="density",
        mode="psd",
    )
    freq_mask = f_spec <= 1000.0
    f_khz = f_spec[freq_mask] / 1000.0
    power_db = 10.0 * np.log10(np.maximum(sxx[freq_mask, :], 1e-12))

    # Calibrate smooth vertical 1/f roll-off so quiet band shifts purple-blue -> cyan -> green-yellow
    # and bursts glow golden-yellow from 0-0.5 kHz while feathering smoothly upward to 1.0 kHz
    freq_bias = -19.5 * (f_khz[:, None] ** 0.88)
    img_data = power_db + freq_bias

    vmin = np.percentile(img_data, 1.5)
    vmax = np.percentile(img_data, 99.6)

    ax_bot.imshow(
        img_data,
        origin="lower",
        aspect="auto",
        extent=[t_spec[0], t_spec[-1], f_khz[0], f_khz[-1]],
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        interpolation="bilinear",
    )

    ax_bot.set_xlim(0.0, 9.85)
    ax_bot.set_ylim(0.0, 1.0)
    ax_bot.set_xticks([2, 4, 6, 8])
    ax_bot.set_xticklabels(["2", "4", "6", "8"], fontsize=14.5, color="#111111")
    ax_bot.set_yticks([0.0, 0.5, 1.0])
    ax_bot.set_yticklabels(["0.0", "0.5", "1.0"], fontsize=14.5, color="#111111")
    ax_bot.tick_params(axis="both", which="major", direction="out", length=4.8, width=1.45, color="#111111", pad=5)
    ax_bot.set_xlabel("时间 (s)", fontsize=15.5, color="#111111", labelpad=8)
    ax_bot.set_ylabel("频率 (kHz)", fontsize=15.5, color="#111111", labelpad=8)

    for spine in ax_bot.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.5)
        spine.set_color("#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
