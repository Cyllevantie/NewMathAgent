# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _lighten(hex_color, factor=0.78):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(rgb + (1.0 - rgb) * factor)


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        col_low = mcolors.to_hex(cm(0.18))
        col_high = mcolors.to_hex(cm(0.84))
        v3 = [mcolors.to_hex(cm(v)) for v in (0.18, 0.52, 0.82)]
        v7 = [mcolors.to_hex(cm(v)) for v in np.linspace(0.12, 0.88, 7)]
        v2 = [mcolors.to_hex(cm(0.2)), mcolors.to_hex(cm(0.8))]
        median_c = col_high
    elif has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:6]
        col_low = pal[0]
        col_high = pal[1]
        v3 = [pal[0], pal[2 % len(pal)], pal[3 % len(pal)]]
        v7 = [pal[i % len(pal)] for i in range(7)]
        v2 = [pal[0], pal[3 % len(pal)]]
        median_c = col_high
    else:
        col_low = "#2C73B1"
        col_high = "#D12C2F"
        v3 = ["#6BC2B9", "#FCE17B", "#8D7F77"]
        v7 = ["#6BC2B9", "#FCE17B", "#E6B072", "#D89A63", "#C58961", "#A88677", "#8B7E77"]
        v2 = ["#6BC2B9", "#8B7E77"]
        median_c = "#E32626"

    return {
        "low": col_low,
        "high": col_high,
        "low_bg": _lighten(col_low, 0.78),
        "high_bg": _lighten(col_high, 0.78),
        "v3": v3,
        "v7": v7,
        "v2": v2,
        "median": median_c,
    }


def _draw_violin(ax, x_pos, data, color, width=0.38, edge="#222222", lw=0.9,
                 median_color="#E32626", median_val=None, clip_min=0.0, clip_max=None,
                 bw_adjust=0.9, alpha=1.0, show_median=True, fill=True, z_order=2):
    arr = np.asarray(data, dtype=float)
    if clip_max is None:
        ymax = float(np.max(arr))
    else:
        ymax = float(clip_max)
    ymin = float(clip_min)
    ys = np.linspace(ymin, ymax, 260)
    kde = gaussian_kde(arr)
    kde.set_bandwidth(kde.factor * bw_adjust)
    dens = kde(ys)
    dmax = dens.max()
    if dmax > 0:
        dens = dens / dmax * width
    # Close neatly at ymin and ymax
    xs_left = x_pos - dens
    xs_right = x_pos + dens
    if fill:
        ax.fill_betweenx(ys, xs_left, xs_right, facecolor=color, edgecolor=edge,
                         linewidth=lw, alpha=alpha, zorder=z_order)
    else:
        ax.plot(xs_left, ys, color=edge, linewidth=lw, zorder=z_order)
        ax.plot(xs_right, ys, color=edge, linewidth=lw, zorder=z_order)
        ax.plot([xs_left[0], xs_right[0]], [ys[0], ys[0]], color=edge, linewidth=lw, zorder=z_order)
    if show_median:
        med = float(np.median(arr)) if median_val is None else float(median_val)
        d_med = kde(np.array([med]))[0]
        half_w = (d_med / dmax * width) if dmax > 0 else width * 0.5
        half_w = max(half_w, width * 0.22)
        ax.plot([x_pos - half_w, x_pos + half_w], [med, med],
                color=median_color, linewidth=1.65, solid_capstyle="butt", zorder=z_order + 2)


def _add_bracket(ax, x1, x2, y, h, text, fontsize=7.6, lw=0.75, pad=0.025):
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#222222", linewidth=lw, clip_on=False)
    ax.text((x1 + x2) / 2.0, y + h + pad, text, ha="center", va="bottom",
            fontsize=fontsize, color="#111111")


def _sample_mixture(rng, n_zero, n_pos, zero_sd, log_mu, log_sigma, cap, extra_tail=None):
    zeros = np.clip(rng.normal(0.0, zero_sd, size=n_zero), 0.0, cap)
    pos = np.clip(rng.lognormal(log_mu, log_sigma, size=n_pos), 0.0, cap)
    parts = [zeros, pos]
    if extra_tail is not None:
        parts.append(np.asarray(extra_tail, dtype=float))
    return np.concatenate(parts)


def _build_stacked_block(ax, groups, colors, show_ylabel=True):
    low_c = colors["low"]
    high_c = colors["high"]

    x_cursor = 0.0
    bar_w = 0.86
    bar_gap = 0.14
    group_gap = 0.62

    xticks = []
    xlabels = []

    for g_idx, g in enumerate(groups):
        g_title = g["title"]
        p_str = g["p"]
        chi_str = g["chi2"]
        items = g["items"]

        g_start = x_cursor
        for label, n_low, n_high in items:
            tot = n_low + n_high
            pct_high = 100.0 * n_high / tot if tot > 0 else 0.0
            pct_low = 100.0 - pct_high

            ax.bar(x_cursor, pct_high, width=bar_w, bottom=0.0,
                   color=high_c, edgecolor="none", zorder=2)
            ax.bar(x_cursor, pct_low, width=bar_w, bottom=pct_high,
                   color=low_c, edgecolor="none", zorder=2)

            # High count box
            if pct_high >= 13.0:
                y_hi_txt = pct_high * 0.5
            else:
                y_hi_txt = max(pct_high * 0.5, 6.2)
            # Low count box
            y_lo_txt = min(pct_high + pct_low * 0.5, 89.0) if pct_low >= 16.0 else pct_high + pct_low * 0.5
            if pct_high <= 1.0:
                y_lo_txt = 89.0
            else:
                y_lo_txt = 89.0
            y_hi_txt = 11.0

            bbox_kw = dict(boxstyle="square,pad=0.17", facecolor="#FFFFFF",
                           edgecolor="#333333", linewidth=0.58)
            ax.text(x_cursor, y_lo_txt, f"{n_low}", ha="center", va="center",
                    fontsize=6.5, color="#111111", bbox=bbox_kw, zorder=5)
            ax.text(x_cursor, y_hi_txt, f"{n_high}", ha="center", va="center",
                    fontsize=6.5, color="#111111", bbox=bbox_kw, zorder=5)

            xticks.append(x_cursor)
            xlabels.append(label)
            x_cursor += bar_w + bar_gap

        g_end = x_cursor - bar_gap
        g_mid = 0.5 * (g_start + g_end)

        # Group label and stats above axis
        ax.text(g_mid, 121.0, g_title, ha="center", va="bottom",
                fontsize=9.2, color="#111111", clip_on=False)
        ax.text(g_start - bar_w * 0.35, 102.5, f"{p_str}\n{chi_str}",
                ha="left", va="bottom", fontsize=6.6, color="#222222",
                linespacing=1.18, clip_on=False)

        x_cursor += group_gap

    total_xmax = x_cursor - group_gap - bar_gap
    ax.set_xlim(-0.62, total_xmax + 0.18)
    ax.set_ylim(0, 102)
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, rotation=50, ha="right", rotation_mode="anchor", fontsize=7.0)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=7.6)
    if show_ylabel:
        ax.set_ylabel("样本占比 (%)", fontsize=9.0, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="both", length=3.0, width=0.8, pad=2.5)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202604)
    colors = _resolve_colors()
    c_v3 = colors["v3"]
    c_v7 = colors["v7"]
    c_v2 = colors["v2"]
    c_med = colors["median"]

    fig = plt.figure(figsize=(10.6, 14.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock aspect ratio closely with tight bbox
    fig.text(0.002, 0.998, " ", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.002, " ", fontsize=1, color="#FFFFFF", alpha=0.01)

    # ---------- ROW A: Three cohort violins ----------
    a_specs = [
        {
            "rect": [0.115, 0.808, 0.215, 0.145],
            "title": "队列 A",
            "ylabel": "指标 M 相对值 ($\\sqrt[3]{\\,}$)",
            "ylim": (0.0, 1.98),
            "yticks": [0.0, 0.5, 1.0, 1.5],
            "data": [
                _sample_mixture(rng, 100, 18, 0.018, -1.65, 0.55, 0.65, [0.38, 0.45]),
                _sample_mixture(rng, 90, 8, 0.014, -2.10, 0.40, 0.24, [0.16, 0.21]),
                _sample_mixture(rng, 32, 68, 0.030, -1.52, 0.78, 1.38, [0.78, 0.96, 1.12, 1.24, 1.35]),
            ],
            "medians": [0.02, 0.02, 0.15],
            "caps": [0.55, 0.24, 1.38],
            "bws": [0.90, 1.0, 0.68],
            "brackets": [
                (0.0, 0.97, 1.48, 0.055, "0.232"),
                (1.03, 2.0, 1.48, 0.055, "0.029"),
                (0.0, 2.0, 1.66, 0.055, "0.031"),
            ],
        },
        {
            "rect": [0.405, 0.808, 0.215, 0.145],
            "title": "队列 B",
            "ylabel": None,
            "ylim": (0.0, 1.35),
            "yticks": [0.00, 0.25, 0.50, 0.75, 1.00, 1.25],
            "data": [
                _sample_mixture(rng, 95, 18, 0.012, -1.95, 0.45, 0.30, [0.22, 0.28]),
                _sample_mixture(rng, 78, 18, 0.014, -1.95, 0.52, 0.42, [0.29, 0.37]),
                _sample_mixture(rng, 20, 75, 0.025, -1.78, 0.68, 0.92, [0.56, 0.72, 0.88]),
            ],
            "medians": [0.02, 0.02, 0.14],
            "caps": [0.30, 0.40, 0.92],
            "bws": [0.95, 0.95, 0.72],
            "brackets": [
                (0.0, 0.97, 1.01, 0.04, "0.808"),
                (1.03, 2.0, 1.01, 0.04, "0.004"),
                (0.0, 2.0, 1.13, 0.04, "0.003"),
            ],
        },
        {
            "rect": [0.695, 0.808, 0.215, 0.145],
            "title": "队列 C",
            "ylabel": None,
            "ylim": (0.0, 1.08),
            "yticks": [0.00, 0.25, 0.50, 0.75, 1.00],
            "data": [
                _sample_mixture(rng, 105, 8, 0.009, -2.45, 0.35, 0.17, [0.14]),
                _sample_mixture(rng, 88, 18, 0.014, -2.05, 0.48, 0.33, [0.22, 0.31]),
                _sample_mixture(rng, 60, 42, 0.018, -2.05, 0.70, 0.73, [0.46, 0.58, 0.71]),
            ],
            "medians": [0.01, 0.015, 0.032],
            "caps": [0.17, 0.33, 0.73],
            "bws": [1.0, 0.95, 0.75],
            "brackets": [
                (0.0, 0.97, 0.80, 0.032, "0.995"),
                (1.03, 2.0, 0.80, 0.032, "0.995"),
                (0.0, 2.0, 0.90, 0.032, "0.995"),
            ],
        },
    ]

    fig.text(0.012, 0.972, "A", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")

    for spec in a_specs:
        ax = fig.add_axes(spec["rect"])
        for i in range(3):
            _draw_violin(ax, float(i), spec["data"][i], c_v3[i], width=0.40,
                         median_color=c_med, median_val=spec["medians"][i],
                         clip_min=0.0, clip_max=spec["caps"][i], bw_adjust=spec["bws"][i])
        for x1, x2, y, h, txt in spec["brackets"]:
            _add_bracket(ax, x1, x2, y, h, txt, fontsize=8.0, lw=0.75, pad=0.018 * spec["ylim"][1] / 1.4)
        ax.set_title(spec["title"], fontsize=11.0, fontweight="bold", pad=9)
        ax.set_xlim(-0.55, 2.55)
        ax.set_ylim(*spec["ylim"])
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(["对照", "过渡", "目标"], fontsize=9.0)
        ax.set_yticks(spec["yticks"])
        ax.tick_params(axis="y", labelsize=8.4, length=3.2, width=0.8)
        ax.tick_params(axis="x", length=3.2, width=0.8, pad=3)
        if spec["ylabel"]:
            ax.set_ylabel(spec["ylabel"], fontsize=9.6, labelpad=4)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)

    # ---------- ROW B: Multi-stage cohort ----------
    fig.text(0.012, 0.728, "B", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")
    ax_b = fig.add_axes([0.115, 0.562, 0.365, 0.145])
    b_data = [
        np.clip(np.concatenate([rng.normal(0.025, 0.016, 85), rng.normal(0.055, 0.025, 22), [0.11, 0.135]]), 0.0, 0.14),
        np.clip(np.concatenate([rng.normal(0.026, 0.015, 78), rng.normal(0.052, 0.022, 24), [0.10, 0.115]]), 0.0, 0.12),
        np.clip(np.concatenate([rng.normal(0.035, 0.018, 70), rng.normal(0.068, 0.026, 20), [0.12, 0.13]]), 0.0, 0.135),
        np.clip(np.concatenate([rng.normal(0.035, 0.018, 72), rng.normal(0.072, 0.028, 22), [0.125, 0.14]]), 0.0, 0.145),
        np.clip(np.concatenate([rng.normal(0.044, 0.022, 68), rng.normal(0.095, 0.028, 24), [0.14, 0.16]]), 0.0, 0.165),
        np.clip(np.concatenate([rng.normal(0.044, 0.022, 66), rng.normal(0.096, 0.032, 26), [0.16, 0.188]]), 0.0, 0.19),
        np.clip(np.concatenate([rng.normal(0.048, 0.024, 58), rng.normal(0.112, 0.036, 24), [0.165, 0.192]]), 0.0, 0.195),
    ]
    b_meds = [0.026, 0.026, 0.036, 0.035, 0.044, 0.045, 0.050]
    b_caps = [0.14, 0.12, 0.135, 0.145, 0.165, 0.19, 0.195]
    for i in range(7):
        _draw_violin(ax_b, float(i), b_data[i], c_v7[i], width=0.44,
                     median_color=c_med, median_val=b_meds[i],
                     clip_min=0.0, clip_max=b_caps[i], bw_adjust=0.72)

    _add_bracket(ax_b, 1.0, 5.0, 0.195, 0.015, "0.021", fontsize=7.8, lw=0.7, pad=0.008)
    _add_bracket(ax_b, 0.0, 4.0, 0.240, 0.015, "0.045", fontsize=7.8, lw=0.7, pad=0.008)
    _add_bracket(ax_b, 0.0, 5.0, 0.285, 0.015, "<0.001", fontsize=7.8, lw=0.7, pad=0.008)
    _add_bracket(ax_b, 0.0, 6.0, 0.330, 0.015, "0.012", fontsize=7.8, lw=0.7, pad=0.008)

    ax_b.set_title("队列 D", fontsize=11.0, fontweight="bold", pad=10)
    ax_b.set_xlim(-0.62, 6.62)
    ax_b.set_ylim(0.0, 0.415)
    ax_b.set_xticks(range(7))
    ax_b.set_xticklabels(["对照", "过渡", "0", "I", "II", "III", "IV"], fontsize=8.8)
    ax_b.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax_b.tick_params(axis="y", labelsize=8.4, length=3.2, width=0.8)
    ax_b.tick_params(axis="x", length=3.2, width=0.8, pad=3)
    ax_b.set_ylabel("指标 M 相对值 ($\\sqrt[3]{\\,}$)", fontsize=9.6, labelpad=4)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)
    # Underline + label for grades 0..IV
    ax_b.plot([1.72, 6.32], [-0.072, -0.072], color="#222222", linewidth=0.95, clip_on=False)
    ax_b.text(4.02, -0.088, "等级", ha="center", va="top", fontsize=9.0, color="#111111", clip_on=False)

    # ---------- ROW C: Two-group independent cohort ----------
    fig.text(0.515, 0.728, "C", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")
    ax_c = fig.add_axes([0.605, 0.562, 0.115, 0.145])
    c_data = [
        _sample_mixture(rng, 70, 26, 0.006, -3.35, 0.45, 0.078, [0.055, 0.07]),
        _sample_mixture(rng, 32, 66, 0.015, -3.05, 0.65, 0.30, [0.18, 0.24, 0.29]),
    ]
    _draw_violin(ax_c, 0.0, c_data[0], c_v2[0], width=0.38, median_color=c_med, median_val=0.008,
                 clip_min=0.0, clip_max=0.078, bw_adjust=0.82)
    _draw_violin(ax_c, 1.0, c_data[1], c_v2[1], width=0.38, median_color=c_med, median_val=0.032,
                 clip_min=0.0, clip_max=0.30, bw_adjust=0.72)
    _add_bracket(ax_c, 0.0, 1.0, 0.23, 0.078, "<0.001", fontsize=8.0, lw=0.75, pad=0.008)
    ax_c.set_title("独立队列 E", fontsize=11.0, fontweight="bold", pad=10)
    ax_c.set_xlim(-0.55, 1.55)
    ax_c.set_ylim(0.0, 0.35)
    ax_c.set_xticks([0, 1])
    ax_c.set_xticklabels(["对照", "目标"], fontsize=9.0)
    ax_c.set_yticks([0.0, 0.1, 0.2, 0.3])
    ax_c.tick_params(axis="y", labelsize=8.4, length=3.2, width=0.8)
    ax_c.tick_params(axis="x", length=3.2, width=0.8, pad=3)
    ax_c.set_ylabel("特征 G 相对值 ($\\sqrt[3]{\\,}$)", fontsize=9.6, labelpad=3)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)

    # ---------- ROW D: Paired comparison cohort ----------
    fig.text(0.735, 0.728, "D", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")
    ax_d = fig.add_axes([0.822, 0.562, 0.115, 0.145])
    d_data = [
        np.clip(np.concatenate([rng.normal(0.04, 0.03, 30), rng.normal(0.45, 0.14, 48), rng.normal(0.68, 0.15, 12), [0.95]]), 0.0, 1.02),
        np.clip(np.concatenate([rng.normal(0.05, 0.03, 25), rng.normal(0.45, 0.16, 46), rng.normal(0.72, 0.18, 16), [1.15]]), 0.0, 1.22),
    ]
    _draw_violin(ax_d, 0.0, d_data[0], c_v2[0], width=0.34, median_color=c_med, median_val=0.16,
                 clip_min=0.0, clip_max=1.02, bw_adjust=0.72)
    _draw_violin(ax_d, 1.0, d_data[1], c_v2[1], width=0.35, median_color=c_med, median_val=0.25,
                 clip_min=0.0, clip_max=1.22, bw_adjust=0.72)
    _add_bracket(ax_d, 0.0, 1.0, 1.06, 0.18, "<0.001", fontsize=8.0, lw=0.75, pad=0.03)
    ax_d.set_title("队列 F", fontsize=11.0, fontweight="bold", pad=10)
    ax_d.set_xlim(-0.55, 1.55)
    ax_d.set_ylim(0.0, 1.45)
    ax_d.set_xticks([0, 1])
    ax_d.set_xticklabels(["基线", "目标"], fontsize=9.0)
    ax_d.set_yticks([0.0, 0.5, 1.0])
    ax_d.tick_params(axis="y", labelsize=8.4, length=3.2, width=0.8)
    ax_d.tick_params(axis="x", length=3.2, width=0.8, pad=3)
    ax_d.set_ylabel("特征 G 相对值 ($\\sqrt[3]{\\,}$)", fontsize=9.6, labelpad=3)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)

    # ---------- ROW E: Dataset E (Ranked score + Violin + Stacked bars) ----------
    fig.text(0.012, 0.456, "E", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")
    fig.text(0.515, 0.462, "数据集 E", fontsize=13.0, fontweight="bold", va="center", ha="center", color="#111111")
    fig.add_artist(plt.Line2D([0.052, 0.968], [0.443, 0.443], color="#111111", linewidth=2.2, transform=fig.transFigure))

    # Build 622 ranked scores matching original profile
    n_e = 622
    n_zero_e = 236
    n_mid_e = 230   # low positive up to 0.92
    n_hi_e = n_e - n_zero_e - n_mid_e  # 156 high points (>0.92)
    thresh_e = 0.92
    y_zero_e = np.zeros(n_zero_e)
    t_mid = np.linspace(0.0, 1.0, n_mid_e)
    y_mid_e = 0.12 + 0.80 * (t_mid ** 0.58) + rng.normal(0, 0.008, n_mid_e)
    y_mid_e = np.sort(np.clip(y_mid_e, 0.11, thresh_e - 0.002))
    t_hi = np.linspace(0.0, 1.0, n_hi_e)
    y_hi_e = thresh_e + 0.72 * (t_hi ** 1.15) + rng.normal(0, 0.008, n_hi_e)
    y_hi_e = np.sort(np.clip(y_hi_e, thresh_e + 0.002, 1.65))
    y_e = np.concatenate([y_zero_e, y_mid_e, y_hi_e])
    x_e = np.arange(1, n_e + 1)
    is_hi_e = y_e > thresh_e

    ax_e1 = fig.add_axes([0.115, 0.292, 0.190, 0.128])
    ax_e1.axhspan(thresh_e, 1.78, color=colors["high_bg"], zorder=0)
    ax_e1.axhspan(-0.09, thresh_e, color=colors["low_bg"], zorder=0)
    ax_e1.axhline(thresh_e, color="#111111", linestyle=(0, (5, 4)), linewidth=1.3, zorder=2)
    ax_e1.scatter(x_e[~is_hi_e], y_e[~is_hi_e], s=11, color=colors["low"], edgecolors="none", zorder=3)
    ax_e1.scatter(x_e[is_hi_e], y_e[is_hi_e], s=11, color=colors["high"], edgecolors="none", zorder=3)
    ax_e1.text(28, 1.48, "高分组", fontsize=9.8, fontweight="bold", color=colors["high"], va="center", ha="left")
    ax_e1.text(28, 0.71, "低分组", fontsize=9.8, fontweight="bold", color=colors["low"], va="center", ha="left")
    ax_e1.text(192, thresh_e, "第75百分位", fontsize=8.0, color="#111111", va="center", ha="center",
               bbox=dict(boxstyle="square,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.82), zorder=4)
    ax_e1.set_xlim(-18, 652)
    ax_e1.set_ylim(-0.09, 1.76)
    ax_e1.set_xticks([0, 200, 400, 622])
    ax_e1.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax_e1.set_xlabel("样本排序", fontsize=9.2, labelpad=3)
    ax_e1.set_ylabel("评分 ($\\sqrt[3]{\\,}$)", fontsize=9.4, labelpad=3)
    ax_e1.tick_params(axis="both", labelsize=8.2, length=3.0, width=0.8)
    ax_e1.spines["top"].set_visible(False)
    ax_e1.spines["right"].set_visible(False)
    ax_e1.spines["left"].set_linewidth(0.85)
    ax_e1.spines["bottom"].set_linewidth(0.85)

    # E2: Violin + jitter
    ax_e2 = fig.add_axes([0.320, 0.292, 0.112, 0.128])
    ax_e2.axhspan(thresh_e, 1.78, color=colors["high_bg"], zorder=0)
    ax_e2.axhspan(-0.09, thresh_e, color=colors["low_bg"], zorder=0)
    ax_e2.axhline(thresh_e, color="#111111", linestyle=(0, (5, 4)), linewidth=1.3, zorder=2)

    ys_e = np.linspace(0.0, 1.66, 260)
    kde_e = gaussian_kde(y_e)
    kde_e.set_bandwidth(kde_e.factor * 0.55)
    dens_e = kde_e(ys_e)
    dens_e = dens_e / dens_e.max() * 0.44
    ax_e2.plot(-dens_e, ys_e, color="#222222", linewidth=0.9, zorder=3)
    ax_e2.plot(dens_e, ys_e, color="#222222", linewidth=0.9, zorder=3)
    ax_e2.plot([-dens_e[0], dens_e[0]], [0.0, 0.0], color="#222222", linewidth=0.9, zorder=3)

    # Jitter inside violin envelope
    d_at_y = kde_e(y_e)
    env_e = d_at_y / kde_e(ys_e).max() * 0.36
    jx_e = rng.uniform(-1.0, 1.0, size=n_e) * np.where(y_e == 0, 0.43, env_e)
    ax_e2.scatter(jx_e[~is_hi_e], y_e[~is_hi_e], s=4.5, color=colors["low"], alpha=0.85, edgecolors="none", zorder=4)
    ax_e2.scatter(jx_e[is_hi_e], y_e[is_hi_e], s=4.5, color=colors["high"], alpha=0.88, edgecolors="none", zorder=4)
    ax_e2.set_xlim(-0.50, 0.50)
    ax_e2.set_ylim(-0.09, 1.76)
    ax_e2.set_xticks([])
    ax_e2.set_yticks([])
    ax_e2.spines["top"].set_visible(False)
    ax_e2.spines["right"].set_visible(False)
    ax_e2.spines["left"].set_linewidth(0.85)
    ax_e2.spines["bottom"].set_linewidth(0.85)

    # E3: Stacked 100% bar charts
    ax_e3 = fig.add_axes([0.505, 0.292, 0.460, 0.108])
    e_groups = [
        {
            "title": "等级",
            "p": "p=0.798",
            "chi2": "$\\chi^2$=1",
            "items": [("I级", 75, 30), ("II级", 169, 58), ("III级", 136, 43), ("IV级", 63, 25)],
        },
        {
            "title": "分型",
            "p": "p=0.010",
            "chi2": "$\\chi^2$=13.3",
            "items": [("C1", 70, 27), ("C2", 134, 49), ("C3", 60, 34), ("C4", 155, 32), ("混合", 47, 14)],
        },
        {
            "title": "稳定状态",
            "p": "p=0.139",
            "chi2": "$\\chi^2$=2.2",
            "items": [("稳态", 372, 115), ("波动", 63, 29)],
        },
        {
            "title": "位置分区",
            "p": "p=0.747",
            "chi2": "$\\chi^2$=0.6",
            "items": [("右区", 155, 55), ("左区", 103, 31), ("末区", 125, 38)],
        },
    ]
    _build_stacked_block(ax_e3, e_groups, colors, show_ylabel=True)

    # ---------- ROW F: Dataset F (Ranked score + Violin + Stacked bars) ----------
    fig.text(0.012, 0.214, "F", fontsize=12.5, fontweight="bold", va="center", ha="left", color="#111111")
    fig.text(0.515, 0.220, "数据集 F", fontsize=13.0, fontweight="bold", va="center", ha="center", color="#111111")
    fig.add_artist(plt.Line2D([0.052, 0.968], [0.201, 0.201], color="#111111", linewidth=2.2, transform=fig.transFigure))

    n_f = 167
    n_zero_f = 138
    n_hi_f = n_f - n_zero_f  # 29
    y_zero_f = np.zeros(n_zero_f)
    y_hi_f = np.sort(np.concatenate([
        np.linspace(0.04, 0.28, 22) + rng.normal(0, 0.008, 22),
        [0.37, 0.40, 0.41, 0.59, 0.79, 0.87, 0.89],
    ]))
    y_hi_f = np.clip(y_hi_f, 0.02, 0.90)
    y_f = np.concatenate([y_zero_f, y_hi_f])
    x_f = np.arange(1, n_f + 1)
    is_hi_f = y_f > 0.0

    ax_f1 = fig.add_axes([0.115, 0.052, 0.190, 0.128])
    ax_f1.axhspan(0.0, 0.96, color=colors["high_bg"], zorder=0)
    ax_f1.axhspan(-0.05, 0.0, color=colors["low_bg"], zorder=0)
    ax_f1.axhline(0.0, color="#111111", linestyle=(0, (5, 4)), linewidth=1.3, zorder=2)
    ax_f1.scatter(x_f[~is_hi_f], y_f[~is_hi_f], s=14, color=colors["low"], edgecolors="none", zorder=3)
    ax_f1.scatter(x_f[is_hi_f], y_f[is_hi_f], s=14, color=colors["high"], edgecolors="none", zorder=3)
    ax_f1.text(10, 0.78, "高分组", fontsize=9.8, fontweight="bold", color=colors["high"], va="center", ha="left")
    ax_f1.set_xlim(-5, 178)
    ax_f1.set_ylim(-0.05, 0.96)
    ax_f1.set_xticks([0, 50, 100, 150])
    ax_f1.set_yticks([0.00, 0.25, 0.50, 0.75])
    ax_f1.set_xlabel("样本排序", fontsize=9.2, labelpad=3)
    ax_f1.set_ylabel("评分 ($\\sqrt[3]{\\,}$)", fontsize=9.4, labelpad=3)
    ax_f1.tick_params(axis="both", labelsize=8.2, length=3.0, width=0.8)
    ax_f1.spines["top"].set_visible(False)
    ax_f1.spines["right"].set_visible(False)
    ax_f1.spines["left"].set_linewidth(0.85)
    ax_f1.spines["bottom"].set_linewidth(0.85)

    # F2: Violin + jitter
    ax_f2 = fig.add_axes([0.320, 0.052, 0.112, 0.128])
    ax_f2.axhspan(0.0, 0.96, color=colors["high_bg"], zorder=0)
    ax_f2.axhspan(-0.05, 0.0, color=colors["low_bg"], zorder=0)
    ax_f2.axhline(0.0, color="#111111", linestyle=(0, (5, 4)), linewidth=1.3, zorder=2)

    ys_f = np.linspace(0.0, 0.90, 260)
    kde_f = gaussian_kde(y_f)
    kde_f.set_bandwidth(kde_f.factor * 0.45)
    dens_f = kde_f(ys_f)
    dens_f = dens_f / dens_f.max() * 0.44
    ax_f2.plot(-dens_f, ys_f, color="#222222", linewidth=0.9, zorder=3)
    ax_f2.plot(dens_f, ys_f, color="#222222", linewidth=0.9, zorder=3)
    ax_f2.plot([-dens_f[0], dens_f[0]], [0.0, 0.0], color="#222222", linewidth=0.9, zorder=3)

    d_at_yf = kde_f(y_f)
    env_f = d_at_yf / kde_f(ys_f).max() * 0.30
    jx_f = np.where(y_f == 0, rng.uniform(-0.05, 0.05, size=n_f), rng.uniform(-0.4, 0.4, size=n_f) * env_f)
    ax_f2.scatter(jx_f[~is_hi_f], y_f[~is_hi_f], s=10, color=colors["low"], alpha=0.92, edgecolors="none", zorder=4)
    ax_f2.scatter(jx_f[is_hi_f], y_f[is_hi_f], s=11, color=colors["high"], alpha=0.92, edgecolors="none", zorder=4)
    ax_f2.set_xlim(-0.50, 0.50)
    ax_f2.set_ylim(-0.05, 0.96)
    ax_f2.set_xticks([])
    ax_f2.set_yticks([])
    ax_f2.spines["top"].set_visible(False)
    ax_f2.spines["right"].set_visible(False)
    ax_f2.spines["left"].set_linewidth(0.85)
    ax_f2.spines["bottom"].set_linewidth(0.85)

    # F3: Stacked 100% bar charts
    ax_f3 = fig.add_axes([0.505, 0.052, 0.460, 0.108])
    f_groups = [
        {
            "title": "等级",
            "p": "p=0.111",
            "chi2": "$\\chi^2$=6",
            "items": [("I级", 28, 5), ("II级", 45, 14), ("III级", 45, 10), ("IV级", 20, 0)],
        },
        {
            "title": "分型",
            "p": "p=0.058",
            "chi2": "$\\chi^2$=9.1",
            "items": [("C1", 19, 4), ("C2", 28, 9), ("C3", 25, 8), ("C4", 32, 0), ("混合", 34, 8)],
        },
        {
            "title": "稳定状态",
            "p": "p=0.709",
            "chi2": "$\\chi^2$=0.1",
            "items": [("稳态", 107, 24), ("波动", 31, 5)],
        },
        {
            "title": "位置分区",
            "p": "p=0.552",
            "chi2": "$\\chi^2$=1.2",
            "items": [("右区", 77, 15), ("左区", 57, 14), ("末区", 4, 0)],
        },
    ]
    _build_stacked_block(ax_f3, f_groups, colors, show_ylabel=True)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
