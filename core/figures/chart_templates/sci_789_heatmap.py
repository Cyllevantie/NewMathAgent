# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter1d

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


def _build_colors():
    """Return colormap and accent colors, honoring NMA recolor environment variables."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    default_stops = [
        (0.00, "#332BE8"),
        (0.16, "#2260F0"),
        (0.32, "#259BD8"),
        (0.49, "#4BC495"),
        (0.59, "#5AC684"),
        (0.72, "#A8CE44"),
        (0.84, "#ECC122"),
        (1.00, "#FAF614"),
    ]
    default_cmap = LinearSegmentedColormap.from_list("ref_parula", default_stops, N=256)
    accents = {
        "orange": "#EE8A00",
        "brown": "#A04A14",
        "coral": "#EA624B",
    }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        if env_pal or env_custom:
            pal = list(get_palette("auto"))
            if len(pal) >= 3:
                accents = {"orange": pal[0], "brown": pal[1], "coral": pal[2]}
        else:
            accents = {
                "orange": matplotlib.colors.to_hex(cmap(0.78)),
                "brown": matplotlib.colors.to_hex(cmap(0.22)),
                "coral": matplotlib.colors.to_hex(cmap(0.62)),
            }
        return cmap, accents

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("theme_cmap", pal, N=256)
            accents = {
                "orange": pal[0],
                "brown": pal[min(1, len(pal) - 1)],
                "coral": pal[min(2, len(pal) - 1)],
            }
            return cmap, accents

    return default_cmap, accents


def _generate_data():
    """Synthesize trial-aligned dual-heatmap signals sorted by reaction time."""
    rng = np.random.default_rng(2026)
    n_trials = 72
    n_left = 12   # -0.6 s to 0.0 s (0.05 s/bin)
    n_right = 30  # -1.5 s to 0.0 s (0.05 s/bin)

    # Monotonically increasing reaction time (row 0 = shortest, row N-1 = longest)
    anchors_y = np.array([0.0, 0.04, 0.10, 0.22, 0.36, 0.52, 0.68, 0.82, 0.93, 1.0])
    anchors_rt = np.array([0.09, 0.27, 0.38, 0.48, 0.57, 0.66, 0.75, 0.83, 0.90, 0.98])
    yf = np.linspace(0.0, 1.0, n_trials)
    rt_base = np.interp(yf, anchors_y, anchors_rt)
    rt_jitter = rng.normal(0.0, 0.016, size=n_trials)
    rt = np.sort(np.clip(rt_base + rt_jitter, 0.08, 0.99))

    # Row-level baseline offset creates subtle horizontal trial banding
    row_offset = rng.normal(-0.18, 0.48, size=n_trials)

    # Left heatmap (foreperiod: -0.6 to 0 s)
    left_raw = rng.normal(0.0, 1.02, size=(n_trials, n_left))
    left_smooth = gaussian_filter1d(rng.normal(0.0, 1.02, size=(n_trials, n_left)), sigma=0.72, axis=1)
    left_data = 1.12 * (row_offset[:, None] + 0.68 * left_raw + 0.58 * left_smooth)
    # A few crisp high/low bands mirroring trial variability
    bright_rows = rng.choice(n_trials, size=9, replace=False)
    left_data[bright_rows, :] += rng.uniform(0.6, 1.1, size=(len(bright_rows), 1))
    left_data = np.clip(left_data, -2.1, 2.1)

    # Right heatmap (aligned to first response: -1.5 to 0 s)
    t_right = np.linspace(-1.5 + 0.025, -0.025, n_right)
    right_raw = rng.normal(0.0, 1.00, size=(n_trials, n_right))
    right_smooth = gaussian_filter1d(rng.normal(0.0, 1.00, size=(n_trials, n_right)), sigma=0.75, axis=1)
    right_base = 1.10 * (0.72 * row_offset[:, None] - 0.28 + 0.66 * right_raw + 0.56 * right_smooth)

    # Strong pre-response elevation ramping into saturation near t = 0
    ramp_mat = np.zeros((n_trials, n_right))
    for i in range(n_trials):
        # Upper (longer RT) rows begin rising slightly earlier; all rows saturate near 0
        onset = -0.34 - 0.24 * (rt[i] - 0.1) + rng.normal(0.0, 0.06)
        width = rng.uniform(0.13, 0.22)
        ramp = 3.35 / (1.0 + np.exp(-(t_right - onset) / width))
        # Modest elevation right after stimulus onset for longer-RT trials
        post_stim = np.where(t_right > -rt[i], 0.42 * (t_right + rt[i]) / max(rt[i], 0.15), 0.0)
        ramp_mat[i, :] = ramp + post_stim

    # Occasional muted/non-responsive outlier rows (blue-teal streaks inside yellow zone)
    dip_rows = [22, 41, 56, 57, 63, 64, 69]
    for r in dip_rows:
        ramp_mat[r, :] *= rng.uniform(0.10, 0.34)
        right_base[r, :] -= rng.uniform(0.4, 0.8)

    # Extra crisp saturation right next to t = 0 for typical trials
    right_data = right_base + ramp_mat
    near_zero = t_right > -0.27
    for i in range(n_trials):
        if i not in dip_rows:
            right_data[i, near_zero] += 0.80
    right_data = np.clip(right_data, -2.1, 2.1)

    return rt, left_data, right_data, n_trials


def main():
    cmap, accents = _build_colors()
    rt, left_data, right_data, n_trials = _generate_data()

    # Exact reference aspect ratio: 1159 / 714 = 1.6232
    fig = plt.figure(figsize=(8.116, 5.0), dpi=240, facecolor="#FFFFFF")

    # Panel positions in figure fractions (matched 1:1 to reference)
    y_bot, y_h = 0.190, 0.635
    ax_left = fig.add_axes([0.148, y_bot, 0.143, y_h])
    ax_mid = fig.add_axes([0.303, y_bot, 0.214, y_h])
    ax_right = fig.add_axes([0.526, y_bot, 0.342, y_h])
    cax = fig.add_axes([0.896, y_bot + 0.195, 0.017, 0.275])

    # Shared y ticks (6 equal intervals, matching 5 interior ticks + top/bottom)
    yticks = np.linspace(0.0, float(n_trials), 7)

    # ---------------- Left Heatmap: foreperiod aligned to trigger ----------------
    ax_left.imshow(
        left_data,
        origin="lower",
        aspect="auto",
        extent=[-0.6, 0.0, 0.0, float(n_trials)],
        cmap=cmap,
        vmin=-2.0,
        vmax=2.0,
        interpolation="nearest",
    )
    ax_left.axvline(0.0, color=accents["orange"], linewidth=3.4, solid_capstyle="butt", zorder=4, clip_on=False)

    ax_left.set_xlim(-0.6, 0.0)
    ax_left.set_ylim(0.0, float(n_trials))
    ax_left.set_xticks([-0.6, 0.0])
    ax_left.set_xticklabels(["-0.6", "0"], fontsize=17, color="#111111")
    ax_left.set_yticks(yticks)
    ax_left.set_yticklabels([])
    ax_left.tick_params(axis="x", which="major", direction="out", length=6, width=2.2, pad=7, color="#111111")
    ax_left.tick_params(axis="y", which="major", direction="out", length=4.5, width=2.2, color="#111111")
    ax_left.spines["top"].set_visible(False)
    ax_left.spines["right"].set_visible(False)
    ax_left.spines["left"].set_linewidth(2.0)
    ax_left.spines["left"].set_color("#111111")
    ax_left.spines["bottom"].set_linewidth(2.0)
    ax_left.spines["bottom"].set_color("#111111")

    ax_left.set_xlabel("距触发时间 (s)", fontsize=20, labelpad=10, color="#111111")

    # Foreperiod title + thick left-pointing arrow above left heatmap
    ax_left.text(
        0.50, 1.120, "前置时段",
        transform=ax_left.transAxes,
        ha="center", va="bottom",
        fontsize=20, color="#111111",
    )
    arrow = FancyArrowPatch(
        (0.99, 1.062), (0.02, 1.062),
        transform=ax_left.transAxes,
        arrowstyle="-|>,head_length=8.5,head_width=4.6",
        linewidth=3.2,
        color="#111111",
        clip_on=False,
    )
    ax_left.add_patch(arrow)

    # Vertical two-color y-axis label ("虚警" coral + "试次" black), tightly aligned
    fig.text(
        0.104, y_bot + 0.37 * y_h, "虚警",
        rotation=90, ha="center", va="center",
        fontsize=22, color=accents["coral"],
    )
    fig.text(
        0.104, y_bot + 0.59 * y_h, "试次",
        rotation=90, ha="center", va="center",
        fontsize=22, color="#111111",
    )

    # ---------------- Middle Panel: sorted reaction time profile ----------------
    y_rows = np.linspace(0.5, n_trials - 0.5, n_trials)
    ax_mid.plot(rt, y_rows, color=accents["brown"], linewidth=3.2, solid_capstyle="round", solid_joinstyle="round")
    ax_mid.set_xlim(0.0, 1.05)
    ax_mid.set_ylim(0.0, float(n_trials))
    ax_mid.axis("off")

    # Two-line brown label tucked cleanly into upper-left space next to RT curve
    ax_mid.text(
        0.37, 0.905, "反应",
        transform=ax_mid.transAxes,
        ha="center", va="bottom",
        fontsize=19, color=accents["brown"],
    )
    ax_mid.text(
        0.37, 0.810, "时间",
        transform=ax_mid.transAxes,
        ha="center", va="bottom",
        fontsize=19, color=accents["brown"],
    )
    ax_mid.plot(
        [0.14], [0.848],
        marker="<", markersize=6.5, color=accents["brown"],
        transform=ax_mid.transAxes, clip_on=False, linestyle="None",
    )
    ax_mid.plot(
        [0.60], [0.848],
        marker=">", markersize=6.5, color=accents["brown"],
        transform=ax_mid.transAxes, clip_on=False, linestyle="None",
    )

    # ---------------- Right Heatmap: aligned to first response ----------------
    im_r = ax_right.imshow(
        right_data,
        origin="lower",
        aspect="auto",
        extent=[-1.5, 0.0, 0.0, float(n_trials)],
        cmap=cmap,
        vmin=-2.0,
        vmax=2.0,
        interpolation="nearest",
    )
    # Jagged orange trigger-onset curve at x = -RT
    ax_right.plot(-rt, y_rows, color=accents["orange"], linewidth=3.0, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    # Vertical brown line at x = 0 (first response)
    ax_right.axvline(0.0, color=accents["brown"], linewidth=3.6, solid_capstyle="butt", zorder=5, clip_on=False)

    ax_right.set_xlim(-1.5, 0.0)
    ax_right.set_ylim(0.0, float(n_trials))
    ax_right.set_xticks([-1.5, -1.0, -0.5, 0.0])
    ax_right.set_xticklabels(["", "-1", "", "0"], fontsize=17, color="#111111")
    ax_right.set_yticks(yticks)
    ax_right.set_yticklabels([])
    ax_right.tick_params(axis="x", which="major", direction="out", length=6, width=2.2, pad=7, color="#111111")
    ax_right.tick_params(axis="y", which="major", direction="out", length=4.5, width=2.2, color="#111111")
    ax_right.spines["top"].set_visible(False)
    ax_right.spines["right"].set_visible(False)
    ax_right.spines["left"].set_linewidth(2.0)
    ax_right.spines["left"].set_color("#111111")
    ax_right.spines["bottom"].set_linewidth(2.0)
    ax_right.spines["bottom"].set_color("#111111")

    ax_right.set_xlabel("距首次响应时间 (s)", fontsize=20, labelpad=10, color="#111111")

    # Top markers and labels on right heatmap
    onset_x = float(-rt[-1])
    ax_right.plot(
        [onset_x], [n_trials * 1.036],
        marker="v", markersize=8.5, color=accents["orange"],
        clip_on=False, linestyle="None", zorder=6,
    )
    ax_right.text(
        onset_x, n_trials * 1.080, "触发起始",
        ha="center", va="bottom",
        fontsize=20, color="#111111",
    )

    ax_right.plot(
        [0.0], [n_trials * 1.036],
        marker="v", markersize=8.5, color=accents["brown"],
        clip_on=False, linestyle="None", zorder=6,
    )
    ax_right.text(
        0.0, n_trials * 1.080, "首次响应",
        ha="center", va="bottom",
        fontsize=20, color="#111111",
    )

    # ---------------- Colorbar ----------------
    cb = fig.colorbar(im_r, cax=cax, orientation="vertical")
    cb.set_ticks([-2.0, 0.0, 2.0])
    cb.set_ticklabels(["-2", "0", "2"])
    cb.ax.tick_params(length=0, pad=5, labelsize=17, colors="#111111")
    cb.outline.set_linewidth(0.9)
    cb.outline.set_edgecolor("#444444")

    # Two-line unit label cleanly spaced to the right of the brown line
    cax.text(
        1.15, -0.10, "dS/S",
        transform=cax.transAxes,
        ha="center", va="top",
        fontsize=15.5, color="#111111",
    )
    cax.text(
        1.15, -0.29, "(Z)",
        transform=cax.transAxes,
        ha="center", va="top",
        fontsize=15.5, color="#111111",
    )

    # Invisible corner anchors lock tight-bbox aspect ratio to exact 1.6232
    for cx, cy in ((0.0, 0.0), (0.999, 0.999)):
        fig.patches.append(
            Rectangle((cx, cy), 0.001, 0.001, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="none")
        )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
