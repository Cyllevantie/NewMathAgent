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
from matplotlib.collections import PatchCollection
from matplotlib.colorbar import ColorbarBase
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


def _resolve_colors():
    """Return exact source colors by default, or recolored themes when env hooks are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    use_discrete_recolor = bool(pal_env or custom_env)
    if use_discrete_recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        a_colors = [pal[0], pal[1], pal[2], pal[3]]
        b_left, b_right = pal[4], pal[1]
        b_left_txt, b_right_txt = pal[4], pal[1]
        c_left, c_right = pal[1], pal[2]
        c_left_txt, c_right_txt = pal[1], pal[2]
    else:
        a_colors = ["#111111", "#E64388", "#009999", "#5B2C9E"]
        b_left, b_right = "#788390", "#8CBFE2"
        b_left_txt, b_right_txt = "#788390", "#3B95D8"
        c_left, c_right = "#89BEE2", "#2B8A5B"
        c_left_txt, c_right_txt = "#3B95D8", "#2B8A5B"

    if cmap_env:
        cmap_d = plt.get_cmap(cmap_env)
        cmap_ef = plt.get_cmap(cmap_env)
    elif use_discrete_recolor:
        cmap_d = mcolors.LinearSegmentedColormap.from_list(
            "recolor_d", [pal[3], pal[1], pal[2]]
        )
        cmap_ef = mcolors.LinearSegmentedColormap.from_list(
            "recolor_ef", [pal[0], "#F7F7F7", pal[1]]
        )
    else:
        cmap_d = plt.get_cmap("plasma")
        cmap_ef = mcolors.LinearSegmentedColormap.from_list(
            "nat_bwr",
            [
                (0.00, "#1E66B0"),
                (0.25, "#78B2DC"),
                (0.45, "#E8EFF4"),
                (0.50, "#F7F7F7"),
                (0.55, "#F9EBE5"),
                (0.75, "#E88B6E"),
                (1.00, "#C0392B"),
            ],
        )

    return {
        "a_colors": a_colors,
        "b_left": b_left,
        "b_right": b_right,
        "b_left_txt": b_left_txt,
        "b_right_txt": b_right_txt,
        "c_left": c_left,
        "c_right": c_right,
        "c_left_txt": c_left_txt,
        "c_right_txt": c_right_txt,
        "cmap_d": cmap_d,
        "cmap_ef": cmap_ef,
    }


def _draw_split_violin(
    ax,
    x_pos,
    data_left,
    data_right,
    color_left,
    color_right,
    max_half_width=0.39,
    y_max_cap=None,
    bw_factor=0.38,
):
    """Draw a publication-style split violin with side-by-side inner boxplots."""
    for side, vals, col in ((-1, data_left, color_left), (1, data_right, color_right)):
        vals = np.asarray(vals, dtype=float)
        if y_max_cap is not None:
            vals = np.clip(vals, 0.0, y_max_cap)
        vmin, vmax = float(vals.min()), float(vals.max())
        grid_lo = max(0.0, vmin - 0.03 * (vmax - vmin + 0.1))
        grid_hi = vmax + 0.06 * (vmax - vmin + 0.08)
        if y_max_cap is not None:
            grid_hi = min(grid_hi, y_max_cap)
        y_grid = np.linspace(grid_lo, grid_hi, 180)
        try:
            kde = gaussian_kde(vals, bw_method=bw_factor)
            dens = kde(y_grid)
        except Exception:
            dens = np.exp(-0.5 * ((y_grid - np.median(vals)) / 0.15) ** 2)
        dmax = float(dens.max())
        if dmax <= 0:
            continue
        # Smooth pinch at endpoints so violins close neatly on the center axis
        dens_norm = dens / dmax
        dens_norm[0] = 0.0
        dens_norm[-1] = 0.0
        width = dens_norm * max_half_width

        # Match relative visual bulk: tall narrow distributions look slightly slimmer
        x_curve = x_pos + side * width
        poly_x = np.concatenate(([x_pos], x_curve, [x_pos]))
        poly_y = np.concatenate(([y_grid[0]], y_grid, [y_grid[-1]]))
        ax.fill(
            poly_x,
            poly_y,
            facecolor=col,
            edgecolor="#1F1F1F",
            linewidth=0.75,
            zorder=3,
        )

        # Mini boxplot inside each half
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        w_lo = float(vals[vals >= q1 - 1.5 * iqr].min())
        w_hi = float(vals[vals <= q3 + 1.5 * iqr].max())
        bx = x_pos + side * 0.055
        bw = 0.042
        ax.plot([bx, bx], [w_lo, w_hi], color="#111111", linewidth=0.75, zorder=4)
        rect = mpatches.Rectangle(
            (bx - bw, q1),
            2 * bw,
            max(q3 - q1, 0.015),
            facecolor="none",
            edgecolor="#111111",
            linewidth=0.8,
            zorder=5,
        )
        ax.add_patch(rect)
        ax.plot([bx - bw, bx + bw], [med, med], color="#111111", linewidth=1.2, zorder=6)


def _sample_right_skew(rng, n, low_val, scale, peak_cap, zero_frac=0.0):
    """Generate realistic log-normalized positive skewed signal distributions."""
    n_zero = int(n * zero_frac)
    n_pos = n - n_zero
    pos = rng.gamma(shape=1.8, scale=scale, size=n_pos) + low_val
    if n_zero > 0:
        zeros = rng.uniform(0.0, low_val * 0.6 + 0.05, size=n_zero)
        out = np.concatenate([zeros, pos])
    else:
        out = pos
    # Add occasional upper tail points matching violin tapers
    n_tail = max(2, int(n * 0.06))
    tail = rng.uniform(np.percentile(out, 88), peak_cap, size=n_tail)
    out = np.concatenate([out, tail])
    return np.clip(out, 0.0, peak_cap)


def main():
    rng = np.random.default_rng(202604)
    colors = _resolve_colors()

    fig = plt.figure(figsize=(11.52, 10.0), facecolor="#FFFFFF")

    # Invisible extreme corner point anchors to lock exact aspect ratio under bbox_inches="tight"
    fig.add_artist(
        mlines.Line2D([0.002, 0.998], [0.002, 0.998], color="#FEFEFE", linestyle="none", marker=".", markersize=1.0, alpha=1.0)
    )

    # Panel letters (bold lowercase, Nature style)
    panel_label_kw = dict(fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.012, 0.985, "a", **panel_label_kw)
    fig.text(0.308, 0.985, "b", **panel_label_kw)
    fig.text(0.642, 0.985, "c", **panel_label_kw)
    fig.text(0.012, 0.562, "d", **panel_label_kw)
    fig.text(0.552, 0.562, "e", **panel_label_kw)
    fig.text(0.552, 0.274, "f", **panel_label_kw)

    # =========================================================================
    # Panel a: Bar + jittered scatter with mean±SEM and P-value brackets
    # =========================================================================
    ax_a = fig.add_axes([0.095, 0.678, 0.175, 0.252])

    grp0 = np.array([
        25, 42, 68, 95, 112, 128, 138, 150, 175, 190,
        215, 228, 248, 275, 310, 345, 360, 420, 485, 535, 570, 645,
    ])
    grp1 = np.array([
        195, 225, 260, 290, 310, 325, 355, 385, 420, 465,
        540, 635, 675, 710, 725, 1205, 1255, 1410,
    ])
    grp2 = np.array([
        12, 18, 25, 32, 38, 42, 48, 55, 62, 70, 78, 86, 95, 108, 128, 148, 165, 188,
    ])
    grp3 = np.array([
        18, 28, 35, 46, 58, 72, 85, 98, 112, 128, 145, 175, 225, 268, 330, 348, 365,
    ])
    groups = [grp0, grp1, grp2, grp3]

    x_a = np.arange(4)
    for i, vals in enumerate(groups):
        col = colors["a_colors"][i]
        mean_v = float(vals.mean())
        sem_v = float(vals.std(ddof=1) / np.sqrt(len(vals)))
        # Hollow outlined bar matching original Nature Immunology aesthetic
        ax_a.bar(
            x_a[i],
            mean_v,
            width=0.62,
            facecolor="none",
            edgecolor=col,
            linewidth=1.15,
            zorder=2,
        )
        # Error bar (mean ± SEM)
        ax_a.errorbar(
            x_a[i],
            mean_v,
            yerr=sem_v,
            fmt="none",
            ecolor=col,
            elinewidth=1.05,
            capsize=5.0,
            capthick=1.05,
            zorder=4,
        )
        # Jittered raw data points
        jitter = rng.uniform(-0.24, 0.24, size=len(vals))
        ax_a.scatter(
            x_a[i] + jitter,
            vals,
            s=27,
            color=col,
            edgecolors="none",
            alpha=0.96,
            zorder=3,
        )

    # Significance brackets (clean vertical spacing)
    ax_a.plot([0, 2], [1690, 1690], color="#111111", linewidth=0.9, clip_on=False)
    ax_a.text(1.0, 1720, r"$P < 0.0001$", ha="center", va="bottom", fontsize=9.2, color="#111111")

    ax_a.plot([0, 0.94], [1510, 1510], color="#111111", linewidth=0.9, clip_on=False)
    ax_a.text(0.47, 1540, r"$P = 0.002$", ha="center", va="bottom", fontsize=9.2, color="#111111")

    ax_a.plot([1.06, 3], [1510, 1510], color="#111111", linewidth=0.9, clip_on=False)
    ax_a.text(2.03, 1540, r"$P < 0.0001$", ha="center", va="bottom", fontsize=9.2, color="#111111")

    ax_a.set_xlim(-0.55, 3.55)
    ax_a.set_ylim(0, 1680)
    ax_a.set_yticks([0, 500, 1000, 1500])
    ax_a.set_yticklabels(["0", "500", "1,000", "1,500"], fontsize=9.5, color="#111111")
    ax_a.set_ylabel(r"等效规模 ($\mathrm{mm}^3$)", fontsize=10.5, color="#111111", labelpad=5)
    ax_a.set_xticks(x_a)
    ax_a.set_xticklabels(["基准\n基准", "增益\n基准", "基准\n增益", "增益\n增益"], fontsize=9.2, color="#111111")
    ax_a.tick_params(axis="x", length=0, pad=5)
    ax_a.tick_params(axis="y", length=3.5, width=0.85, color="#111111")

    # Left row labels next to x-tick rows
    ax_a.text(-0.60, -0.048, "主系统:", transform=ax_a.get_xaxis_transform(), ha="right", va="top", fontsize=9.0, color="#111111")
    ax_a.text(-0.60, -0.118, "辅模块:", transform=ax_a.get_xaxis_transform(), ha="right", va="top", fontsize=9.0, color="#111111")

    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)

    # =========================================================================
    # Panel b: Split violin plot (6 features, baseline vs main gain)
    # =========================================================================
    ax_b = fig.add_axes([0.398, 0.678, 0.238, 0.252])
    ax_b.set_title("主系统单元", fontsize=11.0, color="#111111", pad=7)

    feats_b = ["特征A", "特征B", "特征C", "特征D", "特征E", "特征F"]
    params_b = [
        # (low_L, scale_L, cap_L, z_L,   low_R, scale_R, cap_R, z_R)
        (0.05, 0.06, 0.65, 0.15,   0.18, 0.24, 1.72, 0.00),
        (0.06, 0.05, 0.55, 0.10,   0.12, 0.13, 1.98, 0.00),
        (0.01, 0.02, 0.25, 0.35,   0.08, 0.08, 0.42, 0.05),
        (0.01, 0.02, 0.25, 0.35,   0.04, 0.07, 0.78, 0.10),
        (0.05, 0.06, 0.52, 0.12,   0.10, 0.12, 1.65, 0.02),
        (0.28, 0.22, 1.85, 0.00,   0.40, 0.52, 3.60, 0.00),
    ]
    for i, (lL, sL, cL, zL, lR, sR, cR, zR) in enumerate(params_b):
        dL = _sample_right_skew(rng, 220, lL, sL, cL, zL)
        dR = _sample_right_skew(rng, 220, lR, sR, cR, zR)
        _draw_split_violin(
            ax_b, i, dL, dR, colors["b_left"], colors["b_right"],
            max_half_width=0.40, y_max_cap=4.0, bw_factor=0.36
        )
        ax_b.text(i, 4.03, "****", ha="center", va="bottom", fontsize=10.5, color="#111111")

    ax_b.text(0.03, 0.94, "基准", transform=ax_b.transAxes, ha="left", va="top",
              fontsize=9.8, fontweight="normal", color=colors["b_left_txt"])
    ax_b.text(0.03, 0.85, "主增益", transform=ax_b.transAxes, ha="left", va="top",
              fontsize=9.8, fontweight="normal", color=colors["b_right_txt"])

    ax_b.set_xlim(-0.55, 5.55)
    ax_b.set_ylim(-0.08, 4.25)
    ax_b.set_yticks([0, 1, 2, 3, 4])
    ax_b.set_yticklabels(["0", "1", "2", "3", "4"], fontsize=9.5, color="#111111")
    ax_b.set_ylabel("对数信号强度", fontsize=10.5, color="#111111", labelpad=5)
    ax_b.set_xticks(np.arange(len(feats_b)))
    ax_b.set_xticklabels(feats_b, rotation=40, ha="right", rotation_mode="anchor", fontsize=9.5, color="#111111")
    ax_b.tick_params(axis="x", length=3.0, width=0.8, color="#111111")
    ax_b.tick_params(axis="y", length=3.5, width=0.85, color="#111111")
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)

    # =========================================================================
    # Panel c: Split violin plot (5 features, main gain vs composite gain)
    # =========================================================================
    ax_c = fig.add_axes([0.730, 0.678, 0.246, 0.252])
    ax_c.set_title("主系统单元", fontsize=11.0, color="#111111", pad=7)

    feats_c = ["特征A", "特征B", "特征G", "特征H", "特征E"]
    params_c = [
        (0.18, 0.22, 1.72, 0.00,   0.14, 0.14, 0.90, 0.00),
        (0.14, 0.14, 1.25, 0.00,   0.08, 0.09, 0.58, 0.02),
        (0.55, 0.20, 1.68, 0.00,   0.45, 0.18, 1.38, 0.00),
        (0.15, 0.42, 2.55, 0.05,   0.12, 0.24, 1.50, 0.08),
        (0.10, 0.13, 1.68, 0.02,   0.08, 0.09, 0.65, 0.04),
    ]
    for i, (lL, sL, cL, zL, lR, sR, cR, zR) in enumerate(params_c):
        dL = _sample_right_skew(rng, 220, lL, sL, cL, zL)
        dR = _sample_right_skew(rng, 220, lR, sR, cR, zR)
        _draw_split_violin(
            ax_c, i, dL, dR, colors["c_left"], colors["c_right"],
            max_half_width=0.40, y_max_cap=3.0, bw_factor=0.38
        )
        ax_c.text(i, 3.00, "****", ha="center", va="bottom", fontsize=10.5, color="#111111")

    ax_c.text(0.03, 0.94, "主增益", transform=ax_c.transAxes, ha="left", va="top",
              fontsize=9.8, fontweight="normal", color=colors["c_left_txt"])
    ax_c.text(0.03, 0.85, "复合增益", transform=ax_c.transAxes, ha="left", va="top",
              fontsize=9.8, fontweight="normal", color=colors["c_right_txt"])

    ax_c.set_xlim(-0.55, 4.55)
    ax_c.set_ylim(-0.06, 3.16)
    ax_c.set_yticks([0, 1, 2, 3])
    ax_c.set_yticklabels(["0", "1", "2", "3"], fontsize=9.5, color="#111111")
    ax_c.set_ylabel("对数信号强度", fontsize=10.5, color="#111111", labelpad=5)
    ax_c.set_xticks(np.arange(len(feats_c)))
    ax_c.set_xticklabels(feats_c, rotation=40, ha="right", rotation_mode="anchor", fontsize=9.5, color="#111111")
    ax_c.tick_params(axis="x", length=3.0, width=0.8, color="#111111")
    ax_c.tick_params(axis="y", length=3.5, width=0.85, color="#111111")
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)

    # =========================================================================
    # Panel d: Enrichment bubble plot (odds ratio vs functional pathway terms)
    # =========================================================================
    ax_d = fig.add_axes([0.272, 0.088, 0.168, 0.386])

    pathways_d = [
        "主控运行周期",
        "供给网络响应",
        "增益因子响应",
        "经典传导路径",
        "衰变负向调控",
        "增殖负向调控",
        "核心能量循环",
        "迁移协同趋向",
        "衰变信号响应",
        "二阶状态递呈通路",
    ]
    # (odds_ratio, neg_log_p, n_features) bottom -> top
    d_data = np.array([
        [-5.25, 6.2,  8.0],
        [-5.25, 5.5,  6.5],
        [-3.05, 8.2, 22.0],
        [-2.25, 5.9, 24.0],
        [-2.20, 9.6, 52.0],
        [ 2.75, 5.3, 19.0],
        [ 5.20, 4.9,  7.0],
        [ 7.35, 5.6, 12.0],
        [ 8.60, 7.8, 12.0],
        [10.75, 4.6, 14.0],
    ])
    y_d = np.arange(len(pathways_d))

    ax_d.axvline(0, color="#111111", linestyle=(0, (4, 4)), linewidth=1.0, zorder=1)

    norm_d = mcolors.Normalize(vmin=0, vmax=55)
    sizes_d = 18.0 + (d_data[:, 1] - 4.0) ** 1.45 * 22.0
    ax_d.scatter(
        d_data[:, 0],
        y_d,
        s=sizes_d,
        c=d_data[:, 2],
        cmap=colors["cmap_d"],
        norm=norm_d,
        edgecolors="none",
        zorder=3,
    )

    ax_d.set_xlim(-6.2, 11.8)
    ax_d.set_ylim(-0.65, 9.65)
    ax_d.set_yticks(y_d)
    ax_d.set_yticklabels(pathways_d, fontsize=9.8, color="#111111")
    ax_d.set_xticks([-5, 0, 5, 10])
    ax_d.set_xticklabels(["-5", "0", "5", "10"], fontsize=9.5, color="#111111")
    ax_d.set_xlabel("比值比", fontsize=10.5, color="#111111", labelpad=5)
    ax_d.tick_params(axis="x", length=3.5, width=0.85, color="#111111")
    ax_d.tick_params(axis="y", length=0, pad=6)

    # Top title and left/right subgroup header above box
    ax_d.text(0.50, 1.095, "主系统单元", transform=ax_d.transAxes, ha="center", va="bottom",
              fontsize=10.8, color="#111111")
    ax_d.text(0.18, 1.022, "主增益", transform=ax_d.transAxes, ha="center", va="bottom",
              fontsize=9.8, color="#111111")
    ax_d.text(0.71, 1.022, "复合增益", transform=ax_d.transAxes, ha="center", va="bottom",
              fontsize=9.8, color="#111111")

    for sp in ("top", "right", "left", "bottom"):
        ax_d.spines[sp].set_visible(True)
        ax_d.spines[sp].set_linewidth(0.85)
        ax_d.spines[sp].set_color("#222222")

    # Right legend for panel d: -log(P) circle sizes
    leg_d_title_x = 0.452
    fig.text(leg_d_title_x, 0.454, r"$-\log(P)$", ha="left", va="center", fontsize=9.8, color="#111111")
    p_vals_leg = [4, 5, 6, 7, 8, 9]
    y_leg_d = np.linspace(0.422, 0.278, len(p_vals_leg))
    ax_d_leg = fig.add_axes([0.448, 0.262, 0.08, 0.175])
    ax_d_leg.set_xlim(0, 1)
    ax_d_leg.set_ylim(0, 1)
    ax_d_leg.axis("off")
    for idx, pv in enumerate(p_vals_leg):
        sz = 18.0 + (pv - 4.0) ** 1.45 * 22.0
        yy = 0.91 - idx * 0.165
        ax_d_leg.scatter([0.19], [yy], s=sz, color="#000000", edgecolors="none")
        ax_d_leg.text(0.41, yy, str(pv), ha="left", va="center", fontsize=9.2, color="#111111")

    # Bottom colorbar for panel d: feature count
    fig.text(0.452, 0.228, "特征数", ha="left", va="bottom", fontsize=9.6, color="#111111")
    cax_d = fig.add_axes([0.452, 0.090, 0.024, 0.126])
    cb_d = ColorbarBase(cax_d, cmap=colors["cmap_d"], norm=norm_d, orientation="vertical")
    cb_d.set_ticks([0, 10, 20, 30, 40, 50])
    cb_d.ax.tick_params(labelsize=9.0, length=0, pad=4)
    cb_d.outline.set_linewidth(0.0)

    # =========================================================================
    # Helper for panels e and f (dot plot matrices)
    # =========================================================================
    def _build_dot_panel(
        box_rect,
        header_y,
        header_text,
        logfc_mat,
        neglogp_mat,
        p_ticks,
        p_scale_fn,
        cbar_rect,
        leg_rect,
        leg_y_positions,
    ):
        # Top section header rule & title
        fig.add_artist(
            mlines.Line2D([0.562, 0.985], [header_y, header_y], color="#111111", linewidth=0.95)
        )
        fig.text(0.774, header_y + 0.011, header_text, ha="center", va="bottom", fontsize=10.8, color="#111111")

        ax = fig.add_axes(box_rect)
        ax.set_title("簇群A", fontsize=10.4, color="#111111", pad=6)

        y_labels = ["辅增益", "主增益", "复合增益"]
        x_labels = ["信号C1", "信号P1", "信号H1", "信号L1"]

        norm = mcolors.Normalize(vmin=-1.15, vmax=1.15)
        nrows, ncols = logfc_mat.shape
        for r in range(nrows):
            for c in range(ncols):
                fc = float(logfc_mat[r, c])
                lp = float(neglogp_mat[r, c])
                col = colors["cmap_ef"](norm(fc))
                rad = p_scale_fn(lp)
                circ = mpatches.Circle((c, r), radius=rad, facecolor=col, edgecolor="none", zorder=3)
                ax.add_patch(circ)

        ax.set_xlim(-0.55, 3.55)
        ax.set_ylim(-0.55, 2.55)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks(np.arange(ncols))
        ax.set_xticklabels(x_labels, rotation=42, ha="right", rotation_mode="anchor", fontsize=9.8, color="#111111")
        ax.set_yticks(np.arange(nrows))
        ax.set_yticklabels(y_labels, fontsize=9.8, color="#111111")
        ax.tick_params(axis="x", length=0, pad=4)
        ax.tick_params(axis="y", length=0, pad=5)
        for sp in ("top", "right", "left", "bottom"):
            ax.spines[sp].set_linewidth(0.75)
            ax.spines[sp].set_color("#333333")

        # Colorbar
        cax = fig.add_axes(cbar_rect)
        cb = ColorbarBase(cax, cmap=colors["cmap_ef"], norm=norm, orientation="vertical")
        cb.set_ticks([-1.0, -0.5, 0.0, 0.5, 1.0])
        cb.set_ticklabels(["-1.0", "-0.5", "0", "0.5", "1.0"])
        cb.ax.tick_params(labelsize=9.0, length=0, pad=4)
        cb.outline.set_linewidth(0.0)
        fig.text(
            cbar_rect[0] + cbar_rect[2] * 0.55,
            cbar_rect[1] + cbar_rect[3] + 0.011,
            r"$\log_2\mathrm{FC}$",
            ha="center",
            va="bottom",
            fontsize=9.8,
            color="#111111",
        )

        # Size legend (circle sizes matching exact data-to-display scaling)
        fig.text(
            leg_rect[0] + leg_rect[2] * 0.42,
            cbar_rect[1] + cbar_rect[3] + 0.011,
            r"$-\log(P)$",
            ha="center",
            va="bottom",
            fontsize=9.8,
            color="#111111",
        )
        lax = fig.add_axes(leg_rect)
        lax.set_xlim(0, 1)
        lax.set_ylim(0, 1)
        lax.axis("off")

        # Compute exact figure-space marker area from circle data radius
        # Box height in inches -> data units span = 3.10
        box_h_in = box_rect[3] * fig.get_figheight()
        pts_per_data = (box_h_in / 3.10) * 72.0
        for pt_val, yy in zip(p_ticks, leg_y_positions):
            r_pt = p_scale_fn(pt_val) * pts_per_data
            s_area = np.pi * (r_pt ** 2)
            lax.scatter([0.22], [yy], s=s_area, color="#000000", edgecolors="none", clip_on=False)
            lax.text(0.48, yy, str(pt_val), ha="left", va="center", fontsize=9.2, color="#111111")

    # Panel e: Modal 1 (scRNA-seq style)
    # Rows bottom->top: 辅增益, 主增益, 复合增益
    fc_e = np.array([
        [ 0.14,  0.10,  0.04,  0.12],
        [ 0.42,  0.96,  0.65,  0.74],
        [-0.08,  0.06, -0.14,  0.05],
    ])
    p_e = np.array([
        [ 48,  65,  22,  35],
        [ 96, 330, 175, 165],
        [ 32,  25,  14,  18],
    ])

    _build_dot_panel(
        box_rect=[0.650, 0.342, 0.175, 0.145],
        header_y=0.525,
        header_text="模态一观测",
        logfc_mat=fc_e,
        neglogp_mat=p_e,
        p_ticks=[100, 200, 300],
        p_scale_fn=lambda v: 0.42 * np.sqrt(max(v, 0.0) / 300.0),
        cbar_rect=[0.838, 0.342, 0.032, 0.145],
        leg_rect=[0.918, 0.342, 0.078, 0.145],
        leg_y_positions=[0.82, 0.52, 0.18],
    )

    # Panel f: Modal 2 (scATAC-seq style)
    fc_f = np.array([
        [ 0.40,  0.54,  0.30,  0.22],
        [ 0.60,  0.70,  0.84,  0.46],
        [ 0.12,  0.16,  0.08, -0.09],
    ])
    p_f = np.array([
        [ 22,  32,  14,  12],
        [ 34,  52,  48,  26],
        [  8,  10,   5,   4],
    ])

    _build_dot_panel(
        box_rect=[0.650, 0.056, 0.175, 0.145],
        header_y=0.238,
        header_text="模态二观测",
        logfc_mat=fc_f,
        neglogp_mat=p_f,
        p_ticks=[10, 20, 30, 40, 50],
        p_scale_fn=lambda v: 0.42 * np.sqrt(max(v, 0.0) / 50.0),
        cbar_rect=[0.838, 0.056, 0.032, 0.145],
        leg_rect=[0.918, 0.056, 0.078, 0.145],
        leg_y_positions=[0.90, 0.69, 0.47, 0.25, 0.03],
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
