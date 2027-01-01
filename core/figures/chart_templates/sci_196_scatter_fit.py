import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return original reference colors unless theme recolor env vars are set."""
    orig = {
        "data": "#45C1BD",
        "ohmic": "#AA3788",
        "tfl": "#453092",
        "child": "#1784BA",
        "line_dark": "#222222",
    }
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        return {
            "data": pal[0],
            "ohmic": pal[1],
            "tfl": pal[2],
            "child": pal[3],
            "line_dark": "#222222",
        }
    return orig


def generate_data():
    """Generate piecewise log-log J-V curve matching reference SCLC behavior."""
    # Ohmic region: V = 0.30 to 2.55 V, step 0.05 V (log-log slope ~ 1.01)
    v_ohmic = np.arange(0.30, 2.56, 0.05)
    j0_ohmic = 20.3
    n_ohmic = 1.005
    j_ohmic = j0_ohmic * (v_ohmic ** n_ohmic)

    # TFL steep transition region: V = 2.60 to 2.75 V
    v_tfl = np.array([2.60, 2.65, 2.70, 2.75])
    # Smooth steep power-law rise from Ohmic (~52) to Child (~80)
    j_tfl = np.array([53.5, 62.5, 72.2, 80.5])

    # Child's law region: V = 2.80 to 3.05 V (slope ~ 2.0)
    v_child = np.array([2.80, 2.85, 2.90, 2.95, 3.00, 3.05])
    j_child = np.array([84.2, 87.3, 90.4, 93.6, 97.0, 99.8])

    v_all = np.concatenate([v_ohmic, v_tfl, v_child])
    j_all = np.concatenate([j_ohmic, j_tfl, j_child])

    # Subtle realistic smooth perturbation on the Ohmic curve (tiny, deterministic)
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 0.004, size=v_all.shape)
    j_all = j_all * (1.0 + noise)
    # Keep endpoints crisp
    j_all[0] = j0_ohmic * (0.30 ** n_ohmic)

    # Fit line segments (extending past transition kinks exactly as in reference)
    v_fit_ohmic = np.array([0.30, 3.12])
    j_fit_ohmic = j0_ohmic * (v_fit_ohmic ** n_ohmic)

    # TFL steep line: log-log fit passing through the steep rise
    v_tfl_anchor1, j_tfl_anchor1 = 2.50, 40.5
    v_tfl_anchor2, j_tfl_anchor2 = 2.85, 114.0
    n_tfl = np.log10(j_tfl_anchor2 / j_tfl_anchor1) / np.log10(v_tfl_anchor2 / v_tfl_anchor1)
    v_fit_tfl = np.array([2.50, 2.85])
    j_fit_tfl = j_tfl_anchor1 * ((v_fit_tfl / v_tfl_anchor1) ** n_tfl)

    # Child's line: exact slope n = 2.0
    v_child_ref, j_child_ref = 2.80, 83.2
    v_fit_child = np.array([2.50, 3.28])
    j_fit_child = j_child_ref * ((v_fit_child / v_child_ref) ** 2.0)

    return v_all, j_all, (v_fit_ohmic, j_fit_ohmic), (v_fit_tfl, j_fit_tfl), (v_fit_child, j_fit_child)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()
    v_all, j_all, fit_ohmic, fit_tfl, fit_child = generate_data()

    # Match reference image aspect ratio 777x611 (ar = 1.272)
    fig, ax = plt.subplots(figsize=(6.48, 5.10), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Reserve exact margins resembling reference layout
    fig.subplots_adjust(left=0.165, right=0.925, bottom=0.165, top=0.925)

    ax.set_xscale("log")
    ax.set_yscale("log")

    # Axis limits matched tightly to reference
    ax.set_xlim(0.30, 3.55)
    ax.set_ylim(4.80, 148.0)

    # Plot data series: thin dark connecting line + hollow thick-edged cyan circles
    ax.plot(
        v_all, j_all,
        color="#333333",
        linewidth=0.85,
        marker="o",
        markersize=7.6,
        markerfacecolor="#FFFFFF",
        markeredgecolor=colors["data"],
        markeredgewidth=2.1,
        zorder=3,
        clip_on=False,
    )

    # Plot the three piecewise power-law fit lines on top of markers
    ax.plot(
        fit_ohmic[0], fit_ohmic[1],
        color=colors["ohmic"],
        linewidth=2.2,
        solid_capstyle="butt",
        zorder=4,
    )
    ax.plot(
        fit_tfl[0], fit_tfl[1],
        color=colors["tfl"],
        linewidth=2.0,
        solid_capstyle="butt",
        zorder=5,
    )
    ax.plot(
        fit_child[0], fit_child[1],
        color=colors["child"],
        linewidth=2.0,
        solid_capstyle="butt",
        zorder=5,
    )

    # Bottom colored regime bars using blended transform (x=data, y=axes fraction)
    trans = ax.get_xaxis_transform()
    bar_y0 = 0.004
    bar_h = 0.022
    v_b0, v_b1, v_b2, v_b3 = 0.302, 2.585, 2.755, 3.065

    rect_ohmic = mpatches.Rectangle(
        (v_b0, bar_y0), v_b1 - v_b0, bar_h,
        facecolor=colors["ohmic"], edgecolor="none",
        transform=trans, zorder=4, clip_on=False,
    )
    rect_tfl = mpatches.Rectangle(
        (v_b1 + 0.005, bar_y0), v_b2 - v_b1 - 0.005, bar_h,
        facecolor=colors["tfl"], edgecolor="none",
        transform=trans, zorder=4, clip_on=False,
    )
    rect_child = mpatches.Rectangle(
        (v_b2 + 0.005, bar_y0), v_b3 - v_b2 - 0.005, bar_h,
        facecolor=colors["child"], edgecolor="none",
        transform=trans, zorder=4, clip_on=False,
    )
    ax.add_patch(rect_ohmic)
    ax.add_patch(rect_tfl)
    ax.add_patch(rect_child)

    # Leader lines and localized regime labels above the colored bars
    bar_top = bar_y0 + bar_h
    # Ohmic (center in log-space visually near 0.78 V)
    x_ohm_lbl = 0.785
    ax.plot(
        [x_ohm_lbl, x_ohm_lbl], [bar_top, bar_top + 0.026],
        color=colors["line_dark"], linewidth=0.95, transform=trans, zorder=5,
    )
    ax.text(
        x_ohm_lbl, bar_top + 0.036, "欧姆区",
        transform=trans, ha="center", va="bottom",
        fontsize=11.0, color="#111111",
    )

    # TFL (leader line kinks slightly left to keep spacious separation)
    x_tfl_mid = np.sqrt(v_b1 * v_b2)
    ax.plot(
        [x_tfl_mid, x_tfl_mid, 2.52], [bar_top, bar_top + 0.017, bar_top + 0.032],
        color=colors["line_dark"], linewidth=0.95, transform=trans, zorder=5,
    )
    ax.text(
        2.53, bar_top + 0.038, "陷阱填充区",
        transform=trans, ha="right", va="bottom",
        fontsize=10.5, color="#111111",
    )

    # Child's law (leader line kinks slightly right)
    x_child_mid = np.sqrt(v_b2 * v_b3)
    ax.plot(
        [x_child_mid, x_child_mid, 2.98], [bar_top, bar_top + 0.017, bar_top + 0.032],
        color=colors["line_dark"], linewidth=0.95, transform=trans, zorder=5,
    )
    ax.text(
        2.96, bar_top + 0.038, "Child区",
        transform=trans, ha="left", va="bottom",
        fontsize=10.5, color="#111111",
    )

    # Spines & ticks styling (Nature crisp outward ticks)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.xaxis.set_major_locator(FixedLocator([0.3, 1.0, 3.0]))
    ax.xaxis.set_major_formatter(FixedFormatter(["0.3", "1", "3"]))
    ax.xaxis.set_minor_locator(FixedLocator([0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 2.0]))
    ax.xaxis.set_minor_formatter(NullFormatter())

    ax.yaxis.set_major_locator(FixedLocator([10, 30, 100]))
    ax.yaxis.set_major_formatter(FixedFormatter(["10", "30", "100"]))
    ax.yaxis.set_minor_locator(FixedLocator([6, 7, 8, 9, 20, 40, 50, 60, 70, 80, 90]))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=1.35, color="#111111", labelsize=12.0, pad=5)
    ax.tick_params(axis="both", which="minor", direction="out", length=2.9, width=1.05, color="#111111")

    # Axis labels (Chinese with clean math notation)
    ax.set_xlabel("电压 (V)", fontsize=13.0, color="#111111", labelpad=8)
    ax.set_ylabel(r"电流密度 ($\mathrm{A\ cm^{-2}}$)", fontsize=13.0, color="#111111", labelpad=8)

    # Top-left data legend
    data_handle = Line2D(
        [0], [0],
        color="#333333", linewidth=0.9,
        marker="o", markersize=7.2,
        markerfacecolor="#FFFFFF",
        markeredgecolor=colors["data"],
        markeredgewidth=2.1,
    )
    leg1 = ax.legend(
        [data_handle], [r"单晶 $\mathrm{Cu_2O(111)}$"],
        loc="upper left", bbox_to_anchor=(0.032, 0.962),
        frameon=False, handlelength=2.45, handletextpad=0.65,
        fontsize=12.0,
    )
    ax.add_artist(leg1)

    # Slope legend header and colored bars
    ax.text(
        0.075, 0.808, r"$J \propto V^{n}$",
        transform=ax.transAxes, ha="left", va="center",
        fontsize=12.0, color="#111111",
    )

    slope_handles = [
        Line2D([0], [0], color=colors["ohmic"], linewidth=2.2, solid_capstyle="butt"),
        Line2D([0], [0], color=colors["tfl"], linewidth=2.2, solid_capstyle="butt"),
        Line2D([0], [0], color=colors["child"], linewidth=2.2, solid_capstyle="butt"),
    ]
    slope_labels = [r"$n = 1$", r"$n > 3$", r"$n = 2$"]
    ax.legend(
        slope_handles, slope_labels,
        loc="upper left", bbox_to_anchor=(0.032, 0.785),
        frameon=False, handlelength=2.55, handletextpad=0.55,
        labelspacing=0.58, fontsize=11.8,
    )

    # Parameter annotation block (lower right open area)
    param_x = 0.505
    ax.text(
        param_x, 0.320, r"$\mu = 15.4\ \mathrm{cm^{2}\ V^{-1}\ s^{-1}}$",
        transform=ax.transAxes, ha="left", va="center",
        fontsize=11.5, color="#111111",
    )
    ax.text(
        param_x, 0.236, r"$\rho = 4.7 \times 10^{3}\ \Omega\ \mathrm{cm}$",
        transform=ax.transAxes, ha="left", va="center",
        fontsize=11.5, color="#111111",
    )
    ax.text(
        param_x, 0.152, r"$n_{\mathrm{traps}} \approx 2.18 \times 10^{15}\ \mathrm{cm^{-3}}$",
        transform=ax.transAxes, ha="left", va="center",
        fontsize=11.5, color="#111111",
    )

    # Panel label 'k' at top-left matching reference
    fig.text(
        0.042, 0.872, "k",
        fontsize=18.5, fontweight="bold", color="#111111",
        ha="left", va="bottom",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.18)
    plt.close(fig)


if __name__ == "__main__":
    main()
