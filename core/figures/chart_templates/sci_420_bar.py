"""Template d00420: 多色分区排序柱状图配对数内嵌放大图 (Replicates + Mean ± SD).

1:1 Matplotlib replication of sorted multi-tier ratio bar chart with individual
replicate markers, symmetric SD error bars, aligned legend, and log-scale inset.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_tier_colors() -> list[str]:
    """Return 5 discrete tier colors (default exact reference palette)."""
    default_colors = [
        "#EE7878",  # >= 100
        "#FFD777",  # 50 - 100
        "#2E9E5A",  # 30 - 50
        "#8ED2F5",  # 10 - 30
        "#B0B0B0",  # < 10
    ]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return pal[:5]
        return [pal[i % len(pal)] for i in range(5)]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 5)]
    return default_colors


def _generate_synthetic_data(seed: int = 420) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate 150 sorted system ON/OFF ratio entries with 3 replicates each.

    Returns (x, means, sds, reps) where reps has shape (150, 3).
    """
    rng = np.random.default_rng(seed)
    n = 150
    x = np.arange(1, n + 1)

    # Piecewise-smooth anchor points matching the exact tier boundaries:
    # 1..14 (>=100), 15..43 (50..100), 44..58 (30..50), 59..126 (10..30), 127..150 (<10)
    anchors_x = np.array(
        [1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 15, 18, 22, 28, 35, 43, 44, 50, 58, 59, 68, 80, 95, 110, 126, 127, 138, 150],
        dtype=float,
    )
    anchors_y = np.array(
        [264, 224, 199, 195, 182, 162, 152, 132, 121, 106, 98, 83, 71, 65, 58, 51, 49, 41, 30.8, 29.3, 24.5, 20.0, 16.0, 13.0, 10.2, 9.6, 7.8, 5.9],
        dtype=float,
    )
    target_means = np.interp(x, anchors_x, anchors_y)

    # Slight natural jitter, strictly monotone descending
    jitter = rng.normal(0.0, 0.012, size=n)
    target_means = target_means * (1.0 + jitter)
    target_means = np.sort(target_means)[::-1]

    # Enforce exact boundary positions matching legend thresholds
    target_means[13] = max(target_means[13], 104.5)
    target_means[14] = min(target_means[14], 97.5)
    target_means[42] = max(target_means[42], 50.8)
    target_means[43] = min(target_means[43], 48.6)
    target_means[57] = max(target_means[57], 30.5)
    target_means[58] = min(target_means[58], 29.4)
    target_means[125] = max(target_means[125], 10.2)
    target_means[126] = min(target_means[126], 9.6)
    target_means = np.sort(target_means)[::-1]

    # Base relative SD + natural high-variance replicate spikes like reference
    rel_sd = rng.uniform(0.08, 0.28, size=n)
    spike_idx = np.array([1, 2, 18, 26, 29, 32, 40, 41, 49, 55, 63, 68, 70, 79, 86, 90, 95, 104, 114, 122]) - 1
    rel_sd[spike_idx] = rng.uniform(0.30, 0.52, size=len(spike_idx))
    rel_sd[0] = 0.22
    rel_sd[1] = 0.34
    rel_sd[39] = 0.48
    rel_sd[78] = 0.50

    # Construct 3 replicates per bar with EXACT mean == target_means[i]
    # and controlled positive values (>= 1.05 so log inset stays clean)
    reps = np.empty((n, 3), dtype=float)
    for i in range(n):
        m = target_means[i]
        sd = m * rel_sd[i]
        raw = rng.normal(0.0, 1.0, size=3)
        raw -= raw.mean()
        rstd = raw.std(ddof=1)
        if rstd < 1e-6:
            raw = np.array([-1.0, 0.0, 1.0])
            rstd = raw.std(ddof=1)
        scaled = m + raw / rstd * sd
        # Keep replicates strictly above 1.02 while preserving mean
        if scaled.min() < 1.05:
            scale = (m - 1.05) / (m - scaled.min())
            scaled = m + (scaled - m) * max(scale, 0.05)
        reps[i] = scaled

    means = reps.mean(axis=1)
    sds = reps.std(axis=1, ddof=1)
    return x, means, sds, reps


def _tier_index(val: float) -> int:
    if val >= 100.0:
        return 0
    if val >= 50.0:
        return 1
    if val >= 30.0:
        return 2
    if val >= 10.0:
        return 3
    return 4


def _plot_bars_and_points(
    ax: plt.Axes,
    x: np.ndarray,
    means: np.ndarray,
    sds: np.ndarray,
    reps: np.ndarray,
    colors: list[str],
    *,
    is_inset: bool = False,
) -> None:
    bar_colors = [colors[_tier_index(v)] for v in means]
    if is_inset:
        bottom = 0.8
        heights = np.maximum(means - bottom, 0.05)
        ax.bar(x, heights, bottom=bottom, width=0.76, color=bar_colors, edgecolor="none", zorder=2)
    else:
        ax.bar(x, means, width=0.76, color=bar_colors, edgecolor="none", zorder=2)

    eb_lw = 0.60 if is_inset else 0.72
    cap_sz = 1.05 if is_inset else 1.25
    dot_sz = 2.6 if is_inset else 3.8

    if is_inset:
        low_err = np.minimum(sds, np.maximum(means - 1.0, 0.0))
        high_err = sds
        yerr = np.vstack([low_err, high_err])
    else:
        yerr = np.vstack([np.minimum(sds, means), sds])

    ax.errorbar(
        x,
        means,
        yerr=yerr,
        fmt="none",
        ecolor="#111111",
        elinewidth=eb_lw,
        capsize=cap_sz,
        capthick=eb_lw,
        zorder=3,
    )

    x_rep = np.repeat(x, 3)
    y_rep = reps.ravel()
    ax.scatter(x_rep, y_rep, s=dot_sz, c="#0D0D0D", edgecolors="none", zorder=4, linewidths=0)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_tier_colors()
    x, means, sds, reps = _generate_synthetic_data(seed=420)

    # Tuned so tight-bbox saved PNG matches reference aspect ratio (~2.921) within ~1%
    fig = plt.figure(figsize=(11.625, 4.30), dpi=240, facecolor="#FFFFFF")

    # Main axes rect derived directly from reference border lines
    ax = fig.add_axes([0.094, 0.165, 0.867, 0.760], facecolor="#FFFFFF")
    _plot_bars_and_points(ax, x, means, sds, reps, colors, is_inset=False)

    ax.set_xlim(0.0, 151.0)
    ax.set_ylim(0.0, 345.0)
    ax.set_xticks(np.arange(10, 151, 10))
    ax.set_yticks([0, 100, 200, 300])
    ax.yaxis.set_minor_locator(mticker.FixedLocator([50, 150, 250]))
    ax.set_ylabel("信号开关比 (ON/OFF)", fontsize=13.2, fontweight="normal", color="#000000", labelpad=9)

    ax.tick_params(axis="x", which="major", direction="out", length=6.0, width=1.05, labelsize=11.5, pad=5, colors="#000000", top=False)
    ax.tick_params(axis="y", which="major", direction="out", length=6.0, width=1.05, labelsize=11.5, pad=5, colors="#000000", right=False)
    ax.tick_params(axis="y", which="minor", direction="out", length=3.5, width=0.95, colors="#000000", right=False)

    for spine in ax.spines.values():
        spine.set_linewidth(1.08)
        spine.set_color("#000000")

    # Custom aligned legend in upper-left empty area (ON/OFF column aligned vertically)
    legend_rows = [
        (colors[0], "100 ≤ ", "ON/OFF"),
        (colors[1], "50 ≤ ", "ON/OFF < 100"),
        (colors[2], "30 ≤ ", "ON/OFF < 50"),
        (colors[3], "10 ≤ ", "ON/OFF < 30"),
        (colors[4], "", "ON/OFF < 10"),
    ]
    x_patch = 0.025
    pw, ph = 0.032, 0.048
    y_top = 0.908
    row_step = 0.074
    x_onoff = x_patch + pw + 0.056
    for idx, (clr, prefix, suffix) in enumerate(legend_rows):
        y0 = y_top - idx * row_step
        rect = mpatches.Rectangle(
            (x_patch, y0),
            pw,
            ph,
            transform=ax.transAxes,
            facecolor=clr,
            edgecolor="none",
            zorder=5,
        )
        ax.add_patch(rect)
        yc = y0 + ph * 0.48
        if prefix:
            ax.text(
                x_onoff,
                yc,
                prefix,
                transform=ax.transAxes,
                va="center",
                ha="right",
                fontsize=10.6,
                color="#000000",
                zorder=5,
            )
        ax.text(
            x_onoff,
            yc,
            suffix,
            transform=ax.transAxes,
            va="center",
            ha="left",
            fontsize=10.6,
            color="#000000",
            zorder=5,
        )

    # Inset log-scale axes derived directly from reference inner frame
    ax_in = fig.add_axes([0.352, 0.378, 0.595, 0.520], facecolor="#FFFFFF")
    _plot_bars_and_points(ax_in, x, means, sds, reps, colors, is_inset=True)

    ax_in.set_yscale("log")
    ax_in.set_xlim(0.0, 151.0)
    ax_in.set_ylim(1.0, 1000.0)
    ax_in.set_xticks(np.arange(10, 151, 10))
    ax_in.set_yticks([1, 10, 100, 1000])
    ax_in.yaxis.set_major_formatter(mticker.FixedFormatter(["1", "10", "100", "1000"]))
    ax_in.yaxis.set_minor_locator(mticker.NullLocator())
    ax_in.xaxis.set_minor_locator(mticker.NullLocator())

    ax_in.tick_params(axis="x", which="major", direction="out", length=4.8, width=0.95, labelsize=9.8, pad=3.5, colors="#000000", top=False)
    ax_in.tick_params(axis="y", which="major", direction="out", length=4.8, width=0.95, labelsize=9.8, pad=3.5, colors="#000000", right=False)

    for spine in ax_in.spines.values():
        spine.set_linewidth(0.98)
        spine.set_color("#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
