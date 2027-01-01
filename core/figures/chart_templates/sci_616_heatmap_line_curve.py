"""1:1 Nature-style replication of d00616 (X-ray diffraction, PDF, formation energy,
XANES edges, I-V linear fit, and projected DOS matrix) — Chinese-localized & standalone.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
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
    """Return exact reference palette by default, or theme-swapped palette on hook."""
    default_cyan = "#56B4E9"
    default_pink = "#CC78A6"
    default_gold = "#E59E00"
    default_blue = "#0073B2"
    default_dot = "#338EC1"
    default_cmap = LinearSegmentedColormap.from_list(
        "ref_blues", ["#004773", "#2A6F97", "#5A9CC0", "#8AC2DE", "#B8E3FF"]
    )

    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = get_palette("auto")
        c_cyan = pal[0]
        c_pink = pal[1 % len(pal)]
        c_gold = pal[2 % len(pal)]
        c_blue = pal[3 % len(pal)]
        c_dot = pal[4 % len(pal)]
    else:
        c_cyan = default_cyan
        c_pink = default_pink
        c_gold = default_gold
        c_blue = default_blue
        c_dot = default_dot

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
    else:
        cmap = default_cmap

    return {
        "cyan": c_cyan,
        "pink": c_pink,
        "gold": c_gold,
        "blue": c_blue,
        "dot": c_dot,
        "cmap": cmap,
    }


def _style_axis(ax, lw=0.9, tick_size=9.0, tick_len=3.5):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        width=lw,
        length=tick_len,
        labelsize=tick_size,
        pad=3,
    )


def _gauss(x, mu, sig, amp):
    return amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)


def _lorentz(x, mu, gamma, amp):
    return amp / (1.0 + ((x - mu) / gamma) ** 2)


def _synth_panel_a(rng):
    """Synthesize low-angle (0-10 deg) and wide-angle (10-80 deg) XRD curves."""
    x_l = np.linspace(0.55, 10.0, 420)
    x_r = np.linspace(10.0, 80.0, 900)

    # S (gold, bottom)
    y_s_l = (
        0.55 * np.exp(-(x_l - 0.55) / 0.28)
        + 0.14 * np.exp(-(x_l - 0.55) / 1.15)
        + _gauss(x_l, 5.7, 1.35, 0.055)
        + rng.normal(0, 0.004, x_l.size)
    )
    y_s_r = 0.02 + 0.025 * np.exp(-(x_r - 10.0) / 18.0) + rng.normal(0, 0.005, x_r.size)
    s_peaks = [
        (15.4, 0.22, 0.07), (19.6, 0.25, 0.04), (21.8, 0.18, 0.08),
        (23.1, 0.14, 0.62), (24.9, 0.16, 0.09), (25.9, 0.16, 0.19),
        (26.7, 0.16, 0.12), (27.7, 0.15, 0.17), (28.7, 0.17, 0.10),
        (31.4, 0.17, 0.09), (34.1, 0.18, 0.07), (37.0, 0.17, 0.09),
        (40.1, 0.18, 0.04), (42.8, 0.19, 0.06), (47.8, 0.18, 0.05),
        (51.3, 0.18, 0.06), (53.2, 0.20, 0.05), (56.2, 0.19, 0.06),
        (60.1, 0.22, 0.03), (65.4, 0.22, 0.04),
    ]
    for mu, g, a in s_peaks:
        y_s_r += _lorentz(x_r, mu, g, a)

    # S9.3I (pink, middle)
    y_si_l = (
        0.52 * np.exp(-(x_l - 0.55) / 0.22)
        + _gauss(x_l, 1.48, 0.15, 0.72)
        + _gauss(x_l, 1.48, 0.42, 0.10)
        + _gauss(x_l, 5.2, 1.8, 0.03)
        + rng.normal(0, 0.004, x_l.size)
    )
    y_si_r = (
        0.04
        + 0.14 * np.exp(-(x_r - 10.0) / 22.0)
        + _gauss(x_r, 17.5, 4.5, 0.14)
        + _gauss(x_r, 27.5, 7.0, 0.06)
        + rng.normal(0, 0.006, x_r.size)
    )
    si_peaks = [
        (11.6, 0.18, 0.04), (15.5, 0.20, 0.05), (21.9, 0.18, 0.07),
        (23.1, 0.13, 0.72), (24.9, 0.15, 0.08), (25.8, 0.16, 0.18),
        (26.7, 0.16, 0.13), (27.7, 0.15, 0.21), (28.9, 0.16, 0.12),
        (31.5, 0.17, 0.08), (33.5, 0.18, 0.04), (35.8, 0.16, 0.05),
        (37.1, 0.16, 0.06), (42.8, 0.17, 0.05), (47.9, 0.19, 0.04),
        (51.4, 0.18, 0.05), (56.2, 0.20, 0.04), (64.8, 0.22, 0.03),
    ]
    for mu, g, a in si_peaks:
        y_si_r += _lorentz(x_r, mu, g, a)

    # I2 (cyan, top)
    y_i_l = (
        0.58 * np.exp(-(x_l - 0.55) / 0.18)
        + 0.12 * np.exp(-(x_l - 0.55) / 0.85)
        + rng.normal(0, 0.004, x_l.size)
    )
    y_i_r = (
        0.04
        + _gauss(x_r, 11.2, 2.2, 0.34)
        + _gauss(x_r, 17.6, 5.2, 0.50)
        + _gauss(x_r, 27.0, 9.0, 0.22)
        + _gauss(x_r, 42.0, 14.0, 0.08)
        + rng.normal(0, 0.009, x_r.size)
    )
    i_spikes = [
        (17.9, 0.15, 0.12), (24.5, 0.14, 0.26), (25.1, 0.16, 0.08),
        (28.9, 0.15, 0.10), (35.1, 0.16, 0.07), (43.2, 0.17, 0.08),
        (46.5, 0.16, 0.10), (48.7, 0.18, 0.06), (51.0, 0.18, 0.06),
        (55.4, 0.20, 0.05), (62.3, 0.22, 0.04),
    ]
    for mu, g, a in i_spikes:
        y_i_r += _lorentz(x_r, mu, g, a)

    # Offset vertically with generous top headroom for legend
    return (
        (x_l, y_s_l, x_r, y_s_r),
        (x_l, y_si_l + 0.96, x_r, y_si_r + 0.96),
        (x_l, y_i_l + 1.92, x_r, y_i_r + 1.92),
    )


def _synth_panel_b():
    """Synthesize pair distribution function G(r) for 4 states."""
    r = np.linspace(1.75, 5.15, 360)

    # Bottom: I2 (cyan)
    g_i2 = (
        0.15
        + _gauss(r, 1.92, 0.10, 0.08)
        + _gauss(r, 2.38, 0.08, -0.07)
        + _gauss(r, 2.71, 0.11, 0.72)
        + _gauss(r, 2.98, 0.09, -0.22)
        + _gauss(r, 3.45, 0.18, 0.28)
        + _gauss(r, 4.35, 0.26, 0.90)
        + _gauss(r, 4.92, 0.16, 0.18)
    )

    # Second: S9.3I before melting (dark blue)
    g_before = (
        1.35
        + _gauss(r, 2.05, 0.14, 0.56)
        + _gauss(r, 2.48, 0.10, -0.10)
        + _gauss(r, 2.71, 0.11, 0.44)
        + _gauss(r, 2.98, 0.10, -0.20)
        + _gauss(r, 3.38, 0.14, 0.36)
        + _gauss(r, 3.80, 0.16, 0.14)
        + _gauss(r, 4.39, 0.25, 0.72)
        + _gauss(r, 4.95, 0.18, 0.14)
    )

    # Third: S9.3I after melting (pink)
    g_after = (
        2.55
        + _gauss(r, 2.08, 0.095, 2.18)
        + _gauss(r, 2.42, 0.09, 0.42)
        + _gauss(r, 2.71, 0.11, 0.76)
        + _gauss(r, 3.33, 0.125, 1.38)
        + _gauss(r, 3.69, 0.12, 0.36)
        + _gauss(r, 4.02, 0.16, 0.32)
        + _gauss(r, 4.48, 0.16, 0.95)
        + _gauss(r, 4.98, 0.16, 0.26)
    )

    # Top: S (gold)
    g_s = (
        3.85
        + _gauss(r, 2.05, 0.135, 1.68)
        + _gauss(r, 2.38, 0.10, 0.08)
        + _gauss(r, 2.68, 0.12, 0.22)
        + _gauss(r, 3.33, 0.13, 0.96)
        + _gauss(r, 3.68, 0.14, 0.34)
        + _gauss(r, 4.46, 0.17, 0.68)
        + _gauss(r, 4.92, 0.18, 0.18)
    )

    return r, g_i2, g_before, g_after, g_s


def _synth_panel_c(rng):
    """Synthesize formation energy convex hull cluster."""
    # Dense plume around x in [0.02, 0.13], y in [5, 38]
    n_low = 65
    y_low = rng.uniform(5.2, 13.5, n_low)
    x_low = 0.012 + 0.0045 * (y_low - 5.0) + rng.normal(0, 0.016, n_low)
    x_low = np.clip(x_low, 0.016, 0.105)

    n_mid = 340
    y_mid = rng.normal(17.5, 4.4, n_mid)
    y_mid = np.clip(y_mid, 10.2, 26.8)
    x_mid = rng.normal(0.086, 0.019, n_mid)
    x_mid = np.clip(x_mid, 0.046, 0.126)

    n_high = 95
    y_high = rng.uniform(25.0, 38.2, n_high)
    x_high = 0.095 + 0.0007 * (y_high - 25.0) + rng.normal(0, 0.011, n_high)
    x_high = np.clip(x_high, 0.068, 0.124)

    x_all = np.concatenate([x_low, x_mid, x_high])
    y_all = np.concatenate([y_low, y_mid, y_high])
    return x_all, y_all


def _synth_panel_d(rng):
    """Synthesize S K-edge and I L2-edge absorption spectra."""
    # S K-edge
    es = np.linspace(2466.0, 2484.0, 300)
    # Smooth step + white line peak + EXAFS oscillation
    def edge_s(e, e0, w, p_mu, p_sig, p_amp, post_level):
        step = 0.5 * (1.0 + np.tanh((e - e0) / w))
        peak = _gauss(e, p_mu, p_sig, p_amp)
        dip = _gauss(e, 2477.2, 1.35, -0.10) * step
        bump = _gauss(e, 2480.4, 1.75, 0.06) * step
        return 0.08 + post_level * step + peak + dip + bump

    ys_s = edge_s(es, 2471.65, 1.05, 2473.15, 1.55, 0.19, 0.36)
    ys_si = edge_s(es, 2472.25, 0.78, 2473.60, 1.35, 0.42, 0.40)

    # I L2-edge
    ei = np.linspace(4844.0, 4885.0, 300)
    step_i = 0.5 * (1.0 + np.tanh((ei - 4857.4) / 1.45))
    post = 0.72 * step_i + 0.11 * np.exp(-0.5 * ((ei - 4865.0) / 5.5) ** 2) * step_i
    pre = 0.06 * np.clip((ei - 4844.0) / 14.0, 0.0, 1.0)
    exafs_i = step_i * (0.022 * np.sin((ei - 4862.0) * 0.52) * np.exp(-(ei - 4862.0) / 28.0))
    ripple = 0.008 * np.sin(ei * 2.1) + rng.normal(0, 0.006, ei.size)

    yi_i2 = 0.04 + pre + post + exafs_i + ripple
    yi_si = 0.03 + 0.96 * (pre + post + exafs_i) + 0.008 * np.sin(ei * 1.9 + 0.5) + rng.normal(0, 0.006, ei.size)

    return (es, ys_s, ys_si), (ei, yi_i2, yi_si)


def _synth_panel_f():
    """Synthesize symmetric spin-up/down projected DOS."""
    e = np.linspace(-0.72, 4.00, 950)

    # Valence band (x < 0)
    dos_s_v = (
        _gauss(e, -0.58, 0.14, 9.8)
        + _gauss(e, -0.34, 0.11, 5.2)
    )
    dos_s_v[e > -0.04] = 0.0

    dos_i_v = (
        _gauss(e, -0.45, 0.13, 8.8)
        + _gauss(e, -0.25, 0.09, 3.6)
    )
    dos_i_v[e > -0.06] = 0.0

    # Lower conduction isolated molecular-like lobes (1.65 - 3.0 eV)
    def tri_lobe(x, center, half_w, height):
        return height * np.maximum(0.0, 1.0 - np.abs(x - center) / half_w) ** 0.85

    dos_i_c = (
        tri_lobe(e, 1.78, 0.14, 5.8)
        + tri_lobe(e, 2.17, 0.22, 6.2)
        + tri_lobe(e, 2.60, 0.14, 5.3)
        + tri_lobe(e, 2.84, 0.11, 6.6)
        + tri_lobe(e, 3.05, 0.08, 1.2)
    )
    # tiny tail into upper CB
    dos_i_c += np.where(e > 3.10, 0.55 + 0.25 * np.sin(e * 12.0), 0.0)

    dos_s_c_raw = (
        tri_lobe(e, 3.04, 0.075, 5.2)
        + _gauss(e, 3.30, 0.10, 10.5)
        + _gauss(e, 3.44, 0.11, 8.2)
        + _gauss(e, 3.62, 0.12, 12.2)
        + _gauss(e, 3.79, 0.12, 15.6)
        + _gauss(e, 3.96, 0.13, 12.0)
    )
    # Cap smoothly near ~18.5 to match Nature Fig. 1f and keep legend completely clear
    dos_s_c = 18.8 * np.tanh(dos_s_c_raw / 18.8)
    dos_s_c += 0.30 * np.where(e > 3.15, np.sin(e * 28.0) ** 2, 0.0)
    dos_s_c[e < 2.95] = 0.0

    dos_s = dos_s_v + dos_s_c
    dos_i = dos_i_v + dos_i_c
    return e, dos_s, dos_i


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    col = _resolve_colors()

    fig = plt.figure(figsize=(11.0, 6.0), facecolor="#FFFFFF")

    # Precise manual panel rectangles [left, bottom, width, height] for exact AR & breathing room
    # Row 1 (top): a, b, c   |   Row 2 (bottom): d, e, f
    # Panel a split into two subpanels
    ax_a1 = fig.add_axes([0.048, 0.565, 0.095, 0.390])
    ax_a2 = fig.add_axes([0.149, 0.565, 0.168, 0.390])
    ax_b = fig.add_axes([0.390, 0.565, 0.278, 0.390])
    ax_c = fig.add_axes([0.745, 0.565, 0.238, 0.390])

    # Panel d split into two stacked subpanels
    ax_d1 = fig.add_axes([0.048, 0.268, 0.269, 0.195])
    ax_d2 = fig.add_axes([0.048, 0.078, 0.269, 0.175])
    ax_e = fig.add_axes([0.390, 0.078, 0.278, 0.385])
    ax_f = fig.add_axes([0.745, 0.078, 0.238, 0.385])

    # ---------------- Panel a: XRD ----------------
    (x_l, ys_l, x_r, ys_r), (_, ysi_l, _, ysi_r), (_, yi_l, _, yi_r) = _synth_panel_a(rng)
    for ax in (ax_a1, ax_a2):
        _style_axis(ax)
        ax.set_ylim(-0.08, 3.05)
        ax.set_yticks([])

    ax_a1.plot(x_l, ys_l, color=col["gold"], lw=1.25)
    ax_a1.plot(x_l, ysi_l, color=col["pink"], lw=1.25)
    ax_a1.plot(x_l, yi_l, color=col["cyan"], lw=1.25)
    ax_a1.set_xlim(0.0, 10.0)
    ax_a1.set_xticks([0, 2, 4, 6, 8, 10])
    ax_a1.set_ylabel("强度 (a.u.)", fontsize=10.5, labelpad=6)

    ax_a2.plot(x_r, ys_r, color=col["gold"], lw=1.15, label=r"$\mathrm{S}$")
    ax_a2.plot(x_r, ysi_r, color=col["pink"], lw=1.15, label=r"$\mathrm{S_{9.3}I}$")
    ax_a2.plot(x_r, yi_r, color=col["cyan"], lw=1.15, label=r"$\mathrm{I_2}$")
    ax_a2.set_xlim(10.0, 80.0)
    ax_a2.set_xticks([20, 40, 60, 80])
    ax_a2.spines["left"].set_linewidth(0.85)

    handles_a = [
        Line2D([0], [0], color=col["cyan"], lw=1.7, label=r"$\mathrm{I_2}$"),
        Line2D([0], [0], color=col["pink"], lw=1.7, label=r"$\mathrm{S_{9.3}I}$"),
        Line2D([0], [0], color=col["gold"], lw=1.7, label=r"$\mathrm{S}$"),
    ]
    ax_a2.legend(
        handles=handles_a,
        loc="upper right",
        frameon=False,
        fontsize=9.5,
        handlelength=1.4,
        handletextpad=0.55,
        labelspacing=0.35,
        borderaxespad=0.25,
    )
    fig.text(0.180, 0.506, r"$2\theta$ (°)", ha="center", va="center", fontsize=10.5)

    # ---------------- Panel b: PDF G(r) ----------------
    r, g_i2, g_before, g_after, g_s = _synth_panel_b()
    _style_axis(ax_b)
    ax_b.axvline(2.05, color="#111111", ls=(0, (5, 4)), lw=0.95, zorder=1)
    ax_b.plot(r, g_i2, color=col["cyan"], lw=1.55, zorder=2)
    ax_b.plot(r, g_before, color=col["blue"], lw=1.55, zorder=3)
    ax_b.plot(r, g_after, color=col["pink"], lw=1.55, zorder=4)
    ax_b.plot(r, g_s, color=col["gold"], lw=1.55, zorder=5)
    ax_b.set_xlim(1.75, 5.15)
    ax_b.set_ylim(-0.15, 7.25)
    ax_b.set_xticks([2, 3, 4, 5])
    ax_b.set_yticks([])
    ax_b.set_xlabel(r"$r$ ($\mathrm{\AA}$)", fontsize=10.5, labelpad=4)
    ax_b.set_ylabel(r"$G$ ($\mathrm{\AA^{-2}}$)", fontsize=10.5, labelpad=6)

    handles_b = [
        Line2D([0], [0], color=col["cyan"], lw=1.7, label=r"$\mathrm{I_2}$"),
        Line2D([0], [0], color=col["gold"], lw=1.7, label=r"$\mathrm{S}$"),
        Line2D([0], [0], color=col["blue"], lw=1.7, label=r"$\mathrm{S_{9.3}I}$ 熔融前"),
        Line2D([0], [0], color=col["pink"], lw=1.7, label=r"$\mathrm{S_{9.3}I}$ 熔融后"),
    ]
    ax_b.legend(
        handles=handles_b,
        loc="upper center",
        bbox_to_anchor=(0.56, 1.02),
        ncol=2,
        frameon=False,
        fontsize=8.6,
        handlelength=1.25,
        handletextpad=0.45,
        columnspacing=0.95,
        labelspacing=0.32,
    )

    # ---------------- Panel c: Formation energy ----------------
    cx, cy = _synth_panel_c(rng)
    _style_axis(ax_c)
    ax_c.plot([0.0, 1.0], [0.0, 0.0], color="#000000", lw=1.2, zorder=2)
    ax_c.scatter(
        cx,
        cy,
        c=cy,
        cmap=col["cmap"],
        vmin=4.0,
        vmax=38.5,
        s=15,
        linewidths=0,
        alpha=0.92,
        zorder=3,
    )
    ax_c.scatter([0.0, 1.0], [0.0, 0.0], color="#000000", s=22, zorder=4)
    ax_c.scatter(
        [0.128],
        [12.2],
        marker="*",
        s=240,
        color=col["pink"],
        edgecolors=col["pink"],
        linewidths=0.4,
        zorder=5,
    )
    ax_c.set_xlim(-0.10, 1.10)
    ax_c.set_ylim(-2.5, 45.0)
    ax_c.set_xticks([0, 0.25, 0.50, 0.75, 1.00])
    ax_c.set_xticklabels(["0", "0.25", "0.50", "0.75", "1.00"])
    ax_c.set_yticks([0, 15, 30, 45])
    ax_c.set_xlabel(r"$(1 - x)\mathrm{S} - x\mathrm{I}$ 中 $x$ 值", fontsize=10.5, labelpad=4)
    ax_c.set_ylabel("形成能 (meV/atom)", fontsize=10.5, labelpad=5)

    handles_c = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["blue"], markeredgecolor="none", markersize=5.4, label="构型样本"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#000000", markeredgecolor="none", markersize=5.2, label="端元组成"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor=col["pink"], markeredgecolor=col["pink"], markersize=11.0, label=r"$\mathrm{S_{9.6}I}$"),
    ]
    ax_c.legend(
        handles=handles_c,
        loc="upper right",
        frameon=False,
        fontsize=9.0,
        handletextpad=0.35,
        labelspacing=0.38,
        borderaxespad=0.35,
    )

    # ---------------- Panel d: XANES edges ----------------
    (es, ys_s, ys_si), (ei, yi_i2, yi_si) = _synth_panel_d(rng)
    for ax in (ax_d1, ax_d2):
        _style_axis(ax)
        ax.set_yticks([])

    ax_d1.plot(es, ys_s, color=col["gold"], lw=1.6, label=r"$\mathrm{S}$")
    ax_d1.plot(es, ys_si, color=col["pink"], lw=1.6, label=r"$\mathrm{S_{9.3}I}$")
    ax_d1.set_xlim(2466, 2484)
    ax_d1.set_ylim(0.0, 1.05)
    ax_d1.set_xticks([2470, 2475, 2480])
    ax_d1.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax_d1.text(0.97, 0.08, r"$\mathrm{S}$, K 边", transform=ax_d1.transAxes, ha="right", va="bottom", fontsize=9.6)
    ax_d1.legend(
        loc="upper left",
        frameon=False,
        fontsize=9.2,
        handlelength=1.35,
        handletextpad=0.5,
        labelspacing=0.28,
        borderaxespad=0.25,
    )

    ax_d2.plot(ei, yi_i2, color=col["cyan"], lw=1.55, label=r"$\mathrm{I_2}$")
    ax_d2.plot(ei, yi_si, color=col["pink"], lw=1.55, label=r"$\mathrm{S_{9.3}I}$")
    ax_d2.set_xlim(4844, 4885)
    ax_d2.set_ylim(0.0, 1.05)
    ax_d2.set_xticks([4850, 4860, 4870, 4880])
    ax_d2.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax_d2.set_xlabel("能量 (eV)", fontsize=10.5, labelpad=4)
    ax_d2.text(0.97, 0.08, r"$\mathrm{I}$, $\mathrm{L_2}$ 边", transform=ax_d2.transAxes, ha="right", va="bottom", fontsize=9.6)
    ax_d2.legend(
        loc="upper left",
        frameon=False,
        fontsize=9.2,
        handlelength=1.35,
        handletextpad=0.5,
        labelspacing=0.28,
        borderaxespad=0.25,
    )
    fig.text(0.029, 0.270, "强度 (a.u.)", rotation=90, ha="center", va="center", fontsize=10.5)

    # ---------------- Panel e: I-V fit ----------------
    i_data = np.array([-7.8e-6, -5.2e-6, -2.6e-6])
    v_data = np.array([0.60, 0.40, 0.20])
    i_line = np.linspace(-7.8e-6, -2.6e-6, 50)
    slope, intercept = np.polyfit(i_data, v_data, 1)
    v_line = slope * i_line + intercept

    _style_axis(ax_e)
    ax_e.plot(i_line, v_line, color=col["pink"], lw=1.55, zorder=2, label="拟合曲线")
    ax_e.scatter(i_data, v_data, color=col["dot"], s=48, edgecolors="none", zorder=3, label="实测数据")
    ax_e.set_xlim(-9.8e-6, -0.6e-6)
    ax_e.set_ylim(0.155, 0.645)
    ax_e.set_xticks([-9e-6, -6e-6, -3e-6])
    ax_e.set_xticklabels(
        [
            r"$-9 \times 10^{-6}$",
            r"$-6 \times 10^{-6}$",
            r"$-3 \times 10^{-6}$",
        ]
    )
    ax_e.set_yticks([0.2, 0.3, 0.4, 0.5, 0.6])
    ax_e.set_xlabel("电流 (A)", fontsize=10.5, labelpad=4)
    ax_e.set_ylabel("电压 (V)", fontsize=10.5, labelpad=5)

    ax_e.text(
        0.04,
        0.09,
        r"$5.9 \times 10^{-7}\ \mathrm{S\,cm^{-1}}$",
        transform=ax_e.transAxes,
        ha="left",
        va="bottom",
        fontsize=9.6,
    )
    handles_e = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["dot"], markeredgecolor="none", markersize=6.4, label="实测数据"),
        Line2D([0], [0], color=col["pink"], lw=1.6, label="拟合曲线"),
    ]
    ax_e.legend(
        handles=handles_e,
        loc="upper right",
        frameon=False,
        fontsize=9.2,
        handlelength=1.45,
        handletextpad=0.5,
        labelspacing=0.45,
        borderaxespad=0.35,
    )

    # ---------------- Panel f: Projected DOS ----------------
    e_dos, dos_s, dos_i = _synth_panel_f()
    _style_axis(ax_f)
    ax_f.fill_between(e_dos, -dos_s, dos_s, color=col["gold"], alpha=0.80, lw=0, zorder=2)
    ax_f.fill_between(e_dos, -dos_i, dos_i, color=col["cyan"], alpha=0.72, lw=0, zorder=3)
    ax_f.plot(e_dos, np.zeros_like(e_dos), color=col["cyan"], lw=0.9, zorder=4)
    ax_f.axvline(0.0, color="#111111", ls=(0, (5, 4)), lw=0.95, zorder=5)

    ax_f.set_xlim(-0.72, 4.00)
    ax_f.set_ylim(-40.0, 40.0)
    ax_f.set_xticks([0, 1, 2, 3, 4])
    ax_f.set_yticks([-40, -20, 0, 20, 40])
    ax_f.set_xlabel(r"$E - E_\mathrm{f}$ (eV)", fontsize=10.5, labelpad=4)
    ax_f.set_ylabel("态密度", fontsize=10.5, labelpad=5)

    ax_f.text(0.82, 11.2, r"$E_\mathrm{g} = 1.65\ \mathrm{eV}$", ha="center", va="bottom", fontsize=9.8, zorder=6)

    handles_f = [
        Line2D([0], [0], color=col["gold"], lw=1.9, label=r"$\mathrm{S}$"),
        Line2D([0], [0], color=col["cyan"], lw=1.9, label=r"$\mathrm{I}$"),
    ]
    ax_f.legend(
        handles=handles_f,
        loc="upper right",
        frameon=False,
        fontsize=9.4,
        handlelength=1.25,
        handletextpad=0.5,
        labelspacing=0.35,
        borderaxespad=0.35,
    )

    # ---------------- Nature panel letters (a-f) ----------------
    panel_labels = [
        (0.010, 0.975, "a"),
        (0.352, 0.975, "b"),
        (0.692, 0.975, "c"),
        (0.010, 0.478, "d"),
        (0.352, 0.478, "e"),
        (0.692, 0.478, "f"),
    ]
    for px, py, letter in panel_labels:
        fig.text(px, py, letter, fontsize=12.5, fontweight="bold", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
