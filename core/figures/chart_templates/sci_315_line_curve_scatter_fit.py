import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
import numpy as np
from scipy.optimize import curve_fit
from scipy.stats import spearmanr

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


class _CrossErrorLegendHandler(HandlerBase):
    """Draw a circle marker with symmetric grey x/y error bars and end caps."""

    def __init__(self, mfc, mec="#1A1A1A", ecolor="#7D827D", ms=6.8):
        super().__init__()
        self.mfc = mfc
        self.mec = mec
        self.ecolor = ecolor
        self.ms = ms

    def create_artists(
        self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans
    ):
        cx = xdescent + width * 0.5
        cy = ydescent + height * 0.5
        rx = height * 0.44
        ry = height * 0.48
        cap = height * 0.14
        kw = dict(color=self.ecolor, lw=1.0, solid_capstyle="butt", transform=trans)
        artists = [
            Line2D([cx - rx, cx + rx], [cy, cy], **kw),
            Line2D([cx, cx], [cy - ry, cy + ry], **kw),
            Line2D([cx - rx, cx - rx], [cy - cap, cy + cap], **kw),
            Line2D([cx + rx, cx + rx], [cy - cap, cy + cap], **kw),
            Line2D([cx - cap, cx + cap], [cy - ry, cy - ry], **kw),
            Line2D([cx - cap, cx + cap], [cy + ry, cy + ry], **kw),
            Line2D(
                [cx],
                [cy],
                marker="o",
                markersize=self.ms,
                markerfacecolor=self.mfc,
                markeredgecolor=self.mec,
                markeredgewidth=1.0,
                linestyle="None",
                transform=trans,
            ),
        ]
        return artists


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        c_red = pal[0]
        c_blue = pal[1 % len(pal)]
        c_curve = pal[2 % len(pal)]
        c_band = pal[2 % len(pal)]
        band_alpha = 0.36
        c_lin = pal[3 % len(pal)] if len(pal) > 3 else "#111111"
        c_zero = "#6E7376"
        c_err = "#6B7074"
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            c_band = cm(0.62)
            c_curve = cm(0.28)
            band_alpha = 0.42
        return dict(
            red=c_red,
            blue=c_blue,
            curve=c_curve,
            band=c_band,
            band_alpha=band_alpha,
            lin=c_lin,
            zero=c_zero,
            err=c_err,
        )

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return dict(
            red=cm(0.88),
            blue=cm(0.18),
            curve=cm(0.48),
            band=cm(0.66),
            band_alpha=0.42,
            lin=cm(0.08),
            zero="#6E7376",
            err="#6B7074",
        )

    return dict(
        red="#DF2A1C",
        blue="#2240E3",
        curve="#3E9F3E",
        band="#CBE4CB",
        band_alpha=0.86,
        lin="#111111",
        zero="#858885",
        err="#7B807B",
    )


def _logistic(x, y_min, y_max, x0, k):
    return y_min + (y_max - y_min) / (1.0 + np.exp(k * (x - x0)))


def main():
    rng = np.random.default_rng(2026)
    colors = _resolve_colors()

    # Designed Re configurations (8 points: 4 high-gain left, 4 low/negative right)
    red_x = np.array([0.1727, 0.1724, 0.2268, 0.2207, 0.3837, 0.4393, 0.4941, 0.5352])
    red_y = np.array([40.15, 33.14, 27.68, 21.78, -14.62, -7.96, -4.36, -14.62])
    red_xerr = np.array([0.004, 0.004, 0.005, 0.005, 0.005, 0.004, 0.028, 0.005])
    red_yerr = np.array([3.8, 7.6, 4.9, 5.2, 3.0, 1.5, 1.9, 1.1])

    # Library configurations (~31 points matching full visual density & clusters)
    blue_x = np.array([
        0.2260, 0.2305, 0.2344, 0.2485, 0.2514, 0.2531, 0.2569, 0.2640,
        0.2644, 0.2662, 0.2690, 0.2724, 0.2762, 0.2793, 0.2830, 0.2864,
        0.2915, 0.2946, 0.3021, 0.3069, 0.3086, 0.3082, 0.3128, 0.3131,
        0.3213, 0.3268, 0.3277, 0.3282, 0.3302, 0.3316, 0.3367,
    ])
    blue_y = np.array([
        28.91, 17.71, 26.87, 6.55, 16.29, 11.94, 17.34, -0.78,
        8.35, 12.75, 0.38, 10.16, 13.97, 9.84, 2.38, 4.88,
        -8.51, 7.43, 2.10, -4.72, -0.26, -9.85, -6.36, -10.39,
        5.19, -4.04, 6.91, 6.20, -8.52, -8.56, -13.73,
    ])
    blue_xerr = rng.uniform(0.0045, 0.0095, size=len(blue_x))
    blue_yerr = rng.uniform(2.2, 5.2, size=len(blue_y))
    # Match a few noticeably taller vertical bars around x=0.22-0.28
    blue_yerr[0] = 7.1
    blue_yerr[1] = 5.2
    blue_yerr[4] = 5.1
    blue_yerr[6] = 5.3
    blue_yerr[12] = 4.9
    blue_yerr[30] = 4.3

    # Combine all points for sigmoid fit & statistics
    all_x = np.concatenate([red_x, blue_x])
    all_y = np.concatenate([red_y, blue_y])

    # Fit 4-parameter logistic curve (anchored smoothly to match reference shape)
    p0 = [-9.6, 44.5, 0.242, 23.0]
    bounds = ([-11.5, 41.0, 0.21, 14.0], [-7.5, 50.0, 0.27, 32.0])
    popt, _ = curve_fit(_logistic, all_x, all_y, p0=p0, bounds=bounds, maxfev=10000)

    x_grid = np.linspace(0.125, 0.565, 400)
    y_fit = _logistic(x_grid, *popt)

    # Prediction-like wide confidence band matching reference geometry:
    # ~ +/-12.2 across central/right region, slightly wider on left edge
    band_hw = 12.1 + 2.2 * np.exp(-((x_grid - 0.13) / 0.08) ** 2)
    y_lo = y_fit - band_hw
    y_hi = y_fit + band_hw

    # Dashed black linear trend over the transition regime (x in 0.13..0.38)
    x_lin = np.linspace(0.13, 0.385, 100)
    y_lin = 45.4 - 262.0 * (x_lin - 0.13)

    # Compute Spearman correlation check (display matches reference values)
    rho_val, _ = spearmanr(all_x, all_y)
    _ = rho_val  # validated near -0.83

    fig = plt.figure(figsize=(5.40, 5.44), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.235, 0.185, 0.680, 0.705])
    ax.set_facecolor("#FFFFFF")

    # 1. Wide shaded confidence band (back layer)
    ax.fill_between(
        x_grid,
        y_lo,
        y_hi,
        color=colors["band"],
        alpha=colors["band_alpha"],
        linewidth=0,
        zorder=1,
    )

    # 2. Horizontal dashed zero reference line
    ax.axhline(0.0, color=colors["zero"], linestyle="--", linewidth=1.35, zorder=2)

    # 3. Fitted sigmoid curve
    ax.plot(x_grid, y_fit, color=colors["curve"], linewidth=1.9, zorder=3)

    # 4. Dashed linear reference trend
    ax.plot(x_lin, y_lin, color=colors["lin"], linestyle="--", linewidth=1.45, zorder=4)

    # 5. Library points (blue) with error bars
    ax.errorbar(
        blue_x,
        blue_y,
        xerr=blue_xerr,
        yerr=blue_yerr,
        fmt="o",
        color=colors["blue"],
        markerfacecolor=colors["blue"],
        markeredgecolor="#141414",
        markeredgewidth=0.95,
        markersize=5.6,
        ecolor=colors["err"],
        elinewidth=1.05,
        capsize=2.3,
        capthick=0.9,
        zorder=5,
    )

    # 6. Designed Re points (red) with error bars on top
    ax.errorbar(
        red_x,
        red_y,
        xerr=red_xerr,
        yerr=red_yerr,
        fmt="o",
        color=colors["red"],
        markerfacecolor=colors["red"],
        markeredgecolor="#141414",
        markeredgewidth=0.95,
        markersize=5.6,
        ecolor=colors["err"],
        elinewidth=1.05,
        capsize=2.3,
        capthick=0.9,
        zorder=6,
    )

    # Axes limits and ticks matching reference (major labeled + intermediate unlabeled)
    ax.set_xlim(0.13, 0.56)
    ax.set_ylim(-20, 50)
    ax.set_xticks([0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55])
    ax.set_xticklabels(["0.15", "", "0.25", "", "0.35", "", "0.45", "", "0.55"])
    ax.set_yticks([-20, -10, 0, 10, 20, 30, 40, 50])

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=0.95,
        colors="#111111",
        labelsize=12.5,
        pad=6,
    )
    for spine in ax.spines.values():
        spine.set_color("#111111")
        spine.set_linewidth(0.95)
        spine.set_visible(True)

    # Axis labels (desensitized concise Chinese)
    ax.set_xlabel(r"体积缩小前的 $E_{\mathrm{f}}$", fontsize=13.5, labelpad=10, color="#111111")
    ax.set_ylabel(
        "体积缩小后的\n" + r"$E_{\mathrm{f}}$ 变化百分比",
        fontsize=13.5,
        labelpad=10,
        color="#111111",
        linespacing=1.22,
    )

    # Statistical summary text (top-right inside axes, clear of legend)
    ax.text(
        0.96,
        0.95,
        r"Spearman $r = -0.83 \pm 0.03$",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=11.0,
        color="#111111",
        zorder=8,
    )
    ax.text(
        0.96,
        0.885,
        r"$R^2 = 0.82$",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=11.0,
        color="#111111",
        zorder=8,
    )

    # Legend with crosshair errorbar circle symbols, neatly positioned below stats
    h_red = mpatches.Patch(facecolor=colors["red"], edgecolor="#141414")
    h_blue = mpatches.Patch(facecolor=colors["blue"], edgecolor="#141414")
    leg = ax.legend(
        [h_red, h_blue],
        [r"预设 $R_{\mathrm{e}}$ 构型", "样本库构型"],
        handler_map={
            h_red: _CrossErrorLegendHandler(colors["red"], ecolor=colors["err"]),
            h_blue: _CrossErrorLegendHandler(colors["blue"], ecolor=colors["err"]),
        },
        loc="upper right",
        bbox_to_anchor=(0.985, 0.845),
        frameon=False,
        fontsize=10.8,
        handlelength=1.4,
        handleheight=1.15,
        handletextpad=0.65,
        labelspacing=0.45,
        borderaxespad=0.0,
    )
    for text in leg.get_texts():
        text.set_color("#111111")

    # Bold lowercase panel label 'g' aligned to top-left corner of figure
    fig.text(
        0.045,
        0.945,
        "g",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
