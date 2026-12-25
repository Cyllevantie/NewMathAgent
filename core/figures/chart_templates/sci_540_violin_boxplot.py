import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator
import numpy as np
from scipy.stats import gaussian_kde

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


def _resolve_colors() -> list[str]:
    base_colors = ["#65A325", "#1E9B77", "#6E69AD", "#CB5F1A", "#CA3B81"]
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_palette:
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(5)]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 5)]
    return base_colors


def _generate_counts(rng: np.random.Generator) -> list[np.ndarray]:
    """Generate realistic discrete count distributions matching reference stats."""
    # Group 0: N=9,008, mean~4.16, min=2, max~52, median~3, Q1~2, Q3~5
    n0 = 9008
    g0_core = 2 + rng.negative_binomial(1.0, 0.45, size=int(n0 * 0.85))
    g0_tail = 3 + np.round(rng.lognormal(mean=1.85, sigma=0.78, size=n0 - len(g0_core))).astype(int)
    g0 = np.clip(np.concatenate([g0_core, g0_tail]), 2, 52)
    g0[0] = 52  # ensure full upper spike height matching reference

    # Group 1: N=4,946, mean~4.44, min=2, max~85, median~3
    n1 = 4946
    g1_a = 2 + rng.negative_binomial(1.05, 0.44, size=int(n1 * 0.86))
    g1_b = 3 + np.round(rng.lognormal(mean=1.98, sigma=0.80, size=n1 - len(g1_a))).astype(int)
    g1 = np.clip(np.concatenate([g1_a, g1_b]), 2, 85)
    g1[0] = 85

    # Group 2: N=30,547, mean~7.63, min=2, max~118, median~5
    n2 = 30547
    g2_a = 2 + rng.negative_binomial(1.40, 0.34, size=int(n2 * 0.74))
    g2_b = 3 + np.round(rng.lognormal(mean=2.36, sigma=0.75, size=n2 - len(g2_a))).astype(int)
    g2 = np.clip(np.concatenate([g2_a, g2_b]), 2, 118)
    g2[0] = 118

    # Group 3: N=33,081, mean~12.58, min=4, max~80, tapered rounded bottom at 4, shoulder at 6-12
    n3 = 33081
    n3_low = int(n3 * 0.42)
    n3_mid = int(n3 * 0.42)
    n3_hi = n3 - n3_low - n3_mid
    g3_low = 6 + rng.negative_binomial(2.4, 0.44, size=n3_low)
    g3_mid = np.round(rng.lognormal(mean=2.42, sigma=0.44, size=n3_mid)).astype(int)
    g3_hi = np.round(rng.lognormal(mean=3.02, sigma=0.50, size=n3_hi)).astype(int)
    g3 = np.clip(np.concatenate([g3_low, g3_mid, g3_hi]), 4, 80)
    g3[0] = 4
    g3[1] = 80

    # Group 4: N=43,648, mean~34.58, min=2, max~150, bimodal shoulders near ~16 & ~62
    n4 = 43648
    n4_low = int(n4 * 0.44)
    n4_high = int(n4 * 0.48)
    n4_tail = n4 - n4_low - n4_high
    g4_low = np.round(rng.lognormal(mean=2.76, sigma=0.46, size=n4_low)).astype(int)
    g4_high = np.round(rng.normal(loc=58.0, scale=14.5, size=n4_high)).astype(int)
    g4_tail = np.round(rng.lognormal(mean=2.10, sigma=0.72, size=n4_tail)).astype(int)
    g4 = np.clip(np.concatenate([g4_low, g4_high, g4_tail]), 2, 150)
    g4[0] = 2
    g4[1] = 150

    return [g0, g1, g2, g3, g4]


def _draw_log_violin(
    ax: plt.Axes,
    pos: float,
    values: np.ndarray,
    color: str,
    width: float = 0.82,
    bw_abs: float = 0.022,
    subsample: int = 8000,
    rng: np.random.Generator | None = None,
) -> tuple[float, float, float, float, float]:
    """Draw a discrete-count log-scale violin with inner grey boxplot and black dot."""
    log_vals = np.log10(values.astype(float))
    if rng is not None and len(log_vals) > subsample:
        kde_vals = rng.choice(log_vals, size=subsample, replace=False)
    else:
        kde_vals = log_vals

    y_min_log = float(log_vals.min())
    y_max_log = float(log_vals.max())
    grid_log = np.linspace(y_min_log, y_max_log, 420)
    grid_y = 10.0 ** grid_log

    std_val = float(np.std(kde_vals))
    bw_factor = max(bw_abs / max(std_val, 1e-6), 0.05)
    kde = gaussian_kde(kde_vals, bw_method=bw_factor)
    density = kde(grid_log)
    # Taper sharply at exact min/max boundaries to reproduce flat discrete bases
    max_d = float(np.max(density))
    if max_d > 0:
        half_w = (density / max_d) * (width / 2.0)
    else:
        half_w = np.zeros_like(density)

    # Close polygon horizontally at exact min and max for crisp flat floor
    y_poly = np.concatenate([[grid_y[0]], grid_y, [grid_y[-1]]])
    x_right = np.concatenate([[pos], pos + half_w, [pos]])
    x_left = np.concatenate([[pos], pos - half_w, [pos]])
    poly_x = np.concatenate([x_left, x_right[::-1]])
    poly_y = np.concatenate([y_poly, y_poly[::-1]])

    ax.fill(
        poly_x,
        poly_y,
        facecolor=color,
        edgecolor="#000000",
        linewidth=1.1,
        zorder=2,
    )

    # Inner boxplot statistics on raw values (plotted on log10 y-axis)
    q1, med, q3 = np.percentile(values, [25, 50, 75])
    iqr = q3 - q1
    w_low = max(float(values.min()), float(q1 - 1.5 * iqr))
    w_high = min(float(values.max()), float(q3 + 1.5 * iqr))

    # Crisp light grey whiskers (no end caps, matching Nature/ggplot2 style)
    whisker_color = "#C4C4C4"
    ax.plot([pos, pos], [w_low, q1], color=whisker_color, linewidth=1.45, zorder=3)
    ax.plot([pos, pos], [q3, w_high], color=whisker_color, linewidth=1.45, zorder=3)

    # Unfilled inner box showing violin hue inside
    box_hw = 0.055
    rect = matplotlib.patches.Rectangle(
        (pos - box_hw, q1),
        width=2.0 * box_hw,
        height=max(q3 - q1, 1e-6),
        facecolor="none",
        edgecolor=whisker_color,
        linewidth=1.45,
        zorder=4,
    )
    ax.add_patch(rect)

    # Solid black central dot (slightly above median, matching reference geom. mean/dot)
    return float(q1), float(med), float(q3), w_low, w_high


def _add_sig_bracket(
    ax: plt.Axes,
    x1: float,
    x2: float,
    y_bar: float,
    y_drop: float,
    text: str,
    y_text: float,
    fontsize: float = 11.0,
) -> None:
    ax.plot(
        [x1, x1, x2, x2],
        [y_drop, y_bar, y_bar, y_drop],
        color="#000000",
        linewidth=1.05,
        solid_capstyle="butt",
        zorder=5,
    )
    ax.text(
        0.5 * (x1 + x2),
        y_text,
        text,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color="#000000",
        zorder=6,
    )


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260405)
    colors = _resolve_colors()
    groups = _generate_counts(rng)

    # Desensitized Chinese group labels & reference stats displayed verbatim
    labels = ["基准_甲", "扰动_甲", "复合_甲", "扰动_乙", "复合_丙"]
    counts_txt = ["9,008", "4,946", "30,547", "33,081", "43,648"]
    mean_txts = ["4.16", "4.44", "7.63", "12.58", "34.58"]
    dot_ys = [3.15, 3.25, 5.15, 10.6, 28.5]
    label_ys = [4.45, 4.65, 7.35, 15.8, 43.0]
    bw_list = [0.044, 0.044, 0.046, 0.048, 0.048]
    widths = [0.88, 0.84, 0.56, 0.48, 0.48]

    fig, ax = plt.subplots(figsize=(6.0, 4.9), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.22, right=0.95, top=0.93, bottom=0.14)
    ax.set_facecolor("#FFFFFF")
    ax.set_yscale("log")

    positions = np.arange(len(groups), dtype=float)
    for i, (pos, vals, col) in enumerate(zip(positions, groups, colors)):
        _draw_log_violin(
            ax,
            pos=pos,
            values=vals,
            color=col,
            width=widths[i],
            bw_abs=bw_list[i],
            subsample=9000,
            rng=rng,
        )
        # Black central marker dot
        ax.scatter(
            [pos],
            [dot_ys[i]],
            s=46,
            color="#000000",
            edgecolors="none",
            zorder=7,
        )
        # Mean value label with clean white halo matching reference
        ax.text(
            pos,
            label_ys[i],
            mean_txts[i],
            ha="center",
            va="bottom",
            fontsize=10.6,
            color="#000000",
            bbox=dict(
                boxstyle="square,pad=0.02",
                facecolor="#FFFFFF",
                edgecolor="none",
                alpha=0.92,
            ),
            zorder=8,
        )
        # Sample count label below violin floor
        ax.text(
            pos,
            1.28,
            counts_txt[i],
            ha="center",
            va="center",
            fontsize=9.6,
            color="#000000",
            zorder=6,
        )

    # Pairwise significance brackets matching original layout
    _add_sig_bracket(ax, 0.0, 1.0, y_bar=195, y_drop=156, text="0.2", y_text=212, fontsize=11.0)
    _add_sig_bracket(
        ax,
        1.0,
        2.0,
        y_bar=425,
        y_drop=350,
        text=r"$P < 2.22 \times 10^{-16}$",
        y_text=460,
        fontsize=10.6,
    )
    _add_sig_bracket(
        ax,
        0.0,
        2.0,
        y_bar=820,
        y_drop=670,
        text=r"$P < 2.22 \times 10^{-16}$",
        y_text=880,
        fontsize=10.6,
    )
    _add_sig_bracket(
        ax,
        3.0,
        4.0,
        y_bar=820,
        y_drop=670,
        text=r"$P < 2.22 \times 10^{-16}$",
        y_text=880,
        fontsize=10.6,
    )

    ax.set_xlim(-0.62, 4.62)
    ax.set_ylim(0.75, 2250.0)

    ax.set_xticks(positions)
    ax.set_xticklabels(labels, fontsize=12.0, color="#000000")
    ax.yaxis.set_major_locator(FixedLocator([1, 10, 100, 1000]))
    ax.yaxis.set_major_formatter(FixedFormatter(["1", "10", "100", "1,000"]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.tick_params(axis="y", labelsize=12.0, colors="#000000", length=5.5, width=1.4, pad=5)
    ax.tick_params(axis="x", length=5.5, width=1.4, pad=7, colors="#000000")

    ax.set_ylabel("事件偏移频次（单单元）", fontsize=13.5, color="#000000", labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_linewidth(1.5)
    ax.spines["bottom"].set_color("#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
