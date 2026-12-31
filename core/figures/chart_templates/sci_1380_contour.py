import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
import numpy as np
from scipy.ndimage import gaussian_filter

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


def resolve_colors():
    """Return default reference palette or theme-recolored palette when env flags are set."""
    recolor_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    recolor_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal or recolor_custom:
        pal = get_palette("auto")
        # Ensure at least 4 distinct colors
        fallback = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        merged = list(pal) + [c for c in fallback if c not in pal]
        c_grp_a = merged[1]
        c_grp_b = merged[0]
        c_green = merged[2]
        c_mid = merged[3]
        c_base = merged[4] if len(merged) > 4 else "#B0B4BA"
        c_contour = merged[3]
        is_recolored = True
    else:
        c_grp_a = "#4E5350"
        c_grp_b = "#F39221"
        c_green = "#2E8A56"
        c_mid = "#7D7D7B"
        c_base = "#C9C8C7"
        c_contour = "#222222"
        is_recolored = False

    cmap = plt.get_cmap(cmap_name) if cmap_name else None
    return {
        "grp_a": c_grp_a,
        "grp_b": c_grp_b,
        "green": c_green,
        "mid": c_mid,
        "base": c_base,
        "contour": c_contour,
        "is_recolored": is_recolored,
        "cmap": cmap,
        "hist_a_fill": "#F9B872" if not is_recolored else c_grp_b,
        "hist_a_edge": "#D67A19" if not is_recolored else c_grp_b,
        "hist_g_fill": "#409064" if not is_recolored else c_green,
        "hist_g_edge": "#255C3E" if not is_recolored else c_green,
        "hist_m_fill": "#8A8A88" if not is_recolored else c_mid,
        "hist_m_edge": "#4A4A48" if not is_recolored else c_mid,
        "hist_b_fill": "#D4D3D2" if not is_recolored else c_base,
        "hist_b_edge": "#7E7E7C" if not is_recolored else c_base,
    }


# ---------------------------------------------------------------------------
# Biexponential-like transform for FlowJo-style cytometry axes
# ---------------------------------------------------------------------------
def biexp(x, linthresh=250.0):
    x = np.asarray(x, dtype=float)
    return np.arcsinh(x / linthresh)


def set_biexp_ticks(ax, axis="x", major_vals=(0, 1000, 10000), labels=("0", r"$10^3$", r"$10^4$"),
                    linthresh=250.0, show_labels=True, fontsize=7.5):
    minor_vals = [-500, -200, 200, 400, 600, 800,
                  2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000,
                  20000, 30000, 40000]
    maj_pos = biexp(major_vals, linthresh)
    lim = ax.get_xlim() if axis == "x" else ax.get_ylim()
    min_pos = [biexp(v, linthresh) for v in minor_vals if lim[0] <= biexp(v, linthresh) <= lim[1]]
    if axis == "x":
        ax.set_xticks(maj_pos)
        ax.set_xticks(min_pos, minor=True)
        ax.set_xticklabels(labels if show_labels else [], fontsize=fontsize)
        ax.tick_params(axis="x", which="major", length=3.2, width=0.75, pad=2.0, color="#222222")
        ax.tick_params(axis="x", which="minor", length=1.7, width=0.55, color="#444444")
    else:
        ax.set_yticks(maj_pos)
        ax.set_yticks(min_pos, minor=True)
        ax.set_yticklabels(labels if show_labels else [], fontsize=fontsize)
        ax.tick_params(axis="y", which="major", length=3.2, width=0.75, pad=2.0, color="#222222")
        ax.tick_params(axis="y", which="minor", length=1.7, width=0.55, color="#444444")


def add_axis_arrow(fig, ax, text, orient="x", fontsize=8.5, pad=0.052):
    """Draw axis label followed by a crisp thin vector arrow matching publication style."""
    bbox = ax.get_position()
    if orient == "x":
        cx = 0.5 * (bbox.x0 + bbox.x1)
        y = bbox.y0 - pad
        fig.text(cx - 0.016, y, text, ha="center", va="center", fontsize=fontsize, color="#111111")
        fig.add_artist(mpatches.FancyArrowPatch(
            (cx + 0.012, y), (cx + 0.044, y),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=3.4,head_width=1.8",
            linewidth=0.85, color="#222222", mutation_scale=1.0,
        ))
    else:
        cy = 0.5 * (bbox.y0 + bbox.y1)
        x = bbox.x0 - pad
        fig.text(x, cy - 0.016, text, ha="center", va="center", rotation=90,
                 fontsize=fontsize, color="#111111")
        fig.add_artist(mpatches.FancyArrowPatch(
            (x, cy + 0.012), (x, cy + 0.044),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=3.4,head_width=1.8",
            linewidth=0.85, color="#222222", mutation_scale=1.0,
        ))


# ---------------------------------------------------------------------------
# Helper: Strip / Dot plot with mean ± SEM bar & significance bracket
# ---------------------------------------------------------------------------
def draw_dot_panel(ax, groups, x_positions, colors_list, x_labels, ylabel, ylim, yticks,
                   pvals=(), sig_y=(), sig_spans=(), rng_seed=0, dot_size=27,
                   jitter_width=0.14, bar_half=0.20, xlabel_rot=0, ylabel_fs=8.5,
                   tick_fs=8.0):
    rng = np.random.default_rng(rng_seed)
    for pts, xp, col in zip(groups, x_positions, colors_list):
        pts = np.asarray(pts, dtype=float)
        n = len(pts)
        # Controlled deterministic spread mimicking Prism column scatter
        offsets = np.linspace(-jitter_width, jitter_width, n) if n > 1 else np.array([0.0])
        order = rng.permutation(n)
        jx = xp + offsets[order] * rng.uniform(0.55, 1.0, size=n)
        ax.scatter(jx, pts, s=dot_size, facecolor=col, edgecolor="#1A1A1A",
                   linewidth=0.72, zorder=4)
        mean = np.mean(pts)
        sem = np.std(pts, ddof=1) / np.sqrt(n) if n > 1 else 0.0
        # Mean bar
        ax.plot([xp - bar_half, xp + bar_half], [mean, mean],
                color="#1A1A1A", linewidth=0.95, zorder=5)
        # SEM error bar with caps
        if sem > 0:
            ax.plot([xp, xp], [mean - sem, mean + sem],
                    color="#1A1A1A", linewidth=0.8, zorder=5)
            cap = bar_half * 0.48
            ax.plot([xp - cap, xp + cap], [mean + sem, mean + sem],
                    color="#1A1A1A", linewidth=0.8, zorder=5)
            ax.plot([xp - cap, xp + cap], [mean - sem, mean - sem],
                    color="#1A1A1A", linewidth=0.8, zorder=5)

    for (x1, x2), y_line, ptxt in zip(sig_spans, sig_y, pvals):
        ax.plot([x1, x2], [y_line, y_line], color="#1A1A1A", linewidth=0.8, clip_on=False)
        ax.text(0.5 * (x1 + x2), y_line + (ylim[1] - ylim[0]) * 0.025, ptxt,
                ha="center", va="bottom", fontsize=7.6, color="#111111", clip_on=False)

    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.tick_params(axis="y", labelsize=tick_fs, length=3.0, width=0.75, pad=2.5, color="#222222")
    ax.set_xticks(x_labels[0])
    ax.set_xticklabels(x_labels[1], fontsize=tick_fs, rotation=xlabel_rot,
                       ha="right" if xlabel_rot else "center")
    ax.tick_params(axis="x", length=0, pad=4.0)
    ax.set_ylabel(ylabel, fontsize=ylabel_fs, labelpad=3.5, linespacing=1.18, color="#111111")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")


# ---------------------------------------------------------------------------
# Helper: FlowJo-style 2D contour plot with outlier dots
# ---------------------------------------------------------------------------
def draw_contour_plot(ax, pts_x, pts_y, xlim, ylim, col_info, n_levels=14,
                      bins=110, smooth=2.4, outlier_count=650, rng_seed=0):
    rng = np.random.default_rng(rng_seed)
    H, xedges, yedges = np.histogram2d(
        pts_x, pts_y, bins=bins, range=[xlim, ylim]
    )
    H = gaussian_filter(H.T, sigma=smooth)
    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    hmax = H.max()
    if hmax <= 0:
        return

    # Subtle background wash when recolor cmap is requested
    levels = np.linspace(hmax * 0.045, hmax * 0.94, n_levels)
    if col_info["cmap"] is not None:
        cf_levels = np.linspace(hmax * 0.03, hmax * 1.0, 20)
        ax.contourf(xc, yc, H, levels=cf_levels, cmap=col_info["cmap"], alpha=0.82, zorder=1)
        ax.contour(xc, yc, H, levels=levels, colors="#1F2428", linewidths=0.45, alpha=0.72, zorder=2)
    else:
        c_line = col_info["contour"]
        if col_info["is_recolored"]:
            cf_levels = np.linspace(hmax * 0.04, hmax * 1.0, 14)
            ax.contourf(xc, yc, H, levels=cf_levels, colors=[col_info["grp_b"]],
                        alpha=np.linspace(0.06, 0.55, len(cf_levels) - 1), zorder=1)
        ax.contour(xc, yc, H, levels=levels, colors=c_line, linewidths=0.52, alpha=0.92, zorder=2)

    # Outlier dots outside the lowest contour threshold
    ix = np.clip(np.searchsorted(xedges, pts_x) - 1, 0, bins - 1)
    iy = np.clip(np.searchsorted(yedges, pts_y) - 1, 0, bins - 1)
    dens = H[iy, ix]
    out_mask = dens < hmax * 0.055
    ox, oy = pts_x[out_mask], pts_y[out_mask]
    if len(ox) > outlier_count:
        pick = rng.choice(len(ox), outlier_count, replace=False)
        ox, oy = ox[pick], oy[pick]
    dot_col = "#222222" if not col_info["is_recolored"] else col_info["contour"]
    ax.scatter(ox, oy, s=1.0, c=dot_col, alpha=0.62, linewidths=0, zorder=1.5)

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(0.5)
        ax.spines[sp].set_color("#B0B0B0")
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.8)
        ax.spines[sp].set_color("#222222")


def sample_mixture(components, n_total, rng):
    """Sample 2D points from list of (weight, mx, my, sx, sy, rho)."""
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)
    xs, ys = [], []
    for cnt, (_, mx, my, sx, sy, rho) in zip(counts, components):
        if cnt == 0:
            continue
        cov = [[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]]
        pts = rng.multivariate_normal([mx, my], cov, size=cnt)
        xs.append(pts[:, 0])
        ys.append(pts[:, 1])
    return np.concatenate(xs), np.concatenate(ys)


# ---------------------------------------------------------------------------
# Helper: Stacked normalized-to-mode density histograms
# ---------------------------------------------------------------------------
def draw_stacked_hist(ax, tracks, x_grid, xlim, vline_x, show_labels=True,
                      major_vals=(0, 1000, 10000), major_labels=("0", r"$10^3$", r"$10^4$"),
                      linthresh=250.0, track_gap=1.05):
    """
    tracks: list of (density_array, facecolor, edgecolor, alpha) ordered bottom-to-top.
    Each curve is normalized to max=1.0 and shifted vertically by idx * track_gap.
    """
    n_tracks = len(tracks)
    for idx, (y, fc, ec, alpha) in enumerate(tracks):
        y_norm = y / max(np.max(y), 1e-9) * 0.94
        base = idx * track_gap
        ax.fill_between(x_grid, base, base + y_norm, facecolor=fc, alpha=alpha, zorder=2 + idx)
        ax.plot(x_grid, base + y_norm, color=ec, linewidth=0.85, zorder=3 + idx)
        ax.plot([xlim[0], xlim[1]], [base, base], color="#666666", linewidth=0.55, zorder=1.5 + idx)

    ax.axvline(vline_x, color="#222222", linestyle=(0, (4.2, 3.0)), linewidth=0.95, zorder=10)
    ax.set_xlim(xlim)
    ax.set_ylim(-0.02, (n_tracks - 1) * track_gap + 1.06)
    ax.set_yticks([])
    set_biexp_ticks(ax, axis="x", major_vals=major_vals, labels=major_labels,
                    linthresh=linthresh, show_labels=show_labels, fontsize=7.3)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(0.55)
        ax.spines[sp].set_color("#BDBDBD")
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#555555")


def build_figure():
    C = resolve_colors()
    rng = np.random.default_rng(20261226)

    # Exact aspect ratio matching reference 2714 x 1888 = 1.4375
    fig = plt.figure(figsize=(11.5, 8.0), facecolor="#FFFFFF")

    # =======================================================================
    # PANEL H — Two column scatter plots (top-left)
    # =======================================================================
    fig.text(0.018, 0.960, "H", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")

    h1_ax = fig.add_axes([0.105, 0.728, 0.112, 0.175])
    h1_groups = [
        [0.48, 0.54, 0.60, 0.64, 0.72, 0.80, 0.85, 1.48],  # 域1 组A
        [0.54, 0.78, 0.96, 1.15, 1.28, 1.42, 1.62, 1.88],  # 域1 组B
        [0.72, 0.78, 0.84, 0.90, 0.98, 1.04, 1.12, 1.22],  # 域2 组A
        [1.45, 2.22, 3.05, 3.30, 4.02, 4.28, 4.46, 4.98],  # 域2 组B
    ]
    draw_dot_panel(
        h1_ax, h1_groups,
        x_positions=[0.0, 0.45, 1.15, 1.60],
        colors_list=[C["grp_a"], C["grp_b"], C["grp_a"], C["grp_b"]],
        x_labels=([0.225, 1.375], ["域1", "域2"]),
        ylabel="簇1+指标A+\n占主簇比例 (%)",
        ylim=(-0.1, 6.0), yticks=[0, 2, 4, 6],
        pvals=["0.0114", "<0.0001"],
        sig_y=[3.05, 5.42],
        sig_spans=[(0.0, 0.45), (1.15, 1.60)],
        rng_seed=11, dot_size=26, jitter_width=0.10, bar_half=0.145,
        ylabel_fs=8.8, tick_fs=8.4,
    )
    h1_ax.set_xlim(-0.34, 1.94)

    h2_ax = fig.add_axes([0.295, 0.728, 0.112, 0.175])
    h2_groups = [
        [0.45, 0.52, 0.58, 0.65, 0.72, 0.78, 0.86, 1.08],
        [0.52, 0.85, 1.18, 1.48, 1.82, 2.15, 2.55, 3.08],
        [0.72, 0.78, 0.84, 0.90, 0.96, 1.04, 1.18, 1.50],
        [2.05, 2.48, 3.52, 3.68, 3.85, 4.02, 4.95, 6.88],
    ]
    draw_dot_panel(
        h2_ax, h2_groups,
        x_positions=[0.0, 0.45, 1.15, 1.60],
        colors_list=[C["grp_a"], C["grp_b"], C["grp_a"], C["grp_b"]],
        x_labels=([0.225, 1.375], ["域1", "域2"]),
        ylabel="簇1+指标B+\n占主簇比例 (%)",
        ylim=(-0.15, 8.0), yticks=[0, 2, 4, 6, 8],
        pvals=["0.0007", "0.0036"],
        sig_y=[3.95, 7.25],
        sig_spans=[(0.0, 0.45), (1.15, 1.60)],
        rng_seed=12, dot_size=26, jitter_width=0.10, bar_half=0.145,
        ylabel_fs=8.8, tick_fs=8.4,
    )
    h2_ax.set_xlim(-0.34, 1.94)

    # Legend for H (above H2)
    leg_h = [
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["grp_a"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="组A"),
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["grp_b"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="组B"),
    ]
    h2_ax.legend(handles=leg_h, loc="lower center", bbox_to_anchor=(0.45, 1.08),
                 ncol=2, frameon=False, handletextpad=0.28, columnspacing=1.1, fontsize=9.4)

    # =======================================================================
    # PANEL I — Two 2D contour plots + dot plot (top-right)
    # =======================================================================
    fig.text(0.448, 0.960, "I", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")

    lt_i = 250.0
    xlim_i = (biexp(-450, lt_i), biexp(26000, lt_i))
    ylim_i = (biexp(-450, lt_i), biexp(32000, lt_i))

    # Gate box coordinates in biexp space
    gx0, gx1 = biexp(950, lt_i), biexp(12500, lt_i)
    gy0, gy1 = biexp(4000, lt_i), biexp(21000, lt_i)

    i1_ax = fig.add_axes([0.503, 0.728, 0.101, 0.155])
    i2_ax = fig.add_axes([0.608, 0.728, 0.101, 0.155])

    # Shared & sub titles with clean underlines
    fig.text(0.606, 0.930, "主簇样本，域1", ha="center", va="bottom", fontsize=9.2, color="#111111")
    fig.add_artist(mlines.Line2D([0.503, 0.709], [0.923, 0.923], transform=fig.transFigure,
                                 color="#333333", linewidth=0.75))
    fig.text(0.5535, 0.896, "组A", ha="center", va="bottom", fontsize=8.6, color="#111111")
    fig.text(0.6585, 0.896, "组B", ha="center", va="bottom", fontsize=8.6, color="#111111")
    fig.add_artist(mlines.Line2D([0.503, 0.601], [0.890, 0.890], transform=fig.transFigure,
                                 color="#444444", linewidth=0.65))
    fig.add_artist(mlines.Line2D([0.611, 0.709], [0.890, 0.890], transform=fig.transFigure,
                                 color="#444444", linewidth=0.65))

    comps_ia = [
        (0.42, biexp(180, lt_i), biexp(220, lt_i), 0.58, 0.55, 0.15),
        (0.28, biexp(650, lt_i), biexp(300, lt_i), 0.72, 0.45, -0.10),
        (0.18, biexp(400, lt_i), biexp(1200, lt_i), 0.68, 0.75, 0.25),
        (0.08, biexp(220, lt_i), biexp(3200, lt_i), 0.55, 0.75, 0.10),
        (0.04, biexp(1900, lt_i), biexp(6800, lt_i), 0.85, 0.80, 0.18),
    ]
    comps_ib = [
        (0.32, biexp(170, lt_i), biexp(240, lt_i), 0.58, 0.62, 0.10),
        (0.22, biexp(750, lt_i), biexp(340, lt_i), 0.78, 0.48, -0.05),
        (0.24, biexp(450, lt_i), biexp(1500, lt_i), 0.62, 0.82, 0.22),
        (0.12, biexp(350, lt_i), biexp(4800, lt_i), 0.62, 0.72, 0.15),
        (0.10, biexp(2200, lt_i), biexp(8200, lt_i), 0.75, 0.65, 0.20),
    ]
    px_a, py_a = sample_mixture(comps_ia, 14000, rng)
    px_b, py_b = sample_mixture(comps_ib, 14000, rng)

    draw_contour_plot(i1_ax, px_a, py_a, xlim_i, ylim_i, C, n_levels=14, smooth=2.3, outlier_count=620, rng_seed=21)
    draw_contour_plot(i2_ax, px_b, py_b, xlim_i, ylim_i, C, n_levels=14, smooth=2.3, outlier_count=720, rng_seed=22)

    for ax_c, pct in ((i1_ax, "1.69"), (i2_ax, "5.02")):
        rect = mpatches.Rectangle((gx0, gy0), gx1 - gx0, gy1 - gy0,
                                  fill=False, edgecolor="#1A1A1A", linewidth=0.75, zorder=6)
        ax_c.add_patch(rect)
        ax_c.text(gx0 - 0.14, gy1 + 0.08, pct, ha="right", va="top",
                  fontsize=9.0, color="#111111", zorder=7,
                  bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.75, pad=0.6))

    set_biexp_ticks(i1_ax, "x", (0, 1000, 10000), ("0", r"$10^3$", r"$10^4$"), lt_i, True, 8.0)
    set_biexp_ticks(i1_ax, "y", (0, 1000, 10000), ("0", r"$10^3$", r"$10^4$"), lt_i, True, 8.0)
    set_biexp_ticks(i2_ax, "x", (0, 1000, 10000), ("0", r"$10^3$", r"$10^4$"), lt_i, True, 8.0)
    set_biexp_ticks(i2_ax, "y", (0, 1000, 10000), ("", "", ""), lt_i, False, 8.0)
    i2_ax.tick_params(axis="y", which="both", length=2.0)

    # Arrows on I contour axes
    fig.text(0.464, 0.785, "特征1", ha="center", va="center", rotation=90, fontsize=9.4, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.464, 0.816), (0.464, 0.866), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.6,head_width=1.8", linewidth=0.85, color="#222222",
    ))
    fig.text(0.583, 0.690, "特征2", ha="center", va="center", fontsize=9.4, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.610, 0.690), (0.658, 0.690), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.6,head_width=1.8", linewidth=0.85, color="#222222",
    ))

    # I3 dot plot
    i3_ax = fig.add_axes([0.805, 0.728, 0.115, 0.175])
    i3_groups = [
        [1.42, 1.65, 1.88, 2.08, 2.30, 2.65, 3.05, 3.25],
        [2.52, 2.85, 3.22, 3.92, 4.75, 5.20, 5.85, 6.45],
        [2.15, 2.40, 2.62, 2.80, 3.02, 3.20, 3.45, 5.20],
        [4.28, 5.55, 6.25, 7.65, 8.05, 8.40, 8.65, 9.68],
    ]
    draw_dot_panel(
        i3_ax, i3_groups,
        x_positions=[0.0, 0.45, 1.15, 1.60],
        colors_list=[C["grp_a"], C["grp_b"], C["grp_a"], C["grp_b"]],
        x_labels=([0.225, 1.375], ["域1", "域2"]),
        ylabel="簇1+特征2+\n占主簇比例 (%)",
        ylim=(-0.2, 12.0), yticks=[0, 4, 8, 12],
        pvals=["0.0099", "0.0002"],
        sig_y=[7.95, 10.45],
        sig_spans=[(0.0, 0.45), (1.15, 1.60)],
        rng_seed=23, dot_size=26, jitter_width=0.10, bar_half=0.145,
        ylabel_fs=8.8, tick_fs=8.4,
    )
    i3_ax.set_xlim(-0.34, 1.94)
    i3_ax.legend(handles=leg_h, loc="lower center", bbox_to_anchor=(0.45, 1.08),
                 ncol=2, frameon=False, handletextpad=0.28, columnspacing=1.1, fontsize=9.4)

    # =======================================================================
    # PANEL J — Two stacked histograms + dot plot (middle-left)
    # =======================================================================
    fig.text(0.018, 0.645, "J", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.188, 0.614, "簇1+指标B+指标C+，组B，域1", ha="center", va="bottom",
             fontsize=9.2, color="#111111")
    # Line legend below title
    fig.add_artist(mlines.Line2D([0.088, 0.104], [0.594, 0.594], transform=fig.transFigure,
                                 color=C["hist_b_edge"], linewidth=1.2))
    fig.text(0.108, 0.594, "基线", ha="left", va="center", fontsize=8.6, color="#111111")
    fig.add_artist(mlines.Line2D([0.158, 0.174], [0.594, 0.594], transform=fig.transFigure,
                                 color=C["hist_a_edge"], linewidth=1.2))
    fig.text(0.178, 0.594, "簇1+指标B+", ha="left", va="center", fontsize=8.6, color="#111111")

    lt_j = 250.0
    xlim_j = (biexp(-450, lt_j), biexp(26000, lt_j))
    xj = np.linspace(xlim_j[0], xlim_j[1], 320)

    j1_ax = fig.add_axes([0.075, 0.405, 0.112, 0.168])
    j1_base = np.exp(-0.5 * ((xj - biexp(80, lt_j)) / 0.34) ** 2)
    j1_pos = (0.44 * np.exp(-0.5 * ((xj - biexp(260, lt_j)) / 0.35) ** 2)
              + 0.92 * np.exp(-0.5 * ((xj - biexp(1850, lt_j)) / 0.62) ** 2)
              + 0.36 * np.exp(-0.5 * ((xj - biexp(4200, lt_j)) / 0.30) ** 2))
    # Slight realistic histogram ripple
    ripple1 = 1.0 + 0.08 * np.sin(xj * 14.0) * np.exp(-0.5 * ((xj - biexp(1400, lt_j)) / 1.4) ** 2)
    j1_pos = np.clip(j1_pos * ripple1, 0, None)
    draw_stacked_hist(
        j1_ax,
        [(j1_pos, C["hist_a_fill"], C["hist_a_edge"], 0.72),
         (j1_base, C["hist_b_fill"], C["hist_b_edge"], 0.75)],
        xj, xlim_j, vline_x=biexp(450, lt_j),
        major_vals=(0, 1000, 10000), major_labels=("0", r"$10^3$", r"$10^4$"),
        linthresh=lt_j,
    )
    j1_ax.set_ylabel("归一化至峰值", fontsize=8.8, labelpad=4.0, color="#111111")
    fig.text(0.115, 0.367, "指标A", ha="center", va="center", fontsize=8.5, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.138, 0.367), (0.175, 0.367), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.4,head_width=1.7", linewidth=0.8, color="#222222",
    ))

    j2_ax = fig.add_axes([0.203, 0.405, 0.112, 0.168])
    j2_base = np.exp(-0.5 * ((xj - biexp(50, lt_j)) / 0.28) ** 2)
    j2_pos = (0.09 * np.exp(-0.5 * ((xj - biexp(90, lt_j)) / 0.30) ** 2)
              + 0.98 * np.exp(-0.5 * ((xj - biexp(4600, lt_j)) / 0.62) ** 2))
    ripple2 = 1.0 + 0.04 * np.cos(xj * 16.0)
    j2_pos = np.clip(j2_pos * ripple2, 0, None)
    draw_stacked_hist(
        j2_ax,
        [(j2_pos, C["hist_a_fill"], C["hist_a_edge"], 0.72),
         (j2_base, C["hist_b_fill"], C["hist_b_edge"], 0.75)],
        xj, xlim_j, vline_x=biexp(1000, lt_j),
        major_vals=(0, 1000, 10000), major_labels=("0", r"$10^3$", r"$10^4$"),
        linthresh=lt_j,
    )
    fig.text(0.244, 0.367, "特征2", ha="center", va="center", fontsize=8.5, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.267, 0.367), (0.304, 0.367), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.4,head_width=1.7", linewidth=0.8, color="#222222",
    ))

    # J3 dot plot
    j3_ax = fig.add_axes([0.391, 0.405, 0.078, 0.175])
    j3_groups = [
        [62.4, 63.8, 64.9, 65.8, 66.9],
        [89.0, 89.6, 90.2, 90.7, 91.2],
    ]
    draw_dot_panel(
        j3_ax, j3_groups,
        x_positions=[0.0, 0.68],
        colors_list=[C["grp_b"], C["grp_b"]],
        x_labels=([0.0, 0.68], ["指标A+", "特征2+"]),
        ylabel="簇1+指标B+\n子簇占比 (%)",
        ylim=(0, 100), yticks=[0, 20, 40, 60, 80, 100],
        pvals=["<0.0001"],
        sig_y=[96.5],
        sig_spans=[(0.0, 0.68)],
        rng_seed=31, dot_size=28, jitter_width=0.22, bar_half=0.22,
        xlabel_rot=42, ylabel_fs=8.8, tick_fs=8.2,
    )
    j3_ax.set_xlim(-0.42, 1.10)

    # =======================================================================
    # PANEL K — Two quadrant contour plots + dot plot (middle-right)
    # =======================================================================
    fig.text(0.506, 0.645, "K", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")

    lt_k = 250.0
    xlim_k = (biexp(-450, lt_k), biexp(6500, lt_k))
    ylim_k = (biexp(-450, lt_k), biexp(32000, lt_k))
    qx = biexp(650, lt_k)
    qy = biexp(1200, lt_k)

    k1_ax = fig.add_axes([0.556, 0.405, 0.101, 0.156])
    k2_ax = fig.add_axes([0.661, 0.405, 0.101, 0.156])

    fig.text(0.659, 0.608, "簇1+，组B，域1", ha="center", va="bottom", fontsize=9.2, color="#111111")
    fig.add_artist(mlines.Line2D([0.556, 0.762], [0.601, 0.601], transform=fig.transFigure,
                                 color="#333333", linewidth=0.75))
    fig.text(0.6065, 0.573, "指标C+", ha="center", va="bottom", fontsize=8.6, color="#111111")
    fig.text(0.7115, 0.573, "指标D+", ha="center", va="bottom", fontsize=8.6, color="#111111")
    fig.add_artist(mlines.Line2D([0.556, 0.654], [0.567, 0.567], transform=fig.transFigure,
                                 color="#444444", linewidth=0.65))
    fig.add_artist(mlines.Line2D([0.664, 0.762], [0.567, 0.567], transform=fig.transFigure,
                                 color="#444444", linewidth=0.65))

    comps_kc = [
        (0.40, biexp(120, lt_k), biexp(3600, lt_k), 0.42, 0.78, -0.08),
        (0.29, biexp(150, lt_k), biexp(180, lt_k), 0.45, 0.34, 0.05),
        (0.26, biexp(1200, lt_k), biexp(200, lt_k), 0.75, 0.34, -0.05),
        (0.05, biexp(1100, lt_k), biexp(2600, lt_k), 0.58, 0.70, 0.10),
    ]
    comps_kd = [
        (0.34, biexp(130, lt_k), biexp(3100, lt_k), 0.44, 0.74, -0.05),
        (0.42, biexp(170, lt_k), biexp(180, lt_k), 0.48, 0.38, 0.05),
        (0.22, biexp(1350, lt_k), biexp(180, lt_k), 0.72, 0.38, 0.02),
        (0.02, biexp(1050, lt_k), biexp(2400, lt_k), 0.52, 0.60, 0.05),
    ]
    kx1, ky1 = sample_mixture(comps_kc, 14000, rng)
    kx2, ky2 = sample_mixture(comps_kd, 14000, rng)

    draw_contour_plot(k1_ax, kx1, ky1, xlim_k, ylim_k, C, n_levels=14, smooth=2.3, outlier_count=680, rng_seed=41)
    draw_contour_plot(k2_ax, kx2, ky2, xlim_k, ylim_k, C, n_levels=14, smooth=2.3, outlier_count=620, rng_seed=42)

    q_labels_list = [
        ("39.7", "5.30", "28.8", "26.2"),
        ("33.7", "2.09", "42.4", "21.8"),
    ]
    for ax_c, (tl, tr, bl, br) in zip((k1_ax, k2_ax), q_labels_list):
        ax_c.axvline(qx, color="#222222", linewidth=0.72, zorder=5)
        ax_c.axhline(qy, color="#222222", linewidth=0.72, zorder=5)
        bb = dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.72, pad=0.55)
        ax_c.text(0.04, 0.96, tl, transform=ax_c.transAxes, ha="left", va="top", fontsize=8.4, color="#111111", zorder=7, bbox=bb)
        ax_c.text(0.96, 0.96, tr, transform=ax_c.transAxes, ha="right", va="top", fontsize=8.4, color="#111111", zorder=7, bbox=bb)
        ax_c.text(0.04, 0.04, bl, transform=ax_c.transAxes, ha="left", va="bottom", fontsize=8.4, color="#111111", zorder=7, bbox=bb)
        ax_c.text(0.96, 0.04, br, transform=ax_c.transAxes, ha="right", va="bottom", fontsize=8.4, color="#111111", zorder=7, bbox=bb)

    set_biexp_ticks(k1_ax, "x", (0, 1000), ("0", r"$10^3$"), lt_k, True, 8.0)
    set_biexp_ticks(k1_ax, "y", (0, 1000, 10000), ("0", r"$10^3$", r"$10^4$"), lt_k, True, 8.0)
    set_biexp_ticks(k2_ax, "x", (0, 1000), ("0", r"$10^3$"), lt_k, True, 8.0)
    set_biexp_ticks(k2_ax, "y", (0, 1000, 10000), ("", "", ""), lt_k, False, 8.0)
    k2_ax.tick_params(axis="y", which="both", length=2.0)

    fig.text(0.520, 0.460, "特征2", ha="center", va="center", rotation=90, fontsize=9.4, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.520, 0.490), (0.520, 0.540), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.6,head_width=1.8", linewidth=0.85, color="#222222",
    ))
    fig.text(0.635, 0.368, "指标E", ha="center", va="center", fontsize=9.4, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.662, 0.368), (0.710, 0.368), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.6,head_width=1.8", linewidth=0.85, color="#222222",
    ))

    # K3 dot plot
    k3_ax = fig.add_axes([0.855, 0.405, 0.112, 0.175])
    k3_groups = [
        [25.6, 26.8, 27.6, 28.4, 29.1],
        [39.2, 41.4, 43.2, 44.8, 46.5],
        [24.8, 32.5, 34.4, 37.8, 44.8],
        [25.2, 27.4, 36.2, 38.8, 43.6],
    ]
    draw_dot_panel(
        k3_ax, k3_groups,
        x_positions=[0.0, 0.45, 1.15, 1.60],
        colors_list=[C["grp_a"], C["grp_b"], C["grp_a"], C["grp_b"]],
        x_labels=([0.225, 1.375], ["指标C+", "指标D+"]),
        ylabel="簇1+子簇\n占比 (%)",
        ylim=(0, 50), yticks=[0, 10, 20, 30, 40, 50],
        pvals=["<0.0001", "0.4441"],
        sig_y=[49.5, 49.5],
        sig_spans=[(0.0, 0.45), (1.15, 1.60)],
        rng_seed=43, dot_size=26, jitter_width=0.10, bar_half=0.145,
        ylabel_fs=8.8, tick_fs=8.2,
    )
    k3_ax.set_xlim(-0.34, 1.94)
    leg_k = [
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["grp_a"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="指标E+"),
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["grp_b"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="特征2+"),
    ]
    k3_ax.legend(handles=leg_k, loc="lower center", bbox_to_anchor=(0.38, 1.09),
                 ncol=2, frameon=False, handletextpad=0.28, columnspacing=1.0, fontsize=9.2)

    # =======================================================================
    # PANEL L — 3-track stacked histogram + dot plot (bottom-left)
    # =======================================================================
    fig.text(0.018, 0.308, "L", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")

    lt_l = 250.0
    xlim_l = (biexp(-450, lt_l), biexp(9500, lt_l))
    xl = np.linspace(xlim_l[0], xlim_l[1], 320)

    l1_ax = fig.add_axes([0.075, 0.088, 0.112, 0.158])
    l1_base = np.exp(-0.5 * ((xl - biexp(850, lt_l)) / 0.56) ** 2)
    l1_mid = (0.95 * np.exp(-0.5 * ((xl - biexp(160, lt_l)) / 0.42) ** 2)
              + 0.45 * np.exp(-0.5 * ((xl - biexp(850, lt_l)) / 0.55) ** 2))
    l1_top = (0.96 * np.exp(-0.5 * ((xl - biexp(90, lt_l)) / 0.30) ** 2)
              + 0.12 * np.exp(-0.5 * ((xl - biexp(600, lt_l)) / 0.50) ** 2))
    draw_stacked_hist(
        l1_ax,
        [(l1_base, C["hist_b_fill"], C["hist_b_edge"], 0.72),
         (l1_mid, C["hist_g_fill"], C["hist_g_edge"], 0.78),
         (l1_top, C["hist_a_fill"], C["hist_a_edge"], 0.78)],
        xl, xlim_l, vline_x=biexp(420, lt_l),
        major_vals=(0, 1000), major_labels=("0", r"$10^3$"),
        linthresh=lt_l, track_gap=1.02,
    )
    l1_ax.set_ylabel("归一化至峰值", fontsize=8.8, labelpad=4.0, color="#111111")
    fig.text(0.114, 0.048, "指标E", ha="center", va="center", fontsize=8.5, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.137, 0.048), (0.174, 0.048), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.4,head_width=1.7", linewidth=0.8, color="#222222",
    ))

    # 3-line legend above L1
    for yy, col_l, txt_l in (
        (0.295, C["hist_a_edge"], "簇1+特征2+"),
        (0.275, C["hist_g_edge"], "簇1+特征2-"),
        (0.255, C["hist_b_edge"], "基线"),
    ):
        fig.add_artist(mlines.Line2D([0.072, 0.085], [yy, yy], transform=fig.transFigure,
                                     color=col_l, linewidth=1.25))
        fig.text(0.089, yy, txt_l, ha="left", va="center", fontsize=8.3, color="#111111")

    # L2 dot plot
    l2_ax = fig.add_axes([0.268, 0.088, 0.112, 0.158])
    l2_groups = [
        [5.10, 5.42, 5.58, 5.72, 5.88],
        [1.56, 1.62, 1.68, 1.72, 1.79],
        [3.92, 4.18, 4.40, 4.55, 4.72],
        [1.12, 1.24, 1.32, 1.40, 1.52],
    ]
    draw_dot_panel(
        l2_ax, l2_groups,
        x_positions=[0.0, 0.45, 1.15, 1.60],
        colors_list=[C["green"], C["grp_b"], C["green"], C["grp_b"]],
        x_labels=([0.225, 1.375], ["指标C+", "指标D+"]),
        ylabel="指标E (均值×100)",
        ylim=(-0.1, 8.0), yticks=[0, 2, 4, 6, 8],
        pvals=["<0.0001", "<0.0001"],
        sig_y=[6.35, 6.35],
        sig_spans=[(0.0, 0.45), (1.15, 1.60)],
        rng_seed=51, dot_size=26, jitter_width=0.10, bar_half=0.145,
        ylabel_fs=8.8, tick_fs=8.4,
    )
    l2_ax.set_xlim(-0.34, 1.94)
    leg_l = [
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["green"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="簇1+特征2-"),
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["grp_b"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="簇1+特征2+"),
    ]
    l2_ax.legend(handles=leg_l, loc="lower center", bbox_to_anchor=(0.48, 1.04),
                 ncol=1, frameon=False, handletextpad=0.35, labelspacing=0.28, fontsize=9.0)

    # =======================================================================
    # PANEL M — 3-track stacked histogram + dot plot (bottom-right)
    # =======================================================================
    fig.text(0.448, 0.308, "M", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")

    lt_m = 250.0
    xlim_m = (biexp(-550, lt_m), biexp(26000, lt_m))
    xm = np.linspace(xlim_m[0], xlim_m[1], 320)

    m1_ax = fig.add_axes([0.502, 0.088, 0.112, 0.158])
    m1_base = np.exp(-0.5 * ((xm - biexp(650, lt_m)) / 0.42) ** 2)
    m1_mid = np.exp(-0.5 * ((xm - biexp(880, lt_m)) / 0.56) ** 2)
    m1_top = np.exp(-0.5 * ((xm - biexp(2650, lt_m)) / 0.72) ** 2)
    draw_stacked_hist(
        m1_ax,
        [(m1_base, C["hist_b_fill"], C["hist_b_edge"], 0.72),
         (m1_mid, C["hist_m_fill"], C["hist_m_edge"], 0.78),
         (m1_top, C["hist_a_fill"], C["hist_a_edge"], 0.75)],
        xm, xlim_m, vline_x=biexp(650, lt_m),
        major_vals=(0, 1000, 10000), major_labels=("0", r"$10^3$", r"$10^4$"),
        linthresh=lt_m, track_gap=1.02,
    )
    m1_ax.set_ylabel("归一化至峰值", fontsize=8.8, labelpad=4.0, color="#111111")
    fig.text(0.542, 0.048, "指标F", ha="center", va="center", fontsize=8.5, color="#111111")
    fig.add_artist(mpatches.FancyArrowPatch(
        (0.565, 0.048), (0.602, 0.048), transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.4,head_width=1.7", linewidth=0.8, color="#222222",
    ))

    for yy, col_m, txt_m in (
        (0.295, C["hist_a_edge"], "簇1+特征2+"),
        (0.275, C["hist_m_edge"], "簇1+指标E+"),
        (0.255, C["hist_b_edge"], "基线"),
    ):
        fig.add_artist(mlines.Line2D([0.499, 0.512], [yy, yy], transform=fig.transFigure,
                                     color=col_m, linewidth=1.25))
        fig.text(0.516, yy, txt_m, ha="left", va="center", fontsize=8.3, color="#111111")

    # M2 dot plot
    m2_ax = fig.add_axes([0.692, 0.088, 0.112, 0.158])
    m2_groups = [
        [0.81, 0.84, 0.86, 0.88, 0.91],
        [1.56, 1.60, 1.65, 1.72, 1.78],
        [1.42, 1.50, 1.62, 1.75, 1.92],
        [2.52, 2.68, 2.98, 3.28, 3.52],
    ]
    draw_dot_panel(
        m2_ax, m2_groups,
        x_positions=[0.0, 0.45, 1.15, 1.60],
        colors_list=[C["grp_a"], C["grp_b"], C["grp_a"], C["grp_b"]],
        x_labels=([0.225, 1.375], ["指标C+", "指标D+"]),
        ylabel="指标F (均值×1000)",
        ylim=(0, 4.0), yticks=[0, 1, 2, 3, 4],
        pvals=["<0.0001", "0.0003"],
        sig_y=[3.88, 3.88],
        sig_spans=[(0.0, 0.45), (1.15, 1.60)],
        rng_seed=61, dot_size=26, jitter_width=0.10, bar_half=0.145,
        ylabel_fs=8.8, tick_fs=8.4,
    )
    m2_ax.set_xlim(-0.34, 1.94)
    leg_m = [
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["grp_a"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="簇1+指标E+"),
        mlines.Line2D([], [], marker="o", linestyle="None", markersize=5.2,
                      markerfacecolor=C["grp_b"], markeredgecolor="#1A1A1A", markeredgewidth=0.75, label="簇1+特征2+"),
    ]
    m2_ax.legend(handles=leg_m, loc="center left", bbox_to_anchor=(1.04, 0.78),
                 ncol=1, frameon=False, handletextpad=0.35, labelspacing=0.38, fontsize=9.0)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
