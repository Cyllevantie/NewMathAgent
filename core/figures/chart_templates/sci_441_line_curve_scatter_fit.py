"""d00441 - Nat Hum Behav Fig.3 style multi-level regression, line & distribution panel."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["hatch.linewidth"] = 0.7


def _resolve_colors():
    """Use exact original blue/green by default; switch when theme env vars are set."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        c_blue = pal[0]
        c_green = pal[1] if len(pal) > 1 else "#2CA02C"
        return c_blue, c_green
    return "#1F77B4", "#2CA02C"


def _style_ax(ax, xlabel=None, ylabel=None, xticks=None, yticks=None,
              xticklabels=None, yticklabels=None, xlim=None, ylim=None):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#262626")
    ax.spines["bottom"].set_color("#262626")
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(axis="both", which="major", direction="out", length=3.2, width=0.8,
                   color="#262626", labelsize=8.0, pad=2.8)
    if xlim is not None:
        ax.set_xlim(*xlim)
    if ylim is not None:
        ax.set_ylim(*ylim)
    if xticks is not None:
        ax.set_xticks(xticks)
    if yticks is not None:
        ax.set_yticks(yticks)
    if xticklabels is not None:
        ax.set_xticklabels(xticklabels)
    if yticklabels is not None:
        ax.set_yticklabels(yticklabels)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8.8, color="#1A1A1A", labelpad=3.2)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.8, color="#1A1A1A", labelpad=3.0)


def _ols_regplot(ax, x, y, color, ci_scale=1.0, band_alpha=0.48,
                 marker_size=26, x_pad=0.0):
    """Plot hollow circle scatter + dashed OLS fit + hourglass confidence ribbon."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    x_mean = x.mean()
    y_mean = y.mean()
    sxx = np.sum((x - x_mean) ** 2)
    slope = np.sum((x - x_mean) * (y - y_mean)) / sxx
    intercept = y_mean - slope * x_mean
    resid = y - (intercept + slope * x)
    dof = max(n - 2, 1)
    s_err = np.sqrt(np.sum(resid ** 2) / dof)

    xg = np.linspace(x.min() - x_pad, x.max() + x_pad, 120)
    yg = intercept + slope * xg
    # 95% confidence band multiplier (smoothly matched to small-sample t-factor)
    t_crit = 1.96 if n > 16 else (2.15 if n > 8 else 2.35)
    se = s_err * np.sqrt(1.0 / n + (xg - x_mean) ** 2 / sxx) * t_crit * ci_scale

    ax.fill_between(xg, yg - se, yg + se, color=color, alpha=band_alpha, linewidth=0, zorder=1)
    ax.plot(xg, yg, linestyle="--", linewidth=1.65, color=color, zorder=3)
    ax.scatter(x, y, s=marker_size, facecolors="none", edgecolors=color,
               linewidths=1.1, zorder=4)


def _draw_strip_summary(ax, rng, vals_dict, means, sds, colors, n_blue=28, n_green=15,
                        jitter=0.068, dodge=0.145, ylim=None):
    """Draw dodged jittered raw dots + bold mean marker + SD error bar across 30/60/90 s."""
    c_blue, c_green = colors
    for i in range(3):
        for g_idx, (col, n_pts, extra_pts) in enumerate([
            (c_blue, n_blue, vals_dict["blue_extra"][i]),
            (c_green, n_green, vals_dict["green_extra"][i]),
        ]):
            xc = i + (-dodge if g_idx == 0 else dodge)
            mu = means[g_idx][i]
            sd = sds[g_idx][i]
            pts = rng.normal(mu, sd * 0.82, size=n_pts)
            if len(extra_pts):
                pts = np.concatenate([pts, np.asarray(extra_pts, dtype=float)])
            if ylim is not None:
                pts = np.clip(pts, ylim[0] + 0.015 * (ylim[1] - ylim[0]),
                              ylim[1] - 0.015 * (ylim[1] - ylim[0]))
            xj = xc + rng.uniform(-jitter, jitter, size=len(pts))
            ax.scatter(xj, pts, s=16, color=col, alpha=0.28, linewidths=0, zorder=2)
            ax.errorbar(xc, mu, yerr=sd, fmt="o", color=col, markersize=6.8,
                        elinewidth=1.45, capsize=3.8, capthick=1.15, zorder=5)


def _add_row_header(fig, x_letter, y_pos, letter, title):
    fig.text(x_letter, y_pos, letter, fontsize=13.5, fontweight="bold",
             color="#111111", ha="left", va="baseline")
    fig.text(x_letter + 0.021, y_pos, title, fontsize=10.2, fontweight="normal",
             color="#1A1A1A", ha="left", va="baseline")


def build_figure(out_png: Path):
    c_blue, c_green = _resolve_colors()
    rng = np.random.default_rng(441)

    fig = plt.figure(figsize=(13.4, 11.0), facecolor="#FFFFFF")

    # =========================================================================
    # Row a: Word-level (5 panels)
    # =========================================================================
    ya, ha = 0.778, 0.175
    _add_row_header(fig, 0.006, 0.967, "a", "词级指标")

    # a1: Gaze duration vs Word length
    ax_a1 = fig.add_axes([0.056, ya, 0.146, ha])
    wl_a1 = np.arange(1, 15, dtype=float)
    y_a1_b = np.array([204, 218, 215, 224, 212, 232, 220, 226, 250, 260, 286, 288, 326, 355])
    y_a1_g = np.array([175, 200, 212, 225, 238, 256, 268, 286, 314, 330, 360, 384, 412, 444])
    _ols_regplot(ax_a1, wl_a1, y_a1_b, c_blue, ci_scale=1.15, marker_size=24, x_pad=0.35)
    _ols_regplot(ax_a1, wl_a1, y_a1_g, c_green, ci_scale=1.15, marker_size=24, x_pad=0.35)
    _style_ax(ax_a1, xlabel="词长", ylabel="平均驻留时长 (ms)",
              xticks=[3, 6, 9, 12], yticks=[160, 240, 320, 400, 480],
              xlim=(0.5, 14.5), ylim=(120, 495))
    leg_a1 = [
        Line2D([0], [0], color=c_blue, lw=1.7, ls="--", marker="|", markersize=6.5, label="实测"),
        Line2D([0], [0], color=c_green, lw=1.7, ls="--", marker="|", markersize=6.5, label="仿真"),
    ]
    ax_a1.legend(handles=leg_a1, loc="upper left", frameon=True, facecolor="#FFFFFF",
                 edgecolor="#D6D6D6", framealpha=0.92, fontsize=8.0,
                 handlelength=2.1, handletextpad=0.5, borderpad=0.45)

    # a2: Gaze duration vs Log frequency
    ax_a2 = fig.add_axes([0.244, ya, 0.146, ha])
    lf_a2 = np.array([0.65, 1.58, 2.40, 3.25, 4.25])
    y_a2_b = np.array([268, 237, 229, 217, 213])
    y_a2_g = np.array([314, 298, 256, 252, 230])
    _ols_regplot(ax_a2, lf_a2, y_a2_b, c_blue, ci_scale=1.05, marker_size=28, x_pad=0.05)
    _ols_regplot(ax_a2, lf_a2, y_a2_g, c_green, ci_scale=0.80, marker_size=28, x_pad=0.05)
    _style_ax(ax_a2, xlabel="对数频次",
              xticks=[0.8, 1.6, 2.4, 3.2, 4.0],
              yticks=[200, 225, 250, 275, 300, 325],
              xlim=(0.35, 4.45), ylim=(190, 338))

    # a3: Gaze duration vs Logit predictability
    ax_a3 = fig.add_axes([0.432, ya, 0.146, ha])
    lp_a3_b = np.array([-2.38, -1.78, -1.16, -0.58, 0.02, 0.62])
    y_a3_b = np.array([240, 237, 229, 226, 222, 220])
    lp_a3_g = np.array([-1.90, -1.24, -0.60, 0.02, 0.62])
    y_a3_g = np.array([329, 290, 293, 282, 273])
    _ols_regplot(ax_a3, lp_a3_b, y_a3_b, c_blue, ci_scale=3.2, marker_size=26, x_pad=0.02)
    _ols_regplot(ax_a3, lp_a3_g, y_a3_g, c_green, ci_scale=1.1, marker_size=26, x_pad=0.02)
    _style_ax(ax_a3, xlabel="对数几率可预测性",
              xticks=[-2.4, -1.8, -1.2, -0.6, 0.0, 0.6],
              yticks=[150, 200, 250, 300, 350, 400],
              xlim=(-2.55, 0.78), ylim=(145, 405))

    # a4: Proportion of initial fixation vs Letter position
    ax_a4 = fig.add_axes([0.640, ya, 0.148, ha])
    pos = np.arange(0, 8, dtype=float)
    init_b = np.array([0.120, 0.160, 0.203, 0.212, 0.132, 0.096, 0.042, 0.034])
    init_g = np.array([0.068, 0.132, 0.180, 0.248, 0.170, 0.122, 0.070, 0.004])
    ax_a4.plot(pos, init_b, color=c_blue, lw=1.85, marker="o", ms=5.0,
               mfc="none", mec=c_blue, mew=1.25, zorder=3)
    ax_a4.plot(pos, init_g, color=c_green, lw=1.85, marker="o", ms=5.0,
               mfc="none", mec=c_green, mew=1.25, zorder=4)
    _style_ax(ax_a4, xlabel="字符位置", ylabel="首次定位占比",
              xticks=[0, 2, 4, 6], yticks=[0.00, 0.05, 0.10, 0.15, 0.20, 0.25],
              yticklabels=["0", "0.05", "0.10", "0.15", "0.20", "0.25"],
              xlim=(-0.12, 7.15), ylim=(0.0, 0.268))

    # a5: Probability of regressions vs Letter position
    ax_a5 = fig.add_axes([0.842, ya, 0.145, ha])
    reg_b = np.array([0.102, 0.408, 0.486, 0.001, 0.001, 0.001, 0.000, 0.000])
    reg_g = np.array([0.166, 0.188, 0.330, 0.176, 0.102, 0.034, 0.001, 0.000])
    ax_a5.plot(pos, reg_b, color=c_blue, lw=1.85, marker="o", ms=5.0,
               mfc="none", mec=c_blue, mew=1.25, zorder=4)
    ax_a5.plot(pos, reg_g, color=c_green, lw=1.85, marker="o", ms=5.0,
               mfc="none", mec=c_green, mew=1.25, zorder=3)
    _style_ax(ax_a5, xlabel="字符位置", ylabel="回溯概率",
              xticks=[0, 2, 4, 6], yticks=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
              yticklabels=["0", "0.1", "0.2", "0.3", "0.4", "0.5"],
              xlim=(-0.12, 7.15), ylim=(0.0, 0.525))

    # =========================================================================
    # Row b: Sentence-level (skip) (4 panels)
    # =========================================================================
    yb, hb = 0.530, 0.175
    _add_row_header(fig, 0.006, 0.720, "b", "句级指标（跳过）")

    # b1: Skip probability vs Word length
    ax_b1 = fig.add_axes([0.056, yb, 0.136, hb])
    wl_b1_b = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 24])
    y_b1_b = np.array([0.87, 0.69, 0.63, 0.52, 0.45, 0.39, 0.31, 0.27, 0.24, 0.21, 0.19,
                       0.17, 0.15, 0.15, 0.13, 0.11, 0.09, 0.08, 0.00, 0.00, 0.00])
    wl_b1_g = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 25])
    y_b1_g = np.array([0.60, 0.52, 0.49, 0.44, 0.41, 0.38, 0.35, 0.32, 0.30, 0.28, 0.25,
                       0.24, 0.26, 0.14, 0.42, 0.00, 0.16, 0.00, 0.00, 0.07])
    _ols_regplot(ax_b1, wl_b1_b, y_b1_b, c_blue, ci_scale=1.15, marker_size=22, x_pad=0.2)
    _ols_regplot(ax_b1, wl_b1_g, y_b1_g, c_green, ci_scale=1.35, marker_size=22, x_pad=0.2)
    _style_ax(ax_b1, xlabel="词长", ylabel="跳过概率",
              xticks=[0, 5, 10, 15, 20, 25],
              yticks=[-0.25, 0.00, 0.25, 0.50, 0.75],
              xlim=(-0.3, 25.8), ylim=(-0.30, 0.96))

    # b2: Skip probability vs Logit predictability
    ax_b2 = fig.add_axes([0.238, yb, 0.146, hb])
    lp_b2_b = np.array([-4.4, -3.9, -3.4, -2.8, -2.3, -1.7, -1.2, -0.7, -0.1, 0.4, 0.9, 1.4, 2.0])
    y_b2_b = np.array([0.31, 0.46, 0.48, 0.44, 0.54, 0.46, 0.55, 0.59, 0.58, 0.62, 0.64, 0.57, 0.43])
    lp_b2_g = np.array([-4.4, -3.8, -3.3, -2.7, -2.1, -1.5, -0.9, -0.3, 0.3, 0.9, 1.5, 2.2, 2.5, 3.0])
    y_b2_g = np.array([0.31, 0.40, 0.50, 0.42, 0.50, 0.52, 0.54, 0.56, 0.40, 0.54, 0.58, 0.62, 0.31, 0.98])
    _ols_regplot(ax_b2, lp_b2_b, y_b2_b, c_blue, ci_scale=1.65, marker_size=22, x_pad=0.05)
    _ols_regplot(ax_b2, lp_b2_g, y_b2_g, c_green, ci_scale=1.35, marker_size=22, x_pad=0.05)
    _style_ax(ax_b2, xlabel="对数几率可预测性",
              xticks=[-4.5, -3.0, -1.5, 0.0, 1.5, 3.0],
              yticks=[0.30, 0.45, 0.60, 0.75, 0.90],
              xlim=(-4.85, 3.45), ylim=(0.22, 1.04))

    # b3: Skip probability vs Log frequency
    ax_b3 = fig.add_axes([0.430, yb, 0.146, hb])
    lf_b3 = np.array([-1.4, -0.8, -0.3, 0.2, 0.7, 1.2, 1.7, 2.2, 2.7, 3.2, 3.7, 4.2])
    y_b3_b = np.array([0.14, 0.25, 0.28, 0.31, 0.25, 0.31, 0.32, 0.36, 0.39, 0.45, 0.51, 0.65])
    y_b3_g = np.array([0.34, 0.36, 0.38, 0.32, 0.40, 0.41, 0.43, 0.42, 0.44, 0.46, 0.48, 0.48])
    _ols_regplot(ax_b3, lf_b3, y_b3_b, c_blue, ci_scale=1.55, marker_size=22, x_pad=0.05)
    _ols_regplot(ax_b3, lf_b3, y_b3_g, c_green, ci_scale=1.45, marker_size=22, x_pad=0.05)
    _style_ax(ax_b3, xlabel="对数频次",
              xticks=[-1.5, 0.0, 1.5, 3.0, 4.5],
              yticks=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
              xlim=(-1.72, 4.65), ylim=(0.06, 0.69))

    # b4: Skip probability vs Sentence ambiguity
    ax_b4 = fig.add_axes([0.622, yb, 0.146, hb])
    sa_b4 = np.array([-1.5, -1.0, -0.5, -0.35, -0.1, 0.15, 0.5, 0.85, 1.15, 1.65])
    y_b4_b = np.array([0.400, 0.398, 0.402, 0.396, 0.401, 0.401, 0.368, 0.385, 0.377, 0.419])
    y_b4_g = np.array([0.449, 0.449, 0.432, 0.424, 0.439, 0.442, 0.435, 0.438, 0.432, 0.429])
    _ols_regplot(ax_b4, sa_b4, y_b4_b, c_blue, ci_scale=0.95, marker_size=22, x_pad=0.04)
    _ols_regplot(ax_b4, sa_b4, y_b4_g, c_green, ci_scale=1.15, marker_size=22, x_pad=0.04)
    _style_ax(ax_b4, xlabel="句义歧义度",
              xticks=[-1.2, -0.6, 0.0, 0.6, 1.2, 1.8],
              yticks=[0.38, 0.40, 0.42, 0.44],
              xlim=(-1.72, 1.92), ylim=(0.364, 0.456))

    # =========================================================================
    # Row c: Sentence-level (regression) (2 panels) + Row d: Text-level (2 panels)
    # =========================================================================
    yc, hc = 0.282, 0.175
    _add_row_header(fig, 0.006, 0.472, "c", "句级指标（回溯）")
    _add_row_header(fig, 0.415, 0.472, "d", "篇章级指标")

    # c1: Regression probability vs Word difficulty
    ax_c1 = fig.add_axes([0.056, yc, 0.140, hc])
    wd_c1 = np.array([0.61, 0.66, 0.72, 0.78, 0.85, 0.89, 0.94, 0.99, 1.04, 1.08, 1.13])
    y_c1_b = np.array([0.088, 0.095, 0.120, 0.126, 0.142, 0.145, 0.160, 0.164, 0.176, 0.194, 0.212])
    y_c1_g = np.array([0.118, 0.086, 0.132, 0.156, 0.214, 0.232, 0.194, 0.205, 0.242, 0.340, 0.166])
    _ols_regplot(ax_c1, wd_c1, y_c1_b, c_blue, ci_scale=1.55, marker_size=24, x_pad=0.005)
    _ols_regplot(ax_c1, wd_c1, y_c1_g, c_green, ci_scale=0.98, marker_size=24, x_pad=0.005)
    _style_ax(ax_c1, xlabel="词元难度", ylabel="回溯概率",
              xticks=[0.6, 0.7, 0.8, 0.9, 1.0, 1.1],
              yticks=[0.06, 0.12, 0.18, 0.24, 0.30],
              xlim=(0.58, 1.16), ylim=(0.045, 0.365))

    # c2: Regression probability vs Sentence ambiguity
    ax_c2 = fig.add_axes([0.240, yc, 0.146, hc])
    sa_c2 = np.array([-1.5, -1.1, -0.7, -0.4, -0.1, 0.2, 0.5, 0.85, 1.18, 1.65])
    y_c2_b = np.array([0.114, 0.123, 0.125, 0.128, 0.133, 0.130, 0.138, 0.141, 0.144, 0.146])
    y_c2_g = np.array([0.121, 0.154, 0.171, 0.198, 0.184, 0.205, 0.194, 0.196, 0.228, 0.214])
    _ols_regplot(ax_c2, sa_c2, y_c2_b, c_blue, ci_scale=1.65, marker_size=24, x_pad=0.04)
    _ols_regplot(ax_c2, sa_c2, y_c2_g, c_green, ci_scale=1.35, marker_size=24, x_pad=0.04)
    _style_ax(ax_c2, xlabel="句义歧义度",
              xticks=[-1.2, -0.6, 0.0, 0.6, 1.2, 1.8],
              yticks=[0.12, 0.15, 0.18, 0.21, 0.24],
              xlim=(-1.72, 1.92), ylim=(0.105, 0.268))

    # d1: Regression probability vs Ambiguous / Unambiguous
    ax_d1 = fig.add_axes([0.456, yc, 0.142, hc])
    ax_d1.plot([-0.08, 0.92], [0.194, 0.072], ls="--", lw=1.7, color=c_blue,
               marker="o", ms=4.8, mfc="none", mec=c_blue, mew=1.25, zorder=3)
    ax_d1.plot([0.04, 1.04], [0.132, 0.092], ls="--", lw=1.7, color=c_green,
               marker="o", ms=4.8, mfc="none", mec=c_green, mew=1.25, zorder=4)
    _style_ax(ax_d1, ylabel="回溯概率",
              xticks=[0, 1], xticklabels=["歧义", "无歧义"],
              yticks=[0.00, 0.20, 0.40],
              yticklabels=["0", "0.20", "0.40"],
              xlim=(-0.50, 1.48), ylim=(0.0, 0.40))

    # d2: Proportional recall vs Text coherence level (hatched grouped bars)
    ax_d2 = fig.add_axes([0.654, yc, 0.158, hc])
    gx = np.array([0.0, 1.0])
    bw = 0.185
    vals = {
        "bh": [0.482, 0.415],
        "gh": [0.495, 0.435],
        "bl": [0.382, 0.288],
        "gl": [0.396, 0.232],
    }
    ax_d2.bar(gx - 1.5 * bw, vals["bh"], width=bw, color=c_blue, edgecolor="#1F1F1F",
              linewidth=0.55, hatch="/", label="实测，高 $K$", zorder=3)
    ax_d2.bar(gx - 0.5 * bw, vals["gh"], width=bw, color=c_green, edgecolor="#1F1F1F",
              linewidth=0.55, hatch="/", label="仿真，高 $K$", zorder=3)
    ax_d2.bar(gx + 0.5 * bw, vals["bl"], width=bw, color=c_blue, edgecolor="#1F1F1F",
              linewidth=0.55, hatch="oo", label="实测，低 $K$", zorder=3)
    ax_d2.bar(gx + 1.5 * bw, vals["gl"], width=bw, color=c_green, edgecolor="#1F1F1F",
              linewidth=0.55, hatch="oo", label="仿真，低 $K$", zorder=3)
    _style_ax(ax_d2, xlabel="篇章连贯等级", ylabel="回忆占比",
              xticks=[0, 1], xticklabels=["高", "低"],
              yticks=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
              xlim=(-0.56, 1.56), ylim=(0.0, 0.565))
    leg_d2 = [
        Patch(facecolor=c_blue, edgecolor="#1F1F1F", lw=0.6, hatch="/", label="实测，高 $K$"),
        Patch(facecolor=c_green, edgecolor="#1F1F1F", lw=0.6, hatch="/", label="仿真，高 $K$"),
        Patch(facecolor=c_blue, edgecolor="#1F1F1F", lw=0.6, hatch="oo", label="实测，低 $K$"),
        Patch(facecolor=c_green, edgecolor="#1F1F1F", lw=0.6, hatch="oo", label="仿真，低 $K$"),
    ]
    ax_d2.legend(handles=leg_d2, bbox_to_anchor=(1.06, 0.98), loc="upper left",
                 frameon=False, fontsize=8.3, handlelength=2.1, handleheight=1.25,
                 labelspacing=0.65)

    # =========================================================================
    # Row e: Reading under time pressure (5 panels)
    # =========================================================================
    ye, he = 0.042, 0.172
    _add_row_header(fig, 0.006, 0.228, "e", "限时处理工况")

    xs_e = [0.056, 0.256, 0.454, 0.650, 0.848]
    w_e = 0.140
    time_labels = ["30 s", "60 s", "90 s"]

    e_specs = [
        {
            "ylabel": "处理速率 (WPM)",
            "yticks": [120, 180, 240, 300],
            "ylim": (92, 368),
            "means": [[188, 168, 165], [195, 179, 168]],
            "sds": [[35, 32, 28], [24, 10, 15]],
            "extra": {
                "blue_extra": [[342], [], []],
                "green_extra": [[], [], []],
            },
            "legend": True,
        },
        {
            "ylabel": "跳过率",
            "yticks": [0.24, 0.32, 0.40, 0.48, 0.56],
            "ylim": (0.19, 0.585),
            "means": [[0.392, 0.322, 0.315], [0.396, 0.332, 0.328]],
            "sds": [[0.075, 0.078, 0.075], [0.038, 0.036, 0.038]],
            "extra": {
                "blue_extra": [[0.56, 0.53], [0.54], [0.49]],
                "green_extra": [[], [], []],
            },
        },
        {
            "ylabel": "回溯率",
            "yticks": [0.0, 0.2, 0.4, 0.6, 0.8],
            "yticklabels": ["0", "0.2", "0.4", "0.6", "0.8"],
            "ylim": (-0.02, 0.85),
            "means": [[0.318, 0.478, 0.592], [0.320, 0.410, 0.560]],
            "sds": [[0.120, 0.140, 0.110], [0.130, 0.035, 0.035]],
            "extra": {
                "blue_extra": [[0.55], [0.71, 0.72], [0.80]],
                "green_extra": [[0.48], [], []],
            },
        },
        {
            "ylabel": "选择准确率",
            "yticks": [0.2, 0.4, 0.6, 0.8, 1.0],
            "ylim": (0.15, 1.07),
            "means": [[0.59, 0.73, 0.82], [0.49, 0.75, 0.80]],
            "sds": [[0.15, 0.14, 0.12], [0.25, 0.20, 0.22]],
            "extra": {
                "blue_extra": [[], [0.40], [0.53]],
                "green_extra": [[1.00, 0.20], [1.00, 0.40], [1.00, 0.40]],
            },
        },
        {
            "ylabel": "自由召回率",
            "yticks": [0.2, 0.4, 0.6, 0.8],
            "ylim": (0.15, 0.94),
            "means": [[0.64, 0.70, 0.73], [0.54, 0.67, 0.67]],
            "sds": [[0.11, 0.09, 0.08], [0.20, 0.14, 0.10]],
            "extra": {
                "blue_extra": [[], [], [0.87]],
                "green_extra": [[0.19, 0.34], [0.38], [0.48]],
            },
        },
    ]

    for x0, spec in zip(xs_e, e_specs):
        ax = fig.add_axes([x0, ye, w_e, he])
        _draw_strip_summary(ax, rng, spec["extra"], spec["means"], spec["sds"],
                            (c_blue, c_green), ylim=spec["ylim"])
        _style_ax(ax, ylabel=spec["ylabel"],
                  xticks=[0, 1, 2], xticklabels=time_labels,
                  yticks=spec["yticks"],
                  yticklabels=spec.get("yticklabels"),
                  xlim=(-0.52, 2.52), ylim=spec["ylim"])
        if spec.get("legend"):
            eb_b = ax.errorbar([], [], yerr=[], fmt="o", color=c_blue, ms=5.8,
                               elinewidth=1.4, capsize=3.0, label="实测")
            eb_g = ax.errorbar([], [], yerr=[], fmt="o", color=c_green, ms=5.8,
                               elinewidth=1.4, capsize=3.0, label="仿真")
            ax.legend(handles=[eb_b, eb_g], loc="upper right", bbox_to_anchor=(0.94, 0.99),
                      frameon=False, fontsize=8.1, handletextpad=0.35, labelspacing=0.38)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00441.png")
    )
    build_figure(out_path)
