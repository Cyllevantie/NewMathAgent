import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.ticker import LogLocator, NullFormatter
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _upper_edge_log10(x):
    """Smooth upper envelope of the main teardrop cluster in log10(y) space."""
    return 1.84 - 0.00018 * (x - 20.0) ** 2 - 0.006 * np.maximum(0.0, 12.0 - x) ** 1.4


def _lower_edge_log10(x):
    """Smooth lower envelope of the main teardrop cluster in log10(y) space."""
    return 0.19 + 0.0175 * np.maximum(0.0, x - 14.0) + 0.018 * np.maximum(0.0, 10.0 - x) ** 1.25


def _generate_data(seed=9210):
    rng = np.random.default_rng(seed)

    # --- Main dense population (strictly unimodal skewed teardrop in x vs log10(y)) ---
    # 1. Core left-center peak around x=13.5, log10(y)=1.04
    n_core = 38000
    u_core = rng.beta(1.9, 5.2, size=n_core)
    x_core = 3.8 + 42.0 * u_core  # mode around 11.4..13.5

    # 2. Smoothly decaying right tail reaching x~57.5 with zero secondary peaks
    n_tail = 42000
    t_tail = rng.beta(1.25, 1.85, size=n_tail)
    x_tail = 10.5 + 48.0 * t_tail

    # 3. Steep left wall reinforcement around x=6..12
    n_wall = 12000
    x_wall = 4.0 + 11.0 * rng.beta(2.1, 2.6, size=n_wall)

    x_all = np.concatenate([x_core, x_tail, x_wall])

    # Normalized position along the teardrop from left edge (x=4) to tip (x=58)
    u = np.clip((x_all - 4.0) / 54.5, 0.0, 1.0)
    # Centerline rises gently from ~1.03 at x=13 to ~1.30 at x=56
    mu_ly = 1.01 + 0.30 * (u ** 0.78) + 0.03 * np.exp(-((x_all - 18.0) / 6.5) ** 2)
    # Vertical spread widest around x=13..18, narrowing cleanly to the right tip
    sigma_ly = (
        0.315 * (1.0 - 0.76 * (u ** 1.32))
        * (0.76 + 0.24 * np.clip((x_all - 3.5) / 8.0, 0.0, 1.0))
    )
    ly_all = mu_ly + rng.normal(0.0, sigma_ly)

    # Subtle upward shoulder around x=19, y~10^1.85 (meets upper cluster)
    n_sh = 3500
    x_sh = rng.normal(19.0, 4.2, size=n_sh)
    ly_sh = rng.normal(1.50, 0.16, size=n_sh)

    # Subtle lower-center belly around x=13.5, y~10^0.2..10^0.8
    n_lb = 4200
    x_lb = rng.normal(13.5, 3.6, size=n_lb)
    ly_lb = rng.normal(0.62, 0.16, size=n_lb)

    xm = np.concatenate([x_all, x_sh, x_lb])
    lym = np.concatenate([ly_all, ly_sh, ly_lb])
    mask_m = (xm >= 3.2) & (xm <= 59.0) & (lym >= 0.08) & (lym <= 1.98)
    xm, lym = xm[mask_m], lym[mask_m]

    # --- Compute smooth 2D density on (x, log10(y)) grid ---
    nx, ny = 220, 220
    x_edges = np.linspace(0.0, 65.0, nx + 1)
    y_edges = np.linspace(0.0, 4.0, ny + 1)
    hist, _, _ = np.histogram2d(xm, lym, bins=[x_edges, y_edges])
    Z = gaussian_filter(hist.T, sigma=(4.2, 4.8))
    xc = 0.5 * (x_edges[:-1] + x_edges[1:])
    yc = 0.5 * (y_edges[:-1] + y_edges[1:])
    XX, YY = np.meshgrid(xc, yc)

    # --- Individual scatter / outlier dots ---
    # 1. Upper positive cluster (main dense cloud inside/just under the gate)
    n_up1 = 310
    xu1 = rng.normal(16.8, 5.8, size=n_up1)
    lyu1 = rng.normal(2.44, 0.30, size=n_up1)

    # Secondary tighter peak around x=18.5, log10(y)=2.55
    n_up2 = 150
    xu2 = rng.normal(18.5, 3.8, size=n_up2)
    lyu2 = rng.normal(2.55, 0.22, size=n_up2)

    # Sparser upper-right tail across x=22..60
    n_up3 = 85
    xu3 = rng.uniform(20.0, 60.5, size=n_up3)
    lyu3 = rng.normal(2.52, 0.38, size=n_up3)

    # Very sparse high outliers near y~10^2.95..10^3.45
    n_up4 = 22
    xu4 = rng.uniform(12.0, 52.0, size=n_up4)
    lyu4 = rng.uniform(2.95, 3.48, size=n_up4)

    # Bridge between main contour top and gate bottom (y~45..150)
    n_br = 130
    xbr = rng.normal(19.5, 11.0, size=n_br)
    lybr = rng.normal(1.94, 0.14, size=n_br)

    # Lower-right halo tracing right beneath the teardrop
    n_lr = 240
    xlr = rng.uniform(18.0, 61.5, size=n_lr)
    base_lr = _lower_edge_log10(xlr)
    lylr = base_lr + rng.normal(-0.07, 0.10, size=n_lr)

    # Right-tip halo around x=52..62.5
    n_rt = 95
    xrt = rng.normal(57.2, 2.5, size=n_rt)
    lyrt = rng.normal(1.26, 0.19, size=n_rt)

    # Far-left and bottom sparse fringe
    n_fl = 55
    xfl = rng.uniform(3.0, 6.8, size=n_fl)
    lyfl = rng.uniform(0.05, 1.50, size=n_fl)

    n_bt = 65
    xbt = rng.uniform(5.0, 28.0, size=n_bt)
    lybt = rng.uniform(0.02, 0.34, size=n_bt)

    # Upper-right fringe between contour top (x=30..56) and gate bottom
    n_ur = 48
    xur = rng.uniform(28.0, 56.0, size=n_ur)
    lyur = rng.normal(1.76, 0.18, size=n_ur)

    # Natural outer dot halo hugging the outermost contour boundary
    n_halo = 420
    idx_h = rng.integers(0, len(xm), size=n_halo)
    xh = xm[idx_h] + rng.normal(0.0, 0.75, size=n_halo)
    lyh = lym[idx_h] + rng.normal(0.0, 0.06, size=n_halo)

    xs = np.concatenate([xu1, xu2, xu3, xu4, xbr, xlr, xrt, xfl, xbt, xur, xh])
    lys = np.concatenate([lyu1, lyu2, lyu3, lyu4, lybr, lylr, lyrt, lyfl, lybt, lyur, lyh])

    # Keep dots within plot box bounds
    valid = (xs >= 1.8) & (xs <= 63.2) & (lys >= 0.02) & (lys <= 3.92)
    xs, lys = xs[valid], lys[valid]

    return XX, YY, Z, xs, 10.0 ** lys


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d09210.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_mode = bool(cmap_env or pal_env or custom_env)

    # Default palette closely matches reference swatches:
    # ["#29ED29", "#68FA68", "#C8CCC8", "#E7E7E7", "#A9AAA9", "#353F35", "#8B8C8B", "#666766"]
    if recolor_mode:
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
            gate_color = cmap(0.88)
            line_color = cmap(0.92)
            dot_color = cmap(0.75)
        else:
            pal = get_palette("auto")
            gate_color = pal[0]
            c_mid = pal[1] if len(pal) > 1 else pal[0]
            c_dark = pal[2] if len(pal) > 2 else pal[0]
            cmap = LinearSegmentedColormap.from_list(
                "recolor_density",
                ["#FFFFFF", c_mid, c_dark, gate_color],
            )
            line_color = c_dark
            dot_color = c_dark
    else:
        gate_color = "#10ED10"
        line_color = "#222622"
        dot_color = "#0E110E"
        cmap = None

    XX, YY, Z, xs, ys = _generate_data(seed=9210)
    zmax = float(Z.max())
    # 16 evenly radiating contour levels matching the Nature flow density style
    t_lv = np.linspace(0.0, 1.0, 16)
    levels = zmax * (0.042 + 0.908 * (t_lv ** 1.85))

    # Match reference 365x378 (AR = 0.966) closely
    fig = plt.figure(figsize=(3.65, 3.78), facecolor="#FFFFFF")
    ax = fig.add_axes([0.305, 0.240, 0.560, 0.550], facecolor="#FFFFFF")

    # 1. Outlier scatter dots (crisp tiny specks)
    ax.scatter(
        xs,
        ys,
        s=1.25,
        c=[dot_color],
        marker="o",
        linewidths=0.0,
        alpha=0.95,
        rasterized=False,
        zorder=1,
    )

    # 2. Mask interior dots under the outermost contour level (or tinted fill in recolor mode)
    Y_lin = 10.0 ** YY
    if recolor_mode and cmap is not None:
        ax.contourf(
            XX,
            Y_lin,
            Z,
            levels=np.append(levels, zmax * 1.05),
            cmap=cmap,
            alpha=0.92,
            zorder=2,
        )
        ax.contour(
            XX,
            Y_lin,
            Z,
            levels=levels,
            colors=[line_color],
            linewidths=0.52,
            alpha=0.88,
            zorder=3,
        )
    else:
        ax.contourf(
            XX,
            Y_lin,
            Z,
            levels=[levels[0], zmax * 1.05],
            colors=["#FFFFFF"],
            zorder=2,
        )
        ax.contour(
            XX,
            Y_lin,
            Z,
            levels=levels,
            colors=[line_color],
            linewidths=0.45,
            zorder=3,
        )

    # 3. Rectangular selection gate inside upper region (x: 0.35..64.15, y: 116..9680)
    gate_lw = 1.85 if recolor_mode else 1.40
    gate = Rectangle(
        (0.35, 116.0),
        63.80,
        9680.0 - 116.0,
        linewidth=gate_lw,
        edgecolor=gate_color,
        facecolor=(gate_color if recolor_mode else "none"),
        alpha=(0.14 if recolor_mode else 1.0),
        joinstyle="miter",
        zorder=4,
    )
    ax.add_patch(gate)
    if recolor_mode:
        # Crisp opaque border over the soft translucent fill
        gate_border = Rectangle(
            (0.35, 116.0),
            63.80,
            9680.0 - 116.0,
            linewidth=gate_lw,
            edgecolor=gate_color,
            facecolor="none",
            joinstyle="miter",
            zorder=5,
        )
        ax.add_patch(gate_border)

    # 4. Axes scale, ticks, limits, spines
    ax.set_yscale("log")
    ax.set_xlim(0.0, 65.0)
    ax.set_ylim(1.0, 1.0e4)

    ax.set_xticks([0, 20, 40, 60])
    ax.set_xticklabels(["0", "20", "40", "60"], fontsize=10.4, color="#111111")

    ax.set_yticks([1.0, 10.0, 100.0, 1000.0, 10000.0])
    ax.set_yticklabels(
        [r"$10^{0}$", r"$10^{1}$", r"$10^{2}$", r"$10^{3}$", r"$10^{4}$"],
        fontsize=10.4,
        color="#111111",
    )
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=50))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="x", which="major", direction="out", length=3.2, width=0.72, pad=3.5, color="#353F35")
    ax.tick_params(axis="y", which="major", direction="out", length=3.2, width=0.72, pad=3.0, color="#353F35")
    ax.tick_params(axis="y", which="minor", direction="out", length=1.8, width=0.58, color="#353F35")

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.70)
        sp.set_color("#353F35")

    # 5. Localized & desensitized labels
    ax.set_xlabel(r"前向散射信号 ($\times 10^{3}$)", fontsize=10.8, labelpad=6.0, color="#111111")
    ax.set_ylabel("绿光通道信号", fontsize=10.8, labelpad=5.8, color="#111111")

    # Panel label 'b' matching Nature top-left style
    fig.text(
        0.100,
        0.818,
        "b",
        fontsize=19.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
