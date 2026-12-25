import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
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


def _resolve_colors():
    default_colors = [
        "#525556",  # x = 0   (charcoal gray)
        "#C39B63",  # x = 25  (tan/gold)
        "#1269B1",  # x = 40  (deep blue)
        "#1C9D65",  # x = 55  (emerald green)
        "#E31A2D",  # x = 85  (crimson red)
    ]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if pal and len(pal) >= 5:
            return [pal[i % len(pal)] for i in range(5)]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 5)]
    return default_colors


def _tint_color(hex_color, factor=0.22):
    rgb = np.array(matplotlib.colors.to_rgb(hex_color))
    tinted = rgb + (1.0 - rgb) * factor
    return tuple(np.clip(tinted, 0.0, 1.0))


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    is_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    accent_color = colors[4]

    # Reference dimensions: 1163 x 988 (ar = 1.1771)
    fig = plt.figure(figsize=(6.4, 5.44), facecolor="#FFFFFF")

    # Main axes: exact proportional placement matching reference spines
    ax = fig.add_axes([0.143, 0.156, 0.813, 0.775])
    ax.set_facecolor("#FFFFFF")

    # ------------------------------------------------------------------
    # Data series (main log-log plot)
    # ------------------------------------------------------------------
    s0_x = np.array([
        462, 470, 474, 478, 484, 488, 498, 506, 513,
        520, 525, 531, 537, 545, 550, 557, 563
    ], dtype=float)
    s0_y = np.array([
        7.8, 8.8, 8.0, 8.8, 9.8, 13.0, 19.5, 25.0, 41.0,
        67.0, 105.0, 178.0, 215.0, 240.0, 265.0, 295.0, 330.0
    ], dtype=float)

    s25_x = np.array([
        492, 505, 511, 513, 518, 526.0, 533, 543, 553, 560, 564, 570, 574
    ], dtype=float)
    s25_y = np.array([
        6.9, 9.8, 13.0, 10.0, 15.0, 28.0, 115.0, 415.0, 555.0, 625.0, 830.0, 1100.0, 1320.0
    ], dtype=float)

    s40_x = np.array([
        498, 511, 515, 523.5, 535, 542, 547, 553, 557, 559, 572, 580
    ], dtype=float)
    s40_y = np.array([
        17.5, 12.0, 18.0, 32.0, 27.0, 78.0, 180.0, 565.0, 650.0, 695.0, 1180.0, 1480.0
    ], dtype=float)

    s55_x = np.array([
        536, 542, 545, 549, 553, 557, 562, 566, 572, 576,
        585, 592, 602, 616, 625, 634, 642, 648
    ], dtype=float)
    s55_y = np.array([
        5.7, 6.8, 6.8, 5.7, 6.8, 10.5, 27.0, 70.0, 142.0, 175.0,
        250.0, 315.0, 380.0, 480.0, 550.0, 580.0, 660.0, 700.0
    ], dtype=float)

    s85_x = np.array([
        566, 568, 576, 588, 592, 595, 600, 604, 609, 613,
        617, 622, 632, 655, 664, 678, 692
    ], dtype=float)
    s85_y = np.array([
        6.8, 9.0, 8.8, 9.0, 9.8, 7.6, 15.5, 29.0, 95.0, 145.0,
        215.0, 280.0, 360.0, 510.0, 570.0, 610.0, 680.0
    ], dtype=float)

    # Power-law dashed fit lines (exact slope matching printed nonlinearity)
    fits = [
        (508.0, 536.0, 520.0, 68.0, 41.0, colors[0], (3.5, 2.0)),
        (515.0, 538.0, 525.0, 29.0, 86.0, colors[1], (1.8, 1.8)),
        (532.0, 548.5, 541.0, 70.0, 107.0, colors[2], (3.5, 1.8)),
        (555.0, 572.0, 564.0, 48.0, 121.0, colors[3], (3.5, 1.8)),
        (599.5, 612.0, 605.0, 35.0, 156.0, colors[4], (3.5, 1.8)),
    ]
    for x0, x1, xa, ya, slope, col, dsh in fits:
        xx = np.linspace(x0, x1, 60)
        yy = ya * (xx / xa) ** slope
        line, = ax.plot(xx, yy, color=col, lw=1.25, zorder=2)
        line.set_dashes(dsh)

    # Dashed ellipse highlighting reconstruction region (exact ellipse in log-log space)
    theta = np.linspace(0, 2 * np.pi, 240)
    ex_c = 0.5 * (np.log10(526.0) + np.log10(608.0))
    ex_r = 0.5 * (np.log10(608.0) - np.log10(526.0))
    ey_c = 0.5 * (np.log10(18.0) + np.log10(96.0))
    ey_r = 0.5 * (np.log10(96.0) - np.log10(18.0))
    ellipse_x = 10.0 ** (ex_c + ex_r * np.cos(theta))
    ellipse_y = 10.0 ** (ey_c + ey_r * np.sin(theta))
    ell_line, = ax.plot(ellipse_x, ellipse_y, color="#6B6E70", lw=1.25, zorder=1)
    ell_line.set_dashes((5.0, 3.0))

    # Plot scatter series with exact shapes and sizes
    series_spec = [
        (s0_x, s0_y, "o", colors[0], 7.0, "0"),
        (s25_x, s25_y, "D", colors[1], 6.6, "25"),
        (s40_x, s40_y, "^", colors[2], 7.7, "40"),
        (s55_x, s55_y, "v", colors[3], 7.7, "55"),
        (s85_x, s85_y, "o", colors[4], 7.0, "85"),
    ]
    handles = []
    for xs, ys, mkr, col, ms, lbl in series_spec:
        (h,) = ax.plot(
            xs,
            ys,
            linestyle="none",
            marker=mkr,
            markersize=ms,
            markerfacecolor=col,
            markeredgecolor=col,
            markeredgewidth=0.6,
            label=lbl,
            zorder=4,
        )
        handles.append(h)

    # Log-log scales & exact ticks
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(450, 709)
    ax.set_ylim(5.0, 8100.0)

    x_major = [450, 500, 550, 600, 650, 700]
    x_minor = [
        460, 470, 480, 490,
        510, 520, 530, 540,
        560, 570, 580, 590,
        610, 620, 630, 640,
        660, 670, 680, 690,
    ]
    ax.xaxis.set_major_locator(FixedLocator(x_major))
    ax.xaxis.set_major_formatter(FixedFormatter([str(v) for v in x_major]))
    ax.xaxis.set_minor_locator(FixedLocator(x_minor))
    ax.xaxis.set_minor_formatter(NullFormatter())

    y_major = [10, 100, 1000]
    y_minor = [
        6, 7, 8, 9,
        20, 30, 40, 50, 60, 70, 80, 90,
        200, 300, 400, 500, 600, 700, 800, 900,
        2000, 3000, 4000, 5000, 6000, 7000, 8000,
    ]
    ax.yaxis.set_major_locator(FixedLocator(y_major))
    ax.yaxis.set_major_formatter(FixedFormatter([r"$10^{1}$", r"$10^{2}$", r"$10^{3}$"]))
    ax.yaxis.set_minor_locator(FixedLocator(y_minor))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="both", which="major", direction="out", length=5.5, width=0.9, labelsize=10.5, pad=4)
    ax.tick_params(axis="both", which="minor", direction="out", length=3.0, width=0.7)
    ax.tick_params(axis="x", which="both", top=False)
    ax.tick_params(axis="y", which="both", right=False)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")

    ax.set_xlabel(r"激发强度 ($\mathrm{kW\ cm}^{-2}$)", fontsize=11.5, labelpad=6, color="#1A1A1A")
    ax.set_ylabel("信号强度 (a.u.)", fontsize=11.5, labelpad=6, color="#1A1A1A")

    # ------------------------------------------------------------------
    # Annotations on main plot
    # ------------------------------------------------------------------
    ax.text(503.0, 59.0, r"41 $\pm$ 6", fontsize=10.3, color="#1A1A1A", ha="center", va="center")
    ax.text(580.0, 610.0, r"86 $\pm$ 15", fontsize=10.3, color="#1A1A1A", ha="center", va="center")
    ax.text(578.0, 2150.0, r"107 $\pm$ 25", fontsize=10.3, color="#1A1A1A", ha="center", va="center")
    ax.text(642.0, 1180.0, r"121 $\pm$ 10", fontsize=10.3, color="#1A1A1A", ha="center", va="center")
    ax.text(613.5, 43.0, r"156 $\pm$ 15", fontsize=10.3, color="#1A1A1A", ha="left", va="center")

    ax.text(
        578.5,
        41.5,
        "结构重构后",
        fontsize=9.6,
        color="#1A1A1A",
        ha="center",
        va="center",
        zorder=5,
        bbox=dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.80),
    )

    # Top-right formula with red highlighted dopant index
    t1 = ax.text(0.612, 0.905, r"$\mathrm{NaY}_{85-x}$", transform=ax.transAxes, fontsize=11.2, color="#1A1A1A", ha="left", va="center")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bb1 = t1.get_window_extent(renderer=renderer).transformed(ax.transAxes.inverted())
    t2 = ax.text(bb1.x1, 0.905, r"$\mathrm{Lu}_x$", transform=ax.transAxes, fontsize=11.2, color=accent_color, ha="left", va="center")
    fig.canvas.draw()
    bb2 = t2.get_window_extent(renderer=renderer).transformed(ax.transAxes.inverted())
    ax.text(bb2.x1, 0.905, r"$\mathrm{F}_4$:Tm(15%)", transform=ax.transAxes, fontsize=11.2, color="#1A1A1A", ha="left", va="center")

    ax.text(0.845, 0.808, r"$\lambda_{\mathrm{Em}}$ = 805 nm", transform=ax.transAxes, fontsize=10.6, color="#1A1A1A", ha="center", va="center")

    # Legend in bottom-right with red title "x ="
    leg = ax.legend(
        handles=handles,
        labels=["0", "25", "40", "55", "85"],
        title=r"$x =$",
        frameon=False,
        loc="lower right",
        bbox_to_anchor=(0.990, 0.045),
        handletextpad=0.35,
        labelspacing=0.45,
        borderpad=0.2,
        markerscale=1.08,
        fontsize=10.4,
        title_fontsize=10.8,
    )
    leg.get_title().set_color(accent_color)
    leg.get_title().set_ha("left")
    leg._legend_box.align = "left"

    # Panel label 'b'
    fig.text(0.040, 0.916, "b", fontsize=13.5, fontweight="bold", color="#1A1A1A", ha="left", va="center")

    # ------------------------------------------------------------------
    # Inset bar chart (Nonlinearity / 非线性度)
    # ------------------------------------------------------------------
    # Shares left edge with main axes; right spine holds y-ticks 0..160
    ax_in = fig.add_axes([0.143, 0.619, 0.285, 0.310])
    ax_in.set_facecolor("#FFFFFF")

    bar_labels = ["0", "25", "40", "55", "85"]
    bar_pos = np.arange(5, dtype=float)
    bar_means = np.array([41.6, 86.2, 107.6, 121.7, 156.0])
    bar_errs = np.array([6.0, 15.0, 25.0, 10.0, 15.0])

    # Individual replicate measurements matching reference dot clusters
    replicates = [
        np.array([34.5, 38.0, 41.2, 46.5, 48.0]),
        np.array([69.0, 74.5, 86.0, 100.0, 101.5]),
        np.array([82.0, 92.0, 111.0, 114.5, 144.0]),
        np.array([109.5, 114.0, 121.0, 129.0, 134.5]),
        np.array([139.0, 143.0, 154.0, 168.0, 176.0]),
    ]
    offsets = [
        np.array([-0.10, -0.02, 0.09, -0.07, 0.04]),
        np.array([0.05, -0.04, 0.08, -0.10, 0.02]),
        np.array([0.08, -0.07, -0.09, 0.01, 0.03]),
        np.array([0.04, -0.05, -0.09, 0.07, -0.02]),
        np.array([0.09, -0.04, 0.06, -0.07, 0.02]),
    ]

    ax_in.bar(
        bar_pos,
        bar_means,
        width=0.66,
        color=colors,
        edgecolor="none",
        zorder=2,
    )
    ax_in.errorbar(
        bar_pos,
        bar_means,
        yerr=bar_errs,
        fmt="none",
        ecolor="#111111",
        elinewidth=1.25,
        capsize=4.0,
        capthick=1.15,
        zorder=3,
    )
    for i in range(5):
        dot_col = _tint_color(colors[i], factor=0.18)
        ax_in.scatter(
            bar_pos[i] + offsets[i],
            replicates[i],
            s=13.5,
            facecolor=dot_col,
            edgecolor="#111111",
            linewidths=0.75,
            zorder=4,
        )

    ax_in.set_xlim(-0.52, 4.52)
    ax_in.set_ylim(0.0, 188.0)
    ax_in.set_xticks(bar_pos)
    ax_in.set_xticklabels(bar_labels, fontsize=10.0)
    ax_in.set_yticks([0, 40, 80, 120, 160])
    ax_in.set_yticklabels(["0", "40", "80", "120", "160"], fontsize=10.0)

    ax_in.yaxis.tick_right()
    ax_in.tick_params(axis="y", which="major", left=False, right=True, direction="out", length=3.8, width=0.85, pad=3.5)
    ax_in.tick_params(axis="x", which="major", top=False, bottom=True, direction="out", length=3.2, width=0.85, pad=3.5)

    ax_in.spines["top"].set_visible(False)
    ax_in.spines["left"].set_visible(False)
    ax_in.spines["right"].set_linewidth(0.85)
    ax_in.spines["right"].set_color("#222222")
    ax_in.spines["bottom"].set_linewidth(0.85)
    ax_in.spines["bottom"].set_color("#222222")

    ax_in.text(0.045, 0.90, "非线性度", transform=ax_in.transAxes, fontsize=10.5, color="#1A1A1A", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
