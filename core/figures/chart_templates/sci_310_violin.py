import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        return [pal[0], pal[1], pal[2]]
    if os.environ.get("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [matplotlib.colors.to_hex(cm(v)) for v in (0.15, 0.50, 0.85)]
    return ["#36B54B", "#209DD0", "#ED1B24"]


def _make_sample(rng, n, spec):
    """Build a realistic sample array from a compact shape specification."""
    mu, sd = spec["main"]
    parts = [rng.normal(mu, sd, size=n)]
    for comp in spec.get("extra", []):
        cmu, csd, cnt = comp
        parts.append(rng.normal(cmu, csd, size=cnt))
    outliers = spec.get("out", [])
    if outliers:
        parts.append(np.asarray(outliers, dtype=float))
    return np.concatenate(parts)


def _draw_violin(ax, x_center, vals, color, max_half_width=0.47, bw_factor=0.72):
    vmin, vmax = float(np.min(vals)), float(np.max(vals))
    grid = np.linspace(vmin, vmax, 260)
    kde = gaussian_kde(vals, bw_method=lambda k: k.scotts_factor() * bw_factor)
    dens = kde(grid)
    dmax = dens.max()
    if dmax > 0:
        dens = dens / dmax * max_half_width
    ax.fill_betweenx(
        grid,
        x_center - dens,
        x_center + dens,
        facecolor=color,
        edgecolor="#181818",
        linewidth=0.85,
        zorder=3,
    )
    med = float(np.median(vals))
    med_w = float(np.interp(med, grid, dens))
    ax.plot(
        [x_center - med_w, x_center + med_w],
        [med, med],
        color="#181818",
        linewidth=0.92,
        solid_capstyle="butt",
        zorder=4,
    )


def build_specs():
    # Each module: (name, ytick_label, sig1, sig2, sig1_y, sig2_y, tick_y, bw_factors, [g_spec, b_spec, r_spec])
    # All coordinates normalized to panel height [0, 1]
    return [
        (
            "M1", "71", "****", "NS", 0.56, 0.78, 0.87, (0.82, 0.82, 0.56),
            [
                {"main": (0.80, 0.080), "extra": [(0.72, 0.055, 14)]},
                {"main": (0.28, 0.095), "extra": [(0.16, 0.045, 16)]},
                {"main": (0.28, 0.080), "out": [0.58, 0.58]},
            ],
        ),
        (
            "M2", "34", "****", "NS", 0.80, 0.82, 0.87, (0.78, 0.68, 0.74),
            [
                {"main": (0.19, 0.075), "extra": [(0.31, 0.045, 16)]},
                {"main": (0.64, 0.092), "extra": [(0.77, 0.05, 10), (0.48, 0.04, 8)]},
                {"main": (0.62, 0.068), "extra": [(0.54, 0.032, 10)]},
            ],
        ),
        (
            "M3", "56", "****", "****", 0.78, 0.78, 0.86, (0.78, 0.75, 0.72),
            [
                {"main": (0.24, 0.070), "extra": [(0.14, 0.04, 18)]},
                {"main": (0.31, 0.072), "extra": [(0.45, 0.04, 10), (0.15, 0.025, 6)]},
                {"main": (0.40, 0.095), "extra": [(0.68, 0.06, 12)], "out": [0.85, 0.88]},
            ],
        ),
        (
            "M4", "32", "****", "****", 0.78, 0.78, 0.86, (0.76, 0.74, 0.72),
            [
                {"main": (0.43, 0.065), "extra": [(0.26, 0.035, 10)], "out": [0.16]},
                {"main": (0.34, 0.072), "extra": [(0.18, 0.035, 10)], "out": [0.09, 0.56]},
                {"main": (0.40, 0.090), "extra": [(0.66, 0.05, 12)], "out": [0.86, 0.84]},
            ],
        ),
        (
            "M5", "16", "NS", "***", 0.80, 0.80, 0.86, (0.58, 0.74, 0.74),
            [
                {"main": (0.47, 0.085), "extra": [(0.18, 0.025, 4)], "out": [0.06, 0.07, 0.08]},
                {"main": (0.47, 0.105), "extra": [(0.22, 0.045, 10), (0.68, 0.035, 8)], "out": [0.05]},
                {"main": (0.56, 0.110), "extra": [(0.36, 0.045, 10)], "out": [0.85]},
            ],
        ),
        (
            "M8", "66", "***", "NS", 0.78, 0.78, 0.86, (0.76, 0.68, 0.42),
            [
                {"main": (0.16, 0.048), "extra": [(0.10, 0.025, 12)]},
                {"main": (0.18, 0.040), "out": [0.33, 0.33]},
                {"main": (0.20, 0.060), "extra": [(0.10, 0.03, 8)], "out": [0.86, 0.87, 0.87, 0.37, 0.37]},
            ],
        ),
        (
            "M10", "25", "NS", "****", 0.78, 0.78, 0.86, (0.72, 0.72, 0.78),
            [
                {"main": (0.46, 0.082), "extra": [(0.62, 0.045, 10)], "out": [0.85]},
                {"main": (0.46, 0.082), "extra": [(0.32, 0.035, 10)], "out": [0.83, 0.85]},
                {"main": (0.37, 0.095), "extra": [(0.18, 0.045, 10)], "out": [0.06]},
            ],
        ),
        (
            "M11", "30", "***", "****", 0.78, 0.78, 0.86, (0.78, 0.65, 0.72),
            [
                {"main": (0.36, 0.062), "extra": [(0.24, 0.03, 8)]},
                {"main": (0.44, 0.078), "extra": [(0.30, 0.035, 10)], "out": [0.88, 0.86]},
                {"main": (0.38, 0.082), "extra": [(0.18, 0.04, 10)], "out": [0.06, 0.08]},
            ],
        ),
        (
            "M12", "26", "****", "***", 0.78, 0.78, 0.86, (0.72, 0.68, 0.76),
            [
                {"main": (0.28, 0.068), "extra": [(0.45, 0.035, 8)], "out": [0.60]},
                {"main": (0.46, 0.085), "extra": [(0.62, 0.045, 10)], "out": [0.87, 0.89]},
                {"main": (0.40, 0.115), "extra": [(0.20, 0.04, 8)], "out": [0.05]},
            ],
        ),
        (
            "M14", "22", "NS", "****", 0.78, 0.78, 0.86, (0.76, 0.42, 0.54),
            [
                {"main": (0.46, 0.045), "out": [0.32]},
                {"main": (0.45, 0.056), "out": [0.05, 0.05, 0.14, 0.23, 0.30]},
                {"main": (0.47, 0.078), "extra": [(0.64, 0.045, 8)], "out": [0.86, 0.87, 0.88]},
            ],
        ),
        (
            "M20", "30", "****", "****", 0.78, 0.78, 0.86, (0.66, 0.38, 0.70),
            [
                {"main": (0.30, 0.052), "out": [0.46, 0.48]},
                {"main": (0.36, 0.048), "out": [0.16, 0.87, 0.88, 0.88]},
                {"main": (0.33, 0.065), "extra": [(0.16, 0.035, 10)], "out": [0.04, 0.49]},
            ],
        ),
        (
            "M25", "16", "****", "****", 0.78, 0.78, 0.86, (0.78, 0.70, 0.74),
            [
                {"main": (0.60, 0.095), "extra": [(0.45, 0.035, 8)], "out": [0.84]},
                {"main": (0.48, 0.080), "extra": [(0.34, 0.04, 10)], "out": [0.87, 0.85]},
                {"main": (0.36, 0.105), "extra": [(0.18, 0.045, 10)], "out": [0.04]},
            ],
        ),
        (
            "M26", "20", "****", "****", 0.78, 0.78, 0.86, (0.78, 0.65, 0.72),
            [
                {"main": (0.50, 0.072), "extra": [(0.36, 0.03, 6)]},
                {"main": (0.46, 0.082), "extra": [(0.28, 0.035, 8)], "out": [0.88, 0.86]},
                {"main": (0.34, 0.082), "extra": [(0.14, 0.035, 8)], "out": [0.04]},
            ],
        ),
        (
            "M28", "16", "****", "**", 0.78, 0.78, 0.86, (0.68, 0.70, 0.74),
            [
                {"main": (0.30, 0.048), "extra": [(0.42, 0.025, 6)], "out": [0.54]},
                {"main": (0.48, 0.080), "extra": [(0.68, 0.045, 10)], "out": [0.88, 0.86]},
                {"main": (0.42, 0.095), "extra": [(0.22, 0.04, 10)], "out": [0.04]},
            ],
        ),
    ]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()
    group_labels = ["基准态", "过渡态", "失稳态"]
    specs = build_specs()
    n_panels = len(specs)
    rng = np.random.default_rng(20260310)

    fig, axes = plt.subplots(
        n_panels, 1,
        figsize=(5.5, 10.42),
        sharex=True,
        gridspec_kw={"hspace": 0.0},
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.175, right=0.790, top=0.930, bottom=0.045, hspace=0.0)

    x_centers = [0.0, 1.0, 2.0]

    for i, (ax, spec) in enumerate(zip(axes, specs)):
        name, ytick_txt, sig1, sig2, sig1_y, sig2_y, tick_y, bw_tuple, grp_specs = spec
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(-1.00, 3.04)
        ax.set_ylim(-0.02, 1.02)

        for xc, gspec, col, bw in zip(x_centers, grp_specs, colors, bw_tuple):
            vals = _make_sample(rng, 220, gspec)
            vals = np.clip(vals, 0.015, 0.94)
            _draw_violin(ax, xc, vals, col, max_half_width=0.495, bw_factor=bw)

        # Panel label inside top-left
        ax.text(
            0.015, 0.90, name,
            transform=ax.transAxes,
            ha="left", va="top",
            fontsize=10.2, color="#2B2B2B",
        )

        # Significance labels
        for sx, stxt, sy in ((0.5, sig1, sig1_y), (1.5, sig2, sig2_y)):
            is_ns = stxt == "NS"
            ax.text(
                sx, sy, stxt,
                ha="center", va="center",
                fontsize=8.3 if is_ns else 10.8,
                color="#181818",
                fontweight="normal",
            )

        # Spines & ticks: continuous left spine, crisp horizontal divider at bottom, no top/right
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#222222")
        ax.spines["left"].set_linewidth(0.88)
        ax.spines["bottom"].set_color("#222222")
        ax.spines["bottom"].set_linewidth(0.88)

        if i == 0:
            # Trim left spine cleanly at top tick like reference
            ax.spines["left"].set_bounds(-0.02, tick_y)

        ax.set_yticks([tick_y])
        ax.set_yticklabels([ytick_txt], fontsize=8.8, color="#222222")
        ax.tick_params(axis="y", length=3.8, width=0.85, color="#222222", pad=4)
        ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)

    # Top-left panel letter
    fig.text(0.068, 0.958, "e", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#111111")

    # Shared vertical y-axis title on left
    fig.text(
        0.072, 0.488, "模块特征指标",
        rotation=90, ha="center", va="center",
        fontsize=11.0, color="#1A1A1A",
    )

    # Right legend with vertical title matching reference
    legend_handles = [
        Patch(facecolor=colors[k], edgecolor="#1E1E1E", linewidth=0.78, label=group_labels[k])
        for k in range(3)
    ]
    fig.legend(
        handles=legend_handles,
        loc="center left",
        bbox_to_anchor=(0.826, 0.488),
        frameon=False,
        handlelength=1.08,
        handleheight=1.08,
        handletextpad=0.62,
        labelspacing=0.68,
        fontsize=9.2,
    )
    fig.text(
        0.818, 0.488, "组别",
        rotation=90, ha="center", va="center",
        fontsize=10.5, color="#1A1A1A",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.22)
    plt.close(fig)


if __name__ == "__main__":
    main()
