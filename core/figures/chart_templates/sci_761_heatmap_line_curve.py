# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch
import numpy as np
from scipy.signal import butter, filtfilt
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


def _resolve_colors_and_cmap():
    recolor_disc = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_disc:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal = pal + pal
        c_main = pal[0]
        c_olive = pal[1]
        c_red = pal[2]
        c_teal = pal[3]
        c_black = pal[4] if len(pal) > 4 else "#1A1A1A"
        c_gray = "#7D8288"
    else:
        c_main = "#2DAF4A"
        c_olive = "#8F9435"
        c_red = "#E6392E"
        c_teal = "#2E929B"
        c_black = "#1A1A1A"
        c_gray = "#808080"

    if recolor_cmap:
        cmap = plt.get_cmap(recolor_cmap)
    else:
        # Reference-matched Parula-like colormap (using reference swatches)
        cmap = LinearSegmentedColormap.from_list(
            "cell_parula_ref",
            [
                (0.00, "#3D4CA0"),
                (0.18, "#4F5FAB"),
                (0.38, "#2B80B8"),
                (0.55, "#2AAEC2"),
                (0.72, "#5BBE6F"),
                (0.86, "#B9C94A"),
                (1.00, "#F2DC2E"),
            ],
        )

    return {
        "main": c_main,
        "olive": c_olive,
        "red": c_red,
        "teal": c_teal,
        "black": c_black,
        "gray": c_gray,
        "cmap": cmap,
    }


def _bandpass(sig, fs, low, high, order=3):
    nyq = 0.5 * fs
    b, a = butter(order, [low / nyq, high / nyq], btype="band")
    return filtfilt(b, a, sig)


def _panel_label(fig, x, y, text):
    fig.text(
        x, y, text,
        fontsize=14.5, fontweight="bold", color="#111111",
        ha="left", va="top",
    )


def _clean_spines(ax, keep=("left", "bottom")):
    for name in ("top", "right", "left", "bottom"):
        ax.spines[name].set_visible(name in keep)
        if name in keep:
            ax.spines[name].set_linewidth(0.85)
            ax.spines[name].set_color("#222222")


def _draw_scalebar(ax, x0, y0, dx=0.0, dy=0.0, label="", color="#1A1A1A",
                   lw=1.6, fontsize=8.0, side="left", pad=0.018):
    if dy != 0.0:
        ax.plot([x0, x0], [y0, y0 + dy], color=color, lw=lw, solid_capstyle="butt", clip_on=False)
        tx = x0 - pad if side == "left" else x0 + pad
        ha = "right" if side == "left" else "left"
        ax.text(tx, y0 + 0.5 * dy, label, color="#111111", fontsize=fontsize,
                ha=ha, va="center", rotation=90, clip_on=False)
    if dx != 0.0:
        ax.plot([x0, x0 + dx], [y0, y0], color=color, lw=lw, solid_capstyle="butt", clip_on=False)
        ax.text(x0 + 0.5 * dx, y0 - pad, label, color="#111111", fontsize=fontsize,
                ha="center", va="top", clip_on=False)


def _make_slow_burst_signals(rng, dur=4.4, fs=1000, n_cycles=4):
    t = np.linspace(0, dur, int(dur * fs))
    # 4 plateau-like slow delta oscillations
    centers = np.linspace(0.58, dur - 0.58, n_cycles)
    widths = [0.22, 0.24, 0.21, 0.22][:n_cycles]
    env = np.zeros_like(t)
    for i, (c, w) in enumerate(zip(centers, widths)):
        plateau = 0.5 * (np.tanh((t - (c - w)) / 0.032) - np.tanh((t - (c + w)) / 0.032))
        jitter = 0.14 * np.sin(2 * np.pi * 6.5 * t + i * 1.3) * plateau
        env += plateau * (0.95 + 0.06 * np.cos(i * 1.9)) + jitter
    raw = env * 1.85 + rng.normal(0, 0.105, len(t))
    # Add slightly jagged fast fluctuations on plateau & baseline
    raw += 0.16 * env * rng.normal(0, 1.0, len(t))

    # Nested low-gamma (30-60 Hz) bursts near plateau centers with realistic continuous baseline
    lg_env = np.zeros_like(t)
    for c in centers:
        lg_env += 0.95 * np.exp(-0.5 * ((t - (c + 0.02)) / 0.105) ** 2)
    lg_raw = rng.normal(0, 0.28, len(t)) + lg_env * (
        0.52 * np.sin(2 * np.pi * 42 * t)
        + 0.36 * np.sin(2 * np.pi * 51 * t + 0.8)
        + 0.28 * rng.normal(0, 1.0, len(t))
    )
    low_g = _bandpass(lg_raw, fs, 30, 60)
    low_g = 0.26 * low_g / (np.std(low_g) + 1e-9) * (0.62 + 0.45 * env + 0.55 * lg_env)
    low_g = np.clip(low_g, -0.92, 0.92)

    # Nested high-gamma (70-110 Hz) bursts slightly earlier than low-gamma with continuous texture
    hg_env = np.zeros_like(t)
    for c in centers:
        hg_env += 0.90 * np.exp(-0.5 * ((t - (c - 0.05)) / 0.085) ** 2)
    hg_raw = rng.normal(0, 0.32, len(t)) + hg_env * (
        0.48 * np.sin(2 * np.pi * 88 * t + 0.4)
        + 0.36 * np.sin(2 * np.pi * 97 * t + 1.1)
        + 0.28 * rng.normal(0, 1.0, len(t))
    )
    high_g = _bandpass(hg_raw, fs, 70, 110)
    high_g = 0.25 * high_g / (np.std(high_g) + 1e-9) * (0.68 + 0.38 * env + 0.48 * hg_env)
    high_g = np.clip(high_g, -0.92, 0.92)

    return t, raw, low_g, high_g, centers


def main():
    rng = np.random.default_rng(761)
    C = _resolve_colors_and_cmap()
    cmap = C["cmap"]

    # Match reference AR = 3333 / 3007 = 1.1084
    fig = plt.figure(figsize=(15.5, 13.98), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=0.5, color="#FFFFFF", alpha=0.004)
    fig.text(0.998, 0.998, ".", fontsize=0.5, color="#FFFFFF", alpha=0.004)

    # =========================================================================
    # Panel A: Slow oscillation waveform + low/high gamma filtered (PV-INs)
    # =========================================================================
    _panel_label(fig, 0.008, 0.985, "A")
    fig.text(0.036, 0.963, "—", color=C["main"], fontsize=13, fontweight="bold", va="center")
    fig.text(0.056, 0.963, "主信号", color="#1A1A1A", fontsize=11.0, va="center")

    t_a, raw_a, lg_a, hg_a, centers_a = _make_slow_burst_signals(rng, dur=4.4, fs=1000, n_cycles=4)

    ax_a1 = fig.add_axes([0.036, 0.878, 0.372, 0.072])
    ax_a2 = fig.add_axes([0.036, 0.822, 0.372, 0.044])
    ax_a3 = fig.add_axes([0.036, 0.770, 0.372, 0.044])

    for ax in (ax_a1, ax_a2, ax_a3):
        ax.set_axis_off()
        ax.set_xlim(-0.08, 4.45)

    ax_a1.plot(t_a, raw_a, color=C["main"], lw=0.72)
    ax_a1.set_ylim(-0.35, 2.75)
    ax_a1.text(0.02, 2.38, "原始波形", fontsize=9.2, style="italic", color="#1A1A1A", va="bottom")
    _draw_scalebar(ax_a1, -0.05, 0.25, dy=1.75, label="-2%", lw=1.6, fontsize=8.0, pad=0.06)

    ax_a2.plot(t_a, lg_a, color=C["main"], lw=0.52)
    ax_a2.set_ylim(-0.98, 1.25)
    ax_a2.text(0.02, 0.90, r"低$\gamma$滤波 (30–60 Hz)", fontsize=9.2, style="italic",
               color="#1A1A1A", va="bottom")
    _draw_scalebar(ax_a2, -0.05, -0.45, dy=0.90, label="-0.2%", lw=1.6, fontsize=8.0, pad=0.06)

    ax_a3.plot(t_a, hg_a, color=C["main"], lw=0.52)
    ax_a3.set_ylim(-0.98, 1.25)
    ax_a3.text(0.02, 0.90, r"高$\gamma$滤波 (70–110 Hz)", fontsize=9.2, style="italic",
               color="#1A1A1A", va="bottom")
    _draw_scalebar(ax_a3, -0.05, -0.45, dy=0.90, label="-0.2%", lw=1.6, fontsize=8.0, pad=0.06)
    _draw_scalebar(ax_a3, 0.04, -0.96, dx=0.50, label="0.5 s", lw=1.6, fontsize=8.5, pad=0.14)

    # =========================================================================
    # Panel B: Two zoomed-in single cycles side by side
    # =========================================================================
    _panel_label(fig, 0.422, 0.985, "B")
    t_b1, raw_b1, lg_b1, hg_b1, c_b1 = _make_slow_burst_signals(rng, dur=1.28, fs=1000, n_cycles=1)
    t_b2, raw_b2, lg_b2, hg_b2, c_b2 = _make_slow_burst_signals(rng, dur=1.28, fs=1000, n_cycles=1)
    # Stronger central bursts for clarity under asterisks
    lg_b1 *= 1.0 + 0.5 * np.exp(-0.5 * ((t_b1 - c_b1[0] - 0.03) / 0.06) ** 2)
    lg_b2 *= 1.0 + 0.5 * np.exp(-0.5 * ((t_b2 - c_b2[0] - 0.02) / 0.06) ** 2)
    hg_b1 *= 1.0 + 0.6 * np.exp(-0.5 * ((t_b1 - c_b1[0] + 0.08) / 0.05) ** 2)
    hg_b2 *= 1.0 + 0.6 * np.exp(-0.5 * ((t_b2 - c_b2[0] + 0.08) / 0.05) ** 2)

    for col_idx, (xleft, tb, rb, lgb, hgb, cb) in enumerate([
        (0.450, t_b1, raw_b1, lg_b1, hg_b1, c_b1[0]),
        (0.588, t_b2, raw_b2, lg_b2, hg_b2, c_b2[0]),
    ]):
        ax1 = fig.add_axes([xleft, 0.878, 0.128, 0.072])
        ax2 = fig.add_axes([xleft, 0.822, 0.128, 0.044])
        ax3 = fig.add_axes([xleft, 0.770, 0.128, 0.044])
        for ax in (ax1, ax2, ax3):
            ax.set_axis_off()
            ax.set_xlim(-0.04, 1.30)

        ax1.plot(tb, rb, color=C["main"], lw=0.80)
        ax1.set_ylim(-0.35, 2.55)
        if col_idx == 0:
            _draw_scalebar(ax1, -0.02, 0.30, dy=1.40, label="-1%", lw=1.6, fontsize=8.0, pad=0.05)

        ax2.plot(tb, lgb, color=C["main"], lw=0.60)
        ax2.set_ylim(-1.10, 1.15)
        ax2.text(cb + 0.03, 0.88, "*", fontsize=12.5, fontweight="bold", ha="center", va="bottom")
        if col_idx == 0:
            _draw_scalebar(ax2, -0.02, -0.45, dy=0.90, label="-0.2%", lw=1.6, fontsize=8.0, pad=0.05)

        ax3.plot(tb, hgb, color=C["main"], lw=0.60)
        ax3.set_ylim(-1.10, 1.15)
        ax3.text(cb - 0.08, 0.88, "*", fontsize=12.5, fontweight="bold", ha="center", va="bottom")
        if col_idx == 0:
            _draw_scalebar(ax3, -0.02, -0.45, dy=0.90, label="-0.2%", lw=1.6, fontsize=8.0, pad=0.05)
            _draw_scalebar(ax3, 0.02, -1.12, dx=0.50, label="0.5 s", lw=1.6, fontsize=8.5, pad=0.16)

    # =========================================================================
    # Panel C: Phase-frequency wavelet spectrogram (log y, 5-150 Hz)
    # =========================================================================
    _panel_label(fig, 0.735, 0.985, "C")
    ax_c = fig.add_axes([0.778, 0.775, 0.145, 0.172])
    ph_c = np.linspace(0, 720, 260)
    f_c = np.geomspace(5, 160, 110)
    PH, FF = np.meshgrid(ph_c, f_c)
    rad = np.deg2rad(PH - 180.0)
    logf = np.log10(FF)

    # Strong low-freq delta band peaking at 180 & 540 deg, luminous cyan-teal upper half,
    # deep blue valleys at 0/360/720 between 8 and 32 Hz, vertical yellow plumes at 180/540
    base_c = (
        4.6 * np.exp(-((logf - np.log10(6.2)) / 0.22) ** 2) * (0.82 + 0.30 * np.cos(rad))
        + 1.6 * np.exp(-((logf - np.log10(12.5)) / 0.20) ** 2) * (0.45 + 0.55 * np.cos(rad))
        + 2.4 * np.exp(-((logf - np.log10(42.0)) / 0.42) ** 2) * (0.62 + 0.38 * np.cos(rad - 0.12))
        + 2.3 * np.exp(-((logf - np.log10(88.0)) / 0.35) ** 2) * (0.68 + 0.32 * np.cos(rad + 0.18))
        + 3.05
    )
    # Deep blue troughs around 20 and 380 deg between 10 and 40 Hz
    trough = 2.05 * np.exp(-((logf - np.log10(20.0)) / 0.28) ** 2) * (0.5 - 0.5 * np.cos(rad))
    ripples_c = gaussian_filter(rng.normal(0, 0.58, base_c.shape), sigma=(0.8, 1.0))
    fine_vert = 0.42 * np.sin(PH * 0.28 + 0.9 * rng.normal(0, 0.5, base_c.shape)) * np.exp(-((logf - 1.60) / 0.55) ** 2)
    Z_c = np.clip(base_c - trough + ripples_c + fine_vert, 2.0, 7.0)

    im_c = ax_c.pcolormesh(ph_c, f_c, Z_c, cmap=cmap, vmin=2.0, vmax=7.0, shading="auto", rasterized=True)
    ax_c.set_yscale("log")
    ax_c.set_yticks([5, 10, 20, 50, 100])
    ax_c.set_yticklabels(["5", "10", "20", "50", "100"], fontsize=9.0)
    ax_c.yaxis.set_minor_formatter(plt.NullFormatter())
    ax_c.set_xticks([0, 200, 400, 600])
    ax_c.set_xticklabels(["0", "200", "400", "600"], fontsize=9.0)
    ax_c.set_xlim(0, 720)
    ax_c.set_ylim(5, 160)
    ax_c.set_xlabel(r"低频$\delta$相位 (度)", fontsize=10.2)
    ax_c.set_ylabel("频率 (Hz)", fontsize=10.2)
    ax_c.set_title("主信号", fontsize=11.0, loc="left", pad=5)

    cax_c = fig.add_axes([0.930, 0.775, 0.011, 0.172])
    cb_c = fig.colorbar(im_c, cax=cax_c)
    cb_c.set_ticks([2, 3, 4, 5, 6, 7])
    cb_c.ax.tick_params(labelsize=8.8)
    cb_c.set_label("信号幅度 (%)", fontsize=9.8, labelpad=6)
    fig.text(0.927, 0.952, r"$\times 10^{-2}$", fontsize=8.5, ha="left", va="bottom")

    # =========================================================================
    # Panel D: Dual-y-axis delta & gamma phase modulation
    # =========================================================================
    _panel_label(fig, 0.008, 0.752, "D")
    ax_d = fig.add_axes([0.056, 0.542, 0.215, 0.154])
    ax_d2 = ax_d.twinx()

    ph_d = np.linspace(0, 720, 240)
    rad_d = np.deg2rad(ph_d - 180.0)

    delta_m = 0.76 * np.cos(rad_d) + 0.04
    delta_s = 0.075 + 0.015 * np.abs(np.sin(rad_d))

    lg_m = 0.0045 + 0.0115 * (np.cos(rad_d - 0.18) ** 3 * 0.45 + np.cos(rad_d - 0.18) * 0.55)
    lg_m = 0.0042 + 0.0122 * np.cos(rad_d - 0.22) - 0.0012 * np.cos(2 * rad_d)
    lg_s = 0.0020 + 0.0005 * np.sin(rad_d * 2) ** 2

    hg_m = 0.0018 + 0.0058 * np.cos(rad_d + 0.48) + 0.0015 * np.sin(3 * rad_d)
    hg_s = 0.0017 + 0.0004 * np.cos(rad_d) ** 2

    l1, = ax_d.plot(ph_d, delta_m, color=C["black"], lw=2.0, label=r"$\delta$波 (0.5–1.5 Hz)")
    ax_d.fill_between(ph_d, delta_m - delta_s, delta_m + delta_s, color=C["black"], alpha=0.22, lw=0)

    l2, = ax_d2.plot(ph_d, lg_m, color=C["olive"], lw=2.0, label=r"低$\gamma$ (30–60 Hz)")
    ax_d2.fill_between(ph_d, lg_m - lg_s, lg_m + lg_s, color=C["olive"], alpha=0.35, lw=0)

    l3, = ax_d2.plot(ph_d, hg_m, color=C["olive"], lw=1.7, ls="--", label=r"高$\gamma$ (70–110 Hz)")
    ax_d2.fill_between(ph_d, hg_m - hg_s, hg_m + hg_s, color=C["olive"], alpha=0.28, lw=0)

    # Vertical dashed arrows marking high-gamma & low-gamma peaks in 2nd cycle
    idx_hg = np.argmax(hg_m[ph_d > 380]) + np.searchsorted(ph_d, 380)
    idx_lg = np.argmax(lg_m[ph_d > 380]) + np.searchsorted(ph_d, 380)
    for idx_pk in (idx_hg, idx_lg):
        arr = FancyArrowPatch(
            (ph_d[idx_pk], hg_m[idx_pk] if idx_pk == idx_hg else lg_m[idx_pk]),
            (ph_d[idx_pk], -0.010),
            arrowstyle="-|>", mutation_scale=9, lw=0.95, ls="--", color=C["black"],
        )
        ax_d2.add_patch(arr)

    ax_d.set_xlim(0, 720)
    ax_d.set_ylim(-1.0, 1.05)
    ax_d.set_xticks([0, 200, 400, 600])
    ax_d.set_yticks([-1, -0.5, 0, 0.5, 1])
    ax_d.set_yticklabels(["-1", "-0.5", "0", "0.5", "1"], fontsize=9.0)
    ax_d.tick_params(axis="x", labelsize=9.0)
    ax_d.set_xlabel(r"低频$\delta$相位 (度)", fontsize=10.2)
    ax_d.set_ylabel("相对幅值 (%)", fontsize=10.2)
    ax_d.spines["top"].set_visible(False)

    ax_d2.set_ylim(-0.010, 0.022)
    ax_d2.set_yticks([-0.01, 0, 0.01, 0.02])
    ax_d2.set_yticklabels(["-0.01", "0", "0.01", "0.02"], fontsize=8.8, color=C["olive"])
    ax_d2.set_ylabel(r"$\gamma$相对幅度 (%)", fontsize=9.8, color=C["olive"], labelpad=6)
    ax_d2.spines["top"].set_visible(False)
    ax_d2.spines["right"].set_color(C["olive"])

    ax_d.legend(
        handles=[l1, l2, l3], loc="lower left", bbox_to_anchor=(0.04, 1.005),
        frameon=False, fontsize=8.6, handlelength=1.8, labelspacing=0.18,
    )

    # =========================================================================
    # Panel E: Dual-channel raw + low/high-gamma filtered traces
    # =========================================================================
    _panel_label(fig, 0.340, 0.752, "E")
    fig.text(0.395, 0.735, "—", color=C["main"], fontsize=13, fontweight="bold", va="center")
    fig.text(0.415, 0.735, "主信号", color="#1A1A1A", fontsize=10.5, va="center")
    fig.text(0.478, 0.735, "—", color=C["black"], fontsize=13, fontweight="bold", va="center")
    fig.text(0.498, 0.735, "参考场", color="#1A1A1A", fontsize=10.5, va="center")

    t_e, raw_e, lg_e, hg_e, c_e = _make_slow_burst_signals(rng, dur=4.3, fs=1000, n_cycles=4)
    burst_e = np.zeros_like(t_e)
    for c in c_e:
        burst_e += np.exp(-0.5 * ((t_e - c) / 0.14) ** 2)
    lfp_raw = rng.normal(0, 0.08, len(t_e)) + burst_e * (
        0.55 * np.sin(2 * np.pi * 24 * t_e)
        + 0.42 * np.sin(2 * np.pi * 45 * t_e + 0.5)
        + 0.35 * rng.normal(0, 0.85, len(t_e))
    )
    lfp_lg = _bandpass(lfp_raw, 1000, 30, 60) * 1.65
    lfp_hg = _bandpass(lfp_raw, 1000, 70, 110) * 2.1

    ax_e1 = fig.add_axes([0.382, 0.658, 0.258, 0.062])
    ax_e2 = fig.add_axes([0.382, 0.594, 0.258, 0.056])
    ax_e3 = fig.add_axes([0.382, 0.530, 0.258, 0.056])
    for ax in (ax_e1, ax_e2, ax_e3):
        ax.set_axis_off()
        ax.set_xlim(-0.14, 4.35)

    ax_e1.plot(t_e, lfp_raw * 0.75 + 0.12, color=C["black"], lw=0.45)
    ax_e1.plot(t_e, raw_e * 0.58 + 0.48, color=C["main"], lw=0.65)
    ax_e1.set_ylim(-0.95, 2.38)
    ax_e1.text(3.65, 1.88, "原始波形", fontsize=8.8, style="italic", color="#1A1A1A")
    _draw_scalebar(ax_e1, -0.05, -0.68, dy=1.02, label=r"500 $\mu$V", lw=1.5, fontsize=7.4, pad=0.07)
    _draw_scalebar(ax_e1, -0.05, 0.85, dy=0.82, label="-1%", lw=1.5, fontsize=7.4, pad=0.07)

    ax_e2.plot(t_e, lfp_lg * 0.75 - 0.65, color=C["black"], lw=0.45)
    ax_e2.plot(t_e, lg_e * 0.62 + 0.62, color=C["main"], lw=0.45)
    ax_e2.set_ylim(-1.45, 2.02)
    ax_e2.text(2.40, 1.46, r"低$\gamma$滤波 (30–60 Hz)", fontsize=8.8, style="italic", color="#1A1A1A")
    _draw_scalebar(ax_e2, -0.05, -1.20, dy=0.92, label=r"200 $\mu$V", lw=1.5, fontsize=7.4, pad=0.07)
    _draw_scalebar(ax_e2, -0.05, 0.30, dy=0.82, label="-0.4%", lw=1.5, fontsize=7.4, pad=0.07)

    ax_e3.plot(t_e, lfp_hg * 0.75 - 0.65, color=C["black"], lw=0.45)
    ax_e3.plot(t_e, hg_e * 0.62 + 0.62, color=C["main"], lw=0.45)
    ax_e3.set_ylim(-1.45, 2.02)
    ax_e3.text(2.36, 1.46, r"高$\gamma$滤波 (70–110 Hz)", fontsize=8.8, style="italic", color="#1A1A1A")
    _draw_scalebar(ax_e3, -0.05, -1.20, dy=0.92, label=r"100 $\mu$V", lw=1.5, fontsize=7.4, pad=0.07)
    _draw_scalebar(ax_e3, -0.05, 0.30, dy=0.82, label="-0.4%", lw=1.5, fontsize=7.4, pad=0.07)
    _draw_scalebar(ax_e3, 0.05, -1.52, dx=0.50, label="0.5 s", lw=1.6, fontsize=8.4, pad=0.20)

    # =========================================================================
    # Panel F: LFP Coherence (two subplots: 0-60 Hz and 20-200 Hz)
    # =========================================================================
    _panel_label(fig, 0.665, 0.752, "F")
    ax_f1 = fig.add_axes([0.706, 0.545, 0.125, 0.178])
    ax_f2 = fig.add_axes([0.858, 0.545, 0.122, 0.178])

    fr1 = np.linspace(0.5, 60, 140)
    coh_main1 = (
        0.72 * np.exp(-0.5 * ((fr1 - 4.2) / 1.45) ** 2)
        + 0.36 * np.exp(-0.5 * ((fr1 - 10.2) / 2.2) ** 2)
        + 0.08 * np.exp(-fr1 / 22.0)
        + 0.015 * np.abs(np.sin(fr1 * 1.1))
        + rng.normal(0, 0.008, len(fr1))
    )
    coh_main1 = np.clip(coh_main1, 0.005, 0.76)
    coh_shuf1 = np.clip(0.014 + rng.normal(0, 0.004, len(fr1)), 0.002, 0.03)
    coh_ref1 = np.clip(0.068 * np.exp(-0.5 * ((fr1 - 3.2) / 1.8) ** 2) + 0.013 + rng.normal(0, 0.005, len(fr1)), 0.002, 0.095)

    ax_f1.plot(fr1, coh_main1, color=C["main"], lw=1.7, label="主信号")
    ax_f1.fill_between(fr1, coh_main1 - 0.025, coh_main1 + 0.025, color=C["main"], alpha=0.22, lw=0)
    ax_f1.plot(fr1, coh_shuf1, color=C["teal"], lw=1.5, label="随机置乱")
    ax_f1.plot(fr1, coh_ref1, color=C["red"], lw=1.5, label="基线参考")
    # Significance bars near top
    for x0, x1 in [(0.5, 48.0), (50.2, 52.8), (54.5, 55.8), (57.2, 59.5)]:
        ax_f1.plot([x0, x1], [0.785, 0.785], color=C["gray"], lw=3.8, solid_capstyle="butt")

    ax_f1.set_xlim(0, 60)
    ax_f1.set_ylim(0, 0.80)
    ax_f1.set_xticks([0, 20, 40, 60])
    ax_f1.set_yticks([0, 0.2, 0.4, 0.6, 0.8])
    ax_f1.tick_params(labelsize=8.8)
    ax_f1.set_xlabel("频率 (Hz)", fontsize=10.0)
    ax_f1.set_ylabel("相干系数", fontsize=10.2)
    ax_f1.legend(loc="upper right", bbox_to_anchor=(0.98, 0.90), frameon=False, fontsize=8.8, handlelength=1.1)
    _clean_spines(ax_f1, ("left", "bottom", "top", "right"))

    fr2 = np.linspace(20, 200, 160)
    coh_main2 = (
        0.068 * np.exp(-(fr2 - 20) / 18.0)
        + 0.036 * np.exp(-0.5 * ((fr2 - 114) / 13.5) ** 2)
        + 0.015 * np.exp(-0.5 * ((fr2 - 152) / 13.0) ** 2)
        + 0.011
        + gaussian_filter(rng.normal(0, 0.0038, len(fr2)), sigma=0.75)
    )
    coh_main2 = np.clip(coh_main2, 0.008, 0.085)
    coh_shuf2 = np.clip(0.013 + 0.005 * np.exp(-0.5 * ((fr2 - 102) / 16.0) ** 2) + gaussian_filter(rng.normal(0, 0.0032, len(fr2)), sigma=0.8), 0.005, 0.03)
    coh_ref2 = np.clip(0.011 + 0.0035 * np.sin(fr2 * 0.19) + gaussian_filter(rng.normal(0, 0.0028, len(fr2)), sigma=0.8), 0.005, 0.025)

    ax_f2.plot(fr2, coh_main2, color=C["main"], lw=1.7)
    ax_f2.fill_between(fr2, coh_main2 - 0.0055, coh_main2 + 0.0055, color=C["main"], alpha=0.22, lw=0)
    ax_f2.plot(fr2, coh_shuf2, color=C["teal"], lw=1.4)
    ax_f2.fill_between(fr2, coh_shuf2 - 0.0025, coh_shuf2 + 0.0025, color=C["teal"], alpha=0.22, lw=0)
    ax_f2.plot(fr2, coh_ref2, color=C["red"], lw=1.4)
    ax_f2.fill_between(fr2, coh_ref2 - 0.0022, coh_ref2 + 0.0022, color=C["red"], alpha=0.20, lw=0)
    for x0, x1 in [(20, 172), (176, 184), (189, 198)]:
        ax_f2.plot([x0, x1], [0.0785, 0.0785], color=C["gray"], lw=3.8, solid_capstyle="butt")

    ax_f2.set_xlim(20, 200)
    ax_f2.set_ylim(0, 0.080)
    ax_f2.set_xticks([20, 100, 200])
    ax_f2.set_yticks([0, 0.02, 0.04, 0.06, 0.08])
    ax_f2.set_yticklabels(["0", "2", "4", "6", "8"], fontsize=8.8)
    ax_f2.tick_params(axis="x", labelsize=8.8)
    ax_f2.set_xlabel("频率 (Hz)", fontsize=10.0)
    ax_f2.text(0.01, 1.02, r"$\times 10^{-2}$", transform=ax_f2.transAxes, fontsize=8.5)
    _clean_spines(ax_f2, ("left", "bottom", "top", "right"))

    # =========================================================================
    # Panel G: LFP Theta Phase-Frequency Spectrogram (25-150 Hz)
    # =========================================================================
    _panel_label(fig, 0.008, 0.502, "G")
    ax_g = fig.add_axes([0.048, 0.295, 0.165, 0.180])
    ph_gh = np.linspace(0, 720, 180)
    f_gh = np.linspace(25, 150, 90)
    PGH, FGH = np.meshgrid(ph_gh, f_gh)
    rgh = np.deg2rad(PGH - 210.0)

    Z_g = (
        30.5 * np.exp(-((FGH - 27.0) / 14.5) ** 2) * (0.94 + 0.08 * np.cos(rgh))
        + 19.5 * np.exp(-((FGH - 62.0) / 21.0) ** 2) * (0.86 + 0.16 * np.cos(rgh - 0.25))
        + 6.5 * np.exp(-((FGH - 92.0) / 24.0) ** 2) * (0.86 + 0.14 * np.cos(rgh))
        + 18.2
        + gaussian_filter(rng.normal(0, 1.35, PGH.shape), sigma=(1.1, 1.8))
    )
    Z_g = np.clip(Z_g, 10.0, 50.0)

    im_g = ax_g.pcolormesh(ph_gh, f_gh, Z_g, cmap=cmap, vmin=10.0, vmax=50.0, shading="auto", rasterized=True)
    ax_g.set_xticks([0, 200, 400, 600])
    ax_g.set_yticks([25, 50, 100, 150])
    ax_g.tick_params(labelsize=8.8)
    ax_g.set_xlabel(r"中频$\theta$相位 (度)", fontsize=10.0)
    ax_g.set_ylabel("频率 (Hz)", fontsize=10.2)
    ax_g.set_title("参考场", fontsize=11.0, loc="right", pad=5)

    cax_g = fig.add_axes([0.220, 0.295, 0.011, 0.180])
    cb_g = fig.colorbar(im_g, cax=cax_g)
    cb_g.set_ticks([10, 20, 30, 40, 50])
    cb_g.ax.tick_params(labelsize=8.6)
    cb_g.set_label(r"信号幅度 ($\mu$V)", fontsize=9.8, labelpad=6)

    # =========================================================================
    # Panel H: Main-signal Theta Phase-Frequency Spectrogram (25-150 Hz)
    # =========================================================================
    _panel_label(fig, 0.285, 0.502, "H")
    ax_h = fig.add_axes([0.326, 0.295, 0.165, 0.180])

    Z_h = (
        5.30
        + 1.12 * np.exp(-((FGH - 27.0) / 14.5) ** 2) * (0.68 + 0.36 * np.cos(rgh - 0.15))
        + 0.72 * np.exp(-((FGH - 58.0) / 21.0) ** 2) * (0.68 + 0.36 * np.cos(rgh - 0.22))
        + 0.28 * np.exp(-((FGH - 92.0) / 22.0) ** 2) * (0.66 + 0.34 * np.cos(rgh))
        + gaussian_filter(rng.normal(0, 0.065, PGH.shape), sigma=(1.1, 1.8))
    )
    Z_h = np.clip(Z_h, 5.0, 6.5)

    im_h = ax_h.pcolormesh(ph_gh, f_gh, Z_h, cmap=cmap, vmin=5.0, vmax=6.5, shading="auto", rasterized=True)
    ax_h.set_xticks([0, 200, 400, 600])
    ax_h.set_yticks([25, 50, 100, 150])
    ax_h.tick_params(labelsize=8.8)
    ax_h.set_xlabel(r"中频$\theta$相位 (度)", fontsize=10.0)
    ax_h.set_ylabel("频率 (Hz)", fontsize=10.2)
    ax_h.set_title("主信号", fontsize=11.0, loc="right", pad=5)

    cax_h = fig.add_axes([0.498, 0.295, 0.011, 0.180])
    cb_h = fig.colorbar(im_h, cax=cax_h)
    cb_h.set_ticks([5.0, 5.5, 6.0, 6.5])
    cb_h.ax.tick_params(labelsize=8.6)
    cb_h.set_label("信号幅度 (%)", fontsize=9.8, labelpad=6)
    fig.text(0.494, 0.480, r"$\times 10^{-2}$", fontsize=8.5, ha="left", va="bottom")

    # =========================================================================
    # Panel I: Reference field Theta amplitude + Gamma magnitude
    # =========================================================================
    _panel_label(fig, 0.552, 0.502, "I")
    ax_i = fig.add_axes([0.598, 0.295, 0.118, 0.180])
    ax_i2 = ax_i.twinx()

    ph_i = np.linspace(0, 720, 200)
    th_i = 84.0 * np.cos(np.deg2rad(ph_i - 180.0))
    th_i_s = 5.5 * np.ones_like(ph_i)
    ga_i = 1.75 + 1.35 * np.cos(np.deg2rad(ph_i - 235.0))
    ga_i_s = 0.58 * np.ones_like(ph_i)

    ax_i.plot(ph_i, th_i, color=C["black"], lw=2.0)
    ax_i.fill_between(ph_i, th_i - th_i_s, th_i + th_i_s, color=C["black"], alpha=0.22, lw=0)
    ax_i2.plot(ph_i, ga_i, color=C["olive"], lw=2.0)
    ax_i2.fill_between(ph_i, ga_i - ga_i_s, ga_i + ga_i_s, color=C["olive"], alpha=0.38, lw=0)

    ax_i.set_xlim(0, 720)
    ax_i.set_ylim(-100, 108)
    ax_i.set_xticks([0, 200, 400, 600])
    ax_i.set_yticks([-100, -50, 0, 50, 100])
    ax_i.tick_params(labelsize=8.8)
    ax_i.set_xlabel(r"中频$\theta$相位 (度)", fontsize=10.0)
    ax_i.set_ylabel(r"$\theta$幅值 ($\mu$V)", fontsize=10.0)
    ax_i.set_title("参考场", fontsize=11.0, loc="right", pad=5)
    ax_i.spines["top"].set_visible(False)

    ax_i2.set_ylim(0, 4.3)
    ax_i2.set_yticks([0, 1, 2, 3, 4])
    ax_i2.tick_params(axis="y", labelsize=8.8, colors=C["olive"])
    ax_i2.set_ylabel(r"$\gamma$相对幅度 (40–70 Hz, $\mu$V)", fontsize=9.2, color=C["olive"], labelpad=6)
    ax_i2.spines["top"].set_visible(False)
    ax_i2.spines["right"].set_color(C["olive"])

    # =========================================================================
    # Panel J: Main signal Theta amplitude + Gamma magnitude (+ reference)
    # =========================================================================
    _panel_label(fig, 0.768, 0.502, "J")
    ax_j = fig.add_axes([0.812, 0.295, 0.118, 0.180])
    ax_j2 = ax_j.twinx()

    th_j = 0.0015 + 0.0145 * np.cos(np.deg2rad(ph_i - 5.0))
    th_j_s = 0.0028 * np.ones_like(ph_i)
    th_jr = 0.0008 * np.cos(np.deg2rad(ph_i - 180.0))
    ga_j = 1.65 + 1.85 * np.cos(np.deg2rad(ph_i - 355.0))
    ga_j_s = 0.62 * np.ones_like(ph_i)

    lj1, = ax_j.plot(ph_i, th_j, color=C["black"], lw=2.0, label="主信号")
    ax_j.fill_between(ph_i, th_j - th_j_s, th_j + th_j_s, color=C["black"], alpha=0.22, lw=0)
    lj2, = ax_j.plot(ph_i, th_jr, color=C["black"], lw=1.6, ls="--", label="基线参考")
    ax_j2.plot(ph_i, ga_j, color=C["olive"], lw=2.0)
    ax_j2.fill_between(ph_i, ga_j - ga_j_s, ga_j + ga_j_s, color=C["olive"], alpha=0.38, lw=0)
    ax_j2.plot(ph_i, np.zeros_like(ph_i), color=C["olive"], lw=1.5, ls="--")

    ax_j.set_xlim(0, 720)
    ax_j.set_ylim(-0.020, 0.021)
    ax_j.set_xticks([0, 200, 400, 600])
    ax_j.set_yticks([-0.02, -0.01, 0, 0.01, 0.02])
    ax_j.set_yticklabels(["-2", "-1", "0", "1", "2"], fontsize=8.8)
    ax_j.tick_params(axis="x", labelsize=8.8)
    ax_j.set_xlabel(r"中频$\theta$相位 (度)", fontsize=10.0)
    ax_j.set_ylabel(r"$\theta$幅值 (%)", fontsize=10.0)
    ax_j.text(0.01, 1.02, r"$\times 10^{-2}$", transform=ax_j.transAxes, fontsize=8.3)
    ax_j.spines["top"].set_visible(False)

    ax_j2.set_ylim(-0.5, 4.4)
    ax_j2.set_yticks([0, 1, 2, 3, 4])
    ax_j2.tick_params(axis="y", labelsize=8.8, colors=C["olive"])
    ax_j2.set_ylabel(r"$\gamma$相对幅度 (40–70 Hz, %)", fontsize=9.2, color=C["olive"], labelpad=6)
    ax_j2.text(0.99, 1.02, r"$\times 10^{-3}$", transform=ax_j2.transAxes, fontsize=8.3,
               ha="right", color=C["olive"])
    ax_j2.spines["top"].set_visible(False)
    ax_j2.spines["right"].set_color(C["olive"])

    ax_j.legend(
        handles=[lj1, lj2], loc="lower center", bbox_to_anchor=(0.55, 1.04),
        ncol=2, frameon=False, fontsize=8.8, handlelength=1.4, columnspacing=0.9,
    )

    # =========================================================================
    # Panel K: Long transition / burst discharge traces
    # =========================================================================
    _panel_label(fig, 0.008, 0.240, "K")
    fig.text(0.042, 0.222, "—", color=C["black"], fontsize=13, fontweight="bold", va="center")
    fig.text(0.062, 0.222, "参考场", color="#1A1A1A", fontsize=10.5, va="center")
    fig.text(0.118, 0.222, "—", color=C["main"], fontsize=13, fontweight="bold", va="center")
    fig.text(0.138, 0.222, "主信号", color="#1A1A1A", fontsize=10.5, va="center")

    t_k = np.linspace(0, 6.2, 2600)
    lfp_k = rng.normal(0, 0.035, len(t_k))
    # Big initial negative spike at t = 1.15 s
    lfp_k -= 2.35 * np.exp(-0.5 * ((t_k - 1.15) / 0.025) ** 2)
    lfp_k += 0.65 * np.exp(-0.5 * ((t_k - 1.24) / 0.05) ** 2)
    # Dense burst train afterward (matching original packed seizure-like discharge)
    sp_base = np.arange(1.26, 6.18, 0.072)
    sp_times = sp_base + rng.uniform(-0.018, 0.018, len(sp_base))
    for idx, st in enumerate(sp_times):
        amp = rng.uniform(0.60, 1.65) * (0.90 if idx > 45 else 1.0)
        lfp_k -= amp * np.exp(-0.5 * ((t_k - st) / 0.010) ** 2)
        lfp_k += 0.38 * amp * np.exp(-0.5 * ((t_k - (st + 0.020)) / 0.016) ** 2)
    lfp_k += 0.10 * np.sin(2 * np.pi * 6.8 * t_k) * (t_k > 1.15)

    main_k = rng.normal(0, 0.08, len(t_k))
    main_k += 0.78 * np.exp(-0.5 * ((t_k - 1.20) / 0.09) ** 2)
    main_k -= 0.44 * (1.0 / (1.0 + np.exp(-(t_k - 1.42) / 0.10)))
    # Sustained high-amplitude oscillations during burst state
    active_k = 1.0 / (1.0 + np.exp(-(t_k - 1.32) / 0.08))
    main_k += active_k * (
        0.22 * np.sin(2 * np.pi * 8.2 * t_k + 0.4)
        + 0.16 * rng.normal(0, 1.0, len(t_k))
    )
    for st in sp_times:
        if rng.random() < 0.72:
            main_k += rng.uniform(0.14, 0.42) * np.exp(-0.5 * ((t_k - (st + 0.014)) / 0.015) ** 2)

    ax_k1 = fig.add_axes([0.042, 0.122, 0.365, 0.092])
    ax_k2 = fig.add_axes([0.042, 0.042, 0.365, 0.076])
    for ax in (ax_k1, ax_k2):
        ax.set_axis_off()
        ax.set_xlim(-0.16, 6.25)

    ax_k1.plot(t_k, lfp_k, color=C["black"], lw=0.58)
    ax_k1.set_ylim(-2.55, 1.05)
    _draw_scalebar(ax_k1, -0.06, -1.05, dy=1.95, label="2 mV", lw=1.6, fontsize=8.4, pad=0.09)

    ax_k2.plot(t_k, main_k, color=C["main"], lw=0.58)
    ax_k2.set_ylim(-1.15, 0.95)
    _draw_scalebar(ax_k2, -0.06, -0.55, dy=1.00, label="-0.5%", lw=1.6, fontsize=8.4, pad=0.09)
    _draw_scalebar(ax_k2, 0.05, -1.20, dx=1.0, label="1 s", lw=1.6, fontsize=8.8, pad=0.18)

    # =========================================================================
    # Panel L: Power Spectral Density (pre vs post)
    # =========================================================================
    _panel_label(fig, 0.425, 0.240, "L")
    ax_l = fig.add_axes([0.468, 0.052, 0.118, 0.172])

    f_l = np.linspace(2, 100, 140)
    psd_pre = (
        40.5 * np.exp(-f_l / 35.0)
        + 10.5 * np.exp(-0.5 * ((f_l - 16.0) / 8.5) ** 2)
        + 4.5
        + gaussian_filter(rng.normal(0, 0.5, len(f_l)), sigma=0.9)
    )
    psd_post = (
        34.8 + 11.8 * np.exp(-f_l / 9.5)
        - 0.078 * f_l
        + 1.9 * np.exp(-0.5 * ((f_l - 48.0) / 16.0) ** 2)
        + gaussian_filter(rng.normal(0, 0.55, len(f_l)), sigma=0.75)
    )
    # Smooth decline at high freq
    psd_pre[f_l > 26] -= 0.06 * (f_l[f_l > 26] - 26)
    psd_pre = np.clip(psd_pre, 8.0, 48.0)

    ax_l.plot(f_l, psd_pre, color=C["black"], lw=1.8, ls="--", label="干预前")
    ax_l.plot(f_l, psd_post, color=C["black"], lw=2.0, label="干预后")
    ax_l.set_xlim(2, 100)
    ax_l.set_ylim(5, 52)
    ax_l.set_xticks([20, 40, 60, 80, 100])
    ax_l.set_yticks([10, 20, 30, 40, 50])
    ax_l.tick_params(labelsize=8.8)
    ax_l.set_xlabel("频率 (Hz)", fontsize=10.0)
    ax_l.set_ylabel("功率谱密度 (dB/Hz)", fontsize=10.0)
    ax_l.legend(loc="upper right", frameon=False, fontsize=8.8, handlelength=1.6)
    _clean_spines(ax_l, ("left", "bottom", "top", "right"))

    # =========================================================================
    # Panel M: Cross-correlation vs time shift
    # =========================================================================
    _panel_label(fig, 0.605, 0.240, "M")
    ax_m = fig.add_axes([0.656, 0.052, 0.145, 0.172])

    ts = np.linspace(-1.0, 2.0, 220)
    xc_main = (
        0.245 * np.exp(-0.5 * ((ts - 0.025) / 0.058) ** 2)
        - 0.132 * np.exp(-0.5 * ((ts - 0.30) / 0.18) ** 2)
        + 0.028 * np.exp(-0.5 * ((ts - 1.38) / 0.32) ** 2)
        + gaussian_filter(rng.normal(0, 0.004, len(ts)), sigma=1.1)
    )
    xc_main_s = 0.011 + 0.005 * np.exp(-0.5 * ((ts - 0.025) / 0.08) ** 2)
    xc_ref = gaussian_filter(rng.normal(0, 0.007, len(ts)), sigma=1.8) + 0.005 * np.sin(ts * 4.0)
    xc_ref_s = 0.009 * np.ones_like(ts)

    ax_m.axvline(0.0, color=C["black"], lw=0.9, ls="--")
    # Legend matching reference: pre/post entries + main/reference entries
    lm1, = ax_m.plot([], [], color=C["black"], lw=1.6, ls="--", label="干预前")
    lm2, = ax_m.plot([], [], color=C["black"], lw=1.8, label="干预后")
    lm3, = ax_m.plot(ts, xc_main, color=C["main"], lw=1.8, label="主信号")
    ax_m.fill_between(ts, xc_main - xc_main_s, xc_main + xc_main_s, color=C["main"], alpha=0.28, lw=0)
    lm4, = ax_m.plot(ts, xc_ref, color=C["red"], lw=1.6, label="基线参考")
    ax_m.fill_between(ts, xc_ref - xc_ref_s, xc_ref + xc_ref_s, color=C["red"], alpha=0.25, lw=0)

    ax_m.set_xlim(-1.0, 2.0)
    ax_m.set_ylim(-0.20, 0.30)
    ax_m.set_xticks([-1, 0, 1, 2])
    ax_m.set_yticks([-0.2, -0.1, 0, 0.1, 0.2, 0.3])
    ax_m.set_yticklabels(["-0.2", "-0.1", "0", "0.1", "0.2", "0.3"], fontsize=8.8)
    ax_m.tick_params(axis="x", labelsize=8.8)
    ax_m.set_xlabel("时间延迟 (s)", fontsize=10.0)
    ax_m.set_ylabel("高频功率 (>50 Hz) 与\n低频幅值 (<10 Hz) 互相关", fontsize=9.2)
    ax_m.legend(handles=[lm1, lm2, lm3, lm4], loc="upper right", frameon=False,
                fontsize=8.2, handlelength=1.4, labelspacing=0.20)
    _clean_spines(ax_m, ("left", "bottom", "top", "right"))

    # =========================================================================
    # Panel N: Spike-triggered average waveform
    # =========================================================================
    _panel_label(fig, 0.822, 0.240, "N")
    ax_n = fig.add_axes([0.855, 0.052, 0.118, 0.172])

    tn = np.linspace(-100, 100, 240)
    lfp_sta = (
        1.15
        - 0.82 * np.exp(-0.5 * ((tn - 0.0) / 3.8) ** 2)
        + 0.12 * np.exp(-0.5 * ((tn + 10.0) / 7.5) ** 2)
        + 0.08 * np.exp(-0.5 * ((tn - 12.0) / 8.5) ** 2)
        - 0.05 * np.sin(tn * 0.08) * np.exp(-(tn / 75.0) ** 2)
    )
    main_sta = (
        0.04
        + 0.58 * np.exp(-0.5 * ((tn - 12.0) / 14.0) ** 2) * (1.0 / (1.0 + np.exp(-(tn + 3.0) / 3.0)))
        + 0.25 * np.exp(-0.5 * ((tn - 44.0) / 17.0) ** 2)
        + 0.10 * np.exp(-0.5 * ((tn - 76.0) / 12.0) ** 2)
        + gaussian_filter(rng.normal(0, 0.052, len(tn)), sigma=0.55)
    )
    shuf_sta = 0.03 + gaussian_filter(rng.normal(0, 0.042, len(tn)), sigma=0.5)
    ref_sta = 0.03 + gaussian_filter(rng.normal(0, 0.028, len(tn)), sigma=0.7)

    ax_n.axvline(0.0, color=C["black"], lw=0.85, ls="--")
    ax_n.plot(tn, lfp_sta, color=C["black"], lw=1.7)
    ax_n.plot(tn, main_sta, color=C["main"], lw=1.6)
    ax_n.fill_between(tn, main_sta - 0.055, main_sta + 0.055, color=C["main"], alpha=0.22, lw=0)
    ax_n.plot(tn, shuf_sta, color=C["teal"], lw=1.2)
    ax_n.fill_between(tn, shuf_sta - 0.03, shuf_sta + 0.03, color=C["teal"], alpha=0.20, lw=0)
    ax_n.plot(tn, ref_sta, color=C["red"], lw=1.2)
    ax_n.fill_between(tn, ref_sta - 0.025, ref_sta + 0.025, color=C["red"], alpha=0.20, lw=0)

    # Inline legend labels matching Panel N style
    ax_n.text(-94, 0.96, "— 参考场", fontsize=8.0, color=C["black"], fontweight="bold")
    ax_n.text(-94, 0.44, "— 主信号", fontsize=8.0, color=C["main"], fontweight="bold")
    ax_n.text(-94, 0.34, "— 随机置乱", fontsize=8.0, color=C["teal"], fontweight="bold")
    ax_n.text(-94, 0.24, "— 基线参考", fontsize=8.0, color=C["red"], fontweight="bold")

    # Right-side scale bars
    _draw_scalebar(ax_n, 107, 0.72, dy=0.52, label=r"500 $\mu$V", lw=1.5, fontsize=7.8,
                   side="right", pad=4.0)
    _draw_scalebar(ax_n, 107, 0.04, dy=0.38, label="-0.02%", lw=1.5, fontsize=7.8,
                   side="right", pad=4.0)

    ax_n.set_xlim(-100, 100)
    ax_n.set_ylim(-0.08, 1.32)
    ax_n.set_xticks([-100, -50, 0, 50, 100])
    ax_n.set_yticks([])
    ax_n.tick_params(axis="x", labelsize=8.4)
    ax_n.set_xlabel("时间 (ms)", fontsize=10.0)
    _clean_spines(ax_n, ("bottom",))

    # Output path
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
