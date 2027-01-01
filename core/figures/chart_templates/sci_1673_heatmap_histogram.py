import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (line_color, band_color) respecting runtime palette overrides."""
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        line_col = pal[0]
        rgb = np.array(mcolors.to_rgb(line_col))
        band_col = tuple(np.clip(0.38 * rgb + 0.62 * np.ones(3), 0.0, 1.0))
        return line_col, band_col
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        line_col = cmap(0.78)
        rgb = np.array(line_col[:3])
        band_col = tuple(np.clip(0.38 * rgb + 0.62 * np.ones(3), 0.0, 1.0))
        return line_col, band_col
    # Default colors matching the original Nature Geoscience reference figure
    return "#006BB6", "#C3DFEF"


def _asym_lognorm(x, amp, center, sig_l, sig_r=None):
    """Asymmetric Gaussian in log10(x) space."""
    if sig_r is None:
        sig_r = sig_l
    lx = np.log10(x)
    lc = np.log10(center)
    sig = np.where(lx < lc, sig_l, sig_r)
    return amp * np.exp(-0.5 * ((lx - lc) / sig) ** 2)


def _make_grid():
    return np.logspace(0, 3, 450)


def _build_curves():
    """Generate 1:1 synthetic particle size distribution data (median, q25, q75)."""
    x = _make_grid()
    data = {}

    # ------------------------------------------------------------------
    # Row a
    # ------------------------------------------------------------------
    # a(i): Measured — sharp nucleation burst spike in upper band at ~3.5 nm,
    # subtle left noise on median, broad peak at ~55 nm, shoulder at ~170 nm
    m_a0 = x >= 3.3
    xa0 = x[m_a0]
    med_a0 = (
        _asym_lognorm(xa0, 1140, 52, 0.34, 0.25)
        + _asym_lognorm(xa0, 420, 175, 0.19, 0.16)
        + _asym_lognorm(xa0, 195, 5.2, 0.08, 0.22)
        + _asym_lognorm(xa0, 110, 12.0, 0.16, 0.16)
    )
    # Subtle realistic measurement roughness on low end (<18 nm)
    wiggle_a0 = (
        48 * np.exp(-0.5 * ((np.log10(xa0) - 0.72) / 0.12) ** 2) * np.sin(36 * np.log10(xa0))
        + 25 * np.exp(-0.5 * ((np.log10(xa0) - 1.55) / 0.25) ** 2) * np.sin(24 * np.log10(xa0))
    )
    med_a0 = np.clip(med_a0 + wiggle_a0, 0, None)
    med_a0[xa0 < 4.5] *= np.clip((xa0[xa0 < 4.5] - 3.3) / 1.2, 0, 1)
    # Ensure curve smoothly goes to zero at small end
    lo_a0 = (
        _asym_lognorm(xa0, 680, 55, 0.25, 0.22)
        + _asym_lognorm(xa0, 210, 165, 0.18, 0.15)
        + _asym_lognorm(xa0, 45, 11.5, 0.22, 0.22)
    )
    lo_a0 = np.minimum(lo_a0, med_a0 * 0.75)
    lo_a0[xa0 < 5.2] *= np.clip((xa0[xa0 < 5.2] - 4.0) / 1.2, 0, 1)
    hi_a0 = (
        _asym_lognorm(xa0, 2060, 49, 0.34, 0.27)
        + _asym_lognorm(xa0, 740, 155, 0.22, 0.18)
        + _asym_lognorm(xa0, 2920, 3.62, 0.032, 0.055)
        + _asym_lognorm(xa0, 480, 6.2, 0.16, 0.18)
    )
    hi_a0 = np.maximum(hi_a0, med_a0 * 1.15)
    hi_a0[xa0 < 3.45] = np.linspace(0, hi_a0[xa0 >= 3.45][0], np.sum(xa0 < 3.45))
    data[(0, 0)] = ("line", xa0, med_a0, lo_a0, hi_a0)

    # a(ii): SALSA sectional histogram
    bins_salsa = np.array([3.0, 7.0, 17.5, 47.0, 96.0, 195.0, 385.0, 760.0, 1000.0])
    data[(0, 1)] = (
        "step",
        bins_salsa,
        np.array([22, 105, 125, 905, 238, 46, 8, 2]),
        np.array([5, 32, 40, 415, 85, 10, 0, 0]),
        np.array([108, 308, 365, 1720, 475, 105, 22, 6]),
    )

    # a(iii): HAM bimodal (32 nm & 180 nm)
    med_a2 = _asym_lognorm(x, 54, 32, 0.19, 0.19) + _asym_lognorm(x, 132, 180, 0.20, 0.18)
    lo_a2 = _asym_lognorm(x, 26, 32, 0.17, 0.17) + _asym_lognorm(x, 66, 175, 0.18, 0.17)
    hi_a2 = _asym_lognorm(x, 122, 33, 0.20, 0.20) + _asym_lognorm(x, 234, 182, 0.21, 0.19)
    data[(0, 2)] = ("line", x, med_a2, lo_a2, hi_a2)

    # a(iv): NorESM sharp unimodal peak (~62 nm)
    med_a3 = _asym_lognorm(x, 2720, 62, 0.16, 0.19)
    lo_a3 = _asym_lognorm(x, 1280, 58, 0.15, 0.18)
    hi_a3 = _asym_lognorm(x, 4920, 67, 0.16, 0.19)
    data[(0, 3)] = ("line", x, med_a3, lo_a3, hi_a3)

    # a(v): UKESM skewed peak at ~158 nm with left shoulder ~65 nm
    med_a4 = _asym_lognorm(x, 630, 162, 0.18, 0.16) + _asym_lognorm(x, 260, 72, 0.18, 0.16)
    lo_a4 = _asym_lognorm(x, 345, 160, 0.17, 0.15) + _asym_lognorm(x, 120, 72, 0.17, 0.15)
    hi_a4 = _asym_lognorm(x, 965, 158, 0.19, 0.17) + _asym_lognorm(x, 420, 72, 0.19, 0.17)
    data[(0, 4)] = ("line", x, med_a4, lo_a4, hi_a4)

    # ------------------------------------------------------------------
    # Row b
    # ------------------------------------------------------------------
    # b(i): Measured — main peak ~58 nm + right shoulder ~145 nm
    m_b0 = x >= 5.5
    xb0 = x[m_b0]
    med_b0 = _asym_lognorm(xb0, 452, 58, 0.24, 0.19) + _asym_lognorm(xb0, 278, 150, 0.19, 0.17)
    lo_b0 = _asym_lognorm(xb0, 232, 56, 0.21, 0.18) + _asym_lognorm(xb0, 138, 145, 0.18, 0.16)
    hi_b0 = _asym_lognorm(xb0, 1055, 60, 0.24, 0.21) + _asym_lognorm(xb0, 565, 160, 0.20, 0.18)
    data[(1, 0)] = ("line", xb0, med_b0, lo_b0, hi_b0)

    # b(ii): SALSA sectional histogram
    data[(1, 1)] = (
        "step",
        bins_salsa,
        np.array([38, 162, 105, 255, 75, 12, 3, 1]),
        np.array([8, 65, 30, 102, 12, 0, 0, 0]),
        np.array([145, 402, 365, 725, 222, 68, 22, 5]),
    )

    # b(iii): HAM strong bimodal (32 nm & 162 nm)
    med_b2 = _asym_lognorm(x, 62, 32, 0.18, 0.18) + _asym_lognorm(x, 36, 162, 0.19, 0.18)
    lo_b2 = _asym_lognorm(x, 31, 32, 0.17, 0.17) + _asym_lognorm(x, 16, 160, 0.18, 0.17)
    hi_b2 = _asym_lognorm(x, 121, 33, 0.19, 0.19) + _asym_lognorm(x, 113, 165, 0.20, 0.19)
    data[(1, 2)] = ("line", x, med_b2, lo_b2, hi_b2)

    # b(iv): NorESM sharp unimodal peak (~62 nm)
    med_b3 = _asym_lognorm(x, 1700, 62, 0.17, 0.20)
    lo_b3 = _asym_lognorm(x, 720, 56, 0.16, 0.19)
    hi_b3 = _asym_lognorm(x, 3530, 65, 0.16, 0.20)
    data[(1, 3)] = ("line", x, med_b3, lo_b3, hi_b3)

    # b(v): UKESM main peak ~180 nm + left shoulder ~65 nm
    med_b4 = _asym_lognorm(x, 308, 182, 0.17, 0.15) + _asym_lognorm(x, 82, 66, 0.20, 0.18)
    lo_b4 = _asym_lognorm(x, 158, 180, 0.16, 0.14) + _asym_lognorm(x, 34, 65, 0.18, 0.16)
    hi_b4 = _asym_lognorm(x, 495, 178, 0.18, 0.16) + _asym_lognorm(x, 185, 68, 0.21, 0.19)
    data[(1, 4)] = ("line", x, med_b4, lo_b4, hi_b4)

    # ------------------------------------------------------------------
    # Row c
    # ------------------------------------------------------------------
    # c(i): Measured bimodal (~35 nm & ~128 nm)
    m_c0 = x >= 5.0
    xc0 = x[m_c0]
    med_c0 = (
        _asym_lognorm(xc0, 91, 34, 0.24, 0.21)
        + _asym_lognorm(xc0, 74, 128, 0.19, 0.17)
        + _asym_lognorm(xc0, 7, 7.0, 0.22, 0.22)
    )
    lo_c0 = (
        _asym_lognorm(xc0, 50, 34, 0.21, 0.20)
        + _asym_lognorm(xc0, 38, 126, 0.18, 0.16)
    )
    hi_c0 = (
        _asym_lognorm(xc0, 302, 32, 0.20, 0.19)
        + _asym_lognorm(xc0, 168, 124, 0.21, 0.18)
        + _asym_lognorm(xc0, 26, 9.0, 0.18, 0.18)
    )
    data[(2, 0)] = ("line", xc0, med_c0, lo_c0, hi_c0)

    # c(ii): SALSA sectional histogram
    data[(2, 1)] = (
        "step",
        bins_salsa,
        np.array([52, 215, 545, 165, 52, 12, 3, 1]),
        np.array([15, 92, 290, 55, 8, 0, 0, 0]),
        np.array([285, 672, 955, 465, 195, 50, 12, 4]),
    )

    # c(iii): HAM iconic trimodal (nucleation ~1.8 nm, Aitken ~30 nm, tiny ~175 nm)
    med_c2 = (
        _asym_lognorm(x, 36, 1.82, 0.22, 0.22)
        + _asym_lognorm(x, 192, 30, 0.19, 0.19)
        + _asym_lognorm(x, 14, 172, 0.18, 0.17)
    )
    lo_c2 = (
        _asym_lognorm(x, 8, 1.82, 0.18, 0.18)
        + _asym_lognorm(x, 102, 30, 0.17, 0.17)
        + _asym_lognorm(x, 4, 172, 0.16, 0.16)
    )
    hi_c2 = (
        _asym_lognorm(x, 502, 1.86, 0.20, 0.20)
        + _asym_lognorm(x, 396, 29, 0.20, 0.20)
        + _asym_lognorm(x, 46, 168, 0.21, 0.18)
    )
    data[(2, 2)] = ("line", x, med_c2, lo_c2, hi_c2)

    # c(iv): NorESM sharp unimodal peak (~60 nm)
    med_c3 = _asym_lognorm(x, 222, 60, 0.18, 0.20)
    lo_c3 = _asym_lognorm(x, 95, 55, 0.17, 0.19)
    hi_c3 = _asym_lognorm(x, 456, 63, 0.17, 0.20)
    data[(2, 3)] = ("line", x, med_c3, lo_c3, hi_c3)

    # c(v): UKESM main peak ~162 nm + faint left lobe ~38 nm
    med_c4 = _asym_lognorm(x, 108, 162, 0.18, 0.16) + _asym_lognorm(x, 5, 38, 0.24, 0.20)
    lo_c4 = _asym_lognorm(x, 52, 160, 0.16, 0.15)
    hi_c4 = _asym_lognorm(x, 164, 160, 0.18, 0.16) + _asym_lognorm(x, 32, 36, 0.22, 0.19)
    data[(2, 4)] = ("line", x, med_c4, lo_c4, hi_c4)

    return data


def _plot_step_panel(ax, edges, med, lo, hi, line_col, band_col):
    """Draw sectional histogram median step outline + shaded [lo, hi] bars."""
    # Shaded IQR rectangles per bin
    for i in range(len(med)):
        ax.fill_between(
            [edges[i], edges[i + 1]],
            [lo[i], lo[i]],
            [hi[i], hi[i]],
            color=band_col,
            linewidth=0,
            zorder=1,
        )
    # Continuous step outline matching reference (vertical walls between bins)
    xs = [edges[0], edges[0]]
    ys = [0.0, med[0]]
    for i in range(len(med)):
        xs.append(edges[i + 1])
        ys.append(med[i])
        if i + 1 < len(med):
            xs.append(edges[i + 1])
            ys.append(med[i + 1])
    xs.append(edges[-1])
    ys.append(0.0)
    ax.plot(xs, ys, color=line_col, linewidth=1.75, solid_capstyle="butt", zorder=3)


def main():
    line_col, band_col = _resolve_colors()
    data = _build_curves()

    col_titles = ["实测数据", "SALSA", "HAM", "NorESM", "UKESM"]
    row_labels = ["a", "b", "c"]
    sub_labels = ["(i)", "(ii)", "(iii)", "(iv)", "(v)"]

    # Exact y-limits & major y-ticks for each (row, col)
    y_specs = {
        (0, 0): ((0, 3120), [0, 500, 1000, 1500, 2000, 2500, 3000]),
        (0, 1): ((0, 1600), [0, 500, 1000, 1500]),
        (0, 2): ((0, 250), [0, 50, 100, 150, 200, 250]),
        (0, 3): ((0, 5000), [0, 1000, 2000, 3000, 4000, 5000]),
        (0, 4): ((0, 1200), [0, 200, 400, 600, 800, 1000, 1200]),
        (1, 0): ((0, 1200), [0, 200, 400, 600, 800, 1000, 1200]),
        (1, 1): ((0, 800), [0, 200, 400, 600, 800]),
        (1, 2): ((0, 150), [0, 50, 100, 150]),
        (1, 3): ((0, 4000), [0, 1000, 2000, 3000, 4000]),
        (1, 4): ((0, 600), [0, 100, 200, 300, 400, 500, 600]),
        (2, 0): ((0, 308), [0, 50, 100, 150, 200, 250, 300]),
        (2, 1): ((0, 1000), [0, 200, 400, 600, 800, 1000]),
        (2, 2): ((0, 600), [0, 100, 200, 300, 400, 500, 600]),
        (2, 3): ((0, 500), [0, 100, 200, 300, 400, 500]),
        (2, 4): ((0, 200), [0, 50, 100, 150, 200]),
    }

    fig, axes = plt.subplots(
        3,
        5,
        figsize=(11.2, 6.0),
        sharex=True,
        gridspec_kw={"wspace": 0.34, "hspace": 0.12},
    )
    fig.subplots_adjust(left=0.078, right=0.988, top=0.922, bottom=0.088)

    comma_fmt = mticker.FuncFormatter(lambda y, _: f"{int(round(y)):,}")

    for r in range(3):
        for c in range(5):
            ax = axes[r, c]
            kind = data[(r, c)][0]
            if kind == "line":
                _, xp, med, lo, hi = data[(r, c)]
                ax.fill_between(xp, lo, hi, color=band_col, linewidth=0, zorder=1)
                ax.plot(xp, med, color=line_col, linewidth=1.75, zorder=3)
            else:
                _, edges, med, lo, hi = data[(r, c)]
                _plot_step_panel(ax, edges, med, lo, hi, line_col, band_col)

            ax.set_xscale("log")
            ax.set_xlim(1e0, 1e3)
            ax.set_xticks([1e0, 1e1, 1e2, 1e3])
            ax.xaxis.set_minor_locator(
                mticker.LogLocator(base=10.0, subs=np.arange(2, 10), numticks=12)
            )
            ax.xaxis.set_minor_formatter(mticker.NullFormatter())

            ylim, yticks = y_specs[(r, c)]
            ax.set_ylim(*ylim)
            ax.set_yticks(yticks)
            ax.yaxis.set_major_formatter(comma_fmt)

            # Full crisp black rectangular border with inward ticks on left & bottom only
            for sp in ax.spines.values():
                sp.set_visible(True)
                sp.set_color("#222222")
                sp.set_linewidth(0.85)
            ax.tick_params(
                axis="x",
                which="major",
                direction="in",
                top=False,
                bottom=True,
                length=4.0,
                width=0.75,
                labelsize=8.5,
                pad=4,
            )
            ax.tick_params(
                axis="x",
                which="minor",
                direction="in",
                top=False,
                bottom=True,
                length=2.3,
                width=0.6,
            )
            ax.tick_params(
                axis="y",
                which="major",
                direction="in",
                right=False,
                left=True,
                length=4.0,
                width=0.75,
                labelsize=8.5,
                pad=4,
            )

            if r < 2:
                ax.tick_params(axis="x", labelbottom=False)
            else:
                ax.set_xticklabels([r"$10^0$", r"$10^1$", r"$10^2$", r"$10^3$"])

            if r == 0:
                ax.set_title(col_titles[c], fontsize=10.5, pad=8, color="#111111")

            if c == 0:
                ax.set_ylabel(
                    r"d$n$/dlog $D_{\mathrm{p}}$ ($\mathrm{cm}^{-3}$)",
                    fontsize=9.5,
                    color="#111111",
                    labelpad=6,
                )

            # Subpanel label (i)-(v)
            ax.text(
                0.04,
                0.94,
                sub_labels[c],
                transform=ax.transAxes,
                fontsize=9.5,
                va="top",
                ha="left",
                color="#111111",
                zorder=5,
            )

        # Row bold panel tag (a, b, c) outside top-left of col 0
        pos = axes[r, 0].get_position()
        fig.text(
            0.008,
            pos.y1 + (0.012 if r == 0 else -0.002),
            row_labels[r],
            fontsize=13.5,
            fontweight="bold",
            va="top",
            ha="left",
            color="#111111",
        )

    # Shared bottom x-axis label centered under the grid
    axes[2, 2].set_xlabel(r"粒径 $D_{\mathrm{p}}$ (nm)", fontsize=10.0, labelpad=6, color="#111111")

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
