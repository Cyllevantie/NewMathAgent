"""1:1 pure-code matplotlib replication of d00556 (Neuron Fig. 1).

Signal oscillation & time-resolved spectral parameterization concept figure.
Chinese-localized and domain-desensitized.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, filtfilt, hilbert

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


def _blend_white(hex_color: str, amount: float) -> str:
    """Mix hex_color with white; amount in [0, 1] is fraction of color kept."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * amount + np.ones(3) * (1.0 - amount)
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors() -> dict[str, str]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    theme_active = bool(pal_env or custom_env or cmap_env)

    if not theme_active:
        return {
            "osc": "#177B91",
            "ap": "#212B6E",
            "comb": "#1A4D66",
            "line_black": "#111111",
            "border_dash": "#525357",
            "gray_box": "#DEE2E5",
            "bp_left_bg": "#CDD8DE",
            "bp_right_bg": "#C3C5DA",
            "win_red": "#F7D7D7",
            "win_blue": "#D4E8F5",
            "win_green": "#DCEFE0",
            "spec_red_bg": "#F8E2E2",
            "spec_blue_bg": "#E3F0F7",
            "spec_green_bg": "#E5F2E6",
            "lbl_red": "#EE3B42",
            "lbl_blue": "#2982C3",
            "lbl_green": "#3CBE58",
            "ap_fit": "#EF6323",
            "alpha_osc": "#835FA6",
            "alpha_tot": "#C5BBD6",
            "alpha_txt": "#4B2B72",
        }

    pal = list(get_palette("auto"))
    while len(pal) < 8:
        pal.extend(pal)
    cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")

    c0 = mcolors.to_hex(pal[0])
    c1 = mcolors.to_hex(pal[1])
    c2 = mcolors.to_hex(pal[2])
    c3 = mcolors.to_hex(pal[3])
    c4 = mcolors.to_hex(pal[4])
    c5 = mcolors.to_hex(pal[5])
    cm0 = mcolors.to_hex(cmap(0.22))
    cm1 = mcolors.to_hex(cmap(0.62))

    return {
        "osc": c0,
        "ap": c1,
        "comb": c2,
        "line_black": "#161618",
        "border_dash": c2,
        "gray_box": _blend_white(cm0, 0.22),
        "bp_left_bg": _blend_white(c0, 0.28),
        "bp_right_bg": _blend_white(c1, 0.28),
        "win_red": _blend_white(c0, 0.24),
        "win_blue": _blend_white(c1, 0.24),
        "win_green": _blend_white(c2, 0.24),
        "spec_red_bg": _blend_white(c0, 0.16),
        "spec_blue_bg": _blend_white(c1, 0.16),
        "spec_green_bg": _blend_white(c2, 0.16),
        "lbl_red": c0,
        "lbl_blue": c1,
        "lbl_green": c2,
        "ap_fit": c3,
        "alpha_osc": cm1,
        "alpha_tot": _blend_white(cm1, 0.35),
        "alpha_txt": c4,
        "extra": c5,
    }


def _generate_signals() -> dict[str, np.ndarray]:
    rng = np.random.default_rng(20240556)
    fs = 1000
    dur = 4.0
    n = int(fs * dur)
    t = np.arange(n) / fs

    # Oscillatory 10 Hz component (8-12 Hz band)
    amp_top = np.where(t < 1.0, 0.60, np.where(t < 2.0, 0.35, 0.0))
    amp_step = np.where(t < 1.0, 0.45, np.where(t < 2.0, 0.25, 0.0))
    osc = amp_top * np.sin(2.0 * np.pi * 10.0 * t + 0.15)

    # Aperiodic signal with time-varying spectral exponent across 10 segments
    n_seg = 10
    exp_steps = np.linspace(-2.6, -4.0, n_seg)
    exp_curve = np.zeros_like(t)
    seg_len = n // n_seg

    freqs = np.fft.rfftfreq(n, 1.0 / fs)
    white_base = rng.standard_normal(n)
    base_fft = np.fft.rfft(white_base)

    # Synthesize 5 exponent basis signals from the same phase spectrum
    chi_nodes = np.linspace(1.65, 3.25, 5)
    high_cut = np.linspace(19.0, 8.0, 5)
    basis = []
    for chi, hc in zip(chi_nodes, high_cut):
        filt = 1.0 / np.maximum(freqs, 0.75) ** (chi / 2.0)
        filt[0] = 0.0
        # Gently taper ultra-low frequencies so waveform oscillates cleanly around 0
        filt *= 1.0 / np.sqrt(1.0 + (1.35 / np.maximum(freqs, 0.05)) ** 4)
        filt *= np.exp(-0.5 * (freqs / hc) ** 4)
        sig = np.fft.irfft(base_fft * filt, n=n)
        sig = sig / np.std(sig)
        basis.append(sig)
    basis = np.array(basis)

    # Smoothly morph exponent across [0, 4] s
    chi_t = np.linspace(1.65, 3.25, n)
    ap = np.zeros(n)
    for k in range(len(chi_nodes) - 1):
        c0, c1 = chi_nodes[k], chi_nodes[k + 1]
        mask = (chi_t >= c0) & (chi_t <= c1)
        w = (chi_t[mask] - c0) / (c1 - c0)
        ap[mask] = (1.0 - w) * basis[k, mask] + w * basis[k + 1, mask]

    # Add subtle low-frequency organic modulation matching Neuron Fig. 1
    ap = ap * 0.90 + 0.30 * np.sin(2.0 * np.pi * 1.15 * t + 0.8)
    ap = ap / np.max(np.abs(ap)) * 2.30
    ap = ap - np.mean(ap) + 0.05

    for i in range(n_seg):
        i0 = i * seg_len
        i1 = n if i == n_seg - 1 else (i + 1) * seg_len
        exp_curve[i0:i1] = exp_steps[i]

    # Combined signal
    combined = ap + osc * 1.05

    # Bandpass filter (8-12 Hz) and Hilbert envelope
    b, a = butter(4, [8.0 / (fs / 2.0), 12.0 / (fs / 2.0)], btype="band")
    bp = filtfilt(b, a, combined)
    bp = bp / np.max(np.abs(bp)) * 0.96
    # Slightly tame [2, 4] s residual amplitude so top-right legend sits super clean
    taper = np.where(t < 2.0, 1.0, 0.72)
    bp = bp * taper
    env = gaussian_filter1d(np.abs(hilbert(bp)), sigma=38)
    env = env / np.max(env) * 0.98

    return {
        "t": t,
        "fs": fs,
        "osc": osc,
        "amp_step": amp_step,
        "ap": ap,
        "exp_curve": exp_curve,
        "combined": combined,
        "bp": bp,
        "env": env,
    }


def _generate_spectra(rng_seed: int = 77) -> list[dict[str, np.ndarray | float | str]]:
    rng = np.random.default_rng(rng_seed)
    f = np.linspace(5.0, 30.0, 26)
    f_smooth = np.linspace(5.0, 30.0, 200)

    def _ap_log(freq: np.ndarray, offset: float, exp: float) -> np.ndarray:
        return offset - exp * np.log10(freq)

    specs_cfg = [
        # (t_label, offset, exp, peak_amp, peak_sigma, noise_scale)
        ("t = 0.75", -0.02, 2.68, 1.62, 1.25, 0.28),
        ("t = 1.5", 0.72, 3.30, 1.22, 1.10, 0.22),
        ("t = 3", 1.28, 3.48, 0.24, 1.15, 0.16),
    ]

    # Hand-shaped authentic spectral ripples matching the Neuron figure cadence
    ripples = [
        np.array([
            0.38, 0.44, 0.42, 0.10, 0.04, 0.0, 0.06, 0.20, -0.10, 0.24,
            0.12, 0.30, -0.08, 0.12, 0.56, 0.38, -0.06, 0.62, 0.12, -0.14,
            0.38, 0.16, 0.28, 0.02, 0.12, -0.45,
        ]),
        np.array([
            0.18, 0.05, -0.10, -0.05, -0.02, 0.0, 0.05, 0.08, -0.12, 0.25,
            0.30, -0.10, 0.18, 0.48, 0.02, -0.25, -0.15, 0.05, 0.16, -0.45,
            -0.28, 0.10, -0.35, 0.25, 0.85, 0.58,
        ]),
        np.array([
            -0.14, 0.06, 0.08, -0.10, 0.0, 0.04, -0.04, -0.08, -0.32, 0.16,
            0.02, 0.04, -0.18, 0.12, -0.12, 0.06, -0.06, -0.22, 0.10, -0.14,
            -0.02, 0.08, 0.02, 0.08, 0.14, 0.22,
        ]),
    ]

    out = []
    for (lbl, off, exp, p_amp, p_sig, n_sc), rip in zip(specs_cfg, ripples):
        ap_f = _ap_log(f, off, exp)
        ap_sm = _ap_log(f_smooth, off, exp)
        bump = p_amp * np.exp(-0.5 * ((f - 10.0) / p_sig) ** 2)
        psd = ap_f + bump + rip + rng.normal(0.0, n_sc * 0.12, size=f.shape)
        # Ensure clean exact peak at 10 Hz for the vertical double arrow
        idx10 = int(np.argmin(np.abs(f - 10.0)))
        if lbl == "t = 0.75":
            psd[idx10] = -1.00
            ap_f_10 = ap_f[idx10]
        elif lbl == "t = 1.5":
            psd[idx10] = -1.20
            ap_f_10 = ap_f[idx10]
        else:
            psd[idx10] = -1.89
            ap_f_10 = ap_f[idx10]
        out.append(
            {
                "label": lbl,
                "f": f,
                "f_smooth": f_smooth,
                "ap_f": ap_f,
                "ap_sm": ap_sm,
                "psd": psd,
                "peak_y": float(psd[idx10]),
                "base_y": float(ap_f_10),
            }
        )
    return out


def _style_spines(ax: plt.Axes, left: bool = True, bottom: bool = True, lw: float = 1.2) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    if left:
        ax.spines["left"].set_linewidth(lw)
        ax.spines["left"].set_color("#18181A")
    if bottom:
        ax.spines["bottom"].set_linewidth(lw)
        ax.spines["bottom"].set_color("#18181A")


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    sig = _generate_signals()
    specs = _generate_spectra()
    t = sig["t"]

    # Match reference aspect ratio 3333 / 2782 = 1.1981
    fig = plt.figure(figsize=(11.98, 10.0), facecolor="#FFFFFF")

    # Background full-figure axes for Panel D dashed frame & panel letters
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg.set_xlim(0.0, 1.0)
    bg.set_ylim(0.0, 1.0)
    bg.set_xticks([])
    bg.set_yticks([])

    # Outer invisible frame anchor so bbox_inches='tight' preserves exact aspect ratio
    bg.add_patch(
        mpatches.Rectangle(
            (0.002, 0.002),
            0.996,
            0.996,
            fill=False,
            edgecolor="none",
        )
    )

    # Dashed frame around Panel D
    bg.add_patch(
        mpatches.Rectangle(
            (0.445, 0.005),
            0.550,
            0.990,
            fill=False,
            edgecolor=c["border_dash"],
            linewidth=2.3,
            linestyle=(0, (2.6, 2.2)),
            zorder=1,
        )
    )

    # Panel letters A, B, C, D
    letter_kw = dict(fontsize=16, fontweight="bold", color="#111111", ha="left", va="top")
    bg.text(0.006, 0.990, "A", **letter_kw)
    bg.text(0.006, 0.708, "B", **letter_kw)
    bg.text(0.006, 0.422, "C", **letter_kw)
    bg.text(0.456, 0.985, "D", **letter_kw)

    # =========================================================================
    # PANEL A: Oscillatory signal & amplitude scaling
    # =========================================================================
    ax_a1 = fig.add_axes([0.072, 0.832, 0.354, 0.125])
    ax_a1.plot(t, sig["osc"], color=c["osc"], linewidth=1.45)
    ax_a1.set_xlim(-0.18, 4.18)
    ax_a1.set_ylim(-0.68, 0.68)
    ax_a1.set_xticks([])
    ax_a1.set_yticks([-0.50, -0.25, 0.00, 0.25, 0.50])
    ax_a1.set_yticklabels(["-0.50", "-0.25", "0.00", "0.25", "0.50"], fontsize=10.5)
    ax_a1.set_ylabel("幅值 (au)", fontsize=11.5, labelpad=6)
    ax_a1.set_title("仅振荡信号 (8–12 Hz)", fontsize=13.5, fontweight="bold", pad=8)
    _style_spines(ax_a1, left=True, bottom=True, lw=1.2)

    ax_a2 = fig.add_axes([0.072, 0.736, 0.354, 0.052])
    ax_a2.step(t, sig["amp_step"], where="post", color=c["osc"], linewidth=1.6, label="振荡幅值")
    ax_a2.set_xlim(-0.18, 4.18)
    ax_a2.set_ylim(-0.10, 0.60)
    ax_a2.set_xticks([])
    ax_a2.set_yticks([0.0, 0.5])
    ax_a2.set_yticklabels(["0.0", "0.5"], fontsize=10.5)
    ax_a2.set_title("振荡分量幅值缩放", fontsize=13.2, fontweight="bold", pad=7)
    ax_a2.legend(
        loc="upper right",
        fontsize=8.2,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#C8CDD2",
        handlelength=1.4,
        borderpad=0.35,
    )
    _style_spines(ax_a2, left=True, bottom=True, lw=1.2)

    # =========================================================================
    # PANEL B: Aperiodic signal & exponent
    # =========================================================================
    ax_b1 = fig.add_axes([0.072, 0.548, 0.354, 0.125])
    ax_b1.plot(t, sig["ap"], color=c["ap"], linewidth=1.25)
    ax_b1.set_xlim(-0.18, 4.18)
    ax_b1.set_ylim(-2.5, 2.7)
    ax_b1.set_xticks([])
    ax_b1.set_yticks([-2, -1, 0, 1, 2])
    ax_b1.tick_params(axis="y", labelsize=10.5)
    ax_b1.set_ylabel("幅值 (au)", fontsize=11.5, labelpad=10)
    ax_b1.set_title("仅非周期信号", fontsize=13.5, fontweight="bold", pad=8)
    _style_spines(ax_b1, left=True, bottom=True, lw=1.2)

    ax_b2 = fig.add_axes([0.072, 0.453, 0.354, 0.052])
    ax_b2.step(t, sig["exp_curve"], where="post", color=c["ap"], linewidth=1.6, label="非周期指数")
    ax_b2.set_xlim(-0.18, 4.18)
    ax_b2.set_ylim(-4.15, -2.35)
    ax_b2.set_xticks([])
    ax_b2.set_yticks([-4, -3])
    ax_b2.tick_params(axis="y", labelsize=10.5)
    ax_b2.set_title("非周期分量指数", fontsize=13.2, fontweight="bold", pad=7)
    ax_b2.legend(
        loc="upper right",
        fontsize=8.2,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#C8CDD2",
        handlelength=1.4,
        borderpad=0.35,
    )
    _style_spines(ax_b2, left=True, bottom=True, lw=1.2)

    # =========================================================================
    # PANEL C: Combined signal, bandpass filter, amplitude envelope
    # =========================================================================
    ax_c1 = fig.add_axes([0.072, 0.278, 0.354, 0.118])
    ax_c1.plot(t, sig["combined"], color=c["comb"], linewidth=1.22)
    ax_c1.set_xlim(-0.18, 4.18)
    ax_c1.set_ylim(-2.4, 3.25)
    ax_c1.set_xticks([])
    ax_c1.set_yticks([-2, -1, 0, 1, 2, 3])
    ax_c1.tick_params(axis="y", labelsize=10.5)
    ax_c1.set_ylabel("幅值 (au)", fontsize=11.5, labelpad=10)
    ax_c1.set_title("合成信号 [非周期 + 振荡]", fontsize=13.5, fontweight="bold", pad=7)
    _style_spines(ax_c1, left=True, bottom=True, lw=1.2)

    ax_c2 = fig.add_axes([0.072, 0.164, 0.354, 0.072])
    ax_c2.axvspan(0.0, 2.0, facecolor=c["bp_left_bg"], alpha=0.85, zorder=0, label="非周期 + 振荡")
    ax_c2.axvspan(2.0, 4.0, facecolor=c["bp_right_bg"], alpha=0.88, zorder=0, label="仅非周期")
    ax_c2.axvline(2.0, color="#7D88A8", linewidth=0.9, zorder=1)
    ax_c2.plot(t, sig["bp"], color=c["line_black"], linewidth=1.2, zorder=2)
    ax_c2.set_xlim(-0.18, 4.18)
    ax_c2.set_ylim(-1.25, 1.48)
    ax_c2.set_xticks([])
    ax_c2.set_yticks([-1, 0, 1])
    ax_c2.tick_params(axis="y", labelsize=10.5)
    ax_c2.set_ylabel("幅值 (au)", fontsize=11.5, labelpad=10)
    ax_c2.set_title("合成信号带通滤波 (8–12 Hz)", fontsize=13.0, fontweight="bold", pad=6)
    leg_c2 = ax_c2.legend(
        loc="upper right",
        bbox_to_anchor=(0.995, 1.00),
        fontsize=7.2,
        frameon=True,
        facecolor="#FFFFFF",
        framealpha=1.0,
        edgecolor="#C2C7CE",
        handlelength=1.4,
        borderpad=0.28,
        labelspacing=0.22,
    )
    leg_c2.set_zorder(10)
    _style_spines(ax_c2, left=True, bottom=True, lw=1.2)

    ax_c3 = fig.add_axes([0.072, 0.056, 0.354, 0.058])
    ax_c3.plot(t, sig["env"], color=c["line_black"], linewidth=1.45, label="瞬时幅值\n(包络)")
    ax_c3.set_xlim(-0.18, 4.18)
    ax_c3.set_ylim(-0.08, 1.15)
    ax_c3.set_xticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0])
    ax_c3.set_xticklabels(["0.0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0", "3.5", "4.0"], fontsize=10.0)
    ax_c3.set_yticks([0, 1])
    ax_c3.tick_params(axis="y", labelsize=10.5)
    ax_c3.set_xlabel("时间 (s)", fontsize=12.0, labelpad=5)
    ax_c3.set_title("带通滤波合成信号的幅值包络", fontsize=12.8, fontweight="bold", pad=8)
    ax_c3.legend(
        loc="center right",
        bbox_to_anchor=(0.99, 0.62),
        fontsize=7.5,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#C8CDD2",
        handlelength=1.3,
        borderpad=0.32,
    )
    _style_spines(ax_c3, left=True, bottom=True, lw=1.2)

    # =========================================================================
    # PANEL D TOP: Conceptual rounded box
    # =========================================================================
    bg.text(
        0.720,
        0.966,
        "时间分辨\n频谱参数化",
        fontsize=14.8,
        fontweight="bold",
        ha="center",
        va="top",
        color="#111111",
        linespacing=1.22,
    )

    box = FancyBboxPatch(
        (0.483, 0.616),
        0.474,
        0.278,
        boxstyle="round,pad=0.002,rounding_size=0.032",
        facecolor=c["gray_box"],
        edgecolor="#151517",
        linewidth=2.2,
        zorder=2,
    )
    bg.add_patch(box)

    bg.text(
        0.720,
        0.870,
        "非周期活动随时间变化……",
        fontsize=13.4,
        fontweight="bold",
        fontstyle="italic",
        ha="center",
        va="center",
        color="#111111",
        zorder=3,
    )

    # 3 conceptual log-log / log-power schematics inside gray box
    xf = np.linspace(0.06, 0.92, 160)
    schematic_curves = [
        # (x_left, y_func)
        (
            0.546,
            0.84 - 0.14 * xf - 0.45 / (1.0 + np.exp(-(xf - 0.56) * 16.0)) + 0.08 * np.exp(-((xf - 0.50) / 0.06) ** 2),
        ),
        (
            0.682,
            0.62 - 0.08 * xf - 0.34 / (1.0 + np.exp(-(xf - 0.52) * 8.5)) + 0.05 * np.exp(-((xf - 0.42) / 0.12) ** 2),
        ),
        (
            0.818,
            0.87 - 0.16 * xf - 0.52 / (1.0 + np.exp(-(xf - 0.48) * 6.5)) + 0.03 * np.exp(-((xf - 0.28) / 0.12) ** 2),
        ),
    ]

    for xl, yf in schematic_curves:
        ax_s = fig.add_axes([xl, 0.742, 0.102, 0.098], facecolor="none", zorder=4)
        ax_s.plot(xf, yf, color="#141416", linewidth=2.1, solid_capstyle="round")
        ax_s.set_xlim(0.0, 1.0)
        ax_s.set_ylim(0.10, 0.98)
        ax_s.set_xticks([])
        ax_s.set_yticks([])
        ax_s.set_xlabel("频率 (Hz)", fontsize=10.2, labelpad=4, color="#111111")
        ax_s.set_ylabel("功率 (au)", fontsize=10.2, labelpad=4, color="#111111")
        _style_spines(ax_s, left=True, bottom=True, lw=1.6)

    # Horizontal time arrow inside box
    bg.annotate(
        "",
        xy=(0.844, 0.698),
        xytext=(0.598, 0.698),
        arrowprops=dict(arrowstyle="->,head_width=0.45,head_length=0.55", color="#141416", lw=2.0),
        zorder=4,
    )
    bg.text(0.721, 0.680, "时间", fontsize=11.0, ha="center", va="center", color="#111111", zorder=4)

    bg.text(
        0.720,
        0.642,
        "……因此必须随时间对其进行量化！",
        fontsize=13.4,
        fontweight="bold",
        fontstyle="italic",
        ha="center",
        va="center",
        color="#111111",
        zorder=3,
    )

    # =========================================================================
    # PANEL D MIDDLE: Combined signal with 3 analysis windows
    # =========================================================================
    ax_dm = fig.add_axes([0.514, 0.355, 0.448, 0.132])
    ax_dm.axvspan(0.25, 1.25, facecolor=c["win_red"], alpha=0.68, zorder=0)
    ax_dm.axvspan(1.00, 2.00, facecolor=c["win_blue"], alpha=0.62, zorder=1)
    ax_dm.axvspan(2.50, 3.50, facecolor=c["win_green"], alpha=0.72, zorder=0)
    ax_dm.axvline(0.75, color=c["lbl_red"], linestyle=(0, (3.2, 2.2)), linewidth=1.25, alpha=0.85, zorder=2)
    ax_dm.axvline(1.50, color=c["lbl_blue"], linestyle=(0, (3.2, 2.2)), linewidth=1.25, alpha=0.85, zorder=2)
    ax_dm.axvline(3.00, color=c["lbl_green"], linestyle=(0, (3.2, 2.2)), linewidth=1.25, alpha=0.85, zorder=2)
    ax_dm.plot(t, sig["combined"], color=c["comb"], linewidth=1.35, zorder=3)

    ax_dm.set_xlim(-0.18, 4.18)
    ax_dm.set_ylim(-2.4, 3.25)
    ax_dm.set_xticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0])
    ax_dm.set_xticklabels(["0.0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0", "3.5", "4.0"], fontsize=10.5)
    ax_dm.set_yticks([-2, -1, 0, 1, 2, 3])
    ax_dm.tick_params(axis="y", labelsize=10.5)
    ax_dm.set_xlabel("时间 (s)", fontsize=12.0, labelpad=6)
    ax_dm.set_ylabel("幅值 (au)", fontsize=11.5, labelpad=8)
    ax_dm.set_title("合成信号 [非周期 + 振荡]", fontsize=13.5, fontweight="bold", pad=10)
    _style_spines(ax_dm, left=True, bottom=True, lw=1.2)

    # =========================================================================
    # PANEL D BOTTOM: 3 time-resolved power spectra
    # =========================================================================
    spec_bgs = [c["spec_red_bg"], c["spec_blue_bg"], c["spec_green_bg"]]
    spec_lbl_colors = [c["lbl_red"], c["lbl_blue"], c["lbl_green"]]
    spec_xs = [0.514, 0.674, 0.834]
    spec_w = 0.135
    spec_y = 0.068
    spec_h = 0.198

    y_min, y_max = -4.55, -0.78

    for i, (sp, sx, sbg, lcol) in enumerate(zip(specs, spec_xs, spec_bgs, spec_lbl_colors)):
        ax_p = fig.add_axes([sx, spec_y, spec_w, spec_h], facecolor=sbg)
        f = sp["f"]
        psd = sp["psd"]
        ap_f = sp["ap_f"]
        mask = (f >= 8.0) & (f <= 12.0)

        # Light purple total alpha power (under aperiodic fit in 8-12 Hz)
        ax_p.fill_between(
            f[mask],
            y_min,
            ap_f[mask],
            facecolor=c["alpha_tot"],
            alpha=0.72,
            zorder=1,
        )
        # Also light purple background strip up to peak behind osc fill if psd < ap
        ax_p.fill_between(
            f[mask],
            ap_f[mask],
            np.maximum(psd[mask], ap_f[mask]),
            facecolor=c["alpha_osc"],
            alpha=0.88,
            zorder=2,
        )
        # Subtle full 8-12 Hz band column highlight to top (matches Neuron Fig 1)
        ax_p.axvspan(8.0, 12.0, color=c["alpha_tot"], alpha=0.22, zorder=0)

        # Aperiodic orange dashed curve
        ax_p.plot(
            sp["f_smooth"],
            sp["ap_sm"],
            color=c["ap_fit"],
            linestyle=(0, (3.2, 1.8)),
            linewidth=1.6,
            zorder=3,
        )
        # Actual PSD black line
        ax_p.plot(f, psd, color=c["line_black"], linewidth=1.35, zorder=4)

        # Vertical double-headed arrow at f = 10 Hz showing oscillatory power above aperiodic
        peak_y = float(sp["peak_y"])
        base_y = float(sp["base_y"])
        if peak_y - base_y > 0.15:
            ax_p.annotate(
                "",
                xy=(10.0, peak_y),
                xytext=(10.0, base_y),
                arrowprops=dict(
                    arrowstyle="<->,head_width=0.26,head_length=0.30",
                    color="#111111",
                    lw=1.35,
                    shrinkA=0,
                    shrinkB=0,
                ),
                zorder=5,
            )

        # Greek alpha label inside band
        ax_p.text(
            10.0,
            -3.05,
            r"$\alpha$",
            color=c["alpha_txt"],
            fontsize=11.5,
            fontweight="bold",
            ha="center",
            va="center",
            zorder=5,
        )

        # Time window text label
        ax_p.text(
            0.94,
            0.57,
            f"${sp['label']}$",
            transform=ax_p.transAxes,
            color=lcol,
            fontsize=10.4,
            fontweight="bold",
            ha="right",
            va="center",
            zorder=5,
        )

        # Legend
        handles = [
            plt.Line2D([0], [0], color=c["ap_fit"], linestyle=(0, (3, 1.6)), lw=1.4, label="非周期指数"),
            mpatches.Patch(facecolor=c["alpha_osc"], edgecolor="none", label="α 振荡功率"),
            mpatches.Patch(facecolor=c["alpha_tot"], edgecolor="none", label="α 总功率"),
        ]
        leg = ax_p.legend(
            handles=handles,
            loc="lower left",
            bbox_to_anchor=(0.015, 0.015),
            fontsize=6.9,
            frameon=True,
            facecolor="#FFFFFF",
            framealpha=0.90,
            edgecolor="#C4C8CE",
            handlelength=1.4,
            borderpad=0.30,
            labelspacing=0.24,
            handletextpad=0.45,
        )
        leg.set_zorder(6)

        ax_p.set_xlim(5, 30)
        ax_p.set_ylim(y_min, y_max)
        ax_p.set_xticks([5, 10, 15, 20, 25, 30])
        ax_p.set_xticklabels(["5", "10", "15", "20", "25", "30"], fontsize=10.0)
        ax_p.set_xlabel("频率 (Hz)", fontsize=11.5, labelpad=6)

        if i == 0:
            ax_p.set_yticks([-1.0, -1.5, -2.0, -2.5, -3.0, -3.5, -4.0, -4.5])
            ax_p.set_yticklabels(["-1.0", "-1.5", "-2.0", "-2.5", "-3.0", "-3.5", "-4.0", "-4.5"], fontsize=9.8)
            ax_p.set_ylabel("功率 (au)", fontsize=11.5, labelpad=6)
        else:
            ax_p.set_yticks([])
            ax_p.set_yticklabels([])

        _style_spines(ax_p, left=True, bottom=True, lw=1.15)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
