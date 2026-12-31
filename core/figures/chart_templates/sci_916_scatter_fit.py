# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
import numpy as np
from scipy import stats

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _lighten(color, amount=0.68):
    r, g, b, _ = to_rgba(color)
    return (r + (1.0 - r) * amount, g + (1.0 - g) * amount, b + (1.0 - b) * amount)


def _resolve_colors():
    custom_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    custom_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if custom_palette:
        pal = get_palette("auto")
        cols = [pal[i % len(pal)] for i in range(3)]
        bands = [_lighten(c, 0.52) for c in cols]
    elif custom_cmap:
        cmap = plt.get_cmap(custom_cmap)
        cols = [cmap(v) for v in (0.18, 0.52, 0.86)]
        bands = [_lighten(c, 0.52) for c in cols]
    else:
        cols = ["#FE9E49", "#4DC2F7", "#7F7F7F"]
        bands = ["#FFE2C9", "#C4EAFB", "#D7D7D7"]
    return cols, bands


def _ols_band(x, y, n_grid=200, ci=0.95):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    res = stats.linregress(x, y)
    x_grid = np.linspace(x.min(), x.max(), n_grid)
    y_fit = res.intercept + res.slope * x_grid
    y_hat = res.intercept + res.slope * x
    s_err = np.sqrt(np.sum((y - y_hat) ** 2) / (n - 2))
    x_mean = np.mean(x)
    ss_x = np.sum((x - x_mean) ** 2)
    t_val = stats.t.ppf((1.0 + ci) / 2.0, df=n - 2)
    margin = t_val * s_err * np.sqrt(1.0 / n + (x_grid - x_mean) ** 2 / ss_x)
    return x_grid, y_fit, y_fit - margin, y_fit + margin, res.rvalue ** 2, res.pvalue


def _format_stat_title(r2, pval):
    if pval < 0.001:
        stars = "***"
    elif pval < 0.01:
        stars = "**"
    elif pval < 0.05:
        stars = "*"
    else:
        stars = ""

    if r2 >= 0.1:
        r2_str = f"{r2:.3f}"
    else:
        r2_str = f"{r2:.4f}"

    if pval < 0.001:
        p_str = f"{pval:.4f}"
    elif pval < 0.05:
        p_str = f"{pval:.4f}"
    elif pval < 0.1:
        p_str = f"{pval:.4f}"
    else:
        p_str = f"{pval:.3f}"

    return f"$R^2$ = {r2_str}, {stars}$P$ = {p_str}"


def build_figure():
    col_colors, band_colors = _resolve_colors()

    # Row 1: 工况 A (n = 12)
    y_a = np.array([549, 547, 541, 437, 434, 422, 402, 374, 339, 331, 310, 273], dtype=float)
    x_c = np.array([127, 198, 133, 179, -6, 37, 82, 78, 94, -24, 72, -68], dtype=float)
    x_d = np.array([96, 98, 166, 112, 173, 183, 156, 178, 105, 132, 112, 173], dtype=float)
    x_e = np.array([58, 239, 17, 7, 267, 7, 67, 17, 349, 12, 272, 120], dtype=float)

    # Row 2: 工况 B (n = 14)
    y_b = np.array([508, 504, 479, 445, 424, 336, 257, 205, 181, 179, 170, 164, 113, 97], dtype=float)
    x_f = np.array([413, 230, 257, 446, 215, 278, 298, 205, 206, 116, 76, 85, 50, -59], dtype=float)
    x_g = np.array([104, 138, 118, 120, 275, 188, 200, 131, 204, 109, 162, 174, 197, 175], dtype=float)
    x_h = np.array([44, 39, 95, 275, 26, 16, 2, 16, 11, 12, 22, 65, 29, 5], dtype=float)

    # Exact aspect ratio matching 1250x962 (AR = 1.2994)
    fig = plt.figure(figsize=(7.8, 6.0), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", fontsize=1)

    lefts = [0.116, 0.429, 0.742]
    ax_w = 0.204
    ax_h = 0.266
    bottoms = [0.622, 0.170]
    header_ys = [0.937, 0.485]
    panel_ys = [0.908, 0.456]
    panel_xs = [0.041, 0.354, 0.667]
    row_names = ["工况 A", "工况 B"]

    x_labels = [
        "协同交互阶段\n增益时长 (s)",
        "基线外部探测时长 (s)",
        "基线自稳调节时长 (s)",
    ]
    y_label = "响应持续时间 (s)"

    panels = [
        # (row, col, tag, x, y, xlim, xticks, ylim, yticks, stat_override)
        (0, 0, "c", x_c, y_a, (-100, 250), [-100, 0, 100, 200], (200, 600), [200, 300, 400, 500, 600]),
        (0, 1, "d", x_d, y_a, (80, 190), [80, 100, 120, 140, 160, 180], (200, 600), [200, 300, 400, 500, 600]),
        (0, 2, "e", x_e, y_a, (0, 400), [0, 100, 200, 300, 400], (200, 600), [200, 300, 400, 500, 600]),
        (1, 0, "f", x_f, y_b, (-100, 500), [-100, 0, 100, 200, 300, 400, 500], (0, 600), [0, 200, 400, 600]),
        (1, 1, "g", x_g, y_b, (80, 280), [100, 150, 200, 250], (0, 600), [0, 200, 400, 600]),
        (1, 2, "h", x_h, y_b, (0, 300), [0, 100, 200, 300], (0, 600), [0, 200, 400, 600]),
    ]

    # Row section header lines and labels
    line_x0, line_x1 = 0.072, 0.946
    line_mid = 0.509
    for r in range(2):
        hy = header_ys[r]
        line = plt.Line2D(
            [line_x0, line_x1], [hy, hy],
            transform=fig.transFigure,
            color="#989899", linewidth=1.15, solid_capstyle="butt", zorder=1
        )
        fig.add_artist(line)
        fig.text(
            line_mid, hy, row_names[r],
            ha="center", va="center",
            fontsize=9.5, color="#1A1A1A",
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=3.5),
            zorder=2
        )

    for r, c, tag, x, y, xlim, xticks, ylim, yticks in panels:
        ax = fig.add_axes([lefts[c], bottoms[r], ax_w, ax_h])
        col_c = col_colors[c]
        band_c = band_colors[c]

        xg, yf, lo, hi, r2, pval = _ols_band(x, y, n_grid=240, ci=0.95)
        lo_clip = np.clip(lo, ylim[0], ylim[1])
        hi_clip = np.clip(hi, ylim[0], ylim[1])

        ax.fill_between(xg, lo_clip, hi_clip, color=band_c, edgecolor="none", alpha=0.92, zorder=1)
        ax.plot(xg, yf, color=col_c, linewidth=1.45, zorder=3)
        ax.scatter(
            x, y, s=24, color=col_c, edgecolor="none", alpha=0.96,
            clip_on=False, zorder=4
        )

        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.spines["left"].set_color("#222222")
        ax.spines["bottom"].set_color("#222222")

        ax.tick_params(
            axis="both", which="major", direction="out",
            length=3.5, width=0.75, color="#222222",
            labelsize=8.3, pad=3.0
        )

        ax.set_ylabel(y_label, fontsize=8.8, color="#1A1A1A", labelpad=4.5)
        ax.set_xlabel(x_labels[c], fontsize=8.8, color="#1A1A1A", labelpad=5.0, linespacing=1.22)

        ax.set_title(
            _format_stat_title(r2, pval),
            fontsize=8.8, color="#1A1A1A", pad=6.5
        )

        fig.text(
            panel_xs[c], panel_ys[r], tag,
            ha="left", va="center",
            fontsize=12.8, fontweight="bold", color="#000000"
        )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
