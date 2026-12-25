"""1:1 Replicated Publication-Grade Template: d00136 (Nature Water Fig. 2 Style)
长时序水文/系统动态演化曲线、残差趋势拟合与双变量散点回归复合面板
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
import numpy as np
from datetime import datetime, timedelta

# Compatible NewMathAgent palette hook
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name: str = "auto", n: int = 6):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"][:n]

# Typography matching Chinese manuscript + crisp math
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.85
plt.rcParams["xtick.direction"] = "out"
plt.rcParams["ytick.direction"] = "out"


def _resolve_theme():
    use_nma = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_nma:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        a_dot = pal[0]
        a_line = to_rgba(pal[0], 0.65)
        a_band = to_rgba(pal[0], 0.25)
        b_dot = pal[1]
        b_line = to_rgba(pal[1], 0.68)
        b_band = to_rgba(pal[1], 0.24)
        obs_inc = pal[4] if len(pal) > 4 else pal[0]
        loess_line = pal[3] if len(pal) > 3 else pal[1]
        loess_band = to_rgba(loess_line, 0.26)
        fit_gray = "#64748B"
    else:
        # Exact Nature Water Fig. 2 low-saturation rose / ice-blue / warm-amber palette
        a_dot = "#8E0D1B"
        a_line = "#EBA0A8"
        a_band = "#F5C9CE"
        b_dot = "#102E8A"
        b_line = "#95C6DE"
        b_band = "#C7E1EE"
        obs_inc = "#CE6918"
        loess_line = "#1D75B2"
        loess_band = "#8CBCD8"
        fit_gray = "#7E8388"

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        month_cmap = plt.get_cmap(cmap_env)
    else:
        # Custom muted seasonal Viridis/Blue-Green-Yellow ramp matching original colorbar
        month_cmap = LinearSegmentedColormap.from_list(
            "nat_water_month",
            [
                (0.00, "#312C96"),
                (0.18, "#2557B8"),
                (0.38, "#1E8FC0"),
                (0.56, "#27B594"),
                (0.76, "#88D647"),
                (1.00, "#FBE81E"),
            ],
        )

    return {
        "a_dot": a_dot,
        "a_line": a_line,
        "a_band": a_band,
        "b_dot": b_dot,
        "b_line": b_line,
        "b_band": b_band,
        "obs_inc": obs_inc,
        "loess_line": loess_line,
        "loess_band": loess_band,
        "fit_gray": fit_gray,
        "month_cmap": month_cmap,
    }


def _tricube_loess(x: np.ndarray, y: np.ndarray, x_eval: np.ndarray, frac: float = 0.42):
    """Lightweight pure-NumPy local linear regression (LOESS) with tricube weights."""
    n = len(x)
    k = max(8, int(np.ceil(frac * n)))
    y_hat = np.empty_like(x_eval, dtype=float)
    se = np.empty_like(x_eval, dtype=float)
    # First get residual scale globally via leave-in residuals approximation
    for i, x0 in enumerate(x_eval):
        dist = np.abs(x - x0)
        idx = np.argsort(dist)[:k]
        d_sub = dist[idx]
        h = max(d_sub[-1], 1e-6)
        u = np.clip(d_sub / h, 0.0, 1.0)
        w = (1.0 - u ** 3) ** 3
        dx = x[idx] - x0
        X = np.column_stack([np.ones_like(dx), dx])
        WX = X * w[:, None]
        xtwx = X.T @ WX + np.diag([1e-8, 1e-8])
        beta = np.linalg.solve(xtwx, WX.T @ y[idx])
        y_hat[i] = beta[0]
        res = y[idx] - X @ beta
        df = max(np.sum(w) - 2.0, 1.0)
        s2 = np.sum(w * res ** 2) / df
        cov = np.linalg.inv(xtwx)
        se[i] = np.sqrt(max(s2 * cov[0, 0] * 1.45, 0.0))
    return y_hat, se


def _month_ticks(start_ym, end_ym, step=3):
    ticks = []
    y, m = start_ym
    ey, em = end_ym
    while (y, m) <= (ey, em):
        ticks.append(datetime(y, m, 1))
        m += step
        while m > 12:
            m -= 12
            y += 1
    return ticks


def _fmt_date_ticks(ticks):
    return [f"{d.month}月\n{d.year}" for d in ticks]


def _style_clean_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#3A3D40")
    ax.spines["bottom"].set_color("#3A3D40")
    ax.tick_params(colors="#2C3034", width=0.8, length=3.8, labelsize=8.8)


def _generate_data(seed: int = 2025):
    rng = np.random.default_rng(seed)

    # ---- Panel a: Daily long time-series (2022-05-01 to 2025-05-05) ----
    start = datetime(2022, 5, 1)
    n_days = 1100
    days = np.array([start + timedelta(days=int(i)) for i in range(n_days)])
    dnums = mdates.date2num(days)
    t = np.arange(n_days, dtype=float)
    treat_dt = datetime(2023, 7, 1)
    treat_num = mdates.date2num(treat_dt)
    post_mask = dnums >= treat_num

    # Hydrological seasonal cycle peaking in Aug-Sep (low flow -> high concentration)
    doy = np.array([d.timetuple().tm_yday for d in days], dtype=float)
    seasonal = np.exp(-0.5 * ((np.mod(doy - 236.0 + 182.5, 365.0) - 182.5) / 48.0) ** 2)
    winter_mild = 0.22 * np.exp(-0.5 * ((np.mod(doy - 72.0 + 182.5, 365.0) - 182.5) / 38.0) ** 2)

    # High-frequency stormflow pulses (downward dilution spikes)
    storm_base = rng.gamma(shape=0.45, scale=1.0, size=n_days)
    storm = np.convolve(storm_base, [0.55, 0.30, 0.15], mode="same")
    storm_high = np.clip((storm - 0.65) * 0.95, 0.0, 2.2)

    # Series A (W-2 equivalent) modeled (WRTDS-like): high summer 2022 peak, moderate 2023/2024 peaks
    a_base = 2420.0 + 460.0 * seasonal + 110.0 * winter_mild - 390.0 * storm_high
    # Year-specific modulation matching original Nature Water hydrology
    a_yr_mod = (
        820.0 * np.exp(-0.5 * ((t - 108.0) / 44.0) ** 2)
        - 100.0 * np.exp(-0.5 * ((t - 495.0) / 72.0) ** 2)
        + 120.0 * np.exp(-0.5 * ((t - 845.0) / 76.0) ** 2)
    )
    a_model = a_base + a_yr_mod + rng.normal(0, 48.0, n_days)
    a_hw = 210.0 + 185.0 * seasonal * (1.0 + 0.55 * (t < 200)) + 125.0 * storm_high + rng.uniform(22, 78, n_days)

    # Series B (W-9 control equivalent) modeled
    b_base = 1010.0 + 380.0 * seasonal + 75.0 * winter_mild - 210.0 * storm_high
    b_yr_mod = (
        280.0 * np.exp(-0.5 * ((t - 105.0) / 46.0) ** 2)
        - 40.0 * np.exp(-0.5 * ((t - 490.0) / 80.0) ** 2)
        + 75.0 * np.exp(-0.5 * ((t - 845.0) / 78.0) ** 2)
    )
    b_model = b_base + b_yr_mod + rng.normal(0, 26.0, n_days)
    b_hw = 110.0 + 75.0 * seasonal + 55.0 * storm_high + rng.uniform(14, 44, n_days)

    # Stop modeled line slightly before right edge (mid-Apr 2025) so right-side legend floats in clean white space!
    n_obs_end = n_days - 56
    obs_prob = 0.14 + 0.28 * seasonal + 0.14 * np.exp(-0.5 * ((t - 505.0) / 80.0) ** 2)
    obs_idx = np.where((rng.random(n_days) < obs_prob) & (np.arange(n_days) < n_obs_end))[0]
    obs_dates = dnums[obs_idx]
    obs_post = post_mask[obs_idx]

    # Pre-treatment: A tracks model closely; Post-treatment: A jumps above model (+seasonal pulse)
    inc_curve_a = np.where(
        obs_post,
        110.0
        + 295.0 * np.exp(-0.5 * ((np.mod(doy[obs_idx] - 262.0 + 182.5, 365.0) - 182.5) / 54.0) ** 2)
        - 60.0 * np.exp(-0.5 * ((np.mod(doy[obs_idx] - 85.0 + 182.5, 365.0) - 182.5) / 50.0) ** 2),
        0.0,
    )
    a_obs = a_model[obs_idx] + inc_curve_a + rng.normal(0, 92.0, len(obs_idx))
    b_obs = b_model[obs_idx] + rng.normal(0, 62.0, len(obs_idx))

    # Occasional storm-dilution outlier dots
    drop_idx = rng.choice(len(obs_idx), size=14, replace=False)
    a_obs[drop_idx] -= rng.uniform(250, 540, size=14)
    b_obs[drop_idx] -= rng.uniform(110, 280, size=14)

    # Mask end of continuous modeled line cleanly to match original Apr 2025 cutoff
    dn_model_end = n_obs_end
    dnums = dnums[:dn_model_end]
    a_model = a_model[:dn_model_end]
    a_hw = a_hw[:dn_model_end]
    b_model = b_model[:dn_model_end]
    b_hw = b_hw[:dn_model_end]

    # ---- Panel b: Post-treatment delta time series (2023-07-10 to 2025-04-20) ----
    b_start = datetime(2023, 7, 10)
    b_span = 648
    b_days_rel = np.sort(rng.uniform(0, b_span, size=92))
    b_dnums = mdates.date2num(b_start) + b_days_rel
    # Two crisp seasonal bell peaks (Sep 2023 and Sep 2024) starting from near 0
    wave_alk = (
        405.0 * np.exp(-0.5 * ((b_days_rel - 82.0) / 56.0) ** 2)
        + 420.0 * np.exp(-0.5 * ((b_days_rel - 420.0) / 68.0) ** 2)
        - 95.0 * np.exp(-0.5 * ((b_days_rel - 640.0) / 50.0) ** 2)
    )
    d_alk = wave_alk + rng.normal(0, 92.0, size=len(b_days_rel))
    # Force early Jul-Aug negative scatter outliers (matching original vertical cluster)
    neg_k = np.array([1, 2, 3, 40, 82, 85])
    d_alk[neg_k] -= rng.uniform(220, 440, size=len(neg_k))

    d_ca = wave_alk * 0.96 + 30.0 + rng.normal(0, 108.0, size=len(b_days_rel))
    d_ca[neg_k] -= rng.uniform(190, 390, size=len(neg_k))

    wave_na = (
        8.8 * np.exp(-0.5 * ((b_days_rel - 80.0) / 52.0) ** 2)
        + 11.8 * np.exp(-0.5 * ((b_days_rel - 455.0) / 72.0) ** 2)
        + 0.8
    )
    d_na = wave_na + rng.normal(0, 3.8, size=len(b_days_rel))
    d_na[np.array([2, 3, 44])] -= rng.uniform(6.0, 10.5, size=3)
    d_na[np.array([58, 70, 88])] += rng.uniform(8.0, 13.0, size=3)

    # ---- Panel c: C-q relationships ----
    n_pre = 40
    n_post = 20
    q_pre = np.concatenate([
        rng.uniform(0.03, 0.35, 11),
        rng.uniform(0.35, 1.35, 15),
        rng.uniform(1.35, 3.6, 12),
        rng.uniform(4.2, 5.9, 2),
    ])
    q_pre = np.sort(q_pre)
    # Month for pre (May-Jun 2022..2023): lower q in late summer/autumn (month 7-11), higher q in winter/spring (1-5)
    m_pre = np.clip(
        10.2 - 3.6 * np.log1p(q_pre * 1.4) + rng.normal(0, 1.45, n_pre),
        1.0, 12.0,
    )

    q_post = rng.uniform(0.45, 2.25, n_post)
    m_post = rng.uniform(7.2, 11.6, n_post)  # Jul-Dec 2023 (greens/yellows!)

    # Power-law C = c0 * q**(-b)
    q_grid = np.linspace(0.035, 5.9, 140)
    def cq_gen(c_ref, b_exp, noise_sd, post_boost):
        pre_c = c_ref * (q_pre ** (-b_exp)) + rng.normal(0, noise_sd, n_pre)
        post_c = c_ref * (q_post ** (-b_exp)) + post_boost + rng.normal(0, noise_sd * 1.15, n_post)
        curve = c_ref * (q_grid ** (-b_exp))
        # Fit log-log OLS on pre for honest band
        lx = np.log(q_pre)
        ly = np.log(np.clip(pre_c, 1.0, None))
        slope, intercept = np.polyfit(lx, ly, 1)
        fit_y = np.exp(intercept + slope * np.log(q_grid))
        resid = ly - (intercept + slope * lx)
        s = np.sqrt(np.sum(resid ** 2) / (n_pre - 2))
        se_log = s * np.sqrt(1.0 / n_pre + (np.log(q_grid) - lx.mean()) ** 2 / np.sum((lx - lx.mean()) ** 2))
        ci_lo = np.exp(intercept + slope * np.log(q_grid) - 1.96 * se_log)
        ci_hi = np.exp(intercept + slope * np.log(q_grid) + 1.96 * se_log)
        return pre_c, post_c, fit_y, ci_lo, ci_hi

    alk_pre, alk_post, alk_fit, alk_lo, alk_hi = cq_gen(2460.0, 0.105, 82.0, 395.0)
    ca_pre, ca_post, ca_fit, ca_lo, ca_hi = cq_gen(2520.0, 0.098, 78.0, 380.0)
    na_pre, na_post, na_fit, na_lo, na_hi = cq_gen(62.5, 0.115, 2.8, 10.5)

    return {
        "dnums": dnums, "treat_num": treat_num,
        "a_model": a_model, "a_hw": a_hw,
        "b_model": b_model, "b_hw": b_hw,
        "obs_dates": obs_dates, "a_obs": a_obs, "b_obs": b_obs,
        "b_dnums": b_dnums, "d_alk": d_alk, "d_ca": d_ca, "d_na": d_na,
        "q_pre": q_pre, "m_pre": m_pre, "q_post": q_post, "m_post": m_post, "q_grid": q_grid,
        "alk": (alk_pre, alk_post, alk_fit, alk_lo, alk_hi),
        "ca": (ca_pre, ca_post, ca_fit, ca_lo, ca_hi),
        "na": (na_pre, na_post, na_fit, na_lo, na_hi),
    }


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00136.png")
    theme = _resolve_theme()
    data = _generate_data()

    # Exact target aspect ratio 2163/1990 = 1.087
    fig = plt.figure(figsize=(10.87, 10.0), facecolor="#FFFFFF")
    outer = gridspec.GridSpec(
        3, 1,
        height_ratios=[2.12, 1.12, 1.05],
        hspace=0.36,
        left=0.075, right=0.895, top=0.975, bottom=0.055,
    )

    # ==================== PANEL a: LONG TIME SERIES ====================
    ax_a = fig.add_subplot(outer[0])
    _style_clean_ax(ax_a)

    dn = data["dnums"]
    # Shaded uncertainty ribbons
    ax_a.fill_between(dn, data["a_model"] - data["a_hw"], data["a_model"] + data["a_hw"],
                      color=theme["a_band"], alpha=0.78, lw=0, zorder=1)
    ax_a.fill_between(dn, data["b_model"] - data["b_hw"], data["b_model"] + data["b_hw"],
                      color=theme["b_band"], alpha=0.76, lw=0, zorder=1)
    # Modeled continuous curves
    ax_a.plot(dn, data["a_model"], color=theme["a_line"], lw=1.05, zorder=2)
    ax_a.plot(dn, data["b_model"], color=theme["b_line"], lw=1.05, zorder=2)
    # Discrete measured observations
    ax_a.scatter(data["obs_dates"], data["a_obs"], s=6.5, color=theme["a_dot"], lw=0, zorder=4)
    ax_a.scatter(data["obs_dates"], data["b_obs"], s=6.5, color=theme["b_dot"], lw=0, zorder=4)

    # Vertical dashed intervention marker
    ax_a.axvline(data["treat_num"], color="#4A4E52", ls=(0, (4, 3)), lw=0.95, zorder=3)
    ax_a.text(data["treat_num"] + 16, 4120, "干预施加", fontsize=9.2, color="#262A2E", va="center")

    ax_a.set_ylim(450, 4520)
    ax_a.set_xlim(mdates.date2num(datetime(2022, 3, 10)), mdates.date2num(datetime(2025, 7, 1)))
    ax_a.set_yticks([1000, 2000, 3000, 4000])
    ax_a.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))
    a_ticks = _month_ticks((2022, 6), (2025, 6), step=3)
    ax_a.set_xticks([mdates.date2num(d) for d in a_ticks])
    ax_a.set_xticklabels(_fmt_date_ticks(a_ticks), fontsize=8.8)
    ax_a.set_ylabel("系统碱度响应 ($\\mu$eq l$^{-1}$)", fontsize=10.2, color="#1F2428", labelpad=7)

    # Frameless legend positioned cleanly in open right margin (zero overlap!)
    leg_a = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=theme["a_dot"], markersize=3.8, label="A 组实测"),
        Line2D([0], [0], color=theme["a_line"], lw=1.8, label="A 组拟合"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=theme["b_dot"], markersize=3.8, label="B 组实测"),
        Line2D([0], [0], color=theme["b_line"], lw=1.8, label="B 组拟合"),
    ]
    ax_a.legend(handles=leg_a, loc="center left", bbox_to_anchor=(1.01, 0.50),
                frameon=False, fontsize=8.8, handlelength=1.2, handletextpad=0.5, labelspacing=0.48)

    # Slightly expand panel a right edge to match original full width
    pa = ax_a.get_position()
    ax_a.set_position([pa.x0, pa.y0, pa.width + 0.008, pa.height])

    # Panel letter a
    fig.text(0.015, 0.968, "a", fontsize=14, fontweight="bold", color="#111111", va="top")

    # ==================== PANEL b: RESIDUAL TREND LOESS ====================
    # Keep all 3 row-b panels and 3 row-c panels aligned identically in width
    gs_b = gridspec.GridSpecFromSubplotSpec(
        1, 4, subplot_spec=outer[1],
        width_ratios=[1.0, 1.0, 1.0, 0.055],
        wspace=0.31,
    )
    # Exact match for panel b's first subplot y-limits so LOESS legend doesn't collide
    b_specs = [
        (data["d_alk"], "Δ特征响应 ($\\mu$eq l$^{-1}$)", (-560, 790), [-500, -250, 0, 250, 500, 750], True),
        (data["d_ca"], "Δ组分 I ($\\mu$eq l$^{-1}$)", (-560, 790), [-500, -250, 0, 250, 500, 750], False),
        (data["d_na"], "Δ组分 II ($\\mu$eq l$^{-1}$)", (-11.5, 28.5), [-10, 0, 10, 20], False),
    ]
    b_ticks = _month_ticks((2023, 8), (2025, 5), step=3)
    b_tick_nums = [mdates.date2num(d) for d in b_ticks]
    b_x_eval = np.linspace(data["b_dnums"].min(), data["b_dnums"].max(), 120)
    b_treat_line = mdates.date2num(datetime(2023, 7, 1))

    for idx, (y_vals, ylabel, ylim, yticks, show_leg) in enumerate(b_specs):
        ax = fig.add_subplot(gs_b[idx])
        _style_clean_ax(ax)
        ax.axhline(0, color="#B6BBC0", ls=(0, (4, 3)), lw=0.95, zorder=1)
        ax.axvline(b_treat_line, color="#3A3D40", ls=(0, (1.2, 2.8)), lw=1.05, zorder=2)

        y_hat, se = _tricube_loess(data["b_dnums"], y_vals, b_x_eval, frac=0.28)
        ax.fill_between(b_x_eval, y_hat - 1.96 * se, y_hat + 1.96 * se,
                        color=theme["loess_band"], alpha=0.38, lw=0, zorder=2)
        ax.plot(b_x_eval, y_hat, color=theme["loess_line"], lw=1.85, zorder=3)
        ax.scatter(data["b_dnums"], y_vals, s=19, facecolors="none", edgecolors=theme["obs_inc"], linewidths=1.05, zorder=4)

        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_xlim(mdates.date2num(datetime(2023, 6, 1)), mdates.date2num(datetime(2025, 5, 22)))
        ax.set_xticks(b_tick_nums)
        ax.set_xticklabels(_fmt_date_ticks(b_ticks), fontsize=7.9)
        ax.set_ylabel(ylabel, fontsize=9.6, color="#1F2428", labelpad=4)
        ax.set_xlabel("时间", fontsize=9.6, color="#1F2428", labelpad=4)

        if show_leg:
            leg_b = [
                Line2D([0], [0], marker="o", color=theme["obs_inc"], lw=0.9, markerfacecolor="none",
                       markeredgecolor=theme["obs_inc"], markersize=4.6, label="观测增量"),
                Line2D([0], [0], color=theme["loess_line"], lw=2.0, label="LOESS 拟合"),
            ]
            ax.legend(handles=leg_b, loc="upper left", bbox_to_anchor=(0.04, 1.07),
                      frameon=False, fontsize=8.3, handlelength=1.2, handletextpad=0.5, labelspacing=0.28)

    fig.text(0.015, 0.525, "b", fontsize=14, fontweight="bold", color="#111111", va="top")

    # ==================== PANEL c: C-q SCATTER + REGRESSION ====================
    gs_c = gridspec.GridSpecFromSubplotSpec(
        1, 4, subplot_spec=outer[2],
        width_ratios=[1.0, 1.0, 1.0, 0.055],
        wspace=0.31,
    )
    c_specs = [
        (data["alk"], "系统碱度响应 ($\\mu$eq l$^{-1}$)", (1480, 3820), [1500, 2000, 2500, 3000, 3500], True, True),
        (data["ca"], "组分 I ($\\mu$eq l$^{-1}$)", (1480, 3820), [1500, 2000, 2500, 3000, 3500], True, False),
        (data["na"], "组分 II ($\\mu$eq l$^{-1}$)", (40, 111), [40, 50, 60, 70, 80, 90, 100, 110], False, False),
    ]
    cmap = theme["month_cmap"]
    norm = matplotlib.colors.Normalize(vmin=1.0, vmax=12.0)

    sc_ref = None
    for idx, (bundle, ylabel, ylim, yticks, use_comma, show_leg) in enumerate(c_specs):
        pre_c, post_c, fit_y, ci_lo, ci_hi = bundle
        ax = fig.add_subplot(gs_c[idx])
        _style_clean_ax(ax)

        ax.fill_between(data["q_grid"], ci_lo, ci_hi, color="#DDE0E3", alpha=0.75, lw=0, zorder=1)
        ax.plot(data["q_grid"], fit_y, color=theme["fit_gray"], ls=(0, (4, 2.5)), lw=1.6, zorder=2)

        # Pre: hollow circles colored by month
        ax.scatter(
            data["q_pre"], pre_c, s=33, facecolors="none",
            edgecolors=cmap(norm(data["m_pre"])), linewidths=1.15, zorder=3,
        )
        # Post: filled squares colored by month with crisp dark rim
        sc_ref = ax.scatter(
            data["q_post"], post_c, s=26, marker="s",
            c=data["m_post"], cmap=cmap, norm=norm,
            edgecolors="#303438", linewidths=0.55, zorder=4,
        )

        ax.set_xlim(0.0, 6.05)
        ax.set_xticks([0, 1, 2, 3, 4, 5])
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        if use_comma:
            ax.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))
        ax.set_ylabel(ylabel, fontsize=9.6, color="#1F2428", labelpad=4)
        ax.set_xlabel("径流强度 $q$ (mm d$^{-1}$)", fontsize=9.6, color="#1F2428", labelpad=4)

        if show_leg:
            leg_c = [
                Line2D([0], [0], marker="o", color="none", markerfacecolor="none",
                       markeredgecolor="#2473B5", markeredgewidth=1.15, markersize=4.6,
                       label="干预前 (2022.05–2023.06)"),
                Line2D([0], [0], marker="s", color="none", markerfacecolor="#8EC94E",
                       markeredgecolor="#303438", markeredgewidth=0.6, markersize=4.4,
                       label="干预后 (2023.07–2023.12)"),
            ]
            ax.legend(handles=leg_c, loc="upper right", bbox_to_anchor=(1.04, 0.99),
                      frameon=False, fontsize=7.6, handletextpad=0.35, labelspacing=0.35)

    # Slight horizontal stretch on row c colorbar matches outer right edge
    cax = fig.add_subplot(gs_c[3])
    pos = cax.get_position()
    cax.set_position([pos.x0 - 0.008, pos.y0 + 0.006, 0.012, pos.height - 0.012])
    cb = fig.colorbar(sc_ref, cax=cax)
    cb.outline.set_linewidth(0.75)
    cb.outline.set_edgecolor("#333333")
    cb.set_ticks([1.4, 3.2, 5.2, 7.2, 9.2, 11.1])
    cb.set_ticklabels(["1月", "3月", "5月", "7月", "9月", "11月"])
    cb.ax.tick_params(labelsize=8.2, length=0, pad=4, colors="#22252A")
    cb.set_label("月份", fontsize=9.8, color="#1F2428", rotation=270, labelpad=15)

    fig.text(0.015, 0.258, "c", fontsize=14, fontweight="bold", color="#111111", va="top")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
