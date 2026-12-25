# -*- coding: utf-8 -*-
"""1:1 replication of Nature Geoscience Fig. 1 (multi-proxy geological time series)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator, FixedLocator
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _blend_with_white(color, alpha: float):
    r, g, b = _hex_to_rgb(color) if isinstance(color, str) else color[:3]
    return (r * alpha + (1.0 - alpha), g * alpha + (1.0 - alpha), b * alpha + (1.0 - alpha))


def _smooth_curve(knots_age, knots_val, age_grid):
    f = PchipInterpolator(knots_age, knots_val)
    return f(age_grid)


def build_figure():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_theme = bool(env_pal or env_custom or env_cmap)

    if use_theme:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        cmap = plt.get_cmap(env_cmap if env_cmap else "viridis")
        c_mean = pal[0]
        c_ci68 = pal[1]
        c_ci95 = _blend_with_white(pal[1], 0.30)
        c_ref_a = _blend_with_white(pal[2], 0.55)
        c_study_x = _blend_with_white(pal[1], 0.42)
        c_ref_b = pal[5]
        c_ref_b_ec = pal[1]
        c_ref_c = _blend_with_white(pal[3], 0.55)
        c_ref_c_ec = pal[7]
        c_study_b = pal[4]
        c_err_b = _blend_with_white(pal[5], 0.55)
        c_ref_d = pal[7]
        c_ref_e = pal[2]
        c_co2_fill = _blend_with_white(pal[1], 0.25)
        c_temp_fill = _blend_with_white(pal[0], 0.22)
        c_glacial = pal[3]
        c_coal = pal[2]
        c_lip_gray = pal[6]
        c_lip_black = pal[0]
        c_stage = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.94, 12)]
        c_series = [
            matplotlib.colors.to_hex(cmap(0.18)),
            matplotlib.colors.to_hex(cmap(0.38)),
            matplotlib.colors.to_hex(cmap(0.68)),
            matplotlib.colors.to_hex(cmap(0.88)),
        ]
        c_system = [
            matplotlib.colors.to_hex(cmap(0.28)),
            matplotlib.colors.to_hex(cmap(0.78)),
        ]
        c_sys_text = "#FFFFFF"
    else:
        c_mean = "#DC143C"
        c_ci68 = "#5D92EB"
        c_ci95 = "#D8DAF6"
        c_ref_a = "#FFB8BE"
        c_study_x = "#C9CEF2"
        c_ref_b = "#FFF014"
        c_ref_b_ec = "#3B5FCC"
        c_ref_c = "#DFDEF6"
        c_ref_c_ec = "#5B6478"
        c_study_b = "#7B68EE"
        c_err_b = "#E6DB99"
        c_ref_d = "#CFCFCF"
        c_ref_e = "#7CE8C8"
        c_co2_fill = "#C9D3F2"
        c_temp_fill = "#F4CCCC"
        c_glacial = "#79C7FA"
        c_coal = "#90F58A"
        c_lip_gray = "#808080"
        c_lip_black = "#050505"
        c_stage = [
            "#FB8D76",  # 沃德期
            "#FB8069",  # 罗德期
            "#E38776",  # 孔谷期
            "#E37B68",  # 亚丁斯克期
            "#E36E59",  # 萨克马尔期
            "#E36350",  # 阿瑟尔期
            "#CCD4C7",  # 格舍尔期
            "#BFD0C5",  # 卡西莫夫期
            "#B3CBB9",  # 莫斯科期
            "#99C2B5",  # 巴什基尔期
            "#B4BC6C",  # 谢尔普霍夫期
            "#A8B25D",  # 维宪期
        ]
        c_series = [
            "#FB745C",  # 瓜德鲁普世
            "#EF5845",  # 乌拉尔世
            "#7EBCC6",  # 宾夕法尼亚世
            "#6F8554",  # 密西西比世
        ]
        c_system = [
            "#F13B22",  # 二叠纪
            "#63A69A",  # 石炭纪
        ]
        c_sys_text = "#1A1A1A"

    rng = np.random.default_rng(20260743)
    age_min, age_max = 265.0, 335.0
    age_grid = np.linspace(age_min, age_max, 500)
    age_as = 293.5
    age_cp = 298.9

    # Figure sized to match reference 1796 x 1244 (ar = 1.444)
    fig = plt.figure(figsize=(12.2, 8.45), facecolor="#FFFFFF")

    # Exact fractional layout matching reference image: 8 data panels + 1 strat column
    x_left = 0.062
    x_right = 0.994
    y_bot = 0.095
    y_top = 0.848
    n_cols = 9
    gap = 0.0074
    panel_w = (x_right - x_left - gap * (n_cols - 1)) / n_cols
    panel_h = y_top - y_bot

    axes = []
    for i in range(n_cols):
        ax = fig.add_axes([x_left + i * (panel_w + gap), y_bot, panel_w, panel_h])
        ax.set_ylim(age_max, age_min)
        for sp in ax.spines.values():
            sp.set_linewidth(0.7)
            sp.set_color("#222222")
        axes.append(ax)

    ax_a, ax_b, ax_c, ax_d, ax_e, ax_f, ax_g, ax_h, ax_st = axes

    # Shared horizontal reference lines (A-S dashed, C-P solid)
    for ax in axes[:-1]:
        ax.axhline(age_as, color="#8C8C8C", linestyle="--", linewidth=0.75, zorder=2)
        ax.axhline(age_cp, color="#4A4A4A", linestyle="-", linewidth=0.75, zorder=2)
        ax.tick_params(axis="x", labelsize=8.8, length=3.2, width=0.65, pad=4, color="#222222")
        if ax is not ax_a:
            ax.set_yticks([])

    # Left y-axis styling (panel a only)
    ax_a.yaxis.set_major_locator(FixedLocator([270, 280, 290, 300, 310, 320, 330]))
    ax_a.yaxis.set_minor_locator(MultipleLocator(2.5))
    ax_a.tick_params(axis="y", which="major", labelsize=9.0, length=4.5, width=0.7, pad=4, color="#222222")
    ax_a.tick_params(axis="y", which="minor", length=2.4, width=0.55, color="#444444")
    ax_a.set_ylabel("年龄 (Ma)", fontsize=10.8, labelpad=6, color="#111111")

    # =========================================================================
    # Panel a: δ13C (‰)
    # =========================================================================
    c13_knots_a = np.array([265, 269, 273, 277, 280, 284, 288, 292, 297, 301, 305, 309, 315, 320, 325, 329, 332, 335])
    c13_knots_v = np.array([5.2, 5.2, 5.5, 6.2, 6.8, 5.8, 4.3, 4.2, 5.0, 4.1, 3.4, 4.3, 5.0, 4.1, 3.7, 2.7, 1.3, -0.3])
    c13_mean = _smooth_curve(c13_knots_a, c13_knots_v, age_grid)
    c13_hw68 = np.interp(age_grid, [265, 318, 326, 335], [0.05, 0.08, 0.16, 0.22])
    c13_hw95 = np.interp(age_grid, [265, 318, 326, 335], [0.09, 0.14, 0.28, 0.36])

    # Dense clustered 'x' scatter points mimicking raw isotope measurements
    n_c13 = 440
    a_c13_s = np.concatenate([
        rng.uniform(265.2, 278.0, 120),
        rng.uniform(278.0, 290.0, 55),
        rng.uniform(290.0, 300.0, 115),
        rng.uniform(300.0, 316.0, 90),
        rng.uniform(316.0, 334.8, 60),
    ])
    v_c13_base = _smooth_curve(c13_knots_a, c13_knots_v, a_c13_s)
    v_c13_s = v_c13_base + rng.normal(0.0, 1.35, len(a_c13_s))
    # Add occasional outliers matching reference
    out_idx = rng.choice(len(a_c13_s), 26, replace=False)
    v_c13_s[out_idx] += rng.choice([-2.8, 2.8], size=26)
    ax_a.scatter(v_c13_s, a_c13_s, marker="x", s=26, linewidths=0.75, color=c_study_x, alpha=0.62, zorder=1)

    ax_a.fill_betweenx(age_grid, c13_mean - c13_hw95, c13_mean + c13_hw95, color=c_ci95, alpha=0.55, linewidth=0, zorder=3)
    ax_a.plot(c13_mean, age_grid, color=c_mean, linewidth=1.25, zorder=4)
    ax_a.plot(c13_mean - c13_hw68, age_grid, color=c_ci68, linewidth=0.9, zorder=5)
    ax_a.plot(c13_mean + c13_hw68, age_grid, color=c_ci68, linewidth=0.9, zorder=5)

    ax_a.text(0.20, age_as - 0.55, "阿-萨", fontsize=8.0, color="#4A4A4A", va="bottom", ha="left", zorder=6)
    ax_a.text(0.20, age_cp - 0.55, "石-二", fontsize=8.0, color="#333333", va="bottom", ha="left", zorder=6)
    ax_a.set_xlim(-0.2, 10.2)
    ax_a.set_xticks([0, 5, 10])
    ax_a.set_xlabel("δ$^{13}$C (‰)", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Panel b: δ18O (‰)
    # =========================================================================
    o18_knots_a = np.array([265, 269, 273, 277, 281, 284, 287, 291, 295, 299, 304, 308, 312, 316, 320, 324, 329, 333, 335])
    o18_knots_v = np.array([0.4, -1.4, -2.5, -1.6, 0.0, 0.3, -0.3, -2.2, -3.0, -2.6, -2.5, -2.4, -2.3, -1.3, -0.8, -1.7, -3.4, -3.8, -3.6])
    o18_mean = _smooth_curve(o18_knots_a, o18_knots_v, age_grid)
    o18_hw68 = np.interp(age_grid, [265, 314, 322, 335], [0.08, 0.10, 0.22, 0.28])
    o18_hw95 = np.interp(age_grid, [265, 314, 322, 335], [0.14, 0.18, 0.36, 0.45])

    # Discrete horizontal bands of reference sequence A circles
    horizons_a = [
        (266.2, -2.8, 1.0, 36),
        (271.8, -3.5, 1.2, 42),
        (276.2, -1.5, 1.0, 26),
        (286.8, -2.8, 1.3, 44),
        (290.8, -2.0, 0.9, 24),
        (294.2, -2.8, 0.8, 18),
        (300.1, -3.2, 0.9, 22),
        (301.4, -3.1, 0.9, 20),
        (303.2, -3.2, 1.0, 24),
        (305.5, -2.8, 1.0, 22),
        (311.2, -1.5, 1.1, 30),
        (319.5, -2.5, 1.1, 34),
        (324.5, -3.6, 1.1, 28),
        (326.8, -4.0, 1.0, 24),
        (330.0, -3.2, 0.9, 22),
        (333.2, -3.8, 1.1, 28),
    ]
    for h_age, h_mu, h_sd, h_n in horizons_a:
        xs = np.clip(rng.normal(h_mu, h_sd * 1.15, h_n), -7.1, 1.9)
        ys = np.full(h_n, h_age) + rng.normal(0.0, 0.14, h_n)
        ax_b.scatter(xs, ys, s=18, color=c_ref_a, alpha=0.45, linewidths=0, zorder=1)

    # Study 'x' scatter
    a_o18_s = np.concatenate([
        rng.uniform(265.2, 278.0, 100),
        rng.uniform(278.0, 290.0, 50),
        rng.uniform(290.0, 300.0, 110),
        rng.uniform(300.0, 316.0, 85),
        rng.uniform(316.0, 334.8, 65),
    ])
    v_o18_base = _smooth_curve(o18_knots_a, o18_knots_v, a_o18_s)
    v_o18_s = np.clip(v_o18_base + rng.normal(0.0, 1.45, len(a_o18_s)), -7.2, 2.0)
    ax_b.scatter(v_o18_s, a_o18_s, marker="x", s=24, linewidths=0.75, color=c_study_x, alpha=0.58, zorder=2)

    ax_b.fill_betweenx(age_grid, o18_mean - o18_hw95, o18_mean + o18_hw95, color=c_ci95, alpha=0.55, linewidth=0, zorder=3)
    ax_b.plot(o18_mean, age_grid, color=c_mean, linewidth=1.25, zorder=4)
    ax_b.plot(o18_mean - o18_hw68, age_grid, color=c_ci68, linewidth=0.9, zorder=5)
    ax_b.plot(o18_mean + o18_hw68, age_grid, color=c_ci68, linewidth=0.9, zorder=5)

    ax_b.set_xlim(-7.5, 2.5)
    ax_b.set_xticks([-5, 0])
    ax_b.set_xlabel("δ$^{18}$O (‰)", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Panel c: 87Sr/86Sr
    # =========================================================================
    sr_knots_a = np.array([265, 269, 273, 277, 281, 285, 289, 293, 297, 301, 305, 310, 315, 320, 325, 329, 332, 335])
    sr_knots_v = np.array([
        0.70680, 0.70698, 0.70700, 0.70702, 0.70713, 0.70726, 0.70739,
        0.70762, 0.70793, 0.70820, 0.70829, 0.70834, 0.70836, 0.70823,
        0.70788, 0.70778, 0.70791, 0.70815,
    ])
    sr_mean = _smooth_curve(sr_knots_a, sr_knots_v, age_grid)
    sr_hw68 = np.full_like(age_grid, 0.000018)
    sr_hw95 = np.full_like(age_grid, 0.000034)

    a_sr_s = np.concatenate([
        rng.uniform(265.2, 278.0, 95),
        rng.uniform(278.0, 290.0, 40),
        rng.uniform(290.0, 300.0, 145),
        rng.uniform(300.0, 316.0, 110),
        rng.uniform(316.0, 334.8, 55),
    ])
    v_sr_s = _smooth_curve(sr_knots_a, sr_knots_v, a_sr_s) + rng.normal(0.0, 0.00011, len(a_sr_s))
    ax_c.scatter(v_sr_s, a_sr_s, marker="x", s=26, linewidths=0.75, color=c_study_x, alpha=0.62, zorder=1)

    ax_c.fill_betweenx(age_grid, sr_mean - sr_hw95, sr_mean + sr_hw95, color=c_ci95, alpha=0.55, linewidth=0, zorder=3)
    ax_c.plot(sr_mean, age_grid, color=c_mean, linewidth=1.2, zorder=4)
    ax_c.plot(sr_mean - sr_hw68, age_grid, color=c_ci68, linewidth=0.85, zorder=5)
    ax_c.plot(sr_mean + sr_hw68, age_grid, color=c_ci68, linewidth=0.85, zorder=5)

    ax_c.set_xlim(0.7065, 0.7090)
    ax_c.set_xticks([0.707, 0.708, 0.709])
    ax_c.set_xticklabels(["0.707", "0.708", "0.709"], fontsize=8.4)
    ax_c.set_xlabel("$^{87}$Sr/$^{86}$Sr", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Panel d: δ11B (‰)
    # =========================================================================
    b_knots_a = np.array([265, 270, 275, 280, 285, 290, 295, 300, 305, 310, 315, 320, 325, 330, 335])
    b_knots_v = np.array([13.6, 13.8, 13.8, 13.1, 12.1, 12.5, 15.0, 16.4, 17.4, 17.3, 16.8, 16.5, 16.1, 16.0, 16.1])
    b_mean = _smooth_curve(b_knots_a, b_knots_v, age_grid)
    b_hw68 = np.interp(age_grid, [265, 295, 315, 335], [0.22, 0.30, 0.42, 0.35])
    b_hw95 = b_hw68 * 1.65

    ax_d.fill_betweenx(age_grid, b_mean - b_hw95, b_mean + b_hw95, color=c_ci95, alpha=0.5, linewidth=0, zorder=1)
    ax_d.plot(b_mean, age_grid, color=c_mean, linewidth=1.05, zorder=2)
    ax_d.plot(b_mean - b_hw68, age_grid, color=c_ci68, linewidth=0.75, zorder=2)
    ax_d.plot(b_mean + b_hw68, age_grid, color=c_ci68, linewidth=0.75, zorder=2)

    # Reference sequence C (lavender circles with dark rim & horizontal khaki errorbars)
    ref_c_ages = np.array([
        268.8, 269.1, 270.1, 270.3, 275.8, 276.0, 276.2,
        292.2, 292.6, 293.0, 294.7, 295.0, 295.8, 296.3, 296.7,
        299.1, 299.3, 299.5, 299.8, 300.5, 301.2, 302.5, 303.0, 303.3, 303.6,
        304.2, 304.6, 304.8, 305.2, 305.5, 306.8, 307.1, 307.4, 308.0, 308.5,
        308.7, 309.8, 311.1, 311.6, 313.5, 313.8, 319.6, 320.2, 320.4,
    ])
    ref_c_vals = np.array([
        14.6, 11.8, 10.7, 11.3, 12.1, 14.3, 19.2,
        18.2, 16.5, 19.5, 20.5, 17.5, 15.6, 17.2, 18.8,
        11.2, 19.4, 21.8, 22.8, 24.1, 17.8, 16.5, 13.8, 15.0, 16.1,
        17.3, 18.6, 19.4, 21.4, 20.1, 15.5, 16.2, 20.6, 17.4, 15.8,
        16.8, 16.2, 17.8, 17.5, 18.1, 16.5, 9.6, 13.4, 15.5,
    ])
    ref_c_err = rng.uniform(1.6, 3.8, len(ref_c_ages))
    ax_d.errorbar(ref_c_vals, ref_c_ages, xerr=ref_c_err, fmt="o",
                  ms=4.9, mfc=c_ref_c, mec=c_ref_c_ec, mew=0.8,
                  ecolor=c_err_b, elinewidth=1.0, capsize=0, zorder=4)

    # Reference sequence B (yellow circles with blue rim)
    ref_b_ages = np.array([292.1, 293.0, 299.8, 300.2, 303.6])
    ref_b_vals = np.array([12.4, 14.8, 14.0, 17.1, 17.6])
    ax_d.errorbar(ref_b_vals, ref_b_ages, xerr=np.full(5, 2.2), fmt="o",
                  ms=5.1, mfc=c_ref_b, mec=c_ref_b_ec, mew=0.8,
                  ecolor=c_err_b, elinewidth=1.0, capsize=0, zorder=5)

    # This study (solid medium-slateblue circles, distinctive clusters)
    sb_clusters = [
        (266.0, 13.0, 0.7, 0.9, 14),
        (273.0, 14.5, 0.25, 0.9, 9),
        (276.2, 13.6, 0.2, 0.4, 3),
        (279.0, 13.2, 0.2, 0.4, 2),
        (283.0, 11.7, 0.2, 0.6, 3),
        (289.8, 13.0, 0.3, 0.9, 4),
        (292.2, 14.0, 0.2, 0.5, 3),
        (296.3, 17.4, 0.25, 0.8, 5),
        (300.1, 17.8, 0.25, 0.8, 4),
        (303.5, 16.5, 0.3, 0.6, 3),
        (306.8, 17.6, 0.35, 0.7, 5),
        (310.0, 17.3, 0.4, 0.7, 6),
        (312.2, 16.9, 0.4, 0.6, 5),
        (313.8, 16.4, 0.25, 0.7, 5),
        (328.5, 17.0, 0.15, 1.3, 9),
        (332.2, 17.5, 1.1, 0.8, 16),
    ]
    sb_x, sb_y = [], []
    for mu_a, mu_v, sd_a, sd_v, n_pt in sb_clusters:
        sb_y.extend(np.clip(rng.normal(mu_a, sd_a, n_pt), 265.1, 334.9))
        sb_x.extend(np.clip(rng.normal(mu_v, sd_v, n_pt), 8.0, 23.0))
    ax_d.scatter(sb_x, sb_y, s=26, color=c_study_b, edgecolors="none", alpha=0.92, zorder=6)

    ax_d.set_xlim(4.0, 27.5)
    ax_d.set_xticks([10, 15, 20, 25])
    ax_d.set_xlabel("δ$^{11}$B (‰)", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Panel e: CO2 (ppm)
    # =========================================================================
    co2_a = np.array([265, 270, 275, 279, 283, 287, 290, 293, 296, 300, 304, 308, 313, 318, 323, 328, 332, 335])
    co2_m = np.array([210, 240, 250, 360, 620, 960, 690, 380, 230, 210, 290, 250, 280, 300, 270, 210, 150, 145])
    co2_mean = _smooth_curve(co2_a, co2_m, age_grid)
    co2_lo68 = np.maximum(55, co2_mean * np.interp(age_grid, [265, 287, 300, 335], [0.70, 0.56, 0.65, 0.68]))
    co2_hi68 = np.minimum(2480, co2_mean * np.interp(age_grid, [265, 287, 300, 335], [1.45, 1.55, 1.48, 1.45]))
    co2_lo95 = np.maximum(30, co2_mean * np.interp(age_grid, [265, 287, 300, 335], [0.50, 0.35, 0.45, 0.48]))
    co2_hi95 = np.minimum(2480, co2_mean * np.interp(age_grid, [265, 287, 300, 335], [2.40, 2.55, 2.15, 2.05]))

    tmp_m = co2_m * np.array([1.55, 1.52, 1.55, 1.52, 1.32, 1.07, 1.15, 1.35, 1.35, 1.25, 1.18, 1.20, 1.16, 1.15, 1.12, 1.10, 1.10, 1.10])
    tmp_mean = _smooth_curve(co2_a, tmp_m, age_grid)
    tmp_lo68 = np.maximum(65, tmp_mean * 0.68)
    tmp_hi68 = np.minimum(2480, tmp_mean * 1.48)
    tmp_lo95 = np.maximum(35, tmp_mean * 0.48)
    tmp_hi95 = np.minimum(2480, tmp_mean * 2.25)

    # Shaded 5-95% plumes
    ax_e.fill_betweenx(age_grid, tmp_lo95, tmp_hi95, color=c_temp_fill, alpha=0.45, linewidth=0, zorder=1)
    ax_e.fill_betweenx(age_grid, co2_lo95, co2_hi95, color=c_co2_fill, alpha=0.52, linewidth=0, zorder=2)

    # Reference sequence D (gray cross errorbars)
    rd_y = np.array([271.2, 277.5, 284.0, 287.2, 288.5, 294.5, 299.0, 304.2, 308.0, 313.5, 318.2, 326.0, 333.5])
    rd_x = np.array([420, 1180, 640, 810, 920, 480, 490, 560, 420, 480, 430, 390, 410])
    rd_el = np.array([150, 320, 220, 280, 260, 180, 190, 210, 150, 180, 160, 150, 140])
    rd_eh = np.array([240, 620, 390, 580, 480, 280, 280, 720, 260, 310, 280, 260, 280])
    ax_e.errorbar(rd_x, rd_y, xerr=[rd_el, rd_eh], yerr=0.25, fmt="none",
                  ecolor=c_ref_d, elinewidth=0.85, alpha=0.8, zorder=3)

    # Reference sequence E (teal/mint cross errorbars including iconic wide Permian spikes)
    re_y = np.array([
        273.2, 277.0, 282.5, 286.8, 287.5, 288.2, 289.2,
        296.5, 299.5, 300.2, 301.0, 302.2, 303.5, 304.2, 304.8, 305.5,
        306.0, 306.8, 307.2, 307.6, 308.0, 308.4, 308.8, 309.2,
        309.6, 310.0, 310.8, 311.5, 312.1, 312.6, 313.0, 313.4,
    ])
    re_x = np.array([
        740, 1020, 1050, 1280, 1380, 960, 860,
        930, 710, 620, 560, 590, 680, 880, 530, 490,
        520, 460, 540, 520, 480, 580, 620, 510,
        470, 610, 560, 550, 490, 500, 520, 540,
    ])
    re_el = np.array([
        240, 520, 540, 680, 690, 480, 420,
        450, 340, 280, 240, 260, 290, 390, 230, 210,
        220, 210, 240, 220, 210, 250, 270, 220,
        210, 250, 230, 230, 220, 210, 220, 240,
    ])
    re_eh = np.array([
        310, 1520, 1490, 1260, 1160, 1580, 1150,
        1610, 880, 650, 480, 490, 450, 640, 380, 360,
        370, 350, 390, 380, 360, 420, 430, 380,
        360, 420, 380, 350, 330, 310, 330, 350,
    ])
    ax_e.errorbar(re_x, re_y, xerr=[re_el, re_eh], yerr=0.34, fmt="none",
                  ecolor=c_ref_e, elinewidth=1.08, alpha=0.90, zorder=4)

    # Mean & 16-84% / 5-95% curves (solid = CO2, dashed = CO2 Temp.)
    ax_e.plot(co2_mean, age_grid, color=c_mean, linewidth=1.2, linestyle="-", zorder=6)
    ax_e.plot(co2_lo68, age_grid, color=c_ci68, linewidth=0.75, linestyle="-", zorder=5)
    ax_e.plot(co2_hi68, age_grid, color=c_ci68, linewidth=0.75, linestyle="-", zorder=5)
    ax_e.plot(co2_lo95, age_grid, color=c_ci95, linewidth=0.65, linestyle="-", zorder=5)
    ax_e.plot(co2_hi95, age_grid, color=c_ci95, linewidth=0.65, linestyle="-", zorder=5)

    ax_e.plot(tmp_mean, age_grid, color=c_mean, linewidth=1.0, linestyle="--", zorder=6)
    ax_e.plot(tmp_lo68, age_grid, color=c_ci68, linewidth=0.68, linestyle="--", zorder=5)
    ax_e.plot(tmp_hi68, age_grid, color=c_ci68, linewidth=0.68, linestyle="--", zorder=5)
    ax_e.plot(tmp_lo95, age_grid, color=c_ci95, linewidth=0.6, linestyle="--", zorder=5)
    ax_e.plot(tmp_hi95, age_grid, color=c_ci95, linewidth=0.6, linestyle="--", zorder=5)

    ax_e.set_xlim(0, 2550)
    ax_e.set_xticks([0, 1000, 2000])
    ax_e.set_xticklabels(["0", "1,000", "2,000"], fontsize=8.5)
    ax_e.set_xlabel("CO$_2$ (ppm)", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Panel f: Glacial deposits (step plot)
    # =========================================================================
    gl_ages = [265.0, 266.0, 266.0, 273.0, 273.0, 283.5, 283.5, 290.1, 290.1,
               293.5, 293.5, 298.9, 298.9, 303.7, 303.7, 307.0, 307.0, 315.2,
               315.2, 323.2, 323.2, 330.9, 330.9, 335.0]
    gl_vals = [1.0, 1.0, 2.0, 2.0, 6.0, 6.0, 10.0, 10.0, 46.0,
               46.0, 58.0, 58.0, 44.0, 44.0, 37.0, 37.0, 39.0, 39.0,
               29.0, 29.0, 16.0, 16.0, 12.0, 12.0]
    ax_f.plot(gl_vals, gl_ages, color=c_glacial, linewidth=1.45, zorder=4)
    ax_f.set_xlim(0, 65)
    ax_f.set_xticks([0, 20, 40, 60])
    ax_f.set_xlabel("冰川沉积", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Panel g: Coal forests
    # =========================================================================
    cf_ages = [265.0, 273.0, 283.5, 288.0, 290.1, 293.5, 298.9, 298.9, 303.7,
               303.7, 307.0, 307.0, 308.8, 308.8, 311.0, 311.0, 312.5, 312.5,
               315.2, 320.0, 323.2]
    cf_vals = [320, 140, 140, 1780, 1740, 1690, 1690, 1130, 1130,
               1170, 1170, 2480, 2480, 1780, 1780, 1800, 1800, 1860,
               1860, 490, 490]
    ax_g.plot(cf_vals, cf_ages, color=c_coal, linewidth=1.45, zorder=4)
    ax_g.set_xlim(0, 2600)
    ax_g.set_xticks([0, 1000, 2000])
    ax_g.set_xticklabels(["0", "1,000", "2,000"], fontsize=8.5)
    ax_g.set_xlabel("成煤林带", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Panel h: LIPs (inverted latitude x-axis 60 -> -60)
    # =========================================================================
    lip_w = 14.8
    # 塔里木 (Tarim)
    ax_h.add_patch(mpatches.Rectangle((31 - lip_w / 2, 265.0), lip_w, 292.5 - 265.0,
                                      facecolor=c_lip_gray, edgecolor="none", zorder=3))
    ax_h.add_patch(mpatches.Rectangle((31 - lip_w / 2, 267.5), lip_w, 287.0 - 267.5,
                                      facecolor=c_lip_black, edgecolor="none", zorder=4))
    ax_h.text(46.2, 277.0, "塔里木", rotation=90, fontsize=8.8, va="center", ha="center", color="#111111", zorder=5)

    # 扎朵 (Zaduo)
    ax_h.add_patch(mpatches.Rectangle((-14 - lip_w / 2, 276.0), lip_w, 283.0 - 276.0,
                                      facecolor=c_lip_gray, edgecolor="none", zorder=3))
    ax_h.text(-14.0, 271.2, "扎朵", rotation=90, fontsize=8.8, va="center", ha="center", color="#111111", zorder=5)

    # 潘贾尔 (Panjal)
    ax_h.add_patch(mpatches.Rectangle((-43 - lip_w / 2, 285.8), lip_w, 292.5 - 285.8,
                                      facecolor=c_lip_gray, edgecolor="none", zorder=3))
    ax_h.add_patch(mpatches.Rectangle((-43 - lip_w / 2, 288.0), lip_w, 290.0 - 288.0,
                                      facecolor=c_lip_black, edgecolor="none", zorder=4))
    ax_h.text(-43.0, 280.8, "潘贾尔", rotation=90, fontsize=8.8, va="center", ha="center", color="#111111", zorder=5)

    # 华南省 (SCLIP)
    ax_h.add_patch(mpatches.Rectangle((8 - lip_w / 2, 292.5), lip_w, 301.2 - 292.5,
                                      facecolor=c_lip_gray, edgecolor="none", zorder=3))
    ax_h.add_patch(mpatches.Rectangle((8 - lip_w / 2, 296.3), lip_w, 297.8 - 296.3,
                                      facecolor=c_lip_black, edgecolor="none", zorder=4))
    ax_h.text(8.0, 305.5, "华南省", rotation=90, fontsize=8.8, va="center", ha="center", color="#111111", zorder=5)

    ax_h.set_xlim(60, -60)
    ax_h.set_xticks([60, 0, -60])
    ax_h.set_xlabel("大火成岩省", fontsize=10.2, labelpad=6)

    # =========================================================================
    # Right-most stratigraphic timescale column
    # =========================================================================
    ax_st.set_xlim(0, 1)
    ax_st.set_xticks([])
    ax_st.set_yticks([])

    stages = [
        ("沃德期", 265.0, 268.8, c_stage[0]),
        ("罗德期", 268.8, 273.0, c_stage[1]),
        ("孔谷期", 273.0, 283.5, c_stage[2]),
        ("亚丁斯克期", 283.5, 290.1, c_stage[3]),
        ("萨克马尔期", 290.1, 293.5, c_stage[4]),
        ("阿瑟尔期", 293.5, 298.9, c_stage[5]),
        ("格舍尔期", 298.9, 303.7, c_stage[6]),
        ("卡西莫夫期", 303.7, 307.0, c_stage[7]),
        ("莫斯科期", 307.0, 315.2, c_stage[8]),
        ("巴什基尔期", 315.2, 323.2, c_stage[9]),
        ("谢尔普霍夫期", 323.2, 330.9, c_stage[10]),
        ("维宪期", 330.9, 335.0, c_stage[11]),
    ]
    series_list = [
        ("瓜德世", 265.0, 273.0, c_series[0]),
        ("乌拉尔世", 273.0, 298.9, c_series[1]),
        ("宾夕法尼亚世", 298.9, 323.2, c_series[2]),
        ("密西西比世", 323.2, 335.0, c_series[3]),
    ]
    systems_list = [
        ("二叠纪", 265.0, 298.9, c_system[0]),
        ("石炭纪", 298.9, 335.0, c_system[1]),
    ]

    w_stage = 0.60
    w_series = 0.20
    w_system = 0.20

    for label, y0, y1, col in stages:
        ax_st.add_patch(mpatches.Rectangle((0.0, y0), w_stage, y1 - y0,
                                           facecolor=col, edgecolor="#333333", linewidth=0.35, zorder=2))
        fs = 7.3 if len(label) >= 6 else (7.7 if len(label) >= 5 else 8.1)
        tc = "#FFFFFF" if (use_theme and sum(_hex_to_rgb(col)) < 1.3) else "#111111"
        ax_st.text(w_stage * 0.5, (y0 + y1) * 0.5, label, fontsize=fs,
                   va="center", ha="center", color=tc, zorder=3)

    for label, y0, y1, col in series_list:
        ax_st.add_patch(mpatches.Rectangle((w_stage, y0), w_series, y1 - y0,
                                           facecolor=col, edgecolor="#222222", linewidth=0.6, zorder=2))
        fs = 7.0 if len(label) >= 6 else 7.6
        tc = "#FFFFFF" if (use_theme and sum(_hex_to_rgb(col)) < 1.3) else "#111111"
        ax_st.text(w_stage + w_series * 0.5, (y0 + y1) * 0.5, label, rotation=90,
                   fontsize=fs, va="center", ha="center", color=tc, zorder=3)

    for label, y0, y1, col in systems_list:
        ax_st.add_patch(mpatches.Rectangle((w_stage + w_series, y0), w_system, y1 - y0,
                                           facecolor=col, edgecolor="#222222", linewidth=0.65, zorder=2))
        ax_st.text(w_stage + w_series + w_system * 0.5, (y0 + y1) * 0.5, label, rotation=90,
                   fontsize=8.4, va="center", ha="center", color=c_sys_text, zorder=3)

    # Bold boundary line between Permian and Carboniferous across strat column
    ax_st.axhline(age_cp, color="#111111", linewidth=0.9, zorder=4)

    # =========================================================================
    # Panel labels (a - h) above top-left corner of each data panel
    # =========================================================================
    for idx, letter in enumerate(["a", "b", "c", "d", "e", "f", "g", "h"]):
        px = x_left + idx * (panel_w + gap)
        fig.text(px + 0.001, y_top + 0.016, letter, fontsize=14.0, fontweight="bold",
                 ha="left", va="bottom", color="#111111")

    # =========================================================================
    # Top 4-column legends matching original layout cleanly
    # =========================================================================
    # Col 1: Mean, 16% & 84%, 5% & 95%
    leg1_handles = [
        Line2D([0], [0], color=c_mean, lw=2.0, label="均值"),
        Line2D([0], [0], color=c_ci68, lw=2.0, label="16% 与 84%"),
        Line2D([0], [0], color=c_ci95, lw=2.6, label="5% 与 95%"),
    ]
    fig.legend(handles=leg1_handles, loc="upper left", bbox_to_anchor=(0.060, 0.985),
               frameon=False, fontsize=9.2, handlelength=1.1, handletextpad=0.55, labelspacing=0.45)

    # Col 2: Ref A, This study
    leg2_handles = [
        Line2D([0], [0], marker="o", color="none", mfc=c_ref_a, mec="none", ms=6.2, alpha=0.85, label="参考序列 A"),
        Line2D([0], [0], marker="x", color="none", mec=c_ci68, mew=1.4, ms=6.0, label="本研究"),
    ]
    fig.legend(handles=leg2_handles, loc="upper left", bbox_to_anchor=(0.185, 0.985),
               frameon=False, fontsize=9.2, handlelength=1.1, handletextpad=0.55, labelspacing=0.45)

    # Col 3: Ref B, Ref C, This study
    leg3_handles = [
        Line2D([0], [0], marker="o", color="none", mfc=c_ref_b, mec=c_ref_b_ec, mew=0.9, ms=6.2, label="参考序列 B"),
        Line2D([0], [0], marker="o", color="none", mfc=c_ref_c, mec=c_ref_c_ec, mew=0.9, ms=6.2, label="参考序列 C"),
        Line2D([0], [0], marker="o", color="none", mfc=c_study_b, mec="none", ms=6.2, label="本研究"),
    ]
    fig.legend(handles=leg3_handles, loc="upper left", bbox_to_anchor=(0.312, 0.985),
               frameon=False, fontsize=9.2, handlelength=1.1, handletextpad=0.55, labelspacing=0.45)

    # Col 4: Ref D, Ref E, This study CO2, This study CO2 (Temp.)
    leg4_handles = [
        Line2D([0], [0], marker="+", color="none", mec=c_ref_d, mew=1.6, ms=7.2, label="参考序列 D"),
        Line2D([0], [0], marker="+", color="none", mec=c_ref_e, mew=1.6, ms=7.2, label="参考序列 E"),
        mpatches.Patch(facecolor=c_co2_fill, edgecolor="none", alpha=0.55, label="— 本研究 CO$_2$"),
        mpatches.Patch(facecolor=c_temp_fill, edgecolor="none", alpha=0.55, label="--- 本研究 CO$_2$ (温度)"),
    ]
    fig.legend(handles=leg4_handles, loc="upper left", bbox_to_anchor=(0.458, 0.992),
               frameon=False, fontsize=9.2, handlelength=1.15, handletextpad=0.55, labelspacing=0.35)

    return fig


def main():
    fig = build_figure()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
