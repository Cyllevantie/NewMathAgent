import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_theme():
    """Return default reference palette or dynamically overridden theme colors."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_group_a = pal[0]
        c_group_b = pal[1]
        c_curve_a = pal[0]
        c_curve_b = pal[1]
        c_herit = pal[2]
        c_bar_fill = to_rgba(pal[3], 0.30)
        c_bar_edge = pal[3]
        c_sem_pval = pal[0]
        c_manh_odd = pal[0]
        c_manh_even = pal[3]
        c_manh_peak = pal[2]
        c_manh_thresh = pal[1]
        # Blend default violins slightly more vibrant under recolor
        c_violin_a = pal[0]
        c_violin_b = pal[1]
    else:
        c_group_a = "#90A99C"
        c_group_b = "#E5D99E"
        c_violin_a = "#7D988C"
        c_violin_b = "#D8CA7E"
        c_curve_a = "#2B5142"
        c_curve_b = "#AFA044"
        c_herit = "#2E133E"
        c_bar_fill = "#E5E5E5"
        c_bar_edge = "#7E7E7E"
        c_sem_pval = "#3636B8"
        c_manh_odd = "#3B628F"
        c_manh_even = "#868D94"
        c_manh_peak = "#243F6E"
        c_manh_thresh = "#1F8A2A"

    if env_cmap:
        rg_cmap = plt.get_cmap(env_cmap)
    elif has_pal:
        rg_cmap = LinearSegmentedColormap.from_list("nma_rg", [pal[1], pal[3], pal[0]])
    else:
        rg_cmap = LinearSegmentedColormap.from_list(
            "ref_rg",
            [(0.0, "#7FA384"), (0.28, "#A3B39F"), (0.50, "#A994A2"), (0.76, "#6D3A68"), (1.0, "#310D33")],
        )

    return {
        "group_a": c_group_a,
        "group_b": c_group_b,
        "violin_a": c_violin_a,
        "violin_b": c_violin_b,
        "curve_a": c_curve_a,
        "curve_b": c_curve_b,
        "herit": c_herit,
        "bar_fill": c_bar_fill,
        "bar_edge": c_bar_edge,
        "sem_pval": c_sem_pval,
        "manh_odd": c_manh_odd,
        "manh_even": c_manh_even,
        "manh_peak": c_manh_peak,
        "manh_thresh": c_manh_thresh,
        "rg_cmap": rg_cmap,
        "has_pal": has_pal,
    }


def panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")


def build_figure():
    theme = resolve_theme()
    rng = np.random.default_rng(20250489)

    fig = plt.figure(figsize=(8.0, 11.32), facecolor="#FFFFFF")

    # Shared x positions across Panels a, b, c, d (nonlinear chronological spacing matching ref)
    x_pos = np.array([0.065, 0.128, 0.197, 0.250, 0.318, 0.372, 0.460, 0.578, 0.760, 0.896, 0.960])
    stage_labels = [
        "0.1期", "0.25期", "0.5期", "0.7期", "1.0期",
        "1.3期", "2.0期", "3.0期", "5.0期", "7.0期", "8.0期",
    ]

    # Shared horizontal bounds for panels a, b, c, d
    abc_left = 0.126
    abc_width = 0.862

    # ------------------------------------------------------------------
    # Panel a: Stacked sample size bar chart
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([abc_left, 0.916, abc_width, 0.068])
    ax_a.set_facecolor("#FFFFFF")

    # Counts (A group, B group) matching visual bar heights
    n_a = np.array([21.5, 29.0, 30.0, 26.0, 26.0, 20.0, 19.5, 19.5, 15.5, 16.0, 13.0]) * 1000.0
    n_b = np.array([22.5, 31.0, 32.0, 28.0, 28.0, 21.5, 21.0, 21.0, 17.5, 17.5, 14.5]) * 1000.0

    bar_w = 0.031
    ax_a.bar(x_pos, n_a, width=bar_w, color=theme["group_a"], edgecolor="#555555", linewidth=0.45, label="A组", zorder=3)
    ax_a.bar(x_pos, n_b, width=bar_w, bottom=n_a, color=theme["group_b"], edgecolor="#555555", linewidth=0.45, label="B组", zorder=3)

    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0, 68000)
    ax_a.set_yticks([0, 50000])
    ax_a.set_yticklabels(["0", "50,000"], fontsize=9.0, color="#111111")
    ax_a.set_xticks([])
    ax_a.set_ylabel("观测\n样本数", fontsize=9.5, color="#111111", labelpad=4)

    for sp in ("top", "right", "left"):
        ax_a.spines[sp].set_visible(False)
    ax_a.spines["bottom"].set_linewidth(0.8)
    ax_a.spines["bottom"].set_color("#222222")
    ax_a.tick_params(axis="y", length=3.5, width=0.8, color="#222222")

    # Legend centered at top above bars
    leg_a = ax_a.legend(
        loc="upper center",
        bbox_to_anchor=(0.49, 1.28),
        ncol=2,
        frameon=False,
        fontsize=9.5,
        handlelength=1.1,
        handleheight=1.0,
        columnspacing=1.8,
        handletextpad=0.45,
    )
    for txt in leg_a.get_texts():
        txt.set_color("#111111")

    panel_label(fig, 0.008, 0.990, "a")

    # ------------------------------------------------------------------
    # Panel b: Split violin plot + inner dual boxplots + dashed medians
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([abc_left, 0.672, abc_width, 0.244])
    ax_b.set_facecolor("#FFFFFF")

    # Medians and spreads mimicking the smooth arc peaking around stage 3-5
    med_a = np.array([15.35, 16.20, 16.85, 17.05, 16.80, 16.50, 16.30, 15.95, 15.45, 15.60, 16.05])
    med_b = np.array([15.80, 16.70, 17.30, 17.45, 17.20, 16.85, 16.55, 16.10, 15.55, 15.65, 16.10])
    iqr_scale = np.array([1.15, 1.25, 1.32, 1.32, 1.35, 1.30, 1.32, 1.48, 1.65, 1.88, 2.08])
    skew_vals = np.array([0.05, 0.10, 0.14, 0.16, 0.18, 0.20, 0.22, 0.26, 0.34, 0.42, 0.48])

    half_w_max = 0.024
    box_w = 0.0062

    for i, xp in enumerate(x_pos):
        # Generate slightly right-skewed synthetic samples for each group
        def gen_sample(med, scale, skew, n=900):
            z = rng.normal(0.0, 1.0, n)
            # Mild right skew + light tails
            s = med + scale * (z + skew * (np.exp(np.clip(z * 0.40, -2.2, 2.2)) - 1.06))
            return np.clip(s, 11.9, 22.8)

        samp_a = gen_sample(med_a[i], iqr_scale[i] * 0.88, skew_vals[i])
        samp_b = gen_sample(med_b[i], iqr_scale[i] * 0.90, skew_vals[i] * 1.04)

        # Recenter exactly onto target medians so trend lines pass cleanly through median ticks
        samp_a += med_a[i] - np.median(samp_a)
        samp_b += med_b[i] - np.median(samp_b)

        # Left half violin (A组)
        lo_a, hi_a = np.percentile(samp_a, [0.5, 99.5])
        grid_a = np.linspace(max(11.8, lo_a), min(22.9, hi_a), 140)
        kde_a = gaussian_kde(samp_a, bw_method=0.46)
        dens_a = kde_a(grid_a)
        dens_a = dens_a / dens_a.max() * half_w_max
        ax_b.fill_betweenx(grid_a, xp - dens_a, xp, facecolor=theme["violin_a"], edgecolor="none", alpha=0.95, zorder=2)

        # Right half violin (B组)
        lo_b, hi_b = np.percentile(samp_b, [0.5, 99.5])
        grid_b = np.linspace(max(11.8, lo_b), min(22.9, hi_b), 140)
        kde_b = gaussian_kde(samp_b, bw_method=0.46)
        dens_b = kde_b(grid_b)
        dens_b = dens_b / dens_b.max() * half_w_max
        ax_b.fill_betweenx(grid_b, xp, xp + dens_b, facecolor=theme["violin_b"], edgecolor="none", alpha=0.95, zorder=2)

        # Inner mini white boxplots (left offset for A, right offset for B)
        for samp, cx in ((samp_a, xp - box_w * 0.56), (samp_b, xp + box_w * 0.56)):
            q1, q2, q3 = np.percentile(samp, [25, 50, 75])
            iqr = q3 - q1
            wlo = max(np.min(samp), q1 - 1.5 * iqr)
            whi = min(np.max(samp), q3 + 1.5 * iqr)
            # Whiskers
            ax_b.plot([cx, cx], [wlo, q1], color="#222222", linewidth=0.55, zorder=4)
            ax_b.plot([cx, cx], [q3, whi], color="#222222", linewidth=0.55, zorder=4)
            # IQR box
            rect = Rectangle(
                (cx - box_w * 0.48, q1),
                box_w * 0.96,
                q3 - q1,
                facecolor="#FFFFFF",
                edgecolor="#222222",
                linewidth=0.55,
                zorder=5,
            )
            ax_b.add_patch(rect)
            # Median horizontal tick
            ax_b.plot([cx - box_w * 0.48, cx + box_w * 0.48], [q2, q2], color="#111111", linewidth=0.85, zorder=6)

    # Dashed smooth curves connecting the medians of A and B
    xs_smooth = np.linspace(x_pos[0], x_pos[-1], 240)
    ya_smooth = PchipInterpolator(x_pos, med_a)(xs_smooth)
    yb_smooth = PchipInterpolator(x_pos, med_b)(xs_smooth)
    ax_b.plot(xs_smooth, ya_smooth, linestyle=(0, (1.8, 3.0)), linewidth=1.7, color=theme["curve_a"], zorder=7)
    ax_b.plot(xs_smooth, yb_smooth, linestyle=(0, (1.8, 3.0)), linewidth=1.7, color=theme["curve_b"], zorder=7)

    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(11.2, 23.7)
    ax_b.set_yticks([15, 20])
    ax_b.set_yticklabels(["15", "20"], fontsize=9.0, color="#111111")
    ax_b.set_xticks([])
    ax_b.set_ylabel("综合指标值 (标度)", fontsize=10.0, color="#111111", labelpad=8)

    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.8)
    ax_b.spines["left"].set_color("#222222")
    ax_b.spines["bottom"].set_linewidth(0.8)
    ax_b.spines["bottom"].set_color("#222222")
    ax_b.tick_params(axis="y", length=3.5, width=0.8, color="#222222")

    panel_label(fig, 0.008, 0.922, "b")

    # ------------------------------------------------------------------
    # Panel c: Signal count bars + interpretability dashed curve & error bars
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([abc_left, 0.430, abc_width, 0.242])
    ax_c.set_facecolor("#FFFFFF")

    counts = np.array([7, 43, 100, 73, 55, 23, 15, 12, 9, 16, 16])
    bar_heights = np.maximum(counts / 370.0, 0.025)  # keep tiny count bars cleanly framing vertical text

    bar_wc = 0.025
    ax_c.bar(
        x_pos,
        bar_heights,
        width=bar_wc,
        color=theme["bar_fill"],
        edgecolor=theme["bar_edge"],
        linewidth=0.65,
        zorder=2,
    )

    # Bold vertical numbers inside/centered near top of bars (matching ref)
    for xp, cnt, bh in zip(x_pos, counts, bar_heights):
        if cnt >= 20:
            ty = bh - 0.011
            va = "top"
            fs_bar = 7.9
        else:
            ty = bh * 0.50
            va = "center"
            fs_bar = 6.9
        ax_c.text(
            xp,
            ty,
            str(int(cnt)),
            rotation=90,
            ha="center",
            va=va,
            fontsize=fs_bar,
            fontweight="bold",
            color="#111111",
            zorder=4,
        )

    # Interpretability curve (purple dots + error bars + dotted-dashed spline)
    h2 = np.array([0.185, 0.288, 0.350, 0.374, 0.378, 0.335, 0.292, 0.238, 0.256, 0.288, 0.318])
    h2_err = np.array([0.036, 0.044, 0.048, 0.049, 0.052, 0.045, 0.046, 0.034, 0.040, 0.048, 0.052])

    # Slightly smoothed visual curve matching the reference polynomial trend
    h2_smooth_pts = np.array([0.185, 0.280, 0.348, 0.372, 0.370, 0.346, 0.298, 0.244, 0.242, 0.288, 0.318])
    xc_smooth = np.linspace(x_pos[0], x_pos[-1], 240)
    yc_smooth = PchipInterpolator(x_pos, h2_smooth_pts)(xc_smooth)

    ax_c.plot(xc_smooth, yc_smooth, linestyle=(0, (1.2, 3.1)), linewidth=2.1, color=theme["herit"], zorder=5)
    ax_c.errorbar(
        x_pos,
        h2,
        yerr=h2_err,
        fmt="o",
        color=theme["herit"],
        ecolor=theme["herit"],
        elinewidth=1.05,
        markersize=3.6,
        capsize=0,
        zorder=6,
    )

    ax_c.set_xlim(0.0, 1.0)
    ax_c.set_ylim(0.0, 0.468)
    ax_c.set_yticks([0, 0.2, 0.4])
    ax_c.set_yticklabels(["0", "0.2", "0.4"], fontsize=9.0, color="#111111")
    ax_c.set_xticks(x_pos)
    ax_c.set_xticklabels(stage_labels, rotation=46, ha="right", rotation_mode="anchor", fontsize=8.3, color="#111111")
    ax_c.set_ylabel("解释度与信号数量", fontsize=10.0, color="#111111", labelpad=8)

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.8)
    ax_c.spines["left"].set_color("#222222")
    ax_c.spines["bottom"].set_linewidth(0.8)
    ax_c.spines["bottom"].set_color("#222222")
    ax_c.tick_params(axis="both", length=3.5, width=0.8, color="#222222")

    panel_label(fig, 0.008, 0.678, "c")

    # ------------------------------------------------------------------
    # Panel d: Correlation numeric table + mini colorbar
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([abc_left, 0.285, abc_width, 0.098])
    ax_d.set_facecolor("#FFFFFF")

    row_labels = ["基线期", "早期", "中期", "高阶期", "后期", "稳态期"]
    mat_str = [
        ["0.54", "0.33", "0.28", "0.25", "0.28", "0.27", "0.24", "0.24", "0.28", "0.21", "0.23"],
        ["0.7", "0.87", "0.99", "1", "0.98", "0.95", "0.86", "0.79", "0.65", "0.52", "0.39"],
        ["0.5", "0.59", "0.72", "0.79", "0.84", "0.92", "0.97", "1", "0.92", "0.78", "0.72"],
        ["0.3", "0.31", "0.37", "0.39", "0.47", "0.59", "0.68", "0.72", "0.91", "0.99", "1"],
        ["0.3", "0.39", "0.43", "0.46", "0.53", "0.62", "0.68", "0.72", "0.85", "0.91", "0.89"],
        ["0.16", "0.15", "0.18", "0.19", "0.22", "0.25", "0.28", "0.31", "0.46", "0.57", "0.59"],
    ]

    n_rows = len(row_labels)
    y_rows = np.linspace(n_rows - 1, 0, n_rows)

    for r in range(n_rows):
        # Faint dotted horizontal guide line across each row
        ax_d.axhline(y_rows[r], color="#E5E5E5", linewidth=0.9, linestyle=(0, (1.2, 2.2)), zorder=1)
        for c_idx in range(len(x_pos)):
            val = float(mat_str[r][c_idx])
            rgba = theme["rg_cmap"](np.clip(val, 0.0, 1.0))
            # Slightly darken mid-light shades so text remains crisply readable on white
            rgb = np.array(rgba[:3])
            lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            if lum > 0.62:
                rgb = rgb * (0.62 / lum)
            ax_d.text(
                x_pos[c_idx],
                y_rows[r],
                mat_str[r][c_idx],
                ha="center",
                va="center",
                fontsize=8.3,
                color=rgb,
                fontweight="normal",
                zorder=3,
            )

    ax_d.set_xlim(0.0, 1.0)
    ax_d.set_ylim(-0.65, n_rows - 0.15)
    ax_d.set_yticks(y_rows)
    ax_d.set_yticklabels(row_labels, fontsize=9.2, color="#111111")
    ax_d.set_xticks(x_pos)
    ax_d.set_xticklabels([])
    ax_d.xaxis.tick_top()
    ax_d.tick_params(axis="x", length=3.8, width=0.8, color="#222222", pad=1)
    ax_d.tick_params(axis="y", length=3.5, width=0.8, color="#222222", pad=4)

    for sp in ("top", "right", "bottom", "left"):
        ax_d.spines[sp].set_visible(False)

    # Mini vertical colorbar on the left of Panel d
    cax_d = fig.add_axes([0.017, 0.308, 0.014, 0.038])
    grad = np.linspace(0, 1, 128).reshape(-1, 1)
    cax_d.imshow(grad, aspect="auto", origin="lower", cmap=theme["rg_cmap"], extent=[0, 1, 0, 1])
    cax_d.set_xticks([])
    cax_d.set_yticks([0, 0.5, 1])
    cax_d.set_yticklabels(["0", "0.5", "1"], fontsize=8.0, color="#111111")
    cax_d.yaxis.tick_right()
    cax_d.tick_params(axis="y", length=2.2, width=0.6, pad=2.5, color="#333333")
    for sp in cax_d.spines.values():
        sp.set_linewidth(0.45)
        sp.set_color("#555555")
    fig.text(0.024, 0.354, r"$r_{\mathrm{s}}$", fontsize=9.6, ha="center", va="bottom", color="#111111")

    panel_label(fig, 0.008, 0.396, "d")

    # ------------------------------------------------------------------
    # Panel e: Structural Equation Model path diagram inside thin box
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.006, 0.008, 0.296, 0.244])
    ax_e.set_facecolor("#FFFFFF")
    ax_e.set_xlim(0.0, 1.0)
    ax_e.set_ylim(0.0, 1.0)
    ax_e.set_xticks([])
    ax_e.set_yticks([])
    for sp in ax_e.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.75)
        sp.set_color("#888888")

    ax_e.text(0.50, 0.925, "结构方程模型", fontsize=10.5, ha="center", va="center", color="#111111")

    # Node definitions in normalized axes coordinates (using circles/ellipses compensated for aspect)
    e_aspect = (0.296 * 8.0) / (0.244 * 11.32)  # width/height in inches

    def draw_node(cx, cy, r_y, label, fs=8.0):
        r_x = r_y / e_aspect
        ell = mpatches.Ellipse((cx, cy), width=2 * r_x, height=2 * r_y, facecolor="#FFFFFF", edgecolor="#111111", linewidth=1.15, zorder=4)
        ax_e.add_patch(ell)
        ax_e.text(cx, cy, label, fontsize=fs, ha="center", va="center", color="#111111", linespacing=1.15, zorder=5)
        return r_x, r_y

    def draw_arrow(p1, r1, p2, r2):
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        # Compute intersection with ellipse boundary using normalized direction
        ang = np.arctan2(dy / r1[1], dx / r1[0])
        sx = p1[0] + r1[0] * np.cos(ang)
        sy = p1[1] + r1[1] * np.sin(ang)
        ang2 = np.arctan2(-dy / r2[1], -dx / r2[0])
        ex = p2[0] + r2[0] * np.cos(ang2)
        ey = p2[1] + r2[1] * np.sin(ang2)
        arr = FancyArrowPatch(
            (sx, sy),
            (ex, ey),
            arrowstyle="-|>",
            mutation_scale=8.5,
            linewidth=0.95,
            color="#111111",
            shrinkA=0,
            shrinkB=0,
            zorder=3,
        )
        ax_e.add_patch(arr)

    top_p = (0.44, 0.725)
    top_r = draw_node(top_p[0], top_p[1], 0.095, "系统\n综合态", fs=8.0)

    mid_ps = [(0.125, 0.485), (0.44, 0.485), (0.755, 0.485)]
    mid_labels = ["指标A", "指标B10", "指标C\n8期"]
    mid_rs = [draw_node(p[0], p[1], 0.070, lbl, fs=6.3) for p, lbl in zip(mid_ps, mid_labels)]

    bot_ps = [(0.125, 0.235), (0.44, 0.235), (0.755, 0.235)]
    bot_labels = ["因子A", "因子B", "因子C"]
    bot_rs = [draw_node(p[0], p[1], 0.060, lbl, fs=6.7) for p, lbl in zip(bot_ps, bot_labels)]

    for mp, mr in zip(mid_ps, mid_rs):
        draw_arrow(top_p, top_r, mp, mr)
    for mp, mr, bp, br in zip(mid_ps, mid_rs, bot_ps, bot_rs):
        draw_arrow(mp, mr, bp, br)

    # Path coefficient + blue p-value text annotations (carefully positioned with generous spacing)
    ann_upper = [
        (0.285, 0.415, "−0.40", r"$1.57\times 10^{-63}$"),
        (0.595, 0.415, "0.92", r"$3.91\times 10^{-99}$"),
        (0.900, 0.415, "0.92", r"$2.18\times 10^{-42}$"),
    ]
    ann_lower = [
        (0.285, 0.205, "0.84", r"$3.31\times 10^{-129}$"),
        (0.595, 0.205, "0.15", r"$6.66\times 10^{-2}$"),
        (0.900, 0.205, "0.15", r"$1.57\times 10^{-1}$"),
    ]
    for tx, ty, coef, pstr in ann_upper + ann_lower:
        ax_e.text(tx, ty + 0.013, coef, fontsize=6.8, ha="center", va="bottom", color="#111111")
        ax_e.text(tx, ty - 0.008, pstr, fontsize=5.9, ha="center", va="top", color=theme["sem_pval"])

    panel_label(fig, 0.008, 0.273, "e")

    # ------------------------------------------------------------------
    # Panel f: Mirrored Manhattan (Miami) plot across 21 channels
    # ------------------------------------------------------------------
    f_left = 0.398
    f_width = 0.590
    f_bot = 0.008
    f_height = 0.244
    gap = 0.014
    half_h = (f_height - gap) * 0.5

    # Channel lengths (roughly proportional to standard genomic lengths 1..21)
    chr_lens = np.array([
        249, 243, 198, 191, 181, 171, 159, 146, 141, 136,
        135, 133, 115, 107, 102, 90, 81, 78, 59, 63, 48,
    ], dtype=float)
    chr_starts = np.concatenate([[0.0], np.cumsum(chr_lens)[:-1]])
    chr_centers = chr_starts + chr_lens * 0.5
    total_len = chr_lens.sum()

    # Smooth pseudo-power transform so ticks 3, 50, 100, 200 match reference spacing
    max_raw = 240.0
    pow_exp = 0.46

    def y_tf(v):
        return np.power(np.clip(v, 0.0, max_raw), pow_exp)

    tick_raw = np.array([3, 50, 100, 200], dtype=float)
    tick_pos = y_tf(tick_raw)
    thresh_y = y_tf(7.3)
    y_max_tf = y_tf(max_raw)

    def make_manhattan_data(peaks, base_count=11000):
        """Generate dense baseline points + sharp vertical peak towers across 21 channels."""
        xs, ys, is_odd, is_peak = [], [], [], []
        # Dense low-level horizontal band near -log10(P) in [1.4, 8.2]
        n_per_chr = np.maximum(180, (chr_lens / total_len * base_count).astype(int))
        for ci in range(21):
            x_c = rng.uniform(chr_starts[ci], chr_starts[ci] + chr_lens[ci], n_per_chr[ci])
            # Heavily concentrated around 1.8 - 6.5 with a few exceeding 7.3
            y_c = 1.6 + rng.exponential(scale=1.95, size=n_per_chr[ci])
            y_c = np.clip(y_c, 1.5, 14.5)
            xs.append(x_c)
            ys.append(y_c)
            is_odd.append(np.full(n_per_chr[ci], (ci % 2 == 0)))
            is_peak.append(np.zeros(n_per_chr[ci], dtype=bool))

        # Add crisp locus towers
        for ch_1idx, rel_pos, height, width_bp, n_pts in peaks:
            ci = ch_1idx - 1
            center = chr_starts[ci] + chr_lens[ci] * rel_pos
            # Mixture of tight column near center and skirt
            x_p = rng.normal(center, width_bp, n_pts)
            x_p = np.clip(x_p, chr_starts[ci] + 1.0, chr_starts[ci] + chr_lens[ci] - 1.0)
            dist = np.abs(x_p - center) / max(width_bp, 1e-3)
            # Peak envelope drops quickly with distance from locus center
            env = height * np.exp(-0.75 * dist ** 1.35)
            y_p = rng.uniform(0.18, 1.0, n_pts) * env + rng.uniform(2.3, 3.8, n_pts)
            y_p = np.clip(y_p, 2.4, 222.0)
            # Ensure a few crisp apex points near the exact target height
            n_apex = min(4, n_pts)
            x_p[:n_apex] = center + rng.normal(0.0, width_bp * 0.12, n_apex)
            y_p[:n_apex] = height * rng.uniform(0.90, 1.01, n_apex)
            xs.append(x_p)
            ys.append(y_p)
            is_odd.append(np.full(n_pts, (ci % 2 == 0)))
            is_peak.append(y_p > 11.0)

        return np.concatenate(xs), np.concatenate(ys), np.concatenate(is_odd), np.concatenate(is_peak)

    # Top peaks: "第3期信号分布" (moderate peaks like original MoBa at 6 months)
    top_peaks = [
        (1, 0.28, 52, 4.5, 110),
        (2, 0.12, 27, 4.0, 60),
        (2, 0.72, 22, 4.0, 50),
        (3, 0.45, 19, 3.5, 45),
        (4, 0.22, 16, 3.5, 40),
        (6, 0.22, 26, 4.2, 65),
        (7, 0.55, 18, 3.5, 40),
        (8, 0.65, 22, 3.5, 50),
        (10, 0.40, 17, 3.5, 38),
        (11, 0.25, 18, 3.5, 40),
        (12, 0.60, 16, 3.5, 35),
        (15, 0.52, 16, 3.0, 35),
        (16, 0.58, 42, 4.0, 95),
        (18, 0.65, 19, 3.2, 42),
    ]

    # Bottom peaks: "综合态信号分布" (huge dramatic towers like original Childhood adiposity)
    bot_peaks = [
        (1, 0.18, 46, 4.2, 85),
        (1, 0.30, 88, 4.5, 120),
        (1, 0.75, 118, 4.8, 130),
        (2, 0.08, 110, 4.5, 125),
        (2, 0.18, 196, 5.0, 170),
        (2, 0.68, 48, 4.0, 80),
        (3, 0.48, 56, 4.2, 95),
        (4, 0.28, 36, 4.0, 68),
        (4, 0.78, 28, 3.8, 52),
        (5, 0.52, 32, 3.8, 58),
        (6, 0.22, 54, 4.2, 95),
        (6, 0.62, 26, 3.8, 50),
        (7, 0.42, 24, 3.6, 45),
        (8, 0.72, 28, 3.6, 50),
        (9, 0.50, 22, 3.5, 42),
        (10, 0.22, 40, 3.8, 70),
        (10, 0.75, 32, 3.6, 55),
        (11, 0.26, 42, 4.0, 75),
        (12, 0.46, 38, 3.8, 65),
        (12, 0.78, 28, 3.5, 50),
        (13, 0.42, 26, 3.5, 48),
        (14, 0.58, 24, 3.4, 44),
        (15, 0.48, 28, 3.4, 48),
        (16, 0.18, 78, 4.2, 110),
        (16, 0.58, 208, 5.0, 185),
        (17, 0.55, 30, 3.4, 52),
        (18, 0.72, 82, 4.2, 115),
        (19, 0.50, 32, 3.2, 56),
        (20, 0.52, 28, 3.2, 50),
        (21, 0.45, 20, 3.0, 38),
    ]

    ax_ft = fig.add_axes([f_left, f_bot + half_h + gap, f_width, half_h])
    ax_fb = fig.add_axes([f_left, f_bot, f_width, half_h])

    for ax_sub, peaks, inverted in ((ax_ft, top_peaks, False), (ax_fb, bot_peaks, True)):
        ax_sub.set_facecolor("#FFFFFF")
        xs, ys_raw, odd_mask, pk_mask = make_manhattan_data(peaks, base_count=12800)
        ys = y_tf(ys_raw)
        if inverted:
            ys = -ys

        even_mask = ~odd_mask
        # Plot baseline/even/odd layers cleanly
        ax_sub.scatter(xs[even_mask], ys[even_mask], s=3.6, color=theme["manh_even"], linewidths=0, alpha=0.90, rasterized=True, zorder=2)
        ax_sub.scatter(xs[odd_mask & ~pk_mask], ys[odd_mask & ~pk_mask], s=3.6, color=theme["manh_odd"], linewidths=0, alpha=0.90, rasterized=True, zorder=3)
        ax_sub.scatter(xs[odd_mask & pk_mask], ys[odd_mask & pk_mask], s=4.0, color=theme["manh_peak"], linewidths=0, alpha=0.96, rasterized=True, zorder=4)
        ax_sub.scatter(xs[even_mask & pk_mask], ys[even_mask & pk_mask], s=3.6, color=theme["manh_even"], linewidths=0, alpha=0.96, rasterized=True, zorder=4)

        # Horizontal green significance threshold line
        tline_y = -thresh_y if inverted else thresh_y
        ax_sub.axhline(tline_y, color=theme["manh_thresh"], linewidth=1.25, zorder=5)

        ax_sub.set_xlim(-28, total_len + 28)
        y_floor = y_tf(1.3)
        if not inverted:
            ax_sub.set_ylim(y_floor, y_max_tf * 1.05)
            ax_sub.set_yticks(tick_pos)
            ax_sub.set_yticklabels(["3", "50", "100", "200"], fontsize=8.4, color="#111111")
            ax_sub.spines["bottom"].set_visible(False)
            ax_sub.spines["right"].set_linewidth(0.75)
            ax_sub.spines["top"].set_linewidth(0.75)
            ax_sub.spines["left"].set_linewidth(0.75)
            ax_sub.set_xticks([])
            ax_sub.text(0.50, 0.90, "第3期信号分布", transform=ax_sub.transAxes, fontsize=9.8, ha="center", va="center", color="#111111")
        else:
            ax_sub.set_ylim(-y_max_tf * 1.05, -y_floor)
            ax_sub.set_yticks(-tick_pos)
            ax_sub.set_yticklabels(["3", "50", "100", "200"], fontsize=8.4, color="#111111")
            ax_sub.spines["top"].set_visible(False)
            ax_sub.spines["right"].set_linewidth(0.75)
            ax_sub.spines["bottom"].set_linewidth(0.75)
            ax_sub.spines["left"].set_linewidth(0.75)
            ax_sub.set_xticks([])
            ax_sub.text(0.50, 0.11, "综合态信号分布", transform=ax_sub.transAxes, fontsize=9.8, ha="center", va="center", color="#111111")

        ax_sub.tick_params(axis="y", length=3.0, width=0.75, color="#222222", pad=3)

    # Channel index strip centered between top and bottom Manhattan panels (zero overlap!)
    ax_chr = fig.add_axes([f_left, f_bot + half_h, f_width, gap])
    ax_chr.set_xlim(-28, total_len + 28)
    ax_chr.set_ylim(0, 1)
    ax_chr.axis("off")
    show_chrs = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 19, 21}
    for ci in range(21):
        ch_num = ci + 1
        if ch_num in show_chrs:
            ax_chr.text(chr_centers[ci], 0.50, str(ch_num), fontsize=7.0, ha="center", va="center", color="#111111")

    # Shared y-axis label for Panel f
    fig.text(
        f_left - 0.056,
        f_bot + f_height * 0.50,
        r"$-\log_{10}(P)$",
        fontsize=10.5,
        rotation=90,
        ha="center",
        va="center",
        color="#111111",
    )
    panel_label(fig, f_left - 0.072, 0.273, "f")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
