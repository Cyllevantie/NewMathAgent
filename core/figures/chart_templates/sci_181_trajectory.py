import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_theme:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        return {
            "donor": pal[0],
            "single": pal[1],
            "gainer": pal[2],
            "accent_red": pal[0],
            "obs_purple": pal[3],
            "obs_green": pal[4],
            "obs_blue": pal[1],
            "obs_steel": pal[5],
            "obs_yellow": pal[6],
            "band": "#E5E8EC",
            "band_text": "#6E7378",
            "ref_gray": "#7B8086",
            "err_gray": "#7D7F82",
            "box_bg": "#F7EFC7",
        }
    return {
        "donor": "#B60D2D",
        "single": "#6F89EA",
        "gainer": "#F3A18B",
        "accent_red": "#EE141E",
        "obs_purple": "#7B1A7B",
        "obs_green": "#158E1C",
        "obs_blue": "#001AF8",
        "obs_steel": "#4A81AE",
        "obs_yellow": "#F5D916",
        "band": "#E6E6E7",
        "band_text": "#877980",
        "ref_gray": "#877980",
        "err_gray": "#7D7D80",
        "box_bg": "#FBF3C6",
    }


def _mix_track(n0, c0, o0, n1, c1, o1, f):
    n = (1.0 - f) * n0 + f * n1
    c = (1.0 - f) * c0 + f * c1
    o = (1.0 - f) * o0 + f * o1
    return np.log10(n / o), np.log10(n / c)


def _generate_populations(seed=20250411):
    rng = np.random.default_rng(seed)

    # ---- 1. 供体演化支 (Mass donors, deep crimson cloud) ----
    donor_spine_x = np.array([
        -0.36, -0.22, -0.05, 0.14, 0.34, 0.56, 0.78, 1.00,
        1.22, 1.44, 1.66, 1.85, 1.98, 2.02, 2.12, 2.25,
        2.34, 2.38, 2.34, 2.26, 2.18, 2.06, 1.95, 1.85, 1.72,
    ])
    donor_spine_y = np.array([
        0.10, 0.30, 0.50, 0.72, 0.90, 1.13, 1.33, 1.56,
        1.76, 1.93, 2.08, 2.19, 2.24, 2.40, 2.28, 2.12,
        1.94, 1.68, 1.42, 1.16, 0.95, 0.72, 0.44, 0.27, 0.08,
    ])

    donor_x = []
    donor_y = []

    # Main upper rising ribbon
    t_main = np.linspace(0.0, 0.66, 480)
    idx_grid = np.linspace(0.0, 1.0, len(donor_spine_x))
    bx = np.interp(t_main, idx_grid, donor_spine_x)
    by = np.interp(t_main, idx_grid, donor_spine_y)
    # Slightly thicker toward top-right equilibrium region
    spread_x = 0.025 + 0.042 * (t_main / 0.66)
    spread_y = 0.032 + 0.058 * (t_main / 0.66)
    # Slight upward shift relative to blue baseline
    donor_x.append(bx + rng.normal(0.0, spread_x))
    donor_y.append(by + rng.uniform(-0.04, 0.09, size=len(t_main)) + rng.normal(0.0, spread_y * 0.6))

    # Dense bulge around the top-right peak (x ~ 1.92..2.12, y ~ 2.00..2.46)
    donor_x.append(rng.normal(2.01, 0.055, 110))
    donor_y.append(rng.normal(2.30, 0.095, 110))
    donor_x.append(rng.normal(2.07, 0.085, 85))
    donor_y.append(rng.normal(2.12, 0.085, 85))
    donor_x.append(rng.normal(1.88, 0.14, 90))
    donor_y.append(rng.normal(2.08, 0.09, 90))

    # Right curved downward turn (x ~ 2.15..2.38, y ~ 1.05..2.15)
    theta = np.linspace(-0.15, 1.45, 220)
    rx = 2.16 + 0.21 * np.cos(theta) + rng.normal(0.0, 0.038, len(theta))
    ry = 1.62 + 0.45 * np.sin(theta) + rng.normal(0.0, 0.048, len(theta))
    donor_x.append(rx)
    donor_y.append(ry)

    # Descending branch down to (1.70, 0.06)
    t_desc = np.linspace(0.0, 1.0, 130)
    dx = 2.34 - 0.64 * (t_desc ** 1.12) + rng.normal(0.0, 0.030, len(t_desc))
    dy = 1.45 - 1.38 * t_desc + rng.normal(0.0, 0.038, len(t_desc))
    donor_x.append(dx)
    donor_y.append(dy)

    # Discrete red outliers/tail markers matching original composition
    tail_pts = np.array([
        [2.05, 0.73], [1.99, 0.53], [1.96, 0.43], [1.91, 0.36],
        [1.86, 0.29], [1.81, 0.23], [1.72, 0.31], [1.69, 0.05],
        [1.34, 0.15], [1.17, 1.13], [0.85, -0.80], [0.79, -0.85],
        [-0.67, -0.57], [0.60, 1.27], [0.55, 1.21], [0.50, 1.14],
        [0.45, 1.07], [0.39, 1.01], [0.33, 0.94], [0.27, 0.87],
        [2.32, 1.72], [2.36, 1.56], [2.31, 1.38], [2.25, 1.18],
    ])
    donor_x.append(tail_pts[:, 0])
    donor_y.append(tail_pts[:, 1])

    donor_x = np.concatenate(donor_x)
    donor_y = np.concatenate(donor_y)

    # Keep inside plausible visual band (clip extreme top)
    mask_d = (donor_y <= 2.48) & (donor_y >= -0.85) & (donor_x >= -0.8) & (donor_x <= 2.43)
    donor_x, donor_y = donor_x[mask_d], donor_y[mask_d]

    # ---- 2. 受体演化支 (Mass gainers, coral-peach fan + upper-right patch) ----
    gx_list = []
    gy_list = []

    # Lower-left triangular fan bounded on left by CN-eq curve and on right by blue baseline
    n_fan = 620
    u = rng.beta(1.5, 1.6, n_fan)
    v = rng.uniform(0.0, 1.0, n_fan)
    y_bot = 0.02 + 1.08 * u
    x_left = -0.37 + 0.34 * (u ** 0.72)
    x_right = -0.30 + 0.92 * u
    fx = x_left + v * (x_right - x_left)
    fy = y_bot + rng.normal(0.0, 0.045, n_fan)
    # Trim points crossing well below the blue diagonal
    diag_limit = 0.02 + 1.18 * (fx + 0.36)
    keep_fan = fy >= diag_limit - 0.14
    gx_list.append(fx[keep_fan])
    gy_list.append(fy[keep_fan])

    # Tight dense wedge near (-0.35..-0.05, 0.05..0.65)
    u2 = rng.uniform(0.0, 1.0, 320)
    v2 = rng.uniform(0.0, 1.0, 320)
    fy2 = 0.04 + 0.62 * u2
    xl2 = -0.36 + 0.17 * u2
    xr2 = -0.26 + 0.36 * u2
    gx_list.append(xl2 + v2 * (xr2 - xl2) + rng.normal(0.0, 0.015, 320))
    gy_list.append(fy2 + rng.normal(0.0, 0.020, 320))

    # Diagonal strip riding along y ~ 0.55..1.05, x ~ 0.15..0.65
    t_strip = rng.uniform(0.0, 1.0, 150)
    gx_list.append(0.05 + 0.58 * t_strip + rng.normal(0.0, 0.025, 150))
    gy_list.append(0.65 + 0.45 * t_strip + rng.normal(0.0, 0.032, 150))

    # Prominent narrow vertical finger rising to y ~ 1.70 around x ~ 0.05
    t_fin = rng.uniform(0.0, 1.0, 125)
    gx_list.append(0.05 + rng.normal(0.0, 0.030 + 0.025 * (1.0 - t_fin)))
    gy_list.append(0.88 + 0.80 * t_fin + rng.normal(0.0, 0.022, 125))

    # Upper-right peach patch nestled inside the top-right curve
    gx_list.append(rng.normal(2.26, 0.048, 34))
    gy_list.append(rng.normal(2.03, 0.042, 34))
    gx_list.append(rng.normal(2.35, 0.032, 26))
    gy_list.append(rng.normal(1.78, 0.068, 26))

    gainer_x = np.concatenate(gx_list)
    gainer_y = np.concatenate(gy_list)

    # ---- 3. 单支基准轨迹 (Single stars, stepped cornflower-blue line + hollow squares) ----
    # Exact staircase trajectory mirroring the original figure
    single_step_x = np.array([
        -0.39, -0.39, -0.27, -0.27, -0.17, -0.17, -0.02, -0.02,
        0.10, 0.10, 0.22, 0.22, 0.36, 0.36, 0.48, 0.48,
        0.58, 0.58, 0.69, 0.69, 0.80, 0.80, 0.90, 0.90,
        1.02, 1.02, 1.12, 1.12, 1.24, 1.24, 1.38, 1.38,
        1.52, 1.52, 1.66, 1.66, 1.80, 1.80, 1.94, 1.94,
        2.06, 2.06, 2.18, 2.18, 2.28, 2.28, 2.35, 2.35,
        2.38, 2.38, 2.34, 2.34, 2.29, 2.29, 2.22, 2.22,
    ])
    single_step_y = np.array([
        0.16, 0.04, 0.04, 0.20, 0.20, 0.45, 0.45, 0.68,
        0.68, 0.72, 0.72, 0.78, 0.78, 0.88, 0.88, 0.98,
        0.98, 1.12, 1.12, 1.08, 1.08, 1.22, 1.22, 1.32,
        1.32, 1.44, 1.44, 1.56, 1.56, 1.68, 1.68, 1.80,
        1.80, 1.88, 1.88, 2.02, 2.02, 2.05, 2.05, 1.98,
        1.98, 2.05, 2.05, 2.12, 2.12, 1.98, 1.98, 1.84,
        1.84, 1.58, 1.58, 1.40, 1.40, 1.24, 1.24, 1.08,
    ])

    # Discrete hollow square markers along the upper-middle and descending track
    single_sq_pts = np.array([
        [0.64, 1.24], [0.81, 1.29], [0.99, 1.42], [1.08, 1.50], [1.14, 1.56],
        [1.43, 1.76], [1.57, 1.84], [1.99, 2.00], [2.19, 2.08], [2.29, 2.04],
        [2.37, 1.81], [2.36, 1.62], [2.32, 1.44], [2.27, 1.28], [2.26, 1.08],
        [2.18, 0.94], [2.07, 0.62], [2.01, 0.49], [1.70, 0.05],
        [1.49, -0.24], [1.40, -0.22], [1.33, -0.44], [1.21, -0.27],
        [1.24, -0.59], [1.01, -0.86], [0.72, -0.76],
    ])

    return (donor_x, donor_y), (gainer_x, gainer_y), (single_step_x, single_step_y), single_sq_pts


def build_figure(out_png: Path):
    col = _resolve_colors()
    (donor_x, donor_y), (gainer_x, gainer_y), (sx, sy), sq_pts = _generate_populations()

    fig, ax = plt.subplots(figsize=(7.60, 6.74), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.098, right=0.988, bottom=0.092, top=0.985)

    # Background horizontal reference band (replaces WR 121-16)
    band = Rectangle(
        (0.93, 0.69), 1.57, 0.23,
        facecolor=col["band"], edgecolor="none", zorder=1
    )
    ax.add_patch(band)
    ax.text(
        1.71, 0.805, "参考区间 B16",
        color=col["band_text"], fontsize=11.0, ha="center", va="center", zorder=2
    )

    # Physical mixing equilibrium curves
    n0, c0, o0 = 1.0, 10.0 ** 0.60, 10.0 ** 0.86
    # CN equilibrium (O conserved)
    n_cn = o0 * (10.0 ** (-0.14))
    c_cn = n_cn / (10.0 ** 2.48)
    o_cn = o0
    # CNO equilibrium (C+N+O conserved)
    total_cno = n0 + c0 + o0
    denom = 1.0 + 10.0 ** (-1.97) + 10.0 ** (-2.11)
    n_cno = total_cno / denom
    o_cno = n_cno * (10.0 ** (-1.97))
    c_cno = n_cno * (10.0 ** (-2.11))

    f_grid = np.linspace(0.0, 1.0, 220)
    cn_x, cn_y = _mix_track(n0, c0, o0, n_cn, c_cn, o_cn, f_grid)
    cno_x, cno_y = _mix_track(n0, c0, o0, n_cno, c_cno, o_cno, f_grid)

    # Gray dotted reference curve (Ref. 31)
    ref_x = np.linspace(-0.78, 2.50, 200)
    ref_y = 0.285 - 0.88 * np.exp(-(ref_x + 0.78) / 0.86)
    ax.plot(ref_x, ref_y, linestyle=(0, (1.2, 1.8)), linewidth=3.0, color=col["ref_gray"], zorder=2)
    ax.text(1.12, 0.04, "文献基准 31", color=col["ref_gray"], fontsize=11.6, ha="center", va="center", zorder=3)

    # Mass gainers (coral-peach) behind donors and stepped blue line
    ax.scatter(
        gainer_x, gainer_y, s=34, color=col["gainer"],
        edgecolors="none", alpha=0.96, zorder=3, rasterized=False
    )

    # Mass donors (deep crimson)
    ax.scatter(
        donor_x, donor_y, s=46, color=col["donor"],
        edgecolors="none", alpha=0.97, zorder=4, rasterized=False
    )

    # Single-branch stepped trajectory (cornflower blue)
    ax.plot(
        sx, sy, color=col["single"], linewidth=3.3,
        solid_capstyle="butt", solid_joinstyle="miter", zorder=5
    )
    ax.scatter(
        sq_pts[:, 0], sq_pts[:, 1], s=96, marker="s",
        facecolors="#FFFFFF", edgecolors=col["single"], linewidths=2.6, zorder=5.2
    )

    # Small peach cluster overlay on upper-right curve for exact depth layering
    rng_top = np.random.default_rng(77)
    ax.scatter(
        rng_top.normal(2.26, 0.042, 22), rng_top.normal(2.03, 0.036, 22),
        s=34, color=col["gainer"], edgecolors="none", zorder=5.3
    )
    ax.scatter(
        rng_top.normal(2.35, 0.028, 16), rng_top.normal(1.78, 0.056, 16),
        s=34, color=col["gainer"], edgecolors="none", zorder=5.3
    )

    # Dotted equilibrium dilution tracks (CN & CNO)
    ax.plot(cn_x, cn_y, linestyle=(0, (1.1, 1.8)), linewidth=2.8, color="#000000", zorder=6)
    ax.plot(cno_x, cno_y, linestyle=(0, (1.1, 1.8)), linewidth=2.8, color="#000000", zorder=6)

    # Upper Max envelope curve & 5 vertical dashed iso-composition lines
    max_ctrl_x = np.array([-0.14, 0.16, 0.38, 0.66, 1.14, 1.97])
    max_ctrl_y = np.array([2.48, 2.64, 2.71, 2.77, 2.82, 2.85])
    # Smooth quadratic fit for top envelope
    coef = np.polyfit(np.sqrt(max_ctrl_x + 0.141), max_ctrl_y, 2)
    env_x = np.linspace(-0.14, 1.97, 120)
    env_y = np.polyval(coef, np.sqrt(env_x + 0.141))
    ax.plot(env_x, env_y, color="#000000", linewidth=2.3, zorder=6)

    # 5 dashed lines starting along the CNO-eq curve rising to Max envelope
    starts_f = [0.30, 0.50, 0.70, 0.90, 1.00]
    ends_x = [0.16, 0.38, 0.66, 1.14, 1.97]
    for f_s, ex in zip(starts_f, ends_x):
        x0_s, y0_s = _mix_track(n0, c0, o0, n_cno, c_cno, o_cno, f_s)
        ey = float(np.polyval(coef, np.sqrt(max(ex + 0.141, 0.0))))
        tt = np.linspace(0.0, 1.0, 40)
        curve_x = x0_s + (ex - x0_s) * (tt ** 0.58)
        curve_y = y0_s + (ey - y0_s) * tt
        ax.plot(curve_x, curve_y, linestyle=(0, (3.2, 1.9)), linewidth=2.1, color="#000000", zorder=6)

    # Percentage fraction markers on CN and CNO dilution curves
    pct_specs = [
        (0.30, "cn", (-0.19, 0.03), "right"),
        (0.50, "cn", (-0.09, -0.01), "right"),
        (0.70, "cn", (-0.10, 0.06), "right"),
        (0.90, "cn", (-0.08, 0.05), "right"),
        (0.30, "cno", (0.06, -0.02), "left"),
        (0.50, "cno", (0.05, 0.00), "left"),
        (0.70, "cno", (0.05, -0.02), "left"),
        (0.90, "cno", (0.06, -0.02), "left"),
    ]
    for frac, kind, (dx_lbl, dy_lbl), ha_lbl in pct_specs:
        if kind == "cn":
            px, py = _mix_track(n0, c0, o0, n_cn, c_cn, o_cn, frac)
        else:
            px, py = _mix_track(n0, c0, o0, n_cno, c_cno, o_cno, frac)
        ax.scatter(
            [px], [py], s=48, color=col["accent_red"],
            edgecolors="#000000", linewidths=2.0, zorder=8
        )
        ax.text(
            px + dx_lbl, py + dy_lbl, f"{int(round(frac * 100))}%",
            color=col["accent_red"], fontsize=10.6, ha=ha_lbl, va="center", zorder=9
        )

    # Large black equilibrium nodes & origin ring
    ax.scatter([-0.14], [2.48], s=195, color="#000000", edgecolors="none", zorder=9)
    ax.scatter([1.97], [2.11], s=195, color="#000000", edgecolors="none", zorder=9)
    ax.scatter([-0.86], [-0.60], s=320, facecolors="none", edgecolors="#000000", linewidths=2.6, zorder=9)
    ax.scatter([-0.86], [-0.60], s=8, color="#000000", zorder=9)

    # Red directional arrows for f_CN and f_CNO near bottom-left
    ax.annotate(
        "", xy=(-0.66, -0.14), xytext=(-0.87, -0.44),
        arrowprops=dict(arrowstyle="-|>", color=col["accent_red"], lw=2.0, mutation_scale=13),
        zorder=8
    )
    ax.text(-0.92, -0.34, r"$f_{\mathrm{CN}}$", color=col["accent_red"], fontsize=12.5, ha="right", va="center")

    ax.annotate(
        "", xy=(-0.18, -0.18), xytext=(-0.44, -0.48),
        arrowprops=dict(arrowstyle="-|>", color=col["accent_red"], lw=2.0, mutation_scale=13),
        zorder=8
    )
    ax.text(-0.46, -0.46, r"$f_{\mathrm{CNO}}$", color=col["accent_red"], fontsize=12.5, ha="center", va="top")

    # Key curve & equilibrium labels (Chinese localized)
    ax.text(-0.22, 2.48, "CN平衡点", color="#000000", fontsize=11.4, ha="right", va="center", zorder=10)
    ax.text(
        2.02, 2.28, "CNO平衡点", color="#000000", fontsize=10.8,
        ha="left", va="center", zorder=10,
        bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor="none", alpha=0.88)
    )
    ax.text(0.32, 2.79, "上限包络", color="#000000", fontsize=11.5, ha="center", va="center", rotation=11, zorder=10)
    ax.text(-0.64, 1.56, "CN平衡 + 稀释线", color="#000000", fontsize=11.0, ha="center", va="center", rotation=90, zorder=10)
    ax.text(1.18, 0.90, "CNO平衡 + 稀释线", color="#000000", fontsize=11.0, ha="center", va="center", rotation=40, zorder=10)
    ax.text(2.34, 0.54, "原生组分演化支", color="#000000", fontsize=10.6, ha="center", va="center", rotation=66, zorder=10)

    # Observed data points with error bars (de-sensitized Chinese labels)
    obs = [
        # (x, y, xerr, yerr, color, label, lx, ly, ha, va)
        (0.03, 2.22, 0.12, 0.12, col["accent_red"], "观测点 G1", 0.03, 2.04, "center", "top"),
        (0.16, 1.24, 0.21, 0.21, col["obs_purple"], "样本 H93 (F)", 0.17, 1.49, "center", "bottom"),
        (0.03, 0.85, 0.36, 0.33, col["obs_green"], "样本 H48", -0.24, 0.93, "right", "center"),
        (0.04, 0.69, 0.21, 0.17, col["obs_blue"], "事件 S87", -0.24, 0.75, "right", "center"),
        (-0.35, 0.47, 0.42, 0.38, col["obs_steel"], "观测点 Z1", -0.58, 0.42, "right", "top"),
    ]
    for ox, oy, ex, ey, c_pt, lbl, lx, ly, ha_l, va_l in obs:
        ax.errorbar(
            [ox], [oy], xerr=[ex], yerr=[ey],
            fmt="o", color=c_pt, ecolor=col["err_gray"],
            elinewidth=2.1, capsize=0, markersize=9.2,
            markeredgecolor=c_pt, zorder=10
        )
        ax.text(
            lx, ly, lbl, color=c_pt, fontsize=10.3,
            ha=ha_l, va=va_l, zorder=11,
            bbox=dict(boxstyle="round,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.78)
            if lbl in ("观测点 G1", "样本 H93 (F)", "样本 H48", "事件 S87") else None
        )

    # Blue transition vector for 事件 S87
    ax.scatter([0.21], [0.50], s=86, color=col["obs_blue"], edgecolors="none", zorder=10)
    ax.annotate(
        "", xy=(0.185, 0.53), xytext=(0.06, 0.665),
        arrowprops=dict(arrowstyle="-|>", color=col["obs_blue"], lw=2.2, mutation_scale=13),
        zorder=10
    )

    # Highlighted marker: yellow star (unlabeled) & yellow diamond (样本 W40)
    ax.scatter(
        [-0.19], [0.57], s=320, marker="*",
        color=col["obs_yellow"], edgecolors="#000000", linewidths=1.35, zorder=11
    )
    ax.scatter(
        [1.58], [1.88], s=145, marker="D",
        color=col["obs_yellow"], edgecolors="#000000", linewidths=1.45, zorder=11
    )
    ax.text(
        1.88, 1.72, "样本 W40", color="#2B2926", fontsize=11.0,
        ha="center", va="center", zorder=11,
        bbox=dict(boxstyle="square,pad=0.35", facecolor=col["box_bg"], edgecolor="none", alpha=0.95)
    )

    # Frameless legend at bottom right
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["donor"], markersize=8.5, label="供体演化支"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["gainer"], markersize=8.5, label="受体演化支"),
        Line2D([0], [0], color=col["single"], lw=3.8, label="单支基准轨迹"),
    ]
    ax.legend(
        handles=legend_handles, loc="lower right", frameon=False,
        bbox_to_anchor=(0.985, 0.02), fontsize=11.4,
        handlelength=1.8, handletextpad=0.65, labelspacing=0.60
    )

    # Axes styling matching Nature Astronomy crisp inward-tick style
    ax.set_xlim(-1.15, 2.50)
    ax.set_ylim(-0.85, 3.00)
    ax.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax.set_yticks([-0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    ax.tick_params(
        axis="both", which="major", direction="in", length=5.8, width=1.05,
        labelsize=10.8, pad=6, top=True, right=True, colors="#111111"
    )
    for spine in ax.spines.values():
        spine.set_linewidth(1.05)
        spine.set_color("#111111")

    ax.set_xlabel(r"对数丰度比 $\log(\mathrm{N/O})$", fontsize=12.6, labelpad=6, color="#111111")
    ax.set_ylabel(r"对数丰度比 $\log(\mathrm{N/C})$", fontsize=12.6, labelpad=6, color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00181.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
