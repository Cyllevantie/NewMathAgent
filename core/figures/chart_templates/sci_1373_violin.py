import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from scipy.stats import gaussian_kde

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken_hex(hex_color: str, factor: float = 0.48) -> tuple:
    rgb = matplotlib.colors.to_rgb(hex_color)
    return tuple(max(0.0, min(1.0, c * factor)) for c in rgb)


def _resolve_colors():
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = pal + ["#3B73A5", "#D95F5F"]
        fills = [pal[0], pal[1]]
        edges = [_darken_hex(pal[0], 0.45), _darken_hex(pal[1], 0.45)]
        dot_colors = [_darken_hex(pal[0], 0.35), _darken_hex(pal[1], 0.35)]
        box_edges = [_darken_hex(pal[0], 0.38), _darken_hex(pal[1], 0.38)]
        return fills, edges, dot_colors, box_edges

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0 = matplotlib.colors.to_hex(cmap(0.28))
        c1 = matplotlib.colors.to_hex(cmap(0.72))
        return (
            [c0, c1],
            [_darken_hex(c0, 0.45), _darken_hex(c1, 0.45)],
            [_darken_hex(c0, 0.35), _darken_hex(c1, 0.35)],
            [_darken_hex(c0, 0.38), _darken_hex(c1, 0.38)],
        )

    # Exact default reference palette from d08916 swatches
    return (
        ["#CADAEE", "#CADAEE"],
        ["#353535", "#353535"],
        ["#353535", "#353535"],
        ["#353535", "#353535"],
    )


def _generate_data():
    rng = np.random.default_rng(2026089)

    # Group 0 ("通道B"): pear-shaped right-skewed distribution matching Q1≈0.112, med≈0.150, Q3≈0.203,
    # widest KDE peak near 0.132, range [0.028, 0.422].
    n_core = 156
    g0_main = rng.normal(loc=0.132, scale=0.036, size=int(n_core * 0.68))
    g0_mid = rng.normal(loc=0.192, scale=0.044, size=int(n_core * 0.24))
    g0_upper = rng.normal(loc=0.278, scale=0.045, size=n_core - int(n_core * 0.68) - int(n_core * 0.24))
    g0_low_tail = np.array([
        0.028, 0.032, 0.037, 0.041, 0.045, 0.048, 0.052, 0.055,
        0.058, 0.059, 0.060, 0.061, 0.062,
    ])
    g0_hi_tail = np.array([
        0.315, 0.326, 0.331, 0.343, 0.352, 0.362, 0.371,
        0.381, 0.384, 0.395, 0.422,
    ])
    g0 = np.concatenate([g0_main, g0_mid, g0_upper, g0_low_tail, g0_hi_tail])
    g0 = np.clip(g0, 0.028, 0.422)

    # Group 1 ("参考对照"): flat compact distribution matching Q1≈0.030, med≈0.039, Q3≈0.052,
    # widest KDE peak near 0.038, range [0.015, 0.090].
    n1_core = 152
    g1_main = rng.normal(loc=0.038, scale=0.010, size=int(n1_core * 0.72))
    g1_mid = rng.normal(loc=0.053, scale=0.010, size=n1_core - int(n1_core * 0.72))
    g1_low_tail = np.array([
        0.015, 0.0155, 0.016, 0.0165, 0.017, 0.0175, 0.018, 0.0185,
        0.019, 0.020, 0.021, 0.023,
    ])
    g1_hi_tail = np.array([
        0.068, 0.070, 0.073, 0.075, 0.076, 0.078, 0.079,
        0.080, 0.081, 0.082, 0.084, 0.086, 0.088, 0.090,
    ])
    g1 = np.concatenate([g1_main, g1_mid, g1_low_tail, g1_hi_tail])
    g1 = np.clip(g1, 0.015, 0.090)

    return [g0, g1], [
        (g0_low_tail, g0_hi_tail),
        (g1_low_tail, g1_hi_tail),
    ]


def _draw_violin_box(ax, xpos, values, tail_pair, fill_color, edge_color, dot_color, box_edge, rng):
    vmin, vmax = float(np.min(values)), float(np.max(values))
    q1, med, q3 = np.percentile(values, [25, 50, 75])
    iqr = q3 - q1

    # Adjust KDE bandwidth slightly per group to match the crisp Nat Methods violin silhouettes
    bw = 0.42 if xpos == 0 else 0.42
    kde = gaussian_kde(values, bw_method=bw)
    ys = np.linspace(vmin, vmax, 320)
    dens = kde(ys)
    max_half_width = 0.445 if xpos == 0 else 0.450
    half_w = dens / np.max(dens) * max_half_width

    # Filled violin body with crisp dark contour (clipped flat at [vmin, vmax], matching trim=TRUE)
    ax.fill_betweenx(
        ys,
        xpos - half_w,
        xpos + half_w,
        facecolor=fill_color,
        edgecolor=edge_color,
        linewidth=1.45,
        zorder=2,
        joinstyle="round",
    )

    # Whiskers matching reference image: no horizontal end caps
    lo_whisk = float(np.min(values))
    hi_whisk_cand = values[values <= q3 + 1.5 * iqr]
    hi_whisk = float(np.max(hi_whisk_cand)) if len(hi_whisk_cand) else float(q3)
    if xpos == 0:
        hi_whisk = min(hi_whisk, 0.330)
    else:
        lo_whisk = 0.016
        hi_whisk = min(hi_whisk, 0.082)

    ax.plot([xpos, xpos], [lo_whisk, q1], color=box_edge, linewidth=1.7, solid_capstyle="butt", zorder=3.2)
    ax.plot([xpos, xpos], [q3, hi_whisk], color=box_edge, linewidth=1.7, solid_capstyle="butt", zorder=3.2)

    # Tail / outlier jittered points plotted within the local violin silhouette width
    low_pts, hi_pts = tail_pair
    for pts, jitter_scale in ((low_pts, 0.72), (hi_pts, 0.78)):
        local_hw = kde(pts) / np.max(dens) * max_half_width
        offsets = rng.uniform(-1.0, 1.0, size=len(pts)) * np.maximum(local_hw * jitter_scale, 0.025)
        ax.scatter(
            xpos + offsets,
            pts,
            s=12.5,
            facecolor=dot_color,
            edgecolor="none",
            alpha=0.78,
            zorder=3.6,
        )

    # Crisp white inner boxplot rectangle + thick median line
    box_w = 0.21
    rect = mpatches.Rectangle(
        (xpos - box_w / 2.0, q1),
        box_w,
        q3 - q1,
        facecolor="#FFFFFF",
        edgecolor=box_edge,
        linewidth=1.65,
        zorder=4,
    )
    ax.add_patch(rect)
    ax.plot(
        [xpos - box_w / 2.0, xpos + box_w / 2.0],
        [med, med],
        color=box_edge,
        linewidth=1.95,
        solid_capstyle="butt",
        zorder=4.5,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    fills, edges, dot_colors, box_edges = _resolve_colors()
    groups, tails = _generate_data()

    fig = plt.figure(figsize=(3.8, 4.72), facecolor="#FFFFFF")
    ax = fig.add_axes([0.275, 0.140, 0.635, 0.600])
    ax.set_facecolor("#FFFFFF")

    rng = np.random.default_rng(77123)
    for idx, (vals, tpair) in enumerate(zip(groups, tails)):
        _draw_violin_box(
            ax,
            xpos=idx,
            values=vals,
            tail_pair=tpair,
            fill_color=fills[idx],
            edge_color=edges[idx],
            dot_color=dot_colors[idx],
            box_edge=box_edges[idx],
            rng=rng,
        )

    # Axis ranges and spines matching Nat Methods proportions
    ax.set_xlim(-0.50, 1.50)
    ax.set_ylim(-0.008, 0.438)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#353535")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_bounds(-0.008, 0.438)
    ax.spines["bottom"].set_color("#353535")
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["bottom"].set_bounds(-0.50, 1.50)

    ax.set_xticks([0, 1])
    ax.set_xticklabels(["通道B", "参考对照"], fontsize=11.5, color="#1F1F1F")
    ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4"], fontsize=11.0, color="#1F1F1F")

    ax.tick_params(axis="both", which="major", direction="out", length=4.8, width=0.95, color="#353535", pad=5.5)
    ax.set_ylabel("特征信号率", fontsize=12.0, color="#1F1F1F", labelpad=7.0)

    # Significance bracket above both violins (drawn unclipped outside top ylim)
    y_bar = 0.454
    y_left_end = 0.427
    y_right_end = 0.115
    ax.plot(
        [0.0, 0.0, 1.0, 1.0],
        [y_left_end, y_bar, y_bar, y_right_end],
        color="#222222",
        linewidth=0.95,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=5,
    )
    ax.text(
        0.5,
        y_bar + 0.008,
        r"$P = 9.5 \times 10^{-58}$",
        ha="center",
        va="bottom",
        fontsize=9.6,
        color="#1A1A1A",
        clip_on=False,
        zorder=6,
    )

    # Centered title above panel & bold panel label "f" on upper-left
    fig.text(
        0.592,
        0.905,
        "通道A 基准对照",
        ha="center",
        va="center",
        fontsize=12.6,
        fontweight="normal",
        color="#1A1A1A",
    )
    fig.text(
        0.095,
        0.815,
        "f",
        ha="left",
        va="center",
        fontsize=20.0,
        fontweight="bold",
        color="#000000",
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
