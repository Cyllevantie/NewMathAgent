# -*- coding: utf-8 -*-
"""1:1 publication-grade matplotlib replication of d09220 (Cell Metab).

Chinese-localized & domain-desensitized 3x3 multi-group boxplot & paired scatter panel.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["hatch.linewidth"] = 0.65


def _blend(hex_color, target_hex="#FFFFFF", alpha=0.5):
    c1 = np.array(mcolors.to_rgb(hex_color))
    c2 = np.array(mcolors.to_rgb(target_hex))
    return mcolors.to_hex(np.clip((1.0 - alpha) * c1 + alpha * c2, 0.0, 1.0))


def _make_paired_group(rng, base_pts, w12_pts, jitter_sigma=0.0):
    b = np.asarray(base_pts, dtype=float)
    w = np.asarray(w12_pts, dtype=float)
    if jitter_sigma > 0:
        b = b + rng.normal(0.0, jitter_sigma, size=b.shape)
        w = w + rng.normal(0.0, jitter_sigma, size=w.shape)
    return b, w


def _build_datasets():
    rng = np.random.default_rng(20260409)

    # Row 1: Core Metric M1 (log10 concentration)
    # Matched to Panel B (Low) and Panel C (High); Panel A = Low + High
    r1_low_ctrl_b = [-3.22, -2.90, -2.65, -2.42, -2.25, -2.02, -1.80, -1.62, -1.40, -1.05, -0.82, -0.58, -0.41]
    r1_low_ctrl_w = [-2.05, -0.95, -0.82, -0.78, -0.60, -0.45, -0.35, -0.25, -0.20, -0.15, -0.05, +0.25, +0.92]

    r1_high_ctrl_b = [+1.05, +1.25, +1.48, +1.72, +1.98, +2.35, +2.68, +2.92, +3.45, +4.25, +4.82, +5.15, +5.75, +6.30]
    r1_high_ctrl_w = [-2.55, -1.25, -0.90, -0.45, +0.18, +0.95, +1.55, +2.05, +2.85, +3.65, +4.18, +4.42, +4.68, +4.88]

    r1_low_trt_b = [-3.32, -3.12, -2.95, -2.75, -2.62, -2.48, -2.28, -2.10, -1.92, -1.55, -1.28, -1.08, -0.82, -0.48, -0.22]
    r1_low_trt_w = [-0.38, +0.35, +1.15, +1.45, +1.72, +2.10, +2.48, +2.88, +3.05, +3.25, +3.42, +3.65, +3.88, +4.15, +4.42]

    r1_high_trt_b = [+0.12, +0.18, +0.24, +0.32, +0.88, +1.75, +2.32, +2.95, +3.85, +4.22, +4.55, +4.82, +5.02]
    r1_high_trt_w = [+0.95, +1.65, +1.95, +2.15, +2.45, +2.80, +3.02, +3.18, +3.32, +3.45, +3.52, +3.58, +3.65]

    # Row 1: pair ordering to produce realistic crossing trajectories
    p_low_cb = np.array(r1_low_ctrl_b)
    p_low_cw = np.array(r1_low_ctrl_w)[rng.permutation(len(r1_low_ctrl_w))]
    p_high_cb = np.array(r1_high_ctrl_b)
    p_high_cw = np.array(r1_high_ctrl_w)[rng.permutation(len(r1_high_ctrl_w))]

    p_low_tb = np.array(r1_low_trt_b)
    p_low_tw = np.array(r1_low_trt_w)[rng.permutation(len(r1_low_trt_w))]
    p_high_tb = np.array(r1_high_trt_b)
    p_high_tw = np.array(r1_high_trt_w)[rng.permutation(len(r1_high_trt_w))]

    row1 = {
        "all": (
            (np.concatenate([p_low_cb, p_high_cb]), np.concatenate([p_low_cw, p_high_cw])),
            (np.concatenate([p_low_tb, p_high_tb]), np.concatenate([p_low_tw, p_high_tw])),
        ),
        "low": ((p_low_cb, p_low_cw), (p_low_tb, p_low_tw)),
        "high": ((p_high_cb, p_high_cw), (p_high_tb, p_high_tw)),
    }

    # Row 2: Submodule S-01 (normalized intensity, hatched)
    r2_low_ctrl_b = [-4.02, -3.55, -2.95, -2.88, -2.80, -2.72, -2.65, -2.35, -1.95, -1.62, -1.45, -1.18, -0.98]
    r2_low_ctrl_w = [-2.92, -2.75, -2.65, -2.58, -2.48, -2.32, -2.18, -1.98, -1.80, -1.68, -1.58, -1.42, +0.48]

    r2_high_ctrl_b = [-2.08, -1.82, -1.45, -1.25, -0.82, +0.18, +0.85, +1.05, +1.28, +1.52, +1.80, +1.92, +2.05, +2.22]
    r2_high_ctrl_w = [-2.38, -2.28, -2.18, -2.10, -1.88, -1.45, -0.95, -0.68, -0.22, +0.62, +1.25, +1.58, +1.92, +2.22]

    r2_low_trt_b = [-4.02, -2.85, -2.78, -2.72, -2.68, -2.65, -2.62, -2.58, -2.52, -2.42, -2.28, -2.12, -1.85, -1.42, -0.88]
    r2_low_trt_w = [-1.72, -0.45, -0.05, +0.18, +0.32, +0.45, +0.55, +0.65, +0.78, +0.92, +1.12, +1.28, +1.48, +1.72, +1.98]

    r2_high_trt_b = [-2.72, -1.98, -1.48, -1.28, -0.78, -0.35, -0.08, +0.22, +0.48, +0.68, +0.95, +1.28, +1.68]
    r2_high_trt_w = [-0.88, -0.65, -0.45, -0.28, +0.12, +0.52, +0.88, +1.08, +1.25, +1.45, +1.58, +1.72, +1.88]

    q_low_cb = np.array(r2_low_ctrl_b)
    q_low_cw = np.array(r2_low_ctrl_w)[rng.permutation(len(r2_low_ctrl_w))]
    q_high_cb = np.array(r2_high_ctrl_b)
    q_high_cw = np.array(r2_high_ctrl_w)[rng.permutation(len(r2_high_ctrl_w))]

    q_low_tb = np.array(r2_low_trt_b)
    q_low_tw = np.array(r2_low_trt_w)[rng.permutation(len(r2_low_trt_w))]
    q_high_tb = np.array(r2_high_trt_b)
    q_high_tw = np.array(r2_high_trt_w)[rng.permutation(len(r2_high_trt_w))]

    row2 = {
        "all": (
            (np.concatenate([q_low_cb, q_high_cb]), np.concatenate([q_low_cw, q_high_cw])),
            (np.concatenate([q_low_tb, q_high_tb]), np.concatenate([q_low_tw, q_high_tw])),
        ),
        "low": ((q_low_cb, q_low_cw), (q_low_tb, q_low_tw)),
        "high": ((q_high_cb, q_high_cw), (q_high_tb, q_high_tw)),
    }

    # Row 3: Composite Dispersion (Entropy index exact box stats)
    row3_stats = {
        "all": [
            {"med": 6.75, "q1": 6.23, "q3": 7.13, "whislo": 5.53, "whishi": 7.84, "fliers": []},
            {"med": 6.76, "q1": 6.36, "q3": 7.03, "whislo": 5.61, "whishi": 7.63, "fliers": []},
            {"med": 6.69, "q1": 6.08, "q3": 6.84, "whislo": 5.37, "whishi": 7.58, "fliers": []},
            {"med": 6.51, "q1": 6.11, "q3": 6.98, "whislo": 5.82, "whishi": 7.50, "fliers": []},
        ],
        "low": [
            {"med": 6.41, "q1": 6.06, "q3": 6.91, "whislo": 5.52, "whishi": 7.69, "fliers": []},
            {"med": 6.62, "q1": 6.33, "q3": 6.94, "whislo": 5.68, "whishi": 7.75, "fliers": []},
            {"med": 6.52, "q1": 6.00, "q3": 6.88, "whislo": 5.37, "whishi": 7.70, "fliers": []},
            {"med": 6.58, "q1": 6.11, "q3": 7.01, "whislo": 5.88, "whishi": 7.43, "fliers": []},
        ],
        "high": [
            {"med": 7.06, "q1": 6.84, "q3": 7.30, "whislo": 6.40, "whishi": 7.90, "fliers": []},
            {"med": 6.90, "q1": 6.67, "q3": 7.29, "whislo": 6.37, "whishi": 7.58, "fliers": []},
            {"med": 6.98, "q1": 6.39, "q3": 7.05, "whislo": 5.75, "whishi": 7.46, "fliers": []},
            {"med": 6.64, "q1": 6.41, "q3": 7.35, "whislo": 6.09, "whishi": 7.58, "fliers": []},
        ],
    }
    return row1, row2, row3_stats


def _draw_group_brackets(ax, left_label, right_label):
    trans = ax.get_xaxis_transform()
    # Clean horizontal grouping bars below tick labels
    ax.plot([-0.24, 1.24], [-0.145, -0.145], color="#1A1A1A", lw=1.35, transform=trans, clip_on=False)
    ax.plot([1.76, 3.24], [-0.145, -0.145], color="#1A1A1A", lw=1.35, transform=trans, clip_on=False)
    ax.text(0.5, -0.215, left_label, ha="center", va="top", fontsize=9.8, fontweight="bold",
            color="#111111", transform=trans, clip_on=False)
    ax.text(2.5, -0.215, right_label, ha="center", va="top", fontsize=9.8, fontweight="bold",
            color="#111111", transform=trans, clip_on=False)


def _draw_paired_panel(ax, pair_ctrl, pair_trt, p_ctrl, p_trt,
                       col_ctrl, col_trt, fill_ctrl_b, fill_ctrl_w, fill_trt_b, fill_trt_w,
                       line_ctrl, line_trt, ylim, yticks, p_y, hatched=False,
                       ylabel="", title="", left_grp="", right_grp=""):
    cb, cw = pair_ctrl
    tb, tw = pair_trt

    # Dotted zero reference line
    ax.axhline(0.0, color="#1A1A1A", linestyle=":", linewidth=1.1, zorder=1)

    # Paired dotted connecting lines (behind boxes/dots for crisp look)
    for y0, y1 in zip(cb, cw):
        ax.plot([0, 1], [y0, y1], color=line_ctrl, linestyle=":", linewidth=0.82, alpha=0.72, zorder=2)
    for y0, y1 in zip(tb, tw):
        ax.plot([2, 3], [y0, y1], color=line_trt, linestyle=":", linewidth=0.82, alpha=0.72, zorder=2)

    data = [cb, cw, tb, tw]
    edges = [col_ctrl, col_ctrl, col_trt, col_trt]
    fills = [fill_ctrl_b, fill_ctrl_w, fill_trt_b, fill_trt_w]

    bp = ax.boxplot(
        data,
        positions=[0, 1, 2, 3],
        widths=0.58,
        patch_artist=True,
        showfliers=False,
        whis=(0, 100),
        zorder=3,
    )

    for i, patch in enumerate(bp["boxes"]):
        patch.set_facecolor(fills[i])
        patch.set_edgecolor(edges[i])
        patch.set_linewidth(1.35)
        if hatched:
            patch.set_hatch("///////")
        # For visual clarity, use subtle alpha only on non-hatched W12? Keep opaque for crisp hatch
        patch.set_zorder(3)

    for i, med in enumerate(bp["medians"]):
        med.set_color(edges[i])
        med.set_linewidth(1.45)
        med.set_zorder(4)

    for i, wline in enumerate(bp["whiskers"]):
        grp = i // 2
        wline.set_color(edges[grp])
        wline.set_linewidth(1.2)
        wline.set_zorder(3)

    for i, cap in enumerate(bp["caps"]):
        grp = i // 2
        cap.set_color(edges[grp])
        cap.set_linewidth(1.2)
        cap.set_zorder(3)

    # Scatter points aligned vertically on box centers
    for x_pos, vals, col in [(0, cb, fill_ctrl_b if not hatched else col_ctrl),
                             (1, cw, col_ctrl),
                             (2, tb, fill_trt_b if not hatched else col_trt),
                             (3, tw, col_trt)]:
        pt_color = edges[x_pos] if x_pos in (1, 3) else _blend(edges[x_pos], "#FFFFFF", 0.58)
        if hatched and x_pos in (0, 2):
            pt_color = edges[x_pos]
        ax.scatter(
            np.full_like(vals, x_pos, dtype=float),
            vals,
            s=11.5,
            facecolor=pt_color,
            edgecolor="none",
            alpha=0.88 if x_pos in (1, 3) else 0.72,
            zorder=5,
        )

    # Significance brackets
    ax.plot([0.0, 1.0], [p_y, p_y], color="#1A1A1A", linewidth=0.95, zorder=6)
    ax.plot([2.0, 3.0], [p_y, p_y], color="#1A1A1A", linewidth=0.95, zorder=6)
    y_span = ylim[1] - ylim[0]
    ax.text(0.5, p_y + 0.022 * y_span, p_ctrl, ha="center", va="bottom", fontsize=9.8, color="#111111")
    ax.text(2.5, p_y + 0.022 * y_span, p_trt, ha="center", va="bottom", fontsize=9.8, color="#111111")

    ax.set_xlim(-0.55, 3.55)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(["基线", "第12周", "基线", "第12周"], fontsize=9.8, color="#111111")
    ax.tick_params(axis="y", labelsize=9.6, colors="#111111", width=1.0, length=4.2)
    ax.tick_params(axis="x", length=3.8, width=1.0, colors="#111111", pad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")

    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10.2, color="#111111", labelpad=4)
    ax.set_title(title, fontsize=11.0, color="#111111", pad=10, fontweight="medium")
    _draw_group_brackets(ax, left_grp, right_grp)


def _draw_entropy_panel(ax, stats_list, box_colors, ylabel="", title="", left_grp="", right_grp=""):
    bp = ax.bxp(
        stats_list,
        positions=[0, 1, 2, 3],
        widths=0.58,
        patch_artist=True,
        showfliers=False,
        zorder=3,
    )

    for i, patch in enumerate(bp["boxes"]):
        patch.set_facecolor(box_colors[i])
        patch.set_edgecolor("#1F1F1F")
        patch.set_linewidth(1.05)
        patch.set_zorder(3)

    for med in bp["medians"]:
        med.set_color("#1F1F1F")
        med.set_linewidth(1.25)
        med.set_zorder(4)

    for wline in bp["whiskers"]:
        wline.set_color("#1F1F1F")
        wline.set_linewidth(1.05)
        wline.set_zorder(3)

    for cap in bp["caps"]:
        cap.set_color("#1F1F1F")
        cap.set_linewidth(1.05)
        cap.set_zorder(3)

    # Full box frame + ggplot-style gray header strip
    ax.set_xlim(-0.55, 3.55)
    ylim_bot, strip_bot, ylim_top = 5.08, 8.20, 8.92
    ax.set_ylim(ylim_bot, ylim_top)

    strip_rect = mpatches.Rectangle(
        (-0.55, strip_bot),
        4.10,
        ylim_top - strip_bot,
        facecolor="#E5E5E5",
        edgecolor="#1A1A1A",
        linewidth=1.05,
        zorder=4,
    )
    ax.add_patch(strip_rect)
    ax.text(
        1.5,
        0.5 * (strip_bot + ylim_top),
        "信息熵指数",
        ha="center",
        va="center",
        fontsize=10.6,
        color="#111111",
        zorder=5,
    )

    ax.set_yticks([6, 7, 8])
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(["基线", "第12周", "基线", "第12周"], fontsize=9.8, color="#111111")
    ax.tick_params(axis="y", labelsize=9.6, colors="#111111", width=1.0, length=4.2)
    ax.tick_params(axis="x", length=3.8, width=1.0, colors="#111111", pad=4)

    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(1.05)
        ax.spines[sp].set_color("#1A1A1A")

    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10.2, color="#111111", labelpad=6)
    ax.set_title(title, fontsize=11.0, color="#111111", pad=8, fontweight="medium")
    _draw_group_brackets(ax, left_grp, right_grp)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Color strategy: strict 1:1 original palette by default; recolor dynamically under NMA theme overrides
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if recolor:
        pal = get_palette("auto")
        while len(pal) < 8:
            pal = pal + pal
        col_ctrl = pal[0]
        col_trt = pal[1]
        r1_fill_cb = _blend(col_ctrl, "#FFFFFF", 0.78)
        r1_fill_cw = _blend(col_ctrl, "#FFFFFF", 0.42)
        r1_fill_tb = _blend(col_trt, "#FFFFFF", 0.78)
        r1_fill_tw = _blend(col_trt, "#FFFFFF", 0.42)
        r2_fill_cb = _blend(col_ctrl, "#FFFFFF", 0.70)
        r2_fill_cw = _blend(col_ctrl, "#FFFFFF", 0.25)
        r2_fill_tb = _blend(col_trt, "#FFFFFF", 0.70)
        r2_fill_tw = _blend(col_trt, "#FFFFFF", 0.25)
        line_ctrl = _blend(col_ctrl, "#666666", 0.35)
        line_trt = _blend(col_trt, "#666666", 0.35)
        colors_g = [pal[0], pal[1], pal[2], pal[3]]
        colors_h = [pal[4 % len(pal)], pal[5 % len(pal)], pal[6 % len(pal)], pal[7 % len(pal)]]
        colors_i = [pal[2 % len(pal)], pal[5 % len(pal)], pal[0], pal[4 % len(pal)]]
    else:
        col_ctrl = "#1B4F87"
        col_trt = "#871F1B"
        r1_fill_cb = "#FFFFFF"
        r1_fill_cw = "#B9C9DC"
        r1_fill_tb = "#FFFFFF"
        r1_fill_tw = "#DABBB9"
        r2_fill_cb = "#FFFFFF"
        r2_fill_cw = "#5481B0"
        r2_fill_tb = "#FFFFFF"
        r2_fill_tw = "#AE5A56"
        line_ctrl = "#5F7896"
        line_trt = "#9C6764"
        colors_g = ["#92A2AF", "#2CB7CC", "#F2E887", "#F0997D"]
        colors_h = ["#B9CAD1", "#878BB1", "#49A1A2", "#8DC9E5"]
        colors_i = ["#18A074", "#DBBDB3", "#E77E7B", "#C59892"]

    row1, row2, row3_stats = _build_datasets()

    # Exact aspect ratio match: reference 3333x2929 => AR = 1.138
    fig = plt.figure(figsize=(10.75, 9.45), facecolor="#FFFFFF")
    gs = fig.add_gridspec(
        3, 3,
        left=0.095, right=0.985,
        top=0.935, bottom=0.068,
        wspace=0.33, hspace=0.52,
    )

    col_keys = ["all", "low", "high"]
    col_titles = ["全部样本", "低基线样本", "高基线样本"]
    grp_labels = [("对照组", "实验组"), ("低_对照", "低_实验"), ("高_对照", "高_实验")]

    pvals_r1 = [("$P$ = 0.701", "$P$ < 0.001***"), ("$P$ = 0.003**", "$P$ < 0.001***"), ("$P$ = 0.084", "$P$ = 0.678")]
    pvals_r2 = [("$P$ = 0.859", "$P$ < 0.001***"), ("$P$ = 0.376", "$P$ < 0.001***"), ("$P$ = 0.542", "$P$ = 0.074")]

    panel_letters = [
        ["A", "B", "C"],
        ["D", "E", "F"],
        ["G", "H", "I"],
    ]

    row_outer_labels = ["核心指标 M1", "子模块 S-01", "综合离散度"]

    for c_idx, key in enumerate(col_keys):
        gl, gr = grp_labels[c_idx]
        title = col_titles[c_idx]

        # Row 1: Paired solid/tinted boxplots
        ax1 = fig.add_subplot(gs[0, c_idx])
        _draw_paired_panel(
            ax1,
            row1[key][0],
            row1[key][1],
            pvals_r1[c_idx][0],
            pvals_r1[c_idx][1],
            col_ctrl,
            col_trt,
            r1_fill_cb,
            r1_fill_cw,
            r1_fill_tb,
            r1_fill_tw,
            line_ctrl,
            line_trt,
            ylim=(-6.0, 8.2),
            yticks=[-6, -4, -2, 0, 2, 4, 6, 8],
            p_y=6.85,
            hatched=False,
            ylabel=r"对数浓度 $\log_{10}(C/C_0)$",
            title=title,
            left_grp=gl,
            right_grp=gr,
        )

        # Row 2: Paired hatched boxplots
        ax2 = fig.add_subplot(gs[1, c_idx])
        _draw_paired_panel(
            ax2,
            row2[key][0],
            row2[key][1],
            pvals_r2[c_idx][0],
            pvals_r2[c_idx][1],
            col_ctrl,
            col_trt,
            r2_fill_cb,
            r2_fill_cw,
            r2_fill_tb,
            r2_fill_tw,
            line_ctrl,
            line_trt,
            ylim=(-6.0, 4.2),
            yticks=[-6, -4, -2, 0, 2, 4],
            p_y=3.15,
            hatched=True,
            ylabel="归一化强度",
            title=title,
            left_grp=gl,
            right_grp=gr,
        )

        # Row 3: Faceted entropy boxplots
        ax3 = fig.add_subplot(gs[2, c_idx])
        bcols = [colors_g, colors_h, colors_i][c_idx]
        _draw_entropy_panel(
            ax3,
            row3_stats[key],
            bcols,
            ylabel="指数值",
            title=title,
            left_grp=gl,
            right_grp=gr,
        )

        # Add crisp bold panel letters aligned cleanly above top-left of each subplot
        for r_idx, ax in enumerate((ax1, ax2, ax3)):
            pos = ax.get_position()
            lx = 0.012 if c_idx == 0 else pos.x0 - 0.064
            ly = pos.y1 + 0.019
            fig.text(lx, ly, panel_letters[r_idx][c_idx], fontsize=15.0, fontweight="bold",
                     color="#111111", ha="left", va="bottom")

            if c_idx == 0:
                fig.text(0.022, 0.5 * (pos.y0 + pos.y1), row_outer_labels[r_idx],
                         rotation=90, ha="center", va="center", fontsize=11.6,
                         fontstyle="italic" if r_idx == 0 else "normal",
                         fontweight="medium", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
