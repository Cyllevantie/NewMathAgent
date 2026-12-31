# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from scipy.stats import norm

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


def _mix_white(color, amount=0.62):
    r, g, b = mcolors.to_rgb(color)
    return (r + (1.0 - r) * amount, g + (1.0 - g) * amount, b + (1.0 - b) * amount)


def _darken(color, factor=0.72):
    r, g, b = mcolors.to_rgb(color)
    return (r * factor, g * factor, b * factor)


def _resolve_colors():
    # Default exact reference palette (Nature Fig1)
    colors = {
        "rare": "#FB1E1E",
        "rare_line": "#F50D0D",
        "common": "#8D8B8D",
        "common_line": "#7E7C7E",
        "dist_fill": "#EFDB9E",
        "dist_edge": "#C8A44E",
        "obs": "#1522E6",
        "obs_edge": "#0A0A40",
        "exp": "#F58A07",
        "gap": "#8A888A",
        "pair_fig": "#6D6C6E",
        "sample_fig": "#141414",
        "box_edge": "#9D9A9B",
        "axis": "#141414",
        "text": "#111111",
    }

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            def _p(idx):
                return pal[idx % len(pal)]
            c0, c1 = _p(0), _p(1)
            c2 = _p(2) if len(pal) > 2 else _p(0)
            c3 = _p(3) if len(pal) > 3 else _p(1)
            c4 = _p(4) if len(pal) > 4 else _p(2)
            c5 = _p(5) if len(pal) > 5 else _p(3)
            colors["rare"] = c0
            colors["rare_line"] = c0
            colors["common"] = c1
            colors["common_line"] = c1
            colors["obs"] = c2
            colors["obs_edge"] = _darken(c2, 0.55)
            colors["exp"] = c3
            colors["dist_fill"] = _mix_white(c4, 0.45)
            colors["dist_edge"] = _darken(c4, 0.80)
            colors["pair_fig"] = _darken(c5, 0.72)
            colors["box_edge"] = c1
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0 = mcolors.to_hex(cmap(0.14))
        c1 = mcolors.to_hex(cmap(0.42))
        c2 = mcolors.to_hex(cmap(0.84))
        c3 = mcolors.to_hex(cmap(0.64))
        c4 = mcolors.to_hex(cmap(0.28))
        colors["rare"] = c0
        colors["rare_line"] = c0
        colors["common"] = c1
        colors["common_line"] = c1
        colors["obs"] = c2
        colors["obs_edge"] = _darken(c2, 0.55)
        colors["exp"] = c3
        colors["dist_fill"] = _mix_white(c4, 0.38)
        colors["dist_edge"] = _darken(c4, 0.78)
        colors["pair_fig"] = _darken(c1, 0.70)
        colors["box_edge"] = c1

    return colors


def _draw_axis_arrow(ax, x0, y0, x1, y1, color="#141414", lw=1.25, head_length=6.0, head_width=4.2, zorder=5):
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(
            arrowstyle=f"-|>,head_length={head_length/10:.2f},head_width={head_width/10:.2f}",
            color=color,
            lw=lw,
            shrinkA=0,
            shrinkB=0,
            mutation_scale=10,
        ),
        zorder=zorder,
        clip_on=False,
    )


def _draw_sample_glyph(ax, x, y_base, height, width_data, color="#141414", zorder=6, aspect_scale=1.0):
    """Draw a clean, minimalist abstract sample/node silhouette (domain-neutral)."""
    # Scale horizontal width so the glyph keeps a slender silhouette regardless of axis aspect
    hw = width_data * 0.5
    head_ry = height * 0.145
    head_rx = hw * 0.62
    head_cy = y_base + height * 0.855

    # Vertical sleek body pillar (subtle tapered shape with two narrow base feet)
    body_pts = [
        (x - hw * 0.92, y_base + height * 0.60),
        (x - hw * 0.52, y_base + height * 0.71),
        (x + hw * 0.52, y_base + height * 0.71),
        (x + hw * 0.92, y_base + height * 0.60),
        (x + hw * 0.88, y_base + height * 0.37),
        (x + hw * 0.58, y_base + height * 0.37),
        (x + hw * 0.56, y_base + height * 0.60),
        (x + hw * 0.42, y_base + height * 0.60),
        (x + hw * 0.44, y_base),
        (x + hw * 0.10, y_base),
        (x + hw * 0.06, y_base + height * 0.34),
        (x - hw * 0.06, y_base + height * 0.34),
        (x - hw * 0.10, y_base),
        (x - hw * 0.44, y_base),
        (x - hw * 0.42, y_base + height * 0.60),
        (x - hw * 0.56, y_base + height * 0.60),
        (x - hw * 0.58, y_base + height * 0.37),
        (x - hw * 0.88, y_base + height * 0.37),
    ]
    poly = Polygon(body_pts, closed=True, facecolor=color, edgecolor="none", zorder=zorder, clip_on=False)
    ax.add_patch(poly)
    head = mpatches.Ellipse(
        (x, head_cy),
        width=head_rx * 2.0,
        height=head_ry * 2.0,
        facecolor=color,
        edgecolor="none",
        zorder=zorder,
        clip_on=False,
    )
    ax.add_patch(head)


def _draw_scatter_panel(ax, mode, colors, seed):
    rng = np.random.default_rng(seed)
    n_rare = 480
    n_common = 340

    if mode == "no_sel":
        x_rare = 0.005 + (rng.uniform(0.0, 1.0, n_rare) ** 1.48) * 0.255
        # Mixture of small and broad effects across frequencies
        is_big_r = rng.random(n_rare) < 0.56
        y_rare = np.where(
            is_big_r,
            rng.normal(0.0, 1.72, n_rare),
            rng.normal(0.0, 0.72, n_rare),
        )
        y_rare = np.clip(y_rare, -4.3, 4.3)

        x_common = 0.26 + (rng.uniform(0.0, 1.0, n_common) ** 1.06) * 0.72
        is_big_c = rng.random(n_common) < 0.36
        y_common = np.where(
            is_big_c,
            rng.normal(0.0, 1.38, n_common),
            rng.normal(0.0, 0.38, n_common),
        )
        y_common = np.clip(y_common, -3.7, 3.3)
    else:
        x_rare = 0.006 + (rng.uniform(0.0, 1.0, n_rare) ** 1.38) * 0.228
        scale_r = 0.42 / (x_rare ** 0.78 + 0.045)
        y_rare = rng.normal(0.0, scale_r * 0.46)
        # Ensure dramatic vertical extremes near x ~ 0
        y_rare[:22] = rng.choice([-1.0, 1.0], 22) * rng.uniform(2.5, 4.65, 22)
        x_rare[:22] = rng.uniform(0.006, 0.048, 22)
        y_rare = np.clip(y_rare, -4.75, 4.75)

        x_common = 0.234 + (rng.uniform(0.0, 1.0, n_common) ** 1.15) * 0.745
        scale_c = 0.075 / (x_common ** 1.25 + 0.05)
        y_common = rng.normal(0.0, scale_c * 0.68)
        y_common = np.clip(y_common, -0.78, 0.78)

    ax.scatter(x_rare, y_rare, s=31, color=colors["rare"], alpha=0.66, linewidths=0, zorder=3)
    ax.scatter(x_common, y_common, s=31, color=colors["common"], alpha=0.66, linewidths=0, zorder=3)

    ax.set_xlim(0.0, 1.02)
    ax.set_ylim(-5.0, 5.0)
    ax.set_xticks([])
    ax.set_yticks([-4, -2, 0, 2, 4])
    ax.tick_params(axis="y", labelsize=9.2, colors=colors["text"], length=3.0, pad=3.5, width=1.0)
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)

    _draw_axis_arrow(ax, 0.0, -5.0, 0.0, 5.08, color=colors["axis"], lw=1.2, head_length=5.5, head_width=4.0)
    _draw_axis_arrow(ax, 0.0, -5.0, 1.02, -5.0, color=colors["axis"], lw=1.2, head_length=5.5, head_width=4.0)

    ax.set_ylabel("效应幅度", fontsize=10.5, color=colors["text"], labelpad=2.5)
    ax.set_xlabel("因子频率", fontsize=10.5, color=colors["text"], labelpad=7.0)

    # Legend above the plot
    h_rare = plt.Line2D(
        [0], [0], marker="o", linestyle="none",
        markerfacecolor=colors["rare"], markeredgecolor="#111111", markeredgewidth=0.75,
        markersize=7.2, label="低频因子",
    )
    h_common = plt.Line2D(
        [0], [0], marker="o", linestyle="none",
        markerfacecolor=colors["common"], markeredgecolor="#111111", markeredgewidth=0.75,
        markersize=7.2, label="高频因子",
    )
    ax.legend(
        handles=[h_rare, h_common],
        loc="lower center",
        bbox_to_anchor=(0.48, 1.045),
        ncol=2,
        frameon=False,
        handletextpad=0.35,
        columnspacing=1.25,
        fontsize=9.6,
    )


def _draw_heritability_panel(ax, mode, colors, seed):
    rng = np.random.default_rng(seed)
    x = np.linspace(-4.2, 4.2, 300)

    if mode == "no_sel":
        sigma = 1.50
        peak = 0.85
        y_bell = peak * np.exp(-0.5 * (x / sigma) ** 2)
        xl = np.linspace(-3.65, 3.65, 72)
        y_com = 0.355 + rng.uniform(-0.015, 0.015, xl.size)
        y_rare = 0.130 + rng.uniform(-0.015, 0.015, xl.size)
        sample_xs = np.array([-3.35, -2.50, -1.78, -1.18, -0.68, -0.25, 0.16, 0.56, 0.98, 1.48, 2.02, 2.65, 3.40])
    else:
        sigma = 1.05
        peak = 1.00
        y_bell = peak * np.exp(-0.5 * (x / sigma) ** 2)
        xl = np.linspace(-3.18, 3.18, 68)
        y_com = 0.220 + rng.uniform(-0.013, 0.013, xl.size)
        # Flat low rare contribution in center, sharp U-shape upturn in both tails
        y_rare_base = 0.088 + rng.uniform(-0.011, 0.011, xl.size)
        tail_rise = np.maximum(0.0, (np.abs(xl) - 2.38) / 0.80)
        y_rare = y_rare_base + 0.40 * (tail_rise ** 1.45)
        sample_xs = np.array([-2.62, -1.55, -1.00, -0.62, -0.32, -0.05, 0.22, 0.52, 0.88, 1.38, 2.58])

    bell_y0 = 0.0
    ax.fill_between(x, bell_y0, y_bell, color=colors["dist_fill"], edgecolor="none", zorder=2)
    ax.plot(x, y_bell, color=colors["dist_edge"], lw=1.6, zorder=3)
    # Subtle golden baseline right beneath bell curve
    ax.plot([-3.95, 3.95], [bell_y0, bell_y0], color=colors["dist_edge"], lw=1.45, zorder=3)

    ax.plot(xl, y_com, color=colors["common_line"], lw=2.05, zorder=4)
    ax.plot(xl, y_rare, color=colors["rare_line"], lw=2.05, zorder=4)

    # Bottom row of sample silhouettes between lower x-axis and bell curve
    axis_y = -0.172
    glyph_h = 0.145
    # Slender visual width matching original density
    glyph_w = 0.215
    for sx in sample_xs:
        _draw_sample_glyph(ax, sx, axis_y + 0.004, glyph_h, glyph_w, color=colors["sample_fig"], zorder=6)

    ax.set_xlim(-4.2, 4.2)
    ax.set_ylim(axis_y, 1.06)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)

    # Y-axis arrow (starts at bottom horizontal line) & bottom horizontal baseline
    _draw_axis_arrow(ax, -3.95, axis_y, -3.95, 1.02, color=colors["axis"], lw=1.2, head_length=5.5, head_width=4.0)
    ax.plot([-3.95, 3.95], [axis_y, axis_y], color=colors["axis"], lw=1.15, zorder=5)

    # X label with flanking arrows
    ax.text(0.0, axis_y - 0.072, "指标分布", ha="center", va="center", fontsize=10.5, color=colors["text"])
    _draw_axis_arrow(ax, -1.55, axis_y - 0.072, -2.55, axis_y - 0.072, color=colors["axis"], lw=1.1, head_length=4.5, head_width=3.2)
    _draw_axis_arrow(ax, 1.55, axis_y - 0.072, 2.55, axis_y - 0.072, color=colors["axis"], lw=1.1, head_length=4.5, head_width=3.2)

    ax.set_ylabel("方差贡献率", fontsize=10.5, color=colors["text"], labelpad=3.5)

    # Legend above the plot
    h_com = plt.Line2D([0], [0], color=colors["common_line"], lw=2.0, label="高频因子")
    h_rare = plt.Line2D([0], [0], color=colors["rare_line"], lw=2.0, label="低频因子")
    ax.legend(
        handles=[h_com, h_rare],
        loc="lower center",
        bbox_to_anchor=(0.49, 1.045),
        ncol=2,
        frameon=False,
        handlelength=1.0,
        handletextpad=0.45,
        columnspacing=2.3,
        fontsize=9.6,
    )


def _draw_quantile_panel(ax, mode, colors, seed):
    rng = np.random.default_rng(seed)

    # Smooth expected curve (scaled inverse normal CDF)
    q_curve = np.linspace(0.012, 0.988, 220)
    y_curve = norm.ppf(q_curve)
    # Slightly steeper ends for visual punch matching Nature Fig1
    y_curve = y_curve * 0.96

    ax.plot(q_curve, y_curve, color=colors["exp"], lw=1.65, zorder=2)

    # Outward orange arrowheads at both ends
    _draw_axis_arrow(
        ax,
        q_curve[4], y_curve[4],
        q_curve[0] - 0.008, y_curve[0] - 0.19,
        color=colors["exp"], lw=1.65, head_length=6.8, head_width=4.8, zorder=3,
    )
    _draw_axis_arrow(
        ax,
        q_curve[-5], y_curve[-5],
        q_curve[-1] + 0.008, y_curve[-1] + 0.19,
        color=colors["exp"], lw=1.65, head_length=6.8, head_width=4.8, zorder=3,
    )

    if mode == "no_sel":
        q_obs = np.linspace(0.018, 0.982, 54)
        y_obs = norm.ppf(q_obs) * 0.96 + rng.normal(0.0, 0.018, q_obs.size)
        y_obs[0] = y_curve[0] - 0.04
        y_obs[-1] = y_curve[-1] + 0.04
    else:
        q_obs = np.linspace(0.018, 0.982, 54)
        y_obs = norm.ppf(q_obs) * 0.95 + rng.normal(0.0, 0.016, q_obs.size)
        # Dramatic tail attenuation ("Rare factors in tail reduce common signal")
        # Lower tail peels upward
        y_obs[:7] = np.array([-0.82, -1.03, -1.16, -1.21, -1.20, -1.17, -1.13])
        # Upper tail peels downward
        y_obs[-7:] = np.array([1.14, 1.18, 1.22, 1.23, 1.19, 1.07, 0.86])

        # Vertical dashed gap lines comparing observed tail to expected arrow tip
        gap_x_lo = q_obs[0] - 0.042
        gap_y_lo_top = y_obs[0]
        gap_y_lo_bot = y_curve[0] - 0.16
        ax.plot([gap_x_lo, gap_x_lo], [gap_y_lo_bot, gap_y_lo_top], ls=(0, (3.2, 2.0)), color=colors["gap"], lw=1.45, zorder=2)
        ax.plot([gap_x_lo - 0.016, gap_x_lo + 0.016], [gap_y_lo_top, gap_y_lo_top], color=colors["gap"], lw=1.35, zorder=2)
        ax.plot([gap_x_lo - 0.016, gap_x_lo + 0.016], [gap_y_lo_bot, gap_y_lo_bot], color=colors["gap"], lw=1.35, zorder=2)

        gap_x_hi = q_obs[-1] + 0.042
        gap_y_hi_bot = y_obs[-1]
        gap_y_hi_top = y_curve[-1] + 0.16
        ax.plot([gap_x_hi, gap_x_hi], [gap_y_hi_bot, gap_y_hi_top], ls=(0, (3.2, 2.0)), color=colors["gap"], lw=1.45, zorder=2)
        ax.plot([gap_x_hi - 0.016, gap_x_hi + 0.016], [gap_y_hi_top, gap_y_hi_top], color=colors["gap"], lw=1.35, zorder=2)
        ax.plot([gap_x_hi - 0.016, gap_x_hi + 0.016], [gap_y_hi_bot, gap_y_hi_bot], color=colors["gap"], lw=1.35, zorder=2)

        # Annotation arrow & text
        ax.annotate(
            "尾部低频因子\n削弱高频综合信号",
            xy=(q_obs[-1] - 0.008, y_obs[-1] - 0.09),
            xytext=(0.735, -0.45),
            ha="center",
            va="top",
            fontsize=8.9,
            linespacing=1.28,
            color=colors["text"],
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.30",
                color=colors["axis"],
                lw=1.1,
                connectionstyle="arc3,rad=0.14",
            ),
            zorder=6,
        )

    ax.scatter(
        q_obs, y_obs,
        s=48, color=colors["obs"],
        edgecolors=colors["obs_edge"], linewidths=0.5,
        zorder=4,
    )

    ax.set_xlim(-0.08, 1.11)
    ax.set_ylim(-2.65, 2.65)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)

    _draw_axis_arrow(ax, -0.075, -2.62, -0.075, 2.66, color=colors["axis"], lw=1.2, head_length=5.5, head_width=4.0)
    _draw_axis_arrow(ax, -0.075, -2.62, 1.115, -2.62, color=colors["axis"], lw=1.2, head_length=5.5, head_width=4.0)

    ax.set_ylabel("综合评分", fontsize=10.5, color=colors["text"], labelpad=6.0)
    ax.set_xlabel("指标分位数", fontsize=10.5, color=colors["text"], labelpad=6.5)

    h_exp = plt.Line2D([0], [0], color=colors["exp"], lw=2.0, label="预期趋势")
    h_obs = plt.Line2D(
        [0], [0], marker="o", linestyle="none",
        markerfacecolor=colors["obs"], markeredgecolor=colors["obs_edge"], markeredgewidth=0.5,
        markersize=8.2, label="观测值",
    )
    ax.legend(
        handles=[h_exp, h_obs],
        loc="lower left",
        bbox_to_anchor=(-0.01, 0.995),
        ncol=2,
        frameon=False,
        handlelength=1.0,
        handletextpad=0.38,
        columnspacing=1.25,
        fontsize=9.6,
    )


def _draw_tail_pair_panel(ax, mode, colors):
    x = np.linspace(-4.2, 4.2, 300)

    if mode == "no_sel":
        sigma = 1.50
        peak = 0.72
        y_bell = peak * np.exp(-0.5 * (x / sigma) ** 2)
        left_tail = [(-3.65, 0.0), (-3.45, 0.0), (-3.25, 0.0), (-3.06, 0.0)]
        left_mates = [(-1.90, 0.21), (-1.70, 0.14), (-1.62, 0.045), (-2.24, 0.16)]
        right_tail = [(3.06, 0.0), (3.25, 0.0), (3.45, 0.0), (3.65, 0.0)]
        right_mates = [(1.62, 0.045), (1.72, 0.14), (1.92, 0.21), (2.25, 0.16)]
        annot_text = "高频因子主导尾部\n导致向均值回归"
        annot_xy = (-2.62, 0.21)
        annot_xytext = (-2.88, 0.56)
        rad = 0.18
    else:
        sigma = 1.05
        peak = 0.96
        y_bell = peak * np.exp(-0.5 * (x / sigma) ** 2)
        left_tail = [(-3.45, 0.0), (-3.25, 0.0), (-3.05, 0.0), (-2.85, 0.0)]
        # Discordant mates scattered deeply across the center / opposite side
        left_mates = [(-0.80, 0.24), (-0.18, 0.26), (0.35, 0.045), (0.72, 0.23)]
        right_tail = [(2.85, 0.0), (3.05, 0.0), (3.25, 0.0), (3.45, 0.0)]
        right_mates = [(-0.68, 0.045), (-0.32, 0.27), (0.14, 0.08), (0.86, 0.045)]
        annot_text = "突发尾部因子\n导致配对样本分化"
        annot_xy = (-2.18, 0.22)
        annot_xytext = (-2.80, 0.54)
        rad = 0.18

    ax.fill_between(x, 0.0, y_bell, color=colors["dist_fill"], edgecolor="none", zorder=1)
    ax.plot(x, y_bell, color=colors["dist_edge"], lw=1.6, zorder=2)
    ax.plot([-4.08, 4.08], [0.0, 0.0], color=colors["axis"], lw=1.2, zorder=3)

    glyph_h = 0.165
    glyph_w = 0.242
    foot_offset = 0.006

    # Connecting dashed lines (drawn behind glyphs)
    for (tx, ty), (mx, my) in zip(left_tail, left_mates):
        ax.plot([tx, mx], [ty + foot_offset + 0.032, my + foot_offset + 0.032],
                ls=(0, (3.2, 2.0)), color=colors["axis"], lw=1.05, zorder=4)
    for (tx, ty), (mx, my) in zip(right_tail, right_mates):
        ax.plot([tx, mx], [ty + foot_offset + 0.032, my + foot_offset + 0.032],
                ls=(0, (3.2, 2.0)), color=colors["axis"], lw=1.05, zorder=4)

    for gx, gy in left_tail + left_mates + right_tail + right_mates:
        _draw_sample_glyph(ax, gx, gy + foot_offset, glyph_h, glyph_w, color=colors["pair_fig"], zorder=5)

    # Top-right mini legend: 配对样本
    leg_y = 0.77
    leg_x1, leg_x2 = 2.15, 3.25
    ax.text((leg_x1 + leg_x2) * 0.5, leg_y + 0.19, "配对样本", ha="center", va="bottom",
            fontsize=9.4, linespacing=1.18, color=colors["text"])
    ax.plot([leg_x1 + 0.10, leg_x2 - 0.10], [leg_y + 0.025, leg_y + 0.025],
            ls=(0, (2.8, 1.8)), color=colors["axis"], lw=1.0, zorder=4)
    _draw_sample_glyph(ax, leg_x1, leg_y, 0.145, 0.26, color=colors["pair_fig"], zorder=5)
    _draw_sample_glyph(ax, leg_x2, leg_y, 0.145, 0.26, color=colors["pair_fig"], zorder=5)

    # Explanatory callout annotation
    ax.annotate(
        annot_text,
        xy=annot_xy,
        xytext=annot_xytext,
        ha="center",
        va="bottom",
        fontsize=8.9,
        linespacing=1.28,
        color=colors["text"],
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.45,head_width=0.30",
            color=colors["axis"],
            lw=1.1,
            connectionstyle=f"arc3,rad={rad}",
        ),
        zorder=6,
    )

    ax.text(-3.28, -0.045, "下尾区", ha="center", va="top", fontsize=10.2, color=colors["text"])
    ax.text(3.28, -0.045, "上尾区", ha="center", va="top", fontsize=10.2, color=colors["text"])

    ax.set_xlim(-4.2, 4.2)
    ax.set_ylim(-0.08, 1.05)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio 2167 / 1127 = 1.9228
    fig = plt.figure(figsize=(13.50, 7.02), facecolor="#FFFFFF")

    # Background full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.axis("off")
    bg_ax.add_patch(Rectangle((0.001, 0.001), 0.998, 0.998, facecolor="#FFFFFF", edgecolor="#FFFFFF", lw=0.6))

    # Two outer dashed group frames
    for bx in (0.005, 0.506):
        box = Rectangle(
            (bx, 0.008), 0.489, 0.946,
            facecolor="none",
            edgecolor=colors["box_edge"],
            lw=2.3,
            linestyle=(0, (4.2, 2.3)),
            zorder=1,
        )
        bg_ax.add_patch(box)

    # Top main titles centered over each dashed frame
    fig.text(0.2495, 0.976, "多因子模型 + 无筛选约束", ha="center", va="center",
             fontsize=12.4, fontweight="bold", color=colors["text"])
    fig.text(0.7505, 0.976, "多因子模型 + 强筛选约束", ha="center", va="center",
             fontsize=12.4, fontweight="bold", color=colors["text"])

    # Left half: no selection (panels a, b, c, d)
    ax_a = fig.add_axes([0.049, 0.562, 0.178, 0.312])
    _draw_scatter_panel(ax_a, "no_sel", colors, seed=101)

    ax_b = fig.add_axes([0.270, 0.562, 0.211, 0.312])
    _draw_heritability_panel(ax_b, "no_sel", colors, seed=102)

    ax_c = fig.add_axes([0.050, 0.068, 0.180, 0.358])
    _draw_quantile_panel(ax_c, "no_sel", colors, seed=103)

    ax_d = fig.add_axes([0.264, 0.056, 0.216, 0.370])
    _draw_tail_pair_panel(ax_d, "no_sel", colors)

    # Right half: strong selection (panels e, f, g, h)
    ax_e = fig.add_axes([0.550, 0.562, 0.178, 0.312])
    _draw_scatter_panel(ax_e, "strong_sel", colors, seed=201)

    ax_f = fig.add_axes([0.771, 0.562, 0.211, 0.312])
    _draw_heritability_panel(ax_f, "strong_sel", colors, seed=202)

    ax_g = fig.add_axes([0.551, 0.068, 0.180, 0.358])
    _draw_quantile_panel(ax_g, "strong_sel", colors, seed=203)

    ax_h = fig.add_axes([0.765, 0.056, 0.216, 0.370])
    _draw_tail_pair_panel(ax_h, "strong_sel", colors)

    # Nature-style bold lowercase panel labels
    labels = [
        ("a", 0.015, 0.916),
        ("b", 0.246, 0.916),
        ("c", 0.015, 0.456),
        ("d", 0.246, 0.456),
        ("e", 0.516, 0.916),
        ("f", 0.747, 0.916),
        ("g", 0.516, 0.456),
        ("h", 0.747, 0.456),
    ]
    for ch, lx, ly in labels:
        fig.text(lx, ly, ch, ha="left", va="center", fontsize=13.5, fontweight="bold", color=colors["text"])

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
