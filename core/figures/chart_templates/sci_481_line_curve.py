import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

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


def _resolve_colors():
    """Return plot colors honoring NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env)

    if recolor:
        pal = get_palette("auto")
        c_high = pal[0]
        # Pick a contrasting second color when default blue is close to pal[1]
        c_base = pal[2] if len(pal) > 2 else pal[1]
    else:
        c_high = "#FFA300"
        c_base = "#6FBDD4"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_band = cmap(0.18)
        band_alpha = 0.22
        if not recolor:
            c_high = cmap(0.82)
            c_base = cmap(0.32)
    else:
        c_band = "#E5E5E5"
        band_alpha = 1.0

    return c_high, c_base, c_band, band_alpha, bool(cmap_env or recolor)


def _build_cumulative_series():
    """Reconstruct smooth diurnal-modulated cumulative trajectories and SEM bands."""
    x_anchors = np.array(
        [
            0.00, 0.15, 0.25, 0.40, 0.50,
            0.62, 0.75, 0.88, 1.00,
            1.12, 1.25, 1.40, 1.50,
            1.62, 1.75, 1.88, 2.00,
            2.15, 2.25, 2.40, 2.50,
            2.62, 2.75, 2.88, 3.00,
            3.15, 3.25, 3.40, 3.50,
            3.62, 3.75, 3.88, 4.00,
            4.15, 4.25, 4.40, 4.50,
            4.62, 4.75, 4.88, 5.00,
        ]
    )

    y_high_anchors = np.array(
        [
            0, 28, 34, 45, 58,
            90, 115, 136, 162,
            184, 195, 206, 222,
            268, 304, 334, 362,
            382, 390, 400, 414,
            454, 488, 512, 534,
            550, 558, 570, 584,
            624, 656, 678, 700,
            714, 720, 730, 744,
            775, 802, 822, 842,
        ],
        dtype=float,
    )

    y_base_anchors = np.array(
        [
            0, 24, 30, 40, 52,
            85, 108, 124, 144,
            160, 170, 176, 188,
            220, 240, 254, 272,
            288, 296, 304, 314,
            346, 370, 384, 406,
            420, 428, 436, 446,
            476, 496, 508, 536,
            552, 558, 566, 576,
            604, 628, 644, 668,
        ],
        dtype=float,
    )

    x_fine = np.linspace(0.0, 5.0, 501)
    y_high = PchipInterpolator(x_anchors, y_high_anchors)(x_fine)
    y_base = PchipInterpolator(x_anchors, y_base_anchors)(x_fine)

    # Very subtle organic telemetry micro-fluctuation (smoothed, pinned at x=0)
    rng = np.random.default_rng(481)
    jitter_h = gaussian_filter1d(rng.normal(0, 1.8, size=x_fine.size), sigma=3.0)
    jitter_b = gaussian_filter1d(rng.normal(0, 1.4, size=x_fine.size), sigma=3.0)
    ramp = np.clip(x_fine / 0.25, 0.0, 1.0)
    y_high = np.maximum.accumulate(np.clip(y_high + jitter_h * ramp, 0.0, None))
    y_base = np.maximum.accumulate(np.clip(y_base + jitter_b * ramp, 0.0, None))
    y_high[0] = 0.0
    y_base[0] = 0.0

    # Smooth proportional uncertainty ribbons matching reference width
    se_high = 0.064 * y_high + 1.5 * ramp
    se_base = 0.052 * y_base + 1.2 * ramp
    se_high[0] = 0.0
    se_base[0] = 0.0

    return x_fine, y_high, se_high, y_base, se_base


def main():
    c_high, c_base, c_band, band_alpha, is_recolor = _resolve_colors()
    x, y_high, se_high, y_base, se_base = _build_cumulative_series()

    fig, ax = plt.subplots(figsize=(7.20, 5.19), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Alternating dark-phase background bands: [0.5, 1.0], [1.5, 2.0], ..., [4.5, 5.0]
    y_max = 955.0
    x_max = 5.04
    for start in (0.5, 1.5, 2.5, 3.5, 4.5):
        ax.axvspan(
            start,
            start + 0.5,
            ymin=0.0,
            ymax=1.0,
            facecolor=c_band,
            alpha=band_alpha,
            edgecolor="none",
            zorder=0.5,
        )

    # Subtle gridlines (horizontal every 100, vertical every 0.5) passing softly over bands
    grid_color = "#D8D8D8" if not is_recolor else "#C8D0D4"
    for yv in range(100, 950, 100):
        ax.axhline(yv, color=grid_color, linewidth=0.75, alpha=0.55, zorder=1.0)
    for xv in np.arange(0.5, 5.01, 0.5):
        ax.axvline(xv, color=grid_color, linewidth=0.75, alpha=0.45, zorder=1.0)

    # Uncertainty ribbons
    ax.fill_between(
        x,
        y_high - se_high,
        y_high + se_high,
        color=c_high,
        alpha=0.22 if not is_recolor else 0.30,
        edgecolor="none",
        linewidth=0.0,
        zorder=2.5,
    )
    ax.fill_between(
        x,
        y_base - se_base,
        y_base + se_base,
        color=c_base,
        alpha=0.22 if not is_recolor else 0.30,
        edgecolor="none",
        linewidth=0.0,
        zorder=2.4,
    )

    # Cumulative curves
    ax.plot(
        x,
        y_base,
        color=c_base,
        linewidth=2.7,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=3.2,
    )
    ax.plot(
        x,
        y_high,
        color=c_high,
        linewidth=2.7,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=3.5,
    )

    # Custom top-left legend swatches + significance bracket (no box frame)
    sw_x = 0.08
    sw_w = 0.21
    sw_h = 40.0
    y_top_center = 886.0
    y_bot_center = 816.0

    ax.add_patch(
        Rectangle(
            (sw_x, y_top_center - sw_h / 2.0),
            sw_w,
            sw_h,
            facecolor=c_high,
            edgecolor="none",
            zorder=5.0,
        )
    )
    ax.add_patch(
        Rectangle(
            (sw_x, y_bot_center - sw_h / 2.0),
            sw_w,
            sw_h,
            facecolor=c_base,
            edgecolor="none",
            zorder=5.0,
        )
    )

    text_x = 0.335
    ax.text(
        text_x,
        y_top_center,
        "工况 A",
        fontsize=15.5,
        color="#111111",
        va="center",
        ha="left",
        zorder=5.5,
    )
    ax.text(
        text_x,
        y_bot_center,
        "基准组",
        fontsize=15.5,
        color="#111111",
        va="center",
        ha="left",
        zorder=5.5,
    )

    # Square bracket "]" spanning between the two group labels
    br_l = 1.01
    br_r = 1.08
    ax.plot(
        [br_l, br_r, br_r, br_l],
        [y_top_center, y_top_center, y_bot_center, y_bot_center],
        color="#000000",
        linewidth=1.8,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        zorder=5.5,
    )
    ax.text(
        1.14,
        (y_top_center + y_bot_center) / 2.0 - 8.0,
        "***",
        fontsize=20.0,
        fontweight="bold",
        color="#000000",
        va="center",
        ha="left",
        zorder=5.5,
    )

    # Axes limits, ticks, labels, spines
    ax.set_xlim(0.0, x_max)
    ax.set_ylim(0.0, y_max)

    ax.xaxis.set_major_locator(FixedLocator([0, 1, 2, 3, 4, 5]))
    ax.xaxis.set_minor_locator(FixedLocator([0.5, 1.5, 2.5, 3.5, 4.5]))
    ax.yaxis.set_major_locator(FixedLocator([0, 200, 400, 600, 800]))
    ax.yaxis.set_minor_locator(FixedLocator([100, 300, 500, 700, 900]))

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.5,
        width=1.9,
        pad=6,
        labelsize=17.5,
        colors="#000000",
    )
    ax.tick_params(
        axis="both",
        which="minor",
        direction="out",
        length=3.5,
        width=1.3,
        colors="#000000",
    )

    ax.set_xlabel("持续时间 (天)", fontsize=20.0, color="#000000", labelpad=10)
    ax.set_ylabel("累计行程 (m)", fontsize=20.0, color="#000000", labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.3)
    ax.spines["bottom"].set_linewidth(2.3)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    fig.subplots_adjust(left=0.172, right=0.955, bottom=0.198, top=0.942)

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.12, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
