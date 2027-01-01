# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde, wilcoxon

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


def _resolve_colors():
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        c_base = pal[0] if len(pal) > 0 else "#EF7318"
        c_evolved = pal[1] if len(pal) > 1 else "#C10808"
        c_sig = c_evolved
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_base = cmap(0.25)
        c_evolved = cmap(0.80)
        c_sig = cmap(0.85)
    else:
        c_base = "#EF7318"
        c_evolved = "#C10808"
        c_sig = "#E60000"
    return c_base, c_evolved, c_sig


def _build_paired_data():
    # 44 paired observations matching the visual distribution, quartiles, medians,
    # and crossing trajectories of the reference figure.
    pairs = [
        (18.44, 18.62),
        (17.50, 15.16),
        (17.24, 16.86),
        (17.16, 13.78),
        (16.52, 15.32),
        (15.80, 15.48),
        (15.58, 16.78),
        (15.12, 14.18),
        (14.62, 12.18),
        (13.48, 16.36),
        (13.36, 15.02),
        (12.64, 15.92),
        (12.50, 14.56),
        (12.38, 16.88),
        (12.22, 14.86),
        (12.12, 13.42),
        (12.06, 22.20),
        (11.98, 14.32),
        (11.74, 18.48),
        (11.70, 16.06),
        (11.68, 13.94),
        (11.64, 15.72),
        (11.62, 14.70),
        (11.58, 12.48),
        (11.56, 11.66),
        (11.52, 18.02),
        (11.48, 13.14),
        (11.44, 12.68),
        (11.42, 14.08),
        (11.38, 15.42),
        (11.36, 13.62),
        (11.32, 16.44),
        (11.28, 12.24),
        (11.24, 14.42),
        (11.16, 13.86),
        (11.02, 11.02),
        (10.88, 14.24),
        (10.72, 13.52),
        (10.66, 15.82),
        (10.04, 18.26),
        (10.00, 14.62),
        (9.96, 8.26),
        (9.92, 12.36),
        (9.84, 13.28),
    ]
    arr = np.asarray(pairs, dtype=float)
    # Append one high-end evolved trajectory to reflect the 20.28 peak
    extra = np.array([[11.66, 20.28]], dtype=float)
    arr = np.vstack([arr, extra])
    return arr[:, 0], arr[:, 1]


def _draw_prism_violin(ax, x_pos, vals, facecolor, max_half_width=0.41, bw_method=0.22):
    vals = np.asarray(vals, dtype=float)
    v_min = float(np.min(vals))
    v_max = float(np.max(vals))
    y_grid = np.linspace(v_min, v_max, 500)

    kde = gaussian_kde(vals, bw_method=bw_method)
    dens = kde(y_grid)
    dens_max = float(np.max(dens))
    hw = (dens / dens_max) * max_half_width

    # Close flat top/bottom caps to replicate Prism-style clipped violin contour
    poly_x = np.concatenate(([x_pos - hw[0]], x_pos + hw, [x_pos - hw[-1]], x_pos - hw[::-1]))
    poly_y = np.concatenate(([v_min], y_grid, [v_max], y_grid[::-1]))

    ax.fill(poly_x, poly_y, facecolor=facecolor, edgecolor="none", zorder=2)
    ax.plot(poly_x, poly_y, color="#000000", linewidth=1.35, solid_joinstyle="round", zorder=3)

    # Interpolate half-width at Q1, median, Q3 so lines terminate exactly on the contour
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    for q_val, ls, lw in ((q1, (0, (3.2, 2.2)), 1.35), (med, "-", 1.55), (q3, (0, (3.2, 2.2)), 1.35)):
        w_q = float(np.interp(q_val, y_grid, hw))
        ax.plot([x_pos - w_q, x_pos + w_q], [q_val, q_val], color="#000000", linestyle=ls, linewidth=lw, zorder=4)


def _draw_sig_bracket(ax, x0, x1, y_top, h_left, h_right, label, color):
    ax.plot(
        [x0, x0, x1, x1],
        [y_top - h_left, y_top, y_top, y_top - h_right],
        color="#000000",
        linewidth=1.1,
        solid_capstyle="butt",
        zorder=5,
    )
    ax.text(
        0.5 * (x0 + x1),
        y_top + 0.16,
        label,
        ha="center",
        va="bottom",
        fontsize=12.5,
        color=color,
        zorder=6,
    )


def main():
    c_base, c_evolved, c_sig = _resolve_colors()
    y_base, y_evolved = _build_paired_data()

    stat_res = wilcoxon(y_base, y_evolved)
    p_val = float(stat_res.pvalue)
    p_label = "<0.0001" if p_val < 1e-4 else f"p={p_val:.4f}"

    # Match source aspect ratio 749 / 839 = 0.8927
    fig = plt.figure(figsize=(6.24, 6.99), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas anchor to prevent tight-crop aspect ratio drift
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    # Panel positions tuned to mirror source proportions and inter-panel gap
    ax_left = fig.add_axes([0.21, 0.11, 0.365, 0.72])
    ax_right = fig.add_axes([0.59, 0.11, 0.365, 0.72], sharey=ax_left)

    # Left panel: violin distributions
    _draw_prism_violin(ax_left, 0.0, y_base, facecolor=c_base, max_half_width=0.41, bw_method=0.20)
    _draw_prism_violin(ax_left, 1.0, y_evolved, facecolor=c_evolved, max_half_width=0.40, bw_method=0.22)
    _draw_sig_bracket(ax_left, 0.0, 1.0, y_top=22.72, h_left=3.35, h_right=0.24, label=p_label, color=c_sig)

    # Right panel: paired dot-line trajectories
    for xb, xe in zip(y_base, y_evolved):
        ax_right.plot([0.0, 1.0], [xb, xe], color="#000000", linewidth=0.85, zorder=2)

    ax_right.scatter(
        np.zeros_like(y_base),
        y_base,
        s=36,
        color=c_base,
        edgecolor=c_base,
        linewidths=0.4,
        zorder=4,
    )
    ax_right.scatter(
        np.ones_like(y_evolved),
        y_evolved,
        s=36,
        color=c_evolved,
        edgecolor=c_evolved,
        linewidths=0.4,
        zorder=4,
    )
    _draw_sig_bracket(ax_right, 0.0, 1.0, y_top=22.72, h_left=3.35, h_right=0.24, label=p_label, color=c_sig)

    y_ticks = np.arange(8, 25, 2)
    for ax in (ax_left, ax_right):
        ax.set_xlim(-0.63, 1.63)
        ax.set_ylim(7.0, 24.0)
        ax.set_xticks([0.0, 1.0])
        ax.set_xticklabels(["基态", "演进态"], fontsize=13.5, fontweight="normal")
        ax.tick_params(axis="x", direction="out", length=4.5, width=1.0, pad=6, top=False)
        ax.get_xticklabels()[0].set_color(c_base)
        ax.get_xticklabels()[1].set_color(c_evolved)

        for spine in ax.spines.values():
            spine.set_color("#000000")
            spine.set_linewidth(0.95)

    ax_left.set_yticks(y_ticks)
    ax_left.set_yticklabels([str(int(t)) for t in y_ticks], fontsize=13.0, color="#000000")
    ax_left.tick_params(axis="y", direction="out", length=4.5, width=1.0, pad=5, right=False)
    ax_left.set_ylabel("综合特征评分", fontsize=14.0, color=c_evolved, labelpad=8)

    ax_right.tick_params(axis="y", left=False, right=False, labelleft=False)

    # Panel letter and two-line centered title
    fig.text(
        0.045,
        0.945,
        "G",
        fontsize=28,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )
    fig.text(
        0.582,
        0.922,
        "配对基态与演进态系统样本\n基准数据集综合评分对比",
        fontsize=14.0,
        fontweight="bold",
        color="#000000",
        ha="center",
        va="top",
        linespacing=1.22,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
