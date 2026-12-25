import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
import numpy as np
from scipy.optimize import curve_fit

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors(n: int = 10) -> list[str]:
    base_colors = [
        "#8DA3A6",  # C
        "#B997C7",  # T1
        "#824D99",  # T2.5
        "#4E78C4",  # T5
        "#57A2AC",  # T10
        "#7EB875",  # T20
        "#D0B541",  # T40
        "#E67F33",  # T80
        "#CE2220",  # T160
        "#80271E",  # T320
    ]
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= n:
            return pal[:n]
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("nma_interp", pal, N=256)
            return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.0, 1.0, n)]
        if len(pal) == 1:
            return pal * n
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, n)]
    return base_colors[:n]


def logistic_4pl(x: np.ndarray, bottom: float, top: float, x50: float, slope: float) -> np.ndarray:
    z = np.clip((x - x50) * slope, -40.0, 40.0)
    return bottom + (top - bottom) / (1.0 + np.exp(z))


def build_figure() -> plt.Figure:
    labels = ["C", "T1", "T2.5", "T5", "T10", "T20", "T40", "T80", "T160", "T320"]
    x_ticks = np.arange(9, dtype=float)
    x_tick_labels = ["1.0", "2.5", "5.0", "10.0", "20.0", "40.0", "80.0", "160.0", "320.0"]
    colors = resolve_colors(len(labels))

    # Mean retention (%) and SD across the 9 input load levels (equally spaced on transformed axis)
    means = np.array([
        [96.5, 38.8, 12.8,  6.9,  6.9,  6.8,  7.0,  6.8,  1.8],   # C
        [100.8, 60.8, 28.6, 14.3, 12.8, 11.4, 11.0,  7.1,  1.9],  # T1
        [102.2, 70.2, 41.0, 22.8, 16.0, 12.8, 10.6,  6.8,  1.8],  # T2.5
        [103.5, 74.8, 47.2, 24.4, 13.0, 11.2, 10.8,  7.4,  2.1],  # T5
        [117.5, 105.0, 84.0, 54.0, 30.8, 21.8, 14.0,  8.5,  2.2], # T10
        [122.0, 109.2, 86.2, 55.8, 34.0, 18.8, 13.5,  8.2,  2.0], # T20
        [130.0, 114.0, 96.0, 74.2, 48.2, 31.0, 18.5,  8.5,  2.2], # T40
        [114.8, 108.8, 92.5, 74.8, 50.8, 35.0, 23.8, 11.2,  2.1], # T80
        [108.5, 109.2, 102.5, 89.0, 68.5, 51.2, 33.8, 15.8,  2.2],# T160
        [108.2, 107.0, 106.8, 97.2, 76.5, 58.2, 42.5, 19.2,  2.3],# T320
    ], dtype=float)

    sds = np.array([
        [10.5,  9.2,  2.2,  0.8,  0.9,  0.9,  1.0,  1.1,  0.8],   # C
        [ 9.5,  8.8,  4.2,  1.8,  2.1,  2.0,  1.8,  2.0,  0.9],   # T1
        [ 4.2,  3.5,  5.6,  5.0,  3.2,  2.2,  2.1,  2.2,  0.9],   # T2.5
        [ 6.0,  6.5,  8.8,  8.5,  3.2,  2.0,  2.2,  2.1,  1.0],   # T5
        [12.0, 11.2,  7.5,  4.0,  2.2,  1.8,  1.6,  1.8,  0.9],   # T10
        [21.8, 15.2, 18.2, 11.5,  4.2,  4.5,  2.5,  2.1,  0.9],   # T20
        [ 5.5,  3.2,  6.0,  6.5,  1.8,  3.5,  2.8,  2.2,  0.9],   # T40
        [ 7.5,  5.8,  5.0,  5.2,  3.2,  1.5,  2.8,  2.5,  1.0],   # T80
        [ 4.2,  6.5,  5.2,  4.8,  4.8,  3.0,  3.2,  2.6,  1.0],   # T160
        [ 3.5,  5.0,  2.2,  5.0,  7.2,  4.2,  8.0,  3.8,  1.1],   # T320
    ], dtype=float)

    # Smooth 4PL curve specifications for exact 1:1 sigmoid trajectories
    curve_p0 = [
        (6.8, 102.0, 0.85, 2.35),    # C
        (9.2, 105.0, 1.25, 1.85),    # T1
        (9.0, 108.0, 1.62, 1.40),    # T2.5
        (8.5, 110.0, 1.82, 1.38),    # T5
        (6.5, 112.0, 3.12, 1.15),    # T10
        (6.0, 114.0, 3.16, 1.10),    # T20
        (-12.0, 119.0, 4.45, 0.82),  # T40
        (-28.0, 113.0, 5.15, 0.68),  # T80
        (-52.0, 111.0, 6.20, 0.66),  # T160
        (-65.0, 111.0, 6.65, 0.68),  # T320
    ]

    # Inset U50 replicate data (3 replicates per condition on log2 axis 1..128)
    u50_reps = np.array([
        [ 1.72,  2.05,  2.42],  # C
        [ 2.50,  2.82,  3.28],  # T1
        [ 3.55,  3.80,  4.05],  # T2.5
        [ 3.45,  4.15,  5.18],  # T5
        [ 9.75, 10.40, 11.25],  # T10
        [ 8.85, 10.25, 11.35],  # T20
        [14.30, 16.20, 17.80],  # T40
        [18.50, 19.75, 21.10],  # T80
        [33.80, 39.20, 46.50],  # T160
        [38.00, 58.00, 77.00],  # T320
    ], dtype=float)
    u50_mean = u50_reps.mean(axis=1)
    u50_sd = u50_reps.std(axis=1, ddof=1)

    fig = plt.figure(figsize=(7.5, 5.95), facecolor="#FFFFFF")

    # Main axes positioned to preserve reference margins & aspect ratio (902x716, AR=1.260)
    ax = fig.add_axes([0.135, 0.175, 0.665, 0.595])
    ax.set_facecolor("#FFFFFF")

    # Horizontal dashed 50% threshold line
    ax.axhline(50.0, color="#909090", linestyle=(0, (3.2, 2.8)), linewidth=1.35, zorder=1)

    x_dense = np.linspace(-0.34, 8.0, 420)
    for i, (label, color) in enumerate(zip(labels, colors)):
        # Fit 4PL tightly bounded to reproduce the original bundled asymptotes
        try:
            if i < 4:
                x_fit, y_fit_data = x_ticks[:8], means[i, :8]
                lb, ub = [4.0, 96.0, 0.4, 0.9], [12.0, 102.0, 4.0, 3.2]
            elif i < 6:
                x_fit, y_fit_data = x_ticks[:8], means[i, :8]
                lb, ub = [5.0, 107.0, 2.2, 0.85], [10.0, 114.5, 4.5, 1.8]
            elif i < 8:
                x_fit, y_fit_data = x_ticks, means[i]
                lb, ub = [-55.0, 108.0, 3.5, 0.55], [0.0, 117.0, 6.2, 1.25]
            else:
                x_fit, y_fit_data = x_ticks, means[i]
                lb, ub = [-95.0, 106.0, 4.8, 0.55], [-20.0, 113.0, 8.0, 1.15]
            p0_safe = [np.clip(v, lo + 1e-3, hi - 1e-3) for v, lo, hi in zip(curve_p0[i], lb, ub)]
            popt, _ = curve_fit(
                logistic_4pl,
                x_fit,
                y_fit_data,
                p0=p0_safe,
                bounds=(lb, ub),
                maxfev=8000,
            )
            y_fit = logistic_4pl(x_dense, *popt)
        except Exception:
            y_fit = logistic_4pl(x_dense, *curve_p0[i])

        y_fit = np.clip(y_fit, 0.0, 150.0)
        z_base = 2 + i * 0.2
        ax.plot(x_dense, y_fit, color=color, linewidth=1.95, zorder=z_base, solid_capstyle="round")
        ax.errorbar(
            x_ticks,
            means[i],
            yerr=sds[i],
            fmt="o",
            color=color,
            ecolor=color,
            markersize=4.8,
            markeredgewidth=0.4,
            markeredgecolor=color,
            elinewidth=1.25,
            capsize=2.8,
            capthick=1.15,
            linestyle="none",
            zorder=z_base + 0.1,
        )

    ax.set_xlim(-0.32, 8.32)
    ax.set_ylim(0, 150)
    ax.set_xticks(x_ticks)
    ax.set_xticklabels(x_tick_labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=11.5)
    ax.set_yticks([0, 25, 50, 75, 100, 125, 150])
    ax.set_yticklabels(["0", "25", "50", "75", "100", "125", "150"], fontsize=11.5)

    ax.set_xlabel("输入载荷强度 (a.u.)", fontsize=12.5, labelpad=7)
    ax.set_ylabel("有效保持率 (%)", fontsize=12.5, labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="both", which="major", width=1.25, length=4.5, color="#111111", pad=3.5)

    # Inset bar chart (log2 scale, upper right inside main plot)
    ax_in = fig.add_axes([0.525, 0.542, 0.268, 0.228])
    ax_in.set_facecolor("#FFFFFF")
    x_bar = np.arange(len(labels), dtype=float)
    bar_width = 0.78

    ax_in.set_yscale("log", base=2)
    # Draw bars from baseline y=1.0 up to u50_mean to avoid log(0) warnings
    ax_in.bar(
        x_bar,
        u50_mean - 1.0,
        bottom=1.0,
        width=bar_width,
        color=colors,
        edgecolor="none",
        zorder=2,
    )

    # Replicate jittered dots & black error bars
    jitter = np.array([-0.20, 0.0, 0.20])
    for i in range(len(labels)):
        ax_in.scatter(
            x_bar[i] + jitter,
            u50_reps[i],
            s=7.2,
            color="#000000",
            edgecolors="none",
            zorder=4,
        )
        lo = max(u50_mean[i] - u50_sd[i] * 1.05, 1.05)
        hi = u50_mean[i] + u50_sd[i] * 1.05
        ax_in.plot([x_bar[i], x_bar[i]], [lo, hi], color="#000000", linewidth=1.15, zorder=3)
        ax_in.plot([x_bar[i] - 0.25, x_bar[i] + 0.25], [lo, lo], color="#000000", linewidth=1.25, zorder=3)
        ax_in.plot([x_bar[i] - 0.25, x_bar[i] + 0.25], [hi, hi], color="#000000", linewidth=1.25, zorder=3)

    ax_in.set_xlim(-0.62, len(labels) - 0.38)
    ax_in.set_ylim(1.0, 128.0)
    ax_in.set_xticks(x_bar)
    ax_in.set_xticklabels(labels, rotation=90, ha="center", va="top", fontsize=10.2)
    y_in_ticks = [1, 2, 4, 8, 16, 32, 64, 128]
    ax_in.set_yticks(y_in_ticks)
    ax_in.set_yticklabels([str(v) for v in y_in_ticks], fontsize=10.2)
    ax_in.yaxis.set_minor_locator(plt.NullLocator())
    ax_in.set_ylabel("半值阈值 $U_{50}$", fontsize=11.0, labelpad=3)

    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(1.25)
    ax_in.spines["bottom"].set_linewidth(1.25)
    ax_in.spines["left"].set_color("#111111")
    ax_in.spines["bottom"].set_color("#111111")
    ax_in.tick_params(axis="x", which="major", width=1.1, length=3.8, color="#111111", pad=2.5)
    ax_in.tick_params(axis="y", which="major", width=1.1, length=3.8, color="#111111", pad=2.5)

    # Right-side vertical legend aligned with lower half of main axes
    handles = [
        Line2D(
            [0], [0],
            color=c,
            marker="o",
            markersize=5.4,
            linewidth=2.0,
            markerfacecolor=c,
            markeredgecolor=c,
            label=lbl,
        )
        for lbl, c in zip(labels, colors)
    ]
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(1.015, -0.025),
        frameon=False,
        handlelength=1.45,
        handletextpad=0.55,
        labelspacing=0.34,
        fontsize=10.8,
        borderaxespad=0.2,
    )

    # Top timeline / group header strip (matching original panel header)
    fig.text(0.036, 0.790, "b", fontsize=16.5, fontweight="bold", ha="left", va="bottom", color="#000000")

    fig.text(0.715, 0.918, "累计周期（天）", fontsize=12.0, ha="center", va="bottom", color="#111111")
    fig.text(0.184, 0.875, "对照基线", fontsize=11.3, ha="center", va="bottom", color="#111111")
    fig.text(0.365, 0.875, "演化序列", fontsize=11.3, ha="center", va="bottom", color="#111111")

    top_items = [
        (0.156, labels[0], colors[0]),
        (0.296, labels[1], colors[1]),
        (0.402, labels[2], colors[2]),
        (0.514, labels[3], colors[3]),
        (0.628, labels[4], colors[4]),
        (0.752, labels[5], colors[5]),
        (0.878, labels[6], colors[6]),
    ]
    for x_pos, lbl, col in top_items:
        fig.lines.append(
            Line2D(
                [x_pos, x_pos + 0.020],
                [0.844, 0.844],
                transform=fig.transFigure,
                color=col,
                linewidth=1.9,
                solid_capstyle="butt",
            )
        )
        fig.text(x_pos + 0.026, 0.844, lbl, fontsize=11.3, ha="left", va="center", color="#111111")

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
