# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.ticker import LogLocator, NullFormatter, FixedLocator, FixedFormatter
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


def _resolve_colors_and_cmap():
    default_lines = ["#D4444A", "#F3913E", "#52A35E", "#3F88B8"]
    has_pal_override = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap_override = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal_override:
        pal = get_palette("auto")
        if len(pal) >= 4:
            line_colors = list(pal[:4])
        else:
            line_colors = [pal[i % len(pal)] for i in range(4)]
    else:
        line_colors = default_lines

    if has_cmap_override:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        overlay_blue = "#FFFFFF"
    elif has_pal_override:
        pal = get_palette("auto")
        if len(pal) >= 3:
            cmap = LinearSegmentedColormap.from_list("custom_seq", ["#0C1420", pal[0], pal[1], pal[2], "#F7F9FB"])
        else:
            cmap = plt.get_cmap("viridis")
        overlay_blue = "#101828"
    else:
        cmap = plt.get_cmap("magma")
        overlay_blue = "#1C2CFF"

    return line_colors, cmap, overlay_blue


def _build_panel_a_data(rng):
    # Curve (I): red, x in [0, 21.1]
    def f1(x):
        base = (
            0.96
            - 0.27 * np.exp(-((x - 5.9) / 3.4) ** 2)
            - 0.04 * (x / 21.0)
            + 0.07 * np.exp(-((x - 12.2) / 3.2) ** 2)
        )
        dx = np.maximum(x - 12.8, 0.0)
        tail = np.exp(-((dx / 8.2) ** 1.32))
        return base * (0.28 + 0.72 * tail)

    x1 = np.linspace(0.0, 21.1, 460)
    y1 = np.clip(f1(x1) * (1.0 + rng.normal(0.0, 0.030, size=x1.size)), 0.05, 1.05)
    err1 = [
        (2.1, float(f1(np.array([2.1]))[0]), 1.05, 0.045),
        (8.8, float(f1(np.array([8.8]))[0]), 0.90, 0.055),
        (15.5, float(f1(np.array([15.5]))[0]), 0.85, 0.065),
    ]

    # Curve (II): orange, x in [0, 20.9]
    def f2(x):
        val = (
            0.57 * np.exp(-((np.maximum(x, 0.0) / 3.1) ** 1.45))
            + 0.19 * np.exp(-((x - 12.0) / 5.0) ** 2)
            + 0.205
            + 0.105 * np.exp(-((x / 7.5) ** 2))
        )
        dx = np.maximum(x - 12.2, 0.0)
        val = val * np.exp(-((dx / 15.2) ** 1.25))
        # normalize so f2(0) == 0.88
        ref0 = 0.57 + 0.19 * np.exp(-((12.0 / 5.0) ** 2)) + 0.205 + 0.105
        return val * (0.88 / ref0)

    x2 = np.linspace(0.0, 20.9, 460)
    y2 = np.clip(f2(x2) * (1.0 + rng.normal(0.0, 0.030, size=x2.size)), 0.05, 1.0)
    err2 = [
        (5.4, float(f2(np.array([5.4]))[0]), 0.80, 0.068),
        (12.1, float(f2(np.array([12.1]))[0]), 0.78, 0.052),
        (18.7, float(f2(np.array([18.7]))[0]), 1.05, 0.035),
    ]

    # Curve (III): green, x in [0, 20.7]
    def f3(x):
        dx = np.maximum(x - 10.5, 0.0)
        left = 0.214 - 0.0024 * x + 0.005 * np.exp(-((x - 9.8) / 3.5) ** 2)
        right = 0.191 * np.exp(-((dx / 10.3) ** 1.72))
        return np.where(x <= 10.5, left, right)

    x3 = np.linspace(0.0, 20.7, 460)
    y3 = np.clip(f3(x3) * (1.0 + rng.normal(0.0, 0.016, size=x3.size)), 0.05, 0.35)
    err3 = [
        (2.1, float(f3(np.array([2.1]))[0]), 0.90, 0.032),
        (8.8, float(f3(np.array([8.8]))[0]), 0.90, 0.038),
        (15.5, float(f3(np.array([15.5]))[0]), 0.95, 0.062),
    ]

    # Curve (IV): blue, x in [0, 18.9]
    def f4(x):
        xp = np.maximum(x, 0.0)
        val = (
            0.105 / (1.0 + (xp / 3.45) ** 2.48)
            + 0.0135 / (1.0 + np.exp((xp - 13.3) / 1.15))
            + 0.0118
        )
        ref0 = 0.105 + 0.0135 / (1.0 + np.exp(-13.3 / 1.15)) + 0.0118
        return val * (0.123 / ref0)

    x4 = np.linspace(0.0, 18.9, 430)
    y4 = np.clip(f4(x4) * (1.0 + rng.normal(0.0, 0.026, size=x4.size)), 0.008, 0.2)
    err4 = [
        (2.1, float(f4(np.array([2.1]))[0]), 0.95, 0.038),
        (8.8, float(f4(np.array([8.8]))[0]), 0.98, 0.048),
        (15.5, float(f4(np.array([15.5]))[0]), 0.98, 0.055),
    ]

    return (
        (x1, y1, err1),
        (x2, y2, err2),
        (x3, y3, err3),
        (x4, y4, err4),
    )


def _make_col_b_panel(row_idx, rng):
    ny, nx = 220, 180
    theta = np.linspace(0.0, 23.0, nx)
    order = np.linspace(10.0, 48.0, ny)
    T, N = np.meshgrid(theta, order)

    # Slight harmonic fringe spacing increasing slightly with order
    freq_n = 2.0 * np.pi / (1.16 + 0.005 * (N - 10.0))
    phase_bend = 0.0042 * (T ** 1.60) * (0.4 + 0.025 * (N - 10.0))
    fringes = 0.5 + 0.5 * np.cos(freq_n * (N + 0.15 * row_idx) + phase_bend)
    fringes = 0.34 + 0.66 * (fringes ** 1.35)

    # Slow envelope + subtle beam streaks
    if row_idx == 0:
        env = np.exp(-((np.abs(N - 28.5) / 13.8) ** 2.2)) * (0.86 - 0.19 * (T / 23.0) ** 1.4)
        mod = 1.0 + 0.18 * np.sin(0.55 * T + 0.1) + 0.10 * np.cos(0.95 * T - 0.3)
        streak = 0.12 * gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=(2.2, 8.0))
        img = np.clip(env * fringes * mod * 0.72 + streak * env + 0.018, 0.01, 0.98)
        # Sharp dark borders at very top/bottom
        img *= np.clip((N - 10.5) / 4.2, 0.06, 1.0) * np.clip((47.5 - N) / 4.8, 0.12, 1.0)
        line = (
            23.0
            - 3.0 * np.exp(-((theta - 1.4) / 1.5) ** 2)
            + 8.2 * np.exp(-((theta - 8.0) / 2.2) ** 2)
            + 3.0 * np.exp(-((theta - 12.2) / 1.8) ** 2)
            + 9.5 * np.exp(-((theta - 18.2) / 2.5) ** 2)
            + 0.45 * np.sin(0.8 * theta)
        )
    elif row_idx == 1:
        env = np.exp(-((np.abs(N - 29.0) / 14.2) ** 2.2)) * (0.88 - 0.24 * (T / 23.0) ** 1.6)
        mod = 1.0 + 0.20 * np.cos(0.45 * T + 1.2) + 0.12 * np.sin(0.25 * N)
        streak = 0.13 * gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=(2.0, 7.5))
        img = np.clip(env * fringes * mod * 0.78 + streak * env + 0.016, 0.01, 0.98)
        img *= np.clip((N - 10.4) / 4.0, 0.06, 1.0) * np.clip((47.6 - N) / 4.5, 0.12, 1.0)
        img *= np.clip(1.0 - 0.55 * np.clip((T - 13.0) / 10.0, 0.0, 1.0) * np.clip((N - 31.0) / 15.0, 0.0, 1.0), 0.12, 1.0)
        line = (
            25.8
            + 2.8 * np.exp(-((theta - 4.8) / 2.8) ** 2)
            - 5.0 * np.exp(-((theta - 12.3) / 2.7) ** 2)
            + 3.8 * np.exp(-((theta - 18.5) / 2.5) ** 2)
            + 0.4 * np.cos(1.1 * theta)
        )
    elif row_idx == 2:
        env = np.exp(-((np.abs(N - 26.5) / 14.5) ** 2.0)) * (0.90 - 0.30 * (T / 23.0) ** 1.5)
        mod = 1.0 + 0.24 * np.exp(-((N - 22.0) / 6.0) ** 2) * (1.0 - 0.4 * T / 23.0)
        streak = 0.10 * gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=(1.8, 7.0))
        img = np.clip(env * fringes * mod * 0.76 + streak * env + 0.015, 0.01, 0.98)
        img *= np.clip((N - 10.4) / 3.5, 0.06, 1.0) * np.clip((47.6 - N) / 4.8, 0.10, 1.0)
        # Stronger upper fringe contrast like row 3 of reference
        top_boost = 1.0 + 0.32 * np.exp(-((N - 21.0) / 7.0) ** 2) * (0.4 + 0.6 * fringes)
        img = np.clip(img * top_boost, 0.01, 0.98)
        line = (
            22.0
            - 2.2 * np.exp(-((theta - 2.0) / 2.0) ** 2)
            + 12.0 / (1.0 + np.exp(-(theta - 8.2) / 1.9))
            - 3.8 * np.exp(-((theta - 21.0) / 3.2) ** 2)
            + 0.35 * np.sin(0.95 * theta)
        )
    else:
        # Row 4: crisp bright horizontal fringes in top strip only, pitch black below
        upper_env = np.exp(-((N - 17.5) / 6.8) ** 2.0) * (1.0 / (1.0 + np.exp((T - 13.5 - 0.25 * (24.0 - N)) / 3.8)))
        lower_fade = 0.018 * np.exp(-((N - 31.0) / 13.0) ** 2) * (1.0 / (1.0 + np.exp((T - 5.5) / 3.2)))
        high_fringes = 0.20 + 0.80 * (0.5 + 0.5 * np.cos(freq_n * 1.15 * N + 0.002 * T ** 1.5)) ** 1.6
        img = np.clip(upper_env * high_fringes * 0.92 + lower_fade, 0.01, 0.98)
        # Dark blue-ish grainy speckle in the bottom-left/middle
        speck = np.abs(rng.normal(0.0, 0.0085, (ny, nx))) * np.clip(1.0 - 0.45 * T / 23.0, 0.2, 1.0)
        img = np.clip(img + speck, 0.01, 0.98)
        img *= np.clip((N - 10.2) / 1.8, 0.08, 1.0)
        line = (
            23.4
            + 16.2 / (1.0 + np.exp(-(theta - 6.8) / 2.9))
            + 0.65 * np.sin(1.2 * theta)
        )

    # Subtle realistic shot noise
    noise = rng.normal(0.0, 0.018 if row_idx < 3 else 0.004, (ny, nx))
    img = np.clip(img + noise * np.sqrt(img), 0.01, 0.99)
    return theta, order, img, line


def _make_col_c_panel(row_idx, rng):
    ny, nx = 180, 140
    theta = np.linspace(0.0, 20.5, nx)
    order = np.linspace(10.0, 48.0, ny)
    T, N = np.meshgrid(theta, order)

    # Mottled warm cream-peach horizontal interference ripples
    raw = rng.normal(0.0, 1.0, (ny, nx))
    rip_h = gaussian_filter(raw, sigma=(1.2, 9.5))
    rip_m = gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=(2.4, 16.0))
    rip_h /= np.std(rip_h) + 1e-9
    rip_m /= np.std(rip_m) + 1e-9

    if row_idx == 0:
        img = 0.67 + 0.14 * rip_h + 0.07 * rip_m + 0.03 * np.cos(0.45 * N + 0.2 * T)
        img = np.clip(img, 0.30, 0.98)
        line = 0.77 + 0.18 * np.sin(2.0 * np.pi * (theta - 3.6) / 6.7)
        line = np.clip(line, 0.56, 0.96)
    elif row_idx == 1:
        img = 0.70 + 0.15 * rip_h + 0.09 * rip_m + 0.04 * np.sin(0.38 * N - 0.12 * T)
        img = np.clip(img, 0.28, 0.98)
        line = 0.56 + 0.36 * np.sin(2.0 * np.pi * (theta - 3.2) / 9.1)
    elif row_idx == 2:
        img = 0.84 + 0.07 * rip_h + 0.05 * rip_m + 0.025 * np.cos(0.5 * N)
        img = np.clip(img, 0.55, 0.99)
        line = 0.81 + 0.075 * np.sin(2.0 * np.pi * (theta - 1.2) / 6.4)
    else:
        grad = 1.0 - 0.58 * ((T / 20.5) ** 1.15)
        img = grad * (0.94 - 0.04 * ((N - 10.0) / 38.0)) + 0.015 * rip_m
        img = np.clip(img, 0.25, 0.99)
        line = 0.96 - 0.72 * ((theta / 20.5) ** 1.65)

    return theta, order, img, line


def _make_col_d_panel(row_idx):
    # Subtle discrete vertical bins matching reference column d
    ny, nx = 160, 26
    theta = np.linspace(0.0, 20.5, nx)
    order = np.linspace(10.0, 48.0, ny)
    T, N = np.meshgrid(theta, order)

    # Cutoff curve: higher order -> smaller divergence angle
    # t_edge increases upward toward n=10
    if row_idx == 0:
        t_edge = 5.6 + 15.0 * np.clip((43.0 - N) / 33.0, 0.0, 1.0) ** 1.55
        width = 1.15 + 1.25 * np.clip((43.0 - N) / 33.0, 0.0, 1.0)
        line_t = np.linspace(0.0, 20.5, 220)
        line = 1.0 / (1.0 + np.exp((line_t - 7.6) / 0.85))
    elif row_idx == 1:
        t_edge = 5.2 + 15.2 * np.clip((43.0 - N) / 33.0, 0.0, 1.0) ** 1.65
        width = 1.15 + 1.15 * np.clip((43.0 - N) / 33.0, 0.0, 1.0)
        line_t = np.linspace(0.0, 20.5, 220)
        line = 1.0 / (1.0 + np.exp((line_t - 6.7) / 0.85))
    elif row_idx == 2:
        t_edge = 3.2 + 15.8 * np.clip((44.0 - N) / 34.0, 0.0, 1.0) ** 1.75
        width = 1.15 + 1.25 * np.clip((44.0 - N) / 34.0, 0.0, 1.0)
        line_t = np.linspace(0.0, 20.5, 220)
        line = 1.0 / (1.0 + np.exp((line_t - 4.4) / 0.82))
    else:
        t_edge = 2.0 + 9.2 * np.clip((42.0 - N) / 32.0, 0.0, 1.0) ** 1.75
        width = 1.10 + 1.25 * np.clip((42.0 - N) / 32.0, 0.0, 1.0)
        line_t = np.linspace(0.0, 20.5, 220)
        line = 1.0 / (1.0 + np.exp((line_t - 2.6) / 0.72))

    # Smooth log-domain cutoff mapped back to linear [0.01, 1.0]
    log_val = -2.25 / (1.0 + np.exp(-(T - t_edge) / width)) - 0.01
    # Slight smooth plateau on left side
    img = np.clip(10.0 ** log_val, 0.008, 0.99)
    return theta, order, img, line_t, line


def main():
    rng = np.random.default_rng(42)
    line_colors, cmap, overlay_blue = _resolve_colors_and_cmap()

    # Exact reference aspect ratio: 1818 x 945 => 1.9238
    fig = plt.figure(figsize=(11.54, 6.0), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches='tight'
    fig.text(0.002, 0.002, " ", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, " ", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Panel a (left half)
    ax_a = fig.add_axes([0.070, 0.125, 0.358, 0.680])
    curves = _build_panel_a_data(rng)
    legend_labels = [
        r"(I) $(1.2 \pm 1) \times 10^{21}\ \mathrm{W\,cm^{-2}}$",
        r"(II) $(7.6 \pm 0.5) \times 10^{20}\ \mathrm{W\,cm^{-2}}$",
        r"(III) $(1.8 \pm 0.5) \times 10^{20}\ \mathrm{W\,cm^{-2}}$",
        r"(IV) $(7.5 \pm 0.5) \times 10^{18}\ \mathrm{W\,cm^{-2}}$",
    ]
    # Reorder legend to match reference 2-col row-major:
    # row 1: (I)  (III)
    # row 2: (II) (IV)
    handles = []
    for (x, y, errs), col, lbl in zip(curves, line_colors, legend_labels):
        (h,) = ax_a.plot(x, y, color=col, lw=1.45, solid_capstyle="round", label=lbl)
        handles.append(h)
        for ex, ey, xerr, yerr_log in errs:
            ylo = ey * (10.0 ** (-yerr_log))
            yhi = ey * (10.0 ** (yerr_log))
            ax_a.plot([ex - xerr, ex + xerr], [ey, ey], color=col, lw=1.7, solid_capstyle="round", zorder=5)
            ax_a.plot([ex, ex], [ylo, yhi], color=col, lw=1.7, solid_capstyle="round", zorder=5)

    ax_a.set_yscale("log")
    ax_a.set_xlim(0.0, 23.0)
    ax_a.set_ylim(0.0082, 1.35)
    ax_a.set_xticks([0, 5, 10, 15, 20])
    ax_a.set_xticklabels(["0", "5", "10", "15", "20"], fontsize=9.8, color="#1A1A1A")
    ax_a.yaxis.set_major_locator(LogLocator(base=10.0, numticks=5))
    ax_a.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
    ax_a.yaxis.set_minor_formatter(NullFormatter())
    ax_a.set_yticks([1e-2, 1e-1, 1e0])
    ax_a.set_yticklabels([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$"], fontsize=9.8, color="#1A1A1A")
    ax_a.set_xlabel(r"发散角，$\theta$ (mrad)", fontsize=10.8, labelpad=6, color="#1A1A1A")
    ax_a.set_ylabel("归一化信号强度", fontsize=10.8, labelpad=5, color="#1A1A1A")

    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.75)
    ax_a.spines["bottom"].set_linewidth(0.75)
    ax_a.spines["left"].set_color("#222222")
    ax_a.spines["bottom"].set_color("#222222")
    ax_a.tick_params(axis="both", which="major", direction="out", length=5.0, width=0.75, color="#222222", pad=4)
    ax_a.tick_params(axis="y", which="minor", direction="out", length=2.8, width=0.55, color="#333333")

    # Legend above panel a (2 rows x 2 cols, ordered (I),(II) on left, (III),(IV) on right)
    leg = fig.legend(
        handles=[handles[0], handles[1], handles[2], handles[3]],
        labels=[legend_labels[0], legend_labels[1], legend_labels[2], legend_labels[3]],
        loc="upper left",
        bbox_to_anchor=(0.008, 0.935),
        ncol=2,
        frameon=False,
        handlelength=1.4,
        handletextpad=0.45,
        columnspacing=0.9,
        labelspacing=0.42,
        fontsize=9.1,
    )
    for line_h in leg.get_lines():
        line_h.set_linewidth(1.85)

    # Panel labels a, b, c, d (bold lowercase Nature style, cleanly above titles)
    fig.text(0.011, 0.962, "a", fontsize=12.8, fontweight="bold", va="center", ha="left", color="#0A0A0A")

    # Grid geometry for panels b, c, d (3 cols x 4 rows)
    col_x = [0.502, 0.631, 0.760]
    col_w = 0.114
    row_h = 0.158
    row_gap = 0.045
    bottom_y = 0.125
    row_y = [bottom_y + (3 - r) * (row_h + row_gap) for r in range(4)]

    fig.text(col_x[0] - 0.002, 0.962, "b", fontsize=12.8, fontweight="bold", va="center", ha="left", color="#0A0A0A")
    fig.text(col_x[1] - 0.002, 0.962, "c", fontsize=12.8, fontweight="bold", va="center", ha="left", color="#0A0A0A")
    fig.text(col_x[2] - 0.002, 0.962, "d", fontsize=12.8, fontweight="bold", va="center", ha="left", color="#0A0A0A")

    b_titles = [
        r"层厚 = 1.5 $\mu$m",
        r"层厚 = 0.8 $\mu$m",
        r"层厚 = 0.8 $\mu$m",
        r"层厚 = 0.2 $\mu$m",
    ]
    c_titles = [
        r"$\Delta z = 0.63\ \mu\mathrm{m}$",
        r"$\Delta z = 0.60\ \mu\mathrm{m}$",
        r"$\Delta z = 0.51\ \mu\mathrm{m}$",
        r"$\Delta z = 0.33\ \mu\mathrm{m}$",
    ]
    d_titles = [
        r"$\Delta z = 0\ \mu\mathrm{m}$",
        r"$\Delta z = 0\ \mu\mathrm{m}$",
        r"$\Delta z = 0\ \mu\mathrm{m}$",
        r"$\Delta z = 0\ \mu\mathrm{m}$",
    ]

    norm = LogNorm(vmin=1e-2, vmax=1.0)
    last_im = None

    for r in range(4):
        # Column b
        ax_b = fig.add_axes([col_x[0], row_y[r], col_w, row_h])
        tb, ob, imb, line_b = _make_col_b_panel(r, rng)
        last_im = ax_b.imshow(
            imb,
            extent=[0.0, 23.0, 48.0, 10.0],
            aspect="auto",
            origin="upper",
            cmap=cmap,
            norm=norm,
            interpolation="nearest",
        )
        ax_b.plot(tb, line_b, color="#FFFFFF", lw=1.35, ls=(0, (3.2, 2.0)), zorder=4)
        ax_b.set_title(b_titles[r], fontsize=9.8, pad=4.0, color="#1A1A1A")
        ax_b.set_yticks([20, 40])
        ax_b.set_yticklabels(["20", "40"], fontsize=9.5, color="#1A1A1A")
        ax_b.set_xticks([0, 20])
        if r == 3:
            ax_b.set_xticklabels(["0", "20"], fontsize=9.5, color="#1A1A1A")
            ax_b.set_xlabel(r"$\theta$ (mrad)", fontsize=10.3, labelpad=4, color="#1A1A1A")
        else:
            ax_b.set_xticklabels([])
            ax_b.tick_params(axis="x", which="both", bottom=False)
        ax_b.tick_params(axis="both", which="major", direction="out", length=3.8, width=0.7, color="#222222", pad=3)
        for sp in ax_b.spines.values():
            sp.set_linewidth(0.7)
            sp.set_color("#222222")

        # Column c
        ax_c = fig.add_axes([col_x[1], row_y[r], col_w, row_h])
        tc, oc, imc, line_c = _make_col_c_panel(r, rng)
        ax_c.imshow(
            imc,
            extent=[0.0, 20.5, 48.0, 10.0],
            aspect="auto",
            origin="upper",
            cmap=cmap,
            norm=norm,
            interpolation="nearest",
        )
        ax_c.set_title(c_titles[r], fontsize=9.8, pad=4.0, color="#1A1A1A")
        ax_c.set_yticks([])
        ax_c.set_xticks([0, 10, 20])
        if r == 3:
            ax_c.set_xticklabels(["0", "10", "20"], fontsize=9.5, color="#1A1A1A")
            ax_c.set_xlabel(r"$\theta$ (mrad)", fontsize=10.3, labelpad=4, color="#1A1A1A")
        else:
            ax_c.set_xticklabels([])
            ax_c.tick_params(axis="x", which="both", bottom=False)
        ax_c.tick_params(axis="x", which="major", direction="out", length=3.8, width=0.7, color="#222222", pad=3)
        for sp in ax_c.spines.values():
            sp.set_linewidth(0.7)
            sp.set_color("#222222")
        ax_c_twin = ax_c.twinx()
        ax_c_twin.plot(tc, line_c, color=overlay_blue, lw=1.2, ls=(0, (3.2, 1.8)), zorder=4)
        ax_c_twin.set_ylim(-0.22, 1.48)
        ax_c_twin.set_yticks([])
        for sp in ax_c_twin.spines.values():
            sp.set_visible(False)

        # Column d
        ax_d = fig.add_axes([col_x[2], row_y[r], col_w, row_h])
        td, od, imd, line_td, line_d = _make_col_d_panel(r)
        ax_d.imshow(
            imd,
            extent=[0.0, 20.5, 48.0, 10.0],
            aspect="auto",
            origin="upper",
            cmap=cmap,
            norm=norm,
            interpolation="nearest",
        )
        ax_d.set_title(d_titles[r], fontsize=9.8, pad=4.0, color="#1A1A1A")
        ax_d.set_yticks([])
        ax_d.set_xticks([0, 10, 20])
        if r == 3:
            ax_d.set_xticklabels(["0", "10", "20"], fontsize=9.5, color="#1A1A1A")
            ax_d.set_xlabel(r"$\theta$ (mrad)", fontsize=10.3, labelpad=4, color="#1A1A1A")
        else:
            ax_d.set_xticklabels([])
            ax_d.tick_params(axis="x", which="both", bottom=False)
        ax_d.tick_params(axis="x", which="major", direction="out", length=3.8, width=0.7, color="#222222", pad=3)
        for sp in ax_d.spines.values():
            sp.set_linewidth(0.7)
            sp.set_color("#222222")
        ax_d_twin = ax_d.twinx()
        ax_d_twin.plot(line_td, line_d, color=overlay_blue, lw=1.2, ls=(0, (3.2, 1.8)), zorder=4)
        ax_d_twin.set_ylim(-0.22, 1.48)
        ax_d_twin.set_yticks([0, 1])
        ax_d_twin.set_yticklabels(["0", "1"], fontsize=9.5, color="#1A1A1A")
        ax_d_twin.tick_params(axis="y", which="major", direction="out", length=3.8, width=0.7, color="#222222", pad=3)
        for sp in ax_d_twin.spines.values():
            sp.set_visible(False)

    # Shared vertical labels for columns b and d
    mid_y = 0.5 * (row_y[3] + row_y[0] + row_h)
    fig.text(0.460, mid_y, "谐波阶次", rotation=90, va="center", ha="center", fontsize=10.8, color="#1A1A1A")
    fig.text(0.908, mid_y, r"截面轮廓 ($n = 30$)", rotation=90, va="center", ha="center", fontsize=10.5, color="#1A1A1A")

    # Colorbar centered vertically on far right
    cax = fig.add_axes([0.933, mid_y - 0.145, 0.011, 0.290])
    cb = fig.colorbar(last_im, cax=cax)
    cb.ax.yaxis.set_major_locator(FixedLocator([1e-2, 1e-1, 1e0]))
    cb.ax.yaxis.set_major_formatter(FixedFormatter([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$"]))
    cb.ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
    cb.ax.yaxis.set_minor_formatter(NullFormatter())
    cb.ax.tick_params(axis="y", which="major", direction="out", length=3.5, width=0.7, labelsize=9.2, pad=3, color="#222222")
    cb.ax.tick_params(axis="y", which="minor", direction="out", length=2.0, width=0.5, color="#333333")
    cb.outline.set_linewidth(0.7)
    cb.outline.set_edgecolor("#222222")
    cb.set_label("归一化信号强度", fontsize=10.3, labelpad=6, color="#1A1A1A")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
