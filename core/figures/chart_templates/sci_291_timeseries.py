# -*- coding: utf-8 -*-
"""
d00291: Nature 多波段天文脉冲对齐时序曲线图 (1:1 复刻)
参考原图: 04509_nature_Fig1.png (1593x1585, ar=1.005)
"""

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
    """默认严格使用原图精确配色；若环境变量指定换色主题则切换配色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cus_env or cmap_env:
        if pal_env or cus_env:
            pal = get_palette("auto")
            if len(pal) >= 5:
                return {
                    "band1": pal[0],
                    "band2": pal[1],
                    "model": pal[2],
                    "vline_red": pal[3],
                    "vline_purple": pal[4],
                    "unc_band": pal[2],
                    "unc_alpha": 0.28,
                    "seg_dark": pal[4],
                    "seg_light": pal[1],
                }
        cmap = plt.get_cmap(cmap_env or "viridis")
        return {
            "band1": cmap(0.18),
            "band2": cmap(0.56),
            "model": cmap(0.84),
            "vline_red": cmap(0.96),
            "vline_purple": cmap(0.32),
            "unc_band": cmap(0.72),
            "unc_alpha": 0.28,
            "seg_dark": cmap(0.28),
            "seg_light": cmap(0.62),
        }

    return {
        "band1": "#317589",       # 软 X 射线 (teal)
        "band2": "#7A942E",       # 硬 X 射线 (olive green)
        "model": "#FB8136",       # 拟合模型曲线 (orange)
        "vline_red": "#C3272B",   # t=0 参考事件线 (crimson dashed)
        "vline_purple": "#5D3F6A",  # 边界参考线 (purple dash-dot/dotted)
        "unc_band": "#B8BCBE",    # 1σ 置信阴影带 (neutral grey)
        "unc_alpha": 0.58,
        "seg_dark": "#1A1A1A",    # 区间段 A/C/E
        "seg_light": "#D0D2D3",   # 区间段 B/D
    }


def _phase_model(t, smooth=False):
    """平滑分段相位残差模型曲线 (cycles)."""
    t = np.asarray(t, dtype=float)
    y = np.zeros_like(t)
    t_b, t_c, t_d = -4.30, 0.90, 4.52

    m1 = t < t_b
    # -52 到 -4.3 近似平坦，极轻微拱起
    y[m1] = -0.012 * ((t[m1] + 22.0) / 30.0) ** 2 + 0.002

    m2 = (t >= t_b) & (t < t_c)
    # 陡降过程 (S 型过渡，最陡处靠近 -3.5..-1.0)
    u2 = (t[m2] - t_b) / (t_c - t_b)
    y[m2] = -0.002 - 0.302 * (1.0 - (1.0 - u2) ** 1.65) ** 1.15

    m3 = (t >= t_c) & (t < t_d)
    # 局部回弹肩部 (0.9..4.52)
    u3 = (t[m3] - t_c) / (t_d - t_c)
    y[m3] = -0.304 + 0.072 * np.sin(0.5 * np.pi * u3) ** 1.25

    m4 = t >= t_d
    # 4.52 之后平滑二次衰减至 -0.78
    dt = t[m4] - t_d
    y[m4] = -0.232 - 0.0046 * dt - 0.000142 * (dt ** 2)
    if smooth:
        from scipy.ndimage import gaussian_filter1d
        return gaussian_filter1d(y, sigma=5.0, mode="nearest")
    return y


def _phase_err_band(t):
    """相位模型 1σ 误差带半宽."""
    t = np.asarray(t, dtype=float)
    w = np.full_like(t, 0.015)
    m_mid = (t >= -4.8) & (t <= 5.0)
    w[m_mid] = 0.022
    m_late = t > 20.0
    w[m_late] = 0.015 + 0.00012 * (t[m_late] - 20.0)
    return w


def _freq_model(t):
    """频率偏移模型曲线 ν - 307,530 (μHz)."""
    t = np.asarray(t, dtype=float)
    y = np.zeros_like(t)
    t1, t2 = -4.30, 4.52

    m1 = t < t1
    y[m1] = -1.6 - 0.044 * (t[m1] + 50.0)

    # 陡升-缓降-急回的脉冲跳变形态
    m2 = (t >= t1) & (t <= t2)
    tm = t[m2]
    rise = 0.5 * (1.0 + np.tanh((tm - (t1 + 0.22)) / 0.16))
    fall = 0.5 * (1.0 - np.tanh((tm - (t2 - 0.10)) / 0.12))
    # 内部从 +23 略带弧度降至 -17.5
    core = 24.5 - 4.90 * (tm - t1) + 0.45 * np.sin((tm - t1) * 0.72)
    baseline = -3.05
    y[m2] = baseline + (core - baseline) * rise * fall

    m3 = t > t2
    y[m3] = -2.85 - 0.017 * (t[m3] - t2)
    return y


def _freq_err_band(t):
    """频率偏移模型 1σ 误差带半宽 (μHz)."""
    t = np.asarray(t, dtype=float)
    w = np.full_like(t, 0.95)
    m_in = (t >= -4.6) & (t <= 4.8)
    w[m_in] = 3.8 + 0.9 * np.abs(t[m_in] / 4.5)
    m_late = t > 4.8
    w[m_late] = 0.72
    return w


def build_figure(out_png: Path):
    rng = np.random.default_rng(202405)
    C = _resolve_colors()

    # ------------------------------------------------------------------
    # 画布与 5 面板零间距垂直堆叠布局 (高度比 2 : 1 : 1 : 1 : 1)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(
        5,
        1,
        sharex=True,
        figsize=(7.95, 7.92),
        gridspec_kw={"height_ratios": [2.0, 1.0, 1.0, 1.0, 1.0], "hspace": 0.0},
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.118, right=0.985, top=0.982, bottom=0.068)

    ax_a, ax_b, ax_c, ax_d, ax_e = axes
    x_lim = (-52.0, 52.15)
    x_vlines = [
        (-4.30, "-.", C["vline_purple"], 1.35),
        (0.00, "--", C["vline_red"], 1.35),
        (4.52, ":", C["vline_purple"], 1.50),
    ]

    # ------------------------------------------------------------------
    # Panel a: 相位 (周)
    # ------------------------------------------------------------------
    t_grid = np.linspace(-52.0, 52.15, 900)
    phi_m = _phase_model(t_grid, smooth=True)
    phi_w = _phase_err_band(t_grid)
    ax_a.fill_between(
        t_grid, phi_m - phi_w, phi_m + phi_w, color=C["unc_band"], alpha=C["unc_alpha"], lw=0, zorder=1
    )
    ax_a.plot(t_grid, phi_m, color=C["model"], lw=1.45, zorder=2)

    # 软 X 射线观测点 (teal circles)
    t_n1 = np.array([
        -49.6, -48.0, -45.0, -42.0, -40.5, -38.8, -37.5, -35.8, -34.2, -32.6,
        -30.9, -29.3, -27.7, -26.3, -24.8, -15.6, -14.0, -9.2, -7.6, -4.6,
        -1.9, -1.4, 1.3, 1.9, 2.7, 4.7, 6.2, 9.2, 12.5, 14.0,
        17.1, 24.8, 31.8, 34.9, 38.2, 41.9, 43.5, 44.9, 46.5,
    ])
    y_n1_offsets = np.array([
        -0.015, -0.010, 0.085, 0.036, 0.016, -0.046, 0.056, 0.010, -0.082, -0.010,
        0.009, -0.031, -0.038, 0.048, 0.010, -0.036, 0.010, 0.004, 0.014, -0.172,
        -0.025, 0.032, -0.012, -0.006, -0.028, 0.032, 0.026, -0.068, 0.065, -0.012,
        -0.008, 0.024, -0.042, -0.018, -0.012, 0.044, -0.082, -0.035, 0.075,
    ])
    y_n1 = _phase_model(t_n1) + y_n1_offsets
    # 修正局部几处实测位置，确保与参考图点位高度一致
    y_n1[t_n1 == -4.6] = -0.174
    y_n1[t_n1 == -1.9] = -0.236
    y_n1[t_n1 == -1.4] = -0.194
    y_n1[t_n1 == 1.3] = -0.312
    y_n1[t_n1 == 1.9] = -0.292
    y_n1[t_n1 == 2.7] = -0.285
    y_n1[t_n1 == 4.7] = -0.200
    y_n1[t_n1 == 6.2] = -0.212
    y_n1[t_n1 == 9.2] = -0.320
    y_n1[t_n1 == 12.5] = -0.220
    y_n1[t_n1 == 14.0] = -0.315
    y_n1[t_n1 == 17.1] = -0.334
    y_n1[t_n1 == 24.8] = -0.360
    y_n1[t_n1 == 31.8] = -0.512
    y_n1[t_n1 == 34.9] = -0.530
    y_n1[t_n1 == 38.2] = -0.566
    y_n1[t_n1 == 41.9] = -0.564
    y_n1[t_n1 == 43.5] = -0.715
    y_n1[t_n1 == 44.9] = -0.690
    y_n1[t_n1 == 46.5] = -0.596
    e_n1 = rng.uniform(0.024, 0.046, size=len(t_n1))
    e_n1[np.abs(t_n1) < 3] = rng.uniform(0.018, 0.032, size=np.sum(np.abs(t_n1) < 3))

    # 硬 X 射线观测点 (olive green squares)
    t_n2 = np.array([
        -15.2, -11.9, -10.3, -8.7, -7.1, -5.4, -3.8, -1.7,
        0.9, 2.2, 4.3, 5.7, 7.4,
    ])
    y_n2 = np.array([
        0.016, 0.056, -0.010, -0.048, -0.018, -0.078, -0.078, -0.252,
        -0.316, -0.292, -0.232, -0.235, -0.298,
    ])
    e_n2 = rng.uniform(0.024, 0.044, size=len(t_n2))

    eb1 = ax_a.errorbar(
        t_n1, y_n1, yerr=e_n1, fmt="o", color=C["band1"], markersize=5.2,
        elinewidth=0.95, capsize=0, markeredgewidth=0, zorder=4, label="软 X 射线",
    )
    eb2 = ax_a.errorbar(
        t_n2, y_n2, yerr=e_n2, fmt="s", color=C["band2"], markersize=4.6,
        elinewidth=0.95, capsize=0, markeredgewidth=0, zorder=5, label="硬 X 射线",
    )

    # A / B / C / D / E 区间指示条
    bar_y = -0.502
    segments = [
        (-16.8, -4.30, C["seg_dark"], "A"),
        (-4.30, -2.25, C["seg_light"], "B"),
        (-2.25, 0.00, C["seg_dark"], "C"),
        (0.00, 4.52, C["seg_light"], "D"),
        (4.52, 9.80, C["seg_dark"], "E"),
    ]
    for x0, x1, col, lbl in segments:
        ax_a.plot([x0, x1], [bar_y, bar_y], color=col, lw=1.6, solid_capstyle="butt", zorder=3)
        ax_a.text(
            0.5 * (x0 + x1), bar_y - 0.045, lbl,
            ha="center", va="top", fontsize=9.8, color="#1A1A1A", zorder=6,
        )

    ax_a.set_ylim(-0.80, 0.23)
    ax_a.set_yticks([-0.6, -0.4, -0.2, 0.0, 0.2])
    ax_a.set_yticklabels(["−0.6", "−0.4", "−0.2", "0", "0.2"])
    ax_a.set_ylabel("相位 (周)", fontsize=10.5, labelpad=6)
    ax_a.legend(
        handles=[eb1, eb2], loc="upper right", bbox_to_anchor=(0.985, 0.99),
        frameon=False, fontsize=10.2, handletextpad=0.45, labelspacing=0.65,
    )

    # ------------------------------------------------------------------
    # Panel b: 频率偏移 ν - 307,530 (μHz)
    # ------------------------------------------------------------------
    nu_m = _freq_model(t_grid)
    nu_w = _freq_err_band(t_grid)
    ax_b.fill_between(
        t_grid, nu_m - nu_w, nu_m + nu_w, color=C["unc_band"], alpha=C["unc_alpha"], lw=0, zorder=1
    )
    ax_b.plot(t_grid, nu_m, color=C["model"], lw=1.35, zorder=2)

    tb_l = np.array([-31.8, -29.9, -25.8, -24.4, -22.8, -21.3])
    yb_l = np.array([-2.2, -2.0, -2.5, -2.8, -3.1, -3.0])
    xb_l = np.array([1.2, 1.3, 1.1, 1.0, 1.0, 1.0])
    eb_l = np.array([0.7, 0.7, 0.7, 0.7, 0.7, 0.7])

    tb_m = np.array([-1.6, -0.5, 0.3, 1.2, 1.7])
    yb_m = np.array([9.2, 5.7, 1.4, -3.5, -5.8])
    xb_m = np.array([2.7, 2.9, 2.8, 2.7, 2.8])
    eb_m = np.array([4.8, 4.4, 4.2, 4.4, 4.2])

    tb_r = np.array([36.3, 44.8, 49.5])
    yb_r = np.array([-3.3, -3.3, -3.4])
    xb_r = np.array([[28.8, 16.0], [34.5, 8.0], [35.0, 3.0]]).T
    eb_r = np.array([0.6, 0.6, 0.6])

    eb_kw = dict(
        fmt="o", color=C["band1"], markeredgecolor="#111111", markeredgewidth=0.85,
        markersize=5.4, ecolor="#111111", elinewidth=0.85, capsize=0, zorder=5,
    )
    ax_b.errorbar(tb_l, yb_l, xerr=xb_l, yerr=eb_l, **eb_kw)
    ax_b.errorbar(tb_m, yb_m, xerr=xb_m, yerr=eb_m, **eb_kw)
    ax_b.errorbar(tb_r, yb_r, xerr=xb_r, yerr=eb_r, **eb_kw)

    ax_b.set_ylim(-26.5, 29.5)
    ax_b.set_yticks([-20, 0, 20])
    ax_b.set_ylabel(r"$\nu - 307{,}530$ ($\mu$Hz)", fontsize=10.2, labelpad=4)

    # ------------------------------------------------------------------
    # Panel c: 频率导数绝对值 |ν̇| (Hz s^-1)
    # ------------------------------------------------------------------
    tc_l = np.array([-31.8, -29.9, -25.8, -24.4, -22.8, -21.3])
    yc_l = np.array([2.0e-11, 3.8e-11, 3.5e-11, 2.2e-11, 2.5e-11, 1.9e-11])
    xc_l = np.array([
        [17.5, 23.5], [18.5, 21.0], [16.5, 18.0],
        [19.0, 17.0], [14.5, 14.5], [16.0, 12.5],
    ]).T
    ec_l = np.array([
        [1.1e-11, 1.5e-11], [1.6e-11, 1.9e-11], [1.5e-11, 1.9e-11],
        [1.6e-11, 1.7e-11], [1.6e-11, 1.8e-11], [1.8e-11, 1.6e-11],
    ]).T

    tc_m = np.array([-1.6, -0.6, 0.4, 1.0, 1.5])
    yc_m = np.array([1.18e-9, 1.85e-9, 2.15e-9, 1.95e-9, 1.55e-9])
    xc_m = np.array([2.7, 2.9, 2.8, 2.7, 2.8])
    ec_m = np.array([
        [9.0e-10, 9.5e-10], [4.8e-10, 5.2e-10], [5.0e-10, 5.5e-10],
        [4.2e-10, 4.6e-10], [3.8e-10, 4.2e-10],
    ]).T

    tc_r = np.array([36.3, 44.8, 49.5])
    yc_r = np.array([5.5e-12, 4.4e-12, 2.6e-12])
    xc_r = np.array([[28.8, 16.0], [34.5, 8.0], [35.0, 3.0]]).T
    ec_r = np.array([
        [4.4e-12, 4.8e-12], [3.3e-12, 4.5e-12], [1.9e-12, 3.1e-12],
    ]).T

    ax_c.set_yscale("log")
    ax_c.errorbar(tc_l, yc_l, xerr=xc_l, yerr=ec_l, **eb_kw)
    ax_c.errorbar(tc_m, yc_m, xerr=xc_m, yerr=ec_m, **eb_kw)
    ax_c.errorbar(tc_r, yc_r, xerr=xc_r, yerr=ec_r, **eb_kw)

    ax_c.set_ylim(7.0e-13, 2.2e-8)
    ax_c.set_yticks([1e-12, 1e-11, 1e-10, 1e-9])
    ax_c.set_ylabel(r"$|\dot{\nu}|$ (Hz s$^{-1}$)", fontsize=10.2, labelpad=4)

    # ------------------------------------------------------------------
    # Panel d: 暴发率 (次/分)
    # ------------------------------------------------------------------
    td_n1 = np.array([
        -49.4, -47.8, -46.2, -43.0, -41.5, -40.0, -38.5, -36.8, -35.3, -33.7,
        -32.2, -30.6, -29.1, -27.6, -26.0, -24.5,
        -15.4, -13.8, -9.1, -7.6, -4.6, -1.5, 1.5, 3.0, 4.6, 6.4, 9.3,
        17.2, 32.8, 35.8, 37.4, 41.9, 46.5,
    ])
    yd_n1 = np.array([
        0.92, 0.72, 0.85, 0.58, 0.98, 1.65, 1.15, 0.72, 0.39, 0.51,
        0.41, 0.32, 0.48, 0.65, 0.19, 0.58,
        0.69, 0.54, 0.56, 1.48, 0.42, 1.85, 0.46, 0.19, 0.085, 0.092, 0.032,
        0.058, 0.058, 0.060, 0.060, 0.058, 0.072,
    ])
    ed_n1_lo = np.minimum(yd_n1 * 0.35, yd_n1 - 0.0055)
    ed_n1_hi = yd_n1 * 0.25
    # 单计数低点误差棒延伸到底部
    for idx in [2, 26, 27, 28, 29, 30, 31, 32]:
        ed_n1_lo[idx] = yd_n1[idx] - 0.0045
        ed_n1_hi[idx] = max(ed_n1_hi[idx], 0.055)
    ed_n1_lo[3] = 0.40  # -43.0 长下误差棒

    td_n2 = np.array([
        -16.6, -13.4, -11.9, -10.3, -8.5, -6.9, -5.3, -3.7,
        -2.2, -0.5, 1.1, 2.7, 4.3, 5.9, 7.5, 9.0,
    ])
    yd_n2 = np.array([
        0.54, 0.48, 0.76, 0.73, 0.51, 1.02, 0.61, 0.42,
        3.55, 0.85, 0.33, 0.058, 0.098, 0.060, 0.020, 0.020,
    ])
    ed_n2_lo = np.minimum(yd_n2 * 0.30, yd_n2 - 0.0055)
    ed_n2_hi = yd_n2 * 0.22
    for idx in [11, 12, 13, 14, 15]:
        ed_n2_lo[idx] = yd_n2[idx] - 0.0045
        ed_n2_hi[idx] = max(ed_n2_hi[idx], 0.032)

    ax_d.set_yscale("log")
    ax_d.errorbar(
        td_n1, yd_n1, yerr=[ed_n1_lo, ed_n1_hi], fmt="o", color=C["band1"],
        markersize=5.2, elinewidth=0.85, capsize=0, markeredgewidth=0, zorder=4,
    )
    ax_d.errorbar(
        td_n2, yd_n2, yerr=[ed_n2_lo, ed_n2_hi], fmt="s", color=C["band2"],
        markersize=4.4, elinewidth=0.85, capsize=0, markeredgewidth=0, zorder=5,
    )

    ax_d.set_ylim(5.0e-3, 8.2)
    ax_d.set_yticks([1e-2, 1e-1, 1e0])
    ax_d.set_ylabel("暴发率 (次/分)", fontsize=10.2, labelpad=6)

    # ------------------------------------------------------------------
    # Panel e: 计数率 (计数/秒) — 高密度离散观测窗口
    # ------------------------------------------------------------------
    # 软 X 射线离散观测轨段 (GTI windows)
    n1_windows = [
        (-49.6, -49.1, 1.45, 0.25), (-48.1, -47.7, 1.25, 0.22), (-46.4, -46.2, 0.78, 0.25),
        (-43.2, -42.8, 1.35, 0.22), (-41.8, -41.4, 1.48, 0.36), (-40.3, -39.8, 1.42, 0.32),
        (-38.7, -38.3, 1.30, 0.28), (-37.2, -36.8, 1.15, 0.24), (-35.6, -35.2, 1.05, 0.24),
        (-34.1, -33.7, 1.08, 0.24), (-32.4, -32.0, 0.98, 0.20), (-30.9, -30.5, 1.02, 0.25),
        (-29.3, -28.9, 0.92, 0.22), (-27.8, -27.4, 0.88, 0.20), (-26.2, -25.8, 0.82, 0.18),
        (-24.7, -24.3, 0.92, 0.18),
        (-15.7, -15.3, 0.95, 0.22), (-14.2, -13.8, 0.92, 0.22), (-12.5, -12.1, 0.88, 0.18),
        (-11.0, -10.6, 0.86, 0.16), (-9.4, -9.0, 2.55, 0.55), (-7.9, -7.5, 2.65, 0.65),
        (-6.2, -5.8, 2.10, 0.40), (-4.9, -4.5, 2.15, 0.35),
        (1.6, 1.9, 4.10, 0.70), (2.7, 3.0, 5.20, 1.65), (4.6, 4.9, 3.25, 0.65),
        (6.3, 6.7, 3.15, 0.75), (9.0, 9.5, 1.95, 0.30),
        (12.2, 12.7, 1.92, 0.35), (14.0, 14.3, 1.78, 0.28), (17.0, 17.3, 1.65, 0.32),
        (23.5, 23.8, 1.95, 0.65), (25.0, 25.1, 1.60, 0.22), (26.5, 26.6, 1.48, 0.20),
        (31.2, 31.6, 1.28, 0.16), (32.8, 33.1, 1.20, 0.16), (34.4, 34.8, 1.22, 0.18),
        (36.0, 36.4, 1.26, 0.18), (37.5, 37.9, 1.25, 0.18), (39.0, 39.4, 1.32, 0.20),
        (42.0, 42.4, 1.22, 0.18), (43.5, 43.9, 1.15, 0.18), (45.0, 45.4, 1.18, 0.16),
        (46.6, 46.9, 1.12, 0.15),
    ]
    tx1_list, cy1_list, ce1_list = [], [], []
    for x0, x1, base, sig in n1_windows:
        n_pts = 16 if (x1 - x0) > 0.25 else 7
        ts = np.linspace(x0, x1, n_pts) + rng.uniform(-0.04, 0.04, n_pts)
        ys = np.clip(rng.normal(base, sig, n_pts), 0.34, 48.0)
        es = ys * rng.uniform(0.08, 0.16, n_pts)
        tx1_list.append(ts)
        cy1_list.append(ys)
        ce1_list.append(es)
    tx1 = np.concatenate(tx1_list)
    cy1 = np.concatenate(cy1_list)
    ce1 = np.concatenate(ce1_list)

    # 硬 X 射线准连续观测 (含 t ≈ -1.8 的剧烈暴发尖峰)
    n2_windows = [
        (-17.1, -15.9), (-15.5, -14.7), (-14.1, -13.1), (-12.5, -11.4),
        (-10.8, -9.5), (-9.2, -7.8), (-7.6, -6.1), (-5.9, -4.4),
        (-4.2, -3.1), (-2.5, 9.6),
    ]
    tx2_list, cy2_list, ce2_list = [], [], []
    for x0, x1 in n2_windows:
        if x1 < -2.8:
            n_pts = int((x1 - x0) * 40)
            ts = rng.uniform(x0, x1, n_pts)
            base = 0.56 + 0.10 * ((ts + 17.0) / 14.0)
            ys = np.clip(base * rng.lognormal(0.0, 0.30, n_pts), 0.29, 2.2)
            es = ys * rng.uniform(0.10, 0.20, n_pts)
        else:
            # 剧烈耀发尖峰 (-2.5..-1.2) + 幂律衰减尾 (-1.2..9.6)
            ts_flare = np.linspace(-2.45, -1.25, 85) + rng.uniform(-0.02, 0.02, 85)
            flare_env = 0.65 + 22.0 * np.exp(-0.5 * ((ts_flare + 1.85) / 0.22) ** 2)
            ys_flare = np.clip(flare_env * rng.lognormal(0.0, 0.26, len(ts_flare)), 1.8, 52.0)

            ts_tail = np.linspace(-1.22, 0.25, 55) + rng.uniform(-0.02, 0.02, 55)
            tail_env = 1.4 + 4.8 * np.exp(-(ts_tail + 1.22) / 0.62)
            ys_tail = np.clip(tail_env * rng.lognormal(0.0, 0.20, len(ts_tail)), 0.9, 14.0)

            # 后续分窗轨道 (保留微弱观测间断)
            ts_late_parts = []
            for a, b in [(0.55, 1.55), (2.10, 3.30), (3.65, 4.90), (5.20, 6.50), (6.80, 8.10), (8.35, 9.60)]:
                ts_late_parts.append(rng.uniform(a, b, 58))
            ts_late = np.concatenate(ts_late_parts)
            late_env = 0.62 + 0.55 * np.exp(-ts_late / 2.2)
            ys_late = np.clip(late_env * rng.lognormal(0.0, 0.22, len(ts_late)), 0.34, 2.2)

            ts = np.concatenate([ts_flare, ts_tail, ts_late])
            ys = np.concatenate([ys_flare, ys_tail, ys_late])
            es = ys * rng.uniform(0.08, 0.16, len(ts))

        tx2_list.append(ts)
        cy2_list.append(ys)
        ce2_list.append(es)
    tx2 = np.concatenate(tx2_list)
    cy2 = np.concatenate(cy2_list)
    ce2 = np.concatenate(ce2_list)

    ax_e.set_yscale("log")
    ax_e.errorbar(
        tx2, cy2, yerr=ce2, fmt="s", color=C["band2"], markersize=1.4,
        elinewidth=0.38, alpha=0.80, capsize=0, markeredgewidth=0, zorder=3,
    )
    ax_e.errorbar(
        tx1, cy1, yerr=ce1, fmt="o", color=C["band1"], markersize=1.7,
        elinewidth=0.40, alpha=0.85, capsize=0, markeredgewidth=0, zorder=4,
    )

    ax_e.set_ylim(0.28, 72.0)
    ax_e.set_yticks([1, 10])
    ax_e.yaxis.set_major_formatter(mticker.ScalarFormatter())
    ax_e.set_ylabel("计数率\n(计数/秒)", fontsize=10.2, labelpad=6)

    # ------------------------------------------------------------------
    # 全局统一坐标轴风格、参考竖线与子图编号 (a–e)
    # ------------------------------------------------------------------
    panel_labels = ["a", "b", "c", "d", "e"]
    for idx, (ax, plbl) in enumerate(zip(axes, panel_labels)):
        ax.set_xlim(*x_lim)
        ax.set_xticks(np.arange(-50, 51, 10))
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_color("#1A1A1A")

        ax.tick_params(
            axis="both", which="major", direction="in", length=4.5, width=0.85,
            color="#1A1A1A", labelsize=9.8, top=False, right=False, pad=4,
        )
        ax.tick_params(
            axis="y", which="minor", direction="in", length=2.4, width=0.65,
            color="#1A1A1A", right=False,
        )
        if idx < 4:
            ax.tick_params(axis="x", which="major", labelbottom=False)
        else:
            ax.tick_params(axis="x", which="major", pad=5)

        # 三条贯穿全图的垂直参考线
        for xv, ls, col, lw in x_vlines:
            ax.axvline(xv, linestyle=ls, color=col, linewidth=lw, zorder=6)

        # 面板左上角粗体小写编号 (严格还原原图跨分隔线定位)
        if idx == 0:
            ax.text(
                -0.125, 1.005, plbl, transform=ax.transAxes,
                fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000",
            )
        else:
            ax.text(
                -0.125, 1.015, plbl, transform=ax.transAxes,
                fontsize=13.5, fontweight="bold", ha="left", va="center", color="#000000",
            )

    ax_e.set_xlabel("相对快速射电暴时间 (小时)", fontsize=10.8, labelpad=6)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
