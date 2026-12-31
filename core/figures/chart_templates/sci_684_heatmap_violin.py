# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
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


def _build_theme():
    """Return colors and colormaps supporting NMA_FIG_PALETTE / NMA_FIG_CMAP overrides."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        c_curve = pal[0]
        c_h_line = pal[2]
        c_v_line = pal[1]
        c_violin = [pal[0], pal[1], pal[2]]
        c_branch_a = pal[3]
        c_branch_b = pal[4]
        c_bar = pal[1]
        c_line = pal[0]
        c_label_a = pal[3]
        c_label_b = pal[0]
        if cmap_env:
            cmap_density = plt.get_cmap(cmap_env)
            cmap_expr = plt.get_cmap(cmap_env)
        else:
            cmap_density = LinearSegmentedColormap.from_list("pal_density", [pal[0], "#F5F2DC", pal[1], pal[3]])
            cmap_expr = LinearSegmentedColormap.from_list("pal_expr", [pal[0], "#F4F0C8", pal[1], pal[3]])
        barcode_colors = [pal[i % len(pal)] for i in range(7)]
    else:
        c_curve = "#2F78B7"
        c_h_line = "#D95F5F"
        c_v_line = "#E6A520"
        c_violin = ["#3A8E3D", "#E07D22", "#336B9B"]
        c_branch_a = "#5E0C0C"
        c_branch_b = "#0098DA"
        c_bar = "#BB9121"
        c_line = "#4A80B8"
        c_label_a = "#9E1B1B"
        c_label_b = "#0F8B46"
        ref_density_stops = [
            (0.00, "#126E29"),
            (0.22, "#6AA94E"),
            (0.42, "#D5D482"),
            (0.58, "#F2E289"),
            (0.75, "#E0961E"),
            (0.88, "#C64B2C"),
            (1.00, "#940D13"),
        ]
        cmap_density = (
            plt.get_cmap(cmap_env)
            if cmap_env
            else LinearSegmentedColormap.from_list("ref_density", ref_density_stops)
        )
        ref_expr_stops = [
            (0.00, "#248746"),
            (0.25, "#7FBE5C"),
            (0.50, "#E7EA7E"),
            (0.72, "#F2B632"),
            (0.88, "#DC5329"),
            (1.00, "#9D1318"),
        ]
        cmap_expr = (
            plt.get_cmap(cmap_env)
            if cmap_env
            else LinearSegmentedColormap.from_list("ref_expr", ref_expr_stops)
        )
        barcode_colors = ["#EFE03A", "#5BB446", "#239B7E", "#2C6FB2", "#E38D26", "#64C3D4", "#B8C738"]

    return dict(
        c_curve=c_curve,
        c_h_line=c_h_line,
        c_v_line=c_v_line,
        c_violin=c_violin,
        c_branch_a=c_branch_a,
        c_branch_b=c_branch_b,
        c_bar=c_bar,
        c_line=c_line,
        c_label_a=c_label_a,
        c_label_b=c_label_b,
        cmap_density=cmap_density,
        cmap_expr=cmap_expr,
        barcode_colors=barcode_colors,
        c_absent="#BEBEBE",
    )


def _draw_pill_heatmap(ax, x_center, width, height, profile, cmap, norm, fig,
                       outline_color="#4D4D4D", lw=0.45, zorder=2):
    """Draw a vertical rounded pill bar filled with a textured density heatmap."""
    # Compute semicircular cap height in data coordinates using actual axes pixel ratio
    bbox = ax.get_window_extent(renderer=None)
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    px_per_x = bbox.width / max(xlim[1] - xlim[0], 1e-6)
    px_per_y = bbox.height / max(ylim[1] - ylim[0], 1e-6)
    r_x = width * 0.49
    r_y = min(height * 0.22, (r_x * px_per_x) / max(px_per_y, 1e-6))

    # Build smooth vertical pill clip path
    n_arc = 10
    theta_top = np.linspace(0, np.pi, n_arc)
    theta_bot = np.linspace(np.pi, 2 * np.pi, n_arc)
    xs = np.concatenate([
        x_center + r_x * np.cos(theta_top),
        x_center + r_x * np.cos(theta_bot),
    ])
    ys = np.concatenate([
        (height - r_y) + r_y * np.sin(theta_top),
        r_y + r_y * np.sin(theta_bot),
    ])
    verts = np.column_stack([xs, ys])
    clip_patch = Polygon(verts, closed=True, transform=ax.transData,
                         facecolor="none", edgecolor="none")
    ax.add_patch(clip_patch)

    im = ax.imshow(
        profile,
        aspect="auto",
        origin="lower",
        extent=[x_center - width / 2.0, x_center + width / 2.0, 0.0, height],
        cmap=cmap,
        norm=norm,
        interpolation="bilinear",
        zorder=zorder,
    )
    im.set_clip_path(clip_patch)

    border = Polygon(verts, closed=True, transform=ax.transData,
                     facecolor="none", edgecolor=outline_color, linewidth=lw, zorder=zorder + 1)
    ax.add_patch(border)


def _gen_bar_profile(rng, n_bins=72, base_level=0.30, hot_count=2, hot_amp=0.55,
                     low_bias=False):
    """Generate a realistic 2D density strip (n_bins x 5) with horizontal bands."""
    t = np.linspace(0, 1, n_bins)
    arr = np.full(n_bins, base_level, dtype=float)
    # Slow smooth variation
    for _ in range(4):
        center = rng.uniform(0.05, 0.95)
        sigma = rng.uniform(0.06, 0.18)
        amp = rng.uniform(-0.22, 0.28)
        arr += amp * np.exp(-0.5 * ((t - center) / sigma) ** 2)
    # Sharp localized peaks / troughs
    for _ in range(hot_count):
        center = rng.uniform(0.06, 0.94)
        sigma = rng.uniform(0.015, 0.055)
        amp = rng.uniform(0.28, hot_amp)
        arr += amp * np.exp(-0.5 * ((t - center) / sigma) ** 2)
    if low_bias:
        arr *= rng.uniform(0.55, 0.85)
    # Add fine banding noise
    arr += rng.normal(0, 0.055, size=n_bins)
    # Subtle slight edge shading / horizontal variation
    prof = np.repeat(arr[:, None], 5, axis=1)
    prof += rng.normal(0, 0.018, size=prof.shape)
    return np.clip(prof, 0.02, 0.99)


def _draw_panel_a(fig, theme):
    ax = fig.add_axes([0.048, 0.746, 0.156, 0.212])
    x = np.linspace(0, 5600, 400)
    # Smooth reverse cumulative curve passing near (821.6, 95.3)
    # Use a slightly asymmetric logistic + small shoulder tail
    s1 = 100.0 / (1.0 + np.exp((x - 1830.0) / 365.0))
    s2 = 100.0 / (1.0 + np.exp((x - 2450.0) / 520.0))
    y = 0.80 * s1 + 0.20 * s2
    y = y / y[0] * 99.6
    # Anchor smoothly through (821.6, 95.3)
    idx_pt = np.argmin(np.abs(x - 821.6))
    y += (95.3 - y[idx_pt]) * np.exp(-((x - 821.6) / 680.0) ** 2)
    y = np.clip(y, 0.2, 99.8)
    # Tiny realistic step-like jitters
    rng = np.random.default_rng(11)
    y = np.minimum.accumulate(np.clip(y + rng.normal(0, 0.12, size=y.size), 0.15, 99.8))
    y[-25:] = np.linspace(y[-25], 0.15, 25)

    ax.plot(x, y, color=theme["c_curve"], lw=1.25, zorder=3)
    ax.plot([0, 821.6], [95.3, 95.3], ls="--", color=theme["c_h_line"], lw=0.95, zorder=2)
    ax.plot([821.6, 821.6], [0, 95.3], ls="--", color=theme["c_v_line"], lw=0.95, zorder=2)
    ax.scatter([821.6], [95.3], s=14, color="#5A5A5A", zorder=4)

    ax.annotate(
        "≥821.6 Mb: 95.3%",
        xy=(840, 95.0),
        xytext=(580, 76.0),
        fontsize=6.9,
        color="#222222",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#FFFFFF", edgecolor="#C8C8C8", lw=0.65),
        arrowprops=dict(arrowstyle="-|>", color="#666666", lw=0.75, shrinkA=2, shrinkB=2),
        zorder=5,
    )

    ax.set_xlim(0, 5650)
    ax.set_ylim(0, 104)
    ax.set_xticks([0, 2000, 4000])
    ax.set_xticklabels(["0", "2,000", "4,000"], fontsize=7.4)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=7.4)
    ax.set_xlabel("与基准序列累计匹配长度 (Mb)", fontsize=7.8, labelpad=4)
    ax.set_ylabel("占比 (%)", fontsize=8.0, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(axis="both", direction="out", length=2.8, width=0.7)


def _draw_panel_b(fig, theme):
    ax = fig.add_axes([0.248, 0.746, 0.172, 0.212])
    rng = np.random.default_rng(42)

    d_a = np.concatenate([
        rng.normal(0.145, 0.068, 220),
        rng.normal(0.245, 0.088, 90),
        rng.uniform(0.35, 0.71, 17),
    ])
    d_a = np.clip(d_a, 0.015, 0.72)

    d_b = np.concatenate([
        rng.normal(0.185, 0.072, 145),
        rng.normal(0.275, 0.076, 86),
        rng.uniform(0.38, 0.56, 15),
    ])
    d_b = np.clip(d_b, 0.025, 0.58)

    d_all = np.concatenate([d_a, d_b])
    datasets = [d_all, d_a, d_b]
    colors = theme["c_violin"]

    positions = [0, 1, 2]
    max_half_w = 0.36
    for pos, vals, col in zip(positions, datasets, colors):
        kde = gaussian_kde(vals, bw_method=0.28)
        yy = np.linspace(vals.min() * 0.92, vals.max() * 1.02, 220)
        dens = kde(yy)
        dens = dens / dens.max() * max_half_w
        ax.fill_betweenx(yy, pos - dens, pos + dens, facecolor=col, edgecolor=col,
                         alpha=0.96, lw=0.6, zorder=2)

        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        w_lo = max(vals.min(), q1 - 1.5 * iqr)
        w_hi = min(vals.max(), q3 + 1.5 * iqr)
        ax.plot([pos, pos], [w_lo, w_hi], color="#4D4D4D", lw=1.0, zorder=3)
        rect = Rectangle((pos - 0.045, q1), 0.09, q3 - q1,
                         facecolor="#595959", edgecolor="#3E3E3E", lw=0.45, zorder=4)
        ax.add_patch(rect)
        ax.scatter([pos], [med], s=9, color="#FFFFFF", edgecolor="none", zorder=5)

    # Significance bracket between x=1 and x=2
    yb = 0.745
    ax.plot([1.0, 1.0, 2.0, 2.0], [yb - 0.015, yb, yb, yb - 0.015], color="#222222", lw=0.8)
    ax.text(1.5, yb + 0.008, "***", ha="center", va="bottom", fontsize=8.0, color="#111111")

    ax.set_xlim(-0.52, 2.52)
    ax.set_ylim(-0.02, 0.81)
    ax.set_xticks(positions)
    ax.set_xticklabels([
        "全部\n($n = 573$)",
        "区域A\n($n = 327$)",
        "区域B\n($n = 246$)",
    ], fontsize=7.2)
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
    ax.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7", "0.8"], fontsize=7.2)
    ax.set_xlabel("样本簇群", fontsize=7.8, labelpad=4)
    ax.set_ylabel("匹配密度", fontsize=8.0, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(axis="both", direction="out", length=2.8, width=0.7)


def _draw_panel_d(fig, theme):
    # Top colorbar & legend
    cb_ax = fig.add_axes([0.452, 0.950, 0.168, 0.014])
    norm_e = Normalize(vmin=0.0, vmax=8.0)
    sm = ScalarMappable(norm=norm_e, cmap=theme["cmap_expr"])
    cb = fig.colorbar(sm, cax=cb_ax, orientation="horizontal")
    cb.outline.set_linewidth(0.45)
    cb.set_ticks([0, 1, 2, 3, 4, 5, 6, 7, 8])
    cb.set_ticklabels(["0", "1.00", "2.00", "3.00", "4.00", "5.00", "6.00", "7.00", "8.00"])
    cb.ax.tick_params(axis="x", labelsize=6.3, rotation=45, pad=1.0, length=2.2, width=0.5)
    fig.text(0.626, 0.957, "$\\log_2$[信号 + 1]", fontsize=7.0, va="center", ha="left", color="#111111")

    # Compact legend strip on upper right
    leg_items = [
        (0.692, theme["c_absent"], "none", "模式缺失"),
        (0.774, theme["c_branch_a"], "none", "分支甲"),
        (0.832, theme["c_branch_b"], "none", "分支乙"),
        (0.890, "#FFFFFF", "#111111", "优选模式"),
    ]
    for lx, fc, ec, label in leg_items:
        rect = Rectangle((lx, 0.949), 0.011, 0.014, transform=fig.transFigure,
                         facecolor=fc, edgecolor=ec, linewidth=0.8 if ec != "none" else 0.0)
        fig.add_artist(rect)
        fig.text(lx + 0.014, 0.956, label, fontsize=6.8, va="center", ha="left", color="#222222")

    # 20 columns in each block (branches A and B)
    col_labels = [
        "K01, 10g5", "K02, 10g2", "S04, 9g1", "T01, 9g1", "P03, 9g1",
        "P02, 9g1", "F01, 8g1", "T14, 7g1", "N01, 6g7", "C01, 6g1",
        "U04, 4g5", "T01, 4g5", "A01, 4g4", "L01, 4g3", "P01, 4g1",
        "X01, 4g1", "S02, 4g1", "T01, 3g10", "S01, 3g10", "K02, 1g1",
    ]
    n_cols = len(col_labels)
    rows_top = [f"A_s{i}" for i in range(1, 7)]
    rows_bot = [f"B_s{i}" for i in range(1, 8)]

    rng = np.random.default_rng(108)

    def make_matrix(is_leaf=False, is_top=True):
        nr = 6 if is_top else 7
        mat = np.full((nr, n_cols), np.nan)
        for r in range(nr):
            for c in range(n_cols):
                if is_top:
                    if r == 0:
                        p_present = 0.90 if not is_leaf else 0.95
                    elif r == 1:
                        p_present = 0.72 if not is_leaf else 0.70
                    else:
                        p_present = 0.22 - 0.03 * (r - 2)
                else:
                    if r == 0:
                        p_present = 0.95
                    elif r == 1:
                        p_present = 0.90
                    elif r == 2:
                        p_present = 0.75
                    else:
                        p_present = max(0.18, 0.58 - 0.10 * (r - 3))
                if rng.random() < p_present:
                    val = rng.uniform(0.3, 6.2)
                    if c in (1, 7, 10, 11, 14) and r <= 1:
                        val = rng.uniform(3.8, 7.6)
                    if is_leaf and c in (1, 6, 13, 19) and r <= 2:
                        val = rng.uniform(1.2, 6.9)
                    mat[r, c] = np.clip(val, 0.15, 7.85)
        # Ensure structured visual landmarks matching reference
        if is_top:
            mat[0, 1] = 6.2 if not is_leaf else 5.8
            mat[0, 10] = 6.8 if not is_leaf else 6.1
            mat[0, 11] = 4.9 if not is_leaf else 2.2
            mat[1, 1] = 6.0 if not is_leaf else 6.5
            mat[1, 14] = 5.4 if not is_leaf else 6.2
        else:
            mat[0, 1] = 5.8 if not is_leaf else 5.5
            mat[0, 7] = 6.1 if not is_leaf else 7.4
            mat[0, 10] = 6.4 if not is_leaf else 5.9
            mat[0, 11] = 4.6 if not is_leaf else 3.8
            mat[1, 6] = 6.7 if not is_leaf else 6.3
        return mat

    mat_tl = make_matrix(is_leaf=False, is_top=True)
    mat_tr = make_matrix(is_leaf=True, is_top=True)
    mat_bl = make_matrix(is_leaf=False, is_top=False)
    mat_br = make_matrix(is_leaf=True, is_top=False)

    # Favourable pattern highlight boxes (row, col)
    fav_top = [(0, 1), (0, 10), (0, 11), (1, 1), (1, 11), (1, 14), (0, 15)]
    fav_bot = [(0, 0), (0, 4), (0, 6), (0, 7), (0, 9), (0, 10), (0, 11), (0, 13), (0, 18), (0, 19)]

    x_left = 0.452
    w_blk = 0.246
    gap_x = 0.008
    y_bot = 0.698
    h_bot = 0.106
    gap_y = 0.008
    h_top = 0.090
    y_top = y_bot + h_bot + gap_y

    def render_block(rect, mat, favs, x_labels=None, row_labels=None, bar_color=None):
        ax = fig.add_axes(rect)
        nr, nc = mat.shape
        cmap_copy = theme["cmap_expr"].copy()
        cmap_copy.set_bad(color=theme["c_absent"])
        masked = np.ma.masked_invalid(mat)
        ax.imshow(masked, aspect="auto", cmap=cmap_copy, norm=norm_e, interpolation="nearest")

        # Crisp white cell separators
        for r in range(nr + 1):
            ax.axhline(r - 0.5, color="#FFFFFF", lw=0.75)
        for c in range(nc + 1):
            ax.axvline(c - 0.5, color="#FFFFFF", lw=0.75)

        for r, c in favs:
            if 0 <= r < nr and 0 <= c < nc and not np.isnan(mat[r, c]):
                box = Rectangle((c - 0.47, r - 0.47), 0.94, 0.94,
                                facecolor="none", edgecolor="#111111", lw=0.95, zorder=5)
                ax.add_patch(box)

        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

        if row_labels is not None:
            ax.set_yticks(np.arange(nr))
            ax.set_yticklabels(row_labels, fontsize=7.0, color="#222222")
            ax.yaxis.tick_right()
            ax.tick_params(axis="y", length=0, pad=3.5)

        if x_labels is not None:
            ax.set_xticks(np.arange(nc))
            ax.set_xticklabels(x_labels, fontsize=6.2, rotation=90, style="italic",
                               color="#222222", va="top", ha="center")
            ax.tick_params(axis="x", length=0, pad=7.5)

        if bar_color is not None:
            bx0, by0, bw, _ = rect
            b_rect = Rectangle((bx0, by0 - 0.0085), bw, 0.0068,
                               transform=fig.transFigure, facecolor=bar_color, edgecolor="none")
            fig.add_artist(b_rect)

    render_block([x_left, y_top, w_blk, h_top], mat_tl, fav_top)
    render_block([x_left + w_blk + gap_x, y_top, w_blk, h_top], mat_tr, fav_top, row_labels=rows_top)
    render_block([x_left, y_bot, w_blk, h_bot], mat_bl, fav_bot,
                 x_labels=col_labels, bar_color=theme["c_branch_a"])
    render_block([x_left + w_blk + gap_x, y_bot, w_blk, h_bot], mat_br, fav_bot,
                 x_labels=col_labels, row_labels=rows_bot, bar_color=theme["c_branch_b"])


def _draw_panel_c(fig, theme):
    # Left colorbar
    cb_ax = fig.add_axes([0.012, 0.340, 0.012, 0.215])
    norm_d = Normalize(vmin=0.0, vmax=1.0)
    sm = ScalarMappable(norm=norm_d, cmap=theme["cmap_density"])
    cb = fig.colorbar(sm, cax=cb_ax, orientation="vertical")
    cb.outline.set_linewidth(0.45)
    cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.set_ticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    cb.ax.tick_params(axis="y", labelsize=6.8, length=2.2, width=0.55, pad=2.0)
    cb.set_label("匹配密度", fontsize=7.6, labelpad=3.0)

    ax = fig.add_axes([0.048, 0.335, 0.908, 0.285])

    # Define 10 groups with sub-channel counts & base heights mirroring reference profile
    groups = [
        ("10g", 10, 50, 58, [1, 2]),
        ("9g", 10, 46, 62, [1, 2]),
        ("8g", 9, 44, 52, [1]),
        ("7g", 9, 46, 64, [1]),
        ("6g", 10, 38, 69, [1, 2]),
        ("5g", 10, 52, 62, [1]),
        ("4g", 9, 55, 68, [1]),
        ("3g", 10, 55, 102, [1]),
        ("2g", 10, 92, 114, [1]),
        ("1g", 10, 102, 130, [1]),
    ]

    rng = np.random.default_rng(77)
    bar_x = []
    bar_h = []
    bar_names = []
    bar_colors = []
    x_pos = 0.0
    name_to_idx = {}

    for gname, count, h_min, h_max, green_idxs in groups:
        idxs = list(range(count, 0, -1))
        for k, sub in enumerate(idxs):
            frac = k / max(count - 1, 1)
            # Gentle height curve resembling natural chromosome length variation
            if gname in ("1g", "2g", "3g"):
                h = h_min + (h_max - h_min) * (0.35 + 0.65 * frac) + rng.uniform(-5, 6)
            elif gname == "6g" and sub <= 2:
                h = h_max - rng.uniform(0, 4)
            elif gname == "7g" and sub <= 2:
                h = h_max - rng.uniform(0, 5)
            elif gname == "9g" and sub <= 3:
                h = h_max - rng.uniform(1, 10)
            else:
                h = rng.uniform(h_min, h_max)
            h = np.clip(h, 36, 132)
            label = f"G{gname}{sub}"
            bar_x.append(x_pos)
            bar_h.append(h)
            bar_names.append(label)
            bar_colors.append(theme["c_label_b"] if sub in green_idxs else theme["c_label_a"])
            name_to_idx[label] = len(bar_x) - 1
            x_pos += 1.0
        x_pos += 0.16  # tiny group breathing space

    ax.set_xlim(-0.8, x_pos - 0.36)
    ax.set_ylim(0, 178)

    # Render pill bars
    for i, (xc, h) in enumerate(zip(bar_x, bar_h)):
        # Increase hot bands near known highlight groups
        hot = 3 if (i % 7 == 0 or bar_names[i] in ("G9g1", "G7g1", "G4g5", "G3g10", "G1g2", "G1g1")) else 2
        low_b = bar_names[i].startswith(("G8g", "G6g10", "G6g9", "G6g8", "G2g"))
        prof = _gen_bar_profile(
            rng, n_bins=78,
            base_level=rng.uniform(0.24, 0.44),
            hot_count=hot,
            hot_amp=rng.uniform(0.36, 0.62),
            low_bias=low_b,
        )
        _draw_pill_heatmap(ax, xc, 0.75, h, prof, theme["cmap_density"], norm_d, fig, lw=0.50)

    # Highlight marker overlays & staggered leader annotations (zero overlap)
    # Format: (bar_name, marker_list[(y_val, marker, fc, ec)], label_y_top, label_text, label_color, dx_text)
    annotations = [
        ("G10g5", [(26, "^", "none", "#111111")], 81, "$\\it{K01}$", "#111111", -1.4),
        ("G10g2", [(46, "^", "#111111", "#111111")], 164, "$\\it{K02}$", "#111111", -0.6),
        ("G9g8", [(23, "o", "#111111", "#111111"), (16, "o", "none", "#111111")], 138, "$\\it{P03}$ / $\\it{P02}$", "#111111", -0.4),
        ("G9g6", [(14, "^", "none", "#111111")], 78, "$\\it{F02}$", "#111111", 0.5),
        ("G9g1", [(41, "v", "#111111", "#111111"), (33, "s", "#111111", "#111111"),
                  (25, "o", "#111111", "#111111"), (18, "o", "none", "#111111")],
         148, "$\\it{S04}$ / $\\it{T01}$", "#111111", 0.2),
        ("G8g2", [(32, "^", "none", "#111111")], 82, "$\\it{F01}$", "#111111", -0.8),
        ("G7g1", [(39, "^", "none", "#111111"), (29, "^", "none", "#111111"),
                  (19, "^", "none", "#111111"), (9, "^", "none", "#111111")],
         159, "$\\it{T14}$", "#111111", 0.0),
        ("G6g7", [(44, "o", "#111111", "#111111")], 84, "$\\it{N01}$", "#111111", 0.4),
        ("G6g1", [(48, "o", "#111111", "#111111")], 104, "$\\it{C01}$", "#111111", -0.3),
        ("G4g5", [(52, "o", "#111111", "#111111"), (43, "s", "#111111", "#111111")],
         118, "$\\it{U04}$ / $\\it{T01}$", "#111111", -2.8),
        ("G4g4", [(36, "^", "none", "#111111")], 95, "$\\it{A01}$", "#111111", -0.5),
        ("G4g3", [(49, "D", "none", "#111111")], 106, "$\\it{L01}$", "#111111", 0.6),
        ("G4g1", [(34, "s", "#111111", "#111111"), (27, "o", "#111111", "#111111"),
                  (21, "^", "none", "#111111"), (15, "s", "none", "#111111"),
                  (9, "D", "none", "#111111")],
         154, "$\\it{T01}$ / $\\it{U05}$ / $\\it{T15}$", "#111111", 0.2),
        ("G3g10", [(56, "D", "#111111", "#111111"), (49, "s", "#111111", "#111111")],
         136, "$\\it{S01}$ / $\\it{T01}$", "#111111", 3.4),
        ("G1g2", [(80, "s", "#111111", "#111111")], 131, "$\\it{T01}$", "#111111", -1.6),
        ("G1g1", [(85, "o", "#111111", "#111111"), (74, "^", "#D61A1A", "#D61A1A")],
         150, "$\\it{U01}$ / $\\it{K02}$", "#111111", -2.6),
    ]

    for bname, markers, y_top, txt, tcol, dx in annotations:
        if bname not in name_to_idx:
            continue
        xi = bar_x[name_to_idx[bname]]
        y_hi = max(m[0] for m in markers)
        ax.plot([xi, xi], [y_hi + 2, y_top - 4], ls=":", color="#4A4A4A", lw=0.72, zorder=5)
        if abs(dx) > 0.2:
            ax.plot([xi, xi + dx], [y_top - 4, y_top - 4], ls=":", color="#4A4A4A", lw=0.72, zorder=5)
        ax.text(xi + dx, y_top - 1.5, txt, ha="center", va="bottom", fontsize=6.9,
                color="#D61A1A" if "K02" in txt and bname == "G1g1" else tcol, zorder=6)
        for yv, mk, fc, ec in markers:
            ax.scatter([xi], [yv], s=18, marker=mk, facecolor=fc, edgecolor=ec,
                       linewidths=0.75, zorder=7)

    # X tick labels rotated vertically with red/green coding
    ax.set_xticks(bar_x)
    ax.set_xticklabels(bar_names, rotation=90, fontsize=4.9, ha="center", va="top")
    for tick, col in zip(ax.get_xticklabels(), bar_colors):
        tick.set_color(col)
    ax.tick_params(axis="x", length=0, pad=2.0)

    # Right Y axis only
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    ax.set_yticks([0, 20, 40, 60, 80, 100, 120])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100", "120"], fontsize=7.2)
    ax.set_ylabel("位置 (Mb)", fontsize=7.8, labelpad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["right"].set_visible(True)
    ax.spines["right"].set_linewidth(0.75)
    ax.tick_params(axis="y", direction="out", length=2.6, width=0.65)


def _draw_panel_e(fig, theme):
    ax = fig.add_axes([0.024, 0.056, 0.390, 0.208])
    ax.set_xlim(-0.68, 8.28)
    ax.set_ylim(-0.08, 1.06)
    ax.axis("off")

    # Top ruler (0..8 kb)
    y_ruler = 0.87
    ax.plot([0, 8], [y_ruler, y_ruler], color="#111111", lw=0.75)
    for k in range(9):
        ax.plot([k, k], [y_ruler, y_ruler + 0.025], color="#111111", lw=0.75)
        ax.text(k, y_ruler + 0.038, str(k), ha="center", va="bottom", fontsize=6.8)
    ax.text(4.0, y_ruler + 0.118, "位置 (kb)", ha="center", va="bottom", fontsize=7.8)

    # Structural track
    y_gene = 0.785
    ax.plot([0, 8], [y_gene, y_gene], color="#111111", lw=1.25, zorder=2)
    modules = [
        (0.24, 0.42), (0.82, 1.02), (1.30, 1.50), (1.72, 1.82), (2.05, 2.22),
        (2.68, 2.80), (3.42, 3.55), (4.15, 4.35), (4.78, 5.16), (5.62, 5.88),
        (6.32, 6.45), (6.82, 7.05), (7.19, 7.72),
    ]
    for x0, x1 in modules:
        rect = Rectangle((x0, y_gene - 0.028), x1 - x0, 0.056,
                         facecolor="#111111", edgecolor="none", zorder=3)
        ax.add_patch(rect)
    # Two thin red highlight bands near 7.199 and 7.600-7.636 kb
    ax.add_patch(Rectangle((7.19, y_gene - 0.030), 0.04, 0.060, facecolor="#B81D1D", zorder=4))
    ax.add_patch(Rectangle((7.56, y_gene - 0.030), 0.08, 0.060, facecolor="#B81D1D", zorder=4))

    # Zoomed segments coordinates: widened so bp labels have generous spacing
    zooms = [
        (4.15, 4.35, 0.08, 1.38, "4152 bp", "4178 bp"),
        (4.78, 5.16, 2.04, 4.34, "4784 bp", "5008 bp"),
        (7.19, 7.23, 5.66, 6.08, "7199 bp", ""),
        (7.56, 7.64, 6.50, 7.82, "7600 bp", "7636 bp"),
    ]
    y_z_top = 0.48
    y_z_bot = 0.34
    for tx0, tx1, bx0, bx1, ll, lr in zooms:
        poly = Polygon(
            [(tx0, y_gene - 0.030), (tx1, y_gene - 0.030), (bx1, y_z_top), (bx0, y_z_top)],
            closed=True, facecolor="#3A3A3A", edgecolor="none", alpha=0.58, zorder=1,
        )
        ax.add_patch(poly)
        if lr:
            ax.text(bx0, y_z_top + 0.016, ll, ha="left", va="bottom", fontsize=5.3, color="#111111")
            ax.text(bx1, y_z_top + 0.016, lr, ha="right", va="bottom", fontsize=5.3, color="#111111")
        else:
            ax.text((bx0 + bx1) / 2.0, y_z_top + 0.016, ll, ha="center", va="bottom", fontsize=5.3, color="#111111")

    # 4 pattern rows
    row_names = ["A_s1", "B_s1", "B_s2", "B_s3"]
    row_ys = np.linspace(y_z_top - 0.025, y_z_bot + 0.015, 4)
    for r, (rname, ry) in enumerate(zip(row_names, row_ys)):
        ax.text(-0.06, ry, rname, ha="right", va="center", fontsize=6.0, color="#111111")
        ax.plot([0.08, 7.82], [ry, ry], ls="--", color="#666666", lw=0.45, zorder=1)
        if r <= 2:
            ax.add_patch(Rectangle((0.08, ry - 0.014), 1.30, 0.028, facecolor="#111111", zorder=3))
        if r in (0, 1):
            ax.add_patch(Rectangle((1.44, ry - 0.014), 0.54, 0.028, facecolor="#111111", zorder=3))
        ax.add_patch(Rectangle((2.04, ry - 0.014), 2.30, 0.028, facecolor="#111111", zorder=3))
        c3 = "#B81D1D" if r == 0 else "#111111"
        t3 = "A" if r == 0 else ("B" if r == 1 else "C")
        ax.add_patch(Rectangle((5.66, ry - 0.015), 0.42, 0.030, facecolor=c3, zorder=3))
        ax.text(5.87, ry, t3, ha="center", va="center", fontsize=4.6, color="#FFFFFF", zorder=4)
        c4 = "#B81D1D" if r in (1, 3) else "#111111"
        t4 = ["D", "B", "A", "C"][r]
        ax.add_patch(Rectangle((6.50, ry - 0.015), 1.32, 0.030, facecolor=c4, zorder=3))
        ax.text(7.16, ry, t4, ha="center", va="center", fontsize=4.6, color="#FFFFFF", zorder=4)

    # Lower zoom polygons down to dense colored mosaic barcode
    y_bc_top = 0.165
    y_bc_bot = 0.055
    lower_zooms = [
        (0.08, 1.38, 0.04, 0.72),
        (2.04, 4.34, 0.86, 5.86),
        (5.66, 6.08, 6.06, 6.40),
        (6.50, 7.82, 6.56, 7.92),
    ]
    for tx0, tx1, bx0, bx1 in lower_zooms:
        poly = Polygon(
            [(tx0, y_z_bot), (tx1, y_z_bot), (bx1, y_bc_top), (bx0, y_bc_top)],
            closed=True, facecolor="#2B2B2B", edgecolor="none", alpha=0.62, zorder=1,
        )
        ax.add_patch(poly)

    # Draw tiled colored barcode strip
    rng = np.random.default_rng(202)
    bc_colors = theme["barcode_colors"]
    blocks = [(0.04, 0.72, 10, 1), (0.86, 5.86, 62, 3), (6.06, 6.40, 4, 3), (6.56, 7.92, 18, 3)]
    for bx0, bx1, ncol, nrows in blocks:
        dx = (bx1 - bx0) / ncol
        dy = (y_bc_top - y_bc_bot) / 3.0
        for c in range(ncol):
            base_col = bc_colors[rng.integers(0, len(bc_colors))]
            for r in range(nrows):
                ry = y_bc_top - (r + 1) * dy
                col = base_col
                if nrows == 3 and r > 0 and rng.random() < 0.16:
                    col = bc_colors[rng.integers(0, len(bc_colors))]
                ax.add_patch(Rectangle((bx0 + c * dx, ry), dx * 0.94, dy * 0.90,
                                       facecolor=col, edgecolor="none", zorder=3))


def _draw_panel_f(fig, theme):
    ax1 = fig.add_axes([0.452, 0.058, 0.194, 0.192])
    x = np.arange(10)
    counts = np.array([37, 142, 183, 146, 61, 26, 4, 1, 0, 3])
    bars = ax1.bar(x, counts, width=0.92, facecolor=theme["c_bar"],
                   edgecolor="#222222", linewidth=0.65, label="频数", zorder=2)

    # Counts above bars
    for xi, c in zip(x, counts):
        ax1.text(xi, c + 3.0, str(c), ha="center", va="bottom", fontsize=6.4, color="#111111")

    # Small sample size labels inside bars 0..5
    ns = [8, 43, 61, 36, 18, 5]
    for xi, n_val in enumerate(ns):
        ax1.text(xi, 11.0 if xi != 5 else 4.5, f"$n = {n_val}$",
                 ha="center", va="bottom", fontsize=5.8, rotation=90, color="#1E1E1E", zorder=4)

    # P-value bracket between bar 0 and bar 1
    yb = 192.0
    ax1.plot([0, 0, 1, 1], [yb - 7, yb, yb, yb - 7], color="#222222", lw=0.75)
    ax1.text(0.5, yb + 2.5, "$P = 0.047$", ha="center", va="bottom", fontsize=6.4, color="#111111")

    ax1.set_xlim(-0.6, 9.6)
    ax1.set_ylim(0, 218)
    ax1.set_xticks(x)
    ax1.set_xticklabels([str(i) for i in x], fontsize=7.0)
    ax1.set_yticks([0, 50, 100, 150, 200])
    ax1.set_yticklabels(["0", "50", "100", "150", "200"], fontsize=7.0)
    ax1.set_xlabel("离散阶数", fontsize=7.6, labelpad=3)
    ax1.set_ylabel("样本频数", fontsize=7.6, labelpad=3)
    ax1.spines["top"].set_visible(False)
    ax1.spines["left"].set_linewidth(0.75)
    ax1.spines["bottom"].set_linewidth(0.75)
    ax1.tick_params(axis="both", direction="out", length=2.6, width=0.65)

    # Secondary right axis: log2[指标值]
    ax2 = ax1.twinx()
    x_line = np.arange(6)
    y_line = np.array([7.44, 7.77, 7.69, 7.63, 7.39, 7.42])
    y_err = np.array([0.07, 0.09, 0.09, 0.08, 0.14, 0.34])
    line_handle = ax2.errorbar(
        x_line, y_line, yerr=y_err, fmt="-o", color=theme["c_line"],
        markersize=2.8, linewidth=1.15, capsize=1.8, capthick=0.8,
        elinewidth=0.85, label="指标值", zorder=5,
    )
    ax2.set_ylim(6.98, 8.02)
    ax2.set_yticks([7.0, 7.2, 7.4, 7.6, 7.8, 8.0])
    ax2.set_yticklabels(["7.0", "7.2", "7.4", "7.6", "7.8", "8.0"], fontsize=7.0)
    ax2.set_ylabel("$\\log_2$[指标值]", fontsize=7.6, labelpad=3)
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["right"].set_linewidth(0.75)
    ax2.tick_params(axis="y", direction="out", length=2.6, width=0.65)

    # Combined legend in top right
    h1 = mpatches.Patch(facecolor=theme["c_bar"], edgecolor="#222222", lw=0.6, label="频数")
    h2 = line_handle
    ax2.legend(handles=[h1, h2], loc="upper right", frameon=False,
               fontsize=6.8, handlelength=1.4, handletextpad=0.45,
               bbox_to_anchor=(1.02, 1.09))


def _draw_panel_g(fig, theme):
    # Reversed horizontal colorbar at top left (0.4 -> 0)
    cb_ax = fig.add_axes([0.728, 0.240, 0.114, 0.011])
    norm_g = Normalize(vmin=0.0, vmax=0.4)
    cmap_g = theme["cmap_density"].reversed()
    sm = ScalarMappable(norm=norm_g, cmap=cmap_g)
    cb = fig.colorbar(sm, cax=cb_ax, orientation="horizontal")
    cb.outline.set_linewidth(0.45)
    cb.set_ticks([0.0, 0.1, 0.2, 0.3, 0.4])
    cb.set_ticklabels(["0.4", "0.3", "0.2", "0.1", "0"])
    cb.ax.xaxis.tick_top()
    cb.ax.tick_params(axis="x", labelsize=6.4, length=2.0, width=0.5, pad=1.0)
    fig.text(0.785, 0.224, "匹配密度", ha="center", va="top", fontsize=7.0, color="#111111")

    ax = fig.add_axes([0.706, 0.066, 0.250, 0.170])
    labels_g = [
        "G5g11-N", "G5g10-C", "G5g10-N", "G5g9-C", "G5g9-N",
        "G5g8-C", "G5g8-N", "G5g7-C", "G5g7-N", "G5g6-C",
        "G5g6-N", "G5g5-C", "G5g5-N", "G5g4-C", "G5g4-N",
        "G5g3-N", "G5g2-C", "G5g2-N", "G5g1-C",
    ]
    heights_g = [54, 72, 76, 79, 64, 73, 74, 75, 76, 75, 76, 77, 77, 78, 79, 80, 79, 79, 84]
    rng = np.random.default_rng(303)
    norm_d = Normalize(vmin=0.0, vmax=1.0)

    ax.set_xlim(-0.7, len(labels_g) - 0.3)
    ax.set_ylim(0, 108)

    for i, h in enumerate(heights_g):
        hot = 3 if i in (2, 5, 6, 15, 17, 18) else 2
        prof = _gen_bar_profile(rng, n_bins=64, base_level=rng.uniform(0.24, 0.42),
                                hot_count=hot, hot_amp=0.58)
        _draw_pill_heatmap(ax, i, 0.72, h, prof, theme["cmap_density"], norm_d, fig, lw=0.45)

    # Marker legend (top right above bars)
    ax.scatter([10.5], [103], s=18, marker="s", facecolor="#111111", edgecolor="#111111", zorder=7)
    ax.text(11.0, 103, "$\\it{Q03}$", va="center", ha="left", fontsize=6.6)
    ax.scatter([10.5], [96], s=18, marker="o", facecolor="#111111", edgecolor="#111111", zorder=7)
    ax.text(11.0, 96, "$\\it{Q11}$", va="center", ha="left", fontsize=6.6)
    ax.scatter([10.5], [89], s=18, marker="D", facecolor="#111111", edgecolor="#111111", zorder=7)
    ax.text(11.0, 89, "$\\it{Q22}$", va="center", ha="left", fontsize=6.6)

    # Inline bar markers matching reference
    ax.plot([1.65, 2.35], [53, 53], color="#111111", lw=1.6, zorder=7)
    ax.plot([2.0, 2.0], [77, 89], ls=":", color="#4A4A4A", lw=0.65)
    ax.text(2.0, 91, "$\\it{R01}$", ha="center", va="bottom", fontsize=6.4)

    ax.scatter([6.0], [52], s=18, marker="^", facecolor="#111111", edgecolor="#111111", zorder=7)
    ax.plot([6.0, 6.0], [74, 83], ls=":", color="#4A4A4A", lw=0.65)
    ax.text(6.0, 85, "$\\it{Q03}$", ha="center", va="bottom", fontsize=6.4)

    ax.scatter([15.0], [72], s=18, marker="s", facecolor="#111111", edgecolor="#111111", zorder=7)
    ax.scatter([15.0], [66], s=18, marker="o", facecolor="#111111", edgecolor="#111111", zorder=7)
    ax.scatter([15.0], [60], s=18, marker="D", facecolor="#111111", edgecolor="#111111", zorder=7)

    ax.plot([17.65, 18.35], [70, 70], color="#111111", lw=1.6, zorder=7)
    ax.plot([18.0, 18.0], [85, 96], ls=":", color="#4A4A4A", lw=0.65)
    ax.text(17.8, 98, "$\\it{R01}$", ha="center", va="bottom", fontsize=6.4)

    ax.set_xticks(np.arange(len(labels_g)))
    ax.set_xticklabels(labels_g, rotation=90, fontsize=5.9, ha="center", va="top")
    ax.tick_params(axis="x", length=0, pad=2.5)

    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=7.0)
    ax.set_ylabel("位置 (Mb)", fontsize=7.6, labelpad=3)

    ax.spines["top"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["right"].set_visible(True)
    ax.spines["right"].set_linewidth(0.75)
    ax.tick_params(axis="y", direction="out", length=2.6, width=0.65)


def main():
    theme = _build_theme()
    fig = plt.figure(figsize=(14.0, 12.0), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors to preserve exact aspect ratio under bbox_inches='tight'
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    anchor_ax.set_xlim(0, 1)
    anchor_ax.set_ylim(0, 1)
    anchor_ax.axis("off")
    anchor_ax.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FFFFFF", alpha=0.01)

    _draw_panel_a(fig, theme)
    _draw_panel_b(fig, theme)
    _draw_panel_d(fig, theme)
    _draw_panel_c(fig, theme)
    _draw_panel_e(fig, theme)
    _draw_panel_f(fig, theme)
    _draw_panel_g(fig, theme)

    # Panel letter labels (Nature bold lowercase)
    labels = [
        (0.008, 0.985, "a"),
        (0.218, 0.985, "b"),
        (0.436, 0.985, "d"),
        (0.008, 0.628, "c"),
        (0.008, 0.264, "e"),
        (0.420, 0.264, "f"),
        (0.678, 0.264, "g"),
    ]
    for lx, ly, txt in labels:
        fig.text(lx, ly, txt, fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
