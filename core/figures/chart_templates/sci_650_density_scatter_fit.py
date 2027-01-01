# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb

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


def _blend(color, target="#FFFFFF", alpha=0.5):
    c1 = np.array(to_rgb(color))
    c2 = np.array(to_rgb(target))
    return tuple((1.0 - alpha) * c1 + alpha * c2)


def _resolve_colors():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        c_ctrl = pal[0]
        c_treat = pal[1] if len(pal) > 1 else pal[0]
        c_band = _blend(c_ctrl, "#FFFFFF", 0.62)
        c_mid_band = _blend(c_treat, "#FFFFFF", 0.86)
        c_hist = c_ctrl
        return c_ctrl, c_treat, c_band, c_mid_band, c_hist

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_ctrl = cmap(0.22)
        c_treat = cmap(0.80)
        c_band = _blend(cmap(0.45), "#FFFFFF", 0.58)
        c_mid_band = _blend(cmap(0.75), "#FFFFFF", 0.86)
        c_hist = cmap(0.65)
        return c_ctrl, c_treat, c_band, c_mid_band, c_hist

    # Exact reference palette (Nature clean cyan-teal / magenta-pink / neutral grays)
    c_ctrl = "#008EA3"
    c_treat = "#DA006C"
    c_band = "#C6C6C6"
    c_mid_band = "#EFEFEF"
    c_hist = "#000000"
    return c_ctrl, c_treat, c_band, c_mid_band, c_hist


def _draw_shadow_scatter(ax, xs, ys, marker, size, facecolor, zorder=5):
    """Draw markers with a very subtle Nature-style soft dark halo."""
    halo_scale = 1.62 if marker == "o" else 1.48
    halo_inner = 1.32 if marker == "o" else 1.24
    ax.scatter(
        xs, ys, s=size * halo_scale, marker=marker,
        facecolors="#000000", edgecolors="none", alpha=0.06,
        zorder=zorder - 0.2, clip_on=False,
    )
    ax.scatter(
        xs, ys, s=size * halo_inner, marker=marker,
        facecolors="#000000", edgecolors="none", alpha=0.14,
        zorder=zorder - 0.1, clip_on=False,
    )
    ax.scatter(
        xs, ys, s=size, marker=marker,
        facecolors=facecolor, edgecolors="#000000", linewidths=1.35,
        zorder=zorder, clip_on=False,
    )


def build_figure():
    c_ctrl, c_treat, c_band, c_mid_band, c_hist = _resolve_colors()
    c_black = "#000000"
    c_gray_line = "#8A8A8A"

    # Match reference aspect ratio 940 x 611 (AR = 1.538)
    fig = plt.figure(figsize=(9.4, 6.11), facecolor="#FFFFFF")

    # Invisible full-canvas corners to lock aspect ratio when saving with bbox_inches="tight"
    fig.text(0.002, 0.002, " ", fontsize=1, color="#FFFFFF", alpha=0.0)
    fig.text(0.998, 0.998, " ", fontsize=1, color="#FFFFFF", alpha=0.0)

    y_zero_fig = 0.322
    scale_y = (0.812 - 0.322) / 0.80  # 0.6125 fig-height per data unit

    def fy(y_val):
        return y_zero_fig + y_val * scale_y

    # Main data axes: covers x in [0, 92], y in [-0.12, 0.86]
    main_x0 = 0.112
    main_w = 0.642
    main_y_min = -0.12
    main_y_max = 0.86
    ax = fig.add_axes([
        main_x0,
        fy(main_y_min),
        main_w,
        (main_y_max - main_y_min) * scale_y,
    ])
    ax.set_xlim(0.0, 92.0)
    ax.set_ylim(main_y_min, main_y_max)
    ax.set_facecolor("none")

    # Key fitted summary values (matching reference geometry)
    s_ctrl = 0.485     # S_C (control mean)
    s_treat = 0.062    # S_T (treatment lower asymptote)
    x_mid = 41.7       # midpoint percentage (%_mid)
    k_slope = 5.4      # logistic width parameter
    ci_ctrl = 0.112
    ci_treat = 0.095
    ci_xmid = 3.8

    # 1. Control group scatter points (x around 5%)
    ctrl_sq_x = np.array([5.1, 5.1, 2.0, 5.0, 7.1, 6.0])
    ctrl_sq_y = np.array([0.812, 0.688, 0.598, 0.358, 0.274, 0.201])
    ctrl_ci_x = np.array([2.7, 7.6, 5.0, 8.2, 5.0, 3.9, 3.0, 5.0])
    ctrl_ci_y = np.array([0.718, 0.708, 0.598, 0.562, 0.485, 0.305, 0.233, -0.068])

    # 2. Treatment group scatter points (x in 31%..68%)
    tr_sq_x = np.array([31.5, 32.9, 35.8, 35.8, 45.8, 49.4, 52.8, 56.0, 60.5])
    tr_sq_y = np.array([0.638, 0.715, 0.342, 0.306, -0.066, 0.140, 0.180, -0.028, 0.104])
    tr_ci_x = np.array([36.6, 39.2, 42.1, 44.5, 46.7, 64.5, 67.6])
    tr_ci_y = np.array([0.440, 0.382, 0.398, 0.165, 0.125, 0.112, 0.202])

    # 3. Light gray vertical band for %_mid CI
    ax.axvspan(x_mid - ci_xmid, x_mid + ci_xmid, ymin=0.02, ymax=0.94,
               color=c_mid_band, alpha=0.95, linewidth=0, zorder=0.5)

    # 4. Logistic fit curve & delta-method confidence band
    xs_band = np.linspace(0.0, 89.2, 320)
    p = 1.0 / (1.0 + np.exp((xs_band - x_mid) / k_slope))
    ys_fit = s_treat + (s_ctrl - s_treat) * p

    # Smooth parameter-uncertainty band (matches reference widening around x_mid)
    dp_dx0 = p * (1.0 - p) / k_slope
    se_y = np.sqrt(
        (p * ci_ctrl) ** 2
        + ((1.0 - p) * ci_treat) ** 2
        + ((s_ctrl - s_treat) * dp_dx0 * (ci_xmid * 1.15)) ** 2
        + 0.00018 * (4.0 * p * (1.0 - p))
    )
    ax.fill_between(
        xs_band, ys_fit - se_y, ys_fit + se_y,
        color=c_band, alpha=1.0, linewidth=0, zorder=1.0,
    )

    # Baseline horizontal line y = 0
    ax.plot([0.0, 91.5], [0.0, 0.0], color=c_black, lw=0.85, zorder=1.6)

    # Horizontal dotted reference lines (S_C teal, S_T magenta)
    # Teal dotted line with subtle gap around the S_C label
    ax.plot([0.0, 6.2], [s_ctrl, s_ctrl], color=c_ctrl, lw=3.0, zorder=2.2)
    ax.plot([19.2, 91.8], [s_ctrl, s_ctrl], color=c_ctrl, lw=2.3,
            linestyle=(0, (1.1, 1.15)), zorder=2.2)

    # Magenta dotted line with subtle gap around the S_T label
    ax.plot([20.2, 74.2], [s_treat, s_treat], color=c_treat, lw=2.3,
            linestyle=(0, (1.1, 1.15)), zorder=2.2)
    ax.plot([85.8, 89.8], [s_treat, s_treat], color=c_treat, lw=3.0, zorder=2.2)

    # Solid black logistic curve (spans x in [19.4, 74.0] as in reference)
    mask_curve = (xs_band >= 19.4) & (xs_band <= 74.0)
    ax.plot(xs_band[mask_curve], ys_fit[mask_curve],
            color=c_black, lw=2.8, solid_capstyle="round", zorder=3.0)

    # Vertical dotted line at %_mid
    ax.plot([x_mid, x_mid], [-0.10, 0.675], color=c_black, lw=2.2,
            linestyle=(0, (1.0, 1.2)), zorder=2.6)

    # Left & right thick CI vertical bars (control teal bar, treatment magenta bar)
    ax.plot([0.0, 0.0], [s_ctrl - ci_ctrl, s_ctrl + ci_ctrl],
            color=c_ctrl, lw=10.5, solid_capstyle="butt", zorder=3.5, clip_on=False)
    ax.plot([89.8, 89.8], [s_treat - ci_treat, s_treat + ci_treat],
            color=c_treat, lw=10.5, solid_capstyle="butt", zorder=3.5, clip_on=False)

    # Draw scatter markers with subtle shadows (matched to reference marker weight)
    _draw_shadow_scatter(ax, ctrl_sq_x, ctrl_sq_y, "s", 148, c_ctrl, zorder=5.0)
    _draw_shadow_scatter(ax, ctrl_ci_x, ctrl_ci_y, "o", 168, c_ctrl, zorder=5.0)
    _draw_shadow_scatter(ax, tr_sq_x, tr_sq_y, "s", 148, c_treat, zorder=5.0)
    _draw_shadow_scatter(ax, tr_ci_x, tr_ci_y, "o", 168, c_treat, zorder=5.0)

    # Text annotations inside main axes
    ax.text(5.1, 0.875, "对照组", color=c_ctrl, fontsize=14.8, fontweight="bold",
            ha="center", va="bottom", clip_on=False)
    ax.text(41.7, 0.835, "干预组", color=c_treat, fontsize=14.8, fontweight="bold",
            ha="center", va="bottom", clip_on=False)

    ax.text(x_mid, 0.695, r"$\%_{\mathrm{mid}}$", color=c_black, fontsize=15.5,
            ha="center", va="bottom", zorder=6.0)

    ax.text(12.8, s_ctrl, r"$S_{\mathrm{C}}$", color=c_ctrl, fontsize=15.5,
            ha="center", va="center", zorder=6.0)
    ax.text(80.1, s_treat, r"$S_{\mathrm{T}}$", color=c_treat, fontsize=15.5,
            ha="center", va="center", zorder=6.0)

    # Bottom-right null hypothesis label (magenta, tucked cleanly below magenta bracket)
    ax.text(84.2, -0.082, r"$H_0: S_{\mathrm{T}} = 0$", color=c_treat, fontsize=14.2,
            ha="center", va="top", clip_on=False)
    ax.text(88.0, -0.155, "不显著", color=c_treat, fontsize=13.0, fontweight="bold",
            ha="center", va="top", clip_on=False)

    # Style main axis spines (only detached left spine shown)
    for sp in ("top", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_position(("outward", 10))
    ax.spines["left"].set_color(c_black)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["left"].set_bounds(-0.1, 0.8)

    ax.set_yticks([-0.1, 0.0, 0.2, 0.4, 0.6, 0.8])
    ax.set_yticklabels(["", "0", "", "", "", "0.8"], fontsize=13.5, color=c_black)
    ax.tick_params(axis="y", direction="out", length=9.5, width=1.0, pad=6, colors=c_black)
    ax.set_xticks([])

    # Left y-axis label
    ax.set_ylabel("综合评分", fontsize=14.5, color=c_black, labelpad=-2)
    ax.yaxis.set_label_coords(-0.095, (0.35 - main_y_min) / (main_y_max - main_y_min))

    # Detached bottom x-axis spanning 20%..80%
    x_sp_y = -0.19
    ax.plot([20.0, 80.0], [x_sp_y, x_sp_y], color=c_black, lw=1.0, clip_on=False)
    for xv in (20, 40, 60, 80):
        ax.plot([xv, xv], [x_sp_y, x_sp_y - 0.032], color=c_black, lw=1.0, clip_on=False)
        ax.text(xv, x_sp_y - 0.052, f"{xv}%", fontsize=13.2, color=c_black,
                ha="center", va="top", clip_on=False)

    # Multi-colored x-axis title centered under 20%..80%
    x_title_y_fig = fy(x_sp_y - 0.175)
    x_center_fig = main_x0 + (50.0 / 92.0) * main_w
    t_left = fig.text(x_center_fig, x_title_y_fig, "样本中 ", fontsize=14.2, color=c_black,
                      ha="right", va="center")
    t_mid = fig.text(x_center_fig, x_title_y_fig, "干预组", fontsize=14.2, color=c_treat,
                     ha="center", va="center", fontweight="bold")
    t_right = fig.text(x_center_fig, x_title_y_fig, " 占比 (%)", fontsize=14.2, color=c_black,
                       ha="left", va="center")

    # Adjust exact horizontal positions of the three x-label segments so there is zero overlap
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = fig.transFigure.inverted()

    def _text_w_fig(txt_obj):
        bb = txt_obj.get_window_extent(renderer=renderer)
        p0 = inv.transform((bb.x0, bb.y0))
        p1 = inv.transform((bb.x1, bb.y1))
        return p1[0] - p0[0]

    w1 = _text_w_fig(t_left)
    w2 = _text_w_fig(t_mid)
    w3 = _text_w_fig(t_right)
    pad_seg = 0.004
    total_w = w1 + w2 + w3 + 2.0 * pad_seg
    x_start = x_center_fig - total_w / 2.0
    t_left.set_ha("left")
    t_left.set_position((x_start, x_title_y_fig))
    t_mid.set_ha("left")
    t_mid.set_position((x_start + w1 + pad_seg, x_title_y_fig))
    t_right.set_ha("left")
    t_right.set_position((x_start + w1 + w2 + 2.0 * pad_seg, x_title_y_fig))

    # 5. Right marginal permutation null distribution panel (exact shared vertical scale!)
    d_max = 0.80
    d_top_val = s_ctrl            # d = 0 aligns with S_C
    d_bot_val = s_ctrl - d_max    # d = 0.8 aligns with S_C - 0.8
    marg_x0 = 0.772
    marg_w = 0.082
    ax_m = fig.add_axes([
        marg_x0,
        fy(d_bot_val),
        marg_w,
        (d_top_val - d_bot_val) * scale_y,
    ])
    ax_m.set_xlim(0.0, 1.0)
    ax_m.set_ylim(d_max, 0.0)   # inverted: 0 at top, 0.8 at bottom
    ax_m.set_facecolor("none")

    # Smooth right-skewed permutation null density |Delta| >= 0
    ds = np.linspace(0.0, 0.78, 300)
    scale_d = 0.145
    pdf = np.where(
        ds > 0,
        np.power(ds / scale_d, 0.58) * np.exp(-np.power(ds / scale_d, 1.62)),
        0.0,
    )
    pdf = pdf / pdf.max() * 0.82

    # Solid black filled density attached to x=0
    ax_m.fill_betweenx(ds, 0.0, pdf, color=c_hist, linewidth=0, zorder=2.0)

    # Top horizontal bar at d = 0
    ax_m.plot([0.0, 1.0], [0.0, 0.0], color=c_black, lw=1.0, zorder=3.0, clip_on=False)

    # Dashed gray line at observed difference d_obs = |S_T - S_C| (aligns with S_T!)
    d_obs = s_ctrl - s_treat
    ax_m.plot([0.0, 1.0], [d_obs, d_obs], color=c_gray_line, lw=1.9,
              linestyle=(0, (1.8, 1.6)), zorder=2.5, clip_on=False)

    # Right spine with inward (left-pointing) ticks
    for sp in ("top", "left", "bottom"):
        ax_m.spines[sp].set_visible(False)
    ax_m.spines["right"].set_color(c_black)
    ax_m.spines["right"].set_linewidth(1.0)
    ax_m.spines["right"].set_bounds(0.0, 0.8)

    ax_m.yaxis.tick_right()
    ax_m.set_xticks([])
    ax_m.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_m.set_yticklabels(["0", "", "", "", "0.8"], fontsize=13.5, color=c_black)
    ax_m.tick_params(axis="y", direction="in", length=11.5, width=1.0, pad=6, colors=c_black)

    # Absolute difference label |S_T - S_C| flanking the right spine at d_obs
    x_brk_l = 1.28
    x_brk_r = 2.26
    x_brk_c = 0.5 * (x_brk_l + x_brk_r)
    y_brk_hi = d_obs - 0.175
    y_brk_lo = d_obs + 0.175
    ax_m.plot([x_brk_l, x_brk_l], [y_brk_hi, y_brk_lo], color=c_gray_line,
              lw=2.0, clip_on=False)
    ax_m.plot([x_brk_r, x_brk_r], [y_brk_hi, y_brk_lo], color=c_gray_line,
              lw=2.0, clip_on=False)
    ax_m.text(x_brk_c, d_obs - 0.095, r"$S_{\mathrm{T}}$", color=c_treat,
              fontsize=15.5, ha="center", va="center", clip_on=False)
    ax_m.text(x_brk_c, d_obs, "–", color=c_gray_line,
              fontsize=14.5, ha="center", va="center", clip_on=False)
    ax_m.text(x_brk_c, d_obs + 0.098, r"$S_{\mathrm{C}}$", color=c_ctrl,
              fontsize=15.5, ha="center", va="center", clip_on=False)

    # Top-right permutation test annotation
    fig.text(0.692, 0.838, r"$H_0: S_{\mathrm{T}} = S_{\mathrm{C}}$",
             fontsize=14.6, color=c_black, ha="left", va="center")
    fig.text(0.752, 0.788, "置换检验",
             fontsize=13.4, color=c_black, ha="left", va="center")
    fig.text(0.752, 0.740, "**",
             fontsize=15.5, fontweight="bold", color=c_black, ha="left", va="center")

    # Panel label "d" (top-left, Nature bold)
    fig.text(0.042, 0.908, "d", fontsize=22, fontweight="bold", color=c_black,
             ha="left", va="center")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
