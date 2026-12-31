# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import Rectangle
import numpy as np
from scipy.stats import gaussian_kde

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


def _hex_blend_white(color, frac):
    r, g, b, _ = to_rgba(color)
    return (r + (1.0 - r) * frac, g + (1.0 - g) * frac, b + (1.0 - b) * frac, 1.0)


def _hex_darken(color, factor):
    r, g, b, _ = to_rgba(color)
    return (r * factor, g * factor, b * factor, 1.0)


def _resolve_colors():
    """Return exact source palette by default, or dynamic recolor palette if env overrides are set."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        g_hist = [cmap(v) for v in np.linspace(0.10, 0.88, 8)]
        g_kde = [_hex_darken(c, 0.82) for c in g_hist]
        h_cols = [cmap(v) for v in np.linspace(0.08, 0.86, 6)]
        f_line = cmap(0.62)
        f_band = _hex_blend_white(f_line, 0.52)
        frame_col = cmap(0.72)
        return {
            "g_hist": g_hist,
            "g_kde": g_kde,
            "h_cols": h_cols,
            "f_line": f_line,
            "f_band": f_band,
            "f_edge": _hex_blend_white(f_line, 0.30),
            "frame": frame_col,
        }

    if pal_name or custom_raw:
        base = list(get_palette("auto"))
        if len(base) < 2:
            base = ["#2C3E50", "#18BC9C"]
        cmap = LinearSegmentedColormap.from_list("nma_dyn", base[: min(len(base), 8)])
        g_hist = [cmap(v) for v in np.linspace(0.05, 0.95, 8)]
        g_kde = [_hex_darken(c, 0.80) for c in g_hist]
        h_cols = [cmap(v) for v in np.linspace(0.02, 0.96, 6)]
        f_line = base[0] if len(base) == 1 else base[min(2, len(base) - 1)]
        f_band = _hex_blend_white(f_line, 0.55)
        frame_col = base[0]
        return {
            "g_hist": g_hist,
            "g_kde": g_kde,
            "h_cols": h_cols,
            "f_line": f_line,
            "f_band": f_band,
            "f_edge": _hex_blend_white(f_line, 0.32),
            "frame": frame_col,
        }

    # Exact 1:1 Nature Electronics rocket/plum-crimson-coral-peach palette
    g_hist = [
        "#685D72",  # slate plum-gray (1st peak ~18.6 uS)
        "#764D69",  # muted deep plum
        "#9C627D",  # dusty berry
        "#BD5E81",  # mauve rose
        "#D75A64",  # crimson coral
        "#E58574",  # warm salmon
        "#EEA88F",  # peach coral
        "#F2D2BE",  # light apricot peach
    ]
    g_kde = [
        "#3A1E3D",
        "#5E2346",
        "#834268",
        "#A82854",
        "#CF2A47",
        "#DF584A",
        "#E9916F",
        "#ECC1A4",
    ]
    h_cols = [
        "#2B142E",  # 10^0
        "#611E48",  # 10^1
        "#A31E56",  # 10^2
        "#DE3B52",  # 10^3
        "#EC7F58",  # 10^4
        "#F0B78D",  # 10^5
    ]
    return {
        "g_hist": g_hist,
        "g_kde": g_kde,
        "h_cols": h_cols,
        "f_line": "#E55E47",
        "f_band": "#F5CFC6",
        "f_edge": "#EAA197",
        "frame": "#F0A24D",
    }


def _build_panel_f_data():
    """Conductance mean and spread envelope vs programming current."""
    i_prog = np.array([25.8, 29.0, 34.5, 38.6, 43.0, 49.0, 54.0, 59.3, 66.6])
    g_mean = np.array([18.8, 22.2, 28.0, 32.2, 36.2, 41.3, 45.5, 49.2, 55.0])
    g_low = np.array([9.9, 12.6, 17.8, 22.4, 26.2, 32.3, 36.2, 40.7, 45.8])
    g_high = np.array([27.7, 31.8, 38.2, 42.0, 46.2, 50.5, 54.8, 57.8, 64.0])
    return i_prog, g_mean, g_low, g_high


def _build_panel_g_data(rng):
    """Eight conductance distributions with realistic skewness and sharp progression."""
    specs = [
        # (main_mu, main_sig, tail_mu, tail_sig, tail_w, n_pts, bw_adjust)
        (18.7, 2.5, 11.8, 2.9, 0.25, 1400, 0.90),
        (24.7, 2.9, 16.5, 3.6, 0.27, 1400, 0.92),
        (30.7, 2.8, 21.8, 4.1, 0.26, 1400, 0.95),
        (36.7, 2.6, 28.5, 4.2, 0.22, 1400, 0.92),
        (42.9, 2.2, 35.8, 3.8, 0.18, 1400, 0.90),
        (48.9, 2.0, 42.6, 3.4, 0.15, 1400, 0.88),
        (54.8, 1.65, 49.8, 2.9, 0.12, 1400, 0.85),
        (60.7, 1.45, 57.2, 2.8, 0.10, 1400, 0.86),
    ]
    samples = []
    for main_mu, main_sig, tail_mu, tail_sig, tail_w, n_pts, bw in specs:
        n_tail = int(n_pts * tail_w)
        n_main = n_pts - n_tail
        vals_main = rng.normal(main_mu, main_sig, n_main)
        vals_tail = rng.normal(tail_mu, tail_sig, n_tail)
        vals = np.concatenate([vals_main, vals_tail])
        # Slight high-side sparse wing for state 8 like source
        if main_mu > 58:
            extra = rng.normal(64.5, 1.8, 40)
            vals = np.concatenate([vals, extra])
        vals = np.clip(vals, 1.0, 79.0)
        samples.append((vals, bw))
    return samples


def _build_panel_h_data(rng):
    """Empirical CDF (HCS) and complementary eCDF (LCS) across 10^0 .. 10^5 cycles."""
    lcs_params = [
        # (mu, sig, shift_skew, n_pts)
        (2.12, 0.42, 0.0, 1800),  # 10^0 (rightmost LCS)
        (1.98, 0.44, 0.0, 1800),  # 10^1
        (1.80, 0.47, 0.0, 1800),  # 10^2
        (1.56, 0.50, 0.0, 1800),  # 10^3
        (1.30, 0.54, 0.0, 1800),  # 10^4
        (0.98, 0.58, 0.0, 1800),  # 10^5 (leftmost LCS)
    ]
    hcs_params = [
        (51.2, 6.2, 1800),  # 10^0
        (51.9, 6.3, 1800),  # 10^1
        (52.6, 6.4, 1800),  # 10^2
        (53.4, 6.5, 1800),  # 10^3
        (54.2, 6.7, 1800),  # 10^4
        (55.1, 6.9, 1800),  # 10^5
    ]

    lcs_curves = []
    for idx, (mu, sig, _, n_pts) in enumerate(lcs_params):
        vals = np.exp(rng.normal(mu, sig, n_pts))
        # Clamp floor near 0.3..1.0 uS and keep natural tail
        vals = np.clip(vals, 0.25, 36.0)
        xs = np.sort(vals)
        ys = 1.0 - np.linspace(0.0, 1.0, len(xs))
        # Add sparse realistic outlier dots near y=0
        if idx == 0:
            out_x = np.array([34.5, 37.2, 43.0, 49.0])
            out_y = np.zeros_like(out_x)
        elif idx == 1:
            out_x = np.array([29.0, 32.0])
            out_y = np.zeros_like(out_x)
        elif idx == 2:
            out_x = np.array([24.5, 30.2])
            out_y = np.zeros_like(out_x)
        elif idx == 3:
            out_x = np.array([20.5, 22.8, 39.5])
            out_y = np.zeros_like(out_x)
        elif idx == 4:
            out_x = np.array([20.0, 22.0, 26.5, 36.0])
            out_y = np.zeros_like(out_x)
        else:
            out_x = np.array([10.1, 12.2, 23.0, 29.0])
            out_y = np.zeros_like(out_x)
        # Subsample evenly so scatter matches dense beaded look
        step = 3
        xs_s = np.concatenate([xs[::step], out_x])
        ys_s = np.concatenate([ys[::step], out_y])
        lcs_curves.append((xs_s, ys_s))

    hcs_curves = []
    for idx, (mu, sig, n_pts) in enumerate(hcs_params):
        vals = rng.normal(mu, sig, n_pts)
        # Slight right skew mimicking device conductance upper tail
        skew_add = rng.exponential(scale=2.2 + idx * 0.15, size=n_pts)
        vals = vals * 0.85 + (mu + skew_add) * 0.15
        vals = np.clip(vals, 20.0, 82.0)
        xs = np.sort(vals)
        ys = np.linspace(0.0, 1.0, len(xs))
        if idx == 0:
            out_x = np.array([79.0, 84.0, 95.0])
            out_y = np.ones_like(out_x)
        elif idx == 1:
            out_x = np.array([86.5, 95.2])
            out_y = np.ones_like(out_x)
        elif idx == 2:
            out_x = np.array([84.5, 86.2])
            out_y = np.ones_like(out_x)
        elif idx == 3:
            out_x = np.array([78.0, 81.2, 87.1])
            out_y = np.ones_like(out_x)
        elif idx == 4:
            out_x = np.array([76.5, 77.2])
            out_y = np.ones_like(out_x)
        else:
            out_x = np.array([99.3, 99.8])
            out_y = np.array([1.0, 0.002])
        step = 3
        xs_s = np.concatenate([xs[::step], out_x])
        ys_s = np.concatenate([ys[::step], out_y])
        hcs_curves.append((xs_s, ys_s))

    return lcs_curves, hcs_curves


def _style_axes(ax, spine_color="#2D2D2D", lw=0.75):
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(lw)
        spine.set_color(spine_color)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.8,
        width=0.75,
        color=spine_color,
        labelsize=10.2,
        pad=3.5,
    )
    ax.tick_params(top=False, right=False)
    for lbl in ax.get_xticklabels() + ax.get_yticklabels():
        lbl.set_color("#1D1D1D")


def main():
    rng = np.random.default_rng(20260405)
    pal = _resolve_colors()

    # Exact aspect ratio 1159 / 1117 = 1.0376
    fig = plt.figure(figsize=(7.20, 6.94), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    fig.add_artist(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            fill=False,
            edgecolor="#FFFFFF",
            linewidth=0.5,
            zorder=0,
        )
    )

    # Subtle amber outer frame matching original figure layout
    fig.add_artist(
        Rectangle(
            (0.031, 0.031),
            0.938,
            0.938,
            transform=fig.transFigure,
            fill=False,
            edgecolor=pal["frame"],
            linewidth=1.20,
            zorder=1,
        )
    )

    # Overall title inside frame
    fig.text(
        0.50,
        0.928,
        "忆阻器",
        ha="center",
        va="center",
        fontsize=13.0,
        fontweight="normal",
        color="#1A1A1A",
    )

    # Panel geometries matched 1:1 to source image
    ax_f = fig.add_axes([0.146, 0.496, 0.264, 0.348])
    ax_h = fig.add_axes([0.568, 0.496, 0.365, 0.348])
    ax_g = fig.add_axes([0.228, 0.140, 0.606, 0.232])

    # Panel labels (bold lowercase matching Nature Electronics style)
    fig.text(0.064, 0.872, "f", fontsize=15.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.490, 0.872, "h", fontsize=15.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.144, 0.386, "g", fontsize=15.5, fontweight="bold", color="#111111", ha="left", va="center")

    # ------------------------------------------------------------------
    # Panel f: Conductance vs Programming current
    # ------------------------------------------------------------------
    i_prog, g_mean, g_low, g_high = _build_panel_f_data()
    ax_f.fill_between(
        i_prog,
        g_low,
        g_high,
        color=pal["f_band"],
        alpha=0.72,
        edgecolor=pal["f_edge"],
        linewidth=0.65,
        zorder=2,
    )
    ax_f.plot(
        i_prog,
        g_mean,
        color=pal["f_line"],
        linewidth=1.55,
        marker="o",
        markersize=3.6,
        markerfacecolor=pal["f_line"],
        markeredgecolor=pal["f_line"],
        markeredgewidth=0.4,
        zorder=3,
    )
    ax_f.set_xlim(23.5, 68.8)
    ax_f.set_ylim(6.5, 67.2)
    ax_f.set_xticks([25.8, 50.0, 66.6])
    ax_f.set_xticklabels(["25.8", "50.0", "66.6"])
    ax_f.set_yticks([10, 20, 30, 40, 50, 60])
    ax_f.set_xlabel(r"编程电流 $I_{\mathrm{prog}}$ ($\mu$A)", fontsize=11.0, color="#1A1A1A", labelpad=6.0)
    ax_f.set_ylabel(r"电导 ($\mu$S)", fontsize=11.0, color="#1A1A1A", labelpad=5.5)
    _style_axes(ax_f)

    # ------------------------------------------------------------------
    # Panel h: eCDF for LCS and HCS across 10^0 .. 10^5 cycles
    # ------------------------------------------------------------------
    lcs_curves, hcs_curves = _build_panel_h_data(rng)
    cycle_labels = [r"$10^0$", r"$10^1$", r"$10^2$", r"$10^3$", r"$10^4$", r"$10^5$"]
    handles = []
    for idx in range(6):
        c = pal["h_cols"][idx]
        lx, ly = lcs_curves[idx]
        hx, hy = hcs_curves[idx]
        ax_h.scatter(lx, ly, s=11.0, color=c, edgecolors="none", alpha=0.92, zorder=2 + idx, rasterized=False)
        ax_h.scatter(hx, hy, s=11.0, color=c, edgecolors="none", alpha=0.92, zorder=2 + idx, rasterized=False)
        sc = ax_h.scatter([], [], s=16, color=c, edgecolors="none", label=cycle_labels[idx])
        handles.append(sc)

    ax_h.set_xlim(-10.0, 100.0)
    ax_h.set_ylim(-0.045, 1.045)
    ax_h.set_xticks([0, 50, 100])
    ax_h.set_xticklabels(["0", "50", "100"])
    ax_h.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_h.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    ax_h.set_xlabel(r"电导 ($\mu$S)", fontsize=11.0, color="#1A1A1A", labelpad=6.0)
    ax_h.set_ylabel("经验分布 (eCDF)", fontsize=11.0, color="#1A1A1A", labelpad=5.5)

    leg = ax_h.legend(
        handles=handles,
        title="循环次数",
        ncol=2,
        loc="upper left",
        bbox_to_anchor=(0.11, 0.995),
        frameon=False,
        fontsize=9.4,
        title_fontsize=10.2,
        handletextpad=0.18,
        columnspacing=0.65,
        labelspacing=0.35,
        borderaxespad=0.2,
        markerscale=0.95,
    )
    leg.get_title().set_color("#1A1A1A")
    for text in leg.get_texts():
        text.set_color("#1A1A1A")

    ax_h.text(12.5, 0.43, "低电导态", fontsize=10.1, color="#1A1A1A", ha="left", va="center", zorder=12)
    ax_h.text(64.5, 0.43, "高电导态", fontsize=10.1, color="#1A1A1A", ha="left", va="center", zorder=12)
    ax_h.text(
        64.5,
        0.33,
        r"$I_{\mathrm{cc}} \approx 67.0\ \mu$A",
        fontsize=9.8,
        color="#1A1A1A",
        ha="left",
        va="center",
        zorder=12,
    )
    _style_axes(ax_h)

    # ------------------------------------------------------------------
    # Panel g: Conductance histograms + smooth KDEs
    # ------------------------------------------------------------------
    g_samples = _build_panel_g_data(rng)
    x_grid = np.linspace(0.0, 80.0, 600)
    bin_width = 0.50
    for idx, (vals, bw) in enumerate(g_samples):
        lo = max(0.0, np.floor(vals.min() / bin_width) * bin_width)
        hi = min(80.0, np.ceil(vals.max() / bin_width) * bin_width + bin_width)
        bins = np.arange(lo, hi + 1e-6, bin_width)
        ax_g.hist(
            vals,
            bins=bins,
            density=True,
            color=pal["g_hist"][idx],
            alpha=0.62,
            edgecolor="none",
            zorder=2 + idx * 2,
        )
        kde = gaussian_kde(vals, bw_method=bw * 0.30)
        y_kde = kde(x_grid)
        ax_g.plot(
            x_grid,
            y_kde,
            color=pal["g_kde"][idx],
            linewidth=1.35,
            zorder=3 + idx * 2,
        )

    ax_g.set_xlim(0.0, 80.0)
    ax_g.set_ylim(0.0, 0.262)
    ax_g.set_xticks([0, 10, 20, 30, 40, 50, 60, 70, 80])
    ax_g.set_yticks([0.0, 0.1, 0.2])
    ax_g.set_yticklabels(["0", "0.1", "0.2"])
    ax_g.set_xlabel(r"电导 ($\mu$S)", fontsize=11.0, color="#1A1A1A", labelpad=5.5)
    ax_g.set_ylabel("概率密度", fontsize=11.0, color="#1A1A1A", labelpad=6.0)
    _style_axes(ax_g)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
