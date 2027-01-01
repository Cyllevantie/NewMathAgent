# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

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


def _darken(hex_color, factor=0.78):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _tint_white(hex_color, weight=0.14):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(np.clip((1.0 - weight) * np.ones(3) + weight * rgb, 0.0, 1.0))


def _resolve_colors():
    """Return theme-aware colors; defaults strictly match reference image swatches."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference colors (from reference image + swatches)
    c_blue = "#215C98"
    c_green = "#5CB972"
    c_band = "#FAE8E0"
    c_red = "#DA2F2F"
    c_dash = "#111111"
    c_grid = "#B8B8B8"

    if has_pal:
        pal = get_palette("auto")
        if len(pal) >= 2:
            c_blue = pal[0]
            c_green = pal[1]
            c_band = _tint_white(pal[2] if len(pal) >= 3 else pal[0], weight=0.18)
            if len(pal) >= 4:
                c_red = pal[3]
            else:
                c_red = _darken(pal[0], 0.72)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_blue = mcolors.to_hex(cmap(0.22))
        c_green = mcolors.to_hex(cmap(0.72))
        c_band = _tint_white(mcolors.to_hex(cmap(0.88)), weight=0.18)
        c_red = mcolors.to_hex(cmap(0.10))

    return {
        "blue": c_blue,
        "blue_edge": _darken(c_blue, 0.76),
        "green": c_green,
        "green_edge": _darken(c_green, 0.74),
        "band": c_band,
        "red": c_red,
        "dash": c_dash,
        "grid": c_grid,
    }


def _gen_blue_dist(rng, n, mean_main, std_main, frac_low, frac_high, low_mean=55.0,
                   low_std=20.0, frac_zero=0.025, upper_cap=228.0):
    n_zero = max(1, int(round(n * frac_zero)))
    n_low = int(round(n * frac_low))
    n_high = int(round(n * frac_high))
    n_main = max(1, n - n_zero - n_low - n_high)

    main = rng.normal(mean_main, std_main, size=n_main)
    low = rng.normal(low_mean, low_std, size=n_low)
    high = mean_main + std_main * 0.7 + rng.exponential(scale=28.0, size=n_high)
    zeros = rng.uniform(0.0, 5.5, size=n_zero)

    vals = np.concatenate([main, low, high, zeros])
    vals = np.clip(vals, 0.0, upper_cap)
    rng.shuffle(vals)
    return vals


def _gen_green_dist(rng, n, target_med, target_pct_below85, std_below, std_above,
                    frac_high=0.085, frac_zero=0.01, upper_cap=222.0):
    """Generate a realistic green distribution matching exact median and % < 85."""
    n_below85 = int(round(n * target_pct_below85 / 100.0))
    n_above85 = n - n_below85
    n_zero = max(1, int(round(n * frac_zero)))
    n_high = max(2, int(round(n * frac_high)))

    if target_med < 85.0:
        # Median lies in the lower region (< 85)
        n_half = n // 2
        n_low_part = n_half  # <= target_med
        n_mid_part = n_below85 - n_low_part  # between target_med and 85
        n_top_main = max(1, n_above85 - n_high)

        # Lower half: smooth left-skewed bell tapering down toward 0
        raw_low = target_med - np.abs(rng.normal(0.0, std_below, size=max(1, n_low_part - n_zero)))
        zeros = rng.uniform(0.0, 5.0, size=n_zero)
        low_part = np.clip(np.concatenate([raw_low, zeros]), 0.0, target_med)

        # Mid band: between target_med and 85, denser near target_med
        u_mid = rng.beta(1.15, 1.45, size=max(0, n_mid_part))
        mid_part = target_med + u_mid * (84.9 - target_med)

        # Above 85: smooth declining density + long upper tail
        top_main = 85.0 + np.abs(rng.normal(0.0, std_above, size=n_top_main))
        top_main = np.clip(top_main, 85.0, 168.0)
        high_tail = 105.0 + rng.exponential(scale=36.0, size=n_high)
        high_tail = np.clip(high_tail, 85.5, upper_cap)

        vals = np.concatenate([low_part, mid_part, top_main, high_tail])
    else:
        # Median lies >= 85 (e.g., 92 at 24h perturbation)
        n_half = n // 2
        n_between = n_half - n_below85  # between 85 and target_med
        n_above_med = n - n_half
        n_top_main = max(1, n_above_med - n_high)

        # Below 85: bell anchored near 85 tapering smoothly downward
        raw_b = 84.9 - np.abs(rng.normal(0.0, std_below, size=max(1, n_below85 - n_zero)))
        zeros = rng.uniform(0.0, 5.0, size=n_zero)
        below_part = np.clip(np.concatenate([raw_b, zeros]), 0.0, 84.9)

        # Between 85 and target_med
        u_bet = rng.beta(1.3, 1.0, size=max(0, n_between))
        bet_part = 85.0 + u_bet * (target_med - 85.0)

        # Above target_med
        top_main = target_med + np.abs(rng.normal(0.0, std_above, size=n_top_main))
        top_main = np.clip(top_main, target_med, 165.0)
        high_tail = target_med + 14.0 + rng.exponential(scale=38.0, size=n_high)
        high_tail = np.clip(high_tail, target_med + 0.5, upper_cap)

        vals = np.concatenate([below_part, bet_part, top_main, high_tail])

    # Enforce exact length and exact median
    vals = vals[:n]
    svals = np.sort(vals)
    if n % 2 == 1:
        svals[n // 2] = target_med
    else:
        cur_mid = 0.5 * (svals[n // 2 - 1] + svals[n // 2])
        delta = target_med - cur_mid
        if abs(delta) > 1e-6:
            svals[n // 2 - 1] = np.clip(svals[n // 2 - 1] + delta, 0.0, 84.9 if target_med < 85 else upper_cap)
            svals[n // 2] = np.clip(svals[n // 2] + delta, 0.0, upper_cap)
    rng.shuffle(svals)
    return svals


def _sina_offsets(rng, values, max_width, side=-1, bw=0.23, min_gap=0.0035):
    """Compute smooth KDE-envelope horizontal offsets for a split sina plot."""
    v = np.asarray(values, dtype=float)
    if len(v) < 3 or np.std(v) < 1e-6:
        return np.full_like(v, side * min_gap)

    kde = gaussian_kde(v, bw_method=bw)
    # Evaluate on grid for stable peak normalization
    grid = np.linspace(max(0.0, v.min() - 5.0), min(240.0, v.max() + 5.0), 300)
    dens_grid = kde(grid)
    peak = float(np.max(dens_grid))
    if peak <= 0:
        return np.full_like(v, side * min_gap)

    dens = kde(v) / peak
    # Slight sublinear power widens the tails gracefully like the reference
    env = np.power(np.clip(dens, 0.0, 1.0), 0.90) * max_width

    # Stratified-uniform horizontal fill inside the density envelope
    u = rng.uniform(0.0, 1.0, size=len(v))
    # Subtle soft floor so sparse extreme outliers stay slightly off the exact seam
    raw_off = np.maximum(min_gap, env * u)
    return side * raw_off


def _build_datasets():
    rng = np.random.default_rng(20260820)

    specs = [
        {
            "time_label": "24 小时",
            "p_text": r"$P = 5.16 \times 10^{-41}$",
            "groups": [
                {
                    "name": "对照组",
                    "cx": 0.275,
                    "n_blue": 302,
                    "n_green": 1215,
                    "ab_blue": 0.068,
                    "ab_green": 0.248,
                    "median": 79,
                    "pct_below": 57.76,
                    "blue_w": 0.175,
                    "green_w": 0.205,
                    "blue_cfg": dict(mean_main=100.0, std_main=11.0, frac_low=0.14, frac_high=0.16,
                                     low_mean=62.0, low_std=20.0, frac_zero=0.025, upper_cap=205.0),
                    "green_cfg": dict(std_below=23.0, std_above=22.0, frac_high=0.065, frac_zero=0.008, upper_cap=216.0),
                    "in_bar_green": False,
                },
                {
                    "name": "干预组",
                    "cx": 0.725,
                    "n_blue": 541,
                    "n_green": 1820,
                    "ab_blue": 0.148,
                    "ab_green": 0.445,
                    "median": 92,
                    "pct_below": 38.96,
                    "blue_w": 0.185,
                    "green_w": 0.195,
                    "blue_cfg": dict(mean_main=99.0, std_main=9.0, frac_low=0.13, frac_high=0.15,
                                     low_mean=65.0, low_std=18.0, frac_zero=0.028, upper_cap=202.0),
                    "green_cfg": dict(std_below=24.0, std_above=20.0, frac_high=0.075, frac_zero=0.006, upper_cap=216.0),
                    "in_bar_green": True,
                },
            ],
        },
        {
            "time_label": "48 小时",
            "p_text": r"$P = 1.1 \times 10^{-11}$",
            "groups": [
                {
                    "name": "对照组",
                    "cx": 0.275,
                    "n_blue": 264,
                    "n_green": 1567,
                    "ab_blue": 0.052,
                    "ab_green": 0.232,
                    "median": 76,
                    "pct_below": 62.22,
                    "blue_w": 0.175,
                    "green_w": 0.195,
                    "blue_cfg": dict(mean_main=97.0, std_main=10.5, frac_low=0.22, frac_high=0.12,
                                     low_mean=60.0, low_std=22.0, frac_zero=0.032, upper_cap=228.0),
                    "green_cfg": dict(std_below=23.0, std_above=24.0, frac_high=0.072, frac_zero=0.008, upper_cap=219.0),
                    "in_bar_green": False,
                },
                {
                    "name": "干预组",
                    "cx": 0.725,
                    "n_blue": 183,
                    "n_green": 878,
                    "ab_blue": 0.042,
                    "ab_green": 0.172,
                    "median": 84,
                    "pct_below": 50.91,
                    "blue_w": 0.165,
                    "green_w": 0.175,
                    "blue_cfg": dict(mean_main=98.0, std_main=10.0, frac_low=0.16, frac_high=0.16,
                                     low_mean=65.0, low_std=20.0, frac_zero=0.028, upper_cap=208.0),
                    "green_cfg": dict(std_below=23.0, std_above=21.0, frac_high=0.080, frac_zero=0.008, upper_cap=218.0),
                    "in_bar_green": False,
                },
            ],
        },
        {
            "time_label": "72 小时",
            "p_text": r"$P = 2.14 \times 10^{-28}$",
            "groups": [
                {
                    "name": "对照组",
                    "cx": 0.275,
                    "n_blue": 98,
                    "n_green": 817,
                    "ab_blue": 0.022,
                    "ab_green": 0.142,
                    "median": 64,
                    "pct_below": 77.74,
                    "blue_w": 0.160,
                    "green_w": 0.185,
                    "blue_cfg": dict(mean_main=92.0, std_main=13.5, frac_low=0.25, frac_high=0.12,
                                     low_mean=58.0, low_std=20.0, frac_zero=0.030, upper_cap=205.0),
                    "green_cfg": dict(std_below=22.0, std_above=24.0, frac_high=0.068, frac_zero=0.010, upper_cap=208.0),
                    "in_bar_green": False,
                },
                {
                    "name": "干预组",
                    "cx": 0.725,
                    "n_blue": 178,
                    "n_green": 499,
                    "ab_blue": 0.058,
                    "ab_green": 0.126,
                    "median": 84,
                    "pct_below": 50.30,
                    "blue_w": 0.170,
                    "green_w": 0.190,
                    "blue_cfg": dict(mean_main=96.0, std_main=12.0, frac_low=0.18, frac_high=0.14,
                                     low_mean=62.0, low_std=19.0, frac_zero=0.030, upper_cap=225.0),
                    "green_cfg": dict(std_below=22.0, std_above=21.0, frac_high=0.088, frac_zero=0.010, upper_cap=235.0),
                    "in_bar_green": False,
                },
            ],
        },
    ]

    for panel in specs:
        for grp in panel["groups"]:
            yb = _gen_blue_dist(rng, grp["n_blue"], **grp["blue_cfg"])
            yg = _gen_green_dist(rng, grp["n_green"], grp["median"], grp["pct_below"], **grp["green_cfg"])
            xb = grp["cx"] + _sina_offsets(rng, yb, max_width=grp["blue_w"], side=-1, bw=0.22)
            xg = grp["cx"] + _sina_offsets(rng, yg, max_width=grp["green_w"], side=+1, bw=0.23)
            grp["xb"], grp["yb"] = xb, yb
            grp["xg"], grp["yg"] = xg, yg

    return specs


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    specs = _build_datasets()

    # Exact aspect ratio match: 1160 x 710 -> AR = 1.6338
    fig = plt.figure(figsize=(11.6, 7.1), facecolor="#FFFFFF")

    # Invisible exact-corner markers to lock canvas aspect ratio under bbox_inches="tight"
    fig.add_artist(mlines.Line2D([0.002, 0.998], [0.002, 0.998], transform=fig.transFigure,
                                 linestyle="none", marker=".", markersize=0.6, color="#FFFFFF"))

    # Panel geometry (seamless touching 3 panels)
    left0 = 0.112
    panel_w = 0.278
    bottom_main = 0.228
    height_main = 0.584
    bottom_mini = 0.142
    height_mini = 0.060

    for p_idx, panel in enumerate(specs):
        px = left0 + p_idx * panel_w
        ax = fig.add_axes([px, bottom_main, panel_w, height_main])
        ax.set_facecolor("#FFFFFF")

        # Lower peach shaded region (y <= 85)
        ax.axhspan(-12, 85, color=colors["band"], alpha=1.0, zorder=1, linewidth=0)

        # Horizontal dashed baseline at y = 100
        ax.axhline(100, color=colors["dash"], linestyle=(0, (6.0, 5.5)), linewidth=2.5, zorder=2)

        # Plot split sina distributions for both conditions
        for grp in panel["groups"]:
            cx = grp["cx"]

            ax.scatter(
                grp["xb"], grp["yb"],
                s=11.5, facecolor=colors["blue"], edgecolor=colors["blue_edge"],
                linewidth=0.35, alpha=0.84, zorder=3, rasterized=False,
            )
            ax.scatter(
                grp["xg"], grp["yg"],
                s=11.5, facecolor=colors["green"], edgecolor=colors["green_edge"],
                linewidth=0.30, alpha=0.78, zorder=3, rasterized=False,
            )

            # White horizontal median bar inside the green half-violin
            med_val = grp["median"]
            bar_x0 = cx + 0.010
            bar_x1 = cx + 0.094
            ax.plot([bar_x0, bar_x1], [med_val, med_val], color="#FFFFFF",
                    linewidth=5.0, solid_capstyle="butt", zorder=6)
            ax.text(
                0.5 * (bar_x0 + bar_x1), med_val + 3.5, f"{med_val}",
                ha="center", va="bottom", fontsize=12.0, fontweight="bold",
                color="#FFFFFF", zorder=7,
            )

            # Red-bordered percentage pill badge inside peach region
            badge_x = cx + 0.132
            badge_y = 24.0
            ax.text(
                badge_x, badge_y, f"{grp['pct_below']:.2f}%",
                ha="center", va="center", fontsize=10.8, color=colors["red"],
                bbox=dict(
                    boxstyle="round,pad=0.22,rounding_size=0.18",
                    facecolor="#FFFFFF", edgecolor=colors["red"], linewidth=0.8, alpha=0.95,
                ),
                zorder=8,
            )

        # P-value bracket at top of panel
        c1 = panel["groups"][0]["cx"]
        c2 = panel["groups"][1]["cx"]
        y_br = 236.0
        ax.plot([c1, c2], [y_br, y_br], color="#111111", linewidth=1.15, zorder=5)
        ax.text(
            0.5 * (c1 + c2), y_br + 4.5, panel["p_text"],
            ha="center", va="bottom", fontsize=12.2, color="#111111", zorder=5,
        )

        # Limits & spines
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(-12, 263)
        ax.set_xticks([])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.15)
        ax.spines["bottom"].set_linewidth(1.15)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_color("#111111")

        if p_idx == 0:
            ax.set_yticks([0, 50, 100, 150, 200, 250])
            ax.tick_params(axis="y", labelsize=12.4, width=1.15, length=5.5, color="#111111",
                           labelcolor="#111111", pad=5)
            ax.set_ylabel("特征序列长度", fontsize=14.0, color="#111111", labelpad=9)
        else:
            ax.set_yticks([])

        # Top level-1 time header line and label (in figure coords)
        x_fig_l = px + 0.025 * panel_w
        x_fig_r = px + 0.975 * panel_w
        line_y = bottom_main + height_main + 0.058
        fig.add_artist(mlines.Line2D([x_fig_l, x_fig_r], [line_y, line_y],
                                     transform=fig.transFigure, color="#111111", linewidth=1.2))
        fig.text(
            0.5 * (x_fig_l + x_fig_r), line_y + 0.011, panel["time_label"],
            ha="center", va="bottom", fontsize=13.5, color="#111111",
        )

        # Top level-2 group labels
        for grp in panel["groups"]:
            fig.text(
                px + grp["cx"] * panel_w, bottom_main + height_main + 0.016, grp["name"],
                ha="center", va="bottom", fontsize=12.5, color="#111111",
            )

        # Mini horizontal abundance bar charts below each condition
        mini_gap = 0.014
        mini_w = 0.458 * panel_w
        for g_idx, grp in enumerate(panel["groups"]):
            mx = px + (0.005 * panel_w if g_idx == 0 else 0.500 * panel_w)
            ax_m = fig.add_axes([mx, bottom_mini, mini_w, height_mini])
            ax_m.set_facecolor("#FFFFFF")

            # Subtle vertical reference line at 0.5%
            ax_m.axvline(0.5, color=colors["grid"], linewidth=1.0, zorder=1)

            # Horizontal bars: top=blue, bottom=green
            bar_h = 0.64
            y_blue = 1.0
            y_green = 0.22
            ax_m.barh(y_blue, grp["ab_blue"], height=bar_h, color=colors["blue"],
                      edgecolor="#111111", linewidth=0.75, zorder=2)
            ax_m.barh(y_green, grp["ab_green"], height=bar_h, color=colors["green"],
                      edgecolor="#111111", linewidth=0.75, zorder=2)

            # Sample size labels (n = ...)
            lbl_blue = f"$n$ = {grp['n_blue']:,}"
            lbl_green = f"$n$ = {grp['n_green']:,}"
            ax_m.text(grp["ab_blue"] + 0.032, y_blue, lbl_blue,
                      ha="left", va="center", fontsize=9.4, color="#111111", zorder=4)

            if grp["in_bar_green"]:
                ax_m.text(grp["ab_green"] * 0.50, y_green, lbl_green,
                          ha="center", va="center", fontsize=9.4, fontweight="normal",
                          color="#FFFFFF", zorder=4)
            else:
                ax_m.text(grp["ab_green"] + 0.025, y_green, lbl_green,
                          ha="left", va="center", fontsize=9.4, color="#111111", zorder=4)

            ax_m.set_xlim(0.0, 0.74)
            ax_m.set_ylim(-0.22, 1.48)
            ax_m.set_yticks([])
            ax_m.set_xticks([0.0, 0.5])
            ax_m.set_xticklabels(["0%", "0.5%"], fontsize=11.0, color="#111111")
            ax_m.tick_params(axis="x", length=0, pad=5)
            ax_m.spines["top"].set_visible(False)
            ax_m.spines["right"].set_visible(False)
            ax_m.spines["left"].set_linewidth(0.9)
            ax_m.spines["bottom"].set_linewidth(0.9)
            ax_m.spines["left"].set_color("#111111")
            ax_m.spines["bottom"].set_color("#111111")

    # Right-side downward red arrow and vertical label aligned with peach band (y=0..85)
    arrow_x = left0 + 3 * panel_w + 0.034
    # Convert data y=85 and y=0 to figure y coordinates
    y_data_to_fig = lambda yv: bottom_main + height_main * (yv - (-12.0)) / (263.0 - (-12.0))
    arr_y_top = y_data_to_fig(84.0)
    arr_y_bot = y_data_to_fig(-10.0)
    arrow = mpatches.FancyArrowPatch(
        (arrow_x, arr_y_top), (arrow_x, arr_y_bot),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=6.0,head_width=3.5",
        color=colors["red"], linewidth=1.9, mutation_scale=1.2,
    )
    fig.add_artist(arrow)
    fig.text(
        arrow_x - 0.008, 0.5 * (arr_y_top + arr_y_bot), "长度衰减",
        rotation=90, ha="right", va="center", fontsize=11.4, color="#111111",
    )

    # Top panel label "e"
    fig.text(0.032, 0.930, "e", fontsize=21.0, fontweight="bold", ha="left", va="center", color="#111111")

    # Top centered legend
    leg_handles = [
        mlines.Line2D([], [], marker="o", linestyle="none", markersize=10.5,
                      markerfacecolor=colors["blue"], markeredgecolor=colors["blue_edge"],
                      markeredgewidth=0.5, label="基准态 + 修饰项"),
        mlines.Line2D([], [], marker="o", linestyle="none", markersize=10.5,
                      markerfacecolor=colors["green"], markeredgecolor=colors["green_edge"],
                      markeredgewidth=0.5, label="基准态"),
    ]
    fig.legend(
        handles=leg_handles, loc="center", bbox_to_anchor=(0.525, 0.930),
        ncol=2, frameon=False, fontsize=13.0, handletextpad=0.35, columnspacing=1.5,
    )

    # Bottom shared x-axis title
    fig.text(
        left0 + 1.5 * panel_w, 0.056, "目标样本信号丰度（相对于内部基准）",
        ha="center", va="center", fontsize=14.0, color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
