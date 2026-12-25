import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(color, factor=0.58):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_theme:
        pal = get_palette("auto")
        c_wet_bar = pal[0]
        c_dry_bar = pal[1]
        c_line = pal[2] if len(pal) > 2 else pal[0]
        c_wet_spine = _darken(c_wet_bar, 0.55)
        c_dry_spine = _darken(c_dry_bar, 0.55)
        c_band = c_line
        c_zero = _darken(c_dry_bar, 0.50)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_wet_bar = cmap(0.25)
        c_dry_bar = cmap(0.75)
        c_line = cmap(0.92)
        c_wet_spine = _darken(c_wet_bar, 0.60)
        c_dry_spine = _darken(c_dry_bar, 0.60)
        c_band = c_line
        c_zero = _darken(c_dry_bar, 0.50)
    else:
        # Exact colors matched to reference Nature panel
        c_wet_bar = "#96ABA7"
        c_dry_bar = "#CEB99D"
        c_line = "#C94C18"
        c_wet_spine = "#245A52"
        c_dry_spine = "#8F5F26"
        c_band = "#CE5B2C"
        c_zero = "#8B5E2E"

    return {
        "wet_bar": c_wet_bar,
        "dry_bar": c_dry_bar,
        "line": c_line,
        "band": c_band,
        "wet_spine": c_wet_spine,
        "dry_spine": c_dry_spine,
        "zero": c_zero,
    }


def build_figure():
    colors = _resolve_colors()

    # Latitude bins (degrees: negative = S, positive = N)
    lats = np.array([-30, -20, -10, 0, 10, 20, 30], dtype=float)
    bar_width = 7.7

    # % of wetter sites (positive) and % of drier sites (negative)
    wetter_pct = np.array([100.0, 71.5, 66.0, 26.0, 12.0, 5.0, 11.5])
    drier_pct = np.array([0.0, -4.5, -10.0, -34.0, -82.5, -81.0, -66.5])

    # Simulated rainfall change (mm day^-1) mean and uncertainty envelope
    x_curve = np.array([
        -37, -35, -33, -31, -29, -27, -25, -23, -21, -19,
        -17, -15, -14, -12, -10, -8, -6, -4, -2, -1,
        1, 3, 5, 7, 9, 11, 13, 15, 17, 19,
        21, 23, 25, 27, 29, 31, 33, 35, 37
    ], dtype=float)

    y_mean = np.array([
        -0.02, -0.005, 0.00, 0.015, 0.030, 0.062, 0.078, 0.095, 0.115, 0.148,
        0.192, 0.255, 0.292, 0.382, 0.470, 0.335, 0.205, 0.090, 0.055, 0.030,
        -0.068, -0.055, -0.108, -0.245, -0.355, -0.415, -0.335, -0.220, -0.150, -0.140,
        -0.130, -0.120, -0.108, -0.090, -0.098, -0.108, -0.090, -0.078, -0.045
    ], dtype=float)

    y_high = np.array([
        0.04, 0.055, 0.06, 0.075, 0.095, 0.140, 0.175, 0.212, 0.242, 0.288,
        0.348, 0.445, 0.500, 0.628, 0.742, 0.610, 0.495, 0.370, 0.285, 0.220,
        0.175, 0.312, 0.365, 0.158, -0.012, -0.178, -0.142, -0.068, -0.010, -0.048,
        -0.062, -0.062, -0.042, -0.010, 0.002, -0.012, -0.002, -0.008, 0.012
    ], dtype=float)

    y_low = np.array([
        -0.075, -0.062, -0.052, -0.035, -0.025, -0.020, -0.012, -0.005, 0.005, 0.022,
        0.048, 0.088, 0.108, 0.152, 0.192, 0.072, -0.055, -0.205, -0.170, -0.170,
        -0.285, -0.415, -0.575, -0.655, -0.702, -0.658, -0.532, -0.382, -0.282, -0.235,
        -0.202, -0.180, -0.178, -0.182, -0.202, -0.202, -0.172, -0.148, -0.115
    ], dtype=float)

    # Exact aspect ratio matched to reference (769 x 618 -> 1.244)
    fig = plt.figure(figsize=(6.40, 5.14), facecolor="#FFFFFF")
    ax = fig.add_axes([0.168, 0.162, 0.615, 0.688])
    ax2 = ax.twinx()

    # Axis ranges
    ax.set_xlim(-36.8, 36.8)
    ax.set_ylim(-100.0, 100.0)
    ax2.set_ylim(-1.0, 1.0)

    # Ensure bars sit on ax (lower zorder) and line/band sit on ax2 (higher zorder)
    ax.set_zorder(1)
    ax2.set_zorder(3)
    ax.patch.set_visible(False)

    # Bars
    ax.bar(
        lats, wetter_pct, width=bar_width, color=colors["wet_bar"],
        edgecolor="none", linewidth=0, zorder=1
    )
    ax.bar(
        lats, drier_pct, width=bar_width, color=colors["dry_bar"],
        edgecolor="none", linewidth=0, zorder=1
    )

    # Vertical dotted line at 0 deg (visible through bars and band)
    ax2.plot(
        [0.0, 0.0], [-1.0, 1.0],
        color="#1C1C1C", linestyle=(0, (0.9, 2.5)), linewidth=1.05, zorder=2.5
    )

    # Shaded confidence band and mean curve on right axis
    ax2.fill_between(
        x_curve, y_low, y_high,
        color=colors["band"], alpha=0.38, edgecolor="none", linewidth=0, zorder=2
    )
    ax2.plot(
        x_curve, y_mean,
        color=colors["line"], linewidth=2.35, solid_joinstyle="round",
        solid_capstyle="round", zorder=4
    )

    # Horizontal zero baseline + tick crosses at latitude bin centers
    ax.axhline(0.0, color=colors["zero"], linewidth=0.95, zorder=3)
    for lat in lats:
        ax.plot([lat, lat], [-2.8, 2.8], color="#222222", linewidth=0.9, zorder=3.2)

    # Spines styling
    for spine in ("top", "bottom"):
        ax.spines[spine].set_visible(True)
        ax.spines[spine].set_color("#222222")
        ax.spines[spine].set_linewidth(0.95)
        ax2.spines[spine].set_visible(False)

    # Hide default left spine of ax and draw split two-tone spine
    ax.spines["left"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax2.spines["left"].set_visible(False)

    ax.plot(
        [0.0, 0.0], [0.5, 1.0], transform=ax.transAxes,
        color=colors["wet_spine"], linewidth=1.15, clip_on=False, zorder=5
    )
    ax.plot(
        [0.0, 0.0], [0.0, 0.5], transform=ax.transAxes,
        color=colors["dry_spine"], linewidth=1.15, clip_on=False, zorder=5
    )

    # Right spine colored to match orange line
    ax2.spines["right"].set_visible(True)
    ax2.spines["right"].set_color(colors["line"])
    ax2.spines["right"].set_linewidth(1.1)

    # X-axis ticks (top & bottom inward, labels rotated)
    x_labels = ["30° S", "20° S", "10° S", "0°", "10° N", "20° N", "30° N"]
    ax.set_xticks(lats)
    ax.set_xticklabels(x_labels, fontsize=11.5, color="#111111", rotation=28, ha="center", rotation_mode="default")
    ax.tick_params(
        axis="x", which="major", direction="in", length=4.0, width=0.9,
        color="#222222", top=True, bottom=True, pad=5
    )

    # Left Y-axis ticks (unsigned 100, 50, 0, 50, 100 with matching colors)
    y_ticks_left = [-100, -50, 0, 50, 100]
    y_labels_left = ["100", "50", "0", "50", "100"]
    ax.set_yticks(y_ticks_left)
    ax.set_yticklabels(y_labels_left, fontsize=11.5, color="#111111")
    ax.tick_params(
        axis="y", which="major", direction="in", length=3.8, width=0.95,
        pad=5, left=True, right=False
    )
    # Color left tick marks to match split spine
    for tick, val in zip(ax.yaxis.get_major_ticks(), y_ticks_left):
        if val > 0:
            tick.tick1line.set_color(colors["wet_spine"])
        elif val < 0:
            tick.tick1line.set_color(colors["dry_spine"])
        else:
            tick.tick1line.set_color(colors["zero"])

    # Right Y-axis ticks
    y_ticks_right = [-1.0, -0.5, 0.0, 0.5, 1.0]
    y_labels_right = ["−1.0", "−0.5", "0", "0.5", "1.0"]
    ax2.set_yticks(y_ticks_right)
    ax2.set_yticklabels(y_labels_right, fontsize=11.5, color="#111111")
    ax2.tick_params(
        axis="y", which="major", direction="in", length=3.8, width=0.95,
        color=colors["line"], pad=5, left=False, right=True
    )

    # Left split y-axis labels with inline colored legend dashes
    # Top label: wetter sites (centered in upper half [0.5, 1.0])
    ax.plot(
        [-0.155, -0.155], [0.535, 0.590], transform=ax.transAxes,
        color=colors["wet_spine"], linewidth=1.8, solid_capstyle="butt", clip_on=False
    )
    ax.text(
        -0.155, 0.610, "偏湿站点占比 (%)",
        transform=ax.transAxes, rotation=90,
        ha="center", va="bottom", fontsize=11.0, color="#111111", clip_on=False
    )

    # Bottom label: drier sites (centered in lower half [0.0, 0.5])
    ax.plot(
        [-0.155, -0.155], [0.040, 0.095], transform=ax.transAxes,
        color=colors["dry_spine"], linewidth=1.8, solid_capstyle="butt", clip_on=False
    )
    ax.text(
        -0.155, 0.115, "偏干站点占比 (%)",
        transform=ax.transAxes, rotation=90,
        ha="center", va="bottom", fontsize=11.0, color="#111111", clip_on=False
    )

    # Right y-axis label with inline orange legend dash (centered around y=0.50)
    ax2.plot(
        [1.160, 1.160], [0.275, 0.335], transform=ax2.transAxes,
        color=colors["line"], linewidth=1.8, solid_capstyle="butt", clip_on=False
    )
    ax2.text(
        1.160, 0.358, "模拟降水变化量",
        transform=ax2.transAxes, rotation=90,
        ha="center", va="bottom", fontsize=11.5, color="#111111", clip_on=False
    )
    ax2.text(
        1.226, 0.50, r"(mm day$^{-1}$)",
        transform=ax2.transAxes, rotation=90,
        ha="center", va="center", fontsize=11.5, color="#111111", clip_on=False
    )

    # Panel label "a" at top left
    fig.text(0.064, 0.892, "a", fontsize=17.0, fontweight="bold", color="#000000", ha="left", va="bottom")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
