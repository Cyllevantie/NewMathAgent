import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _lighten(color, amount=0.45):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb + (1.0 - rgb) * amount)


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + list(pal)
        c_band_hi = _lighten(pal[1], 0.35)
        c_band_lo = _lighten(pal[0], 0.42)
        b_colors = [pal[0], pal[2], pal[3]]
        d_colors = [
            pal[0], _lighten(pal[0], 0.48),
            pal[1], _lighten(pal[1], 0.48),
            pal[2], _lighten(pal[2], 0.48),
        ]
        e_colors = [pal[4], pal[2], pal[0]]
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        c_band_hi = _lighten(cm(0.85), 0.30)
        c_band_lo = _lighten(cm(0.25), 0.38)
        b_colors = [cm(0.18), cm(0.52), cm(0.82)]
        d_colors = [
            cm(0.15), _lighten(cm(0.15), 0.45),
            cm(0.50), _lighten(cm(0.50), 0.45),
            cm(0.85), _lighten(cm(0.85), 0.45),
        ]
        e_colors = [cm(0.85), cm(0.50), cm(0.15)]
    else:
        c_band_hi = "#D49797"
        c_band_lo = "#ACD5EF"
        b_colors = ["#2C3172", "#3F908E", "#95C695"]
        d_colors = ["#1F77B4", "#A1C8DC", "#FF6666", "#FFAAAA", "#3EA93E", "#98DF8A"]
        e_colors = ["#E08D04", "#008E1F", "#005AB9"]

    return {
        "band_hi": c_band_hi,
        "band_lo": c_band_lo,
        "b": b_colors,
        "d": d_colors,
        "e": e_colors,
    }


def _style_panel_axes(ax, show_left=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(show_left)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(direction="out", length=3.8, width=0.85, labelsize=9.2, pad=3)


def _panel_tag(fig, x, y, label):
    fig.text(x, y, label, fontsize=12.5, fontweight="bold", va="top", ha="left", color="#000000")


def _build_panel_a(fig, colors):
    ax = fig.add_axes([0.068, 0.832, 0.764, 0.136])
    ax_marg = fig.add_axes([0.832, 0.832, 0.028, 0.136])
    ax_schem = fig.add_axes([0.866, 0.818, 0.114, 0.156])

    # Horizontal shaded regions
    ax.axhspan(12.35, 14.35, color=colors["band_hi"], alpha=1.0, linewidth=0, zorder=0)
    ax.axhspan(4.65, 8.40, color=colors["band_lo"], alpha=1.0, linewidth=0, zorder=0)

    # Setpoint dashed line
    setpoint = 6.22
    ax.axhline(setpoint, color="#000000", linestyle=(0, (1.8, 1.8)), linewidth=1.8, zorder=2)

    # Time series data (19 observations)
    t = np.array([
        2005.00, 2005.38, 2006.38, 2006.68, 2006.80, 2007.52, 2008.42, 2009.10,
        2011.12, 2012.52, 2014.52, 2014.95, 2016.06, 2016.56, 2016.98, 2018.18,
        2019.65, 2020.52, 2021.82
    ])
    y = np.array([
        6.55, 5.95, 5.75, 12.70, 13.82, 7.02, 5.55, 6.38,
        5.42, 5.88, 6.86, 5.98, 7.66, 5.92, 6.40, 5.52,
        5.96, 7.06, 6.48
    ])
    ax.plot(t, y, color="#000000", linewidth=2.0, marker="o", markersize=6.6,
            markerfacecolor="#000000", markeredgecolor="#000000", zorder=4)

    # Band text labels
    ax.text(2009.05, 13.35, "瞬态扰动区间", ha="center", va="center", fontsize=10.2, color="#000000", zorder=5)
    ax.text(2010.05, 7.38, "常规波动区间", ha="center", va="center", fontsize=10.2, color="#000000", zorder=5)

    # Curved setpoint annotation
    ax.annotate(
        "S10 基准值",
        xy=(2018.78, setpoint + 0.12),
        xytext=(2018.25, 10.65),
        ha="center",
        va="center",
        fontsize=9.8,
        color="#111111",
        arrowprops=dict(
            arrowstyle="-",
            color="#111111",
            lw=0.95,
            connectionstyle="arc3,rad=-0.28",
        ),
        zorder=5,
    )

    ax.set_xlim(2004.95, 2021.95)
    ax.set_ylim(4.0, 16.0)
    ax.set_yticks([4, 8, 12, 16])
    ax.set_xticks([2005, 2010, 2015, 2020])
    ax.set_xticklabels(["2005", "2010", "2015", "2020"])
    ax.set_ylabel("S10 观测值", fontsize=10.0, labelpad=6)
    ax.set_xlabel("年份", fontsize=10.0, labelpad=3)
    _style_panel_axes(ax)

    # Marginal Gaussian bumps on the right edge of the bands
    yg = np.linspace(4.0, 16.0, 500)
    g_lo = np.exp(-0.5 * ((yg - 6.32) / 0.68) ** 2)
    g_hi = 0.42 * np.exp(-0.5 * ((yg - 13.30) / 0.36) ** 2)
    ax_marg.fill_betweenx(yg, 0, g_lo, where=(g_lo > 0.008), color=colors["band_lo"], linewidth=0, zorder=2)
    ax_marg.plot(g_lo[g_lo > 0.008], yg[g_lo > 0.008], color="#111111", linewidth=0.9, zorder=3)
    ax_marg.fill_betweenx(yg, 0, g_hi, where=(g_hi > 0.008), color=colors["band_hi"], linewidth=0, zorder=2)
    ax_marg.plot(g_hi[g_hi > 0.008], yg[g_hi > 0.008], color="#111111", linewidth=0.9, zorder=3)
    ax_marg.plot([0, 0], [4.65, 8.40], color="#444444", linewidth=0.7, zorder=4)
    ax_marg.plot([0, 0], [12.35, 14.35], color="#444444", linewidth=0.7, zorder=4)
    ax_marg.set_xlim(0, 1.15)
    ax_marg.set_ylim(4.0, 16.0)
    ax_marg.axis("off")

    # Right schematic: GMM -> Setpoint + CV estimate -> blue Gaussian bell curve
    ax_schem.set_xlim(0, 1)
    ax_schem.set_ylim(0, 1)
    ax_schem.axis("off")
    ax_schem.text(0.50, 0.90, "高斯混合\n模型", ha="center", va="center", fontsize=9.2, color="#111111", linespacing=1.18)
    ax_schem.annotate(
        "",
        xy=(0.50, 0.64),
        xytext=(0.50, 0.78),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, mutation_scale=10),
    )
    ax_schem.text(0.50, 0.54, "基准值与\n变异系数估计", ha="center", va="center", fontsize=9.0, color="#111111", linespacing=1.18)
    xg = np.linspace(0.05, 0.95, 240)
    bell = 0.36 * np.exp(-0.5 * ((xg - 0.50) / 0.145) ** 2)
    y0 = 0.04
    ax_schem.fill_between(xg, y0, y0 + bell, color=colors["band_lo"], linewidth=0, zorder=2)
    ax_schem.plot(xg, y0 + bell, color="#111111", linewidth=0.95, zorder=3)
    ax_schem.plot([0.05, 0.95], [y0, y0], color="#111111", linewidth=0.9, zorder=4)
    ax_schem.plot([0.50, 0.50], [y0, y0 + 0.36], color="#111111", linewidth=0.95, zorder=4)


def _build_panel_b_c(fig, metrics, colors):
    ax_b = fig.add_axes([0.068, 0.578, 0.680, 0.194])
    ax_c = fig.add_axes([0.840, 0.578, 0.140, 0.194])

    inter = np.array([9.0, 9.6, 7.2, 3.5, 6.3, 8.9, 22.0, 9.4, 8.1, 31.4])
    long_i = np.array([4.3, 3.9, 2.5, 2.3, 2.1, 3.0, 9.0, 3.6, 3.5, 15.0])
    short_i = np.array([2.7, 2.6, 0.8, 0.9, 0.7, 2.2, 7.6, 2.5, 1.6, 10.8])

    err_inter = np.array([0.22, 0.22, 0.18, 0.15, 0.16, 0.22, 0.45, 0.22, 0.26, 2.15])
    err_long = np.array([0.10, 0.10, 0.08, 0.07, 0.07, 0.09, 0.16, 0.10, 0.10, 0.22])
    err_short = np.array([0.07, 0.07, 0.04, 0.04, 0.04, 0.07, 0.11, 0.07, 0.06, 0.13])

    x = np.arange(len(metrics))
    w = 0.245
    gap = 0.030

    b_labels = ["单元间变异", "单元内长期变异", "单元内短期变异"]
    for idx, (vals, errs, lab, col) in enumerate([
        (inter, err_inter, b_labels[0], colors["b"][0]),
        (long_i, err_long, b_labels[1], colors["b"][1]),
        (short_i, err_short, b_labels[2], colors["b"][2]),
    ]):
        offset = (idx - 1) * (w + gap)
        ax_b.bar(
            x + offset, vals, width=w, color=col, edgecolor="#111111", linewidth=0.65,
            yerr=errs, error_kw=dict(ecolor="#000000", elinewidth=1.0, capsize=1.9, capthick=0.9),
            label=lab, zorder=3
        )

    ax_b.set_xlim(-0.58, len(metrics) - 0.42)
    ax_b.set_ylim(0, 35.5)
    ax_b.set_yticks([0, 10, 20, 30])
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(metrics)
    ax_b.set_ylabel("变异系数 CV (%)", fontsize=10.0, labelpad=6)
    ax_b.set_xlabel("监测指标", fontsize=10.0, labelpad=4)
    ax_b.legend(
        loc="upper left", frameon=False, fontsize=9.6,
        handlelength=2.1, handleheight=0.85, labelspacing=0.65, borderaxespad=0.35
    )
    _style_panel_axes(ax_b)

    # Panel c: CV ratio dot-whisker plot (S01 top -> S10 bottom)
    ratio = np.array([0.472, 0.405, 0.338, 0.655, 0.345, 0.346, 0.408, 0.386, 0.448, 0.480])
    r_err = np.array([0.010, 0.008, 0.010, 0.012, 0.008, 0.008, 0.008, 0.007, 0.020, 0.032])
    yp = np.arange(len(metrics))

    ax_c.errorbar(
        ratio, yp, xerr=r_err, fmt="o", color="#000000", ecolor="#000000",
        markersize=4.4, elinewidth=1.25, capsize=2.6, capthick=1.1, zorder=3
    )
    ax_c.set_yticks(yp)
    ax_c.set_yticklabels(metrics)
    ax_c.invert_yaxis()
    ax_c.set_xlim(0.30, 0.70)
    ax_c.set_xticks([0.3, 0.4, 0.5, 0.6, 0.7])
    ax_c.set_xticklabels(["0.3", "0.4", "0.5", "0.6", "0.7"])
    ax_c.set_ylim(len(metrics) - 0.35, -0.65)
    ax_c.set_xlabel("CV 比值\n（单元内 / 单元间）", fontsize=9.5, labelpad=4)
    _style_panel_axes(ax_c)


def _build_panel_d(fig, metrics, colors):
    ax_l = fig.add_axes([0.068, 0.326, 0.395, 0.180])
    ax_r = fig.add_axes([0.495, 0.326, 0.395, 0.180])
    ax_leg = fig.add_axes([0.897, 0.326, 0.095, 0.180])

    # 10 metrics x 6 subgroups (A1, A2, B1, B2, C1, C2)
    inter_d = np.array([
        [7.3, 8.2, 8.8, 10.2, 9.0, 9.0],
        [7.2, 8.3, 9.0, 10.8, 9.9, 9.3],
        [6.2, 7.2, 6.2, 9.0, 6.8, 7.2],
        [3.1, 3.2, 3.2, 3.8, 3.4, 3.5],
        [5.6, 6.3, 5.8, 7.6, 6.2, 5.9],
        [8.8, 8.8, 8.8, 8.8, 8.3, 8.8],
        [20.8, 21.0, 21.8, 23.0, 21.8, 22.0],
        [8.0, 8.2, 9.0, 10.0, 9.4, 9.3],
        [6.5, 8.4, 7.8, 10.2, 8.8, 8.2],
        [28.8, 30.8, 28.8, 31.2, 29.8, 29.5],
    ])
    err_inter_d = np.array([
        [0.2, 0.2, 0.3, 0.5, 0.3, 0.3],
        [0.2, 0.2, 0.3, 0.5, 0.3, 0.3],
        [0.2, 0.2, 0.3, 0.5, 0.3, 0.3],
        [0.1, 0.1, 0.15, 0.25, 0.15, 0.15],
        [0.2, 0.2, 0.25, 0.45, 0.25, 0.25],
        [0.25, 0.25, 0.3, 0.4, 0.3, 0.3],
        [0.8, 0.65, 0.85, 1.3, 0.9, 0.7],
        [0.25, 0.25, 0.35, 0.55, 0.35, 0.3],
        [0.3, 0.4, 0.45, 0.9, 0.6, 0.5],
        [2.3, 1.5, 1.9, 2.7, 1.9, 1.5],
    ])

    intra_d = np.array([
        [3.8, 4.1, 4.0, 4.5, 4.1, 4.1],
        [3.5, 4.0, 3.7, 4.2, 3.8, 3.8],
        [2.2, 2.4, 2.2, 2.6, 2.4, 2.4],
        [2.2, 2.2, 2.2, 2.2, 2.2, 2.2],
        [2.0, 2.1, 2.1, 2.3, 2.1, 2.1],
        [3.0, 3.0, 3.0, 3.0, 3.0, 3.0],
        [8.8, 9.1, 8.9, 9.4, 9.1, 9.1],
        [3.5, 3.7, 3.6, 3.9, 3.6, 3.6],
        [3.2, 3.7, 3.5, 4.0, 3.6, 3.5],
        [14.6, 15.0, 14.9, 15.3, 15.2, 15.1],
    ])
    err_intra_d = np.array([
        [0.10, 0.10, 0.12, 0.15, 0.12, 0.10],
        [0.10, 0.10, 0.12, 0.15, 0.12, 0.10],
        [0.08, 0.08, 0.10, 0.12, 0.10, 0.08],
        [0.07, 0.07, 0.08, 0.10, 0.08, 0.07],
        [0.07, 0.07, 0.08, 0.10, 0.08, 0.07],
        [0.09, 0.09, 0.10, 0.12, 0.10, 0.09],
        [0.16, 0.15, 0.18, 0.25, 0.18, 0.16],
        [0.10, 0.10, 0.12, 0.16, 0.12, 0.10],
        [0.10, 0.12, 0.14, 0.20, 0.14, 0.12],
        [0.25, 0.22, 0.26, 0.35, 0.28, 0.24],
    ])

    x = np.arange(len(metrics))
    n_sub = 6
    w = 0.130
    offsets = (np.arange(n_sub) - (n_sub - 1) / 2.0) * w

    for j in range(n_sub):
        ax_l.bar(
            x + offsets[j], inter_d[:, j], width=w, color=colors["d"][j],
            edgecolor="#111111", linewidth=0.45,
            yerr=err_inter_d[:, j],
            error_kw=dict(ecolor="#000000", elinewidth=0.75, capsize=1.3, capthick=0.7),
            zorder=3,
        )
        ax_r.bar(
            x + offsets[j], intra_d[:, j], width=w, color=colors["d"][j],
            edgecolor="#111111", linewidth=0.45,
            yerr=err_intra_d[:, j],
            error_kw=dict(ecolor="#000000", elinewidth=0.75, capsize=1.3, capthick=0.7),
            zorder=3,
        )

    for ax, title, is_left in [(ax_l, "单元间", True), (ax_r, "单元内", False)]:
        ax.set_xlim(-0.58, len(metrics) - 0.42)
        ax.set_ylim(0, 35.8)
        ax.set_yticks([0, 10, 20, 30])
        ax.set_xticks(x)
        ax.set_xticklabels(metrics, fontsize=8.8)
        ax.set_xlabel("监测指标", fontsize=10.0, labelpad=4)
        ax.text(0.50, 0.91, title, transform=ax.transAxes, ha="center", va="center", fontsize=10.6, color="#111111")
        _style_panel_axes(ax, show_left=True)
        if is_left:
            ax.set_ylabel("变异系数 CV (%)", fontsize=10.0, labelpad=6)
        else:
            ax.set_yticklabels([])

    # Shared right-side legend for panel d
    ax_leg.axis("off")
    d_labels = ["组别 A1", "组别 A2", "组别 B1", "组别 B2", "组别 C1", "组别 C2"]
    handles = [
        mpatches.Patch(facecolor=colors["d"][j], edgecolor="#111111", linewidth=0.55, label=d_labels[j])
        for j in range(n_sub)
    ]
    ax_leg.legend(
        handles=handles, loc="center left", frameon=False, fontsize=9.2,
        handlelength=1.45, handleheight=0.82, labelspacing=0.68, borderaxespad=0.1
    )


def _build_panel_e(fig, colors):
    ax = fig.add_axes([0.068, 0.056, 0.742, 0.214])
    ax_den = fig.add_axes([0.814, 0.056, 0.178, 0.214])

    rng = np.random.default_rng(476)

    # Background cohort trajectories (~560 thin dark semi-transparent series)
    n_traj = 560
    for i in range(n_traj):
        t_start = rng.uniform(2002.0, 2008.0) if rng.random() < 0.72 else rng.uniform(2006.0, 2014.0)
        dur = rng.uniform(8.0, 20.0)
        t_end = min(2022.0, t_start + dur)
        n_pts = int(rng.integers(7, 16))
        ts = np.sort(rng.uniform(t_start, t_end, size=n_pts))
        base = rng.normal(256.0, 46.0)
        base = np.clip(base, 148.0, 410.0)
        sd = base * rng.uniform(0.055, 0.125)
        ys = rng.normal(base, sd, size=n_pts)
        # Occasional transient upward/downward excursion
        if rng.random() < 0.22:
            k = int(rng.integers(0, n_pts))
            ys[k] += rng.uniform(50.0, 140.0)
        elif rng.random() < 0.06:
            k = int(rng.integers(0, n_pts))
            ys[k] -= rng.uniform(40.0, 85.0)
        ys = np.clip(ys, 102.0, 515.0)
        ax.plot(ts, ys, color="#121212", linewidth=0.52, alpha=0.195, zorder=1)

    # Dotted reference lines
    ax.axhline(150, color="#000000", linestyle=":", linewidth=1.05, zorder=2)
    ax.axhline(400, color="#000000", linestyle=":", linewidth=1.05, zorder=2)

    # Three highlighted unit trajectories
    t_orange = np.array([
        2002.1, 2002.8, 2003.7, 2005.2, 2005.8, 2007.2, 2008.2, 2009.7,
        2010.8, 2011.9, 2012.4, 2012.6, 2013.8, 2014.8, 2015.9, 2017.1,
        2017.9, 2018.8, 2019.6, 2020.2, 2021.1
    ])
    y_orange = np.array([
        335, 420, 358, 352, 326, 396, 405, 314,
        303, 308, 324, 372, 342, 362, 398, 386,
        308, 325, 307, 314, 372
    ])

    t_green = np.array([
        2002.1, 2002.8, 2003.9, 2005.2, 2006.1, 2007.0, 2008.3, 2009.0,
        2010.1, 2011.4, 2012.4, 2013.5, 2014.4, 2015.5, 2016.6, 2017.7,
        2018.5, 2018.8, 2019.0, 2019.7, 2020.7, 2021.7
    ])
    y_green = np.array([
        248, 294, 258, 266, 254, 286, 280, 295,
        276, 280, 268, 240, 272, 250, 236, 256,
        240, 318, 288, 260, 298, 262
    ])

    t_blue = np.array([
        2002.1, 2003.7, 2005.2, 2006.4, 2007.7, 2008.7, 2010.5, 2011.6,
        2012.6, 2013.3, 2014.8, 2016.0, 2017.3, 2018.3, 2018.8, 2020.1,
        2021.6
    ])
    y_blue = np.array([
        166, 172, 180, 206, 236, 160, 172, 162,
        154, 151, 188, 202, 200, 174, 210, 180,
        162
    ])

    ax.plot(t_orange, y_orange, color=colors["e"][0], linewidth=2.25, zorder=4)
    ax.plot(t_green, y_green, color=colors["e"][1], linewidth=2.25, zorder=4)
    ax.plot(t_blue, y_blue, color=colors["e"][2], linewidth=2.25, zorder=4)

    ax.set_xlim(2002.0, 2022.0)
    ax.set_ylim(92.0, 525.0)
    ax.set_xticks([2002, 2007, 2012, 2017, 2022])
    ax.set_xticklabels(["2002", "2007", "2012", "2017", "2022"])
    ax.set_yticks([100, 300, 500])
    ax.set_ylabel("S07 指标值", fontsize=10.0, labelpad=6)
    ax.set_xlabel("年份", fontsize=10.0, labelpad=4)
    _style_panel_axes(ax)

    # Right marginal density curves + setpoint text annotations
    yg = np.linspace(92.0, 525.0, 600)
    # Normal PDFs scaled to visually match the reference peaks
    def _gauss(y_arr, mu, sd):
        return (1.0 / (sd * np.sqrt(2.0 * np.pi))) * np.exp(-0.5 * ((y_arr - mu) / sd) ** 2)

    d_orange = _gauss(yg, 350.0, 35.7)
    d_green = _gauss(yg, 260.0, 21.8)
    d_blue = _gauss(yg, 168.0, 23.5)

    # Normalize relative to maximum peak so orange/green/blue fill nicely
    peak = max(d_orange.max(), d_green.max(), d_blue.max())
    scale = 0.44 / peak
    d_orange_s = d_orange * scale
    d_green_s = d_green * scale
    d_blue_s = d_blue * scale

    ax_den.axvline(0, color="#666666", linewidth=0.75, zorder=1)
    ax_den.fill_betweenx(yg, 0, d_orange_s, where=(d_orange_s > 0.002), color=colors["e"][0], alpha=0.88, linewidth=0, zorder=2)
    ax_den.fill_betweenx(yg, 0, d_green_s, where=(d_green_s > 0.002), color=colors["e"][1], alpha=0.84, linewidth=0, zorder=3)
    ax_den.fill_betweenx(yg, 0, d_blue_s, where=(d_blue_s > 0.002), color=colors["e"][2], alpha=0.84, linewidth=0, zorder=4)

    # Clean non-overlapping summary labels positioned clearly right of peaks
    ax_den.text(0.32, 378, "基准值 350\nCV: 10.2%", ha="left", va="center", fontsize=8.8, color="#111111", linespacing=1.22)
    ax_den.text(0.49, 290, "基准值 272\nCV: 8.0%", ha="left", va="center", fontsize=8.8, color="#111111", linespacing=1.22)
    ax_den.text(0.47, 196, "基准值 181\nCV: 13.0%", ha="left", va="center", fontsize=8.8, color="#111111", linespacing=1.22)
    ax_den.text(0.28, 92, "总体均值: 256\n总体 CV: 22.0%", ha="left", va="bottom", fontsize=8.6, color="#111111", linespacing=1.22)

    # Subtle connector tick for cohort label
    ax_den.plot([0.07, 0.24], [134, 112], color="#111111", linewidth=0.75, zorder=5)

    ax_den.set_xlim(0.0, 1.12)
    ax_den.set_ylim(92.0, 525.0)
    ax_den.axis("off")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    metrics = [f"S{i:02d}" for i in range(1, 11)]

    fig = plt.figure(figsize=(11.2, 10.0), facecolor="#FFFFFF")

    _build_panel_a(fig, colors)
    _build_panel_b_c(fig, metrics, colors)
    _build_panel_d(fig, metrics, colors)
    _build_panel_e(fig, colors)

    # Bold lowercase Nature panel letters
    _panel_tag(fig, 0.014, 0.985, "a")
    _panel_tag(fig, 0.014, 0.785, "b")
    _panel_tag(fig, 0.785, 0.785, "c")
    _panel_tag(fig, 0.014, 0.520, "d")
    _panel_tag(fig, 0.014, 0.278, "e")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
