import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.legend_handler import HandlerBase
import numpy as np
from scipy.interpolate import make_interp_spline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


class _BandLineObject:
    """Legend proxy carrying a curve color and CI band color."""

    def __init__(self, line_color, band_alpha=0.28):
        self.line_color = line_color
        self.band_alpha = band_alpha


class _BandLineHandler(HandlerBase):
    """Draw a translucent CI rectangle with a centered solid curve line."""

    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        rect = Rectangle(
            (xdescent, ydescent + height * 0.08),
            width,
            height * 0.84,
            facecolor=orig_handle.line_color,
            edgecolor="none",
            alpha=orig_handle.band_alpha,
            transform=trans,
        )
        line = Line2D(
            [xdescent, xdescent + width],
            [ydescent + height * 0.5, ydescent + height * 0.5],
            color=orig_handle.line_color,
            linewidth=1.55,
            solid_capstyle="butt",
            transform=trans,
        )
        return [rect, line]


def _resolve_colors():
    """Return default reference palette or theme-recolored palette when env hook is set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        return {
            "orange": pal[0],
            "blue": pal[3] if len(pal) > 3 else pal[1],
            "green": pal[2],
            "red": pal[4] if len(pal) > 4 else pal[1],
            "brown": pal[5] if len(pal) > 5 else pal[0],
            "ratio_main": pal[1],
            "ratio_alt": pal[0],
            "band_alpha": 0.30,
            "ratio_alpha": 0.25,
            "recolor": True,
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cols = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.30, 0.48, 0.68, 0.86)]
        return {
            "orange": cols[3],
            "blue": cols[0],
            "green": cols[2],
            "red": cols[4],
            "brown": cols[1],
            "ratio_main": cols[0],
            "ratio_alt": cols[3],
            "band_alpha": 0.30,
            "ratio_alpha": 0.25,
            "recolor": True,
        }

    return {
        "orange": "#DF8623",
        "blue": "#0070B1",
        "green": "#1B824A",
        "red": "#BB3B27",
        "brown": "#894F06",
        "ratio_main": "#1A1A1A",
        "ratio_alt": "#894F06",
        "band_alpha": 0.27,
        "ratio_alpha": 0.20,
        "recolor": False,
    }


def _smooth_log(xs, ys, lo, hi, n=260):
    """Smooth curve and CI bounds in log-space matching spline regression aesthetics."""
    xs = np.asarray(xs, dtype=float)
    x_grid = np.linspace(xs[0], xs[-1], n)
    k = min(3, len(xs) - 1)
    sp_y = make_interp_spline(xs, np.log(ys), k=k)(x_grid)
    sp_l = make_interp_spline(xs, np.log(lo), k=k)(x_grid)
    sp_h = make_interp_spline(xs, np.log(hi), k=k)(x_grid)
    return x_grid, np.exp(sp_y), np.exp(sp_l), np.exp(sp_h)


def _plot_band_curve(ax, spec, color, alpha, ls="-", lw=1.45, z=3):
    xs, ys, lo, hi = spec
    xg, yg, lg, hg = _smooth_log(xs, ys, lo, hi)
    ax.fill_between(xg, lg, hg, color=color, alpha=alpha, linewidth=0, zorder=z - 1)
    ax.plot(xg, yg, color=color, linestyle=ls, linewidth=lw, solid_capstyle="round", zorder=z)


def _style_rate_ax(ax, yticks, ylim, y_bounds, x_ticks=(2005, 2010, 2015, 2020, 2025), show_ylabel=True):
    ax.set_yscale("log")
    ax.set_xlim(2004.0, 2025.25)
    ax.set_ylim(ylim)

    ax.set_xticks(x_ticks)
    ax.set_xticklabels([str(t) for t in x_ticks], fontsize=8.4, color="#1A1A1A")
    ax.set_yticks(yticks)
    fmt = "{:.1f}" if yticks[0] < 3 else "{:.0f}"
    ax.set_yticklabels([fmt.format(t) for t in yticks], fontsize=7.6, color="#1A1A1A")
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.xaxis.set_minor_locator(mticker.NullLocator())

    ax.tick_params(axis="both", which="major", direction="in", length=5.2, width=0.85, color="#1A1A1A", pad=4.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["left"].set_bounds(y_bounds[0], y_bounds[1])
    ax.spines["bottom"].set_bounds(2005, 2025)

    ax.set_xlabel("观测周期", fontsize=10.5, fontweight="bold", color="#1A1A1A", labelpad=5.0)
    if show_ylabel:
        ax.set_ylabel("转移率（每百单元周期）", fontsize=10.5, fontweight="bold", color="#1A1A1A", labelpad=6.0)
    ax.set_facecolor("white")


def _style_ratio_ax(ax):
    ax.set_yscale("log")
    ax.set_xlim(2004.0, 2025.25)
    ax.set_ylim(0.20, 4.65)

    yticks = [0.25, 0.50, 1.00, 2.00, 4.00]
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{t:.2f}" for t in yticks], fontsize=9.0, color="#1A1A1A")
    ax.set_xticks([2005, 2010, 2015, 2020, 2025])
    ax.set_xticklabels(["2005", "2010", "2015", "2020", "2025"], fontsize=8.4, color="#1A1A1A")
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.xaxis.set_minor_locator(mticker.NullLocator())

    ax.tick_params(axis="both", which="major", direction="in", length=5.2, width=0.85, color="#1A1A1A", pad=4.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["left"].set_bounds(0.25, 4.00)
    ax.spines["bottom"].set_bounds(2005, 2025)

    ax.axhline(1.0, color="#222222", linewidth=0.95, zorder=1)
    ax.set_xlabel("观测周期", fontsize=10.5, fontweight="bold", color="#1A1A1A", labelpad=5.0)
    ax.set_ylabel("率比（95% 置信区间）", fontsize=10.5, fontweight="bold", color="#1A1A1A", labelpad=5.0)
    ax.set_facecolor("white")

    handles = [
        Line2D([0], [0], color="#1A1A1A", lw=1.35, ls="-", label="组别 A"),
        Line2D([0], [0], color="#1A1A1A", lw=1.35, ls=(0, (4.2, 2.5)), label="组别 B"),
    ]
    ax.legend(
        handles=handles,
        loc="lower right",
        bbox_to_anchor=(0.99, 0.04),
        frameon=False,
        fontsize=8.6,
        handlelength=1.9,
        handletextpad=0.65,
        labelspacing=0.35,
    )


def _build_data():
    """Digitized smooth multi-state transition rates and rate ratios (2004–2025)."""
    # Row 1: Transition to S1
    r1_a_s02 = (
        [2004, 2006, 2008, 2010, 2013, 2016, 2019, 2022, 2025],
        [11.2, 9.7, 8.6, 8.1, 8.15, 8.45, 8.30, 7.85, 7.15],
        [9.8, 8.8, 8.0, 7.6, 7.70, 8.00, 7.88, 7.38, 6.52],
        [12.8, 10.65, 9.25, 8.62, 8.62, 8.92, 8.76, 8.35, 7.86],
    )
    r1_a_s0 = (
        [2004, 2006, 2008, 2010, 2013, 2016, 2019, 2022, 2025],
        [8.60, 7.70, 7.05, 6.70, 6.62, 6.70, 6.60, 6.18, 5.45],
        [8.02, 7.30, 6.75, 6.45, 6.40, 6.48, 6.38, 5.95, 5.18],
        [9.22, 8.12, 7.36, 6.96, 6.85, 6.93, 6.83, 6.42, 5.74],
    )
    r1_b_s02 = (
        [2004, 2006, 2008, 2010, 2013, 2016, 2019, 2022, 2025],
        [13.0, 10.9, 9.40, 8.65, 8.55, 8.65, 8.20, 7.75, 7.50],
        [11.4, 9.95, 8.72, 8.10, 8.04, 8.14, 7.72, 7.22, 6.78],
        [14.8, 11.95, 10.12, 9.24, 9.08, 9.18, 8.70, 8.32, 8.28],
    )
    r1_b_s0 = (
        [2004, 2006, 2008, 2010, 2013, 2016, 2019, 2022, 2025],
        [6.65, 5.95, 5.32, 5.00, 5.05, 5.18, 5.08, 4.65, 4.18],
        [6.15, 5.65, 5.10, 4.82, 4.88, 5.00, 4.90, 4.48, 3.96],
        [7.20, 6.28, 5.55, 5.18, 5.22, 5.36, 5.26, 4.84, 4.42],
    )
    r1_rr_a = (
        [2004, 2007, 2010, 2015, 2020, 2025],
        [1.32, 1.24, 1.21, 1.25, 1.27, 1.31],
        [1.14, 1.14, 1.14, 1.18, 1.20, 1.19],
        [1.52, 1.35, 1.29, 1.33, 1.35, 1.44],
    )
    r1_rr_b = (
        [2004, 2007, 2010, 2015, 2020, 2025],
        [1.97, 1.80, 1.72, 1.67, 1.60, 1.78],
        [1.68, 1.64, 1.60, 1.56, 1.49, 1.58],
        [2.30, 1.98, 1.85, 1.79, 1.72, 2.00],
    )

    # Row 2: Transition to S2
    r2_a_s01 = (
        [2004, 2008, 2012, 2016, 2020, 2023, 2025],
        [3.55, 2.80, 2.22, 1.78, 1.48, 1.30, 1.21],
        [3.25, 2.68, 2.14, 1.71, 1.42, 1.24, 1.13],
        [3.88, 2.93, 2.30, 1.85, 1.54, 1.37, 1.29],
    )
    r2_a_s0 = (
        [2004, 2008, 2012, 2016, 2020, 2023, 2025],
        [2.40, 2.00, 1.68, 1.45, 1.28, 1.15, 1.05],
        [2.18, 1.90, 1.60, 1.39, 1.22, 1.09, 0.99],
        [2.65, 2.10, 1.75, 1.51, 1.34, 1.22, 1.12],
    )
    r2_b_s01 = (
        [2004, 2008, 2012, 2016, 2020, 2023, 2025],
        [4.30, 3.35, 2.58, 1.96, 1.58, 1.39, 1.30],
        [3.95, 3.20, 2.48, 1.88, 1.51, 1.32, 1.21],
        [4.68, 3.50, 2.68, 2.04, 1.65, 1.47, 1.40],
    )
    r2_b_s0 = (
        [2004, 2008, 2011, 2015, 2019, 2022, 2025],
        [2.28, 1.72, 1.47, 1.34, 1.22, 1.14, 1.09],
        [2.02, 1.62, 1.40, 1.28, 1.16, 1.07, 1.00],
        [2.57, 1.83, 1.54, 1.40, 1.28, 1.21, 1.18],
    )
    r2_rr_a = (
        [2004, 2008, 2012, 2016, 2020, 2025],
        [1.48, 1.39, 1.31, 1.22, 1.15, 1.15],
        [1.31, 1.30, 1.24, 1.16, 1.09, 1.06],
        [1.67, 1.49, 1.38, 1.28, 1.21, 1.25],
    )
    r2_rr_b = (
        [2004, 2007, 2010, 2014, 2018, 2022, 2025],
        [1.87, 1.94, 1.86, 1.58, 1.36, 1.24, 1.19],
        [1.60, 1.78, 1.74, 1.49, 1.28, 1.15, 1.07],
        [2.18, 2.11, 1.99, 1.68, 1.45, 1.34, 1.32],
    )

    # Row 3: Transition to S3
    r3_a_s02 = (
        [2004, 2006, 2008, 2010, 2012, 2015, 2018, 2022, 2025],
        [55.0, 42.5, 33.0, 26.8, 24.5, 23.0, 21.5, 19.3, 17.5],
        [49.0, 39.5, 31.2, 25.6, 23.6, 22.2, 20.7, 18.5, 16.3],
        [62.0, 45.8, 35.0, 28.0, 25.5, 23.8, 22.3, 20.1, 18.8],
    )
    r3_a_s012 = (
        [2004, 2007, 2010, 2013, 2016, 2020, 2025],
        [38.0, 32.0, 27.5, 24.2, 22.6, 21.0, 18.6],
        [34.5, 30.2, 26.4, 23.4, 21.9, 20.3, 17.7],
        [42.0, 34.0, 28.7, 25.0, 23.3, 21.7, 19.5],
    )
    r3_a_s0 = (
        [2004, 2006, 2008, 2010, 2012, 2015, 2018, 2022, 2025],
        [36.2, 27.8, 21.5, 17.2, 15.0, 14.0, 12.8, 11.7, 11.1],
        [34.5, 27.0, 21.0, 16.8, 14.7, 13.7, 12.5, 11.4, 10.8],
        [38.0, 28.6, 22.0, 17.6, 15.3, 14.3, 13.1, 12.0, 11.4],
    )
    r3_a_s01 = (
        [2004, 2006, 2008, 2010, 2013, 2016, 2020, 2025],
        [24.8, 21.2, 18.3, 16.3, 14.7, 14.1, 13.5, 12.6],
        [23.6, 20.5, 17.8, 15.9, 14.4, 13.8, 13.2, 12.3],
        [26.0, 22.0, 18.8, 16.7, 15.0, 14.4, 13.8, 12.9],
    )
    r3_b_s02 = (
        [2004, 2006, 2008, 2010, 2012, 2015, 2018, 2022, 2025],
        [53.5, 41.0, 31.8, 25.5, 23.0, 22.2, 21.0, 19.3, 19.1],
        [46.5, 38.0, 29.8, 24.2, 22.0, 21.3, 20.2, 18.4, 17.6],
        [61.5, 44.3, 33.9, 26.9, 24.0, 23.1, 21.9, 20.3, 20.7],
    )
    r3_b_s012 = (
        [2004, 2007, 2010, 2013, 2016, 2020, 2025],
        [34.8, 29.8, 25.8, 22.8, 21.1, 19.4, 18.6],
        [31.5, 28.2, 24.8, 22.0, 20.4, 18.7, 17.7],
        [38.5, 31.5, 26.9, 23.6, 21.8, 20.1, 19.6],
    )
    r3_b_s0 = (
        [2004, 2006, 2008, 2010, 2012, 2015, 2018, 2022, 2025],
        [31.0, 23.5, 17.8, 14.3, 13.3, 12.9, 12.1, 11.4, 11.1],
        [29.5, 22.8, 17.4, 14.0, 13.0, 12.6, 11.8, 11.1, 10.8],
        [32.6, 24.2, 18.2, 14.6, 13.6, 13.2, 12.4, 11.7, 11.4],
    )
    r3_b_s01 = (
        [2004, 2006, 2008, 2010, 2013, 2016, 2020, 2025],
        [20.6, 17.4, 14.8, 13.1, 12.2, 12.0, 11.7, 11.3],
        [19.5, 16.8, 14.4, 12.8, 11.9, 11.7, 11.4, 11.0],
        [21.8, 18.0, 15.2, 13.4, 12.5, 12.3, 12.0, 11.6],
    )
    r3_rr_br_a = (
        [2004, 2007, 2010, 2013, 2016, 2020, 2025],
        [0.69, 0.89, 1.05, 1.02, 0.97, 1.04, 1.08],
        [0.58, 0.81, 0.98, 0.96, 0.92, 0.98, 0.98],
        [0.82, 0.98, 1.12, 1.08, 1.02, 1.10, 1.19],
    )
    r3_rr_br_b = (
        [2004, 2007, 2010, 2013, 2016, 2020, 2025],
        [0.65, 0.88, 1.02, 0.99, 0.96, 1.00, 0.97],
        [0.53, 0.79, 0.94, 0.92, 0.90, 0.94, 0.87],
        [0.80, 0.98, 1.10, 1.06, 1.02, 1.07, 1.08],
    )
    r3_rr_bk_a = (
        [2004, 2007, 2010, 2014, 2018, 2022, 2025],
        [0.69, 0.85, 0.96, 0.99, 1.05, 1.11, 1.14],
        [0.64, 0.81, 0.93, 0.96, 1.02, 1.08, 1.09],
        [0.75, 0.89, 0.99, 1.02, 1.08, 1.14, 1.19],
    )
    r3_rr_bk_b = (
        [2004, 2007, 2010, 2014, 2018, 2022, 2025],
        [0.66, 0.82, 0.94, 0.97, 0.99, 1.01, 1.02],
        [0.60, 0.78, 0.91, 0.94, 0.96, 0.98, 0.97],
        [0.72, 0.86, 0.97, 1.00, 1.02, 1.04, 1.07],
    )

    return {
        "r1": (r1_a_s02, r1_a_s0, r1_b_s02, r1_b_s0, r1_rr_a, r1_rr_b),
        "r2": (r2_a_s01, r2_a_s0, r2_b_s01, r2_b_s0, r2_rr_a, r2_rr_b),
        "r3": (
            r3_a_s02, r3_a_s012, r3_a_s0, r3_a_s01,
            r3_b_s02, r3_b_s012, r3_b_s0, r3_b_s01,
            r3_rr_br_a, r3_rr_br_b, r3_rr_bk_a, r3_rr_bk_b,
        ),
    }


def _add_row_header(fig, y_title, y_legend, state_name, legend_items, x_center):
    """Add centered row title (mixed weight) and horizontal legend bar over the two left panels."""
    fig.text(
        x_center,
        y_title,
        f"转移至状态 $\\mathbf{{{state_name}}}$",
        ha="center",
        va="center",
        fontsize=15.0,
        color="#111111",
    )

    # Custom horizontal legend placed directly below title, with bold prefix drawn outside bbox
    handles = [_BandLineObject(col, band_alpha=0.30) for _, col in legend_items]
    labels = [lbl for lbl, _ in legend_items]
    handler_map = {_BandLineObject: _BandLineHandler()}

    leg = fig.legend(
        handles=handles,
        labels=labels,
        handler_map=handler_map,
        loc="center",
        bbox_to_anchor=(x_center + 0.018, y_legend),
        ncol=len(legend_items),
        frameon=False,
        fontsize=9.6,
        handlelength=1.15,
        handletextpad=0.45,
        columnspacing=1.05,
        borderpad=0.0,
    )
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bb = leg.get_window_extent(renderer).transformed(fig.transFigure.inverted())
    fig.text(
        bb.x0 - 0.009,
        0.5 * (bb.y0 + bb.y1),
        "起始",
        ha="right",
        va="center",
        fontsize=9.8,
        fontweight="bold",
        color="#111111",
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    data = _build_data()

    fig = plt.figure(figsize=(9.72, 12.0), facecolor="#FFFFFF")

    # Exact axes geometry matching reference (AR = 0.810)
    x_left_a, w_left = 0.056, 0.278
    x_left_b = x_left_a + w_left + 0.028
    x_right, w_right = 0.754, 0.222
    pair_center = 0.5 * (x_left_a + x_left_b + w_left)

    row_y = [0.720, 0.378, 0.036]
    h_left = 0.196
    h_right = 0.180
    y_right_off = 0.008

    # ---------------- Row 1: Transition to S1 ----------------
    r1_a_s02, r1_a_s0, r1_b_s02, r1_b_s0, r1_rr_a, r1_rr_b = data["r1"]
    y0 = row_y[0]
    _add_row_header(
        fig,
        y_title=y0 + h_left + 0.064,
        y_legend=y0 + h_left + 0.034,
        state_name="S1",
        legend_items=[("S0 + S2", c["orange"]), ("S0", c["blue"])],
        x_center=pair_center,
    )

    ax1a = fig.add_axes([x_left_a, y0, w_left, h_left])
    ax1b = fig.add_axes([x_left_b, y0, w_left, h_left])
    ax1r = fig.add_axes([x_right, y0 + y_right_off, w_right, h_right])

    _plot_band_curve(ax1a, r1_a_s02, c["orange"], c["band_alpha"])
    _plot_band_curve(ax1a, r1_a_s0, c["blue"], c["band_alpha"])
    _style_rate_ax(ax1a, list(range(5, 16)), (3.95, 15.8), (5, 15), show_ylabel=True)
    ax1a.set_title("组别 A", fontsize=11.0, fontweight="bold", color="#111111", pad=6.0)

    _plot_band_curve(ax1b, r1_b_s02, c["orange"], c["band_alpha"])
    _plot_band_curve(ax1b, r1_b_s0, c["blue"], c["band_alpha"])
    _style_rate_ax(ax1b, list(range(5, 16)), (3.95, 15.8), (5, 15), show_ylabel=False)
    ax1b.set_title("组别 B", fontsize=11.0, fontweight="bold", color="#111111", pad=6.0)

    _plot_band_curve(ax1r, r1_rr_a, c["ratio_main"], c["ratio_alpha"], ls="-", lw=1.40, z=4)
    _plot_band_curve(ax1r, r1_rr_b, c["ratio_main"], c["ratio_alpha"], ls=(0, (4.2, 2.5)), lw=1.40, z=4)
    _style_ratio_ax(ax1r)
    ax1r.text(
        0.99, 0.96, "S0 + S2 对比 S0",
        transform=ax1r.transAxes, ha="right", va="top",
        fontsize=8.6, fontweight="bold", color=c["ratio_main"] if c["recolor"] else "#111111",
    )

    # ---------------- Row 2: Transition to S2 ----------------
    r2_a_s01, r2_a_s0, r2_b_s01, r2_b_s0, r2_rr_a, r2_rr_b = data["r2"]
    y0 = row_y[1]
    _add_row_header(
        fig,
        y_title=y0 + h_left + 0.064,
        y_legend=y0 + h_left + 0.034,
        state_name="S2",
        legend_items=[("S0 + S1", c["green"]), ("S0", c["blue"])],
        x_center=pair_center,
    )

    ax2a = fig.add_axes([x_left_a, y0, w_left, h_left])
    ax2b = fig.add_axes([x_left_b, y0, w_left, h_left])
    ax2r = fig.add_axes([x_right, y0 + y_right_off, w_right, h_right])

    _plot_band_curve(ax2a, r2_a_s01, c["green"], c["band_alpha"])
    _plot_band_curve(ax2a, r2_a_s0, c["blue"], c["band_alpha"])
    _style_rate_ax(ax2a, [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5], (0.96, 4.82), (1.0, 4.5), show_ylabel=True)
    ax2a.set_title("组别 A", fontsize=11.0, fontweight="bold", color="#111111", pad=6.0)

    _plot_band_curve(ax2b, r2_b_s01, c["green"], c["band_alpha"])
    _plot_band_curve(ax2b, r2_b_s0, c["blue"], c["band_alpha"])
    _style_rate_ax(ax2b, [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5], (0.96, 4.82), (1.0, 4.5), show_ylabel=False)
    ax2b.set_title("组别 B", fontsize=11.0, fontweight="bold", color="#111111", pad=6.0)

    _plot_band_curve(ax2r, r2_rr_a, c["ratio_main"], c["ratio_alpha"], ls="-", lw=1.40, z=4)
    _plot_band_curve(ax2r, r2_rr_b, c["ratio_main"], c["ratio_alpha"], ls=(0, (4.2, 2.5)), lw=1.40, z=4)
    _style_ratio_ax(ax2r)
    ax2r.text(
        0.99, 0.96, "S0 + S1 对比 S0",
        transform=ax2r.transAxes, ha="right", va="top",
        fontsize=8.6, fontweight="bold", color=c["ratio_main"] if c["recolor"] else "#111111",
    )

    # ---------------- Row 3: Transition to S3 ----------------
    (
        r3_a_s02, r3_a_s012, r3_a_s0, r3_a_s01,
        r3_b_s02, r3_b_s012, r3_b_s0, r3_b_s01,
        r3_rr_br_a, r3_rr_br_b, r3_rr_bk_a, r3_rr_bk_b,
    ) = data["r3"]
    y0 = row_y[2]
    _add_row_header(
        fig,
        y_title=y0 + h_left + 0.064,
        y_legend=y0 + h_left + 0.034,
        state_name="S3",
        legend_items=[
            ("S0 + S1 + S2", c["red"]),
            ("S0 + S2", c["orange"]),
            ("S0 + S1", c["green"]),
            ("S0", c["blue"]),
        ],
        x_center=pair_center,
    )

    ax3a = fig.add_axes([x_left_a, y0, w_left, h_left])
    ax3b = fig.add_axes([x_left_b, y0, w_left, h_left])
    ax3r = fig.add_axes([x_right, y0 + y_right_off, w_right, h_right])

    _plot_band_curve(ax3a, r3_a_s02, c["orange"], c["band_alpha"], z=3)
    _plot_band_curve(ax3a, r3_a_s012, c["red"], c["band_alpha"], z=4)
    _plot_band_curve(ax3a, r3_a_s0, c["blue"], c["band_alpha"], z=3)
    _plot_band_curve(ax3a, r3_a_s01, c["green"], c["band_alpha"], z=4)
    _style_rate_ax(ax3a, [15, 20, 25, 30, 35, 40, 45, 50, 55, 60], (10.6, 65.0), (15, 60), show_ylabel=True)
    ax3a.set_title("组别 A", fontsize=11.0, fontweight="bold", color="#111111", pad=6.0)

    _plot_band_curve(ax3b, r3_b_s02, c["orange"], c["band_alpha"], z=3)
    _plot_band_curve(ax3b, r3_b_s012, c["red"], c["band_alpha"], z=4)
    _plot_band_curve(ax3b, r3_b_s0, c["blue"], c["band_alpha"], z=3)
    _plot_band_curve(ax3b, r3_b_s01, c["green"], c["band_alpha"], z=4)
    _style_rate_ax(ax3b, [15, 20, 25, 30, 35, 40, 45, 50, 55, 60], (10.6, 65.0), (15, 60), show_ylabel=False)
    ax3b.set_title("组别 B", fontsize=11.0, fontweight="bold", color="#111111", pad=6.0)

    br_col = c["ratio_alt"] if c["recolor"] else c["brown"]
    bk_col = c["ratio_main"]
    _plot_band_curve(ax3r, r3_rr_br_a, br_col, c["ratio_alpha"], ls="-", lw=1.40, z=4)
    _plot_band_curve(ax3r, r3_rr_br_b, br_col, c["ratio_alpha"], ls=(0, (4.2, 2.5)), lw=1.40, z=4)
    _plot_band_curve(ax3r, r3_rr_bk_a, bk_col, c["ratio_alpha"], ls="-", lw=1.40, z=5)
    _plot_band_curve(ax3r, r3_rr_bk_b, bk_col, c["ratio_alpha"], ls=(0, (4.2, 2.5)), lw=1.40, z=5)
    _style_ratio_ax(ax3r)
    ax3r.text(
        0.99, 0.985, "S0 + S1 + S2 对比 S0 + S2",
        transform=ax3r.transAxes, ha="right", va="top",
        fontsize=8.3, fontweight="bold", color=br_col,
    )
    ax3r.text(
        0.99, 0.895, "S0 + S1 对比 S0",
        transform=ax3r.transAxes, ha="right", va="top",
        fontsize=8.3, fontweight="bold", color=bk_col if c["recolor"] else "#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
