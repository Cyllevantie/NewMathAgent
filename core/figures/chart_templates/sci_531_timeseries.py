# -*- coding: utf-8 -*-
"""
Replication of d00531 (multi-panel dual-axis hydrological time series & error statistics)
Chinese-localized, standalone pure Matplotlib script with theme recolor hook.
"""
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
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
    """Return color dict; switch visibly when theme recolor env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or cus_env or cmap_env)
    if not recolor:
        return {
            "recolor": False,
            "line": "#141414",
            "bar_fill": "#A9E0F2",
            "bar_edge": "#8CC4D6",
            "cum": "#9E9E9E",
            "cum_axis": "#8E8E8E",
            "treat": "#B84747",
            "zero": "#888888",
            "err": "#1E1E1E",
            "err_face": "#FFFFFF",
            "star": "#111111",
            "treat_txt": "#7A7A7A",
            "legend_edge": "#333333",
        }

    # Pull palette from framework helper
    pal = []
    if pal_env or cus_env:
        try:
            pal = list(get_palette("auto"))
        except Exception:
            pal = []
    if not pal and cmap_env:
        try:
            cm = plt.get_cmap(cmap_env)
            pal = [matplotlib.colors.to_hex(cm(v)) for v in (0.15, 0.40, 0.65, 0.85, 0.05)]
        except Exception:
            pal = []
    if len(pal) < 4:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]

    c_line = pal[0]
    c_bar = pal[1]
    c_cum = pal[3] if len(pal) > 3 else pal[2]
    c_treat = pal[2]
    c_err = pal[0]

    return {
        "recolor": True,
        "line": c_line,
        "bar_fill": c_bar,
        "bar_edge": c_cum,
        "cum": c_cum,
        "cum_axis": c_cum,
        "treat": c_treat,
        "zero": c_bar,
        "err": c_err,
        "err_face": "#FFFFFF",
        "star": c_cum,
        "treat_txt": c_treat,
        "legend_edge": c_cum,
    }


def _date_range(start_d, end_d):
    n = (end_d - start_d).days + 1
    return [start_d + timedelta(days=i) for i in range(n)]


def _monthly_aggregate(dates, values):
    """Return monthly bar centers (day offsets from dates[0]), widths, and means."""
    base = dates[0]
    buckets = {}
    for d, v in zip(dates, values):
        key = (d.year, d.month)
        buckets.setdefault(key, []).append(((d - base).days, v))
    centers, widths, means = [], [], []
    for key in sorted(buckets.keys()):
        pts = buckets[key]
        xs = [p[0] for p in pts]
        vs = [p[1] for p in pts]
        c = 0.5 * (xs[0] + xs[-1])
        w = max(xs[-1] - xs[0] + 0.6, 12.0) * 0.90
        centers.append(c)
        widths.append(w)
        means.append(float(np.mean(vs)))
    return np.array(centers), np.array(widths), np.array(means)


def _month_tick_positions(base_date, ym_list):
    pos, labels = [], []
    for y, m in ym_list:
        d = date(y, m, 1)
        pos.append((d - base_date).days)
        labels.append(f"{m}月\n{str(y)[2:]}")
    return pos, labels


def _synth_data():
    rng = np.random.default_rng(20250531)

    # Full period: 2022-05-15 to 2025-04-30
    d_start = date(2022, 5, 15)
    d_end = date(2025, 4, 30)
    dates_full = _date_range(d_start, d_end)
    n_full = len(dates_full)
    t_full = np.arange(n_full, dtype=float)
    doy = np.array([d.timetuple().tm_yday for d in dates_full], dtype=float)

    # Day fraction relative to calendar years
    yr_frac = np.array([d.year + (d.timetuple().tm_yday - 1) / 365.25 for d in dates_full])

    # --- Temperature (panel i) ---
    temp_season = 15.5 * np.sin(2.0 * np.pi * (doy - 108.0) / 365.25) + 1.8
    # Realistic autocorrelation for synoptic temperature swings
    eps_t = rng.normal(0.0, 2.8, size=n_full)
    temp_noise = np.zeros(n_full)
    for i in range(1, n_full):
        temp_noise[i] = 0.68 * temp_noise[i - 1] + eps_t[i]
    temp_daily = temp_season + temp_noise

    # Inject realistic winter cold snaps matching visual profile
    for (y, m, day, delta) in [
        (2022, 12, 22, -9.0),
        (2023, 2, 4, -17.0),
        (2023, 1, 29, -8.5),
        (2024, 1, 15, -6.5),
        (2024, 2, 2, -6.0),
        (2025, 1, 20, -9.5),
        (2025, 2, 16, -9.0),
    ]:
        idx = (date(y, m, day) - d_start).days
        if 0 <= idx < n_full:
            w = np.exp(-0.5 * ((t_full - idx) / 2.2) ** 2)
            temp_daily += delta * w

    temp_daily = np.clip(temp_daily, -32.2, 21.8)

    # --- Precipitation (panel h) ---
    # Intermittent storm arrivals with higher intensity in summer
    storm_prob = 0.34 + 0.08 * np.sin(2.0 * np.pi * (doy - 120.0) / 365.25)
    is_wet = rng.random(n_full) < storm_prob
    precip = np.zeros(n_full)
    wet_vals = rng.gamma(shape=0.75, scale=8.5, size=n_full)
    precip[is_wet] = wet_vals[is_wet]
    precip += rng.uniform(0.0, 0.8, size=n_full)

    # Targeted major storms to match reference visual spikes
    major_rain = [
        (2022, 6, 1, 28.0), (2022, 7, 19, 39.0), (2022, 8, 25, 24.0),
        (2022, 9, 14, 38.0), (2022, 10, 6, 36.0), (2022, 11, 11, 31.0),
        (2022, 12, 16, 26.0), (2023, 1, 4, 35.0), (2023, 2, 10, 31.0),
        (2023, 3, 24, 24.0), (2023, 4, 28, 39.0), (2023, 6, 2, 34.0),
        (2023, 7, 11, 74.0), (2023, 7, 21, 39.0), (2023, 8, 5, 34.0),
        (2023, 8, 17, 29.0), (2023, 9, 18, 25.0), (2023, 10, 21, 29.0),
        (2023, 11, 22, 26.0), (2023, 12, 18, 32.0), (2024, 1, 10, 38.0),
        (2024, 3, 9, 25.0), (2024, 4, 12, 26.0), (2024, 5, 28, 24.0),
        (2024, 7, 10, 107.0), (2024, 7, 24, 76.0), (2024, 8, 9, 92.0),
        (2024, 8, 21, 38.0), (2024, 9, 16, 25.0), (2024, 11, 18, 54.0),
        (2025, 3, 16, 21.0),
    ]
    for y, m, day, val in major_rain:
        idx = (date(y, m, day) - d_start).days
        if 0 <= idx < n_full:
            precip[idx] = max(precip[idx], val)

    # --- Discharge (panel g) ---
    # Quickflow + baseflow response to rainfall (suppressed slightly during deep winter freeze)
    freeze_factor = np.clip((temp_daily + 6.0) / 14.0, 0.25, 1.0)
    eff_rain = precip * (0.50 + 0.50 * freeze_factor)
    q_fast = np.zeros(n_full)
    q_slow = np.zeros(n_full)
    for i in range(1, n_full):
        q_fast[i] = 0.58 * q_fast[i - 1] + 0.056 * eff_rain[i]
        q_slow[i] = 0.93 * q_slow[i - 1] + 0.009 * eff_rain[i]
    discharge = 0.12 + q_fast + q_slow

    # Boost key storm hydrograph peaks to mirror reference g
    q_peaks = [
        (2022, 6, 3, 2.9), (2022, 10, 8, 2.4), (2022, 11, 13, 3.6),
        (2023, 1, 6, 6.2), (2023, 1, 25, 4.0), (2023, 3, 28, 3.4),
        (2023, 4, 29, 4.9), (2023, 7, 12, 11.4), (2023, 7, 22, 6.9),
        (2023, 7, 29, 6.3), (2023, 8, 6, 5.2), (2023, 11, 24, 3.6),
        (2023, 12, 20, 6.8), (2024, 1, 11, 3.3), (2024, 3, 10, 4.0),
        (2024, 7, 11, 14.2), (2024, 7, 25, 12.1), (2024, 8, 10, 9.6),
        (2024, 8, 22, 6.1), (2024, 11, 20, 7.6), (2025, 2, 22, 4.5),
        (2025, 3, 24, 4.2), (2025, 4, 5, 3.9),
    ]
    for y, m, day, peak in q_peaks:
        idx = (date(y, m, day) - d_start).days
        if 0 <= idx < n_full:
            for k in range(0, 8):
                if idx + k < n_full:
                    add = peak * np.exp(-k / 1.8)
                    discharge[idx + k] = max(discharge[idx + k], add)
    # Winter low-flow dampening in early 2025
    mask_w25 = (yr_frac >= 2025.00) & (yr_frac < 2025.14)
    discharge[mask_w25] *= 0.52

    # --- Post-treatment slice: 2023-07-01 to 2025-04-30 ---
    post_start = date(2023, 7, 1)
    i0 = (post_start - d_start).days
    dates_post = dates_full[i0:]
    q_post = discharge[i0:]
    t_post = np.arange(len(dates_post), dtype=float)
    doy_post = doy[i0:]
    yr_post = yr_frac[i0:]

    # Smooth seasonal signal for weathering excess export sensitivity
    # Peaks strongly in Jul-Aug 2023 and Jul-Aug 2024; near-zero in Jan-Mar
    w_season = (
        1.15 * np.exp(-0.5 * ((yr_post - 2023.56) / 0.14) ** 2)
        + 0.42 * np.exp(-0.5 * ((yr_post - 2023.82) / 0.16) ** 2)
        + 1.05 * np.exp(-0.5 * ((yr_post - 2024.57) / 0.13) ** 2)
        + 0.30 * np.exp(-0.5 * ((yr_post - 2024.78) / 0.14) ** 2)
        + 0.16
    )

    # Alkalinity export rate (panel d): t CO2 km^-2 yr^-1
    alk = q_post * (36.0 * w_season + rng.normal(0.0, 2.2, len(q_post)))
    alk *= 1.0 + 0.22 * np.sin(t_post / 17.0)
    alk = np.clip(alk, -20.0, 395.0)
    # Crisp storm spikes matching d
    alk_spikes = [
        (2023, 7, 12, 392.0), (2023, 7, 18, 255.0), (2023, 7, 29, 278.0),
        (2023, 8, 9, 205.0), (2023, 8, 19, 145.0), (2023, 12, 20, 215.0),
        (2024, 7, 11, 456.0), (2024, 7, 26, 368.0), (2024, 8, 9, 345.0),
        (2024, 8, 21, 165.0), (2024, 11, 20, 118.0),
    ]
    for y, m, day, val in alk_spikes:
        idx = (date(y, m, day) - post_start).days
        if 0 <= idx < len(alk):
            alk[idx] = val
    # Flat winter 2024 (Jan-Mar 24) and near-zero/slight negative spring 2025
    m_jan24 = (yr_post >= 2024.02) & (yr_post < 2024.22)
    alk[m_jan24] = np.clip(alk[m_jan24] * 0.10, -2.0, 14.0)
    m_25 = (yr_post >= 2025.02) & (yr_post < 2025.24)
    alk[m_25] = np.clip(alk[m_25] * 0.08, -2.0, 6.0)
    m_apr25 = yr_post >= 2025.24
    alk[m_apr25] = rng.normal(-4.5, 4.2, int(np.sum(m_apr25)))
    alk[(yr_post >= 2025.24) & (yr_post < 2025.27)] -= 16.0

    # Ca export rate (panel e): t km^-2 yr^-1
    ca = q_post * (16.5 * w_season + rng.normal(0.0, 1.1, len(q_post)))
    ca = np.clip(ca, -8.0, 175.0)
    ca_spikes = [
        (2023, 7, 12, 168.0), (2023, 7, 29, 134.0), (2023, 8, 9, 98.0),
        (2023, 12, 20, 152.0), (2024, 7, 11, 206.0), (2024, 7, 26, 175.0),
        (2024, 8, 9, 148.0), (2024, 11, 20, 72.0),
    ]
    for y, m, day, val in ca_spikes:
        idx = (date(y, m, day) - post_start).days
        if 0 <= idx < len(ca):
            ca[idx] = val
    ca[m_jan24] = np.clip(ca[m_jan24] * 0.25, 0.0, 22.0)
    ca[m_25] = np.clip(ca[m_25] * 0.14, -2.0, 9.0)
    # Distinct Apr 25 rebound visible in reference e
    ca[m_apr25] = 16.0 + 7.0 * np.sin(np.linspace(0, np.pi, int(np.sum(m_apr25)))) + rng.normal(0, 2.5, int(np.sum(m_apr25)))
    ca[m_apr25] = np.clip(ca[m_apr25], 2.0, 29.0)

    # Na export rate (panel f): t km^-2 yr^-1
    na = q_post * (0.56 * w_season + rng.normal(0.0, 0.048, len(q_post)))
    na = np.clip(na, -0.4, 5.9)
    na_spikes = [
        (2023, 7, 12, 6.08), (2023, 7, 22, 4.18), (2023, 7, 29, 4.25),
        (2023, 8, 9, 2.38), (2023, 12, 20, 2.72), (2024, 7, 11, 7.88),
        (2024, 7, 26, 5.20), (2024, 8, 9, 6.86), (2024, 11, 20, 2.95),
    ]
    for y, m, day, val in na_spikes:
        idx = (date(y, m, day) - post_start).days
        if 0 <= idx < len(na):
            na[idx] = val
    na[m_jan24] = np.clip(na[m_jan24] * 0.20, 0.0, 0.35)
    na[m_25] = rng.normal(-0.08, 0.07, int(np.sum(m_25)))
    na[(yr_post >= 2025.21) & (yr_post < 2025.25)] -= 0.16
    # Apr 25 rebound visible in reference f
    na[m_apr25] = 0.85 + 0.32 * np.sin(np.linspace(0, np.pi, int(np.sum(m_apr25)))) + rng.normal(0, 0.16, int(np.sum(m_apr25)))
    na[m_apr25] = np.clip(na[m_apr25], 0.2, 1.48)

    # Cumulative excess flux scaled to match reference right axes
    alk_cum = np.cumsum(alk)
    alk_cum = alk_cum / np.max(alk_cum) * 5.88
    ca_cum = np.cumsum(ca)
    ca_cum = ca_cum / np.max(ca_cum) * 3.04
    na_cum = np.cumsum(na)
    na_cum = na_cum / np.max(na_cum) * 0.0835

    # --- Row 1: Quarterly %c_EW estimates (mean, half-CI, significance) ---
    q_labels = [
        "7月\n22", "10月\n22", "1月\n23", "4月\n23",
        "7月\n23", "10月\n23", "1月\n24", "4月\n24",
        "7月\n24", "10月\n24", "1月\n25", "4月\n25",
    ]
    panel_a = (
        np.array([-1.3, 1.5, -1.5, 0.0, 16.5, 13.0, 0.5, 4.3, 14.8, 6.8, -2.8, -0.2]),
        np.array([3.6, 4.2, 3.4, 0.0, 3.1, 4.0, 3.0, 1.7, 3.2, 4.3, 3.4, 2.2]),
        {4: "***", 5: "***", 7: "***", 8: "***", 9: "**"},
    )
    panel_b = (
        np.array([-2.5, 2.3, -1.6, 0.0, 17.0, 12.6, 3.9, 8.3, 14.0, 9.0, -2.8, 5.5]),
        np.array([3.7, 3.9, 3.0, 0.0, 4.5, 4.2, 3.3, 1.9, 3.5, 4.4, 3.6, 2.5]),
        {4: "***", 5: "***", 6: "*", 7: "***", 8: "***", 9: "***", 11: "***"},
    )
    panel_c = (
        np.array([-6.0, 0.0, -1.6, 0.0, 18.0, 8.7, 1.8, 4.8, 17.0, 6.6, -3.6, 10.1]),
        np.array([7.5, 4.9, 4.8, 0.0, 5.2, 6.5, 5.2, 2.7, 6.2, 6.8, 5.8, 3.5]),
        {4: "***", 5: "*", 7: "**", 8: "***", 11: "***"},
    )

    return {
        "q_labels": q_labels,
        "panel_a": panel_a,
        "panel_b": panel_b,
        "panel_c": panel_c,
        "dates_post": dates_post,
        "t_post": t_post,
        "alk": alk,
        "alk_cum": alk_cum,
        "ca": ca,
        "ca_cum": ca_cum,
        "na": na,
        "na_cum": na_cum,
        "dates_full": dates_full,
        "t_full": t_full,
        "discharge": discharge,
        "precip": precip,
        "temp": temp_daily,
    }


def _style_axis(ax, hide_right=True):
    ax.spines["top"].set_visible(False)
    if hide_right:
        ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.2,
        width=0.75,
        labelsize=8.2,
        colors="#222222",
        pad=3.0,
    )


def _add_panel_tag(fig, ax, tag):
    pos = ax.get_position()
    fig.text(
        pos.x0 - 0.048,
        pos.y1 + 0.014,
        tag,
        fontsize=12.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="bottom",
    )


def build_figure():
    C = _resolve_colors()
    data = _synth_data()

    # Exact aspect ratio 2167 / 1705 = 1.271
    fig = plt.figure(figsize=(10.835, 8.525), facecolor="#FFFFFF")

    # Manual GridSpec tuned for generous spacing around dual y-axes and panel tags
    gs = fig.add_gridspec(
        3,
        3,
        left=0.068,
        right=0.942,
        bottom=0.062,
        top=0.945,
        wspace=0.54,
        hspace=0.45,
    )

    axes = [[fig.add_subplot(gs[r, c]) for c in range(3)] for r in range(3)]

    # ==================== ROW 1 (a, b, c): Quarterly error bars ====================
    x_q = np.arange(12)
    row1_cfg = [
        (0, "panel_a", r"碱度 $\%\,c_{\mathrm{EW}}$ (%)", (-11.5, 25.0), [-10, 0, 10, 20], True),
        (1, "panel_b", r"Ca $\%\,c_{\mathrm{EW}}$ (%)", (-11.5, 25.0), [-10, 0, 10, 20], False),
        (2, "panel_c", r"Na $\%\,c_{\mathrm{EW}}$ (%)", (-15.5, 26.5), [-10, 0, 10, 20], False),
    ]
    for col, key, ylabel, ylim, yticks, is_first in row1_cfg:
        ax = axes[0][col]
        _style_axis(ax, hide_right=True)
        means, errs, sigs = data[key]

        ax.axhline(0.0, color=C["zero"], linestyle=(0, (3.5, 3.0)), linewidth=0.9, zorder=1)
        ax.axvline(3.5, color=C["treat"], linestyle=(0, (5.5, 4.0)), linewidth=1.25, zorder=2)

        # Error bars for non-baseline points
        for i in range(len(x_q)):
            if i == 3:
                ax.plot(
                    x_q[i],
                    means[i],
                    marker="s",
                    markersize=4.4,
                    markerfacecolor=C["err_face"],
                    markeredgecolor=C["err"],
                    markeredgewidth=0.9,
                    zorder=4,
                )
            else:
                ax.errorbar(
                    x_q[i],
                    means[i],
                    yerr=errs[i],
                    fmt="s",
                    markersize=4.4,
                    markerfacecolor=C["err_face"],
                    markeredgecolor=C["err"],
                    markeredgewidth=0.9,
                    ecolor=C["err"],
                    elinewidth=0.85,
                    capsize=2.0,
                    capthick=0.85,
                    zorder=4,
                )
            if i in sigs:
                y_star = means[i] + errs[i] + (ylim[1] - ylim[0]) * 0.032
                ax.text(
                    x_q[i],
                    y_star,
                    sigs[i],
                    ha="center",
                    va="bottom",
                    fontsize=9.8,
                    fontweight="bold" if C["recolor"] else "normal",
                    color=C["star"],
                )

        if is_first:
            ax.text(
                3.5,
                ylim[1] + (ylim[1] - ylim[0]) * 0.02,
                "处理开始",
                ha="center",
                va="bottom",
                fontsize=9.2,
                color=C["treat_txt"],
            )

        ax.set_xlim(-0.65, 11.65)
        ax.set_ylim(ylim)
        ax.set_yticks(yticks)
        ax.set_xticks(x_q)
        ax.set_xticklabels(data["q_labels"], fontsize=6.6, linespacing=1.08)
        ax.set_ylabel(ylabel, fontsize=9.0, color="#181818", labelpad=4)
        ax.set_xlabel("每 3 个月间隔", fontsize=9.0, color="#181818", labelpad=4)

    # ==================== ROW 2 (d, e, f): Dual-axis post-treatment ====================
    post_ticks_ym = [
        (2023, 7), (2023, 10), (2024, 1), (2024, 4),
        (2024, 7), (2024, 10), (2025, 1), (2025, 4),
    ]
    pt_pos, pt_lbl = _month_tick_positions(data["dates_post"][0], post_ticks_ym)
    t_post = data["t_post"]

    row2_cfg = [
        (
            0, "alk", "alk_cum",
            "碱度输出速率\n" + r"($\mathrm{t\ CO_2\ km^{-2}\ yr^{-1}}$)",
            "碱度累积超额通量\n" + r"($\mathrm{t\ CO_2}$)",
            (-35, 555), [0, 100, 200, 300, 400, 500],
            (-0.42, 6.7), [0, 2, 4, 6],
            True,
        ),
        (
            1, "ca", "ca_cum",
            r"Ca 输出速率 ($\mathrm{t\ km^{-2}\ yr^{-1}}$)",
            "Ca 累积超额通量 (t)",
            (-16, 265), [0, 50, 100, 150, 200, 250],
            (-0.22, 3.65), [0, 1, 2, 3],
            False,
        ),
        (
            2, "na", "na_cum",
            r"Na 输出速率 ($\mathrm{t\ km^{-2}\ yr^{-1}}$)",
            "Na 累积超额通量 (t)",
            (-0.55, 8.4), [0, 2, 4, 6, 8],
            (-0.007, 0.105), [0.000, 0.025, 0.050, 0.075, 0.100],
            False,
        ),
    ]

    bar_alpha = 0.88 if C["recolor"] else 0.92
    for col, ykey, ckey, yl, yr, ylim_l, yticks_l, ylim_r, yticks_r, show_leg in row2_cfg:
        ax = axes[1][col]
        _style_axis(ax, hide_right=True)
        vals = data[ykey]
        cums = data[ckey]

        mc, mw, mm = _monthly_aggregate(data["dates_post"], vals)
        ax.bar(
            mc,
            mm,
            width=mw,
            color=C["bar_fill"],
            edgecolor=C["bar_edge"] if C["recolor"] else "none",
            linewidth=0.35 if C["recolor"] else 0.0,
            alpha=bar_alpha,
            zorder=1,
        )
        ax.plot(t_post, vals, color=C["line"], linewidth=0.72, zorder=3)

        ax.set_xlim(-58, t_post[-1] + 42)
        ax.set_ylim(ylim_l)
        ax.set_yticks(yticks_l)
        ax.set_xticks(pt_pos)
        ax.set_xticklabels(pt_lbl, fontsize=7.2, linespacing=1.08)
        ax.set_ylabel(yl, fontsize=8.4, color="#181818", labelpad=3.5, linespacing=1.08)
        ax.set_xlabel("月份（处理后）", fontsize=9.0, color="#181818", labelpad=4)

        ax_r = ax.twinx()
        ax_r.spines["top"].set_visible(False)
        ax_r.spines["left"].set_visible(False)
        ax_r.spines["bottom"].set_visible(False)
        ax_r.spines["right"].set_visible(True)
        ax_r.spines["right"].set_color(C["cum_axis"])
        ax_r.spines["right"].set_linewidth(0.75)
        ax_r.tick_params(
            axis="y",
            which="major",
            direction="out",
            length=3.2,
            width=0.75,
            labelsize=7.7,
            colors=C["cum_axis"],
            pad=2.5,
        )
        ax_r.plot(t_post, cums, color=C["cum"], linewidth=1.25 if not C["recolor"] else 1.55, zorder=2)
        ax_r.set_ylim(ylim_r)
        ax_r.set_yticks(yticks_r)
        if col == 2:
            ax_r.set_yticklabels([f"{v:.3f}" for v in yticks_r])
        ax_r.set_ylabel(
            yr,
            fontsize=8.1,
            color=C["cum_axis"],
            rotation=-90,
            labelpad=17 if col == 0 else (12 if col == 1 else 14),
            va="center",
            linespacing=1.08,
        )

        if show_leg:
            h_daily = mlines.Line2D([], [], color=C["line"], linewidth=1.0, label="日值")
            h_monthly = mpatches.Patch(
                facecolor=C["bar_fill"],
                edgecolor=C["legend_edge"],
                linewidth=0.65,
                label="月值",
            )
            ax.legend(
                handles=[h_daily, h_monthly],
                loc="upper left",
                frameon=False,
                fontsize=8.2,
                handlelength=1.8,
                handletextpad=0.6,
                borderaxespad=0.45,
                labelspacing=0.35,
            )

    # ==================== ROW 3 (g, h, i): Full-period forcing ====================
    full_ticks_ym = [
        (2022, 7), (2022, 10), (2023, 1), (2023, 4),
        (2023, 7), (2023, 10), (2024, 1), (2024, 4),
        (2024, 7), (2024, 10), (2025, 1), (2025, 4),
    ]
    ft_pos, ft_lbl = _month_tick_positions(data["dates_full"][0], full_ticks_ym)
    t_full = data["t_full"]

    row3_cfg = [
        (0, "discharge", r"径流深 ($\mathrm{mm\ d^{-1}}$)", (-0.15, 15.2), [0, 5, 10, 15], True),
        (1, "precip", r"降水量 ($\mathrm{mm\ d^{-1}}$)", (-1.0, 111.0), [0, 20, 40, 60, 80, 100], False),
        (2, "temp", "气温 (°C)", (-33.5, 27.0), [-30, -20, -10, 0, 10, 20], False),
    ]
    for col, ykey, yl, ylim, yticks, show_leg in row3_cfg:
        ax = axes[2][col]
        _style_axis(ax, hide_right=True)
        vals = data[ykey]

        mc, mw, mm = _monthly_aggregate(data["dates_full"], vals)
        ax.bar(
            mc,
            mm,
            width=mw,
            color=C["bar_fill"],
            edgecolor=C["bar_edge"] if C["recolor"] else "none",
            linewidth=0.35 if C["recolor"] else 0.0,
            alpha=bar_alpha,
            zorder=1,
        )
        if ykey == "temp":
            ax.axhline(0.0, color="#666666" if not C["recolor"] else C["cum"], linewidth=0.55, zorder=2)
        ax.plot(t_full, vals, color=C["line"], linewidth=0.70, zorder=3)

        ax.set_xlim(-10, t_full[-1] + 22)
        ax.set_ylim(ylim)
        ax.set_yticks(yticks)
        ax.set_xticks(ft_pos)
        ax.set_xticklabels(ft_lbl, fontsize=6.6, linespacing=1.08)
        ax.set_ylabel(yl, fontsize=9.0, color="#181818", labelpad=4)
        ax.set_xlabel("月份", fontsize=9.0, color="#181818", labelpad=4)

        if show_leg:
            h_daily = mlines.Line2D([], [], color=C["line"], linewidth=1.0, label="日值")
            h_monthly = mpatches.Patch(
                facecolor=C["bar_fill"],
                edgecolor=C["legend_edge"],
                linewidth=0.65,
                label="月值",
            )
            ax.legend(
                handles=[h_daily, h_monthly],
                loc="upper left",
                frameon=False,
                fontsize=8.2,
                handlelength=1.8,
                handletextpad=0.6,
                borderaxespad=0.45,
                labelspacing=0.35,
            )

    # Panel tags a–i placed cleanly outside top-left of each subplot
    fig.canvas.draw()
    tags = ["a", "b", "c", "d", "e", "f", "g", "h", "i"]
    for idx, tag in enumerate(tags):
        r, c = divmod(idx, 3)
        _add_panel_tag(fig, axes[r][c], tag)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
