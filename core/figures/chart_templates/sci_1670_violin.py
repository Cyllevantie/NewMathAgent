import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
from scipy.stats import gaussian_kde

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


def resolve_group_colors():
    """Return 3 discrete colors: default matches reference 1:1, recolor mode uses theme palette."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [mcolors.to_hex(cmap(v)) for v in (0.18, 0.52, 0.86)], True
    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = ["#E64B35", "#4DBBD5", "#00A087"]
        return [pal[2], pal[1], pal[0]], True
    return ["#FFFFFF", "#1565B1", "#AD3A34"], False


def simulate_zero_inflated(rng, n_total, p_zero, pos_mean, pos_std, pos_min, pos_max,
                           sec_weight=0.0, sec_mean=0.0, sec_std=0.2):
    """Generate synthetic zero-inflated continuous data matching Seurat-style distributions."""
    n_zero = int(round(n_total * p_zero))
    n_pos = max(1, n_total - n_zero)
    if sec_weight > 0.0:
        n_sec = int(round(n_pos * sec_weight))
        n_main = max(1, n_pos - n_sec)
        pos_main = rng.normal(pos_mean, pos_std, size=n_main * 3)
        pos_sec = rng.normal(sec_mean, sec_std, size=n_sec * 3)
        pos_main = pos_main[(pos_main >= pos_min) & (pos_main <= pos_max)]
        pos_sec = pos_sec[(pos_sec >= pos_min) & (pos_sec <= pos_max)]
        while pos_main.size < n_main:
            extra = rng.normal(pos_mean, pos_std, size=n_main)
            pos_main = np.concatenate([pos_main, extra[(extra >= pos_min) & (extra <= pos_max)]])
        while pos_sec.size < n_sec:
            extra = rng.normal(sec_mean, sec_std, size=n_sec)
            pos_sec = np.concatenate([pos_sec, extra[(extra >= pos_min) & (extra <= pos_max)]])
        pos = np.concatenate([pos_main[:n_main], pos_sec[:n_sec]])
    else:
        pos = rng.normal(pos_mean, pos_std, size=n_pos * 3)
        pos = pos[(pos >= pos_min) & (pos <= pos_max)]
        while pos.size < n_pos:
            extra = rng.normal(pos_mean, pos_std, size=n_pos)
            pos = np.concatenate([pos, extra[(extra >= pos_min) & (extra <= pos_max)]])
        pos = pos[:n_pos]

    zeros = np.zeros(n_zero, dtype=float)
    return np.concatenate([zeros, pos]), pos


def draw_seurat_violin(ax, center_x, values, pos_values, color, rng, half_width=0.155,
                       bw_adjust=0.85, max_pts=360, pt_size=2.05, edge_lw=0.72,
                       jitter_scale=0.76, force_flat=False, stem_top=None):
    """Draw a zero-inflated KDE violin with a flat y=0 base and jittered positive points."""
    if force_flat or values.size < 4 or np.all(values == 0):
        # Ultra-zero-inflated flat base with thin vertical stem matching reference
        ax.plot([center_x - half_width * 0.96, center_x + half_width * 0.96], [0, 0],
                color="#111111", lw=edge_lw * 1.15, zorder=2, solid_capstyle="butt")
        top_y = float(stem_top) if stem_top is not None else float(np.max(values))
        if top_y > 0.02:
            ax.plot([center_x, center_x], [0, top_y], color="#111111", lw=edge_lw * 0.85, zorder=2)
    else:
        v_max = float(stem_top) if stem_top is not None else float(np.max(values))
        grid = np.linspace(0.0, v_max, 240)
        # Small jitter only for KDE numerical stability on zero-heavy arrays
        vals_for_kde = values.copy()
        if np.std(vals_for_kde) < 1e-6:
            vals_for_kde = vals_for_kde + rng.normal(0, 1e-3, size=vals_for_kde.size)
        kde = gaussian_kde(vals_for_kde)
        kde.set_bandwidth(bw_method=kde.factor * bw_adjust)
        dens = kde(grid)
        # Ensure sharp baseline at y = 0 and tapering tip at v_max
        dens_max = float(np.max(dens)) if np.max(dens) > 0 else 1.0
        w = (dens / dens_max) * half_width
        w[-1] = 0.0
        # Slight floor at y=0 so the filled base connects cleanly
        y_poly = np.concatenate([grid, grid[::-1]])
        x_poly = np.concatenate([center_x - w, center_x + w[::-1]])
        ax.fill(x_poly, y_poly, facecolor=color, edgecolor="#111111",
                linewidth=edge_lw, zorder=2, joinstyle="round")
        # Crisp baseline stroke along y=0
        ax.plot([center_x - w[0], center_x + w[0]], [0, 0],
                color="#111111", lw=edge_lw, zorder=2.1, solid_capstyle="butt")

    # Overlay black jittered dots for positive observations
    if pos_values.size > 0:
        if pos_values.size > max_pts:
            idx = rng.choice(pos_values.size, size=max_pts, replace=False)
            pts = pos_values[idx]
        else:
            pts = pos_values
        jitter_x = rng.uniform(-half_width * jitter_scale, half_width * jitter_scale, size=pts.size)
        # Slight density-aware horizontal narrowing near extremes looks very natural
        ax.scatter(
            center_x + jitter_x,
            pts,
            s=pt_size,
            color="#0A0A0A",
            edgecolors="none",
            alpha=0.98,
            zorder=3,
            rasterized=False,
        )


def build_panel_specs():
    """Specification matching the visual density, zero-inflation, and shape of both panels."""
    # Each tuple: (n_total, p_zero, pos_mean, pos_std, pos_min, pos_max, sec_w, sec_m, sec_s, force_flat, stem_top, bw_adj, max_pts, jitter_s)
    panel_a = {
        "title": "指标 A",
        "ylim": (-0.08, 4.22),
        "yticks": [0, 1, 2, 3, 4],
        "pvals": {
            0: ("<", "0.001"),
            1: ("<", "0.001"),
            2: ("<", "0.001"),
            3: ("<", "0.001"),
            4: ("<", "0.001"),
        },
        "groups": [
            # Group 0: 初始簇
            [
                (1600, 0.84, 1.62, 0.36, 0.55, 2.95, 0.14, 2.25, 0.28, True, 3.00, 0.85, 500, 0.88),
                (1500, 0.84, 1.56, 0.34, 0.65, 2.75, 0.12, 2.15, 0.28, True, 2.72, 0.85, 460, 0.88),
                (760,  0.33, 1.80, 0.56, 0.55, 3.95, 0.20, 1.32, 0.26, False, 4.02, 0.68, 560, 0.90),
            ],
            # Group 1: 激活簇
            [
                (520, 0.94, 1.65, 0.48, 0.65, 2.78, 0.0, 0.0, 0.0, True, 2.78, 0.85, 32, 0.82),
                (450, 0.98, 1.35, 0.35, 0.85, 2.05, 0.0, 0.0, 0.0, True, 2.05, 0.85, 10, 0.65),
                (230, 0.56, 1.58, 0.55, 0.50, 3.20, 0.18, 2.22, 0.35, False, 3.22, 0.78, 82, 0.58),
            ],
            # Group 2: 早期枢纽簇
            [
                (420, 0.94, 1.22, 0.30, 0.62, 2.02, 0.0, 0.0, 0.0, True, 2.02, 0.85, 24, 0.84),
                (400, 0.94, 1.18, 0.24, 0.72, 1.60, 0.0, 0.0, 0.0, True, 1.60, 0.85, 22, 0.82),
                (260, 0.62, 1.36, 0.38, 0.48, 2.45, 0.15, 1.85, 0.25, False, 2.45, 0.76, 86, 0.64),
            ],
            # Group 3: 晚期枢纽簇
            [
                (380, 0.78, 1.05, 0.36, 0.38, 2.42, 0.0, 0.0, 0.0, False, 2.42, 0.74, 68, 0.82),
                (360, 0.80, 0.98, 0.32, 0.38, 1.85, 0.0, 0.0, 0.0, False, 1.85, 0.74, 58, 0.80),
                (280, 0.40, 1.48, 0.46, 0.45, 3.05, 0.16, 2.08, 0.35, False, 3.05, 0.74, 138, 0.68),
            ],
            # Group 4: 留存簇
            [
                (520, 0.82, 1.18, 0.33, 0.42, 1.92, 0.0, 0.0, 0.0, True, 1.92, 0.85, 88, 0.88),
                (510, 0.82, 1.22, 0.34, 0.45, 1.88, 0.0, 0.0, 0.0, True, 1.88, 0.85, 86, 0.88),
                (310, 0.46, 1.48, 0.48, 0.45, 2.88, 0.18, 1.98, 0.32, False, 2.88, 0.74, 140, 0.74),
            ],
            # Group 5: 终态簇
            [
                (420, 0.93, 0.65, 0.32, 0.18, 1.42, 0.0, 0.0, 0.0, True, 1.42, 0.85, 26, 0.86),
                (420, 0.92, 0.68, 0.34, 0.18, 1.48, 0.0, 0.0, 0.0, True, 1.48, 0.85, 28, 0.84),
                (280, 0.72, 0.56, 0.34, 0.15, 2.00, 0.10, 1.20, 0.32, False, 2.00, 0.70, 56, 0.82),
            ],
        ],
    }

    panel_b = {
        "title": "指标 B",
        "ylim": (-0.07, 3.48),
        "yticks": [0, 1, 2, 3],
        "pvals": {
            0: ("=", "0.0053"),
            2: ("=", "0.047"),
            5: ("<", "0.001"),
        },
        "groups": [
            # Group 0: 初始簇
            [
                (1500, 0.76, 1.72, 0.42, 0.78, 3.18, 0.12, 2.35, 0.30, True, 3.22, 0.85, 520, 0.74),
                (1450, 0.78, 1.68, 0.40, 0.72, 3.25, 0.12, 2.28, 0.32, True, 3.30, 0.85, 490, 0.74),
                (750,  0.80, 1.48, 0.36, 0.65, 2.52, 0.10, 1.98, 0.25, True, 2.54, 0.85, 280, 0.74),
            ],
            # Group 1: 激活簇
            [
                (540, 0.72, 1.72, 0.34, 1.02, 2.86, 0.14, 2.25, 0.28, False, 2.86, 0.72, 128, 0.64),
                (500, 0.73, 1.68, 0.35, 1.00, 2.82, 0.10, 2.18, 0.28, False, 2.84, 0.72, 120, 0.64),
                (440, 0.70, 1.78, 0.38, 0.98, 2.70, 0.16, 2.26, 0.24, False, 2.70, 0.72, 130, 0.62),
            ],
            # Group 2: 早期枢纽簇
            [
                (480, 0.78, 1.46, 0.38, 0.62, 2.54, 0.14, 1.96, 0.28, False, 2.54, 0.74, 96, 0.62),
                (420, 0.82, 1.18, 0.32, 0.45, 1.95, 0.0, 0.0, 0.0, False, 1.95, 0.74, 68, 0.60),
                (380, 0.80, 1.24, 0.34, 0.48, 2.22, 0.12, 1.68, 0.26, False, 2.24, 0.74, 72, 0.62),
            ],
            # Group 3: 晚期枢纽簇
            [
                (410, 0.80, 1.18, 0.35, 0.45, 2.02, 0.0, 0.0, 0.0, False, 2.02, 0.74, 72, 0.62),
                (390, 0.81, 1.08, 0.34, 0.38, 1.90, 0.0, 0.0, 0.0, False, 1.90, 0.74, 66, 0.62),
                (310, 0.78, 0.78, 0.25, 0.28, 1.25, 0.0, 0.0, 0.0, False, 1.25, 0.80, 52, 0.62),
            ],
            # Group 4: 留存簇
            [
                (490, 0.78, 1.38, 0.42, 0.45, 2.48, 0.10, 1.95, 0.26, False, 2.48, 0.74, 92, 0.66),
                (460, 0.79, 1.22, 0.38, 0.42, 2.25, 0.10, 1.78, 0.25, False, 2.25, 0.74, 86, 0.64),
                (420, 0.77, 1.28, 0.36, 0.42, 2.32, 0.12, 1.82, 0.25, False, 2.32, 0.74, 94, 0.64),
            ],
            # Group 5: 终态簇
            [
                (430, 0.94, 0.82, 0.40, 0.20, 1.75, 0.0, 0.0, 0.0, True, 0.02, 0.85, 26, 0.86),
                (420, 0.93, 0.62, 0.30, 0.20, 1.40, 0.0, 0.0, 0.0, True, 1.40, 0.85, 26, 0.72),
                (340, 0.81, 0.50, 0.20, 0.18, 1.15, 0.0, 0.0, 0.0, False, 1.15, 0.74, 64, 0.66),
            ],
        ],
    }

    return [panel_a, panel_b]


def main():
    rng = np.random.default_rng(20260922)
    group_colors, is_recolor = resolve_group_colors()
    group_labels = ["基准工况", "扰动工况", "极端工况"]
    cat_labels = ["初始簇", "激活簇", "早期\n枢纽簇", "晚期\n枢纽簇", "留存簇", "终态簇"]

    fig, axes = plt.subplots(1, 2, figsize=(11.58, 6.70), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.105, right=0.960, bottom=0.285, top=0.695, wspace=0.130)

    # Offsets for the 3 violins within each category
    offsets = [-0.312, 0.0, 0.312]
    half_w = 0.155
    panels = build_panel_specs()

    for ax_idx, (ax, spec) in enumerate(zip(axes, panels)):
        ax.set_facecolor("#FFFFFF")
        y_lo, y_hi = spec["ylim"]

        for g_idx, g_specs in enumerate(spec["groups"]):
            for c_idx, cfg in enumerate(g_specs):
                (n_total, p_zero, pos_mean, pos_std, pos_min, pos_max,
                 sec_w, sec_m, sec_s, force_flat, stem_top, bw_adj,
                 max_pts, jitter_s) = cfg
                vals, pos_vals = simulate_zero_inflated(
                    rng, n_total, p_zero, pos_mean, pos_std, pos_min, pos_max,
                    sec_weight=sec_w, sec_mean=sec_m, sec_std=sec_s,
                )
                cx = g_idx + offsets[c_idx]
                draw_seurat_violin(
                    ax,
                    cx,
                    vals,
                    pos_vals,
                    color=group_colors[c_idx],
                    rng=rng,
                    half_width=half_w,
                    bw_adjust=bw_adj,
                    max_pts=max_pts,
                    pt_size=2.05,
                    edge_lw=0.72,
                    jitter_scale=jitter_s,
                    force_flat=force_flat,
                    stem_top=stem_top,
                )

            # Vertical dashed separators between categories
            if g_idx < len(spec["groups"]) - 1:
                ax.plot(
                    [g_idx + 0.5, g_idx + 0.5],
                    [0.0, y_hi * 0.995],
                    color="#111111",
                    linestyle=(0, (4.2, 2.8)),
                    linewidth=1.35,
                    zorder=1,
                )

            # P-value annotation with clean horizontal underline
            if g_idx in spec["pvals"]:
                op, pval_str = spec["pvals"][g_idx]
                y_text_axes = 1.095
                ax.text(
                    g_idx,
                    y_text_axes,
                    f"P {op}\n{pval_str}",
                    transform=ax.get_xaxis_transform(),
                    ha="center",
                    va="bottom",
                    fontsize=13.5,
                    color="#111111",
                    linespacing=1.18,
                    clip_on=False,
                )
                ax.plot(
                    [g_idx - 0.36, g_idx + 0.36],
                    [1.076, 1.076],
                    transform=ax.get_xaxis_transform(),
                    color="#111111",
                    linewidth=1.20,
                    clip_on=False,
                    solid_capstyle="butt",
                )

        # Panel title above P-values
        ax.text(
            0.5,
            1.355,
            spec["title"],
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=16.2,
            fontweight="semibold",
            color="#111111",
            clip_on=False,
        )

        ax.set_xlim(-0.52, 5.52)
        ax.set_ylim(y_lo, y_hi)
        ax.set_xticks(np.arange(len(cat_labels)))
        ax.set_xticklabels(cat_labels, rotation=90, ha="center", va="top", fontsize=13.5, color="#111111")
        ax.tick_params(axis="x", which="both", length=0, pad=9)

        ax.set_yticks(spec["yticks"])
        ax.set_yticklabels([str(t) for t in spec["yticks"]], fontsize=13.2, color="#111111")
        ax.tick_params(axis="y", which="both", direction="out", length=4.5, width=0.95, color="#111111", pad=5)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["left"].set_color("#111111")
        ax.spines["left"].set_bounds(y_lo, y_hi * 0.995)

        if ax_idx == 0:
            ax.set_ylabel("指标水平", fontsize=16.0, color="#111111", labelpad=13)

    # Bottom centered legend matching original square swatches
    legend_handles = [
        Patch(facecolor=group_colors[i], edgecolor="#111111", linewidth=0.95, label=group_labels[i])
        for i in range(3)
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.535, 0.025),
        ncol=3,
        frameon=False,
        handlelength=1.25,
        handleheight=1.25,
        handletextpad=0.68,
        columnspacing=2.15,
        fontsize=14.4,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


if __name__ == "__main__":
    main()
